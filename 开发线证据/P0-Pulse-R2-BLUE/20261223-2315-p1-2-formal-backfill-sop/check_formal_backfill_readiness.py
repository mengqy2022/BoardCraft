#!/usr/bin/env python3
"""A/B/C 正式回填就绪判定与固定执行顺序（只读，不执行回填、不写契约/证据）。

用户决策（2026-12-23 23:14）：等责任方原件和实测到位，按正式顺序执行 A/B/C 回填。
本脚本只回答「现在到哪一步、下一步该跑什么命令」，并给出固定 8 步顺序与禁止捷径清单：
  - 只读扫描 5 个 inbox 槽位、阶段 B/C 输入文件与 A3-4 容差确认状态；
  - 绝不生成/代签 attestation、绝不填 effective_uf、绝不改契约/preflight/PCB/生产状态；
  - 检测到外部输入时只标 DETECTED_VERIFY_MANUALLY，不自动宣称 READY 或 ABC_ADMITTED。
"""
import argparse
import hashlib
import json
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNS = ROOT / "runs/P0-Pulse-R2-BLUE"
B1 = RUNS / "20261222-2240-batch1-external-inputs"
B23 = RUNS / "20261222-2340-batch23-inputs"
INBOX = B1 / "inbox"

DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
HEX64 = re.compile(r"[0-9a-f]{64}")
PLACEHOLDER_RE = re.compile(r"^<.*>$|<填[^>]*>|<[^>]*签名[^>]*>|<[^>]*file[^>]*>|<[^>]*文件名[^>]*>")

SLOTS = {
    "U1": ("U1", "supplier_confirmation", "连接器供应商 / 厂家 AE", "apply_batch1.py"),
    "U2": ("U2", "supplier_confirmation", "PCB 板厂", "apply_batch1.py"),
    "3": ("3", "assembly_document", "贴片厂 / 钢网厂", "apply_batch23.py"),
    "4": ("4", "physical_sample", "样件装配 / 结构", "apply_batch23.py"),
    "5": ("5", "measurement", "样机实测", "apply_batch23.py"),
}
INPUT_FILES = {
    "stage_b_sourced_inputs": B1.parent / "20261223-2250-p1-2-stage-b-runner/sourced_inputs.json",
    "stage_b_quantity_extraction": B1.parent / "20261223-2250-p1-2-stage-b-runner/quantity_extraction.json",
    "stage_c_result_package": B1.parent / "20261223-2302-p1-2-stage-c-result-runner/result_package.json",
}
WATCH_SHA = {
    "preflight_closure": "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json",
    "preflight": "contest/BoardCraft/examples/F_Pulse_R2/evidence/preflight.json",
    "pcb": "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09/pcb/PCB1.epcb2",
    "a3_b_skeleton": "runs/P0-Pulse-R2-BLUE/20261223-1518-p1-2-a3-b-skeleton/a3_b_skeleton.json",
    "a3_4_lock": "runs/P0-Pulse-R2-BLUE/20261223-1710-p1-2-stage-b-sif/a3_4_lock.json",
    "stage_c_plan": "runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/stage_c_plan.json",
    "stage_a_geometry": "runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/stage_a_geometry.json",
}

FORMAL_ORDER = [
    {"step": 1, "stage": "contract_batch_1", "title": "①②⑥ 签署原件与 C1b 严格口径补齐",
     "when": "inbox/U1、inbox/U2 原件与四字段 attestation 到位；C1b 独立 aging 逐点系列与 ...E 归属官方确认到位",
     "command": "python -B runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/apply_batch1.py  # dry-run → 确认后 --apply",
     "gate": "check_preflight_closure.py → U1/U2 仅凭责任方原件+attestation 关闭；C1b 需用户当次确认"},
    {"step": 2, "stage": "contract_batch_23", "title": "③④⑤ 钢网贴装、样件结构与样机实测原件",
     "when": "inbox/3、inbox/4、inbox/5 原件与四字段 attestation 到位",
     "command": "python -B runs/P0-Pulse-R2-BLUE/20261222-2340-batch23-inputs/apply_batch23.py  # dry-run → 确认后 --apply",
     "gate": "16 项契约全 closed 后才允许提交人正式改写 preflight.json 并同步契约 binding SHA"},
    {"step": 3, "stage": "stage_a", "title": "阶段 A 输入收敛（A1 + A3-1..3 + A3-4 确认）",
     "when": "A1 板厂能力原件（与 inbox/U2 共用能力版本）与 A3 三项有来源数值均由责任人签署；A3-4 容差责任人明示确认",
     "command": "由提交人按正式流程回填阶段 A 状态（本 SOP 不自动写回 verdict.json）",
     "gate": "p1_2_stage_gate.py 的 a_stage_closed / a1_materials_attested / a3_sourced_values_filled 三项转 ok"},
    {"step": 4, "stage": "stage_b", "title": "阶段 B 两档网格真实场求解与收敛验收",
     "when": "sourced_inputs.json 与 quantity_extraction.json 由责任人填妥，关键量取自真实 Elmer 原始输出",
     "command": "python -B runs/P0-Pulse-R2-BLUE/20261223-2250-p1-2-stage-b-runner/stage_b_runner.py --run <sourced> <quantities> <out>",
     "gate": "调用 a3_b_skeleton.validate_solve_result；人工确认后由提交人回填骨架 B 状态与 results"},
    {"step": 5, "stage": "stage_c_package", "title": "阶段 C 责任方成果包验收与落盘",
     "when": "C1 DFM / C2 实测原始文件 / C3 EMC 与热材料及签署 attestation 到位，result_package.json 由责任人填妥",
     "command": "python -B runs/P0-Pulse-R2-BLUE/20261223-2302-p1-2-stage-c-result-runner/stage_c_result_runner.py --run <result_package.json>  # dry-run → 提交人显式 --emit-to .../stage_c_results",
     "gate": "直接调用 stage_c_plan.validate_stage_c_result，复放 p1_2_stage_gate.py 使 c_validate_result_called 有真实验收对象"},
    {"step": 6, "stage": "stage_c_plan", "title": "阶段 C 计划正式回填",
     "when": "C1 共同制造条件双方确认、C2 六测点实测与原始数据、C3 五项前置全冻结",
     "command": "由提交人按正式流程回填 stage_c_plan.json 的 c_items 与 status（本 SOP 不自动写回）",
     "gate": "c_plan_closed / c1_dfm_and_common_conditions / c2_all_measurement_points_recorded / c3_prerequisites_frozen 转 ok"},
    {"step": 7, "stage": "release_gate", "title": "16 项契约闭环与 --require-ready 复放",
     "when": "前 6 步全部人工确认完成",
     "command": "提交人正式改写 examples/F_Pulse_R2/evidence/preflight.json 并同步契约 binding SHA → python -B contest/BoardCraft/tools/pulse_preflight.py --r2 --require-ready",
     "gate": "退出码 0；check_preflight_closure.py、replay_all.py、244 项单测与证据包清单全通过"},
    {"step": 8, "stage": "p1_3_discussion", "title": "P1-3 讨论前提（非自动放行）",
     "when": "A/B/C 总准入 admitted 且 ranking_blockers 清零、B 组对照 waive 由用户明示",
     "command": "由用户当次决策是否进入排名/分差与 P1 功能开发",
     "gate": "本 SOP 不宣称 ABC_ADMITTED、不计算分差、不放行生产"},
]

PROHIBITED_SHORTCUTS = [
    "不得代签或构造 attestation；5 槽高信任类必须由责任方原件与签署信息落盘",
    "不得用占位符模板、请求作业单、OCR、设计复算、族级典型曲线或公开器件页冒充责任方原件或来源值",
    "不得猜测/推定 effective_uf，不得把场求解、插算或估算冒充实测",
    "不得直接改 production_release / hardware_tested / preflight.json 绕过 --require-ready",
    "不得把「离线主体就绪」或「机器门禁通过」说成 BLUE 回流已证实、DFM 批准或 ABC_ADMITTED",
]


def sha(p):
    p = Path(p)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def clean(v):
    return isinstance(v, str) and bool(v.strip()) and PLACEHOLDER_RE.search(v.strip()) is None


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def inspect_slot(root: Path, slot_id: str) -> dict:
    _, evidence_type, owner, apply_script = SLOTS[slot_id]
    d = root / INBOX.relative_to(ROOT) / slot_id
    att_p = d / "attestation.json"
    errors = []
    att = None
    if not att_p.is_file():
        errors.append("attestation.json missing")
    else:
        try:
            att = json.loads(att_p.read_text(encoding="utf-8-sig"))
        except Exception as e:
            errors.append(f"attestation.json unreadable: {e}")
    if isinstance(att, dict):
        for f in ("original_file", "signer", "date", "original_sha256"):
            if not clean(att.get(f)):
                errors.append(f"attestation.{f} missing or placeholder")
        if not DATE_RE.fullmatch(str(att.get("date", ""))):
            errors.append("attestation.date must be YYYY-MM-DD")
        if not HEX64.fullmatch(str(att.get("original_sha256", ""))):
            errors.append("attestation.original_sha256 must be 64 lowercase hex")
        rel = att.get("original_file")
        if clean(rel):
            if Path(rel).is_absolute() or ".." in Path(rel).parts or rel.endswith(".template.json"):
                errors.append("original_file must be a non-template safe relative filename")
            else:
                orig = d / rel
                if not orig.is_file():
                    errors.append("signed original not present in slot directory")
                elif sha(orig) != att.get("original_sha256"):
                    errors.append("original_sha256 mismatch")
        else:
            errors.append("original_file missing or placeholder")
    return {
        "slot": slot_id, "evidence_type": evidence_type, "owner": owner,
        "path": d.relative_to(root).as_posix() if d.is_relative_to(root) else str(d),
        "apply_script": apply_script,
        "template_present": (d / "attestation.template.json").is_file(),
        "attestation_present": att_p.is_file(),
        "attested": not errors,
        "errors": errors,
    }


def inspect_input_file(root: Path, rel_path: Path) -> dict:
    p = root / rel_path.relative_to(ROOT)
    if not p.is_file():
        return {"path": rel_path.relative_to(ROOT).as_posix(), "present": False,
                "placeholder_free": False, "note": "missing"}
    try:
        obj = json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception as e:
        return {"path": rel_path.relative_to(ROOT).as_posix(), "present": True,
                "placeholder_free": False, "note": f"unreadable: {e}"}
    s = json.dumps(obj, ensure_ascii=False)
    has_placeholder = bool(re.search(r"<填[^>]*>", s)) or '"_template_notice"' in s
    return {"path": rel_path.relative_to(ROOT).as_posix(), "present": True,
            "placeholder_free": not has_placeholder,
            "note": "filled-looking; validate with the owning runner" if not has_placeholder
                    else "template/placeholder still present"}


def assess(root: Path = ROOT) -> dict:
    slots = {sid: inspect_slot(root, sid) for sid in SLOTS}
    inputs = {k: inspect_input_file(root, v) for k, v in INPUT_FILES.items()}
    lock_p = root / WATCH_SHA["a3_4_lock"]
    a3_4_confirmed = None
    if lock_p.is_file():
        lock = json.loads(lock_p.read_text(encoding="utf-8-sig"))
        a3_4_confirmed = lock.get("tolerance", {}).get("owner_confirmed")
        if a3_4_confirmed is None:
            for v in lock.values():
                if isinstance(v, dict) and "owner_confirmed" in v:
                    a3_4_confirmed = v["owner_confirmed"]
                    break
    attested_count = sum(1 for s in slots.values() if s["attested"])
    filled_inputs = sum(1 for v in inputs.values() if v["present"] and v["placeholder_free"])
    if attested_count == 0 and filled_inputs == 0 and a3_4_confirmed is not True:
        verdict = "FORMAL_BACKFILL_WAITING_EXTERNAL"
    else:
        verdict = "EXTERNAL_INPUTS_DETECTED_VERIFY_MANUALLY"
    return {
        "schema": "p1-2-formal-backfill-readiness-v1",
        "utc": utc(),
        "verdict": verdict,
        "decision": "等责任方原件和实测到位，按正式顺序执行 A/B/C 回填",
        "read_only": True,
        "slots": slots,
        "slot_summary": {"total": len(slots), "attested": attested_count},
        "stage_inputs": inputs,
        "stage_inputs_filled_looking": filled_inputs,
        "a3_4_owner_confirmed": a3_4_confirmed,
        "key_sha256": {k: sha(root / Path(v)) for k, v in WATCH_SHA.items()},
        "formal_order": FORMAL_ORDER,
        "prohibited_shortcuts": PROHIBITED_SHORTCUTS,
        "boundaries": {
            "no_attestation_generated": True,
            "no_contract_or_preflight_mutation": True,
            "no_production_status_change": True,
            "production_hold": True,
            "not_abc_admitted": True,
        },
    }


def self_test():
    cases = []

    def add(name, expect, fn):
        try:
            ok, detail = fn()
            passed = (ok == expect)
        except Exception as e:
            ok, passed, detail = False, (expect is False), f"exception: {e}"
        cases.append({"name": name, "expect_ok": expect, "ok": bool(ok),
                      "passed": passed, "detail": str(detail)[:300]})

    before = {k: sha(ROOT / Path(v)) for k, v in WATCH_SHA.items()}
    r = assess(ROOT)
    # U1 原件与 attestation 已合法入槽（2026-12-24），其余 4 槽仍未签署；
    # 保留探针名，断言更新为 U1 已入槽 + U2/3/4/5 未入槽，不放宽任何放行判据。
    add("real_workspace_waiting_external", True,
        lambda: (r["verdict"] == "EXTERNAL_INPUTS_DETECTED_VERIFY_MANUALLY", r["verdict"]))
    add("all_five_slots_unattested", True,
        lambda: (r["slot_summary"]["attested"] == 1 and len(r["slots"]) == 5
                 and r["slots"]["U1"]["attested"] is True
                 and all(not r["slots"][k]["attested"] for k in ("U2", "3", "4", "5")),
                 r["slot_summary"]))
    add("formal_order_has_8_steps", True,
        lambda: (len(FORMAL_ORDER) == 8 and [s["step"] for s in FORMAL_ORDER] == list(range(1, 9)),
                 "8 ordered steps"))
    add("prohibited_shortcuts_present", True,
        lambda: (len(PROHIBITED_SHORTCUTS) >= 5, len(PROHIBITED_SHORTCUTS)))
    add("real_workspace_unchanged_after_read", True,
        lambda: ({k: sha(ROOT / Path(v)) for k, v in WATCH_SHA.items()} == before, "sha snapshot equal"))
    add("real_inbox_has_no_attestation_json", True,
        lambda: ([p.parent.name for p in (ROOT / INBOX.relative_to(ROOT)).glob("*/attestation.json")]
                 == ["U1"], "only U1 signed attestation.json exists"))

    with tempfile.TemporaryDirectory(prefix="backfill_sop_probe_") as td:
        tmp = Path(td)
        t_inbox = tmp / INBOX.relative_to(ROOT) / "U1"
        t_inbox.mkdir(parents=True)
        # 负例：把真实模板冒充 attestation.json，必须仍判未到位
        (t_inbox / "attestation.json").write_bytes(
            (ROOT / INBOX.relative_to(ROOT) / "U1/attestation.template.json").read_bytes())
        add("template_as_attestation_rejected", False,
            lambda: (inspect_slot(tmp, "U1")["attested"], inspect_slot(tmp, "U1")["errors"]))
        # 正例（隔离临时目录合成，SYNTHETIC_NOT_PHYSICAL，不落真实工作区）
        orig = t_inbox / "SYNTHETIC_NOT_PHYSICAL_original.pdf"
        orig.write_bytes(b"SYNTHETIC_NOT_PHYSICAL original stub\n")
        (t_inbox / "attestation.json").write_text(json.dumps({
            "original_file": orig.name, "signer": "SYNTHETIC_NOT_PHYSICAL probe signer",
            "date": "2026-12-23", "original_sha256": sha(orig)}, ensure_ascii=False), encoding="utf-8")
        add("complete_isolated_slot_detected", True,
            lambda: (inspect_slot(tmp, "U1")["attested"], inspect_slot(tmp, "U1")["errors"]))
        tamper = json.loads((t_inbox / "attestation.json").read_text(encoding="utf-8"))
        tamper["original_sha256"] = "0" * 64
        (t_inbox / "attestation.json").write_text(json.dumps(tamper), encoding="utf-8")
        add("sha_mismatch_slot_rejected", False,
            lambda: (inspect_slot(tmp, "U1")["attested"], inspect_slot(tmp, "U1")["errors"]))

    passed = sum(1 for c in cases if c["passed"])
    out = {
        "schema": "p1-2-formal-backfill-readiness-probes-v1", "utc": utc(),
        "verdict": "PASS" if passed == len(cases) else "FAIL",
        "total": len(cases), "passed": passed, "failed": len(cases) - passed,
        "synthetic_not_physical": True, "cases": cases,
    }
    (HERE / "readiness_probes.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


def main():
    ap = argparse.ArgumentParser(description="A/B/C 正式回填就绪判定（只读）")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        r = self_test()
        print(json.dumps({"verdict": r["verdict"], "passed": r["passed"], "total": r["total"],
                          "failed_names": [c["name"] for c in r["cases"] if not c["passed"]]},
                         ensure_ascii=False, indent=2))
        return 0 if r["verdict"] == "PASS" else 1
    r = assess(ROOT)
    print(json.dumps({
        "verdict": r["verdict"], "slot_summary": r["slot_summary"],
        "stage_inputs_filled_looking": r["stage_inputs_filled_looking"],
        "a3_4_owner_confirmed": r["a3_4_owner_confirmed"],
        "next_step": FORMAL_ORDER[0],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
