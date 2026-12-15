const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
const out={};
for(const n of ['VBUS','+3V3','+12V','GND']){
  let prims=null, err=null;
  try{ prims=await eda.pcb_Net.getAllPrimitivesByNet(n); }catch(e){ err=String(e).slice(0,120); }
  const types={};
  if(Array.isArray(prims)) for(const p of prims){ const t=p.primitiveType||p.type||'?'; types[t]=(types[t]||0)+1; }
  out[n]={err, n:Array.isArray(prims)?prims.length:null, types,
    sample:Array.isArray(prims)?prims.slice(0,4).map(p=>({t:p.primitiveType,net:p.net,d:p.designator,pad:p.padNumber,x:p.x,y:p.y,sx:p.startX,sy:p.startY})):null};
}
// 规则配置
try{ out.rules=await eda.pcb_Drc.getCurrentRuleConfiguration(); }catch(e){ out.rules='ERR '+String(e).slice(0,100); }
return out;
