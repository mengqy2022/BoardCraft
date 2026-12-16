const P=(await eda.dmt_Pcb.getAllPcbsInfo()).find(p=>p.name==='PCB2')||(await eda.dmt_Pcb.getAllPcbsInfo())[0];
const TAB=await eda.dmt_EditorControl.openDocument(P.uuid);
await eda.dmt_EditorControl.activateDocument(TAB);
// 板框 45mm x 70mm -> mil；圆角 R3mm=118.11mil
const W=45*39.3701, H=70*39.3701, R=3*39.3701;
const x0=0,y0=0,x1=W,y1=H;
// 圆角矩形路径（8段直线+4圆弧近似为多点折线）
const pts=[];
const seg=6; // 每角6段近似圆弧
function arc(cx,cy,r,a0,a1){ for(let i=0;i<=seg;i++){const a=a0+(a1-a0)*i/seg;pts.push(cx+r*Math.cos(a),cy+r*Math.sin(a));} }
arc(x1-R,y0+R,R,-Math.PI/2,0);      // 右下
arc(x1-R,y1-R,R,0,Math.PI/2);       // 右上
arc(x0+R,y1-R,R,Math.PI/2,Math.PI); // 左上
arc(x0+R,y0+R,R,Math.PI,Math.PI*1.5); // 左下
pts.push(pts[0],pts[1]); // 闭合
const src=[x0+R,y0,...pts,x0,y0+R];
const polygon=eda.pcb_MathPolygon.createPolygon(src);
const outline=await eda.pcb_PrimitivePolyline.create('',11,polygon,10,true);
await eda.pcb_Document.save();
return {created:!!outline,primitiveId:outline?outline.getState_PrimitiveId():null,lineWidth:outline?outline.getState_LineWidth():null,layer:outline?outline.getState_Layer():null,locked:outline?outline.getState_PrimitiveLock():null,vertices:src.length/2,W,H,R};
