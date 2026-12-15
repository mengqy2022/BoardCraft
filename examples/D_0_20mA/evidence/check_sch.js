await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:30000});
const drc = await eda.sch_Drc.check(true, false, true);
const comps = await eda.sch_PrimitiveComponent.getAll();
const wires = await eda.sch_PrimitiveWire.getAll();
const texts = await eda.sch_PrimitiveText.getAll();
return {
  drc: drc,
  counts: {components: comps ? comps.length : null, wires: wires ? wires.length : null, texts: texts ? texts.length : null},
  errors: (drc && (drc.errorCount || drc.errors && drc.errors.length)) || 0,
  warns: (drc && (drc.warnCount || drc.warnings && drc.warnings.length)) || 0
};
