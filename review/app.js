'use strict'
const $ = id => document.getElementById(id)
const safe = x => String(x).replace(/[&<>"']/g, s => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[s]))
const titles = {routing:'规则分类',pin_roles:'引脚功能',pin_parity:'逐脚网表',reopened:'重开与完整 DRC',track_classes:'线宽规则',gif:'回放完整性',rule_gate:'工作区规则',layout:'布线前审查',final:'最终审查',engineering:'工程证据链'}
const labels = {ok:'通过',pass:'通过',failed:'错误',blocked:'阻断',needs_review:'待核',not_specified:'未指定',not_applicable:'不适用'}
let current, mode, panel, batch=[], frame=0, timer, zoom=1, dx=0, dy=0, dragging, selected='', net='', branch='', pattern=''
const tabset = (container,items,value,fn) => {
  $(container).replaceChildren(...items.map(([key,title])=>{
    const b=document.createElement('button')
    b.className=value===key?'active':''
    b.setAttribute('aria-pressed',value===key)
    b.textContent=title
    b.onclick=()=>fn(key)
    return b
  }))
}
function selectCase(index,revision='R2'){
  current=index===0&&revision==='R2'?CASES[0].r2:CASES[index]
  exitCompare()
  $('versions').hidden=index!==0
  if(!index){
    tabset('versions',[['R1','R1 初版'],['R2','R2 修订'],['diff','对比 ↔']],revision,value=>{
      if(value==='diff'){compareRevisions();return}
      selectCase(0,value)
    })
  }
  const t=current, c=t.checks, f=t.key==='F', result=c.reopened, parity=c.pin_parity
  selected=net=branch=pattern=''
  document.title=t.title+' · BoardCraft'
  $('cases').innerHTML='<h3>原创案例</h3>'+CASES.map((q,i)=>(i===1?'<hr><h3>历史快照</h3>':'')+
    '<button class="'+(index===i?'active':'')+'" aria-pressed="'+(index===i)+'"><b>'+q.key+'</b><div>'+safe(q.title)+
    '<span class="'+(q.state==='failed'?'risk':'')+'">'+q.checks.reopened.layers+' 层　'+(q.state==='ok'?'设计通过':q.state==='failed'?'禁止上电':'资料待补')+'</span></div></button>').join('')
  $('cases').querySelectorAll('button').forEach((b,i)=>b.onclick=()=>{if(location.hash==='#case-'+i)selectCase(i);else location.hash='case-'+i})
  $('name').textContent=t.title
  $('rev').textContent='CASE '+t.key+'   /   '+(f?t.preflight.revision+' · 55.88 × 45.72 mm':t.name)
  const bad=t.state==='failed', ok=t.state==='ok'
  $('state').className='badge '+(bad?'bad':ok?'':'warn')
  $('state').textContent=bad?'禁止投板与上电':ok?'设计证据通过 · 样机未测':'阶段资料不完整'
  $('alert').className=bad?'bad':'warn'
  $('alert').textContent=bad?'U6.7 是 VSS/VSSA 地脚，原图接到了 +3V3。切换到 D′ 查看修正后的复核结果。':
   (f?'':t.key==='D′'?'U6.7 已修正为 GND。仍缺独立布局阶段证据，未放行生产。':'保存的 PCB DRC 为零。缺少完整布局阶段证据，请查看审查项。')
  if(f){
    $('alert').innerHTML='<b>投板前待核 · '+t.preflight.issues.length+' 组</b><span>USB-C、RGB、按键与稳压电容尚未确认，暂不放行生产。</span><button>逐项查看 →</button>'
    if(t.preflight.revision==='R2')$('alert').querySelector('span').textContent='24 个目标焊盘匹配标称图。插合、亮度、装配与有效电容仍待核。'
    $('alert').querySelector('button').onclick=()=>{showPanel('pre');if(innerWidth<=850)$('viewport').scrollIntoView()}
  }
  $('stats').innerHTML=[['器件',parity.references],['网络',t.nets],['有网引脚',parity.connected_pins],['PCB 错误',result.pcb_drc],['未连飞线',result.ratlines]].map(([s,v])=>'<div><strong class="'+(v===0?'zero':'')+'">'+(v??'—')+'</strong>'+s+'</div>').join('')
  $('hash').textContent='PCB SHA-256  '+t.digest.slice(0,14)+'…'
  let links=[['原生工程',t.name+'/'+t.name+'.eprj3'],['原理图 DRC','evidence/schematic.json'],['PCB DRC','evidence/pcb.json'],['重开记录','evidence/reopened.json'],['完整回放',t.gif+'_ALL.gif']]
  if(f)links.unshift(['使用说明','README.md'],['设计说明','DESIGN.md'],['工程审查','REVIEW.md'],['完整门禁',t.report],['布局快照','evidence/stage-layout.json'],['终检明细','evidence/stage-final.json'],['铜路','evidence/copper.json'],['固件源码','firmware/pulse.c'],['Gerber 评审包','Pulse_R1_Review.zip'])
  else links.push(['基线比较','evidence/workbuddy.json'])
  if(f)links.splice(1,0,['复查记录','evidence/live-cli.json'],['投板前说明','PREFLIGHT.md'],['尺寸对照','evidence/preflight.json'])
  if(f&&t.preflight.revision==='R2'){
    links=links.map(([label,href])=>[label,href.replace('Pulse_R1_','Pulse_R2_').replace('firmware/','../F_Pulse/firmware/')])
    links.unshift(['采购 BOM','purchase.csv'],['焊盘核对','evidence/patterns.json'])
  }
  $('files').innerHTML=links.map(([text,file])=>'<a target="_blank" rel="noopener" href="'+t.base+file+'">'+text+'</a>').join('')
  renderReviewSummary();
  switchMode('map')
  showPanel('gate')
}
const LAYER_COLORS={1:'#39c69a',2:'#6d9df7',3:'#c58af9',4:'#f08a5d',11:'#99ddaf',12:'#99ddaf'};
function sceneView(s){
  const pts=[...(s.outline||[]),...s.lines.filter(l=>l[1]<=4).flatMap(l=>[[l[2],l[3]],[l[4],l[5]]]),...s.vias.map(v=>[v[1],v[2]]),...s.pads.map(p=>[p[2],p[3]])];
  const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]);
  const minX=Math.min(...xs),maxX=Math.max(...xs),minY=Math.min(...ys),maxY=Math.max(...ys);
  const pad=Math.max(48,Math.round(Math.max(maxX-minX,maxY-minY)*.025));
  return {minX,maxX,minY,maxY,flip:minY+maxY,box:[minX-pad,minY-pad,(maxX-minX)+pad*2,(maxY-minY)+pad*2]};
}
function showMapFrame(){
  const pcb=current.frames.filter(v=>v.stage==='PCB');
  const row=pcb[pcb.length-1];
  const img=new Image();
  img.alt='布线图 · 最终 PCB 回放帧';
  img.draggable=false;
  img.onerror=()=>{if(!$('sheet').contains(img))return;const note=document.createElement('div');note.className='missing-frame';note.textContent='布线图素材未随评审快照提供';$('sheet').replaceChildren(note)};
  img.src=current.base+'gif_frames/'+row.file;
  $('sheet').replaceChildren(img);
  $('focus').textContent='最终布线帧 · '+row.lines+' 段 / '+row.vias+' 孔';
  $('caption').textContent='布线图 · 最终 PCB 回放帧（该案例未提供矢量布线坐标）';
}
function switchMode(next){
  exitCompare()
  pause()
  mode=next
  reset()
  const f=current.key==='F', map=next==='map'
  tabset('modes',[['map','布线图'],['SCH','原理图'],['PCB','PCB 回放']],mode,switchMode)
  $('boardTools').hidden=!map||!current.scene
  $('player').hidden=map
  $('download').hidden=map
  $('viewport').className=next==='SCH'?'light':''
  if(map){
    if(current.scene){
      $('nets').replaceChildren(new Option('全部网络',''),...[...new Set(current.scene.lines.filter(r=>r[1]>=1&&r[1]<=4&&r[0]).map(r=>r[0]))].sort().map(n=>new Option(n,n)))
      $('nets').value=net
      draw()
    }else showMapFrame()
  }else{
    batch=current.frames.filter(v=>v.stage===mode)
    $('download').href=current.base+current.gif+'_'+mode+'.gif'
    $('range').max=batch.length-1
    seek(batch.length-1)
  }
}
function draw(){
  const s=current.scene, loop=current.loops?.[branch], lit = n => (net && net!==n) ? .16 : 1
  const view=sceneView(s), meta=current.scene_meta;
  const ground=new Set(Object.keys(loop?.return_vias||{}))
  const vias=s.vias.filter(v=>loop?.ground_via_pair.includes(v[5]))
  const outline=s.outline&&s.outline.length
    ? '<polygon points="'+s.outline.map(p=>p[0]+','+p[1]).join(' ')+'" fill="#105d50" stroke="#99ddaf" stroke-width="7"/>'
    : '<rect x="'+view.minX+'" y="'+view.minY+'" width="'+(view.maxX-view.minX)+'" height="'+(view.maxY-view.minY)+'" rx="1" fill="#105d50" stroke="#99ddaf" stroke-width="7"/>'
  let body=outline
  const copperLayers=[...new Set(s.lines.filter(l=>l[1]>=1&&l[1]<=4).map(l=>l[1]))].sort((a,b)=>b-a)
  for(const layer of copperLayers)for(const [n,l,x,y,u,v,w,id] of s.lines)if(l===layer){
    const ret=n==='GND'&&vias.some(([,a,b])=>(Math.hypot(a-x,b-y)<.01||Math.hypot(a-u,b-v)<.01))
    const hl=loop?loop.supply.includes(id)||ret:n===net
    body+='<path d="M'+x+' '+y+' L'+u+' '+v+'" fill="none" stroke="'+(ret?'#63ecff':hl?'#ffcc55':LAYER_COLORS[l]||'#8ab4f8')+'" opacity="'+(loop&&!hl ? .15 : lit(n))+'" stroke-width="'+(hl&&!loop?w+7:w)+'" stroke-linecap="round"/>'
  }
  if(current.measure){
    for(const [r,m] of Object.entries(current.measure)){
      if(r.startsWith('NPTH'))continue
      const [a,b,c,d]=m.box_mil, active=r===selected&&!pattern&&!branch
      body+='<rect data-ref="'+r+'" x="'+a+'" y="'+b+'" width="'+(c-a)+'" height="'+(d-b)+'" rx="5" stroke="'+(active?'#ffdf70':'#a2e8cb')+'" stroke-width="'+(active?10:3)+'" fill="'+(active?'#ffe790':'#0c352f')+'" fill-opacity="'+(active?.24:.33)+'"><title>'+r+' · '+safe(current.bom[r].part)+'</title></rect>'
    }
  }else if(selected){
    const pads=s.pads.filter(p=>p[0].split('.')[0]===selected);
    if(pads.length){
      const xs=pads.map(p=>p[2]),ys=pads.map(p=>p[3]),m=40;
      const a=Math.min(...xs)-m,b=Math.min(...ys)-m,c=Math.max(...xs)+m,d=Math.max(...ys)+m;
      body+='<rect data-ref="'+selected+'" x="'+a+'" y="'+b+'" width="'+(c-a)+'" height="'+(d-b)+'" rx="5" stroke="#ffdf70" stroke-width="10" fill="#ffe790" fill-opacity=".12"><title>'+selected+' · 焊盘包络</title></rect>';
    }
  }
  for(const [n,x,y,d,h,id] of s.vias)body+='<circle cx="'+x+'" cy="'+y+'" r="'+d/2+'" fill="'+(loop?.ground_via_pair.includes(id)?'#63ecff':net===n?'#ffce65':'#70ad87')+'" stroke="#154539" stroke-width="2"/><circle cx="'+x+'" cy="'+y+'" r="'+h/2+'" fill="#082924"/>'
  for(const [pin,n,x,y,a,u,v,ang,w,h,shape,d,e,rot,ox,oy] of s.pads){
    const r=pin.split('.')[0], hl=loop?loop.supply.includes(pin):n===net&&net||selected===r
    const color=ground.has(pin)?'#63ecff':hl?'#ffe75a':'#e6ba6c'
    body+='<g data-ref="'+r+'" opacity="'+(loop&&!hl&&!ground.has(pin)?.34:lit(n))+'" transform="translate('+x+' '+y+') rotate('+a+') translate('+u+' '+v+') rotate('+ang+')"><title>'+pin+' · '+safe(n||'NC')+'</title><rect x="'+(ox-w/2)+'" y="'+(oy-h/2)+'" width="'+w+'" height="'+h+'" rx="'+(shape==='RECT'?1:Math.min(w,h)/2)+'" fill="'+color+'"/>'
    if(d)body+='<rect transform="rotate('+rot+')" x="'+(-d/2)+'" y="'+(-e/2)+'" width="'+d+'" height="'+e+'" rx="'+(Math.min(d,e)/2)+'" fill="#0a2625"/>'
    body+='</g>'
  }
  for(const [x,y,d] of s.holes)body+='<circle cx="'+x+'" cy="'+y+'" r="'+d/2+'" fill="#102728" stroke="#b2cebb" stroke-width="3"/>'
  for(const [str,x,y,size] of s.labels)body+='<text transform="translate('+x+' '+y+') scale(1 -1)" text-anchor="middle" dominant-baseline="central" fill="white" font-family="Arial" style="pointer-events:none" font-size="'+size+'">'+safe(str)+'</text>'
  if(pattern)body+=drawingOverlay(pattern)
  $('sheet').innerHTML='<svg viewBox="'+view.box.join(' ')+'" role="img" aria-label="'+safe(current.title)+' 原生坐标布线，点选器件查看详情"><g transform="translate(0,'+view.flip+') scale(1,-1)">'+body+'</g></svg>'
  $('focus').textContent=net?net+' · '+s.pads.filter(p=>p[1]===net).length+' 焊盘':selected?selected+' · '+(current.bom?.[selected]?.value||'原生焊盘定位'):'点击器件定位'
  $('caption').textContent='按原生坐标绘制，省略铺铜与泪滴。拖动平移，滚轮缩放。'
  if(meta)$('caption').textContent+='来源 '+meta.source+' · '+meta.pads+' 焊盘 / '+meta.lines+' 段 / '+meta.vias+' 孔'+(meta.omitted_pads?' · '+meta.omitted_pads+' 个焊盘因封装库缺项未绘制':'')
  if(pattern)$('caption').textContent='黄色实心为 '+current.preflight.revision+' 铜垫，白色虚线为推荐图尺寸。省略阻焊与钢网。'
  if(loop){
    $('caption').textContent='黄色为供电，青色为地焊盘、短线与过孔。未绘制平面中的电流分布。'
    $('focus').textContent=loop.cap+' → '+branch
  }
}
function seek(value){
  frame=Math.max(0,Math.min(batch.length-1,Number(value)))
  const row=batch[frame], img=new Image()
  img.alt=row.action
  img.draggable=false
  img.onerror=()=>{if(!$('sheet').contains(img))return;const note=document.createElement('div');note.className='missing-frame';note.textContent='回放素材未随评审快照提供 · '+row.action;$('sheet').replaceChildren(note);pause();};
  img.src=current.base+'gif_frames/'+row.file
  $('sheet').replaceChildren(img)
  $('range').value=frame
  $('page').textContent=(frame+1)+' / '+batch.length
  $('caption').textContent='分步回放 · '+row.action+'　'+(mode==='PCB'?row.lines+' 段 / '+row.vias+' 孔':row.wires+' 组导线')
}
function pause(){clearInterval(timer);timer=null;$('play').textContent='播放'}
$('play').onclick=()=>{
  if(timer)return pause()
  if(frame===batch.length-1)seek(0)
  $('play').textContent='暂停'
  timer=setInterval(()=>{seek(frame+1);if(frame===batch.length-1)pause()},1000)
}
$('prev').onclick=()=>{pause();seek(frame-1)}
$('next').onclick=()=>{pause();seek(frame+1)}
$('range').oninput=e=>{pause();seek(e.target.value)}
$('nets').onchange=e=>{net=e.target.value;selected=branch=pattern='';reset();draw();showPanel('bom')}
let viewLocked=true;
function update(animate=true){
  if(viewLocked){zoom=1;dx=dy=0;animate=false;}
  const sheet=$('sheet');
  sheet.classList.toggle('instant',!animate);
  sheet.style.transform='translate('+dx+'px,'+dy+'px) scale('+zoom+')';
  $('zoomLevel').textContent=Math.round(zoom*100)+'%';
}
function reset(){zoom=1;dx=dy=0;update(false)}
function magnify(scale,anchorX=0,anchorY=0){
  if(viewLocked)return;
  const next=Math.min(6,Math.max(0.7,zoom*scale)), ratio=next/zoom;
  dx=anchorX+(dx-anchorX)*ratio;dy=anchorY+(dy-anchorY)*ratio;
  zoom=next;update();
}
$('plus').onclick=()=>magnify(1.15)
$('minus').onclick=()=>magnify(1/1.15)
$('fit').onclick=reset
$('viewport').onwheel=e=>{if(e.ctrlKey||viewLocked)return;e.preventDefault();const r=$('viewport').getBoundingClientRect();const delta=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?r.height:1);magnify(Math.exp(-Math.max(-120,Math.min(120,delta))*.0017),e.clientX-r.left-r.width/2,e.clientY-r.top-r.height/2)}
$('viewport').onpointerdown=e=>{
  dragging=[e.clientX,e.clientY,dx,dy,e.target.closest('[data-ref]')?.dataset.ref]
  $('viewport').setPointerCapture(e.pointerId)
}
$('viewport').onpointermove=e=>{if(dragging&&!viewLocked){dx=dragging[2]+e.clientX-dragging[0];dy=dragging[3]+e.clientY-dragging[1];update(false)}}
$('viewport').onpointercancel=()=>dragging=null
$('viewport').onpointerup=e=>{
  if(dragging&&Math.hypot(e.clientX-dragging[0],e.clientY-dragging[1])<5&&dragging[4])choosePart(dragging[4])
  dragging=null
}
function choosePart(r){
  selected=r;net=branch=pattern=''
  if(mode!=='map')switchMode('map')
  $('nets').value='';draw();showPanel('bom')
}
function entry(name,state,desc){
  const color=['ok','pass'].includes(state)?'':state==='failed'?'bad':'warn'
  return '<details><summary>'+safe(name)+'<span class="pill '+color+'">'+safe(labels[state]||state)+'</span></summary><p>'+safe(desc)+'</p></details>'
}
function legacyPanel(d,kind){
  const t=current, c=t.checks;
  const st=x=>labels[x]||x||'—';
  const links=[...$('files').querySelectorAll('a')].map(a=>'<a target="_blank" rel="noopener" href="'+a.getAttribute('href')+'">'+a.textContent+'</a>').join(' · ');
  const frame=t.frames.filter(v=>v.stage==='PCB').slice(-1)[0];
  const info={
    pre:['投板前核对 · 历史快照',
      '该案例为历史快照，未提供原创案例 F 那样的 4 组投板前待核清单（USB-C 插合、RGB 亮度、按键装配与 MLCC 有效容量），未做投板前逐项确认，不放行生产。',
      '真实可核证据：PCB 错误 '+(c.reopened?.pcb_drc??'—')+'、未连飞线 '+(c.reopened?.ratlines??'—')+'；完整证据见下方同案例入口。'],
    loops:['去耦与回流 · 历史快照',
      '未提供原创案例 F 那样的逐电源脚→回地孔结构化支路与铜路连通性叠加图；回路电感、噪声与实际电流分布未做定量验证。布线图已支持按原生坐标高亮网络与定位器件。',
      '原生坐标布线：'+(t.scene_meta?.lines??'—')+' 段 / '+(t.scene_meta?.vias??'—')+' 孔；最终 PCB 回放帧 '+frame?.lines+' 段 / '+frame?.vias+' 孔，回放完整性 '+st(c.gif?.status)+'。'],
    stage:['分项审查 · 历史快照',
      '未提供原创案例 F 那样的独立 layout / final 分项检查表；门禁中 layout 与 final 组状态分别为「'+st(c.layout?.status)+'」「'+st(c.final?.status)+'」。',
      '原因见「门禁」面板对应项：'+[c.layout,c.final].map(x=>[x?.reason,x?.blocked,x?.issues].flat().filter(Boolean).join(' · ')).filter(Boolean).join('；')+'。'],
    bom:['器件与网络 · 历史快照',
      '布线图按原生 PCB1.epcb2 坐标绘制，支持网络高亮、点击焊盘或位号定位；未提供原创案例 F 那样的矢量器件测量表（邻件净距与立创 C 编号逐项对照），不伪造通过。',
      '引脚功能 '+st(c.pin_roles?.status)+'、逐脚网表 '+st(c.pin_parity?.status)+'；器件与布局证据见下方入口。'],
    simulate:['交互体验 · 历史快照',
      '该案例未提供固件级交互模拟；仅原创案例 F「Pulse 温度交互板」提供温度指示理想模型（含 RT1 开路 / 短路故障模拟）。',
      '串口文本为计算预览，未连接实板。']
  }[kind]||['历史快照','未提供对应结构化数据。',''];
  let html='<div class="mini"><strong>'+info[0]+'</strong><p>CASE '+safe(t.key)+' · '+safe(t.title)+' · 历史快照证据口径</p></div>'+
    '<p>'+safe(info[1])+'</p>'+(info[2]?'<p>'+safe(info[2])+'</p>':'');
  if(kind==='simulate')html+='<button id="goPulse">查看原创案例 F 的温度交互体验 →</button>';
  html+='<h2>同案例真实证据入口</h2><p class="source">'+links+'</p>';
  d.innerHTML=html;
  if(kind==='simulate')$('goPulse').onclick=()=>{location.hash='case-0'};
}
function legacyPartsPanel(d){
  const t=current,s=t.scene,refs=[...new Set(s.pads.map(p=>p[0].split('.')[0]))].sort();
  const info=selected?['<strong>'+selected+'</strong>','<p>'+s.pads.filter(p=>p[0].split('.')[0]===selected).length+' 个焊盘 · 网络 '+[...new Set(s.pads.filter(p=>p[0].split('.')[0]===selected).map(p=>p[1]).filter(Boolean))].join(' / ')+'</p>']
    :net?['<strong>'+net+'</strong>','<p>'+s.pads.filter(p=>p[1]===net).length+' 个焊盘 · '+s.lines.filter(l=>l[0]===net&&l[1]<=4).length+' 段走线 · '+s.vias.filter(v=>v[0]===net).length+' 个过孔</p>']
    :['<strong>原生坐标布线 · 矢量交互</strong><p>CASE '+safe(t.key)+' · '+safe(t.title)+' · '+refs.length+' 个位号 / '+s.lines.filter(l=>l[1]<=4).length+' 段走线 / '+s.vias.length+' 个过孔</p>'];
  const links=[...$('files').querySelectorAll('a')].map(a=>'<a target="_blank" rel="noopener" href="'+a.getAttribute('href')+'">'+a.textContent+'</a>').join(' · ');
  d.innerHTML='<div class="mini">'+info[0]+info[1]+'</div>'+
    '<p>点选下方器位号或画布焊盘高亮定位；顶部网络下拉可按网名高亮。未提供 F 的邻件净距与 C 编号逐项对照，不伪造通过。</p>'+
    '<input type="search" id="query" placeholder="搜位号" aria-label="查找位号"><div id="parts"></div>'+
    '<h2>同案例真实证据入口</h2><p class="source">'+links+'</p>';
  const render=()=>{
    $('parts').innerHTML=refs.filter(r=>r.toLowerCase().includes($('query').value.toLowerCase())).map(r=>'<button data-part="'+r+'" class="part '+(selected===r?'active':'')+'"><b>'+r+'</b>'+s.pads.filter(p=>p[0].split('.')[0]===r).length+' 焊盘</button>').join('')||'<p>未找到匹配位号</p>';
    $('parts').querySelectorAll('button').forEach(b=>b.onclick=()=>choosePart(b.dataset.part))
  };
  $('query').oninput=render;render();
}
function showPanel(next){
  exitCompare()
  if((pattern&&next!=='pre')||(branch&&next!=='loops')){
    branch=pattern=selected=''
    if(mode==='map'){reset();if(current.scene)draw();else showMapFrame()}
  }
  panel=next
  const f=current.key==='F', c=current.checks, d=$('detail')
  tabset('panels',[['gate','门禁'],['pre','投板前'],['loops','去耦'],['stage','分项'],['bom','器件'],['simulate','体验'],...(f?[]:[['compare','基线对比']])],panel,showPanel)
  d.scrollTop=0
  if(panel==='pre')return f?preflightPanel(d):legacyPanel(d,'pre')
  if(panel==='loops')return f?loopPanel(d):legacyPanel(d,'loops')
  if(panel==='gate'){
    const ok=Object.values(c).filter(x=>x.status==='ok').length
    const info={routing:c.routing.modules?.join(' / '),pin_roles:'按符号脚名及指定端点检查，命名脚 '+c.pin_roles.named_pins+' 个。',pin_parity:'原理图与 PCB 有网脚一致，另有 '+c.pin_parity.unassigned_schematic_pins+' 个未分配网络的脚。',reopened:'原理图警告 '+c.reopened.schematic_warnings?.length+' 条，泪滴 '+c.reopened.teardrops+' 个。'+c.reopened.tool,track_classes:c.track_classes.checked?.map(x=>x.class+' · '+x.nets.join(', ')).join(' / ')||'档案没有指定网络类。',gif:'原理图 '+c.gif.SCH+' 帧，PCB '+c.gif.PCB+' 帧。逐帧核验文件摘要。',rule_gate:'规则文档检查仅覆盖归档版本。',layout:'独立布线前快照，11 项检查。',final:'26 项设计审查，含不适用项说明。',engineering:'40 个装配对象，67 个电源及地端点，7 个旁路，117 个有网焊盘。'}
    if(f){
      const e=c.engineering
      info.engineering=e.bom_parts+' 个物料位号，'+e.wire_groups+' 组网名，'+e.assembly_objects+' 个装配对象，'+e.power_pins+' 个电源地端点，'+e.loops+' 条去耦支路，'+e.physical_paths+' 个有网焊盘。'
      info.layout='独立布线前快照，'+e.layout_checks+' 项检查。'
      info.final=e.final_checks+' 项设计审查，含不适用项说明。'
    }
    const gateNote=f?safe(current.live.tool)+' · '+current.live.pins+' 脚一致<br>CLI 副本复查 '+current.live.utc.slice(0,16).replace('T',' ')+' UTC'
      :'历史快照 · '+Object.keys(c).length+' 组门禁（不含 F 的「工程证据链」组）<br>CLI 副本复查：未提供 · 生产放行：未授权'
    d.innerHTML='<div class="mini"><strong>'+ok+' / '+Object.keys(c).length+' 组通过</strong><p>'+gateNote+'</p></div>'+
    Object.entries(c).map(([k,x])=>entry(titles[k]||k,x.status,[...(x.errors||[]),...(x.review||[]),...(x.issues||[]),x.reason].filter(Boolean).join(' · ')||info[k]||'见工程证据')).join('')
    if(current.state==='failed')d.querySelectorAll('details')[1].open=true
  }else if(panel==='simulate'){
    if(!f)return legacyPanel(d,'simulate')
    d.innerHTML='<h2>温度指示 · 理想模型</h2><p>拖动温度，按 UP 或 DOWN 改变阈值。按 10 kΩ NTC、B = 3380 K 和 12 位 ADC 计算。</p>'+
      '<div class="mini"><strong id="lamp"></strong><p id="sample"></p></div>'+
      '<select aria-label="传感器状态" id="sensor"><option value="normal">RT1 正常</option><option value="open">模拟 RT1 开路</option><option value="short">模拟 RT1 短路</option></select>'+
      '<label for="temperature">温度 <b id="degree"></b></label><input type="range" min="0" max="50" value="25" id="temperature">'+
      '<div class="controls"><button id="down">− DOWN</button><span class="push" id="setpoint"></span><button id="up">UP ＋</button></div>'+
      '<code id="uart"></code><p>±1 °C 内亮绿灯，偏冷蓝、偏热红。ADC 小于 16 或大于 4079 时红蓝同亮，串口输出 FAULT。</p><p>串口文本为计算预览。未连接实板，未计入阻值公差、板温及亮度。</p>'
    let limit=25
    const simulate=()=>{
      const t=Number($('temperature').value),ratio=Math.exp(3380*(1/(273.15+t)-1/298.15))
      const state=$('sensor').value
      const adc=state==='open'?4095:state==='short'?0:Math.round(4095*ratio/(1+ratio))
      const fault=adc<16||adc>4079
      $('temperature').disabled=fault
      $('uart').textContent='ADC='+adc+' T='+(fault?'FAULT':t)+' SET='+limit
      const diff=t-limit, color=fault?'#aa267d':diff>1?'#c24126':diff<-1?'#2366cd':'#097650'
      $('lamp').style.color=color
      $('lamp').textContent='●  LED1  ·  '+(diff>1?'红灯   偏热':diff<-1?'蓝灯   偏冷':'绿灯   在范围内')
      if(fault)$('lamp').textContent='●  LED1  ·  红蓝同亮  FAULT'
      $('degree').textContent=fault?'不可用':t+' °C'
      $('setpoint').textContent=limit+' °C'
      $('sample').textContent='RT1  '+(fault?(adc?'开路':'短路'):(ratio*10).toFixed(2)+' kΩ')+'   ·   PA0  '+(fault?adc?3.3:0:3.3*ratio/(1+ratio)).toFixed(3)+' V   ·   ADC  '+adc
    }
    $('sensor').onchange=simulate
    $('temperature').oninput=simulate
    $('down').onclick=()=>{limit=Math.max(0,limit-1);simulate()}
    $('up').onclick=()=>{limit=Math.min(50,limit+1);simulate()}
    simulate()
  }else if(panel==='stage'){
    if(!f)return legacyPanel(d,'stage')
    d.innerHTML='<select aria-label="检查阶段" id="stage"><option value="final">终检 · '+c.engineering.final_checks+' 项</option><option value="layout">布局 · '+c.engineering.layout_checks+' 项</option></select><div id="checks"></div>'
    const render=()=>$('checks').innerHTML=Object.entries(current.stages[$('stage').value]).map(([n,v])=>entry(n,v.status,v.rationale)).join('')
    $('stage').onchange=render;render()
  }else if(panel==='bom'){
    if(!f)return legacyPartsPanel(d)
    const item=current.bom[selected], m=current.measure[selected]
    d.innerHTML=(item?'<div class="mini"><strong>'+selected+'　'+safe(item.value)+'</strong><p>'+safe(item.part)+' · '+item.lcsc+'<br>与 '+m.neighbor+' 净距 '+m.tool_gap_mm+' mm<br>'+safe([...new Set(current.scene.pads.filter(p=>p[0].split('.')[0]===selected).map(p=>p[1]).filter(Boolean))].join(' / '))+'</p></div>':'')+
      '<input type="search" id="query" placeholder="搜位号、型号、容值" aria-label="查找器件"><div id="parts"></div>'
    const render=()=>{
      $('parts').innerHTML=Object.entries(current.bom).filter(([k,v])=>(k+' '+v.part+' '+v.value+' '+v.lcsc).toLowerCase().includes($('query').value.toLowerCase())).map(([k,v])=>'<button data-part="'+k+'" class="part '+(selected===k?'active':'')+'"><b>'+k+'</b>'+safe(v.value)+'<span>'+v.lcsc+'</span></button>').join('')||'<p>未找到匹配器件</p>'
      $('parts').querySelectorAll('button').forEach(b=>b.onclick=()=>choosePart(b.dataset.part))
    }
    $('query').oninput=render;render()
  }else{
    const a=current.comparison
    d.innerHTML='<h2>WorkBuddy 与复现版</h2><p>同一工具读取的保存快照。线长为各层铜线段总长，不含铺铜与孔壁。</p><table><tr><th>指标</th><th>WorkBuddy</th><th>复现版</th></tr>'+
    Object.entries({layers:'板层',components:'器件',nets:'网络',lines:'线段',vias:'过孔',tears:'泪滴',length_mm:'线长 mm'}).map(([k,n])=>'<tr><td>'+n+'</td><td>'+a.workbuddy[k]+'</td><td>'+a.codex[k]+'</td></tr>').join('')+'</table>'
  }
}
function renderReviewSummary(){
  const target=$('reviewSummary'), checks=Object.values(current.checks);
  const passed=checks.filter(x=>['ok','pass'].includes(x.status)).length;
  const failed=checks.filter(x=>['failed','blocked'].includes(x.status)).length;
  target.replaceChildren();
  for(const [label,value] of [['证据组通过',passed+' / '+checks.length],['错误或阻断',String(failed)],['其余待核或其他',String(checks.length-passed-failed)],['生产放行','未授权']]){
    const item=document.createElement('div');const small=document.createElement('span');small.textContent=label;
    const strong=document.createElement('strong');strong.textContent=value;item.append(small,strong);target.append(item);
  }
}
$('presentation').onclick=()=>{
  const enabled=document.body.classList.toggle('presentation');
  if(enabled){setViewLock(true);pause();}
  $('presentation').setAttribute('aria-pressed',String(enabled));
  $('presentation').textContent=enabled?'退出演示':'演示模式';
};
$('exportReview').onclick=()=>{
  const data={title:current.title,case:current.key,revision:current.preflight?.revision||current.rev||null,digest:current.digest,state:current.state,production_release:'未授权（评审快照，不构成生产放行）',checks:current.checks,preflight:current.preflight?.issues||[],exported_at:new Date().toISOString()};
  const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const link=document.createElement('a');link.href=url;link.download='BoardCraft-review-'+current.key+'.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&document.body.classList.contains('presentation'))$('presentation').click();});
function setViewLock(locked){
  viewLocked=locked;dragging=null;reset();
  document.body.classList.toggle('view-locked',locked);
  $('lockView').setAttribute('aria-pressed',String(locked));
  $('lockView').textContent=locked?'视图已锁定':'自由视图';
  $('viewHint').textContent=locked?'固定视图 · 解锁后可缩放':'自由视图 · 滚轮缩放 / 拖动';
  for(const id of ['plus','minus'])$(id).disabled=locked;
}
$('lockView').onclick=()=>setViewLock(!viewLocked);
function filterReview(){
  const filter=$('reviewFilter').value;
  const entries=$('detail').querySelectorAll('details');
  for(const item of entries){
    const pill=item.querySelector('.pill');
    if(!pill)continue;
    const attention=pill.classList.contains('warn')||pill.classList.contains('bad');
    item.hidden=filter==='attention'?!attention:filter==='pass'?attention:false;
  }
}
$('reviewFilter').onchange=filterReview;
new MutationObserver(filterReview).observe($('detail'),{childList:true,subtree:true});
setViewLock(true);
const TOUR=[
  {label:'① D 例错网',desc:'PCB DRC 0 错误、0 飞线，仍检出 U6.7（VSS/VSSA 地脚）错接 +3V3；右侧「门禁」自动展开逐脚网表证据。',hash:'#case-4',run:()=>{selectCase(4);showPanel('gate')}},
  {label:'② R1/R2 焊盘对照',desc:'同一工程修订前后对照厂家推荐图：24/24 目标焊盘匹配，未覆盖器件如实标注，插合与装配仍待核。',hash:'#compare',run:()=>{selectCase(0,'R2');compareRevisions()}},
  {label:'③ 去耦铜路追踪',desc:'选择电源支路，从供电脚追到回地孔并叠加原生铜线；仅验证铜路连通性，不冒充回路电感或实测。',hash:'#case-0',run:()=>{selectCase(0,'R2');showPanel('loops')}},
  {label:'④ 故障实验室',desc:'注入 / 恢复 6 类真实故障场景并导出 JSON 记录，在新页打开。',href:'lab.html'}
];
let tourStep=0;
function tourGo(i){
  tourStep=Math.max(0,Math.min(TOUR.length-1,i))
  const s=TOUR[tourStep]
  $('tourSteps').replaceChildren(...TOUR.map((t,k)=>{
    const b=document.createElement('button')
    b.textContent=t.label
    b.className=k===tourStep?'active':''
    b.setAttribute('aria-pressed',String(k===tourStep))
    b.onclick=()=>tourGo(k)
    return b
  }))
  $('tourDesc').textContent=s.desc
  $('tourPos').textContent=(tourStep+1)+' / '+TOUR.length
  $('tourPrev').disabled=tourStep===0
  $('tourNext').textContent=tourStep===TOUR.length-1?'进入实验室 ↗':'下一步 →'
  if(s.href)return
  history.replaceState(null,'',s.hash)
  s.run()
}
function tourToggle(on){
  $('tourBar').hidden=!on
  $('tourBtn').setAttribute('aria-pressed',String(on))
  $('tourBtn').textContent=on?'退出导览':'3 分钟导览'
  if(on)tourGo(0)
}
$('tourBtn').onclick=()=>tourToggle($('tourBar').hidden)
$('tourClose').onclick=()=>tourToggle(false)
$('tourPrev').onclick=()=>tourGo(tourStep-1)
$('tourNext').onclick=()=>{if(tourStep===TOUR.length-1)location.href=TOUR[tourStep].href;else tourGo(tourStep+1)}
function loadHash(){
  const i=Number(location.hash.split('-')[1])
  selectCase(Number.isInteger(i)&&CASES[i]?i:0,location.hash==='#r1'?'R1':'R2')
  if(location.hash==='#compare')compareRevisions()
}
window.onhashchange=loadHash
loadHash()
// 首屏检查链路：数据由 tools/build_review_flow.py 从 profiles/rule_check_map.json 派生
const FLOW=window.BOARDCRAFT_FLOW
if(FLOW){
  const md=s=>String(s||'').replace(/\*\*/g,'')
  const tags=obj=>Object.entries(obj).map(([k,v])=>'<i>'+safe(k)+' '+v+'</i>').join('')
  const link=(label,href,alt)=>'<a class="'+(alt?'alt':'')+'" target="_blank" rel="noopener" href="'+href+'">'+label+' ↗</a>'
  const flowJump=(i,panel)=>{history.replaceState(null,'','#case-'+i);selectCase(i);if(panel)showPanel(panel)}
  const m=FLOW.mode_dist,s=FLOW.sources
  const FLOW_NODES=[
    {id:'route',k:'① 任务路由 · 规则映射',v:FLOW.total_rules+' 条规则',sub:'目录 '+s.catalog+' + 考证 '+s.cert+' + 补充 '+s.supplemental.length+' · 未知项单列'},
    {id:'mech',k:'② 机械判据',v:FLOW.mechanical_count+' 条机械',sub:'offline '+(m.offline||0)+' · live '+(m.live||0)+' · evidence '+(m.evidence||0)+' · manual '+(m.manual||0)},
    {id:'block',k:'③ 证据阻断',v:'blocked / needs_review',sub:'DRC 0 ≠ 合格 · production_release=false'},
    {id:'verify',k:'④ 可点击验证',v:'7 案例 / 6 场景',sub:'真实证据回放 · 注入-定位-恢复'}
  ]
  const flowTrack=$('flowTrack'),flowDetail=$('flowDetail')
  FLOW_NODES.forEach((n,i)=>{
    if(i){const a=document.createElement('span');a.className='flow-arrow';a.textContent='→';a.setAttribute('aria-hidden','true');flowTrack.append(a)}
    const b=document.createElement('button')
    b.className='flow-node';b.dataset.flow=n.id
    b.innerHTML='<span class="fn-k">'+safe(n.k)+'</span><span class="fn-v">'+safe(n.v)+'</span><span class="fn-s">'+safe(n.sub)+'</span>'
    b.onclick=()=>flowShow(n.id)
    flowTrack.append(b)
  })
  function flowShow(id){
    for(const b of flowTrack.querySelectorAll('.flow-node'))b.classList.toggle('active',b.dataset.flow===id)
    flowDetail.hidden=false
    let html='',actions=''
    if(id==='route'){
      html='<h3>① 任务路由 · '+FLOW.total_rules+' 条声明式规则映射</h3><div class="fd-grid">'+
        '<div class="fd-box"><b>规则来源</b><div class="fd-kv"><i>catalog '+s.catalog+'</i><i>cert '+s.cert+'</i><i>补充 '+s.supplemental.map(safe).join('、')+'</i></div>'+
        '<div class="fd-sha">catalog SHA-256 '+safe(s.catalog_sha256)+'</div><div class="fd-sha">cert SHA-256 '+safe(s.cert_sha256)+'</div></div>'+
        '<div class="fd-box"><b>判定模式</b><div class="fd-kv">'+tags(m)+'</div></div>'+
        '<div class="fd-box"><b>规则前缀</b><div class="fd-kv">'+tags(FLOW.prefix_dist)+'</div></div>'+
        '<div class="fd-box"><b>模块分布（'+Object.keys(FLOW.module_dist).length+' 类）</b><div class="fd-kv">'+tags(FLOW.module_dist)+'</div></div></div>'+
        '<p>按任务路由分类，未知项单列；'+(m.manual||0)+' 条 manual 规则需人工/专项证据，不由离线门禁冒充通过。</p>'
      actions=link('查看规则映射 JSON','../profiles/rule_check_map.json')+
        '<button class="alt" data-jump="4">直达 D 例门禁证据 →</button>'
    }else if(id==='mech'){
      html='<h3>② '+FLOW.mechanical_count+' 条机械判据（含 checker 与模式）</h3><table><tr><th>规则 ID</th><th>模式</th><th>checker</th><th>说明</th></tr>'+
        FLOW.mechanical.map(x=>'<tr><td>'+safe(x.id)+'</td><td>'+safe(x.mode)+'</td><td>'+safe(x.checker)+'</td><td>'+safe(md(x.title)||'见 checker 实现')+'</td></tr>').join('')+'</table>'+
        '<p>仅上述 9 条有机械判据；其余 '+(FLOW.total_rules-FLOW.mechanical_count)+' 条按人工或专项证据处理，不写「自动通过」。</p>'
      actions=link('查看统一检查入口','../tools/boardcraft.py')+
        link('查看能力状态','../docs/能力边界与功能状态.md',true)+
        '<button class="alt" data-jump="4">实测 D 例错网 →</button>'
    }else if(id==='block'){
      const d=CASES[4].checks,err=(d.pin_roles.errors||[])[0]||''
      html='<h3>③ 证据阻断：为什么 DRC 0 仍不能放行</h3><table><tr><th>D 例真实检查项</th><th>归档证据</th></tr>'+
        [['重开与 DRC','pcb_drc='+d.reopened.pcb_drc+'，ratlines='+d.reopened.ratlines],
         ['引脚功能',d.pin_roles.status+' · '+err],
         ['布线前审查',d.layout.status+' · '+d.layout.reason],
         ['最终审查',d.final.status+' · '+d.final.issue_count+' 项未关闭']]
        .map(([k,v])=>'<tr><td>'+safe(k)+'</td><td>'+safe(v)+'</td></tr>').join('')+'</table>'+
        '<ul><li>缺阶段证据、过期 SHA 或规则门禁缺项 → <code>blocked</code> / <code>needs_review</code>；</li>'+
        '<li>DRC 零错误只说明设计规则无报错，不等于网表功能正确；</li>'+
        '<li><code>production_release</code> 恒为 <code>false</code>，不含投板实物测试或制造放行。</li></ul>'
      actions='<button data-jump="4">直达 D 例门禁证据 →</button>'+link('打开故障实验室','lab.html',true)
    }else{
      html='<h3>④ 可点击验证：全部指向离线真实证据</h3><div class="fd-grid">'+
        '<div class="fd-box"><b>评审案例</b><div class="fd-kv"><i>'+CASES.length+' 个案例</i><i>3 种视图模式</i><i>D / D′ 正反例</i></div></div>'+
        '<div class="fd-box"><b>故障实验室</b><div class="fd-kv"><i>6 场景</i><i>18 状态</i><i>注入-定位-恢复</i></div></div></div>'+
        '<p>页面不连接 EDA、不上传文件；修改工程后需重新检查并重建索引。</p>'
      actions='<button id="flowRunTour">启动评委 3 分钟导览 →</button>'+link('打开故障实验室','lab.html',true)+link('评审指南','../docs/评审指南.md',true)
    }
    flowDetail.innerHTML=html+'<div class="flow-actions">'+actions+'</div>'
    for(const b of flowDetail.querySelectorAll('[data-jump]'))b.onclick=()=>flowJump(Number(b.dataset.jump),'gate')
    const t=$('flowRunTour');if(t)t.onclick=()=>tourToggle(true)
  }
  $('flowToggle').onclick=()=>{
    const hidden=flowTrack.hidden
    flowTrack.hidden=!hidden
    if(!hidden)flowDetail.hidden=true
    $('flowToggle').textContent=hidden?'收起链路图':'展开链路图'
    $('flowToggle').setAttribute('aria-expanded',String(hidden))
  }
}
