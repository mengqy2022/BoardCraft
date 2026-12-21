"""Cross-board evidence, detector boundaries and portable project tests."""
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import sys
import tempfile
import unittest
from zipfile import ZipFile

from shapely.geometry import box

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import live_native
import package_pulse
import transfer as tr
import width_trial


class TransferTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = tr.build()["cases"]
        cls.trials = tr.load(width_trial.LOG)
        cls.b = tr.CASES["B"]
        _, cls.inputs = tr.check(cls.b)

    def test_separate_limits_and_electrical_policy(self):
        a, b = [self.cases[k]["steps"] for k in "AB"]
        self.assertEqual([s["errors"] for s in a], [0]*4)
        self.assertEqual([s["errors"] for s in b], [0, 0, 5, 0])
        self.assertEqual([a[2]["state"], b[2]["state"]], ["POWER_MIN","TRACK_RANGE"])
        self.assertEqual(a[1]["state"], "LOCAL")
        self.assertEqual(tr.width_state(12,5,100), "REVIEW")
        self.assertEqual(tr.width_state(101,5,100), "TRACK_RANGE")
        self.assertTrue(all(s["rat"]==0 for s in a+b))

    def test_rule_scale_and_override(self):
        rules = tr.load(self.b/"evidence/native-rules.json")
        board = self.inputs[1]
        config = rules["cfg"]["config"]["Physics"]["Track"]["copperThickness1oz"]
        self.assertEqual(tr.default_track(board,rules,{"5V"})["top_mil"],[10,10,100])
        config["form"]["data"]["1"]["minValue"] = 10
        with self.assertRaisesRegex(ValueError, "unit or limit"):
            tr.default_track(board,rules,{"5V"})
        rules["classes"] = ["custom"]
        with self.assertRaisesRegex(ValueError, "Custom Track"):
            tr.default_track(board,rules,{"5V"})

    def test_ledger_requires_all_segments(self):
        result = self.cases["B"]
        width = result["width"]
        self.assertEqual((width["count"],len(width["segments"])),(77,48))
        self.assertEqual(sum(r["width"]==10 for r in width["segments"]),22)
        rails = {r["net"] for r in width["rails"]}
        ledger = tr.load(self.b/"evidence/width.json")
        ledger["segments"].pop()
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            tr.widths(self.inputs[1],rails,result["track"],ledger)
        ledger["segments"][0]["final_mil"] = [8]
        with self.assertRaisesRegex(ValueError, "Mixed or stale"):
            tr.widths(self.inputs[1],rails,result["track"],ledger)

    def test_non_copper_line_excluded(self):
        board = dict(self.inputs[1])
        board["LINE","outline"] = {"layerId":11,"width":1,"netName":"5V"}
        s = tr.widths(board,{"5V"},self.cases["B"]["track"],None)
        self.assertEqual(s["count"],5)
        self.assertFalse(s["rails"][0]["violations"])

    def test_decoupling_and_exclusions(self):
        self.assertFalse(self.cases["A"]["loops"]["rows"])
        data = self.cases["B"]["loops"]
        self.assertEqual({r["ref"] for r in data["excluded"]},{"C5","C6","C7","C8","C9"})
        pins = {r["pin"]:r for r in data["rows"]}
        for pin,ref in [("24","2"),("36","3"),("48","1"),("9","4")]:
            r=pins["U1."+pin]
            self.assertEqual(r["candidate"],"C"+ref+".1")
            self.assertTrue(r["supply"] and r["pairs"])
        self.assertEqual(len(pins["U1.36"]["pairs"][0][0][2]),4)
        self.assertIn("UNMAPPED_RETURN",pins["U1.1"]["issues"])
        self.assertIn("NO_DIRECT_TRACE",pins["U3.16"]["issues"])
        self.assertIn("SHARED_CANDIDATE",pins["U3.16"]["issues"])
        self.assertIn("U3.4",data["unmapped"])

    def test_shared_via_and_backup_via(self):
        graph = {"C.2":{"via:a"},"U.1":{"via:a"},"via:a":{"fill:2.1"},"via:b":{"fill:2.0"}}
        self.assertFalse(tr.paired(graph,"C.2","U.1"))
        graph["C.2"].add("via:b")
        self.assertFalse(tr.paired(graph,"C.2","U.1"))
        graph["via:b"]={"fill:2.1"}
        self.assertTrue(tr.paired(graph,"C.2","U.1"))
        graph["C.2"].remove("via:a")
        self.assertTrue(tr.paired(graph,"C.2","U.1"))

    def test_contact_boundary(self):
        pads={"a":("GND",1,box(0,0,10,10)), "b":("GND",1,box(10,0,20,10)),
              "c":("GND",2,box(0,0,10,10))}
        self.assertEqual(tr.same_net(pads)["contact"],[["a","b"]])
        pads["b"]=("GND",1,box(10.001,0,20,10))
        self.assertFalse(tr.same_net(pads)["contact"])

    def test_pin_fault_and_restoration(self):
        for c in self.cases.values():
            self.assertEqual([s["observed"] for s in c["samples"] if s["kind"]=="pin"],[False,True,False])
            self.assertEqual(c["stage"],dict(layout="blocked",final="blocked"))
            self.assertIs(c["production_release"],False)
        reading = tr.load(tr.LOG)["B"]
        reading["schematic"]["drc"] = []
        with self.assertRaisesRegex(ValueError,"changed schematic warnings"):
            tr.validate(self.b,reading)

    def test_partial_width_and_stale_readback(self):
        record = deepcopy(self.trials["B"])
        record["pcb"][2]["actual"].popitem()
        with self.assertRaisesRegex(ValueError,"partial trial"):
            width_trial.validate(self.b,record)
        record = deepcopy(self.trials["B"])
        record["pcb"][1]["pins"]["U1"]["uid"]="another component"
        with self.assertRaisesRegex(ValueError,"connectivity"):
            width_trial.validate(self.b,record)
        record = deepcopy(self.trials["B"])
        record["pcb"][1]["rat"]["total"]=1
        with self.assertRaisesRegex(ValueError,"connectivity"):
            width_trial.validate(self.b,record)

    def test_drc_must_identify_actual_objects(self):
        trial=deepcopy(self.trials["B"]["pcb"][2])
        cfg=self.cases["B"]["track"]
        faults=trial["drc"][0]["list"][0]["list"]
        faults[0]=faults[1]
        with self.assertRaisesRegex(ValueError,"Wrong DRC objects"):
            tr.drc_objects(trial,cfg)
        trial["drc"]=[]
        with self.assertRaisesRegex(ValueError,"DRC group"):
            tr.drc_objects(trial,cfg)

    def test_native_package_roundtrip(self):
        data=BytesIO()
        with ZipFile(data,"w") as z:
            package_pulse.archive_native(z)
        with ZipFile(data) as z, tempfile.TemporaryDirectory() as tmp:
            names=live_native.unpack(z,Path(tmp))
            self.assertEqual(len(names),5)
            self.assertEqual(len(list(Path(tmp).rglob("*.epcb2"))),5)
            self.assertEqual(len(list(Path(tmp).rglob("*.esch2"))),5)

    def test_portal_points_to_real_files(self):
        html=(tr.ROOT/"review/projects.html").read_text("utf8")
        for file, key in package_pulse.native_files():
            if not key.endswith(".eprj3"):
                continue
            folder=file.parent.parent
            rel=folder.relative_to(tr.ROOT/"examples").as_posix()
            self.assertIn("'"+rel+"','"+file.parent.name+"'",html)
            for name in ("README.md","evidence/pcb.png","evidence/schematic.png"):
                self.assertTrue((folder/name).is_file())


if __name__=="__main__":
    unittest.main()
