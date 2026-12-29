#!/usr/bin/env python3
"""责任方原件入槽位预检器（只读，绝不代签）。

用途：把「原件入槽位」从口头说明变成机器可判定状态。对每个槽位只读扫描，
列出原件文件与 SHA-256，按 apply_batch1.py::validate_inbox 同一套字段规则
校验 attestation.json，输出四态判定与下一步命令。
额外加严一项：任何字段残留模板占位符（<填：…> / 尖括号值）一律拒绝——
validate_inbox 对 signer 只判非空，原样保留 <填：…> 会被放行。此为加严而非放宽；
READY_FOR_DRY_RUN 仅表示可跑 dry-run，权威判定仍以 dry-run / 门禁为准。

四态：
  EMPTY_ORIGINAL       槽位只有模板，既无原件也无 attestation.json
  ATTESTATION_MISSING  原件已到位，缺 attestation.json
  ATTESTATION_INVALID  attestation.json 存在但字段/原件 SHA 不合规
  READY_FOR_DRY_RUN    字段与 SHA 全合规，可跑 apply_batch*.py dry-run

本脚本不写 attestation.json、不生成签署草稿、不改契约与生产状态、不代签。
--self-test 用临时目录构造 5 类反例/正例，绝不污染真实槽位。

解释器：D:/software/FreeCAD 1.1/bin/python.exe（纯标准库，3.11）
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
HEX64 = re.compile(r"^[0-9a-f]{64}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# 槽位 -> (对应判据, 责任方, 证据类型)。来源：
#   batch1_inputs_manifest.json 的 inputs[].target_criteria / owner
#   batch23_result.json 的 slots[].criteria
SLOTS = {
    "U1": (["U1"], "连接器供应商 / 厂家 AE（TYPE-C-31-M-17 / 韩荣 HRO）", "supplier_confirmation"),
    "U2": (["U2"], "PCB 板厂", "supplier_confirmation"),
    "3":  (["L2"], "贴片厂 / 钢网厂", "assembly_document"),
    "4":  (["U3", "U4b", "S2"], "样件装配 / 结构", "physical_sample"),
    "5":  (["L3", "C1c", "C1d"], "样机实测", "measurement"),
}
# C1b 不走 inbox（attestation_required=false），属口径决策 + 官方逐点系列
NON_INBOX = {
    "C1b": "需 --accept-c1b 明示口径决策；独立老化逐点系列与精确封装码归属族数据的官方确认仍 open",
}

OUT = HERE / "intake_precheck.json"
PROBES = HERE / "intake_precheck_probes.json"


def digest(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _placeholder(v) -> bool:
    """模板占位符未替换（<填：…> 或尖括号值）。加严项，见模块 docstring。"""
    s = str(v)
    return "<填" in s or ("<" in s and ">" in s)


def check_slot(folder: Path, tag: str) -> dict:
    """只读判定单个槽位。"""
    criteria, owner, etype = SLOTS[tag]
    att = folder / "attestation.json"
    files = sorted(f for f in folder.iterdir() if f.is_file()) if folder.is_dir() else []
    originals = [f for f in files
                 if f.name not in {"attestation.json", "attestation.template.json"}]
    detail = {
        "inbox": f"inbox/{tag}",
        "criteria": criteria,
        "owner": owner,
        "evidence_type": etype,
        "attestation_required": True,
        "originals": [{"name": f.name, "bytes": f.stat().st_size, "sha256": digest(f)}
                      for f in originals],
        "attestation_present": att.is_file(),
        "errors": [],
        "next": [],
    }

    if not att.is_file():
        detail["status"] = "ATTESTATION_MISSING" if originals else "EMPTY_ORIGINAL"
        detail["errors"].append("attestation.json missing")
    else:
        try:
            a = json.loads(att.read_text(encoding="utf-8"))
        except (ValueError, OSError) as e:
            a = {}
            detail["errors"].append(f"attestation unreadable: {e}")
        signer, date, want = a.get("signer"), a.get("date"), a.get("original_sha256")
        for field in ("original_file", "signer", "date", "original_sha256"):
            if _placeholder(a.get(field)):
                detail["errors"].append(f"template placeholder not replaced: {field}")
        if not signer:
            detail["errors"].append("signer missing")
        if not date or not DATE.fullmatch(str(date)):
            detail["errors"].append("date missing or not YYYY-MM-DD")
        if not want or not HEX64.fullmatch(str(want)):
            detail["errors"].append("original_sha256 missing or not 64 lowercase hex")
        orig = folder / str(a.get("original_file", ""))
        if not a.get("original_file") or not orig.is_file():
            detail["errors"].append("original_file missing on disk")
        elif digest(orig) != want:
            detail["errors"].append(
                f"original SHA mismatch: disk {digest(orig)} vs attestation {want}")
        detail["status"] = "ATTESTATION_INVALID" if detail["errors"] else "READY_FOR_DRY_RUN"
        detail["attestation_fields"] = {
            "original_file": a.get("original_file"),
            "signer": signer,
            "date": date,
            "original_sha256": want,
        }

    s = detail["status"]
    if s == "EMPTY_ORIGINAL":
        detail["next"] = [
            f"责任方把签署原件放入 inbox/{tag}/",
            f"sha256sum 'runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/inbox/{tag}/<原件文件名>'",
            f"复制 attestation.template.json 为 attestation.json 并填 4 字段（不得代签）",
            "重跑本预检器直到 READY_FOR_DRY_RUN",
        ]
    elif s == "ATTESTATION_MISSING":
        detail["next"] = [
            "求原件 SHA-256 后复制模板填 attestation.json 的 4 字段（signer/date 由责任方给）",
            "重跑本预检器直到 READY_FOR_DRY_RUN",
        ]
    elif s == "ATTESTATION_INVALID":
        detail["next"] = ["按 errors 逐项修正 attestation.json 或原件后重跑本预检器"]
    else:
        batch = "apply_batch1.py" if tag in ("U1", "U2") else (
            "runs/P0-Pulse-R2-BLUE/20261222-2340-batch23-inputs/apply_batch23.py")
        detail["next"] = [
            f"python -B {batch}  (dry-run，先看 can_close)",
            f"python -B {batch} --apply  (确认后才回填，门禁失败会回滚契约)",
        ]
    return detail


def build() -> dict:
    slots = {tag: check_slot(HERE / "inbox" / tag, tag) for tag in SLOTS}
    counts = {}
    for d in slots.values():
        counts[d["status"]] = counts.get(d["status"], 0) + 1
    return {
        "schema": "intake-precheck-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "root": str(ROOT).replace("\\", "/"),
        "readonly": True,
        "does_not_sign": True,
        "status_counts": counts,
        "slots": slots,
        "non_inbox": NON_INBOX,
        "next_commands": [
            "apply_batch1.py            # U1/U2/C1b dry-run",
            "apply_batch23.py           # 3/4/5 dry-run",
            "apply_batch1.py --apply    # 仅当对应槽位 READY_FOR_DRY_RUN 且人工确认",
            "apply_batch23.py --apply",
        ],
        "declared_not": [
            "supplier_signed_original", "attestation_signing", "prototype_measurement",
            "simulation", "field_solve", "production_release", "organizationally_independent_review",
        ],
        "errors": [],
    }


def self_test() -> int:
    """构造 5 类槽位形态，验证判定正确；用临时目录，绝不碰真实槽位。"""
    cases = []
    tmp = Path(tempfile.mkdtemp(prefix="intake-precheck-"))
    try:
        def mk(name, original=None, att=None):
            f = tmp / name
            f.mkdir(parents=True, exist_ok=True)
            (f / "attestation.template.json").write_text('{"original_file":"<填：…>"}', encoding="utf-8")
            if original is not None:
                (f / "orig.pdf").write_bytes(original)
            if att is not None:
                (f / "attestation.json").write_text(json.dumps(att, ensure_ascii=False), encoding="utf-8")
            return f

        blob = b"HRO TYPE-C-31-M-17 confirmation 2026-12-23"
        sha = hashlib.sha256(blob).hexdigest()
        good = {"original_file": "orig.pdf", "signer": "韩荣 HRO 厂家 AE / 张三",
                "date": "2026-12-23", "original_sha256": sha}

        # 1 只有模板
        f = mk("only_template")
        d = check_slot(f, "U1")
        cases.append({"name": "only_template_empty_original", "expect": "EMPTY_ORIGINAL",
                      "got": d["status"], "status": "PASS" if d["status"] == "EMPTY_ORIGINAL" else "FAIL"})
        # 2 原件到位但无 attestation
        f = mk("original_only", original=blob)
        d = check_slot(f, "U1")
        cases.append({"name": "original_without_attestation", "expect": "ATTESTATION_MISSING",
                      "got": d["status"], "status": "PASS" if d["status"] == "ATTESTATION_MISSING" else "FAIL"})
        # 3 attestation 保留占位符
        f = mk("placeholder", original=blob, att={**good, "signer": "<填：签署方>"})
        d = check_slot(f, "U1")
        ok = d["status"] == "ATTESTATION_INVALID"
        cases.append({"name": "placeholder_signer_rejected", "expect": "ATTESTATION_INVALID",
                      "got": d["status"], "status": "PASS" if ok else "FAIL", "errors": d["errors"]})
        # 4 SHA 不匹配
        f = mk("sha_mismatch", original=blob, att={**good, "original_sha256": "0" * 64})
        d = check_slot(f, "U1")
        ok = d["status"] == "ATTESTATION_INVALID" and any("mismatch" in e for e in d["errors"])
        cases.append({"name": "sha_mismatch_rejected", "expect": "ATTESTATION_INVALID",
                      "got": d["status"], "status": "PASS" if ok else "FAIL", "errors": d["errors"]})
        # 5 全合规
        f = mk("ready", original=blob, att=good)
        d = check_slot(f, "U1")
        ok = d["status"] == "READY_FOR_DRY_RUN" and not d["errors"]
        cases.append({"name": "fully_valid_ready", "expect": "READY_FOR_DRY_RUN",
                      "got": d["status"], "status": "PASS" if ok else "FAIL"})
        # 6 正对照：真实槽位当前应全部 EMPTY_ORIGINAL
        real = build()
        ok = all(s["status"] == "EMPTY_ORIGINAL" for s in real["slots"].values())
        cases.append({"name": "real_slots_all_empty", "expect": "all EMPTY_ORIGINAL",
                      "got": real["status_counts"], "status": "PASS" if ok else "FAIL"})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    passed = sum(c["status"] == "PASS" for c in cases)
    report = {"schema": "intake-precheck-probes-v1",
              "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "passed": passed, "total": len(cases),
              "verdict": "PASS" if passed == len(cases) else "FAIL", "probes": cases}
    PROBES.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    for c in cases:
        print(f"  {c['status']:4} {c['name']:32} -> {c['got']}")
    print(f"intake precheck probes: {passed}/{len(cases)} {report['verdict']}")
    return 0 if passed == len(cases) else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true", help="run 6 negative/positive probes")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    r = build()
    OUT.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"intake precheck: {r['status_counts']}")
    for tag, d in r["slots"].items():
        extra = f" | {'; '.join(d['errors'])}" if d["errors"] else ""
        print(f"  {tag:3} {d['status']:22} originals={len(d['originals'])}{extra}")
    print(f"report: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
