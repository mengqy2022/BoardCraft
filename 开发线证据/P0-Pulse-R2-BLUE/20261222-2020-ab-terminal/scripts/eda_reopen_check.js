const J = o => JSON.parse(JSON.stringify(o));
const pins = raw => {
  const d = typeof raw === 'string' ? JSON.parse(raw) : raw;
  const out = {};
  for (const [uid, part] of Object.entries(d.components || {})) {
    const ref = part.props && part.props.Designator;
    if (!ref) continue;
    out[ref] = {};
    for (const [num, row] of Object.entries(part.pinInfoMap || {})) out[ref][num] = row.net || '';
  }
  return out;
};
const schs = await eda.dmt_Schematic.getAllSchematicsInfo();
const ST = await eda.dmt_EditorControl.openDocument(schs[0].page[0].uuid);
await eda.dmt_EditorControl.activateDocument(ST);
await new Promise(r => setTimeout(r, 600));
const schDrc = J(await eda.sch_Drc.check(true, false, true));
const schPins = pins(await eda.sch_Netlist.getNetlist());
const pcbs = await eda.dmt_Pcb.getAllPcbsInfo();
const PT = await eda.dmt_EditorControl.openDocument(pcbs[0].uuid);
await eda.dmt_EditorControl.activateDocument(PT);
await new Promise(r => setTimeout(r, 700));
const drc = J(await eda.pcb_Drc.check(true, false, true));
await eda.pcb_Document.startCalculatingRatline();
await new Promise(r => setTimeout(r, 400));
const ratRaw = J(await eda.pcb_Document.getRatlines({ limit: 1000 }));
const pcbPins = pins(await eda.pcb_Net.getNetlist());
const lines = J(await eda.pcb_PrimitiveLine.getAll());
const vias = J(await eda.pcb_PrimitiveVia.getAll());
const pours = J(await eda.pcb_PrimitivePour.getAll());
let gerber = null;
try {
  const f = await eda.pcb_ManufactureData.getGerberFile(
    'P0_C26', false, 'mm', { integerNumber: 4, decimalNumber: 5 },
    { metallicDrillingInformation: true, nonMetallicDrillingInformation: true,
      drillTable: false, flyingProbeTestingFile: false },
    [{ layerId: EPCB_LayerId.BOTTOM, isMirror: false }],
    ['Pad', 'Via', 'Track', 'CopperFilled', 'SolidRegion', 'BoardOutline', 'TearDrop']);
  if (f) {
    const dst = __CLI__.args && __CLI__.args.gerberPath;
    if (dst) { await eda.sys_FileSystem.saveFile(f, dst); gerber = { saved: dst, size: f.size }; }
    else gerber = { size: f.size, type: f.type };
  }
} catch (e) { gerber = { error: String(e) }; }
return {
  sch_drc: schDrc, sch_pin_count: Object.values(schPins).reduce((a, p) => a + Object.keys(p).length, 0),
  pcb_drc: drc, rat: { total: ratRaw.total },
  pcb_pin_count: Object.values(pcbPins).reduce((a, p) => a + Object.keys(p).length, 0),
  pins_match: JSON.stringify(schPins) === JSON.stringify(pcbPins),
  counts: { lines: lines.length, vias: vias.length, pours: pours.length },
  gerber,
  ok: schDrc.length === 0 && drc.length === 0 && ratRaw.total === 0
};
