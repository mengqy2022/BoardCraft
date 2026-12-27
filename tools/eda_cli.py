"""Strict wrapper for the native JLCEDA Pro CLI.

Two failure modes matter here:

1. The CLI process exits 0 even when the requested operation fails, and its
   ``ok:true`` envelope only means that the code ran.  Every call therefore
   checks the nested ``value.ok`` and business summaries before succeeding.
2. The Electron banner is written to stdout ahead of the JSON envelope, so
   the envelope is found by scanning lines, not by parsing the whole stream.

P0.3-04 hardening: a successful *envelope* with an empty value object, a value
whose ``ok`` is absent, or a summary with missing / non-integer counters is no
longer a pass.  Each call site declares the value shape its command must
return, so a format-validate reply cannot satisfy an open or invoke call.
Missing counters are never defaulted to zero.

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
    """Return the last complete JSON object line in CLI output.

    Electron writes its banner before the envelope; unrelated object lines are
    skipped and only a well-formed JSON object is accepted.
    """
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


def _shape(value, kind, what):
    """Validate the command-specific value shape declared by the caller."""
    if kind == "object":
        require(isinstance(value, dict) and bool(value),
                f"{what}: empty or non-object value: {value!r}")
    elif kind == "list":
        require(isinstance(value, list), f"{what}: non-list value: {value!r}")
    elif kind == "string":
        require(isinstance(value, str) and bool(value.strip()),
                f"{what}: empty session value: {value!r}")
    elif kind == "string_or_object":
        ok = (isinstance(value, str) and bool(value.strip())) or (
            isinstance(value, dict) and bool(value))
        require(ok, f"{what}: empty value: {value!r}")


def check(envelope, what="CLI call", expect=None):
    """Enforce top-level ok, a non-empty value and valid business counters.

    ``expect`` declares the required value shape and fields for a command::

        {"kind": "object|list|string|string_or_object",
         "ok": True,                 # require value.ok is exactly True
         "fields": ("summary", ...)} # required keys when value is an object

    A ``summary`` block, when present, must carry integer ``error`` and
    ``warning`` counters and ``error == 0``.  A missing counter is never read
    as zero: it is a malformed reply and rejected.
    """
    require(isinstance(envelope, dict), f"{what}: no JSON envelope")
    require(envelope.get("ok") is True,
            f"{what}: top-level not ok: {envelope.get('error')}")
    require("value" in envelope, f"{what}: missing value field")
    value = envelope["value"]

    if expect:
        _shape(value, expect.get("kind"), what)
    if isinstance(value, dict):
        require(bool(value), f"{what}: empty value object")
        # An explicit inner ok must be exactly True, never absent/None/False.
        if "ok" in value:
            require(value["ok"] is True,
                    f"{what}: inner value.ok is not true: "
                    f"{value.get('error') or value.get('summary')}")
        if expect and expect.get("ok") is True:
            require(value.get("ok") is True,
                    f"{what}: inner value.ok missing or not true")
        required_fields = (expect or {}).get("fields", ())
        for key in required_fields:
            require(key in value, f"{what}: missing required field {key}")
        summary = value.get("summary")
        # A declared summary must be a real object, never null: a null summary
        # carries no error/warning counters and must not pass as a clean reply.
        if "summary" in required_fields:
            require(isinstance(summary, dict), f"{what}: summary is not an object: {summary!r}")
        if summary is not None:
            require(isinstance(summary, dict), f"{what}: summary is not an object")
            for key in ("error", "warning"):
                require(key in summary, f"{what}: summary.{key} missing")
                require(type(summary[key]) is int,
                        f"{what}: summary.{key} is not int: {summary[key]!r}")
            require(summary["error"] == 0,
                    f"{what}: summary.error={summary['error']}: {summary}")
    return value


def run(args, cli=None, timeout=600000):
    """Run one CLI command and return (envelope, raw_stdout, raw_stderr)."""
    exe = Path(cli) if cli else DEFAULT_CLI
    require(exe.is_file(), f"CLI not found: {exe}")
    cp = subprocess.run([str(exe), *[str(a) for a in args]], capture_output=True,
                        text=True, encoding="utf-8", errors="replace", timeout=timeout)
    # A non-zero process exit is a hard failure even if a stale JSON line is present.
    require(cp.returncode == 0,
            f"{args[0] if args else 'CLI'}: exit {cp.returncode}: "
            f"{(cp.stderr or cp.stdout)[-300:]}")
    return envelope_from(cp.stdout), cp.stdout, cp.stderr


FORMAT_EXPECT = {"kind": "object", "ok": True, "fields": ("input", "summary")}


def validate_source(path, cli=None, allow_warnings=False, timeout=300000):
    """Native format gate for an .eprj3 source file. Missing file is an error."""
    path = Path(path)
    require(path.is_file(), f"Source file not found: {path}")
    env, out, err = run(["format", "validate", "--file", str(path)], cli=cli, timeout=timeout)
    value = check(env, f"format validate {path.name}", FORMAT_EXPECT)
    summary = value["summary"]
    warnings = summary["warning"]
    if not allow_warnings:
        require(warnings == 0, f"{path.name}: {warnings} format warning(s): {summary}")
    # The reply must identify the exact file it validated.  A missing input
    # block, a missing path, or a path pointing elsewhere is a malformed reply
    # and must never be silently accepted as a pass.
    inp = value.get("input")
    require(isinstance(inp, dict),
            f"{path.name}: CLI reply has no input identity object")
    declared = inp.get("path")
    require(isinstance(declared, str) and bool(declared.strip()),
            f"{path.name}: CLI reply has no non-empty input.path")
    require(Path(declared).resolve() == path.resolve(),
            f"{path.name}: input path mismatch: {declared}")
    return dict(path=str(path), ok=True, summary=summary,
                records=inp.get("records"), declared_path=declared,
                raw_envelope=env)


def doctor(cli=None, timeout=120000):
    env, _, _ = run(["doctor"], cli=cli, timeout=timeout)
    return check(env, "doctor", {"kind": "object", "fields": ("connected",)})


def mode_query(cli=None, timeout=120000):
    env, _, _ = run(["mode", "query"], cli=cli, timeout=timeout)
    return check(env, "mode query", {"kind": "object"})


def session_list(cli=None, timeout=120000):
    env, _, _ = run(["session", "list"], cli=cli, timeout=timeout)
    return check(env, "session list", {"kind": "list"})


def open_project(path, headless=True, cli=None, timeout=600000):
    """Open a project and return the session id. No GUI window when headless."""
    path = Path(path)
    require(path.is_file(), f"Project not found: {path}")
    args = ["open", "--path", str(path)]
    if headless:
        args += ["--headless", "true"]
    env, out, err = run(args, cli=cli, timeout=timeout)
    value = check(env, f"open {path.name}", {"kind": "string_or_object"})
    if isinstance(value, str):
        session = value
    elif isinstance(value, dict):
        session = value.get("sessionId") or value.get("session") or value.get("id")
    else:
        session = None
    require(session, f"open {path.name}: no session id in {value!r}")
    return dict(session=session, headless=bool(headless), project=str(path), envelope=env)


def invoke(session, code=None, code_file=None, args=None, timeout=600000, cli=None,
           expect=None):
    """Invoke EDA code; business success must be asserted inside the code.

    ``expect`` overrides the default value-shape contract for read-only scripts
    whose return object does not carry ``ok:true`` (for example
    ``check_sch_netname_uniqueness.js`` returns ``pass``).  It never relaxes the
    top-level ``ok`` or the ``summary.error == 0`` checks.
    """
    require(bool(code) != bool(code_file), "Supply exactly one of code / code_file")
    cmd = ["invoke", "--session", str(session), "--timeout", str(int(timeout))]
    if code_file:
        cmd += ["--code-file", str(code_file)]
    else:
        cmd += ["--code", code]
    if args is not None:
        cmd += ["--args", json.dumps(args, ensure_ascii=False)]
    env, out, err = run(cmd, cli=cli, timeout=timeout + 60000)
    return check(env, "invoke", expect or {"kind": "object", "ok": True})


def close_session(session, cli=None, destroy=False, timeout=180000):
    args = ["session", "close", "--session", str(session)]
    if destroy:
        args += ["--destroy"]
    env, _, _ = run(args, cli=cli, timeout=timeout)
    return check(env, "session close", {"kind": "object"})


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
