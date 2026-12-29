"""Batch-1 external-input backfill for the P1-1 closure contract.

Default is a read-only dry run: it reports which of U1 / U2 / C1b can be
closed based on *real* originals present in inbox/ and their attestations.
With --apply it writes back only the criteria that passed validation, then
replays check_preflight_closure.py; if the gate fails it restores the exact
original contract bytes and reports the failure.

Nothing here fabricates a supplier signature, a datasheet, a sample or a
measurement. --accept-c1b is an explicit user decision about the datasheet
acceptance scope, not evidence generation.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]  # .../runs/P0-Pulse-R2-BLUE/20261222-2240-batch1... -> workspace root
CONTRACT = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json"
GATE = ROOT / "contest/BoardCraft/tools/check_preflight_closure.py"
MANIFEST = HERE / "batch1_inputs_manifest.json"
CURVES = HERE / "c1b_official_curves.json"
RESULT = HERE / "batch1_result.json"
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rel(p):
    return Path(p).resolve().relative_to(ROOT).as_posix()


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def validate_inbox(tag):
    """Return (evidence_entry | None, reasons[])."""
    folder = HERE / "inbox" / tag
    reasons = []
    att = folder / "attestation.json"
    if not att.is_file():
        reasons.append(f"inbox/{tag}/attestation.json missing")
        return None, reasons
    try:
        a = load(att)
    except (ValueError, OSError) as e:
        reasons.append(f"attestation unreadable: {e}")
        return None, reasons
    signer, date, want = a.get("signer"), a.get("date"), a.get("original_sha256")
    if not signer:
        reasons.append("signer missing")
    if not date or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(date)):
        reasons.append("date missing or not YYYY-MM-DD")
    if not want or not HEX64.fullmatch(str(want)):
        reasons.append("original_sha256 missing or not 64 lowercase hex")
    orig = folder / str(a.get("original_file", ""))
    if not a.get("original_file") or not orig.is_file():
        reasons.append("original_file missing on disk")
        return None, reasons
    got = digest(orig)
    if got != want:
        reasons.append(f"original SHA mismatch: disk {got} vs attestation {want}")
    if reasons:
        return None, reasons
    return {
        "path": rel(orig),
        "sha256": got,
        "source": f"{tag} 责任方书面回复原件（inbox）",
        "supports": f"为 {tag} 判据提供责任方签署原件与登记摘要",
        "cannot_prove": "单份原件不等于样件实测、贴装首件或电气测量；不释放生产",
        "attestation": {"signer": signer, "date": str(date), "original_sha256": want},
    }, []


def criteria_map(d):
    return {c["id"]: c for g in d["groups"].values() for c in g["criteria"]}


def recompute(d, cm):
    counts = {s: sum(c["status"] == s for c in cm.values())
              for s in ("closed", "partial", "blocked")}
    d["status_counts"] = counts
    d["criteria_count"] = len(cm)
    d["gate_contract"]["expected_exit_now"] = 0 if (counts["partial"] == 0 and counts["blocked"] == 0) else 2


def run_gate():
    proc = subprocess.run([sys.executable, "-B", str(GATE), str(CONTRACT)],
                          capture_output=True, text=True, cwd=str(ROOT))
    return {"exit": proc.returncode, "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip()}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true", help="write back validated criteria")
    ap.add_argument("--accept-c1b", action="store_true",
                    help="explicit user decision: family-level official per-point curves satisfy C1b")
    a = ap.parse_args()

    manifest = load(MANIFEST)
    original_bytes = CONTRACT.read_bytes()
    d = load(CONTRACT)
    cm = criteria_map(d)
    report = {
        "schema": "batch1-apply-result-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "mode": "apply" if a.apply else "dry_run",
        "accept_c1b": bool(a.accept_c1b),
        "contract": rel(CONTRACT),
        "contract_sha256_before": hashlib.sha256(original_bytes).hexdigest(),
        "manifest_sha256": digest(MANIFEST),
        "curves_sha256": digest(CURVES),
        "criteria": {},
        "gate": None,
        "errors": [],
    }

    # Inbox slots are keyed by criterion id, matching manifest.inbox_path,
    # requests/*.md, README.md and HANDOFF (inbox/U1, inbox/U2).  The earlier
    # {"U1": "1", "U2": "2"} keys (input ids) could never see the documented slots.
    candidates = {"U1": "U1", "U2": "U2"}
    writebacks = []
    for cid, tag in candidates.items():
        entry, reasons = validate_inbox(tag)
        ok = entry is not None
        report["criteria"][cid] = {
            "status_now": cm[cid]["status"], "evidence_type": cm[cid]["evidence_type"],
            "attestation_required": True, "can_close": ok,
            "reason": "原件与 attestation 齐备且 SHA 一致" if ok else "; ".join(reasons),
            "inbox": f"inbox/{tag}",
        }
        if ok:
            writebacks.append((cid, entry, "无"))

    # C1b: datasheet type, no attestation needed, but scope decision is explicit.
    curves_ok = CURVES.is_file() and any(
        i["point_count"] > 0 for i in load(CURVES)["interpolations"])
    c1b_can = bool(a.accept_c1b and curves_ok)
    report["criteria"]["C1b"] = {
        "status_now": cm["C1b"]["status"], "evidence_type": cm["C1b"]["evidence_type"],
        "attestation_required": False, "can_close": c1b_can,
        "curves_present": curves_ok,
        "reason": ("用户明示接受族级官方逐点数据口径，且曲线证据存在" if c1b_can else
                   "需 --accept-c1b 明示口径决策；老化逐点系列与精确封装码归属仍为 open caveat"),
        "open_caveats": ["无独立 aging 逐点系列", "官方图表为族级口径、典型数据可变更", "精确封装码 E 的归属确认待厂家"],
    }
    if c1b_can:
        writebacks.append(("C1b", {
            "path": rel(CURVES), "sha256": digest(CURVES),
            "source": "Samsung 官方 weblib 两个料号族逐点 DCBias/TCC 曲线抽取结果",
            "supports": "111/121 点 DCBias 逐点数据，可插算 5.25 V / 3.37 V 偏压点",
            "cannot_prove": "不证明老化、样机实测、供应商签署或有效容量实测值；不得填 effective_uf",
        }, "无（按用户确认口径关闭；老化逐点系列与精确封装码归属登记为 open caveat）。"))

    if not a.apply:
        report["note"] = "dry run: contract untouched; --apply required to write back"
        RESULT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("dry run:", {k: v["can_close"] for k, v in report["criteria"].items()})
        for k, v in report["criteria"].items():
            print(" ", k, "can_close=", v["can_close"], "|", v["reason"])
        return 0

    if not writebacks:
        report["errors"].append("no criterion eligible for writeback; contract untouched")
        RESULT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("no eligible criterion; contract untouched")
        return 1

    for cid, entry, remaining in writebacks:
        c = cm[cid]
        c["evidence"] = list(c.get("evidence", [])) + [entry]
        c["status"] = "closed"
        c["remaining"] = remaining
    recompute(d, cm)
    d.setdefault("batch1_updates", []).append({
        "utc": report["utc"],
        "criteria_closed": [c for c, _, _ in writebacks],
        "accept_c1b": bool(a.accept_c1b),
        "c1b_caveats": report["criteria"]["C1b"]["open_caveats"],
        "note": "仅追加责任方原件/官方曲线证据并更新状态；未改 preflight.json、生产状态、工具源码或安全策略",
    })
    CONTRACT.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    g = run_gate()
    report["gate"] = g
    report["contract_sha256_after"] = digest(CONTRACT)
    if g["exit"] != 0:
        CONTRACT.write_bytes(original_bytes)
        report["errors"].append("closure gate failed; original contract bytes restored")
        report["contract_sha256_after"] = digest(CONTRACT)
    RESULT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("applied:", [c for c, _, _ in writebacks], "gate exit", g["exit"])
    print(g["stdout"][-600:])
    if g["exit"] != 0:
        print(g["stderr"][-600:])
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
