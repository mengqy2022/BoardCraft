#!/usr/bin/env python3
"""BoardCraft unified entry point.

``check`` (F4) dispatches every mechanically decidable rule from
``profiles/rule_check_map.json`` through one structured interface.  Rules that
require human judgement, datasheets, specialist review or physical evidence are
reported as ``not_mechanical`` with their handoff; rules whose inputs are
missing are reported ``blocked`` and never counted as pass.

``live`` (F5) is the single live orchestration entry.  It owns one isolated F1
CLI session for canvas rules, then runs quality / electrical live reviews,
archive packaging and fault-lab replay serially so EDA sessions are never
nested.  Every stage is reported in one structured document and
``production_release`` is always false.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rule_map


def _add_check_parser(sub):
    p = sub.add_parser("check", help="Run mechanically decidable rules in one pass")
    p.add_argument("--rules", default=None, help="Comma-separated rule IDs (default: all mechanical)")
    p.add_argument("--case", type=Path, help="JSON object with checker inputs")
    p.add_argument("--project", type=Path, help=".eprj3 for live canvas rules")
    p.add_argument("--page", default=None, help="Schematic page name for live rules")
    p.add_argument("--out", type=Path, help="Write the structured check report")
    p.add_argument("--list", action="store_true", help="Print the rule -> checker mapping")
    p.add_argument("--coverage", action="store_true", help="Verify catalog/cert coverage")
    p.add_argument("--mechanical", action="store_true", help="Only mechanical rules for --list")
    p.add_argument("--module", default=None, help="Filter --list by module name")
    return p


def _add_live_parser(sub):
    p = sub.add_parser("live", help="Orchestrate live rules, evaluation, packaging and lab")
    p.add_argument("--project", type=Path, help="Single-board .eprj3 for live canvas rules")
    p.add_argument("--out", type=Path, help="New directory for reports and live.json")
    p.add_argument("--report", type=Path, help="Explicit path for the unified live report")
    p.add_argument("--rules", default=None, help="Comma-separated rule IDs (default: all mechanical)")
    p.add_argument("--case", type=Path, help="JSON object with checker inputs")
    p.add_argument("--page", default=None, help="Schematic page name for live rules")
    p.add_argument("--no-rules", action="store_true", help="Skip the F4 rules stage")
    p.add_argument("--evaluate", action="store_true", help="Run quality and electrical live reviews")
    p.add_argument("--plane", action="store_true", help="Compare bottom ground pour meshes (needs --evaluate)")
    p.add_argument("--loads", type=Path, help="JSON rail load map (needs --evaluate)")
    p.add_argument("--cap-points", type=Path, help="JSON capacitor points (needs --evaluate)")
    p.add_argument("--package", type=Path, help="New ZIP destination for the Pulse evaluation archive")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--transfer", action="store_true", help="Include A/B with --package")
    group.add_argument("--native", action="store_true", help="Include native projects with --package")
    p.add_argument("--lab", action="store_true", help="Replay and verify the 18 fault-lab scenarios")
    return p


def _require(cond, message):
    if not cond:
        raise ValueError(message)


def _live_plan(args):
    """Validate arguments and return the ordered stage names."""
    explicit = [args.evaluate, args.package is not None, args.lab]
    _require(not (args.no_rules and (args.rules or args.case or args.page)),
             "--no-rules cannot be combined with --rules/--case/--page")
    _require(not args.no_rules or any(explicit), "--no-rules requires another stage")
    if args.plane or args.loads or args.cap_points:
        _require(args.evaluate, "--plane/--loads/--cap-points require --evaluate")
    if args.transfer or args.native:
        _require(args.package is not None, "--transfer/--native require --package")
    stages = []
    if not args.no_rules:
        stages.append("rules")
    if args.evaluate:
        stages += ["quality", "electrical"]
    if args.package is not None:
        stages.append("package")
    if args.lab:
        stages.append("lab")
    _require(args.out is None or not args.out.exists(), "Use a new --out directory")
    _require(args.report is None or not args.report.exists(), "Use a new --report file")
    if args.out:
        _require(args.out.suffix == "", "--out must be a directory")
    if args.package is not None:
        _require(args.package.suffix.lower() == ".zip" and not args.package.exists(),
                 "Use a new .zip destination for --package")
    project_dir = None
    if "rules" in stages or "quality" in stages or "electrical" in stages:
        _require(args.project is not None and args.project.is_file(),
                 "Specify an existing .eprj3 with --project")
        project_dir = args.project.resolve().parent
    if args.out and project_dir:
        _require(not args.out.resolve().is_relative_to(project_dir),
                 "Keep --out outside the input project")
    if args.report and project_dir:
        _require(not args.report.resolve().is_relative_to(project_dir),
                 "Keep --report outside the input project")
    if args.evaluate:
        _require(args.out is not None, "--evaluate requires --out NEW_DIRECTORY")
    return stages


def _stage_rules(args):
    """Run F4 rules inside one isolated F1 session; never nest another EDA session."""
    import eda_driver

    case = json.loads(args.case.read_text(encoding="utf-8")) if args.case else None
    rule_ids = [s.strip() for s in args.rules.split(",") if s.strip()] if args.rules else None
    map_data = rule_map.load_map()
    page_error = None
    with eda_driver.session(args.project) as sess:
        try:
            sess.open_page("schematic", name=args.page)
        except Exception as exc:  # noqa: BLE001 - report canvas readiness verbatim
            page_error = f"open_page(schematic) failed: {exc}"
        report = rule_map.run(rule_ids, case=case, sess=sess, map_data=map_data)
    report["page_error"] = page_error
    summary = report["summary"]
    if summary["fail"]:
        status = "fail"
    elif page_error or summary["blocked"]:
        status = "blocked"
    else:
        status = "pass"
    return status, report


def _stage_quality(args):
    import quality

    data = quality.single(args.project, args.out / "quality", live=True, plane=args.plane)
    rows = []
    for board in data["boards"]:
        r = board["summary"]
        rows.append({"project": board["project"], "earned": r["earned"],
                     "assessed": r["assessed"], "coverage": r["coverage"],
                     "veto": bool(r["veto"])})
    status = "fail" if any(r["veto"] for r in rows) else "pass"
    return status, {"out": str(args.out / "quality"), "boards": rows}


def _stage_electrical(args):
    import electrical

    db = electrical.load(electrical.LIB)
    loads = json.loads(args.loads.read_text(encoding="utf-8")) if args.loads else None
    board, record, raw = electrical.single(args.project, db, live=True, loads=loads,
                                           plane=args.plane)
    if args.cap_points:
        electrical.attach_points(board, json.loads(args.cap_points.read_text(encoding="utf-8")))
    data = electrical.build([board], db)
    dest = args.out / "electrical"
    dest.mkdir(parents=True)
    files = {"index.html": electrical.render(data),
             "report.json": json.dumps(data, indent=2, ensure_ascii=False)}
    if record:
        files["cli.json"] = json.dumps(record, indent=2, ensure_ascii=False)
    if raw:
        (dest / "Gerber_BottomLayer.GBL").write_bytes(raw)
    for name, body in files.items():
        with (dest / name).open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(body)
    return "pass", {"out": str(dest), "project": board["project"],
                    "pin_count": board["pin_count"],
                    "paths": len(board["paths"]), "issues": len(board["issues"])}


def _stage_package(args):
    import package_pulse

    package_pulse.package(args.package, transfer=args.transfer, native=args.native)
    return "pass", {"zip": str(args.package), "bytes": args.package.stat().st_size,
                    "sha256": hashlib.sha256(args.package.read_bytes()).hexdigest(),
                    "transfer": bool(args.transfer), "native": bool(args.native)}


def _stage_lab(args):
    import pulse_lab

    data = pulse_lab.replay()
    pulse_lab.verify(data)
    return "pass", {"scenarios": len(data["trials"]),
                    "cases": sum(len(rows) for rows in data["trials"].values()),
                    "live_eda": False}


STAGES = {"rules": _stage_rules, "quality": _stage_quality,
          "electrical": _stage_electrical, "package": _stage_package,
          "lab": _stage_lab}


def run_live(args):
    """Execute the selected live stages serially and return one unified report."""
    stages = _live_plan(args)
    results = []
    for name in stages:
        try:
            status, detail = STAGES[name](args)
        except (ValueError, KeyError, TypeError, OSError, RuntimeError) as exc:
            status, detail = "fail", {"error": f"{type(exc).__name__}: {exc}"}
        except Exception as exc:  # noqa: BLE001 - keep the whole chain observable
            status, detail = "fail", {"error": f"{type(exc).__name__}: {exc}"}
        results.append({"stage": name, "status": status, "detail": detail})
    summary = {k: sum(r["status"] == k for r in results)
               for k in ("pass", "fail", "blocked", "skipped")}
    report = {"schema": 1, "kind": "boardcraft_live",
              "utc": datetime.now(timezone.utc).isoformat(),
              "project": str(args.project) if args.project else None,
              "stages": results, "summary": summary,
              "session_policy": "isolated origin:cli; serialized; origin:user untouched",
              "production_release": False}
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
    target = args.report or (args.out / "live.json" if args.out else None)
    if target:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                          encoding="utf-8", newline="\n")
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = _add_check_parser(sub)
    live_p = _add_live_parser(sub)
    args = ap.parse_args(argv)
    if args.cmd == "live":
        report = run_live(args)
        print("BoardCraft live:", json.dumps(report["summary"], ensure_ascii=False), "| HOLD")
        return 0 if not report["summary"]["fail"] and not report["summary"]["blocked"] else 2
    passthrough = []
    for flag, value in (("--rules", args.rules), ("--case", args.case),
                        ("--project", args.project), ("--page", args.page),
                        ("--out", args.out), ("--module", args.module)):
        if value is not None:
            passthrough += [flag, str(value)]
    for flag in ("--list", "--coverage", "--mechanical"):
        if getattr(args, flag[2:].replace("-", "_")):
            passthrough.append(flag)
    return rule_map.main(passthrough)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, KeyError, TypeError, OSError, RuntimeError) as exc:
        raise SystemExit("BoardCraft blocked: " + str(exc))
