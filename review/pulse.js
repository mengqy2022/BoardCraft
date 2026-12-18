'use strict'
// Project one manufacturer's drawing onto the same local datum as the native footprint.
function drawingOverlay(ref){
  const pattern=current.preflight.patterns_mm[ref]
  const target=Object.fromEntries(pattern.rows.map(row=>[row.key,row.target]))
  const pads=current.scene.pads.filter(p=>p[0].startsWith(ref+'.'))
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
      detail='<table><thead><tr><th>尺寸 mm</th><th>R1</th><th>推荐</th><th>差值</th></tr></thead><tbody>'+
        fp.rows.map(row=>'<tr class="'+(row.outside?'outside':'')+'"><td>'+safe(row.label)+'</td><td>'+metric(row.actual)+'</td><td>'+metric(row.target)+'</td><td>'+(row.delta>0?'+':'')+metric(row.delta)+'</td></tr>').join('')+'</tbody></table>'+
        (fp.edge_mm?'<p>橙色行超出图示 ±0.05 mm。下排槽心至板边 '+fp.edge_mm+' mm，图示基线的含义待核。</p>':'<p>按焊盘阵列中心对齐，差值为 R1 减去推荐尺寸。</p>')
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
