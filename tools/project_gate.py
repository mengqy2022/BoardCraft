"""Strict, offline design gate for the Pulse R1/R2 cases.

Pulse adapter for the generic ``single_page_gate``: all project independent
evidence checks live there; this module owns only Pulse-specific artifacts
(BOM procurement mapping, R2 local land patterns, teardrop sequence, copper
graph, Gerber CAM archive) and preserves the published ``project_gate`` API.

No EDA writes and no hardware release authority.
"""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

import single_page_gate as spg
from contest_audit import ROOT, checked, review
from contest_pins import attrs, load, native, records, require, sha


def required_paths(stage, project="BoardCraft_F_Pulse"):
    """Pulse artifact map: key -> path relative to evidence/."""
    base = "layout/" if stage == "layout" else ""
    paths = {k: base + v + ".json" for k,v in {
        "inventory":"stage-inventory", "geometry":"geometry", "sch_drc":"schematic",
        "pcb_drc":"pcb", "gate":"gate", "plan":"rules", "classification":"inventory",
        "pins":"pin-check", "names":"names"}.items()}
    paths.update(design="../DESIGN.md", intent="../intent.json", bom="../bom.json",
                 schematic="../BoardCraft_F_Pulse/sch/Main/P1.esch2", pcb="layout/layout.epcb2")
    if stage == "final":
        paths.update(pcb="../BoardCraft_F_Pulse/pcb/PCB1.epcb2", copper="copper.json", cam="cam.json",
                     export="../Pulse_R1_Review.zip", native_rules="native-rules.json", first="first_pass.json",
                     pre_tear="before-teardrops.epcb2", reopened="reopened.json", diff="diff.json",
                     project="../BoardCraft_F_Pulse/BoardCraft_F_Pulse.eprj3", manifest="../gif_frames/manifest.json",
                     gif="gif-check.json", layout="stage-layout.json", format_sch="format0.json",
                     format_pcb="format1.json", pcb_png="pcb.png", sch_png="schematic.png", engineering="../REVIEW.md")
    require(project in {"BoardCraft_F_Pulse","BoardCraft_F_Pulse_R2"}, "Unknown Pulse project")
    if project.endswith("_R2"):
        paths = {k:v.replace("BoardCraft_F_Pulse",project).replace("Pulse_R1_","Pulse_R2_") for k,v in paths.items()}
        if stage=="final":
            paths.update(pour_stage="after-pour.epcb2",pour_result="after-pour.json",patterns="patterns.json")
    return paths


def pulse_spec(project="BoardCraft_F_Pulse"):
    """Build the generic StageSpec contracts for one Pulse revision."""
    waivers = {"PCB-P10", "PCB-L18", "PCB-R18"}
    return spg.CaseSpec(stages={
        "layout": spg.StageSpec(
            "layout", required_paths("layout", project),
            waivers=frozenset(waivers),
            trial_supply_count=7,
            require_layout_unrouted=True),
        "final": spg.StageSpec(
            "final", required_paths("final", project),
            waivers=frozenset(waivers | {"PCB-R14/R17"}),
            trial_supply_count=7),
    })


def verify_parts(bom, sch_file, pcb_file, positions):
    """Compare both embedded device libraries and per-instance overrides against the procurement list."""
    _, page, symbols = native(sch_file, "SCH_PAGE", "DEVICE")
    _, board, parts = native(pcb_file, "PCB", "DEVICE")
    def instances(doc):
        refs = attrs(doc, "Designator")
        require(len(refs) == len(bom) and set(refs.values()) == set(bom), "BOM reference mismatch")
        return {r: (i, {v["key"]:v["value"] for v in records(doc, "ATTR").values()
                       if v["parentId"] == i and v["value"] is not None}) for i,r in refs.items()}
    sch, pcb = instances(page), instances(board)
    identities = set()
    for r, item in bom.items():
        (i, a), (j, b) = sch[r], pcb[r]
        c = board["COMPONENT", j]
        uid = a["Unique ID"]
        require(uid and uid not in identities and uid == c["attrs"]["Unique ID"], f"Physical UID {r}")
        identities.add(uid)
        device = a["Device"]
        require(device == b["Device"] == json.loads(c["attrs"]["DeviceName"])["uuid"], f"Device ID {r}")
        lib = symbols[device]["META","META"]["attributes"]
        require(lib == parts[device]["META","META"]["attributes"], f"Library mismatch {r}")
        for key in ("Symbol","Footprint","Manufacturer Part","Supplier Part","LCSC Purchase Code","Supplier Footprint","Value",
                    "Add into BOM","Convert to PCB"):
            require(a.get(key, lib.get(key)) == b.get(key, lib.get(key)) == lib.get(key), f"Override {r} {key}")
        require(a["Symbol"] == lib["Symbol"] and b["Footprint"] == lib["Footprint"]
                and a["Add into BOM"] == a["Convert to PCB"] == "yes", f"Missing mapping {r}")
        local = sch_file.parents[2].name == "BoardCraft_F_Pulse_R2" and r in {"USB1","LED1","SW1","SW2"}
        code = "LCSC Purchase Code" if local else "Supplier Part"
        if local:
            require(not lib.get("Supplier Part") and lib["Land Pattern Source"].startswith("BoardCraft Pulse R2 / BC_R2_"),
                    f"Unverified local device {r}")
        for field, attr in (("part","Manufacturer Part"), ("lcsc",code), ("footprint","Supplier Footprint")):
            require(item[field] == lib[attr], f"BOM {r} {field}")
        if lib.get("Value"):
            value = re.sub(r"^(\d+)([unk])(\d+)$", r"\1.\3\2", item["value"])
            require(value == lib["Value"].removesuffix("F").removesuffix("Ω"), f"BOM {r} value")
        pos = {k:c[k] for k in ("x","y","angle","layerId","locked")}
        require(positions[r] == dict(pos, footprint=b["Footprint"]) and
                (item["x_mil"],item["y_mil"],item["angle"]) == (c["x"],c["y"],c["angle"]), f"Placement {r}")
    for pad in records(board,"PAD").values():
        require(positions["NPTH"+pad["num"]] == dict(x=pad["centerX"],y=pad["centerY"],locked=pad["locked"])
                and pad["locked"], "Mounting hole changed")


def stage_objects(folder, stage, policy):
    """Generic stage evidence plus Pulse BOM and revision checks."""
    folder = Path(folder).resolve()
    project = load(folder/"evidence/inventory.json")["project"]
    spec = pulse_spec(project).stages[stage]
    src, report, geom, board = spg.verify_stage(
        folder, stage, policy, spec, load=load, sha=sha, require=require)
    schematic = (folder/"evidence"/report["artifacts"]["schematic"]["path"]).resolve()
    verify_parts(load(folder/"bom.json"), schematic, src, geom["positions"])
    if report["project"].endswith("_R2"):
        from pulse_revision import check_revision
        check_revision(folder, src, schematic, stage)
    return src, report, geom, board


def complete(folder, policy, recompute=False):
    """Pulse-specific cross-stage, teardrop, copper and CAM checks."""
    import hashlib
    folder = Path(folder).resolve()
    ev = folder / "evidence"
    spec = pulse_spec(load(ev / "inventory.json")["project"])
    layout, first, before, _ = stage_objects(folder, "layout", policy)
    pcb, final, after, board = stage_objects(folder, "final", policy)
    if spec.check_stage_sequence:
        spg.verify_sequence(folder, first, final, policy, load=load, sha=sha, require=require)
    require(all(v["status"] == "pass" for v in (final["checks"][k] for k in
            ("PI","SI","EMC","THERMAL","FAB","PCB-V06","PCB-V02","PCB-G06/G08","PCB-R11/R12"))),
            "Required Pulse design checks cannot be waived")
    init = load(ev/"first_pass.json")
    pre = ev/"before-teardrops.epcb2"
    require(sha(pre) == init["sha256"], "Stale pre-teardrop source")
    _, raw, _ = native(pre,"PCB")
    for kind in ("LINE","VIA","PAD_NET","POLY","POUR","PAD","COMPONENT"):
        require(records(raw,kind) == records(board,kind), f"Unexpected change during teardrops: {kind}")
    require(not records(raw,"TEARDROP") and records(board,"TEARDROP"), "Teardrop sequence")
    times = [datetime.fromisoformat(x) for x in (first["time"],init["utc"],load(ev/"reopened.json")["time"],final["time"])]
    require(all(a < b for a,b in zip(times,times[1:])), "Review sequence")
    if spec.check_format:
        spg.verify_format(ev, load=load, require=require)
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
        require(z.testzip() is None and len(z.namelist()) == len(cam["hashes"]) and
                {f:hashlib.sha256(z.read(f)).hexdigest() for f in z.namelist()} == cam["hashes"],
                "Invalid CAM archive")
    if recompute:
        from pulse_geometry import measure, copper_review, fabrication
        require(measure(layout) == before and measure(pcb) == after, "Assembly replay differs")
        require(copper_review(pcb) == copper, "Copper replay differs")
        require(fabrication(pcb, archive) == cam, "CAM replay differs")
    return dict(bom_parts=len(records(board,"COMPONENT")), wire_groups=load(ev/"names.json")["wireCount"],
                assembly_objects=len(after["positions"]), power_pins=len(final["power_pins"]),
                physical_paths=len(copper["paths"]), loops=len(copper["loops"]),
                layout_checks=len(first["checks"]), final_checks=len(final["checks"]),
                recomputed=recompute, cam=archive.name)


def run(folder, recompute=False):
    inv = load(folder/"evidence/inventory.json")
    project = inv["project"]
    policy = load(ROOT/"profiles/contest-examples.json").get(
        "BoardCraft_F_Pulse" if project == "BoardCraft_F_Pulse_R2" else project, {})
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
