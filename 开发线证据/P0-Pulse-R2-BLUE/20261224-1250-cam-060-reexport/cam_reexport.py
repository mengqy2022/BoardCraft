"""重导出当前版一键 CAM/Gerber 并复核 USB1 槽孔 0.60 mm 刀具命令。

只读主线、只写本目录：不改 Pulse_R2_Review.zip、cam.json、契约、生产状态。
复核闭环是「主线 PCB 的 PAD.hole.height 实测 -> 导出 Drill_PTH_Through.DRL 实测」，
不硬编码期望值，也不把导出包登记成制造级放行证据。
"""
import argparse
import base64
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TOOLS = ROOT / "contest/BoardCraft/tools"
sys.path.insert(0, str(TOOLS))
from contest_pins import sha  # noqa: E402

CLI = "E:/Software/lceda-pro/lceda-pro.exe"
PROJECT = ROOT / "contest/BoardCraft/examples/F_Pulse_R2/BoardCraft_F_Pulse_R2"
OLD_ZIP = ROOT / "contest/BoardCraft/examples/F_Pulse_R2/Pulse_R2_Review.zip"
NEW_ZIP = HERE / "Pulse_R2_Review_060.zip"
FILES = ("BoardCraft_F_Pulse_R2.eprj3", "sch/Main/Main.ecfg",
         "sch/Main/P1.esch2", "pcb/PCB1.epcb2")

ACTIVATE = """
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
let pages;
for(let i=0;i<20;i++){pages=await eda.dmt_Pcb.getAllPcbsInfo(); if(pages?.length)break; await sleep(500)}
if(pages?.length!==1)throw Error('Expected single PCB');
const doc=pages[0].uuid, ui=eda.dmt_EditorControl, tab=await ui.openDocument(doc);
await Promise.race([ui.waitForDocumentReady(doc),sleep(2000)]);
await ui.activateDocument(tab);return true
"""
EXPORT = """const f=await eda.pcb_ManufactureData.getGerberFile("Pulse_R2_Review_060");
if(!f)throw Error("No Gerber");
const b=new Uint8Array(await f.arrayBuffer());
let str="";for(let i=0;i<b.length;i+=4096)str+=String.fromCharCode(...b.slice(i,i+4096));
return btoa(str)"""


def cli(*args):
    out = subprocess.run([CLI, *map(str, args)], capture_output=True, timeout=125,
                         encoding="utf-8", errors="replace", check=True).stdout
    result = json.loads(next(line for line in reversed(out.splitlines()) if line.startswith('{"ok"')))
    if result["ok"] is not True:
        raise RuntimeError(str(result.get("error"))[:240])
    return result["value"]


def export_current():
    """在隔离 headless 副本上真调一键 Gerber 导出，返回 (zip_bytes, sources_sha, tool, utc)。"""
    with tempfile.TemporaryDirectory(prefix="BoardCraft-cam-") as td:
        target = Path(td) / PROJECT.name
        sources = {}
        for rel in FILES:
            src, dst = PROJECT / rel, target / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            sources[rel] = sha(dst)
        tool = next(l.strip() for l in subprocess.run(
            [CLI, "--help"], capture_output=True, timeout=60, encoding="utf-8",
            errors="replace", check=True).stdout.splitlines() if l.strip().startswith("JLCEDA Pro "))
        sid = cli("open", "--path", target / FILES[0], "--headless", "true")["sessionId"]

        def invoke(js):
            return cli("invoke", "--session", sid, "--timeout", "105000", "--code", js)

        try:
            time.sleep(3)
            invoke(ACTIVATE)
            raw = base64.b64decode(invoke(EXPORT), validate=True)
        finally:
            cli("session", "close", "--session", sid, "--destroy")
    return raw, sources, tool, datetime.now(timezone.utc).isoformat(timespec="seconds")


def slot_pads_from_pcb():
    """从主线 PCB 实测 4 个 USB1 金属化槽 PAD 的 hole.height/width（mil -> mm）。

    epcb2 是 record stream，SLOT PAD 位于内嵌 FOOTPRINT 文档；按 (type,id) 取最后状态，
    不按 docType 分组，避免只看到 PCB 文档里的 4 个 ROUND PAD。
    """
    pads = {}
    with (PROJECT / "pcb/PCB1.epcb2").open(encoding="utf-8-sig") as f:
        for line in f:
            if not line.strip():
                continue
            head, raw = line.rstrip("\r\n").split("||", 1)
            h = json.loads(head)
            if h["type"] != "PAD":
                continue
            key = h.get("id", "")
            raw = raw.removesuffix("|")
            if raw:
                pads[key] = json.loads(raw)
            else:
                pads.pop(key, None)
    slots = []
    for uid, pad in pads.items():
        hole = pad.get("hole") or {}
        if hole.get("holeType") == "SLOT" and pad.get("plated") is True:
            slots.append({"uid": uid, "height_mil": float(hole["height"]),
                          "width_mil": float(hole["width"])})
    return sorted(slots, key=lambda x: x["uid"])


def parse_drl(text):
    """解析 Excellon：刀具表、G85 槽命令（两端坐标 -> 刀程）、X 起始钻孔行数。"""
    tools, slots, holes, current = {}, [], 0, None
    for line in text.splitlines():
        s = line.strip()
        m = re.fullmatch(r"T(\d+)C([\d.]+)", s)
        if m:
            tools[m.group(1)] = float(m.group(2))
            current = m.group(1)
            continue
        # 选刀命令形如 T02（不带 C），出现在刀具表之后、钻孔坐标之前
        sel = re.fullmatch(r"T(\d+)", s)
        if sel:
            current = sel.group(1)
            continue
        if s.startswith("X"):
            holes += 1
            m = re.fullmatch(r"X(-?[\d.]+)Y(-?[\d.]+)G85X(-?[\d.]+)Y(-?[\d.]+)", s)
            if m:
                x1, y1, x2, y2 = map(float, m.groups())
                slots.append({"tool": current, "start": [x1, y1], "end": [x2, y2],
                              "travel_mm": round(math.hypot(x2 - x1, y2 - y1), 5)})
    return {"tools": tools, "slots": slots, "hole_lines": holes, "has_metric": "METRIC" in text,
            "ends_m30": text.rstrip().endswith("M30")}


def compare_archives(new_raw, old_raw, new, old):
    """区分「结构性一致」与「导出非确定性」；返回 (detail, errors)。"""
    errors = []
    with ZipFile(BytesIO(new_raw)) as a, ZipFile(BytesIO(old_raw)) as b:
        an, bn = set(a.namelist()), set(b.namelist())
        identical = sorted(n for n in an & bn if a.read(n) == b.read(n))
        differing = sorted(n for n in an & bn if a.read(n) != b.read(n))
        detail = {"old_member_count": len(bn), "new_member_count": len(an),
                  "only_old": sorted(bn - an), "only_new": sorted(an - bn),
                  "identical_members": identical, "sha_differing_members": differing,
                  "sha_differing_count": len(differing)}
        if an != bn:
            errors.append(f"member_set_changed: only_old={sorted(bn-an)} only_new={sorted(an-bn)}")

        drills = {}
        for kind in ("PTH_Through", "NPTH_Through", "PTH_Through_Via"):
            name = f"Drill_{kind}.DRL"
            x, y = parse_drl(a.read(name).decode("ascii")), parse_drl(b.read(name).decode("ascii"))
            drills[kind] = {"new": {"tools": x["tools"], "hole_lines": x["hole_lines"],
                                     "g85": len(x["slots"])},
                            "old": {"tools": y["tools"], "hole_lines": y["hole_lines"],
                                    "g85": len(y["slots"])}}
            if x["hole_lines"] != y["hole_lines"]:
                errors.append(f"{kind}_hole_count_changed: {y['hole_lines']} -> {x['hole_lines']}")
            if kind != "PTH_Through" and x["tools"] != y["tools"]:
                errors.append(f"{kind}_tools_changed: {y['tools']} -> {x['tools']}")
        detail["drills"] = drills

        # 槽心位置必须不变：新旧 G85 按出现顺序逐条配对，比较两端坐标中点
        centers = []
        for i, (s1, s2) in enumerate(zip(new["slots"], old["slots"])):
            c1 = [(s1["start"][j] + s1["end"][j]) / 2 for j in (0, 1)]
            c2 = [(s2["start"][j] + s2["end"][j]) / 2 for j in (0, 1)]
            centers.append({"index": i, "new_center": c1, "old_center": c2,
                            "delta_mm": [round(c1[j] - c2[j], 6) for j in (0, 1)]})
            if any(abs(c1[j] - c2[j]) > 1e-4 for j in (0, 1)):
                errors.append(f"slot_center_moved[{i}]: {c2} -> {c1}")
        detail["g85_centers"] = centers

        fmt = {}
        for name in sorted(n for n in an if n.startswith("Gerber_") and n.endswith((".GTL", ".GBL", ".GTS", ".GBS", ".GTO", ".GTP", ".GKO"))):
            nx, ox = a.read(name).decode("ascii"), b.read(name).decode("ascii")
            ok = all("%FSLAX45Y45*%" in t and "%MOMM*%" in t and t.rstrip().endswith("M02*")
                     for t in (nx, ox))
            fmt[name] = {"format_stable": ok,
                         "sha_equal": hashlib.sha256(a.read(name)).hexdigest() == hashlib.sha256(b.read(name)).hexdigest()}
            if not ok:
                errors.append(f"gerber_format_changed: {name}")
        detail["gerber_format"] = fmt
        detail["non_determinism_note"] = (
            "一键导出含生成时间戳与临时副本重铺铜的非确定性，故除 PCB下单必读.txt 外成员 SHA 均变化；"
            "可判定的是钻孔刀具表/G85 槽命令/槽心/孔数/Gerber 格式，不是 zip 字节可复现性。")
    return detail, errors


def check(raw, pcb_slots, old_raw):
    """以 PCB 实测槽宽为唯一依据复核导出包；返回 (report, errors)。"""
    errors = []
    new = parse_drl(ZipFile(BytesIO(raw)).read("Drill_PTH_Through.DRL").decode("ascii"))
    old = parse_drl(ZipFile(BytesIO(old_raw)).read("Drill_PTH_Through.DRL").decode("ascii"))

    def want(name, cond, detail):
        if not cond:
            errors.append(f"{name}: {detail}")

    want("pcb_slot_count", len(pcb_slots) == 4, f"got {len(pcb_slots)}")
    mm = 0.0254
    heights = {round(s["height_mil"] * mm, 5) for s in pcb_slots}
    widths = {round(s["width_mil"] * mm, 5) for s in pcb_slots}
    want("pcb_slot_uniform", len(heights) == 1 and len(widths) == 1,
         f"heights={heights} widths={widths}")
    drill_mm = next(iter(heights)) if len(heights) == 1 else None
    slot_len_mm = next(iter(widths)) if len(widths) == 1 else None

    want("drl_format", new["has_metric"] and new["ends_m30"], "METRIC/M30 missing")
    want("g85_count", len(new["slots"]) == 4, f"got {len(new['slots'])}")
    slot_tools = {s["tool"] for s in new["slots"]}
    want("g85_single_tool", len(slot_tools) == 1, f"tools={slot_tools}")
    tool_id = next(iter(slot_tools)) if len(slot_tools) == 1 else None
    want("tool_declared", tool_id in new["tools"], f"T{tool_id} absent")
    declared = new["tools"].get(tool_id)
    want("tool_matches_pcb", declared is not None and drill_mm is not None
         and abs(declared - drill_mm) < 1e-4, f"DRL T{tool_id}C{declared} vs PCB {drill_mm}")
    travels = {s["travel_mm"] for s in new["slots"]}
    want("travel_uniform", len(travels) == 1, f"travels={travels}")
    travel = next(iter(travels)) if len(travels) == 1 else None
    want("slot_length_matches_pcb", travel is not None and declared is not None
         and slot_len_mm is not None and abs(travel + declared - slot_len_mm) < 1e-3,
         f"drill {declared} + travel {travel} != slot length {slot_len_mm}")
    want("drill_count_stable", new["hole_lines"] == old["hole_lines"],
         f"new {new['hole_lines']} vs old {old['hole_lines']}")
    want("old_zip_is_050", any(abs(v - 0.5) < 1e-6 for v in old["tools"].values()),
         f"old tools={old['tools']}")
    want("tool_revised", declared is not None and all(abs(declared - v) > 1e-4
         for v in old["tools"].values()), f"new {declared} old {old['tools']}")

    comparison, cmp_errors = compare_archives(raw, old_raw, new, old)
    errors += cmp_errors
    report = {
        "pcb_slot_pads": pcb_slots, "pcb_drill_mm": drill_mm, "pcb_slot_length_mm": slot_len_mm,
        "new_drl": new, "old_drl": old, "archive_comparison": comparison,
        "expected_from_pcb": {"tool_diameter_mm": drill_mm, "g85_travel_mm": (
            round(slot_len_mm - drill_mm, 5) if drill_mm is not None and slot_len_mm else None),
            "slot_length_mm": slot_len_mm, "g85_count": 4},
        "old_vs_new": {"old_tool_mm": old["tools"].get(tool_id),
                       "new_tool_mm": declared,
                       "old_travel_mm": sorted({s["travel_mm"] for s in old["slots"]}),
                       "new_travel_mm": sorted(travels)},
    }
    return report, errors


def self_test():
    """复核逻辑的正/负例；合成夹具仅存在于内存，不落盘、不冒充真实导出。"""
    pcb_slots = [{"uid": f"e{i}", "height_mil": 23.622, "width_mil": 47.2441} for i in range(4)]
    old_raw = OLD_ZIP.read_bytes()
    with ZipFile(BytesIO(old_raw)) as z:
        old_files = {n: z.read(n) for n in z.namelist()}
    good_drl = old_files["Drill_PTH_Through.DRL"].decode("ascii").replace("T02C0.50000", "T02C0.60000")
    # 槽心不变、刀程 0.70->0.60：两端各内缩 0.05（与真实 0.60 导出一致）
    good_drl = re.sub(r"(X[\d.]+Y)([\d.]+)(G85X[\d.]+Y)([\d.]+)",
                      lambda m: m.group(1) + f"{float(m.group(2))-0.05:.4f}" + m.group(3)
                      + f"{float(m.group(4))+0.05:.4f}", good_drl)
    buf = BytesIO()
    with ZipFile(buf, "w") as z:
        for n, b in old_files.items():
            z.writestr(n, good_drl.encode("ascii") if n == "Drill_PTH_Through.DRL" else b)
    cases = []

    def add(name, ok, detail=""):
        cases.append({"name": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    rep, errs = check(buf.getvalue(), pcb_slots, old_raw)
    add("synthetic_060_pass", not errs, ",".join(errs))
    add("expectations_from_pcb", rep["expected_from_pcb"] == {
        "tool_diameter_mm": 0.6000, "g85_travel_mm": 0.6000,
        "slot_length_mm": 1.2, "g85_count": 4}, str(rep["expected_from_pcb"]))
    rep2, errs2 = check(old_raw, pcb_slots, old_raw)
    add("reject_old_050_archive", any("tool_revised" in e for e in errs2), ",".join(errs2)[:160])
    bad_slots = [dict(s, height_mil=19.685) for s in pcb_slots]
    _, errs3 = check(buf.getvalue(), bad_slots, old_raw)
    add("reject_stale_pcb_geometry", any("tool_matches_pcb" in e for e in errs3), ",".join(errs3)[:160])
    bad_drl = good_drl.replace("G85", "G00", 1)
    buf2 = BytesIO()
    with ZipFile(buf2, "w") as z:
        for n, b in old_files.items():
            z.writestr(n, bad_drl.encode("ascii") if n == "Drill_PTH_Through.DRL" else b)
    _, errs4 = check(buf2.getvalue(), pcb_slots, old_raw)
    add("reject_missing_g85", any("g85_count" in e for e in errs4), ",".join(errs4)[:160])
    wrong = good_drl.replace("T02C0.60000", "T02C0.70000")
    buf3 = BytesIO()
    with ZipFile(buf3, "w") as z:
        for n, b in old_files.items():
            z.writestr(n, wrong.encode("ascii") if n == "Drill_PTH_Through.DRL" else b)
    _, errs5 = check(buf3.getvalue(), pcb_slots, old_raw)
    add("reject_wrong_tool_diameter", any("tool_matches_pcb" in e for e in errs5), ",".join(errs5)[:160])

    def rezip(replacements, drop=()):
        buf = BytesIO()
        with ZipFile(buf, "w") as z:
            for n, b in old_files.items():
                if n in drop:
                    continue
                z.writestr(n, replacements.get(n, b))
        return buf.getvalue()

    add("reject_npt_tool_change", any("NPTH_Through_tools_changed" in e for e in
        check(rezip({"Drill_NPTH_Through.DRL": old_files["Drill_NPTH_Through.DRL"].replace(b"T01C3.20000", b"T01C3.30000"),
                     "Drill_PTH_Through.DRL": good_drl.encode("ascii")}), pcb_slots, old_raw)[1]), "")
    shifted = re.sub(r"(X[\d.]+Y)([\d.]+)(G85X[\d.]+Y)([\d.]+)",
                     lambda m: m.group(1) + f"{float(m.group(2))+0.10:.4f}" + m.group(3) + f"{float(m.group(4))+0.10:.4f}",
                     good_drl)
    add("reject_slot_center_move", any("slot_center_moved" in e for e in
        check(rezip({"Drill_PTH_Through.DRL": shifted.encode("ascii")}), pcb_slots, old_raw)[1]), "")
    add("reject_member_set_change", any("member_set_changed" in e for e in
        check(rezip({"Drill_PTH_Through.DRL": good_drl.encode("ascii")}, drop=("Gerber_TopLayer.GTL",)),
              pcb_slots, old_raw)[1]), "")
    out = {"schema": "cam-060-reexport-probes-v1", "scope": "in-memory synthetic fixtures only",
           "probes": cases, "passed": sum(c["status"] == "PASS" for c in cases), "total": len(cases)}
    out["verdict"] = "PASS" if out["passed"] == out["total"] else "FAIL"
    (HERE / "cam_reexport_probes.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"self-test {out['verdict']} {out['passed']}/{out['total']}")
    for c in cases:
        print(f"  {c['status']:4} {c['name']}")
    return 0 if out["verdict"] == "PASS" else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--verify-only", action="store_true", help="只复核已落盘的导出包，不调 EDA")
    a = ap.parse_args()
    if a.self_test:
        return self_test()

    if a.verify_only:
        raw, sources, tool, utc = NEW_ZIP.read_bytes(), {}, "N/A (verify-only)", None
    else:
        require_new = not NEW_ZIP.exists()
        if not require_new:
            print("REFUSED: export already exists; use --verify-only")
            return 2
        raw, sources, tool, utc = export_current()

    pcb_slots = slot_pads_from_pcb()
    old_raw = OLD_ZIP.read_bytes()
    report, errors = check(raw, pcb_slots, old_raw)
    ok = not errors
    if not a.verify_only and ok:
        NEW_ZIP.write_bytes(raw)

    with ZipFile(BytesIO(raw)) as z:
        members = {n: {"bytes": len(z.read(n)), "sha256": hashlib.sha256(z.read(n)).hexdigest()}
                   for n in z.namelist()}
    out = {
        "schema": "cam-060-reexport-verdict/1", "utc": utc or datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tool": tool, "method": "CLI headless copy / pcb_ManufactureData.getGerberFile (one-click defaults)",
        "verdict": "CAM_060_REEXPORT_SLOT_CHECK_PASS" if ok else "CAM_060_REEXPORT_SLOT_CHECK_FAIL",
        "sources": sources, "pcb_sha256": sha(PROJECT / "pcb/PCB1.epcb2"),
        "old_zip": {"path": str(OLD_ZIP.relative_to(ROOT)), "sha256": hashlib.sha256(old_raw).hexdigest()},
        "new_zip": {"path": str(NEW_ZIP.relative_to(ROOT)), "sha256": hashlib.sha256(raw).hexdigest(),
                    "bytes": len(raw), "members": members},
        "slot_check": report, "errors": errors,
        "boundaries": ["主线 Pulse_R2_Review.zip 与 cam.json 未改", "不登记为制造级放行证据",
                       "生产 HOLD、不排名、分差 null、U2 blocked 不变"],
    }
    (HERE / "cam_slot_check.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (HERE / "verdict.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out["verdict"], f"members={len(members)}", f"errors={errors}")
    if ok:
        print("slot:", json.dumps(report["old_vs_new"], ensure_ascii=False))
        print("expected from PCB:", json.dumps(report["expected_from_pcb"], ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
