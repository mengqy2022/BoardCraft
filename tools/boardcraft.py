#!/usr/bin/env python3
"""BoardCraft 统一入口：离线规则检查（check）与实机全链编排（live）。

check 按 profiles/rule_check_map.json 调度全部可机械判定的规则；需要人工、
数据手册或实测的规则记为 not_mechanical，缺输入的规则记为 blocked，绝不默认通过。

live 串行串联规则、质量、电气、打包与故障实验室，独占一个隔离的 F1 CLI 会话，
绝不嵌套 EDA 会话、不触碰 origin:user 窗口；报告恒定 production_release: false。
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rule_map

CLI_ENV = "LCEDA_PRO_CLI"

EPILOG = """常用示例：
  python tools/boardcraft.py doctor
  python tools/boardcraft.py check --coverage
  python tools/boardcraft.py check --list --mechanical
  python tools/boardcraft.py live --project <工程.eprj3> --out ../live-out --evaluate
  python tools/boardcraft.py live --project <工程.eprj3> --out ../live-out \\
      --rules CERT-SCH-05,CERT-SCH-07 --evaluate --lab
  python tools/boardcraft.py live --project <工程.eprj3> --out ../live-out --cli <lceda-pro 路径>
"""


def common_cli_paths(environ=None):
    """跨平台常见安装位置；仅作为 PATH 与显式配置之后的回退。"""
    env = os.environ if environ is None else environ
    roots = [env.get("ProgramFiles"), env.get("ProgramFiles(x86)"),
             env.get("LOCALAPPDATA"), str(Path.home() / "AppData" / "Local")]
    bases = []
    for root in roots:
        if not root:
            continue
        for sub in ("Programs/JLCEDA Pro", "JLCEDA Pro", "lceda-pro"):
            bases.append(Path(root) / sub)
    bases += [Path("C:/Program Files/JLCEDA Pro"), Path("E:/Software/lceda-pro")]
    names = ("lceda-pro.exe", "lceda-pro", "easyeda-pro.exe", "easyeda-pro")
    return [base / name for base in bases for name in names]


def resolve_cli(explicit=None, environ=None, which=None, exists=None):
    """解析原生 CLI：显式 --cli > 环境变量 > PATH > 常见安装目录。

    tools/eda_cli.py 的默认路径绑定于冻结证据，因此不修改其字节；
    这里在导入 eda_driver 之前注入 LCEDA_PRO_CLI，使同一套工具可跨机器运行。
    """
    env = os.environ if environ is None else environ
    finder = shutil.which if which is None else which
    is_file = (lambda p: p.is_file()) if exists is None else exists
    explicit = Path(explicit) if explicit else None
    if explicit:
        return explicit
    configured = env.get(CLI_ENV)
    if configured and configured.strip():
        return Path(configured.strip())
    for name in ("lceda-pro", "easyeda-pro"):
        found = finder(name)
        if found:
            return Path(found)
    for candidate in common_cli_paths(env):
        if is_file(candidate):
            return candidate
    return None


def _add_check_parser(sub):
    p = sub.add_parser("check", help="离线规则检查与映射查询",
                       description="按规则映射表执行一次机械规则检查或查询覆盖情况",
                       formatter_class=argparse.RawDescriptionHelpFormatter)
    return rule_map.add_arguments(p)


def _add_live_parser(sub):
    p = sub.add_parser("live", help="实机全链编排（规则 → 质量 → 电气 → 打包 → 实验室）",
                       description="串行执行实机阶段，输出统一的 live.json 报告",
                       epilog=EPILOG,
                       formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--project", type=Path, help="单板 .eprj3 路径；仅打包/实验室时可省略")
    p.add_argument("--out", type=Path, help="新目录，保存各阶段报告与 live.json（须在工程目录外）")
    p.add_argument("--report", type=Path, help="另存统一报告到指定新 JSON 文件")
    p.add_argument("--rules", default=None, help="逗号分隔的规则 ID（默认全部机械规则）")
    p.add_argument("--case", type=Path, help="检查器输入的 JSON 文件")
    p.add_argument("--page", default=None, help="live 规则打开的原理图页名")
    p.add_argument("--no-rules", action="store_true", help="跳过规则阶段")
    p.add_argument("--evaluate", action="store_true", help="追加质量与电气实查")
    p.add_argument("--plane", action="store_true", help="对比底层地铜网格（需 --evaluate）")
    p.add_argument("--loads", type=Path, help="单电源轨负载 JSON（需 --evaluate）")
    p.add_argument("--cap-points", type=Path, help="电容有效容量下界 JSON（需 --evaluate）")
    p.add_argument("--package", type=Path, help="新 ZIP 路径，打包 Pulse 评审归档")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--transfer", action="store_true", help="与 --package 配合，包含 A/B 对照")
    group.add_argument("--native", action="store_true", help="与 --package 配合，包含原生工程")
    p.add_argument("--lab", action="store_true", help="追加 6 场景 18 状态故障实验室复验")
    p.add_argument("--cli", type=Path, default=None,
                   help="原生 CLI 路径（默认按 LCEDA_PRO_CLI → PATH → 常见安装目录查找）")
    return p


def _require(cond, message):
    if not cond:
        raise ValueError(message)


def _live_plan(args):
    """Validate arguments and return the ordered stage names."""
    explicit = [args.evaluate, args.package is not None, args.lab]
    _require(not (args.no_rules and (args.rules or args.case or args.page)),
             "--no-rules 不能与 --rules/--case/--page 同时使用")
    _require(not args.no_rules or any(explicit), "--no-rules 需要指定其他阶段")
    if args.plane or args.loads or args.cap_points:
        _require(args.evaluate, "--plane/--loads/--cap-points 需要配合 --evaluate")
    if args.transfer or args.native:
        _require(args.package is not None, "--transfer/--native 需要配合 --package")
    stages = []
    if not args.no_rules:
        stages.append("rules")
    if args.evaluate:
        stages += ["quality", "electrical"]
    if args.package is not None:
        stages.append("package")
    if args.lab:
        stages.append("lab")
    _require(args.out is None or not args.out.exists(), "--out 须为新目录")
    _require(args.report is None or not args.report.exists(), "--report 须为新文件")
    if args.out:
        _require(args.out.suffix == "", "--out 必须是目录路径")
    if args.package is not None:
        _require(args.package.suffix.lower() == ".zip" and not args.package.exists(),
                 "--package 须为尚不存在的 .zip 路径")
    project_dir = None
    if "rules" in stages or "quality" in stages or "electrical" in stages:
        _require(args.project is not None and args.project.is_file(),
                 "请用 --project 指定已存在的 .eprj3 工程")
        project_dir = args.project.resolve().parent
    if args.out and project_dir:
        _require(not args.out.resolve().is_relative_to(project_dir),
                 "--out 须在输入工程目录之外")
    if args.report and project_dir:
        _require(not args.report.resolve().is_relative_to(project_dir),
                 "--report 须在输入工程目录之外")
    if args.evaluate:
        _require(args.out is not None, "--evaluate 需要 --out 指定新目录")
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
    cli = resolve_cli(getattr(args, "cli", None))
    if cli is not None:
        os.environ[CLI_ENV] = str(cli)
    results = []
    for name in stages:
        try:
            status, detail = STAGES[name](args)
        except Exception as exc:  # noqa: BLE001 - 任一阶段异常都必须落进统一报告
            status, detail = "fail", {"error": f"{type(exc).__name__}: {exc}"}
        results.append({"stage": name, "status": status, "detail": detail})
    summary = {k: sum(r["status"] == k for r in results)
               for k in ("pass", "fail", "blocked", "skipped")}
    failed = [r["stage"] for r in results if r["status"] != "pass"]
    report = {"schema": 1, "kind": "boardcraft_live",
              "utc": datetime.now(timezone.utc).isoformat(),
              "status": "pass" if not failed else "hold",
              "project": str(args.project) if args.project else None,
              "cli": str(cli) if cli else None,
              "stages": results, "summary": summary, "failed_stages": failed,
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


def _print_live_summary(report, target):
    summary = report["summary"]
    total = len(report["stages"])
    line = f"BoardCraft live：{summary['pass']}/{total} 阶段通过"
    problems = [f"{r['stage']}({r['status']})" for r in report["stages"] if r["status"] != "pass"]
    if problems:
        line += "；未通过：" + "、".join(problems)
    if target:
        line += f"；报告：{target}"
    print(line + " | HOLD（仅设计侧检查，非制造放行）")


def doctor():
    """Report offline dependencies and native CLI discovery without starting EDA."""
    deps = {}
    for name in ("PIL", "shapely", "scipy"):
        try:
            mod = __import__(name)
            deps[name] = getattr(mod, "__version__", "present")
        except ImportError:
            deps[name] = None
    cli = resolve_cli()
    return {"python": sys.version.split()[0], "platform": sys.platform,
            "dependencies": deps, "cli_env": CLI_ENV,
            "cli": str(cli) if cli else None,
            "offline_ready": all(deps.values()), "live_ready": bool(cli)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, epilog=EPILOG,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    _add_check_parser(sub)
    _add_live_parser(sub)
    sub.add_parser("doctor", help="检查离线依赖与原生 CLI 是否就绪")
    args = ap.parse_args(argv)
    if args.cmd == "doctor":
        result = doctor()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["offline_ready"] else 2
    if args.cmd == "live":
        report = run_live(args)
        target = args.report or (args.out / "live.json" if args.out else None)
        _print_live_summary(report, target)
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
        raise SystemExit("BoardCraft 已阻断：" + str(exc))
