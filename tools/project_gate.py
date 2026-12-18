"""Strict, offline design gate. No EDA writes and no hardware release authority."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import sys

from contest_audit import ROOT, checked, review
from contest_pins import (attrs, connected, inventory_pins, load, native, pad_nets,
                          readback, records, require, sha)
from route_rules import validate_plan


def stage_objects(folder, stage, policy):
    ev = folder / "evidence"
    report = load(ev / f"stage-{stage}.json")
    base = ev / "layout" if stage == "layout" else ev
    artifacts = report["artifacts"]

    def artifact(name, expected=None):
        path = (ev / artifacts[name]["path"]).resolve()
        require(path.is_relative_to(folder) and path.is_file(), f"Outside case or missing {name}")
        require(not expected or path == expected.resolve(), f"Different {name} path")
        require(sha(path) == artifacts[name]["sha256"], f"Stale {stage} {name}")
        return path

    src = artifact("pcb")
    inv = load(artifact("classification", base / "inventory.json"))
    require(inv["revision"] == report["revision"] and inv["project"] == report["project"], stage)
    plan = load(artifact("plan", base / "rules.json"))
    require(plan["stage"] == stage and not validate_plan(plan, inv, src), f"Stale {stage} rule routing")
    require(inv["schematic_sha256"] == sha(artifact("schematic")), "Stale schematic")
    gate = load(artifact("gate", base / "gate.json"))
    require(gate["exit_code"] == 0 and gate["pcb_sha256"] == sha(src)
            and gate["project"] == inv["project"], f"Stale {stage} rule gate")
    geom = load(artifact("geometry", base / "geometry.json"))
    _, board, footprints = native(src, "PCB", "FOOTPRINT")
    refs, fps = attrs(board, "Designator"), attrs(board, "Footprint")
    holes = {"NPTH"+p["num"] for p in records(board,"PAD").values() if p["hole"] and not p["plated"]}
    require(len(refs) == len(set(refs.values())) == len(records(board,"COMPONENT")), "Duplicate reference")
    require(set(refs.values()) == {r["ref"] for r in inv["components"]}, "Missing part in inventory")
    for ident, ref in refs.items():
        physical = {(str(p["num"]), pid) for pid,p in records(footprints[fps[ident]],"PAD").items()}
        actual = {(n,pid) for _,i,n,pid in map(json.loads,records(board,"PAD_NET")) if i == ident}
        require(physical == actual and physical, f"{ref} footprint coverage")
    expected = set(refs.values()) | holes
    require(geom["pcb_sha256"] == sha(src) and set(geom["component_measurements"]) == expected
            and set(report["components"]) == expected, "Incomplete geometry coverage")
    require(all(v["tool_gap_mm"] >= .70 and v["edge_mm"] >= .30 for v in geom["component_measurements"].values()),
            "Assembly conflict")
    require(geom["same_net_gap_mm"] and all(v > 0 for v in geom["same_net_gap_mm"].values()),
            "Same-net pad contact")
    require(geom["minimum_pad_gap_mil"][0] >= 6 and len(geom["trial_supply"]) == 7 and
            all(v["direct_trial_gap_mil"] >= 6 and v["length_mm"] <= 3
                for v in geom["trial_supply"].values()), "Bypass or pad clearance")
    power = {p for net in inv["nets"] if net["class"] in {"power","ground"} for p in net["pins"]}
    require(set(report["power_pins"]) == power, f"Incomplete {stage} power return review")
    for category in ("power_pins","components"):
        require(all(item["status"] == "pass" for item in report[category].values()), category)
    sch = load(artifact("sch_drc", base / "schematic.json"))
    pcb = load(artifact("pcb_drc", base / "pcb.json"))
    require(sch["drc"] == [] and load(artifact("names", base / "names.json"))["pass"] is True,
            "Schematic warnings or errors")
    require(readback(sch) == readback(pcb) == pad_nets(board), "Full pin map including NC differs")
    require(connected(readback(sch)) == inventory_pins(inv) == policy["expected_pins"], "Design intent changed")
    _, page, symbols = native(artifact("schematic"), "SCH_PAGE")
    schem_refs = attrs(page, "Designator")
    nc = {v["parentId"] for v in records(page, "ATTR").values()
          if v["key"] == "NO_CONNECT" and v["value"] == "yes"}
    expected_nc = set()
    for ident, symbol in attrs(page,"Symbol").items():
        if ident not in schem_refs:
            continue
        for pid, number in attrs(symbols[symbol],"Pin Number").items():
            if not sch["pins"][schem_refs[ident]]["pins"][number]:
                expected_nc.add(ident+"-"+pid)
    require(nc == expected_nc, "NC markers do not match the unused pins")
    for ident, ref in refs.items():
        require(sch["pins"][ref]["uid"] == pcb["pins"][ref]["uid"] ==
                board["COMPONENT",ident]["attrs"]["Unique ID"], f"UID mismatch {ref}")
    require(report["layer_decision"]["selected_layer_count"] == inv["layers"] == len(geom["layers"]),
            "Layer decision mismatch")
    if stage == "layout":
        require(not any(records(board,t) for t in ("LINE","TEARDROP","VIA","POURED")),
                "Layout is already routed")
        require(all(v["name"] == "Connection Error" for v in pcb["drc"]), "Layout DRC conflict")
    return src, report, geom, board


def complete(folder, policy, recompute=False):
    from zipfile import ZipFile
    folder = folder.resolve()
    ev = folder / "evidence"
    layout, first, before, _ = stage_objects(folder, "layout", policy)
    pcb, final, after, board = stage_objects(folder, "final", policy)
    require(before["positions"] == after["positions"], "Placement or locks changed after layout")
    require(load(folder/"intent.json")["expected_pins"] == policy["expected_pins"], "Unbound pin constraints")
    require(set(load(folder/"bom.json")) == set(attrs(board,"Designator").values()), "BOM reference mismatch")
    require(first["artifacts"]["schematic"]["sha256"] == final["artifacts"]["schematic"]["sha256"],
            "Different schematic between stages")
    require(all(v["status"] == "pass" for v in (final["checks"][k] for k in
            ("PI","SI","EMC","THERMAL","FAB","PCB-V06","PCB-V02","PCB-G06/G08","PCB-R11/R12"))),
            "Required Pulse design checks cannot be waived")
    require(sha(ev/"stage-layout.json") == final["artifacts"]["layout"]["sha256"], "Layout report changed")
    init = load(ev/"first_pass.json")
    pre = ev/"before-teardrops.epcb2"
    require(sha(pre) == init["sha256"], "Stale pre-teardrop source")
    _, raw, _ = native(pre,"PCB")
    for kind in ("LINE","VIA","PAD_NET","POLY","POUR","PAD","COMPONENT"):
        require(records(raw,kind) == records(board,kind), f"Unexpected change during teardrops: {kind}")
    require(not records(raw,"TEARDROP") and records(board,"TEARDROP"), "Teardrop sequence")
    times = [datetime.fromisoformat(x) for x in (first["time"],init["utc"],load(ev/"reopened.json")["time"],final["time"])]
    require(all(a < b for a,b in zip(times,times[1:])), "Review sequence")
    for n in (0,1):
        result = load(ev/f"format{n}.json")
        require(result["ok"] and result["value"]["ok"] and
                result["value"]["summary"]["error"] == result["value"]["summary"]["warning"] == 0,
                f"Native validation {n}")
    copper, cam = load(ev/"copper.json"), load(ev/"cam.json")
    require(sha(pcb) == copper["pcb_sha256"] == cam["pcb_sha256"], "Wrong copper or CAM revision")
    require(not copper["right_angles"] and len(copper["paths"]) ==
            sum(bool(v["padNet"]) for v in records(board,"PAD_NET").values()), "Incomplete physical copper")
    require(set(copper["loops"]) == set(after["trial_supply"]) and all(
        v["ground_via_pair"][1].startswith("fill:2.") for v in copper["loops"].values()), "Return paths")
    archive = (ev / final["artifacts"]["export"]["path"]).resolve()
    require(sha(archive) == cam["zip_sha256"] and cam["teardrops"] == len(records(board,"TEARDROP")),
            "Stale CAM package")
    with ZipFile(archive) as z:
        import hashlib
        require(z.testzip() is None and len(z.namelist()) == len(cam["hashes"]) and
                {f:hashlib.sha256(z.read(f)).hexdigest() for f in z.namelist()} == cam["hashes"],
                "Invalid CAM archive")
    if recompute:
        from pulse_geometry import measure, copper_review, fabrication
        require(measure(layout) == before and measure(pcb) == after, "Assembly replay differs")
        require(copper_review(pcb) == copper, "Copper replay differs")
        require(fabrication(pcb, archive) == cam, "CAM replay differs")
    return dict(assembly_objects=len(after["positions"]), power_pins=len(final["power_pins"]),
                physical_paths=len(copper["paths"]), loops=len(copper["loops"]),
                layout_checks=len(first["checks"]), final_checks=len(final["checks"]),
                recomputed=recompute, cam=archive.name)


def run(folder, recompute=False):
    inv = load(folder/"evidence/inventory.json")
    policy = load(ROOT/"profiles/contest-examples.json").get(inv["project"], {})
    result = review(folder,policy,True)
    result["checks"]["engineering"] = checked(complete,folder,policy,recompute)
    states = {c["status"] for c in result["checks"].values()} | {result["status"]}
    result["status"] = next((s for s in ("failed","blocked","needs_review") if s in states), "ok")
    result["live_eda"] = False
    result["production_release"] = False
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=ROOT/"examples/F_Pulse")
    parser.add_argument("--recompute", action="store_true", help="Replay Pulse geometry using Shapely 2.x")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    result = checked(run,args.folder,args.recompute)
    if args.report:
        args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n", encoding="utf-8")
    print(result.get("project",args.folder),result["status"]," / offline design review")
    for name,row in result.get("checks",{}).items():
        print(f'{name:17s} {row["status"]}',row.get("reason") or row.get("errors") or row.get("issues") or "")
    if result.get("reason"):
        print(result["reason"])
    sys.exit(0 if result["status"]=="ok" else 1)
