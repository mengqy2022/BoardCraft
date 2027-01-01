"""Unified 8-item post-change self-check for the public BoardCraft checkout.

Usage:
    python -B tools/selfcheck.py                 # all 8 checks, public checkout scope
    python -B tools/selfcheck.py --quick         # 6 static checks; 2/3 marked NOT_EXECUTED
    python -B tools/selfcheck.py --full          # after restoring local archive: 298 + 14 checks
    python -B tools/selfcheck.py --json out.json # write structured report
"""
from __future__ import annotations

import argparse
import ast
import json
import pathlib
import re
import subprocess
import sys
import time
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parents[1]
CLASSIFICATION = ROOT / "tests" / "classification.json"
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
PATH_RE = re.compile(
    r"(?<![\w/.-])((?:tools|tests|docs|profiles|references|review|evidence|examples|model-compatibility|scripts)"
    r"/[A-Za-z0-9_\-./\u4e00-\u9fff]+)"
)
RAW_PREFIX = "raw.githubusercontent.com/mengqy2022/BoardCraft/main/"
SKIP_DIRS = {".git"}


def run(cmd: list[str], env: dict | None = None) -> subprocess.CompletedProcess:
    import os
    e = os.environ.copy()
    e["PYTHONPATH"] = "tests"
    if env:
        e.update(env)
    return subprocess.run(cmd, cwd=ROOT, env=e, capture_output=True, text=True, encoding="utf-8", errors="replace")


def item(name: str, status: str, detail: str, errors: list[str] | None = None, elapsed: float = 0.0) -> dict:
    return {"name": name, "status": status, "detail": detail, "errors": errors or [], "duration_s": round(elapsed, 2)}


def load_classification() -> dict:
    return json.loads(CLASSIFICATION.read_text(encoding="utf-8"))


def check_python_syntax(args: argparse.Namespace) -> dict:
    t0 = time.monotonic()
    files = sorted(p for p in ROOT.rglob("*.py") if not SKIP_DIRS.intersection(p.relative_to(ROOT).parts))
    errors = []
    for p in files:
        try:
            ast.parse(p.read_text(encoding="utf-8", errors="replace"), filename=str(p.relative_to(ROOT)))
        except SyntaxError as exc:
            errors.append(f"{p.relative_to(ROOT)}:{exc.lineno}: {exc.msg}")
    status = "FAIL" if errors else "PASS"
    return item("1. Python syntax", status, f"{len(files)} .py files parsed", errors, time.monotonic() - t0)


def check_unit_tests(args: argparse.Namespace) -> dict:
    if args.quick:
        return item("2. Unit tests", "NOT_EXECUTED", "--quick skips execution")
    t0 = time.monotonic()
    data = load_classification()
    expected = data["totals"]["test_methods"] if args.full else data["totals"]["public_checkout_runnable_methods"]
    if args.full:
        proc = run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"])
    else:
        mods = [
            pathlib.Path(f["path"]).stem
            for f in data["files"]
            if f["layer"] in ("unit", "integration") and f["public_checkout"] == "PASS"
        ]
        proc = run([sys.executable, "-B", "-m", "unittest", *mods])
    out = proc.stdout + proc.stderr
    ran = re.search(r"^Ran (\d+) tests?", out, re.M)
    count = int(ran.group(1)) if ran else -1
    errors = []
    if proc.returncode != 0:
        errors.append((out.strip().splitlines() or ["unittest failed"])[-1])
    if count != expected:
        errors.append(f"expected {expected} tests, ran {count}")
    status = "FAIL" if errors else "PASS"
    return item("2. Unit tests", status, f"{count}/{expected} tests, rc={proc.returncode}", errors, time.monotonic() - t0)


def check_integration_tests(args: argparse.Namespace) -> dict:
    if args.quick:
        return item("3. Integration tests", "NOT_EXECUTED", "--quick skips execution")
    t0 = time.monotonic()
    data = load_classification()
    errors = []
    passed = 0
    executed = 0
    not_executed = 0
    groups = [("public_checkout_integration_checks", False), ("archived_integration_checks", True)]
    for key, needs_archive in groups:
        for entry in data[key]:
            cmd = entry["command"].split()
            if needs_archive and not args.full:
                not_executed += 1
                continue
            executed += 1
            proc = run(cmd)
            if proc.returncode == 0:
                passed += 1
            else:
                errors.append(f"{entry['command']} -> rc={proc.returncode}: " + (proc.stdout + proc.stderr).strip()[-200:])
    for script, expected in (("tests/test_route_rules.py", 10), ("tests/test_pcb_stage.py", 1), ("tests/test_schematic_drc_evidence.py", 4)):
        executed += 1
        proc = run([sys.executable, "-B", script])
        ran = re.search(r"^Ran (\d+) tests?", proc.stdout + proc.stderr, re.M)
        count = int(ran.group(1)) if ran else -1
        if proc.returncode == 0 and count == expected:
            passed += 1
        else:
            errors.append(f"{script} -> rc={proc.returncode}, ran={count}, expected={expected}")
    status = "FAIL" if errors else "PASS"
    detail = f"{passed}/{executed} executed OK; {not_executed} NOT_EXECUTED (archived evidence)"
    return item("3. Integration tests", status, detail, errors, time.monotonic() - t0)


CLI_STDERR_RE = re.compile(r"^\[\d+/[\d.]+:ERROR:electron\\shell\\common\\node_bindings\.cc:\d+\].*$")


def strip_cli_stderr_prefix(text: str) -> tuple[str, int]:
    lines = text.splitlines()
    i = 0
    stderr = 0
    while i < len(lines) and (not lines[i].strip() or CLI_STDERR_RE.match(lines[i])):
        if CLI_STDERR_RE.match(lines[i]):
            stderr += 1
        i += 1
    return "\n".join(lines[i:]), stderr


def check_json_format(args: argparse.Namespace) -> dict:
    t0 = time.monotonic()
    files = sorted(p for p in ROOT.rglob("*.json") if not SKIP_DIRS.intersection(p.relative_to(ROOT).parts))
    errors = []
    stderr_prefix = 0
    for p in files:
        text = p.read_text(encoding="utf-8")
        try:
            json.loads(text)
            continue
        except Exception as exc:
            cleaned, stderr = strip_cli_stderr_prefix(text)
            if stderr:
                try:
                    _, end = json.JSONDecoder().raw_decode(cleaned)
                    trailing = cleaned[end:].strip()
                    # Older CLI captures may append one plain-text error line after the JSON envelope.
                    if trailing and (trailing.count("\n") > 0 or trailing.lstrip().startswith(("{", "["))):
                        raise ValueError("unexpected trailing JSON/data after CLI envelope")
                    stderr_prefix += 1
                    continue
                except Exception as exc2:
                    errors.append(f"{p.relative_to(ROOT)}: after CLI stderr prefix: {exc2}")
                    continue
            errors.append(f"{p.relative_to(ROOT)}: {exc}")
    schema = json.loads((ROOT / "model-compatibility/schema/run-record.schema.json").read_text(encoding="utf-8"))
    required = schema["required"]
    for p in sorted((ROOT / "model-compatibility/runs").glob("Case*-host-*.json")):
        rec = json.loads(p.read_text(encoding="utf-8"))
        missing = [k for k in required if k not in rec]
        if missing:
            errors.append(f"{p.relative_to(ROOT)}: missing schema fields {missing}")
    status = "FAIL" if errors else "PASS"
    detail = f"{len(files)} JSON files, {len(required)}-field E2E schema; {stderr_prefix} historical CLI captures with leading electron stderr prefix (preserved verbatim)"
    return item("4. JSON format", status, detail, errors, time.monotonic() - t0)


def check_config(args: argparse.Namespace) -> dict:
    t0 = time.monotonic()
    data = load_classification()
    required = [
        ".gitattributes", ".gitignore", "SKILL.md", "README.md", "README_EN.md",
        "provenance.json", "tests/classification.json", ".github/workflows/contest-review.yml",
        "profiles/catalog.json", "profiles/rule_check_map.json", "profiles/contest-examples.json",
        "profiles/pulse-land-patterns.json", "profiles/electrical-parts.json",
    ]
    errors = [f"missing {p}" for p in required if not (ROOT / p).exists()]
    for p in sorted((ROOT / "model-compatibility/providers").glob("*.json")):
        try:
            json.loads(p.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"{p.relative_to(ROOT)}: {exc}")
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    if not skill.startswith("---\n") or "name: boardcraft-contest" not in skill or "description:" not in skill:
        errors.append("SKILL.md frontmatter missing name/description")
    totals = data["totals"]
    files = data["files"]
    if len(files) != totals["test_files"] or sum(f["cases"] for f in files) != totals["test_methods"]:
        errors.append("classification.json file/case totals mismatch")
    pub = sum(f["cases"] for f in files if f["public_checkout"] == "PASS")
    arc = sum(f["cases"] for f in files if f["public_checkout"] == "NOT_EXECUTED")
    if pub != totals["public_checkout_runnable_methods"] or arc != totals["archived_dependency_methods"]:
        errors.append("classification.json public/archived case totals mismatch")
    status = "FAIL" if errors else "PASS"
    return item("5. Config files", status, f"{len(required)} required configs, classification totals {pub}+{arc}={totals['test_methods']}", errors, time.monotonic() - t0)


def check_markdown_links(args: argparse.Namespace) -> dict:
    t0 = time.monotonic()
    total = 0
    errors = []
    for md in sorted(ROOT.rglob("*.md")):
        if SKIP_DIRS.intersection(md.relative_to(ROOT).parts):
            continue
        for m in LINK_RE.finditer(md.read_text(encoding="utf-8", errors="replace")):
            u = m.group(1).strip()
            if not u or u.startswith(("http://", "https://", "mailto:", "#")):
                if RAW_PREFIX in u:
                    total += 1
                    sub = u.split("/main/", 1)[1].split("#", 1)[0]
                    if not (ROOT / sub).exists():
                        errors.append(f"{md.relative_to(ROOT)}: RAW_404 {u}")
                continue
            total += 1
            p = urllib.parse.unquote(u.split("#", 1)[0].split("?", 1)[0])
            if not p:
                continue
            target = (md.parent / p).resolve()
            rel = str(md.relative_to(ROOT))
            if not target.is_relative_to(ROOT):
                errors.append(f"{rel}: OUTSIDE {u}")
            elif not target.exists():
                errors.append(f"{rel}: MISSING {u}")
    status = "FAIL" if errors else "PASS"
    return item("6. Markdown links", status, f"{total} links checked", errors, time.monotonic() - t0)


def check_file_paths(args: argparse.Namespace) -> dict:
    t0 = time.monotonic()
    errors = []
    checked = 0
    pkg = (ROOT / "tools/package_pulse.py").read_text(encoding="utf-8")
    tree = ast.parse(pkg)
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        literal = None
        if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            literal = node.value.value
        elif (isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Attribute)
              and node.value.func.attr == "split" and isinstance(node.value.func.value, ast.Constant)
              and isinstance(node.value.func.value.value, str)):
            literal = node.value.func.value.value
        if literal is None:
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in ("FILES", "TRANSFER_FILES"):
                for rel in literal.split():
                    checked += 1
                    if not (ROOT / rel).exists():
                        errors.append(f"package_pulse.{target.id}: MISSING {rel}")
    data = load_classification()
    for entry in data["files"]:
        checked += 1
        if not (ROOT / entry["path"]).exists():
            errors.append(f"classification: MISSING {entry['path']}")
    status = "FAIL" if errors else "PASS"
    return item("7. File paths", status, f"{checked} manifest/classification paths checked", errors, time.monotonic() - t0)


def check_skill_references(args: argparse.Namespace) -> dict:
    t0 = time.monotonic()
    errors = []
    checked = 0
    prov = json.loads((ROOT / "provenance.json").read_text(encoding="utf-8"))
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    fm_name = re.search(r"^name:\s*(\S+)", skill, re.M)
    if not fm_name or fm_name.group(1) != prov.get("name"):
        errors.append(f"SKILL.md name {fm_name.group(1) if fm_name else None} != provenance.name {prov.get('name')}")
    for rel in ("SKILL.md", "provenance.json"):
        checked += 1
        if not (ROOT / rel).exists():
            errors.append(f"root missing {rel}")
    docs = ["SKILL.md", "README.md", "README_EN.md", "tools/README.md", "model-compatibility/README.md"]
    for rel in docs:
        text = (ROOT / rel).read_text(encoding="utf-8")
        for line_no, line in enumerate(text.splitlines(), 1):
            # Archived-file disclosures and evidence-schema field examples are not live path references.
            if any(k in line for k in ("本地归档", "原始归档", "不随公开仓分发", "历史评审包", "案例目录下", "historical review archive")):
                continue
            if rel == "tools/README.md" and line.lstrip().startswith("|"):
                continue
            for m in PATH_RE.finditer(line):
                raw = m.group(1).rstrip(".,);:")
                if "<" in raw or ">" in raw or "*" in raw:
                    continue
                checked += 1
                if not (ROOT / urllib.parse.unquote(raw)).exists():
                    errors.append(f"{rel}:{line_no}: MISSING {raw}")
    status = "FAIL" if errors else "PASS"
    return item("8. Skill references", status, f"{checked} Skill/doc path references checked", errors, time.monotonic() - t0)


CHECKS = [
    check_python_syntax,
    check_unit_tests,
    check_integration_tests,
    check_json_format,
    check_config,
    check_markdown_links,
    check_file_paths,
    check_skill_references,
]


def main() -> int:
    ap = argparse.ArgumentParser(description="BoardCraft 8-item post-change self-check")
    ap.add_argument("--quick", action="store_true", help="static checks only; 2/3 marked NOT_EXECUTED")
    ap.add_argument("--full", action="store_true", help="run 298 tests + 14 main checks after restoring local archive")
    ap.add_argument("--json", dest="json_out", help="write structured JSON report")
    args = ap.parse_args()
    results = [fn(args) for fn in CHECKS]
    report = {
        "scope": "full" if args.full else ("quick" if args.quick else "public"),
        "root": str(ROOT),
        "checks": results,
        "passed": sum(r["status"] == "PASS" for r in results),
        "failed": sum(r["status"] == "FAIL" for r in results),
        "not_executed": sum(r["status"] == "NOT_EXECUTED" for r in results),
    }
    for r in results:
        print(f"[{r['status']:12s}] {r['name']}: {r['detail']} ({r['duration_s']}s)")
        for e in r["errors"][:10]:
            print(f"    - {e}")
        if len(r["errors"]) > 10:
            print(f"    ... {len(r['errors']) - 10} more")
    print(f"TOTAL: {report['passed']} PASS / {report['failed']} FAIL / {report['not_executed']} NOT_EXECUTED")
    if args.json_out:
        pathlib.Path(args.json_out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 2 if report["failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
