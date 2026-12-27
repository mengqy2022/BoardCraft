"""F3: library-backed candidate part-model discovery.

Turn unknown parts into **review drafts**, never into approved electrical
models.  A draft records only observed project attributes and real JLCEDA
library properties; electrical parameters (``kind``, pin roles, ``grounds``,
``bypass``, ``thermal``, datasheet evidence) stay empty for a human to fill in
before they may be merged into ``profiles/electrical-parts.json``.

Contract:

* ``approved`` is always ``pending`` and ``profile_written`` always ``False``.
* Identity is verified field by field against the project attributes.  A fuzzy
  hit or a library record with a different manufacturer / LCSC code / package /
  part number is reported as ``identity_mismatch``, never as a candidate.
* A missing library result is ``library_unresolved``; library errors are
  reported verbatim, not converted into a pass or silently skipped.
* Does not import Shapely or start/stop the EDA owner process.  The caller
  injects a session (F1) and a project snapshot (``electrical.snapshot``).
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

try:
    from . import eda_driver
except ImportError:  # running from tools/ directly
    import eda_driver

require = eda_driver.require

IDENTITY = ("Manufacturer Part", "Manufacturer", "Supplier Part", "Supplier Footprint")
LCSC_RE = re.compile(r"^C\d+$")

JS_GET_BY_LCSC = r"""
const args = __CLI__.args || {};
if (!/^C[0-9]+$/.test(args.code)) throw new Error('BAD_LCSC_ID');
const raw = await eda.lib_Device.getByLcscIds(args.code);
let hits = Array.isArray(raw) ? raw : (raw && typeof raw === 'object' ? [raw] : []);
if (!hits.length) throw new Error('LCSC_NOT_FOUND:' + args.code);
return {ok: true, method: 'getByLcscIds', query: args.code, hits: hits.slice(0, args.limit)};
"""

JS_SEARCH_PROPERTIES = r"""
const args = __CLI__.args || {};
const hits = await eda.lib_Device.searchByProperties(args.properties);
if (!Array.isArray(hits)) throw new Error('SEARCH_PROPERTIES_NOT_LIST');
return {ok: true, method: 'searchByProperties', query: args.properties,
        hits: hits.slice(0, args.limit)};
"""

JS_SEARCH = r"""
const args = __CLI__.args || {};
await eda.dmt_Project.waitForReady();
let hits = [];
let lastError = null;
for (let i = 0; i < 8; i++) {
  try {
    hits = await eda.lib_Device.search(args.key);
    if (Array.isArray(hits)) break;
  } catch (e) {
    lastError = String(e && e.message || e);
  }
  await new Promise(r => setTimeout(r, 300));
}
if (!Array.isArray(hits)) throw new Error('SEARCH_UNAVAILABLE:' + (lastError || 'NOT_LIST'));
return {ok: true, method: 'search', query: args.key, hits: hits.slice(0, args.limit)};
"""


class LibraryClient:
    """Strict JLCEDA library queries inside an existing F1 session."""

    def __init__(self, sess, limit=8):
        self.sess = sess
        self.limit = int(limit)
        require(self.limit > 0, "limit must be positive")

    def _call(self, code, args):
        value = self.sess.invoke(code=code, args={**args, "limit": self.limit})
        require(value.get("ok") is True and isinstance(value.get("hits"), list)
                and value.get("method") and "query" in value,
                f"library query: invalid reply {str(value)[:200]}")
        return {"method": value["method"], "query": value["query"],
                "hits": [normalize_hit(h) for h in value["hits"]]}

    def by_lcsc(self, code):
        """Exact LCSC lookup; cold-start safe and independent of library list."""
        require(isinstance(code, str) and LCSC_RE.fullmatch(code.strip()),
                f"invalid LCSC code: {code!r}")
        return self._call(JS_GET_BY_LCSC, {"code": code.strip()})

    def by_properties(self, properties):
        require(isinstance(properties, dict) and properties, "empty search properties")
        return self._call(JS_SEARCH_PROPERTIES, {"properties": properties})

    def by_text(self, key):
        require(isinstance(key, str) and bool(key.strip()), "empty search key")
        return self._call(JS_SEARCH, {"key": key.strip()})


def normalize_hit(hit):
    """Reduce a raw library item to verified identity fields plus its attributes."""
    require(isinstance(hit, dict), "library hit is not an object")
    props = hit.get("otherProperty")
    props = props if isinstance(props, dict) else {}
    def field(key):
        value = props.get(key)
        return value.strip() if isinstance(value, str) else ""
    return {
        "uuid": hit.get("uuid") or "",
        "libraryUuid": hit.get("libraryUuid") or "",
        "name": hit.get("name") or "",
        "mpn": field("Manufacturer Part"),
        "manufacturer": field("Manufacturer"),
        "supplierId": field("Supplier Part"),
        "package": field("Supplier Footprint"),
        "value": field("Value"),
        "datasheet": field("Datasheet"),
        "description": hit.get("description") or field("LCSC Part Name"),
        "otherProperty": dict(props),
    }


def _identity_diff(observed, hit, strict_value=True):
    """Return field-level mismatches between the project part and a library hit.

    Identity fields must be present and equal on both sides.  ``Value`` is only
    compared when both sides carry one, since libraries frequently omit it.
    """
    pairs = (
        ("Manufacturer Part", observed.get("Manufacturer Part", ""), hit["mpn"]),
        ("Manufacturer", observed.get("Manufacturer", ""), hit["manufacturer"]),
        ("Supplier Part", observed.get("Supplier Part", ""), hit["supplierId"]),
        ("Supplier Footprint", observed.get("Supplier Footprint", ""), hit["package"]),
    )
    diff = []
    for name, left, right in pairs:
        left, right = (left or "").strip(), (right or "").strip()
        if not left or not right:
            diff.append({"field": name, "reason": "missing", "project": left,
                         "library": right})
        elif left != right:
            diff.append({"field": name, "reason": "different", "project": left,
                         "library": right})
    if strict_value:
        left, right = (observed.get("Value", "") or "").strip(), (hit["value"] or "").strip()
        if left and right and left != right:
            diff.append({"field": "Value", "reason": "different", "project": left,
                         "library": right})
    return diff


def verify_identity(observed, raw_hit):
    """Verify one raw library hit against observed project attributes (SCH-28).

    Returns ``match`` only when identity fields agree and no ambiguity is
    present.  It never approves an electrical model.
    """
    require(isinstance(observed, dict), "verify_identity: observed must be an object")
    hit = normalize_hit(raw_hit)
    diff = _identity_diff(observed, hit, strict_value=True)
    return {"match": not diff, "hit": hit, "diff": diff,
            "approval": "pending", "production_release": False}


def _known_model(mpn, part, db):
    model = (db.get("devices") or {}).get(mpn)
    if not model:
        return None, []
    diffs = [{"field": name, "reason": "different",
              "project": part.get(name, ""), "profile": model.get(key, "")}
             for name, key in (("Manufacturer", "manufacturer"),
                               ("Supplier Part", "code"),
                               ("Supplier Footprint", "package"))
             if (part.get(name, "") or "").strip() != (model.get(key, "") or "").strip()]
    return model, diffs


def _query_candidates(part, client):
    """Try exact LCSC -> exact property -> fuzzy text, each with explicit method."""
    attempts = []
    code = (part.get("Supplier Part") or "").strip()
    mpn = (part.get("Manufacturer Part") or "").strip()
    value = (part.get("Value") or "").strip()
    plan = []
    if LCSC_RE.fullmatch(code):
        plan.append(("by_lcsc", code))
    if mpn:
        plan.append(("by_properties", {"partNumber": mpn}))
    if code:
        plan.append(("by_properties", {"supplierId": code}))
    if mpn or value:
        plan.append(("by_text", mpn or value))
    for method, arg in plan:
        try:
            result = getattr(client, method)(arg)
        except Exception as exc:  # noqa: BLE001 - report library failures verbatim
            attempts.append({"method": method, "query": arg, "error": str(exc)[:400]})
            continue
        attempts.append({"method": result["method"], "query": result["query"],
                         "hits": len(result["hits"])})
        if result["hits"]:
            return result, attempts
    return None, attempts


def _draft(observed, hit, method, query, refs, pin_nets):
    """Build an unapproved profile skeleton; no electrical parameters are inferred."""
    return {
        "status": "candidate",
        "approval": "pending",
        "profile_written": False,
        "production_release": False,
        "refs": sorted(refs),
        "observed": {key: observed.get(key, "") for key in IDENTITY + ("Value",)},
        "pin_nets_observation": pin_nets,
        "pin_nets_notice": "Schematic net names are observations only, not pin roles.",
        "library": {"method": method, "query": query, "uuid": hit["uuid"],
                    "name": hit["name"], "supplierId": hit["supplierId"],
                    "datasheet": hit["datasheet"], "description": hit["description"],
                    "otherProperty": hit["otherProperty"]},
        "profile_draft": {
            "manufacturer": observed.get("Manufacturer", ""),
            "code": observed.get("Supplier Part", ""),
            "package": observed.get("Supplier Footprint", ""),
            "kind": None,
            "sources": [],
            "pins": {},
            "grounds": [],
            "bypass": [],
            "thermal": None,
        },
        "manual_review": ["kind", "sources", "datasheet", "pins", "grounds",
                          "bypass", "thermal (if ldo)", "osc/clock (if crystal)"],
    }


def discover(s, db, client, selectors=None):
    """Discover candidate model drafts for the unknown parts of a project snapshot.

    ``selectors`` is a list of ``{"kind": "lcsc|device|value", "value": str}``.
    When empty, every profile-unknown part in the project is examined.
    """
    require(isinstance(s, dict) and isinstance(s.get("parts"), dict),
            "discover: missing project parts")
    require(isinstance(db, dict) and isinstance(db.get("devices"), dict),
            "discover: missing profile devices")
    selectors = list(selectors or [])
    for sel in selectors:
        require(sel.get("kind") in ("lcsc", "device", "value")
                and isinstance(sel.get("value"), str) and sel["value"].strip(),
                f"invalid selector: {sel!r}")

    groups = {}
    pin_nets = {}
    for ref, part in sorted(s["parts"].items()):
        key = tuple((part.get(k) or "").strip() for k in IDENTITY + ("Value",))
        groups.setdefault(key, {"observed": part, "refs": []})["refs"].append(ref)
    for pin, net in (s.get("names") or {}).items():
        if "." in pin:
            ref, num = pin.rsplit(".", 1)
            pin_nets.setdefault(ref, {})[num] = net

    def selected(part):
        if not selectors:
            return True
        for sel in selectors:
            field = {"lcsc": "Supplier Part", "device": "Manufacturer Part",
                     "value": "Value"}[sel["kind"]]
            if (part.get(field) or "").strip() == sel["value"].strip():
                return True
        return False

    items = []
    probed = set()
    for key, group in sorted(groups.items()):
        observed = group["observed"]
        refs = group["refs"]
        if not selected(observed):
            continue
        for sel in selectors:
            field = {"lcsc": "Supplier Part", "device": "Manufacturer Part",
                     "value": "Value"}[sel["kind"]]
            if (observed.get(field) or "").strip() == sel["value"].strip():
                probed.add((sel["kind"], sel["value"].strip()))
        mpn = observed.get("Manufacturer Part", "")
        model, profile_diff = _known_model(mpn, observed, db)
        base = {"refs": refs, "observed": {k: observed.get(k, "") for k in IDENTITY + ("Value",)},
                "pin_nets_observation": {num: pin_nets[ref][num]
                                         for ref in refs for num in sorted(pin_nets.get(ref, {}))}}
        if model and not profile_diff:
            items.append({**base, "status": "known", "approval": "not_required",
                          "profile_written": False, "production_release": False,
                          "profile_kind": model.get("kind")})
            continue
        found, attempts = _query_candidates(observed, client)
        if found is None:
            items.append({**base, "status": "identity_mismatch" if model else "library_unresolved",
                          "approval": "blocked", "profile_written": False,
                          "production_release": False, "profile_diff": profile_diff,
                          "attempts": attempts,
                          "reason": "profile identity mismatch; library lookup failed"
                                    if model else "no library record matched"})
            continue
        hit, method, query = None, found["method"], found["query"]
        clean = []
        for candidate in found["hits"]:
            diff = _identity_diff(observed, candidate, strict_value=True)
            if not diff:
                clean.append(candidate)
        if len(clean) == 1:
            items.append({**_draft(observed, clean[0], method, query, refs,
                                   base["pin_nets_observation"]),
                          "profile_diff": profile_diff})
        elif not clean:
            best = found["hits"][0]
            items.append({**base, "status": "identity_mismatch", "approval": "blocked",
                          "profile_written": False, "production_release": False,
                          "profile_diff": profile_diff, "attempts": attempts,
                          "library_candidate": best,
                          "identity_diff": _identity_diff(observed, best, strict_value=True),
                          "reason": "library identity differs from project attributes"})
        else:
            items.append({**base, "status": "identity_mismatch", "approval": "blocked",
                          "profile_written": False, "production_release": False,
                          "profile_diff": profile_diff, "attempts": attempts,
                          "library_candidates": clean,
                          "reason": "ambiguous library identity match"})

    # Standalone selector probes (parts not present in the project): library facts only.
    for sel in selectors:
        if (sel["kind"], sel["value"].strip()) in probed:
            continue
        key = {"lcsc": "by_lcsc", "device": "by_properties", "value": "by_text"}[sel["kind"]]
        if key == "by_lcsc":
            arg = sel["value"].strip()
        elif key == "by_properties":
            arg = {"partNumber": sel["value"].strip()}
        else:
            arg = sel["value"].strip()
        try:
            found = getattr(client, key)(arg)
        except Exception as exc:  # noqa: BLE001
            items.append({"status": "library_unresolved", "approval": "blocked",
                          "profile_written": False, "production_release": False,
                          "selector": sel, "error": str(exc)[:400]})
            continue
        if not found["hits"]:
            items.append({"status": "library_unresolved", "approval": "blocked",
                          "profile_written": False, "production_release": False,
                          "selector": sel, "reason": "no library record matched"})
            continue
        for hit in found["hits"]:
            observed = {"Manufacturer Part": hit["mpn"], "Manufacturer": hit["manufacturer"],
                        "Supplier Part": hit["supplierId"],
                        "Supplier Footprint": hit["package"], "Value": hit["value"]}
            draft = _draft(observed, hit, found["method"], found["query"], [],
                           {"project_observation": "missing; not in project"})
            draft["status"] = "candidate_probe"
            draft["requires_project_observation"] = True
            draft["selector"] = sel
            items.append(draft)

    counts = {}
    for item in items:
        counts[item["status"]] = counts.get(item["status"], 0) + 1
    return {
        "schema": 1,
        "kind": "part_discovery_draft",
        "project": s.get("project", ""),
        "files": s.get("files", {}),
        "profile_sha256": _digest(db),
        "selectors": selectors,
        "counts": counts,
        "items": items,
        "approval_required": True,
        "profile_written": False,
        "production_release": False,
    }


def _digest(db):
    return hashlib.sha256(json.dumps(db, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def write_report(report, out_dir):
    """Write the discovery draft to a new directory; never touch the profile."""
    out = Path(out_dir).resolve()
    require(not out.exists(), "Use a new output directory for --discover")
    out.mkdir(parents=True)
    target = out / "discover.json"
    with target.open("x", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    return target
