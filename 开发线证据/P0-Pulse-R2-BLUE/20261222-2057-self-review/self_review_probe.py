"""Independent read-only recheck of the 2046-v07-v09 evidence package.

Does NOT import build_v07_v09.py. Parses epcb2 records directly, recomputes
full-field signatures, verifies every recorded hash and the quoted numbers.
"""
import hashlib
import json
import sys
from pathlib import Path

WS = Path(r"d:/workplace/workplace_Embedded")
RUNS = WS / "runs/P0-Pulse-R2-BLUE"
PKG = RUNS / "20261222-2046-v07-v09"
AB = RUNS / "20261222-2020-ab-terminal"
SRC = PKG / "pcb/PCB1.epcb2"
REC = AB / "B/pcb/PCB1.epcb2"

sys.path.insert(0, str(WS / "contest/BoardCraft/tools"))
from pulse_geometry import measure, copper_review  # noqa: E402

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("OK   " if ok else "FAIL ") + name + (" | " + str(detail) if detail else ""))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def parse_epcb2(p):
    """Independent line parser: '<header>||<attrs>|' -> (type, attrs dict)."""
    out = []
    for raw in Path(p).read_text(encoding="utf-8").splitlines():
        if "||" not in raw:
            continue
        head, rest = raw.split("||", 1)
        rest = rest.rstrip("|")
        try:
            h = json.loads(head)
            a = json.loads(rest)
        except Exception:
            continue
        out.append((h.get("type", ""), a, h, raw))
    return out


def signature(rows, fields=None):
    """Selected-field signature matches the published algorithm; None = stronger full-field."""
    if fields is None:
        vals = [json.dumps(a, sort_keys=True, ensure_ascii=False) for _, a, _, _ in rows]
        return hashlib.sha256(json.dumps(sorted(vals)).encode()).hexdigest()
    data = sorted([[str(a.get(f, "")) for f in fields] for _, a, _, _ in rows])
    return hashlib.sha256(json.dumps(data).encode()).hexdigest()


def by_type(rows, t):
    return [r for r in rows if r[0] == t]


# ---------------------------------------------------------------- 1. hashes recorded in artifacts
stage = json.loads((PKG / "PCB_STAGE_FINAL.json").read_text(encoding="utf-8"))
arts = stage["artifacts"]
bad = []
for k, v in arts.items():
    p = PKG / v["path"]
    if not p.is_file():
        bad.append((k, "missing"))
    elif sha(p) != v["sha256"]:
        bad.append((k, "sha mismatch"))
check("25 artifacts path+SHA reproducible", len(arts) == 25 and not bad, bad or f"{len(arts)} artifacts")

# ---------------------------------------------------------------- 2. CLI capture index
cli = json.loads((PKG / "evidence/cli-evidence.json").read_text(encoding="utf-8"))
bad = []
for k, v in cli["files"].items():
    p = PKG / v["path"]
    if not p.is_file():
        bad.append((k, "missing"))
    elif sha(p) != v["sha256"] or p.stat().st_size != v["bytes"]:
        bad.append((k, "sha/size mismatch"))
check("CLI capture index SHA+bytes", not bad, bad or f"{len(cli['files'])} files")

# ---------------------------------------------------------------- 3. equivalence, weak vs full signature
eq = json.loads((PKG / "evidence/equivalence.json").read_text(encoding="utf-8"))
A, B = parse_epcb2(SRC), parse_epcb2(REC)
check("candidate26 source SHA", sha(SRC) == eq["candidate26_source"]["sha256"])
check("current-EDA recheck SHA", sha(REC) == eq["current_eda_recheck"]["sha256"])
check("two files NOT byte-identical", sha(SRC) != sha(REC))

FIELDS = {
    "LINE": ("netName", "layerId", "startX", "startY", "endX", "endY", "width"),
    "VIA": ("netName", "centerX", "centerY", "viaDiameter", "holeDiameter"),
    "TEARDROP": ("netName", "layerId", "x", "y"),
    "POUR": ("netName", "layerId"),
    "POURED": ("netName", "layerId"),
    "COMPONENT": ("x", "y", "angle", "layerId"),
    "PAD_NET": ("padNet",),
}
weak_a = {t: signature(by_type(A, t), f) for t, f in FIELDS.items()}
weak_b = {t: signature(by_type(B, t), f) for t, f in FIELDS.items()}
for side, s in (("candidate26", weak_a), ("current_eda_recheck", weak_b)):
    check("published weak signature reproducible: " + side,
          s == eq["geometry_signatures"][side], "" if s == eq["geometry_signatures"][side] else s)

full_a = {t: signature(by_type(A, t)) for t in FIELDS}
full_b = {t: signature(by_type(B, t)) for t in FIELDS}
full_diff = [t for t in FIELDS if full_a[t] != full_b[t]]
check("FULL-field geometry signatures identical", not full_diff, "differing: " + str(full_diff))

types_a = {t: len(by_type(A, t)) for t in set(r[0] for r in A)}
types_b = {t: len(by_type(B, t)) for t in set(r[0] for r in B)}
check("record type histogram identical", types_a == types_b,
      "" if types_a == types_b else str({k: (types_a.get(k), types_b.get(k)) for k in set(types_a) | set(types_b) if types_a.get(k) != types_b.get(k)}))

sa, sb = set(r[3] for r in A), set(r[3] for r in B)
only_a, only_b = sa - sb, sb - sa
print("     diff lines: candidate-only", len(only_a), "recheck-only", len(only_b))
for line in list(only_a)[:6]:
    print("       A>", line[:220])
for line in list(only_b)[:6]:
    print("       B>", line[:220])

# ---------------------------------------------------------------- 4. recompute reports
g, c = measure(SRC), copper_review(SRC)
g2, c2 = measure(REC), copper_review(REC)
check("measure on bound PCB == published geometry.json",
      {k: v for k, v in g.items() if k != "pcb_sha256"} ==
      {k: v for k, v in json.loads((PKG / "evidence/geometry.json").read_text(encoding="utf-8")).items() if k != "pcb_sha256"})
check("copper_review on bound PCB == published copper.json",
      {k: v for k, v in c.items() if k != "pcb_sha256"} ==
      {k: v for k, v in json.loads((PKG / "evidence/copper.json").read_text(encoding="utf-8")).items() if k != "pcb_sha256"})
check("equivalence claim: recomputed reports identical except digest",
      eq["recomputed_reports_identical_except_digest"] ==
      {"geometry": {k: v for k, v in g.items() if k != "pcb_sha256"} == {k: v for k, v in g2.items() if k != "pcb_sha256"},
       "copper": {k: v for k, v in c.items() if k != "pcb_sha256"} == {k: v for k, v in c2.items() if k != "pcb_sha256"}})

# ---------------------------------------------------------------- 5. quoted numbers
v = json.loads((PKG / "verdict.json").read_text(encoding="utf-8"))
er = json.loads((PKG / "evidence/engineering-review.json").read_text(encoding="utf-8"))
power_mm = round(sum(c["track_length_mm"][n] for n in ("VBUS", "3V3", "GND")), 3)
rho, width_mm, um, current_ma = 2.1e-8, 0.254, 35, 100
drop = round(rho * 1e9 * power_mm / (width_mm * um) * current_ma / 1000, 2)
check("power trace length 235.208 mm recomputed", power_mm == 235.208 == v["recomputed"]["power_trace_mm"], power_mm)
check("supply drop 55.56 mV recomputed", drop == 55.56 == v["recomputed"]["supply_drop_mv"], drop)
check("PI total 81.36 mV and 18.64 mV margin", "81.36 mV" in er["categories"]["PI"]["result"] and "18.64 mV" in er["categories"]["PI"]["margin"])
check("BLUE 14.142 mm vs baseline 14.320985", "14.142 mm" in er["categories"]["SI"]["result"] and "14.320985" in er["categories"]["SI"]["result"])
blue = round(c["track_length_mm"]["BLUE"], 6)
check("BLUE length from copper_review", str(blue) in er["categories"]["SI"]["result"] or abs(blue - 14.142) < 0.01, blue)
check("55 teardrops / 48 vias / 7 loops / 117 paths",
      (v["recomputed"]["teardrops"], v["recomputed"]["vias"], v["recomputed"]["loops"], v["recomputed"]["copper_paths"]) ==
      (c["teardrops"], c["via_count"], len(c["loops"]), len(c["paths"])))
geo = json.loads((PKG / "evidence/geometry.json").read_text(encoding="utf-8"))
cm = geo["component_measurements"]
min_tool = round(min(x["tool_gap_mm"] for x in cm.values()), 4)
min_edge = round(min(x["edge_mm"] for x in cm.values()), 4)
check("FAB min tool gap 0.7797 / edge 0.5588 mm",
      (min_tool, min_edge) == (0.7797, 0.5588) and "0.7797 mm" in er["categories"]["FAB"]["result"] and "0.5588 mm" in er["categories"]["FAB"]["result"],
      (min_tool, min_edge))
check("FAB independent pad gap 9.044 mil quoted", "9.044 mil" in er["categories"]["FAB"]["result"],
      min(geo["same_net_gap_mm"].values()) if isinstance(geo.get("same_net_gap_mm"), dict) else "")

# ---------------------------------------------------------------- 6. stage coverage
check("25 checks / 40 components / 67 power_pins",
      (len(stage["checks"]), len(stage["components"]), len(stage["power_pins"])) == (25, 40, 67))
missing = [(section, k, e) for section in ("checks", "components", "power_pins")
           for k, rec in stage[section].items() for e in rec.get("evidence", []) if e not in arts]
check("every evidence key resolves to an artifact", not missing, missing[:5])
check("artifacts.pcb == --pcb bound file", sha(PKG / arts["pcb"]["path"]) == sha(SRC))
check("stage == final", stage.get("stage") == "final")

# ---------------------------------------------------------------- 7. verdict honesty
check("verdict scope limited to coverage/hash", "only" in v["scope"] and "coverage" in v["scope"])
check("verdict lists independent review as open", any("独立复核" in x for x in v["open_items"]))
check("verdict admits non-byte-identical pair", any("字节" in x for x in v["boundaries"]))

ok = sum(1 for _, x, _ in results if x)
print("\nSELF-REVIEW PROBE:", ok, "/", len(results), "checks passed")
print(json.dumps({"passed": ok, "total": len(results), "failures": [n for n, x, _ in results if not x]}, ensure_ascii=False))
