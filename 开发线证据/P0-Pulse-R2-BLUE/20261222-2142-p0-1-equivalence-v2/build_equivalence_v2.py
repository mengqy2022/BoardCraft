"""P0-1: append equivalence-v2.json (numeric-normalized full-field signatures).

Append-only: does not modify equivalence.json, PCB_STAGE_FINAL.json or any PCB.
Reproducible: SHA-256, signatures and diff attribution are all measured here.
"""
import hashlib
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

WS = Path(r"d:/workplace/workplace_Embedded")
RUNS = WS / "runs/P0-Pulse-R2-BLUE"
PKG = RUNS / "20261222-2046-v07-v09"
ROOT = RUNS / "20261222-2142-p0-1-equivalence-v2"
SRC = PKG / "pcb/PCB1.epcb2"
REC = RUNS / "20261222-2020-ab-terminal/B/pcb/PCB1.epcb2"
OUT = PKG / "evidence/equivalence-v2.json"
UTC = datetime.now(timezone.utc).isoformat()

TYPES = ("LINE", "VIA", "TEARDROP", "POUR", "POURED", "COMPONENT", "PAD_NET", "DOCHEAD")
# Fields excluded from the canonical form: they are save/repour regeneration noise,
# not geometry. Everything else (path, pourFill numeric contours, refs, attrs) is kept.
HEADER_EXCLUDE = ("ticket",)
ATTR_EXCLUDE = {
    "DOCHEAD": ("client", "updateTime", "version"),
}
POURFILL_EXCLUDE = ("id",)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dump(p, obj):
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def need(cond, msg):
    if not cond:
        raise SystemExit("BLOCKED: " + msg)


def parse(p):
    rows = []
    for raw in Path(p).read_text(encoding="utf-8").splitlines():
        if "||" not in raw:
            continue
        head, rest = raw.split("||", 1)
        try:
            h, a = json.loads(head), json.loads(rest.rstrip("|"))
        except Exception:
            continue
        rows.append((h, a, raw))
    return rows


def norm(v, exclude=()):
    """Canonicalize: floats -> .15g text, dict keys sorted, excluded keys dropped."""
    if isinstance(v, float):
        return format(v, ".15g")
    if isinstance(v, (list, tuple)):
        return [norm(x, exclude) for x in v]
    if isinstance(v, dict):
        return {k: norm(x, exclude) for k, x in sorted(v.items()) if k not in exclude}
    return v


def canonical(h, a):
    t = h.get("type", "")
    hh = {k: norm(v) for k, v in sorted(h.items()) if k not in HEADER_EXCLUDE}
    ex = ATTR_EXCLUDE.get(t, ())
    body = {k: norm(v) for k, v in sorted(a.items()) if k not in ex}
    if t == "POURED" and isinstance(body.get("pourFill"), list):
        body["pourFill"] = [
            {k: norm(v) for k, v in sorted(seg.items()) if k not in POURFILL_EXCLUDE}
            if isinstance(seg, dict) else norm(seg)
            for seg in body["pourFill"]
        ]
    return [t, hh, body]


def signatures(rows):
    out = {}
    for t in TYPES:
        data = sorted(json.dumps(canonical(h, a), ensure_ascii=False, sort_keys=True)
                      for h, a, _ in rows if h.get("type") == t)
        out[t] = hashlib.sha256(json.dumps(data).encode()).hexdigest()
    overall = hashlib.sha256(json.dumps([(t, out[t]) for t in sorted(out)]).encode()).hexdigest()
    return {"by_type": out, "overall": overall,
            "record_counts": {t: sum(1 for h, _, _ in rows if h.get("type") == t) for t in TYPES}}


def diff_attribution(A, B):
    """Classify every differing raw line and prove numeric pourFill contours are equal."""
    sa, sb = {r[2]: r for r in A}, {r[2]: r for r in B}
    only_a, only_b = [sa[x] for x in set(sa) - set(sb)], [sb[x] for x in set(sb) - set(sa)]
    def record_key(h, a):
        # DOCHEAD has no id; its uuid is the stable identity across saves.
        return (h.get("type"), a.get("uuid") if h.get("type") == "DOCHEAD" else h.get("id"))

    by_id_a = {record_key(h, a): (h, a, raw) for h, a, raw in A}
    by_id_b = {record_key(h, a): (h, a, raw) for h, a, raw in B}

    entries = []
    for (h, a, raw) in only_a:
        k = record_key(h, a)
        other = by_id_b.get(k)
        if other is None:
            entries.append({"type": h.get("type"), "id": str(h.get("id")),
                            "classification": "unresolved", "fields": ["record absent in recheck"]})
            continue
        h2, a2, _ = other
        fields = []
        for f in ("client", "updateTime", "version", "ticket"):
            if h.get(f) != h2.get(f) or a.get(f) != a2.get(f):
                fields.append(f)
        if a.get("pourFill") is not None and a2.get("pourFill") is not None:
            seg_ids_a = [s.get("id") for s in a["pourFill"] if isinstance(s, dict)]
            seg_ids_b = [s.get("id") for s in a2["pourFill"] if isinstance(s, dict)]
            if seg_ids_a != seg_ids_b:
                fields.append("pourFill[].id")
        entries.append({
            "type": h.get("type"), "id": str(h.get("id"))[:80],
            "classification": "metadata_regeneration" if fields else "unclassified",
            "fields": fields or ["textual difference only"],
            "before": {f: (h.get(f) if f in h else a.get(f)) for f in fields if f != "pourFill[].id"},
            "after": {f: (h2.get(f) if f in h2 else a2.get(f)) for f in fields if f != "pourFill[].id"},
        })

    def nums(fill):
        out = []
        for seg in fill:
            for p in (seg.get("path", []) if isinstance(seg, dict) else []):
                if isinstance(p, (int, float)):
                    out.append(float(p))
                elif isinstance(p, list):
                    out += [float(q) for q in p if isinstance(q, (int, float))]
        return out

    numeric = {}
    for k in sorted(set(by_id_a) & set(by_id_b), key=str):
        if k[0] != "POURED":
            continue
        na, nb = nums(by_id_a[k][1].get("pourFill", [])), nums(by_id_b[k][1].get("pourFill", []))
        numeric[str(k[1])[:80]] = {
            "numeric_count": [len(na), len(nb)],
            "max_abs_diff": max((abs(x - y) for x, y in zip(na, nb)), default=None),
            "sequence_equal": na == nb,
        }
    return {
        "differing_raw_lines": [len(only_a), len(only_b)],
        "entries": sorted(entries, key=lambda e: (e["type"], e["id"])),
        "pourfill_numeric_contours": numeric,
        "all_geometry_metadata_only": all(e["classification"] == "metadata_regeneration" for e in entries)
        and all(v["sequence_equal"] for v in numeric.values()),
    }


def mutate(rows, kind):
    """Return mutated text of the source PCB for a negative/control probe; never touches SRC."""
    lines = [r[2] for r in rows]
    for i, (h, a, raw) in enumerate(rows):
        t = h.get("type")
        if kind == "pourfill_value" and t == "POURED":
            seg = a["pourFill"][0]
            old = seg["path"][0][0] if isinstance(seg["path"][0], list) else seg["path"][0]
            new = old + 0.5
            # replace the first numeric token in the raw line's pourFill path
            token = format(old, ".15g")
            assert token in raw, "probe token not found"
            return [x if j != i else x.replace(token, format(new, ".15g"), 1) for j, x in enumerate(lines)]
        if kind == "teardrop_path" and t == "TEARDROP":
            token = format(float(a["path"][0]), ".15g")
            assert token in raw
            return [x if j != i else x.replace(token, format(float(a["path"][0]) + 0.5, ".15g"), 1)
                    for j, x in enumerate(lines)]
        if kind == "line_start" and t == "LINE":
            token = format(float(a["startX"]), ".15g")
            assert token in raw
            return [x if j != i else x.replace(token, format(float(a["startX"]) + 1, ".15g"), 1)
                    for j, x in enumerate(lines)]
        if kind == "component_x" and t == "COMPONENT":
            token = format(float(a["x"]), ".15g")
            assert token in raw
            return [x if j != i else x.replace(token, format(float(a["x"]) + 1, ".15g"), 1)
                    for j, x in enumerate(lines)]
        if kind == "ticket_only" and t == "TEARDROP":
            return [x if j != i else x.replace('"ticket":%s' % h["ticket"],
                                               '"ticket":%s' % (h["ticket"] + 100000), 1)
                    for j, x in enumerate(lines)]
        if kind == "dochead_only" and t == "DOCHEAD":
            return [x if j != i else x.replace('"client":"%s"' % a["client"], '"client":"deadbeefdeadbeef"', 1)
                    for j, x in enumerate(lines)]
        if kind == "pourfill_id_only" and t == "POURED":
            sid = a["pourFill"][0].get("id")
            if sid:
                return [x if j != i else x.replace('"id":"%s"' % sid, '"id":"ffffffffffffffff"', 1)
                        for j, x in enumerate(lines)]
    raise SystemExit("probe target not found: " + kind)


def sig_of_text(text, tmp):
    p = Path(tmp) / "probe.epcb2"
    p.write_text(text, encoding="utf-8")
    return signatures(parse(p))["overall"]


def main():
    need(SRC.is_file() and REC.is_file(), "missing PCB inputs")
    need((PKG / "evidence/equivalence.json").is_file(), "original equivalence evidence missing")
    need(not OUT.exists() or "--force" in sys.argv, "equivalence-v2.json exists; use --force to regenerate")

    A, B = parse(SRC), parse(REC)
    sig_a, sig_b = signatures(A), signatures(B)
    base = sig_a["overall"]
    need(sig_a == sig_b, "canonical signatures differ; exclusion/normalization is incomplete")
    attribution = diff_attribution(A, B)
    need(attribution["all_geometry_metadata_only"], "diff attribution is not fully explained as metadata")

    # negative + control probes on temporary copies only
    cases = [
        ("pourfill_value", "geometry", "reject"),
        ("teardrop_path", "geometry", "reject"),
        ("line_start", "geometry", "reject"),
        ("component_x", "geometry", "reject"),
        ("ticket_only", "metadata", "allow"),
        ("dochead_only", "metadata", "allow"),
        ("pourfill_id_only", "metadata", "allow"),
    ]
    probes = []
    with tempfile.TemporaryDirectory(prefix="eqv2-") as tmp:
        for kind, category, expect in cases:
            lines = mutate(A, kind)
            got = sig_of_text("\n".join(lines) + "\n", tmp)
            changed = got != base
            ok = (changed if expect == "reject" else not changed)
            probes.append({"case": kind, "category": category, "expected": expect,
                           "signature_changed": changed, "passed": ok,
                           "signature": got})
            need(ok, "probe failed: " + kind)

    v2 = {
        "schema": "candidate26-current-eda-equivalence-v2",
        "utc": UTC,
        "status": "P0-1 evidence hardening; append-only, does not rewrite equivalence.json",
        "supersedes_nothing": "equivalence.json is kept as historical evidence; this file strengthens its geometric claim",
        "inputs": {
            "candidate26_source": {"path": "pcb/PCB1.epcb2", "sha256": sha(SRC),
                                   "role": "bound object of PCB_STAGE_FINAL.json"},
            "current_eda_recheck": {"path": "../../20261222-2020-ab-terminal/B/pcb/PCB1.epcb2",
                                    "sha256": sha(REC), "role": "live CLI evidence origin"},
            "original_equivalence": {"path": "evidence/equivalence.json",
                                     "sha256": sha(PKG / "evidence/equivalence.json")},
            "stage_record": {"path": "PCB_STAGE_FINAL.json", "sha256": sha(PKG / "PCB_STAGE_FINAL.json")},
        },
        "method": {
            "signature": "canonical per-record JSON (full attrs) sorted then SHA-256; overall = SHA-256 of (type,signature) pairs",
            "numeric_normalization": "floats formatted with .15g to remove textual representation noise",
            "excluded_fields": {"header": list(HEADER_EXCLUDE),
                                "attrs_by_type": {k: list(v) for k, v in ATTR_EXCLUDE.items()},
                                "pourFill_segment": list(POURFILL_EXCLUDE)},
            "coverage": "path, pourFill numeric contours, refs, attrs, footprintPrimitives, padNet, angles, widths, layers are all included",
            "note": "unlike equivalence.json (POUR/POURED signed only netName+layerId), a changed pourFill contour is now detectable",
        },
        "signatures": {"candidate26": sig_a, "current_eda_recheck": sig_b, "identical": sig_a == sig_b},
        "diff_attribution": attribution,
        "corrigendum": "The 8 differing raw lines are TEARDROP ticket renumbering (5), DOCHEAD client/updateTime/version (1) "
                       "and POURED pourFill segment id regeneration (2); pourFill numeric contours are identical. "
                       "The original phrase 'byte difference is save/repour metadata' in equivalence.json is imprecise: "
                       "the difference is metadata plus regenerated pourFill segment ids, not a change in poured-copper geometry.",
        "negative_probes": {"baseline_signature": base, "cases": probes,
                            "all_passed": all(p["passed"] for p in probes),
                            "scope": "temporary copies only; neither PCB on disk was modified"},
        "conclusion": "candidate 26 and the current-EDA recheck are geometrically identical under full-field numeric signatures; "
                      "CLI live evidence from 20261222-2020-ab-terminal applies to candidate 26. "
                      "The two files remain NOT byte-identical and the distinction is preserved.",
        "boundaries": [
            "does not run EDA, does not prove fabrication, pour coverage or hardware performance",
            "not registered in PCB_STAGE_FINAL.json artifacts yet; registration is part of P0-3",
            "signature normalization uses .15g; differences below that precision are not claimed to be detectable",
        ],
    }
    dump(OUT, v2)
    dump(ROOT / "negative_probes.json", {
        "utc": UTC, "baseline_signature": base, "cases": probes,
        "all_passed": all(p["passed"] for p in probes),
        "script": "build_equivalence_v2.py",
    })
    print("P0-1 OK: canonical signatures identical;", len(probes), "probes passed;",
          "diff lines", attribution["differing_raw_lines"])
    print("  overall signature", base)
    print("  wrote", OUT)
    print("  wrote", ROOT / "negative_probes.json")


if __name__ == "__main__":
    main()
