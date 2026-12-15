// 分批创建铜层图元：args = {lines:[...], vias:[...], pours:[...]}
const P=(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,700));
const A=(__CLI__.args)||{};
const st={lineOk:0,lineFail:0,viaOk:0,viaFail:0,pourOk:0,pourFail:0,err:[]};
for(const l of (A.lines||[])){
  try{ const o=await eda.pcb_PrimitiveLine.create(l.net,l.layer,l.x1,l.y1,l.x2,l.y2,l.w,false); if(o) st.lineOk++; else st.lineFail++; }
  catch(e){ st.lineFail++; if(st.err.length<10) st.err.push('L '+l.net+' '+String(e).slice(0,70)); }
}
for(const v of (A.vias||[])){
  try{ const o=await eda.pcb_PrimitiveVia.create(v.net,v.x,v.y,v.h,v.d,v.vt==null?0:v.vt,null,null,false); if(o) st.viaOk++; else st.viaFail++; }
  catch(e){ st.viaFail++; if(st.err.length<10) st.err.push('V '+v.net+' '+String(e).slice(0,70)); }
}
for(const p of (A.pours||[])){
  try{
    const poly=eda.pcb_MathPolygon.createPolygon(p.poly);
    const o=await eda.pcb_PrimitivePour.create(p.net,p.layer,poly,'solid',false,p.name,0,p.lw,false);
    if(o){ if(o.done) await o.done(); st.pourOk++; } else st.pourFail++;
  }catch(e){ st.pourFail++; if(st.err.length<10) st.err.push('P '+String(e).slice(0,70)); }
}
await new Promise(r=>setTimeout(r,700));
const left={lines:(await eda.pcb_PrimitiveLine.getAll()||[]).length,
            vias:(await eda.pcb_PrimitiveVia.getAll()||[]).length,
            pours:(await eda.pcb_PrimitivePour.getAll()||[]).length,
            comps:(await eda.pcb_PrimitiveComponent.getAll()||[]).length};
return {st,left};
