"""Offline tests for F5 live orchestration entry (boardcraft.py live)."""
import json
from pathlib import Path
import sys
from io import StringIO
from tempfile import TemporaryDirectory
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import boardcraft
import rule_map as rm


def _args(**kw):
    defaults = dict(project=None, out=None, report=None, rules=None, case=None,
                    page=None, no_rules=False, evaluate=False, plane=False,
                    loads=None, cap_points=None, package=None, transfer=False,
                    native=False, lab=False)
    defaults.update(kw)
    return type("Args", (), defaults)()


class FakeSession:
    def __init__(self, drc=None, netname=None, fail_page=False):
        self._drc = drc
        self._netname = netname
        self.fail_page = fail_page
        self.opened = []
        self.closed = False

    def open_page(self, kind="schematic", name=None):
        self.opened.append((kind, name))
        if self.fail_page:
            raise RuntimeError("NO_PAGES")
        return {"tabId": "tab-1", "kind": kind, "name": name}

    def drc(self, kind="schematic"):
        return self._drc

    def netname(self):
        return self._netname


class Plan(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.project = self.root / "proj" / "P.eprj3"
        self.project.parent.mkdir()
        self.project.write_text("{}", encoding="utf-8")
        self.out = self.root / "live-out"

    def tearDown(self):
        self.tmp.cleanup()

    def test_default_and_full_chain_order(self):
        self.assertEqual(boardcraft._live_plan(_args(project=self.project)), ["rules"])
        self.assertEqual(boardcraft._live_plan(_args(project=self.project, out=self.out,
                                                     evaluate=True, package=self.root / "a.zip",
                                                     lab=True)),
                         ["rules", "quality", "electrical", "package", "lab"])
        self.assertEqual(boardcraft._live_plan(_args(project=self.project, out=self.out,
                                                     evaluate=True, no_rules=True)),
                         ["quality", "electrical"])

    def test_invalid_flag_combinations_rejected(self):
        cases = [
            _args(project=self.project, no_rules=True),
            _args(project=self.project, no_rules=True, rules="PCB-V08", lab=True),
            _args(project=self.project, out=self.out, plane=True),
            _args(project=self.project, out=self.out, loads=self.project, lab=True),
            _args(project=self.project, transfer=True),
            _args(project=self.project, native=True, lab=True),
            _args(project=self.project, out=self.project.parent / "inside"),
            _args(project=self.project, out=self.out, package=self.root / "bad.txt", lab=True),
        ]
        for args in cases:
            with self.assertRaises(ValueError):
                boardcraft._live_plan(args)
        self.out.mkdir()
        with self.assertRaisesRegex(ValueError, "--out 须为新目录"):
            boardcraft._live_plan(_args(project=self.project, out=self.out))

    def test_project_outside_checks_for_report(self):
        report = self.project.parent / "live.json"
        with self.assertRaisesRegex(ValueError, "--report 须在输入工程目录之外"):
            boardcraft._live_plan(_args(project=self.project, report=report, lab=True))


class Orchestration(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.project = self.root / "proj" / "P.eprj3"
        self.project.parent.mkdir()
        self.project.write_text("{}", encoding="utf-8")
        self.out = self.root / "live-out"

    def tearDown(self):
        self.tmp.cleanup()

    def test_stages_run_serially_in_one_report(self):
        order, active = [], {"session": False}

        def make_stage(name, status="pass"):
            def fn(args):
                self.assertFalse(active["session"], f"nested EDA session in {name}")
                order.append(name)
                return status, {"stage": name}
            return fn

        stages = {k: make_stage(k) for k in boardcraft.STAGES}
        args = _args(project=self.project, out=self.out, evaluate=True,
                     package=self.root / "a.zip", lab=True)
        with patch.dict(boardcraft.STAGES, stages):
            report = boardcraft.run_live(args)
        self.assertEqual(order, ["rules", "quality", "electrical", "package", "lab"])
        self.assertEqual(report["kind"], "boardcraft_live")
        self.assertEqual(report["summary"], {"pass": 5, "fail": 0, "blocked": 0, "skipped": 0})
        self.assertEqual(report["status"], "pass")
        self.assertEqual(report["failed_stages"], [])
        self.assertFalse(report["production_release"])
        self.assertIn("origin:cli", report["session_policy"])
        self.assertEqual(json.loads((self.out / "live.json").read_text(encoding="utf-8")), report)

    def test_blocked_or_failed_stage_is_not_hidden_by_other_passes(self):
        stages = {k: (lambda args: ("pass", {})) for k in boardcraft.STAGES}
        stages["rules"] = lambda args: ("blocked", {"error": "missing evidence"})
        args = _args(project=self.project, out=self.out, report=self.root / "r.json",
                     evaluate=True)
        with patch.dict(boardcraft.STAGES, stages):
            report = boardcraft.run_live(args)
            code = boardcraft.main(["live", "--project", str(self.project),
                                    "--out", str(self.root / "other"), "--evaluate"])
        self.assertEqual(report["summary"]["blocked"], 1)
        self.assertEqual(report["summary"]["pass"], 2)
        self.assertEqual(report["status"], "hold")
        self.assertEqual(report["failed_stages"], ["rules"])
        self.assertFalse(report["production_release"])
        self.assertEqual(json.loads((self.root / "r.json").read_text(encoding="utf-8")), report)
        self.assertEqual(code, 2)

    def test_stage_exception_becomes_fail_and_remaining_stages_run(self):
        order = []

        def boom(args):
            order.append("rules")
            raise RuntimeError("EDA unavailable")

        def ok(name):
            def fn(args):
                order.append(name)
                return "pass", {}
            return fn

        stages = {"rules": boom, "lab": ok("lab")}
        args = _args(project=self.project, lab=True, no_rules=False)
        with patch.dict(boardcraft.STAGES, stages):
            report = boardcraft.run_live(args)
        self.assertEqual(order, ["rules", "lab"])
        self.assertEqual(report["stages"][0]["status"], "fail")
        self.assertIn("EDA unavailable", report["stages"][0]["detail"]["error"])
        self.assertEqual(report["stages"][1]["status"], "pass")

    def test_cli_exit_zero_when_all_pass(self):
        stages = {k: (lambda args: ("pass", {})) for k in boardcraft.STAGES}
        buf = StringIO()
        with patch.dict(boardcraft.STAGES, stages), redirect_stdout(buf):
            code = boardcraft.main(["live", "--project", str(self.project),
                                    "--out", str(self.out), "--evaluate"])
        self.assertEqual(code, 0)
        self.assertTrue((self.out / "live.json").is_file())
        text = buf.getvalue()
        self.assertIn("3/3 阶段通过", text)
        self.assertIn("报告：", text)
        self.assertIn("HOLD", text)


class RulesStage(unittest.TestCase):
    def test_reuses_f1_session_and_reports_live_verdict(self):
        good = FakeSession(drc={"total": 0, "counts": {"error": 0, "fatal": 0, "warn": 0, "other": 0}},
                           netname={"pass": True, "wireCount": 3})
        cm = type("CM", (), {"__enter__": lambda self: good,
                             "__exit__": lambda self, *a: False})()
        args = _args(project=Path("probe.eprj3"), rules="CERT-SCH-05,CERT-SCH-07", page="P1")
        with patch("eda_driver.session", return_value=cm) as ctor:
            status, detail = boardcraft._stage_rules(args)
        self.assertEqual(status, "pass")
        self.assertEqual(detail["summary"]["pass"], 2)
        self.assertEqual(good.opened, [("schematic", "P1")])
        ctor.assert_called_once_with(args.project)

    def test_page_open_error_is_reported_verbatim(self):
        bad = FakeSession(fail_page=True)
        cm = type("CM", (), {"__enter__": lambda self: bad,
                             "__exit__": lambda self, *a: False})()
        args = _args(project=Path("probe.eprj3"), rules="CERT-SCH-05")
        with patch("eda_driver.session", return_value=cm):
            status, detail = boardcraft._stage_rules(args)
        self.assertIn("NO_PAGES", detail["page_error"])
        self.assertIn(status, ("blocked", "fail"))

    def test_input_missing_is_blocked_not_pass(self):
        args = _args(project=Path("probe.eprj3"), rules="PCB-V08,CERT-SCH-05")
        cm = type("CM", (), {
            "__enter__": lambda self: FakeSession(drc={"total": 0}),
            "__exit__": lambda self, *a: False})()
        with patch("eda_driver.session", return_value=cm):
            status, detail = boardcraft._stage_rules(args)
        self.assertEqual(status, "blocked")
        self.assertEqual(detail["summary"]["blocked"], 1)
        self.assertEqual(detail["summary"]["pass"], 1)


class DerivedStages(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.project = self.root / "P.eprj3"
        self.project.write_text("{}", encoding="utf-8")
        self.out = self.root / "out"

    def tearDown(self):
        self.tmp.cleanup()

    def test_quality_stage_reports_veto_as_fail(self):
        data = {"boards": [{"project": "P", "summary": {
            "earned": 10, "assessed": 20, "coverage": 0.5, "veto": True}}]}
        args = _args(project=self.project, out=self.out)
        with patch("quality.single", return_value=data) as fn:
            status, detail = boardcraft._stage_quality(args)
        self.assertEqual(status, "fail")
        self.assertTrue(detail["boards"][0]["veto"])
        fn.assert_called_once_with(self.project, self.out / "quality", live=True, plane=False)

    def test_electrical_stage_writes_report(self):
        board = {"project": "P", "pin_count": 12, "paths": {}, "issues": []}
        args = _args(project=self.project, out=self.out, plane=False, loads=None, cap_points=None)
        with patch("electrical.load", return_value={"assumptions": {}, "evidence": {}}), \
             patch("electrical.single", return_value=(board, {"pins": 12}, None)):
            status, detail = boardcraft._stage_electrical(args)
        self.assertEqual(status, "pass")
        self.assertEqual(detail["pin_count"], 12)
        self.assertTrue((self.out / "electrical" / "report.json").is_file())
        self.assertTrue((self.out / "electrical" / "cli.json").is_file())

    def test_package_and_lab_stages(self):
        dest = self.root / "bundle.zip"
        args = _args(package=dest, transfer=True, native=False)
        def fake_package(path, transfer=False, native=False):
            path.write_bytes(b"PK\x03\x04")
        with patch("package_pulse.package", side_effect=fake_package):
            status, detail = boardcraft._stage_package(args)
        self.assertEqual(status, "pass")
        self.assertEqual(detail["transfer"], True)
        self.assertEqual(len(detail["sha256"]), 64)

        lab = {"trials": {"a": [{"value": 1}], "b": [{"value": 2}, {"value": 3}]}}
        with patch("pulse_lab.replay", return_value=lab), patch("pulse_lab.verify"):
            status, detail = boardcraft._stage_lab(args)
        self.assertEqual(status, "pass")
        self.assertEqual((detail["scenarios"], detail["cases"]), (2, 3))
        self.assertFalse(detail["live_eda"])


class CliDiscovery(unittest.TestCase):
    def test_explicit_cli_has_highest_priority(self):
        explicit = Path("/opt/lceda-pro/lceda-pro")
        got = boardcraft.resolve_cli(explicit=explicit,
                                     environ={boardcraft.CLI_ENV: "D:/env/lceda-pro.exe"},
                                     which=lambda name: "/usr/bin/lceda-pro")
        self.assertEqual(got, explicit)

    def test_env_wins_over_path(self):
        env_cli = "D:/env/lceda-pro.exe"
        got = boardcraft.resolve_cli(environ={boardcraft.CLI_ENV: env_cli},
                                     which=lambda name: "/usr/bin/lceda-pro")
        self.assertEqual(got, Path(env_cli))

    def test_path_and_common_install_fallback(self):
        got = boardcraft.resolve_cli(environ={}, which=lambda name: "/usr/bin/lceda-pro"
                                      if name == "lceda-pro" else None)
        self.assertEqual(got, Path("/usr/bin/lceda-pro"))
        got = boardcraft.resolve_cli(environ={}, which=lambda name: None,
                                     exists=lambda p: p.name == "lceda-pro.exe")
        self.assertIsNotNone(got)
        self.assertEqual(got.name, "lceda-pro.exe")
        self.assertIsNone(boardcraft.resolve_cli(environ={}, which=lambda name: None,
                                                 exists=lambda p: False))

    def test_run_live_injects_cli_env_for_lazy_driver_import(self):
        exe = Path("E:/custom/lceda-pro/lceda-pro.exe")
        seen = {}

        def stage(args):
            seen["cli"] = __import__("os").environ.get(boardcraft.CLI_ENV)
            return "pass", {}

        with patch.dict(__import__("os").environ, {}, clear=False), \
             patch.dict(boardcraft.STAGES, {"lab": stage}):
            report = boardcraft.run_live(_args(cli=exe, lab=True, no_rules=True))
        self.assertEqual(seen["cli"], str(exe))
        self.assertEqual(report["cli"], str(exe))

    def test_doctor_reports_offline_dependencies(self):
        result = boardcraft.doctor()
        for key in ("python", "platform", "dependencies", "cli_env", "cli",
                    "offline_ready", "live_ready"):
            self.assertIn(key, result)
        self.assertTrue(result["offline_ready"])
        self.assertEqual(result["cli_env"], "LCEDA_PRO_CLI")


if __name__ == "__main__":
    unittest.main()
