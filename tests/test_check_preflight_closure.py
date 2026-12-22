"""Self-contained regression for the P1-1 preflight closure gate.

Builds synthetic evidence in a temp directory and monkeypatches the gate's
resolution bases, so it replays on any machine without the workspace runs tree
or the geometry toolchain.
"""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import check_preflight_closure as gate  # noqa: E402


class PreflightClosureGate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self._bases = gate.BASES
        gate.BASES = (self.root,)
        self.files = {}

    def tearDown(self):
        gate.BASES = self._bases
        self.tmp.cleanup()

    def put(self, name, content=b"evidence"):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
        self.files[name] = {"path": name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                            "bytes": p.stat().st_size}
        return dict(self.files[name])

    def contract(self):
        pcb = self.put("pcb.epcb2")
        pre = self.put("preflight.json", json.dumps({
            "pcb_sha256": pcb["sha256"], "production_release": False,
            "hardware_tested": False}))
        off = self.put("offline.json")
        ext = self.put("external.json")
        design = self.put("design.json")
        url = {"url": "https://example.invalid/datasheet", "source": "manufacturer page",
               "supports": "spec values", "cannot_prove": "curve points"}

        def crit(cid, etype, status, evidence, remaining):
            return {"id": cid, "criterion": "criterion " + cid, "evidence_type": etype,
                    "owner": "owner", "status": status, "evidence": evidence,
                    "acceptance_test": "acceptance " + cid, "remaining": remaining}

        groups = {
            "USB1": {"title": "USB", "refs": ["USB1"], "source": "usb", "criteria": [
                crit("U4a", "design_recheck", "closed", [design], "无"),
                crit("U3", "physical_sample", "blocked", [], "need sample")]},
            "LED1": {"title": "LED", "refs": ["LED1"], "source": "rgb", "criteria": [
                crit("L3", "measurement", "blocked", [], "need measurement")]},
            "SW1_SW2": {"title": "SW", "refs": ["SW1", "SW2"], "source": "key", "criteria": [
                crit("S2", "physical_sample", "blocked", [], "need 1:1 drawing")]},
            "C1_C3": {"title": "CAP", "refs": ["C1", "C3"], "source": "ldo", "criteria": [
                crit("C1b", "datasheet", "partial", [url], "need curve points")]},
        }
        return {
            "schema": gate.SCHEMA, "utc": "2026-12-22T00:00:00+00:00",
            "scope_disclaimer": "设计侧复算不等于样件或实测，不构成投产授权",
            "project": "BoardCraft_F_Pulse_R2", "revision": "R2",
            "binding": {"preflight_json": pre, "pcb": pcb, "offline_recheck": off,
                        "external_sources": ext, "pcb_sha256": pcb["sha256"],
                        "preflight_pcb_sha256": pcb["sha256"], "pcb_binding_agrees": True,
                        "preflight_production_release": False,
                        "preflight_hardware_tested": False},
            "evidence_types": {k: "description" for k in gate.TYPES},
            "high_trust_types": sorted(gate.HIGH_TRUST),
            "attestation_required_for_high_trust_closed": True,
            "groups": groups, "criteria_count": 5,
            "status_counts": {"closed": 1, "partial": 1, "blocked": 3},
            "gate_contract": {"command": "python tools/pulse_preflight.py --r2 --require-ready",
                              "expected_exit_now": 2, "exit_0_requires": "all criteria closed",
                              "forbidden_shortcuts": ["a", "b", "c", "d"]},
            "external_inputs_required": [
                {"owner": "supplier", "item": "baseline", "for": ["U3"]},
                {"owner": "lab", "item": "measurement", "for": ["L3", "S2", "C1b"]}],
            "boundaries": ["b1", "b2", "b3"],
        }

    def run_gate(self, d):
        p = self.root / "contract.json"
        p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        return gate.check(p)

    def crit(self, d, cid):
        for g in d["groups"].values():
            for c in g["criteria"]:
                if c["id"] == cid:
                    return c
        raise KeyError(cid)

    def test_baseline_pass(self):
        r = self.run_gate(self.contract())
        self.assertEqual(r["status"], "PASS", r["errors"])
        self.assertEqual(r["expected_exit_now"], 2)
        self.assertEqual(r["attestations"], 0)

    def test_high_trust_cannot_close_without_attestation(self):
        d = self.contract()
        self.crit(d, "U3")["status"] = "closed"
        self.crit(d, "U3")["evidence"] = [self.files["design.json"]]
        r = self.run_gate(d)
        self.assertEqual(r["status"], "FAIL")
        self.assertTrue(any("signed attestation" in e for e in r["errors"]))

    def test_partial_cannot_be_promoted_with_remaining(self):
        d = self.contract()
        self.crit(d, "C1b")["status"] = "closed"
        self.assertTrue(any("closed but remaining" in e for e in self.run_gate(d)["errors"]))

    def test_exit_code_contract_pinned(self):
        d = self.contract()
        d["gate_contract"]["expected_exit_now"] = 0
        self.assertTrue(any("expected_exit_now" in e for e in self.run_gate(d)["errors"]))

    def test_no_fabricated_production_release(self):
        for key in ("preflight_production_release", "preflight_hardware_tested"):
            d = self.contract()
            d["binding"][key] = True
            self.assertTrue(any("must be false" in e for e in self.run_gate(d)["errors"]), key)

    def test_stale_binding_digest(self):
        d = self.contract()
        d["binding"]["pcb"]["sha256"] = "0" * 64
        self.assertTrue(any("SHA mismatch" in e for e in self.run_gate(d)["errors"]))

    def test_missing_group_or_field(self):
        d = self.contract()
        d["groups"].pop("LED1")
        self.assertTrue(any("groups must be exactly" in e for e in self.run_gate(d)["errors"]))
        d = self.contract()
        self.crit(d, "U4a").pop("acceptance_test")
        self.assertTrue(any("missing field" in e for e in self.run_gate(d)["errors"]))

    def test_external_input_coverage(self):
        d = self.contract()
        d["external_inputs_required"][1]["for"] = ["L3"]
        self.assertTrue(any("do not cover" in e for e in self.run_gate(d)["errors"]))

    def test_forbidden_claim_and_scope(self):
        d = self.contract()
        d["note"] = "实测通过"
        self.assertTrue(any("forbidden claim" in e for e in self.run_gate(d)["errors"]))
        d = self.contract()
        d["scope_disclaimer"] = ""
        self.assertTrue(any("scope disclaimer" in e for e in self.run_gate(d)["errors"]))

    def test_full_closure_requires_attestations(self):
        """Even with every criterion closed, high-trust ones still need attestations."""
        d = self.contract()
        for c in (x for g in d["groups"].values() for x in g["criteria"]):
            c["status"] = "closed"
            c["remaining"] = "无"
            if not c["evidence"]:
                c["evidence"] = [self.files["design.json"]]
        d["status_counts"] = {"closed": 5, "partial": 0, "blocked": 0}
        d["gate_contract"]["expected_exit_now"] = 0
        r = self.run_gate(d)
        self.assertEqual(r["status"], "FAIL")
        self.assertTrue(any("signed attestation" in e for e in r["errors"]))


if __name__ == "__main__":
    unittest.main()
