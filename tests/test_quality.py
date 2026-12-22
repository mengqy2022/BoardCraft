"""Quality policy and independent counterexamples. All mutations remain in memory."""
from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from shapely import box
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import quality as q
import electrical as e
from package_pulse import native_files


class Weighting(unittest.TestCase):
    def setUp(self):
        self.rows={k:{"status":"pass"} for k in q.CHECKS}

    def test_weight_budget(self):
        r=q.summarize(self.rows)
        self.assertEqual(len(r["groups"]),8)
        self.assertEqual(len(self.rows),29)
        self.assertEqual(r["earned"],100)
        self.assertEqual(r["bounds"],[100,100])

    def test_unknown_is_not_credit(self):
        self.rows["budget"]["status"]="pending"
        self.rows["warn"]["status"]="fail"
        r=q.summarize(self.rows)
        self.assertEqual((r["assessed"],r["earned"],r["bounds"]),(97,94,[94,97]))

    def test_exclusion_changes_denominator_only(self):
        self.rows["diff"]["status"]="na"
        r=q.summarize(self.rows)
        self.assertEqual(r["applicable"],95)
        self.assertEqual(r["coverage"],100)
        self.rows["drc"]["status"]="na"
        with self.assertRaises(ValueError):
            q.summarize(self.rows)

    def test_no_score_without_evidence(self):
        r=q.summarize({k:dict(status="pending") for k in q.CHECKS})
        self.assertIsNone(r["score"])
        self.assertIsNone(r["bounds"])

    def test_no_missing_or_invented_status(self):
        self.rows["rat"]["status"]="skipped"
        with self.assertRaises(ValueError):
            q.summarize(self.rows)
        del self.rows["rat"]
        with self.assertRaises(ValueError):
            q.summarize(self.rows)

    def test_each_veto_beats_all_other_points(self):
        for k,row in q.CHECKS.items():
            if row[-1]:
                rows=deepcopy(self.rows)
                rows[k]["status"]="fail"
                r=q.summarize(rows)
                self.assertEqual(r["veto"],[k])
                self.assertIsNone(r["score"])
                self.assertIsNone(r["bounds"])


class Measurements(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths={f.stem:f for f,_ in native_files() if f.suffix==".eprj3"}
        cls.data=q.load(q.DATA)
        cls.saved={b["project"]:b for b in cls.data["boards"]}
        cls.s=e.snapshot(cls.paths["BoardCraft_B_R2"])
        cls.inv=q.load(cls.s["root"].parent/"evidence/inventory.json")
        cls.db=e.load(e.LIB)
        cls.report=e.analyze(cls.s,cls.db,q.load(q.CLI)["projects"][cls.s["project"]])

    def test_current_inputs(self):
        self.assertEqual(self.paths.keys(),self.saved.keys())
        self.assertEqual(sum(b["stats"]["pins"] for b in self.saved.values()),506)
        for name,b in self.saved.items():
            self.assertEqual(b["summary"],q.summarize(b["checks"]))
            self.assertFalse(b["production_release"])
            self.assertEqual(b["sources"],e.snapshot(self.paths[name])["files"])
            self.assertEqual(len(b["scene"]["lines"]),b["stats"]["lines"])
            self.assertFalse(b["summary"]["veto"])

    def test_archived_rule_and_drc_difference(self):
        a,b=self.data["trials"]
        self.assertEqual(a["steps"][2]["errors"],0)
        self.assertEqual(a["steps"][2]["veto"],["width"])
        self.assertEqual(b["steps"][2]["errors"],5)
        self.assertEqual(b["steps"][2]["veto"],["drc","width"])
        for t in (a,b):
            self.assertEqual(t["steps"][0],t["steps"][-1])

    def test_actual_changes_across_b_revisions(self):
        a,b=self.saved["BoardCraft_B_Codex"],self.saved["BoardCraft_B_R2"]
        for k in ("visible","bypass"):
            self.assertEqual([v["checks"][k]["status"] for v in (a,b)],["fail","pass"])
        self.assertIn("网表及引脚",q.compare(a,b)["reasons"])
        self.assertIsNone(q.compare(a,b)["delta"])

    def test_pulse_footprint_change_prevents_ranking(self):
        a,b=self.saved["BoardCraft_F_Pulse"],self.saved["BoardCraft_F_Pulse_R2"]
        self.assertIn("器件与封装",q.compare(a,b)["reasons"])
        self.assertEqual(b["checks"]["clear"]["status"],"pass")
        self.assertEqual(b["checks"]["fab"]["status"],"pending")

    def test_same_basis_and_veto(self):
        a=self.saved["BoardCraft_F_Pulse_R2"]
        b=deepcopy(a)
        b["checks"]["visible"]["status"]="fail"
        b["summary"]=q.summarize(b["checks"])
        self.assertLess(q.compare(a,b)["delta"],0)
        b["checks"]["rat"]["status"]="fail"
        b["summary"]=q.summarize(b["checks"])
        self.assertIsNone(q.compare(a,b)["delta"])

    def test_unequal_evidence_or_process(self):
        a=self.saved["BoardCraft_F_Pulse_R2"]
        b=deepcopy(a)
        b["checks"]["visible"]["status"]="pending"
        b["summary"]=q.summarize(b["checks"])
        self.assertIsNone(q.compare(a,b)["delta"])
        a=deepcopy(a)
        a["basis"]["制造验收依据"]=None
        self.assertIsNone(q.compare(a,a)["delta"])

    def test_8mil_on_active_rail(self):
        s=deepcopy(self.s)
        k=next(i for i,t in e.records(s["board"],"LINE").items() if t["netName"]=="5V")
        s["board"]["LINE",k]["width"]=8
        b=q.assess(s,e.analyze(s,self.db),self.inv)
        self.assertIn("width",b["summary"]["veto"])
        self.assertEqual(b["stats"]["narrow_ids"],[k])

    def test_underrated_capacitor(self):
        s=deepcopy(self.s)
        s["parts"]["C1"]["Voltage Rating"]="2.5V"
        b=q.assess(s,e.analyze(s,self.db),self.inv)
        self.assertIn("rating",b["summary"]["veto"])
        self.assertIn("C1",b["checks"]["rating"]["detail"])

    def test_short_between_supply_and_ground(self):
        s=deepcopy(self.s)
        s["nets"]["U1.24"]="GND"
        b=q.assess(s,e.analyze(s,self.db),self.inv)
        self.assertIn("domain",b["summary"]["veto"])
        self.assertIn("U1.24",b["checks"]["domain"]["detail"])

    def test_unrouted_and_drc_groups(self):
        r=deepcopy(self.report)
        r["cli"].update(pcb=1,rat=1)
        self.assertEqual(q.assess(self.s,r)["summary"]["veto"],["drc","rat"])

    def test_silk_font_and_visibility(self):
        s=deepcopy(self.s)
        v=next(r for r in e.records(s["board"],"ATTR").values() if r["key"]=="Designator")
        v["fontFamily"]="Other"
        self.assertEqual(q.assess(s,self.report)["checks"]["arial"]["status"],"fail")
        v["valueVisible"]=False
        self.assertEqual(q.assess(s,self.report)["checks"]["visible"]["status"],"fail")

    def test_bend_vs_real_connection(self):
        def t(x,y,w):
            return dict(netName="GND",layerId=1,startX=x,startY=y,endX=0,endY=0,width=w)
        lines={"a":t(-10,0,20),"b":t(0,10,10)}
        self.assertEqual(len(q.segment_changes(lines,{},[])),1)
        pads={"C1.1":("GND",1,box(-1,-1,1,1))}
        self.assertFalse(q.segment_changes(lines,pads,[]))
        self.assertFalse(q.segment_changes(lines,{},[dict(centerX=0,centerY=0,viaDiameter=12,netName="GND")]))
        self.assertFalse(q.segment_changes(dict(lines,c=t(10,0,20)),{},[]))

    def test_outline_missing_or_off_board(self):
        s=deepcopy(self.s)
        t=next(r for r in e.records(s["board"],"POLY").values() if r["layerId"]==11)
        t["path"]=["R",100,-100,400,200,0,0]
        self.assertIn("inside",q.assess(s,self.report)["summary"]["veto"])
        t["path"]=["ARC"]
        self.assertEqual(q.assess(s,self.report)["checks"]["inside"]["status"],"pending")

    def test_same_net_pads_cannot_overlap(self):
        s=deepcopy(self.s)
        ids={v:k for k,v in e.attrs(s["board"],"Designator").items()}
        c1,c2=[s["board"]["COMPONENT",ids[x]] for x in ("C1","C2")]
        c2.update({k:c1[k] for k in ("x","y","angle")})
        self.assertIn("pads",q.assess(s,self.report)["summary"]["veto"])

    def test_stale_stage_rejected(self):
        stage=q.load(self.s["root"].parent/"evidence/stage-final.json")
        stage["artifacts"]["pcb"]["sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"Stale"):
            q.bind_stage(self.s,self.inv,stage,q.load(q.GATE))

    def test_shifted_mesh(self):
        contact={"a":(.5,.5,.45),"b":(4.5,.5,.45)}
        for offset in ((.5,.5),(.25,.25)):
            self.assertEqual(q.ground_sheet.solve(box(0,0,5,1),contact,[("a","b")],1,.5,offset)["a","b"],2)
        with self.assertRaisesRegex(ValueError,"offset"):
            q.ground_sheet.solve(box(0,0,5,1),contact,[("a","b")],1,.5,(1,0))
        r=self.saved["BoardCraft_B_R2"]["mesh"]["paths"]["U1.36"]
        self.assertGreater(r["spread_pct"],30)
        self.assertFalse(r["stable"])

    def test_unsupported_project_is_not_a_pass(self):
        s=deepcopy(self.s)
        s["layers"]=[1,2,15,16]
        b=q.assess(s,e.analyze(s,self.db))
        for k in ("pins","pads","inside","segment","width","stage"):
            self.assertEqual(b["checks"][k]["status"],"pending")

    def test_private_offline_reports(self):
        p=self.paths["BoardCraft_A_Codex"]
        with TemporaryDirectory() as tmp:
            dest=Path(tmp)/"review"
            data=q.single(p,dest,other=self.s["root"])
            self.assertEqual(set(f.name for f in dest.iterdir()),{"quality.json","index.html"})
            self.assertIsNone(data["pairs"]["0/1"]["delta"])
            self.assertIsNone(data["boards"][0]["cli"])
            with self.assertRaisesRegex(ValueError,"new directory"):
                q.single(p,dest)
            with self.assertRaisesRegex(ValueError,"Output inside"):
                q.single(p,p.parent/"should-not-exist")
            with self.assertRaisesRegex(ValueError,"needs --live"):
                q.single(p,Path(tmp)/"other",plane=True)

    def test_no_active_markup_from_project(self):
        self.assertNotIn("</script><b>",q.render({"project":"</script><b>"}))


if __name__=="__main__":
    unittest.main()
