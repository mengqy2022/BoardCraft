"""案例4：BoardCraft 四项绘制能力工具的自测。

验证 tools/design_checks.py 的四个能力：
  1. 封装/引脚映射一致性
  2. 网名/端点/转角规则
  3. PCB-V07/V08 证据分离留证
  4. step-capture 帧清单完整性

全离线、纯标准库，不依赖 EDA。
"""
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from tools import design_checks as dc  # noqa: E402


class TestPinMap(unittest.TestCase):
    def test_matching_map_ok(self):
        r = dc.footprint_pin_map(
            {"U1": {"1", "2", "3"}},
            {"U1": {"1", "2", "3"}},
            {"U1": {"1": "3V3", "2": "GND", "3": "SWDIO"}},
        )
        self.assertTrue(r.ok)
        self.assertEqual(r.issues, [])

    def test_missing_footprint_pin_is_error(self):
        r = dc.footprint_pin_map({"U1": {"1", "2"}}, {"U1": {"1"}})
        self.assertFalse(r.ok)
        self.assertTrue(any(i.severity == "error" and i.pin == "2" for i in r.issues))

    def test_extra_pad_is_warn_not_error(self):
        r = dc.footprint_pin_map({"U1": {"1"}}, {"U1": {"1", "2"}})
        self.assertTrue(r.ok)
        self.assertTrue(any(i.severity == "warn" for i in r.issues))

    def test_netlist_pin_out_of_symbol_is_error(self):
        r = dc.footprint_pin_map(
            {"U1": {"1", "2"}}, {"U1": {"1", "2"}}, {"U1": {"1": "GND", "9": "3V3"}}
        )
        self.assertFalse(r.ok)
        self.assertTrue(any(i.pin == "9" for i in r.issues))


class TestEndpointRules(unittest.TestCase):
    def test_on_grid_ok(self):
        r = dc.net_endpoint_check([
            {"net": "3V3", "x": 100, "y": 200},
            {"net": "GND", "x": 120, "y": 200},
        ])
        self.assertTrue(r.ok)

    def test_off_grid_is_error(self):
        r = dc.net_endpoint_check([{"net": "3V3", "x": 105, "y": 200}])
        self.assertFalse(r.ok)

    def test_overlapping_different_nets_is_error(self):
        r = dc.net_endpoint_check([
            {"net": "3V3", "x": 100, "y": 100},
            {"net": "GND", "x": 100, "y": 100},
        ])
        self.assertFalse(r.ok)

    def test_right_angle_warn(self):
        r = dc.net_endpoint_check([], segments=[
            {"net": "SIG", "points": [(0, 0), (10, 0), (10, 10)]}
        ])
        self.assertTrue(r.ok)  # warn 不影响 ok
        self.assertTrue(any(i.severity == "warn" for i in r.issues))

    def test_45_degree_no_warn(self):
        r = dc.net_endpoint_check([], segments=[
            {"net": "SIG", "points": [(0, 0), (10, 0), (20, 10)]}
        ])
        self.assertEqual(r.issues, [])


class TestStageGate(unittest.TestCase):
    def test_all_evidence_ok(self):
        r = dc.pcb_stage_evidence(
            {"passed": True, "revision": "R1"},
            {"passed": True, "errors": 0, "shorts": 0, "revision": "R1"},
            [{"pin": "U1.1", "net": "3V3", "connected": True, "evidence": "copper"}],
            [{"net": "GND", "ok": True, "evidence": "pour"}],
            {"all_components_checked": True, "evidence": "PCB-V07"},
        )
        self.assertTrue(r.ok)
        self.assertEqual(len(r.checks), 4)

    def test_revision_mismatch_is_issue(self):
        r = dc.pcb_stage_evidence(
            {"passed": True, "revision": "R1"},
            {"passed": True, "errors": 0, "shorts": 0, "revision": "R2"},
            [],
        )
        self.assertFalse(r.ok)
        self.assertTrue(any(i.gate == "PCB-V08-revision" for i in r.issues))

    def test_missing_power_evidence_is_issue(self):
        r = dc.pcb_stage_evidence(
            {"passed": True, "revision": "R1"},
            {"passed": True, "errors": 0, "shorts": 0, "revision": "R1"},
            [{"pin": "U1.1", "net": "3V3", "connected": False, "evidence": ""}],
        )
        self.assertFalse(r.ok)
        self.assertTrue(any(i.gate == "PCB-V07-power" for i in r.issues))


class TestStepCapture(unittest.TestCase):
    def test_manifest_all_frames_present(self):
        with tempfile.TemporaryDirectory() as td:
            frames = Path(td)
            (frames / "s1.png").write_bytes(b"fake-png-a")
            (frames / "s2.png").write_bytes(b"fake-png-b")
            steps = [
                dc.CaptureStep(1, "schematic", "place U1", "s1.png"),
                dc.CaptureStep(2, "schematic", "wire 3V3", "s2.png"),
            ]
            m = dc.build_manifest(steps, "demo", frames, "demo.gif")
            self.assertTrue(m["complete"])
            self.assertEqual(m["step_count"], 2)
            self.assertEqual(len(m["steps"][0]["sha256"]), 64)

    def test_manifest_missing_frame_flagged(self):
        with tempfile.TemporaryDirectory() as td:
            steps = [dc.CaptureStep(1, "pcb", "route", "missing.png")]
            m = dc.build_manifest(steps, "demo", Path(td), "demo.gif")
            self.assertFalse(m["complete"])
            self.assertEqual(m["missing_frames"], ["missing.png"])


if __name__ == "__main__":
    unittest.main()
