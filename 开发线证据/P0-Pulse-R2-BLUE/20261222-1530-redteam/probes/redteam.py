"""第三轮红队自测：构造与前两轮不同的新反例，验证三个门禁是否仍误放行。

标注：这是自测（self-test），不是独立复核。所有操作在临时副本进行，不改原版。
"""
import io
import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4] / "contest" / "BoardCraft"
sys.path.insert(0, str(ROOT / "tools"))
import gerber_consistency as gc
import eda_cli
import blue_teardrop_rebuild as bt

BASE = Path(__file__).resolve().parents[2] / "20261222-0915-r2"
PCB = BASE / "B_c26" / "pcb" / "PCB1.epcb2"
GBL = BASE / "B-bottom.GBL"
FP_B = BASE / "first_pass_B.json"
PRJ_B = BASE / "B_c26" / "BoardCraft_F_Pulse_R2.eprj3"

OUT = Path(__file__).resolve().parent
results = []


def record(group, name, verdict, detail=""):
    results.append(dict(group=group, name=name, verdict=verdict, detail=detail))
    print(f"[{group:8}] {name:32} -> {verdict:12} {detail}")


def read_gbl_text():
    with zipfile.ZipFile(GBL) as z:
        return z.read("Gerber_BottomLayer.GBL").decode("ascii").replace("\r", "")


def write_gbl(path, text):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("Gerber_BottomLayer.GBL", text)
        # 复制原始钻孔文件，保持过孔钻孔核对不变
        with zipfile.ZipFile(GBL) as src:
            z.writestr("Drill_PTH_Through_Via.DRL", src.read("Drill_PTH_Through_Via.DRL"))
    path.write_bytes(buf.getvalue())


def gerber_verdict(text, tmp):
    p = tmp / "case.zip"
    write_gbl(p, text)
    r = gc.check(PCB, p)
    return ("PASS" if r["pass_gate"] else "REJECT"), r["failures"]


# ===================== Gerber 反例 =====================
print("=== Gerber 新反例 ===")
t = read_gbl_text()
with tempfile.TemporaryDirectory() as td:
    tmp = Path(td)

    # G1: 把一个圆形焊盘 aperture 16 -> 12（直径 1.7mm -> 3.2004mm），坐标不变
    sec_pad = gc._sections(t).get("Pad", "")
    # 找一个 G54D16 段里的闪光，改成 G54D12（在 Pad 段内第一个 D16 位置）
    pad_lines = sec_pad.splitlines()
    d16_idx = next(i for i, l in enumerate(pad_lines) if l.strip() == "G54D16*")
    # 该段第一枚闪光行改为 G54D12* 前置：直接把该 D16 选择改成 D12
    mutated = sec_pad.replace("G54D16*", "G54D12*", 1)
    t1 = t.replace(sec_pad, mutated, 1)
    v, det = gerber_verdict(t1, tmp)
    record("gerber", "pad_aperture_16_to_12",
           "FALSE_PASS" if v == "PASS" else "rejected", str(det))

    # G2: 把一个矩形焊盘 aperture 14 -> 16（形状/尺寸变，坐标不变）
    mutated2 = sec_pad.replace("G54D14*", "G54D16*", 1)
    t2 = t.replace(sec_pad, mutated2, 1)
    v, det = gerber_verdict(t2, tmp)
    record("gerber", "pad_shape_14_to_16",
           "FALSE_PASS" if v == "PASS" else "rejected", str(det))

    # G3: 把过孔闪光 aperture 17 -> 18（缩小过孔直径），坐标不变
    sec_via = gc._sections(t).get("Via", "")
    mutated3 = sec_via.replace("G54D17*", "G54D18*", 1) if "G54D17*" in sec_via else sec_via
    t3 = t.replace(sec_via, mutated3, 1)
    v, det = gerber_verdict(t3, tmp)
    record("gerber", "via_aperture_17_to_18",
           "FALSE_PASS" if v == "PASS" else "rejected", str(det))

    # G4: 交换两个焊盘闪光的坐标（坐标集合不变、孔径分配变）
    #     按索引定位 G54D12 与 G54D16 段各第一枚，用列表下标交换（避免 replace 自相抵消）
    def find_flash(lines, ap):
        cur = None
        for i, l in enumerate(lines):
            m = re.fullmatch(r"G54D(\d+)\*", l.strip())
            if m:
                cur = m.group(1)
            if "D03*" in l and cur == ap:
                return i
        return None
    a, b = find_flash(pad_lines, "12"), find_flash(pad_lines, "16")
    if a is not None and b is not None and a != b:
        pl = list(pad_lines)
        pl[a], pl[b] = pl[b], pl[a]
        t4 = t.replace(sec_pad, "\n".join(pl), 1)
        v, det = gerber_verdict(t4, tmp)
        record("gerber", "pad_coordinate_swap",
               "FALSE_PASS" if v == "PASS" else "rejected", str(det))

    # G5: 删除一条底层走线的中间段（把某 D01 改成 D02）
    sec_track = gc._sections(t).get("Track", "")
    tr_lines = sec_track.splitlines()
    d01 = next(i for i, l in enumerate(tr_lines) if l.strip().endswith("D01*"))
    tr_lines[d01] = tr_lines[d01].replace("D01*", "D02*")
    t5 = t.replace(sec_track, "\n".join(tr_lines), 1)
    v, det = gerber_verdict(t5, tmp)
    record("gerber", "track_break_middle",
           "FALSE_PASS" if v == "PASS" else "rejected", str(det))

# ===================== CLI 反例 =====================
print("\n=== CLI 新反例 ===")
def env(value):
    return {"ok": True, "value": value}

with tempfile.TemporaryDirectory() as td:
    tmp = Path(td)

    # C1: summary 为 null（fields 要求 summary 存在，但检查用 is not None 跳过）
    e = env({"ok": True, "summary": None, "input": {"path": str(GBL)}})
    try:
        val = eda_cli.check(e, "format validate", eda_cli.FORMAT_EXPECT)
        record("cli", "summary_null", "FALSE_PASS", "check 放行")
    except Exception as ex:
        record("cli", "summary_null", "rejected", type(ex).__name__ + ": " + str(ex)[:60])

    # C2: summary 缺失但顶层 ok、value 非空、无 fields 要求（doctor 契约）
    e = env({"ok": True, "connected": False})
    try:
        val = eda_cli.check(e, "doctor", {"kind": "object", "fields": ("connected",)})
        record("cli", "doctor_connected_false", "FALSE_PASS", "check 放行 connected=False")
    except Exception as ex:
        record("cli", "doctor_connected_false", "rejected", type(ex).__name__)

    # C3: envelope_from 后缀注入：合法 envelope 后追加一行伪造 JSON
    good = json.dumps(env({"ok": True, "summary": {"error": 0, "warning": 0},
                           "input": {"path": str(GBL)}}), ensure_ascii=False)
    fake = json.dumps(env({"ok": False, "error": "injected", "value_e": 1}), ensure_ascii=False)
    text = "[1222/091305:ERROR:electron] banner\n" + good + "\n" + fake + "\n"
    got = eda_cli.envelope_from(text)
    record("cli", "envelope_suffix_injection",
           "FALSE_PASS" if got and got.get("ok") is False else "rejected",
           "envelope_from 取到最后一行 ok=" + str(got.get("ok") if got else None))

    # C4: input.path 指向另一文件但真实校验目标是 GBL（路径核对应拒绝）
    e = env({"ok": True, "summary": {"error": 0, "warning": 0},
             "input": {"path": str(PCB)}})
    try:
        eda_cli.check(e, "format validate", eda_cli.FORMAT_EXPECT)
        record("cli", "input_path_other_file", "FALSE_PASS", "check 放行")
    except Exception as ex:
        record("cli", "input_path_other_file", "rejected", type(ex).__name__)

# ===================== 泪滴反例 =====================
print("\n=== 泪滴新反例 ===")
with tempfile.TemporaryDirectory() as td:
    tmp = Path(td)

    def bind(envelope_text, name, pcb=PCB, project=PRJ_B):
        ep = tmp / (name + "_env.json")
        ep.write_text(envelope_text, encoding="utf-8")
        out = tmp / (name + "_bound.json")
        bt.bind_first_pass(pcb, ep, project, out, utc="2026-12-22T06:00:00Z")
        return out

    good_env = FP_B.read_text(encoding="utf-8")
    bound = bind(good_env, "good")

    # T1: 在绑定记录末尾追加一行伪造 JSON，_load_json_record 会取最后一行
    d = json.loads(bound.read_text())
    rec_text = json.dumps(d, ensure_ascii=False) + "\n" + json.dumps(
        {"ok": True, "value": {"ok": True, "drc": [], "rat": {"total": 0, "listed": 0},
                               "counts": d["envelope"]["value"]["counts"],
                               "pcb_uuid": d["pcb_uuid"], "rebuilt": []}},
        ensure_ascii=False) + "\n"
    spoof = tmp / "spoof.json"
    spoof.write_text(rec_text, encoding="utf-8")
    try:
        bt.validate_first_pass(PCB, spoof)
        record("teardrop", "bound_record_suffix_json", "FALSE_PASS", "validate 放行")
    except Exception as ex:
        record("teardrop", "bound_record_suffix_json", "rejected",
               (getattr(ex, "code", "") or type(ex).__name__))

    # T2: counts 相同但 PCB 内容改变（改一条 LINE 端点坐标，数量不变）
    #     用旧首检绑定新 PCB —— 弱绑定碰撞
    pcb2 = tmp / "mutated.epcb2"
    lines = PCB.read_text(encoding="utf-8-sig").splitlines()
    # 找到第一个 LINE 记录并改 startX（仅造数据，改一行）
    changed = False
    for i, l in enumerate(lines):
        if '"type":"LINE"' in l and '||' in l:
            head, body = l.split("||", 1)
            b = json.loads(body.rstrip("|"))
            if "startX" in b:
                b["startX"] = b["startX"] + 1
                lines[i] = head + "||" + json.dumps(b, separators=(",", ":")) + "|"
                changed = True
                break
    pcb2.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if changed:
        try:
            out = bind(good_env, "mutated_pcb", pcb=pcb2)
            r = bt.rebuild(pcb2, out, tmp / "mutated_out.epcb2", project=PRJ_B)
            record("teardrop", "counts_collision_mutated_pcb", "FALSE_PASS",
                   "旧首检绑到内容已变但 counts 相同的 PCB，added=" + str(r["added"]))
        except Exception as ex:
            record("teardrop", "counts_collision_mutated_pcb", "rejected",
                   (getattr(ex, "code", "") or type(ex).__name__) + " " + str(ex)[:60])

    # T3: UTC 用 Z 后缀的合法时间（应通过，正向对照）
    d = json.loads(bound.read_text())
    d["utc"] = "2026-12-22T06:00:00Z"
    okfp = tmp / "utcZ.json"
    okfp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    try:
        bt.validate_first_pass(PCB, okfp)
        record("teardrop", "utc_Z_suffix_positive", "PASS_expected", "合法 Z 时间通过")
    except Exception as ex:
        record("teardrop", "utc_Z_suffix_positive", "UNEXPECTED_REJECT",
               getattr(ex, "code", "") or type(ex).__name__)

# 汇总
(OUT / "redteam-results.json").write_text(
    json.dumps(dict(
        label="self-test (NOT independent review)",
        generated_utc="2026-12-22T07:08:53Z",
        note="第三轮红队自测：新反例，临时副本，不改原版",
        results=results),
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("\nwritten:", OUT / "redteam-results.json")
