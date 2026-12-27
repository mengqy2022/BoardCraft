"""Offline tests for F4 rule -> checker mapping and unified boardcraft check."""
import copy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import boardcraft
import rule_map as rm


class FakeSession:
    def __init__(self, drc=None, netname=None):
        self._drc = drc
        self._netname = netname
        self.opened = []

    def open_page(self, kind="schematic", name=None):
        self.opened.append((kind, name))
        return {"tabId": "tab-1", "kind": kind, "name": name}

    def drc(self, kind="schematic"):
        return self._drc

    def netname(self):
        return self._netname


class Coverage(unittest.TestCase):
    def test_expand_rule_specs(self):
        self.assertEqual(rm.expand_rule_spec("SCH-01–34")[:2], ["SCH-01", "SCH-02"])
        self.assertEqual(len(rm.expand_rule_spec("SCH-01–34")), 34)
        self.assertEqual(rm.expand_rule_spec("HW-01–07"),
                         ["HW-01", "HW-02", "HW-03", "HW-04", "HW-05", "HW-06", "HW-07"])
        self.assertEqual(rm.expand_rule_spec("PCB-L01/L17/L20/L22"),
                         ["PCB-L01", "PCB-L17", "PCB-L20", "PCB-L22"])
        self.assertEqual(rm.expand_rule_spec("PCB-G06/G08"), ["PCB-G06", "PCB-G08"])
        self.assertEqual(rm.expand_rule_spec("PCB-P09/P10"), ["PCB-P09", "PCB-P10"])

    def test_full_coverage_and_bindings(self):
        cov = rm.verify_map()
        self.assertTrue(cov["ok"])
        self.assertEqual((cov["catalog"], cov["cert"], cov["total"]), (68, 17, 86))
        self.assertEqual(cov["supplemental"], ["PCB-R07"])
        self.assertEqual(len(cov["mechanical"]), 9)
        self.assertIn("PCB-R07", cov["mechanical"])

    def test_stale_catalog_or_cert_binding_rejected(self):
        data = rm.load_map()
        bad = copy.deepcopy(data)
        bad["source_catalog_sha256"] = "0" * 64
        with self.assertRaisesRegex(RuntimeError, "catalog.json changed"):
            rm.verify_map(bad)
        bad = copy.deepcopy(data)
        bad["source_cert_sha256"] = "0" * 64
        with self.assertRaisesRegex(RuntimeError, "cert-exam-rules.md changed"):
            rm.verify_map(bad)

    def test_missing_rule_or_unregistered_checker_rejected(self):
        data = rm.load_map()
        bad = copy.deepcopy(data)
        bad["rules"].pop("PCB-V08")
        with self.assertRaisesRegex(RuntimeError, "missing IDs"):
            rm.verify_map(bad)
        bad = copy.deepcopy(data)
        bad["rules"]["PCB-V08"]["checker"] = "imaginary.checker"
        with self.assertRaisesRegex(RuntimeError, "unregistered checker"):
            rm.verify_map(bad)
        bad = copy.deepcopy(data)
        bad["rules"]["PCB-G06"]["checker"] = "design_checks.pcb_stage_evidence"
        with self.assertRaisesRegex(RuntimeError, "non-mechanical rule has checker"):
            rm.verify_map(bad)
        bad = copy.deepcopy(data)
        bad["rules"]["CERT-SCH-07"].pop("scope")
        with self.assertRaisesRegex(RuntimeError, "missing scope"):
            rm.verify_map(bad)


class Dispatch(unittest.TestCase):
    def setUp(self):
        self.map = rm.load_map()

    def test_missing_input_is_blocked_not_pass(self):
        for rid in ("PCB-V07", "PCB-V08", "PCB-V09", "SCH-28", "SCH-30",
                    "PCB-R07", "CERT-WORKFLOW-02", "CERT-SCH-05", "CERT-SCH-07"):
            res = rm.run_check(rid, self.map["rules"][rid], case={})
            self.assertEqual(res["status"], "blocked", (rid, res))
            self.assertIn("error", res["detail"])

    def test_pcb_stage_and_clearance(self):
        entry = self.map["rules"]["PCB-V07"]
        good = {"rule_gate": {"passed": True, "revision": "r2"},
                "eda_drc": {"passed": True, "errors": 0, "shorts": 0, "revision": "r2"},
                "power_pins": [{"pin": "U1.1", "net": "3V3", "connected": True,
                                "evidence": "copper"}],
                "return_paths": [{"net": "3V3", "ok": True, "evidence": "GND"}],
                "assembly": {"all_components_checked": True, "evidence": "stage-layout"},
                "board": [0, 1000, 0, 1000],
                "layout": {"U1": (500, 500, "R0603"), "C1": (700, 500, "C0603")}}
        res = rm.run_check("PCB-V07", entry, case=good)
        self.assertEqual(res["status"], "pass")
        self.assertEqual([r["status"] for r in res["also"]], ["pass"])
        bad = copy.deepcopy(good)
        bad["eda_drc"]["revision"] = "r1"
        bad["layout"]["C1"] = (505, 500, "C0603")
        res = rm.run_check("PCB-V07", entry, case=bad)
        self.assertEqual(res["status"], "fail")
        self.assertEqual([r["status"] for r in res["also"]], ["fail"])

    def test_v08_separates_rule_gate_and_drc(self):
        entry = self.map["rules"]["PCB-V08"]
        base = {"rule_gate": {"passed": True, "revision": "r1"},
                "eda_drc": {"passed": True, "errors": 0, "shorts": 0, "revision": "r1"},
                "power_pins": []}
        self.assertEqual(rm.run_check("PCB-V08", entry, case=base)["status"], "pass")
        base["eda_drc"]["revision"] = "r2"
        res = rm.run_check("PCB-V08", entry, case=base)
        self.assertEqual(res["status"], "fail")
        self.assertTrue(any("修订" in i for i in res["detail"]["issues"]))

    def test_v09_gate_dispatch(self):
        entry = self.map["rules"]["PCB-V09"]
        with patch.dict(rm.CHECKERS, {"check_v09_review.validate":
                                      lambda case: (True, {"errors": []}) if case["stage"]
                                      else (False, {"errors": ["bad"]})}):
            self.assertEqual(rm.run_check("PCB-V09", entry,
                                          case={"review": "r.json", "stage": True})["status"], "pass")
            self.assertEqual(rm.run_check("PCB-V09", entry,
                                          case={"review": "r.json", "stage": False})["status"], "fail")

    def test_r07_angle_and_identity_and_pin_map(self):
        r07 = self.map["rules"]["PCB-R07"]
        straight = {"endpoints": [], "segments": [{"net": "A", "points": [(0, 0), (10, 0), (10, 10)]}]}
        res = rm.run_check("PCB-R07", r07, case=straight)
        self.assertEqual(res["status"], "pass")
        self.assertEqual(len(res["detail"]["warnings"]), 1)
        # Error severity (off-grid endpoint) still fails.
        offgrid = {"endpoints": [{"net": "A", "x": 5, "y": 0, "ref": "U1.1"}]}
        self.assertEqual(rm.run_check("PCB-R07", r07, case=offgrid)["status"], "fail")

        s28 = self.map["rules"]["SCH-28"]
        observed = {"Manufacturer Part": "X", "Manufacturer": "M",
                    "Supplier Part": "C1234", "Supplier Footprint": "SOT-23", "Value": ""}
        raw = {"uuid": "u", "name": "X", "otherProperty": {
            "Manufacturer Part": "X", "Manufacturer": "M",
            "Supplier Part": "C1234", "Supplier Footprint": "SOT-23"}}
        self.assertEqual(rm.run_check("SCH-28", s28,
                                      case={"observed": observed, "raw_hit": raw})["status"], "pass")
        raw["otherProperty"]["Manufacturer"] = "OTHER"
        self.assertEqual(rm.run_check("SCH-28", s28,
                                      case={"observed": observed, "raw_hit": raw})["status"], "fail")

        s30 = self.map["rules"]["SCH-30"]
        pins = {"symbol_pins": {"U1": {"1", "2"}}, "footprint_pads": {"U1": {"1", "2"}},
                "netlist_pins": {"U1": {"1": "VCC", "2": "GND"}}}
        self.assertEqual(rm.run_check("SCH-30", s30, case=pins)["status"], "pass")
        pins["netlist_pins"]["U1"]["3"] = "BAD"
        self.assertEqual(rm.run_check("SCH-30", s30, case=pins)["status"], "fail")

    def test_workflow_manifest_complete_and_unique_hashes(self):
        entry = self.map["rules"]["CERT-WORKFLOW-02"]
        with TemporaryDirectory() as tmp:
            f1, f2 = Path(tmp) / "a.png", Path(tmp) / "b.png"
            f1.write_bytes(b"frame-one")
            f2.write_bytes(b"frame-two")
            steps = [{"seq": 1, "phase": "schematic", "action": "place",
                      "screenshot": "a.png", "snapshot_hash": "", "timestamp": ""},
                     {"seq": 2, "phase": "pcb", "action": "route",
                      "screenshot": "b.png", "snapshot_hash": "", "timestamp": ""}]
            case = {"steps": steps, "project": "P", "frames_dir": tmp, "gif_out": "out.gif"}
            self.assertEqual(rm.run_check("CERT-WORKFLOW-02", entry, case=case)["status"], "pass")
            f2.write_bytes(b"frame-one")
            res = rm.run_check("CERT-WORKFLOW-02", entry, case=case)
            self.assertEqual(res["status"], "fail")
            self.assertFalse(res["detail"]["hashes_unique"])

    def test_live_rules_use_f1_session_and_report_real_verdict(self):
        c05 = self.map["rules"]["CERT-SCH-05"]
        c07 = self.map["rules"]["CERT-SCH-07"]
        ok = FakeSession(drc={"total": 0, "counts": {"error": 0, "fatal": 0, "warn": 0, "other": 0}},
                         netname={"pass": True, "wireCount": 10})
        bad = FakeSession(drc={"total": 1, "counts": {"error": 0, "fatal": 0, "warn": 1, "other": 0}},
                          netname={"pass": False, "badWires": ["U1.1"]})
        self.assertEqual(rm.run_check("CERT-SCH-05", c05, sess=ok)["status"], "pass")
        self.assertEqual(rm.run_check("CERT-SCH-05", c05, sess=bad)["status"], "fail")
        self.assertEqual(rm.run_check("CERT-SCH-07", c07, sess=ok)["status"], "pass")
        self.assertEqual(rm.run_check("CERT-SCH-07", c07, sess=bad)["status"], "fail")

    def test_run_passes_entered_session_not_context_manager(self):
        fake = FakeSession(
            drc={"total": 0, "counts": {"error": 0, "fatal": 0, "warn": 0, "other": 0}},
            netname={"pass": True, "wireCount": 10})
        cm = MagicMock()
        cm.__enter__.return_value = fake
        cm.__exit__.return_value = False
        with patch("eda_driver.session", return_value=cm) as ctor:
            report = rm.run(["CERT-SCH-05", "CERT-SCH-07"], project="probe.eprj3")
        self.assertEqual(report["summary"]["pass"], 2)
        self.assertEqual(fake.opened, [("schematic", None)])
        ctor.assert_called_once_with("probe.eprj3")
        cm.__exit__.assert_called_once()

    def test_non_mechanical_is_explicit(self):
        entry = self.map["rules"]["RF-REVIEW"]
        res = rm.run_check("RF-REVIEW", entry, case={})
        self.assertEqual(res["status"], "not_mechanical")
        self.assertIn("专家", res["detail"]["handoff"])


class UnifiedEntry(unittest.TestCase):
    def test_boardcraft_check_cli(self):
        self.assertEqual(boardcraft.main(["check", "--coverage"]), 0)
        self.assertEqual(boardcraft.main(["check", "--list", "--mechanical"]), 0)
        # No inputs: all selected mechanical rules are blocked, never pass.
        self.assertEqual(boardcraft.main(["check", "--rules", "PCB-V08"]), 2)
        self.assertEqual(boardcraft.main(["check", "--rules", "RF-REVIEW"]), 2)
        with TemporaryDirectory() as tmp:
            case = Path(tmp) / "case.json"
            case.write_text(json.dumps({
                "rule_gate": {"passed": True, "revision": "r1"},
                "eda_drc": {"passed": True, "errors": 0, "shorts": 0, "revision": "r1"},
                "power_pins": [],
            }), encoding="utf-8")
            out = Path(tmp) / "report.json"
            self.assertEqual(boardcraft.main(["check", "--rules", "PCB-V08",
                                              "--case", str(case), "--out", str(out)]), 0)
            report = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(report["summary"], {"pass": 1, "fail": 0,
                                                 "blocked": 0, "not_mechanical": 0})
            self.assertFalse(report["production_release"])


if __name__ == "__main__":
    unittest.main()
