"""Regression for BLUE candidate application and diff rendering. All mutations stay in a temp dir."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from blue_route_apply import apply
from blue_route_diff import diff
from contest_pins import native, records

ROOT = Path(__file__).resolve().parents[1]
PCB = ROOT / "examples/F_Pulse_R2/BoardCraft_F_Pulse_R2/pcb/PCB1.epcb2"
SELECTED = ROOT / "handoff/workbuddy-same-project/selected.json"


def candidate():
    import json
    return json.loads(SELECTED.read_text(encoding="utf-8"))


def counts(path):
    uid, b, fp = native(Path(path), "PCB", "FOOTPRINT")
    lines = records(b, "LINE")
    blue = [v for v in lines.values() if v.get("netName") == "BLUE"]
    other = {k: (v.get("netName"), v.get("layerId"), v.get("startX"),
                 v.get("startY"), v.get("endX"), v.get("endY"), v.get("width"))
             for k, v in lines.items() if v.get("netName") != "BLUE"}
    vias = records(b, "VIA")
    return dict(blue=len(blue), other=other,
                blue_vias=sum(1 for v in vias.values() if v.get("netName") == "BLUE"),
                other_vias={k: (v.get("netName"), v["centerX"], v["centerY"])
                            for k, v in vias.items() if v.get("netName") != "BLUE"})


class Apply(unittest.TestCase):
    @unittest.skipUnless(PCB.is_file() and SELECTED.is_file(), "native fixture required")
    def test_only_blue_changes_and_source_untouched(self):
        before = PCB.read_bytes()
        a = counts(PCB)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "after.epcb2"
            rec = apply(PCB, candidate(), out)
            stream = out.read_text(encoding="utf-8").splitlines()
            for line in stream[:-1]:
                self.assertTrue(line.endswith("|") and not line.endswith("||"), line[:80])
            for line in stream:
                self.assertFalse(line.endswith("||"), line[:80])
            b = counts(out)
            self.assertEqual(PCB.read_bytes(), before, "source must stay read-only")
            self.assertEqual(rec["output_sha256"], __import__("hashlib").sha256(out.read_bytes()).hexdigest())
            self.assertEqual(a["blue"], b["blue"])
            self.assertEqual(a["blue_vias"], b["blue_vias"], "via count must not increase")
            self.assertEqual(a["other"], b["other"], "non-target traces must be frozen")
            self.assertEqual(a["other_vias"], b["other_vias"], "non-target vias must be frozen")
            self.assertEqual(len(rec["removed"]), 12)
            self.assertEqual(len(rec["added"]), 8)

    @unittest.skipUnless(PCB.is_file() and SELECTED.is_file(), "native fixture required")
    def test_diff_is_symmetric_and_bounded(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "after.epcb2"
            apply(PCB, candidate(), out)
            d = diff(PCB, out)
            self.assertEqual(len(d["blue_removed"]), 6)
            self.assertEqual(len(d["blue_added"]), 6)
            self.assertEqual(len(d["blue_via_removed"]), 2)
            self.assertEqual(len(d["blue_via_added"]), 2)
            self.assertEqual(d["context_other"], diff(out, PCB)["context_other"])


if __name__ == "__main__":
    unittest.main()
