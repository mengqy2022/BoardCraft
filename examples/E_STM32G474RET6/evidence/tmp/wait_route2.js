const id='fe-auto-mxpkd7g9-639fs5';
let s=null;
for(let i=0;i<110;i++){
  s=await eda.pcb_Document.getAutoJobStatus(id);
  if(s&&(s.state==='completed'||s.state==='failed'||s.state==='cancelled')) break;
  await new Promise(r=>setTimeout(r,4000));
}
return s;
