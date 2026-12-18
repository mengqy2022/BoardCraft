"""Portable regression cases. All test inputs are synthetic, never production evidence."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from route_rules import FEATURES, reference_hashes, select, validate_plan
from contest_audit import checked, preflight, stage_audit
from contest_evidence import compare_pins, gif_evidence, reopen, track_class
from contest_pins import load, native, native_names, pad_nets, semantics, sha


def put(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def inventory():
    return {"project": "test", "revision": "1", "source_sha256": hashlib.sha256(b"pcb").hexdigest(),
            "layers": 2, "components": [{"ref": "U3", "role": "logic", "evidence": "test"}],
            "nets": [{"name": "0V", "class": "ground", "evidence": "test"},
                     {"name": "+3V3", "class": "power", "evidence": "test"}],
            "features": {f: {"state": "present" if f == "power" else "absent",
                             "evidence": "test"} for f in FEATURES}}


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.inv = inventory()


class Routing(Fixture):
    def test_entire_catalog_is_local(self):
        catalog = load(ROOT / "profiles/catalog.json")
        modules = catalog["modules"]
        hashes = reference_hashes(modules)
        self.assertEqual(set(hashes), {ref for m in modules.values() for ref in m["references"]})
        self.assertTrue(all(len(v) == 64 for v in hashes.values()))

    def test_external_missing_or_blank_guide(self):
        folder = self.root / "references"
        folder.mkdir()
        (folder / "blank.md").write_bytes(b" \n")
        with patch("route_rules.ROOT", self.root):
            for ref in ["references/../x.md", "references/absent.md", "references/blank.md", "/x.md"]:
                with self.subTest(ref=ref), self.assertRaises(ValueError):
                    reference_hashes({"x": {"references": [ref]}})

    def test_rule_changes_invalidate_plan(self):
        source = self.root / "snapshot"
        source.write_bytes(b"pcb")
        plan = select(self.inv, "final")
        self.assertEqual(validate_plan(plan, self.inv, source), [])
        plan["reference_sha256"].clear()
        plan["skill_version"] = "other"
        self.inv["components"][0]["role"] = "sensor"
        errors = validate_plan(plan, self.inv, source)
        for key in ["skill_version", "reference_sha256", "inventory_sha256"]:
            self.assertIn(f"Routing mismatch: {key}", errors)

    def test_specialties_require_handoff(self):
        for feature in ["rf", "fpc", "ddr"]:
            inv = inventory()
            inv["features"][feature] = {"state": "present", "evidence": "test"}
            plan = select(inv, "layout")
            self.assertEqual(plan["routing_status"], "needs_review")
            self.assertIn(feature, " ".join(plan["unresolved"]))


class Pins(Fixture):
    def test_numbered_shell_requires_matching_pad_count_name_and_net(self):
        page = {("COMPONENT","x"): {"partId":"USB.1"},
                ("ATTR","d"): {"key":"Designator","parentId":"x","value":"USB1"},
                ("ATTR","s"): {"key":"Symbol","parentId":"x","value":"sym"}}
        symbol = {("ATTR",i+k): {"key":k,"parentId":i,"value":v}
                  for i in ("a","b") for k,v in [("Pin Number","0"),("Pin Name","SH")]}
        board = {("ATTR","d"): page["ATTR","d"]}
        board.update({("PAD_NET",json.dumps(["PAD_NET","x","0",i])): {"padNet":"GND"}
                      for i in ("p1","p2")})
        def check():
            return native_names(page, {"sym":symbol}, {"USB1"}, board)
        self.assertEqual(check(), {"USB1.0":"SH"})
        with patch.dict(symbol["ATTR","aPin Name"],value="OTHER"):
            self.assertRaises(ValueError, check)
        with patch.dict(board[next(k for k in board if k[0]=="PAD_NET")],padNet="5V"):
            self.assertRaises(ValueError, check)
        board.pop(next(k for k in board if k[0]=="PAD_NET"))
        self.assertRaises(ValueError, check)

    def test_external_netlist_wrong_then_correct(self):
        for net, expected in [("+3V3", "failed"), ("0V", "ok")]:
            pins = {str(n): {"name": name, "net": value} for n, (name, value) in enumerate(
                [("VSS/VSSA", net), ("GND", "0V"), ("VDD", "+3V3"), ("VDDA", "+3V3")], 1)}
            nl = {"components": {"c": {"props": {"Designator": "U3"}, "pinInfoMap": pins}}}
            file = put(self.root / "cli.json", {"value": {"nl": json.dumps(nl)}})
            self.inv["source_sha256"] = sha(file)
            inv = put(self.root / "inventory.json", self.inv)
            actual = checked(preflight, file, inv, {})
            self.assertEqual(actual["status"], expected)
            if expected == "failed":
                self.assertIn("GROUND_TO_POSITIVE U3.1", actual["errors"][0])
            file.write_bytes(file.read_bytes() + b"\n")
            self.assertIn("UNBOUND_OR_STALE_NETLIST", preflight(file, inv, {})["review"])

    def test_rail_open_and_supply_to_ground(self):
        result = semantics({"X.5": "VDD/VDDA", "X.6": "VSS"}, {"X.5": "0V", "X.6": ""}, self.inv, {})
        self.assertEqual(len(result["errors"]), 2)

    def test_vss_on_negative_supply_is_not_assumed_ground(self):
        self.inv["nets"][1]["name"] = "-5V"
        m = {"U3.1": "-5V", "J1.1": "-5V"}
        names = {"U3.1": "VSS", "J1.1": "1"}
        result = semantics(names, m, self.inv, {})
        self.assertFalse(result["errors"])
        self.assertIn("VERIFY_DOMAIN", result["review"][0])
        policy = {"basis": "synthetic split supply", "expected_pins": {"U3.1": "-5V"}}
        self.assertEqual(checked(semantics, names, m, self.inv, policy)["status"], "ok")

    def test_crystal_mislabelling_is_reviewed(self):
        self.inv["nets"].append({"name": "OSC", "class": "crystal", "evidence": "test"})
        result = semantics({"Y1.2": "GND"}, {"Y1.2": "OSC"}, self.inv, {})
        self.assertFalse(result["errors"])
        self.assertIn("VERIFY_SYMBOL_OR_DOMAIN", result["review"][0])

    def test_constrained_vin_vout(self):
        policy = {"basis": "test regulator", "expected_pins": {"U1.1": "VIN", "U1.2": "VOUT"}}
        result = semantics({"U1.1": "VIN", "U1.2": "VOUT"}, {"U1.1": "VOUT", "U1.2": "VIN"},
                           self.inv, policy)
        self.assertEqual(len(result["errors"]), 2)

    def test_pair_cross_short_and_single(self):
        names = {"J1.1": "D+", "J1.2": "D-", "U1.1": "UD+", "U1.2": "UD-"}
        self.inv["nets"] = [{"name": x, "class": "differential", "evidence": "test"} for x in "ab"]
        policy = {"basis": "test", "pairs": [{"plus": ["J1.1", "U1.1"], "minus": ["J1.2", "U1.2"]}]}
        for values, expected in [("abab", "ok"), ("abba", "failed"), ("aaaa", "failed")]:
            actual = checked(semantics, names, dict(zip(names, values)), self.inv, policy)
            self.assertEqual(actual["status"], expected)
        single = semantics({"U1.1": "D+"}, {"U1.1": "a"}, self.inv, {})
        self.assertIn("SINGLE_PIN", " ".join(single["review"]))

    def test_multiunit_symbol_and_deleted_pin(self):
        path = self.root / "tiny.esch2"
        rows = [("DOCHEAD", "", {"docType": "SYMBOL", "uuid": "symbol"}),
                ("ATTR", "n", {"parentId": "p", "key": "Pin Number", "value": "3"}),
                ("ATTR", "a", {"parentId": "p", "key": "Pin Name", "value": "VSS"}),
                ("PIN", "deleted", {}), ("PIN", "deleted", None),
                ("DOCHEAD", "", {"docType": "SCH_PAGE", "uuid": "page"})]
        for part in ["A", "B"]:
            rows += [("COMPONENT", part, {"partId": part}),
                     ("ATTR", part+"1", {"parentId": part, "key": "Symbol", "value": "symbol"}),
                     ("ATTR", part+"2", {"parentId": part, "key": "Designator", "value": "U3"})]
        path.write_text("\n".join(json.dumps({"type": k, "id": i})+"||"+
                                  (json.dumps(d) if d is not None else "")+"|" for k, i, d in rows),
                        encoding="utf-8")
        _, page, lib = native(path, "SCH_PAGE")
        self.assertNotIn(("PIN", "deleted"), lib["symbol"])
        self.assertEqual(native_names(page, lib, {"U3"}), {"U3.3": "VSS"})


class Evidence(Fixture):
    def test_native_pads_and_inventory(self):
        board = {("ATTR", "1"): {"key": "Designator", "parentId": "c", "value": "U3"},
                 ("PAD_NET", '["PAD_NET","c","1","k"]'): {"padNet": "0V"}}
        sch = {"pins": {"U3": {"pins": {"1": "0V"}}}}
        self.inv["nets"][0]["pins"] = ["U3.1"]
        self.inv["nets"][1]["pins"] = []
        self.assertEqual(compare_pins(self.inv, sch, sch, board)["connected_pins"], 1)
        board["PAD_NET", '["PAD_NET","c","1","k"]']["padNet"] = "+3V3"
        self.assertRaises(ValueError, compare_pins, self.inv, sch, sch, board)
        board["PAD_NET", '["PAD_NET","c","1","other"]'] = {"padNet": "0V"}
        self.assertRaises(ValueError, pad_nets, board)

    def test_class_member_assignment_and_limits(self):
        spec = {"name": "V", "track": "T", "nets": ["+3V3"], "unit": "mil",
                "layers": {"1": [10, 20, 100]}, "all_power": True}
        rule = {"unit": "mil", "form": {"data": {"1": {"minValue": 10, "defaultValue": 20,
                                                        "maxValue": 100}}}}
        sub = {"type": "net", "name": "+3V3", "Track": "T"}
        rules = {"classes": [{"name": "V", "nets": ["+3V3"]}],
                 "nets": [{"type": "netClass", "name": "V", "Track": "T", "sub": [sub]}],
                 "cfg": {"config": {"Physics": {"Track": {"T": rule}}}}}
        track = {"isOpen": True, "content": [{"layerId": 1, "stroMin": 10, "stroDef": 20, "stroMax": 100}]}
        board = {("NET", '["NET","+3V3"]'): {"netType": "V"},
                 ("RULE_SELECTOR", '["RULE_SELECTOR",["NET_CLASS","V"]]'): {"ruleKeyValue": {"TRACK": "T"}},
                 ("RULE", '["RULE","TRACK","T"]'): {"ruleState": "NORMAL",
                                                    "ruleContext": {"unit": "mil", "track": track}}}
        self.assertEqual(track_class(spec, rules, board, self.inv)["track"], "T")
        selector = board["RULE_SELECTOR", '["RULE_SELECTOR",["NET_CLASS","V"]]']["ruleKeyValue"]
        with patch.dict(selector, TRACK=["T",None]):
            self.assertEqual(track_class(spec,rules,board,self.inv)["track"], "T")
        with patch.dict(selector, TRACK=["T","override"]):
            self.assertRaises(ValueError, track_class, spec,rules,board,self.inv)
        for obj, key, wrong in [(sub, "Track", "default"), (rules["classes"][0], "nets", []),
                                (track["content"][0], "stroDef", 8), (rule, "unit", "mm"),
                                (rules["nets"][0], "Track", "default"), (track, "isOpen", False)]:
            with patch.dict(obj, {key: wrong}):
                self.assertRaises(ValueError, track_class, spec, rules, board, self.inv)

    def test_reopen_does_not_trust_equal(self):
        path = self.root / "snapshot"
        path.write_bytes(b"pcb")
        loc = {key: path for key in ("project", "sch_sha256", "pcb_sha256")}
        self.inv["schematic_sha256"] = sha(path)
        doc = {"board": dict.fromkeys("COMPONENT LINE VIA POUR POURED TEARDROP PAD_NET".split(), 0),
               "page": dict.fromkeys("COMPONENT WIRE LINE RECT".split(), 0), "rat": 0, "sch": [], "pcb": []}
        data = {**{k: sha(path) for k in loc}, "before": doc, "after": dict(doc), "equal": True,
                "time": "test", "tool": "lceda-pro test", "method": "check(true,false,true)"}
        pcb = {"drc": [], "rat": {"items": [], "total": 0, "hasMore": False}}
        board = {("LAYER", str(k)): {"layerType": k, "use": True} for k in ["TOP", "BOTTOM"]}

        def verify():
            put(self.root / "reopened.json", data)
            return reopen(loc, self.inv, {"drc": doc["sch"]}, pcb, {}, board, self.root)

        self.assertEqual(verify()["ratlines"], 0)
        board[("TEARDROP", "t")] = {}
        doc["board"]["TEARDROP"] = 1
        self.assertEqual(checked(verify)["status"], "blocked")
        del board[("TEARDROP", "t")]
        doc["board"]["TEARDROP"] = 0
        for obj, key, value in [(data["after"], "rat", 1), (doc["board"], "VIA", 7),
                                (data, "method", "check(true,false)"), (pcb["rat"], "hasMore", True)]:
            with patch.dict(obj, {key: value}):
                self.assertRaises(ValueError, verify)
        doc["sch"].append({"type": "warn", "rule": "ONENETNAME"})
        self.assertRaises(ValueError, verify)
        doc["sch"].clear()
        path.write_bytes(b"changed")
        self.assertRaises(ValueError, verify)

    def test_layout_cannot_reuse_final(self):
        (self.root / "final.epcb2").write_bytes(b"pcb")
        target = self.root / "final.epcb2"
        put(self.root / "stage-layout.json", {"project": "test", "artifacts": {"pcb": {"path": target.name}}})
        with self.assertRaisesRegex(ValueError, "independent"):
            stage_audit(self.root, self.inv, {"pcb_sha256": target}, {}, "layout")

    def test_gif_sequence_and_captures(self):
        try:
            from PIL import Image, ImageSequence
        except ImportError:
            self.skipTest("Pillow required for GIF decode")
        folder = self.root / "gif_frames"
        folder.mkdir()
        rows, checks, images = [], {}, []
        for n in range(8):
            im = Image.new("RGB", (10, 10), (n * 25, 30, 50))
            images.append(im)
            path = folder / f"{n}.png"
            im.save(path)
            rows.append({"stage": "SCH" if n < 3 else "PCB", "index": n, "timestamp": n,
                         "action": "test", "sha256": sha(path), "file": path.name, "components":
                         2 if n < 3 else min(n - 3, 2), "wires": n if n < 3 else 0,
                         "lines": max(0, n - 5), "vias": 0, "pours": 0})
        for kind, frames in [("SCH", images[:3]), ("PCB", images[3:]), ("ALL", images)]:
            file = self.root / f"T_{kind}.gif"
            frames[0].save(file, save_all=True, append_images=frames[1:])
            with Image.open(file) as gif:
                hashes = [hashlib.sha256(i.convert("RGB").tobytes()).hexdigest()
                          for i in ImageSequence.Iterator(gif)]
            checks[kind] = {"frames": len(frames), "unique": len(frames), "resolution": [10, 10],
                            "gif_sha256": sha(file), "decoded_sha256": hashes}
        def verify():
            put(self.root / "gif-check.json", checks)
            put(self.root / "reopened.json", {"gif_manifest_sha256": sha(put(folder / "manifest.json", rows))})
            page = {(k, n): {} for k in ("COMPONENT", "WIRE") for n in range(2)}
            board = {(k, n): {} for k in ("COMPONENT", "LINE") for n in range(2)}
            return gif_evidence(self.root, self.root, page, board)

        self.assertEqual(verify()["ALL"], 8)
        for item, key, value in [(rows[2], "stage", "PCB"), (rows[-1], "lines", 3),
                                 (rows[1], "sha256", rows[0]["sha256"]),
                                 (checks["ALL"], "decoded_sha256", ["wrong"] * 8)]:
            with patch.dict(item, {key: value}):
                self.assertRaises(ValueError, verify)
        (folder / "0.png").unlink()
        self.assertEqual(checked(verify)["status"], "blocked")


if __name__ == "__main__":
    unittest.main()
