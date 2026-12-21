"""Independent boundary checks for B R2's archived engineering screen."""
from copy import deepcopy
from math import pi
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import b_electrical as el


class Electrical(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result=el.check()
        cls.profile=cls.result["inputs"]
        cls.routes=cls.result["routes"]
        _,cls.board,fp=el.native(el.PCB,"PCB","FOOTPRINT")
        cls.pads=el.physical_pads(cls.board,fp)

    def test_st_worked_example(self):
        # AN2867 Rev 25 p.14 uses CL=10 pF, unlike B R2.
        r=el.gain(25,80,8,7,10)
        self.assertAlmostEqual(r["critical_ms"],0.23,2)
        self.assertEqual(round(r["ratio"]),107)
        self.assertTrue(r["above_five"])

    def test_crystal_esr_and_matched_gain(self):
        self.assertEqual(self.result["nominal_gain"]["ratio"],42.415)
        self.assertFalse(el.gain(25,800,8,7,20)["above_five"])
        with self.assertRaisesRegex(ValueError,"Bad HSE"):
            el.gain(25,0,8,7,20)

    def test_stray_and_tolerance(self):
        h=self.profile["hse"]
        a=el.crystal(h,30,5)
        self.assertEqual(a["interval_pf"],[19.25,20.75])
        self.assertFalse(a["within_typical"])
        self.assertEqual(el.crystal(h,30,10)["delta_pf"],5)
        self.assertEqual(el.crystal(h,20,10)["delta_pf"],0)
        self.assertTrue(el.crystal(h,25,5)["within_typical"])
        with self.assertRaisesRegex(ValueError,"Bad load"):
            el.crystal(h,20,20)

    def test_thermal_and_dropout_are_independent(self):
        hot=el.thermal(self.profile["ldo"],5,500,25)
        self.assertEqual(hot["loss_w"],.9325)
        self.assertEqual(hot["estimate_c"],136.9)
        self.assertEqual(hot["dropout_margin_mv"],385)
        self.assertTrue(hot["over_limit"])
        self.assertFalse(el.thermal(self.profile["ldo"],5,100,25)["over_limit"])

    def test_only_table_currents(self):
        for voltage,current in ((5,250),(4.74,100),(6.51,1000)):
            with self.assertRaisesRegex(ValueError,"Uncharacterized"):
                el.thermal(self.profile["ldo"],voltage,current,25)

    def test_native_capacitor_identity(self):
        _,_,lib=el.native(el.PCB,"PCB","DEVICE")
        profile=deepcopy(self.profile)
        profile["parts"]["C9"]["Manufacturer Part"]="different"
        with self.assertRaisesRegex(ValueError,"Part mismatch C9"):
            el.devices(self.board,lib,profile)

    def test_wiring_mutations(self):
        nets={p:n for p,(n,_,_) in self.pads.items()}
        for pin,net,msg in (("C5.1","OSC_OUT","Crystal endpoints"),("C9.2","3V3","Capacitor return"),
                            ("U2.1","5V","Regulator return"),("U1.9","5V","Supply endpoints")):
            with self.assertRaisesRegex(ValueError,msg):
                el.validate_nets({**nets,pin:net})

    def test_trace_and_via_units(self):
        self.assertAlmostEqual(el.trace_mohm(1.7e-8,100,1,35),48.57142857)
        self.assertAlmostEqual(el.via_mohm(1.7e-8,1.6,.30,20),.017*1.6/(pi*.02*.32))
        for v in (-1,0,float("nan")):
            with self.assertRaises(ValueError):
                el.via_mohm(1.7e-8,1.6,.30,v)

    def test_real_paths_and_shared_trunk(self):
        self.assertEqual(len(self.routes),8)
        self.assertEqual(self.routes["U1.9"]["vias"],2)
        self.assertEqual(self.routes["U2.3"]["vias"],0)
        self.assertAlmostEqual(self.routes["U1.9"]["mm"],45.4711,3)
        self.assertAlmostEqual(self.routes["U1.9"]["r_mohm"],54.08709,3)
        single=el.supply_drop(self.routes,{"U1.9":10})
        self.assertGreater(self.result["shared_example_mv"]["U1.9"],single["U1.9"])

    def test_shared_trace_sum(self):
        common=dict(id="shared",r_mohm=100)
        a=dict(id="a",r_mohm=20)
        b=dict(id="b",r_mohm=30)
        tree={"first":dict(rail="test",segments=[common,a]),"second":dict(rail="test",segments=[common,b])}
        self.assertEqual(el.supply_drop(tree,{"first":10,"second":20}),{"first":3.2,"second":3.6})

    def test_no_mixed_domains(self):
        for loads in ({"U2.3":10,"U1.9":20},{"U1.9":-1},{"U4.1":1},{}):
            with self.assertRaises(ValueError):
                el.supply_drop(self.routes,loads)

    def test_cut_supply_via_fails(self):
        board=dict(self.board)
        for key,v in el.records(board,"VIA").items():
            if v["netName"]=="3V3" and v["centerX"]==598:
                del board["VIA",key]
        with self.assertRaisesRegex(ValueError,"Open supply tree"):
            el.rail_tree(board,self.pads,"3V3",self.profile["assumptions"])

    def test_reject_plane_and_overlapping_copper(self):
        board=dict(self.board)
        board["POUR","fault"]=dict(netName="3V3")
        with self.assertRaisesRegex(ValueError,"Unsupported rail geometry"):
            el.rail_tree(board,self.pads,"3V3",self.profile["assumptions"])
        board=dict(self.board)
        board["LINE","duplicate"]=next(dict(c) for c in el.records(board,"LINE").values() if c["netName"]=="5V")
        with self.assertRaisesRegex(ValueError,"Overlapping"):
            el.rail_tree(board,self.pads,"5V",self.profile["assumptions"])

    def test_stale_calculations_cannot_pass(self):
        fake=deepcopy(self.result)
        fake["nominal_gain"]["ratio"]=100
        with self.assertRaisesRegex(ValueError,"Electrical evidence stale"):
            el.check(fake)
        with patch.object(el,"web_payload",return_value="stale"):
            with self.assertRaisesRegex(ValueError,"Electrical page stale"):
                el.check(self.result)

    def test_production_hold_with_clean_drc(self):
        self.assertEqual(self.result["cli"]["pcb_drc"],0)
        self.assertFalse(self.result["production_release"])
        self.assertIn("LDO_STABILITY",self.result["unresolved"])
        self.assertEqual(len(self.result["thermal_cases"]),27)
        self.assertEqual(len(self.result["crystal_cases"]),24)


if __name__=="__main__":
    unittest.main()
