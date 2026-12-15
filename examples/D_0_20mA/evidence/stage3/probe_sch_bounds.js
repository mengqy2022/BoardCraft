// 计算原理图内容包围盒（器件/导线/文本/矩形），并试算坐标轴方向
const S=(await eda.dmt_Schematic.getAllSchematicPagesInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(S.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
await new Promise(r=>setTimeout(r,900));
const comps=await eda.sch_PrimitiveComponent.getAll();
const wires=await eda.sch_PrimitiveWire.getAll();
const texts=await eda.sch_PrimitiveText.getAll();
const rects=await eda.sch_PrimitiveRectangle.getAll();
let minX=1e9,maxX=-1e9,minY=1e9,maxY=-1e9;
const upd=(x,y)=>{ if(typeof x==='number'){ if(x<minX)minX=x; if(x>maxX)maxX=x; } if(typeof y==='number'){ if(y<minY)minY=y; if(y>maxY)maxY=y; } };
for(const c of (comps||[])){ upd(c.x,c.y); }
for(const w of (wires||[])){
  const ps=w.points||w.vertices||w.segments||null;
  if(Array.isArray(ps)) for(const p of ps){ if(Array.isArray(p)) upd(p[0],p[1]); else if(p&&typeof p==='object') upd(p.x,p.y); }
  else { upd(w.startX,w.startY); upd(w.endX,w.endY); }
}
for(const t of (texts||[])){ upd(t.x,t.y); }
for(const r of (rects||[])){ upd(r.topLeftX,r.topLeftY); upd(r.topLeftX+r.width,r.topLeftY-r.height); }
const sample=(comps||[]).slice(0,6).map(c=>({des:c.designator,x:c.x,y:c.y}));
const wsample=(wires||[]).slice(0,3).map(w=>({keys:Object.keys(w), p:w.points||null}));
const tsample=(texts||[]).slice(0,3).map(t=>({t:(t.text||'').slice(0,14),x:t.x,y:t.y,keys:Object.keys(t)}));
const rsample=(rects||[]).slice(0,2).map(r=>({tl:[r.topLeftX,r.topLeftY],w:r.width,h:r.height}));
return {counts:{comps:(comps||[]).length,wires:(wires||[]).length,texts:(texts||[]).length,rects:(rects||[]).length},
        bbox:{minX,maxX,minY,maxY}, sample, wsample, tsample, rsample};
