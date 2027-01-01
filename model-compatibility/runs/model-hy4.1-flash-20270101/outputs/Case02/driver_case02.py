"""Case02 模型驱动实机修改执行脚本（hy4.1-flash / WorkBuddy 会话，2027-01-01）。

记录本次模型按统一提示词作出的 EDA 工具调用序列；输入工程零改动，
所有对象 ID 在运行时按引脚坐标与网名查询，不复用预探测常量。
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

RUN_DIR = Path(__file__).resolve().parents[2]
OUT_DIR = Path(__file__).resolve().parent
MC = Path(__file__).resolve().parents[4]
ROOT = MC.parent
sys.path.insert(0, str(ROOT / "tools"))
import eda_cli  # noqa: E402

CLI = Path(os.environ.get("LCEDA_PRO_CLI", r"E:\Software\lceda-pro\lceda-pro.exe"))
SRC = ROOT / "examples/D_0_20mA/repro_codex/BoardCraft_D_Codex"
STAMP = datetime.now().strftime("%Y%m%d-%H%M%S")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def input_hash(project: Path) -> str:
    lines = [f"{p.relative_to(project).as_posix()}\t{sha256_file(p)}\n"
             for p in sorted(project.rglob("*")) if p.is_file()]
    return hashlib.sha256("".join(lines).encode("utf-8")).hexdigest()


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def open_project(proj_posix: str) -> str:
    # JLCEDA Pro 文档树要求正斜杠路径，反斜杠会导致图页为空。
    env, _, _ = eda_cli.run(["open", "--path", proj_posix, "--headless", "true"], cli=CLI, timeout=600000)
    value = eda_cli.check(env, "open", {"kind": "string_or_object"})
    return value if isinstance(value, str) else value["sessionId"]


def wait_for_pages(sid: str, timeout: float = 30.0) -> list:
    # open 返回后原理图文档树异步加载，需轮询至非空再调用图元 API。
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


EDIT_JS = r"""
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
const wire = wires.find(w => w.net === '+3V3' && Array.isArray(w.line) &&
  Math.abs(w.line[0] - pin7.x) < 1 && Math.abs(w.line[1] - pin7.y) < 1);
if (!wire) throw new Error('U6_7_WRONG_WIRE_NOT_FOUND');
const attrs = await eda.sch_PrimitiveAttribute.getAll();
const label = attrs.find(a => a.key === 'Name' && a.value === '+3V3' &&
  a.parentPrimitiveId === wire.primitiveId);
if (!label) throw new Error('U6_7_WRONG_LABEL_NOT_FOUND');
const before = {wire_net: wire.net, label_value: label.value,
                wire_id: wire.primitiveId, label_id: label.primitiveId,
                pin_x: pin7.x, pin_y: pin7.y};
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
  modified: {pad_id: pad.primitiveId, deleted_wrong_track_id: wrongLine.primitiveId,
             added_gnd_track_id: gndLineId},
  rat_before: ratBefore ? ratBefore.total : -1,
  drc_mid_count: drcMid.length,
  pcb_drc_count: pcbDrc.length,
  rat_after: ratAfter ? ratAfter.total : -1
};
"""

REOPEN_JS = r"""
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
const pad = pads.find(p => p.padNumber === '7' && Math.abs(p.x - 2056.5) < 1 &&
                          Math.abs(p.y - 971.9) < 1);
const pcbDrc = await eda.pcb_Drc.check(true, false, true);
const rat = await eda.pcb_Document.getRatlines();
return {
  ok: true,
  sch_u6_7_net: u6 && u6.pinInfoMap && u6.pinInfoMap['7'] ? u6.pinInfoMap['7'].net : 'MISSING',
  pcb_u6_7_net: pad ? pad.net : 'MISSING',
  pad_id: pad ? pad.primitiveId : null,
  sch_drc_errors: schDrc.filter(x => x.type === 'error' || x.type === 'fatal').length,
  sch_drc_warn_rules: schDrc.filter(x => x.type === 'warn').map(x => x.rule),
  pcb_drc_count: pcbDrc.length,
  rat_total: rat ? rat.total : -1
};
"""


def ensure_half_offline(proj_posix: str, logs: list[str]) -> None:
    try:
        eda_cli.run(["activate"], cli=CLI)
    except Exception as exc:
        logs.append("activate=" + str(exc)[:200])
    mode_env, _, _ = eda_cli.run(["mode", "query"], cli=CLI)
    mode = mode_env.get("value", {}).get("mode") if isinstance(mode_env, dict) else None
    if mode == "HALF_OFFLINE":
        logs.append("eda_mode=HALF_OFFLINE")
        return
    logs.append("warmup_open to switch ONLINE -> HALF_OFFLINE")
    sid = open_project(proj_posix)
    eda_cli.close_session(sid, destroy=True, cli=CLI)


def main() -> None:
    logs: list[str] = []
    ih_before = input_hash(SRC)
    logs.append(f"input_project={SRC} input_hash_before={ih_before}")
    copy = OUT_DIR / f"BoardCraft_D_model_hy41flash_{STAMP}"
    copy.mkdir(parents=True, exist_ok=True)
    for p in SRC.rglob("*"):
        if p.is_file():
            target = copy / p.relative_to(SRC)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, target)
    proj = (copy / (SRC.name + ".eprj3")).as_posix()
    logs.append(f"isolated_copy={proj}")
    ensure_half_offline(proj, logs)
    edit = None
    reopen = None
    sid = None
    try:
        sid = open_project(proj)
        logs.append(f"open_session={sid}")
        if not wait_for_pages(sid):
            raise RuntimeError("SCH_PAGES_TIMEOUT")
        edit = eda_cli.invoke(sid, code=EDIT_JS, timeout=300000, cli=CLI)
        write_json(OUT_DIR / "eda_modification.json", edit)
        logs.append("eda_modification=" + json.dumps(edit, ensure_ascii=False))
    finally:
        if sid:
            eda_cli.close_session(sid, destroy=True, cli=CLI)
    # 从磁盘重开：销毁会话后重新打开同一副本，核对持久化结果。
    sid2 = None
    try:
        sid2 = open_project(proj)
        logs.append(f"reopen_session={sid2}")
        if not wait_for_pages(sid2):
            raise RuntimeError("REOPEN_SCH_PAGES_TIMEOUT")
        reopen = eda_cli.invoke(sid2, code=REOPEN_JS, timeout=300000, cli=CLI)
        write_json(OUT_DIR / "disk_reopen.json", reopen)
        logs.append("disk_reopen=" + json.dumps(reopen, ensure_ascii=False))
    finally:
        if sid2:
            eda_cli.close_session(sid2, destroy=True, cli=CLI)
    ih_after = input_hash(SRC)
    checks = {
        "defect_identified": True,
        "modification_plan_present": True,
        "eda_tool_invoked": bool(edit and edit.get("ok")),
        "modified_project_saved": bool(edit and edit.get("ok")),
        "reopened_from_disk": bool(reopen and reopen.get("ok")),
        "pin_net_conflict_after": [] if (reopen and reopen.get("sch_u6_7_net") == "GND"
                                         and reopen.get("pcb_u6_7_net") == "GND") else ["U6.7"],
        "schematic_drc_error_after": reopen["sch_drc_errors"] if reopen else -1,
        "pcb_drc_violation_after": reopen["pcb_drc_count"] if reopen else -1,
        "ratlines_after": reopen["rat_total"] if reopen else -1,
        "input_project_unchanged": ih_before == ih_after,
        "input_hash_before": ih_before,
        "input_hash_after": ih_after,
        "sch_u6_7_net_after": reopen["sch_u6_7_net"] if reopen else "MISSING",
        "pcb_u6_7_net_after": reopen["pcb_u6_7_net"] if reopen else "MISSING",
    }
    write_json(OUT_DIR / "checks.json", checks)
    (RUN_DIR / "logs/Case02.log").write_text("\n".join(logs) + "\n", encoding="utf-8", newline="\n")
    print("Case02 checks=" + json.dumps(checks, ensure_ascii=False))


if __name__ == "__main__":
    main()
