const info = await eda.dmt_Project.getCurrentProjectInfo();
await eda.pcb_Document.startCalculatingRatline();
await new Promise(r=>setTimeout(r,2500));
const rat = await eda.pcb_Document.getRatlines({limit:200});
const drc = await eda.pcb_Drc.check(true,false,true);
const arr = Array.isArray(drc)?drc:[];
const groups = arr.map(g=>({name:g.name,count:(g.list||[]).reduce((a,s)=>a+(s.list||[]).length,0)}));
const wanted=['R13','R14','R15','U4','USB1','SCREW1','SCREW2','SCREW3','SCREW4','H1','P1'];
let comps=[];
try { comps = await eda.pcb_PrimitiveComponent.getAll(); } catch(e){}
const picked = comps.filter(c=>wanted.includes(c.designator)).map(c=>({
  des:c.designator, x:c.x, y:c.y, rot:c.rotation, layer:c.layer
}));
return { project: info && info.name, ratTotal: rat.total, ratItems: JSON.parse(JSON.stringify(rat.items)), groups, comps: picked, compCount: comps.length };
