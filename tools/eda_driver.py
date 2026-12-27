"""Generic JLCEDA Pro CLI session driver.

F1 of the BoardCraft capability roadmap.  This module owns **only** session
lifecycle and reusable canvas primitives; it contains no Pulse-specific paths,
designators, nets, board dimensions, layer stacks or CAM steps (those belong to
project gates and case scripts).

Contract:

* ``with session(project) as s:`` opens a dedicated ``origin:cli`` session,
  verifies its identity and always closes it with ``--destroy``.  It never
  closes or aborts an ``origin:user`` window.
* Every CLI reply goes through ``eda_cli`` strict envelope checks; an ``ok:true``
  envelope alone never counts as business success.  Every JS primitive verifies
  its own result and returns an explicit object, which Python validates again.
* Read-only checks (``drc``, ``netname``, ``netlist``) report what the canvas
  actually contains.  They never turn a non-empty violation list into a pass.
* All API names and signatures follow the locally installed ``lceda-pro doc api``
  output.  Re-query the CLI after an EDA upgrade instead of assuming them.

Example::

    from eda_driver import session

    with session("examples/F_Pulse_R2/BoardCraft_F_Pulse_R2.eprj3") as s:
        page = s.open_page("schematic", name="P1")
        s.place(device, 200, 300, rotation=0, mirror=False, grid=5)
        s.wire([200, 300, 240, 300], net="+3V3", grid=5)
        names = s.netname(expected_nets=["+3V3"])
        drc = s.drc("schematic")
        netlist = s.netlist("schematic")
        s.snapshot(page["tabId"], path="out/p1.png", zoom_all=True)
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
from pathlib import Path

try:
    from . import eda_cli
except ImportError:  # running from tools/ directly
    import eda_cli

require = eda_cli.require

CHECK_NETNAME_JS = Path(__file__).resolve().with_name("check_sch_netname_uniqueness.js")
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

# ---------------------------------------------------------------------------
# Canvas JS templates.  All arguments arrive through __CLI__.args (JSON), never
# by string interpolation, so names and net strings cannot break the script.
# ---------------------------------------------------------------------------

JS_OPEN_PAGE = r"""
const args = __CLI__.args || {};
const kind = args.kind;
const name = args.name || null;
await eda.dmt_Project.waitForReady();
const load = kind === 'pcb'
  ? () => eda.dmt_Pcb.getAllPcbsInfo()
  : () => eda.dmt_Schematic.getAllSchematicPagesInfo();
let pages = [];
for (let i = 0; i < 20; i++) {
  pages = await load();
  if (Array.isArray(pages) && pages.length) break;
  await eda.dmt_Project.waitForReady();
  await new Promise(r => setTimeout(r, 300));
}
if (!Array.isArray(pages) || !pages.length) throw new Error('NO_PAGES:' + kind);
const keyed = pages.map(p => ({
  uuid: p.uuid,
  name: p.name || p.pageName || p.title || ''
}));
let picked;
if (name) {
  const hits = keyed.filter(p => p.name === name);
  if (hits.length !== 1) throw new Error('PAGE_NAME_MATCH:' + hits.length + ':' + name);
  picked = hits[0];
} else {
  if (keyed.length !== 1) {
    throw new Error('AMBIGUOUS_PAGES:' + keyed.map(p => p.name || p.uuid).join(','));
  }
  picked = keyed[0];
}
if (!picked.uuid) throw new Error('PAGE_NO_UUID');
const tabId = await eda.dmt_EditorControl.openDocument(picked.uuid);
if (!tabId) throw new Error('OPEN_PAGE_FAILED');
const ready = await eda.dmt_EditorControl.waitForDocumentReady(tabId, 30000);
if (!ready) throw new Error('PAGE_NOT_READY');
const active = await eda.dmt_EditorControl.activateDocument(tabId);
if (!active) throw new Error('ACTIVATE_PAGE_FAILED');
return {ok: true, kind, tabId, pageUuid: picked.uuid, name: picked.name,
        pageCount: keyed.length};
"""

JS_PLACE = r"""
const args = __CLI__.args || {};
let device = args.device;
if (typeof device === 'string') {
  const hits = await eda.lib_Device.search(device);
  if (!Array.isArray(hits) || hits.length !== 1) {
    throw new Error('DEVICE_SEARCH_NOT_UNIQUE:' + device + ':' + (hits ? hits.length : 0));
  }
  device = hits[0];
}
const comp = await eda.sch_PrimitiveComponent.create(
  device, args.x, args.y, args.subPart, args.rotation, args.mirror, args.bom, args.pcb);
if (!comp) throw new Error('PLACE_FAILED');
const pid = comp.getState_PrimitiveId();
if (!pid) throw new Error('PLACE_NO_ID');
return {ok: true, primitiveId: pid, designator: comp.getState_Designator(),
        name: comp.getState_Name(), x: comp.getState_X(), y: comp.getState_Y(),
        rotation: comp.getState_Rotation(), mirror: comp.getState_Mirror()};
"""

JS_WIRE = r"""
const args = __CLI__.args || {};
const w = await eda.sch_PrimitiveWire.create(
  args.line, args.net === undefined ? undefined : args.net,
  null, args.lineWidth === undefined ? null : args.lineWidth);
if (!w) throw new Error('WIRE_FAILED');
const pid = w.getState_PrimitiveId();
if (!pid) throw new Error('WIRE_NO_ID');
return {ok: true, primitiveId: pid, net: w.getState_Net(), line: w.getState_Line()};
"""

JS_NETLIST = r"""
const args = __CLI__.args || {};
if (args.kind === 'pcb') {
  const raw = await eda.pcb_Net.getNetlist();
  return {ok: true, kind: 'pcb', netlist: raw};
}
await eda.sch_Document.waitForAllDocsConsistent();
const raw = await eda.sch_Netlist.getNetlist('JLCEDA');
return {ok: true, kind: 'schematic', netlist: raw};
"""

JS_DRC = r"""
const args = __CLI__.args || {};
const strict = args.strict !== false;
if (args.kind === 'pcb') {
  if (args.rebuildPour) {
    await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
    await new Promise(r => setTimeout(r, args.rebuildWaitMs || 1200));
  }
  const drc = await eda.pcb_Drc.check(strict, false, true);
  if (!Array.isArray(drc)) throw new Error('DRC_NOT_VERBOSE:' + args.kind);
  return {ok: true, kind: 'pcb', strict, violations: drc};
}
await eda.sch_Document.waitForAllDocsConsistent();
const drc = await eda.sch_Drc.check(strict, false, true);
if (!Array.isArray(drc)) throw new Error('DRC_NOT_VERBOSE:' + args.kind);
return {ok: true, kind: 'schematic', strict, violations: drc};
"""

JS_SNAPSHOT = r"""
const args = __CLI__.args || {};
const tabId = args.tabId || undefined;
let bounds = null;
if (args.zoomAll) {
  bounds = await eda.dmt_EditorControl.zoomToAllPrimitives(tabId);
  await new Promise(r => setTimeout(r, args.settleMs || 700));
}
const image = await eda.dmt_EditorControl.getCurrentRenderedAreaImage(tabId);
if (!image) throw new Error('NO_IMAGE');
const buf = await image.arrayBuffer();
const bytes = new Uint8Array(buf);
let s = '';
for (let i = 0; i < bytes.length; i += 8192) {
  s += String.fromCharCode.apply(null, bytes.subarray(i, i + 8192));
}
return {ok: true, mime: image.type || '', size: image.size || bytes.length,
        data: btoa(s), bounds: bounds || null};
"""

JS_SAVE = r"""
const args = __CLI__.args || {};
const saved = args.kind === 'pcb'
  ? await eda.pcb_Document.save()
  : await eda.sch_Document.save();
if (saved !== true) throw new Error('SAVE_FAILED:' + String(saved));
return {ok: true, kind: args.kind, saved: true};
"""


# ---------------------------------------------------------------------------
# Pure helpers (offline-testable)
# ---------------------------------------------------------------------------

def _number(value, what):
    require(isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(float(value)), f"{what}: not a finite number: {value!r}")
    return float(value)


def _on_grid(value, grid):
    if grid is None:
        return True
    g = _number(grid, "grid")
    require(g > 0, f"grid must be positive: {grid!r}")
    return abs(value / g - round(value / g)) < 1e-9


def normalize_points(points):
    """Return a flat [x1,y1,x2,y2,...] list of orthogonal, connected points."""
    if points and isinstance(points[0], (list, tuple)):
        require(all(len(p) == 2 for p in points), "wire: each point must be [x, y]")
        flat = [_number(v, "wire point") for p in points for v in p]
    else:
        flat = [_number(v, "wire point") for v in points]
    require(len(flat) >= 4 and len(flat) % 2 == 0,
            "wire: need at least two [x, y] points")
    for i in range(0, len(flat) - 2, 2):
        x1, y1, x2, y2 = flat[i:i + 4]
        require(x1 == x2 or y1 == y2,
                f"wire: segment {i // 2} is neither horizontal nor vertical")
    return flat


def classify_drc(violations):
    """Split verbose DRC entries by severity without assuming any are clean."""
    buckets = {"fatal": [], "error": [], "warn": [], "other": []}
    for item in violations or []:
        if isinstance(item, str):
            buckets["other"].append(item)
            continue
        if not isinstance(item, dict):
            buckets["other"].append(item)
            continue
        kind = str(item.get("type") or item.get("severity") or "").strip().lower()
        if kind in ("fatalerror", "fatal"):
            buckets["fatal"].append(item)
        elif kind in ("error", "err"):
            buckets["error"].append(item)
        elif kind in ("warn", "warning"):
            buckets["warn"].append(item)
        else:
            buckets["other"].append(item)
    return {
        "counts": {k: len(v) for k, v in buckets.items()},
        "total": len(violations or []),
        "clean": len(violations or []) == 0,
        **buckets,
    }


def extract_pins(raw):
    """Return {designator: {pin: net}} from a JLCEDA netlist, rejecting ambiguity."""
    data = json.loads(raw) if isinstance(raw, str) else raw
    require(isinstance(data, dict), "netlist: not an object")
    components = data.get("components")
    require(isinstance(components, dict), "netlist: missing components map")
    pins = {}
    for uid, comp in components.items():
        if not isinstance(comp, dict):
            continue
        ref = (comp.get("props") or {}).get("Designator")
        if not ref:
            continue
        require(ref not in pins, f"netlist: ambiguous designator {ref} ({uid})")
        info = comp.get("pinInfoMap") or {}
        pins[ref] = {str(k): (p.get("net") or "") if isinstance(p, dict) else ""
                     for k, p in info.items()}
    return pins


def _same_path(left, right):
    if not left or not right:
        return False
    try:
        return Path(left).resolve() == Path(right).resolve()
    except OSError:
        return False


class Session:
    """An isolated ``origin:cli`` JLCEDA Pro session with canvas primitives."""

    def __init__(self, session_id, project, cli=None, timeout=600000,
                 headless=True, owned=True, idle_before=False):
        self.session_id = str(session_id)
        self.project = Path(project).resolve()
        self.cli = cli
        self.timeout = int(timeout)
        self.headless = bool(headless)
        self.owned = bool(owned)
        self.idle_before = bool(idle_before)
        self.tab_id = None
        self.page = None
        self.closed = False

    # -- low level -----------------------------------------------------------

    def invoke(self, code=None, code_file=None, args=None, timeout=None, expect=None):
        """Run JS in this session; ``ok:true`` envelope alone is not success."""
        require(not self.closed, "session already closed")
        return eda_cli.invoke(self.session_id, code=code, code_file=code_file,
                              args=args, timeout=timeout or self.timeout,
                              cli=self.cli, expect=expect)

    def eval_js(self, code=None, code_file=None, args=None, expect=None):
        """Escape hatch for project-specific scripts reusing this session."""
        return self.invoke(code=code, code_file=code_file, args=args, expect=expect)

    def _tab(self, tab_id=None):
        tab = tab_id or self.tab_id
        require(tab, "no active tab: call open_page() first or pass tab_id")
        return tab

    # -- canvas primitives ---------------------------------------------------

    def open_page(self, kind="schematic", name=None):
        """Open and activate a schematic page or PCB; return its tab identity."""
        require(kind in ("schematic", "pcb"), f"unknown page kind: {kind!r}")
        value = self.invoke(code=JS_OPEN_PAGE, args={"kind": kind, "name": name})
        require(value.get("ok") is True and value.get("tabId"),
                f"open_page: invalid reply {value!r}")
        require(value.get("pageUuid"), f"open_page: missing pageUuid {value!r}")
        self.tab_id = value["tabId"]
        self.page = value
        return value

    def place(self, device, x, y, sub_part=None, rotation=0, mirror=False,
              bom=True, pcb=True, grid=None):
        """Place one schematic component via the canvas-level API.

        ``device`` is either a library item object or a unique search key.  A
        non-unique search key is rejected rather than guessing a part.
        """
        require(device, "place: missing device")
        x, y = _number(x, "place.x"), _number(y, "place.y")
        if grid is not None:
            require(_on_grid(x, grid) and _on_grid(y, grid),
                    f"place: ({x}, {y}) is off the {grid} grid")
        value = self.invoke(code=JS_PLACE, args={
            "device": device, "x": x, "y": y, "subPart": sub_part,
            "rotation": _number(rotation, "place.rotation"),
            "mirror": bool(mirror), "bom": bool(bom), "pcb": bool(pcb),
        })
        require(value.get("ok") is True and value.get("primitiveId"),
                f"place: invalid reply {value!r}")
        require(value.get("x") == x and value.get("y") == y,
                f"place: canvas position differs from request: {value!r}")
        return value

    def wire(self, points, net=None, line_width=None, grid=None):
        """Create one connected WIRE group with an explicit or inferred net."""
        flat = normalize_points(points)
        if grid is not None:
            require(all(_on_grid(v, grid) for v in flat),
                    f"wire: endpoint off the {grid} grid: {flat}")
        if net is not None:
            require(isinstance(net, str) and bool(net.strip()),
                    f"wire: invalid net name: {net!r}")
        args = {"line": flat, "net": net}
        if line_width is not None:
            w = _number(line_width, "wire.line_width")
            require(1 <= w <= 10, f"wire: line_width out of range 1-10: {w}")
            args["lineWidth"] = w
        value = self.invoke(code=JS_WIRE, args=args)
        require(value.get("ok") is True and value.get("primitiveId"),
                f"wire: invalid reply {value!r}")
        if net is not None:
            require(value.get("net") == net,
                    f"wire: net readback {value.get('net')!r} != {net!r}")
        return value

    def netname(self, expected_nets=None, tab_id=None, exact=False):
        """CERT-SCH-07 check: each WIRE group has exactly one Name attribute.

        Uses the single source of truth ``tools/check_sch_netname_uniqueness.js``.
        Returns the real verdict; a failing verdict is never converted to pass.
        """
        tab = self._tab(tab_id)
        require(CHECK_NETNAME_JS.is_file(), f"missing checker: {CHECK_NETNAME_JS}")
        value = self.invoke(
            code_file=CHECK_NETNAME_JS, args={"tabId": tab},
            expect={"kind": "object",
                    "fields": ("pass", "wireCount", "badWires", "netNames")})
        nets = value.get("netNames") or []
        require(isinstance(nets, list), "netname: netNames is not a list")
        expected = list(expected_nets or [])
        have = set(nets)
        missing = sorted(set(expected) - have)
        extra = sorted(have - set(expected)) if expected else []
        verdict = (value.get("pass") is True and not missing
                   and (not exact or not extra))
        return {
            "pass": verdict,
            "wireCount": value.get("wireCount"),
            "netNames": nets,
            "nameCountDistribution": value.get("nameCountDistribution"),
            "badWires": value.get("badWires"),
            "drcTotal": value.get("drcTotal"),
            "onenetname": value.get("onenetname"),
            "expected": expected,
            "missing": missing,
            "extra": extra,
        }

    def drc(self, kind="schematic", strict=True, rebuild_pour=False,
            rebuild_wait_ms=1200):
        """Run verbose DRC and classify every returned violation."""
        require(kind in ("schematic", "pcb"), f"unknown DRC kind: {kind!r}")
        value = self.invoke(code=JS_DRC, args={
            "kind": kind, "strict": bool(strict),
            "rebuildPour": bool(rebuild_pour),
            "rebuildWaitMs": int(rebuild_wait_ms),
        })
        require(value.get("ok") is True and isinstance(value.get("violations"), list),
                f"drc: invalid reply {value!r}")
        return {"kind": kind, "strict": bool(strict), **classify_drc(value["violations"])}

    def netlist(self, kind="schematic"):
        """Return the raw netlist plus a generic {designator: {pin: net}} map."""
        require(kind in ("schematic", "pcb"), f"unknown netlist kind: {kind!r}")
        value = self.invoke(code=JS_NETLIST, args={"kind": kind})
        require(value.get("ok") is True and "netlist" in value,
                f"netlist: invalid reply {value!r}")
        raw = value["netlist"]
        return {"kind": kind, "raw": raw, "pins": extract_pins(raw)}

    def snapshot(self, tab_id=None, path=None, zoom_all=False, settle_ms=700,
                 overwrite=False):
        """Capture the rendered canvas as PNG bytes and optionally write a file."""
        args = {"tabId": self._tab(tab_id), "zoomAll": bool(zoom_all),
                "settleMs": int(settle_ms)}
        value = self.invoke(code=JS_SNAPSHOT, args=args)
        require(value.get("ok") is True and isinstance(value.get("data"), str),
                f"snapshot: invalid reply {str(value)[:200]}")
        data = base64.b64decode(value["data"], validate=True)
        require(data.startswith(PNG_MAGIC), "snapshot: payload is not a PNG")
        out = None
        if path is not None:
            out = Path(path)
            out.parent.mkdir(parents=True, exist_ok=True)
            with out.open("xb" if not overwrite else "wb") as fh:
                fh.write(data)
        return {"bytes": data, "path": str(out) if out else None,
                "mime": value.get("mime"), "size": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "bounds": value.get("bounds")}

    def save(self, kind="schematic"):
        """Save the current schematic or PCB document."""
        require(kind in ("schematic", "pcb"), f"unknown save kind: {kind!r}")
        value = self.invoke(code=JS_SAVE, args={"kind": kind})
        require(value.get("ok") is True and value.get("saved") is True,
                f"save: invalid reply {value!r}")
        return value

    # -- lifecycle -----------------------------------------------------------

    def _identity(self):
        rows = eda_cli.session_list(cli=self.cli)
        require(isinstance(rows, list), "session list: non-list value")
        matches = [r for r in rows if isinstance(r, dict)
                   and r.get("sessionId") == self.session_id]
        require(len(matches) == 1, f"session {self.session_id} not found unambiguously")
        row = matches[0]
        require(row.get("origin") == "cli",
                f"refusing to drive/close an origin:user session: {self.session_id}")
        require(row.get("headless") is self.headless,
                f"session headless mismatch: {row.get('headless')}")
        require(_same_path(row.get("path"), self.project),
                f"session path mismatch: {row.get('path')} != {self.project}")
        return row

    def _stop_idle_owner(self):
        """Stop a cold owner process only if no other session remains."""
        if not self.idle_before or not self.owned:
            return False
        doctor = eda_cli.doctor(cli=self.cli)
        if doctor.get("connected") is not True:
            return False
        rows = eda_cli.session_list(cli=self.cli)
        if not rows:
            return False
        if not all(isinstance(r, dict)
                   and r.get("sessionId") == self.session_id
                   and r.get("status") == "closed"
                   and r.get("origin") == "cli"
                   and r.get("headless") is True
                   and _same_path(r.get("path"), self.project) for r in rows):
            return False
        # The native CLI returns "stopping" (a string) on a successful stop.
        eda_cli.check(eda_cli.run(["stop"], cli=self.cli)[0], "stop",
                      {"kind": "string_or_object"})
        return True

    def close(self, destroy=True):
        """Close this CLI session; idempotent and never touches user sessions."""
        if self.closed:
            return None
        self.closed = True
        try:
            self._identity()
            result = eda_cli.close_session(self.session_id, cli=self.cli,
                                           destroy=bool(destroy))
        finally:
            self._stop_idle_owner()
        return result


class session:
    """Context manager for an isolated CLI session.

    ``session(project)`` opens a new headless CLI session.
    ``session(attach="<cli-session-id>", project="<path>")`` adopts an existing
    ``origin:cli`` session after verifying its identity; it never adopts a user
    window.
    """

    def __init__(self, project=None, *, attach=None, headless=True, cli=None,
                 timeout=600000, destroy=True):
        self.project = Path(project).resolve() if project else None
        self.attach = attach
        self.headless = bool(headless)
        self.cli = cli
        self.timeout = int(timeout)
        self.destroy = bool(destroy)
        self.s = None

    def __enter__(self):
        if self.attach:
            require(self.project is not None,
                    "attach requires project= for session identity verification")
            idle_before = False
            owned = False
            sid = str(self.attach)
        else:
            require(self.project is not None and self.project.is_file(),
                    f"project not found: {self.project}")
            doctor = eda_cli.doctor(cli=self.cli)
            idle_before = doctor.get("connected") is False
            opened = eda_cli.open_project(self.project, headless=self.headless, cli=self.cli)
            sid = opened["session"]
            owned = True
        self.s = Session(sid, self.project, cli=self.cli, timeout=self.timeout,
                         headless=self.headless, owned=owned, idle_before=idle_before)
        self.s._identity()
        return self.s

    def __exit__(self, exc_type, exc, tb):
        if self.s is not None:
            self.s.close(destroy=self.destroy)
        return False
