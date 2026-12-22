"""Self-contained regression for the PCB-V09 six-category review gate.

A synthetic evidence package is built inside a temporary directory, so the
suite runs in a fresh clone without the geometry toolchain or runs/ evidence.
Every negative case mutates one field in memory and must be BLOCKED.
"""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import check_v09_review as gate

CATS = ("electrical", "PI", "SI", "EMC", "THERMAL", "FAB")
CHECK_KEYS = ("NETLIST", "CONNECTIVITY", "DRC", "PI", "SI", "EMC", "THERMAL", "FAB")
ARTIFACT_FILES = ("pcb.bin", "inventory.json", "geometry.json", "copper.json",
                  "gerber.json", "pin-check.json", "engineering.json",
                  "classification.json", "cli.json", "review.md", "equivalence.json", "gbl.GBL")
ARTIFACT_KEYS = ("pcb", "inventory", "geometry", "copper", "gerber", "pin_check",
                 "engineering", "classification", "cli", "review_md", "equivalence", "gbl")


def category(name, checks_keys, evidence, result, margin, open_items):
    return {
        "name": "合成-" + name, "checks_keys": list(checks_keys), "evidence": list(evidence),
        "objects": "合成夹具对象", "revision": "synthetic-rev / 0343af42",
        "basis": "合成 geometry/copper/gerber 归档", "method": "离线复算",
        "acceptance": "合成验收值", "result": result, "margin": margin,
        "open_items": list(open_items),
    }


def build_fixture(root):
    pcb = root / "pcb.bin"
    pcb.write_bytes(b"synthetic PCB snapshot for V09 gate regression")
    sha = gate.digest(pcb)
    (root / "inventory.json").write_text(json.dumps({"components": ["U1"], "power_pins": ["U1.1"]}), encoding="utf-8")
    (root / "geometry.json").write_text(json.dumps({
        "pcb_sha256": sha,
        "component_measurements": {"U1": {"tool_gap_mm": 0.7797, "edge_mm": 0.5588}},
        "minimum_pad_gap_mil": [9.044, "U1.1", "U1.2"],
    }), encoding="utf-8")
    (root / "copper.json").write_text(json.dumps({
        "pcb_sha256": sha,
        "track_length_mm": {"VBUS": 25.695, "3V3": 172.068, "GND": 37.445,
                            "BLUE": 14.142, "SWCLK": 19.934, "SWDIO": 15.806,
                            "TEMP": 18.357, "SCL": 26.691, "SDA": 28.932},
        "loops": {"L%d" % i: {} for i in range(7)},
        "paths": {"P%d" % i: {} for i in range(117)},
        "gnd_mm2": {"1": 1771.498, "2": 2208.52},
        "via_count": 48, "teardrops": 55, "right_angles": [],
    }), encoding="utf-8")
    (root / "gerber.json").write_text(json.dumps({
        "pass_gate": True, "failures": [], "pending": [], "bottom_lines": 26,
        "gerber_track_segments": 26, "gerber_via_flashes": 48, "drill_via_holes": 48,
    }), encoding="utf-8")
    (root / "pin-check.json").write_text(json.dumps({"named_pins": 140, "pins": 140, "errors": 0}), encoding="utf-8")
    for name in ("classification.json", "cli.json", "equivalence.json"):
        (root / name).write_text(json.dumps({"synthetic": True}), encoding="utf-8")
    (root / "review.md").write_text("synthetic review", encoding="utf-8")
    (root / "gbl.GBL").write_bytes(b"synthetic gerber archive")
    ev = ["engineering", "copper", "geometry", "gerber"]
    review = {
        "schema": gate.SCHEMA, "utc": "2026-12-22T21:52:00+00:00",
        "revision": "synthetic-rev", "pcb_sha256": sha,
        "scope": "合成夹具；不等于样机性能、仿真或合规通过",
        "categories": {
            "electrical": category("电气", ["NETLIST", "CONNECTIVITY", "DRC"], ev,
                                   "140/140 逐脚一致；飞线 0；9 网", "0 项未连接、0 项 DRC",
                                   ["接口插拔实测未做"]),
            "PI": category("电源", ["PI"], ev,
                           "235.208 mm 电源地铜路；7/7 loops；117 条铜路；55.56 mV 估算合计约 81.36 mV",
                           "约 18.64 mV 低于 100 mV 估算预算",
                           ["压降为设计估算而非实测或仿真", "电流分布未求解、阶跃压降待测"]),
            "SI": category("信号", ["SI"], ev,
                           "SWCLK 19.934 mm、SWDIO 15.806 mm、TEMP 18.357 mm、SCL 26.691 mm、SDA 28.932 mm、BLUE 14.142 mm；48 过孔、直角折线 0 处",
                           "BLUE 较基线缩短 0.178547 mm", ["未做真实叠层阻抗仿真"]),
            "EMC": category("EMC", ["EMC"], ev,
                            "线性电源无 SW 节点；loops 7/7",
                            "底层地铜覆盖 {'1': 1771.498, '2': 2208.52}", ["辐射与抗扰实测未做"]),
            "THERMAL": category("热", ["THERMAL"], ev,
                                "约 31 °C 温升、50 °C 环境粗估结温 81 °C；电源地铜路 235.208 mm 未变，属设计估算",
                                "沿用估算裕量；属设计估算，非温升实测", ["温升实测未做"]),
            "FAB": category("制造", ["FAB"], ev,
                            "最小工具净距 0.7797 mm、最小板边距 0.5588 mm、最小独立焊盘间隙 9.044 mil；55 泪滴、48 过孔、GBL pass_gate=true、26 底层线段/48 过孔闪光/48 钻孔一致",
                            "工具净距裕量 0.0797 mm、焊盘间隙裕量 3.044 mil", ["板厂 DFM 未取得"]),
        },
    }
    (root / "engineering.json").write_text(json.dumps(review, ensure_ascii=False), encoding="utf-8")
    stage = {
        "schema_version": 1, "project": "synthetic", "revision": "synthetic-rev", "stage": "final",
        "artifacts": {key: {"path": name, "sha256": gate.digest(root / name)}
                      for key, name in zip(ARTIFACT_KEYS, ARTIFACT_FILES)},
        "checks": {k: {"status": "pass", "evidence": ["engineering", "copper"],
                       "rationale": "synthetic pass"} for k in CHECK_KEYS},
    }
    stage["checks"]["PCB-L18"] = {"status": "not_applicable",
                                  "evidence": ["classification"],
                                  "rationale": "无外部晶振；分类证据记录"}
    (root / "stage.json").write_text(json.dumps(stage), encoding="utf-8")
    return root / "engineering.json", root / "stage.json"


class V09ReviewGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.review, self.stage = build_fixture(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, review=None, stage=None, path=None):
        return gate.validate(path or self.review, self.stage, review=review, stage=stage)

    def test_clean_package_passes(self):
        self.assertEqual(self.check(), [])
        # in-memory overrides leave archived files byte-identical
        self.assertEqual(self.check(review=copy.deepcopy(gate.load_json(self.review))), [])

    def test_negative_probes_are_rejected(self):
        base_review, base_stage = gate.load_json(self.review), gate.load_json(self.stage)

        def rv(fn):
            obj = copy.deepcopy(base_review)
            fn(obj)
            return obj

        def st(fn):
            obj = copy.deepcopy(base_stage)
            fn(obj)
            return obj

        cases = [
            ("missing category", "categories must be exactly",
             lambda: rv(lambda d: d["categories"].pop("FAB")), None),
            ("missing required field", "missing or empty margin",
             lambda: rv(lambda d: d["categories"]["PI"].pop("margin")), None),
            ("empty open_items", "open_items must not be empty",
             lambda: rv(lambda d: d["categories"]["FAB"].__setitem__("open_items", [])), None),
            ("unknown evidence key", "unresolvable evidence key",
             lambda: rv(lambda d: d["categories"]["SI"]["evidence"].append("ghost")), None),
            ("duplicate evidence key", "duplicate entries in evidence",
             lambda: rv(lambda d: d["categories"]["SI"]["evidence"].append("copper")), None),
            ("numeric tamper", "numeric claim BLUE",
             lambda: rv(lambda d: d["categories"]["SI"].__setitem__(
                 "result", d["categories"]["SI"]["result"].replace("14.142", "14.999"))), None),
            ("false pass claim", "forbidden false-pass claim",
             lambda: rv(lambda d: d["categories"]["THERMAL"].__setitem__(
                 "result", d["categories"]["THERMAL"]["result"] + "；温升实测通过")), None),
            ("thermal estimate removed", "must state the result is a design estimate",
             lambda: rv(lambda d: (d["categories"]["THERMAL"].__setitem__(
                 "result", d["categories"]["THERMAL"]["result"].replace("估算", "复算")),
                 d["categories"]["THERMAL"].__setitem__(
                     "margin", d["categories"]["THERMAL"]["margin"].replace("估算", "复算")))), None),
            ("scope without disclaimer", "scope must disclaim",
             lambda: rv(lambda d: d.__setitem__("scope", "全部通过")), None),
            ("wrong schema", "schema must be",
             lambda: rv(lambda d: d.__setitem__("schema", "other-v1")), None),
            ("bad utc", "utc must be an ISO-8601 timestamp",
             lambda: rv(lambda d: d.__setitem__("utc", "not-a-time")), None),
            ("empty checks_keys", "checks_keys coverage mismatch",
             lambda: rv(lambda d: d["categories"]["FAB"].__setitem__("checks_keys", [])), None),
            ("na without basis", "not_applicable without classification basis evidence",
             None, lambda: st(lambda d: d["checks"]["PCB-L18"].__setitem__("evidence", ["pcb"]))),
            ("check not passed", "is not passed",
             None, lambda: st(lambda d: d["checks"]["PI"].__setitem__("status", "not_checked"))),
            ("stale artifact sha", "missing or stale SHA-256",
             None, lambda: st(lambda d: d["artifacts"]["copper"].__setitem__("sha256", "0" * 64))),
            ("review not the registered artifact", "must be the registered engineering artifact",
             None, None, self.root / "classification.json"),
        ]
        for case in cases:
            name, marker, mk_review, mk_stage = case[:4]
            path = case[4] if len(case) > 4 else None
            with self.subTest(case=name):
                errors = self.check(review=mk_review() if mk_review else None,
                                    stage=mk_stage() if mk_stage else None, path=path)
                self.assertTrue(errors, "negative case was not blocked: " + name)
                self.assertTrue(any(marker in e for e in errors),
                                "%s: expected %r in %s" % (name, marker, errors))

    def test_artifact_binding_to_pcb_sha(self):
        stage = gate.load_json(self.stage)
        pcb = self.root / "pcb.bin"
        pcb.write_bytes(b"changed PCB bytes")
        self.assertTrue(any("stale SHA-256" in e for e in self.check()))
        pcb.write_bytes(b"synthetic PCB snapshot for V09 gate regression")
        self.assertEqual(self.check(), [])


if __name__ == "__main__":
    unittest.main()
