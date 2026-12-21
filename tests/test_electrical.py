"""Cross-project replay and single-fault tests on private in-memory copies."""
from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from shapely import box

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import electrical as e
import ground_sheet
from package_pulse import native_files


class Review(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=e.load(e.LIB)
        cls.index=e.load(e.INDEX)
        cls.stored={b["project"]:b for b in cls.index["boards"]}
        cls.cli=e.load(e.CLI)["projects"]
        cls.projects={p.stem:p for p,_ in native_files() if p.suffix==".eprj3"}
        cls.samples={name:e.snapshot(p) for name,p in cls.projects.items()}
        cls.b=cls.samples["BoardCraft_B_R2"]
        cls.f=cls.samples["BoardCraft_F_Pulse_R2"]

    def test_archive_and_real_snapshots(self):
        self.assertEqual(self.stored.keys(),self.samples.keys())
        self.assertEqual(len(self.samples),5)
        for name,s in self.samples.items():
            b=e.analyze(s,self.db,self.cli[name])
            saved=self.stored[name]
            for key in b:
                if key!="issues":
                    self.assertEqual(b[key],saved[key],(name,key))
            self.assertEqual(b["issues"],[v for v in saved["issues"] if v[0]!="PLANE_UNSTABLE"])
            self.assertFalse(b["production_release"])
            self.assertEqual((b["cli"]["errors"],b["cli"]["pcb"],b["cli"]["rat"]),(0,0,0))
        self.assertEqual([sum(len(b[k]) for b in self.stored.values())
                          for k in ["paths","bypass","components","nets"]],[24,22,120,78])
        self.assertEqual(sum(b["pin_count"] for b in self.stored.values()),506)

    def test_no_false_target_on_led(self):
        b=e.analyze(self.samples["BoardCraft_A_Codex"],self.db)
        self.assertIn(["NO_TARGET",b["project"]],b["issues"])
        self.assertFalse(b["clocks"] or b["regulators"] or b["paths"])
        self.assertIsNone(b["cli"])

    def test_external_clock_and_previous_calculator(self):
        prev=e.load(e.ROOT/"examples/B_STM32_R2/evidence/electrical.json")
        currents=e.load(e.ROOT/"profiles/b-demo-loads.json")
        result=e.analyze(self.b,self.db,loads=currents)
        self.assertEqual(result["forward_mv"],prev["shared_example_mv"])
        self.assertEqual(result["clocks"][0]["gain"],prev["nominal_gain"])
        self.assertEqual(result["clocks"][0]["needed_stray_pf"],5)
        self.assertIn(["TYPICAL_LOAD","Y1"],result["issues"])
        for pin,r in result["paths"].items():
            self.assertEqual(r["segments"],prev["routes"][pin]["segments"])
        self.assertEqual(result["regulators"][0]["cases"][1]["estimate_c"],136.9)

    def test_ap2112_has_its_own_limits(self):
        b=e.analyze(self.f,self.db)
        ldo=b["regulators"][0]
        self.assertEqual(b["clocks"][0]["state"],"unconnected")
        self.assertEqual(ldo["limit_type"],"absolute")
        self.assertEqual(ldo["limit_c"],150)
        self.assertEqual([x["retention_pct"] for x in ldo["bypass"]],[23.641,11.111])
        self.assertTrue(ldo["cases"][-1]["over_limit"])

    def test_original_board_flags_only_appropriate_models(self):
        r=e.analyze(self.samples["BoardCraft_B_Codex"],self.db)
        for item in [["PIN_ROLE","Y1.2"],["SHARED","U1.1"],["SHARED","U1.48"],
                     ["VALUE_REVIEW","U1.9"],["NO_DIRECT_COPPER","U3.16"]]:
            self.assertIn(item,r["issues"])
        self.assertNotIn("gain",r["clocks"][0])
        self.assertNotIn(["SHARED","U1.1"],self.stored["BoardCraft_B_R2"]["issues"])

    def test_renamed_controller_and_rail(self):
        s=deepcopy(self.b)
        s["project"]="MyTest"
        for key in ("parts","uids"):
            s[key]["IC77"]=s[key].pop("U1")
        for key in ("nets","names"):
            s[key]={k.replace("U1.","IC77."):v for k,v in s[key].items()}
        for pin,n in s["nets"].items():
            if n=="3V3":
                s["nets"][pin]="VCC_BOARD"
        for (kind,_),r in s["board"].items():
            if kind=="ATTR" and r["key"]=="Designator" and r["value"]=="U1":
                r["value"]="IC77"
            if r.get("padNet")=="3V3":
                r["padNet"]="VCC_BOARD"
            if r.get("netName")=="3V3":
                r["netName"]="VCC_BOARD"
        b=e.analyze(s,self.db)
        self.assertEqual(e.pad_nets(s["board"]),s["nets"])
        self.assertEqual(b["paths"]["IC77.9"]["rail"],"VCC_BOARD")
        self.assertEqual(b["clocks"][0]["controller"],"IC77")
        self.assertEqual(b["bypass"][0]["candidate"],"C10")

    def test_reject_unsupported_identity(self):
        for key in ("Manufacturer Part","Supplier Footprint","Manufacturer","Supplier Part"):
            s=deepcopy(self.b)
            s["parts"]["U1"][key]="unsupported"
            issues=[]
            self.assertNotIn("U1",e.recognize(s,self.db,issues))
            self.assertIn(["NO_MODEL" if key=="Manufacturer Part" else "PART_ID","U1"],issues)

    def test_wrong_clock_pin_or_load(self):
        s=deepcopy(self.b)
        s["names"]["Y1.2"]="GND"
        self.assertIn(["PIN_ROLE","Y1.2"],e.analyze(s,self.db)["issues"])
        s=deepcopy(self.b)
        s["parts"]["C5"]["Value"]="27pF"
        b=e.analyze(s,self.db)
        self.assertIn(["OSC_LOAD","U1"],b["issues"])
        self.assertNotIn("gain",b["clocks"][0])

    def test_ground_domain_and_battery(self):
        s=deepcopy(self.b)
        s["nets"]["U1.8"]="AGND"
        b=e.analyze(s,self.db)
        self.assertFalse(b["paths"] or b["bypass"])
        self.assertIn("GROUND_DOMAIN",[x for x,_ in b["issues"]])
        s=deepcopy(self.b)
        s["nets"]["U1.1"]="CELL"
        self.assertIn(["VBAT_MODE","U1.1"],e.analyze(s,self.db)["issues"])

    def test_unknown_bridge_voltage(self):
        s=deepcopy(self.b)
        s["parts"]["U2"]["Manufacturer Part"]="UNKNOWN"
        b=e.analyze(s,self.db)
        self.assertIn(["V3_MODE","U3.4"],b["issues"])
        self.assertFalse(b["paths"])

    def test_missing_ground_via(self):
        s=deepcopy(self.b)
        row=self.stored[s["project"]]["bypass"][0]
        del s["board"]["VIA",row["returns"][0][0][0].removeprefix("via:")]
        self.assertIn(["RETURN_UNPROVEN","U1.1"],e.analyze(s,self.db)["issues"])

    def test_open_or_overlapping_positive_trace(self):
        key=self.stored[self.b["project"]]["paths"]["U1.9"]["segments"][0]["id"]
        for gap in (True,False):
            s=deepcopy(self.b)
            if gap:
                del s["board"]["LINE",key]
            else:
                s["board"]["LINE","copy"]=deepcopy(s["board"]["LINE",key])
            r=e.analyze(s,self.db)
            self.assertIn(["PATH_REVIEW","3V3"],r["issues"])
            self.assertFalse(r["paths"])

    def test_disabled_traces_do_not_count_as_active_layers(self):
        b=e.analyze(self.b,self.db)
        self.assertIn(["INACTIVE_TRACKS","Inner6 × 4"],b["issues"])
        self.assertEqual(b["layers"],[1,2])
        self.assertTrue(b["paths"])

    def test_unsupported_layers(self):
        s=deepcopy(self.b)
        s["layers"]=[1,2,15,16]
        b=e.analyze(s,self.db)
        self.assertIn(["GEOMETRY_REVIEW",s["project"]],b["issues"])
        self.assertFalse(b["paths"])

    def test_no_recycled_cli(self):
        for key in ("sources","uid","more","count","method"):
            record=deepcopy(self.cli[self.b["project"]])
            if key=="sources":
                record["sources"]["pcb/PCB1.epcb2"]="unrelated"
            if key=="uid":
                record["pcb"]["pins"]["U1"]["uid"]="other"
            if key=="more":
                record["pcb"]["rat"]["hasMore"]=True
            if key=="count":
                record["pcb"]["rat"]["total"]=1
            if key=="method":
                record["method"]="old"
            with self.assertRaises(ValueError):
                e.verify_cli(self.b,record)

    def test_currents_and_units(self):
        for v in (True,"10",float("inf"),-1):
            with self.assertRaises(ValueError):
                e.analyze(self.b,self.db,loads={"U1.9":v})
        self.assertEqual([e.capacitance(v) for v in ["1 µF","0.1uF","30pF","104","1mF","0F"]],
                         [1000,100,0.03,None,1e6,None])

    def test_effective_capacitance_bound_is_point_specific(self):
        r=deepcopy(self.stored[self.f["project"]])
        point=dict(ref="C1",net="VBUS",pcb_sha256=r["sources"]["pcb/PCB1.epcb2"],
                   mpn=r["components"]["C1"]["mpn"],source="fixture",conditions="synthetic",
                   voltage_v=5,temperature_c=25,min_effective_uf=0.9)
        for k,v in (("mpn","other"),("pcb_sha256","other"),("net","3V3"),("source",""),
                    ("min_effective_uf","1uF"),("voltage_v",float("nan"))):
            with self.assertRaises(ValueError):
                e.attach_points(deepcopy(r),[{**point,k:v}])
        with self.assertRaises(ValueError):
            e.attach_points(deepcopy(r),[point,point])
        e.attach_points(r,[point,dict(point,temperature_c=20,min_effective_uf=1)])
        row=r["regulators"][0]["bypass"][0]
        self.assertEqual([p["below_budget"] for p in row["points"]],[True,False])
        self.assertIsNone(row["effective_uf"])
        self.assertIn(["CAP_BUDGET","C1"],r["issues"])

    def test_offline_output_and_no_overwrite(self):
        p=self.projects["BoardCraft_A_Codex"]
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/"report"
            with patch.object(sys,"argv",["electrical.py",str(p.parent),"--out",str(out)]):
                e.main()
                self.assertEqual({f.name for f in out.iterdir()},{"report.json","index.html"})
                self.assertFalse(e.load(out/"report.json")["production_release"])
                with self.assertRaisesRegex(ValueError,"new output"):
                    e.main()
            with patch.object(sys,"argv",["electrical.py",str(p),"--out",str(p.parent/"test-out")]):
                with self.assertRaisesRegex(ValueError,"outside"):
                    e.main()

    def test_page_escapes_part_text(self):
        self.assertNotIn("</script><i>",e.render({"value":"</script><i>"}))


class GroundModel(unittest.TestCase):
    contacts={"a":(0.5,0.5,0.3),"b":(4.5,0.5,0.3)}

    def test_known_four_squares_and_reciprocity(self):
        r=ground_sheet.solve(box(0,0,5,1),self.contacts,[("a","b"),("b","a")],1,0.5)
        self.assertEqual(list(r.values()),[2,2])

    def test_no_crossing_a_narrow_slot(self):
        region=box(0,0,5,1).difference(box(1.9,-1,2.1,2))
        r=ground_sheet.solve(region,self.contacts,[("a","b")],1,1)
        self.assertIsNone(r["a","b"])

    def test_mixed_connectivity_and_mesh_bound(self):
        contacts={**self.contacts,"c":(1.5,0.5,0.25)}
        region=box(0,0,5,1).difference(box(1.9,-1,2.1,2))
        r=ground_sheet.solve(region,contacts,[("a","b"),("a","c")],1,1)
        self.assertEqual(r,{("a","b"):None,("a","c"):1})
        with self.assertRaisesRegex(ValueError,"too large"):
            ground_sheet.solve(region,contacts,[],0.001,1)

    def test_bottleneck_only_when_both_contacts_are_interior(self):
        shape=box(0,0,10,10).union(box(10,0,20,10)).difference(box(9,0,11,4.5)).difference(box(9,5.5,11,10))
        a,b=(5,5,1),(15,5,1)
        mark=ground_sheet.neck(shape,a,b)
        self.assertEqual(mark["width_mil"],1.0)
        self.assertEqual(mark["xy_mil"],[10,5])
        self.assertIsNone(ground_sheet.neck(box(0,0,20,10),a,b))
        self.assertIsNone(ground_sheet.neck(shape,(0.2,5,1),b))

    def test_outline_sweep_and_units(self):
        from ground_gerber import bottom
        from shapely import LineString
        raw=(e.INDEX.parent/"electrical-planes/BoardCraft_B_R2.GBL").read_bytes()
        copper=bottom(raw)
        self.assertAlmostEqual(copper.intersection(LineString([(1060,-188),(1080,-188)])).length,8.94,places=2)
        for src,repl in ((b"%MOMM",b"%MOIN"),(b"G54D10*",b"G54D99*"),(b"G36*",b"%LPC*%")):
            with self.assertRaises(ValueError):
                bottom(raw.replace(src,repl))

    def test_unstable_terminal_is_preserved(self):
        boards=e.load(e.INDEX)["boards"]
        rows=[(b["project"],p) for b in boards for p,v in b.get("plane",{}).get("paths",{}).items()
              if not v["stable"]]
        for b in boards:
            if "U1.36" in b["paths"]:
                mark=b["plane"]["paths"]["U1.36"]["neck"]
                self.assertEqual(mark["nearby_pads"],["J2.1","J2.2"])
                self.assertAlmostEqual(mark["width_mil"],0.94,places=2)
                self.assertAlmostEqual(mark["gerber_width_mil"],8.94,places=2)
        self.assertEqual(sorted(rows),[("BoardCraft_B_Codex","U1.36"),("BoardCraft_B_R2","U1.36")])


if __name__=="__main__":
    unittest.main()
