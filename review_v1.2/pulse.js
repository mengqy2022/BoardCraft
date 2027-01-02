'use strict'
// Project one manufacturer's drawing onto the same local datum as the native footprint.
function drawingOverlay(ref,board=current){
  const pattern=board.preflight.patterns_mm[ref]
  const target=Object.fromEntries(pattern.rows.map(row=>[row.key,row.target]))
  const pads=board.scene.pads.filter(p=>p[0].startsWith(ref+'.'))
  const [,,x,y,angle]=pads[0], unit=.0254
  let out='<g data-drawing="'+ref+'" pointer-events="none" transform="translate('+x+' '+y+') rotate('+angle+') scale('+(1/unit)+')" fill="none">'
  function rect(cx,cy,w,h,oval=false){
    const shape='<rect x="'+(cx-w/2)+'" y="'+(cy-h/2)+'" width="'+w+'" height="'+h+'" rx="'+(oval?w/2:0)+'"'
    out+=shape+' stroke="#202832" stroke-width=".065"/>'+shape+' stroke="#fff" stroke-dasharray=".14 .07" stroke-width=".047"/>'
  }
  if(pattern.source==='usb'){
    const slots=pads.filter(p=>p[0]==='USB1.0').map(p=>p[6]*unit)
    const mid=(Math.min(...slots)+Math.max(...slots))/2
    for(const sx of [-1,1]){
      for(const sy of [-1,1]){
        const u=sx*target.pitch_x/2, v=mid+sy*target.pitch_y/2
        rect(u,v,target.w,target.h,true)
        rect(u,v,target.slot_w,target.slot_h,true)
      }
      for(const n of ['GND','VBUS','CC'])
        rect(sx*target[n+'_pitch']/2,mid+target.pitch_y/2+target.offset-target.length/2,target[n],target.length)
    }
  }else{
    for(const sx of [-1,1])for(const sy of pattern.source==='rgb'?[-1,0,1]:[-.5,.5])
      rect(sx*target.pitch_x/2,sy*target.pitch_y,target.width,target.height)
  }
  return out+'</g>'
}

function focusMap(ref, pin=''){
  selected=ref
  net=''
  branch=pin
  pattern=!pin&&current.preflight.patterns_mm[ref]?ref:''
  switchMode('map')
  const [a,b,c,d]=current.measure[ref].box_mil
  let x=(a+c)/2, y=(b+d)/2
  if(pin){
    const [,,px,py,angle,u,v]=current.scene.pads.find(p=>p[0]===pin)
    const t=angle*Math.PI/180
    x=(x+px+u*Math.cos(t)-v*Math.sin(t))/2
    y=(y+py+v*Math.cos(t)+u*Math.sin(t))/2
  }
  const matrix=$('sheet').querySelector('svg>g').getScreenCTM()
  const point=new DOMPoint(x,y).matrixTransform(matrix)
  const bounds=$('viewport').getBoundingClientRect()
  zoom=pin?5:pattern?3.5:4
  dx=(bounds.left+bounds.width/2-point.x)*zoom
  dy=(bounds.top+bounds.height/2-point.y)*zoom
  update()
}

function preflightPanel(d){
  const report=current.preflight
  let index=0, ref=''
  function render(){
    const item=report.issues[index], source=report.sources[item.source]
    if(!item.refs.includes(ref))ref=item.refs[0]
    const fp=report.patterns_mm[ref]
    let detail=''
    if(fp){
      const metric=x=>Number(x.toFixed(3)).toString()
      detail='<table><thead><tr><th>尺寸 mm</th><th>'+report.revision+'</th><th>推荐</th><th>差值</th></tr></thead><tbody>'+
        fp.rows.map(row=>'<tr class="'+(row.outside?'outside':'')+'"><td>'+safe(row.label)+'</td><td>'+metric(row.actual)+'</td><td>'+metric(row.target)+'</td><td>'+(row.delta>0?'+':'')+metric(row.delta)+'</td></tr>').join('')+'</tbody></table>'+
        (fp.edge_mm?'<p>图示公差为 ±0.05 mm。下排槽心至板边 '+fp.edge_mm+' mm，图示基线的含义待核。</p>':'<p>按焊盘阵列中心对齐，差值为 '+report.revision+' 减去推荐尺寸。</p>')
    }else{
      const cap=report.capacitors.find(c=>c.ref===ref)
      detail='<h2>'+safe(cap.part)+'</h2><p>标称 '+cap.nominal_uf+' µF，扣除 10% 负公差后为 '+cap.after_tolerance_uf+' µF。若单独承担 '+cap.budget_uf+' µF 预算，在 '+cap.rail_v+' V 下仍需保留约 '+cap.minimum_retention_pct+'%。</p><p>有效容量待查。保留率按扣除初始公差后的容量计算。</p>'
    }
    d.innerHTML='<div class="issues"></div><div class="mini"><div class="refs"></div><p>'+safe(item.action)+'</p></div>'+
      '<a class="source" target="_blank" rel="noopener" href="'+source.url+'#page='+source.page.split(' ')[0]+'">厂家资料 · 第 '+safe(source.page)+' 页 ↗</a>'+detail
    for(const [i,issue] of report.issues.entries()){
      const b=document.createElement('button')
      b.textContent=(i+1)+'　'+issue.title
      b.setAttribute('aria-pressed',i===index)
      b.onclick=()=>{index=i;render()}
      d.querySelector('.issues').append(b)
    }
    for(const r of item.refs){
      const b=document.createElement('button')
      b.textContent=r
      b.setAttribute('aria-pressed',r===ref)
      b.onclick=()=>{ref=r;render()}
      d.querySelector('.refs').append(b)
    }
    d.scrollTop=0
    focusMap(ref)
  }
  render()
}

function loopPanel(d){
  d.innerHTML='<h2>从电源脚追到回地孔</h2><p>选择支路查看焊盘与铜线。点击“适配”回到整板。</p><div id="branches"></div><div id="loopInfo"></div>'
  function show(pin){
    const route=current.loops[pin]
    const ids=route.supply
    const mm=current.scene.lines.filter(row=>ids.includes(row[7])).reduce((sum,[,,x,y,u,v])=>sum+Math.hypot(u-x,v-y)*.0254,0)
    tabset('branches',Object.entries(current.loops).map(([k,v])=>[k,v.cap+' → '+k]),pin,show)
    const ends=Object.keys(route.return_vias)
    $('loopInfo').innerHTML='<div class="mini"><strong>'+route.cap+' · '+safe(current.bom[route.cap].value)+'</strong><p>供电　'+ids[0]+' → '+pin+'<br>原生线段合计 '+mm.toFixed(2)+' mm<br>回地　'+ends.join(' 与 ')+' 各有接地过孔</p></div>'+
      '<p>过孔同接底层地铜 '+safe(route.ground_via_pair[1])+'。这里验证铜路连通性，回路电感、噪声和实际电流分布仍需分析或实测。</p>'
    focusMap(route.cap,pin)
  }
  show(branch||'U2.48')
}

function exitCompare(){
  $('comparison').hidden=true
  $('twins').replaceChildren()
  document.querySelector('.grid').hidden=false
}
function compareRevisions(){
  pause()
  const first=CASES[0], second=first.r2
  const report=second.preflight.pattern_audit
  const refs=['USB1','LED1','SW1','SW2']
  const included=Object.keys(report.checked).length
  $('versions').querySelectorAll('button').forEach((b,i)=>{
    b.classList.toggle('active',i===2)
    b.setAttribute('aria-pressed',i===2)
  })
  $('alert').hidden=false
  $('state').textContent='原理图与 PCB · 双版本 DRC 为零'
  $('rev').textContent='CASE F   /   R1 ↔ R2 · 55.88 × 45.72 mm'
  $('alert').querySelector('span').textContent='R2 焊盘标称几何已对齐。插合深度、亮度、装配与有效电容仍待核。'
  $('alert').querySelector('button').onclick=()=>{selectCase(0);showPanel('pre')}
  $('comparison').hidden=false
  document.querySelector('.grid').hidden=true
  $('leave').onclick=()=>selectCase(0)
  $('summary').innerHTML='<b>'+(report.pads-report.differences)+' / '+report.pads+' 焊盘匹配</b><span>3 种型号 · '+included+' 个位号</span><span>未覆盖 '+Object.keys(report.uncovered).length+' 个器件</span>'
  $('hash').textContent='R1 '+first.digest.slice(0,12)+'…　R2 '+second.digest.slice(0,12)+'…'
  $('files').innerHTML=[first,second].map(c=>['README.md',c.name+'/'+c.name+'.eprj3','evidence/project-gate.json','F_ALL.gif'].map((path,i)=>'<a target="_blank" rel="noopener" href="'+c.base+path+'">'+c.preflight.revision+' · '+['说明','原生工程','门禁','动图'][i]+'</a>').join('')).join('')+
    '<a href="'+second.base+'evidence/patterns.json" target="_blank" rel="noopener">R2 · 焊盘记录</a>'
  function render(ref){
    tabset('targets',refs.map(r=>[r,r]),ref,render)
    const a=first.preflight.patterns_mm[ref], b=second.preflight.patterns_mm[ref]
    const fp=report.checked[ref]
    const unit=.0254
    function image(c){
      const pads=c.scene.pads.filter(p=>p[0].startsWith(ref+'.'))
      const [,,x,y,angle]=pads[0]
      let copper=''
      for(const [pin,n,,,rot,u,v,ang,w,h,shape,d,e,axis,ox,oy] of pads){
        const id=pin.split('.')[1]
        copper+='<g transform="translate('+u+' '+v+') rotate('+ang+')"><title>'+safe(pin+' · '+n)+'</title>'+
          '<rect x="'+(ox-w/2)+'" y="'+(oy-h/2)+'" width="'+w+'" height="'+h+'" rx="'+(shape==='RECT'?0:Math.min(w,h)/2)+'" fill="'+(c===first?'#efb86a':'#64e0c3')+'"/>'
        if(d)copper+='<rect x="'+(-d/2)+'" y="'+(-e/2)+'" width="'+d+'" height="'+e+'" rx="'+Math.min(d,e)/2+'" transform="rotate('+axis+')" fill="#0c282d"/>'
        else copper+='<text fill="#0c3030" text-anchor="middle" dominant-baseline="central" font-size="12" transform="rotate('+(-rot)+') scale(1,-1)">'+id+'</text>'
        copper+='</g>'
      }
      const guide=$('guide').checked?drawingOverlay(ref,second):''
      const width=ref==='USB1'?435:ref==='LED1'?292:335
      const center=ref==='USB1'?-12:0
      return '<div class="twin"><strong>'+c.preflight.revision+'　'+(c===first?'原库封装':'修订封装')+'</strong>'+
        '<svg viewBox="'+[-width/2,center-133,width,266].join(' ')+'" role="img" aria-label="'+safe(ref+' '+c.preflight.revision+' 焊盘图')+'">'+
        '<g transform="scale(1,-1)"><path d="M-230 0H230 M0 -133V145" stroke="#427074" stroke-width=".8" stroke-dasharray="3 4"/>'+
        '<g transform="rotate('+angle+')">'+copper+'</g><g transform="translate('+(-x)+' '+(-y)+')">'+guide+'</g></g></svg></div>'
    }
    $('twins').innerHTML=image(first)+image(second)
    $('datum').textContent='同一比例 · PCB 顶视图 · '+(ref==='USB1'?'按外壳槽心对齐':'按阵列中心对齐')+'。虚线表示厂家推荐图，编号为焊盘号。'
    const source=second.preflight.sources[b.source]
    $('values').innerHTML='<h2>'+safe(fp.part)+'</h2><p>'+fp.code+' · '+fp.pads.length+' 个焊盘　<a href="'+source.url+'#page='+source.page.split(' ')[0]+'" target="_blank" rel="noopener">规格图 ↗</a></p>'+
      '<table><thead><tr><th>尺寸 mm</th><th>R1</th><th>R2</th><th>推荐</th></tr></thead><tbody>'+
      b.rows.map((v,i)=>'<tr><td>'+safe(v.label)+'</td><td class="'+(Math.abs(a.rows[i].delta)>.001?'old-dim':'')+'">'+a.rows[i].actual+'</td><td class="new-dim">'+v.actual+'</td><td>'+v.target+'</td></tr>').join('')+
      '</tbody></table><p>数值差异按标称尺寸比较。CAD 比对精度 0.001 mm，制造公差另按图纸确认。</p>'
    $('guide').onchange=()=>render(ref)
  }
  render('USB1')
}
