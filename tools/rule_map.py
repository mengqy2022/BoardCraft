"""F4: rule ID -> checker -> mechanical-decision mapping and dispatch.

The mapping file ``profiles/rule_check_map.json`` declares every rule ID in
``profiles/catalog.json``, every CERT-* rule in ``references/cert-exam-rules.md``
and the supplemental ``PCB-R07`` required by ``references/verification.md``.
For each rule it records whether the verdict is **mechanically decidable**,
which checker implements it and what the checker actually covers.

Design rules:

* Catalog / cert / supplemental source SHA-256 are bound into the map.  A stale
  map fails coverage verification instead of silently drifting.
* ``mechanical: true`` requires a real checker in ``CHECKERS`` and an explicit
  ``scope``; ``mechanical: false`` requires a non-empty ``handoff`` and no
  checker.  A missing input never becomes a pass: it is reported ``blocked``.
* This module does not import Shapely at load time; heavy checkers are imported
  lazily only when actually dispatched.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "profiles/catalog.json"
MAP = ROOT / "profiles/rule_check_map.json"
CERT = ROOT / "references/cert-exam-rules.md"
VERIFICATION = ROOT / "references/verification.md"

RANGE_RE = re.compile(r"^(.*?)(\d+)[–-](\d+)$")
SLASH_RE = re.compile(r"^(.*?)([A-Z]*)(\d+)$")
CERT_ROW_RE = re.compile(r"^\|\s*(CERT-(?:SCH|PCB|WORKFLOW)-\d+)\s*\|")


def require(cond, message):
    if not cond:
        raise RuntimeError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def expand_rule_spec(spec):
    """Expand one catalog rule expression into explicit rule IDs."""
    spec = str(spec).strip()
    m = RANGE_RE.match(spec)
    if m:
        prefix, a, b = m.group(1), int(m.group(2)), int(m.group(3))
        require(a <= b, f"invalid rule range: {spec}")
        width = len(m.group(2))
        return [f"{prefix}{i:0{width}d}" for i in range(a, b + 1)]
    if "/" in spec:
        head, *tail = spec.split("/")
        m = SLASH_RE.match(head)
        require(m, f"invalid rule group: {spec}")
        prefix, letters, num = m.group(1), m.group(2), m.group(3)
        return [prefix + letters + num] + [prefix + tok.strip() for tok in tail]
    return [spec]


def catalog_rule_ids(catalog=None):
    """Return {rule_id: [module, ...]} from the catalog."""
    data = json.loads(Path(catalog or CATALOG).read_text(encoding="utf-8")) if not isinstance(catalog, dict) else catalog
    result = {}
    for module, info in data["modules"].items():
        for spec in info["rules"]:
            for rid in expand_rule_spec(spec):
                result.setdefault(rid, [])
                if module not in result[rid]:
                    result[rid].append(module)
    return result


def cert_rule_ids(text=None):
    """Return CERT-* rule IDs declared in the first three sections of the rules doc."""
    lines = (text if text is not None else CERT.read_text(encoding="utf-8")).splitlines()
    return {CERT_ROW_RE.match(line).group(1)
            for line in lines[:47] if CERT_ROW_RE.match(line)}


def load_map(path=None):
    data = json.loads(Path(path or MAP).read_text(encoding="utf-8"))
    require(isinstance(data, dict) and isinstance(data.get("rules"), dict),
            "rule map: missing rules object")
    return data


def verify_map(map_data=None, *, catalog=None, cert_text=None,
               supplemental_text=None, map_path=None):
    """Check full coverage, source bindings and checker declarations."""
    data = map_data if map_data is not None else load_map(map_path)
    cat_path = CATALOG if catalog is None else (catalog if isinstance(catalog, Path) else CATALOG)
    cert_path = CERT if cert_text is None else (cert_text if isinstance(cert_text, Path) else CERT)
    sup_path = VERIFICATION if supplemental_text is None else (
        supplemental_text if isinstance(supplemental_text, Path) else VERIFICATION)
    cat = catalog_rule_ids(catalog if isinstance(catalog, dict) else cat_path)
    certs = cert_rule_ids(cert_text if isinstance(cert_text, str) else cert_path.read_text(encoding="utf-8"))
    supplemental = list(data.get("supplemental_rules") or [])
    sup_text = (supplemental_text if isinstance(supplemental_text, str)
                else sup_path.read_text(encoding="utf-8"))
    for rid in supplemental:
        require(rid in sup_text, f"supplemental rule not found in source: {rid}")
    require(data.get("source_catalog_sha256") == sha(cat_path),
            "Stale rule map: catalog.json changed")
    require(data.get("source_cert_sha256") == sha(cert_path),
            "Stale rule map: cert-exam-rules.md changed")
    expected = set(cat) | certs | set(supplemental)
    declared = set(data["rules"])
    require(expected <= declared, f"Rule map missing IDs: {sorted(expected - declared)}")
    require(declared <= expected, f"Rule map has unknown IDs: {sorted(declared - expected)}")
    mechanical = []
    for rid, entry in sorted(data["rules"].items()):
        require(isinstance(entry, dict), f"rule {rid}: not an object")
        if entry.get("mechanical") is True:
            checker = entry.get("checker")
            require(checker in CHECKERS, f"rule {rid}: unregistered checker {checker!r}")
            require(isinstance(entry.get("scope"), str) and entry["scope"].strip(),
                    f"rule {rid}: mechanical rule missing scope")
            require(entry.get("mode") in ("offline", "live", "evidence"),
                    f"rule {rid}: invalid mode {entry.get('mode')!r}")
            mechanical.append(rid)
        else:
            require(entry.get("mechanical") is False, f"rule {rid}: mechanical must be bool")
            require(entry.get("checker") is None, f"rule {rid}: non-mechanical rule has checker")
            require(isinstance(entry.get("handoff"), str) and entry["handoff"].strip(),
                    f"rule {rid}: non-mechanical rule missing handoff")
    require(data.get("mechanical_count") == len(mechanical)
            and data.get("total_rules") == len(declared),
            "Rule map counts are stale")
    return {"ok": True, "catalog": len(cat), "cert": len(certs),
            "supplemental": supplemental, "total": len(declared),
            "mechanical": mechanical}


# ---------------------------------------------------------------------------
# Checker registry: every entry is a real, existing checker function.
# ---------------------------------------------------------------------------

def _load(module_name):
    import importlib
    return importlib.import_module(module_name)


def _require_keys(case, checker, keys):
    require(isinstance(case, dict), f"{checker}: --case JSON object required")
    missing = [k for k in keys if k not in case]
    require(not missing, f"{checker}: missing input {missing}")
    return case


def _check_pcb_stage_evidence(case):
    from design_checks import pcb_stage_evidence
    c = _require_keys(case, "pcb_stage_evidence", ("rule_gate", "eda_drc", "power_pins"))
    rep = pcb_stage_evidence(c["rule_gate"], c["eda_drc"], c["power_pins"],
                             c.get("return_paths"), c.get("assembly"))
    return rep.ok, {"issues": [f"{i.gate}: {i.detail}" for i in rep.issues],
                    "checks": rep.checks}


def _check_layout_clearance(case):
    from design_checks import layout_clearance
    c = _require_keys(case, "layout_clearance", ("layout",))
    rep = layout_clearance(c["layout"],
                           body_half=c.get("body_half"),
                           channel=c.get("channel", 40.0),
                           margin=c.get("margin", 8.0),
                           board=tuple(c.get("board", (100.0, 2300.0, -1500.0, -100.0))),
                           board_margin=c.get("board_margin", 30.0))
    return rep.ok, rep.to_dict()


def _check_v09(case):
    from check_v09_review import validate
    c = _require_keys(case, "check_v09_review.validate", ("review", "stage"))
    errors = validate(c["review"], c["stage"])
    return not errors, {"errors": errors}


def _check_net_endpoint(case):
    from design_checks import net_endpoint_check
    c = _require_keys(case, "net_endpoint_check", ("endpoints",))
    rep = net_endpoint_check(c["endpoints"], c.get("segments"),
                             c.get("grid", 10), c.get("min_sep", 0.0))
    return rep.ok, {"checked": rep.checked,
                    "errors": [i.detail for i in rep.issues if i.severity == "error"],
                    "warnings": [i.detail for i in rep.issues if i.severity == "warn"]}


def _check_identity(case):
    from part_discover import verify_identity
    c = _require_keys(case, "part_discover.verify_identity", ("observed", "raw_hit"))
    rep = verify_identity(c["observed"], c["raw_hit"])
    return rep["match"], {"diff": rep["diff"], "supplierId": rep["hit"]["supplierId"],
                          "approval": rep["approval"]}


def _check_pin_map(case):
    from design_checks import footprint_pin_map
    c = _require_keys(case, "footprint_pin_map", ("symbol_pins", "footprint_pads"))
    rep = footprint_pin_map(c["symbol_pins"], c["footprint_pads"], c.get("netlist_pins"))
    return rep.ok, {"components": rep.components,
                    "issues": [f"{i.component}/{i.pin}: {i.detail}" for i in rep.issues]}


def _check_manifest(case):
    from design_checks import CaptureStep, build_manifest
    c = _require_keys(case, "design_checks.build_manifest",
                      ("steps", "project", "frames_dir", "gif_out"))
    steps = [s if isinstance(s, CaptureStep) else CaptureStep(**s) for s in c["steps"]]
    manifest = build_manifest(steps, c["project"], Path(c["frames_dir"]), c["gif_out"])
    hashes = [s.get("sha256") for s in manifest["steps"] if s.get("sha256")]
    unique = len(hashes) == len(set(hashes))
    return manifest["complete"] and unique, {
        "step_count": manifest["step_count"], "missing_frames": manifest["missing_frames"],
        "hashes_unique": unique}


def _check_live_drc(sess, case):
    require(sess is not None, "eda_driver.Session.drc: --project required for live rule")
    rep = sess.drc("schematic")
    return rep["total"] == 0, rep


def _check_live_netname(sess, case):
    require(sess is not None, "eda_driver.Session.netname: --project required for live rule")
    rep = sess.netname()
    return rep["pass"], rep


CHECKERS = {
    "design_checks.pcb_stage_evidence": _check_pcb_stage_evidence,
    "design_checks.layout_clearance": _check_layout_clearance,
    "check_v09_review.validate": _check_v09,
    "design_checks.net_endpoint_check": _check_net_endpoint,
    "part_discover.verify_identity": _check_identity,
    "design_checks.footprint_pin_map": _check_pin_map,
    "design_checks.build_manifest": _check_manifest,
    "eda_driver.Session.drc": _check_live_drc,
    "eda_driver.Session.netname": _check_live_netname,
}


def run_check(rule_id, entry, *, case=None, sess=None):
    """Dispatch one mapped rule without ever converting missing input into pass."""
    if entry.get("mechanical") is not True:
        return {"rule": rule_id, "checker": None, "mode": "manual",
                "status": "not_mechanical", "scope": entry.get("handoff", ""),
                "detail": {"handoff": entry.get("handoff", "")}}
    checker = entry["checker"]
    fn = CHECKERS[checker]
    try:
        ok, detail = (fn(sess, case) if checker.startswith("eda_driver.")
                      else fn(case))
    except RuntimeError as exc:
        return {"rule": rule_id, "checker": checker, "mode": entry["mode"],
                "status": "blocked", "scope": entry["scope"], "detail": {"error": str(exc)}}
    except Exception as exc:  # noqa: BLE001 - report checker failure verbatim
        return {"rule": rule_id, "checker": checker, "mode": entry["mode"],
                "status": "fail", "scope": entry["scope"],
                "detail": {"error": f"{type(exc).__name__}: {exc}"}}
    also = []
    for extra in entry.get("also", []):
        also.append(run_check(rule_id, {**entry, "checker": extra, "also": []},
                              case=case, sess=sess))
    status = "pass" if ok and all(r["status"] == "pass" for r in also) else "fail"
    return {"rule": rule_id, "checker": checker, "mode": entry["mode"],
            "status": status, "scope": entry["scope"], "detail": detail,
            "also": also}


def run(rule_ids=None, *, case=None, project=None, page=None, map_data=None, sess=None):
    """Run the mechanical rules in one pass and return a structured report."""
    data = map_data if map_data is not None else load_map()
    coverage = verify_map(data)
    rules = data["rules"]
    requested = list(rule_ids) if rule_ids else sorted(
        rid for rid, e in rules.items() if e.get("mechanical") is True)
    unknown = [rid for rid in requested if rid not in rules]
    require(not unknown, f"Unknown rule IDs: {unknown}")
    results = []
    ctx = None
    active = sess
    live_error = None
    if project is not None and active is None and any(
            rules[r]["mode"] == "live" for r in requested):
        from eda_driver import session
        ctx = session(project)
        active = ctx.__enter__()
        try:
            active.open_page("schematic", name=page)
        except Exception as exc:  # noqa: BLE001 - report canvas readiness verbatim
            live_error = f"open_page(schematic) failed: {exc}"
            active.close()
            active, ctx = None, None
    try:
        for rid in requested:
            if rules[rid]["mode"] == "live" and live_error:
                results.append({"rule": rid, "checker": rules[rid]["checker"],
                                "mode": "live", "status": "blocked",
                                "scope": rules[rid]["scope"],
                                "detail": {"error": live_error}})
            else:
                results.append(run_check(rid, rules[rid], case=case, sess=active))
    finally:
        if ctx is not None:
            ctx.__exit__(None, None, None)
    summary = {k: sum(r["status"] == k for r in results)
               for k in ("pass", "fail", "blocked", "not_mechanical")}
    return {"schema": 1, "kind": "boardcraft_check",
            "map_sha256": sha(MAP), "catalog_sha256": sha(CATALOG),
            "coverage": {k: v for k, v in coverage.items() if k != "mechanical"},
            "requested": requested, "results": results, "summary": summary,
            "production_release": False}


def add_arguments(ap):
    """Register the shared check CLI options (single source of truth)."""
    ap.add_argument("--list", action="store_true", help="列出 规则 ID → 检查器 的映射")
    ap.add_argument("--coverage", action="store_true", help="校验目录、证书规则与映射表的完整覆盖")
    ap.add_argument("--mechanical", action="store_true", help="--list 只显示可机械判定的规则")
    ap.add_argument("--module", default=None, help="--list 按模块名过滤")
    ap.add_argument("--case", type=Path, help="检查器输入的 JSON 文件")
    ap.add_argument("--project", type=Path, help="live 画布规则使用的 .eprj3 工程")
    ap.add_argument("--page", default=None, help="live 规则打开的原理图页名")
    ap.add_argument("--rules", default=None, help="逗号分隔的规则 ID（默认全部机械规则）")
    ap.add_argument("--out", type=Path, help="结构化检查报告的写入路径（新文件）")
    return ap


def main(argv=None):
    ap = add_arguments(argparse.ArgumentParser(
        description="BoardCraft 规则映射校验与机械规则检查",
        epilog="示例：python tools/rule_map.py --coverage\n"
               "      python tools/rule_map.py --list --mechanical",
        formatter_class=argparse.RawDescriptionHelpFormatter))
    args = ap.parse_args(argv)
    data = load_map()
    coverage = verify_map(data)
    if args.coverage:
        print(json.dumps(coverage, ensure_ascii=False, indent=2))
        return 0
    if args.list:
        rows = []
        for rid, entry in sorted(data["rules"].items()):
            if args.mechanical and not entry["mechanical"]:
                continue
            if args.module and args.module not in entry["module"]:
                continue
            rows.append({"rule": rid, "mechanical": entry["mechanical"],
                         "checker": entry["checker"], "mode": entry["mode"],
                         "scope": entry.get("scope") or entry.get("handoff")})
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0
    case = json.loads(args.case.read_text(encoding="utf-8")) if args.case else None
    rule_ids = [s.strip() for s in args.rules.split(",") if s.strip()] if args.rules else None
    report = run(rule_ids, case=case, project=args.project, page=args.page, map_data=data)
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8", newline="\n")
    print("规则检查：", json.dumps(report["summary"], ensure_ascii=False),
          f"| 覆盖 {coverage['total']} 条规则、{len(coverage['mechanical'])} 条机械 | HOLD")
    return 0 if report["summary"]["pass"] == len(report["requested"]) else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, KeyError, TypeError, OSError, RuntimeError) as exc:
        raise SystemExit("规则检查已阻断：" + str(exc))
