const pcbs = await eda.dmt_Pcb.getAllPcbsInfo();
const T = await eda.dmt_EditorControl.openDocument(pcbs[0].uuid);
await eda.dmt_EditorControl.activateDocument(T);
await new Promise(r => setTimeout(r, 600));
const f = await eda.pcb_ManufactureData.getGerberFile(
  'P0_C26', false, 'mm', { integerNumber: 4, decimalNumber: 5 },
  { metallicDrillingInformation: true, nonMetallicDrillingInformation: true,
    drillTable: false, flyingProbeTestingFile: false },
  [{ layerId: EPCB_LayerId.BOTTOM, isMirror: false }],
  ['Pad', 'Via', 'Track', 'CopperFilled', 'SolidRegion', 'BoardOutline', 'TearDrop']);
if (!f) return { error: 'NO_GERBER' };
const buf = await f.arrayBuffer();
const bytes = new Uint8Array(buf);
let s = '';
for (let i = 0; i < bytes.length; i += 8192)
  s += String.fromCharCode.apply(null, bytes.subarray(i, i + 8192));
return { name: f.name, size: bytes.length, mime: f.type, data: btoa(s), ok: true };
