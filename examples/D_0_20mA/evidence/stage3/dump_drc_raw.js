const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,2500));
const runs=[];
for(let i=0;i<3;i++){
  const d=await eda.pcb_Drc.check(true,false,true);
  const rec={i:i, isArr:Array.isArray(d), type:typeof d};
  if(Array.isArray(d)){
    rec.len=d.length;
    rec.groups=d.map(function(g){
      const gi={gkeys:Object.keys(g), title:g.title||g.ruleTitle||g.rule||g.name||null};
      gi.listN=Array.isArray(g.list)?g.list.length:null;
      if(Array.isArray(g.list)){
        gi.sub=g.list.map(function(x){ return {xkeys:Object.keys(x), n:Array.isArray(x.list)?x.list.length:null}; });
      }
      return gi;
    });
  } else if(d && typeof d==='object'){
    rec.keys=Object.keys(d);
  }
  runs.push(rec);
  await new Promise(r=>setTimeout(r,2000));
}
return runs;
