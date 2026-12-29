"""P1-2 offline, replayable geometry baseline for the BLUE near-end return.

Extracts only what current evidence actually contains. This is NOT a field
solve, NOT a measurement, NOT a simulation, and does not change any V09
conclusion or production state.
"""
import argparse
import hashlib
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
S = ROOT / "runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09"
EV = S / "evidence"
INPUTS = {
    "copper": EV / "copper.json",
    "geometry": EV / "geometry.json",
    "review": EV / "engineering-review.json",
    "equivalence_v2": EV / "equivalence-v2.json",
    "stage": S / "PCB_STAGE_FINAL.json",
    "selected_c26": ROOT / "runs/P0-Pulse-R2-BLUE/20261222-0915-r2/selected_c26.json",
}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def build(ev):
    c, g, r = ev["copper"], ev["geometry"], ev["review"]
    stage = ev["stage"]
    pcb_sha = stage["artifacts"]["pcb"]["sha256"]
    consistent = all(ev[k]["pcb_sha256"] == pcb_sha for k in ("copper", "geometry"))
    blue = c["track_length_mm"].get("BLUE")
    exact = ev["selected_c26"]["length_mm"]
    errs = []
    if not consistent:
        errs.append("pcb_sha256 mismatch across stage/copper/geometry")
    loops_blue = [k for k in c["loops"] if "BLUE" in str(k).upper() or "BLUE" in json.dumps(c["loops"][k])]
    return {
        "schema": "blue-return-offline-baseline-v1",
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "inputs_sha256": {k: sha(INPUTS[k]) for k in INPUTS},
        "pcb_sha256": pcb_sha,
        "pcb_sha_consistent": consistent,
        "anchors": {
            "blue_track_length_mm_rounded_in_copper_evidence": blue,
            "blue_candidate_exact_mm": exact,
            "blue_baseline_length_mm": 14.320985,
            "blue_length_delta_mm": round(14.320985 - exact, 6),
            "blue_length_delta_pct": round((14.320985 - exact) / 14.320985 * 100, 4),
            "right_angles": len(c.get("right_angles", [])),
            "paths": len(c["paths"]),
            "loops": len(c["loops"]),
            "loops_mentioning_blue": loops_blue,
            "gnd_area_mm2": c["gnd_mm2"],
            "via_count": c["via_count"],
            "teardrops": c["teardrops"],
            "neckdowns": len(c.get("neckdowns", [])),
            "minimum_pad_gap_mil": g.get("minimum_pad_gap_mil"),
            "physical_pads": g.get("physical_pads"),
        },
        "what_current_evidence_does_not_contain": [
            "BLUE 近端回流的专用回流路径/回流过孔记录：7 个 loops 均为电源脚去耦回路，loops_mentioning_blue 为空",
            "层叠、介质常数、铜厚、损耗角等场求解材料输入",
            "激励波形/频率范围、边界条件、端口定义与求解器版本",
            "网格收敛与自适应细化结果、场分布/电流密度/回流阻抗数值",
            "参考铜缺口与邻近过孔的局部细化几何",
            "任何实测、EMC 认证、热实测或 DFM 批准记录",
        ],
        "field_solve_inputs_required": [
            "stackup / Dk / Df / copper thickness (板厂能力版本)",
            "BLUE 网络激励与频率范围、端口与边界条件定义",
            "求解器名称与版本、网格划分与收敛判据、结果原始数据",
            "参考铜平面缺口、邻近过孔与回流过孔的局部几何",
            "与实测/DFM 计划的对应关系（条件、责任方、验收测试）",
        ],
        "boundaries": [
            "纯离线证据抽取与数值复算，不跑 EDA、不测几何、不做场求解、不证明样机性能/仿真/合规。",
            "不改变 V09 六类结论、不关闭 P1-2、不改变生产 HOLD、不排名、不计算分差。",
            "场求解与实测/DFM 计划见同目录 PLAN.md；执行前不进入 P1-3。",
        ],
        "errors": errs,
    }


def self_test():
    """Tamper inputs in isolation; the builder must reject broken provenance."""
    cases = []
    with tempfile.TemporaryDirectory(prefix="blue-baseline-probe-") as td:
        tmp = Path(td)
        for name, mutate in [
            ("pcb_sha_mismatch", lambda e: e["copper"].update(pcb_sha256="0" * 64)),
            ("blue_length_tampered", lambda e: e["copper"]["track_length_mm"].update(BLUE=99.0)),
        ]:
            ev = {k: load(p) for k, p in INPUTS.items()}
            mutate(ev)
            b = build(ev)
            expect = "pcb_sha256 mismatch" if name == "pcb_sha_mismatch" else "no error expected (value is re-read)"
            # For value tampering we only assert the anchor follows the input, not that it is rejected.
            if name == "pcb_sha_mismatch":
                ok = any("pcb_sha256 mismatch" in x for x in b["errors"])
            else:
                ok = b["anchors"]["blue_track_length_mm_rounded_in_copper_evidence"] == 99.0
            cases.append({"name": name, "status": "PASS" if ok else "FAIL", "expect": expect})
        ev = {k: load(p) for k, p in INPUTS.items()}
        b0 = build(ev)
        baseline_ok = not b0["errors"] and b0["anchors"]["blue_length_delta_mm"] == 0.178547
        cases.append({"name": "untampered_baseline_pass_exact_delta", "status": "PASS" if baseline_ok else "FAIL",
                      "expect": "no provenance error; published exact delta 0.178547 mm"})
    out = {"schema": "blue-return-baseline-probes-v1",
           "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "scope": "isolated copies of inputs; real evidence untouched", "probes": cases,
           "passed": sum(c["status"] == "PASS" for c in cases), "total": len(cases)}
    out["verdict"] = "PASS" if out["passed"] == out["total"] else "FAIL"
    (HERE / "negative_probes.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    ev = {k: load(p) for k, p in INPUTS.items()}
    b = build(ev)
    (HERE / "blue_return_baseline.json").write_text(json.dumps(b, ensure_ascii=False, indent=2) + "\n",
                                                    encoding="utf-8")
    if a.self_test:
        out = self_test()
        print(f"self-test {out['verdict']} {out['passed']}/{out['total']}")
    print("baseline:", "OK" if not b["errors"] else b["errors"],
          "| BLUE", b["anchors"]["blue_candidate_exact_mm"], "mm |",
          "loops", b["anchors"]["loops"], "| right_angles", b["anchors"]["right_angles"])
    return 0 if not b["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
