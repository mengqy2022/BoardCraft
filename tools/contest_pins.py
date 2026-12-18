"""Read JLCEDA CLI netlists or single-page native snapshots. Never write EDA files."""
from collections import Counter
import hashlib
import json
import re


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def native(path, kind, library_kind="SYMBOL"):
    """Read the last state of each type/id, including deletions in the record stream."""
    docs = {}
    with path.open(encoding="utf-8-sig") as file:
        for line in file:
            if not line.strip():
                continue
            head, raw = line.rstrip("\r\n").split("||", 1)
            h = json.loads(head)
            raw = raw.removesuffix("|")
            if h["type"] == "DOCHEAD":
                meta = json.loads(raw)
                doc = docs.setdefault((meta["docType"], meta["uuid"]), {})
            else:
                key = (h["type"], h.get("id", ""))
                if raw:
                    doc[key] = json.loads(raw)
                else:
                    doc.pop(key, None)
    matches = [(uid, obj) for (typ, uid), obj in docs.items() if typ == kind]
    require(len(matches) == 1, f"Expected one {kind} in {path.name}")
    uid, obj = matches[0]
    return uid, obj, {i: d for (typ, i), d in docs.items() if typ == library_kind}


def records(doc, kind):
    return {i: v for (t, i), v in doc.items() if t == kind}


def attrs(doc, key):
    return {v["parentId"]: v["value"] for (t, _), v in doc.items()
            if t == "ATTR" and v["key"] == key}


def native_names(page, symbols, refs, board=None):
    names, units = {}, {}
    pad_counts = Counter()
    if board is not None:
        designators = attrs(board, "Designator")
        for key in records(board, "PAD_NET"):
            _, component, number, _ = json.loads(key)
            pad_counts[f"{designators[component]}.{number}"] += 1
        pad_nets(board)  # physical copies must share one net
    symbols_by_id = attrs(page, "Symbol")
    for ident, ref in attrs(page, "Designator").items():
        if ref not in refs:
            continue
        # A multi-unit symbol like LM324 shares one complete pin library.
        symbol = symbols_by_id[ident]
        part = page["COMPONENT", ident].get("partId")
        used = units.setdefault((ref, symbol), set())
        require(part not in used, f"Duplicate symbol unit {ref} {part}")
        used.add(part)
        if len(used) > 1:
            continue
        lib = symbols[symbol]
        pins = attrs(lib, "Pin Name")
        copies = Counter(attrs(lib, "Pin Number").values())
        for key, number in attrs(lib, "Pin Number").items():
            pin = f"{ref}.{number}"
            if pin in names:
                require(names[pin] and names[pin] == pins.get(key)
                        and pad_counts[pin] == copies[number], f"Duplicate symbol pin {pin}")
            names[pin] = pins.get(key) or ""
    return names


def pad_nets(board):
    refs = attrs(board, "Designator")
    result = {}
    for key, row in records(board, "PAD_NET").items():
        _, ident, number, *_ = json.loads(key)
        pin = f"{refs[ident]}.{number}"
        net = row["padNet"] or ""
        require(result.setdefault(pin, net) == net, f"Conflicting composite pad {pin}")
    return result


def cli_netlist(raw):
    """Accept the CLI wrapper value.nl as well as a decoded JLCEDA v2 netlist."""
    data = raw.get("value", raw)
    data = data.get("nl", data)
    if isinstance(data, str):
        data = json.loads(data)
    names, nets = {}, {}
    for part in data["components"].values():
        ref = part["props"]["Designator"]
        require(ref, "Missing designator")
        for number, row in part["pinInfoMap"].items():
            pin = f"{ref}.{number}"
            require(pin not in names, f"Duplicate pin {pin}")
            require(str(row.get("number", number)) == number, f"Inconsistent number {pin}")
            names[pin] = row.get("name") or ""
            nets[pin] = row["net"] or ""
    require(names, "Empty pin map")
    return names, nets


def readback(data):
    return {f"{ref}.{num}": net or "" for ref, part in data["pins"].items()
            for num, net in part["pins"].items()}


def connected(nets):
    return {k: v for k, v in nets.items() if v}


def inventory_pins(inv):
    result = {}
    for row in inv["nets"]:
        for pin in row["pins"]:
            require(pin not in result, f"Duplicate inventory pin {pin}")
            result[pin] = row["name"]
    return result


GROUND = re.compile(r"(?:[ADP]?GND|VSS[AD]?)(?:_?\d+)?")
SUPPLY = re.compile(r"(?:VDD[AD]?|VCC[AD]?)(?:_?\d+)?")
DATA = re.compile(r"(?:USB(?:FS|HS)?_?|U)?D([PM+-])")


def semantics(names, nets, inv, policy):
    """Conservative role screen. Explicit data-sheet mappings take precedence."""
    errors, review, checks = [], [], []
    classes = {r["name"]: r["class"] for r in inv["nets"] if r.get("evidence")}
    require(names and nets, "Empty schematic snapshot")
    require(len(classes) == len(inv["nets"]), "Missing net evidence or duplicate network")
    expected = policy.get("expected_pins", {})
    positive = set(policy.get("positive_rails", []))
    require(all(classes.get(n) == "power" for n in positive), "Unclassified positive rail")
    for key in ("expected_pins", "positive_rails", "pairs"):
        if policy.get(key):
            require(str(policy.get("basis", "")).strip(), f"{key} requires a basis")
    for pin in sorted(set(names) ^ set(nets)):
        review.append(f"PIN_COVERAGE {pin}")
    for net in sorted(n for n in set(connected(nets).values()) if classes.get(n) in {None, "unknown"}):
        review.append(f"UNCLASSIFIED_NET {net}")
    for pin, net in expected.items():
        require(isinstance(net, str) and net, f"Missing required network for {pin}")
        if nets.get(pin) != net:
            errors.append(f"EXPECTED_NET {pin} expected {net}, observed {nets.get(pin)!r}")
    data, supplies = {}, []
    for pin in sorted(names.keys() & nets.keys()):
        name, net = names[pin].upper().strip(), nets[pin]
        cls = classes.get(net)
        tokens = name.split("/")
        ground = all(GROUND.fullmatch(t) for t in tokens)
        supply = all(SUPPLY.fullmatch(t) for t in tokens)
        label = f"{pin} {name} -> {net or '(open)'}"
        if ground or supply:
            checks.append(label)
            if supply:
                supplies.append(pin)
            if pin in expected:
                continue
            if not net:
                errors.append(f"OPEN_RAIL {label}")
            elif ground and cls == "power":
                # VSS may be a negative supply. A class named 'power' alone cannot decide.
                if net in positive or re.fullmatch(r"\+\d+(?:[.V]\d+)?V?", net.upper()):
                    errors.append(f"GROUND_TO_POSITIVE {label}")
                else:
                    review.append(f"VERIFY_DOMAIN {label}")
            elif supply and cls == "ground":
                errors.append(f"SUPPLY_TO_GROUND {label}")
            elif cls != ("ground" if ground else "power"):
                review.append(f"VERIFY_SYMBOL_OR_DOMAIN {label}")
        match = DATA.fullmatch(name)
        if match and net and cls == "differential":
            side = "+" if match[1] in "+P" else "-"
            data.setdefault(net, set()).add(side)
    for net, sides in data.items():
        if len(sides) > 1:
            errors.append(f"PAIR_SHORT_OR_CROSS {net}")
    for pair in policy.get("pairs", []):
        plus, minus = pair["plus"], pair["minus"]
        require(plus and minus and isinstance(plus, list) and isinstance(minus, list),
                "Each pair needs two endpoint lists")
        p, m = ({nets.get(pin) for pin in group} for group in (plus, minus))
        if not all(p | m) or len(p) != 1 or len(m) != 1 or p == m:
            errors.append(f"PAIR_OPEN_SHORT_OR_CROSS {plus} / {minus}")
        elif any(len({s.rsplit('.', 1)[0] for s in group}) < 2 for group in (plus, minus)):
            review.append(f"PAIR_ENDPOINTS {plus} / {minus}")
    frequency = Counter(connected(nets).values())
    singles = {net: pin for pin, net in nets.items() if frequency[net] == 1}
    review.extend(f"SINGLE_PIN {pin} {net}" for net, pin in sorted(singles.items()))
    if not checks and not expected and not policy.get("pairs"):
        review.append("NO_NAMED_SUPPLY_OR_EXPLICIT_CONSTRAINT")
    return {"errors": errors, "review": review, "rail_pins": checks, "supply_pins": supplies,
            "named_pins": sum(bool(n) for n in names.values()), "pins": len(nets),
            "explicit_pins": len(expected), "pairs": len(policy.get("pairs", []))}
