"""Independent offline checks for BoardCraft contest evidence and GIFs."""
from collections import Counter
from datetime import datetime
import hashlib
import json

from contest_pins import (connected, inventory_pins, load, pad_nets, readback,
                          records, require, sha)


def compare_pins(inv, sch, pcb, board):
    schematic, layout = readback(sch), readback(pcb)
    refs = {c["ref"] for c in inv["components"]}
    require(refs == set(sch["pins"]) == set(pcb["pins"]), "Component inventory mismatch")
    sources = {"schematic": connected(schematic), "PCB": connected(layout),
               "native pads": connected(pad_nets(board)), "inventory": inventory_pins(inv)}
    require(sources["schematic"], "Empty connected pin map")
    for label, mapping in sources.items():
        delta = set(mapping.items()) ^ set(sources["schematic"].items())
        require(not delta, f"{label} vs schematic pin mismatch {sorted(delta)[:8]}")
    return {"connected_pins": len(sources["schematic"]), "references": len(refs),
            "unassigned_schematic_pins": len(schematic) - len(sources["schematic"])}


def counts(doc, keys):
    counter = Counter(k for k, _ in doc)
    return {k: counter[k] for k in keys.split()}


def reopen(paths, inv, sch, pcb, page, board, ev):
    replay = load(ev / "reopened.json")
    for key, path in paths.items():
        require(sha(path) == replay[key], f"Stale {path.name}")
    require(inv["source_sha256"] == replay["pcb_sha256"] and
            inv["schematic_sha256"] == replay["sch_sha256"], "Stale inventory source")
    require(replay["tool"].startswith("lceda-pro ") and replay["time"] and
            "check(true,false,true)" in replay["method"].replace(" ", ""),
            "Missing CLI version, timestamp or full connectivity check")
    after = replay["after"]
    require(replay["before"] == after, "Reopen changed counts or checks")
    require(after["page"] == counts(page, "COMPONENT WIRE LINE RECT"), "Stale page counts")
    require(after["board"] == counts(board, "COMPONENT LINE VIA POUR POURED TEARDROP PAD_NET"),
            "Stale board counts")
    layers = sum(v["use"] and v["layerType"] in {"TOP", "BOTTOM", "SIGNAL", "PLANE"}
                 for v in records(board, "LAYER").values())
    require(layers == inv["layers"], "Actual copper layers differ from inventory")
    require(sch["drc"] == after["sch"] and isinstance(after["sch"], list), "Stale schematic DRC")
    require(pcb["drc"] == after["pcb"] == [], "PCB DRC not empty")
    require(after["rat"] == pcb["rat"]["total"] == 0 and not pcb["rat"]["items"]
            and pcb["rat"]["hasMore"] is False, "Unresolved ratlines or partial results")
    warnings = []
    for row in after["sch"]:
        rule = row["rule"].upper()
        require(row["type"].lower() in {"info", "warn", "warning"} and
                rule not in {"ONENETNAME", "GLOBALNETSHORTED"}, f"Schematic DRC {row['type']} {rule}")
        if row["type"].lower() != "info":
            warnings.append(rule)
    wires = records(page, "WIRE")
    # A blank NET attribute is valid on auto-named wires. Count attributes,
    # and keep blank values visible instead of inventing an explicit label.
    labels = [a for a in records(page, "ATTR").values()
              if a["key"] == "NET" and a["parentId"] in wires]
    names = Counter(a["parentId"] for a in labels)
    blank = sum(not (a["value"] or "").strip() for a in labels)
    bad = [i for i in wires if names[i] != 1]
    require(not bad, f"Native wire NET attributes missing or duplicated {bad[:6]}")
    if blank:
        require(any(n["name"].startswith("$") for n in inv["nets"]),
                "Blank wire labels without automatic networks")
    tears = after["board"]["TEARDROP"]
    if tears:
        first = load(ev / "first_pass.json")
        initial = first["result"]
        require(datetime.fromisoformat(first["utc"]) < datetime.fromisoformat(replay["time"])
                and len(first["sha256"]) == 64 and first["sha256"] != replay["pcb_sha256"],
                "Missing distinct initial DRC record before teardrops")
        require(initial["drc"] == [] and initial["rat"] == pcb["rat"]
                and readback(initial) == readback(pcb), "Initial DRC, ratline or pin mismatch")
        require("rebuildAllCopperRegions" in replay["method"], "Missing copper rebuild record")
    return {"tool": replay["tool"], "recorded": replay["time"], "layers": layers,
            "schematic_warnings": warnings, "pcb_drc": 0, "ratlines": 0,
            "wire_groups": len(wires), "blank_net_attributes": blank,
            "pcb_line_objects": after["board"]["LINE"], "teardrops": tears,
            "first_pass_record": "compared" if tears else "not_requested"}


def track_class(spec, rules, board, inv):
    name, track = spec["name"], spec["track"]
    expected = sorted(spec["nets"])
    require(expected and len(expected) == len(set(expected)), f"{name} invalid expected members")
    if spec.get("all_power"):
        require(expected == sorted(n["name"] for n in inv["nets"] if n["class"] == "power"),
                f"{name} differs from power inventory")
    classes = [c["nets"] for c in rules["classes"] if c["name"] == name]
    groups = [g for g in rules["nets"] if g["type"] == "netClass" and g["name"] == name]
    require(len(classes) == len(groups) == 1 and sorted(classes[0]) == expected,
            f"{name} class membership mismatch")
    group = groups[0]
    require(group["Track"] == track and sorted(x["name"] for x in group["sub"]) == expected
            and all(x["type"] == "net" and x["Track"] == track for x in group["sub"]),
            f"{name} class or member Track mismatch")
    members = sorted(json.loads(i)[1] for i, v in records(board, "NET").items()
                     if v.get("netType") == name)
    require(members == expected, f"{name} native net membership mismatch")
    selectors = {tuple(json.loads(i)[1]): v["ruleKeyValue"].get("TRACK")
                 for i, v in records(board, "RULE_SELECTOR").items()
                 if json.loads(i)[1][0] in {"NET", "NET_CLASS"}}
    # Native streams may preserve a [rule, null] selector. Never discard an
    # additional non-null override. CLI class and per-net readbacks above must agree.
    require(selectors.get(("NET_CLASS", name)) in (track, [track, None]) and
            all(selectors.get(("NET", n), track) in (track, [track, None]) for n in expected),
            f"{name} native Track override or missing class assignment")
    cfg = rules["cfg"]["config"]["Physics"]["Track"][track]
    native = next(v for k, v in records(board, "RULE").items()
                  if json.loads(k) == ["RULE", "TRACK", track])
    context = native["ruleContext"]
    require(context["unit"] == cfg["unit"] == spec["unit"] and
            native["ruleState"] == "NORMAL" and context["track"]["isOpen"] is True,
            f"{name} unit mismatch or disabled rule")
    actual = {str(r["layerId"]): [r[k] for k in ("stroMin", "stroDef", "stroMax")]
              for r in context["track"]["content"]}
    cli = {k: [r[x] for x in ("minValue", "defaultValue", "maxValue")]
           for k, r in cfg["form"]["data"].items()}
    require(actual == cli == spec["layers"] and actual, f"{name} Track limits mismatch")
    for low, default, high in actual.values():
        require(0 < low <= default <= high, f"{name} invalid Track range")
    return {"class": name, "track": track, "nets": expected, "unit": cfg["unit"], "layers": actual}


def gif_evidence(root, ev, page, board):
    from PIL import Image, ImageSequence

    manifest = root / "gif_frames" / "manifest.json"
    require(sha(manifest) == load(ev / "reopened.json")["gif_manifest_sha256"],
            "Stale frame manifest")
    frames, checks = load(manifest), load(ev / "gif-check.json")
    groups = {k: [r for r in frames if r["stage"] == k] for k in ("SCH", "PCB")}
    sch, pcb = groups.values()
    require(sch and pcb and frames == sch + pcb, "Expected SCH followed by PCB")
    require(len(set(r["sha256"] for r in frames)) == len(frames), "Repeated capture")
    for index, row in enumerate(frames):
        require(row["index"] == index and row["action"].strip() and
                (index == 0 or frames[index - 1]["timestamp"] <= row["timestamp"]),
                f"Invalid frame order {index}")
        path = (manifest.parent / row["file"]).resolve()
        require(path.parent == manifest.parent.resolve() and path.suffix.lower() == ".png" and
                sha(path) == row["sha256"], f"Missing or stale PNG {index}")
        with Image.open(path) as capture:
            capture.verify()
    for batch, doc, fields in [(sch, page, {"components": "COMPONENT", "wires": "WIRE"}),
                               (pcb, board, {"components": "COMPONENT", "lines": "LINE",
                                             "vias": "VIA", "pours": "POUR"})]:
        for key, kind in fields.items():
            seq = [r[key] for r in batch]
            require(seq == sorted(seq) and seq[0] >= 0 and seq[-1] == len(records(doc, kind)),
                    f"Unexpected {key} sequence or final count")
    for seq, key in [(sch, "wires"), (pcb, "components"), (pcb, "lines")]:
        require(len({r[key] for r in seq}) >= 3, f"No intermediate {key} step")
    require(all(r["components"] == pcb[-1]["components"] for r in pcb if r["lines"]),
            "Routing before placement completed")
    totals = {}
    for kind, batch in {**groups, "ALL": frames}.items():
        files = list(root.glob(f"*_{kind}.gif"))
        check = checks[kind]
        require(len(files) == 1 and sha(files[0]) == check["gif_sha256"], f"Stale {kind} GIF")
        with Image.open(files[0]) as image:
            require(image.format == "GIF" and list(image.size) == check["resolution"],
                    f"Invalid {kind} GIF format or size")
            digests = [hashlib.sha256(frame.convert("RGB").tobytes()).hexdigest()
                       for frame in ImageSequence.Iterator(image)]
        require(len(set(digests)) == len(digests) == len(batch) == check["frames"] == check["unique"]
                and digests == check["decoded_sha256"], f"Repeated, missing or changed {kind} frames")
        totals[kind] = len(batch)
    return totals
