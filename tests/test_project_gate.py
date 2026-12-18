"""Exercise the published case as immutable input, changing only in-memory test data."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
import project_gate as gate
import pulse_preflight as preflight
import live_pulse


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

    def test_bad_material_despite_matching_designators(self):
        read = gate.load
        for field in ("part","lcsc","footprint","value","x_mil","angle"):
            def replace(path):
                v = read(path)
                if path.name=="bom.json":
                    v["C9"][field]="wrong"
                return v
            with self.subTest(field=field),patch.object(gate,"load",side_effect=replace):
                with self.assertRaisesRegex(ValueError,"C9"):
                    gate.complete(self.folder,self.policy)

    def test_mandatory_inputs_and_no_blanket_waiver(self):
        read = gate.load
        for filename, failure, edit in (
            ("stage-final.json","Missing final",lambda v:v["artifacts"].pop("bom")),
            ("stage-layout.json","Different intent",lambda v:v["artifacts"]["intent"].update(path="../bom.json")),
            ("stage-final.json","waiver",lambda v:v["checks"]["PCB-R07"].update(status="not_applicable")),
            ("geometry.json","Placement",lambda v:v["positions"]["USB1"].update(locked=False)),
            ("names.json","Wire naming",lambda v:v.update(badWires=["WIRE"])),
        ):
            def replace(path):
                v = read(path)
                if path.name == filename:
                    edit(v)
                return v
            with self.subTest(failure=failure),patch.object(gate,"load",side_effect=replace):
                with self.assertRaisesRegex(ValueError,failure):
                    gate.complete(self.folder,self.policy)

    def test_drawings_and_hold(self):
        report = preflight.verify()
        self.assertFalse(report["production_release"])
        usb = report["patterns_mm"]["USB1"]
        rows = {r["key"]:r for r in usb["rows"]}
        self.assertEqual(rows["length"]["delta"],-.4)
        self.assertEqual(rows["slot_w"]["actual"],.6)
        self.assertTrue(rows["GND"]["outside"])
        self.assertFalse(rows["VBUS"]["outside"])
        self.assertIsNone(report["patterns_mm"]["SW2"]["rows"][3]["outside"])
        self.assertTrue(all(c["effective_uf"] is None for c in report["capacitors"]))
        report["production_release"] = True
        with patch.object(preflight,"assess",return_value=report):
            with self.assertRaisesRegex(ValueError,"Stale"):
                preflight.verify()

    def test_live_cli_proof(self):
        data = gate.load(self.folder/"evidence/live-cli.json")
        self.assertEqual(live_pulse.validate(data)["pins"],140)
        for change in (lambda r:r["pcb"]["rat"].update(total=1),
                       lambda r:r["sch"]["drc"].append("error"),
                       lambda r:r["pcb"]["pins"]["C9"]["pins"].update({"1":"GND"}),
                       lambda r:r["sources"].clear()):
            changed = copy.deepcopy(data)
            change(changed)
            with self.assertRaises(ValueError):
                live_pulse.validate(changed)

    def test_cli_closes_own_session_after_failure(self):
        with patch.object(live_pulse,"cli",side_effect=[{"connected":True},{"sessionId":"own"},RuntimeError("busy"),True]) as cli, \
                patch.object(live_pulse.time,"sleep"):
            with self.assertRaisesRegex(RuntimeError,"busy"):
                live_pulse.inspect_copy(self.folder)
            cli.assert_called_with("session","close","--session","own","--destroy")

    def test_only_stop_private_idle_cli(self):
        own = dict(sessionId="own",status="closed",origin="cli",headless=True,
                   path=str(self.folder/live_pulse.files(self.folder)[0]))
        for shared in (False,True):
            sessions = [own,dict(sessionId="another")] if shared else [own]
            steps = [{"connected":False},{"sessionId":"own"},RuntimeError("busy"),True,
                     {"connected":True},sessions,"stopping"]
            with patch.object(live_pulse,"cli",side_effect=steps) as cli,patch.object(live_pulse.time,"sleep"):
                with self.assertRaisesRegex(RuntimeError,"busy"):
                    live_pulse.inspect_copy(self.folder)
                self.assertEqual(cli.call_args.args,("session","list") if shared else ("stop",))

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
