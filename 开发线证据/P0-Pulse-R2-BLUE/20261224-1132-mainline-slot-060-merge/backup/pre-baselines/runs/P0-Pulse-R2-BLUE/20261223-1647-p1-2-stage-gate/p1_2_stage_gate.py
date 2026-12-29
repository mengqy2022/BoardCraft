#!/usr/bin/env python3
"""P1-2 阶段 A/B/C 三阶段总准入检查（只读编排，不放宽任何底层验收器）。

直接调用：
- a3_b_skeleton.validate_solve_result（阶段 B 场求解结果门禁）
- mesh_input_generator.validate_inputs（阶段 B 网格输入契约）
- stage_c_plan.validate_inputs / validate_stage_c_result（阶段 C 输入与成果门禁）
并核对 A 阶段 verdict / 探针、全链 SHA 绑定、生产 HOLD 与契约字节。

边界：
- 只判断 A/B/C 三阶段自身是否齐备（stage_abc_admitted）；
- 即使 stage_abc_admitted=true，也不等于 P1-3 可进（另需 16 项契约全 closed、
  --require-ready 退出 0、ranking_blockers 清零、共同制造条件与材料授权澄清）；
- 不修改契约 / preflight.json / PCB / 任何三阶段落盘证据，不构造真实原件或实测值。
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE.parent
ROOT = RUNS.parent.parent

STAGE_A = RUNS / "20261223-0920-p1-2-stage-a"
STAGE_B1 = RUNS / "20261223-1518-p1-2-a3-b-skeleton"
STAGE_B2 = RUNS / "20261223-1625-p1-2-mesh-inputs"
STAGE_C = RUNS / "20261223-1636-p1-2-stage-c-plan"

REL = {
    "pcb": "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09/pcb/PCB1.epcb2",
    "closure": "runs/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/preflight_closure.json",
    "preflight": "contest/BoardCraft/examples/F_Pulse_R2/evidence/preflight.json",
    "a2_geometry": "runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/stage_a_geometry.json",
    "a2_verdict": "runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/verdict.json",
    "a2_probes": "runs/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/negative_probes.json",
    "b_skeleton": "runs/P0-Pulse-R2-BLUE/20261223-1518-p1-2-a3-b-skeleton/a3_b_skeleton.json",
    "b_skeleton_probes": "runs/P0-Pulse-R2-BLUE/20261223-1518-p1-2-a3-b-skeleton/skeleton_probes.json",
    "b_mesh_manifest": "runs/P0-Pulse-R2-BLUE/20261223-1625-p1-2-mesh-inputs/mesh_inputs_manifest.json",
    "b_mesh_probes": "runs/P0-Pulse-R2-BLUE/20261223-1625-p1-2-mesh-inputs/mesh_input_probes.json",
    "c_plan": "runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/stage_c_plan.json",
    "c_probes": "runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/stage_c_probes.json",
    "readiness": "runs/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/p1_readiness.json",
}
EXPECTED_PCB_SHA = "2e186399c2d2df3456c3bb820daac289cdf39eb3c32e5c9359c0058f2a280ab3"
EXPECTED_A2_SHA = "5e36f70bc666de8ed3e1ccfe5adc89310d4c20c9bc7d54ad3323dc0d770b90d9"
EXPECTED_CLOSURE_SHA = "51fdcafa59a0d33bc30b471bdc54e9791546ed0b6dc094f71c898d0df2cb7db5"
EXPECTED_PREFLIGHT_SHA = "63707777cfe7e85e4c726b0c8d714fea4f61076a38897d693f8067bb7e788aab"


def _mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


B_SKEL = _mod("gate_b_skeleton", STAGE_B1 / "a3_b_skeleton.py")
B_MESH = _mod("gate_b_mesh", STAGE_B2 / "mesh_input_generator.py")
C_PLAN = _mod("gate_c_plan", STAGE_C / "stage_c_plan.py")


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def p(base: Path, key: str) -> Path:
    return base / REL[key]


def _check(cond, cid, ok_text="", fail_text=""):
    return {"id": cid, "ok": bool(cond), "detail": ok_text if cond else fail_text}


def binding_chain(base: Path) -> dict:
    checks = []
    e = {k: sha(p(base, k)) if p(base, k).is_file() else None for k in REL}
    checks.append(_check(e["pcb"] == EXPECTED_PCB_SHA, "pcb_sha256",
                         EXPECTED_PCB_SHA, "PCB drifted from 0343af42..."))
    checks.append(_check(e["a2_geometry"] == EXPECTED_A2_SHA, "a2_geometry_sha256",
                         EXPECTED_A2_SHA, "A2 geometry drifted from 5e36f70b..."))
    a2 = load(p(base, "a2_geometry")) if p(base, "a2_geometry").is_file() else {}
    av = load(p(base, "a2_verdict")) if p(base, "a2_verdict").is_file() else {}
    sk = load(p(base, "b_skeleton")) if p(base, "b_skeleton").is_file() else {}
    mm = load(p(base, "b_mesh_manifest")) if p(base, "b_mesh_manifest").is_file() else {}
    cp = load(p(base, "c_plan")) if p(base, "c_plan").is_file() else {}
    checks.append(_check(a2.get("pcb_sha256") == EXPECTED_PCB_SHA and a2.get("pcb_sha_consistent") is True,
                         "a2_binds_pcb", "ok", "A2 geometry not bound to current PCB"))
    checks.append(_check((av.get("inputs") or {}).get("pcb_sha256") == EXPECTED_PCB_SHA,
                         "a2_verdict_binds_pcb", "ok", "A2 verdict not bound to current PCB"))
    mib = mm.get("input_bindings") or {}
    checks.append(_check(mib.get("pcb_sha256") == EXPECTED_PCB_SHA
                         and mib.get("a2_geometry_sha256") == EXPECTED_A2_SHA
                         and mib.get("a2_verdict_sha256") == e["a2_verdict"]
                         and mib.get("skeleton_sha256") == e["b_skeleton"],
                         "mesh_manifest_binds_chain", "ok", "mesh manifest binding stale"))
    cib = cp.get("input_bindings") or {}
    cfiles = cib.get("files_sha256") or {}
    checks.append(_check(cib.get("pcb_sha256") == EXPECTED_PCB_SHA
                         and cib.get("a2_geometry_sha256") == EXPECTED_A2_SHA
                         and cfiles.get("a2_verdict") == e["a2_verdict"]
                         and cfiles.get("skeleton") == e["b_skeleton"]
                         and cfiles.get("mesh_manifest") == e["b_mesh_manifest"],
                         "c_plan_binds_chain", "ok", "stage C plan binding stale"))
    sb = (sk.get("b_field_solve_skeleton") or {}).get("input_bindings") or {}
    checks.append(_check(sb.get("pcb_sha256") == EXPECTED_PCB_SHA
                         and sb.get("a2_geometry_sha256") == EXPECTED_A2_SHA
                         and sb.get("a2_verdict_sha256") == e["a2_verdict"],
                         "b_skeleton_binds_chain", "ok", "B skeleton binding stale"))
    return {"ok": all(c["ok"] for c in checks), "checks": checks, "sha256": e}


def stage_a_admission(base: Path) -> dict:
    av = load(p(base, "a2_verdict")) if p(base, "a2_verdict").is_file() else {}
    a2 = load(p(base, "a2_geometry")) if p(base, "a2_geometry").is_file() else {}
    pr = load(p(base, "a2_probes")) if p(base, "a2_probes").is_file() else {}
    a1 = av.get("a1_stackup_materials") or {}
    a3 = av.get("a3_excitation_boundaries") or {}
    a2r = av.get("a2_geometry_refinement") or {}
    checks = [
        _check(av.get("stage_a_closed") is True, "a_stage_closed", "ok",
               av.get("status", "missing verdict")),
        _check(a1.get("status") not in ("BLOCKED_EXTERNAL_INPUT", None, ""),
               "a1_materials_attested", str(a1.get("status")),
               "A1 board-fab capability original + attestation missing"),
        _check(a2r.get("status") == "DONE_REPLAYABLE"
               and a2.get("pcb_sha256") == EXPECTED_PCB_SHA
               and a2r.get("blue_length_mm_recomputed") == 14.142438,
               "a2_geometry_replayable", "14.142438 mm / 5 segments",
               "A2 geometry not replayable on current PCB"),
        _check((a3.get("filled_values") or 0) >= 3, "a3_sourced_values_filled",
               str(a3.get("filled_values")), "A3 sourced excitation/port/boundary values missing"),
        _check(pr.get("verdict") == "PASS" and pr.get("passed") == pr.get("total") == 6,
               "a_negative_probes_pass", "6/6",
               f"A2 probes {pr.get('passed')}/{pr.get('total')} {pr.get('verdict')}"),
    ]
    return {"ok": all(c["ok"] for c in checks), "status": av.get("status", "MISSING"),
            "checks": checks}


def stage_b_admission(base: Path, a2: dict, skel: dict) -> dict:
    checks = []
    # 直接调用底层网格输入契约校验器
    try:
        info = B_MESH.validate_inputs(a2, skel)
        checks.append(_check(True, "b_mesh_input_validator", "ok"))
    except Exception as e:
        info = {}
        checks.append(_check(False, "b_mesh_input_validator", "", str(e)))
    mm = load(p(base, "b_mesh_manifest")) if p(base, "b_mesh_manifest").is_file() else {}
    levels = mm.get("levels") or []
    mesh_ok = (len(levels) == 2
               and {lv.get("id") for lv in levels} == {"coarse", "fine"}
               and all((lv.get("elements_total") or 0) > 0
                       and sum(v.get("elmer_boundary_elements") or 0 for v in lv.get("views", [])) > 0
                       for lv in levels)
               and mm.get("field_solve_executed") is False)
    checks.append(_check(mesh_ok, "b_two_level_mesh_inputs",
                         "coarse/fine present with boundary elements", "two-level mesh inputs incomplete"))
    b = skel.get("b_field_solve_skeleton") or {}
    grid = b.get("grid_convergence_plan") or {}
    results = b.get("results") or []
    checks.append(_check(b.get("status") == "CLOSED_CONVERGED"
                         and grid.get("status") == "CONVERGED"
                         and len(results) >= 1,
                         "b_converged_solve_present", "converged",
                         f"B status={b.get('status')}, grid={grid.get('status')}, results={len(results)}"))
    val_reports = []
    for i, res in enumerate(results):
        rep = B_SKEL.validate_solve_result(res, skel, base)
        val_reports.append({"index": i, "ok": rep["ok"], "errors": rep["errors"]})
        checks.append(_check(rep["ok"], f"b_validate_solve_result_{i}", "ok", "; ".join(rep["errors"])))
    if not results:
        checks.append(_check(False, "b_validate_solve_result_called", "",
                             "no solve result -> validate_solve_result has no subject"))
    return {"ok": all(c["ok"] for c in checks), "status": b.get("status", "MISSING"),
            "checks": checks, "validator_reports": val_reports,
            "mesh_info": {k: info.get(k) for k in ("gnd_vias", "window") if k in info}}


def stage_c_admission(base: Path, plan: dict, c_inputs: dict | None = None) -> dict:
    checks = []
    try:
        C_PLAN.validate_inputs(c_inputs)
        checks.append(_check(True, "c_input_contract_validator", "ok"))
    except Exception as e:
        checks.append(_check(False, "c_input_contract_validator", "", str(e)))
    items = {c["id"]: c for c in plan.get("c_items", [])}
    c1 = items.get("C1_fab_assembly_dfm") or {}
    c2 = items.get("C2_prototype_measurement") or {}
    c3 = items.get("C3_emc_thermal") or {}
    mcc = c1.get("common_manufacturing_conditions") or {}
    checks.append(_check(plan.get("status") == "CLOSED_EXECUTED", "c_plan_closed", "",
                         plan.get("status", "MISSING")))
    checks.append(_check(bool(c1.get("dfm_report_sha256"))
                         and mcc.get("confirmed_by_board_fab") is True
                         and mcc.get("confirmed_by_assembly_fab") is True,
                         "c1_dfm_and_common_conditions", "", "DFM report or mutual manufacturing conditions missing"))
    pts = c2.get("measurement_points") or []
    checks.append(_check(len(pts) == 6 and all(
        q.get("measured_value") is not None and q.get("raw_data_files")
        for q in pts), "c2_all_measurement_points_recorded", "",
        "BLUE measurement points have no measured values / raw data"))
    pre = c3.get("prerequisites") or {}
    checks.append(_check(c3.get("execution_allowed") is True and all(pre.values()) and len(pre) == 5,
                         "c3_prerequisites_frozen", "", "EMC/thermal prerequisites not all frozen"))
    result_dir = base / STAGE_C.relative_to(ROOT) / "stage_c_results"
    res_files = sorted(result_dir.glob("*.json")) if result_dir.is_dir() else []
    val_reports = []
    for rf in res_files:
        rep = C_PLAN.validate_stage_c_result(load(rf), plan, base)
        val_reports.append({"file": rf.name, "ok": rep["ok"], "errors": rep["errors"]})
        checks.append(_check(rep["ok"], f"c_validate_result_{rf.stem}", "ok", "; ".join(rep["errors"])))
    if not res_files:
        checks.append(_check(False, "c_validate_result_called", "",
                             "no signed result package -> validate_stage_c_result has no subject"))
    return {"ok": all(c["ok"] for c in checks), "status": plan.get("status", "MISSING"),
            "checks": checks, "validator_reports": val_reports}


def hold_checks(base: Path) -> dict:
    pf = load(p(base, "preflight")) if p(base, "preflight").is_file() else {}
    e = sha(p(base, "closure")) if p(base, "closure").is_file() else None
    checks = [
        _check(e == EXPECTED_CLOSURE_SHA, "closure_sha_unchanged", "51fdcafa...", "contract SHA drifted"),
        _check(sha(p(base, "preflight")) == EXPECTED_PREFLIGHT_SHA,
               "preflight_sha_unchanged", "63707777...", "preflight.json drifted"),
        _check(pf.get("production_release") is False and pf.get("hardware_tested") is False,
               "production_hold_intact", "false/false", "production HOLD broken"),
        _check(all(c.get("effective_uf") is None for c in pf.get("capacitors", [])),
               "effective_uf_all_null", "null", "effective_uf filled without measurement"),
    ]
    return {"ok": all(c["ok"] for c in checks), "checks": checks}


def assess(base: Path = ROOT) -> dict:
    chain = binding_chain(base)
    a2 = load(p(base, "a2_geometry")) if p(base, "a2_geometry").is_file() else {}
    skel = load(p(base, "b_skeleton")) if p(base, "b_skeleton").is_file() else {}
    plan = load(p(base, "c_plan")) if p(base, "c_plan").is_file() else {}
    c_inputs = None
    if all((base / v.relative_to(ROOT)).is_file() for v in C_PLAN.INPUTS.values()):
        c_inputs = {k: base / v.relative_to(ROOT) for k, v in C_PLAN.INPUTS.items()}
    sa = stage_a_admission(base)
    sb = stage_b_admission(base, a2, skel)
    sc = stage_c_admission(base, plan, c_inputs)
    sh = hold_checks(base)
    admitted = chain["ok"] and sa["ok"] and sb["ok"] and sc["ok"] and sh["ok"]
    blocking = []
    for name, part in (("binding_chain", chain), ("stage_a", sa), ("stage_b", sb),
                       ("stage_c", sc), ("production_hold", sh)):
        for c in part["checks"]:
            if not c["ok"]:
                blocking.append({"stage": name, "id": c["id"], "reason": c["detail"]})
    return {
        "schema": "p1-2-stage-abc-gate-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "verdict": "ABC_ADMITTED_NOT_P1_3_RELEASE" if admitted else "ABC_NOT_ADMITTED",
        "stage_abc_admitted": admitted,
        "can_enter_p1_3": False,
        "scope": "P1-2 阶段 A/B/C 三阶段总准入检查；直接编排底层验收器，不替换也不放宽任何判据",
        "binding_chain": chain,
        "stage_a": sa, "stage_b": sb, "stage_c": sc, "production_hold": sh,
        "blocking_count": len(blocking),
        "blocking_items": blocking,
        "p1_3_entry_requires": [
            "A/B/C 三阶段全 admitted（本门禁）",
            "16 项 preflight_closure 判据全 closed（6 类责任方原件 + attestation）",
            "提交人改写 preflight.json 使 --r2 --require-ready 退出 0",
            "共同制造条件板厂/装配厂双方确认、材料授权与 SOURCES.md 澄清",
            "ranking_blockers 清零；B 组对照实验 waive 由用户明示",
        ],
        "cannot_prove": [
            "BLUE 回流已证实或证伪", "可投板 / 生产放行", "分差与排名", "组织意义独立复核已替代责任方原件",
        ],
    }


def _mirror(base: Path, t: Path, keys=REL) -> dict:
    """把必要输入镜像到临时目录，保持相对路径结构，返回映射供注入校验器。

    同时补齐底层校验器 INPUTS 声明的全部相对路径，保证隔离副本不回落到真实工作区。
    """
    all_rel = dict(keys)
    for mod in (B_SKEL, C_PLAN):
        for k, v in mod.INPUTS.items():
            all_rel.setdefault(f"{mod.__name__}:{k}", v.relative_to(ROOT).as_posix())
    for k, rel in all_rel.items():
        src = base / rel
        if src.is_file():
            dst = t / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
    return {k: t / rel for k, rel in all_rel.items()}


def self_test() -> dict:
    cases = []

    def add(cid, ok, detail=""):
        cases.append({"id": cid, "status": "PASS" if ok else "FAIL", "detail": detail})

    r = assess()
    add("current_state_not_admitted", not r["stage_abc_admitted"]
        and r["verdict"] == "ABC_NOT_ADMITTED" and r["can_enter_p1_3"] is False)
    add("current_binding_chain_intact", r["binding_chain"]["ok"],
        str([c["id"] for c in r["binding_chain"]["checks"] if not c["ok"]]))
    add("current_three_stages_individually_blocked",
        not r["stage_a"]["ok"] and not r["stage_b"]["ok"] and not r["stage_c"]["ok"])
    add("production_hold_intact", r["production_hold"]["ok"])
    add("underlying_validators_imported", all(
        callable(getattr(m, fn, None)) for m, fn in (
            (B_SKEL, "validate_solve_result"), (B_MESH, "validate_inputs"),
            (C_PLAN, "validate_inputs"), (C_PLAN, "validate_stage_c_result"))))

    # 直接调用底层验收器，实证其检出能力（成果文件只在系统临时目录）
    real_skel = load(p(ROOT, "b_skeleton"))
    real_plan = load(p(ROOT, "c_plan"))
    with tempfile.TemporaryDirectory(prefix="stage_abc_validator_probe_") as vd:
        v = Path(vd)
        ok_b = B_SKEL._ok_result(v, "synthetic_b")
        bad_b = json.loads(json.dumps(ok_b))
        bad_b["levels"] = bad_b["levels"][:1]
        add("b_validator_rejects_single_level_mesh",
            not B_SKEL.validate_solve_result(bad_b, real_skel, ROOT)["ok"])
        add("b_validator_rejects_unclosed_a1_a3",
            not B_SKEL.validate_solve_result(ok_b, real_skel, ROOT)["ok"])
        orig = v / "orig.pdf"
        orig.write_bytes(b"SYNTHETIC PROBE ONLY")
        raw = v / "raw.csv"
        raw.write_text("t,v\n0,0\n", encoding="utf-8")
        good_c = {
            "schema": C_PLAN.RESULT_SCHEMA, "pcb_sha256": EXPECTED_PCB_SHA,
            "plan_sha256": sha(STAGE_C / "stage_c_plan.json"),
            "item_id": "C2_prototype_measurement", "owner": "Isolated Probe",
            "original_file": orig.name, "original_sha256": sha(orig),
            "attestation": {"original_file": orig.name, "signer": "Isolated Probe",
                            "date": "2026-12-23", "original_sha256": sha(orig)},
            "no_simulation_as_measurement": True,
            "raw_data_files": [{"path": raw.name, "sha256": sha(raw)}],
            "source_of_truth": "signed_original",
            "instrument_settings": {"model": "isolated-probe"},
        }
        add("c_validator_accepts_complete_isolated_result",
            C_PLAN.validate_stage_c_result(good_c, real_plan, v)["ok"])
        bad_c = dict(good_c, attestation={})
        add("c_validator_rejects_missing_attestation",
            not C_PLAN.validate_stage_c_result(bad_c, real_plan, v)["ok"])
        bad_c = dict(good_c, source_of_truth="field_solve")
        add("c_validator_rejects_field_solve_as_measurement",
            not C_PLAN.validate_stage_c_result(bad_c, real_plan, v)["ok"])

    with tempfile.TemporaryDirectory(prefix="stage_abc_gate_probe_") as td:
        t = Path(td)

        # 负例 1：镜像后篡改 PCB
        pcb_t = _mirror(ROOT, t / "pcb_tamper")["pcb"]
        pcb_t.write_bytes(pcb_t.read_bytes() + b"\nPROBE")
        r1 = assess(t / "pcb_tamper")
        add("reject_pcb_tamper", not r1["stage_abc_admitted"]
            and any(c["id"] == "pcb_sha256" and not c["ok"] for c in r1["binding_chain"]["checks"]))

        # 负例 2：篡改 A2 几何，验证底层 validate_inputs 真实拒绝
        t2 = t / "a2_tamper"
        m2 = _mirror(ROOT, t2)
        a2 = json.loads(m2["a2_geometry"].read_text(encoding="utf-8"))
        a2["blue"]["segment_count"] = 4
        m2["a2_geometry"].write_text(json.dumps(a2), encoding="utf-8")
        r2 = assess(t2)
        add("reject_a2_geometry_tamper", not r2["stage_abc_admitted"]
            and any(c["id"] == "b_mesh_input_validator" and not c["ok"] for c in r2["stage_b"]["checks"])
            and any(c["id"] == "c_input_contract_validator" and not c["ok"] for c in r2["stage_c"]["checks"]))

        # 负例 3：伪造 A 阶段 stage_a_closed=true，A1/A3 仍空不得放行
        t3 = t / "fake_a_closed"
        m3 = _mirror(ROOT, t3)
        av = json.loads(m3["a2_verdict"].read_text(encoding="utf-8"))
        av["stage_a_closed"] = True
        m3["a2_verdict"].write_text(json.dumps(av), encoding="utf-8")
        sk3 = json.loads(m3["b_skeleton"].read_text(encoding="utf-8"))
        sk3["b_field_solve_skeleton"]["input_bindings"]["a2_verdict_sha256"] = sha(m3["a2_verdict"])
        m3["b_skeleton"].write_text(json.dumps(sk3), encoding="utf-8")
        mm3 = json.loads(m3["b_mesh_manifest"].read_text(encoding="utf-8"))
        mm3["input_bindings"]["a2_verdict_sha256"] = sha(m3["a2_verdict"])
        mm3["input_bindings"]["skeleton_sha256"] = sha(m3["b_skeleton"])
        m3["b_mesh_manifest"].write_text(json.dumps(mm3), encoding="utf-8")
        cp3 = json.loads(m3["c_plan"].read_text(encoding="utf-8"))
        cp3["input_bindings"]["files_sha256"]["a2_verdict"] = sha(m3["a2_verdict"])
        cp3["input_bindings"]["files_sha256"]["skeleton"] = sha(m3["b_skeleton"])
        cp3["input_bindings"]["files_sha256"]["mesh_manifest"] = sha(m3["b_mesh_manifest"])
        m3["c_plan"].write_text(json.dumps(cp3), encoding="utf-8")
        r3 = assess(t3)
        add("reject_fake_a_closed_without_a1_a3", not r3["stage_a"]["ok"]
            and any(c["id"] == "a1_materials_attested" and not c["ok"] for c in r3["stage_a"]["checks"]),
            str([c["id"] for c in r3["stage_a"]["checks"] if not c["ok"]]))

        # 负例 4：伪造 B 结果（A1/A3 未关，validate_solve_result 必拒）
        t4 = t / "fake_b_result"
        m4 = _mirror(ROOT, t4)
        sk4 = json.loads(m4["b_skeleton"].read_text(encoding="utf-8"))
        fake = B_SKEL._ok_result(t4, "synthetic_b")
        fake["field_solve_executed"] = True
        sk4["b_field_solve_skeleton"]["status"] = "CLOSED_CONVERGED"
        sk4["b_field_solve_skeleton"]["grid_convergence_plan"]["status"] = "CONVERGED"
        sk4["b_field_solve_skeleton"]["results"] = [fake]
        m4["b_skeleton"].write_text(json.dumps(sk4), encoding="utf-8")
        r4 = assess(t4)
        add("reject_fake_b_solve_result", not r4["stage_b"]["ok"]
            and any(c["id"] == "b_validate_solve_result_0" and not c["ok"]
                    for c in r4["stage_b"]["checks"]),
            str([c["id"] for c in r4["stage_b"]["checks"] if not c["ok"]]))

        # 负例 5：伪造 C 计划状态 + 无 attestation 的成果包
        t5 = t / "fake_c_result"
        m5 = _mirror(ROOT, t5)
        cp5 = json.loads(m5["c_plan"].read_text(encoding="utf-8"))
        cp5["status"] = "CLOSED_EXECUTED"
        m5["c_plan"].write_text(json.dumps(cp5), encoding="utf-8")
        rd = t5 / "runs/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/stage_c_results"
        rd.mkdir(parents=True, exist_ok=True)
        (rd / "fake.json").write_text(json.dumps({
            "schema": C_PLAN.RESULT_SCHEMA, "pcb_sha256": EXPECTED_PCB_SHA,
            "item_id": "C2_prototype_measurement", "source_of_truth": "field_solve",
        }), encoding="utf-8")
        r5 = assess(t5)
        add("reject_fake_c_result_package", not r5["stage_c"]["ok"]
            and any(c["id"] == "c_validate_result_fake" and not c["ok"] for c in r5["stage_c"]["checks"]),
            str([c["id"] for c in r5["stage_c"]["checks"] if not c["ok"]]))

        # 负例 6：篡改 preflight 生产状态
        t6 = t / "preflight_tamper"
        m6 = _mirror(ROOT, t6)
        pf6 = json.loads(m6["preflight"].read_text(encoding="utf-8"))
        pf6["production_release"] = True
        m6["preflight"].write_text(json.dumps(pf6), encoding="utf-8")
        r6 = assess(t6)
        add("reject_production_release_flip", not r6["production_hold"]["ok"]
            and any(c["id"] == "production_hold_intact" and not c["ok"]
                    for c in r6["production_hold"]["checks"]))

        # 负例 7：篡改契约字节
        t7 = t / "closure_tamper"
        m7 = _mirror(ROOT, t7)
        m7["closure"].write_bytes(m7["closure"].read_bytes() + b"\nPROBE")
        r7 = assess(t7)
        add("reject_contract_sha_drift", not r7["production_hold"]["ok"]
            and any(c["id"] == "closure_sha_unchanged" and not c["ok"]
                    for c in r7["production_hold"]["checks"]))

    return {
        "verdict": "PASS" if all(c["status"] == "PASS" for c in cases) else "FAIL",
        "total": len(cases), "passed": sum(1 for c in cases if c["status"] == "PASS"),
        "cases": cases,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--out", default=str(HERE / "p1_2_stage_gate.json"))
    args = ap.parse_args()
    if args.self_test:
        rep = self_test()
        (HERE / "gate_probes.json").write_text(
            json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("stage ABC gate probes:", rep["verdict"], f"{rep['passed']}/{rep['total']}")
        for c in rep["cases"]:
            if c["status"] == "FAIL":
                print("  FAIL:", c["id"], c["detail"])
        return 0 if rep["verdict"] == "PASS" else 1
    out = assess()
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("stage ABC gate:", out["verdict"], "| stage_abc_admitted=", out["stage_abc_admitted"],
          "| can_enter_p1_3=", out["can_enter_p1_3"], "| blocking=", out["blocking_count"])
    for k in ("binding_chain", "stage_a", "stage_b", "stage_c", "production_hold"):
        print(" ", k, "ok=", out[k]["ok"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
