const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const out={};
for(const [k,f] of [
 ['pcbs',()=>eda.dmt_Pcb.getAllPcbsInfo()],
 ['schPages',()=>eda.dmt_Schematic.getAllSchematicPagesInfo()],
 ['schs',()=>eda.dmt_Schematic.getAllSchematicsInfo()]]){
 try{const v=await f(); out[k]=v===undefined?'UNDEFINED':JSON.parse(JSON.stringify(v));}
 catch(e){out[k]='ERR '+String(e);}
}
return out;
