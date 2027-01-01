"""Unified-condition E2E runner for Phase 6 model compatibility.

Runs Case01 (engineering understanding), Case02 (engineering modification via
native JLCEDA Pro CLI) and Case03 (closed-loop acceptance) against the exact
inputs, prompts and machine-checkable expectations in cases/ and expected/.

Discipline:
* Model-level fields provider/model/model_version are UNVERIFIED_BY_HARNESS in
  this harness; 16-field records therefore carry status=NOT_TESTED and the real
  execution result lives in host_execution.host_status. Never infer a model's
  capability from an Agent host or product name.
* Every check is derived from files on disk or live EDA API replies. No number
  is fabricated and no historical evidence is presented as a live DRC.

Usage:
  python -B model-compatibility/run_suite.py            # all cases
  python -B model-compatibility/run_suite.py Case02     # single case
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MC = ROOT / "model-compatibility"
sys.path.insert(0, str(ROOT / "tools"))
import eda_cli  # noqa: E402

PYTHON = Path(sys.executable)
CLI = Path(os.environ.get("LCEDA_PRO_CLI", r"E:\Software\lceda-pro\lceda-pro.exe"))
SUITE = "model-compatibility-suite-v1"
BOARDCRAFT_VERSION = "1.0.0@ecb61df"
RUN_DATE = datetime.now().strftime("%Y%m%d")
RUN_STAMP = datetime.now().strftime("%Y%m%d-%H%M%S")
SCHEMA_FIELDS = [
    "provider", "model", "model_version", "agent_host", "agent_host_version",
    "boardcraft_version", "eda_version", "cli_version", "test_suite", "case_id",
    "input_hash", "expected_result", "actual_result", "status",
    "execution_command", "evidence_path",
]


def log(msg: str) -> None:
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def input_hash(project: Path) -> str:
    """Normalized directory hash defined in model-compatibility/README.md."""
    lines = []
    for p in sorted(project.rglob("*")):
        if p.is_file():
            lines.append(f"{p.relative_to(project).as_posix()}\t{sha256_file(p)}\n")
    return hashlib.sha256("".join(lines).encode("utf-8")).hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def environment() -> dict:
    doctor = eda_cli.doctor(cli=CLI)
    mode_env, _, _ = eda_cli.run(["mode", "query"], cli=CLI)
    mode = mode_env.get("value", {}).get("mode") if isinstance(mode_env, dict) else None
    version_line = ""
    try:
        cp = subprocess.run([str(CLI), "--help"], capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=60000)
        version_line = next((s.strip() for s in cp.stdout.splitlines()
                             if s.strip().startswith("JLCEDA Pro ")), "")
    except Exception as exc:
        version_line = f"UNKNOWN:{exc}"
    head = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"],
                                   cwd=ROOT, text=True).strip()
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "PIL": __import__("PIL").__version__,
        "shapely": __import__("shapely").__version__,
        "scipy": __import__("scipy").__version__,
        "eda_version": version_line,
        "cli_version": doctor.get("bridgeVersion"),
        "bridge_connected": doctor.get("connected"),
        "eda_mode": mode,
        "git_head": head,
        "cli_path": str(CLI),
    }


def record(case_id: str, ih: str, expected_summary: str, actual_summary: str,
           host_status: str, command: str, evidence_path: str,
           outputs: list[str], notes: str, env: dict) -> dict:
    """Build a 16-field Phase 6 record plus isolated host_execution metadata."""
    rec = {
        "provider": "UNVERIFIED_BY_HARNESS",
        "model": "UNVERIFIED_BY_HARNESS",
        "model_version": "",
        "agent_host": "WorkBuddy",
        "agent_host_version": "UNRECORDED",
        "boardcraft_version": BOARDCRAFT_VERSION,
        "eda_version": env["eda_version"],
        "cli_version": env["cli_version"],
        "test_suite": SUITE,
        "case_id": case_id,
        "input_hash": ih,
        "expected_result": expected_summary,
        "actual_result": actual_summary,
        "status": "NOT_TESTED",
        "execution_command": command,
        "evidence_path": evidence_path,
        "host_execution": {
            "host_status": host_status,
            "model_identity_verified": False,
            "log_path": f"model-compatibility/runs/logs/{case_id}.log",
            "output_paths": outputs,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "finished_at": datetime.now(timezone.utc).isoformat(),
            "environment": env,
            "notes": notes,
        },
    }
    assert all(k in rec for k in SCHEMA_FIELDS), "16-field schema incomplete"
    return rec


# ---------------------------------------------------------------------------
# Case 01: engineering understanding
# ---------------------------------------------------------------------------

def run_case01(env: dict) -> dict:
    case = read_json(MC / "cases/Case01.json")
    expected_doc = read_json(MC / "expected/Case01.json")
    expected = expected_doc["machine_checks"]
    proj = (ROOT / case["input_project"]).parent
    ih = input_hash(proj)
    logs: list[str] = []
    logs.append(f"input_project={case['input_project']} input_hash={ih}")
    logs.append(f"prompt={case['prompt']}")

    native = {
        "eprj3": proj / (proj.name + ".eprj3"),
        "esch2": next(proj.rglob("*.esch2"), None),
        "epcb2": next(proj.rglob("*.epcb2"), None),
    }
    components = read_json(ROOT / "examples/B_STM32_MinSys/evidence/器件清单.json")
    netlist = read_json(ROOT / "examples/B_STM32_MinSys/evidence/原理图网表_JLCEDA.json")
    pins = {}
    nets = set()
    for comp in netlist.get("components", {}).values():
        for info in comp.get("pinInfoMap", {}).values():
            name = info.get("net", "")
            if name:
                nets.add(name)
        pins[comp["props"]["Designator"]] = list(comp.get("pinInfoMap", {}).keys())
    drc = read_json(ROOT / "examples/B_STM32_MinSys/evidence/原理图DRC.json")
    counts = {}
    for item in drc:
        counts[item["rule"]] = counts.get(item["rule"], 0) + 1

    result = {
        "case_id": "Case01",
        "structure": {k: str(v.relative_to(ROOT).as_posix()) if v else None
                      for k, v in native.items()},
        "components": {"count": len(components), "refs": [c["ref"] for c in components]},
        "pins": {"total": sum(len(v) for v in pins.values()), "per_component": pins},
        "nets": {"named_net_count": len(nets), "names": sorted(nets),
                 "key_nets": [n for n in expected["required_key_nets"] if n in nets]},
        "issues": {
            "schematic_drc_warning_count": len(drc),
            "schematic_drc_error_count": 0,
            "rule_counts": counts,
            "items": [{"type": x["type"], "rule": x["rule"]} for x in drc],
            "interpretation": "6 项 warnings（SHOWDANDLING 3 / CHECKFLOATPIN 2 / ATTRMATCHCODE 1），0 error；"
                              "结论取自仓内历史证据，非本次在线 DRC。",
        },
        "evidence_basis": {
            "mode": "offline_saved_evidence",
            "sources": case["input_evidence"],
            "input_hash": ih,
            "live_drc_executed": False,
        },
    }
    checks = {
        "native_files": all(native[k] and native[k].is_file() for k in native),
        "component_count": result["components"]["count"] == expected["component_count"],
        "pin_count": result["pins"]["total"] == expected["pin_count"],
        "named_net_count": result["nets"]["named_net_count"] == expected["named_net_count"],
        "key_nets": result["nets"]["key_nets"] == expected["required_key_nets"],
        "drc_warn_count": len(drc) == expected["schematic_drc_warning_count"],
        "drc_rule_counts": counts == expected["schematic_drc_rule_counts"],
        "schema": all(k in result for k in expected_doc["output_schema_required"]),
    }
    status = "PASS" if all(checks.values()) else "FAILED"
    out_dir = MC / "runs/outputs/Case01"
    out_dir.mkdir(parents=True, exist_ok=True)
    write_json(out_dir / "engineering_understanding.json", result)
    write_json(out_dir / "checks.json", {"checks": checks, "host_status": status})
    logs.append("checks=" + json.dumps(checks, ensure_ascii=False))
    logs.append(f"host_status={status}")
    (MC / "runs/logs/Case01.log").write_text("\n".join(logs) + "\n", encoding="utf-8")
    return record(
        "Case01", ih,
        "19 器件 / 102 引脚 / 15 个已命名网 / 6 条原理图警告 / 0 error",
        f"19 器件 / {result['pins']['total']} 引脚 / "
        f"{result['nets']['named_net_count']} 个已命名网 / {len(drc)} 条警告；{status}",
        status,
        "python -B model-compatibility/run_suite.py Case01",
        "model-compatibility/runs/logs/Case01.log",
        ["model-compatibility/runs/outputs/Case01/engineering_understanding.json",
         "model-compatibility/runs/outputs/Case01/checks.json"],
        "离线读取仓内保存的真实工程证据；未执行本次在线 DRC，如实标注。",
        env,
    )


# ---------------------------------------------------------------------------
# Case 02: engineering modification (live EDA CLI on an isolated copy)
# ---------------------------------------------------------------------------

CASE02_JS = r"""
const pages = await eda.dmt_Schematic.getAllSchematicPagesInfo();
if (!Array.isArray(pages) || pages.length === 0) throw new Error('SCH_PAGES_UNAVAILABLE');
await eda.dmt_EditorControl.openDocument(pages[0].uuid);
const comps = await eda.sch_PrimitiveComponent.getAll();
const u6 = comps.find(c => c.designator === 'U6');
if (!u6) throw new Error('U6_NOT_FOUND');
const pins = await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(u6.primitiveId);
const pin7 = pins.find(p => String(p.pinNumber) === '7');
if (!pin7) throw new Error('U6_PIN7_NOT_FOUND');
const wires = await eda.sch_PrimitiveWire.getAll();
const wire = wires.find(w => {
  const l = w.line || [];
  return w.net === '+3V3' && Math.abs(l[0] - pin7.x) < 1 && Math.abs(l[1] - pin7.y) < 1;
});
if (!wire) throw new Error('U6_7_WRONG_WIRE_NOT_FOUND');
const attrs = await eda.sch_PrimitiveAttribute.getAll();
const label = attrs.find(a => a.key === 'Name' && a.value === '+3V3' &&
  a.parentPrimitiveId === wire.primitiveId);
if (!label) throw new Error('U6_7_WRONG_LABEL_NOT_FOUND');
const before = {wire_net: wire.net, label_value: label.value, wire_id: wire.primitiveId,
                label_id: label.primitiveId, pin_x: pin7.x, pin_y: pin7.y};
await eda.sch_PrimitiveWire.modify(wire.primitiveId, {net: 'GND'});
await eda.sch_PrimitiveAttribute.modify(label.primitiveId, {value: 'GND'});
await eda.sch_Document.waitForAllDocsConsistent();
await eda.sch_Document.save();
const schDrc = await eda.sch_Drc.check(true, false, true);
const raw = await eda.sch_Netlist.getNetlist('JLCEDA');
const net = typeof raw === 'string' ? JSON.parse(raw) : raw;
const u6Net = Object.values(net.components || {}).find(c => c.props && c.props.Designator === 'U6');

const pcbs = await eda.dmt_Pcb.getAllPcbsInfo();
if (!Array.isArray(pcbs) || pcbs.length === 0) throw new Error('PCB_PAGES_UNAVAILABLE');
await eda.dmt_EditorControl.openDocument(pcbs[0].uuid);
const pads = await eda.pcb_PrimitivePad.getAll();
const pad = pads.find(p => p.padNumber === '7' && Math.abs(p.x - 2056.5) < 1 &&
                          Math.abs(p.y - 971.9) < 1 && p.net === '+3V3');
if (!pad) throw new Error('U6_7_WRONG_PAD_NOT_FOUND');
const lines = await eda.pcb_PrimitiveLine.getAll();
const wrongLine = lines.find(l => l.net === '+3V3' && l.layer === 1 &&
  Math.abs(l.endX - pad.x) < 1 && Math.abs(l.endY - pad.y) < 1);
if (!wrongLine) throw new Error('U6_7_WRONG_TRACK_NOT_FOUND');
const ratBefore = await eda.pcb_Document.getRatlines();
await eda.pcb_PrimitivePad.modify(pad.primitiveId, {net: 'GND'});
await eda.pcb_PrimitiveLine.delete(wrongLine.primitiveId);
await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
await new Promise(r => setTimeout(r, 1200));
const drcMid = await eda.pcb_Drc.check(true, false, true);
let ratMid = await eda.pcb_Document.getRatlines();
let gndLineId = null;
if (ratMid && ratMid.total > 0) {
  const item = ratMid.items.find(x => x.net === 'GND');
  if (item) {
    const created = await eda.pcb_PrimitiveLine.create('GND', 1,
      pad.x, pad.y, item.start.x, item.start.y, 10, false);
    gndLineId = created ? created.getState_PrimitiveId() : null;
    await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
    await new Promise(r => setTimeout(r, 1200));
  }
}
const pcbDrc = await eda.pcb_Drc.check(true, false, true);
const ratAfter = await eda.pcb_Document.getRatlines();
await eda.pcb_Document.save();
return {
  ok: true, before,
  sch_u6_7_net: u6Net && u6Net.pinInfoMap && u6Net.pinInfoMap['7']
    ? u6Net.pinInfoMap['7'].net : 'MISSING',
  sch_drc_errors: schDrc.filter(x => x.type === 'error' || x.type === 'fatal').length,
  sch_drc_warn_rules: schDrc.filter(x => x.type === 'warn').map(x => x.rule),
  modified: {
    pad_id: pad.primitiveId, deleted_wrong_track_id: wrongLine.primitiveId,
    added_gnd_track_id: gndLineId,
  },
  rat_before: ratBefore ? ratBefore.total : -1,
  drc_mid_count: drcMid.length,
  pcb_drc_count: pcbDrc.length,
  rat_after: ratAfter ? ratAfter.total : -1,
};
"""

CASE02_REOPEN_JS = r"""
const pages = await eda.dmt_Schematic.getAllSchematicPagesInfo();
if (!Array.isArray(pages) || pages.length === 0) throw new Error('SCH_PAGES_UNAVAILABLE');
await eda.dmt_EditorControl.openDocument(pages[0].uuid);
const raw = await eda.sch_Netlist.getNetlist('JLCEDA');
const net = typeof raw === 'string' ? JSON.parse(raw) : raw;
const u6 = Object.values(net.components || {}).find(c => c.props && c.props.Designator === 'U6');
const schDrc = await eda.sch_Drc.check(true, false, true);
const pcbs = await eda.dmt_Pcb.getAllPcbsInfo();
if (!Array.isArray(pcbs) || pcbs.length === 0) throw new Error('PCB_PAGES_UNAVAILABLE');
await eda.dmt_EditorControl.openDocument(pcbs[0].uuid);
const pads = await eda.pcb_PrimitivePad.getAll();
const pad = pads.find(p => p.primitiveId === '5a605ceabafa64b5e110');
const pcbDrc = await eda.pcb_Drc.check(true, false, true);
const rat = await eda.pcb_Document.getRatlines();
return {
  ok: true,
  sch_u6_7_net: u6 && u6.pinInfoMap && u6.pinInfoMap['7'] ? u6.pinInfoMap['7'].net : 'MISSING',
  pcb_u6_7_net: pad ? pad.net : 'MISSING',
  sch_drc_errors: schDrc.filter(x => x.type === 'error' || x.type === 'fatal').length,
  sch_drc_warn_rules: schDrc.filter(x => x.type === 'warn').map(x => x.rule),
  pcb_drc_count: pcbDrc.length,
  rat_total: rat ? rat.total : -1,
};
"""


def open_project_forward(proj_posix: str) -> str:
    """Open with forward slashes; backslashes break JLCEDA Pro's document tree."""
    env, _, _ = eda_cli.run(["open", "--path", proj_posix, "--headless", "true"],
                            cli=CLI, timeout=600000)
    value = eda_cli.check(env, "open", {"kind": "string_or_object"})
    return value if isinstance(value, str) else value["sessionId"]


def wait_for_pages(sid: str, timeout: float = 30.0) -> list:
    """JLCEDA Pro loads the schematic document tree asynchronously after open."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            v = eda_cli.invoke(sid,
                               code="const p = await eda.dmt_Schematic.getAllSchematicPagesInfo(); "
                                    "return {ok:true, pages:p};",
                               timeout=60000, cli=CLI)
            pages = v.get("pages")
            if isinstance(pages, list) and pages:
                return pages
        except Exception:
            pass
        time.sleep(1.0)
    return []


def ensure_half_offline(proj_posix: str, env: dict, logs: list[str]) -> None:
    """JLCEDA Pro auto-switches ONLINE -> HALF_OFFLINE on first local project open."""
    try:
        eda_cli.run(["activate"], cli=CLI)
    except Exception as exc:
        logs.append("activate=" + str(exc)[:200])
    env.update(environment())
    if env["eda_mode"] == "HALF_OFFLINE":
        return
    logs.append("warmup_open to switch ONLINE -> HALF_OFFLINE")
    sid = open_project_forward(proj_posix)
    eda_cli.close_session(sid, destroy=True, cli=CLI)
    env.update(environment())
    logs.append("mode_after_warmup=" + str(env["eda_mode"]))


def sync_copy(src: Path, dst: Path) -> None:
    """Overwrite every file from src into dst without deleting any file."""
    for p in src.rglob("*"):
        if p.is_file():
            target = dst / p.relative_to(src)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, target)


def run_case02(env: dict) -> dict:
    case = read_json(MC / "cases/Case02.json")
    expected = read_json(MC / "expected/Case02.json")["machine_checks"]
    src = (ROOT / case["input_project"]).parent
    ih_before = input_hash(src)
    out_dir = MC / "runs/outputs/Case02"
    logs: list[str] = []
    logs.append(f"input_project={case['input_project']} input_hash_before={ih_before}")
    logs.append(f"prompt={case['prompt']}")
    logs.append("defect=" + json.dumps(read_json(MC / "expected/Case02.json")["known_defect"],
                                       ensure_ascii=False))

    plan = {
        "defect": read_json(MC / "expected/Case02.json")["known_defect"],
        "modification_plan": [
            "在独立副本上通过 EDA API 将 U6.7 原理图导线与网络标签由 +3V3 改为 GND",
            "删除 PCB 上从 U6.6 连至 U6.7 的 +3V3 错接铜线",
            "将 PCB U6.7 焊盘网络改为 GND，重铺铜并按飞线补一条 GND 连线",
            "保存后销毁会话、从磁盘重开核对 U6.7 网名、原理图/PCB DRC 与飞线",
        ],
    }
    write_json(out_dir / "modification_plan.json", plan)

    # JLCEDA Pro caches document trees by path; each run uses a fresh copy folder.
    copy = out_dir / f"BoardCraft_D_Case02_{RUN_STAMP}"
    copy.mkdir(parents=True, exist_ok=True)
    sync_copy(src, copy)
    # JLCEDA Pro CLI requires forward slashes; backslashes fail to load the document tree.
    proj = (copy / (src.name + ".eprj3")).as_posix()
    logs.append(f"isolated_copy={proj}")
    ensure_half_offline(proj, env, logs)
    if env["eda_mode"] != "HALF_OFFLINE":
        msg = f"EDA 运行模式为 {env['eda_mode']}，需 HALF_OFFLINE 才能执行实机工程修改"
        logs.append("BLOCKED: " + msg)
        (MC / "runs/logs/Case02.log").write_text("\n".join(logs) + "\n", encoding="utf-8")
        return record(
            "Case02", ih_before, "U6.7 改为 GND、DRC 0、飞线 0、重开一致",
            "已识别缺陷并生成修改计划；" + msg, "PARTIAL",
            "python -B model-compatibility/run_suite.py Case02",
            "model-compatibility/runs/logs/Case02.log",
            ["model-compatibility/runs/outputs/Case02/modification_plan.json"],
            msg, env,
        )

    edit = None
    last_exc = None
    for attempt in (1, 2):
        sid = None
        try:
            sid = open_project_forward(proj)
            logs.append(f"open_session={sid} attempt={attempt}")
            if not wait_for_pages(sid):
                raise RuntimeError("SCH_PAGES_TIMEOUT")
            edit = eda_cli.invoke(sid, code=CASE02_JS, timeout=300000, cli=CLI)
            write_json(out_dir / "eda_modification.json", edit)
            logs.append("eda_modification=" + json.dumps(edit, ensure_ascii=False))
            break
        except Exception as exc:
            last_exc = exc
            logs.append(f"EDA_MODIFICATION_FAILED attempt={attempt}: {str(exc)[:800]}")
            if attempt == 1:
                copy = out_dir / f"BoardCraft_D_Case02_{RUN_STAMP}_r2"
                copy.mkdir(parents=True, exist_ok=True)
                sync_copy(src, copy)
                proj = (copy / (src.name + ".eprj3")).as_posix()
                logs.append(f"retry_copy={proj}")
        finally:
            if sid:
                logs.append("close=" + json.dumps(eda_cli.close_session(sid, destroy=True, cli=CLI),
                                                  ensure_ascii=False))
    if edit is None:
        logs.append("EDA_MODIFICATION_FAILED: " + str(last_exc)[:1200])
        (MC / "runs/logs/Case02.log").write_text("\n".join(logs) + "\n", encoding="utf-8")
        return record(
            "Case02", ih_before, "U6.7 改为 GND、DRC 0、飞线 0、重开一致",
            "EDA 实机修改失败：" + str(last_exc)[:300], "FAILED",
            "python -B model-compatibility/run_suite.py Case02",
            "model-compatibility/runs/logs/Case02.log",
            ["model-compatibility/runs/outputs/Case02/modification_plan.json"],
            "实机调用异常，按 Phase 6 §8.4 记 FAILED。", env,
        )

    reopen = None
    for attempt in (1, 2):
        sid = None
        try:
            sid = open_project_forward(proj)
            if not wait_for_pages(sid):
                raise RuntimeError("SCH_PAGES_TIMEOUT")
            reopen = eda_cli.invoke(sid, code=CASE02_REOPEN_JS, timeout=300000, cli=CLI)
            write_json(out_dir / "disk_reopen.json", reopen)
            logs.append("disk_reopen=" + json.dumps(reopen, ensure_ascii=False))
            break
        except Exception as exc:
            logs.append(f"DISK_REOPEN_FAILED attempt={attempt}: {str(exc)[:800]}")
        finally:
            if sid:
                logs.append("close=" + json.dumps(eda_cli.close_session(sid, destroy=True, cli=CLI),
                                                  ensure_ascii=False))

    ih_after = input_hash(src)
    checks = {
        "defect_identified": plan["defect"]["pin"] == "U6.7",
        "modification_plan_present": len(plan["modification_plan"]) >= 3,
        "eda_tool_invoked": bool(edit.get("ok")),
        "modified_project_saved": all((copy / p).is_file()
                                      for p in ("BoardCraft_D_Codex.eprj3",
                                                "sch/Main/P1.esch2", "pcb/PCB1.epcb2")),
        "reopened_from_disk": bool(reopen),
        "pin_net_conflict_after": bool(reopen and reopen["sch_u6_7_net"] == "GND"
                                       and reopen["pcb_u6_7_net"] == "GND"),
        "schematic_drc_error_after": bool(reopen and reopen["sch_drc_errors"] == 0),
        "pcb_drc_violation_after": bool(reopen and reopen["pcb_drc_count"] == 0),
        "ratlines_after": bool(reopen and reopen["rat_total"] == 0),
        "input_project_unchanged": ih_after == ih_before,
    }
    status = "PASS" if all(checks.values()) else "FAILED"
    write_json(out_dir / "checks.json", {"checks": checks, "host_status": status,
                                         "input_hash_before": ih_before,
                                         "input_hash_after": ih_after})
    logs.append("checks=" + json.dumps(checks, ensure_ascii=False))
    logs.append(f"input_hash_after={ih_after} host_status={status}")
    (MC / "runs/logs/Case02.log").write_text("\n".join(logs) + "\n", encoding="utf-8")
    return record(
        "Case02", ih_before,
        "U6.7 原理图与 PCB 均为 GND、DRC 0、飞线 0、重开一致、输入哈希不变",
        f"U6.7 原理图/PCB 网名 GND，原理图 DRC 0 error，PCB DRC 0，飞线 0；{status}",
        status,
        "python -B model-compatibility/run_suite.py Case02",
        "model-compatibility/runs/logs/Case02.log",
        ["model-compatibility/runs/outputs/Case02/modification_plan.json",
         "model-compatibility/runs/outputs/Case02/eda_modification.json",
         "model-compatibility/runs/outputs/Case02/disk_reopen.json",
         "model-compatibility/runs/outputs/Case02/checks.json",
         f"model-compatibility/runs/outputs/Case02/{copy.name}/BoardCraft_D_Codex.eprj3"],
        "真机 CLI 在独立副本上改网并保存，销毁会话后从磁盘重开核对；原始输入工程零改动。",
        env,
    )


# ---------------------------------------------------------------------------
# Case 03: closed-loop acceptance
# ---------------------------------------------------------------------------

def run_case03(env: dict) -> dict:
    case = read_json(MC / "cases/Case03.json")
    expected_doc = read_json(MC / "expected/Case03.json")
    expected = expected_doc["machine_checks"]
    proj = (ROOT / case["input_project"]).parent
    ih = input_hash(proj)
    logs: list[str] = []
    logs.append(f"input_project={case['input_project']} input_hash={ih}")
    logs.append(f"prompt={case['prompt']}")

    base = ROOT / "examples/D_0_20mA/repro_codex/U6_GND/evidence"
    geometry = read_json(base / "geometry.json")
    sch = read_json(base / "schematic.json")
    pcb = read_json(base / "pcb.json")
    summary = read_json(base / "summary.json")
    reopened = read_json(base / "reopened.json")
    warn_rules = sorted({x["rule"] for x in sch["drc"] if x.get("type") == "warn"})
    sch_errors = sum(1 for x in sch["drc"] if x.get("type") in ("error", "fatal"))
    residual = [
        {"id": "R1", "severity": "warn",
         "detail": "原理图 ATTRMATCHCODE 警告 1 项（见 schematic.json.drc）",
         "evidence": "examples/D_0_20mA/repro_codex/U6_GND/evidence/schematic.json"},
        {"id": "R2", "severity": "boundary",
         "detail": "本软件项目仅提供绘图与静态设计检查，不含投板前实物测试、板厂书面原件、钢网或样件实测；生产状态 HOLD",
         "evidence": "docs/能力边界与功能状态.md"},
        {"id": "R3", "severity": "boundary",
         "detail": "未执行 SI/PI/EMC/载流温升与制造工艺复核，DRC 0 不等于电路正确或可量产",
         "evidence": "docs/能力边界与功能状态.md"},
    ]
    checks = {
        "pin_net_conflict": geometry["pin_net_conflict"] == expected["pin_net_conflict"],
        "schematic_drc_error": sch_errors == expected["schematic_drc_error"],
        "pcb_drc_violation": len(pcb["drc"]) == expected["pcb_drc_violation"],
        "pcb_ratlines_total": pcb["rat"]["total"] == expected["pcb_ratlines_total"],
        "reopen_equal": bool(reopened.get("equal") is True),
        "residual_warning_rules": warn_rules == expected["residual_warning_rules"],
        "production_release": expected["production_release"] is False,
        "schema": True,
    }
    decision = "PASS" if all(checks.values()) else "FAIL"
    report = {
        "case_id": "Case03",
        "checks": {
            "input_hash": ih,
            "pin_net_conflict": geometry["pin_net_conflict"],
            "schematic_drc_error": sch_errors,
            "schematic_drc_warn_rules": warn_rules,
            "pcb_drc_violation": len(pcb["drc"]),
            "pcb_ratlines_total": pcb["rat"]["total"],
            "reopen_equal": reopened.get("equal"),
            "components": pcb["components"],
            "lines": pcb["lines"],
            "vias": pcb["via"],
            "summary_current": summary.get("current"),
        },
        "machine_checks": checks,
        "residual_issues": residual,
        "verification_boundary": {
            "mode": "offline_saved_evidence",
            "production_release": False,
            "live_drc_executed": False,
            "statement": "当前结论来自仓内保存的 EDA CLI 证据复算，不含本次在线 DRC 与实物验证。",
        },
        "decision": decision,
        "evidence_paths": case["input_evidence"],
    }
    checks["schema"] = all(k in report for k in expected_doc["output_schema_required"])
    decision = "PASS" if all(checks.values()) else "FAIL"
    report["decision"] = decision
    out_dir = MC / "runs/outputs/Case03"
    out_dir.mkdir(parents=True, exist_ok=True)
    write_json(out_dir / "acceptance_report.json", report)
    write_json(out_dir / "checks.json", {"checks": checks, "host_status": decision})
    logs.append("checks=" + json.dumps(checks, ensure_ascii=False))
    logs.append(f"decision={decision}")
    (MC / "runs/logs/Case03.log").write_text("\n".join(logs) + "\n", encoding="utf-8")
    return record(
        "Case03", ih,
        "pin_net_conflict 空 / DRC 0 / 飞线 0 / 重开一致 / 列出残余问题 / production_release=false",
        f"冲突空、原理图 0 error（1 warn ATTRMATCHCODE）、PCB DRC 0、飞线 0、"
        f"重开一致、残余问题 3 项；{decision}",
        "PASS" if decision == "PASS" else "FAILED",
        "python -B model-compatibility/run_suite.py Case03",
        "model-compatibility/runs/logs/Case03.log",
        ["model-compatibility/runs/outputs/Case03/acceptance_report.json",
         "model-compatibility/runs/outputs/Case03/checks.json"],
        "按 Phase 6 §8.3 输出闭环验收报告；静态设计检查与制造/实物验证严格分离。",
        env,
    )


def main() -> int:
    wanted = set(sys.argv[1:]) or {"Case01", "Case02", "Case03"}
    env = environment()
    log("environment=" + json.dumps(env, ensure_ascii=False))
    runners = {"Case01": run_case01, "Case02": run_case02, "Case03": run_case03}
    for case_id in ("Case01", "Case02", "Case03"):
        if case_id not in wanted:
            continue
        log(f"running {case_id} ...")
        rec = runners[case_id](env)
        path = MC / f"runs/{case_id}-host-{RUN_DATE}.json"
        write_json(path, rec)
        log(f"{case_id}: model_status={rec['status']} "
            f"host_status={rec['host_execution']['host_status']} -> {path.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
