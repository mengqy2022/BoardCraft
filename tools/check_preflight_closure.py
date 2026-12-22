"""Gate the P1-1 preflight four-group closure contract.

Pure standard library so a second party can replay it without the geometry
toolchain. It checks envelope/binding freshness, that all four groups and their
criteria are present and internally consistent, and — the point of the gate —
that no criterion is *claimed* closed without evidence of the right kind. In
particular a measurement / physical-sample / supplier-confirmation / assembly-
document criterion cannot be closed by a design-side recompute or a datasheet
landing page; closing one requires a signed attestation. It also pins the
--require-ready exit-code contract to the actual closure state.

Does not run EDA, measure hardware, contact suppliers or release production.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

WORKSPACE = Path(__file__).resolve().parents[3]
BOARDCRAFT = Path(__file__).resolve().parents[1]
BASES = (WORKSPACE, BOARDCRAFT)

SCHEMA = "p1-1-preflight-four-groups-v1"
GROUPS = ("USB1", "LED1", "SW1_SW2", "C1_C3")
STATUSES = {"closed", "partial", "blocked"}
TYPES = {"design_recheck", "datasheet", "supplier_confirmation",
         "assembly_document", "physical_sample", "measurement"}
HIGH_TRUST = {"supplier_confirmation", "assembly_document",
              "physical_sample", "measurement"}
CRITERIA_FIELDS = ("id", "criterion", "evidence_type", "owner", "status",
                   "evidence", "acceptance_test", "remaining")
DISCLAIMERS = ("不等于", "不构成", "not ", "does not")
FORBIDDEN_CLAIMS = ("实测通过", "样件通过", "供应商已确认", "已放行", "可以投产",
                    "认证通过", "合规通过")


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def resolve_local(ref, errors, label):
    """Local evidence must resolve to exactly one existing file with matching SHA."""
    rel = ref.get("path")
    want = ref.get("sha256")
    if not rel or not want:
        errors.append(f"{label}: local evidence missing path/sha256")
        return None
    hits = []
    for base in BASES:
        p = base / rel
        if p.is_file() and digest(p) == want:
            hits.append(p)
    if not hits:
        errors.append(f"{label}: evidence {rel} missing or SHA mismatch (stale)")
        return None
    if len(hits) > 1:
        errors.append(f"{label}: evidence {rel} resolves ambiguously under both bases")
        return None
    return hits[0]


def attestations(evidence):
    return [e for e in evidence if isinstance(e, dict) and "attestation" in e]


def check(path, preflight_path=None):
    errors = []
    d = load(path)

    # --- envelope
    if d.get("schema") != SCHEMA:
        errors.append("schema mismatch")
    if not d.get("utc"):
        errors.append("utc missing")
    scope = str(d.get("scope_disclaimer", ""))
    if not any(x in scope for x in DISCLAIMERS):
        errors.append("scope disclaimer missing")
    blob = json.dumps(d, ensure_ascii=False)
    for claim in FORBIDDEN_CLAIMS:
        if claim in blob:
            errors.append(f"forbidden claim present: {claim}")

    # --- binding freshness
    b = d.get("binding", {})
    for key in ("preflight_json", "pcb", "offline_recheck", "external_sources"):
        if key not in b:
            errors.append(f"binding.{key} missing")
        else:
            resolve_local(b[key], errors, "binding." + key)
    pcb = resolve_local(b.get("pcb", {}), errors, "binding.pcb")
    if pcb and b.get("pcb_sha256") != digest(pcb):
        errors.append("binding.pcb_sha256 != measured PCB digest")
    if pcb and b.get("preflight_pcb_sha256") != digest(pcb):
        errors.append("preflight.json pcb_sha256 != measured PCB digest")
    if b.get("pcb_binding_agrees") is not True:
        errors.append("pcb_binding_agrees must be true")
    pf = None
    if preflight_path:
        pf = load(preflight_path)
    else:
        p = resolve_local(b.get("preflight_json", {}), errors, "binding.preflight_json")
        if p:
            pf = load(p)
    if pf is not None:
        if b.get("preflight_pcb_sha256") != pf.get("pcb_sha256"):
            errors.append("binding disagrees with preflight.json pcb_sha256")
        if b.get("preflight_production_release") != pf.get("production_release"):
            errors.append("binding disagrees with preflight.json production_release")
        if b.get("preflight_hardware_tested") != pf.get("hardware_tested"):
            errors.append("binding disagrees with preflight.json hardware_tested")

    # --- groups & criteria
    groups = d.get("groups", {})
    if set(groups) != set(GROUPS):
        errors.append(f"groups must be exactly {GROUPS}, got {sorted(groups)}")
    types = d.get("evidence_types", {})
    if set(types) != set(TYPES):
        errors.append("evidence_types must match the gate's type enumeration")
    if set(d.get("high_trust_types", [])) != HIGH_TRUST:
        errors.append("high_trust_types must match the gate's set")
    if d.get("attestation_required_for_high_trust_closed") is not True:
        errors.append("attestation_required_for_high_trust_closed must be true")

    seen = set()
    all_crit = []
    for gname in GROUPS:
        g = groups.get(gname, {})
        if not g.get("title") or not g.get("refs") or not g.get("source"):
            errors.append(f"{gname}: title/refs/source incomplete")
        for c in g.get("criteria", []):
            label = f"{gname}/{c.get('id', '?')}"
            for f in CRITERIA_FIELDS:
                if f not in c:
                    errors.append(f"{label}: missing field {f}")
            cid = c.get("id")
            if cid in seen:
                errors.append(f"duplicate criterion id {cid}")
            seen.add(cid)
            all_crit.append((label, c))
            st, et = c.get("status"), c.get("evidence_type")
            if st not in STATUSES:
                errors.append(f"{label}: bad status {st}")
            if et not in TYPES:
                errors.append(f"{label}: bad evidence_type {et}")
            ev = c.get("evidence", [])
            if not isinstance(ev, list):
                errors.append(f"{label}: evidence must be a list")
                ev = []
            if not c.get("criterion") or not c.get("acceptance_test") or not c.get("owner"):
                errors.append(f"{label}: criterion/acceptance_test/owner must be non-empty")

            # resolve every evidence entry, local or external
            for i, e in enumerate(ev):
                el = f"{label}.evidence[{i}]"
                if not isinstance(e, dict):
                    errors.append(f"{el}: not an object")
                    continue
                if "path" in e or "sha256" in e:
                    resolve_local(e, errors, el)
                elif "url" in e:
                    if not e.get("source") or not e.get("supports") or not e.get("cannot_prove"):
                        errors.append(f"{el}: external reference must state source/supports/cannot_prove")
                else:
                    errors.append(f"{el}: neither local path nor external url")
                if "attestation" in e:
                    a = e["attestation"]
                    if not (isinstance(a, dict) and a.get("signer")
                            and a.get("date") and a.get("original_sha256")):
                        errors.append(f"{el}: incomplete attestation")

            # --- anti-fabrication rules
            if st == "closed":
                if not ev:
                    errors.append(f"{label}: closed without any evidence")
                if et in HIGH_TRUST:
                    if not attestations(ev):
                        errors.append(f"{label}: high-trust {et} closed without a signed attestation")
                if et == "design_recheck":
                    if not any("path" in e or "sha256" in e for e in ev if isinstance(e, dict)):
                        errors.append(f"{label}: design_recheck closed without local design evidence")
                if c.get("remaining") not in (None, "", "无", "无（设计侧已闭环）。") and \
                        not str(c.get("remaining", "")).startswith("无"):
                    errors.append(f"{label}: closed but remaining is not empty")
            elif st == "partial":
                if not ev:
                    errors.append(f"{label}: partial without evidence")
                if not c.get("remaining"):
                    errors.append(f"{label}: partial without remaining")
            elif st == "blocked":
                if not c.get("remaining"):
                    errors.append(f"{label}: blocked without remaining")
                if attestations(ev):
                    errors.append(f"{label}: blocked but carries an attestation")

    counts = {s: sum(c.get("status") == s for _, c in all_crit) for s in STATUSES}
    if d.get("criteria_count") != len(all_crit):
        errors.append("criteria_count disagrees with actual criteria")
    if d.get("status_counts") != counts:
        errors.append("status_counts disagrees with actual statuses")

    # --- gate contract / exit-code consistency
    gc = d.get("gate_contract", {})
    all_closed = counts["blocked"] == 0 and counts["partial"] == 0
    expected = 0 if all_closed else 2
    if gc.get("expected_exit_now") != expected:
        errors.append(f"expected_exit_now must be {expected} for this closure state")
    if "pulse_preflight.py" not in str(gc.get("command", "")) or "--require-ready" not in str(gc.get("command", "")):
        errors.append("gate_contract.command must be the --require-ready command")
    if not gc.get("exit_0_requires") or len(gc.get("forbidden_shortcuts", [])) < 4:
        errors.append("gate_contract exit_0_requires / forbidden_shortcuts incomplete")

    # --- production state honesty
    if not all_closed:
        if b.get("preflight_production_release") is not False:
            errors.append("production_release must be false while criteria remain open")
        if b.get("preflight_hardware_tested") is not False:
            errors.append("hardware_tested must be false while criteria remain open")

    # --- external input coverage
    ext = d.get("external_inputs_required", [])
    covered = {cid for e in ext for cid in e.get("for", [])}
    need = {c.get("id") for _, c in all_crit if c.get("status") in ("partial", "blocked")}
    if not ext:
        errors.append("external_inputs_required empty")
    if need - covered:
        errors.append(f"external inputs do not cover: {sorted(need - covered)}")
    for e in ext:
        if not e.get("owner") or not e.get("item") or not e.get("for"):
            errors.append("external input entry incomplete")

    if not d.get("boundaries") or len(d["boundaries"]) < 3:
        errors.append("boundaries incomplete")

    return {"status": "PASS" if not errors else "FAIL", "errors": errors,
            "criteria": len(all_crit), "status_counts": counts,
            "expected_exit_now": expected, "attestations": sum(
                len(attestations(c.get("evidence", []))) for _, c in all_crit)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("closure", type=Path)
    ap.add_argument("--preflight", type=Path, help="Override preflight.json path")
    ap.add_argument("--json-out", type=Path)
    a = ap.parse_args()
    try:
        result = check(a.closure, a.preflight)
    except (ValueError, TypeError, KeyError, OSError, AttributeError) as e:
        print(f"Verification blocked: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    if a.json_out:
        a.json_out.parent.mkdir(parents=True, exist_ok=True)
        a.json_out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8")
    if result["errors"]:
        for e in result["errors"]:
            print("  FAIL:", e)
        print(f"preflight closure gate FAIL: {len(result['errors'])} error(s)")
        return 1
    print("preflight closure gate OK: 4 groups,", result["criteria"],
          "criteria,", result["status_counts"], "| no fabricated closure;",
          "--require-ready expected exit", result["expected_exit_now"])
    print("design-side recompute only: does not release production or replace supplier/sample/measurement evidence.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
