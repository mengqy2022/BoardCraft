"""Verify the frozen public demo. Success means detection worked, never PCB approval."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def verify(report, baseline):
    if report.get("live_eda") is not False or report.get("mode") != "examples":
        raise ValueError("Expected offline examples report")
    if (report["skill"], report["version"]) != (baseline["skill"], baseline["version"]):
        raise ValueError("Different audit version")
    records = {case["project"]: case for case in report["cases"]}
    if len(records) != 6 or len(report["cases"]) != 6 or len(baseline["cases"]) != 6:
        raise ValueError("Six distinct snapshots are required")
    print("BoardCraft  /  offline review  /  six snapshots")
    print("case        pins    PCB DRC    rats   SCH warns    frames")
    for saved in baseline["cases"]:
        project = saved["project"]
        current = records[project]
        if current["sources"] != saved["sources"] or current["revision"] != saved["revision"]:
            raise ValueError(f"{project} source revision changed")
        checks, expected = current["checks"], saved["checks"]
        for key in ("pin_roles", "pin_parity", "reopened", "track_classes", "gif", "rule_gate"):
            if checks[key] != expected[key]:
                raise ValueError(f"{project} changed {key} evidence")
        for key in ("routing", "pin_parity", "reopened", "rule_gate", "gif"):
            if checks[key]["status"] != "ok":
                raise ValueError(f"{project} cannot verify {key}")
        for key in ("layout", "final"):
            if checks[key] != expected[key] or checks[key]["status"] != "blocked":
                raise ValueError(f"{project} changed {key} evidence")
        opened = checks["reopened"]
        label = project.removeprefix("BoardCraft_").removesuffix("_Codex")
        print(f"{label:<10}{checks['pin_parity']['connected_pins']:>6}"
              f"{opened['pcb_drc']:>11}{opened['ratlines']:>8}"
              f"{len(opened['schematic_warnings']):>12}{checks['gif']['ALL']:>10}")
    wrong = records["BoardCraft_D_Codex"]["checks"]["pin_roles"]
    corrected = records["BoardCraft_D_U6_GND"]["checks"]["pin_roles"]
    if wrong["errors"] != ["GROUND_TO_POSITIVE U6.7 VSS/VSSA -> +3V3"]:
        raise ValueError("D must trigger the supply error")
    if corrected["errors"] or "U6.7 VSS/VSSA -> GND" not in corrected["rail_pins"]:
        raise ValueError("D correction did not resolve the supply error")
    power = records["BoardCraft_E_Codex"]["checks"]["track_classes"]
    if power["status"] != "ok" or len(power["checked"][0]["nets"]) != 7:
        raise ValueError("E must cover all seven supply nets")
    print("D       " + wrong["errors"][0])
    print("D fix   " + next(pin for pin in corrected["rail_pins"] if pin.startswith("U6.7 ")))
    print("E       PWR_Class / 7 nets / Track PWR")
    print("Demo verified. PCB-V07 blocked on all six. No live DRC.")


def main():
    try:
        import PIL  # noqa: F401
    except ImportError:
        raise SystemExit("Install Pillow first: python -m pip install Pillow")
    result = subprocess.run([sys.executable, "-B", str(ROOT / "tools/contest_audit.py"), "examples"],
                            cwd=ROOT, stdout=subprocess.PIPE)
    if result.returncode != 1:
        raise SystemExit("Expected the archived negative case. Run tools/contest_audit.py examples.")
    try:
        report = json.loads(result.stdout)
        for case in report["cases"]:
            if "checks" not in case:
                raise ValueError(f"{case.get('folder')}: {case.get('reason')}")
        baseline = json.loads((ROOT / "evidence/contest-audit/results.json").read_text(encoding="utf-8"))
        verify(report, baseline)
    except (OSError, KeyError, ValueError, TypeError, IndexError) as error:
        raise SystemExit(f"Demo verification failed: {error}") from error


if __name__ == "__main__":
    main()
