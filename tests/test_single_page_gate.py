"""Offline regressions for the project-independent single-page gate (F2)."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import contest_pins
import project_gate
import single_page_gate as spg


GENERIC_ARTIFACTS = {
    "inventory": "stage-inventory.json",
    "classification": "inventory.json",
    "geometry": "geometry.json",
    "sch_drc": "schematic.json",
    "pcb_drc": "pcb.json",
    "gate": "gate.json",
    "plan": "rules.json",
    "names": "names.json",
    "schematic": "../BoardCraft_F_Pulse/sch/Main/P1.esch2",
    "pcb": "../BoardCraft_F_Pulse/pcb/PCB1.epcb2",
}


class GenericGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = ROOT / "examples/F_Pulse"
        cls.policy = contest_pins.load(ROOT / "profiles/contest-examples.json")["BoardCraft_F_Pulse"]
        cls.spec = spg.StageSpec("final", GENERIC_ARTIFACTS,
                                 waivers=frozenset({"PCB-P10", "PCB-L18", "PCB-R18", "PCB-R14/R17"}),
                                 trial_supply_count=7)

    def test_generic_stage_passes_without_pulse_cam_or_bom(self):
        seen = []
        real_load = contest_pins.load

        def tracing_load(path):
            seen.append(Path(path).name)
            return real_load(path)

        src, report, geom, board = spg.verify_stage(
            self.folder, "final", self.policy, self.spec,
            load=tracing_load, sha=contest_pins.sha, require=contest_pins.require)
        self.assertEqual(src.name, "PCB1.epcb2")
        self.assertEqual(report["project"], "BoardCraft_F_Pulse")
        self.assertEqual(len(geom["positions"]), len(report["components"]))
        for forbidden in ("bom.json", "cam.json", "copper.json", "first_pass.json",
                          "Pulse_R1_Review.zip", "before-teardrops.epcb2"):
            self.assertNotIn(forbidden, seen)

    def test_module_has_no_pulse_specific_imports(self):
        import re
        source = (ROOT / "tools/single_page_gate.py").read_text(encoding="utf-8")
        imports = re.findall(r"^\s*(?:import|from)\s+([A-Za-z0-9_.]+)", source, re.M)
        for forbidden in ("pulse_geometry", "pulse_revision", "pulse_preflight"):
            self.assertNotIn(forbidden, imports)
        for literal in ("Pulse_R1_Review", "USB1"):
            self.assertNotIn(literal, source)

    def test_artifact_path_escape_rejected(self):
        read = contest_pins.load

        def escape(path):
            v = read(path)
            if path.name == "stage-final.json":
                v["artifacts"]["geometry"]["path"] = "../../outside.json"
            return v

        with patch.object(contest_pins, "load", side_effect=escape):
            with self.assertRaisesRegex(ValueError, "Outside case or missing geometry"):
                spg.verify_stage(self.folder, "final", self.policy, self.spec,
                                 load=contest_pins.load, sha=contest_pins.sha,
                                 require=contest_pins.require)

    def test_stale_artifact_sha_rejected(self):
        real = contest_pins.sha
        with patch.object(contest_pins, "sha", side_effect=lambda p:
                          "0" * 64 if p.name == "geometry.json" else real(p)):
            with self.assertRaisesRegex(ValueError, "Stale final geometry"):
                spg.verify_stage(self.folder, "final", self.policy, self.spec,
                                 load=contest_pins.load, sha=contest_pins.sha,
                                 require=contest_pins.require)

    def test_waivers_and_required_checks(self):
        read = contest_pins.load

        def waive(path):
            v = read(path)
            if path.name == "stage-final.json":
                v["checks"]["PCB-R07"]["status"] = "not_applicable"
            return v

        strict = spg.StageSpec("final", GENERIC_ARTIFACTS,
                               waivers=self.spec.waivers,
                               required_checks=frozenset({"PCB-R07"}))
        with patch.object(contest_pins, "load", side_effect=waive):
            with self.assertRaisesRegex(ValueError, "Unexpected final waiver"):
                spg.verify_stage(self.folder, "final", self.policy, self.spec,
                                 load=contest_pins.load, sha=contest_pins.sha,
                                 require=contest_pins.require)
            permissive = spg.StageSpec("final", GENERIC_ARTIFACTS,
                                       waivers=self.spec.waivers | {"PCB-R07"},
                                       required_checks=frozenset({"PCB-R07"}))
            with self.assertRaisesRegex(ValueError, "Required final check PCB-R07"):
                spg.verify_stage(self.folder, "final", self.policy, permissive,
                                 load=contest_pins.load, sha=contest_pins.sha,
                                 require=contest_pins.require)

    def test_geometry_limits_are_configurable(self):
        tight = spg.StageSpec("final", GENERIC_ARTIFACTS,
                              waivers=self.spec.waivers,
                              limits=dict(spg.DEFAULT_LIMITS, tool_gap_mm=99))
        with self.assertRaisesRegex(ValueError, "Assembly conflict"):
            spg.verify_stage(self.folder, "final", self.policy, tight,
                             load=contest_pins.load, sha=contest_pins.sha,
                             require=contest_pins.require)

    def test_sequence_format_and_pulse_adapter_equivalence(self):
        layout = contest_pins.load(self.folder / "evidence/stage-layout.json")
        final = contest_pins.load(self.folder / "evidence/stage-final.json")
        spg.verify_sequence(self.folder, layout, final, self.policy,
                            load=contest_pins.load, sha=contest_pins.sha,
                            require=contest_pins.require)
        spg.verify_format(self.folder / "evidence",
                          load=contest_pins.load, require=contest_pins.require)
        # The Pulse adapter still reports the same engineering result.
        self.assertEqual(project_gate.run(self.folder)["checks"]["engineering"]["physical_paths"], 117)
        self.assertEqual(project_gate.pulse_spec("BoardCraft_F_Pulse_R2").stages["final"].stage, "final")


if __name__ == "__main__":
    unittest.main()
