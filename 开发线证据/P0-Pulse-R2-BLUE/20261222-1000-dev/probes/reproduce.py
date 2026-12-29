"""Reproduce the three P0.3 false-pass gates on temporary copies only.

Never writes the source projects. Each probe mutates an in-memory Gerber text
or a simulated CLI envelope, then calls the CURRENT tool to record the
pre-fix verdict. Output: probes/before.json.
"""
import io
import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[4] / "contest" / "BoardCraft"
sys.path.insert(0, str(ROOT / "tools"))
import gerber_consistency as gc
import eda_cli

RUN = HERE.parent
BASE = RUN.parent / "20261222-0915-r2"
PCB = BASE / "B_c26" / "pcb" / "PCB1.epcb2"
GERBER_ZIP = BASE / "B-bottom.GBL"
FIRST_A = BASE / "first_pass_A.json"
FIRST_B = BASE / "first_pass_B.json"


def gerber_zip_from(text, name="mutated.GBL"):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(name, text)
    return buf.getvalue()


def read_gerber():
    with zipfile.ZipFile(GERBER_ZIP) as z:
        return z.read("Gerber_BottomLayer.GBL").decode("ascii")


def via_flash_lines(text):
    seg = text.split("G04 Via Start*")[1].split("G04 Via End*")[0]
    return [l for l in seg.splitlines() if "D03*" in l]


def write_zip(path, text):
    path.write_bytes(gerber_zip_from(text))


def probe_gerber():
    """Four mutations of the real bottom Gerber; check() verdict before fix."""
    out = {}
    cases = {}

    # 1) remove exactly one via flash (keep all endpoints, keep total count >= vias-? )
    t = read_gerber()
    vias = via_flash_lines(t)
    drop = vias[0]
    cases["remove_one_via_flash"] = t.replace(drop + "\n", "", 1)

    # 2) translate one via centre but keep flash count identical
    t2 = read_gerber()
    v2 = via_flash_lines(t2)
    m = re.search(r"X(-?\d+)Y(-?\d+)D03", v2[0])
    x, y = int(m.group(1)), int(m.group(2))
    # 8000 Gerber units = 0.08 mm = 3.15 mil, well beyond the 0.2 mil tolerance.
    cases["shift_one_via"] = t2.replace(v2[0], v2[0].replace(f"X{x}Y{y}", f"X{x+8000}Y{y+8000}"), 1)

    # 3) change one track width (aperture D18 -> D10) but keep endpoints
    t3 = read_gerber().replace("G54D18*", "G54D10*", 1)
    cases["change_track_width"] = t3

    # 4) keep endpoints but break the middle of one track segment
    #    Replace a single D01 end-vertex with a D02 pen-up then continue elsewhere:
    #    retains both original endpoints in the coordinate stream yet breaks the drawn line.
    t4 = read_gerber()
    lines = t4.splitlines()
    track_i = next(i for i, l in enumerate(lines) if "G04 Track Start*" in l)
    # find a D01 line in track section; turn it into a D02 (pen-up) while its start
    # point still exists as the previous D02 -> endpoint coverage unchanged.
    for i in range(track_i, len(lines)):
        if lines[i].strip().endswith("D01*") and i + 1 < len(lines):
            lines[i] = lines[i].replace("D01*", "D02*")
            break
    cases["break_track_middle"] = "\n".join(lines)

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        for name, text in cases.items():
            zp = td / (name + ".zip")
            write_zip(zp, text)
            try:
                r = gc.check(PCB, zp)
                out[name] = {
                    "pass_gate": r["pass_gate"],
                    "endpoint_coverage": r["endpoint_coverage"],
                    "via_count": r["via_count"],
                    "gerber_flashes": r["gerber_flashes"],
                    "verdict": "FALSE_PASS" if r["pass_gate"] else "rejected",
                }
            except Exception as exc:  # noqa: BLE001
                out[name] = {"verdict": "rejected", "error": type(exc).__name__ + ": " + str(exc)[:200]}
    return out


def probe_teardrop():
    """A first-pass record applied to B, and malformed envelopes, with CURRENT tool."""
    import blue_teardrop_rebuild as bt
    out = {}
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        def attempt(label, fp_path, pcb=PCB):
            outp = td / (label + ".epcb2")
            try:
                r = bt.rebuild(pcb, fp_path, outp)
                out[label] = {"accepted": True, "added": r["added"], "verdict": "FALSE_PASS"}
            except Exception as exc:  # noqa: BLE001
                out[label] = {"accepted": False, "verdict": "rejected",
                              "error": type(exc).__name__ + ": " + str(exc)[:200]}

        attempt("A_firstpass_for_B", FIRST_A)
        attempt("actual_B", FIRST_B)

        # failed envelope with no drc field, only rat.total=0
        bad = {"ok": True, "value": {"result": {"rat": {"total": 0}, "ok": True}}}
        p = td / "failed_no_drc.json"
        p.write_text(json.dumps(bad), encoding="utf-8")
        attempt("failed_envelope_missing_drc", p)
    return out


def probe_cli_empty():
    out = {}
    cases = {
        "empty_value": {"ok": True, "value": {}},
        "inner_fail": {"ok": True, "value": {"ok": False, "error": "boom"}},
        "missing_count": {"ok": True, "value": {"ok": True, "summary": {"error": 0}}},
        "banner_prefix": None,
    }
    for name, env in cases.items():
        try:
            if name == "banner_prefix":
                text = '[1222/091305:ERROR:electron] NODE_OPTIONS unsupported\n' + json.dumps(
                    {"ok": True, "value": {"ok": True, "summary": {"error": 0, "warning": 0}}})
                parsed = eda_cli.envelope_from(text)
                value = eda_cli.check(parsed, "format validate")
                out[name] = {"accepted": True, "summary": value.get("summary"), "verdict": "PASS"}
                continue
            value = eda_cli.check(env, "format validate")
            out[name] = {"accepted": True, "summary": value.get("summary") if isinstance(value, dict) else None,
                         "verdict": "FALSE_PASS" if value == {} else "PASS"}
        except Exception as exc:  # noqa: BLE001
            out[name] = {"accepted": False, "verdict": "rejected",
                         "error": type(exc).__name__ + ": " + str(exc)[:200]}
    return out


def main():
    result = {
        "purpose": "pre-fix false-pass baseline; mutations are in-memory/temporary only",
        "pcb_sha256_B": shutil.sha256(PCB) if hasattr(shutil, "sha256") else __import__("hashlib").sha256(PCB.read_bytes()).hexdigest(),
        "gerber": probe_gerber(),
        "teardrop": probe_teardrop(),
        "cli": probe_cli_empty(),
    }
    (HERE / "before.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
