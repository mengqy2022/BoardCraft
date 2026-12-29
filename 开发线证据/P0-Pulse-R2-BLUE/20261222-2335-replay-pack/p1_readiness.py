#!/usr/bin/env python3
"""只读判定两条线：开发线（离线可复放）与投板/排名线（生产放行）。

2026-12-23 14:53 用户明示拆分：
  - 开发线：以离线可复放门禁/探针/证据包与生产 HOLD 完整性为准，
    不以责任方原件或 --require-ready 退出 0 为前提；可据此推进 P1-2 离线可验证部分。
  - 投板/排名线：死守 16 项契约全 closed、--require-ready 退出 0、
    共同制造条件、材料授权澄清与 P1-2 A/B/C，生产 HOLD、不排名、不算分差。
开发线通过绝不证明可投板、可排名或可计算分差；任何契约、证据、生产字段均不修改。

用法：
  python -B p1_readiness.py [--out p1_readiness.json] [--self-test]
"""
import argparse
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
CONTRACT = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json"
PREFLIGHT = ROOT / "contest/BoardCraft/examples/F_Pulse_R2/evidence/preflight.json"
REQUIRE_READY = ROOT / "contest/BoardCraft/tools/pulse_preflight.py"
STAGE_A = ROOT / "runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/stage_a_geometry.json"
BATCH1 = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs"
BATCH23 = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2340-batch23-inputs"
REPRO_CODEX = ROOT / "contest/BoardCraft/examples/D_0_20mA/repro_codex"
SECOND_RESULT = HERE / "second_session_result.json"
REPLAY_ALL = HERE / "replay_all.py"
VERIFY_PACK = HERE / "verify_evidence_pack.py"
PROBE_NEG = HERE / "probe_negative.py"
HANDOFF = ROOT / "HANDOFF.md"
SOURCES = ROOT / "contest/BoardCraft/docs/SOURCES.md"


def load(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return default


def sha(p):
    p = Path(p)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def run(script, *args, cwd=None):
    r = subprocess.run([PY, "-B", str(script), *args], cwd=str(cwd or ROOT),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return {"exit": r.returncode, "out": (r.stdout or ""), "err": (r.stderr or "")}


def require_ready_exit():
    return run(REQUIRE_READY, "--r2", "--require-ready")["exit"]


def assess(root=ROOT, run_release_hold_only=False):
    """所有路径相对 root 解析，供自测在临时根上做反例探针。"""
    def rp(p):
        return Path(root) / Path(p).relative_to(ROOT)

    c = load(rp(CONTRACT), {})
    pf = load(rp(PREFLIGHT), {})
    sa = load(rp(STAGE_A), {})
    counts = c.get("status_counts", {})
    non_closed = []
    for gid, g in (c.get("groups") or {}).items():
        for cri in g.get("criteria", []):
            if cri.get("status") != "closed":
                non_closed.append({"id": cri.get("id"), "status": cri.get("status"),
                                   "remaining": cri.get("remaining")})
    inbox = rp(BATCH1) / "inbox"
    slots = {}
    for s in ("U1", "U2", "3", "4", "5"):
        d = inbox / s
        at = load(d / "attestation.json")
        originals = [p.name for p in sorted(d.iterdir())
                     if p.is_file() and p.name != "attestation.json" and "template" not in p.name] if d.is_dir() else []
        slots[s] = {
            "originals": originals,
            "attestation": bool(at),
            "state": ("READY_FOR_DRY_RUN" if at and originals else
                      "ATTESTATION_MISSING" if originals else "EMPTY_ORIGINAL"),
        }
    # dry-run 的权威判定由 apply 脚本给出；此处只读现状，不运行写逻辑
    rr = require_ready_exit() if root == ROOT else 2
    repro = rp(REPRO_CODEX)
    b_group_files = sorted(p.name for p in repro.iterdir()) if repro.is_dir() else []
    second = load(rp(SECOND_RESULT), {})
    handoff_text = rp(HANDOFF).read_text(encoding="utf-8") if rp(HANDOFF).is_file() else ""
    sources_text = rp(SOURCES).read_text(encoding="utf-8") if rp(SOURCES).is_file() else ""
    accept_machine = ("明示接受机器门禁" in handoff_text and "明示接受机器门禁" in sources_text)

    option1_closed = bool(second.get("context_isolated_new_conversation")
                          and second.get("verdict") == "PASS_REPLAY_ONLY"
                          and not second.get("independent_second_session"))
    review_status = ("ACCEPTED_BY_EXPLICIT_DECLARATION" if accept_machine else
                     "PASS_REPLAY_ONLY_NOT_INDEPENDENT" if second.get("verdict") == "PASS_REPLAY_ONLY"
                     else "PENDING_USER_DECISION")
    codex_only = [
        {"id": "B_group_D_reproduction", "status": "BLOCKED_CODEX_UNAVAILABLE",
         "blocks_p1_gate": False,
         "note": "实例 D 宿主对照实验；自变量=执行宿主，WorkBuddy 自跑即失效。与 pulse_preflight 门禁正交，跳过只影响对照实验结论完整性，须用户明示 waive 或等待恢复。"},
        {"id": "option_1_session_isolation",
         "status": "CLOSED_CONTEXT_ISOLATED_CONVERSATION" if option1_closed else "PENDING_FRESH_SESSION",
         "blocks_p1_gate": False,
         "note": "方案①的会话隔离部分：上下文隔离的新会话只读复放并回填 second_session_result.json 即闭环；同一宿主/账号/模型体系，不构成组织意义独立复核。"},
        {"id": "organizational_independent_review", "status": review_status,
         "blocks_p1_gate": not accept_machine,
         "note": ("用户 2026-12-23 13:08 明示走方案③，明示接受机器门禁 + 可重放证据替代组织意义独立复核，"
                  "已写入 HANDOFF.md 与 docs/SOURCES.md；仅解除本项复核口径，不降低 16 项契约、"
                  "共同制造条件、材料授权澄清与 P1-2 A/B/C 的任何硬门槛，不排名、不算分差、不放行生产。"
                  if accept_machine else
                  "方案①新会话只读复放不等于组织意义独立复核；跳过 Codex 后需 ②第三方只读签署 或 ③用户明示接受机器门禁并写入 HANDOFF 与 docs/SOURCES.md。")},
    ]
    non_codex = [
        {"id": "contract_16_criteria", "status": str(counts),
         "ok": all(v == 16 for v in counts.values()) and counts.get("closed") == 16,
         "note": "6 类责任方原件 + 签署 attestation，外部主体动作，任何 Agent 均不可代签。"},
        {"id": "preflight_require_ready", "exit": rr, "ok": rr == 0,
         "note": "语义为 manufacturing review pending，检查 production_release；提交人正式改写 preflight.json 后由门禁判定。"},
        {"id": "production_hold", "production_release": pf.get("production_release"),
         "hardware_tested": pf.get("hardware_tested"), "effective_uf": pf.get("effective_uf"),
         "ok": pf.get("production_release") is True},
        {"id": "common_manufacturing_conditions", "status": "UNVERIFIED_EXTERNAL", "ok": False,
         "note": "板厂/贴片/钢网共同能力与工艺版本，需责任方原件确认。"},
        {"id": "material_provenance_sources", "status": "UNRESOLVED_EXTERNAL", "ok": False,
         "note": "材料归属授权确认与 docs/SOURCES.md 澄清。"},
        {"id": "p1_2_stage_a1_a3", "a1": (sa.get("a1_stackup_materials") or {}).get("status"),
         "a3_filled": (sa.get("a3_excitation_and_boundaries") or {}).get("filled_values"), "ok": False,
         "note": "A1 层叠材料原件 BLOCKED、A3 激励/边界来源当前 0 项有依据；阶段 B 场求解与阶段 C 实测/DFM 均未执行。"},
    ]
    release_ready = all(x.get("ok") for x in non_codex) and all(not x["blocks_p1_gate"] for x in codex_only)
    release_verdict = "READY_FOR_RELEASE" if release_ready else "BLOCKED"

    # ---- 开发线：离线可复放门禁 + 生产 HOLD 完整性（不依赖责任方原件） ----
    hold_intact = (pf.get("production_release") is False and
                   pf.get("hardware_tested") is False and rr == 2)
    dev_checks = [
        {"id": "production_hold_intact", "production_release": pf.get("production_release"),
         "hardware_tested": pf.get("hardware_tested"), "require_ready_exit": rr,
         "ok": hold_intact,
         "note": "开发线要求生产 HOLD 保持：--require-ready 退出 2 属正常；退出 0 或 production_release=true 视为越权，直接判开发线异常"},
        {"id": "review_decision_settled", "decision": "OPTION_3_ACCEPT_MACHINE_GATE" if accept_machine else "PENDING_USER_DECISION",
         "ok": accept_machine,
         "note": "方案③已明示定案，开发线不因复核主体问题悬挂"},
    ]
    if root == ROOT and not run_release_hold_only:
        rep = run(rp(REPLAY_ALL))
        ver = run(rp(VERIFY_PACK))
        neg = run(rp(PROBE_NEG))
        dev_checks += [
            {"id": "replay_pack_pass", "exit": rep["exit"],
             "ok": rep["exit"] == 0 and "PASS_REPLAY_ONLY" in rep["out"],
             "note": "26 artifacts / 9 证据 / 7 门禁（含 --require-ready 退出 2 属正常）"},
            {"id": "evidence_pack_intact", "exit": ver["exit"],
             "ok": ver["exit"] == 0 and "verify PASS" in ver["out"],
             "note": "证据包按清单 SHA-256 完整一致、0 缺失"},
            {"id": "negative_probes_pass", "exit": neg["exit"],
             "ok": neg["exit"] == 0 and "PASS 10/10" in neg["out"],
             "note": "反例探针 10/10 保持可证伪性"},
        ]
    else:
        for n in ("replay_pack_pass", "evidence_pack_intact", "negative_probes_pass"):
            dev_checks.append({"id": n, "ok": True, "sandbox_skipped": True,
                               "note": "临时根反例仅测单字段不变性，不重跑全套离线门禁"})
    dev_ready = all(x["ok"] for x in dev_checks)
    dev_verdict = "READY_FOR_OFFLINE_DEVELOPMENT" if dev_ready else "BLOCKED_DEVELOPMENT"

    external_inputs_pending = [
        {"id": "inbox_originals", "not_ready_slots": sum(v["state"] != "READY_FOR_DRY_RUN" for v in slots.values()),
         "affects": "16 项契约中 10 项高信任判据关闭与投板放行；不阻断开发线离线门禁"},
        {"id": "p1_2_a1_a3", "a1": (sa.get("a1_stackup_materials") or {}).get("status"),
         "a3_filled": (sa.get("a3_excitation_and_boundaries") or {}).get("filled_values"),
         "affects": "P1-2 阶段 B 场求解需 A1 层叠材料与 A3 激励/边界，属任务级排期输入"},
        {"id": "common_manufacturing_conditions", "affects": "共同制造条件确认与投板放行"},
        {"id": "material_provenance_sources", "affects": "材料归属授权与 SOURCES.md 澄清"},
    ]

    return {
        "schema": "p1-readiness-v2",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "contract_sha256": sha(rp(CONTRACT)),
        "verdict": release_verdict,  # 兼容字段：始终代表投板/排名线
        "verdict_scope": "manufacturing_release_line",
        "development_line": {
            "verdict": dev_verdict,
            "ready_for_offline_development": dev_ready,
            "checks": dev_checks,
            "external_inputs_pending": external_inputs_pending,
            "may_proceed": ["P1-2 阶段 A 离线几何/来源登记", "阶段 B 场求解方法学与参数化准备",
                            "阶段 C 实测/DFM 计划", "候选器/门禁/重放包硬化", "证据包与交接整理"],
            "cannot_prove": ["16 项契约关闭", "可投板/解除生产 HOLD", "排名或分差计算",
                             "场求解与实测结论", "共同制造条件或材料授权"],
            "note": "开发线通过只证明离线可复放基础设施正常且生产 HOLD 未被破坏；任务级外部输入（如 A1 层叠材料）仍按具体任务排期，不得据此填 effective_uf 或改生产字段。",
        },
        "release_line": {
            "verdict": release_verdict,
            "ready_for_release": release_ready,
            "codex_dependent": codex_only,
            "non_codex_blockers": non_codex,
            "non_closed_criteria": non_closed,
        },
        "option_1_session_isolation": "CLOSED_CONTEXT_ISOLATED_CONVERSATION" if option1_closed else "PENDING_FRESH_SESSION",
        "independent_review_decision": "OPTION_3_ACCEPT_MACHINE_GATE" if accept_machine else "PENDING_USER_DECISION",
        "line_separation": {
            "declared_by_user": "2026-12-23 14:53",
            "development_gate": "离线可复放门禁 + 生产 HOLD 完整性",
            "release_gate": "16 项全 closed + --require-ready 退出 0 + 共同制造条件 + 材料授权澄清 + P1-2 A/B/C",
            "production_hold_preserved": hold_intact,
        },
        "inbox_slots": slots,
        "b_group_artifacts": b_group_files,
        "answer": (
            "按用户 2026-12-23 14:53 明示拆成两条线：开发线以离线可复放门禁、探针、证据包与生产 HOLD 完整性为准，"
            "不需要责任方原件，可继续推进 P1-2 离线可验证部分与门禁/证据硬化；投板/排名线死守 16 项契约全 closed、"
            "提交人改写 preflight.json 使 --require-ready（语义为 manufacturing review pending）退出 0、"
            "共同制造条件与材料授权/SOURCES.md 澄清、P1-2 A1/A3 与阶段 B/C，生产 HOLD、不排名、分差 null 均不变。"
            "方案③已定案仅解除复核主体独立性；B 组对照实验须用户明示 waive。开发线通过不代表可投板或可排名。"
        ),
    }


def self_test():
    cases, base = [], assess()

    def add(name, ok, detail=""):
        cases.append({"name": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    add("development_line_ready_while_release_blocked",
        base["development_line"]["verdict"] == "READY_FOR_OFFLINE_DEVELOPMENT" and
        base["release_line"]["verdict"] == "BLOCKED" and base["verdict"] == "BLOCKED")
    add("development_does_not_claim_release",
        bool(base["development_line"]["cannot_prove"]) and
        base["line_separation"]["production_hold_preserved"] is True)
    add("b_group_does_not_block_release",
        any(x["id"] == "B_group_D_reproduction" and not x["blocks_p1_gate"]
            for x in base["release_line"]["codex_dependent"]))
    add("require_ready_now_2", any(x["id"] == "preflight_require_ready" and x["exit"] == 2
                                   for x in base["release_line"]["non_codex_blockers"]))
    add("release_nine_criteria_non_closed", len(base["release_line"]["non_closed_criteria"]) == 9,
        str(len(base["release_line"]["non_closed_criteria"])))
    add("u1_attested_u2_to_5_empty",
        base["inbox_slots"]["U1"]["state"] == "READY_FOR_DRY_RUN"
        and base["inbox_slots"]["U1"]["attestation"] is True
        and all(v["state"] == "EMPTY_ORIGINAL" and not v["attestation"]
                for k, v in base["inbox_slots"].items() if k != "U1")
        and any(x["id"] == "U2" and x["status"] == "blocked"
                for x in base["release_line"]["non_closed_criteria"]))
    add("option_1_session_isolation_closed",
        base["option_1_session_isolation"] == "CLOSED_CONTEXT_ISOLATED_CONVERSATION")
    add("option_3_accepted_unblocks_review_only",
        base["independent_review_decision"] == "OPTION_3_ACCEPT_MACHINE_GATE" and
        any(x["id"] == "organizational_independent_review" and
            x["status"] == "ACCEPTED_BY_EXPLICIT_DECLARATION" and
            not x["blocks_p1_gate"] for x in base["release_line"]["codex_dependent"]) and
        base["release_line"]["verdict"] == "BLOCKED")
    # 反例 1：去掉两处明示声明后，方案①复放本身仍不构成组织意义独立复核
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        for rel in (CONTRACT, PREFLIGHT, STAGE_A, HANDOFF, SOURCES, SECOND_RESULT):
            dst = t / rel.relative_to(ROOT)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(rel.read_bytes())
        (t / HANDOFF.relative_to(ROOT)).write_text("时点记录（无方案③明示声明）\n", encoding="utf-8")
        (t / SOURCES.relative_to(ROOT)).write_text("来源与贡献（无方案③明示声明）\n", encoding="utf-8")
        no_decl = assess(t, run_release_hold_only=True)
        add("option_1_alone_not_independent_review",
            no_decl["independent_review_decision"] == "PENDING_USER_DECISION" and
            any(x["id"] == "organizational_independent_review" and
                x["status"] == "PASS_REPLAY_ONLY_NOT_INDEPENDENT" and
                x["blocks_p1_gate"] for x in no_decl["release_line"]["codex_dependent"]) and
            no_decl["release_line"]["verdict"] == "BLOCKED")
    # 反例 2：仅有「明示接受机器门禁」字样而其余硬阻断未清，投板线仍不得解锁
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        for rel in (CONTRACT, PREFLIGHT, STAGE_A, HANDOFF, SOURCES, SECOND_RESULT):
            dst = t / rel.relative_to(ROOT)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(rel.read_bytes())
        (t / HANDOFF.relative_to(ROOT)).write_text("明示接受机器门禁\n", encoding="utf-8")
        (t / SOURCES.relative_to(ROOT)).write_text("明示接受机器门禁\n", encoding="utf-8")
        fake = assess(t, run_release_hold_only=True)
        add("acceptance_alone_does_not_unlock_release", fake["verdict"] == "BLOCKED" and
            any(x["id"] == "organizational_independent_review" and
                x["status"] == "ACCEPTED_BY_EXPLICIT_DECLARATION" and
                not x["blocks_p1_gate"] for x in fake["release_line"]["codex_dependent"]))
    # 反例 3：开发线不得越过生产 HOLD —— 篡改 production_release=true 即判开发线异常
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        for rel in (CONTRACT, PREFLIGHT, STAGE_A, HANDOFF, SOURCES, SECOND_RESULT):
            dst = t / rel.relative_to(ROOT)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(rel.read_bytes())
        pf = load(t / PREFLIGHT.relative_to(ROOT))
        pf["production_release"] = True
        (t / PREFLIGHT.relative_to(ROOT)).write_text(json.dumps(pf, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        bad = assess(t, run_release_hold_only=True)
        add("development_cannot_bypass_production_hold",
            bad["development_line"]["verdict"] == "BLOCKED_DEVELOPMENT" and
            any(x["id"] == "production_hold_intact" and not x["ok"]
                for x in bad["development_line"]["checks"]) and
            bad["line_separation"]["production_hold_preserved"] is False)
    return {"verdict": "PASS" if all(c["status"] == "PASS" for c in cases) else "FAIL",
            "passed": sum(c["status"] == "PASS" for c in cases), "total": len(cases),
            "probes": cases}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        r = self_test()
        (HERE / "p1_readiness_probes.json").write_text(
            json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"p1 readiness probes: {r['verdict']} {r['passed']}/{r['total']}")
        return 0 if r["verdict"] == "PASS" else 1
    r = assess()
    if a.out:
        a.out.write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"p1 readiness: dev={r['development_line']['verdict']} | release={r['release_line']['verdict']} | "
          f"contract={r['contract_sha256'][:12]} | non_closed={len(r['release_line']['non_closed_criteria'])} | "
          f"slots_empty={sum(v['state'] == 'EMPTY_ORIGINAL' for v in r['inbox_slots'].values())}/5")
    return 0


if __name__ == "__main__":
    sys.exit(main())
