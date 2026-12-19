'use strict'
const el=id=>document.getElementById(id)
const safe=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const boards=window.TRANSFER?.cases
const filenames={A:'A_Button_LED',B:'B_STM32_MinSys'}
const titles={A:'5 V 按键指示灯',B:'STM32F103 最小系统'}
const issues={NO_CANDIDATE:'无匹配候选',NO_DIRECT_TRACE:'未找到同层直连',UNMAPPED_RETURN:'回地脚待确认',SHARED_CANDIDATE:'共享候选',TIED_CANDIDATES:'等距候选',NO_LOCAL_PAIR:'未找到局部地孔对'}
function svg(c,step){
  const outline=Object.entries(c.scene.pads),points=outline.flatMap(([,v])=>v)
  const xs=points.map(p=>p[0]),ys=points.map(p=>p[1])
  const scale=Math.min(419/(Math.max(...xs)-Math.min(...xs)),154/(Math.max(...ys)-Math.min(...ys)))
  const mid=a=>(Math.max(...a)+Math.min(...a))/2
  const x=v=>268+(v-mid(xs))*scale,y=v=>104-(v-mid(ys))*scale
  let drawing='<svg viewBox="0 0 536 208" role="img" aria-label="'+safe(c.rail)+' 顶层供电铜线">'
  for(const [id,[a,b,u,v]] of Object.entries(c.scene.traces)){
    const col=step.objects.includes(id)?'#ff906b':'#62dbbf'
    drawing+='<line stroke="'+col+'" stroke-width="'+step.width*scale+'" stroke-linecap="round" x1="'+x(a)+'" y1="'+y(b)+'" x2="'+x(u)+'" y2="'+y(v)+'"><title>'+safe(id)+'</title></line>'
  }
  for(const [pin,points] of outline){
    const u=x(mid(points.map(p=>p[0]))),v=y(mid(points.map(p=>p[1])))
    const side=scale<.6, dx=side?(u<305?-63:68):0,dy=side?0:-55
    drawing+='<polygon points="'+points.map(([a,b])=>x(a)+','+y(b)).join(' ')+'" fill="#f2bf6a"/>'
    drawing+='<text text-anchor="middle" font-size="16" fill="#fff" x="'+(u+dx)+'" y="'+(v+dy+5)+'">'+safe(pin)+'</text>'
  }
  return drawing+'</svg>'
}
function selectStep(i){
  el('steps').querySelectorAll('button').forEach((b,n)=>b.setAttribute('aria-pressed',i===n))
  for(const id of ['A','B']){
    const c=boards[id], s=c.steps[i]
    const rows=[['默认下限',c.track.top_mil[0]+' mil'],['回读线宽',s.width+' mil'],['DRC 错误',s.errors],['飞线',s.rat]]
    el(id).innerHTML='<div class="board-title"><strong><b class="tag">'+id+'</b>'+titles[id]+'</strong><span>'+safe(c.rail)+' · '+s.count+' 段</span></div>'+
      '<div class="canvas">'+svg(c,s)+'<div class="legend"><span>顶层铜线 · 局部放大</span><span>'+(s.errors?'橙色标出报错线段':'未检出 DRC 错误')+'</span></div></div>'+
      '<div class="kpis">'+rows.map(([name,value],j)=>'<div><span>'+name+'</span><b class="'+(j===2&&s.errors?'warn':'')+'">'+value+'</b></div>').join('')+'</div>'
  }
  const bad=boards.A.steps[i].width<TRANSFER.profile.minimum
  el('decision').parentElement.classList.toggle('flag',bad)
  el('decision').textContent=['基准 · 两条供电网络均使用 20 mil','达到 10 mil 下限，仍需说明整网降宽的理由','项目规则拦下两块板，EDA 只在 B 板报错','恢复 · 两块板均回到 20 mil'][i]
  el('explain').textContent=[
    '两份原生工程均为双层板。图中只显示所选网络的顶层焊盘和导线，两幅图按各自范围缩放。',
    '两份副本的 DRC 均为零。10 mil 仅供局部受限节点间使用，本次整网调整仅用于对照。',
    'A 的 8 mil 高于 5 mil 默认下限。B 的 8 mil 低于 10 mil 下限，5 条错误均定位到本轮修改的 5V 铜线。项目电源下限为 10 mil。',
    '恢复后重新读取每个图元，执行重铺、完整 DRC 和飞线检查。两份临时副本已关闭，原工程保持不变。'
  ][i]
}
function table(head,rows){
  return '<div class="table"><table><thead><tr>'+head.map(x=>'<th>'+safe(x)+'</th>').join('')+'</tr></thead><tbody>'+
    rows.map(row=>'<tr>'+row.map(x=>'<td>'+safe(x)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'
}
function tab(n){
  el('tabs').querySelectorAll('button').forEach((b,i)=>b.setAttribute('aria-pressed',i===n))
  const b=boards.B
  if(!n){
    el('detail').innerHTML=table(['工程','引脚 / 有网','同网焊盘对','最近间隙','相碰','原理图警告','布局 / 终检'],
      Object.entries(boards).map(([key,c])=>[key,c.pins+' / '+c.connected,c.same.count,c.same.minimum_mm+' mm',c.same.contact.length,c.live.warnings.length,'待补 / 待补']))+
      '<p>A 无 MCU，跳过去耦配对。B 的电源及地共 '+b.width.count+' 个线段，按历史记录核对 '+b.width.segments.length+' 个节点间分段，其中 '+b.width.segments.filter(s=>s.width===10).length+' 段为 10 mil。未重新求解载流与温升。</p>'+
      '<p class="attention">两板均缺独立的布局阶段验收。B 另有晶体脚名与三个单脚 USB 网络待核，保持暂缓投板。</p>'+
      Object.entries(boards).map(([key,c])=>'<details><summary>'+key+' · 证据和供电宽度</summary><p>'+safe(c.live.warnings.join(' · '))+'</p><code>'+safe(c.revision)+'\n'+safe(c.roles.review.join('\n'))+'</code>'+
      table(['网络','线宽 × 图元数','底层图元','低于下限'],c.width.rails.map(r=>[r.net,Object.entries(r.widths).map(([w,num])=>w+' mil × '+num).join('，')||'无独立线段',r.bottom,r.violations.length]))+
      '<a target="_blank" rel="noopener" href="../examples/'+filenames[key]+'/repro_codex/README.md">查看原始资料 ↗</a></details>').join('')
  }else if(n===1){
    el('detail').innerHTML=table(['供电脚','名称','100 nF 候选','中心距','同层铜线','回地脚','共底层地孔对','复核'],
      b.loops.rows.map(r=>[r.pin,r.name,r.candidate||'—',r.distance==null?'—':r.distance+' mm',r.supply.length?'找到':'未证实',r.ground||'待核',r.pairs.length?r.pairs.length:'未证实',r.issues.map(x=>issues[x]).join('，')||'局部路径已找到']))+
      '<p>候选按同层、同供电域和电源焊盘中心距筛选。共享候选不代表两脚都有独立去耦。只有两端经各自地孔接入同一底层地铜时才记录地孔对。</p>'+
      '<p class="attention">未自动配对的其他电源端点为 '+safe(b.loops.unmapped.join('、'))+'。实际去耦效果还需结合资料和测量。</p>'+
      '<details><summary>筛除项与铜路图元</summary><code>'+safe(JSON.stringify({excluded:b.loops.excluded,paths:b.loops.rows},null,2))+'</code></details>'
  }else{
    el('detail').innerHTML=table(['板卡','样本状态','正确检出','无目标故障','误报','漏报'],
      Object.entries(boards).map(([k,c])=>[k,c.samples.length,c.metrics.tp,c.metrics.tn,c.metrics.fp,c.metrics.fn]))+
      '<p>统计包含原值、人工变化和恢复值。这里仅对已知样本的指定规则计分。整网 10 mil 未低于下限，仍需人工判断降宽依据。未覆盖项不计入通过数。</p>'+
      '<p>线宽对照使用真实 EDA 临时副本。引脚错网、焊盘重叠与删除局部地孔使用内存模型。</p>'+
      Object.entries(boards).map(([key,c])=>'<details><summary>'+key+' · '+c.samples.length+' 个输入与预期</summary>'+table(['检查项','输入','预期检出','实际检出'],c.samples.map(s=>[s.kind,s.label,s.expected?'是':'否',s.observed?'是':'否']))+'</details>').join('')
  }
}
try{
  for(const id of ['A','B']){
    const c=boards[id], ids=Object.keys(c.scene.traces)
    if(c.production_release!==false||c.stage.layout!=='blocked'||c.stage.final!=='blocked'||c.steps.length!==4||
      c.steps.some((s,i)=>s.width!==[20,10,8,20][i]||s.count!==ids.length||s.rat||s.errors!==s.objects.length||s.objects.length!==new Set(s.objects).size||
        s.errors!==(s.width<c.track.top_mil[0]?ids.length:0)||s.objects.some(k=>!ids.includes(k)))||
      c.samples.some(s=>s.expected!==s.observed))throw Error('实验记录不一致')
  }
  for(const [i,label] of ['基准 20','边界 10','注入 8','恢复 20'].entries()){
    const b=document.createElement('button')
    b.textContent=label+' mil';b.onclick=()=>selectStep(i);el('steps').append(b)
  }
  el('tabs').querySelectorAll('button').forEach((b,n)=>b.onclick=()=>tab(n))
  selectStep(2);tab(0)
  el('error').hidden=true;el('results').hidden=false
}catch{el('error').textContent='实验数据不完整。请重新解压，或运行 python tools/transfer.py --check 核对原始记录。'}
