"""Batch-2/3 external-input backfill for the P1-1 closure contract.

Default is a read-only dry run. With --apply it writes back only slots whose
original + attestation passed the *same* validator used by batch 1, then
replays check_preflight_closure.py; gate failure restores the exact original
contract bytes. Nothing here fabricates a signature, sample or measurement,
and it never touches preflight.json, effective_uf or production flags.
"""
import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH1 = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs"
sys.path.insert(0, str(BATCH1))
import apply_batch1 as b1  # noqa: E402  (reuse the real validator, do not reimplement)

MANIFEST = HERE / "batch23_inputs_manifest.json"
RESULT = HERE / "batch23_result.json"
CONTRACT = b1.CONTRACT

# Slot -> criteria it can close, plus honest evidence wording.
SLOTS = {
    "3": {
        "criteria": ["L2"],
        "source": "贴片厂/钢网厂钢网开口图、1:1 贴装图与首件极性照片（inbox/3）",
        "supports": "为 L2 提供钢网开口与实物极性方向的责任方签署原件",
        "cannot_prove": "单份原件不等于样件结构实测或电气测量；不释放生产",
    },
    "4": {
        "criteria": ["U3", "U4b", "S2"],
        "source": "样件装配/结构实测记录（inbox/4）",
        "supports": "为 U3/U4b/S2 提供插合深度、焊端重叠、按压空间与触点方向的样件实测",
        "cannot_prove": "不证明电气测量、供应商书面确认或共同制造条件；不释放生产",
    },
    "5": {
        "criteria": ["L3", "C1c", "C1d"],
        "source": "样机实测记录与原始数据（inbox/5）",
        "supports": "为 L3/C1c/C1d 提供三色电流、最差工况有效容量与启动/负载阶跃波形",
        "cannot_prove": "不证明 EMC 认证、热实测或 DFM 批准；effective_uf 由提交人另行改写 preflight.json",
    },
}


def slot_evidence(tag, entry):
    s = SLOTS[tag]
    return dict(entry, source=s["source"], supports=s["supports"], cannot_prove=s["cannot_prove"])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true", help="write back validated slots")
    a = ap.parse_args()

    manifest = b1.load(MANIFEST)
    original_bytes = CONTRACT.read_bytes()
    report = {
        "schema": "batch23-apply-result-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "mode": "apply" if a.apply else "dry_run",
        "contract": b1.rel(CONTRACT),
        "contract_sha256_before": hashlib.sha256(original_bytes).hexdigest(),
        "manifest_sha256": b1.digest(MANIFEST),
        "manifest_binding_ok": hashlib.sha256(original_bytes).hexdigest() ==
                               manifest["binding"]["closure_contract"]["sha256"],
        "slots": {}, "gate": None, "errors": [],
    }
    if not report["manifest_binding_ok"]:
        report["errors"].append("manifest binding sha mismatch: refresh binding after any contract change")
        RESULT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("manifest binding stale; no writeback performed")
        return 1

    d = b1.load(CONTRACT)
    cm = b1.criteria_map(d)
    eligible = []
    for tag, spec in SLOTS.items():
        entry, reasons = b1.validate_inbox(tag)
        ok = entry is not None
        report["slots"][tag] = {
            "inbox": f"inbox/{tag}",
            "criteria": {cid: {"status_now": cm[cid]["status"], "evidence_type": cm[cid]["evidence_type"]}
                         for cid in spec["criteria"]},
            "attestation_required": True,
            "can_close": ok,
            "reason": "原件与 attestation 齐备且 SHA 一致" if ok else "; ".join(reasons),
        }
        if ok:
            eligible.append((tag, entry))

    if not a.apply:
        report["note"] = "dry run: contract untouched; --apply required to write back"
        RESULT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("dry run:", {k: v["can_close"] for k, v in report["slots"].items()})
        for k, v in report["slots"].items():
            print(" ", k, "can_close=", v["can_close"], "|", v["reason"])
        return 0

    if not eligible:
        report["errors"].append("no slot eligible for writeback; contract untouched")
        RESULT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("no eligible slot; contract untouched")
        return 1

    for tag, entry in eligible:
        ev = slot_evidence(tag, entry)
        for cid in SLOTS[tag]["criteria"]:
            c = cm[cid]
            c["evidence"] = list(c.get("evidence", [])) + [ev]
            c["status"] = "closed"
            c["remaining"] = "无"
    b1.recompute(d, cm)
    d.setdefault("batch23_updates", []).append({
        "utc": report["utc"],
        "slots_closed": [t for t, _ in eligible],
        "criteria_closed": [c for t, _ in eligible for c in SLOTS[t]["criteria"]],
        "note": "仅追加责任方原件证据并更新判据状态；未改 preflight.json、effective_uf、生产状态、工具源码或安全策略",
    })
    CONTRACT.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    g = b1.run_gate()
    report["gate"] = g
    report["contract_sha256_after"] = b1.digest(CONTRACT)
    if g["exit"] != 0:
        CONTRACT.write_bytes(original_bytes)
        report["errors"].append("closure gate failed; original contract bytes restored")
        report["contract_sha256_after"] = b1.digest(CONTRACT)
    RESULT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("applied:", [t for t, _ in eligible], "gate exit", g["exit"])
    print(g["stdout"][-400:])
    return 0 if g["exit"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
