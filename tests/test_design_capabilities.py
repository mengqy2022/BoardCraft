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


class TestLayoutClearance(unittest.TestCase):
    """案例5：布局实体碰撞 + 最小布线通道（例子 B 真实短板）。"""

    def test_overlap_detected(self):
        # 例子 B 首轮布局：Y1 晶振与 C5 负载电容实体压在一起
        r = dc.layout_clearance({
            "Y1": (400, -700, "CRYSTAL-SMD_L11.4-W4.7-LS12.7"),
            "C5": (220, -820, "C0603"),
        })
        self.assertFalse(r.ok)
        self.assertTrue(any(i.kind == "OVERLAP" for i in r.issues))

    def test_tight_channel_detected(self):
        # 两个 0603 中心相距 110mil，盒间距仅 24mil，不足 40mil 通道
        r = dc.layout_clearance({
            "C1": (500, -500, "C0603"),
            "C2": (610, -500, "C0603"),
        }, channel=40.0)
        self.assertTrue(any(i.kind == "TIGHT" for i in r.issues))

    def test_board_margin_detected(self):
        r = dc.layout_clearance({"J1": (120, -220, "HDR-TH_2P-P2.54-V-M-1")})
        self.assertTrue(any(i.kind == "BOARD" for i in r.issues))

    def test_clean_layout_ok(self):
        r = dc.layout_clearance({
            "J1": (215, -220, "HDR-TH_2P-P2.54-V-M-1"),
            "C8": (390, -220, "C0603"),
            "U2": (620, -330, "SOT-223-3_L6.5-W3.4-P2.30-LS7.0-BR"),
            "Y1": (400, -700, "CRYSTAL-SMD_L11.4-W4.7-LS12.7"),
            "C5": (220, -900, "C0603"),
            "C6": (560, -900, "C0603"),
            "U1": (1150, -700, "LQFP-48_L7.0-W7.0-P0.50-LS9.0-BL"),
        })
        self.assertTrue(r.ok, r.to_dict())
        self.assertEqual(r.overlaps, [])

    def test_unknown_footprint_flagged(self):
        r = dc.layout_clearance({"X1": (1000, -700, "NO_SUCH_FP")})
        self.assertFalse(r.ok)


if __name__ == "__main__":
    unittest.main()
