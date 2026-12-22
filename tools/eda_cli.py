"""Strict wrapper for the native JLCEDA Pro CLI.

Two failure modes matter here:

1. The CLI process exits 0 even when the requested operation fails, and its
   ``ok:true`` envelope only means that the code ran.  Every call therefore
   checks the nested ``value.ok`` and business summaries before succeeding.
2. The Electron banner is written to stdout ahead of the JSON envelope, so
   the envelope is found by scanning lines, not by parsing the whole stream.

This module does not start or stop the editor implicitly.  ``open_project``
passes ``--headless true`` explicitly so an EDA session can be created without
a visible window when the native CLI is allowed to spawn its owner process.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

DEFAULT_CLI = Path(os.environ.get("LCEDA_PRO_CLI", r"E:\Software\lceda-pro\lceda-pro.exe"))


def require(cond, message):
    if not cond:
        raise RuntimeError(message)


def envelope_from(text):
    """Return the last complete JSON object line in CLI output."""
    found = None
    for line in (text or "").splitlines():
        s = line.strip()
        if not s.startswith("{"):
            continue
        try:
            found = json.loads(s)
        except json.JSONDecodeError:
            continue
    return found


def run(args, cli=None, timeout=600000):
    """Run one CLI command and return (envelope, raw_stdout, raw_stderr)."""
    exe = Path(cli) if cli else DEFAULT_CLI
    require(exe.is_file(), f"CLI not found: {exe}")
    cp = subprocess.run([str(exe), *[str(a) for a in args]], capture_output=True,
                        text=True, encoding="utf-8", errors="replace", timeout=timeout)
    return envelope_from(cp.stdout), cp.stdout, cp.stderr


def check(envelope, what="CLI call"):
    """Enforce top-level ok, nested value.ok and nested summary errors."""
    require(isinstance(envelope, dict), f"{what}: no JSON envelope")
    require(envelope.get("ok") is True, f"{what}: top-level not ok: {envelope.get('error')}")
    value = envelope.get("value")
    if isinstance(value, dict):
        require(value.get("ok") is not False,
                f"{what}: inner value.ok is false: {value.get('error') or value.get('summary')}")
        summary = value.get("summary")
        if isinstance(summary, dict):
            n = summary.get("error", 0)
            require(n == 0, f"{what}: summary.error={n}: {summary}")
    return value


def validate_source(path, cli=None, allow_warnings=False, timeout=300000):
    """Native format gate for an .eprj3 source file. Missing file is an error."""
    path = Path(path)
    require(path.is_file(), f"Source file not found: {path}")
    env, out, err = run(["format", "validate", "--file", str(path)], cli=cli, timeout=timeout)
    value = check(env, f"format validate {path.name}")
    summary = value.get("summary", {}) if isinstance(value, dict) else {}
    warnings = int(summary.get("warning", 0))
    if not allow_warnings:
        require(warnings == 0, f"{path.name}: {warnings} format warning(s): {summary}")
    return dict(path=str(path), ok=True, summary=summary,
                records=(value.get("input") or {}).get("records"),
                raw_envelope=env)


def doctor(cli=None, timeout=120000):
    env, _, _ = run(["doctor"], cli=cli, timeout=timeout)
    return check(env, "doctor")


def mode_query(cli=None, timeout=120000):
    env, _, _ = run(["mode", "query"], cli=cli, timeout=timeout)
    return check(env, "mode query")


def session_list(cli=None, timeout=120000):
    env, _, _ = run(["session", "list"], cli=cli, timeout=timeout)
    return check(env, "session list")


def open_project(path, headless=True, cli=None, timeout=600000):
    """Open a project and return the session id. No GUI window when headless."""
    path = Path(path)
    require(path.is_file(), f"Project not found: {path}")
    args = ["open", "--path", str(path)]
    if headless:
        args += ["--headless", "true"]
    env, out, err = run(args, cli=cli, timeout=timeout)
    value = check(env, f"open {path.name}")
    if isinstance(value, str):
        session = value
    elif isinstance(value, dict):
        session = value.get("sessionId") or value.get("session") or value.get("id")
    else:
        session = None
    require(session, f"open {path.name}: no session id in {value!r}")
    return dict(session=session, headless=bool(headless), project=str(path), envelope=env)


def invoke(session, code=None, code_file=None, args=None, timeout=600000, cli=None):
    """Invoke EDA code; business success must be asserted inside the code."""
    require(bool(code) != bool(code_file), "Supply exactly one of code / code_file")
    cmd = ["invoke", "--session", str(session), "--timeout", str(int(timeout))]
    if code_file:
        cmd += ["--code-file", str(code_file)]
    else:
        cmd += ["--code", code]
    if args is not None:
        cmd += ["--args", json.dumps(args, ensure_ascii=False)]
    env, out, err = run(cmd, cli=cli, timeout=timeout + 60000)
    return check(env, "invoke")


def close_session(session, cli=None, destroy=False, timeout=180000):
    args = ["session", "close", "--session", str(session)]
    if destroy:
        args += ["--destroy"]
    env, _, _ = run(args, cli=cli, timeout=timeout)
    return check(env, "session close")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("validate", help="native format gate")
    p.add_argument("file", type=Path)
    p.add_argument("--allow-warnings", action="store_true")
    p = sub.add_parser("open", help="headless project open")
    p.add_argument("project", type=Path)
    p.add_argument("--visible", action="store_true", help="open a visible window instead")
    p = sub.add_parser("invoke")
    p.add_argument("session")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--code")
    g.add_argument("--code-file", type=Path)
    p.add_argument("--args-json", default=None)
    p.add_argument("--timeout", type=int, default=600000)
    for name in ("doctor", "mode", "sessions"):
        sub.add_parser(name)
    p = sub.add_parser("close")
    p.add_argument("session")
    p.add_argument("--destroy", action="store_true")
    ap.add_argument("--cli", type=Path, default=None, help=argparse.SUPPRESS)
    args = ap.parse_args()
    cli = args.cli
    if args.cmd == "validate":
        result = validate_source(args.file, cli=cli, allow_warnings=args.allow_warnings)
        print(json.dumps(result["summary"], ensure_ascii=False))
    elif args.cmd == "open":
        print(json.dumps(open_project(args.project, headless=not args.visible, cli=cli),
                         ensure_ascii=False, default=str))
    elif args.cmd == "invoke":
        a = json.loads(args.args_json) if args.args_json else None
        print(json.dumps(invoke(args.session, code=args.code,
                                code_file=args.code_file, args=a,
                                timeout=args.timeout, cli=cli), ensure_ascii=False, default=str)[:4000])
    elif args.cmd == "doctor":
        print(json.dumps(doctor(cli=cli), ensure_ascii=False, default=str))
    elif args.cmd == "mode":
        print(json.dumps(mode_query(cli=cli), ensure_ascii=False, default=str))
    elif args.cmd == "sessions":
        print(json.dumps(session_list(cli=cli), ensure_ascii=False, default=str))
    elif args.cmd == "close":
        print(json.dumps(close_session(args.session, cli=cli, destroy=args.destroy),
                         ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
