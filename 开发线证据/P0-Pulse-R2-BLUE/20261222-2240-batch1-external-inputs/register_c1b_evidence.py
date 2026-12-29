"""Strict-scope C1b evidence registration (user decision: do not lower the gate).

Appends the official Samsung per-point curve evidence to C1b.evidence in the
closure contract, narrows C1b.remaining to the exact residual gap, and logs the
decision in batch1_updates. C1b status stays `partial`; status_counts and
expected_exit_now are recomputed (unchanged). Then replays the closure gate;
on gate failure the exact original contract bytes are restored.

Also refreshes the manifest's binding SHA and the verdict's change record so no
registered SHA goes stale. Idempotent: re-running does not duplicate evidence.
"""
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CONTRACT = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json"
GATE = ROOT / "contest/BoardCraft/tools/check_preflight_closure.py"
MANIFEST = HERE / "batch1_inputs_manifest.json"
VERDICT = HERE / "verdict.json"
CURVES = HERE / "c1b_official_curves.json"
RESULT = HERE / "register_result.json"
SNAPSHOT = HERE / "probes/closure_before_c1b_register.json"
CURVES_REL = "runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/c1b_official_curves.json"
REMAINING = ("已取得两族官方逐点 DCBias/TCC 数据并可插算 5.25 V / 3.37 V 偏压点；"
             "仍缺独立老化逐点系列与精确封装码 ...E 归属族数据的官方确认，族级典型数据口径亦需厂家澄清。")


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def save(p, obj):
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def criteria_map(d):
    return {c["id"]: c for g in d["groups"].values() for c in g["criteria"]}


def recompute(d, cm):
    counts = {s: sum(c["status"] == s for c in cm.values())
              for s in ("closed", "partial", "blocked")}
    d["status_counts"] = counts
    d["criteria_count"] = len(cm)
    d["gate_contract"]["expected_exit_now"] = 0 if (counts["partial"] == 0 and counts["blocked"] == 0) else 2


def main():
    utc = datetime.now(timezone.utc).isoformat(timespec="seconds")
    before = CONTRACT.read_bytes()
    sha_before = hashlib.sha256(before).hexdigest()
    d = load(CONTRACT)
    cm = criteria_map(d)
    c = cm["C1b"]
    result = {
        "schema": "batch1-c1b-registration-v1", "utc": utc,
        "decision": "用户选择 C1b 严格口径：不降低门槛、不置 closed；官方逐点曲线仅登记为 evidence",
        "contract_sha256_before": sha_before,
        "curves_sha256": digest(CURVES),
        "already_registered": False, "gate": None, "errors": [],
    }
    if any(e.get("path") == CURVES_REL for e in c.get("evidence", []) if isinstance(e, dict)):
        result["already_registered"] = True
        result["contract_sha256_after"] = sha_before
        save(RESULT, result)
        print("already registered; no change")
        return 0

    if not SNAPSHOT.is_file():
        SNAPSHOT.write_bytes(before)
    c["evidence"] = list(c.get("evidence", [])) + [{
        "path": CURVES_REL, "sha256": digest(CURVES),
        "source": "Samsung 官方 weblib 两个料号族逐点曲线抽取结果（批次 1 / 输入 ⑥）",
        "supports": "111/121 点 DCBias 逐点数据，可插算 5.25 V / 3.37 V 偏压点；另含 TCC 等逐点系列",
        "cannot_prove": "不证明老化、精确封装码归属、样机电气性能或有效容量实测值；不得填 effective_uf",
    }]
    c["remaining"] = REMAINING
    d.setdefault("batch1_updates", []).append({
        "utc": utc,
        "decision": "C1b 严格口径（用户当次选择）",
        "criteria_closed": [],
        "evidence_added_to": ["C1b"],
        "note": "只追加官方逐点曲线证据并收窄 remaining；status 仍为 partial，status_counts 与 expected_exit_now 不变，未改 preflight.json 与生产状态",
    })
    recompute(d, cm)
    save(CONTRACT, d)
    proc = subprocess.run([sys.executable, "-B", str(GATE), str(CONTRACT)],
                          capture_output=True, text=True, cwd=str(ROOT))
    result["gate"] = {"exit": proc.returncode, "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip()}
    if proc.returncode != 0:
        CONTRACT.write_bytes(before)
        result["errors"].append("closure gate failed; original contract bytes restored")
    sha_after = digest(CONTRACT)
    result["contract_sha256_after"] = sha_after

    # keep registered SHAs fresh
    m = load(MANIFEST)
    m["binding"]["closure_contract"]["sha256"] = sha_after
    save(MANIFEST, m)
    result["manifest_binding_updated"] = True
    v = load(VERDICT)
    v["unchanged"] = [x for x in v.get("unchanged", []) if x != "preflight_closure.json"]
    v["closure_change"] = {
        "utc": utc, "status_unchanged": "partial",
        "evidence_added": CURVES_REL,
        "remaining_narrowed": REMAINING,
        "contract_sha256_before": sha_before, "contract_sha256_after": sha_after,
    }
    v["target_criteria"]["C1b"]["evidence_registered"] = CURVES_REL
    save(VERDICT, v)
    result["verdict_updated"] = True
    save(RESULT, result)
    print("C1b evidence registered; status still", cm["C1b"]["status"],
          "| gate exit", proc.returncode, "| contract", sha_before[:12], "->", sha_after[:12])
    print(proc.stdout.strip()[-400:])
    return 0 if proc.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
