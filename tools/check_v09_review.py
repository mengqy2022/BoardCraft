"""Gate the PCB-V09 six-category engineering review against its own evidence.

Does not run EDA, measure geometry, or claim prototype performance, simulation
or compliance results. It verifies the envelope binding (the review must be the
registered ``engineering`` artifact), six-category field completeness, evidence
key resolution and artifact freshness, category-to-checks mapping, numeric
claims reproducible from the archived geometry/copper/Gerber artifacts, and the
open-items / not-applicable / honesty discipline. Pure standard library so the
gate can be replayed by a second party without the geometry toolchain.
"""
import argparse
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

SCHEMA = "pcb-v09-six-categories-v1"
CATEGORIES = ("electrical", "PI", "SI", "EMC", "THERMAL", "FAB")
TEXT_FIELDS = ("name", "objects", "revision", "basis", "method",
               "acceptance", "result", "margin")
LIST_FIELDS = ("checks_keys", "evidence", "open_items")
REQUIRED_FIELDS = TEXT_FIELDS + LIST_FIELDS
REQUIRED_CHECK_KEYS = {"NETLIST", "CONNECTIVITY", "DRC", "PI", "SI",
                       "EMC", "THERMAL", "FAB"}
CHECK_COVERAGE = {"NETLIST", "CONNECTIVITY", "DRC"}
DISCLAIMERS = ("不等于", "不构成", "not a", "does not")
FORBIDDEN_CLAIMS = ("实测通过", "仿真通过", "合规通过", "认证通过",
                    "实测合格", "仿真合格", "合规合格", "样机通过")
OPEN_ITEM_MARKERS = ("未", "待测", "待核", "不构成", "不能")
NA_BASIS_KEYS = {"classification", "design", "equivalence", "review_md", "copper"}
# Numeric claims that must be reproducible from the current archived artifacts.
# Keyed by category; each entry is (label, artifact-key, accessor).
NUMERIC_SOURCES = {
    "electrical": [("named_pins", "pin_check", ("named_pins",)),
                   ("pins", "pin_check", ("pins",)),
                   ("nets", "copper", ("track_length_mm", "__len__"))],
    "PI": [("power_ground_length", "copper", ("track_length_mm", "__sum_power_ground")),
           ("loops", "copper", ("loops", "__len__")),
           ("paths", "copper", ("paths", "__len__"))],
    "SI": [("BLUE", "copper", ("track_length_mm", "BLUE")),
           ("SWCLK", "copper", ("track_length_mm", "SWCLK")),
           ("SWDIO", "copper", ("track_length_mm", "SWDIO")),
           ("TEMP", "copper", ("track_length_mm", "TEMP")),
           ("SCL", "copper", ("track_length_mm", "SCL")),
           ("SDA", "copper", ("track_length_mm", "SDA")),
           ("vias", "copper", ("via_count",)),
           ("right_angles", "copper", ("right_angles", "__len__"))],
    "EMC": [("loops", "copper", ("loops", "__len__")),
            ("gnd_layer_1", "copper", ("gnd_mm2", "1")),
            ("gnd_layer_2", "copper", ("gnd_mm2", "2"))],
    "THERMAL": [("power_ground_length", "copper", ("track_length_mm", "__sum_power_ground"))],
    "FAB": [("min_tool_gap", "geometry", ("__min_tool_gap",)),
            ("min_edge", "geometry", ("__min_edge",)),
            ("min_pad_gap_mil", "geometry", ("minimum_pad_gap_mil", 0)),
            ("teardrops", "copper", ("teardrops",)),
            ("vias", "copper", ("via_count",)),
            ("bottom_lines", "gerber", ("bottom_lines",)),
            ("gerber_track_segments", "gerber", ("gerber_track_segments",)),
            ("gerber_via_flashes", "gerber", ("gerber_via_flashes",)),
            ("drill_via_holes", "gerber", ("drill_via_holes",))],
}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def number_tokens(text):
    """Extract standalone decimal numbers; digits inside words/hex are ignored."""
    return [float(x) for x in re.findall(r"(?<![\w.])-?\d+(?:\.\d+)?", text)]


def has_number(text, value, tol=0.0006):
    return any(abs(n - value) <= tol for n in number_tokens(text))


def resolve(doc, keys):
    value = doc
    for key in keys:
        if key == "__len__":
            value = len(value)
        elif key == "__sum_power_ground":
            value = sum(value[n] for n in ("VBUS", "3V3", "GND"))
        elif key == "__min_tool_gap":
            value = min(v["tool_gap_mm"] for v in value["component_measurements"].values())
        elif key == "__min_edge":
            value = min(v["edge_mm"] for v in value["component_measurements"].values())
        else:
            value = value[key]
    return value


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def validate(review_path, stage_path, *, review=None, stage=None):
    """Return a list of blocking errors (empty means the gate passes).

    ``review`` / ``stage`` allow in-memory overrides so negative probes can
    mutate one field at a time without touching the archived evidence files.
    """
    review_path, stage_path = Path(review_path).resolve(), Path(stage_path).resolve()
    errors = []
    try:
        review = load_json(review_path) if review is None else review
    except (OSError, ValueError) as exc:
        return ["Cannot read V09 review: %s" % exc]
    try:
        stage = load_json(stage_path) if stage is None else stage
    except (OSError, ValueError) as exc:
        return ["Cannot read stage record: %s" % exc]
    if not isinstance(review, dict):
        return ["V09 review must be a JSON object"]
    if not isinstance(stage, dict):
        return ["Stage record must be a JSON object"]

    # --- envelope -------------------------------------------------------
    if review.get("schema") != SCHEMA:
        errors.append("schema must be %s" % SCHEMA)
    rev = review.get("revision")
    if not isinstance(rev, str) or not rev.strip():
        errors.append("missing revision")
    scope = review.get("scope")
    if not isinstance(scope, str) or not scope.strip():
        errors.append("missing scope")
    elif not any(token in scope for token in DISCLAIMERS):
        errors.append("scope must disclaim prototype performance / simulation / compliance")
    utc = review.get("utc")
    try:
        datetime.fromisoformat(str(utc))
    except (ValueError, TypeError):
        errors.append("utc must be an ISO-8601 timestamp")
    pcb_sha = str(review.get("pcb_sha256", ""))
    if not re.fullmatch(r"[0-9a-f]{64}", pcb_sha):
        errors.append("pcb_sha256 must be a 64-char lowercase SHA-256")

    # --- stage artifacts: resolution + freshness ------------------------
    artifacts = stage.get("artifacts")
    if not isinstance(artifacts, dict):
        return errors + ["stage.artifacts must be an object"]
    paths = {}
    for key, value in artifacts.items():
        if not isinstance(value, dict) or not isinstance(value.get("path"), str):
            errors.append("%s: missing artifact path" % key)
            continue
        path = (stage_path.parent / value["path"]).resolve()
        try:
            actual = digest(path)
        except OSError as exc:
            errors.append("%s: cannot read artifact (%s)" % (key, exc))
            continue
        if not isinstance(value.get("sha256"), str) or actual != value["sha256"]:
            errors.append("%s: missing or stale SHA-256" % key)
            continue
        paths[key] = path
    for key in ("pcb", "inventory", "engineering", "geometry", "copper", "gerber"):
        if key not in paths:
            errors.append("Missing verified artifact: %s" % key)
    if paths.get("engineering") != review_path:
        errors.append("V09 review must be the registered engineering artifact")
    if "pcb" in paths and pcb_sha and digest(paths["pcb"]) != pcb_sha:
        errors.append("review.pcb_sha256 does not match the registered pcb artifact")

    # --- numeric sources ------------------------------------------------
    source_docs = {}
    for key in ("pin_check", "geometry", "copper", "gerber"):
        if key in paths:
            try:
                source_docs[key] = load_json(paths[key])
            except (OSError, ValueError) as exc:
                errors.append("Cannot read %s artifact: %s" % (key, exc))
    for key in ("geometry", "copper"):
        doc = source_docs.get(key)
        if isinstance(doc, dict) and doc.get("pcb_sha256") != pcb_sha:
            errors.append("%s artifact is bound to a different PCB SHA-256" % key)
    gerber = source_docs.get("gerber")
    if isinstance(gerber, dict):
        if gerber.get("pass_gate") is not True or gerber.get("failures") or gerber.get("pending"):
            errors.append("gerber artifact is not a clean pass_gate (failures/pending must be empty)")

    # --- categories ------------------------------------------------------
    categories = review.get("categories")
    if not isinstance(categories, dict):
        return errors + ["categories must be an object"]
    if set(categories) != set(CATEGORIES):
        errors.append("categories must be exactly %s; missing=%s extra=%s" % (
            list(CATEGORIES), sorted(set(CATEGORIES) - set(categories)),
            sorted(set(categories) - set(CATEGORIES))))
    checks = stage.get("checks") if isinstance(stage.get("checks"), dict) else {}
    covered = set()
    for name in CATEGORIES:
        cat = categories.get(name)
        if not isinstance(cat, dict):
            continue
        for field in TEXT_FIELDS:
            value = cat.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append("%s: missing or empty %s" % (name, field))
        for field in LIST_FIELDS:
            value = cat.get(field)
            if not isinstance(value, list) or any(not isinstance(v, str) or not v.strip() for v in value):
                errors.append("%s: %s must be a nonempty list of strings" % (name, field))
        for field in ("checks_keys", "evidence", "open_items"):
            value = cat.get(field)
            if isinstance(value, list) and len(set(value)) != len(value):
                errors.append("%s: duplicate entries in %s" % (name, field))
        cat_rev = cat.get("revision")
        if isinstance(rev, str) and isinstance(cat_rev, str) and rev.strip() and rev not in cat_rev:
            errors.append("%s: revision does not match review revision" % name)
        # open-items discipline: six categories must declare unclosed work
        items = cat.get("open_items")
        if isinstance(items, list):
            if not items:
                errors.append("%s: open_items must not be empty (unclosed work must be declared)" % name)
            elif not any(any(m in item for m in OPEN_ITEM_MARKERS) for item in items if isinstance(item, str)):
                errors.append("%s: open_items contains no explicit unclosed item" % name)
        # honesty: no false-pass claims in claims text
        claim_text = " ".join(str(cat.get(f, "")) for f in ("acceptance", "result", "margin"))
        for claim in FORBIDDEN_CLAIMS:
            if claim in claim_text:
                errors.append("%s: forbidden false-pass claim %r" % (name, claim))
        outcome_text = " ".join(str(cat.get(f, "")) for f in ("result", "margin"))
        if name == "THERMAL" and "估算" not in outcome_text:
            errors.append("THERMAL: must state the result is a design estimate, not measured data")
        # evidence resolution
        refs = cat.get("evidence")
        if isinstance(refs, list):
            for key in refs:
                if key not in paths:
                    errors.append("%s: unresolvable evidence key %r" % (name, key))
            if not set(refs) - {"pcb", "inventory"}:
                errors.append("%s: evidence must go beyond source/inventory" % name)
        # checks mapping
        keys = cat.get("checks_keys")
        if isinstance(keys, list):
            if not keys:
                errors.append("%s: checks_keys must not be empty" % name)
            covered.update(keys)
            check_refs = set()
            for key in keys:
                entry = checks.get(key)
                if not isinstance(entry, dict):
                    errors.append("%s: checks_keys references missing check %r" % (name, key))
                    continue
                status = entry.get("status")
                if status == "pass":
                    pass
                elif status == "not_applicable":
                    if not isinstance(entry.get("rationale"), str) or not entry["rationale"].strip():
                        errors.append("%s: not_applicable check %r lacks classification rationale" % (name, key))
                    if not isinstance(entry.get("evidence"), list) or not entry["evidence"]:
                        errors.append("%s: not_applicable check %r lacks classification evidence" % (name, key))
                else:
                    errors.append("%s: check %r is not passed (%r)" % (name, key, status))
                if isinstance(entry.get("evidence"), list):
                    check_refs.update(entry["evidence"])
            if isinstance(refs, list) and not (set(refs) & check_refs):
                errors.append("%s: category evidence does not overlap its checks' evidence" % name)
        # numeric reproducibility
        text = " ".join(str(cat.get(f, "")) for f in ("result", "margin"))
        for label, source, accessor in NUMERIC_SOURCES.get(name, []):
            doc = source_docs.get(source)
            if not isinstance(doc, dict):
                continue
            try:
                value = resolve(doc, accessor)
            except (KeyError, TypeError, ValueError, IndexError) as exc:
                errors.append("%s: cannot recompute %s from %s (%s)" % (name, label, source, exc))
                continue
            if not isinstance(value, (int, float)) or not has_number(text, float(value)):
                errors.append("%s: numeric claim %s=%s not reproducible in result/margin" % (
                    name, label, round(float(value), 6) if isinstance(value, (int, float)) else value))
    if covered != REQUIRED_CHECK_KEYS:
        errors.append("checks_keys coverage mismatch; missing=%s extra=%s" % (
            sorted(REQUIRED_CHECK_KEYS - covered), sorted(covered - REQUIRED_CHECK_KEYS)))
    if "FAB" in categories and isinstance(categories["FAB"], dict):
        if "pass_gate=true" not in str(categories["FAB"].get("result", "")):
            errors.append("FAB: result must record the Gerber pass_gate=true outcome")
    # not-applicable discipline across the whole stage record
    for key, entry in checks.items():
        if isinstance(entry, dict) and entry.get("status") == "not_applicable":
            refs = entry.get("evidence")
            if not isinstance(refs, list) or not (set(refs) & NA_BASIS_KEYS):
                errors.append("check %r is not_applicable without classification basis evidence" % key)
            if not isinstance(entry.get("rationale"), str) or not entry["rationale"].strip():
                errors.append("check %r is not_applicable without rationale" % key)
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review", type=Path, help="The six-category engineering review JSON")
    parser.add_argument("--stage", required=True, type=Path,
                        help="The PCB_STAGE_FINAL.json whose artifacts bind the review")
    parser.add_argument("--json-out", type=Path, help="Optional machine-readable result path")
    args = parser.parse_args()
    errors = validate(args.review, args.stage)
    result = {"tool": "check_v09_review.py", "schema": SCHEMA,
              "review": str(Path(args.review).resolve()),
              "stage": str(Path(args.stage).resolve()),
              "status": "PASS" if not errors else "BLOCKED", "errors": errors,
              "categories": list(CATEGORIES)}
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8", newline="\n")
    if errors:
        print("PCB-V09 review gate BLOCKED:\n- " + "\n- ".join(errors))
        raise SystemExit(1)
    print("PCB-V09 review gate OK: six categories, evidence keys, artifact freshness, "
          "checks mapping, numeric reproducibility and open-item discipline match. "
          "This does not run EDA, measure geometry, or prove prototype/simulation/compliance results.")


if __name__ == "__main__":
    main()
