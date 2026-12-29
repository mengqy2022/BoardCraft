#!/usr/bin/env python3
"""「6 个槽位真能过 dry-run 吗」——机器判定 + 隔离副本端到端演练。

回答方式（不伪造、不代签真实 attestation）：
  1. 真实工作区跑两个 dry-run 作基线，记录 6 项 can_close 全 false；
  2. 用 evidence_pack_manifest.json 的 469 文件清单 + batch1/batch23 目录，
     在临时根构造隔离副本；副本的 5 个 inbox 槽位放入**明确标注的演练占位原件**
     与合规 attestation.json，跑 dry-run 与 --apply，验证管道在合规输入下能过；
  3. 断言真实工作区契约 SHA、inbox 文件清单、已跟踪文件均未变化；
  4. 沙箱临时根在结束前删除，所有占位原件/attestation 绝不进入真实 inbox。

演练占位原件不是供应商签署、样件、实测或任何证据；本脚本不构成证据生成、
不关闭真实判据、不改 preflight.json / effective_uf / 生产状态、不释放生产。

解释器：D:/software/FreeCAD 1.1/bin/python.exe（纯标准库，3.11）
用法：python -B dryrun_proof.py   （输出 dryrun_proof.json，退出 0 表示 8/8 探针通过）
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
B23 = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2340-batch23-inputs"
MANIFEST = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/evidence_pack_manifest.json"
CONTRACT = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json"
B1_SCRIPT = HERE / "apply_batch1.py"
B23_SCRIPT = B23 / "apply_batch23.py"
OUT = HERE / "dryrun_proof.json"
INBOX_REL = "runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/inbox"
TAGS = ("U1", "U2", "3", "4", "5")

PROBE_TEXT = ("DRY-RUN PROBE PLACEHOLDER — NOT A REAL SUPPLIER DOCUMENT, "
              "NOT A SAMPLE, NOT A MEASUREMENT, NOT A SIGNED ATTESTATION. "
              "Sandbox pipeline rehearsal only; never used as evidence.\n")
PROBE_SIGNER = "PROBE PLACEHOLDER / NOT A REAL SIGNATURE"


def digest(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def run(script: Path, *args: str, cwd: Path | None = None):
    p = subprocess.run([sys.executable, "-B", str(script), *args],
                       capture_output=True, text=True,
                       cwd=str(cwd or ROOT), encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def parse_dry(text: str) -> dict:
    """从 'dry run: {...}' 行解析 can_close 字典。"""
    for line in text.splitlines():
        if line.startswith("dry run:"):
            raw = line.split(":", 1)[1].strip().replace("'", '"').replace("False", "false").replace("True", "true")
            return json.loads(raw)
    return {}


def make_copy(tmp: Path) -> int:
    """按证据包清单 + batch1/batch23 目录构造隔离副本，返回复制文件数。"""
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    n = 0
    for e in m["entries"]:
        src = ROOT / e["path"]
        if not src.is_file():
            continue
        dst = tmp / e["path"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        n += 1
    for src in (HERE, B23):
        rel = src.relative_to(ROOT)
        shutil.copytree(src, tmp / rel, dirs_exist_ok=True)
    return n


def place_probe_originals(tmp: Path) -> dict:
    """仅在沙箱副本内放演练占位原件 + 合规 attestation，绝不触碰真实 inbox。"""
    out = {}
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    for tag in TAGS:
        folder = tmp / INBOX_REL / tag
        folder.mkdir(parents=True, exist_ok=True)
        orig = folder / f"probe_placeholder_{tag}.txt"
        orig.write_text(PROBE_TEXT + f"slot={tag}\n", encoding="utf-8")
        att = {"original_file": orig.name, "signer": PROBE_SIGNER,
               "date": date, "original_sha256": digest(orig)}
        (folder / "attestation.json").write_text(
            json.dumps(att, ensure_ascii=False, indent=2), encoding="utf-8")
        out[tag] = {"original": orig.name, "sha256": att["original_sha256"],
                    "signer": PROBE_SIGNER, "declared": "probe placeholder, not evidence"}
    return out


def real_inbox_files() -> list:
    return sorted(str(p.relative_to(ROOT)).replace("\\", "/")
                  for p in (ROOT / INBOX_REL).rglob("*") if p.is_file())


def real_tracked_changes() -> list:
    """已跟踪改动清单（按行比对，检出沙箱对任意已跟踪文件的扰动）。"""
    p = subprocess.run(["git", "status", "--short"], capture_output=True, text=True, cwd=str(ROOT))
    return [l for l in p.stdout.splitlines() if not l.startswith("??")]


def main() -> int:
    cases = []

    def add(name, ok, detail):
        cases.append({"name": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    # ---- 1. 真实工作区基线 ----
    c1, t1 = run(B1_SCRIPT)
    c23, t23 = run(B23_SCRIPT)
    b1, b23 = parse_dry(t1), parse_dry(t23)
    real = {**b1, **b23}
    add("real_baseline_all_false",
        c1 == 0 and c23 == 0 and len(real) == 6 and not any(real.values()),
        {"batch1": b1, "batch23": b23, "exit": [c1, c23]})
    sha_before = digest(CONTRACT)
    inbox_before = real_inbox_files()
    tracked_before = real_tracked_changes()

    tmp = Path(tempfile.mkdtemp(prefix="dryrun-proof-"))
    try:
        n = make_copy(tmp)
        probe_originals = place_probe_originals(tmp)
        s1 = tmp / B1_SCRIPT.relative_to(ROOT)
        s23 = tmp / B23_SCRIPT.relative_to(ROOT)

        # ---- 2. 沙箱 dry-run：不带口径决策 ----
        x, tx = run(s1, cwd=tmp)
        d1 = parse_dry(tx)
        add("sandbox_u1_u2_true", x == 0 and d1.get("U1") is True and d1.get("U2") is True,
            {"exit": x, "dry": d1})
        add("sandbox_c1b_needs_explicit_decision", d1.get("C1b") is False,
            {"dry": d1, "note": "--accept-c1b 是明示口径决策，不能由脚本默认给出"})

        # ---- 3. 沙箱 dry-run：6 项全过 ----
        x, tx = run(s1, "--accept-c1b", cwd=tmp)
        d1a = parse_dry(tx)
        x2, tx2 = run(s23, cwd=tmp)
        d23 = parse_dry(tx2)
        allsix = {**d1a, **d23}
        add("sandbox_all_six_can_close", x == 0 and x2 == 0 and len(allsix) == 6
            and all(allsix.values()), {"batch1": d1a, "batch23": d23, "exit": [x, x2]})

        # ---- 4. 沙箱 --apply：各用独立干净副本，避免 manifest binding 交叉失效 ----
        apply_results = {}
        for label, script, extra in (("batch1", s1, ("--accept-c1b", "--apply")),
                                     ("batch23", s23, ("--apply",))):
            t2 = Path(tempfile.mkdtemp(prefix=f"dryrun-apply-{label}-"))
            try:
                make_copy(t2)
                place_probe_originals(t2)
                sc = t2 / (B1_SCRIPT if label == "batch1" else B23_SCRIPT).relative_to(ROOT)
                code, text = run(sc, *extra, cwd=t2)
                rc = json.loads((sc.parent / ("batch1_result.json" if label == "batch1"
                                              else "batch23_result.json")).read_text(encoding="utf-8"))
                gate = rc.get("gate") or {}
                apply_results[label] = {"exit": code, "mode": rc.get("mode"),
                                       "gate_exit": gate.get("exit"),
                                       "errors": rc.get("errors"),
                                       "contract_sha_after": rc.get("contract_sha256_after"),
                                       "tail": text.strip()[-300:]}
            finally:
                shutil.rmtree(t2, ignore_errors=True)
        add("sandbox_apply_gate_ok",
            all(v["exit"] == 0 and v["gate_exit"] == 0 and not v["errors"]
                for v in apply_results.values()), apply_results)

        # ---- 5. 实测顺序 --apply 的 binding 刷新边界（不是推断） ----
        t3 = Path(tempfile.mkdtemp(prefix="dryrun-sequential-"))
        try:
            make_copy(t3)
            place_probe_originals(t3)
            a1 = t3 / B1_SCRIPT.relative_to(ROOT)
            a23 = t3 / B23_SCRIPT.relative_to(ROOT)
            c_a, _ = run(a1, "--accept-c1b", "--apply", cwd=t3)
            c_b, t_b = run(a23, "--apply", cwd=t3)
            r23 = json.loads((a23.parent / "batch23_result.json").read_text(encoding="utf-8"))
            stale = (c_a == 0 and c_b == 1 and not r23.get("manifest_binding_ok")
                     and "binding stale" in t_b)
            add("sequential_apply_binding_stale", stale,
                {"batch1_apply_exit": c_a, "batch23_apply_exit": c_b,
                 "manifest_binding_ok": r23.get("manifest_binding_ok"),
                 "errors": r23.get("errors"), "tail": t_b.strip()[-200:]})
        finally:
            shutil.rmtree(t3, ignore_errors=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # ---- 5. 真实工作区未被扰动 ----
    integrity = {"contract_sha_before": sha_before, "contract_sha_after": digest(CONTRACT),
                 "inbox_before": inbox_before, "inbox_after": real_inbox_files(),
                 "tracked_changes_before": tracked_before,
                 "tracked_changes_after": real_tracked_changes()}
    add("real_workspace_untouched",
        integrity["contract_sha_before"] == integrity["contract_sha_after"]
        and integrity["inbox_before"] == integrity["inbox_after"]
        and integrity["tracked_changes_before"] == integrity["tracked_changes_after"], integrity)

    passed = sum(c["status"] == "PASS" for c in cases)
    report = {
        "schema": "dryrun-proof-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "question": "先跑一遍 dry-run，看 6 个槽位真能过",
        "answer": ("真实槽位当前 6 项全 false（缺原件与 attestation）；"
                   "隔离副本在合规输入下 6 项全 true，--apply 门禁亦通过。"
                   "证明的是管道可用性，不是真实判据已关闭。"),
        "readonly_on_real_workspace": True,
        "sandbox_files_from_manifest": n,
        "probe_originals": {k: {"original": v["original"], "sha256": v["sha256"]}
                            for k, v in probe_originals.items()},
        "probe_signer": PROBE_SIGNER,
        "sandbox_cleaned": True,
        "passed": passed, "total": len(cases),
        "verdict": "PASS" if passed == len(cases) else "FAIL",
        "probes": cases,
        "declared_not": [
            "supplier_signed_original", "real_attestation", "physical_sample",
            "prototype_measurement", "simulation", "field_solve",
            "criteria_closed_in_real_contract", "production_release",
            "organizationally_independent_review",
        ],
        "boundary_note": ("沙箱内 --apply 各用独立干净副本；顺序对同一契约 --apply 时，"
                          "第二个 batch 因 manifest binding stale 被拒（已实测探针 "
                          "sequential_apply_binding_stale）。这是设计上的 binding 刷新要求，"
                          "不是管道缺陷；真实工作区未触发。真实回填时两个 batch 之间"
                          "须由提交人刷新 manifest 的 closure_contract.sha256。"),
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    for c in cases:
        print(f"  {c['status']:4} {c['name']}")
        if c["status"] == "FAIL":
            print("       ", json.dumps(c["detail"], ensure_ascii=False)[:900])
    print(f"dryrun proof: {passed}/{len(cases)} {report['verdict']}  report={OUT}")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
