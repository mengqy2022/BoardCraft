const pads=await eda.pcb_PrimitivePad.getAll();
const counts={};
for(const p of pads){const n=p.getState_Net()||'(no-net)'; counts[n]=(counts[n]||0)+1;}
return Object.entries(counts).sort((a,b)=>b[1]-a[1]);
