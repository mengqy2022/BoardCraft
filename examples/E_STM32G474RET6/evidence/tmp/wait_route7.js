const id='fe-auto-mxplmjz7-nob00c';
let s=null;
for(let i=0;i<110;i++){
  s=await eda.pcb_Document.getAutoJobStatus(id);
  if(s&&(s.state==='completed'||s.state==='failed'||s.state==='cancelled')) break;
  await new Promise(r=>setTimeout(r,4000));
}
return s;
