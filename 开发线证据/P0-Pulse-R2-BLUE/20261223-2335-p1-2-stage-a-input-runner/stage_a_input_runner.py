#!/usr/bin/env python3
"""P1-2 阶段 A 正式回填输入验收执行器主体（SOP 第③步，只读 dry-run）。

补齐 8 步正式顺序中唯一尚无专属离线机器主体的环节：
  冻结绑定校验 -> A1 与 inbox/U2 共用原件+attestation -> A3-1..3 有来源数值
  -> A3-4 容差责任人明示确认 -> grounding 口径确认 -> 机器判定 DRY_RUN_VALIDATED

铁律：
  - 绝不生成/推定 A1 能力值、A3 激励/端口/边界值、容差确认或 attestation；
  - 绝不写回 stage_a_geometry.json / verdict.json / a3_4_lock.json / 契约 / preflight / 生产状态；
  - 空白模板或未到位原件一律 REFUSED，退出 2；
  - A3-4 锁的 owner_confirmed 仍为 false，阶段 B 执行器须待提交人按正式流程回填锁后才可运行。
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import re
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
B1_REL = "runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs"
BINDINGS = {
    "pcb": ("runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09/pcb/PCB1.epcb2",
            "2e186399c2d2df3456c3bb820daac289cdf39eb3c32e5c9359c0058f2a280ab3"),
    "a2_geometry": ("runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/stage_a_geometry.json",
                    "833c285a144c14e354afa265f8cf4c897ce3f89e7cc687da8183fef94476b673"),
    "a2_geometry_py": ("runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/stage_a_geometry.py",
                       "a52982d50d6298da58682df5a79cc76c686dd5a98134ae68b42bf36847fadfb8"),
    "a3_4_lock": ("runs/P0-Pulse-R2-BLUE/20261223-1710-p1-2-stage-b-sif/a3_4_lock.json",
                  "766ad050d89bb5fa6cc8e12798de21b70bd36350612fb13d402ceb33daeefe3c"),
    "skeleton": ("runs/P0-Pulse-R2-BLUE/20261223-1518-p1-2-a3-b-skeleton/a3_b_skeleton.json",
                 "cbe069e78967dc43334edb3a8f47869d128bfd2e9e497097a013812f2af6ad84"),
    "closure": ("runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json",
                "b9e1402c6295b564fc2a389de1b5d6e4ffecad3484342f81b58846467bbc4905"),
    "preflight": ("contest/BoardCraft/examples/F_Pulse_R2/evidence/preflight.json",
                  "4ffde6de2acbf7aef26a5e9101b105df8335298c58a6210f29098777de10cc1a"),
}
PAYLOAD_SCHEMA = "p1-2-stage-a-inputs-v1"
A3_ITEMS = ("a3_1_excitation", "a3_2_ports", "a3_3_boundary")
ALLOWED_SOURCE_TYPES = {"board_fab_attested_original", "design_schematic_bom", "solver_owner_sourced"}
FORBIDDEN_PHRASES = ("guess", "back_calculation", "back calculation", "design back",
                     "typical curve", "典型曲线", "推定", "猜测",
                     "<required_", "<填：")
REAL_ONLY_FORBIDDEN = ("synthetic_not_physical",)
DISALLOWED_FILE_TOKENS = ("template", "作业单", "request", "readme", "stage_a_input_runner",
                          "result_package", "sourced_inputs", "quantity_extraction", "probes")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def sha(p):
    p = Path(p)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def safe(root, relpath):
    if not isinstance(relpath, str) or not relpath or Path(relpath).is_absolute():
        return None
    p = (Path(root) / relpath).resolve()
    return p if p.is_relative_to(Path(root).resolve()) else None


def rel(root, p):
    return Path(p).resolve().relative_to(Path(root).resolve()).as_posix()


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def non_placeholder(v):
    if not isinstance(v, str) or not v.strip():
        return False
    low = v.lower()
    if any(tok in low for tok in ("<填", "<required_", "待补", "tbd", "placeholder")):
        return False
    return True


def validate_runtime_bindings(root=ROOT):
    """冻结 7 份绑定 SHA + 生产 HOLD + 阶段 A 现状未被写回；漂移即拒。"""
    errors, checks = [], []
    for name, (rp, expected) in BINDINGS.items():
        p = safe(root, rp)
        got = sha(p) if p else None
        ok = got == expected
        checks.append({"id": name, "ok": ok, "actual": got, "expected": expected})
        if not ok:
            errors.append(f"binding_drift:{name}")
    preflight = load(Path(root) / BINDINGS["preflight"][0])
    if preflight.get("production_release") is not False or preflight.get("hardware_tested") is not False:
        errors.append("production_hold_broken")
    if any(c.get("effective_uf") is not None for c in preflight.get("capacitors") or []):
        errors.append("effective_uf_not_null")
    a2 = load(Path(root) / BINDINGS["a2_geometry"][0])
    if a2.get("stage_a_status") != "PARTIAL_A2_A3_REGISTERED_ONLY":
        errors.append("stage_a_status_unexpectedly_mutated")
    lock = load(Path(root) / BINDINGS["a3_4_lock"][0])
    if lock.get("locked") is not True:
        errors.append("a3_4_lock_not_locked")
    checks.append({"id": "production_hold", "ok": "production_hold_broken" not in errors})
    checks.append({"id": "effective_uf_all_null", "ok": "effective_uf_not_null" not in errors})
    checks.append({"id": "stage_a_status_untouched", "ok": "stage_a_status_unexpectedly_mutated" not in errors})
    return {"ok": not errors, "errors": errors, "checks": checks, "lock": lock}


def validate_a1_shared_u2(data, root, allow_synthetic=False):
    """A1 板厂能力原件必须与 inbox/U2 完全共用，不得另填复印件。"""
    errors = []
    a1 = data.get("a1_capability") or {}
    if a1.get("shared_with_u2") is not True:
        errors.append("a1_not_shared_with_u2")
    if not non_placeholder(a1.get("capability_version")):
        errors.append("a1_capability_version_missing")
    blob = json.dumps(a1, ensure_ascii=False).lower()
    for phrase in FORBIDDEN_PHRASES:
        if phrase in blob:
            errors.append(f"a1_forbidden_phrase:{phrase}")
    if not allow_synthetic:
        for phrase in REAL_ONLY_FORBIDDEN:
            if phrase in blob:
                errors.append(f"a1_forbidden_phrase:{phrase}")
    b1_path = Path(root) / B1_REL / "apply_batch1.py"
    if not b1_path.is_file():
        errors.append("apply_batch1_unavailable")
        return errors, None
    b1 = load_module("apply_batch1_isolated", b1_path)
    b1.HERE = Path(root) / B1_REL
    b1.ROOT = Path(root)
    evidence, why = b1.validate_inbox("U2")
    if evidence is None:
        errors.extend([f"u2_{w}" for w in why])
        return errors, None
    if a1.get("original_sha256") not in (None, evidence["sha256"]):
        errors.append("a1_sha_differs_from_u2_original")
    if a1.get("original_file") not in (None, Path(evidence["path"]).name):
        errors.append("a1_original_file_differs_from_u2")
    att = a1.get("attestation") or {}
    if att and att.get("original_sha256") not in (None, evidence["sha256"]):
        errors.append("a1_attestation_sha_differs_from_u2")
    return errors, evidence


def validate_a3_sourced(data, root, allow_synthetic=False):
    """A3-1..3 逐项来源值：禁 guess / 设计复算 / 典型曲线 / 模板冒充。"""
    errors, entries = [], {}
    for key in A3_ITEMS:
        e = data.get(key)
        if not isinstance(e, dict):
            errors.append(f"missing_{key}")
            continue
        if not non_placeholder(e.get("value")):
            errors.append(f"missing_value:{key}")
        if not non_placeholder(e.get("unit")):
            errors.append(f"missing_unit:{key}")
        if e.get("source_type") not in ALLOWED_SOURCE_TYPES:
            errors.append(f"bad_source_type:{key}")
        if not non_placeholder(e.get("citation")):
            errors.append(f"empty_citation:{key}")
        if not non_placeholder(e.get("owner")):
            errors.append(f"empty_owner:{key}")
        p = safe(root, e.get("source_file"))
        got = sha(p) if p else None
        if not p or not got or got != e.get("source_sha256"):
            errors.append(f"source_file_sha_mismatch:{key}")
        else:
            low = p.name.lower()
            if any(tok in low for tok in DISALLOWED_FILE_TOKENS):
                errors.append(f"disallowed_source_file:{key}")
            if not allow_synthetic and "synthetic" in low:
                errors.append(f"synthetic_source_forbidden:{key}")
        blob = json.dumps(e, ensure_ascii=False).lower()
        for phrase in FORBIDDEN_PHRASES:
            if phrase in blob:
                errors.append(f"forbidden_phrase:{key}:{phrase}")
        if not allow_synthetic:
            for phrase in REAL_ONLY_FORBIDDEN:
                if phrase in blob:
                    errors.append(f"forbidden_phrase:{key}:{phrase}")
        entries[key] = {
            "value": e.get("value"), "unit": e.get("unit"),
            "source_type": e.get("source_type"), "citation": e.get("citation"),
            "owner": e.get("owner"), "source_file": e.get("source_file"),
            "source_sha256": got,
        }
    return errors, entries


def validate_a3_4_and_policy(data, root, lock, allow_synthetic=False):
    """A3-4 容差责任人明示确认（锁定值不得在载荷里私改）+ GND 口径确认。"""
    errors = []
    a34 = data.get("a3_4_tolerance") or {}
    if a34.get("owner_confirmed") is not True:
        errors.append("a3_4_owner_not_confirmed")
    if not non_placeholder(a34.get("owner")):
        errors.append("a3_4_owner_missing")
    if a34.get("pct") != lock["convergence_tolerance"]["pct"]:
        errors.append("a3_4_pct_mismatch_with_lock")
    p = safe(root, a34.get("confirmation_file"))
    got = sha(p) if p else None
    if not p or not got or got != a34.get("confirmation_sha256"):
        errors.append("a3_4_confirmation_sha_mismatch")
    else:
        low = p.name.lower()
        if any(tok in low for tok in DISALLOWED_FILE_TOKENS):
            errors.append("a3_4_disallowed_confirmation_file")
        if not allow_synthetic and "synthetic" in low:
            errors.append("a3_4_synthetic_confirmation_forbidden")
    if data.get("grounding_policy_acknowledged") is not True:
        errors.append("grounding_policy_not_acknowledged")
    return errors, {"owner": a34.get("owner"), "confirmation_file": a34.get("confirmation_file"),
                    "confirmation_sha256": got, "pct": a34.get("pct")}


def validate_payload(data, root=ROOT, allow_synthetic=False):
    bind = validate_runtime_bindings(root)
    errors = []
    if not bind["ok"]:
        errors.extend(bind["errors"])
    if data.get("schema") != PAYLOAD_SCHEMA:
        errors.append("schema_mismatch")
    if data.get("synthetic_not_physical") is True and not allow_synthetic:
        errors.append("synthetic_payload_forbidden_in_real_run")
    e1, a1_ev = validate_a1_shared_u2(data, root, allow_synthetic)
    e3, a3_entries = validate_a3_sourced(data, root, allow_synthetic)
    e4, a34 = validate_a3_4_and_policy(data, root, bind["lock"], allow_synthetic)
    errors.extend(e1 + e3 + e4)
    verdict = ("REFUSED_BINDINGS" if not bind["ok"] else
               "DRY_RUN_VALIDATED" if not errors else "REFUSED_PAYLOAD")
    return {
        "schema": "p1-2-stage-a-input-verdict-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "verdict": verdict,
        "ok": verdict == "DRY_RUN_VALIDATED",
        "errors": errors,
        "read_only": True,
        "writes_back_stage_a_status": False,
        "writes_back_lock_or_contract": False,
        "a1_shared_u2": {"path": a1_ev["path"], "sha256": a1_ev["sha256"],
                         "signer": a1_ev["attestation"]["signer"],
                         "date": a1_ev["attestation"]["date"]} if a1_ev else None,
        "a3_sourced": a3_entries,
        "a3_4": a34,
        "lock_owner_confirmed_in_reality": bind["lock"]["convergence_tolerance"]["owner_confirmed"],
        "next_gate_note": ("A3-4 锁 owner_confirmed 仍为 false；提交人须按正式流程回填锁定文件后，"
                           "阶段 B 执行器才允许真实场求解；本执行器不自动写回任何状态。"),
        "bindings_ok": bind["ok"],
    }


def refusal_probe(root=ROOT):
    """空白模板真实入口拒解实证（只读，不写文件）。"""
    blank = load(HERE / "stage_a_inputs.template.json")
    report = validate_payload(blank, root)
    return {
        "launched": True, "read_only": True, "refused": not report["ok"],
        "verdict": report["verdict"], "error_count": len(report["errors"]),
        "errors": report["errors"],
        "scope": "真实工作区 + 全 null 模板；仅证明拒解，不产生 A1/A3 来源值或 attestation",
    }


def _copy_bindings(src_root, dst_root):
    for rp in [v[0] for v in BINDINGS.values()] + [
            B1_REL + "/apply_batch1.py",
            B1_REL + "/batch1_inputs_manifest.json",
            B1_REL + "/inbox/U2/attestation.template.json"]:
        s = Path(src_root) / rp
        if s.is_file():
            d = Path(dst_root) / rp
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(s, d)


def self_test():
    cases = []

    def add(name, cond, detail=""):
        cases.append({"id": name, "status": "PASS" if cond else "FAIL", "detail": str(detail)})

    bind = validate_runtime_bindings(ROOT)
    add("real_workspace_bindings_intact", bind["ok"], bind["errors"])
    refusal = refusal_probe(ROOT)
    add("real_workspace_blank_template_refused", refusal["refused"],
        f"verdict={refusal['verdict']} errors={refusal['error_count']}")

    with tempfile.TemporaryDirectory(prefix="a-input-runner-selftest-") as td:
        troot = Path(td)
        _copy_bindings(ROOT, troot)
        u2 = troot / B1_REL / "inbox" / "U2"
        orig = u2 / "SYNTHETIC_NOT_PHYSICAL_fab_capability.pdf"
        orig.write_bytes(b"SYNTHETIC_NOT_PHYSICAL A1/U2 shared capability original\n")
        (u2 / "attestation.json").write_text(json.dumps({
            "original_file": orig.name, "signer": "SYNTHETIC_PROBE_FAB",
            "date": "2026-12-23", "original_sha256": sha(orig),
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        src_dir = troot / "synthetic_sources"
        src_dir.mkdir(exist_ok=True)
        a3_files = {}
        for key in A3_ITEMS:
            p = src_dir / f"SYNTHETIC_NOT_PHYSICAL_{key}.json"
            p.write_text('{"SYNTHETIC_NOT_PHYSICAL": true}\n', encoding="utf-8")
            a3_files[key] = (p.name, sha(p))
        conf = src_dir / "SYNTHETIC_NOT_PHYSICAL_a3_4_owner_signoff.txt"
        conf.write_text("SYNTHETIC_NOT_PHYSICAL owner confirmed convergence tolerance\n", encoding="utf-8")

        payload = {
            "schema": PAYLOAD_SCHEMA, "synthetic_not_physical": True,
            "a1_capability": {
                "shared_with_u2": True, "capability_version": "SYNTHETIC_PROBE_V1",
                "original_file": orig.name, "original_sha256": sha(orig),
                "attestation": {"signer": "SYNTHETIC_PROBE_FAB", "date": "2026-12-23",
                                "original_sha256": sha(orig)},
            },
            **{key: {"value": f"SYNTHETIC_{key}", "unit": "unit_probe",
                     "source_type": "solver_owner_sourced", "citation": "SYNTHETIC_PROBE_ONLY",
                     "owner": "SYNTHETIC_PROBE", "source_file": f"synthetic_sources/{a3_files[key][0]}",
                     "source_sha256": a3_files[key][1]} for key in A3_ITEMS},
            "a3_4_tolerance": {
                "owner_confirmed": True, "owner": "SYNTHETIC_PROBE_OWNER",
                "pct": copy.deepcopy(load(troot / BINDINGS["a3_4_lock"][0])["convergence_tolerance"]["pct"]),
                "confirmation_file": f"synthetic_sources/{conf.name}",
                "confirmation_sha256": sha(conf),
            },
            "grounding_policy_acknowledged": True,
        }
        rep = validate_payload(payload, troot, allow_synthetic=True)
        add("synthetic_complete_payload_validated", rep["ok"], rep["errors"])

        def bad(mutate):
            d = copy.deepcopy(payload)
            mutate(d)
            return bool(validate_payload(d, troot, allow_synthetic=True)["errors"])

        add("refuse_synthetic_payload_in_real_run",
            not validate_payload(payload, ROOT, allow_synthetic=False)["ok"])
        add("refuse_blank_template", not validate_payload(load(HERE / "stage_a_inputs.template.json"), ROOT)["ok"])
        add("refuse_wrong_schema", bad(lambda d: d.update(schema="wrong")))
        add("refuse_a1_not_shared_with_u2", bad(lambda d: d["a1_capability"].update(shared_with_u2=False)))
        add("refuse_a1_capability_version_missing", bad(lambda d: d["a1_capability"].update(capability_version=None)))
        add("refuse_a1_sha_differs_from_u2", bad(lambda d: d["a1_capability"].update(original_sha256="0" * 64)))
        att_path = u2 / "attestation.json"
        att_good = att_path.read_text(encoding="utf-8")

        def with_u2_attestation(text):
            att_path.write_text(text, encoding="utf-8")
            res = not validate_payload(payload, troot, allow_synthetic=True)["ok"]
            att_path.write_text(att_good, encoding="utf-8")
            return res

        def with_file_override(path, new_bytes):
            old = path.read_bytes()
            path.write_bytes(new_bytes)
            res = validate_payload(payload, troot, allow_synthetic=True)
            path.write_bytes(old)
            return res

        def with_attestation_absent():
            att_path.rename(u2 / "attestation.json.hidden")
            res = not validate_payload(payload, troot, allow_synthetic=True)["ok"]
            (u2 / "attestation.json.hidden").rename(att_path)
            return res

        add("refuse_u2_attestation_missing", with_attestation_absent())
        add("refuse_u2_original_sha_mismatch", with_u2_attestation(json.dumps({
            "original_file": orig.name, "signer": "SYNTHETIC_PROBE_FAB",
            "date": "2026-12-23", "original_sha256": "0" * 64}, ensure_ascii=False)))
        add("refuse_a3_null_value", bad(lambda d: d[A3_ITEMS[0]].update(value=None)))
        add("refuse_a3_placeholder_value", bad(lambda d: d[A3_ITEMS[0]].update(value="<REQUIRED_A3_1>")))
        add("refuse_a3_guess_source_type", bad(lambda d: d[A3_ITEMS[0]].update(source_type="guess")))
        add("refuse_a3_design_back_calculation_phrase",
            bad(lambda d: d[A3_ITEMS[1]].update(citation="design back_calculation")))
        add("refuse_a3_empty_citation", bad(lambda d: d[A3_ITEMS[2]].update(citation="")))
        add("refuse_a3_empty_owner", bad(lambda d: d[A3_ITEMS[2]].update(owner="")))
        add("refuse_a3_missing_item", bad(lambda d: d.pop(A3_ITEMS[1])))
        add("refuse_a3_source_sha_mismatch", bad(lambda d: d[A3_ITEMS[0]].update(source_sha256="0" * 64)))
        add("refuse_a3_template_as_source", bad(lambda d: d[A3_ITEMS[0]].update(
            source_file="attestation.template.json", source_sha256=sha(u2 / "attestation.template.json"))))
        add("refuse_a3_4_owner_not_confirmed", bad(lambda d: d["a3_4_tolerance"].update(owner_confirmed=False)))
        add("refuse_a3_4_pct_changed", bad(lambda d: d["a3_4_tolerance"]["pct"].update(
            return_impedance_ohm_pct=25.0)))
        add("refuse_a3_4_confirmation_sha_mismatch",
            bad(lambda d: d["a3_4_tolerance"].update(confirmation_sha256="0" * 64)))
        add("refuse_grounding_not_acknowledged", bad(lambda d: d.update(grounding_policy_acknowledged=False)))
        add("refuse_binding_drift",
            with_file_override(troot / BINDINGS["a2_geometry"][0], b"{}")["verdict"] == "REFUSED_BINDINGS")
        add("refuse_production_status_flip",
            "production_hold_broken" in with_file_override(
                troot / BINDINGS["preflight"][0],
                json.dumps({**load(troot / BINDINGS["preflight"][0]),
                            "production_release": True}, ensure_ascii=False).encode("utf-8"))["errors"])
        add("synthetic_fixture_never_written_to_real_workspace",
            not (ROOT / B1_REL / "inbox" / "U2" / "attestation.json").exists())

    report = {
        "schema": "p1-2-stage-a-input-runner-probes-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "runner_sha256": sha(Path(__file__)),
        "cases": cases,
        "passed": sum(c["status"] == "PASS" for c in cases),
        "total": len(cases),
        "verdict": "PASS" if all(c["status"] == "PASS" for c in cases) else "FAIL",
        "synthetic_disclaimer": "合成夹具仅存在于临时目录并标注 SYNTHETIC_NOT_PHYSICAL，不落盘为真实证据，不代签任何 attestation。",
    }
    (HERE / "runner_probes.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (HERE / "refusal_probe.json").write_text(json.dumps(refusal, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"runner self-test {report['verdict']}: {report['passed']}/{report['total']}")
    for c in cases:
        if c["status"] != "PASS":
            print("  FAIL", c["id"], c["detail"])
    return 0 if report["verdict"] == "PASS" else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true", help="隔离合成夹具正反探针 + 真实空白模板拒解")
    ap.add_argument("--run", metavar="PAYLOAD", help="正式只读验收入口（相对工作区根或绝对路径）")
    ap.add_argument("--report", metavar="PATH", help="可选显式写出机器报告路径（默认只打印、不写盘）")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if args.run:
        p = Path(args.run)
        if not p.is_absolute():
            p = ROOT / p
        if not p.is_file():
            print("REFUSED payload_missing:", str(p))
            return 2
        rep = validate_payload(load(p), ROOT)
        text = json.dumps(rep, ensure_ascii=False, indent=2)
        if args.report:
            out = Path(args.report)
            if not out.is_absolute():
                out = ROOT / out
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text + "\n", encoding="utf-8")
        print(text)
        return 0 if rep["ok"] else 2
    bind = validate_runtime_bindings(ROOT)
    print(json.dumps({"schema": "p1-2-stage-a-input-runner-state-v1",
                      "state": "MAINLINE_READY_NOT_EXECUTED",
                      "bindings_ok": bind["ok"], "read_only": True}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
