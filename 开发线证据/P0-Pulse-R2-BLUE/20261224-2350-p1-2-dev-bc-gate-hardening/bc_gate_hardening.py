#!/usr/bin/env python3
"""P1-2 开发线 · 阶段 B/C 门禁硬化与通用参数冒充反例（只读真源，不改任何冻结文件）。

判定：主入口 stage_b_runner.validate_sourced_inputs 已能挡住通用参数，
但下游 a3_b_skeleton.validate_solve_result 只验「64 位 hex + 非空字符串」，
不把 A1/A3 SHA、求解器版本、容差、输入 SIF 与冻结锁/来源文件绑定。
本脚本新增一层可复放的强化包装器，并用真实通用参数演练结果做冒充反例。

铁律：不改冻结真源、不代签、不产出场量、不写 solve_result.json 到真实目录、
不用 validate_solve_result 关闭正式判据、不放宽任何生产门禁。
"""
import copy
import hashlib
import importlib.util
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE.parent
ROOT = RUNS.parents[1]
DEV_DIR = RUNS / "20261224-2340-p1-2-dev-parameterized-sif"
ASSUMED_DIR = RUNS / "20261224-1455-p1-2-assumed-condition-drill"
U2_TEMPLATE = "runs/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/inbox/U2/attestation.template.json"
FORBIDDEN_MARKERS = ("SYNTHETIC_NOT_PHYSICAL", "ENGINEERING_ASSUMPTION_NOT_SOURCED",
                     "NOT_EVIDENCE", "TOPOLOGY_CLUE_NOT_SOURCED_EXCITATION")


def load_module(name, path):
    mod = importlib.util.module_from_spec(importlib.util.spec_from_file_location(name, path))
    mod.__spec__.loader.exec_module(mod)
    return mod


B_RUN = load_module("stage_b_runner",
                    RUNS / "20261223-2250-p1-2-stage-b-runner/stage_b_runner.py")
B_SKEL = B_RUN.B_SKEL
C_PLAN = load_module("stage_c_plan",
                     RUNS / "20261223-1636-p1-2-stage-c-plan/stage_c_plan.py")


def sha(p):
    p = Path(p)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def dump(p, obj):
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def hardened_validate_solve_result(result, ctx, root, lock, params, sourced_rel=None):
    """在原 validate_solve_result 之上叠加来源链与冻结锁绑定；只增不减判据。"""
    base = B_SKEL.validate_solve_result(result, ctx, root)
    errors = list(base["errors"])
    checks = [dict(c, layer="base") for c in base["checks"]]

    def chk(name, cond, detail=""):
        checks.append({"id": name, "status": "PASS" if cond else "FAIL",
                       "detail": detail, "layer": "hardened"})
        if not cond:
            errors.append(f"{name}: {detail}" if detail else name)

    if lock.get("locked") is not True or lock["convergence_tolerance"]["owner_confirmed"] is not True:
        chk("a3_4_lock_owner_confirmed", False, "A3-4 锁未锁定或容差未由责任人确认")

    sol = lock["solver"]
    for k in ("name", "version", "license", "input_format"):
        chk(f"solver_lock_{k}", (result.get("solver") or {}).get(k) == sol.get(k),
            f"must equal A3-4 lock {k}={sol.get(k)}")
    chk("solver_executable_sha_bound",
        sha(ROOT / sol["executable"]) == sol["executable_sha256"],
        "ElmerSolver binary SHA drift")

    tol = result.get("tolerance") or {}
    for k, v in lock["convergence_tolerance"]["pct"].items():
        chk(f"tolerance_lock_{k}", tol.get(k) == v, f"must equal A3-4 lock {v}")

    blob = json.dumps(result, ensure_ascii=False)
    chk("no_synthetic_marker_in_result", not any(m in blob for m in FORBIDDEN_MARKERS),
        "开发线假设/演练标记不得进入正式 solve_result")

    sif_shas = []
    for lv in (result.get("levels") or [])[:2]:
        tag = lv.get("id") or "?"
        chk(f"input_sha_bound_{tag}",
            bool(B_RUN.HEX64.fullmatch(str(lv.get("input_sha256", ""))))
            and lv.get("input_sha256") == lv.get("sif_sha256"),
            "input_sha256 must equal sif_sha256 (64 lowercase hex)")
        sif_shas.append(lv.get("input_sha256"))
    chk("two_distinct_input_sif", len(sif_shas) == 2 and sif_shas[0] != sif_shas[1],
        "coarse/fine input .sif SHA must differ")

    sp = B_RUN.safe(root, sourced_rel)
    a1_sha = a3_sha = None
    if sp is None or not sp.is_file():
        chk("sourced_inputs_bound", False, "missing or unsafe sourced_inputs path")
    else:
        data = load(sp)
        errs, a1_sha, a3_sha = B_RUN.validate_sourced_inputs(data, root, params, allow_synthetic=False)
        chk("sourced_inputs_strict", not errs, ",".join(errs))
        chk("sourced_inputs_sha_bound", result.get("sourced_inputs_path") == sourced_rel
            and result.get("sourced_inputs_sha256") == sha(sp),
            "sourced_inputs path/sha256 mismatch")
        chk("a1_sha_from_sourced", result.get("a1_material_sha256") == a1_sha,
            "a1_material_sha256 must equal sourced A1 original SHA")
        chk("a3_sha_from_sourced", result.get("a3_excitation_sha256") == a3_sha,
            "a3_excitation_sha256 must equal sourced A3 file SHA")
    return {"ok": not errors, "errors": errors, "checks": checks,
            "base_ok": base["ok"], "hardened_layer": "dev_bc_gate_hardening_v1"}


def hardened_validate_stage_c_result(result, plan, root):
    """在阶段 C 原校验器之上叠加「仿真不得冒充实测」来源链检查。"""
    base = C_PLAN.validate_stage_c_result(result, plan, root)
    errors = list(base["errors"])
    if result.get("no_simulation_as_measurement") is not True:
        errors.append("hardened_no_simulation_declaration_false")
    src = str(result.get("source_of_truth", "")).lower()
    if any(k in src for k in ("simulation", "field_solve", "assumed", "drill", "estimate", "typical")):
        errors.append("hardened_simulation_source_of_truth")
    inst = str((result.get("instrument_settings") or {}).get("model", ""))
    if any(k in inst for k in FORBIDDEN_MARKERS) or "synthetic" in inst.lower():
        errors.append("hardened_synthetic_instrument")
    files = [str(result.get("original_file", ""))] + [
        str(x.get("path", "")) for x in (result.get("raw_data_files") or [])
        if isinstance(x, dict)]
    for f in files:
        if ("/20261224-1455-p1-2-assumed-condition-drill/" in f
                or "/20261224-2340-p1-2-dev-parameterized-sif/" in f
                or f.lower().endswith((".vtu", ".sif"))):
            errors.append("hardened_dev_line_file_as_measurement")
    if (result.get("attestation") or {}).get("original_file") != result.get("original_file"):
        errors.append("hardened_attestation_original_file_mismatch")
    return {"ok": not errors, "errors": errors, "base_ok": base["ok"],
            "hardened_layer": "dev_bc_gate_hardening_v1"}


def make_clean_fixture(root, lock, params):
    """仅在隔离临时目录构造形式合法的严格正例，证明强化门禁非恒拒。"""
    B_RUN._copy_bindings(ROOT, root)
    a1 = root / "fixture_a1_original.pdf"
    a1.write_bytes(b"ISOLATED FIXTURE ONLY - NOT A REAL FAB ORIGINAL\n")
    a3 = root / "fixture_a3_sourced.json"
    dump(a3, {"fixture": "ISOLATED_POSITIVE_CONTROL_ONLY"})
    values = {k: f"FIXTURE_SOURCED_{i:02d}" for i, k in enumerate(params)}
    cites = {k: {"source_type": ("board_fab_attested_original" if "A1_" in k else "solver_owner_sourced"),
                 "citation": f"ISOLATED_FIXTURE_CITATION:{k}", "owner": "ISOLATED_FIXTURE"}
             for k in params}
    sourced = {
        "schema": "p1-2-stage-b-sourced-inputs-v1",
        "values": values, "source_citations": cites,
        "a1_material": {"original_path": a1.name, "original_sha256": sha(a1),
                        "attestation": {"signer": "ISOLATED_FIXTURE", "date": "2026-12-24",
                                        "original_sha256": sha(a1)}},
        "a3_sourced_file": {"path": a3.name, "sha256": sha(a3)},
        "solver_owner_tolerance_confirmed": True, "grounding_policy_acknowledged": True,
    }
    sp = root / "fixture_sourced_inputs.json"
    dump(sp, sourced)
    errs, a1_sha, a3_sha = B_RUN.validate_sourced_inputs(sourced, root, params, allow_synthetic=False)
    if errs:
        raise RuntimeError("fixture_sourced_inputs_invalid: " + ",".join(errs))

    levels = []
    for lid, imp, jdens, plen in (("coarse", 0.125, 4.2e5, 16.8), ("fine", 0.122, 4.31e5, 16.6)):
        sif_text, sif_err = B_RUN.render_case(lid, values, root)
        if sif_err:
            raise RuntimeError("fixture_render_failed: " + sif_err)
        sif_p = root / f"fixture_{lid}.sif"
        sif_p.write_text(sif_text, encoding="utf-8")
        raw = root / f"{lid}_field.dat"
        log = root / f"{lid}_solver.log"
        raw.write_text(f"ISOLATED FIXTURE ONLY {lid}\n", encoding="utf-8")
        log.write_text(f"ISOLATED FIXTURE ONLY log {lid}\n", encoding="utf-8")
        levels.append({
            "id": lid, "raw_data_path": raw.name, "log_path": log.name,
            "result_sha256": sha(raw), "input_sha256": sha(sif_p), "sif_sha256": sha(sif_p),
            "solver_exit_code": 0,
            "key_quantities": {"return_impedance_ohm": imp,
                               "peak_current_density_A_per_m2": jdens,
                               "return_path_length_mm": plen},
        })
    sol = lock["solver"]
    ctx = B_RUN._synthetic_ctx(root)
    result = {
        "schema": B_SKEL.RESULT_SCHEMA, "pcb_sha256": B_SKEL.EXPECTED_PCB_SHA,
        "a2_geometry_sha256": ctx["b_field_solve_skeleton"]["input_bindings"]["a2_geometry_sha256"],
        "a1_material_sha256": a1_sha, "a3_excitation_sha256": a3_sha,
        "sourced_inputs_path": sp.name, "sourced_inputs_sha256": sha(sp),
        "solver": {k: sol[k] for k in ("name", "version", "license", "input_format")}
                  | {"mesh_settings": {lid: f"{lock['mesh_settings']['levels'][lid]['mesh_size_mm']}mm"
                                       for lid in B_RUN.LEVELS}},
        "levels": levels,
        "tolerance": copy.deepcopy(lock["convergence_tolerance"]["pct"]),
        "grounding_policy_acknowledged": True, "field_solve_executed": True,
        "proven_return_for_blue": False,
    }
    lock_fixture = copy.deepcopy(lock)
    lock_fixture["convergence_tolerance"]["owner_confirmed"] = True
    return result, ctx, sp.name, lock_fixture


def main():
    probes = []

    def rec(name, expect, actual, detail=""):
        ok = (actual if expect == "ALLOW" else not actual) if expect in ("ALLOW", "REJECT") else actual
        probes.append({"id": name, "expect": expect, "observed_ok": actual,
                       "status": "PASS" if ok else "FAIL", "detail": detail})

    lock = load(ROOT / B_RUN.LOCK_REL)
    params = B_RUN.required_placeholders(ROOT)
    bind = B_RUN.validate_runtime_bindings(ROOT)
    typical = load(ASSUMED_DIR / "typical_parameters.json")
    pmap = load(DEV_DIR / "dev_sif_parameter_map.json")
    cmp = load(DEV_DIR / "dev_sif_comparison.json")

    rec("B0_real_lock_owner_confirmed", "REJECT",
        lock["convergence_tolerance"]["owner_confirmed"] is True,
        "真实 A3-4 锁 owner_confirmed=false")
    rec("B1_runtime_bindings_intact", "ALLOW", bind["ok"], bind["errors"])
    rec("B2_u2_only_template", "REJECT",
        (ROOT / U2_TEMPLATE.replace(".template", "")).is_file(),
        "U2 槽仅模板、无签署 attestation")

    with tempfile.TemporaryDirectory(prefix="bc-hardening-") as td:
        t = Path(td)
        result, ctx, sp_rel, lf = make_clean_fixture(t, lock, params)
        base = B_SKEL.validate_solve_result(result, ctx, t)
        hard = hardened_validate_solve_result(result, ctx, t, lf, params, sp_rel)
        rec("P1_clean_fixture_passes_base_and_hardened", "ALLOW", base["ok"] and hard["ok"],
            f"base={base['ok']} hardened={hard['ok']} errors={hard['errors']}")
        real_lock_rep = hardened_validate_solve_result(result, ctx, t, lock, params, sp_rel)
        rec("E0_real_lock_rejects_fixture", "REJECT", real_lock_rep["ok"],
            ",".join(e.split(":")[0] for e in real_lock_rep["errors"]))

        def rej(name, mutate):
            r = copy.deepcopy(result)
            mutate(r)
            rep = hardened_validate_solve_result(r, ctx, t, lf, params, sp_rel)
            rec(name, "REJECT", rep["ok"],
                ",".join(e.split(":")[0] for e in rep["errors"])[:260])

        rej("E1_tamper_a1_sha", lambda r: r.update(a1_material_sha256="0" * 64))
        rej("E2_tamper_a3_sha", lambda r: r.update(a3_excitation_sha256="0" * 64))
        rej("E3_tamper_solver_version", lambda r: r["solver"].update(version="ElmerSolver 7.0 ASSUMED"))
        rej("E4_tamper_tolerance", lambda r: r["tolerance"].update(return_impedance_ohm_pct=25.0))
        rej("E5_missing_sourced_binding", lambda r: r.pop("sourced_inputs_sha256"))
        rej("E6_input_sif_sha_mismatch", lambda r: r["levels"][1].update(input_sha256="0" * 64))
        rej("E7_synthetic_marker_leak",
            lambda r: r.update(origin_note="SYNTHETIC_NOT_PHYSICAL drill output"))
        rej("E8_unbacked_proven_return",
            lambda r: r.update(proven_return_for_blue=True, field_solve_executed=False))

        fake_vals = {p["placeholder"]: str(p["typical_value"]) for p in typical["parameters"]}
        fake_sourced = {"schema": "p1-2-stage-b-sourced-inputs-v1", "values": fake_vals,
                        "source_citations": {},
                        "a1_material": {"original_path": U2_TEMPLATE, "original_sha256": "0" * 64,
                                        "attestation": {"signer": "", "date": "2026-12-24",
                                                        "original_sha256": "0" * 64}},
                        "a3_sourced_file": {"path": U2_TEMPLATE, "sha256": "0" * 64},
                        "solver_owner_tolerance_confirmed": False,
                        "grounding_policy_acknowledged": True}
        ferrs, _, _ = B_RUN.validate_sourced_inputs(fake_sourced, ROOT, params, allow_synthetic=False)
        rec("E9_typical_params_refused_by_main_entry", "REJECT", not ferrs,
            f"{len(ferrs)} errors: {ferrs[:4]}")

        spoof = copy.deepcopy(result)
        spoof_rel = "runs/P0-Pulse-R2-BLUE/20261224-1455-p1-2-assumed-condition-drill/typical_parameters.json"
        spoof["sourced_inputs_path"] = spoof_rel
        spoof["sourced_inputs_sha256"] = sha(ASSUMED_DIR / "typical_parameters.json")
        spoof["a1_material_sha256"] = "b" * 64
        spoof["a3_excitation_sha256"] = "c" * 64
        spoof["origin_note"] = "SYNTHETIC_NOT_PHYSICAL"
        spoof["levels"][0]["key_quantities"]["return_impedance_ohm"] = cmp["levels"][0]["nrm_relc"][-1]["nrm"]
        spoof["levels"][1]["key_quantities"]["return_impedance_ohm"] = cmp["levels"][1]["nrm_relc"][-1]["nrm"]
        spoof_base = B_SKEL.validate_solve_result(spoof, ctx, t)
        spoof_hard = hardened_validate_solve_result(spoof, ctx, t, lf, params, spoof_rel)
        rec("D1_base_validator_formal_gap_disclosure", "DISCLOSURE",
            spoof_base["ok"] is True,
            f"base_ok={spoof_base['ok']}；原校验器只验 64 位 hex，未比对来源原件/锁")
        rec("E10_dev_drill_spoof_rejected_by_hardened", "REJECT", spoof_hard["ok"],
            ",".join(e.split(":")[0] for e in spoof_hard["errors"])[:300])

        c_plan = load(RUNS / "20261223-1636-p1-2-stage-c-plan/stage_c_plan.json")
        vtu = DEV_DIR / "work/coarse/results/assumed_case_t0001.vtu"
        vtu_rel = "runs/P0-Pulse-R2-BLUE/20261224-2340-p1-2-dev-parameterized-sif/work/coarse/results/assumed_case_t0001.vtu"
        c_res = {
            "schema": C_PLAN.RESULT_SCHEMA, "pcb_sha256": B_SKEL.EXPECTED_PCB_SHA,
            "plan_sha256": sha(RUNS / "20261223-1636-p1-2-stage-c-plan/stage_c_plan.json"),
            "item_id": "C1_fab_assembly_dfm", "no_simulation_as_measurement": True,
            "owner": "DEVELOPMENT_LINE_NOT_OWNER", "source_of_truth": "elmer_simulation",
            "attestation": {"original_file": "U2_template", "signer": "SELF",
                            "date": "2026-12-24", "original_sha256": "0" * 64},
            "original_file": vtu_rel, "original_sha256": sha(vtu),
            "raw_data_files": [{"path": vtu_rel, "sha256": sha(vtu)}],
            "instrument_settings": {"model": "SYNTHETIC_NOT_PHYSICAL"},
        }
        c_rep = C_PLAN.validate_stage_c_result(c_res, c_plan, ROOT)
        rec("E11_dev_vtu_spoof_rejected_by_stage_c", "REJECT", c_rep["ok"],
            f"{len(c_rep['errors'])} errors: {c_rep['errors'][:5]}")

        c_res2 = copy.deepcopy(c_res)
        c_res2["no_simulation_as_measurement"] = False
        c_rep2 = C_PLAN.validate_stage_c_result(c_res2, c_plan, ROOT)
        rec("E12_simulation_as_measurement_forbidden", "REJECT", c_rep2["ok"], c_rep2["errors"][:3])

        # 对齐 attestation SHA 后，原阶段 C 校验器的形式缺口披露 + 强化层拒绝
        c_aligned = copy.deepcopy(c_res)
        c_aligned["attestation"].update(original_file=vtu_rel,
                                        original_sha256=sha(vtu))
        c_base_ok = C_PLAN.validate_stage_c_result(c_aligned, c_plan, ROOT)
        c_hard = hardened_validate_stage_c_result(c_aligned, c_plan, ROOT)
        rec("D2_stage_c_formal_gap_disclosure", "DISCLOSURE",
            c_base_ok["ok"] is True,
            f"base_ok={c_base_ok['ok']}；原校验器禁用来源清单不含 elmer_simulation，且未交叉校验禁止仿真声明")
        rec("E13_stage_c_hardened_rejects_vtu_spoof", "REJECT", c_hard["ok"],
            ",".join(c_hard["errors"])[:260])

    ok = all(p["status"] == "PASS" for p in probes)
    out = {
        "schema": "p1-2-dev-bc-gate-hardening-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "verdict": "DEV_BC_GATE_HARDENING_PROBES_PASS_NOT_EVIDENCE" if ok else "FAIL",
        "scope": "开发线阶段 B/C 离线门禁硬化与通用参数冒充反例；不改冻结真源、不产出场量",
        "findings": {
            "main_entry_status": "BLOCKED_BY_DESIGN（A1/A3 责任方原件缺失）",
            "base_validator_formal_gap": [
                "a1_material_sha256 / a3_excitation_sha256 只验 64 位 hex，未与来源文件或原件 SHA 比对",
                "solver 四字段只验非空字符串，未与 A3-4 锁逐项相等",
                "tolerance 只验正数，未与 A3-4 锁 10.0% 逐项相等",
                "levels[].input_sha256 只验 hex，未与 sif_sha256 或实际渲染 .sif 绑定",
                "未拦截 SYNTHETIC_NOT_PHYSICAL / ENGINEERING_ASSUMPTION_NOT_SOURCED 演练标记",
            ],
            "stage_c_formal_gap": [
                "FORBIDDEN_MEASUREMENT_SOURCES 不含 elmer_simulation / assumed_condition_drill",
                "no_simulation_as_measurement=true 未与 source_of_truth、原始文件路径交叉校验",
                "自签 attestation SHA 与原件 SHA 对齐后，开发线 .vtu 可形式上过原校验器",
            ],
            "hardened_layer": "阶段 B 叠加 12 类来源链与冻结锁绑定；阶段 C 叠加仿真冒充交叉校验；只增不减",
        },
        "parameters_total": len(params),
        "typical_parameters_count": len(typical["parameters"]),
        "dev_sif_keyword_count": sum(1 for x in pmap if x.get("consumption") == "sif_keyword"),
        "passes": sum(p["status"] == "PASS" for p in probes),
        "total": len(probes),
        "probes": probes,
        "redlines": {
            "frozen_sources_untouched": True,
            "no_forged_attestation": True,
            "no_solve_result_in_real_workspace": True,
            "no_validate_solve_result_for_closure": True,
            "production_hold": True,
            "ranking": False,
            "score_delta": None,
            "committed": False, "pushed": False,
        },
    }
    dump(HERE / "hardening_probes.json", out)
    dump(HERE / "verdict.json", {
        "schema": "p1-2-dev-bc-gate-hardening-verdict-v1",
        "utc": out["utc"], "verdict": out["verdict"],
        "passes": out["passes"], "total": out["total"],
        "base_validator_formal_gap": out["findings"]["base_validator_formal_gap"],
        "hardened_layer": "叠加 12 类来源链与冻结锁绑定检查，只增不减，不改冻结真源",
        "disclosure": "机器门禁不验 signer 身份或原件来源；强化门禁仅封形式绑定缺口，不替代责任方原件与签署",
        "production_hold": True, "ranking": False, "score_delta": None,
        "abc_not_admitted_unchanged": True, "require_ready_exit_code": 2,
        "committed": False, "pushed": False,
    })
    print("bc gate hardening:", out["verdict"], f"{out['passes']}/{out['total']}")
    for p in probes:
        if p["status"] != "PASS":
            print("  FAIL", p["id"], p["expect"], p["observed_ok"], p["detail"])
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
