const id='fe-auto-mxpjyh43-o7q00u';
let s=null;
for(let i=0;i<90;i++){
  s=await eda.pcb_Document.getAutoJobStatus(id);
  if(s&&(s.state==='completed'||s.state==='failed'||s.state==='cancelled')) break;
  await new Promise(r=>setTimeout(r,4000));
}
return s;
