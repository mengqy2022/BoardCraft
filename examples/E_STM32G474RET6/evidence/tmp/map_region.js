const K=39.3701;
const comps=await eda.pcb_PrimitiveComponent.getAll();
const regions={upperRight:[22,38,40,50],midRight:[14,22,38,50],bottomLeft:[20,28,0,6]};
const out={};
for(const [name,[x0,x1,y0,y1]] of Object.entries(regions)){
  out[name]=comps.filter(c=>c.x/K>=x0&&c.x/K<=x1&&c.y/K>=y0&&c.y/K<=y1).map(c=>({d:c.designator,x:+(c.x/K).toFixed(1),y:+(c.y/K).toFixed(1)}));
}
return out;
