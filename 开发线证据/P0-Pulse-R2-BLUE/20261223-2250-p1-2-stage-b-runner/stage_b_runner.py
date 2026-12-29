#!/usr/bin/env python3
"""P1-2 阶段 B 参数化场求解执行器主体（开发线离线主体，不生成真实场量）。

把已冻结的接口串成一条可复放主线：
  绑定校验 -> A1/A3 来源与 attestation 校验 -> 占位符渲染 -> 真实 ElmerSolver 两档执行
  -> 原始输出与日志留痕 -> 关键量出处绑定 -> 调用 a3_b_skeleton.validate_solve_result

铁律：
  - 20 个 <REQUIRED_*> 占位符未由责任方来源值填满时，真实调用 ElmerSolver 拒解并留证；
  - 执行器绝不生成、估算或插算三项关键量，只校验责任人从真实输出提取的数值与出处；
  - 不写回 a3_b_skeleton.json、不改契约/preflight/生产状态，不宣称 ABC_ADMITTED。
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SIB = ROOT / "runs/P0-Pulse-R2-BLUE"
LOCK_REL = "runs/P0-Pulse-R2-BLUE/20261223-1710-p1-2-stage-b-sif/a3_4_lock.json"
SIF_MANIFEST_REL = "runs/P0-Pulse-R2-BLUE/20261223-1710-p1-2-stage-b-sif/sif_template_manifest.json"
SIF_DIR_REL = "runs/P0-Pulse-R2-BLUE/20261223-1710-p1-2-stage-b-sif/sif"
MESH_MANIFEST_REL = "runs/P0-Pulse-R2-BLUE/20261223-1625-p1-2-mesh-inputs/mesh_inputs_manifest.json"
MESHES_REL = "runs/P0-Pulse-R2-BLUE/20261223-1625-p1-2-mesh-inputs/meshes"
SKEL_REL = "runs/P0-Pulse-R2-BLUE/20261223-1518-p1-2-a3-b-skeleton/a3_b_skeleton.json"
A2_REL = "runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/stage_a_geometry.json"
SOLVER_REL = ".toolchain/elmer/install/bin/ElmerSolver.exe"
LEVELS = ("coarse", "fine")
PH_RE = re.compile(r"<REQUIRED_[A-Z0-9_]+>")
FORBIDDEN_PHRASES = ("guess", "back_calculation", "typical curve", "典型曲线", "推定", "猜测")
ALLOWED_SOURCE_TYPES = {"board_fab_attested_original", "design_schematic_bom", "solver_owner_sourced"}
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
HEX64 = re.compile(r"[0-9a-f]{64}")


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


B_SKEL = load_module("a3_b_skeleton", ROOT / "runs/P0-Pulse-R2-BLUE/20261223-1518-p1-2-a3-b-skeleton/a3_b_skeleton.py")
B_SIF = load_module("stage_b_sif", ROOT / "runs/P0-Pulse-R2-BLUE/20261223-1710-p1-2-stage-b-sif/stage_b_sif.py")
QUANTITIES = B_SKEL.QUANTITIES
RESULT_SCHEMA = B_SKEL.RESULT_SCHEMA


def sha(p):
    p = Path(p)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def safe(root, rel):
    if not isinstance(rel, str) or not rel or Path(rel).is_absolute():
        return None
    p = (Path(root) / rel).resolve()
    return p if p.is_relative_to(Path(root).resolve()) else None


def rel(root, p):
    return Path(p).resolve().relative_to(Path(root).resolve()).as_posix()


def finite_positive(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v > 0


def validate_runtime_bindings(root=ROOT):
    """核对 A3-4 锁、两档模板与两档网格的实测 SHA；漂移即拒绝。"""
    errors, checks = [], []
    lock = load(Path(root) / LOCK_REL)
    if lock.get("locked") is not True:
        errors.append("a3_4_lock_not_locked")
    for name, expected in lock["bindings"]["sha256"].items():
        p = safe(root, lock["bindings"]["paths"][name])
        got = sha(p) if p else None
        ok = got == expected
        checks.append({"id": f"lock_{name}", "ok": ok, "actual": got, "expected": expected})
        if not ok:
            errors.append(f"binding_drift:{name}")
    sm = load(Path(root) / SIF_MANIFEST_REL)
    for lid in LEVELS:
        p = safe(root, f"{SIF_DIR_REL}/{lid}/case.sif")
        got = sha(p) if p else None
        want = sm["sif_files"][lid]["sha256"]
        ok = got == want
        checks.append({"id": f"sif_template_{lid}", "ok": ok})
        if not ok:
            errors.append(f"sif_template_drift:{lid}")
    mm = load(Path(root) / MESH_MANIFEST_REL)
    for lv in mm["levels"]:
        view = next(v for v in lv["views"] if v["layer"] == 1)
        p = safe(root, f"{MESHES_REL}/{lv['id']}/{view['elmer_mesh_dir']}/mesh.header")
        got = sha(p) if p else None
        ok = got == view["mesh_header_sha256"]
        checks.append({"id": f"mesh_header_{lv['id']}", "ok": ok})
        if not ok:
            errors.append(f"mesh_header_drift:{lv['id']}")
    return {"ok": not errors, "errors": errors, "checks": checks, "lock": lock, "mesh_manifest": mm}


def required_placeholders(root=ROOT):
    sets = {}
    for lid in LEVELS:
        text = (Path(root) / SIF_DIR_REL / lid / "case.sif").read_text(encoding="utf-8")
        sets[lid] = set(PH_RE.findall(text))
    if sets[LEVELS[0]] != sets[LEVELS[1]] or not sets[LEVELS[0]]:
        return []
    return sorted(sets[LEVELS[0]])


def validate_sourced_inputs(data, root, placeholders, allow_synthetic=False):
    """来源值、逐项引文、A1 原件 attestation、A3 来源文件与容差确认的严格门禁。"""
    errors = []
    if data.get("schema") != "p1-2-stage-b-sourced-inputs-v1":
        errors.append("schema_mismatch")
    if data.get("synthetic_not_physical") is True and not allow_synthetic:
        errors.append("synthetic_input_forbidden_in_real_run")
    values = data.get("values") or {}
    cites = data.get("source_citations") or {}
    for key in placeholders:
        v = values.get(key)
        if not isinstance(v, str) or not v.strip() or PH_RE.search(v):
            errors.append(f"missing_value:{key}")
        c = cites.get(key)
        if not isinstance(c, dict):
            errors.append(f"missing_citation:{key}")
            continue
        if c.get("source_type") not in ALLOWED_SOURCE_TYPES:
            errors.append(f"bad_source_type:{key}")
        if not isinstance(c.get("citation"), str) or not c["citation"].strip():
            errors.append(f"empty_citation:{key}")
        if not isinstance(c.get("owner"), str) or not c["owner"].strip():
            errors.append(f"empty_owner:{key}")
    blob = json.dumps({"values": values, "source_citations": cites}, ensure_ascii=False).lower()
    for phrase in FORBIDDEN_PHRASES:
        if phrase.lower() in blob:
            errors.append(f"forbidden_source_phrase:{phrase}")

    a1 = data.get("a1_material") or {}
    orig = safe(root, a1.get("original_path"))
    a1_sha = sha(orig) if orig else None
    if not orig or not a1_sha or a1_sha != a1.get("original_sha256"):
        errors.append("a1_original_sha_mismatch")
    att = a1.get("attestation") or {}
    if not att.get("signer") or not isinstance(att.get("date"), str) or not DATE_RE.fullmatch(att["date"]):
        errors.append("a1_attestation_incomplete")
    if att.get("original_sha256") != a1_sha:
        errors.append("a1_attestation_sha_mismatch")

    a3 = data.get("a3_sourced_file") or {}
    a3p = safe(root, a3.get("path"))
    a3_sha = sha(a3p) if a3p else None
    if not a3p or not a3_sha or a3_sha != a3.get("sha256"):
        errors.append("a3_sourced_file_sha_mismatch")
    if data.get("solver_owner_tolerance_confirmed") is not True:
        errors.append("tolerance_not_owner_confirmed")
    if data.get("grounding_policy_acknowledged") is not True:
        errors.append("grounding_policy_not_acknowledged")
    return errors, a1_sha, a3_sha


def render_case(level_id, values, root=ROOT):
    """用来源值替换 20 个占位符；不改写模板文件本身。"""
    text = (Path(root) / SIF_DIR_REL / level_id / "case.sif").read_text(encoding="utf-8")

    def sub(m):
        key = m.group(0)
        return values[key]

    missing = [k for k in set(PH_RE.findall(text)) if k not in values]
    if missing:
        return None, f"unregistered_placeholders:{','.join(sorted(missing))}"
    text = PH_RE.sub(sub, text)
    if PH_RE.search(text):
        return None, "placeholder_leftover_after_render"
    if "PARAMETRIC TEMPLATE (NOT EXECUTABLE)" not in text:
        return None, "not_executable_marker_missing"
    text = text.replace("PARAMETRIC TEMPLATE (NOT EXECUTABLE)",
                        "SOURCE_FILLED_CASE (OUTPUT MUST BE VALIDATED BY validate_solve_result)", 1)
    return text + "! Per-placeholder source citations are bound by sourced_inputs.json SHA.\n", None


def run_level(level_id, sif_text, root, out_rel, executable=None, timeout=300, synthetic_stub=False):
    """在隔离工作目录复制网格、写 case.sif、真调求解器并收集原始输出与日志。"""
    out_root = safe(root, out_rel)
    if out_root is None:
        return {"level": level_id, "ok": False, "error": "unsafe_out_dir"}
    work = (out_root / level_id).resolve()
    mesh_src = (Path(root) / MESHES_REL / level_id / "elmer_view_L1").resolve()
    if not mesh_src.is_dir():
        return {"level": level_id, "ok": False, "error": "mesh_dir_missing"}
    work.mkdir(parents=True, exist_ok=True)
    mesh_dst = work / "elmer_view_L1"
    if mesh_dst.exists():
        shutil.rmtree(mesh_dst)
    shutil.copytree(mesh_src, mesh_dst)
    case = work / "case.sif"
    case.write_text(sif_text, encoding="utf-8")
    exe = Path(executable) if executable else (Path(root) / SOLVER_REL)
    cmd = ([sys.executable, str(exe), "case.sif"] if synthetic_stub else [str(exe), "case.sif"])
    try:
        cp = subprocess.run(cmd, cwd=work, capture_output=True, text=True,
                            errors="replace", timeout=timeout)
        rc, out, err = cp.returncode, cp.stdout, cp.stderr
    except Exception as exc:  # noqa: BLE001
        rc, out, err = None, "", str(exc)
    (work / "elmer_stdout.log").write_text(out or "", encoding="utf-8")
    (work / "elmer_stderr.log").write_text(err or "", encoding="utf-8")
    files = []
    rdir = work / "results"
    if rdir.is_dir():
        for f in sorted(rdir.iterdir()):
            if f.is_file():
                files.append({"path": rel(root, f), "sha256": sha(f), "bytes": f.stat().st_size})
    return {
        "level": level_id, "exit_code": rc,
        "ok": rc == 0 and bool(files),
        "case_path": rel(root, case), "case_sha256": sha(case),
        "stdout_path": rel(root, work / "elmer_stdout.log"),
        "stderr_path": rel(root, work / "elmer_stderr.log"),
        "result_files": files,
        "raw_data_path": files[0]["path"] if files else None,
        "log_path": rel(root, work / "elmer_stdout.log"),
        "log_excerpt_tail": ((out + "\n" + err).strip().splitlines() or [""])[-6:],
    }


def validate_quantities(qdata, runs, root):
    """关键量只接受责任人标注出处的提取值，执行器不计算、不估算。"""
    errors, levels = [], []
    if qdata.get("schema") != "p1-2-stage-b-quantity-extraction-v1":
        errors.append("quantity_schema_mismatch")
    if qdata.get("synthetic_not_physical") is True and not qdata.get("_allow_synthetic"):
        errors.append("synthetic_quantity_forbidden")
    for lid in LEVELS:
        r = runs.get(lid)
        if not r or not r.get("ok"):
            errors.append(f"level_not_solved:{lid}")
            continue
        entry = (qdata.get("levels") or {}).get(lid)
        if not isinstance(entry, dict):
            errors.append(f"missing_quantity_entry:{lid}")
            continue
        q = entry.get("key_quantities") or {}
        for name in QUANTITIES:
            if not finite_positive(q.get(name)):
                errors.append(f"non_positive_quantity:{lid}:{name}")
        src = entry.get("source_of_value") or {}
        want = src.get("output_file")
        hit = next((f for f in r["result_files"] if f["path"] == want), None)
        if not hit or sha(safe(root, want)) != src.get("output_sha256"):
            errors.append(f"quantity_source_not_bound_to_raw_output:{lid}")
        if not isinstance(src.get("extraction_method"), str) or not src["extraction_method"].strip():
            errors.append(f"missing_extraction_method:{lid}")
        raw = safe(root, r["raw_data_path"])
        levels.append({
            "id": lid, "raw_data_path": r["raw_data_path"],
            "log_path": r["log_path"], "result_sha256": sha(raw),
            "input_sha256": r["case_sha256"], "sif_sha256": r["case_sha256"],
            "solver_exit_code": r["exit_code"], "key_quantities": q,
            "source_of_value": src,
        })
    return errors, levels


def assemble_and_validate(levels, a1_sha, a3_sha, ctx, root, tolerance=None,
                          grounding=True, proven_return=False, field_executed=True):
    lock = load(Path(root) / LOCK_REL)
    solver = lock["solver"]
    tol = tolerance if tolerance is not None else lock["convergence_tolerance"]["pct"]
    ms = lock["mesh_settings"]["levels"]
    result = {
        "schema": RESULT_SCHEMA,
        "pcb_sha256": B_SKEL.EXPECTED_PCB_SHA,
        "a2_geometry_sha256": ctx["b_field_solve_skeleton"]["input_bindings"]["a2_geometry_sha256"],
        "a1_material_sha256": a1_sha,
        "a3_excitation_sha256": a3_sha,
        "solver": {
            "name": solver["name"], "version": solver["version"],
            "license": solver["license"], "input_format": solver["input_format"],
            "mesh_settings": {lid: f"{ms[lid]['mesh_size_mm']}mm" for lid in LEVELS},
        },
        "levels": levels,
        "tolerance": tol,
        "grounding_policy_acknowledged": grounding,
        "field_solve_executed": field_executed,
        "proven_return_for_blue": proven_return,
    }
    return result, B_SKEL.validate_solve_result(result, ctx, root)


def refusal_probe(root=ROOT):
    """占位模板真实调用 ElmerSolver 拒解实证（隔离临时目录，不污染工作区）。"""
    text = (Path(root) / SIF_DIR_REL / "coarse" / "case.sif").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="b-runner-refusal-") as td:
        run = run_level("coarse", text, root, "case", executable=Path(root) / SOLVER_REL)
    return {
        "launched": run["exit_code"] is not None,
        "exit_code": run["exit_code"], "refused": run["exit_code"] not in (0, None) and not run["result_files"],
        "result_files": run["result_files"], "log_excerpt_tail": run["log_excerpt_tail"],
        "scope": "真实 ElmerSolver + 未填占位模板；仅证明拒解，不产生场量",
    }


def _copy_bindings(src_root, dst_root):
    lock = load(Path(src_root) / LOCK_REL)
    for relpath in list(lock["bindings"]["paths"].values()) + [
            LOCK_REL, SIF_MANIFEST_REL, MESH_MANIFEST_REL, SKEL_REL, A2_REL,
            f"{SIF_DIR_REL}/coarse/case.sif", f"{SIF_DIR_REL}/fine/case.sif",
            f"{MESHES_REL}/coarse/elmer_view_L1/mesh.header",
            f"{MESHES_REL}/fine/elmer_view_L1/mesh.header"]:
        s = Path(src_root) / relpath
        if s.is_file():
            d = Path(dst_root) / relpath
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(s, d)


def _synthetic_ctx(root):
    """仅在内存中把骨架 ctx 打开以验证校验链接通；绝不写回真实骨架文件。"""
    ctx = copy.deepcopy(B_SKEL.build())
    ib = ctx["b_field_solve_skeleton"]["input_bindings"]
    ib["a1_stackup_materials"]["status"] = "SYNTHETIC_PROBE_OPENED_IN_MEMORY_ONLY"
    ib["a3_excitation_and_boundaries"]["filled_values"] = 3
    return ctx


def self_test():
    cases = []

    def add(name, cond, detail=""):
        cases.append({"id": name, "status": "PASS" if cond else "FAIL", "detail": str(detail)})

    bind = validate_runtime_bindings(ROOT)
    add("bindings_intact", bind["ok"], bind["errors"])
    ph = required_placeholders(ROOT)
    add("twenty_placeholders_match_both_levels", len(ph) == 20, len(ph))
    refusal = refusal_probe(ROOT)
    add("real_elmer_refuses_blank_template", refusal["refused"],
        f"exit={refusal['exit_code']} results={len(refusal['result_files'])}")

    with tempfile.TemporaryDirectory(prefix="b-runner-selftest-") as td:
        troot = Path(td)
        _copy_bindings(ROOT, troot)
        # 合成 stub 仅验证「执行器调用 -> 收集原始输出 -> SHA 绑定」编排，非真实求解器
        stub = troot / "synthetic_stub.py"
        stub.write_text(
            "import pathlib, sys\n"
            "r = pathlib.Path('results'); r.mkdir(exist_ok=True)\n"
            "(r / 'synthetic_field.dat').write_text('SYNTHETIC_NOT_PHYSICAL: ' + pathlib.Path(sys.argv[1]).name + '\\n', encoding='utf-8')\n"
            "print('SYNTHETIC_STUB_NOT_REAL_ELMER:编排探针')\n", encoding="utf-8")
        a1 = troot / "synthetic_a1_original.pdf"
        a1.write_bytes(b"SYNTHETIC_NOT_PHYSICAL A1 original fixture\n")
        a3f = troot / "synthetic_a3_sourced.json"
        a3f.write_text('{"SYNTHETIC_NOT_PHYSICAL": true}\n', encoding="utf-8")
        values = {k: f"SYNTH_{i:02d}" for i, k in enumerate(ph)}
        cites = {k: {"source_type": ("board_fab_attested_original" if "A1_" in k else "solver_owner_sourced"),
                     "citation": f"SYNTHETIC_PROBE_ONLY:{k}", "owner": "SYNTHETIC_PROBE"} for k in ph}
        sourced = {
            "schema": "p1-2-stage-b-sourced-inputs-v1", "synthetic_not_physical": True,
            "values": values, "source_citations": cites,
            "a1_material": {"original_path": a1.name, "original_sha256": sha(a1),
                            "attestation": {"signer": "SYNTHETIC_PROBE", "date": "2026-12-23",
                                            "original_sha256": sha(a1)}},
            "a3_sourced_file": {"path": a3f.name, "sha256": sha(a3f)},
            "solver_owner_tolerance_confirmed": True, "grounding_policy_acknowledged": True,
        }
        errs, a1_sha, a3_sha = validate_sourced_inputs(sourced, troot, ph, allow_synthetic=True)
        add("synthetic_sourced_inputs_valid", not errs, errs)

        def bad_sourced(mutate):
            d = copy.deepcopy(sourced)
            mutate(d)
            e, _, _ = validate_sourced_inputs(d, troot, ph, allow_synthetic=True)
            return bool(e)

        add("refuse_null_value", bad_sourced(lambda d: d["values"].update({ph[0]: None})))
        add("refuse_missing_citation", bad_sourced(lambda d: d["source_citations"].pop(ph[0])))
        add("refuse_guess_source_type", bad_sourced(
            lambda d: d["source_citations"][ph[0]].update(source_type="guess")))
        add("refuse_forbidden_phrase", bad_sourced(
            lambda d: d["source_citations"][ph[0]].update(citation="typical curve 4.5")))
        add("refuse_a1_attestation_missing", bad_sourced(
            lambda d: d["a1_material"]["attestation"].update(signer=None)))
        add("refuse_a1_sha_mismatch", bad_sourced(
            lambda d: d["a1_material"].update(original_sha256="0" * 64)))
        add("refuse_a3_file_sha_mismatch", bad_sourced(
            lambda d: d["a3_sourced_file"].update(sha256="0" * 64)))
        add("refuse_tolerance_not_confirmed", bad_sourced(
            lambda d: d.update(solver_owner_tolerance_confirmed=False)))
        add("refuse_synthetic_in_real_run", bool(validate_sourced_inputs(
            sourced, troot, ph, allow_synthetic=False)[0]))

        _, rerr = render_case("coarse", values, troot)
        add("render_case_ok", rerr is None, rerr)
        _, rerr2 = render_case("coarse", {k: v for k, v in values.items() if k != ph[0]}, troot)
        add("refuse_unregistered_placeholder", bool(rerr2), rerr2)
        lock = load(troot / LOCK_REL)
        lock["bindings"]["sha256"]["pcb"] = "0" * 64
        (troot / LOCK_REL).write_text(json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        add("refuse_binding_drift", not validate_runtime_bindings(troot)["ok"])
        _copy_bindings(ROOT, troot)  # 还原绑定

        runs = {}
        for lid in LEVELS:
            text, _ = render_case(lid, values, troot)
            runs[lid] = run_level(lid, text, troot, "probe_runs",
                                  executable=stub, timeout=60, synthetic_stub=True)
        add("synthetic_two_levels_executed", all(r["ok"] for r in runs.values()),
            {k: v["exit_code"] for k, v in runs.items()})
        q = {
            "schema": "p1-2-stage-b-quantity-extraction-v1", "synthetic_not_physical": True,
            "_allow_synthetic": True,
            "levels": {lid: {
                "key_quantities": {"return_impedance_ohm": 0.125 - 0.003 * i,
                                   "peak_current_density_A_per_m2": 4.2e5 + 1.1e3 * i,
                                   "return_path_length_mm": 16.8 - 0.2 * i},
                "source_of_value": {
                    "output_file": runs[lid]["result_files"][0]["path"],
                    "extraction_method": "SYNTHETIC_PROBE_ONLY",
                    "output_sha256": runs[lid]["result_files"][0]["sha256"]}}
                for i, lid in enumerate(LEVELS)},
        }
        qerrs, levels = validate_quantities(q, runs, troot)
        add("synthetic_quantities_bound", not qerrs and len(levels) == 2, qerrs)
        ctx = _synthetic_ctx(troot)
        result, rep = assemble_and_validate(levels, a1_sha, a3_sha, ctx, troot)
        add("synthetic_full_chain_passes_validator", rep["ok"], rep["errors"])

        q_bad = copy.deepcopy(q)
        q_bad["levels"]["fine"]["key_quantities"]["return_impedance_ohm"] = 1.0
        _, lv_bad = validate_quantities(q_bad, runs, troot)
        _, rep_bad = assemble_and_validate(lv_bad, a1_sha, a3_sha, ctx, troot)
        add("refuse_exceeds_convergence_tolerance", not rep_bad["ok"], rep_bad["errors"])
        tol_zero = dict(result["tolerance"])
        tol_zero["return_impedance_ohm_pct"] = 0.0
        _, rep_zero = assemble_and_validate(levels, a1_sha, a3_sha, ctx, troot, tolerance=tol_zero)
        add("refuse_zero_tolerance", not rep_zero["ok"], rep_zero["errors"])
        _, rep_gnd = assemble_and_validate(levels, a1_sha, a3_sha, ctx, troot, grounding=False)
        add("refuse_grounding_not_acknowledged", not rep_gnd["ok"], rep_gnd["errors"])
        _, rep_prov = assemble_and_validate(levels, a1_sha, a3_sha, ctx, troot,
                                            proven_return=True, field_executed=False)
        add("refuse_unbacked_proven_return", not rep_prov["ok"], rep_prov["errors"])
        q_src = copy.deepcopy(q)
        q_src["levels"]["coarse"]["source_of_value"]["output_sha256"] = "0" * 64
        add("refuse_quantity_source_sha_mismatch", bool(validate_quantities(q_src, runs, troot)[0]))
        q_one = copy.deepcopy(q)
        q_one["levels"].pop("fine")
        add("refuse_single_quantity_level", bool(validate_quantities(q_one, runs, troot)[0]))
        add("synthetic_marker_never_in_real_evidence", not (HERE / "solve_result.json").exists())

    report = {
        "schema": "p1-2-stage-b-runner-probes-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "runner_sha256": sha(Path(__file__)),
        "cases": cases,
        "passed": sum(c["status"] == "PASS" for c in cases),
        "total": len(cases),
        "verdict": "PASS" if all(c["status"] == "PASS" for c in cases) else "FAIL",
        "synthetic_disclaimer": "合成 stub/夹具仅验证编排与校验链，非真实 ElmerSolver 场量结论；不落盘为真实证据。",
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
    ap.add_argument("--self-test", action="store_true", help="隔离合成夹具正反探针 + 真实拒解实证")
    ap.add_argument("--run", nargs=3, metavar=("SOURCED", "QUANTITIES", "OUT_DIR"),
                    help="正式执行入口：来源值文件 / 关键量提取文件 / 输出相对目录")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if args.run:
        sourced_p, quant_p, out_rel = args.run
        bind = validate_runtime_bindings(ROOT)
        if not bind["ok"]:
            print("REFUSED bindings:", bind["errors"])
            return 2
        ph = required_placeholders(ROOT)
        sdata, qdata = load(ROOT / sourced_p), load(ROOT / quant_p)
        errs, a1_sha, a3_sha = validate_sourced_inputs(sdata, ROOT, ph)
        if errs:
            print("REFUSED sourced_inputs:", errs)
            return 2
        if not bind["lock"]["convergence_tolerance"]["owner_confirmed"]:
            print("REFUSED A3-4 tolerance owner_confirmed=false")
            return 2
        runs = {}
        for lid in LEVELS:
            text, rerr = render_case(lid, sdata["values"], ROOT)
            if rerr:
                print("REFUSED render:", lid, rerr)
                return 2
            runs[lid] = run_level(lid, text, ROOT, out_rel)
            if not runs[lid]["ok"]:
                print("REFUSED solver run:", lid, runs[lid]["exit_code"], runs[lid]["result_files"])
                return 2
        qerrs, levels = validate_quantities(qdata, runs, ROOT)
        if qerrs:
            print("REFUSED quantities:", qerrs)
            return 2
        result, rep = assemble_and_validate(levels, a1_sha, a3_sha, B_SKEL.build(), ROOT)
        if not rep["ok"]:
            print("REFUSED validate_solve_result:", rep["errors"])
            return 2
        out = safe(ROOT, out_rel)
        (out / "solve_result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (out / "solve_result_validation.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("ACCEPTED solve_result ->", rel(ROOT, out / "solve_result.json"))
        print("NOTE: a3_b_skeleton.json untouched; owner must formally backfill B status.")
        return 0
    bind = validate_runtime_bindings(ROOT)
    state = {
        "schema": "p1-2-stage-b-runner-state-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": "MAINLINE_READY_NOT_EXECUTED",
        "field_solve_executed": False, "proven_return_for_blue": False,
        "bindings_ok": bind["ok"], "placeholder_count": len(required_placeholders(ROOT)),
        "a1_pending": True, "a3_1_to_3_pending": True,
        "a3_4_owner_confirmed": bind["lock"]["convergence_tolerance"]["owner_confirmed"],
        "skeleton_untouched": True,
        "runner_sha256": sha(Path(__file__)),
        "refusal_probe": refusal_probe(ROOT)["refused"],
    }
    (HERE / "runner_state.json").write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("runner state:", state["status"], "bindings_ok=", state["bindings_ok"],
          "placeholders=", state["placeholder_count"], "refusal=", state["refusal_probe"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
