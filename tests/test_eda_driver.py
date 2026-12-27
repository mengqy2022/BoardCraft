"""Offline regressions for the generic F1 session driver."""
import base64
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import eda_cli
import eda_driver

PNG = base64.b64encode(eda_driver.PNG_MAGIC + b"fake-png-body").decode("ascii")


def env(value, ok=True):
    return {"ok": ok, "value": value}


def cli_row(sid="s-1", path=None, origin="cli", headless=True, status="open"):
    return {"sessionId": sid, "origin": origin, "headless": headless,
            "path": str(path or Path("D:/tmp/Demo.eprj3")), "status": status}


class Helpers(unittest.TestCase):
    def test_normalize_flat_and_point_lists(self):
        self.assertEqual(eda_driver.normalize_points([10, 20, 30, 20]),
                         [10.0, 20.0, 30.0, 20.0])
        self.assertEqual(eda_driver.normalize_points([[10, 20], [30, 20], [30, 40]]),
                         [10.0, 20.0, 30.0, 20.0, 30.0, 40.0])

    def test_normalize_rejects_diagonal_and_short(self):
        with self.assertRaisesRegex(RuntimeError, "horizontal nor vertical"):
            eda_driver.normalize_points([0, 0, 10, 10])
        with self.assertRaisesRegex(RuntimeError, "at least two"):
            eda_driver.normalize_points([0, 0])
        with self.assertRaisesRegex(RuntimeError, "point"):
            eda_driver.normalize_points([0, 0, 1, 2, 3])

    def test_classify_drc_does_not_hide_violations(self):
        items = [{"type": "fatalError"}, {"type": "error"}, {"type": "warn"},
                 {"type": "unknown"}, "plain-string"]
        out = eda_driver.classify_drc(items)
        self.assertEqual(out["counts"], {"fatal": 1, "error": 1, "warn": 1, "other": 2})
        self.assertFalse(out["clean"])

    def test_extract_pins_rejects_duplicate_designator(self):
        raw = {"components": {"a": {"props": {"Designator": "U1"},
                                    "pinInfoMap": {"1": {"net": "VCC"}}},
                              "b": {"props": {"Designator": "U1"},
                                    "pinInfoMap": {"2": {"net": "GND"}}}}}
        with self.assertRaisesRegex(RuntimeError, "ambiguous designator U1"):
            eda_driver.extract_pins(json.dumps(raw))
        single = {"components": {"a": raw["components"]["a"]}}
        self.assertEqual(eda_driver.extract_pins(json.dumps(single)), {"U1": {"1": "VCC"}})


class Primitives(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.project = Path(self.tmp.name) / "Demo.eprj3"
        self.project.write_text("{}", encoding="utf-8")
        self.s = eda_driver.Session("s-1", self.project, timeout=1000)

    def tearDown(self):
        self.tmp.cleanup()

    def _reply(self, value):
        return env(value), "", ""

    def test_open_page_stores_tab_and_rejects_bad_reply(self):
        value = {"ok": True, "kind": "schematic", "tabId": "tab-1",
                 "pageUuid": "page-1", "name": "P1", "pageCount": 1}
        with mock.patch.object(eda_cli, "run", return_value=self._reply(value)) as r:
            out = self.s.open_page("schematic", name="P1")
        self.assertEqual(out["tabId"], "tab-1")
        self.assertEqual(self.s.tab_id, "tab-1")
        self.assertEqual(r.call_args.args[0][:2], ["invoke", "--session"])
        with mock.patch.object(eda_cli, "run", return_value=self._reply({"ok": True})):
            with self.assertRaisesRegex(RuntimeError, "invalid reply"):
                self.s.open_page("pcb")

    def test_place_grid_and_readback(self):
        value = {"ok": True, "primitiveId": "p-1", "designator": "R1",
                 "name": "10k", "x": 100.0, "y": 200.0, "rotation": 0.0, "mirror": False}
        with mock.patch.object(eda_cli, "run", return_value=self._reply(value)) as r:
            out = self.s.place("R_10k", 100, 200, grid=5)
        self.assertEqual(out["primitiveId"], "p-1")
        args = json.loads(r.call_args.args[0][r.call_args.args[0].index("--args") + 1])
        self.assertEqual(args["device"], "R_10k")
        with mock.patch.object(eda_cli, "run", return_value=self._reply(value)):
            with self.assertRaisesRegex(RuntimeError, "off the 5 grid"):
                self.s.place("R_10k", 447.5, 200, grid=5)
        bad = dict(value, x=101.0)
        with mock.patch.object(eda_cli, "run", return_value=self._reply(bad)):
            with self.assertRaisesRegex(RuntimeError, "position differs"):
                self.s.place("R_10k", 100, 200)

    def test_wire_net_and_width_validation(self):
        value = {"ok": True, "primitiveId": "w-1", "net": "+3V3", "line": [100, 200, 140, 200]}
        with mock.patch.object(eda_cli, "run", return_value=self._reply(value)) as r:
            out = self.s.wire([[100, 200], [140, 200]], net="+3V3", grid=5, line_width=6)
        self.assertEqual(out["primitiveId"], "w-1")
        args = json.loads(r.call_args.args[0][r.call_args.args[0].index("--args") + 1])
        self.assertEqual(args["line"], [100.0, 200.0, 140.0, 200.0])
        with mock.patch.object(eda_cli, "run", return_value=self._reply(dict(value, net="GND"))):
            with self.assertRaisesRegex(RuntimeError, "net readback"):
                self.s.wire([100, 200, 140, 200], net="+3V3")
        with self.assertRaisesRegex(RuntimeError, "out of range"):
            self.s.wire([100, 200, 140, 200], line_width=20)
        with self.assertRaisesRegex(RuntimeError, "grid"):
            self.s.wire([100, 202, 140, 202], grid=5)

    def test_netname_uses_shared_checker_and_reports_missing(self):
        self.s.tab_id = "tab-1"
        value = {"pass": True, "wireCount": 2, "badWires": [],
                 "netNames": ["+3V3", "GND"], "nameCountDistribution": {"1": 2},
                 "drcTotal": 0, "onenetname": 0}
        with mock.patch.object(eda_cli, "run", return_value=self._reply(value)) as r:
            ok = self.s.netname(expected_nets=["+3V3", "GND"])
        self.assertTrue(ok["pass"])
        cmd = r.call_args.args[0]
        self.assertIn(eda_driver.CHECK_NETNAME_JS.name, cmd[cmd.index("--code-file") + 1])
        with mock.patch.object(eda_cli, "run", return_value=self._reply(value)):
            missing = self.s.netname(expected_nets=["+3V3", "SWDIO"])
        self.assertFalse(missing["pass"])
        self.assertEqual(missing["missing"], ["SWDIO"])
        with mock.patch.object(eda_cli, "run",
                               return_value=self._reply(dict(value, **{"pass": False}))):
            failed = self.s.netname()
        self.assertFalse(failed["pass"])

    def test_drc_and_netlist(self):
        violations = [{"type": "error", "rule": "CHECKFLOATPIN"}]
        with mock.patch.object(eda_cli, "run",
                               return_value=self._reply({"ok": True, "kind": "schematic",
                                                         "strict": True,
                                                         "violations": violations})):
            out = self.s.drc("schematic")
        self.assertEqual(out["counts"]["error"], 1)
        self.assertFalse(out["clean"])
        with mock.patch.object(eda_cli, "run",
                               return_value=self._reply({"ok": True, "kind": "schematic",
                                                         "strict": True,
                                                         "violations": False})):
            with self.assertRaisesRegex(RuntimeError, "invalid reply"):
                self.s.drc("schematic")
        raw = {"components": {"u1": {"props": {"Designator": "U1"},
                                     "pinInfoMap": {"1": {"net": "3V3"}}}}}
        with mock.patch.object(eda_cli, "run",
                               return_value=self._reply({"ok": True, "kind": "schematic",
                                                         "netlist": json.dumps(raw)})):
            self.assertEqual(self.s.netlist()["pins"], {"U1": {"1": "3V3"}})

    def test_snapshot_png_and_no_overwrite(self):
        self.s.tab_id = "tab-1"
        value = {"ok": True, "mime": "image/png", "size": len(base64.b64decode(PNG)),
                 "data": PNG, "bounds": {"left": 0, "right": 10}}
        out_path = Path(self.tmp.name) / "shot.png"
        with mock.patch.object(eda_cli, "run", return_value=self._reply(value)):
            shot = self.s.snapshot(path=out_path)
            self.assertEqual(shot["bytes"], base64.b64decode(PNG))
            self.assertTrue(out_path.is_file())
            with self.assertRaises(FileExistsError):
                self.s.snapshot(path=out_path)
        bad = dict(value, data=base64.b64encode(b"not-a-png").decode("ascii"))
        with mock.patch.object(eda_cli, "run", return_value=self._reply(bad)):
            with self.assertRaisesRegex(RuntimeError, "not a PNG"):
                self.s.snapshot()

    def test_save_requires_boolean_true(self):
        with mock.patch.object(eda_cli, "run",
                               return_value=self._reply({"ok": True, "saved": True})):
            self.assertEqual(self.s.save("pcb")["saved"], True)
        with mock.patch.object(eda_cli, "run",
                               return_value=self._reply({"ok": True, "saved": False})):
            with self.assertRaisesRegex(RuntimeError, "invalid reply"):
                self.s.save("pcb")


class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.project = Path(self.tmp.name) / "Demo.eprj3"
        self.project.write_text("{}", encoding="utf-8")
        self.row = cli_row(path=self.project)

    def tearDown(self):
        self.tmp.cleanup()

    def test_open_and_destroy_idle_owner(self):
        with mock.patch.object(eda_cli, "doctor",
                               side_effect=[{"connected": False}, {"connected": True}]), \
             mock.patch.object(eda_cli, "open_project", return_value={"session": "s-1"}), \
             mock.patch.object(eda_cli, "session_list", side_effect=[
                 [cli_row(path=self.project, status="open")],
                 [cli_row(path=self.project, status="open")],
                 [cli_row(path=self.project, status="closed")]]), \
             mock.patch.object(eda_cli, "close_session") as close, \
             mock.patch.object(eda_cli, "run", return_value=(env("stopping"), "", "")) as run:
            with eda_driver.session(self.project) as s:
                self.assertEqual(s.session_id, "s-1")
                self.assertFalse(s.closed)
            close.assert_called_once_with("s-1", cli=None, destroy=True)
            self.assertEqual(run.call_args.args[0], ["stop"])

    def test_refuses_user_origin_session(self):
        with mock.patch.object(eda_cli, "doctor", return_value={"connected": True}), \
             mock.patch.object(eda_cli, "open_project", return_value={"session": "s-1"}), \
             mock.patch.object(eda_cli, "session_list",
                               return_value=[cli_row(path=self.project, origin="user")]), \
             mock.patch.object(eda_cli, "close_session") as close:
            with self.assertRaisesRegex(RuntimeError, "origin:user"):
                with eda_driver.session(self.project):
                    pass
            close.assert_not_called()

    def test_attach_does_not_open_or_stop_owner(self):
        rows = [cli_row(path=self.project, status="open")]
        with mock.patch.object(eda_cli, "open_project") as opened, \
             mock.patch.object(eda_cli, "session_list", return_value=rows), \
             mock.patch.object(eda_cli, "close_session") as close:
            with eda_driver.session(attach="s-1", project=self.project) as s:
                self.assertEqual(s.session_id, "s-1")
                self.assertFalse(s.owned)
            opened.assert_not_called()
            close.assert_called_once_with("s-1", cli=None, destroy=True)

    def test_no_idle_stop_when_owner_was_already_connected(self):
        with mock.patch.object(eda_cli, "doctor", return_value={"connected": True}), \
             mock.patch.object(eda_cli, "open_project", return_value={"session": "s-1"}), \
             mock.patch.object(eda_cli, "session_list", return_value=[self.row]), \
             mock.patch.object(eda_cli, "close_session"), \
             mock.patch.object(eda_cli, "run") as run:
            with eda_driver.session(self.project):
                pass
            run.assert_not_called()


class CliExpect(unittest.TestCase):
    def test_invoke_expect_allows_readonly_checker(self):
        value = {"pass": True, "wireCount": 0}
        with mock.patch.object(eda_cli, "run", return_value=(env(value), "", "")) as r:
            out = eda_cli.invoke("s-1", code="return {}",
                                 expect={"kind": "object", "fields": ("pass",)})
        self.assertEqual(out, value)
        self.assertIn("--session", r.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
