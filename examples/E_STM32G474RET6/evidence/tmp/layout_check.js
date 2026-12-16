const comps=await eda.pcb_PrimitiveComponent.getAll();
const W=1771.65,H=2755.9;
const inB=[],outB=[];
for(const c of (comps||[])){ const x=c.getState_X(),y=c.getState_Y(),d=c.getState_Designator(); ((x>=0&&x<=W&&y>=0&&y<=H)?inB:outB).push({d,x:Math.round(x),y:Math.round(y)}); }
return {total:comps.length,inBoard:inB.length,outBoard:outB.length,outSample:outB.slice(0,10)};
