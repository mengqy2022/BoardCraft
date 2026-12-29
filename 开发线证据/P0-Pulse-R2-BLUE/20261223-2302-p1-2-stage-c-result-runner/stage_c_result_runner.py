#!/usr/bin/env python3
"""P1-2 阶段 C 成果包执行器主体（开发线离线主体，不生成责任方原件/实测/DFM 结论）。

把已冻结的阶段 C 验收契约串成一条可复放主线：
  运行时绑定校验 -> 成果包来源与 attestation 门禁 -> 原件/原始数据 SHA 实测核对
  -> 直接调用 stage_c_plan.validate_stage_c_result -> 仅在显式确认时落盘到约定结果目录

铁律：
  - 执行器绝不生成、估算、插算或代签任何 measured_value / DFM 结论 / attestation；
  - 空白模板、请求作业单模板、占位符与合成夹具均不得作为真实成果包落盘；
  - 不写回 stage_c_plan.json、不改 16 项契约 / preflight.json / 生产状态，不宣称 ABC_ADMITTED；
  - 自测仅在隔离临时目录构造 SYNTHETIC_NOT_PHYSICAL 夹具，不污染真实 stage_c_results 目录。
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNS = ROOT / "runs/P0-Pulse-R2-BLUE"
C_PLAN_DIR = RUNS / "20261223-1636-p1-2-stage-c-plan"
C_PLAN_PY = C_PLAN_DIR / "stage_c_plan.py"
C_PLAN_JSON = C_PLAN_DIR / "stage_c_plan.json"
RESULT_DIR_REL = C_PLAN_DIR.relative_to(ROOT) / "stage_c_results"
TEMPLATE_PATH = HERE / "result_package.template.json"

EXPECTED_PLAN_SHA = "071d2f16eb28dbb67a30ff4635323b019c6158dcc4e91dc1f6087379c8c04aaf"
EXPECTED_C_PLAN_PY_SHA = "6fd08d695035addf4e241f4ec55cedb05a6a37e5f8aa74578a2354019b870ba8"
EXPECTED_BINDINGS = {
    "pcb": "2e186399c2d2df3456c3bb820daac289cdf39eb3c32e5c9359c0058f2a280ab3",
    "stage_final": "c5b3d9414fdf176f19b8cf61d35b2d914ed0ff971d3812fbcbfa0d0799a702c2",
    "a2_geometry": "833c285a144c14e354afa265f8cf4c897ce3f89e7cc687da8183fef94476b673",
    "a2_verdict": "5211167ccb51167dda21d37e8cd1f0736370f2fc848327df5b601f227c3c68ac",
    "skeleton": "cbe069e78967dc43334edb3a8f47869d128bfd2e9e497097a013812f2af6ad84",
    "mesh_manifest": "af926e98cc19840049b03a7c9f8ba844cef7a2a0b391295e7163ed994c6feada",
    "plan_md": "455626b789a9dc5df76691d7197e9a94ebc4307e19cd3a9f2bbcb9b45c0bd2db",
    "preflight": "4ffde6de2acbf7aef26a5e9101b105df8335298c58a6210f29098777de10cc1a",
    "closure": "b9e1402c6295b564fc2a389de1b5d6e4ffecad3484342f81b58846467bbc4905",
    "batch1_manifest": "a0cedd90c3d063bb0d7c4706dbd8ec8d34efdd956c2a3e2b58b6081a6e2b230b",
    "batch23_manifest": "f17336844424aae68ea3a4cae1ab33f5915966b05a1255336db327b03b6ad859",
}
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
HEX64 = re.compile(r"[0-9a-f]{64}")
SYNTHETIC_MARKERS = ("synthetic_not_physical", "_synthetic_fixture", "SYNTHETIC_NOT_PHYSICAL")
PROTECTED_PREFIXES = (
    "runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/requests/",
    "runs/P0-Pulse-R2-BLUE/20261223-2302-p1-2-stage-c-result-runner/",
    "runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/stage_c_results/",
)


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


C_PLAN = load_module("stage_c_plan_runner", C_PLAN_PY)
PLAN = json.loads(C_PLAN_JSON.read_text(encoding="utf-8"))
RESULT_SCHEMA = C_PLAN.RESULT_SCHEMA
REQUIRED_FIELDS = list(PLAN["result_validation_contract"]["required_fields"])
ATTESTATION_FIELDS = list(PLAN["result_validation_contract"]["attestation_fields"])
FORBIDDEN_SOURCES = set(PLAN["result_validation_contract"]["forbidden_measurement_sources"])


def sha(p):
    p = Path(p)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def safe_rel(value):
    if not isinstance(value, str) or not value or Path(value).is_absolute():
        return False
    parts = Path(value).parts
    return ".." not in parts and "." not in parts


class RunnerError(Exception):
    pass


def validate_runtime_bindings(root=ROOT):
    """校验全部冻结绑定与生产 HOLD；任一漂移即拒，不读不受信任的输入文件。"""
    errors = []

    def chk(cond, msg):
        if not cond:
            errors.append(msg)

    plan_sha = sha(C_PLAN_JSON)
    py_sha = sha(C_PLAN_PY)
    chk(plan_sha == EXPECTED_PLAN_SHA, "stage_c_plan.json sha256 drifted")
    chk(py_sha == EXPECTED_C_PLAN_PY_SHA, "stage_c_plan.py sha256 drifted")
    bindings_actual = {}
    for key, expected in EXPECTED_BINDINGS.items():
        src = C_PLAN.INPUTS.get(key)
        p = root / src.relative_to(ROOT) if src is not None else None
        actual = sha(p) if p is not None else None
        bindings_actual[key] = actual
        chk(actual == expected, f"binding {key} sha256 mismatch")
    chk(PLAN.get("input_bindings", {}).get("files_sha256") == EXPECTED_BINDINGS,
        "plan input_bindings.files_sha256 drifted from frozen table")
    chk(PLAN.get("status") == "PLANNING_ONLY_NOT_EXECUTED", "stage C plan status changed")
    b = PLAN.get("boundaries", {})
    for key in ("measured_values_filled", "dfm_report_present", "prototype_measurement_present",
                "emc_thermal_executed", "request_templates_are_originals",
                "request_templates_are_attestations", "contract_or_preflight_modified"):
        chk(b.get(key) in (0, False), f"plan boundary {key} changed")
    chk(PLAN.get("result_validation_contract", {}).get("schema") == RESULT_SCHEMA,
        "result_validation_contract.schema mismatch")
    pf = load(root / C_PLAN.INPUTS["preflight"].relative_to(ROOT))
    chk(pf.get("production_release") is False and pf.get("hardware_tested") is False,
        "production HOLD broken")
    chk(all(c.get("effective_uf") is None for c in pf.get("capacitors", [])),
        "preflight effective_uf filled without measurement")
    input_contract_validator = False
    try:
        C_PLAN.validate_inputs({k: root / v.relative_to(ROOT) for k, v in C_PLAN.INPUTS.items()})
        input_contract_validator = True
    except Exception as e:
        errors.append(f"validate_inputs rejected: {e}")
    result_dir = root / RESULT_DIR_REL
    return {
        "ok": not errors,
        "errors": errors,
        "plan_sha256": plan_sha,
        "stage_c_plan_py_sha256": py_sha,
        "bindings_sha256": bindings_actual,
        "input_contract_validator": input_contract_validator,
        "plan_status": PLAN.get("status"),
        "result_dir_exists": result_dir.is_dir(),
        "result_files_present": len(list(result_dir.glob("*.json"))) if result_dir.is_dir() else 0,
    }


def check_payload(envelope: dict, root: Path, plan: dict, allow_synthetic: bool = False) -> dict:
    """严格校验责任方成果包；绝不生成任何值，直接委派既有验收器。"""
    runner_errors = []

    def chk(cond, msg):
        if not cond:
            runner_errors.append(msg)

    chk(isinstance(envelope, dict), "payload must be an object")
    if not isinstance(envelope, dict):
        return {"ok": False, "validator_errors": [], "runner_errors": runner_errors,
                "errors": runner_errors, "validator": "stage_c_plan.validate_stage_c_result"}
    if not allow_synthetic:
        for marker in SYNTHETIC_MARKERS:
            chk(marker not in json.dumps(envelope, ensure_ascii=False),
                f"synthetic fixture marker '{marker}' rejected at real entry")
    chk("_template_notice" not in envelope, "template notice still present; not a signed original")
    for key in REQUIRED_FIELDS:
        chk(key in envelope, f"missing required field {key}")
    chk(envelope.get("no_simulation_as_measurement") is True,
        "no_simulation_as_measurement must be true")
    chk(envelope.get("schema") == RESULT_SCHEMA, "schema mismatch")
    chk(envelope.get("pcb_sha256") == EXPECTED_BINDINGS["pcb"], "pcb_sha256 mismatch")
    chk(envelope.get("plan_sha256") == EXPECTED_PLAN_SHA, "plan_sha256 mismatch")
    chk(envelope.get("item_id") in {c["id"] for c in plan["c_items"]}, "unknown item_id")
    src = envelope.get("source_of_truth")
    chk(isinstance(src, str) and src.strip() and C_PLAN.PLACEHOLDER.search(src) is None,
        "source_of_truth missing or placeholder")
    chk(src not in FORBIDDEN_SOURCES, "forbidden measurement source_of_truth")

    att = envelope.get("attestation")
    chk(isinstance(att, dict), "attestation missing")
    if isinstance(att, dict):
        for f in ATTESTATION_FIELDS:
            v = att.get(f)
            chk(isinstance(v, str) and v.strip() and C_PLAN.PLACEHOLDER.search(v) is None,
                f"attestation.{f} missing or placeholder")
        chk(att.get("original_sha256") == envelope.get("original_sha256"),
            "attestation.original_sha256 != envelope.original_sha256")
        chk(att.get("original_file") == envelope.get("original_file"),
            "attestation.original_file != envelope.original_file")
        chk(bool(DATE_RE.fullmatch(str(att.get("date", "")))), "attestation.date must be YYYY-MM-DD")
        chk(bool(HEX64.fullmatch(str(att.get("original_sha256", "")))),
            "attestation.original_sha256 must be 64 lowercase hex")

    rel = envelope.get("original_file")
    chk(safe_rel(rel), "original_file must be a safe relative path")
    if safe_rel(rel):
        chk(not any(rel.startswith(pre) for pre in PROTECTED_PREFIXES),
            "original_file cannot be a request template, runner template or emitted result")
        orig = root / rel
        chk(orig.is_file(), "original_file does not exist")
        if orig.is_file():
            chk(sha(orig) == envelope.get("original_sha256"), "original_sha256 mismatch")
            chk(sha(orig) == att.get("original_sha256"), "attestation.original_sha256 mismatch")
    chk(bool(HEX64.fullmatch(str(envelope.get("original_sha256", "")))),
        "original_sha256 must be 64 lowercase hex")

    raw = envelope.get("raw_data_files")
    chk(isinstance(raw, list) and len(raw) > 0, "raw_data_files missing or empty")
    if isinstance(raw, list):
        for idx, item in enumerate(raw):
            chk(isinstance(item, dict), f"raw_data_files[{idx}] must be an object")
            if not isinstance(item, dict):
                continue
            p = item.get("path")
            chk(safe_rel(p), f"raw_data_files[{idx}].path must be a safe relative path")
            chk(bool(HEX64.fullmatch(str(item.get("sha256", "")))),
                f"raw_data_files[{idx}].sha256 must be 64 lowercase hex")
            if safe_rel(p):
                chk(not any(p.startswith(pre) for pre in PROTECTED_PREFIXES),
                    f"raw_data_files[{idx}] cannot be a template/request/emitted result")
                fp = root / p
                chk(fp.is_file() and sha(fp) == item.get("sha256"),
                    f"raw_data_files[{idx}] missing or sha256 mismatch")

    inst = envelope.get("instrument_settings")
    chk(isinstance(inst, dict) and isinstance(inst.get("model"), str)
        and inst["model"].strip() and C_PLAN.PLACEHOLDER.search(inst["model"]) is None,
        "instrument_settings.model missing or placeholder")
    if isinstance(inst, dict) and inst.get("settings") is not None:
        chk(C_PLAN.PLACEHOLDER.search(json.dumps(inst["settings"], ensure_ascii=False)) is None,
            "instrument_settings.settings contains placeholder")
    for forbidden_field in ("conclusion", "measured_values"):
        v = envelope.get(forbidden_field)
        if v is not None:
            chk(C_PLAN.PLACEHOLDER.search(json.dumps(v, ensure_ascii=False)) is None,
                f"{forbidden_field} contains placeholder")
            chk("SYNTHETIC_NOT_PHYSICAL" not in json.dumps(v, ensure_ascii=False),
                f"{forbidden_field} contains synthetic marker")

    if envelope.get("item_id") == "C3_emc_thermal":
        pre = envelope.get("prerequisites_frozen")
        required_pre = plan["c_items"][2]["prerequisites"]
        chk(isinstance(pre, dict) and len(pre) == len(required_pre)
            and all(pre.get(k) is True for k in required_pre),
            "C3 prerequisites_frozen must freeze all 5 prerequisites")

    rep = C_PLAN.validate_stage_c_result(envelope, plan, root)
    validator_errors = list(rep.get("errors", []))
    errors = runner_errors + validator_errors
    return {
        "ok": not errors,
        "validator_errors": validator_errors,
        "runner_errors": runner_errors,
        "errors": errors,
        "validator": "stage_c_plan.validate_stage_c_result",
    }


def run(input_path, emit_to=None, root=ROOT, bindings=None, allow_synthetic=False):
    """正式入口 allow_synthetic 恒为 False；仅隔离自测可显式打开合成夹具分支。"""
    b = bindings if bindings is not None else validate_runtime_bindings(root)
    if not b["ok"]:
        return {"verdict": "REFUSED_BINDINGS", "ok": False, "errors": b["errors"],
                "bindings_ok": False, "written": None}
    envelope = load(input_path)
    rep = check_payload(envelope, root, PLAN, allow_synthetic=allow_synthetic)
    if not rep["ok"]:
        return {"verdict": "REFUSED_PAYLOAD", "ok": False, "errors": rep["errors"],
                "validator_errors": rep["validator_errors"], "runner_errors": rep["runner_errors"],
                "bindings_ok": True, "written": None}
    if emit_to is None:
        return {"verdict": "DRY_RUN_VALIDATED", "ok": True, "errors": [],
                "bindings_ok": True, "written": None, "item_id": envelope["item_id"]}
    target_dir = Path(emit_to).resolve()
    expected_dir = (root / RESULT_DIR_REL).resolve()
    if target_dir != expected_dir:
        return {"verdict": "REFUSED_EMIT_TARGET", "ok": False,
                "errors": [f"emit target must be {expected_dir.as_posix()}"],
                "bindings_ok": True, "written": None}
    target_dir.mkdir(parents=True, exist_ok=True)
    out = target_dir / f"{envelope['item_id']}_{Path(input_path).stem}.json"
    out.write_text(json.dumps(envelope, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    recheck = check_payload(load(out), root, PLAN, allow_synthetic=allow_synthetic)
    if not recheck["ok"]:
        out.unlink(missing_ok=True)
        return {"verdict": "EMIT_RECHECK_FAILED", "ok": False, "errors": recheck["errors"],
                "bindings_ok": True, "written": None}
    return {"verdict": "EMITTED_VALIDATED", "ok": True, "errors": [],
            "bindings_ok": True, "written": out.relative_to(root).as_posix(),
            "written_sha256": sha(out), "item_id": envelope["item_id"]}


def _synthetic_fixture(tmp: Path, item_id="C1_fab_assembly_dfm"):
    """隔离临时目录内的合成夹具，仅验证编排与校验链，绝不落盘为真实证据。"""
    tmp_root = tmp / "workspace"
    orig_rel = "synthetic_fixtures/SYNTHETIC_NOT_PHYSICAL_original.pdf"
    raw_rel = "synthetic_fixtures/SYNTHETIC_NOT_PHYSICAL_raw.csv"
    orig = tmp_root / orig_rel
    raw = tmp_root / raw_rel
    orig.parent.mkdir(parents=True, exist_ok=True)
    orig.write_bytes(b"SYNTHETIC_NOT_PHYSICAL original stub; not a fab document\n")
    raw.write_text("SYNTHETIC_NOT_PHYSICAL,row,value\n1,0,0\n", encoding="utf-8")
    env = {
        "_synthetic_fixture": "SYNTHETIC_NOT_PHYSICAL",
        "schema": RESULT_SCHEMA,
        "pcb_sha256": EXPECTED_BINDINGS["pcb"],
        "plan_sha256": EXPECTED_PLAN_SHA,
        "item_id": item_id,
        "owner": "SYNTHETIC_NOT_PHYSICAL fixture owner",
        "original_file": orig_rel,
        "original_sha256": sha(orig),
        "attestation": {
            "original_file": orig_rel,
            "signer": "SYNTHETIC_NOT_PHYSICAL fixture signer",
            "date": "2026-12-23",
            "original_sha256": sha(orig),
        },
        "no_simulation_as_measurement": True,
        "source_of_truth": "synthesized_fixture_for_runner_probe_only",
        "instrument_settings": {"model": "SYNTHETIC_NOT_PHYSICAL probe model", "settings": None},
        "raw_data_files": [{"path": raw_rel, "sha256": sha(raw)}],
        "prerequisites_frozen": {k: False for k in PLAN["c_items"][2]["prerequisites"]},
        "conclusion": None,
        "measured_values": None,
    }
    return tmp_root, env


def self_test():
    cases = []

    def add(name, expect_ok, fn):
        try:
            ok, detail = fn()
            passed = (ok == expect_ok)
        except Exception as e:
            ok, passed, detail = False, (expect_ok is False), f"exception: {e}"
        cases.append({"name": name, "expect_ok": expect_ok, "ok": bool(ok),
                      "passed": passed, "detail": str(detail)[:400]})

    b = validate_runtime_bindings(ROOT)
    add("runtime_bindings_intact", True, lambda: (b["ok"], b["errors"]))
    add("blank_template_refused", False,
        lambda: (lambda r: (r["ok"], r["errors"]))(
            check_payload(load(TEMPLATE_PATH), ROOT, PLAN, allow_synthetic=True)))
    add("stage_c_results_absent_on_real_root", True,
        lambda: (not (ROOT / RESULT_DIR_REL).exists(), "real result dir must stay absent"))

    with tempfile.TemporaryDirectory(prefix="stage_c_runner_probe_") as td:
        tmp = Path(td)
        tmp_root, env = _synthetic_fixture(tmp)
        add("synthetic_payload_accepted_in_isolated_root", True,
            lambda: (lambda r: (r["ok"], r["errors"]))(
                check_payload(env, tmp_root, PLAN, allow_synthetic=True)))
        add("synthetic_marker_rejected_at_real_entry", False,
            lambda: (lambda r: (r["ok"], r["errors"]))(
                check_payload(env, tmp_root, PLAN, allow_synthetic=False)))
        inp = tmp / "payload.json"
        inp.write_text(json.dumps(env, ensure_ascii=False), encoding="utf-8")
        add("real_entry_refuses_synthetic_run", False,
            lambda: (lambda r: (r["ok"], r["verdict"]))(
                run(inp, emit_to=None, root=tmp_root, bindings={"ok": True, "errors": []})))
        add("dry_run_writes_nothing", True,
            lambda: (lambda r: (r["verdict"] == "DRY_RUN_VALIDATED" and r["written"] is None,
                                r["verdict"]))(
                run(inp, emit_to=None, root=tmp_root, bindings={"ok": True, "errors": []},
                    allow_synthetic=True)))
        add("emit_wrong_dir_refused", False,
            lambda: (lambda r: (r["ok"], r["verdict"]))(
                run(inp, emit_to=tmp / "wrong_dir", root=tmp_root, bindings={"ok": True, "errors": []},
                    allow_synthetic=True)))
        expected_dir = tmp_root / RESULT_DIR_REL
        add("emit_to_contract_dir_validated", True,
            lambda: (lambda r: (r["verdict"] == "EMITTED_VALIDATED" and (tmp_root / r["written"]).is_file(),
                                r["verdict"]))(
                run(inp, emit_to=expected_dir, root=tmp_root, bindings={"ok": True, "errors": []},
                    allow_synthetic=True)))

        def mutate(name, fn):
            d = copy.deepcopy(env)
            fn(d)
            add(name, False, lambda: (lambda r: (r["ok"], r["errors"]))(
                check_payload(d, tmp_root, PLAN, allow_synthetic=True)))

        mutate("schema_mismatch", lambda d: d.update(schema="wrong-v1"))
        mutate("pcb_sha_mismatch", lambda d: d.update(pcb_sha256="0" * 64))
        mutate("plan_sha_tampered", lambda d: d.update(plan_sha256="1" * 64))
        mutate("unknown_item_id", lambda d: d.update(item_id="C9_unknown"))
        mutate("owner_placeholder", lambda d: d.update(owner="<填：责任方>"))
        mutate("owner_empty", lambda d: d.update(owner=""))
        mutate("no_simulation_flag_false", lambda d: d.update(no_simulation_as_measurement=False))
        mutate("attestation_missing", lambda d: d.pop("attestation"))
        mutate("attestation_signer_placeholder", lambda d: d["attestation"].update(signer="<填：签署方>"))
        mutate("attestation_date_bad_format", lambda d: d["attestation"].update(date="2026/12/23"))
        mutate("attestation_sha_not_hex64", lambda d: d["attestation"].update(original_sha256="ABCD"))
        mutate("attestation_sha_mismatch_original", lambda d: d["attestation"].update(original_sha256="2" * 64))
        mutate("attestation_file_mismatch", lambda d: d["attestation"].update(original_file="other.pdf"))
        mutate("original_file_absolute", lambda d: d.update(original_file="C:/tmp/orig.pdf"))
        mutate("original_file_parent_escape", lambda d: d.update(original_file="../orig.pdf"))
        mutate("original_file_missing", lambda d: d.update(original_file="synthetic_fixtures/missing.pdf"))
        mutate("original_sha_mismatch", lambda d: d.update(original_sha256="3" * 64))
        mutate("original_points_to_requests_template", lambda d: d.update(
            original_file="runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/requests/C1_fab_assembly_dfm.md"))
        mutate("original_points_to_runner_template", lambda d: d.update(
            original_file="runs/P0-Pulse-R2-BLUE/20261223-2302-p1-2-stage-c-result-runner/result_package.template.json"))
        mutate("raw_data_empty", lambda d: d.update(raw_data_files=[]))
        mutate("raw_sha_missing", lambda d: d["raw_data_files"][0].pop("sha256"))
        mutate("raw_sha_mismatch", lambda d: d["raw_data_files"][0].update(sha256="4" * 64))
        mutate("raw_path_escape", lambda d: d["raw_data_files"][0].update(path="..\\raw.csv"))
        mutate("raw_points_to_requests_template", lambda d: d["raw_data_files"][0].update(
            path="runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/requests/C2_prototype_measurement.md"))
        mutate("raw_points_to_emitted_result", lambda d: d["raw_data_files"][0].update(
            path="runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/stage_c_results/fake.json"))
        mutate("source_field_solve", lambda d: d.update(source_of_truth="field_solve"))
        mutate("source_design_recheck", lambda d: d.update(source_of_truth="design_recheck"))
        mutate("source_estimate", lambda d: d.update(source_of_truth="estimate"))
        mutate("source_placeholder", lambda d: d.update(source_of_truth="<填：来源>"))
        mutate("instrument_model_empty", lambda d: d["instrument_settings"].update(model=""))
        mutate("instrument_model_placeholder", lambda d: d["instrument_settings"].update(model="<填：型号>"))
        mutate("instrument_settings_placeholder", lambda d: d["instrument_settings"].update(settings={"x": "<填：参数>"}))
        mutate("c3_prerequisites_not_frozen", lambda d: d.update(item_id="C3_emc_thermal"))
        mutate("c3_prerequisites_wrong_keys", lambda d: d.update(
            item_id="C3_emc_thermal", prerequisites_frozen={"a": True}))
        mutate("template_notice_present", lambda d: d.update(_template_notice="TEMPLATE_NOT_ORIGINAL_NOT_ATTESTATION"))
        mutate("conclusion_placeholder", lambda d: d.update(conclusion="<填：结论>"))
        mutate("measured_values_synthetic", lambda d: d.update(measured_values={"flag": "SYNTHETIC_NOT_PHYSICAL"}))

        c3_env = copy.deepcopy(env)
        c3_env["item_id"] = "C3_emc_thermal"
        c3_env["prerequisites_frozen"] = {k: True for k in PLAN["c_items"][2]["prerequisites"]}
        add("c3_prerequisites_all_true_accepted_isolated", True,
            lambda: (lambda r: (r["ok"], r["errors"]))(
                check_payload(c3_env, tmp_root, PLAN, allow_synthetic=True)))
        bad_bind = dict(b)
        bad_bind["ok"] = False
        bad_bind["errors"] = ["simulated binding drift"]
        add("binding_drift_refuses_dry_run", False,
            lambda: (lambda r: (r["ok"], r["verdict"]))(
                run(inp, emit_to=None, root=tmp_root, bindings=bad_bind, allow_synthetic=True)))

    passed = sum(1 for c in cases if c["passed"])
    result = {
        "schema": "p1-2-stage-c-result-runner-probes-v1",
        "utc": utc(),
        "verdict": "PASS" if passed == len(cases) else "FAIL",
        "total": len(cases),
        "passed": passed,
        "failed": len(cases) - passed,
        "synthetic_not_physical": True,
        "real_stage_c_results_written": 0,
        "cases": cases,
    }
    (HERE / "runner_probes.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def state():
    b = validate_runtime_bindings(ROOT)
    data = {
        "schema": "p1-2-stage-c-result-runner-state-v1",
        "utc": utc(),
        "status": "MAINLINE_READY_NOT_EXECUTED",
        "result_packages_emitted": 0,
        "bindings_ok": b["ok"],
        "plan_sha256": b["plan_sha256"],
        "stage_c_plan_py_sha256": b["stage_c_plan_py_sha256"],
        "result_dir_exists": b["result_dir_exists"],
        "result_files_present": b["result_files_present"],
        "attached_validator": "stage_c_plan.validate_stage_c_result",
        "runner_sha256": sha(Path(__file__)),
        "errors": b["errors"],
    }
    (HERE / "runner_state.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return data


def main():
    ap = argparse.ArgumentParser(description="P1-2 阶段 C 成果包执行器主体")
    ap.add_argument("--self-test", action="store_true", help="隔离临时目录正反探针，不写真实结果")
    ap.add_argument("--run", metavar="PAYLOAD_JSON", help="校验责任方成果包（默认只读 dry-run）")
    ap.add_argument("--emit-to", metavar="DIR", help="仅在通过全部门禁后落盘到约定 stage_c_results 目录")
    args = ap.parse_args()
    if args.self_test:
        r = self_test()
        print(json.dumps({"verdict": r["verdict"], "passed": r["passed"], "total": r["total"],
                          "failed": r["failed"],
                          "failed_names": [c["name"] for c in r["cases"] if not c["passed"]]},
                         ensure_ascii=False, indent=2))
        return 0 if r["verdict"] == "PASS" else 1
    if args.run:
        r = run(Path(args.run), emit_to=args.emit_to)
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 0 if r["ok"] else 2
    print(json.dumps(state(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
