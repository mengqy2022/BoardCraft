#!/usr/bin/env python
"""P1-2 阶段 A 正式测试执行清单：只读状态构建 + 绑定校验 + 隔离副本正反探针。

只写本目录的 stage_a_checklist.json 与 stage_a_checklist_probes.json；
绝不写回契约、preflight、5 槽、A/B/C 落盘证据、PCB 或任何主线文件。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]

BINDINGS = {
    "pcb": "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09/pcb/PCB1.epcb2",
    "closure_contract": "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json",
    "preflight": "contest/BoardCraft/examples/F_Pulse_R2/evidence/preflight.json",
    "a2_geometry": "runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/stage_a_geometry.json",
    "a3_b_skeleton": "runs/P0-Pulse-R2-BLUE/20261223-1518-p1-2-a3-b-skeleton/a3_b_skeleton.json",
    "a3_4_lock": "runs/P0-Pulse-R2-BLUE/20261223-1710-p1-2-stage-b-sif/a3_4_lock.json",
    "sif_template_manifest": "runs/P0-Pulse-R2-BLUE/20261223-1710-p1-2-stage-b-sif/sif_template_manifest.json",
    "stage_abc_gate": "runs/P0-Pulse-R2-BLUE/20261223-1647-p1-2-stage-gate/p1_2_stage_gate.json",
    "p1_readiness": "runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/p1_readiness.json",
}

EXPECTED_SHA = {
    "pcb": "2e186399c2d2df3456c3bb820daac289cdf39eb3c32e5c9359c0058f2a280ab3",
    "closure_contract": "b9e1402c6295b564fc2a389de1b5d6e4ffecad3484342f81b58846467bbc4905",
    "preflight": "4ffde6de2acbf7aef26a5e9101b105df8335298c58a6210f29098777de10cc1a",
    "a2_geometry": "833c285a144c14e354afa265f8cf4c897ce3f89e7cc687da8183fef94476b673",
    "a3_b_skeleton": "cbe069e78967dc43334edb3a8f47869d128bfd2e9e497097a013812f2af6ad84",
    "a3_4_lock": "766ad050d89bb5fa6cc8e12798de21b70bd36350612fb13d402ceb33daeefe3c",
    "sif_template_manifest": "518512dcb74b96f2df59d8d0b26bd0993dcb45fe063b126b1a40e64181793338",
    "stage_abc_gate": "97a05654c49a006f7f5f56b8aa4da4ef0e25cd49acbadabad9e4e1f4b672ac48",
    "p1_readiness": "37e5c1b3eeb78326172a8fe6c815f0d46a69b5218fc8d8c6942c99d78e4a9930",
}

CONTEXT = {
    "deferred": "runs/P0-Pulse-R2-BLUE/20261223-2207-deferred-to-formal-test/deferred_to_formal_test.json",
    "sop_readme": "runs/P0-Pulse-R2-BLUE/20261223-2315-p1-2-formal-backfill-sop/README.md",
    "runner_readme": "runs/P0-Pulse-R2-BLUE/20261223-2335-p1-2-stage-a-input-runner/README.md",
    "runner_state": "runs/P0-Pulse-R2-BLUE/20261223-2335-p1-2-stage-a-input-runner/runner_state.json",
    "inputs_template": "runs/P0-Pulse-R2-BLUE/20261223-2335-p1-2-stage-a-input-runner/stage_a_inputs.template.json",
    "plan": "runs/P0-Pulse-R2-BLUE/20261222-2350-p1-2-plan/PLAN.md",
}

REQUEST_DOCS = {
    "U1": "runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/requests/U1_supplier_confirmation.md",
    "U2": "runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/requests/U2_pcb_fab_confirmation.md",
    "C1b": "runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/requests/C1b_datasheet_request.md",
    "slot_3": "runs/P0-Pulse-R2-BLUE/20261222-2340-batch23-inputs/requests/B2_3_stencil_assembly.md",
    "slot_4": "runs/P0-Pulse-R2-BLUE/20261222-2340-batch23-inputs/requests/B2_4_sample_mechanical.md",
    "slot_5": "runs/P0-Pulse-R2-BLUE/20261222-2340-batch23-inputs/requests/B3_5_prototype_measurement.md",
    "C1_dfm": "runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/requests/C1_fab_assembly_dfm.md",
    "C2_measurement": "runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/requests/C2_prototype_measurement.md",
    "C3_emc_thermal": "runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/requests/C3_emc_thermal_plan.md",
}

INBOX = "runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/inbox"
SLOTS = {k: f"{INBOX}/{k}" for k in ("U1", "U2", "3", "4", "5")}

ITEMS = [
    dict(id="FT-0.1", sop_step=0, group="开工前复放", title="清单自检与 errors 为空",
         kind="replay_now", owner="提交人", acceptance="--self-test 全 PASS，errors=[]"),
    dict(id="FT-0.2", sop_step=0, group="开工前复放", title="9 份关键文件 SHA 绑定一致",
         kind="replay_now", owner="提交人", acceptance="binding_chain.drift=[]"),
    dict(id="FT-0.3", sop_step=0, group="开工前复放", title="9 份作业单在位",
         kind="replay_now", owner="提交人", acceptance="missing_request_docs=[]"),
    dict(id="FT-1.1", sop_step=1, group="前置·契约批次1", title="U2 板厂能力原件与 attestation 入槽",
         kind="deferred", owner="板厂/提交人", acceptance="四字段合规且原件 SHA 一致，U2 判据 closed"),
    dict(id="FT-1.2", sop_step=1, group="前置·契约批次1", title="C1b 厂家逐点数据与严格口径",
         kind="deferred", owner="厂家/用户", acceptance="逐点系列与 ...E 归属官方确认，--accept-c1b 明示"),
    dict(id="FT-2.1", sop_step=2, group="前置·契约批次2/3", title="3/4/5 原件与 16 项全 closed",
         kind="deferred", owner="责任方/提交人", acceptance="check_preflight_closure 16/16 closed"),
    dict(id="FT-3.1", sop_step=3, group="阶段A回填", title="A1 层叠与材料（与 U2 共用同一份原件）",
         kind="deferred", owner="板厂/求解责任人", acceptance="a1_capability 全字段非占位且 SHA 与 U2 原件一致"),
    dict(id="FT-3.2", sop_step=3, group="阶段A回填", title="A3-4 容差与 GND 口径确认",
         kind="deferred", owner="求解责任人", acceptance="owner_confirmed=true、pct 三项仍为 10.0、GND ack=true"),
    dict(id="FT-3.3", sop_step=3, group="阶段A回填", title="A3-1/A3-2/A3-3 有来源数值",
         kind="deferred", owner="设计侧", acceptance="validate_a3_sourced 通过，附 citation/source_file/source_sha256"),
    dict(id="FT-3.4", sop_step=3, group="阶段A回填", title="执行器 --run 只读验收",
         kind="deferred", owner="提交人", acceptance="DRY_RUN_VALIDATED 且 errors=[]；空白模板仍 REFUSED_PAYLOAD"),
    dict(id="FT-3.5", sop_step=3, group="阶段A回填", title="人工确认后由提交人回填阶段 A 状态与锁",
         kind="deferred", owner="用户确认/提交人", acceptance="stage_a.status 不再是 PARTIAL_A2_A3_REGISTERED_ONLY"),
    dict(id="FT-3.6", sop_step=3, group="阶段A回填", title="复放总准入与阶段 B 执行器",
         kind="deferred", owner="提交人", acceptance="A 的 3 项阻断转 ok，validate_solve_result 通过"),
    dict(id="FT-4.1", sop_step=3, group="关闭判据", title="stage_a.ok=true",
         kind="criteria", owner="门禁", acceptance="p1_2_stage_gate.json stage_a.ok=true"),
    dict(id="FT-4.2", sop_step=3, group="关闭判据", title="A2 绑定链与负例探针仍通过",
         kind="criteria", owner="门禁", acceptance="a2_binds_pcb / a2_verdict_binds_pcb ok，6/6"),
    dict(id="FT-4.3", sop_step=3, group="关闭判据", title="生产 HOLD 完整",
         kind="criteria", owner="门禁", acceptance="--require-ready 退出 2，effective_uf 全 null，仍 ABC_NOT_ADMITTED"),
]

REDLINES = [
    "不得代签或构造 attestation",
    "不得用模板/作业单/OCR/设计复算/族级典型曲线/公开器件页冒充原件或来源值",
    "不得猜测 effective_uf，不得把场求解/插算/估算冒充实测",
    "不得直接改 production_release / hardware_tested / preflight.json 绕过 --require-ready",
    "不得把离线主体就绪或机器门禁通过说成 BLUE 回流已证实 / DFM 批准 / ABC_ADMITTED",
    "不得跳步或并行关闭依赖；A1 与 U2 必须同一份原件",
]


def sha(p: Path):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def load(p: Path):
    """被篡改或非 JSON 的绑定文件返回空字典，交由 SHA 漂移与其它状态检查拒绝。"""
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, UnicodeError):
        return {}


def valid_attestation(folder: Path):
    """四字段非占位 + 日期格式 + 原件同目录且 SHA 实测一致。模板一律判 False。"""
    p = folder / "attestation.json"
    if not p.is_file():
        return False, "missing_attestation"
    d = load(p)
    signer, date, digest = d.get("signer"), d.get("date"), d.get("original_sha256")
    original = d.get("original_file")
    if not all(isinstance(x, str) and x and not x.startswith("<") for x in (signer, date, original)):
        return False, "placeholder_or_missing_field"
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        return False, "bad_date_format"
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        return False, "bad_original_sha256"
    f = folder / original
    if not f.is_file():
        return False, "original_file_missing"
    if sha(f) != digest:
        return False, "original_sha_mismatch"
    return True, "ok"


def build(root: Path = ROOT):
    def rp(rel):
        return Path(root) / rel

    got = {k: sha(rp(v)) for k, v in BINDINGS.items()}
    drift = [f"{k}_sha_drift: expected {v[:12]} got {str(got[k])[:12]}"
             for k, v in EXPECTED_SHA.items() if got[k] != v]
    missing_docs = [k for k, v in REQUEST_DOCS.items() if not rp(v).is_file()]
    missing_context = [k for k, v in CONTEXT.items() if not rp(v).is_file()]

    deferred = load(rp(CONTEXT["deferred"])) if not missing_context else {}
    gate = load(rp(BINDINGS["stage_abc_gate"])) if got["stage_abc_gate"] else {}
    lock = load(rp(BINDINGS["a3_4_lock"])) if got["a3_4_lock"] else {}
    readiness = load(rp(BINDINGS["p1_readiness"])) if got["p1_readiness"] else {}
    runner_state = load(rp(CONTEXT["runner_state"])) if "runner_state" not in missing_context else {}

    slot_summary = {}
    for k, rel in SLOTS.items():
        ok, why = valid_attestation(rp(rel))
        slot_summary[k] = {"attested": ok, "detail": why}
    attested = sum(1 for v in slot_summary.values() if v["attested"])

    stage_a = gate.get("stage_a", {})
    checks = {c.get("id"): c.get("ok") for c in stage_a.get("checks", [])}
    tolerance = lock.get("convergence_tolerance", {})
    dev = (readiness.get("development_line") or {}).get("verdict")
    rel_line = (readiness.get("release_line") or {}).get("verdict")

    errors = list(drift) + [f"missing_binding_{k}" for k, v in got.items() if v is None]
    errors += [f"missing_request_doc_{k}" for k in missing_docs]
    errors += [f"missing_context_{k}" for k in missing_context]

    # 正式测试开始前不应出现的状态：提前回填 / 提前签署 / 提前放行
    if deferred.get("verdict") != "DEFERRED_TO_FORMAL_TEST_POLICY_ACTIVE":
        errors.append("deferred_policy_drift")
    if stage_a.get("ok") is True or stage_a.get("status") != "PARTIAL_A2_A3_REGISTERED_ONLY":
        errors.append("stage_a_prematurely_closed")
    for cid in ("a1_materials_attested", "a3_sourced_values_filled"):
        if checks.get(cid) is True:
            errors.append("stage_a_" + cid + "_premature")
    for cid in ("a2_geometry_replayable", "a_negative_probes_pass"):
        if checks.get(cid) is not True:
            errors.append("stage_a_" + cid + "_lost")
    if tolerance.get("owner_confirmed") is True:
        errors.append("a3_4_tolerance_prematurely_confirmed")
    if set(tolerance.get("pct", {}).values()) != {10.0}:
        errors.append("a3_4_tolerance_pct_drift")
    if dev != "READY_FOR_OFFLINE_DEVELOPMENT" or rel_line != "BLOCKED":
        errors.append("two_line_verdict_drift")
    if not gate.get("production_hold", {}).get("ok"):
        errors.append("production_hold_broken")
    if runner_state.get("state") != "MAINLINE_READY_NOT_EXECUTED":
        errors.append("runner_state_drift")
    if slot_summary["U2"]["attested"]:
        errors.append("u2_attested_before_formal_test")
    for k, rel in SLOTS.items():
        p = rp(rel) / "attestation.json"
        if p.is_file() and not slot_summary[k]["attested"] and k != "U1":
            errors.append(f"slot_{k}_invalid_attestation")
    if len(ITEMS) != 15 or len({i["id"] for i in ITEMS}) != 15:
        errors.append("checklist_items_broken")
    if [i["sop_step"] for i in ITEMS] != sorted(i["sop_step"] for i in ITEMS):
        errors.append("sop_step_order_broken")
    if len(REDLINES) != 6:
        errors.append("redlines_broken")

    report = {
        "schema": "p1-2-stage-a-formal-test-checklist-v1",
        "utc": datetime.now(timezone.utc).isoformat(),
        "verdict": "FORMAL_TEST_CHECKLIST_READY_NOT_EXECUTED" if not errors else "CHECKLIST_REFUSED",
        "decision_source": "用户 2026-12-23 22:06：跳过需要现实依据的内容，正式测试时再提供",
        "scope": "P1-2 阶段 A 正式测试执行顺序；只读固化，不执行任何回填",
        "binding_chain": {
            "ok": not drift and all(v is not None for v in got.values()),
            "expected": EXPECTED_SHA, "actual": got, "drift": drift,
            "paths": BINDINGS,
        },
        "request_docs": REQUEST_DOCS,
        "missing_request_docs": missing_docs,
        "items": ITEMS,
        "redlines": REDLINES,
        "current_state": {
            "deferred_policy": deferred.get("verdict"),
            "sop_next_step": 1,
            "slot_attested": f"{attested}/5",
            "slots": slot_summary,
            "stage_a_status": stage_a.get("status"),
            "stage_a_checks": checks,
            "a3_4_owner_confirmed": tolerance.get("owner_confirmed"),
            "a3_4_pct": tolerance.get("pct"),
            "development_line": dev,
            "release_line": rel_line,
            "blocking_count": gate.get("blocking_count"),
            "production_hold": gate.get("production_hold", {}).get("ok"),
            "require_ready_exit": 2,
        },
        "close_criteria": [
            "p1_2_stage_gate.json stage_a.ok=true 且 A 的 3 项阻断转 ok",
            "A2 绑定链仍 ok、6/6 负例探针通过",
            "--r2 --require-ready 仍退出 2、effective_uf 全 null、仍 ABC_NOT_ADMITTED",
        ],
        "errors": errors,
    }
    return report


def self_test():
    cases = []

    def add(name, cond, detail=""):
        cases.append({"name": name, "status": "PASS" if cond else "FAIL", "detail": str(detail)[:200]})

    real = build()
    add("real_workspace_clean", not real["errors"], ",".join(real["errors"]))
    add("binding_chain_9_ok", real["binding_chain"]["ok"] and len(EXPECTED_SHA) == 9)
    add("request_docs_9_present", not real["missing_request_docs"] and len(REQUEST_DOCS) == 9)
    add("checklist_15_items", len(real["items"]) == 15)
    add("redlines_6", len(real["redlines"]) == 6)
    add("slot_attested_1_of_5", real["current_state"]["slot_attested"] == "1/5")
    add("a3_4_unconfirmed", real["current_state"]["a3_4_owner_confirmed"] is False)
    add("two_line_verdict", real["current_state"]["development_line"] == "READY_FOR_OFFLINE_DEVELOPMENT"
        and real["current_state"]["release_line"] == "BLOCKED")
    add("stage_a_partial", real["current_state"]["stage_a_status"] == "PARTIAL_A2_A3_REGISTERED_ONLY")
    add("production_hold_intact", real["current_state"]["production_hold"] is True)

    with tempfile.TemporaryDirectory() as td:
        sand = Path(td)
        for rel in list(BINDINGS.values()) + list(CONTEXT.values()) + list(REQUEST_DOCS.values()):
            src, dst = ROOT / rel, sand / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        for rel in SLOTS.values():
            src_dir = ROOT / rel
            dst_dir = sand / rel
            dst_dir.mkdir(parents=True, exist_ok=True)
            for f in src_dir.iterdir():
                if f.is_file():
                    shutil.copy2(f, dst_dir / f.name)
        add("sandbox_clean", not build(sand)["errors"], ",".join(build(sand)["errors"]))

        def neg(name, mutate, expect):
            for rel in list(BINDINGS.values()) + list(CONTEXT.values()) + list(REQUEST_DOCS.values()):
                shutil.copy2(ROOT / rel, sand / rel)
            for rel in SLOTS.values():
                dst_dir = sand / rel
                dst_dir.mkdir(parents=True, exist_ok=True)
                for f in dst_dir.iterdir():
                    if f.is_file():
                        f.unlink()
                for f in (ROOT / rel).iterdir():
                    if f.is_file():
                        shutil.copy2(f, dst_dir / f.name)
            mutate(sand)
            errs = build(sand)["errors"]
            add("reject_" + name, any(expect in e for e in errs), ",".join(errs)[:160])

        neg("tampered_pcb", lambda r: (r / BINDINGS["pcb"]).write_bytes(
            (r / BINDINGS["pcb"]).read_bytes() + b"TAMPER"), "pcb_sha_drift")
        neg("tampered_contract", lambda r: (r / BINDINGS["closure_contract"]).write_bytes(
            (r / BINDINGS["closure_contract"]).read_bytes() + b"TAMPER"), "closure_contract_sha_drift")
        neg("tampered_gate", lambda r: (r / BINDINGS["stage_abc_gate"]).write_bytes(
            (r / BINDINGS["stage_abc_gate"]).read_bytes() + b"TAMPER"), "stage_abc_gate_sha_drift")
        neg("missing_request_doc", lambda r: (r / REQUEST_DOCS["C1_dfm"]).unlink(),
            "missing_request_doc_C1_dfm")
        neg("deferred_policy_drift", lambda r: (r / CONTEXT["deferred"]).write_text(
            (r / CONTEXT["deferred"]).read_text(encoding="utf-8").replace(
                "DEFERRED_TO_FORMAL_TEST_POLICY_ACTIVE", "POLICY_OFF"), encoding="utf-8"),
            "deferred_policy_drift")

        def mutate_gate(r, fn):
            p = r / BINDINGS["stage_abc_gate"]
            d = load(p)
            fn(d)
            p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        neg("premature_stage_a_closed",
            lambda r: mutate_gate(r, lambda d: d["stage_a"].update(ok=True)),
            "stage_a_prematurely_closed")
        neg("premature_a1_check",
            lambda r: mutate_gate(r, lambda d: d["stage_a"]["checks"][1].update(ok=True)),
            "stage_a_a1_materials_attested_premature")
        neg("production_hold_flip",
            lambda r: mutate_gate(r, lambda d: d["production_hold"].update(ok=False)),
            "production_hold_broken")

        def confirm_lock(r):
            p = r / BINDINGS["a3_4_lock"]
            d = load(p)
            d["convergence_tolerance"]["owner_confirmed"] = True
            p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        neg("premature_tolerance_confirm", confirm_lock, "a3_4_tolerance_prematurely_confirmed")

        def change_pct(r):
            p = r / BINDINGS["a3_4_lock"]
            d = load(p)
            d["convergence_tolerance"]["pct"]["return_impedance_ohm_pct"] = 5.0
            p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        neg("tolerance_pct_drift", change_pct, "a3_4_tolerance_pct_drift")

        def fake_u2(r):
            d = r / SLOTS["U2"]
            shutil.copy2(d / "attestation.template.json", d / "attestation.json")

        neg("u2_template_as_attestation", fake_u2, "slot_U2_invalid_attestation")

        def release_ready(r):
            p = r / BINDINGS["p1_readiness"]
            d = load(p)
            d["release_line"]["verdict"] = "READY"
            p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        neg("release_line_ready", release_ready, "two_line_verdict_drift")

    passed = sum(1 for c in cases if c["status"] == "PASS")
    out = {"schema": "p1-2-stage-a-checklist-probes-v1",
           "scope": "in-memory / tempdir fixtures only; real evidence read-only",
           "passed": passed, "total": len(cases),
           "verdict": "PASS" if passed == len(cases) else "FAIL", "cases": cases}
    (HERE / "stage_a_checklist_probes.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"self-test: {passed}/{len(cases)} {out['verdict']}")
    for c in cases:
        if c["status"] == "FAIL":
            print("  FAIL", c["name"], c["detail"])
    return 0 if passed == len(cases) else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true", help="isolation fixtures only")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    report = build()
    (HERE / "stage_a_checklist.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(report["verdict"])
    print(f"errors={len(report['errors'])} bindings_ok={report['binding_chain']['ok']} "
          f"slots={report['current_state']['slot_attested']} items={len(report['items'])}")
    for e in report["errors"]:
        print("  ", e)
    return 0 if not report["errors"] else 2


if __name__ == "__main__":
    sys.exit(main())
