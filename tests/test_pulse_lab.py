"""Exercise live Python detectors on decoded (never edited) Pulse documents."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import pulse_lab as lab


class LabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = lab.guard_files()
        cls.report = lab.replay()
        cls.rows = cls.report["trials"]

    def test_clean_inputs_and_restored(self):
        self.assertEqual(lab.guard_files(), self.before)
        policy = "profiles/contest-examples.json"
        self.assertEqual(self.report["sources"], {k:v for k,v in self.before.items() if k!=policy})
        content = (lab.ROOT/policy).read_text(encoding="utf-8").encode()
        self.assertEqual(self.report["policy_sha256_lf"], lab.hashlib.sha256(content).hexdigest())
        self.assertFalse(self.report["production_release"] or self.report["live_eda"])
        self.assertEqual(tuple(self.rows), lab.SCENARIOS)
        self.assertEqual(sum(map(len,self.rows.values())),18)
        self.assertTrue(all(not r[0]["code"] and r[-1]["code"] for r in self.rows.values()))

    def test_two_matching_wrong_nets(self):
        self.assertTrue(all(r["equal"] for r in self.rows["pin"]))
        self.assertEqual([r["code"] for r in self.rows["pin"]], ["","EXPECTED_NET","EXPECTED_NET"])
        self.assertIn("U2.47", self.rows["pin"][-1]["detail"])

    def test_moved_decoupler_loses_width_node(self):
        r = self.rows["cap"]
        self.assertAlmostEqual(r[0]["mm"], 2.8505)
        self.assertGreater(r[-1]["mm"], 8)
        for row in r[1:]:
            self.assertIn("Unjustified width change", row["detail"])

    def test_touch_and_overlap(self):
        clean, near, touching, overlapping = self.rows["pads"]
        self.assertEqual(near["code"], "")
        self.assertEqual(touching["gap"], 0)
        self.assertTrue(touching["code"] == overlapping["code"] == "PAD_CONTACT")
        self.assertLess(overlapping["gap"], 0)

    def test_usb_drawing_reference(self):
        self.assertEqual([r["count"] for r in self.rows["usb"]],[0,10])
        self.assertEqual(len(self.report["config"]["target"]),10)

    def test_removing_local_return_is_not_a_ground_open(self):
        self.assertEqual(self.rows["via"][-1]["detail"], "Missing local return via U2.48")
        self.assertTrue(self.report["config"]["plane"].startswith("fill:2."))

    def test_segment_and_native_limit(self):
        self.assertEqual(len(self.report["config"]["lines"]),2)
        self.assertEqual(self.report["config"]["minimum"],10)
        self.assertEqual([r["code"] for r in self.rows["width"]],["","POWER_MIN","POWER_MIN"])

    def test_disallow_stale_or_wrong_reason(self):
        lab.verify(self.report)
        other=copy.deepcopy(self.report)
        other["trials"]["width"][-1]["code"]=""
        with self.assertRaisesRegex(ValueError,"stale"):
            lab.verify(other)
        with self.assertRaisesRegex(ValueError,"Unexpected check failure"):
            lab.rejection(lambda: lab.require(False,"Invalid geometry"),"Power width")
        with self.assertRaisesRegex(ValueError,"Missed injected fault"):
            lab.rejection(lambda: True,"Power width")


if __name__ == "__main__":
    unittest.main()
