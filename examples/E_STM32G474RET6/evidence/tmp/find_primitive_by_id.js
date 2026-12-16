const ids=['e53e40','e53e41','e54e40','e54e41','e1455','e1461','e1433'];
const out={};
for(const cls of ['pcb_PrimitiveLine','pcb_PrimitiveArc','pcb_PrimitivePolyline','pcb_PrimitiveCircle','pcb_PrimitiveRegion','pcb_PrimitiveFill','pcb_PrimitiveVia']){
  try{
    const all=await eda[cls].getAll();
    for(const id of ids){
      const found=all.filter(p=>{try{return (p.getState_PrimitiveId&&p.getState_PrimitiveId()||p.primitiveId||'').endsWith(id);}catch(e){return false;}});
      if(found.length) (out[id]=out[id]||[]).push({cls,count:found.length,sample:JSON.stringify(found[0]).slice(0,300)});
    }
  }catch(e){}
}
return out;
