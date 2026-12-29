"""Reproduce Codex 2026-12-22 14:41 adversarial checks against the current gates.

Run from anywhere:  python -B <this file>
Writes  before.json / after.json next to this file depending on --tag.
This script only reads the archived evidence and writes into a temp dir.
"""
import argparse
import io
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
TOOLS = ROOT / "contest" / "BoardCraft" / "tools"
sys.path.insert(0, str(TOOLS))

import blue_teardrop_rebuild as bt          # noqa: E402
import gerber_consistency as gc             # noqa: E402
from unittest import mock                    # noqa: E402
import eda_cli                               # noqa: E402

RUN = ROOT / "runs" / "P0-Pulse-R2-BLUE" / "20261222-0915-r2"
PCB_B = RUN / "B_c26" / "pcb" / "PCB1.epcb2"
PCB_PRE = RUN / "B_new_pcb.epcb2"
PRJ_B = RUN / "B_c26" / "BoardCraft_F_Pulse_R2.eprj3"
FP_A = RUN / "first_pass_A.json"
FP_B = RUN / "first_pass_B.json"
GBL_ZIP = RUN / "B-bottom.GBL"


def bound(td, name, envelope, utc="2026-12-22T02:00:00Z"):
    out = td / (name + ".json")
    bt.bind_first_pass(PCB_PRE, envelope, PRJ_B, out, utc=utc)
    return out


def tamper(td, name, src, mutate):
    d = json.loads(Path(src).read_text(encoding="utf-8"))
    mutate(d["value"] if "envelope" not in d else d["envelope"]["value"])
    p = td / (name + ".json")
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return p


def get_zip_text():
    with zipfile.ZipFile(GBL_ZIP) as z:
        return {n: z.read(n) for n in z.namelist()}


def make_zip(td, name, entries):
    p = td / (name + ".zip")
    with zipfile.ZipFile(p, "w") as z:
        for n, data in entries.items():
            z.writestr(n, data)
    return p


def flip(td, name, mutate, delete_drill=False):
    entries = get_zip_text()
    text = entries["Gerber_BottomLayer.GBL"].decode("ascii")
    text = mutate(text)
    entries["Gerber_BottomLayer.GBL"] = text.encode("ascii")
    if delete_drill:
        entries = {k: v for k, v in entries.items()
                   if not k.endswith("PTH_Through_Via.DRL")}
    return make_zip(td, name, entries)


def pad_lines(text):
    seg = text.split("G04 Pad Start*")[1].split("G04 Pad End*")[0]
    return [l for l in seg.splitlines() if "D03*" in l]


def via_lines(text):
    seg = text.split("G04 Via Start*")[1].split("G04 Via End*")[0]
    return [l for l in seg.splitlines() if "D03*" in l]


def probe():
    out = {}
    with tempfile.TemporaryDirectory() as raw:
        td = Path(raw)
        # --- teardrop: A raw envelope bound as B (counts.lines 200 vs actual 199) ---
        try:
            p = bound(td, "rawA_as_B", FP_A)
            r = bt.rebuild(PCB_PRE, p, td / "rawA_out.epcb2", project=PRJ_B)
            out["rawA_bound_as_B"] = dict(accepted=True, added=r["added"], produced=True)
        except Exception as e:
            out["rawA_bound_as_B"] = dict(accepted=False, reason=str(e)[:160], code=getattr(e, "code", None))
        # --- clean control ---
        try:
            p = bound(td, "clean", FP_B)
            r = bt.rebuild(PCB_PRE, p, td / "clean_out.epcb2", project=PRJ_B)
            out["clean_teardrop"] = dict(accepted=True, added=r["added"], produced=True)
        except Exception as e:
            out["clean_teardrop"] = dict(accepted=False, reason=str(e)[:160])
        base = bound(td, "base", FP_B)
        cases = {
            "negative_rat": lambda v: v["rat"].update(total=-1, listed=-1),
            "bad_utc": None,
            "wrong_inner_uuid": lambda v: v.update(pcb_uuid="deadbeefdeadbeef"),
            "missing_drc": lambda v: v.pop("drc", None),
            "real_drc_error": lambda v: v.update(drc=[{"code": "X"}]),
            "real_ratline": lambda v: v["rat"].update(total=1, listed=1),
        }
        for name, mut in cases.items():
            if name == "bad_utc":
                d = json.loads(base.read_text(encoding="utf-8"))
                d["utc"] = "yesterday"
                p = td / "bad_utc.json"
                p.write_text(json.dumps(d), encoding="utf-8")
            else:
                p = tamper(td, name, base, mut)
            try:
                bt.validate_first_pass(PCB_PRE, p, project=PRJ_B)
                out[name] = dict(accepted=True)
            except Exception as e:
                out[name] = dict(accepted=False, code=getattr(e, "code", type(e).__name__),
                                 reason=str(e)[:120])

        # --- gerber ---
        entries = get_zip_text()
        clean = make_zip(td, "clean_GBL", entries)
        cases_g = {
            "clean_GBL": clean,
            "omit_drill": flip(td, "omit_drill", lambda t: t, delete_drill=True),
            "delete_pad": flip(td, "delete_pad", lambda t: t.replace(pad_lines(t)[0] + "\n", "", 1)),
            "delete_via": flip(td, "delete_via", lambda t: t.replace(via_lines(t)[0] + "\n", "", 1)),
        }
        # extra track segment: append a D01 draw inside the Track section
        def add_seg(t):
            seg = t.split("G04 Track Start*")[1].split("G04 Track End*")[0]
            new = seg + "\nG01X1498600Y673100D02*\nG01X1498600Y700000D01*\n"
            return t.replace(seg, new, 1)
        cases_g["extra_segment"] = flip(td, "extra_segment", add_seg)
        # remove one copper region pair
        def drop_region(t):
            return re.sub(r"G36\*[\s\S]*?G37\*", "", t, count=1)
        cases_g["remove_ground"] = flip(td, "remove_ground", drop_region)
        for name, path in cases_g.items():
            try:
                r = gc.check(PCB_B, path)
                out[name] = dict(pass_gate=r["pass_gate"], failures=r["failures"],
                                 pending=r["pending"], pads=r["gerber_pad_flashes"],
                                 tracks=r["gerber_track_segments"],
                                 regions=r["region_pairs"])
            except Exception as e:
                out[name] = dict(error=str(e)[:160])

        # --- cli: missing input.path ---
        env = {"ok": True, "value": {"ok": True,
                                     "summary": {"error": 0, "warning": 0},
                                     "input": {}}}
        with mock.patch.object(eda_cli, "run", return_value=(env, "", "")):
            try:
                eda_cli.validate_source(GBL_ZIP)   # any existing file; path is ignored
                out["missing_input"] = dict(accepted=True)
            except Exception as e:
                out["missing_input"] = dict(accepted=False, reason=str(e)[:160])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="before")
    args = ap.parse_args()
    result = probe()
    (HERE / (args.tag + ".json")).write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
