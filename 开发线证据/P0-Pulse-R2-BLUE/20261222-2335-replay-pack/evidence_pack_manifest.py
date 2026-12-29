"""生成一键重放包的证据清单（相对工作区根路径 + SHA-256）。

用途：方案①「另一会话重放探针」在干净环境/另一会话执行时，按清单取回文件，
再用 verify_evidence_pack.py 判定缺项与字节一致性，最后跑 replay_all.py。
"""
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
STAGE = "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09"
CLOSURE = "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure"
BATCH1 = "runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs"
TOOLS = "contest/BoardCraft/tools"
ENG = "engineering/tools"

# 与 replay_all.py 的 paths()/check_evidence()、check_pcb_rule_gate.py 的静态登记保持一致
REPLAY_PACK = [
    f"runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/{n}" for n in
    ("replay_all.py", "probe_negative.py", "evidence_pack_manifest.py",
     "verify_evidence_pack.py", "REPLAY_GUIDE.md", "README.md",
     "SECOND_SESSION_REQUEST.md", "MESSAGE_TO_NEW_SESSION.md")
] + ["HANDOFF.md", "contest/BoardCraft/docs/SOURCES.md"]  # 方案③明示口径的判定输入
GATES = [
    f"{ENG}/{n}" for n in ("check_pcb_rule_gate.py", "check_pcb_stage.py")
] + [
    f"{TOOLS}/{n}" for n in ("check_v09_review.py",
                             "pulse_preflight.py", "quality.py", "electrical.py")
]
EVIDENCE = [
    f"{STAGE}/PCB_STAGE_FINAL.json",
    f"{STAGE}/evidence/engineering-review.json",
    f"{STAGE}/pcb/PCB1.epcb2",
    f"{CLOSURE}/preflight_closure.json",
    f"{STAGE}/evidence/equivalence-v2.json",
    f"{BATCH1}/c1b_official_curves.json",
    f"{BATCH1}/batch1_inputs_manifest.json",
    f"{BATCH1}/inbox/ATTESTATION_GUIDE.md",
    # U1 回填后契约 evidence[1] 指向该原件；缺它则隔离骨架的 preflight_closure_gate 报 stale
    f"{BATCH1}/inbox/U1/HRO_TYPE-C-3-1-M-17_hroparts.pdf",
    f"{BATCH1}/inbox/U1/attestation.json",
    "contest/BoardCraft/examples/F_Pulse_R2/evidence/preflight.json",
]
RULE_GATE_DEPS = [
    "AGENTS.md",
    "engineering/standards/PCB_LAYOUT_ROUTING.md",
    "engineering/standards/PCB_RULE_PROFILE.md",
    "engineering/notes/PCB_LAYOUT_RULES_RESEARCH_20261028.md",
    "engineering/WORKFLOW.md",
    "engineering/PROJECT_TEMPLATE/PCB_REVIEW.md",
    "engineering/PROJECT_TEMPLATE/DESIGN_RULES.md",
    "engineering/standards/PCB_STAGE_REVIEW.md",
    "engineering/standards/HARDWARE_DESIGN_WORKFLOW.md",
    "engineering/PROJECT_TEMPLATE/DESIGN_EVIDENCE.md",
    "engineering/standards/HARDWARE_RULE_ROUTING.md",
    "contest/BoardCraft/tests/test_check_v09_review.py",
    f"{CLOSURE}/offline_recheck.json",
    f"{CLOSURE}/external_sources.json",
]
# 契约 evidence 与门禁 --check 实际读取的 R2 证据目录（自动发现，不硬编码文件名）
_R2_EV = ROOT / "contest/BoardCraft/examples/F_Pulse_R2/evidence"
CONTRACT_EVIDENCE = [
    f"contest/BoardCraft/{p}" for p in (
        "examples/F_Pulse_R2/BoardCraft_F_Pulse_R2/pcb/PCB1.epcb2",
        "examples/F_Pulse_R2/intent.json",
        "examples/F_Pulse_R2/purchase.csv",
    )
] + [f"contest/BoardCraft/examples/F_Pulse_R2/evidence/{f.name}"
     for f in sorted(_R2_EV.iterdir()) if f.is_file()]
# quality/electrical --check 经 native_files() 遍历的原生工程与其 evidence（自动发现）
_EX = ROOT / "contest/BoardCraft/examples"
NATIVE_PROJECTS = ["contest/BoardCraft/examples/F_Pulse_R2/bom.json"]
for _ep in sorted(_EX.glob("**/*.eprj3")):
    _d = _ep.parent
    NATIVE_PROJECTS.append(_ep.relative_to(ROOT).as_posix())
    for _n in ("sch/Main/Main.ecfg", "sch/Main/P1.esch2", "pcb/PCB1.epcb2"):
        _f = _d / _n
        if _f.is_file():
            NATIVE_PROJECTS.append(_f.relative_to(ROOT).as_posix())
    for _n in ("inventory.json", "stage-final.json"):
        _f = _d.parent / "evidence" / _n
        if _f.is_file():
            NATIVE_PROJECTS.append(_f.relative_to(ROOT).as_posix())

# quality.py / electrical.py --check 与 contest_audit 读取的数据与模板
CHECK_DATA = [
    f"contest/BoardCraft/{p}" for p in (
        "provenance.json", "profiles/electrical-parts.json", "profiles/contest-examples.json",
        "evidence/quality.json", "evidence/quality-cli.json", "evidence/quality-gate.json",
        "evidence/transfer-width.json", "evidence/electrical-suite-cli.json",
        "evidence/electrical-suite.json", "evidence/electrical-suite-gate.json",
        "tools/quality-view.html", "tools/electrical-view.html",
        "review/quality.html", "review/electrical-suite.html",
    )
]
# 门禁 --check 运行时还会读取 profiles/evidence/review 下的数据，自动发现避免逐项漏列
_EXTRA = [ROOT / "contest/BoardCraft" / p for p in
          ("profiles", "evidence", "review", "references", "examples/F_Pulse_R2", "examples/F_Pulse",
           "examples/A_Button_LED/repro_codex/evidence",
           "examples/B_STM32_MinSys/repro_codex/evidence",
           "examples/B_STM32_R2/evidence")]
CHECK_DATA += [f.relative_to(ROOT).as_posix() for d in _EXTRA
               for f in sorted(d.rglob("*")) if f.is_file()]


def gate_modules():
    """从 7 个门禁脚本递归解析同目录 import，避免硬编码模块清单。"""
    search = [ROOT / TOOLS, ROOT / "contest/BoardCraft/tests", ROOT / ENG]
    seen, queue = set(), [ROOT / g for g in GATES]
    while queue:
        f = queue.pop()
        if not f.is_file() or f in seen:
            continue
        seen.add(f)
        for m in re.finditer(r"^\s*(?:from|import)\s+([A-Za-z_][A-Za-z0-9_]*)",
                             f.read_text(encoding="utf-8"), re.M):
            for d in search:
                c = d / (m.group(1) + ".py")
                if c.is_file() and c not in seen:
                    queue.append(c)
    return sorted(f.relative_to(ROOT).as_posix() for f in seen)


GROUPS = {"replay_pack": REPLAY_PACK, "gates": GATES, "gate_modules": gate_modules(),
          "evidence": EVIDENCE, "rule_gate_deps": RULE_GATE_DEPS,
          "contract_evidence": CONTRACT_EVIDENCE, "check_data": CHECK_DATA,
          "native_projects": NATIVE_PROJECTS}


def artifacts():
    """26 个 artifacts 的 path 相对阶段记录目录。"""
    d = json.loads((ROOT / STAGE / "PCB_STAGE_FINAL.json").read_text(encoding="utf-8-sig"))
    return [f"{STAGE}/{a['path']}" for a in d.get("artifacts", {}).values()]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def build(root=ROOT):
    entries, seen = [], set()
    for group, paths in list(GROUPS.items()) + [("artifacts", artifacts())]:
        for rel in paths:
            if rel in seen:
                continue
            seen.add(rel)
            f = Path(root) / rel
            entries.append({"group": group, "path": rel,
                            "sha256": sha(f) if f.is_file() else None,
                            "bytes": f.stat().st_size if f.is_file() else None,
                            "present": f.is_file()})
    return {
        "schema": "pulse-evidence-pack-manifest-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "root": str(Path(root).resolve()),
        "groups": {g: len(v) for g, v in GROUPS.items()},
        "artifact_count": len(artifacts()),
        "total": len(entries),
        "scope": "files needed by replay_all.py paths/evidence/artifacts, seven gates and rule-gate static registrations",
        "coverage_note": "不声称覆盖门禁运行时所有隐式读取；干净环境完备性以隔离副本跑 replay_all.py 的退出码为准",
        "entries": entries,
    }


def main():
    out = build()
    missing = [e["path"] for e in out["entries"] if not e["present"]]
    (HERE / "evidence_pack_manifest.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"manifest: {out['total']} files, groups={out['groups']}, artifacts={out['artifact_count']}")
    if missing:
        print("MISSING:", *missing, sep="\n  ")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
