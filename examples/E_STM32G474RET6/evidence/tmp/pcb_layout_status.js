const comps=await eda.pcb_PrimitiveComponent.getAll();
const inBoard=[],outBoard=[];
const W=1771.65,H=2755.9;
for(const c of (comps||[])){
  const x=c.getState_X(),y=c.getState_Y(),d=c.getState_Designator();
  const item={d,x:Math.round(x),y:Math.round(y)};
  (x>=0&&x<=W&&y>=0&&y<=H?inBoard:outBoard).push(item);
}
return {total:comps.length,inBoard:inBoard.length,outBoard:outBoard.length,outSample:outBoard.slice(0,12),inSample:inBoard.slice(0,12)};
