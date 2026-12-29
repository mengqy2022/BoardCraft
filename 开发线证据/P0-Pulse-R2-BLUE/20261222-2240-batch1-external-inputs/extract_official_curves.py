"""Extract Samsung weblib embedded per-point MLCC curve data (batch 1 / input 6).

Read-only with respect to the product: parses two already-downloaded official
weblib datasheet pages, extracts the embedded `datasheetData` array, and writes
a self-contained, replayable evidence file with source SHA-256, measurement
conditions, point counts and linear interpolations at the rails of interest.

This is a *design reference* data sheet from the manufacturer's web library. It
does NOT constitute a supplier-signed confirmation, a physical sample, an
electrical measurement, or a production release.
"""
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROBES = HERE / "probes"
OUT = HERE / "c1b_official_curves.json"

PAGES = [
    {
        "part": "CL21A475KAQNNNE",
        "family": "CL21A475KAQNNN",
        "rail_v": 5.25,
        "file": "samsung_weblib_CL21A475KAQNNN.html",
        "url": "https://weblib.samsungsem.com/cn/mlcc/mlcc-ec-data-sheet.do?partNumber=CL21A475KAQNNN",
    },
    {
        "part": "CL21A106KAYNNNE",
        "family": "CL21A106KAYNNN",
        "rail_v": 3.37,
        "file": "samsung_weblib_CL21A106KAYNNN.html",
        "url": "https://weblib.samsungsem.com/cn/mlcc/mlcc-ec-data-sheet.do?partNumber=CL21A106KAYNNN",
    },
]
RAILS = (5.25, 3.37)


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def parse_page(page):
    p = PROBES / page["file"]
    text = p.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"var\s+datasheetData\s*=\s*", text)
    if not m:
        raise RuntimeError(f"datasheetData not found in {p.name}")
    arr, _ = json.JSONDecoder().raw_decode(text[m.end():])
    if not isinstance(arr, list):
        raise RuntimeError("datasheetData is not a list")
    return p, arr


def points(chart):
    out = [(float(d["x"]), float(d["y"])) for d in chart.get("data", [])]
    return sorted(out, key=lambda t: t[0])


def interp(pts, x):
    if not pts:
        return None
    if x <= pts[0][0]:
        return pts[0][1]
    if x >= pts[-1][0]:
        return pts[-1][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            if x1 == x0:
                return y0
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return None


def summarize(arr, family, rail_v):
    graphs = []
    for g in arr:
        gt = g.get("graphType")
        for sel in g.get("selectPartsList", []):
            for ch in sel.get("chartList", []):
                pts = points(ch)
                if not pts:
                    continue
                rec = {
                    "graphType": gt,
                    "graphSubType": ch.get("graphSubType"),
                    "asixYOption": ch.get("asixYOption"),
                    "partsName": sel.get("partsName"),
                    "conditions": {
                        "vdc": sel.get("vdc"), "adc": sel.get("adc"),
                        "degC": sel.get("degC"), "dsDcFre": sel.get("dsDcFre"),
                        "dsDcSign": sel.get("dsDcSign"),
                        "dsTccFre": sel.get("dsTccFre"),
                        "dsTccSign": sel.get("dsTccSign"),
                        "tccType": sel.get("tccType"),
                    },
                    "point_count": len(pts),
                    "x_range": [pts[0][0], pts[-1][0]],
                    "y_range": [min(y for _, y in pts), max(y for _, y in pts)],
                }
                if gt == "DCBias":
                    rec["delta_c_pct_at_rails"] = {
                        str(v): interp(pts, v) for v in RAILS
                    }
                    rec["delta_c_pct_at_own_rail"] = interp(pts, rail_v)
                graphs.append(rec)
    return graphs


def main():
    result = {
        "schema": "batch1-official-mlcc-curves-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "purpose": "P1-1 batch 1 / input 6: manufacturer per-point DC Bias / TCC curves for the two exact BOM part families",
        "disclaimer": (
            "Manufacturer web-library typical data for design reference only; "
            "family-level (not individual packaging-code) series; no aging per-point series, "
            "no supplier-signed attestation, no physical sample, no measurement and no production release. "
            "Must not be used to fill effective_uf in preflight.json, and must not be used to close "
            "measurement / physical_sample / supplier_confirmation criteria."
        ),
        "method": "curl --ssl-no-revoke of official weblib datasheet pages; parse embedded var datasheetData = [...] via json.JSONDecoder.raw_decode; linear interpolation",
        "pages": [],
        "interpolations": [],
        "caveats": [
            "graph data is keyed by family (e.g. CL21A106KAYNNN) while BOM uses exact packaging code (e.g. CL21A106KAYNNNE); official page lists the exact code under the family",
            "DC Bias and TCC per-point series present; no separate aging per-point series found on the pages",
            "web-library page states typical data only, subject to change, and directs questions to sales/AE",
            "values are DeltaC (%) at 1 kHz / 1 Vrms / 25 degC per embedded conditions, not absolute capacitance",
        ],
    }
    for page in PAGES:
        p, arr = parse_page(page)
        graphs = summarize(arr, page["family"], page["rail_v"])
        result["pages"].append({
            "part": page["part"], "family": page["family"], "url": page["url"],
            "source_file": "probes/" + p.name, "source_sha256": digest(p),
            "source_bytes": p.stat().st_size,
            "graph_types": sorted({g["graphType"] for g in graphs}),
            "series": graphs,
        })
        for g in graphs:
            if g["graphType"] == "DCBias":
                result["interpolations"].append({
                    "part": page["part"], "family": page["family"],
                    "own_rail_v": page["rail_v"],
                    "delta_c_pct_at_own_rail": g["delta_c_pct_at_own_rail"],
                    "delta_c_pct_at_rails": g["delta_c_pct_at_rails"],
                    "point_count": g["point_count"], "x_range": g["x_range"],
                })
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", OUT.name, digest(OUT))
    for i in result["interpolations"]:
        print(" ", i["part"], "DCBias points", i["point_count"], "x", i["x_range"],
              "own rail", i["own_rail_v"], "V ->", i["delta_c_pct_at_own_rail"])
    for p in result["pages"]:
        print(" ", p["part"], "graph types", p["graph_types"], "sha", p["source_sha256"][:12])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
