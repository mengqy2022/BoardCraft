"""Offline tests for F3 candidate part-model discovery."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import eda_driver
import part_discover as pd


def part(mpn, code, manufacturer, package, value=""):
    return {"Manufacturer Part": mpn, "Supplier Part": code,
            "Manufacturer": manufacturer, "Supplier Footprint": package,
            "Value": value, "Temperature Coefficient": "", "Tolerance": "",
            "Voltage Rating": ""}


def hit(mpn, code, manufacturer, package, value="", datasheet=""):
    return {"uuid": "u-" + code, "libraryUuid": "lib", "name": mpn,
            "mpn": mpn, "supplierId": code, "manufacturer": manufacturer,
            "package": package, "value": value, "datasheet": datasheet,
            "description": "desc", "otherProperty": {"Datasheet": datasheet}}


class FakeClient:
    def __init__(self, mapping=None, errors=None):
        self.mapping = mapping or {}
        self.errors = errors or {}
        self.calls = []

    def _lookup(self, method, key):
        self.calls.append((method, key))
        if key in self.errors:
            raise RuntimeError(self.errors[key])
        return {"method": method, "query": key, "hits": self.mapping.get(key, [])}

    def by_lcsc(self, code):
        return self._lookup("by_lcsc", code)

    def by_properties(self, props):
        return self._lookup("by_properties", json.dumps(props, sort_keys=True))

    def by_text(self, key):
        return self._lookup("by_text", key)


class Discover(unittest.TestCase):
    def setUp(self):
        self.db = {"devices": {
            "STM32F103C8T6": {"kind": "mcu", "manufacturer": "ST(意法半导体)",
                              "code": "C8734", "package": "LQFP-48(7x7)"},
        }}
        self.s = {"project": "Probe", "files": {"a.eprj3": "sha"},
                  "parts": {"U2": part("STM32F103C8T6", "C8734", "ST(意法半导体)",
                                       "LQFP-48(7x7)"),
                            "U1": part("NEW_LDO", "C123456", "VENDOR", "SOT-23-5")},
                  "names": {"U1.1": "VIN", "U1.2": "GND", "U1.5": "VOUT"}}

    def test_known_and_candidate_draft(self):
        record = hit("NEW_LDO", "C123456", "VENDOR", "SOT-23-5",
                     datasheet="https://example.invalid/ds.pdf")
        client = FakeClient({**{k: [record] for k in
                                ("C123456", '{"partNumber": "NEW_LDO"}',
                                 '{"supplierId": "C123456"}', "NEW_LDO")}})
        report = pd.discover(self.s, self.db, client)
        by_ref = {item["refs"][0]: item for item in report["items"]}
        self.assertEqual(by_ref["U2"]["status"], "known")
        self.assertEqual(by_ref["U2"]["approval"], "not_required")
        draft = by_ref["U1"]
        self.assertEqual(draft["status"], "candidate")
        self.assertEqual(draft["approval"], "pending")
        self.assertFalse(draft["profile_written"])
        self.assertFalse(draft["production_release"])
        self.assertEqual(draft["pin_nets_observation"],
                         {"1": "VIN", "2": "GND", "5": "VOUT"})
        self.assertEqual(draft["library"]["datasheet"], "https://example.invalid/ds.pdf")
        skeleton = draft["profile_draft"]
        self.assertEqual((skeleton["manufacturer"], skeleton["code"], skeleton["package"]),
                         ("VENDOR", "C123456", "SOT-23-5"))
        for key in ("kind", "sources", "pins", "grounds", "bypass", "thermal"):
            self.assertFalse(skeleton[key], key)
        self.assertEqual(report["counts"], {"known": 1, "candidate": 1})
        self.assertTrue(report["approval_required"])
        self.assertFalse(report["profile_written"])

    def test_identity_mismatch_rejected(self):
        wrong = hit("OTHER_PART", "C123456", "VENDOR", "SOT-23-5")
        client = FakeClient({"C123456": [wrong], "NEW_LDO": [wrong]})
        report = pd.discover(self.s, self.db, client)
        item = next(i for i in report["items"] if i["refs"] == ["U1"])
        self.assertEqual(item["status"], "identity_mismatch")
        self.assertEqual(item["approval"], "blocked")
        self.assertNotIn("profile_draft", item)
        self.assertIn("Manufacturer Part", [d["field"] for d in item["identity_diff"]])
        self.assertEqual(item["identity_diff"][0]["field"], "Manufacturer Part")

    def test_profile_identity_conflict_and_unresolved(self):
        self.s["parts"]["U2"]["Manufacturer"] = "WRONG_VENDOR"
        client = FakeClient({})
        report = pd.discover(self.s, self.db, client)
        u2 = next(i for i in report["items"] if i["refs"] == ["U2"])
        u1 = next(i for i in report["items"] if i["refs"] == ["U1"])
        self.assertEqual(u2["status"], "identity_mismatch")
        self.assertTrue(u2["profile_diff"])
        self.assertEqual(u1["status"], "library_unresolved")
        self.assertEqual(u1["approval"], "blocked")
        self.assertGreaterEqual(len(u1["attempts"]), 3)

    def test_library_error_is_recorded_not_hidden(self):
        client = FakeClient(errors={"C123456": "UNSUPPORTED", "NEW_LDO": "NETWORK"})
        report = pd.discover(self.s, self.db, client)
        u1 = next(i for i in report["items"] if i["refs"] == ["U1"])
        self.assertEqual(u1["status"], "library_unresolved")
        self.assertTrue(any("UNSUPPORTED" in a.get("error", "") for a in u1["attempts"]))

    def test_selectors_and_standalone_probe(self):
        new = hit("NEW_LDO", "C123456", "VENDOR", "SOT-23-5")
        extra = hit("PROBE_IC", "C999999", "VENDOR2", "QFN-32")
        client = FakeClient({"C999999": [extra]})
        report = pd.discover(self.s, self.db, client,
                             [{"kind": "lcsc", "value": "C999999"}])
        self.assertEqual(len(report["items"]), 1)
        probe = report["items"][0]
        self.assertEqual(probe["status"], "candidate_probe")
        self.assertTrue(probe["requires_project_observation"])
        self.assertEqual(probe["selector"], {"kind": "lcsc", "value": "C999999"})
        self.assertFalse(probe["profile_draft"]["kind"])
        self.assertEqual(client.calls[0], ("by_lcsc", "C999999"))
        # Project selector matches U1's LCSC code and resolves through the library.
        client2 = FakeClient({"C123456": [new]})
        report2 = pd.discover(self.s, self.db, client2,
                              [{"kind": "lcsc", "value": "C123456"}])
        self.assertEqual([i["status"] for i in report2["items"]], ["candidate"])
        self.assertEqual(report2["items"][0]["refs"], ["U1"])

    def test_invalid_selectors_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "invalid selector"):
            pd.discover(self.s, self.db, FakeClient(), [{"kind": "bogus", "value": "x"}])

    def test_write_report_never_overwrites(self):
        report = pd.discover(self.s, self.db, FakeClient())
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "draft"
            target = pd.write_report(report, out)
            self.assertEqual(target.name, "discover.json")
            self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["counts"],
                             report["counts"])
            with self.assertRaisesRegex(RuntimeError, "new output directory"):
                pd.write_report(report, out)


class StrictClient(unittest.TestCase):
    def test_library_client_rejects_bad_envelope(self):
        sess = eda_driver.Session("s-1", "x.eprj3")
        client = pd.LibraryClient(sess)
        with patch.object(eda_driver.eda_cli, "invoke",
                          return_value={"ok": True, "hits": []}):
            with self.assertRaisesRegex(RuntimeError, "invalid reply"):
                client.by_lcsc("C8734")
        raw = {"uuid": "u1", "name": "X",
               "otherProperty": {"Supplier Part": "C8734", "Manufacturer Part": "X",
                                 "Manufacturer": "M", "Supplier Footprint": "P"}}
        with patch.object(eda_driver.eda_cli, "invoke",
                          return_value={"ok": True, "method": "getByLcscIds",
                                        "query": "C8734", "hits": [raw]}):
            result = client.by_lcsc("C8734")
            self.assertEqual(result["hits"][0]["supplierId"], "C8734")
        with self.assertRaisesRegex(RuntimeError, "invalid LCSC code"):
            client.by_lcsc("C99xxxxxxx")

    def test_js_templates_parse_as_async_bodies(self):
        import subprocess
        names = ("JS_GET_BY_LCSC", "JS_SEARCH_PROPERTIES", "JS_SEARCH")
        with TemporaryDirectory() as tmp:
            for name in names:
                src = getattr(pd, name)
                path = Path(tmp) / (name + ".js")
                path.write_text("async function __bc(){" + src + "}\n", encoding="utf-8")
                result = subprocess.run(["node", "--check", str(path)],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, (name, result.stderr))


if __name__ == "__main__":
    unittest.main()
