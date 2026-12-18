"""Exercise the actual two Pulse revisions plus injected faults. Never modify a source project."""
import copy
import csv
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import land_patterns as lands
import project_gate
import pulse_revision as rev
import pulse_preflight
import live_pulse


class RevisedPulse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder=ROOT/"examples/F_Pulse_R2"
        cls.pcb=cls.folder/"BoardCraft_F_Pulse_R2/pcb/PCB1.epcb2"
        cls.sch=cls.folder/"BoardCraft_F_Pulse_R2/sch/Main/P1.esch2"
        cls.result=rev.patterns(cls.pcb)
        cls.fp=lands.native(cls.pcb,"PCB","FOOTPRINT")[2]
        cls.models=lands.load(lands.PROFILE)["parts"]

    def model(self,ref):
        item=self.result["checked"][ref]
        return copy.deepcopy(self.fp[item["footprint"]]),self.models[item["code"]]

    def test_revision_and_gate(self):
        full=project_gate.run(self.folder)
        self.assertEqual(full["status"],"ok",full["checks"])
        self.assertFalse(full["production_release"])
        self.assertEqual(pulse_preflight.verify(self.folder)["pattern_audit"],self.result)

    def test_correct_drawing_scope(self):
        old=rev.patterns(rev.R1/"BoardCraft_F_Pulse/pcb/PCB1.epcb2")
        self.assertEqual(old["status"],"different")
        self.assertEqual(old["differences"],24)
        self.assertEqual(self.result["status"],"matched")
        self.assertEqual((self.result["pads"],self.result["differences"]),(24,0))
        self.assertEqual(len(self.result["uncovered"]),32)
        self.assertEqual(set(self.result["checked"]),rev.TARGETS)
        self.assertFalse(self.result["production_release"])

    def test_unprofiled_required_part(self):
        report=lands.inspect(self.pcb,required=["U1","MISSING"])
        self.assertEqual(report["status"],"blocked")
        self.assertEqual(set(report["blocked"]),{"MISSING","U1"})

    def test_duplicate_slots_can_reorder_but_not_disappear(self):
        fp,model=self.model("USB1")
        self.assertFalse(any(row["delta"] for row in lands.compare(dict(reversed(list(fp.items()))),model)))
        fp.pop(next(k for k in fp if k[0]=="PAD" and fp[k]["num"]=="0"))
        with self.assertRaisesRegex(ValueError,"Pad count"):
            lands.compare(fp,model)

    def test_rotated_slot(self):
        fp,model=self.model("USB1")
        shell=next(p for p in lands.records(fp,"PAD").values() if p["hole"])
        shell["relativeAngle"]=0
        changed=[row for row in lands.compare(fp,model) if row["delta"]]
        self.assertEqual(len(changed),1)
        self.assertIn("drill_w",changed[0]["delta"])

    def test_swapped_led_numbers(self):
        fp,model=self.model("LED1")
        first,second=list(lands.records(fp,"PAD").values())[:2]
        first["num"],second["num"]=second["num"],first["num"]
        self.assertEqual(sum(bool(x["delta"]) for x in lands.compare(fp,model)),2)

    def test_unknown_shape_is_not_a_pass(self):
        fp,model=self.model("SW2")
        pad=next(iter(lands.records(fp,"PAD").values()))
        pad["defaultPad"]["padType"]="POLYGON"
        with self.assertRaisesRegex(ValueError,"Unsupported"):
            lands.compare(fp,model)

    def test_purchase_ledger_and_same_pins(self):
        csv_body=rev.purchase_list(self.pcb)
        table={r["Designator"]:r for r in csv.DictReader(io.StringIO(csv_body))}
        self.assertEqual(len(table),36)
        self.assertEqual(table["USB1"]["LCSC"],"C283540")
        self.assertEqual(table["SW2"]["Footprint"],table["SW1"]["Footprint"])
        self.assertEqual(csv_body,(self.folder/"purchase.csv").read_text(encoding="utf-8-sig"))
        live=lands.load(self.folder/"evidence/live-cli.json")
        self.assertEqual(live_pulse.validate(live,self.folder)["pins"],140)
        self.assertEqual(live["sch"]["pins"],lands.load(rev.R1/"evidence/live-cli.json")["sch"]["pins"])
        with self.assertRaisesRegex(ValueError,"revision"):
            live_pulse.validate(live,rev.R1)

    def test_pre_ground_proof_rejects_non_ground_ratline(self):
        original=rev.load
        def change(path):
            data=original(path)
            if path.name=="after-pour.json":
                data["rat"]["items"][0]["net"]="VBUS"
            return data
        with patch.object(rev,"load",side_effect=change):
            with self.assertRaisesRegex(ValueError,"ground evidence"):
                rev.check_revision(self.folder,self.pcb,self.sch,"final")

    def test_old_fab_archive_rejected(self):
        with self.assertRaisesRegex(ValueError,"cutter"):
            rev.check_cam(rev.R1/"Pulse_R1_Review.zip")
