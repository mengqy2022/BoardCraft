const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const nl=await eda.sch_Netlist.getNetlist('JLCEDA');
const j=JSON.parse(nl);
const res={};
for(const [uid,c] of Object.entries(j.components)){
  const des=c.props&&c.props.Designator;
  for(const [pn,info] of Object.entries(c.pinInfoMap||{})){
    const k=(des||uid)+'.'+pn;
    if(info&&info.net) res[k]=info.net;
  }
}
const TARGETS=[['C7','2','+3V3'],['C8','2','+3V3'],['C14','1','+3V3'],['R12','1','+3V3'],['R13','1','+3V3'],
 ['U2','5','+3V3'],['U5','3','+3V3'],['C3','2','+12V'],['C4','2','+12V'],['C13','2','+12V'],['D1','1','+12V'],
 ['Q1','2','+12V'],['R3','2','+12V'],['C6','1','GND'],['C18','2','GND'],['C19','1','GND'],['U2','2','GND'],
 ['X1','2','GND'],['X1','4','GND'],['U1','4','VBUS']];
const rows=TARGETS.map(([d,p,w])=>({pin:d+'.'+p,want:w,got:res[d+'.'+p]||'(EMPTY)'}));
const netCounts={};
for(const v of Object.values(res)) netCounts[v]=(netCounts[v]||0)+1;
return {rows, netCounts, compCount:Object.keys(j.components).length};
