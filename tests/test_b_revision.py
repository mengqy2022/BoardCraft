"""Exercise the actual B R2 copper and delivery failure paths without starting EDA."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, ImageSequence

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import b_revision as br
import handoff


class Revision(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=br.verify()
        _,(_,cls.board,cls.pads,_,_,_,_)=br.check(br.FOLDER)

    def test_independent_project(self):
        r=self.report
        self.assertEqual((r["parts"],r["nets"],r["retained"],r["pins"]),(23,15,102,110))
        self.assertEqual(len(r["paths"]),10)
        self.assertEqual(r["teardrops"],38)
        self.assertFalse(r["production_release"])

    def test_bypass_survives_zero_drc(self):
        r=self.report
        self.assertEqual({c for c,v in r["trial_cuts"].items() if not v},{"C1","C2","C4","C12"})
        self.assertEqual(r["cuts"],dict.fromkeys(r["trial_cuts"],True))
        self.assertEqual(len(r["cuts"]),8)

    def test_open_feed_cannot_pass(self):
        board={k:t for k,t in self.board.items() if k[0]!="LINE" or t["netName"]!="3V3"}
        with self.assertRaisesRegex(ValueError,"Unpowered branch"):
            br.feed_checks(board,self.pads)

    def test_extra_feed_bypasses_both_vdda_lands(self):
        a,b=[self.pads[k][2].centroid for k in ("U2.4","U1.9")]
        board=dict(self.board)
        board["LINE","jump"]=dict(startX=a.x,startY=a.y,endX=b.x,endY=b.y,
                                  netName="3V3",layerId=1,width=10)
        checks=br.feed_checks(board,self.pads)
        self.assertFalse(checks["C13"])
        self.assertFalse(checks["C4"])

    def test_unknown_geometry_fails_closed(self):
        board=dict(self.board)
        board["POUR","power"]=dict(netName="3V3")
        with self.assertRaisesRegex(ValueError,"Unsupported power geometry"):
            br.feed_checks(board,self.pads)

    def test_clock_plane_and_signal_via(self):
        for net in ("OSC_IN","OSC_OUT"):
            self.assertGreater(self.report["clock_before"][net]["gap_mm"],0)
            self.assertEqual(self.report["clock"][net]["uncovered_mm2"],0)
            board=dict(self.board)
            board["VIA","fault"]=dict(netName=net)
            with self.assertRaisesRegex(ValueError,"Clock layer change"):
                br.clock(board)

    def test_abls_drawing(self):
        old,new=self.report["footprint"]
        self.assertEqual((old["differences"],new["differences"]),(2,0))
        self.assertEqual([p["target"]["x"] for p in new["pads"]],[-4.75,4.75])

    def test_bom_drift_rejected(self):
        real=br.csv.DictReader
        def alter(stream):
            rows=list(real(stream))
            rows[0]["Value"]="0pF"
            return rows
        with patch.object(br.csv,"DictReader",side_effect=alter):
            with self.assertRaisesRegex(ValueError,"Stale BOM"):
                br.geometry(br.FOLDER)

    def test_animations_change_inside_drawing(self):
        for name,count in [("B_SCH.gif",2),("B_PCB.gif",3)]:
            with Image.open(br.FOLDER/name) as im:
                self.assertEqual(im.n_frames,count)
                self.assertEqual(len({f.convert("RGB").crop((0,74,im.width,im.height)).tobytes()
                                      for f in ImageSequence.Iterator(im)}),count)


class Handoff(unittest.TestCase):
    def test_existing_files_protected(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(handoff,"package") as build:
            dest=Path(tmp)/"boards.zip"
            for f in (dest,dest.with_suffix(".json")):
                f.write_bytes(b"existing")
                with self.assertRaisesRegex(ValueError,"new output name"):
                    handoff.handoff(dest)
                self.assertEqual(f.read_bytes(),b"existing")
                f.unlink()
            build.assert_not_called()

    def test_no_partial_delivery_on_failed_eda(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(handoff,"package"), \
             patch.object(handoff,"verify",side_effect=RuntimeError("CLI failed")):
            with self.assertRaisesRegex(RuntimeError,"CLI failed"):
                handoff.handoff(Path(tmp)/"boards.zip")
            self.assertEqual(list(Path(tmp).iterdir()),[])

    def test_archive_hash_binding(self):
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(handoff,"package",side_effect=lambda p,native:p.write_bytes(b"archive")), \
             patch.object(handoff,"verify",return_value={"projects":dict.fromkeys("abcde"),"sha256":"stale"}):
            with self.assertRaisesRegex(ValueError,"Incomplete handoff"):
                handoff.handoff(Path(tmp)/"boards.zip")
            self.assertEqual(list(Path(tmp).iterdir()),[])


if __name__=="__main__":
    unittest.main()
