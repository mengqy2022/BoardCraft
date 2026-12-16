#!/usr/bin/env python3
"""Generate the two SVG line charts embedded in README.md / README_EN.md.

Data sources (real, verifiable inside this repository):
  1. Commit activity  -> `git log` (local, %m-%d, counted per day)
  2. DRC convergence  -> examples/D_0_20mA/README.md, section 4.1 table

Run from anywhere:  python tools/generate_readme_charts.py
Outputs:            assets/commit-activity.svg, assets/drc-convergence.svg

The SVG text is deliberately English-only so a single file serves both the
Chinese and English README. Charts are snapshots: the generation date and
commit count are embedded in the subtitle so they stay honest over time.
"""
from __future__ import annotations

import math
import os
import subprocess
import sys
from collections import Counter
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")

# Source: examples/D_0_20mA/README.md section 4.1 (fourth rework, 2026-12-15)
DRC_STAGES = [
    ("Initial", 205),
    ("Net rebuild", 3),
    ("Cleanup", 2),
    ("Ratline fix", 4),
    ("U6 / GND fix", 0),
]


def git_daily_counts() -> list[tuple[str, int]]:
    out = subprocess.check_output(
        ["git", "-C", ROOT, "log", "--date=format-local:%m-%d", "--pretty=format:%ad"],
        text=True,
    )
    counts = Counter(line.strip() for line in out.splitlines() if line.strip())
    return sorted(counts.items())


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def line_chart(
    points: list[tuple[str, float]],
    *,
    title: str,
    subtitle: str,
    ylabel: str,
    ymax: float,
    ystep: float,
    color: str,
    filename: str,
) -> str:
    w, h = 760, 320
    left, right, top, bottom = 62, 28, 74, 52
    pw, ph = w - left - right, h - top - bottom
    n = len(points)
    xs = [left + i * pw / (n - 1) for i in range(n)]
    ys = [top + ph - (v / ymax) * ph for _, v in points]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">',
        f'<rect width="{w}" height="{h}" fill="#ffffff"/>',
        f'<text x="{left}" y="30" font-family="Segoe UI,Arial,sans-serif" font-size="18" font-weight="600" fill="#1f2328">{esc(title)}</text>',
        f'<text x="{left}" y="52" font-family="Segoe UI,Arial,sans-serif" font-size="12" fill="#57606a">{esc(subtitle)}</text>',
    ]

    # horizontal grid + y labels
    tick = 0.0
    while tick <= ymax + 1e-9:
        y = top + ph - (tick / ymax) * ph
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + pw}" y2="{y:.1f}" stroke="#d8dee4" stroke-width="1"/>')
        parts.append(
            f'<text x="{left - 10}" y="{y + 4:.1f}" text-anchor="end" font-family="Segoe UI,Arial,sans-serif" font-size="11" fill="#57606a">{tick:g}</text>'
        )
        tick += ystep

    # axes
    parts.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + ph}" stroke="#8c959f" stroke-width="1.5"/>')
    parts.append(f'<line x1="{left}" y1="{top + ph}" x2="{left + pw}" y2="{top + ph}" stroke="#8c959f" stroke-width="1.5"/>')
    parts.append(
        f'<text x="{left - 10}" y="{top - 12}" text-anchor="end" font-family="Segoe UI,Arial,sans-serif" font-size="11" fill="#57606a">{esc(ylabel)}</text>'
    )

    # area fill + line
    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    parts.append(f'<polygon points="{left},{top + ph} {poly} {left + pw},{top + ph}" fill="{color}" opacity="0.10"/>')
    parts.append(f'<polyline points="{poly}" fill="none" stroke="{color}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>')

    # points, value labels, x labels.
    # First/last x labels use edge anchoring so long stage names cannot
    # overflow the canvas (e.g. "U6 / GND fix" at the far right).
    for i, ((label, value), x, y) in enumerate(zip(points, xs, ys)):
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="#ffffff" stroke="{color}" stroke-width="2.5"/>')
        parts.append(
            f'<text x="{x:.1f}" y="{y - 13:.1f}" text-anchor="middle" font-family="Segoe UI,Arial,sans-serif" font-size="12" font-weight="600" fill="{color}">{value:g}</text>'
        )
        anchor = "start" if i == 0 else ("end" if i == n - 1 else "middle")
        parts.append(
            f'<text x="{x:.1f}" y="{top + ph + 22:.1f}" text-anchor="{anchor}" font-family="Segoe UI,Arial,sans-serif" font-size="11" fill="#1f2328">{esc(label)}</text>'
        )

    parts.append("</svg>")
    svg = "\n".join(parts)
    path = os.path.join(ASSETS, filename)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)
    return path


def main() -> int:
    os.makedirs(ASSETS, exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")

    commits = git_daily_counts()
    total = sum(v for _, v in commits)
    if not commits:
        print("ERROR: no git commits found", file=sys.stderr)
        return 1

    p1 = line_chart(
        commits,
        title="Development activity",
        subtitle=f"Commits per day, 2026-12-11 - {today}  |  snapshot: {total} commits",
        ylabel="commits",
        ymax=math.ceil(max(v for _, v in commits) * 1.25 / 2) * 2,
        ystep=2,
        color="#0969da",
        filename="commit-activity.svg",
    )

    p2 = line_chart(
        DRC_STAGES,
        title="PCB DRC convergence (example D)",
        subtitle="Full check with connectivity  |  source: examples/D_0_20mA/README.md section 4.1",
        ylabel="violations",
        ymax=250,
        ystep=50,
        color="#1a7f37",
        filename="drc-convergence.svg",
    )

    print(f"OK  {os.path.relpath(p1, ROOT)}  ({os.path.getsize(p1)} bytes, {total} commits)")
    print(f"OK  {os.path.relpath(p2, ROOT)}  ({os.path.getsize(p2)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
