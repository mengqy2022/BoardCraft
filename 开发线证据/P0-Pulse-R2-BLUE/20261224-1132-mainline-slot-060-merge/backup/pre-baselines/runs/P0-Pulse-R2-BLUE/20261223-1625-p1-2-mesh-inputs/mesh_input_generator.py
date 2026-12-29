#!/usr/bin/env python3
"""P1-2 阶段 B 离线前置：BLUE 近端几何 -> gmsh 两档网格 + Elmer 输入模板 + 自检。

严格边界（不可突破）：
- 几何坐标只取自 A2 实测阶段 A 结果（绑定 pcb 0343af42...），不臆造铜形；
- 不填 A1 层叠/Dk/Df/铜厚、不填 A3 激励/端口/边界数值；
- 网格尺寸为明示的数值方法参数（coarse / fine），不是物理输入；
- 生成 .sif 模板不含任何 Equation / Solver / Material / 激励数值，不能直接求解；
- 本脚本只产出网格与输入契约并做质量/格式自检，不调用 ElmerSolver，不产生场量，
  不做 proven_return_for_blue 声明，不修改契约 / preflight.json / PCB。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE.parent
ROOT = RUNS.parent.parent
WORKSPACE = ROOT.parent

A2_GEOMETRY = RUNS / "20261223-0920-p1-2-stage-a" / "stage_a_geometry.json"
A2_VERDICT = RUNS / "20261223-0920-p1-2-stage-a" / "verdict.json"
SKELETON = RUNS / "20261223-1518-p1-2-a3-b-skeleton" / "a3_b_skeleton.json"

EXPECTED_PCB_SHA = "2e186399c2d2df3456c3bb820daac289cdf39eb3c32e5c9359c0058f2a280ab3"
EXPECTED_A2_SHA = "5e36f70bc666de8ed3e1ccfe5adc89310d4c20c9bc7d54ad3323dc0d770b90d9"
MANIFEST_SCHEMA = "p1-2-mesh-inputs-v1"

GMSH = Path("D:/software/FreeCAD 1.1/bin/gmsh.exe")
ELMERGRID = Path("D:/workplace/workplace_Embedded/.toolchain/elmer/install/bin/ElmerGrid.exe")
MIL_TO_MM = 0.0254
DEFAULT_COARSE_MM = 0.254   # 10 mil，与 BLUE 线宽同量级
DEFAULT_FINE_MM = 0.127     # 5 mil，2 倍加密

# 禁止出现在 .sif 模板中的物理/求解关键字（防止未授权直接求解）
FORBIDDEN_SIF = re.compile(
    r"^\s*(Equation|Solver|Material|Body\s*Force|Body|Boundary\s*Condition|Initial\s*Condition)\s*(\d|\()",
    re.IGNORECASE | re.MULTILINE,
)


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def fmt(v: float) -> str:
    return f"{v:.9f}".rstrip("0").rstrip(".") if v else "0"


class InputError(Exception):
    pass


def validate_inputs(a2: dict, skeleton: dict, *, ack_grounding: bool = True,
                    coarse_mm: float = DEFAULT_COARSE_MM,
                    fine_mm: float = DEFAULT_FINE_MM) -> dict:
    """在生成任何文件前做全部输入契约校验，任一不满足即拒绝。"""
    if a2.get("pcb_sha256") != EXPECTED_PCB_SHA or a2.get("pcb_sha_consistent") is not True:
        raise InputError("A2 geometry not bound to expected PCB 0343af42...")
    if not ack_grounding:
        raise InputError("grounding policy must be acknowledged")
    for name, v in (("coarse_mm", coarse_mm), ("fine_mm", fine_mm)):
        if not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0:
            raise InputError(f"{name} must be finite positive")
    if coarse_mm <= fine_mm:
        raise InputError("coarse mesh size must be strictly greater than fine mesh size")

    gp = (skeleton.get("a3_excitation_and_boundaries", {}).get("design_grounding_policy")
          or skeleton.get("design_grounding_policy") or {})
    if ("GND 不需要刻意使用过孔去连接" not in gp.get("statement_1", "")
            or "顶层和底层铺铜都设为 GND" not in gp.get("statement_2", "")
            or gp.get("usable_as_model_assumption") is not True):
        raise InputError("model assumption grounding policy not registered in skeleton")
    b = skeleton["b_field_solve_skeleton"]
    if b["input_bindings"]["pcb_sha256"] != EXPECTED_PCB_SHA:
        raise InputError("skeleton PCB binding mismatch")
    if b["input_bindings"]["a1_stackup_materials"]["status"] != "BLOCKED_EXTERNAL_INPUT":
        raise InputError("unexpected A1 status; refuse to guess material values")
    if b["input_bindings"]["a3_excitation_and_boundaries"]["filled_values"] != 0:
        raise InputError("unexpected A3 values; this offline generator must not consume excitation values")
    a3 = a2["a3_excitation_and_boundaries"]
    if any(it.get("value") is not None for it in a3["items"]):
        raise InputError("A2 A3 items unexpectedly filled")

    blue = a2["blue"]
    if blue["segment_count"] != 5 or len(blue["segments"]) != 5:
        raise InputError("expected 5 BLUE segments")
    if blue["via_count"] != 2 or len(blue["vias"]) != 2:
        raise InputError("expected 2 BLUE vias")
    if abs(blue["total_length_mm"] - 14.142438) > 1e-6:
        raise InputError("BLUE total length drift")

    bounds = a2["near_region"]["bounds_mil"]
    if len(bounds) != 4 or bounds[2] <= bounds[0] or bounds[3] <= bounds[1]:
        raise InputError("invalid near_region bounds")
    for seg in blue["segments"]:
        for pt in (seg["start"], seg["end"]):
            if not (bounds[0] <= pt[0] <= bounds[2] and bounds[1] <= pt[1] <= bounds[3]):
                raise InputError("BLUE segment outside near_region window")
    for via in a2["adjacent_vias"]:
        c = via["center"]
        if not (bounds[0] <= c[0] <= bounds[2] and bounds[1] <= c[1] <= bounds[3]):
            raise InputError("adjacent via outside near_region window")

    gnd = [v for v in a2["adjacent_vias"] if v.get("is_ground") is True]
    if len(gnd) != 3:
        raise InputError("expected 3 adjacent GND stitching vias")
    if min(v["distance_to_blue_copper_mil"] for v in gnd) != 74.0:
        raise InputError("nearest GND stitching via drift")
    return {
        "bounds_mil": bounds,
        "origin_mil": [(bounds[0] + bounds[2]) / 2, (bounds[1] + bounds[3]) / 2],
        "gnd_vias": gnd,
        "near_radius_mil": a2["near_region"]["radius_mil"],
        "reference_plane_total_gap_mm": a2["reference_plane_gaps"]["total_gap_length_mm"],
        "lowest_covered_ratio": min(s["covered_ratio"] for s in a2["reference_plane_gaps"]["segments"]),
    }


def xy_mm(pt, origin):
    return ((pt[0] - origin[0]) * MIL_TO_MM, (pt[1] - origin[1]) * MIL_TO_MM)


def build_geo(a2: dict, info: dict, layer_id: int, mesh_mm: float) -> str:
    """生成单层 2D 视图的 gmsh 几何脚本；只含 A2 实测几何 + 方法网格尺寸。"""
    bounds, origin = info["bounds_mil"], info["origin_mil"]
    w = (bounds[2] - bounds[0]) * MIL_TO_MM
    h = (bounds[3] - bounds[1]) * MIL_TO_MM
    ox, oy = xy_mm([bounds[0], bounds[1]], origin)
    lines = [
        "// P1-2 BLUE near-region single-layer 2D view (A2-derived geometry only)",
        "// NO A1 stackup/Dk/Df/copper thickness; NO A3 excitation/port/boundary values",
        "// Grounding policy: L1/L2 dual GND pours + stitching vias; no dedicated BLUE return via",
        "// field solve NOT executed; mesh & format self-check only",
        'SetFactory("OpenCASCADE");',
        f"Mesh.CharacteristicLengthMin = {fmt(mesh_mm)};",
        f"Mesh.CharacteristicLengthMax = {fmt(mesh_mm)};",
        "Mesh.Algorithm = 6;",
        "Mesh.ElementOrder = 1;",
    ]
    # 显式标签从 1000 起，避开 OpenCASCADE 自动分配的 1..N 点/线/面标签
    tag = 1000

    def nt():
        nonlocal tag
        t = tag
        tag += 1
        return t

    point_ids = {}

    def pid(x, y):
        key = (round(x, 9), round(y, 9))
        if key not in point_ids:
            t = nt()
            point_ids[key] = t
            lines.append(f"Point({t}) = {{{fmt(x)}, {fmt(y)}, 0, {fmt(mesh_mm)}}};")
        return point_ids[key]

    def rect_surface(corners):
        p = [pid(x, y) for x, y in corners]
        el = [nt() for _ in range(4)]
        for i in range(4):
            lines.append(f"Line({el[i]}) = {{{p[i]}, {p[(i + 1) % 4]}}};")
        ll = nt()
        lines.append(f"Line Loop({ll}) = {{{', '.join(str(e) for e in el)}}};")
        sf = nt()
        lines.append(f"Plane Surface({sf}) = {{{ll}}};")
        return sf, el

    wsf, wedges = rect_surface([(ox, oy), (ox + w, oy), (ox + w, oy + h), (ox, oy + h)])
    lines.append(f'Physical Curve("WINDOW_BOUNDARY_L{layer_id}") = {{{", ".join(str(e) for e in wedges)}}};')
    lines.append(f'Physical Surface("WINDOW_VIEW_L{layer_id}") = {{{wsf}}};')

    for seg in a2["blue"]["segments"]:
        if seg["layerId"] != layer_id:
            continue
        (x1, y1), (x2, y2) = xy_mm(seg["start"], origin), xy_mm(seg["end"], origin)
        ang = math.atan2(y2 - y1, x2 - x1)
        width = seg["width_mil"] * MIL_TO_MM
        nx, ny = -math.sin(ang) * width / 2, math.cos(ang) * width / 2
        corners = [(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                   (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)]
        sf, _ = rect_surface(corners)
        lines.append(f'Physical Surface("BLUE_L{layer_id}_{seg["id"]}") = {{{sf}}};')

    for via in a2["blue"]["vias"]:
        cx, cy = xy_mm(via["center"], origin)
        r = via["viaDiameter_mil"] * MIL_TO_MM / 2
        t = nt()
        lines.append(f"Disk({t}) = {{{fmt(cx)}, {fmt(cy)}, 0, {fmt(r)}}};")
        lines.append(f'Physical Surface("BLUE_VIA_PAD_L{layer_id}_{via["id"]}") = {{{t}}};')
        rh = via["holeDiameter_mil"] * MIL_TO_MM / 2
        t = nt()
        lines.append(f"Disk({t}) = {{{fmt(cx)}, {fmt(cy)}, 0, {fmt(rh)}}};")
        lines.append(f'Physical Surface("BLUE_VIA_HOLE_L{layer_id}_{via["id"]}") = {{{t}}};')

    for via in info["gnd_vias"]:
        cx, cy = xy_mm(via["center"], origin)
        r = via["viaDiameter_mil"] * MIL_TO_MM / 2
        t = nt()
        lines.append(f"Disk({t}) = {{{fmt(cx)}, {fmt(cy)}, 0, {fmt(r)}}};")
        lines.append(f'Physical Surface("GND_STITCH_VIA_L{layer_id}_{via["id"]}") = {{{t}}};')
        rh = via["holeDiameter_mil"] * MIL_TO_MM / 2
        t = nt()
        lines.append(f"Disk({t}) = {{{fmt(cx)}, {fmt(cy)}, 0, {fmt(rh)}}};")
        lines.append(f'Physical Surface("GND_STITCH_HOLE_L{layer_id}_{via["id"]}") = {{{t}}};')
    return "\n".join(lines) + "\n"


def build_sif_template() -> str:
    """仅含头与显式待填占位，严禁包含物理/求解数值，防止未授权直接求解。"""
    return "\n".join([
        "! P1-2 BLUE near-region ElmerSolver input template (OFFLINE PLACEHOLDER ONLY)",
        "! NOT executable: A1 material stackup and A3 excitation/port/boundary values are pending.",
        "! Do NOT fill from assumptions; only from attested originals + sourced values.",
        "Header",
        '  CHECK KEYWORDS "Warn"',
        '  Mesh DB "." "mesh"',
        '  Include Path ""',
        '  Results Directory ""',
        "End",
        "",
        "! PENDING_A1: Material / Dk / Df / copper thickness / solder mask from board-fab original + attestation",
        "! PENDING_A3-1: excitation waveform / frequency / rise time (sourced values)",
        "! PENDING_A3-2: port definition (U2.30 source, R8.1 load, reference ground)",
        "! PENDING_A3-3: boundary conditions and solver domain (sourced values)",
        "! PENDING_A3-4: solver version lock, mesh settings and explicit convergence tolerances",
        "! PENDING_GROUNDING_POLICY: L1/L2 dual GND pours + stitching vias, no dedicated BLUE return via",
        "",
    ]) + "\n"


def parse_gmsh_log(log: str) -> dict:
    m = re.search(r"(\d+)\s+nodes\s+(\d+)\s+elements", log)
    return {"nodes": int(m.group(1)), "elements": int(m.group(2))} if m else {"nodes": None, "elements": None}


def parse_elmer_header(path: Path) -> dict:
    parts = path.read_text(encoding="utf-8", errors="replace").strip().splitlines()[0].split()
    return {"nodes": int(parts[0]), "elements": int(parts[1]), "boundary_elements": int(parts[2])}


def run_cmd(cmd: list[str]) -> tuple[int, str]:
    p = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    return p.returncode, (p.stdout or "") + "\n" + (p.stderr or "")


def generate(out_dir: Path, a2: dict, skeleton: dict, *, coarse_mm: float, fine_mm: float,
             tools: dict | None = None) -> dict:
    info = validate_inputs(a2, skeleton, coarse_mm=coarse_mm, fine_mm=fine_mm)
    gmsh = tools["gmsh"] if tools else GMSH
    elmergrid = tools["elmergrid"] if tools else ELMERGRID
    if not Path(gmsh).is_file() or not Path(elmergrid).is_file():
        raise InputError("gmsh or ElmerGrid executable missing")

    out_dir.mkdir(parents=True, exist_ok=True)
    levels = []
    for level, mesh_mm in (("coarse", coarse_mm), ("fine", fine_mm)):
        lvl_dir = out_dir / "meshes" / level
        lvl_dir.mkdir(parents=True, exist_ok=True)
        views = []
        for layer_id in (1, 2):
            stem = f"view_L{layer_id}"
            geo = lvl_dir / f"{stem}.geo"
            msh = lvl_dir / f"{stem}.msh"
            log = lvl_dir / f"{stem}_gmsh.log"
            elmer_dir = lvl_dir / f"elmer_{stem}"
            geo.write_text(build_geo(a2, info, layer_id, mesh_mm), encoding="utf-8")
            rc, glog = run_cmd([str(gmsh), "-2", "-format", "msh2", "-o", str(msh), str(geo)])
            log.write_text(glog, encoding="utf-8")
            if rc != 0 or not msh.is_file():
                raise InputError(f"gmsh failed on {level}/{stem}: rc={rc}")
            ql = parse_gmsh_log(glog)
            if not ql["elements"] or ql["elements"] <= 0:
                raise InputError(f"gmsh produced no elements on {level}/{stem}")
            elmer_dir.mkdir(parents=True, exist_ok=True)
            elog_path = lvl_dir / f"{stem}_elmergrid.log"
            erc, elog = run_cmd([str(elmergrid), "14", "2", str(msh), "-out", str(elmer_dir)])
            elog_path.write_text(elog, encoding="utf-8")
            hdr = elmer_dir / "mesh.header"
            if erc != 0 or not hdr.is_file():
                raise InputError(f"ElmerGrid failed on {level}/{stem}: rc={erc}")
            eh = parse_elmer_header(hdr)
            if eh["nodes"] != ql["nodes"] or eh["elements"] <= 0:
                raise InputError(f"ElmerGrid mesh header mismatch on {level}/{stem}")
            if eh["boundary_elements"] <= 0:
                raise InputError(f"ElmerGrid produced no boundary elements on {level}/{stem}")
            views.append({
                "layer": layer_id, "geo": geo.name, "msh": msh.name,
                "geo_sha256": sha(geo), "msh_sha256": sha(msh),
                "gmsh_log": log.name, "gmsh_log_sha256": sha(log),
                "elmergrid_log": elog_path.name, "elmergrid_log_sha256": sha(elog_path),
                "elmer_mesh_dir": elmer_dir.name,
                "mesh_header_sha256": sha(hdr),
                "gmsh_nodes": ql["nodes"], "gmsh_elements": ql["elements"],
                "elmer_nodes": eh["nodes"], "elmer_elements": eh["elements"],
                "elmer_boundary_elements": eh["boundary_elements"],
            })
        levels.append({
            "id": level, "mesh_size_mm": mesh_mm,
            "nodes_total": sum(v["gmsh_nodes"] for v in views),
            "elements_total": sum(v["gmsh_elements"] for v in views),
            "views": views,
        })

    if levels[1]["elements_total"] <= levels[0]["elements_total"]:
        raise InputError("fine mesh is not denser than coarse mesh")

    tpl = out_dir / "case_template.sif"
    tpl.write_text(build_sif_template(), encoding="utf-8")
    if FORBIDDEN_SIF.search(tpl.read_text(encoding="utf-8")):
        raise InputError("sif template contains forbidden executable physics block")

    def gmsh_version() -> str:
        rc, out = run_cmd([str(gmsh), "--version"])
        return (out.strip().splitlines() or ["unknown"])[0]

    def elmergrid_version() -> str:
        rc, out = run_cmd([str(elmergrid)])
        for line in out.splitlines():
            if line.startswith("Version:"):
                return line.strip()
        return "unknown"

    manifest = {
        "schema": MANIFEST_SCHEMA,
        "status": "INPUTS_AND_MESH_READY_NOT_FIELD_SOLVED",
        "scope": "P1-2 stage B offline preprocessing only",
        "field_solve_executed": False,
        "proven_return_for_blue": False,
        "a3_4_solver_version_locked": False,
        "a1_pending": True,
        "a3_pending": True,
        "grounding_policy_acknowledged": True,
        "future_result_validator": "runs/P0-Pulse-R2-BLUE/20261223-1518-p1-2-a3-b-skeleton/a3_b_skeleton.py::validate_solve_result",
        "input_bindings": {
            "pcb_sha256": EXPECTED_PCB_SHA,
            "a2_geometry_sha256": sha(A2_GEOMETRY),
            "a2_verdict_sha256": sha(A2_VERDICT),
            "skeleton_sha256": sha(SKELETON),
            "generator_sha256": sha(Path(__file__).resolve()),
        },
        "a2_anchors": {
            "blue_segments": 5, "blue_vias": 2, "blue_total_length_mm": 14.142438,
            "near_radius_mil": info["near_radius_mil"],
            "window_bounds_mil": info["bounds_mil"],
            "window_origin_mil": info["origin_mil"],
            "adjacent_gnd_stitching_vias": len(info["gnd_vias"]),
            "nearest_gnd_via_mil": 74.0,
            "reference_plane_total_gap_mm": info["reference_plane_total_gap_mm"],
            "lowest_covered_ratio": info["lowest_covered_ratio"],
        },
        "tools": {
            "gmsh": str(gmsh), "gmsh_version": gmsh_version(),
            "elmergrid": str(elmergrid), "elmergrid_version": elmergrid_version(),
            "elmer_solver": str(ELMERGRID.parent / "ElmerSolver.exe"),
            "elmer_solver_invoked": False,
        },
        "mesh_method_parameters": {
            "note": "数值方法参数，非 A1/A3 物理输入",
            "coarse_mm": coarse_mm, "fine_mm": fine_mm,
            "refinement_ratio": coarse_mm / fine_mm,
            "model": "单层 2D 视图（L1/L2 各一份）；不含 A1 层叠厚度，3D 层叠网格须待 A1 原件",
            "pour_outline_approximation": "窗口域仅作几何计算窗口，非实测 GND 铺铜多边形轮廓",
        },
        "sif_template": {"path": "case_template.sif", "sha256": sha(tpl), "executable": False},
        "levels": levels,
        "self_checks": {
            "two_distinct_mesh_levels": True,
            "fine_denser_than_coarse": True,
            "gmsh_elmergrid_node_count_match": all(
                v["gmsh_nodes"] == v["elmer_nodes"] for lv in levels for v in lv["views"]),
            "sif_has_no_physics_values": True,
            "geo_has_no_a1_a3_values": True,
        },
        "cannot_prove": [
            "场分布 / 回流阻抗 / 电流密度 / 回流路径数值",
            "BLUE 回流是否被证明或证伪",
            "可投板 / 可排名 / 分差 / 生产放行",
        ],
    }
    (out_dir / "mesh_inputs_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def self_test() -> dict:
    a2, skeleton = load(A2_GEOMETRY), load(SKELETON)
    cases = []

    def add(name, ok, detail=""):
        cases.append({"id": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    add("baseline_inputs_valid", _no_error(lambda: validate_inputs(a2, skeleton)))
    add("pcb_sha_mismatch_rejected", _rejects(lambda: validate_inputs({**a2, "pcb_sha256": "0" * 64}, skeleton)))
    add("a2_consistency_false_rejected", _rejects(lambda: validate_inputs({**a2, "pcb_sha_consistent": False}, skeleton)))
    add("blue_segment_drift_rejected", _rejects(lambda: validate_inputs(
        {**a2, "blue": {**a2["blue"], "segments": a2["blue"]["segments"][:-1], "segment_count": 4}}, skeleton)))
    add("grounding_not_acknowledged_rejected", _rejects(
        lambda: validate_inputs(a2, skeleton, ack_grounding=False)))
    add("non_positive_mesh_size_rejected", _rejects(
        lambda: validate_inputs(a2, skeleton, coarse_mm=0)))
    add("coarse_not_coarser_rejected", _rejects(
        lambda: validate_inputs(a2, skeleton, coarse_mm=0.1, fine_mm=0.2)))
    bad = json.loads(json.dumps(a2))
    bad["blue"]["segments"][0]["end"] = [9999, 9999]
    add("out_of_window_coordinate_rejected", _rejects(lambda: validate_inputs(bad, skeleton)))
    bad2 = json.loads(json.dumps(skeleton))
    bad2["a3_excitation_and_boundaries"]["design_grounding_policy"]["usable_as_model_assumption"] = False
    add("skeleton_grounding_policy_missing_rejected", _rejects(
        lambda: validate_inputs(a2, bad2)))
    bad3 = json.loads(json.dumps(skeleton))
    bad3["b_field_solve_skeleton"]["input_bindings"]["a3_excitation_and_boundaries"]["filled_values"] = 3
    add("skeleton_a3_filled_rejected", _rejects(lambda: validate_inputs(a2, bad3)))
    add("sif_template_has_no_physics", not FORBIDDEN_SIF.search(build_sif_template()))
    geo = build_geo(a2, validate_inputs(a2, skeleton), 1, DEFAULT_COARSE_MM)
    geo_code = "\n".join(l for l in geo.splitlines() if not l.strip().startswith("//"))
    add("geo_has_no_a1_a3_forbidden_tokens",
        not any(t in geo_code for t in ("Dk", "Df", "GHz", "MHz", "rise_time", "VX", "capacitance")))
    add("geo_declares_no_field_solve", "field solve NOT executed" in geo)

    with tempfile.TemporaryDirectory(prefix="mesh_inputs_probe_") as td:
        t = Path(td)
        try:
            # 实证：.sif 模板不能直接跑出场量（ElmerSolver 必拒且无结果文件）
            solver = ELMERGRID.parent / "ElmerSolver.exe"
            if solver.is_file():
                st = t / "sif_refuse"
                st.mkdir()
                (st / "case_template.sif").write_text(build_sif_template(), encoding="utf-8")
                (st / "ELMERSOLVER_STARTINFO").write_text("case_template.sif\n", encoding="utf-8")
                import os
                env = dict(os.environ)
                env["ELMER_HOME"] = str(ELMERGRID.parent.parent)
                env["ELMER_LIB"] = str(ELMERGRID.parent.parent / "share/elmersolver/lib")
                pr = subprocess.run([str(solver)], cwd=str(st), capture_output=True, text=True,
                                    errors="replace", env=env)
                out = (pr.stdout or "") + (pr.stderr or "")
                add("sif_template_refuses_solve", pr.returncode != 0
                    and "There are no Solvers in the system!" in out
                    and sorted(x.name for x in st.iterdir()) == ["ELMERSOLVER_STARTINFO", "case_template.sif"])
            else:
                add("sif_template_refuses_solve", False, "ElmerSolver.exe not found")
            m = generate(t / "ok", a2, skeleton, coarse_mm=0.5, fine_mm=0.25)
            add("isolated_generation_ok", m["status"] == "INPUTS_AND_MESH_READY_NOT_FIELD_SOLVED")
            add("fine_denser_than_coarse", m["levels"][1]["elements_total"] > m["levels"][0]["elements_total"])
            add("elmergrid_nodes_match_gmsh", all(
                v["gmsh_nodes"] == v["elmer_nodes"] for lv in m["levels"] for v in lv["views"]))
            add("manifest_flags_no_field_solve",
                m["field_solve_executed"] is False and m["proven_return_for_blue"] is False
                and m["a1_pending"] is True and m["a3_pending"] is True)
            add("manifest_does_not_lock_a3_4", m["a3_4_solver_version_locked"] is False)
        except Exception as exc:  # noqa: BLE001
            add("isolated_generation_ok", False, str(exc))
    return {"verdict": "PASS" if all(c["status"] == "PASS" for c in cases) else "FAIL", "cases": cases}


def _no_error(fn):
    try:
        fn()
        return True
    except Exception:  # noqa: BLE001
        return False


def _rejects(fn):
    try:
        fn()
        return False
    except InputError:
        return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--out", default=str(HERE))
    ap.add_argument("--coarse-mm", type=float, default=DEFAULT_COARSE_MM)
    ap.add_argument("--fine-mm", type=float, default=DEFAULT_FINE_MM)
    args = ap.parse_args()
    if args.self_test:
        res = self_test()
        (HERE / "mesh_input_probes.json").write_text(
            json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print("mesh input probes:", res["verdict"],
              sum(1 for c in res["cases"] if c["status"] == "PASS"), "/", len(res["cases"]))
        return 0 if res["verdict"] == "PASS" else 1
    m = generate(Path(args.out), load(A2_GEOMETRY), load(SKELETON),
                 coarse_mm=args.coarse_mm, fine_mm=args.fine_mm)
    for lv in m["levels"]:
        print(f"{lv['id']:6s} h={lv['mesh_size_mm']}mm nodes={lv['nodes_total']} elements={lv['elements_total']}")
    print("status:", m["status"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
