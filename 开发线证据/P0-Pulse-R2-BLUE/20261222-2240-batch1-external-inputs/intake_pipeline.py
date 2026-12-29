#!/usr/bin/env python3
"""责任方原件入槽 → 预检 → 两批 dry-run → 人工确认 → --apply 的只读编排与判据。

本脚本**只做只读判定与输出下一步命令**，绝不构造 attestation、不写契约、
不执行 --apply、不刷新 manifest binding。原件是 6 类责任方的外部动作，
dry-run 通过后必须经人工核对确认，再由提交人按打印的命令逐条执行。

结果文件：intake_pipeline.json（以及子脚本刷新的三个既有结果 JSON）。
用法：python -B intake_pipeline.py [--self-test]
解释器：D:/software/FreeCAD 1.1/bin/python.exe（纯标准库）
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
B23 = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2340-batch23-inputs"
PACK = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack"
CONTRACT = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json"
B23_MANIFEST = B23 / "batch23_inputs_manifest.json"
OUT = HERE / "intake_pipeline.json"
PY = sys.executable

SLOTS = {
    "U1": ("U1", "连接器供应商 / 厂家 AE", "requests/U1_supplier_confirmation.md"),
    "U2": ("U2", "PCB 板厂", "requests/U2_pcb_fab_confirmation.md"),
    "3": ("L2", "贴片厂 / 钢网厂", "../20261222-2340-batch23-inputs/requests/B2_3_stencil_assembly.md"),
    "4": ("U3 / U4b / S2", "样件装配 / 结构", "../20261222-2340-batch23-inputs/requests/B2_4_sample_mechanical.md"),
    "5": ("L3 / C1c / C1d", "样机实测", "../20261222-2340-batch23-inputs/requests/B3_5_prototype_measurement.md"),
}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def run(script, *args, cwd=None):
    p = subprocess.run([PY, "-B", str(script), *args], cwd=str(cwd or ROOT),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()


def parse_dry(text):
    for line in text.splitlines():
        if line.startswith("dry run:"):
            raw = line.split(":", 1)[1].strip().replace("'", '"').replace("False", "false").replace("True", "true")
            return json.loads(raw)
    return {}


def binding_ok(root=ROOT, contract_sha=None):
    m = json.loads((Path(root) / B23_MANIFEST.relative_to(ROOT)).read_text(encoding="utf-8"))
    want = m["binding"]["closure_contract"]["sha256"]
    got = contract_sha if contract_sha is not None else sha(Path(root) / CONTRACT.relative_to(ROOT))
    return {"expected_sha256": want, "actual_sha256": got, "ok": want == got}


def assess(root=ROOT):
    """root 用于自测反例；真实工作区调用时 root == ROOT。"""
    rp = lambda p: Path(root) / Path(p).relative_to(ROOT)
    csha = sha(rp(CONTRACT))
    p_code, p_out, _ = run(rp(HERE / "intake_precheck.py"), cwd=root)
    b1_code, b1_out, _ = run(rp(HERE / "apply_batch1.py"), cwd=root)
    b23_code, b23_out, _ = run(rp(B23 / "apply_batch23.py"), cwd=root)
    dry1, dry23 = parse_dry(b1_out), parse_dry(b23_out)
    slots = {}
    for tag, (criteria, owner, req) in SLOTS.items():
        folder = rp(HERE / "inbox" / tag)
        origs = sorted(p.name for p in folder.iterdir()
                       if p.is_file() and p.name != "attestation.json" and "template" not in p.name) if folder.is_dir() else []
        at = (folder / "attestation.json").is_file() if folder.is_dir() else False
        slots[tag] = {"criteria": criteria, "owner": owner, "request_doc": req,
                      "originals": origs, "attestation": at,
                      "state": "READY_FOR_DRY_RUN" if at and origs else "ATTESTATION_MISSING" if origs else "EMPTY_ORIGINAL",
                      "can_close": bool(dry1.get(tag) if tag in dry1 else dry23.get(tag))}
    bind = binding_ok(root, csha)
    return {
        "schema": "intake-pipeline-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "contract_sha256": csha,
        "exit_codes": {"intake_precheck": p_code, "apply_batch1_dry": b1_code, "apply_batch23_dry": b23_code},
        "slots": slots,
        "dry_run": {"batch1": dry1, "batch23": dry23},
        "batch23_manifest_binding": bind,
        "ready_for_human_confirmation": p_code == 0 and b1_code == 0 and b23_code == 0 and bind["ok"]
                                        and all(v["can_close"] for v in slots.values()),
        "human_confirmation_required": True,
        "readonly_on_real_workspace": True,
        "writes_only_result_jsons": ["intake_pipeline.json", "intake_precheck.json",
                                     "batch1_result.json", "batch23_result.json"],
    }


def self_test():
    cases, base = [], assess()

    def add(name, ok, detail=""):
        cases.append({"name": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    add("real_baseline_all_slots_empty",
        len(base["slots"]) == 5 and all(v["state"] == "EMPTY_ORIGINAL" for v in base["slots"].values()))
    add("real_baseline_all_dry_false",
        len(base["dry_run"]["batch1"]) == 3 and len(base["dry_run"]["batch23"]) == 3 and
        not any(base["dry_run"]["batch1"].values()) and not any(base["dry_run"]["batch23"].values()))
    add("real_baseline_not_ready_for_apply", base["ready_for_human_confirmation"] is False and
        base["batch23_manifest_binding"]["ok"] is True)
    # 反例：契约变更后 binding 变 stale，必须由提交人刷新，脚本只报不写
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        for rel in (B23_MANIFEST,):
            dst = t / rel.relative_to(ROOT)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(rel.read_bytes())
        m = json.loads((t / B23_MANIFEST.relative_to(ROOT)).read_text(encoding="utf-8"))
        m["binding"]["closure_contract"]["sha256"] = "0" * 64
        (t / B23_MANIFEST.relative_to(ROOT)).write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        stale = binding_ok(t, sha(CONTRACT))
        add("stale_binding_detected_readonly", stale["ok"] is False and
            (t / B23_MANIFEST.relative_to(ROOT)).read_text(encoding="utf-8") ==
            json.dumps(m, ensure_ascii=False, indent=2) + "\n")
    return {"verdict": "PASS" if all(c["status"] == "PASS" for c in cases) else "FAIL",
            "passed": sum(c["status"] == "PASS" for c in cases), "total": len(cases),
            "probes": cases}


def main():
    if "--self-test" in sys.argv:
        r = self_test()
        (HERE / "intake_pipeline_probes.json").write_text(
            json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"intake pipeline probes: {r['verdict']} {r['passed']}/{r['total']}")
        return 0 if r["verdict"] == "PASS" else 1
    r = assess()
    r["next_step"] = "WAITING_EXTERNAL_ORIGINALS" if not r["ready_for_human_confirmation"] else "READY_FOR_HUMAN_CONFIRMATION"
    r["commands_after_human_confirmation"] = [
        "# 0) 责任方原件 + 签署 attestation 入槽（外部动作，执行方不得代签）",
        f'"{PY}" -B runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/intake_precheck.py',
        f'"{PY}" -B runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/apply_batch1.py [--accept-c1b]',
        f'"{PY}" -B runs/P0-Pulse-R2-BLUE/20261222-2340-batch23-inputs/apply_batch23.py',
        "# 人工核对上述 dry-run 全部 can_close=true 后，才逐条执行：",
        f'"{PY}" -B runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/apply_batch1.py [--accept-c1b] --apply',
        "# batch1 改写契约后，刷新 batch23_inputs_manifest.json 的 binding.closure_contract.sha256 为新契约 SHA，再重跑其 dry-run 与 --apply：",
        f'"{PY}" -B runs/P0-Pulse-R2-BLUE/20261222-2340-batch23-inputs/apply_batch23.py',
        f'"{PY}" -B runs/P0-Pulse-R2-BLUE/20261222-2340-batch23-inputs/apply_batch23.py --apply',
        f'"{PY}" -B runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/replay_all.py',
    ]
    OUT.write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"intake pipeline: {r['next_step']} | binding_ok={r['batch23_manifest_binding']['ok']} | "
          f"dry1={r['dry_run']['batch1']} | dry23={r['dry_run']['batch23']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
