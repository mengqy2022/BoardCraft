const out={};
try{const n=await eda.sch_Netlist.getNetlist(); out.schNet=n&&JSON.parse(JSON.stringify(n));}catch(e){out.schErr=String(e);}
try{const n=await eda.pcb_Net.getNetlist(); out.pcbNet=n&&JSON.parse(JSON.stringify(n));}catch(e){out.pcbErr=String(e);}
// trim to USB-related nets for brevity
function usbOnly(n){
  if(!n) return n;
  const s=JSON.stringify(n);
  return s;
}
out.schLen=out.schNet?JSON.stringify(out.schNet).length:0;
out.pcbLen=out.pcbNet?JSON.stringify(out.pcbNet).length:0;
return out;
