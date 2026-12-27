"""Generic offline gate for a single-page, single-PCB JLCEDA Pro case.

F2 of the BoardCraft capability roadmap.  This module holds only project
independent evidence checks: artifact path/SHA binding, rule routing and gate
consistency, reference/footprint/pad coverage, DRC and pin parity, wire-name
uniqueness, NC markers, UID parity and stage sequencing.

Pulse-specific CAM, copper, teardrop, BOM procurement and R2 revision checks
must live in their own adapter (``tools/project_gate.py``).  This module never
imports ``pulse_geometry``, ``pulse_revision`` or any Pulse archive name.

Callers may inject ``load`` / ``sha`` so an adapter can keep its own test patch
points.  No EDA process is started and no hardware release is claimed here.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
import json
from pathlib import Path
import sys
from typing import Mapping, Optional

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(_ROOT / "tests"))

from contest_pins import (attrs, connected, inventory_pins, native, pad_nets,
                          readback, records)
from route_rules import validate_plan

DEFAULT_LIMITS = {
    "tool_gap_mm": 0.70,
    "edge_mm": 0.30,
    "min_pad_gap_mil": 6,
    "direct_trial_gap_mil": 6,
    "max_bypass_length_mm": 3,
}


@dataclass(frozen=True)
class StageSpec:
    """Artifact contract and configurable thresholds for one evidence stage."""

    stage: str
    artifacts: Mapping[str, str]
    waivers: frozenset[str] = frozenset()
    required_checks: frozenset[str] = frozenset()
    limits: Mapping[str, float] = field(default_factory=lambda: dict(DEFAULT_LIMITS))
    trial_supply_count: Optional[int] = None
    require_layout_unrouted: bool = False


@dataclass(frozen=True)
class CaseSpec:
    """Stage contracts for one single-page, single-PCB case."""

    stages: Mapping[str, StageSpec]
    check_stage_sequence: bool = True
    check_format: bool = True


def verify_stage(folder, stage, policy, spec, *, load, sha, require,
                 check_geometry=True):
    """Verify one stage's generic evidence contract.

    Returns ``(pcb_path, stage_report, geometry_or_None, board_doc)`` so an
    adapter can add its own project-specific assertions on the same objects.
    """
    folder = Path(folder).resolve()
    ev = folder / "evidence"
    report = load(ev / f"stage-{stage}.json")
    artifacts = report["artifacts"]
    paths = spec.artifacts
    missing = sorted(set(paths) - set(artifacts))
    require(not missing, f"Missing {stage} artifacts {missing}")
    resolved = {}
    for key, expected in paths.items():
        meta = artifacts[key]
        path = (ev / meta["path"]).resolve()
        require(path.is_relative_to(folder) and path.is_file(),
                f"Outside case or missing {key}")
        require(path == (ev / Path(expected)).resolve(), f"Different {key} path")
        require(sha(path) == meta["sha256"], f"Stale {stage} {key}")
        resolved[key] = path
    na = set(spec.waivers)
    require(all(v["status"] == ("not_applicable" if k in na else "pass")
                for k, v in report["checks"].items()) and na <= report["checks"].keys(),
            f"Unexpected {stage} waiver")
    for key in spec.required_checks:
        require(key in report["checks"] and report["checks"][key]["status"] == "pass",
                f"Required {stage} check {key}")

    src = resolved["pcb"]
    inv_path = resolved.get("classification", resolved.get("inventory"))
    inv = load(inv_path)
    require(inv["revision"] == report["revision"] and inv["project"] == report["project"],
            f"Stage {stage} revision mismatch")
    plan = load(resolved["plan"])
    require(plan["stage"] == stage and not validate_plan(plan, inv, src),
            f"Stale {stage} rule routing")
    require(inv["schematic_sha256"] == sha(resolved["schematic"]), "Stale schematic")
    gate = load(resolved["gate"])
    require(gate["exit_code"] == 0 and gate["pcb_sha256"] == sha(src)
            and gate["project"] == inv["project"], f"Stale {stage} rule gate")

    _, board, footprints = native(src, "PCB", "FOOTPRINT")
    refs, fps = attrs(board, "Designator"), attrs(board, "Footprint")
    holes = {"NPTH" + p["num"] for p in records(board, "PAD").values()
             if p["hole"] and not p["plated"]}
    require(len(refs) == len(set(refs.values())) == len(records(board, "COMPONENT")),
            "Duplicate reference")
    require(set(refs.values()) == {r["ref"] for r in inv["components"]},
            "Missing part in inventory")
    for ident, ref in refs.items():
        physical = {(str(p["num"]), pid)
                    for pid, p in records(footprints[fps[ident]], "PAD").items()}
        actual = {(n, pid) for _, i, n, pid in map(json.loads, records(board, "PAD_NET"))
                  if i == ident}
        require(physical == actual and physical, f"{ref} footprint coverage")

    geom = None
    expected = set(refs.values()) | holes
    if check_geometry and "geometry" in resolved:
        geom = load(resolved["geometry"])
        require(geom["pcb_sha256"] == sha(src)
                and set(geom["component_measurements"]) == expected
                and set(report["components"]) == expected, "Incomplete geometry coverage")
        limits = spec.limits
        require(all(v["tool_gap_mm"] >= limits["tool_gap_mm"]
                    and v["edge_mm"] >= limits["edge_mm"]
                    for v in geom["component_measurements"].values()), "Assembly conflict")
        require(geom["same_net_gap_mm"]
                and all(v > 0 for v in geom["same_net_gap_mm"].values()),
                "Same-net pad contact")
        require(geom["minimum_pad_gap_mil"][0] >= limits["min_pad_gap_mil"],
                "Bypass or pad clearance")
        if spec.trial_supply_count is not None:
            require(len(geom["trial_supply"]) == spec.trial_supply_count
                    and all(v["direct_trial_gap_mil"] >= limits["direct_trial_gap_mil"]
                            and v["length_mm"] <= limits["max_bypass_length_mm"]
                            for v in geom["trial_supply"].values()),
                    "Bypass or pad clearance")

    power = {p for net in inv["nets"] if net["class"] in {"power", "ground"}
             for p in net["pins"]}
    require(set(report["power_pins"]) == power,
            f"Incomplete {stage} power return review")
    for category in ("power_pins", "components"):
        require(all(item["status"] == "pass" for item in report[category].values()),
                category)

    sch = load(resolved["sch_drc"])
    pcb = load(resolved["pcb_drc"])
    require(sch["drc"] == [], "Schematic warnings or errors")
    require(readback(sch) == readback(pcb) == pad_nets(board),
            "Full pin map including NC differs")
    require(connected(readback(sch)) == inventory_pins(inv) == policy["expected_pins"],
            "Design intent changed")
    _, page, symbols = native(resolved["schematic"], "SCH_PAGE")
    if "names" in resolved:
        names = load(resolved["names"])
        wires = records(page, "WIRE")
        labels = [v for v in records(page, "ATTR").values()
                  if v["key"] == "NET" and v["parentId"] in wires]
        require(names["pass"] is True and names["wireCount"] == len(wires)
                and names["nameCountDistribution"] == {"1": len(wires)}
                and names["badWires"] == []
                and names["drcTotal"] == names["onenetname"] == 0
                and Counter(v["parentId"] for v in labels) == Counter(wires.keys())
                and {v["value"] for v in labels} == set(policy["expected_pins"].values()),
                "Wire naming mismatch")
    schem_refs = attrs(page, "Designator")
    nc = {v["parentId"] for v in records(page, "ATTR").values()
          if v["key"] == "NO_CONNECT" and v["value"] == "yes"}
    expected_nc = set()
    for ident, symbol in attrs(page, "Symbol").items():
        if ident not in schem_refs:
            continue
        for pid, number in attrs(symbols[symbol], "Pin Number").items():
            if not sch["pins"][schem_refs[ident]]["pins"][number]:
                expected_nc.add(ident + "-" + pid)
    require(nc == expected_nc, "NC markers do not match the unused pins")
    for ident, ref in refs.items():
        require(sch["pins"][ref]["uid"] == pcb["pins"][ref]["uid"]
                == board["COMPONENT", ident]["attrs"]["Unique ID"],
                f"UID mismatch {ref}")
    layers = report["layer_decision"]["selected_layer_count"]
    require(layers == inv["layers"] and (geom is None or layers == len(geom["layers"])),
            "Layer decision mismatch")
    if spec.require_layout_unrouted:
        require(not any(records(board, t) for t in ("LINE", "TEARDROP", "VIA", "POURED")),
                "Layout is already routed")
        require(all(v["name"] == "Connection Error" for v in pcb["drc"]),
                "Layout DRC conflict")
    return src, report, geom, board


def verify_sequence(folder, layout_report, final_report, policy, *, load, sha, require):
    """Generic cross-stage invariants: placement, intent, schematic and ordering."""
    ev = Path(folder).resolve() / "evidence"
    before = load(ev / "layout/geometry.json")
    after = load(ev / "geometry.json")
    require(before["positions"] == after["positions"],
            "Placement or locks changed after layout")
    require(load(folder / "intent.json")["expected_pins"] == policy["expected_pins"],
            "Unbound pin constraints")
    require(layout_report["artifacts"]["schematic"]["sha256"]
            == final_report["artifacts"]["schematic"]["sha256"],
            "Different schematic between stages")
    require(sha(ev / "stage-layout.json")
            == final_report["artifacts"]["layout"]["sha256"], "Layout report changed")
    times = [datetime.fromisoformat(x) for x in
             (layout_report["time"], final_report["time"])]
    require(all(a < b for a, b in zip(times, times[1:])), "Review sequence")


def verify_format(ev, *, load, require):
    """Native CLI format check records (offline replay of saved envelopes)."""
    for n in (0, 1):
        result = load(Path(ev) / f"format{n}.json")
        require(result["ok"] and result["value"]["ok"]
                and result["value"]["summary"]["error"]
                == result["value"]["summary"]["warning"] == 0,
                f"Native validation {n}")
