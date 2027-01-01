"""Thin entry point for the unified-condition E2E suite (no duplicated logic)."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SUITE = ROOT / "model-compatibility" / "run_suite.py"


def main() -> int:
    print("agent_e2e: host-level suite; model-level status stays NOT_TESTED until the underlying model identity is verifiable.")
    return subprocess.run([sys.executable, "-B", str(SUITE)], cwd=ROOT).returncode


if __name__ == "__main__":
    raise SystemExit(main())
