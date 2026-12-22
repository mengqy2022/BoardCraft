"""Regression for the read-only BLUE single-net candidate generator."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from blue_route_candidate import _connect, _length, _simplify, generate

ROOT = Path(__file__).resolve().parents[1]
PCB = ROOT / "examples/F_Pulse_R2/BoardCraft_F_Pulse_R2/pcb/PCB1.epcb2"
CFG = ROOT / "handoff/workbuddy-same-project/blue_config.json"


def config():
    return json.loads(CFG.read_text(encoding="utf-8"))


class Connect(unittest.TestCase):
    def test_axis_and_diagonal(self):
        self.assertEqual(_connect((0, 0), (10, 0), 0), [(0, 0), (10, 0)])
        self.assertEqual(_connect((0, 0), (10, 10), 2), [(0, 0), (10, 10)])
        self.assertEqual(_connect((0, 0), (10, 4), 2), [(0, 0), (4, 4), (10, 4)])

    def test_length_invariant(self):
        for mode in range(4):
            pts = _connect((0, 0), (30, 18), mode)
            # Any axis/45 path here is 30 mil (dominant axis) since 45 diagonals cost sqrt2.
            self.assertGreaterEqual(_length(pts), 30)

    def test_simplify_drops_collinear(self):
        self.assertEqual(_simplify([(0, 0), (5, 0), (10, 0)]), [(0, 0), (10, 0)])


class Generate(unittest.TestCase):
    @unittest.skipUnless(PCB.is_file() and CFG.is_file(), "native/config fixture required")
    def test_deterministic(self):
        a = generate(PCB, config())
        b = generate(PCB, config())
        self.assertEqual(a, b)

    @unittest.skipUnless(PCB.is_file() and CFG.is_file(), "native/config fixture required")
    def test_read_only_and_fixed_endpoints(self):
        before = PCB.read_bytes()
        r = generate(PCB, config())
        self.assertEqual(PCB.read_bytes(), before)
        self.assertEqual(r["pins"], ["U2.30", "R8.1"])
        self.assertEqual(tuple(r["endpoints"][0]), (1200, 1237))
        self.assertEqual(tuple(r["endpoints"][1]), (1570, 1514))

    @unittest.skipUnless(PCB.is_file() and CFG.is_file(), "native/config fixture required")
    def test_candidates_respect_budget_and_order(self):
        r = generate(PCB, config())
        for c in r["candidates"]:
            self.assertEqual(c["vias"], 2)
            self.assertGreater(c["length_mm"], 0)
        lengths = [c["length_mm"] for c in r["candidates"]]
        self.assertEqual(lengths, sorted(lengths))

    def test_no_solution(self):
        cfg = config()
        cfg["via1_candidates"] = [[1, 1]]
        cfg["via2_candidates"] = [[2, 2]]
        self.assertEqual(generate(PCB, cfg)["candidate_count"], 0)

    @unittest.skipUnless(PCB.is_file() and CFG.is_file(), "native/config fixture required")
    def test_clearance_never_degrades(self):
        r = generate(PCB, config())
        self.assertAlmostEqual(r["baseline_min_gap_mil"], 9.217, places=3)
        for c in r["candidates"]:
            self.assertTrue(c["clearance_non_degrading"])
            self.assertGreaterEqual(c["min_gap_mil"] + 0.001, r["baseline_min_gap_mil"])
            for net, gap in r["baseline_per_net_gap_mil"].items():
                if gap < 80.0:
                    self.assertGreaterEqual(
                        c["per_net_gap_mil"].get(net, float("inf")) + 0.001, gap)
        # The formerly preferred 13.785342 mm route lost 0.76 mil clearance.
        self.assertFalse(any(c["length_mm"] == 13.785342 for c in r["candidates"]))

    @unittest.skipUnless(PCB.is_file() and CFG.is_file(), "native/config fixture required")
    def test_via_drill_never_sits_on_pad(self):
        for c in generate(PCB, config())["candidates"]:
            self.assertFalse(c["via_on_pad"])

    @unittest.skipUnless(PCB.is_file() and CFG.is_file(), "native/config fixture required")
    def test_codex_recommended_route_survives(self):
        hits = [c for c in generate(PCB, config())["candidates"]
                if c["via1"] == [1254, 1414] and c["via2"] == [1520, 1514]
                and c["bottom"] == [[1254, 1414], [1420, 1414], [1520, 1514]]]
        self.assertEqual(len(hits), 1)
        self.assertAlmostEqual(hits[0]["length_mm"], 14.142438, places=6)
        self.assertAlmostEqual(hits[0]["min_gap_mil"], 9.217, places=3)


if __name__ == "__main__":
    unittest.main()
