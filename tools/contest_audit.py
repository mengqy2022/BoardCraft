"""Read-only BoardCraft contest preflight and saved CLI evidence review."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from zipfile import BadZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from check_pcb_stage import validate
from route_rules import select, validate_plan
from contest_pins import (cli_netlist, connected, inventory_pins, load, native, native_names,
                          readback, records, require, semantics, sha)
from contest_evidence import compare_pins, gif_evidence, reopen, track_class

INPUT_ERRORS = (ValueError, TypeError, KeyError, OSError, AttributeError,
                IndexError, StopIteration, ImportError, BadZipFile)


def checked(fn, *args):
    try:
        info = fn(*args)
        if info.get("errors"):
            state = "failed"
        elif info.get("review"):
            state = "needs_review"
        else:
            state = "ok"
        return {"status": state, **info}
    except INPUT_ERRORS as exc:
        return {"status": "blocked", "reason": f"{type(exc).__name__} {exc}"}


def route(inv, pcb_path):
    plan = select(inv, "final")
    errors = validate_plan(plan, inv, pcb_path)
    return {"modules": list(plan["modules"]), "reference_sha256": plan["reference_sha256"],
            "inventory_sha256": plan["inventory_sha256"], "review": errors}


def stage_audit(ev, inv, paths, board, stage, supply_pins=()):
    report_path = ev / f"stage-{stage}.json"
    doc = load(report_path)
    require(doc["project"] == inv["project"], f"Wrong {stage} project")
    source = (ev / doc["artifacts"]["pcb"]["path"]).resolve()
    for artifact in doc["artifacts"].values():
        require((ev / artifact["path"]).resolve().is_relative_to(ev.parent),
                "Artifact outside case folder")
    if stage == "layout":
        require(sha(source) != sha(paths["pcb_sha256"]), "No independent pre-routing PCB snapshot")
    else:
        require(doc["revision"] == inv["revision"], "Stale final revision")
        require(source == paths["pcb_sha256"], "Wrong final PCB")
        for key, path in {"schematic": paths["sch_sha256"], "sch_drc": ev / "schematic.json",
                          "pcb_drc": ev / "pcb.json", "reopened": ev / "reopened.json"}.items():
            require((ev / doc["artifacts"][key]["path"]).resolve() == path, f"Wrong {key} evidence")
        stage_inv = load(ev / doc["artifacts"]["inventory"]["path"])
        refs = {c["ref"] for c in inv["components"]}
        # Standalone unplated mounting holes are extra mechanical review objects.
        hole_count = sum(1 for p in records(board, "PAD").values()
                         if p.get("hole") and p.get("plated") is False)
        holes = {f"NPTH{n + 1}" for n in range(hole_count)}
        require(set(stage_inv["components"]) == refs | holes,
                "Incomplete stage component inventory")
    issues = validate(report_path, source, stage)
    if stage == "final":
        missing = set(supply_pins) - set(stage_inv["power_pins"])
        if missing:
            issues.append(f"Supply pins absent from stage inventory {sorted(missing)}")
    return {"status": "blocked" if issues else "ok", "issue_count": len(issues),
            "issues": issues, "report_sha256": sha(report_path)}


def gate(ev, inv):
    data = load(ev / "gate.json")
    require(data["exit_code"] == 0 and data["project"] == inv["project"]
            and data["pcb_sha256"] == inv["source_sha256"]
            and data["time"] and data["command"], "Missing or stale rule gate")
    return {"recorded": data["time"], "scope": "archived rule gate only"}


def classes(policy, ev, board, inv):
    specs = policy.get("track_classes", [])
    observed = load(ev / "native-rules.json")
    if not specs:
        if observed["classes"]:
            return {"review": ["Native classes present without expected Track profile"]}
        return {"status": "not_specified"}
    return {"checked": [track_class(spec, observed, board, inv) for spec in specs]}


def unique_file(folder, pattern):
    paths = list(folder.rglob(pattern))
    require(len(paths) == 1, f"Expected one {pattern} in {folder.name}")
    path = paths[0].resolve()
    require(path.is_relative_to(folder), f"Source outside project {path.name}")
    return path


def review(root, policy, gif):
    root = root.resolve()
    ev = root / "evidence"
    inv = load(ev / "inventory.json")
    project = inv["project"]
    folder = (root / project).resolve()
    require(folder.parent == root and folder.is_dir(), "Project folder missing or outside case")
    paths = {key: unique_file(folder, pattern) for key, pattern in
             [("project", "*.eprj3"), ("sch_sha256", "*.esch2"), ("pcb_sha256", "*.epcb2")]}
    header = load(paths["project"])
    page_id, page, library = native(paths["sch_sha256"], "SCH_PAGE")
    board_id, board, _ = native(paths["pcb_sha256"], "PCB")
    require(header["name"] == project and page_id in header["profile"]["sheets"]
            and board_id in header["profile"]["pcbs"], "Project or document identity mismatch")
    sch, pcb = load(ev / "schematic.json"), load(ev / "pcb.json")

    def pins():
        return semantics(native_names(page, library, sch["pins"], board), readback(sch), inv, policy)

    roles = checked(pins)
    checks = {
        "routing": checked(route, inv, paths["pcb_sha256"]),
        "pin_roles": roles,
        "pin_parity": checked(compare_pins, inv, sch, pcb, board),
        "reopened": checked(reopen, paths, inv, sch, pcb, page, board, ev),
        "track_classes": checked(classes, policy, ev, board, inv),
        "gif": checked(gif_evidence, root, ev, page, board) if gif else {"status": "not_requested"},
        "rule_gate": checked(gate, ev, inv),
        "layout": checked(stage_audit, ev, inv, paths, board, "layout"),
        "final": checked(stage_audit, ev, inv, paths, board, "final", roles.get("supply_pins", [])),
    }
    states = {c["status"] for c in checks.values()}
    state = next((s for s in ("failed", "blocked", "needs_review") if s in states), "ok")
    if state == "ok" and checks["reopened"].get("schematic_warnings"):
        state = "needs_review"
    return {"project": project, "revision": inv["revision"], "status": state, "checks": checks,
            "sources": {p.name: sha(p) for p in paths.values()},
            "policy": policy, "scope": "offline evidence only"}


def preflight(netlist, inventory, policy):
    inv = load(inventory)
    names, nets = cli_netlist(load(netlist))
    plan = select(inv, "schematic")
    result = semantics(names, nets, inv, policy)
    result["review"].extend(plan["unresolved"])
    if inv.get("netlist_sha256", inv["source_sha256"]) != sha(netlist):
        result["review"].append("UNBOUND_OR_STALE_NETLIST")
    refs = {p.rsplit(".", 1)[0] for p in names}
    missing = {c["ref"] for c in inv["components"]} ^ refs
    if missing:
        result["review"].append(f"COMPONENT_COVERAGE {sorted(missing)}")
    if all("pins" in n for n in inv["nets"]):
        if inventory_pins(inv) != connected(nets):
            result["review"].append("INVENTORY_PIN_MISMATCH")
    return {**result, "project": inv["project"], "netlist_sha256": sha(netlist),
            "reference_sha256": plan["reference_sha256"], "policy": policy,
            "inventory_sha256": sha(inventory), "scope": "pin roles only"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    pins = modes.add_parser("pins", help="Screen a CLI netlist before layout")
    pins.add_argument("netlist", type=Path)
    pins.add_argument("inventory", type=Path)
    pins.add_argument("--policy", type=Path)
    case = modes.add_parser("review", help="Reconcile a saved single-page case folder")
    case.add_argument("folder", type=Path)
    case.add_argument("--policy", type=Path)
    case.add_argument("--gif", action="store_true")
    examples = modes.add_parser("examples", help="Review all six contest snapshots with GIF checks")
    for mode in (pins, case, examples):
        mode.add_argument("--report", type=Path, help="Write a new UTF-8 JSON file and print a short summary")
    args = parser.parse_args()
    version = load(ROOT / "provenance.json")
    profiles = load(ROOT / "profiles/contest-examples.json")

    def run(folder, gif):
        project = load(folder / "evidence/inventory.json")["project"]
        custom = getattr(args, "policy", None)
        policy = load(custom) if custom else profiles.get("BoardCraft_F_Pulse" if project=="BoardCraft_F_Pulse_R2" else project, {})
        return review(folder, policy, gif)

    if args.mode == "pins":
        items = [checked(lambda: preflight(args.netlist, args.inventory,
                                            load(args.policy) if args.policy else {}))]
    elif args.mode == "review":
        items = [checked(run, args.folder, args.gif)]
    else:
        folders = ["A_Button_LED", "B_STM32_MinSys", "C_GD32_4Layer", "D_0_20mA", "E_STM32G474RET6"]
        roots = [ROOT / "examples" / f / "repro_codex" for f in folders]
        roots.append(roots[3] / "U6_GND")
        items = [{**checked(run, r, True), "folder": r.relative_to(ROOT).as_posix()} for r in roots]
    output = {"skill": version["name"], "version": version["version"],
              "utc": datetime.now(timezone.utc).isoformat(), "mode": args.mode,
              "live_eda": False, "cases": items}
    text = json.dumps(output, ensure_ascii=False, indent=2)
    if args.report:
        try:
            with args.report.open("x", encoding="utf-8") as file:
                file.write(text + "\n")
        except OSError as exc:
            parser.error(str(exc))
        for item in items:
            states = item.get("checks", {})
            findings = states.get("pin_roles", item)
            flagged = [k for k, c in states.items() if c["status"] in {"failed", "blocked", "needs_review"}]
            print(item.get("project", item.get("folder", "?")), item["status"], ", ".join(flagged))
            for issue in findings.get("errors", []) + findings.get("review", []):
                print("  ", issue)
            if item.get("reason"):
                print("  ", item["reason"])
    else:
        print(text)
    return int(any(c["status"] != "ok" for c in items))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
