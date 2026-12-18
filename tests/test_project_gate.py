"""Exercise the published case as immutable input, changing only in-memory test data."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
import project_gate as gate


class PulseGate(unittest.TestCase):
    folder = ROOT/"examples/F_Pulse"

    @classmethod
    def setUpClass(cls):
        cls.policy = gate.load(ROOT/"profiles/contest-examples.json")["BoardCraft_F_Pulse"]

    def test_complete_design_is_not_production_release(self):
        result = gate.run(self.folder)
        self.assertEqual(result["status"], "ok", result["checks"])
        self.assertFalse(result["live_eda"])
        self.assertFalse(result["production_release"])
        self.assertEqual(result["checks"]["engineering"]["physical_paths"], 117)

    def test_missing_ground_coverage(self):
        read = gate.load
        def omit(path):
            v = read(path)
            if path.name=="stage-layout.json":
                del v["power_pins"]["U2.8"]
            return v
        with patch.object(gate, "load", side_effect=omit):
            with self.assertRaisesRegex(ValueError, "power return"):
                gate.complete(self.folder, self.policy)

    def test_netlist_can_agree_and_violate_intent(self):
        policy = copy.deepcopy(self.policy)
        policy["expected_pins"]["U2.8"]="3V3"
        with self.assertRaisesRegex(ValueError,"Design intent"):
            gate.complete(self.folder,policy)

    def test_stale_layout_and_final_files(self):
        original = gate.sha
        for name in ("layout.epcb2","pcb.json","rules.json","geometry.json","before-teardrops.epcb2"):
            with self.subTest(name=name),patch.object(gate,"sha",side_effect=lambda path:
                     "0"*64 if path.name==name else original(path)):
                with self.assertRaisesRegex(ValueError,"Stale"):
                    gate.complete(self.folder,self.policy)

    def test_no_backfilled_layout(self):
        read = gate.load
        def out_of_order(path):
            v = read(path)
            if path.name=="stage-layout.json":
                v["time"]="2099-01-01T00:00:00+00:00"
            return v
        with patch.object(gate, "load", side_effect=out_of_order):
            with self.assertRaisesRegex(ValueError,"sequence"):
                gate.complete(self.folder,self.policy)
