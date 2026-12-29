#!/usr/bin/env python3
"""「需现实依据的内容延后到正式测试」只读口径记录与校验器。

用户明示 2026-12-23 22:06：跳过需要现实依据的内容，正式测试时再提供。
本脚本只读核验两条线口径、延后清单、未延后契约与全链 SHA 绑定；
不写任何证据/契约/生产字段、不填值、不代签、不发送作业单。
"""
import argparse
import hashlib
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNS = ROOT / "runs/P0-Pulse-R2-BLUE"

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


def sha(p):
    p = Path(p)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def load(p, errors=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        if errors is not None:
            errors.append(f"invalid_json:{Path(p).name}")
        return {}


def build(root=ROOT):
    def rp(rel):
        return Path(root) / rel

    got = {k: sha(rp(v)) for k, v in BINDINGS.items()}
    drift = [f"{k}: expected {v[:12]} got {str(got[k])[:12]}"
             for k, v in EXPECTED_SHA.items() if got[k] != v]
    missing_docs = [k for k, v in REQUEST_DOCS.items() if not rp(v).is_file()]
    errors = list(drift)
    readiness = load(rp(BINDINGS["p1_readiness"]), errors) if got["p1_readiness"] else {}
    gate = load(rp(BINDINGS["stage_abc_gate"]), errors) if got["stage_abc_gate"] else {}
    skel = load(rp(BINDINGS["a3_b_skeleton"]), errors) if got["a3_b_skeleton"] else {}
    lock = load(rp(BINDINGS["a3_4_lock"]), errors) if got["a3_4_lock"] else {}
    preflight = load(rp(BINDINGS["preflight"]), errors) if got["preflight"] else {}
    if missing_docs:
        errors.append("missing_request_docs:" + ",".join(missing_docs))
    dev = (readiness.get("development_line") or {}).get("verdict")
    rel_v = (readiness.get("release_line") or {}).get("verdict")
    if dev != "READY_FOR_OFFLINE_DEVELOPMENT" or rel_v != "BLOCKED":
        errors.append("two_line_verdict_drift")
    if readiness.get("independent_review_decision") != "OPTION_3_ACCEPT_MACHINE_GATE":
        errors.append("review_decision_drift")
    if gate.get("verdict") != "ABC_NOT_ADMITTED" or gate.get("can_enter_p1_3") is not False:
        errors.append("stage_abc_gate_drift")
    if (skel.get("a3_excitation_and_boundaries") or {}).get("filled_values") != 0:
        errors.append("a3_skeleton_filled")
    if (lock.get("convergence_tolerance") or {}).get("owner_confirmed") is not False:
        errors.append("a3_4_tolerance_prematurely_confirmed")
    if preflight.get("production_release") is not False or preflight.get("hardware_tested") is not False:
        errors.append("production_hold_broken")

    deferred = [
        {"id": "A1_board_fab_capability", "category": "A1", "owner": "PCB 板厂",
         "what": "层叠、Dk/Df、铜厚、阻焊与公差能力版本原件 + attestation",
         "request_docs": [REQUEST_DOCS["U2"], REQUEST_DOCS["C1_dfm"]],
         "current_state": "BLOCKED_EXTERNAL_INPUT；5 槽 EMPTY_ORIGINAL",
         "restore_when": "阶段 A 关闭 / 阶段 B 求解 / 正式测试"},
        {"id": "A3_1_excitation", "category": "A3", "owner": "设计侧（原理图 / BOM / MCU 固件）",
         "what": "BLUE 激励波形、幅值、freq_min_hz / freq_max_hz、rise_time_s + source_citation",
         "request_docs": [],
         "current_state": "value=null, source_citation=null",
         "restore_when": "阶段 A 关闭 / 阶段 B 求解 / 正式测试"},
        {"id": "A3_2_ports", "category": "A3", "owner": "设计侧（原理图 / BOM）",
         "what": "source_pad=U2.30、load_pad=R8.1、reference_plane + 来源",
         "request_docs": [],
         "current_state": "value=null, source_citation=null",
         "restore_when": "阶段 A 关闭 / 阶段 B 求解 / 正式测试"},
        {"id": "A3_3_boundaries", "category": "A3", "owner": "求解责任人",
         "what": "相对 200 mil 窗口的求解域、吸收/开放边界、参考地边界 + 来源",
         "request_docs": [],
         "current_state": "value=null, source_citation=null",
         "restore_when": "阶段 A 关闭 / 阶段 B 求解 / 正式测试"},
        {"id": "A3_4_tolerance_signoff", "category": "A3-4", "owner": "求解责任人",
         "what": "10% 三项关键量工程预设容差的明示确认（工具链与网格已锁）",
         "request_docs": [], "current_state": "owner_confirmed=false",
         "restore_when": "阶段 B 开跑前"},
        {"id": "inbox_U1", "category": "U1", "owner": "连接器供应商 / 厂家 AE",
         "what": "TYPE-C-31-M-17 / 韩荣 HRO 书面确认原件 + attestation",
         "request_docs": [REQUEST_DOCS["U1"]], "current_state": "EMPTY_ORIGINAL",
         "restore_when": "正式测试 / 16 项契约关闭"},
        {"id": "inbox_U2", "category": "U2", "owner": "PCB 板厂",
         "what": "板厂能力规范盖章原件 + attestation（与 A1 共用能力版本）",
         "request_docs": [REQUEST_DOCS["U2"]], "current_state": "EMPTY_ORIGINAL",
         "restore_when": "正式测试 / 16 项契约关闭"},
        {"id": "inbox_slot_3", "category": "L2", "owner": "贴片厂 / 钢网厂",
         "what": "钢网开口图与贴装文件原件 + attestation",
         "request_docs": [REQUEST_DOCS["slot_3"]], "current_state": "EMPTY_ORIGINAL",
         "restore_when": "正式测试 / 16 项契约关闭"},
        {"id": "inbox_slot_4", "category": "U3/U4b/S2", "owner": "样件装配 / 结构",
         "what": "样件与 1:1 贴装/首件极性原件 + attestation",
         "request_docs": [REQUEST_DOCS["slot_4"]], "current_state": "EMPTY_ORIGINAL",
         "restore_when": "正式测试 / 16 项契约关闭"},
        {"id": "inbox_slot_5", "category": "L3/C1c/C1d", "owner": "样机实测",
         "what": "样机实测原始数据 + 仪表/探头设置 + attestation",
         "request_docs": [REQUEST_DOCS["slot_5"]], "current_state": "EMPTY_ORIGINAL",
         "restore_when": "正式测试 / 16 项契约关闭"},
        {"id": "C1b_datasheet", "category": "C1b", "owner": "器件厂家 + 用户口径决策",
         "what": "逐点 DCBias/TCC 与老化系列；及 --accept-c1b 明示口径",
         "request_docs": [REQUEST_DOCS["C1b"]],
         "current_state": "严格口径未降；未加 --accept-c1b",
         "restore_when": "正式测试 / 16 项契约关闭"},
        {"id": "stage_c_real_results", "category": "C1/C2/C3", "owner": "板厂 / 装配厂 / 样机实测",
         "what": "DFM 报告、共同制造条件双方确认、6 个 BLUE 测点原始数据、EMC/热实测",
         "request_docs": [REQUEST_DOCS["C1_dfm"], REQUEST_DOCS["C2_measurement"],
                          REQUEST_DOCS["C3_emc_thermal"]],
         "current_state": "PLANNING_ONLY_NOT_EXECUTED；measured_values_filled=0",
         "restore_when": "阶段 C 执行；C3 须 A1/A3/B/C1/C2 五项前置全冻结"},
        {"id": "B_group_waive", "category": "Codex 专属", "owner": "用户",
         "what": "B 组实例 D 宿主对照实验的明示 waive（与 P1 门禁正交）",
         "request_docs": [], "current_state": "PENDING_USER_DECISION",
         "restore_when": "用户明示；不影响开发线"},
    ]
    not_deferred = [
        {"id": "interface_contract", "what": "A3 四项槽位、校验规则、<REQUIRED_A1_*>/<REQUIRED_A3_*> 占位符",
         "why": "正式测试的输入插口；冻结接口不等于现在交数据"},
        {"id": "machine_gates", "what": "validate_solve_result、validate_stage_c_result、p1_2_stage_gate、"
                                        "replay_all、472/472 证据包、--r2 --require-ready 退出 2",
         "why": "正是正式测试时的验收器，放宽等于没有验收"},
        {"id": "production_hold", "what": "production_release=false、hardware_tested=false、effective_uf=null、"
                                          "不排名、分差 null",
         "why": "开发线要求 HOLD 完整；篡改即判开发线异常"},
        {"id": "offline_done", "what": "A2 几何(6/6)、A3/B 骨架(21/21)、Elmer 26.2.1 本地编译、"
                                      "两档网格(19/19)、A3-4 锁定与 SIF 模板(14/14)、C 计划(28/28)、"
                                      "A/B/C 总准入(17/17)、p1_readiness(11/11)、证据包(472/472)",
         "why": "不依赖现实依据，已全部落盘且可复放"},
        {"id": "forbidden_shortcuts", "what": "不得代签 attestation、不得填 effective_uf、不得猜测/设计复算/"
                                              "族级典型曲线冒充来源值、不得场求解冒充实测、不得宣称 ABC_ADMITTED",
         "why": "延后依据不是放宽门禁，更不是伪造"},
    ]
    return {
        "schema": "p1-2-deferred-to-formal-test-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "verdict": "DEFERRED_TO_FORMAL_TEST_POLICY_ACTIVE",
        "decision_source": "用户明示 2026-12-23 22:06：跳过需要现实依据的内容，正式测试时再提供",
        "statement": "开发阶段不填、不催、不代签需现实依据的判据；接口占位符与机器门禁一律不放宽。",
        "line_scope": {
            "development_line": {"verdict": dev, "ready": True},
            "release_line": {"verdict": rel_v, "ready": False},
            "stage_abc_gate": {"verdict": gate.get("verdict"),
                               "blocking_count": gate.get("blocking_count"),
                               "can_enter_p1_3": gate.get("can_enter_p1_3")},
            "independent_review_decision": readiness.get("independent_review_decision"),
        },
        "binding_chain": {"ok": not drift, "expected": EXPECTED_SHA, "actual": got, "drift": drift},
        "deferred_items": deferred,
        "not_deferred": not_deferred,
        "parallel_actions_now": [
            {"kind": "可并行发出，不要求在开发阶段回填", "docs": REQUEST_DOCS},
            {"kind": "A3-1/A3-2 在设计侧本地确认即可，暂不回填证据链", "docs": []},
        ],
        "boundaries": [
            "本记录纯只读：不写证据/契约/preflight/生产字段、不填 A3 值、不代签 attestation、不发送作业单。",
            "延后依据 ≠ 放宽门禁：ABC_NOT_ADMITTED（10 项阻断）、投板/排名线 BLOCKED、"
            "--require-ready 退出 2、生产 HOLD 全部保持。",
            "方案③仅替代复核主体独立性，不替代责任方原件、有来源数值、场求解或实测。",
        ],
        "errors": errors,
    }


def self_test():
    root_real = build()
    cases = []

    def add(name, cond, detail=""):
        cases.append({"id": name, "status": "PASS" if cond else "FAIL", "detail": detail})

    add("real_binding_chain_ok", root_real["binding_chain"]["ok"] and not root_real["errors"],
        ",".join(root_real["errors"]))
    add("two_lines_and_gate_unchanged",
        root_real["line_scope"]["development_line"]["verdict"] == "READY_FOR_OFFLINE_DEVELOPMENT"
        and root_real["line_scope"]["release_line"]["verdict"] == "BLOCKED"
        and root_real["line_scope"]["stage_abc_gate"]["blocking_count"] == 10
        and root_real["line_scope"]["independent_review_decision"] == "OPTION_3_ACCEPT_MACHINE_GATE")
    add("deferred_list_complete", len(root_real["deferred_items"]) == 13
        and all(i["current_state"] and i["restore_when"] for i in root_real["deferred_items"]))
    add("not_deferred_includes_interfaces_and_gates",
        {i["id"] for i in root_real["not_deferred"]} >= {
            "interface_contract", "machine_gates", "production_hold", "forbidden_shortcuts"})
    add("request_docs_all_present",
        all((ROOT / v).is_file() for v in REQUEST_DOCS.values()))

    with tempfile.TemporaryDirectory() as td:
        sand = Path(td)
        for k, rel_p in BINDINGS.items():
            src, dst = ROOT / rel_p, sand / rel_p
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(src.read_bytes())
        for rel_p in REQUEST_DOCS.values():
            src, dst = ROOT / rel_p, sand / rel_p
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(src.read_bytes())

        def neg(name, mutate):
            mutate()
            rep = build(sand)
            has_specific = any(e in ("two_line_verdict_drift", "stage_abc_gate_drift",
                                     "a3_skeleton_filled", "a3_4_tolerance_prematurely_confirmed",
                                     "production_hold_broken", "missing_request_docs")
                               for e in rep["errors"])
            add("reject_" + name, bool(rep["errors"]) and (not rep["binding_chain"]["ok"] or has_specific),
                ",".join(rep["errors"])[:120])

        pcb = sand / BINDINGS["pcb"]
        neg("tampered_pcb_sha", lambda: pcb.write_bytes(pcb.read_bytes() + b"X"))
        cl = sand / BINDINGS["closure_contract"]
        neg("tampered_closure_contract", lambda: cl.write_bytes(cl.read_bytes() + b"X"))
        sk = sand / BINDINGS["a3_b_skeleton"]
        neg("tampered_a3_skeleton", lambda: sk.write_bytes(sk.read_bytes() + b"X"))
        pf = sand / BINDINGS["preflight"]
        neg("tampered_preflight", lambda: pf.write_bytes(pf.read_bytes() + b"X"))
        rd = sand / BINDINGS["p1_readiness"]
        neg("tampered_readiness", lambda: rd.write_bytes(rd.read_bytes() + b"X"))
        doc = sand / REQUEST_DOCS["C2_measurement"]
        neg("missing_request_doc", lambda: doc.unlink())
    return {"schema": "p1-2-deferred-probes-v1",
            "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "verdict": "PASS" if all(c["status"] == "PASS" for c in cases) else "FAIL",
            "passed": sum(1 for c in cases if c["status"] == "PASS"),
            "total": len(cases),
            "scope": "真实工作区只读核验 + 隔离副本哈希/口径篡改负例；不写任何真实证据",
            "cases": cases}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        rep = self_test()
        (HERE / "deferred_probes.json").write_text(
            json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"deferred probes: {rep['verdict']} {rep['passed']}/{rep['total']}")
        return 0 if rep["verdict"] == "PASS" else 1
    out = build()
    (HERE / "deferred_to_formal_test.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"deferred_to_formal_test: {out['verdict']} deferred={len(out['deferred_items'])} "
          f"not_deferred={len(out['not_deferred'])} errors={len(out['errors'])}")
    return 0 if not out["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
