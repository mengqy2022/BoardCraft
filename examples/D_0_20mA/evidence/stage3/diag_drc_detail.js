// 还原铜层后按时间序列采样 DRC，定位瞬态误报
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,2000));
const snap=async function(tag){
  const d=await eda.pcb_Drc.check(true,false,true);
  const out={tag:tag, groups:(Array.isArray(d)?d.length:null), detail:[]};
  for(const g of (Array.isArray(d)?d:[])){
    const gi={keys:Object.keys(g)};
    for(const k of ['title','ruleTitle','rule','name','ruleName','type']) if(g[k]!==undefined) gi[k]=g[k];
    if(Array.isArray(g.list)){
      gi.listN=g.list.length;
      gi.sub=g.list.map(function(x){
        const si={};
        for(const k of ['type','title','rule','reason','description','message']) if(x[k]!==undefined) si[k]=x[k];
        si.n=Array.isArray(x.list)?x.list.length:null;
        if(Array.isArray(x.list)&&x.list[0]) si.first=JSON.parse(JSON.stringify(x.list[0])).toString().slice(0,300);
        return si;
      });
    }
    out.detail.push(gi);
  }
  return out;
};
const log=[];
let elapsed=0;
for(const w of [0,1,2,4,7,12,20,30]){
  const dt=(w-elapsed)*1000;
  if(dt>0) await new Promise(r=>setTimeout(r,dt));
  elapsed=w;
  log.push(await snap('t+'+w+'s'));
}
return log;
