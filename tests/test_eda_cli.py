"""CLI wrapper regressions: envelope parsing and nested failure detection."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import eda_cli


def env(value, ok=True, error=None):
    d = {"ok": ok, "value": value}
    if error is not None:
        d["error"] = error
    return d


class Wrapper(unittest.TestCase):
    def test_envelope_skips_electron_banner(self):
        text = ("\n[1222/091305:ERROR:electron] NODE_OPTIONS unsupported\n"
                + json.dumps({"ok": True, "value": {"ok": True}}) + "\n")
        self.assertEqual(eda_cli.envelope_from(text), {"ok": True, "value": {"ok": True}})

    def test_top_ok_alone_is_not_success(self):
        with self.assertRaises(RuntimeError):
            eda_cli.check(env({"ok": False, "error": "operation failed"}), "fake")

    def test_inner_summary_error_is_detected(self):
        bad = env({"ok": True, "summary": {"error": 12, "warning": 1, "byCode": {"HEAD_NOT_JSON": 12}}})
        with self.assertRaisesRegex(RuntimeError, "summary.error=12"):
            eda_cli.check(bad, "format validate")

    def test_format_gate_rejects_warnings_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "x.epcb2"
            p.write_text("{}", encoding="utf-8")
            result = env({"ok": True, "input": {"path": str(p)},
                          "summary": {"error": 0, "warning": 1}})
            with mock.patch.object(eda_cli, "run", return_value=(result, "", "")) as r:
                with self.assertRaisesRegex(RuntimeError, "format warning"):
                    eda_cli.validate_source(p)
                self.assertTrue(eda_cli.validate_source(p, allow_warnings=True)["ok"])
                self.assertEqual(r.call_args.args[0], ["format", "validate", "--file", str(p)])

    def test_open_uses_headless_by_default(self):
        with mock.patch.object(eda_cli, "run", return_value=(env("session-7"), "", "")) as r:
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp) / "p.eprj3"
                p.write_text("{}", encoding="utf-8")
                out = eda_cli.open_project(p)
            self.assertEqual(out["session"], "session-7")
            self.assertEqual(r.call_args.args[0], ["open", "--path", str(p), "--headless", "true"])

    def test_invoke_requires_exactly_one_source(self):
        with self.assertRaises(RuntimeError):
            eda_cli.invoke("s", code="return 1", code_file="a.js")

    def test_invoke_returns_business_value(self):
        with mock.patch.object(eda_cli, "run", return_value=(env({"ok": True, "result": 5}), "", "")) as r:
            self.assertEqual(eda_cli.invoke("s", code="return 5")["result"], 5)
            self.assertIn("--session", r.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
