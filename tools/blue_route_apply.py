"""Apply one selected BLUE candidate to an editable copy of a native PCB.

Rebuilds the Pulse R2 snapshot without the six original BLUE traces,
two vias and four affected teardrops, then
appends the candidate traces and vias. Never touches the input file.
"""
import argparse
import hashlib
import json
from pathlib import Path

from contest_pins import require

ORIGINAL = {
    "LINE": [
        "ef660400543bf4db", "c2e0a15980ea8f77", "3346c3438e7a7e7f",
        "4b55bf09297c8c6b", "01a26ad00e383ecd", "750c49ba11ed7f8d",
    ],
    "VIA": ["db48d698733da54a", "55240ab9f635b55f"],
    "TEARDROP": [
        "5328ac84e46e49b3", "1aaa2faf771a3325",
        "a3673702e1bf9f64", "761b8095b8f12501",
    ],
}


def apply(pcb, candidate, out, start_ticket=9000):
    require(pcb.is_file(), "Input PCB not found")
    require(not out.exists(), "Use a new output file")
    src = pcb.read_bytes()
    doc = src.decode("utf-8-sig")
    lines = doc.splitlines()
    ids = {i for group in ORIGINAL.values() for i in group}
    removed = []
    kept = []
    for line in lines:
        if not line.strip():
            kept.append(line)
            continue
        head, raw = line.split("||", 1)
        h = json.loads(head)
        if h.get("id") in ids and raw.strip().rstrip("|"):
            removed.append((h["type"], h["id"], json.loads(raw.rstrip("|"))))
            # Omit these unique records. A bare || line is not a valid terminator.
        else:
            kept.append(line)
    require(len(removed) == len(ids), f"Expected {len(ids)} removals, got {len(removed)}")
    require({t for t, _, _ in removed} == set(ORIGINAL), "Unexpected record types removed")

    # The original last record may omit its terminator only while it is last.
    if kept and not kept[-1].endswith("|"):
        kept[-1] += "|"
    ticket = start_ticket
    added = []
    for layer, key in ((1, "top_in"), (2, "bottom"), (1, "top_out")):
        pts = candidate[key]
        for a, b in zip(pts, pts[1:]):
            ident = hashlib.sha256(f"{candidate['net']}{key}{a}{b}".encode()).hexdigest()[:16]
            body = {
                "partitionId": "", "groupId": 0, "netName": candidate["net"],
                "layerId": layer, "startX": a[0], "startY": a[1],
                "endX": b[0], "endY": b[1], "width": candidate["width_mil"],
                "locked": False, "zIndex": -1,
            }
            kept.append(json.dumps({"type": "LINE", "ticket": ticket, "id": ident},
                                   separators=(",", ":")) + "||" +
                        json.dumps(body, separators=(",", ":")) + "|")
            added.append(("LINE", ident, body))
            ticket += 1
    for pt in (candidate["via1"], candidate["via2"]):
        ident = hashlib.sha256(f"{candidate['net']}VIA{pt}".encode()).hexdigest()[:16]
        body = {
            "partitionId": "", "groupId": 0, "netName": candidate["net"],
            "ruleName": "", "centerX": pt[0], "centerY": pt[1],
            "holeDiameter": candidate["hole_mil"], "viaDiameter": candidate["via_diameter_mil"],
            "viaType": "NORMAL", "topSolderExpansion": None,
            "bottomSolderExpansion": None, "locked": False,
            "unusedInnerLayers": [], "propagationDelay": 0,
        }
        kept.append(json.dumps({"type": "VIA", "ticket": ticket, "id": ident},
                               separators=(",", ":")) + "||" +
                    json.dumps(body, separators=(",", ":")) + "|")
        added.append(("VIA", ident, body))
        ticket += 1

    out.write_text("\n".join(kept) + "\n", encoding="utf-8", newline="\n")
    return dict(
        source_sha256=hashlib.sha256(src).hexdigest(),
        output_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),
        removed=[{"type": t, "id": i, "value": v} for t, i, v in removed],
        added=[{"type": t, "id": i, "value": v} for t, i, v in added],
        source_lines=len(lines), output_lines=len(kept),
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pcb", type=Path)
    ap.add_argument("--candidate", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    cand = json.loads(args.candidate.read_text(encoding="utf-8"))
    record = apply(args.pcb, cand, args.out)
    print("removed", len(record["removed"]), "added", len(record["added"]),
          "sha", record["output_sha256"][:16])


if __name__ == "__main__":
    main()
