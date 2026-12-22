"""Rebuild applicable TEARDROP records in an independent native PCB copy.

The algorithm is the same as repro_codex/finish.py (line-end tears to same-net
vias and eligible pads).  It never edits the source file.

P0.3-01/02 hardening: teardrops are only added when the supplied first-pass
record is bound to *this exact PCB revision* and shows a genuinely clean
check.  A first pass from a different revision (A reused for B), a failed
envelope, a missing drc field, an unfinished ratline calculation or real DRC
errors must all be refused without producing any output file.

A bound record is the CLI envelope wrapped with an identity block::

    {"schema": "p03-first-pass-v1",
     "utc": "...", "stage": "first_pass_before_teardrop",
     "project": "BoardCraft_F_Pulse_R2", "project_uuid": "<eprj3 owner_uuid>",
     "pcb_uuid": "<native PCB doc uuid>",
     "pcb_sha256": "<sha256 of the PCB bytes that were checked>",
     "cli_version": "4.1.128.eafc08c8",
     "envelope": {"ok": true, "value": {"ok": true, "drc": [],
                                         "rat": {"total": 0, "listed": 0},
                                         "pcb_sha256": "<same digest>", ...}}}

The outer SHA-256 is what distinguishes two revisions that share a PCB UUID.
Since P0.3-04 the *inner* ``value.pcb_sha256`` is mandatory as well: it is
produced by ``first_pass_probe.seal`` from the exact bytes the CLI checked.
Aggregate ``counts`` cannot express "same counts, different content", so
bind/validate cross-check the inner digest in both directions to close the
``counts_collision_mutated_pcb`` hole (an old envelope re-bound to a mutated
PCB).  The outer digest alone is insufficient because ``bind`` computes it
from whatever PCB it is handed.
"""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path
from datetime import datetime, timedelta, timezone

from contest_pins import attrs, native, records, require, sha

SCHEMA = "p03-first-pass-v1"
STAGE = "first_pass_before_teardrop"
CLI_VERSION = "4.1.128.eafc08c8"
SHA_RE = re.compile(r"[0-9a-f]{64}")


class GateBlocked(Exception):
    """Evidence missing / identity mismatch / environment unavailable."""

    def __init__(self, reason, code):
        super().__init__(reason)
        self.code = code


class GateFailed(Exception):
    """A real violation was observed in a complete, well-formed check."""

    def __init__(self, reason, code):
        super().__init__(reason)
        self.code = code


def key(s):
    return hashlib.sha256(("BCContest-Repro-" + s).encode()).hexdigest()[:16]


def rot(x, y, a):
    a = math.radians(a)
    return round(x * math.cos(a) - y * math.sin(a), 4), round(
        x * math.sin(a) + y * math.cos(a), 4)


def pos(c, x, y):
    dx, dy = rot(-x if c.get("isMirror") else x, y, c.get("angle", c.get("rotation", 0)))
    return round(c["x"] + dx, 4), round(c["y"] + dy, 4)


def _identity(pcb, project=None):
    """Read the immutable identity of a PCB revision from its native bytes."""
    pcb = Path(pcb)
    require(pcb.is_file(), "PCB not found")
    uid, board, _ = native(pcb, "PCB", "FOOTPRINT")
    project_uuid = None
    project_name = None
    if project is not None:
        project = Path(project)
        require(project.is_file(), "Project not found")
        meta = json.loads(project.read_text(encoding="utf-8-sig"))
        project_uuid = meta.get("owner_uuid")
        project_name = meta.get("name")
    return dict(pcb_uuid=uid, pcb_sha256=sha(pcb),
                project_uuid=project_uuid, project=project_name)


def _load_json_record(raw):
    """Parse a whole JSON object, or the last JSON line after a log prefix."""
    try:
        doc = json.loads(raw)
        if isinstance(doc, dict):
            return doc
    except json.JSONDecodeError:
        pass
    candidates = [ln for ln in raw.splitlines() if ln.strip().startswith("{")]
    require(candidates, "First-pass record has no JSON envelope")
    return json.loads(candidates[-1])


def _counts(pcb):
    """Feature counts that the CLI first-pass script must have reported."""
    _, board, _ = native(Path(pcb), "PCB", "FOOTPRINT")
    return dict(lines=len(records(board, "LINE")),
                vias=len(records(board, "VIA")),
                pours=len(records(board, "POUR")),
                pads=len(records(board, "PAD_NET")) + len(records(board, "PAD")))


def _verify_utc(utc):
    """A binding timestamp must be a real, timezone-aware ISO-8601 instant."""
    if not isinstance(utc, str) or not utc.strip():
        raise GateBlocked("missing or non-string utc", "utc_missing")
    try:
        when = datetime.fromisoformat(utc.strip().replace("Z", "+00:00"))
    except ValueError:
        raise GateBlocked("invalid utc format: " + str(utc)[:60], "utc_invalid")
    if when.tzinfo is None:
        raise GateBlocked("utc has no timezone", "utc_no_tz")
    now = datetime.now(timezone.utc)
    if when > now + timedelta(minutes=5):
        raise GateBlocked("utc is in the future", "utc_future")
    if when < datetime(2020, 1, 1, tzinfo=timezone.utc):
        raise GateBlocked("utc implausibly old", "utc_old")
    return when


def _verify_envelope(pcb, env, project=None):
    """Make sure the CLI result itself describes the PCB we are about to edit.

    The outer binding block is only a label; the inner uuid, content digest
    and feature counts are the evidence produced by the CLI.  Cross-checking
    both directions is what stops a raw first pass from A being relabelled as
    B, or an old first pass being re-bound to a PCB whose content changed
    without changing any count (counts_collision_mutated_pcb).
    """
    if not isinstance(env, dict) or env.get("ok") is not True:
        raise GateBlocked("CLI envelope top-level not ok", "envelope_not_ok")
    value = env.get("value")
    if not isinstance(value, dict) or value.get("ok") is not True:
        raise GateBlocked("CLI value.ok not true", "value_not_ok")

    ident = _identity(pcb, project)
    inner = value.get("pcb_uuid")
    if not isinstance(inner, str) or not inner:
        raise GateBlocked("missing inner pcb_uuid in CLI result", "inner_uuid_missing")
    if inner != ident["pcb_uuid"]:
        raise GateBlocked("inner pcb_uuid does not match input PCB", "inner_uuid_mismatch")

    digest = value.get("pcb_sha256")
    if not isinstance(digest, str) or not SHA_RE.fullmatch(digest):
        raise GateBlocked(
            "missing/malformed CLI pcb_sha256: first pass must be sealed by "
            "first_pass_probe", "inner_sha_missing")
    if digest != ident["pcb_sha256"]:
        raise GateBlocked(
            "CLI pcb_sha256 does not match input PCB bytes (wrong revision)",
            "inner_sha_mismatch")

    declared = value.get("counts")
    if not isinstance(declared, dict):
        raise GateBlocked("missing counts in CLI result", "counts_missing")
    for key, expected in _counts(pcb).items():
        got = declared.get(key)
        if type(got) is not int or got != expected:
            raise GateBlocked(
                f"CLI counts.{key}={got!r} != native {expected} (wrong revision)",
                "counts_mismatch:" + key)

    if "drc" not in value or not isinstance(value["drc"], list):
        raise GateBlocked("missing or non-array drc field", "drc_missing")
    if len(value["drc"]) > 0:
        raise GateFailed(f"real DRC errors: {len(value['drc'])}", "drc_errors")

    rat = value.get("rat")
    if not isinstance(rat, dict) or "total" not in rat or "listed" not in rat:
        raise GateBlocked("missing/incomplete ratline result", "rat_incomplete")
    if type(rat["total"]) is not int or type(rat["listed"]) is not int:
        raise GateBlocked("ratline counters not integers", "rat_type")
    if rat["total"] < 0 or rat["listed"] < 0:
        raise GateBlocked("negative ratline counters", "rat_negative")
    if rat["total"] != rat["listed"]:
        raise GateBlocked("ratlines not fully calculated", "rat_unfinished")
    if rat["total"] > 0:
        raise GateFailed(f"real ratlines: {rat['total']}", "ratlines")
    return value


def bind_first_pass(pcb, envelope_path, project, out, cli_version=CLI_VERSION, utc=None):
    """Wrap a CLI first-pass envelope with the identity of the checked PCB.

    The caller must pass the *same* PCB bytes that the CLI opened.  This is the
    step that makes a later A-for-B substitution detectable.
    """
    raw = Path(envelope_path).read_text(encoding="utf-8")
    env = _load_json_record(raw)
    # A wrapper that blindly staples the target SHA on any envelope would let
    # A's clean first pass be laundered into B.  Verify the inner evidence too.
    _verify_envelope(pcb, env, project)
    when = utc or datetime.now(timezone.utc).isoformat()
    _verify_utc(when)
    ident = _identity(pcb, project)
    record = dict(schema=SCHEMA, utc=when, stage=STAGE,
                  cli_version=cli_version, envelope=env, **ident)
    Path(out).write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return record


def validate_first_pass(pcb, first_pass, cli_version=CLI_VERSION, project=None):
    """Return the verified envelope or raise GateBlocked / GateFailed."""
    raw = Path(first_pass).read_text(encoding="utf-8")
    doc = _load_json_record(raw)

    # Accept only the bound format; an unbound CLI envelope is insufficient
    # evidence because it cannot be tied to a specific PCB revision.
    if doc.get("schema") != SCHEMA:
        raise GateBlocked("unbound first-pass record: no schema " + SCHEMA, "unbound_record")

    for field in ("utc", "stage", "project_uuid", "pcb_uuid", "pcb_sha256", "cli_version", "envelope"):
        if doc.get(field) in (None, ""):
            raise GateBlocked("missing binding field: " + field, "missing_binding:" + field)
    if doc.get("stage") != STAGE:
        raise GateBlocked("wrong stage: " + str(doc.get("stage")), "wrong_stage")
    if doc.get("cli_version") != cli_version:
        raise GateBlocked("CLI version mismatch: " + str(doc.get("cli_version")), "cli_version_mismatch")

    ident = _identity(pcb, project)
    if doc.get("pcb_uuid") != ident["pcb_uuid"]:
        raise GateBlocked("PCB UUID mismatch", "pcb_uuid_mismatch")
    if doc.get("pcb_sha256") != ident["pcb_sha256"]:
        raise GateBlocked("input PCB SHA-256 mismatch (wrong revision)", "pcb_sha_mismatch")
    if ident["project_uuid"] and doc.get("project_uuid") != ident["project_uuid"]:
        raise GateBlocked("project UUID mismatch", "project_uuid_mismatch")

    _verify_utc(doc["utc"])
    value = _verify_envelope(pcb, doc["envelope"], project)
    return value


def rebuild(pcb, first_pass, out, cli_version=CLI_VERSION, project=None):
    pcb = Path(pcb)
    require(pcb.is_file(), "PCB not found")
    require(not Path(out).exists(), "Use a new output file")
    validate_first_pass(pcb, first_pass, cli_version=cli_version, project=project)

    uid, board, libs = native(pcb, "PCB", "FOOTPRINT")
    existing = records(board, "TEARDROP")
    comps = records(board, "COMPONENT")
    fps = attrs(board, "Footprint")

    holes = [(i, v["netName"], v["centerX"], v["centerY"], v["viaDiameter"] / 2.0, 0)
             for i, v in records(board, "VIA").items()]
    for i, v in records(board, "PAD_NET").items():
        _, cid, _, pid = json.loads(i)
        c = comps.get(cid)
        fid = fps.get(cid)
        p = libs.get(fid, {}).get(("PAD", pid)) if fid else None
        if not p or not c or c["layerId"] != 1:
            continue
        w = p["defaultPad"]
        r = min(w["width"], w["height"]) / 2.0
        if r < 12 or r > 42:
            continue
        px, py = pos(c, p["centerX"], p["centerY"])
        holes.append((cid + str(pid), v["padNet"] or "", px, py, r,
                      1 if p["layerId"] == 1 else 0))

    added = []
    for i, v in records(board, "LINE").items():
        if v["layerId"] not in (1, 2):
            continue
        ax, ay = v["startX"], v["startY"]
        bx, by = v["endX"], v["endY"]
        length = math.hypot(bx - ax, by - ay)
        if length == 0:
            continue
        w = v["width"] / 2.0
        for end in ("start", "end"):
            x, y = (ax, ay) if end == "start" else (bx, by)
            dx, dy = (bx - x, by - y) if end == "start" else (ax - x, ay - y)
            a, b0 = dx / length, dy / length
            for ref, net, px, py, r, layer in holes:
                if net != v["netName"] or not net:
                    continue
                if layer and layer != v["layerId"]:
                    continue
                if math.hypot(x - px, y - py) > 1.35 or length < r + 10 or w > r * 0.6:
                    continue
                def proj(u, z):
                    return [round(x + u * a - z * b0, 4), round(y + u * b0 + z * a, 4)]
                w1 = min(w + 2.6, r * 0.67)
                wide = 0.63 * r
                tip = r + 7
                ident = key(i + ref)
                if ident in existing:
                    continue
                path = [*proj(tip, w), "L", *proj(wide, w1), *proj(wide, -w1),
                        *proj(tip, -w), *proj(tip, w)]
                added.append(("TEARDROP", ident, dict(
                    partitionId="", netName=net, layerId=v["layerId"], path=path,
                    groupId=0, refs=[i, ref], locked=False)))
                break

    # Preserve the complete record stream, including library documents.
    src = pcb.read_text(encoding="utf-8-sig")
    tail = src.splitlines()
    if tail and not tail[-1].endswith("|"):
        tail[-1] += "|"
    for typ, ident, body in added:
        head = json.dumps({"type": typ, "ticket": len(tail) + 1, "id": ident},
                          separators=(",", ":"))
        tail.append(head + "||" + json.dumps(body, separators=(",", ":")) + "|")
    Path(out).write_text("\n".join(tail) + "\n", encoding="utf-8", newline="\n")
    return dict(source_sha256=sha(pcb), output_sha256=sha(Path(out)),
                added=len(added),
                by_net={n: sum(1 for _, _, b in added if b["netName"] == n)
                        for n in sorted({b["netName"] for _, _, b in added})})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rebuild", help="rebuild teardrops from a bound first pass")
    r.add_argument("pcb", type=Path)
    r.add_argument("--first-pass", type=Path, required=True)
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--project", type=Path, default=None)
    r.add_argument("--cli-version", default=CLI_VERSION)
    b = sub.add_parser("bind", help="create a bound first-pass record")
    b.add_argument("pcb", type=Path)
    b.add_argument("envelope", type=Path)
    b.add_argument("project", type=Path)
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--cli-version", default=CLI_VERSION)
    b.add_argument("--utc", default=None)
    args = ap.parse_args()
    if args.cmd == "rebuild":
        print(json.dumps(rebuild(args.pcb, args.first_pass, args.out,
                                 cli_version=args.cli_version, project=args.project),
                         ensure_ascii=False))
    elif args.cmd == "bind":
        rec = bind_first_pass(args.pcb, args.envelope, args.project, args.out,
                              cli_version=args.cli_version, utc=args.utc)
        print(json.dumps({k: rec[k] for k in ("schema", "stage", "pcb_uuid",
                                              "pcb_sha256", "cli_version", "utc")},
                         ensure_ascii=False))


if __name__ == "__main__":
    main()
