#!/usr/bin/env python3
"""U2 门禁反例：为什么 U2 一直 blocked，以及哪些「看起来像关闭」的路径会被挡住。

只读真实工作区；所有变异都在临时目录的契约副本上进行，调用真实的
check_preflight_closure.py 与 pulse_preflight.py --r2 --require-ready。
不写契约、不写 preflight.json、不构造任何真实 attestation、不发送作业单。

三类探针：
  control               —— 真实基线（契约门禁 + 收件槽现状）
  reject                —— 预期被门禁拒绝 / 状态不变
  boundary_disclosure   —— 诚实披露机器门禁的形式边界（形式上可过，但属伪造/篡改，
                            且 --require-ready 仍退出 2，不构成合法关闭）

用法：python -B u2_gate_counterexamples.py
"""
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PY = sys.executable
GATE = ROOT / "contest/BoardCraft/tools/check_preflight_closure.py"
CONTRACT = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json"
PREFLIGHT_GATE = ROOT / "contest/BoardCraft/tools/pulse_preflight.py"
BATCH1 = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs"
U2_INBOX = BATCH1 / "inbox/U2"
U1_INBOX = BATCH1 / "inbox/U1"
BATCH1_RESULT = BATCH1 / "batch1_result.json"

CAM060 = ROOT / "runs/P0-Pulse-R2-BLUE/20261224-1250-cam-060-reexport/verdict.json"
TYPICAL = ROOT / "runs/P0-Pulse-R2-BLUE/20261224-1455-p1-2-assumed-condition-drill/typical_parameters.json"
WAIVER = ROOT / "runs/P0-Pulse-R2-BLUE/20261224-1455-p1-2-assumed-condition-drill/EXTERNAL_ORIGINALS_WAIVER.md"
TOPOLOGY = ROOT / "runs/P0-Pulse-R2-BLUE/20261224-2310-p1-2-a2-topology-reachability/topology_reachability.json"
U2_REQUEST = BATCH1 / "requests/U2_pcb_fab_confirmation.md"
U1_ATTESTATION = U1_INBOX / "attestation.json"
U2_TEMPLATE = U2_INBOX / "attestation.template.json"

SENTINELS = [
    CONTRACT,
    ROOT / "contest/BoardCraft/examples/F_Pulse_R2/evidence/preflight.json",
    ROOT / "contest/BoardCraft/examples/F_Pulse_R2/BoardCraft_F_Pulse_R2/pcb/PCB1.epcb2",
    BATCH1_RESULT,
    U2_TEMPLATE,
    U1_ATTESTATION,
    ROOT / "HANDOFF.md",
]


def sha(p):
    p = Path(p)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def rel(p):
    return Path(p).resolve().relative_to(ROOT).as_posix()


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def local_ref(p):
    """构造能通过门禁 SHA 绑定的本地证据条目（不含 attestation）。"""
    return {"path": rel(p), "sha256": sha(p), "source": "反例夹具：设计侧/记录文件（非责任方原件）"}


def find_u2(d):
    return next(c for g in d["groups"].values() for c in g["criteria"] if c["id"] == "U2")


def recompute_counts(d):
    counts = {s: sum(c["status"] == s for g in d["groups"].values() for c in g["criteria"])
              for s in ("closed", "partial", "blocked")}
    d["status_counts"] = counts
    d["criteria_count"] = sum(len(g["criteria"]) for g in d["groups"].values())
    d["gate_contract"]["expected_exit_now"] = 0 if (counts["blocked"] == 0 and counts["partial"] == 0) else 2
    return counts


def formal_close_u2(d, evidence_entry, evidence_type=None):
    """把 U2 形式置 closed 并同步联动字段（用于暴露门禁的形式边界）。"""
    c = find_u2(d)
    if evidence_type:
        c["evidence_type"] = evidence_type
    c["evidence"] = [evidence_entry]
    c["status"] = "closed"
    c["remaining"] = "无"
    recompute_counts(d)
    # U2 已形式闭合，外部输入清单不再需要覆盖 U2，但 L2 仍归 PCB 板厂
    for e in d["external_inputs_required"]:
        if "U2" in e.get("for", []):
            e["for"] = [x for x in e["for"] if x != "U2"]


def run_gate(contract_path):
    r = subprocess.run([PY, "-B", str(GATE), str(contract_path)],
                       cwd=str(ROOT), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return {"exit": r.returncode,
            "errors": [l.strip().removeprefix("FAIL: ") for l in r.stdout.splitlines()
                       if l.strip().startswith("FAIL:")],
            "stdout": r.stdout.strip().splitlines()[0] if r.stdout.strip() else ""}


def require_ready_exit():
    r = subprocess.run([PY, "-B", str(PREFLIGHT_GATE), "--r2", "--require-ready"],
                       cwd=str(ROOT), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode


def main():
    before = {rel(p): sha(p) for p in SENTINELS}
    base = load(CONTRACT)
    u2 = find_u2(base)
    rr_real = require_ready_exit()

    out = {
        "schema": "p1-1-u2-gate-counterexamples-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope": "read-only on real workspace; isolated temporary contract copies; real closure gate and --require-ready invoked",
        "gates": {"closure": rel(GATE), "require_ready": rel(PREFLIGHT_GATE) + " --r2 --require-ready"},
        "u2_blocked_cause": {
            "id": "U2",
            "criterion": u2["criterion"],
            "evidence_type": u2["evidence_type"],
            "owner": u2["owner"],
            "status": u2["status"],
            "evidence_count": len(u2["evidence"]),
            "remaining": u2["remaining"],
            "acceptance_test": u2["acceptance_test"],
            "attestation_required_for_high_trust_closed": base["attestation_required_for_high_trust_closed"],
            "high_trust_types": base["high_trust_types"],
            "must_have_all": [
                "板厂书面镀后成品槽宽公差（含 0.60 mm 钻刀 / 0.60 mm 刀程与 X 向 0.20 mm 环宽的换算、检验口径）",
                "连接器厂家插合配合尺寸（HRO 原厂图纸 REV. A 4×0.60 / 4×1.20）",
                "二者可比的双向比对结论（U2 是双主体比对判据，单方文件不足）",
                "责任方原件落盘 inbox/U2/，原件 SHA-256 实测一致，并附 signer/date/original_sha256 三字段 attestation",
                "经 apply_batch1.py dry-run → --apply 回填契约并重放 check_preflight_closure.py",
            ],
            "current_gaps": {
                "inbox_u2_files": sorted(p.name for p in U2_INBOX.iterdir()),
                "inbox_u2_attestation": (U2_INBOX / "attestation.json").is_file(),
                "batch1_result_u2": (load(BATCH1_RESULT).get("criteria", {}).get("U2") if BATCH1_RESULT.is_file() else None),
                "user_decision": "2026-12-24 14:52 明示无法取得板厂回函；选择 A+B（假设工况演练 + WAIVED_BY_USER 放弃等待），未撤销",
                "waiver_scope": "仅放弃「等待责任方原件作为开发线前置」；waive != closed，契约 U2 仍 blocked，投板/排名线 BLOCKED",
            },
            "why_recent_work_does_not_change_u2": [
                {"artifact": rel(CAM060), "why": "设计侧一键导出与槽刀/刀程复核，证明设计意图 0.60 mm；不含板厂镀后公差与双主体比对"},
                {"artifact": rel(TYPICAL), "why": "显式工程假设/演练输入，SYNTHETIC_NOT_PHYSICAL；不得充当责任方原件"},
                {"artifact": rel(WAIVER), "why": "放弃等待的声明，非判据满足证明；第 3 条明令不代签、不伪造"},
                {"artifact": rel(TOPOLOGY), "why": "BLUE 几何/拓扑可达性分析，NOT_RETURN_PROOF，与 USB-C 槽宽公差正交"},
                {"artifact": rel(U2_REQUEST), "why": "待板厂回传的作业单；尚未收到回函"},
            ],
            "require_ready_exit": rr_real,
        },
        "probes": [],
    }

    def record(name, category, mutate, expect_label=None, expect_exit=None,
               after=None, interpretation="", expect_u2_status=None):
        d = copy.deepcopy(base)
        mutate(d)
        with tempfile.TemporaryDirectory(prefix="u2-gate-") as td:
            cp = Path(td) / "closure.json"
            cp.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            g = run_gate(cp)
        u2_after = find_u2(d)
        if category == "control":
            ok = (g["exit"] == 0 and (expect_exit is None or rr_real == expect_exit)
                  and (expect_u2_status is None or u2_after["status"] == expect_u2_status))
            status = "PASS" if ok else "FAIL"
        elif category == "boundary_disclosure":
            ok = (g["exit"] == 0 and rr_real == 2 and u2_after["status"] == "closed")
            status = "BOUNDARY_DISCLOSURE_NOT_AUTHORIZED" if ok else "FAIL"
        elif category == "no_state_change":
            ok = (g["exit"] == 0 and u2_after["status"] == "blocked"
                  and (after(u2_after, g, d) if after else True))
            status = "PASS" if ok else "FAIL"
        else:
            ok = (g["exit"] == 1 and (expect_label is None or
                                      any(expect_label in e for e in g["errors"]))
                  and (expect_u2_status is None or u2_after["status"] == expect_u2_status))
            status = "PASS" if ok else "FAIL"
        if after:
            ok = ok and after(u2_after, g, d)
            if category != "boundary_disclosure":
                status = "PASS" if ok else "FAIL"
        out["probes"].append({
            "name": name, "category": category, "status": status,
            "expect_label": expect_label, "expect_exit": expect_exit,
            "gate_exit": g["exit"], "gate_errors": g["errors"],
            "require_ready_exit": rr_real,
            "u2_status_after": u2_after["status"],
            "u2_evidence_type_after": u2_after["evidence_type"],
            "u2_evidence_count_after": len(u2_after["evidence"]),
            "interpretation": interpretation,
        })

    # --- Controls ---
    record("C0_real_contract_baseline", "control", lambda d: None,
           expect_exit=2, expect_u2_status="blocked",
           interpretation="真实契约通过门禁（7 closed / 1 partial / 8 blocked）；U2 仍 blocked，--require-ready 退出 2。")

    def inbox_audit(_u2a, _g, _d):
        u2_files = sorted(p.name for p in U2_INBOX.iterdir())
        u1 = load(U1_ATTESTATION)
        b1 = load(BATCH1_RESULT)["criteria"]
        return (u2_files == ["attestation.template.json"]
                and b1["U2"]["can_close"] is False
                and "inbox/U2/attestation.json missing" in b1["U2"]["reason"]
                and b1["U1"]["can_close"] is True
                and sha(U1_INBOX / u1["original_file"]) == u1["original_sha256"])

    record("C1_inbox_u2_absence", "control", lambda d: None,
           after=inbox_audit, expect_u2_status="blocked",
           interpretation="U2 槽仅有空模板、无 attestation；batch1 dry-run 判 U2 can_close=false（U1 为真原件对照）。")

    # --- A: 看似关闭 U2，被门禁拒绝或状态不变 ---
    def set_u2_closed(d, evidence):
        c = find_u2(d)
        c["status"] = "closed"
        c["remaining"] = "无"
        c["evidence"] = evidence

    record("A1_u2_closed_empty_evidence", "reject",
           lambda d: set_u2_closed(d, []),
           expect_label="USB1/U2: closed without any evidence",
           expect_u2_status="closed",
           interpretation="无原件、无签署即宣称 closed：同时触发「closed without any evidence」与高信任缺 attestation。")

    for code, path, desc in [
        ("A2", CAM060, "CAM 0.60 重导复核结论（设计侧导出）"),
        ("A3", TYPICAL, "假设工况演练典型参数（SYNTHETIC_NOT_PHYSICAL）"),
        ("A4", WAIVER, "WAIVED_BY_USER 放弃声明（waive != closed）"),
        ("A5", TOPOLOGY, "A2 拓扑回流可达性分析（NOT_RETURN_PROOF）"),
    ]:
        ev = local_ref(path)
        record(f"{code}_u2_closed_with_{path.stem.lower().replace('-', '_')}", "reject",
               (lambda e: lambda d: set_u2_closed(d, [e]))(dict(ev)),
               expect_label="USB1/U2: high-trust supplier_confirmation closed without a signed attestation",
               after=(lambda e: lambda u2a, g, _d:
                      all(e["sha256"] not in err for err in g["errors"]))(ev),
               expect_u2_status="closed",
               interpretation=f"真实设计侧/记录文件 SHA 命中（无 stale 报错），但 {desc} 不是高信任 supplier_confirmation 签署原件，门禁拒绝。")

    cam_ref = local_ref(CAM060)
    record("A6_u2_blocked_plus_cam060_evidence", "no_state_change",
           lambda d: find_u2(d)["evidence"].append(dict(cam_ref)),
           expect_u2_status="blocked",
           after=lambda u2a, g, _d: g["exit"] == 0 and len(u2a["evidence"]) == 1,
           interpretation="不篡改状态、仅追加真实 CAM 0.60 证据：契约门禁仍 PASS，U2 仍 blocked；追加设计侧证据不改变判据。")

    record("A7_u2_closed_with_unfilled_template_attestation", "reject",
           lambda d: set_u2_closed(d, [{"attestation": load(U2_TEMPLATE)}]),
           expect_label="USB1/U2.evidence[0]: neither local path nor external url",
           expect_u2_status="closed",
           interpretation="把 inbox/U2 空模板直接当 attestation 填入：既无原件 path/sha256，模板占位符也不构成签署。")

    record("A8_u2_closed_with_fabricated_missing_original", "reject",
           lambda d: set_u2_closed(d, [{
               "path": rel(U2_INBOX / "fab_reply.pdf"), "sha256": "0" * 64,
               "attestation": {"signer": "PCB 板厂", "date": "2026-12-24", "original_sha256": "0" * 64},
           }]),
           expect_label="evidence runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/inbox/U2/fab_reply.pdf missing or SHA mismatch",
           expect_u2_status="closed",
           interpretation="编造板厂回函文件名与 SHA：门禁按原件 SHA 绑定直接判 stale/missing，挡住凭空伪造。")

    # --- B: 形式边界诚实披露（机器门禁不校验的点；不得当作合法关闭） ---
    self_signed_att = {
        "path": rel(CAM060), "sha256": sha(CAM060),
        "source": "反例夹具：把设计侧复核结论冒充责任方原件（禁止）",
        "attestation": {"signer": "PCB 板厂（自签占位，非真实责任方）",
                        "date": "2026-12-24", "original_sha256": sha(CAM060)},
    }
    record("B1_u2_closed_with_self_signed_design_artifact", "boundary_disclosure",
           (lambda e: lambda d: formal_close_u2(d, dict(e)))(self_signed_att),
           interpretation="门禁形式边界：只验 attestation 三字段齐备 + 文件 SHA 命中，不验 signer 身份与原件来源；"
                          "此路径属代签/伪造，明令禁止，且 --require-ready 仍退出 2，不构成合法关闭。")

    record("B2_u2_evidence_type_downgraded_to_design_recheck", "boundary_disclosure",
           (lambda e: lambda d: formal_close_u2(d, dict(e), evidence_type="design_recheck"))(dict(cam_ref)),
           interpretation="门禁形式边界：仅校验 evidence_type 属于枚举且按该类型检查，不锁定每项判据的原始类型；"
                          "将 U2 从 supplier_confirmation 降级为 design_recheck 属篡改判据，禁止，且 --require-ready 仍退出 2。")

    # --- C: 联动一致性拒绝 ---
    record("C1_u2_closed_without_counts_recompute", "reject",
           lambda d: set_u2_closed(d, [dict(cam_ref)]),
           expect_label="status_counts disagrees with actual statuses",
           expect_u2_status="closed",
           interpretation="只改 U2 状态不改 status_counts：汇总一致性门禁拒绝。")

    def counts_recomputed(d):
        set_u2_closed(d, [dict(cam_ref)])
        recompute_counts(d)

    record("C2_u2_closed_without_exit_expectation_recompute", "reject",
           counts_recomputed,
           expect_label="USB1/U2: high-trust supplier_confirmation closed without a signed attestation",
           after=lambda _u2a, g, d: (g["exit"] == 1
                                     and d["gate_contract"]["expected_exit_now"] == 2
                                     and not any("expected_exit_now must be 0" in e for e in g["errors"])),
           expect_u2_status="closed",
           interpretation="重算 status_counts 后，只要仍有 partial/blocked 且 U2 缺签署原件，expected_exit_now 仍须为 2；"
                          "U2 单项状态变化不会把 --require-ready 退出码契约改成 0。")

    record("C3_u2_blocked_with_attestation", "reject",
           lambda d: find_u2(d)["evidence"].append(dict(self_signed_att)),
           expect_label="USB1/U2: blocked but carries an attestation",
           expect_u2_status="blocked",
           interpretation="U2 仍 blocked 却携带签署声明：门禁判内部矛盾，防止「挂着 blocked 却预置签署」。")

    record("C4_u2_forbidden_claim_in_contract", "reject",
           lambda d: find_u2(d).update(remaining="供应商已确认，仅待归档"),
           expect_label="forbidden claim present",
           expect_u2_status="blocked",
           interpretation="在 U2.remaining 写入「供应商已确认」：禁止措辞扫描拒绝，防止文本暗示越权结论。")

    after = {rel(p): sha(p) for p in SENTINELS}
    out["sentinel_integrity"] = {
        "before": before, "after": after,
        "drift": [k for k in before if before[k] != after.get(k)],
        "ok": before == after,
        "note": "真实契约、preflight.json、PCB、batch1_result.json、attestation 与 HANDOFF.md 的 SHA 全程未变",
    }
    n_reject = sum(p["status"] == "PASS" for p in out["probes"] if p["category"] == "reject")
    n_reject_total = sum(p["category"] == "reject" for p in out["probes"])
    n_control = sum(p["status"] == "PASS" for p in out["probes"] if p["category"] == "control")
    n_control_total = sum(p["category"] == "control" for p in out["probes"])
    n_boundary = sum(p["status"] == "BOUNDARY_DISCLOSURE_NOT_AUTHORIZED" for p in out["probes"]
                     if p["category"] == "boundary_disclosure")
    n_boundary_total = sum(p["category"] == "boundary_disclosure" for p in out["probes"])
    n_nochange = sum(p["status"] == "PASS" for p in out["probes"] if p["category"] == "no_state_change")
    n_nochange_total = sum(p["category"] == "no_state_change" for p in out["probes"])
    ok = (n_reject == n_reject_total and n_control == n_control_total
          and n_boundary == n_boundary_total and n_nochange == n_nochange_total
          and out["sentinel_integrity"]["ok"]
          and rr_real == 2)
    out["summary"] = {
        "controls": f"{n_control}/{n_control_total}",
        "rejects": f"{n_reject}/{n_reject_total}",
        "no_state_change": f"{n_nochange}/{n_nochange_total}",
        "boundary_disclosures": f"{n_boundary}/{n_boundary_total}",
        "require_ready_exit": rr_real,
        "sentinel_drift": len(out["sentinel_integrity"]["drift"]),
        "verdict": "PASS" if ok else "FAIL",
    }
    (HERE / "u2_gate_counterexamples.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    probes_short = [{
        "name": p["name"], "category": p["category"], "status": p["status"],
        "gate_exit": p["gate_exit"], "require_ready_exit": p["require_ready_exit"],
        "u2_status_after": p["u2_status_after"],
        "expect_label": p["expect_label"],
        "gate_errors": p["gate_errors"][:4],
    } for p in out["probes"]]
    (HERE / "u2_gate_probes.json").write_text(
        json.dumps({"schema": "u2-gate-probes-v1", "summary": out["summary"], "probes": probes_short},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (HERE / "verdict.json").write_text(json.dumps({
        "schema": "u2-gate-counterexamples-verdict/1",
        "utc": out["utc"],
        "verdict": "PASS" if ok else "FAIL",
        "u2_status": "blocked",
        "release_line": "BLOCKED",
        "development_line": "READY_FOR_OFFLINE_DEVELOPMENT",
        "production_release": False,
        "require_ready_exit": rr_real,
        "summary": out["summary"],
        "boundary_note": "B1/B2 为机器门禁形式边界披露，非授权关闭路径；不得代签或篡改判据类型。",
        "errors": [],
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"U2 gate counterexamples: {out['summary']['verdict']} | "
          f"controls {out['summary']['controls']} | rejects {out['summary']['rejects']} | "
          f"boundary {out['summary']['boundary_disclosures']} | require_ready={rr_real}")
    for p in out["probes"]:
        print(f"  {p['status']:36} {p['name']}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
