"""P0.3 counterexamples: negative gates must reject, clean inputs must pass.

All mutations are on temporary copies.  Source projects and prior evidence are
read-only.  Each gate is exercised with a normal input, a single fault and a
recovered input so a single exception cannot be mistaken for the check.
"""
import io
import json
import re
import sys
import tempfile
import unittest
from unittest import mock
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import eda_cli
import gerber_consistency as gc
import blue_teardrop_rebuild as bt
import first_pass_probe as fp
from contest_pins import sha

# All evidence lives inside this repository so the suite also runs in a
# fresh clone / standalone copy (Codex cross-host review requirement).
FIX = ROOT / "tests" / "fixtures" / "p03"
PCB_C26 = FIX / "PCB_B.epcb2"
PCB_PRE = FIX / "PCB_PRE.epcb2"
PRJ_C26 = FIX / "PRJ_B.eprj3"
PRJ_A = FIX / "PRJ_A.eprj3"
PCB_A = FIX / "PCB_A.epcb2"
FP_A = FIX / "first_pass_A.json"
FP_B = FIX / "first_pass_B.json"
GBL_ZIP = FIX / "B-bottom.GBL"


def env(value, ok=True):
    return {"ok": ok, "value": value}


def _gbl_text():
    with zipfile.ZipFile(GBL_ZIP) as z:
        return z.read("Gerber_BottomLayer.GBL").decode("ascii")


def _write_gbl(path, text, drop_drill=False):
    """Rewrite the GBL text but keep the drill file unless asked to drop it."""
    with zipfile.ZipFile(GBL_ZIP) as src:
        entries = {n: src.read(n) for n in src.namelist()}
    entries["Gerber_BottomLayer.GBL"] = text.encode("ascii")
    if drop_drill:
        entries = {k: v for k, v in entries.items()
                   if not k.endswith("PTH_Through_Via.DRL")}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n, data in entries.items():
            z.writestr(n, data)
    path.write_bytes(buf.getvalue())


def _via_lines(text):
    seg = text.split("G04 Via Start*")[1].split("G04 Via End*")[0]
    return [ln for ln in seg.splitlines() if "D03*" in ln]


class CliGate(unittest.TestCase):
    def test_empty_value_is_not_a_pass(self):
        with self.assertRaises(RuntimeError):
            eda_cli.check(env({}), "format validate", eda_cli.FORMAT_EXPECT)

    def test_missing_counter_is_not_defaulted_to_zero(self):
        with self.assertRaisesRegex(RuntimeError, "summary.warning missing"):
            eda_cli.check(env({"ok": True, "input": {"path": "x"},
                               "summary": {"error": 0}}),
                          "format validate", eda_cli.FORMAT_EXPECT)

    def test_non_integer_counter_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "not int"):
            eda_cli.check(env({"ok": True, "input": {"path": "x"},
                               "summary": {"error": "0", "warning": 0}}),
                          "format validate", eda_cli.FORMAT_EXPECT)

    def test_inner_failure_rejected(self):
        with self.assertRaises(RuntimeError):
            eda_cli.check(env({"ok": False, "error": "boom"}), "x", {"kind": "object", "ok": True})

    def test_input_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "x.eprj3"
            p.write_text("{}", encoding="utf-8")
            reply = {"ok": True, "value": {"ok": True, "summary": {"error": 0, "warning": 0},
                                           "input": {"path": str(Path(td) / "other.eprj3")}}}
            with mock.patch.object(eda_cli, "run", return_value=(reply, "", "")):
                with self.assertRaisesRegex(RuntimeError, "input path mismatch"):
                    eda_cli.validate_source(p)

    def test_missing_input_path_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "x.eprj3"
            p.write_text("{}", encoding="utf-8")
            reply = {"ok": True, "value": {"ok": True,
                                           "summary": {"error": 0, "warning": 0},
                                           "input": {}}}
            with mock.patch.object(eda_cli, "run", return_value=(reply, "", "")):
                with self.assertRaisesRegex(RuntimeError, "input.path"):
                    eda_cli.validate_source(p)

    def test_legal_banner_prefix_still_readable(self):
        text = ("[1222/091305:ERROR:electron] NODE_OPTIONS unsupported\n"
                + json.dumps(env({"ok": True, "input": {"path": "x"},
                                  "summary": {"error": 0, "warning": 0}})))
        value = eda_cli.check(eda_cli.envelope_from(text), "format validate", eda_cli.FORMAT_EXPECT)
        self.assertEqual(value["summary"]["error"], 0)

    def test_null_summary_rejected(self):
        """A declared summary that is null carries no counters; never a pass."""
        with self.assertRaisesRegex(RuntimeError, "summary is not an object"):
            eda_cli.check(env({"ok": True, "input": {"path": "x"}, "summary": None}),
                          "format validate", eda_cli.FORMAT_EXPECT)

    def test_recovered_valid_reply_passes(self):
        value = eda_cli.check(env({"ok": True, "input": {"path": "x"},
                                   "summary": {"error": 0, "warning": 0}}),
                              "format validate", eda_cli.FORMAT_EXPECT)
        self.assertTrue(value["ok"])


class GerberGate(unittest.TestCase):
    def setUp(self):
        self.clean = gc.check(PCB_C26, GBL_ZIP)
        self.assertTrue(self.clean["pass_gate"], self.clean["failures"])

    def _verdict(self, text, drop_drill=False):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "m.zip"
            _write_gbl(p, text, drop_drill=drop_drill)
            return gc.check(PCB_C26, p)

    def test_remove_one_via_flash_rejected(self):
        t = _gbl_text()
        r = self._verdict(t.replace(_via_lines(t)[0] + "\n", "", 1))
        self.assertFalse(r["pass_gate"])
        self.assertIn("via_flash_mismatch", r["failures"])

    def test_shifted_via_rejected(self):
        t = _gbl_text()
        v = _via_lines(t)[0]
        m = re.search(r"X(-?\d+)Y(-?\d+)D03", v)
        x, y = int(m.group(1)), int(m.group(2))
        t = t.replace(v, v.replace(f"X{x}Y{y}", f"X{x+8000}Y{y+8000}"), 1)
        r = self._verdict(t)
        self.assertFalse(r["pass_gate"])
        self.assertIn("via_flash_mismatch", r["failures"])

    def test_changed_track_width_rejected(self):
        r = self._verdict(_gbl_text().replace("G54D18*", "G54D10*", 1))
        self.assertFalse(r["pass_gate"])
        self.assertIn("track_segment_or_width_mismatch", r["failures"])

    def test_broken_track_middle_rejected(self):
        t = _gbl_text()
        lines = t.splitlines()
        ti = next(i for i, ln in enumerate(lines) if "G04 Track Start*" in ln)
        for i in range(ti, len(lines)):
            if lines[i].strip().endswith("D01*"):
                lines[i] = lines[i].replace("D01*", "D02*")
                break
        r = self._verdict("\n".join(lines))
        self.assertFalse(r["pass_gate"])
        self.assertIn("track_segment_or_width_mismatch", r["failures"])

    def test_missing_drill_rejected(self):
        r = self._verdict(_gbl_text(), drop_drill=True)
        self.assertFalse(r["pass_gate"])
        self.assertIn("via_drill_missing", r["failures"])

    def test_delete_pad_rejected(self):
        t = _gbl_text()
        pad = t.split("G04 Pad Start*")[1].split("G04 Pad End*")[0]
        first = [ln for ln in pad.splitlines() if "D03*" in ln][0]
        r = self._verdict(t.replace(first + "\n", "", 1))
        self.assertFalse(r["pass_gate"])
        self.assertIn("pad_flash_mismatch", r["failures"])

    def test_extra_track_rejected(self):
        t = _gbl_text()
        seg = t.split("G04 Track Start*")[1].split("G04 Track End*")[0]
        extra = seg + "\nG01X1498600Y673100D02*\nG01X1498600Y700000D01*\n"
        r = self._verdict(t.replace(seg, extra, 1))
        self.assertFalse(r["pass_gate"])
        self.assertIn("track_extra_segment", r["failures"])

    def test_remove_ground_rejected(self):
        t = re.sub(r"G36\*[\s\S]*?G37\*", "", _gbl_text(), count=1)
        r = self._verdict(t)
        self.assertFalse(r["pass_gate"])
        self.assertIn("copper_region_count_mismatch", r["failures"])

    @staticmethod
    def _pad_section(text):
        return text.split("G04 Pad Start*")[1].split("G04 Pad End*")[0]

    def test_pad_aperture_swap_rejected(self):
        """Red-team: a pad flashed with a different aperture must be rejected."""
        t = _gbl_text()
        pad = self._pad_section(t)
        mutated = pad.replace("G54D16*", "G54D12*", 1)
        r = self._verdict(t.replace(pad, mutated, 1))
        self.assertFalse(r["pass_gate"])
        self.assertIn("pad_aperture_mismatch", r["failures"])

    def test_pad_size_rejected(self):
        """Red-team: changing an aperture definition's size must be rejected."""
        t = _gbl_text().replace("%ADD16C,1.7*%", "%ADD16C,2.2*%", 1)
        r = self._verdict(t)
        self.assertFalse(r["pass_gate"])
        self.assertIn("pad_aperture_mismatch", r["failures"])

    def test_recovered_clean_gerber_passes(self):
        r = self._verdict(_gbl_text())
        self.assertTrue(r["pass_gate"])
        self.assertEqual(r["via_count"], 48)


class TeardropGate(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.tmp = Path(self.td.name)
        self.bound = self.tmp / "bound_B.json"
        bt.bind_first_pass(PCB_PRE, FP_B, PRJ_C26, self.bound, utc="2026-12-22T02:00:00Z")

    def tearDown(self):
        self.td.cleanup()

    def _tamper(self, name, mutate):
        doc = json.loads(self.bound.read_text(encoding="utf-8"))
        mutate(doc["envelope"]["value"])
        p = self.tmp / (name + ".json")
        p.write_text(json.dumps(doc), encoding="utf-8")
        return p

    def test_clean_bound_first_pass_adds_five_blue_teardrops(self):
        out = self.tmp / "ok.epcb2"
        orig = sha(PCB_PRE)
        r = bt.rebuild(PCB_PRE, self.bound, out, project=PRJ_C26)
        self.assertEqual(r["added"], 5)
        self.assertEqual(r["by_net"], {"BLUE": 5})
        self.assertEqual(sha(PCB_PRE), orig)  # source unchanged

    def test_unbound_record_blocked_no_output(self):
        out = self.tmp / "unbound.epcb2"
        with self.assertRaises(bt.GateBlocked):
            bt.rebuild(PCB_PRE, FP_B, out, project=PRJ_C26)
        self.assertFalse(out.exists())

    def test_a_first_pass_for_b_blocked(self):
        bound_a = self.tmp / "bound_A.json"
        bt.bind_first_pass(PCB_A, FP_A, PRJ_A, bound_a)
        with self.assertRaisesRegex(bt.GateBlocked, "SHA-256 mismatch"):
            bt.validate_first_pass(PCB_PRE, bound_a, project=PRJ_C26)
        out = self.tmp / "a4b.epcb2"
        with self.assertRaises(bt.GateBlocked):
            bt.rebuild(PCB_PRE, bound_a, out, project=PRJ_C26)
        self.assertFalse(out.exists())

    def test_failed_envelope_blocked(self):
        p = self._tamper("failed", lambda v: v.__setitem__("ok", False))
        with self.assertRaises(bt.GateBlocked):
            bt.validate_first_pass(PCB_PRE, p, project=PRJ_C26)

    def test_missing_drc_blocked(self):
        p = self._tamper("nodrc", lambda v: v.pop("drc", None))
        with self.assertRaisesRegex(bt.GateBlocked, "drc"):
            bt.validate_first_pass(PCB_PRE, p, project=PRJ_C26)

    def test_unfinished_ratline_blocked(self):
        p = self._tamper("rat", lambda v: v["rat"].__setitem__("listed", v["rat"]["total"] + 1))
        with self.assertRaises(bt.GateBlocked):
            bt.validate_first_pass(PCB_PRE, p, project=PRJ_C26)

    def test_real_drc_error_is_fail(self):
        p = self._tamper("drcerr", lambda v: v.__setitem__("drc", [{"code": "X"}]))
        with self.assertRaises(bt.GateFailed):
            bt.validate_first_pass(PCB_PRE, p, project=PRJ_C26)

    def test_wrong_cli_version_blocked(self):
        doc = json.loads(self.bound.read_text(encoding="utf-8"))
        doc["cli_version"] = "9.9.9"
        p = self.tmp / "ver.json"
        p.write_text(json.dumps(doc), encoding="utf-8")
        with self.assertRaises(bt.GateBlocked):
            bt.validate_first_pass(PCB_PRE, p, project=PRJ_C26)

    def test_raw_a_envelope_bound_as_b_rejected(self):
        """Codex rawA_bound_as_B: A's clean envelope cannot be laundered into B."""
        with self.assertRaises(bt.GateBlocked):
            bt.bind_first_pass(PCB_PRE, FP_A, PRJ_C26, self.tmp / "launder.json")

    def test_negative_rat_blocked(self):
        p = self._tamper("negrat", lambda v: v["rat"].update(total=-1, listed=-1))
        with self.assertRaisesRegex(bt.GateBlocked, "negative"):
            bt.validate_first_pass(PCB_PRE, p, project=PRJ_C26)

    def test_bad_utc_blocked(self):
        doc = json.loads(self.bound.read_text(encoding="utf-8"))
        doc["utc"] = "yesterday"
        p = self.tmp / "badutc.json"
        p.write_text(json.dumps(doc), encoding="utf-8")
        with self.assertRaisesRegex(bt.GateBlocked, "utc"):
            bt.validate_first_pass(PCB_PRE, p, project=PRJ_C26)

    def test_wrong_inner_uuid_blocked(self):
        p = self._tamper("inneruuid", lambda v: v.update(pcb_uuid="deadbeefdeadbeef"))
        with self.assertRaisesRegex(bt.GateBlocked, "inner pcb_uuid"):
            bt.validate_first_pass(PCB_PRE, p, project=PRJ_C26)

    def test_recovered_bound_record_passes_after_fault(self):
        p = self._tamper("recover", lambda v: v.__setitem__("ok", False))
        out = self.tmp / "rec.epcb2"
        with self.assertRaises(bt.GateBlocked):
            bt.rebuild(PCB_PRE, p, out, project=PRJ_C26)
        self.assertFalse(out.exists())
        r = bt.rebuild(PCB_PRE, self.bound, out, project=PRJ_C26)
        self.assertEqual(r["added"], 5)

    def _mutated_pcb(self):
        """Same feature counts, different content (redteam T2 construction)."""
        p = self.tmp / "mutated.epcb2"
        lines = PCB_PRE.read_text(encoding="utf-8-sig").splitlines()
        for i, l in enumerate(lines):
            if '"type":"LINE"' in l and "||" in l:
                head, body = l.split("||", 1)
                b = json.loads(body.rstrip("|"))
                if "startX" in b:
                    b["startX"] = b["startX"] + 1
                    lines[i] = head + "||" + json.dumps(b, separators=(",", ":")) + "|"
                    break
        else:
            self.fail("no LINE record found in fixture")
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.assertEqual(bt._counts(p), bt._counts(PCB_PRE))  # counts collision
        self.assertNotEqual(sha(p), sha(PCB_PRE))
        return p

    def test_counts_collision_mutated_pcb_bind_rejected(self):
        """P0.3-04: old first pass cannot be re-bound to a content-mutated PCB."""
        p = self._mutated_pcb()
        with self.assertRaises(bt.GateBlocked) as ex:
            bt.bind_first_pass(p, FP_B, PRJ_C26, self.tmp / "launder2.json")
        self.assertEqual(ex.exception.code, "inner_sha_mismatch")
        self.assertFalse((self.tmp / "launder2.json").exists())
        with self.assertRaises(bt.GateBlocked):
            bt.validate_first_pass(p, self.bound, project=PRJ_C26)
        out = self.tmp / "mutated_out.epcb2"
        with self.assertRaises(bt.GateBlocked):
            bt.rebuild(p, self.bound, out, project=PRJ_C26)
        self.assertFalse(out.exists())

    def test_missing_inner_sha_blocked(self):
        p = self._tamper("nosha", lambda v: v.pop("pcb_sha256", None))
        with self.assertRaises(bt.GateBlocked) as ex:
            bt.validate_first_pass(PCB_PRE, p, project=PRJ_C26)
        self.assertEqual(ex.exception.code, "inner_sha_missing")

    def test_inner_sha_mismatch_blocked(self):
        p = self._tamper("wrongsha", lambda v: v.update(pcb_sha256=sha(PCB_A)))
        with self.assertRaises(bt.GateBlocked) as ex:
            bt.validate_first_pass(PCB_PRE, p, project=PRJ_C26)
        self.assertEqual(ex.exception.code, "inner_sha_mismatch")

    def test_inner_sha_bad_format_blocked(self):
        for name, bad in (("shortsha", "abc"), ("uppersha", "A" * 64),
                          ("prefixsha", "sha256:" + sha(PCB_PRE))):
            with self.subTest(name=name):
                p = self._tamper(name, lambda v, b=bad: v.update(pcb_sha256=b))
                with self.assertRaises(bt.GateBlocked) as ex:
                    bt.validate_first_pass(PCB_PRE, p, project=PRJ_C26)
                self.assertEqual(ex.exception.code, "inner_sha_missing")

    def test_sealed_envelope_binds_cleanly(self):
        """Recovered input: a properly sealed envelope still binds and rebuilds."""
        sealed = self.tmp / "sealed.json"
        r = fp.seal(PCB_PRE, FP_B, sealed)
        self.assertEqual(r["pcb_sha256"], sha(PCB_PRE))
        bound = self.tmp / "bound_sealed.json"
        bt.bind_first_pass(PCB_PRE, sealed, PRJ_C26, bound, utc="2026-12-22T02:00:00Z")
        out = self.tmp / "sealed_out.epcb2"
        self.assertEqual(bt.rebuild(PCB_PRE, bound, out, project=PRJ_C26)["added"], 5)


class FirstPassSealGate(unittest.TestCase):
    """The upstream producer of value.pcb_sha256 must not seal a wrong revision."""

    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.tmp = Path(self.td.name)

    def tearDown(self):
        self.td.cleanup()

    def _capture(self, name, mutate=None):
        raw = FP_B.read_text(encoding="utf-8-sig").splitlines()
        idx = next(i for i, l in enumerate(raw) if l.startswith('{"ok"'))
        d = json.loads(raw[idx])
        if mutate:
            mutate(d["value"])
        raw[idx] = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
        p = self.tmp / name
        p.write_text("\n".join(raw) + "\n", encoding="utf-8")
        return p

    def test_seal_produces_matching_digest(self):
        out = self.tmp / "sealed.json"
        r = fp.seal(PCB_PRE, self._capture("raw.json", lambda v: v.pop("pcb_sha256", None)), out)
        self.assertEqual(r["pcb_sha256"], sha(PCB_PRE))
        d = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(d["value"]["pcb_sha256"], sha(PCB_PRE))
        with self.assertRaises(bt.GateBlocked):
            bt.validate_first_pass(PCB_PRE, out, project=PRJ_C26)  # unbound, not a bind record

    def test_seal_idempotent_on_already_sealed(self):
        out = self.tmp / "again.json"
        r = fp.seal(PCB_PRE, FP_B, out)
        self.assertEqual(r["pcb_sha256"], sha(PCB_PRE))

    def test_seal_rejects_wrong_revision(self):
        with self.assertRaises(bt.GateBlocked) as ex:
            fp.seal(PCB_A, FP_B, self.tmp / "wrong.json")
        self.assertIn("counts", ex.exception.code)

    def test_seal_refuses_foreign_existing_digest(self):
        cap = self._capture("foreign.json", lambda v: v.update(pcb_sha256=sha(PCB_A)))
        with self.assertRaises(bt.GateBlocked) as ex:
            fp.seal(PCB_PRE, cap, self.tmp / "no.json")
        self.assertEqual(ex.exception.code, "inner_sha_mismatch")

    def test_seal_refuses_malformed_existing_digest(self):
        cap = self._capture("bad.json", lambda v: v.update(pcb_sha256="xyz"))
        with self.assertRaises(bt.GateBlocked) as ex:
            fp.seal(PCB_PRE, cap, self.tmp / "no.json")
        self.assertEqual(ex.exception.code, "inner_sha_format")


if __name__ == "__main__":
    unittest.main()
