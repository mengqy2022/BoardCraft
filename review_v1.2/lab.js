'use strict'
const byId=id=>document.getElementById(id)
const cases={
  pin:['电源错网','U2.47  /  VSS_3','两张图一致，地脚就接对了吗？','接入网络','引脚连接示意',
       '先按芯片引脚定义将 U2.47 接回 GND，同步两张图，再检查整板电源域。','intent.json'],
  cap:['去耦移位','C7.1  →  U2.48','移动 C7，观察电源变宽点','向左平移','原走线保持不动',
       '保持 C7 靠近 VDD_3，让 20 mil 供电在真实焊盘处分出 10 mil 短线。移位后重新检查供电及回地。','evidence/copper.json'],
  pads:['同网相碰','C10.1  /  C14.1','同为 3V3 的焊盘能相碰吗？','C14 下移','同网独立焊盘',
       '将 C14 移回，独立焊盘之间用合规铜线或铜皮连接。另查焊接和返修空间。','evidence/geometry.json'],
  usb:['封装回退','USB1  /  C283540','换回旧 USB-C 封装','局部封装','虚线为推荐轮廓',
       '按实际采购型号核对端子和槽孔，保留修订封装。插合深度与加工公差仍需独立确认。','evidence/patterns.json'],
  via:['移除地孔','C7.2  →  U2.47','移除 C7 的就近回地孔','C7 地孔','顶层连线与过孔',
       '恢复 C7.2 旁的 24/12 mil 接地孔，重铺后复查两端是否接到同一片底层地铜。','evidence/copper.json'],
  width:['电源降宽','3V3  /  C7.1 → U2.48','缩窄 MCU 供电支路','整段线宽','局部受限段',
       '在此受限区按整个节点间线段恢复 10 mil，离开受限区优先 20 mil。电流、压降和温升另核。','evidence/native-rules.json']
}
const order=Object.keys(cases)
const lab=window.PULSE_LAB, r2=window.CASES?.[0]?.r2, cfg=lab?.config
const ok='#63dbc2', hot='#ff967a', ink='#0b272e', dim='#7c9ea4', white='#ebfffb'
let key='pin'
const done=new Set(), hit=new Set(), history=[]
const center=([x,y,u,v])=>[(x+u)/2,(y+v)/2]
const num=v=>Number(v.toFixed(4))
const label=(id,v)=>id==='via'?(v?'保留':'移除'):typeof v==='number'?v+' mil':v
const assert=(v,msg)=>{if(!v)throw Error(msg)}
function test(id,row){
  const v=row.value, p=cfg.pads
  let code='', reason, title, values
  if(id==='pin'){
    if(v!==cfg.expected)code='EXPECTED_NET'
    title=code?'VSS_3 接到了正电源':'地脚与设计约束一致'
    reason='模拟原理图和 PCB 同时改网，逐脚一致性仍通过。'+(code?'独立的引脚约束检出了供电错误，禁止上电。':'U2.47 应接地。')
    values=[['原理图 / PCB',v+' / '+v],['芯片引脚',cfg.name],['设计要求',cfg.expected]]
  }else if(id==='cap'){
    const [x,y,u,w]=p['C7.1'], [a,b]=center(p['U2.48']), [cx,cy]=cfg.node
    const mm=num(Math.hypot(a-((x+u)/2-v),b-(y+w)/2)*.0254)
    if(cx<x-v||cx>u-v||cy<y||cy>w)code='WIDTH_NODE'
    assert(mm===row.mm,'去耦距离不一致')
    title=code?'变宽点已离开焊盘':'变宽点位于 C7.1 上'
    reason=code?'仅移动 C7，保留原铜线。原 20→10 mil 变宽处失去焊盘支撑，供电支路需重查。':'检查真实节点是否支撑线宽变化。中心距只作参考，不设通用距离上限。'
    values=[['两焊盘中心距',mm+' mm'],['变宽点坐标',cfg.node.join(', ')+' mil'],['变宽点在焊盘内',code?'否':'是']]
  }else if(id==='pads'){
    const a=p['C10.1'], b=p['C14.1']
    const gap=num(b[1]-v-a[3])
    if(gap<=0 && Math.max(a[0],b[0])<=Math.min(a[2],b[2]))code='PAD_CONTACT'
    assert(gap===row.gap,'焊盘间隙不一致')
    title=gap<0?'两个独立焊盘重叠':gap===0?'焊盘边缘刚好相接':'独立焊盘保持分离'
    reason='同网也要保留独立焊盘边界。此处仅检查两块 3V3 焊盘是否接触，其他装配间隙另查。'
    values=[['网络','3V3 / 3V3'],['下移距离',label(id,v)],[gap<0?'重叠深度':'边缘间距',Math.abs(gap)+' mil']]
  }else if(id==='usb'){
    assert(row.pads.length===cfg.target.length,'USB 焊盘缺失')
    const n=row.pads.filter((p,i)=>Object.entries(cfg.target[i]).some(([k,x])=>!Number.isFinite(p[k])||Math.abs(p[k]-x)>.001)).length
    assert(n===row.count,'图纸差异数量不一致')
    if(n)code='DRAWING_DELTA'
    title=code?'标称尺寸偏离推荐图':'10 个焊盘标称几何匹配'
    reason='只替换 USB1 的局部焊盘集。按槽心对齐，比较位置、铜垫与孔尺寸。差异数量不等于制造缺陷数量。'
    values=[['存在差异',n+' / 10'],['端子长度 / 推荐',row.pads[0].h.toFixed(2)+' / 1.60 mm'],['槽宽 / 推荐',row.pads[6].drill_w.toFixed(2)+' / 0.50 mm']]
  }else if(id==='via'){
    const links=r2.loops['U2.48'].return_vias['C7.2'].filter(s=>v||s!==cfg.via)
    if(!links.length)code='LOCAL_RETURN'
    title=code?'C7 失去就近回地孔':'两端都有就近回地孔'
    reason=code?'移除唯一的局部回地孔。顶面地铜仍有连接，不能据此推断 GND 整网断路。':'两处接地孔连接同一片底层地铜。这里只验证连接拓扑，未求解电流分布。'
    values=[['C7.2 的局部地孔',links.length+' 个'],['U2.47 的局部地孔',r2.loops['U2.48'].return_vias['U2.47'].length+' 个'],['两孔共享底层地铜',code?'缺少一端':cfg.plane]]
  }else{
    if(v<cfg.minimum)code='POWER_MIN'
    title=code?'低于 PWR 最小线宽':'满足此处电源线宽要求'
    reason='C7.1 到 U2.48 由两段铜线组成。同步改变两段线宽，比较当前工程的电源网络类下限。'
    values=[['支路线宽',v+' mil'],['规则下限',cfg.minimum+' mil'],['优先线宽',cfg.default+' mil']]
  }
  assert(code===row.code,'浏览器计算与 Python 输出不一致')
  return {code,title,reason,values}
}
function diagram(id,row,changed){
  const v=row.value,p=cfg.pads,accent=changed?hot:ok
  let svg=''
  const path=(x,y,u,w,col,size=2,dash='')=>svg+=`<line x1="${x}" y1="${y}" x2="${u}" y2="${w}" stroke="${col}" stroke-width="${size}" stroke-linecap="round" stroke-dasharray="${dash}"/>`
  const rect=(x,y,w,h,c,r=4,border='none',dash='')=>svg+=`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${c}" stroke="${border}" stroke-width="2" stroke-dasharray="${dash}"/>`
  const text=(x,y,s,c=white,size=18)=>svg+=`<text x="${x}" y="${y}" text-anchor="middle" dominant-baseline="central" font-size="${size}" font-weight="600" fill="${c}">${s}</text>`
  if(id==='pin'){
    rect(242,80,236,138,'#163c43',15,dim)
    text(360,119,'STM32F103',white,25)
    rect(265,151,190,42,accent,6)
    text(360,172,'47  /  VSS_3',ink,21)
    for(const left of [true,false]){
      const x=left?110:610
      text(x,113,left?'原理图':'PCB',white,20)
      path(x,172,left?265:455,172,accent,6)
      rect(x-71,148,142,48,accent,24)
      text(x,172,v,ink,22)
    }
    path(360,194,360,246,dim,2,'5 5')
    text(360,268,'引脚约束  ·  GND',white,20)
  }else if(id==='usb'){
    const pad=(g,i,guide)=>{
      const k=48,x=360+g.x*k,y=165-g.y*k,w=g.w*k,h=g.h*k
      rect(x-w/2,y-h/2,w,h,guide?'none':accent,g.drill_w?w/2:0,guide?white:'none','5 4')
      if(g.drill_w)rect(x-g.drill_w*k/2,y-g.drill_h*k/2,g.drill_w*k,g.drill_h*k,guide?'none':ink,14,guide?white:'none','4 3')
      else if(!guide)text(x,y,i+1,ink,18)
    }
    row.pads.forEach((g,i)=>pad(g,i,false))
    cfg.target.forEach((g,i)=>pad(g,i,true))
    text(360,178,'USB1   /   '+v,white,20)
    text(360,216,'C283540',dim,16)
  }else if(id==='pads'){
    const y1=260,y2=y1-98*2+v*2, h=(p['C10.1'][3]-p['C10.1'][1])*2
    for(const [y,c,name] of [[y1,ok,'C10'],[y2,accent,'C14']]){
      rect(271,y-h/2,64,h,c,1)
      rect(381,y-h/2,64,h,c,1)
      text(303,y,'−',ink,23)
      text(413,y,'+',ink,23)
      text(206,y,name,c,19)
    }
    if(changed)rect(259,64-h/2-6,198,h+12,'none',4,dim,'7 5')
    path(450,y2+h/2,530,y2+h/2,white,1.5,'4 4')
    path(450,y1-h/2,530,y1-h/2,white,1.5,'4 4')
    path(520,y2+h/2,520,y1-h/2,white,2)
    text(606,(y2+y1)/2,Math.abs(num(row.gap))+' mil',white,19)
    if(row.gap<=0)for(const x of [271,381])rect(x,y1-h/2-1,64,Math.max(3,-row.gap*2),'#ff553b',0)
  }else{
    const shift=id==='cap'?v:0
    const k=id==='cap'?1.32:2.25, X=x=>360+(x-(id==='cap'?887:978))*k,Y=y=>160-(y-963)*k
    for(const [net,layer,x,y,u,w,width,ref] of r2.scene.lines){
      if(layer!==1)continue
      const route=cfg.lines.includes(ref), main=route||net==='GND'||net==='3V3'
      path(X(x),Y(y),X(u),Y(w),route&&id==='width'?accent:main?'#347c75':'#1b434b',k*(id==='width'&&route?v:width))
    }
    for(const name of ['C7.1','C7.2','U2.47','U2.48']){
      const [a,b,c,d]=p[name], moved=shift&&name.startsWith('C7')
      if(moved)rect(X(a),Y(d),(c-a)*k,(d-b)*k,'none',2,white,'4 4')
      rect(X(a-(moved?shift:0)),Y(d),(c-a)*k,(d-b)*k,moved?hot:ok,2)
    }
    for(const [,x,y,d,h,ref] of r2.scene.vias){
      if(ref!==cfg.via&&ref!==cfg.otherVia)continue
      const u=X(x),w=Y(y)
      if(id==='via'&&!v&&ref===cfg.via){
        rect(u-k*14,w-k*14,k*28,k*28,ink,k*14,hot,'5 5')
        path(u-12,w-12,u+12,w+12,hot,4);path(u-12,w+12,u+12,w-12,hot,4)
      }else{
        rect(u-k*d/2,w-k*d/2,k*d,k*d,ok,d*k/2)
        rect(u-k*h/2,w-k*h/2,k*h,k*h,ink,h*k/2)
      }
    }
    text(X(920-shift),Y(944),'C7',white,17)
    text(X(1023),Y(981.4),'47',ink,15)
    text(X(1023),Y(961.7),'48',ink,15)
    if(id==='cap'){
      const x=X(cfg.node[0]),y=Y(cfg.node[1])
      rect(x-8,y-8,16,16,ink,8,white)
      path(x,y+12,x,y+32,white)
      text(x,y+52,'20 → 10 mil',white,19)
      if(shift)path(X(920-shift)+34,Y(916)-26,x-10,Y(916)-26,hot,2,'5 5')
    }else if(id==='width'){
      text(377,228,v+' mil',accent,24)
      path(377,206,X(968),Y(962)+17,accent)
    }else text(126,55,v?'C7 地孔':'已移除',accent,19)
  }
  byId('graphic').innerHTML=`<svg viewBox="0 0 720 320" role="img" aria-label="${cases[id][2]}">${svg}</svg>`
}

function apply(n,record=true){
  try{
    const rows=lab.trials[key], row=rows[n], [name,place,headline,param,view,fix,source]=cases[key]
    const result=test(key,row), bad=!!result.code
    if(record){
      if(bad){hit.add(key);done.delete(key)}
      if(!n&&hit.has(key))done.add(key)
      history.push({scenario:key,input:row.value,code:result.code||'OK',metrics:result.values})
    }
    for(const [id,value] of Object.entries({place,headline,param,view,fix,
      state:bad?'检出差异　/　'+result.code:n?'局部检查通过':'R2 基准　/　局部检查通过',
      finding:result.title,reason:result.reason,raw:row.detail||'OK',
      method:'浏览器局部判据与 Python 检查结果一致。可在解压目录执行 python tools/pulse_lab.py --case '+key+' 复查该场景。',
      score:'已检出并恢复　'+done.size+' / 6',
      history:history.slice(-3).map(h=>cases[h.scenario][0]+' '+label(h.scenario,h.input)+' · '+(h.code==='OK'?'通过':'检出')).join('　→　')||'点击「注入故障」或选择参数开始。'}))
      byId(id).textContent=value
    byId('evidence').href=r2.base+source
    byId('reading').className=bad?'bad':''
    byId('reading').dataset.code=result.code||'OK'
    byId('meter').value=done.size
    byId('save').disabled=!history.length
    byId('inject').textContent=n===rows.length-1?'已注入':'注入故障'
    byId('inject').disabled=n===rows.length-1
    byId('restore').disabled=n===0
    byId('measures').replaceChildren(...result.values.map(([k,v])=>{
      const div=document.createElement('div'), b=document.createElement('b')
      b.textContent=v;div.append(k,b);return div
    }))
    byId('choices').querySelectorAll('button').forEach((b,i)=>b.setAttribute('aria-pressed',i===n))
    byId('scenarios').querySelectorAll('button').forEach((b,i)=>{
      b.querySelector('span').textContent=done.has(order[i])?'✓':'0'+(i+1)
      b.setAttribute('aria-pressed',key===order[i])
    })
    diagram(key,row,n!==0)
  }catch(e){block(e)}
}
function select(id){
  key=id
  byId('proof').open=false
  byId('choices').replaceChildren(...lab.trials[key].map((v,i)=>{
    const btn=document.createElement('button')
    btn.textContent=label(key,v.value)
    btn.onclick=()=>apply(i)
    return btn
  }))
  apply(0,false)
}
function block(e){
  byId('lab').hidden=true
  byId('error').hidden=false
  byId('error').textContent='无法核对实验数据，请重新解压或复验工程。'+e.message
}
function report(){
  return {project:r2.name,pcb_sha256:lab.baseline,restored:[...done],history,live_eda:false,production_release:false}
}
try{
  assert(lab&&r2&&lab.baseline===r2.digest&&lab.original===CASES[0].digest,'工程版本不匹配')
  assert(lab.live_eda===false&&lab.production_release===false,'证据状态异常')
  for(const id of order){
    const rows=lab.trials[id]
    assert(!rows[0].code&&rows[rows.length-1].code,'场景不完整')
    for(const row of rows)test(id,row)
    const button=document.createElement('button')
    button.append(document.createElement('span'),cases[id][0])
    button.onclick=()=>select(id)
    byId('scenarios').append(button)
  }
  byId('hash').textContent='R2  /  SHA-256  '+lab.baseline.slice(0,16)+'…'
  byId('inject').onclick=()=>apply(lab.trials[key].length-1)
  byId('restore').onclick=()=>apply(0)
  byId('next').onclick=()=>select(order[(order.indexOf(key)+1)%order.length])
  byId('save').onclick=()=>{
    const link=document.createElement('a')
    link.href=URL.createObjectURL(new Blob([JSON.stringify(report(),null,2)],{type:'application/json'}))
    link.download='Pulse-R2-lab.json'
    link.click()
    setTimeout(()=>URL.revokeObjectURL(link.href),1000)
  }
  byId('error').hidden=true
  byId('lab').hidden=false
  select(order.includes(location.hash.slice(1))?location.hash.slice(1):'pin')
}catch(e){block(e)}
