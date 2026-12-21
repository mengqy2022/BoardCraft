'use strict'
const $=id=>document.getElementById(id), data=window.bElectrical
const names={heat:'U2 · AMS1117-3.3',clock:'Y1 · 8 MHz 无源晶体',power:'PCB1 · 正向供电路径'}
const config={
 heat:[['vin_v','U2 输入脚电压 / V',[4.75,5,5.25],5],['current_ma','总输出电流 / mA',[100,500,1000],500],['ambient_c','环境温度 / °C',[25,50,70],25]],
 clock:[['cap_pf','C5、C6 每颗容量 / pF',[18,20,22,24,27,30],30],['stray_pf','引脚与 PCB 等效寄生 / pF',[3,5,8,10],5]],
 power:[['pin','目标引脚',Object.keys(data.routes),'U1.9'],['ma','单支路假设电流 / mA',[1,5,10,20,50,100],10]]
}
const roles={'U1.1':'VBAT','U1.9':'VDDA','U1.24':'VDD_1','U1.36':'VDD_2','U1.48':'VDD_3','U3.4':'V3','U3.16':'VCC','U2.3':'VIN'}
let tab='heat', state={}
function init(key){
 tab=key
 state={}
 for(const id in names)$(id).setAttribute('aria-pressed',id===key)
 $('name').textContent=names[key]
 $('controls').replaceChildren()
 for(const [id,label,options,start] of config[key]){
  state[id]=start
  const title=document.createElement('div'),row=document.createElement('div')
  title.className='lbl'
  title.textContent=label
  row.className='opt'
  row.setAttribute('role','group')
  row.setAttribute('aria-label',label)
  for(const v of options){
   const b=document.createElement('button')
   b.textContent=v
   b.dataset.key=id
   b.onclick=()=>{state[id]=v;render()}
   row.append(b)
  }
  $('controls').append(title,row)
 }
 $('hash').textContent='PCB1 · '+data.pcb.slice(0,12)
 render()
}
function show(stats,chart,caption,title,desc,assumptions){
 $('stats').innerHTML=stats.map(([name,v,cls])=>'<div><span>'+name+'</span><b class="'+(cls||'')+'">'+v+'</b></div>').join('')
 $('chart').innerHTML=chart
 $('caption').textContent=caption
 $('explain').innerHTML='<b>'+title+'</b><p>'+desc+'</p>'
 $('assumptions').textContent=assumptions
}
function plot(points,max,threshold,unit,limit,axis){
 const y=v=>292-230*v/max
 const x=i=>62+(i+.5)*540/points.length
 const label=(a,b,v,color='#536976',align='middle')=>'<text x="'+a+'" y="'+b+'" font-size="19" text-anchor="'+align+'" fill="'+color+'">'+v+'</text>'
 let out='<svg viewBox="0 0 640 360" role="img" aria-label="'+axis+'">'+label(10,21,unit,'#435d6a','start')
 for(let i=0;i<=4;i++){
  const v=max*i/4
  out+='<path d="M60 '+y(v)+'h557" stroke="#dce6e5"/>'+label(48,y(v)+6,v)
 }
 for(const [i,[key,val,active]] of points.entries()){
  const w=Math.min(80,350/points.length)
  const color=active?(tab==='heat'&&val>threshold?'#b74b28':'#07695c'):'#b3d8d2'
  out+='<rect x="'+(x(i)-w/2)+'" y="'+y(val)+'" width="'+w+'" height="'+(292-y(val))+'" rx="5" fill="'+color+'"/>'
  const off=Math.abs(y(val)-y(threshold))<28?(y(val)<y(threshold)-5?-10:25):-10
  out+=label(x(i),y(val)+off,val.toFixed(1),off>0&&active?'white':'#193747')
  out+=label(x(i),320,key,active?'#07695c':'#536976')
 }
 return out+'<path d="M60 '+y(threshold)+'h560" stroke="#aa451b" stroke-width="2" stroke-dasharray="7 6"/>'+
  label(619,21,limit,'#a24322','end')+label(330,353,axis)+'</svg>'
}
function overlay(route){
 let svg='<svg viewBox="100 100 2200 1400" role="img" aria-label="选中支路的实际铜线"><rect x="100" y="100" width="2200" height="1400" fill="#10263a"/><image href="../examples/B_STM32_R2/evidence/pcb.png" x="-17" y="-301" width="2359" height="2273" opacity=".46"/>'
 for(const r of route.segments){
  if(r.via){
   svg+='<circle cx="'+r.via[0]+'" cy="'+(-r.via[1])+'" r="24" stroke="white" fill="#132f3b" stroke-width="9"/>'
  }else{
   const [[x,y],[a,b]]=r.xy
   svg+='<line x1="'+x+'" y1="'+(-y)+'" x2="'+a+'" y2="'+(-b)+'" stroke="'+(r.layer===1?'#ffdf67':'#44eef6')+'" stroke-width="17" stroke-linecap="round"/>'
  }
 }
 return svg+'</svg>'
}
function render(){
 for(const b of document.querySelectorAll('.opt button'))b.setAttribute('aria-pressed',String(state[b.dataset.key])===b.textContent)
 if(tab==='heat'){
  const {current_ma,ambient_c,vin_v}=state
  const rows=data.thermal_cases.filter(r=>r.ambient_c===ambient_c&&r.vin_v===vin_v)
  const r=rows.find(r=>r.current_ma===current_ma)
  const bars=rows.map(x=>[x.current_ma,x.estimate_c,x===r])
  show([['估算结温',r.estimate_c.toFixed(1)+' °C',r.over_limit?'danger':'good'],['估算耗散',r.loss_w.toFixed(4)+' W'],['压差余量',r.dropout_margin_mv+' mV']],
   plot(bars,Math.ceil(Math.max(...bars.map(x=>x[1]))/40)*40,125,'结温 / °C','虚线 · 推荐上限 125 °C','输出电流 / mA'),
   '3 个电流点分别对应手册的压差规格。超过 125 °C 的估算仅用于提示风险，实际器件可能提前进入热保护。',
   r.over_limit?'当前假设下超出推荐结温 '+(-r.headroom_c).toFixed(1)+' °C':'距推荐结温上限 '+r.headroom_c.toFixed(1)+' °C',
   '按无散热片 120 °C/W 计算。实际负载、铜面积和风速尚未确认。C8、C9 各 10 µF，缺少直流偏压曲线和稳定性依据。',
   'U2.3 脚电压直接作为输入。用输出下限 3.235 V 和最大静态电流 10 mA 计算损耗，用输出上限 3.365 V 和相应最大压差估算余量。')
 }else if(tab==='clock'){
  const {cap_pf,stray_pf}=state
  const rows=data.crystal_cases.filter(r=>r.stray_pf===stray_pf)
  const r=rows.find(r=>r.cap_pf===cap_pf)
  const bars=rows.map(x=>[x.cap_pf,x.load_pf,x===r])
  show([['等效负载',r.load_pf+' pF'],['偏离标称',(r.delta_pf>0?'+':'')+r.delta_pf+' pF'],['反推每颗',r.equal_cap_pf+' pF']],
   plot(bars,32,20,'负载 / pF','虚线 · 标称 20 pF','每颗外接电容 / pF'),
   '原工程为两颗 30 pF。所有候选均假定 ±5% 容差，固定寄生时负载区间为 '+r.interval_pf.join(' 至 ')+' pF。切换选项不会改变 BOM。',
   r.within_typical?'落在 ST 常见的 5–25 pF 范围内':'超出 ST 给出的常见电容范围',
   '假定晶体端负载恰好匹配 20 pF 时，理论增益裕量约 '+data.nominal_gain.ratio.toFixed(1)+'。实际寄生、频偏、冷启动及晶体驱动功率仍需实测。',
   '假设两颗电容相等，等效负载为单颗的一半加寄生。增益裕量按标称 CL 计算，不能作为负载失配时的实测结果。')
 }else{
  const r=data.routes[state.pin]
  const mv=r.r_mohm*state.ma/1000
  show([['线长',r.mm.toFixed(2)+' mm'],['直流电阻',r.r_mohm.toFixed(2)+' mΩ'],['正向压降',mv.toFixed(3)+' mV']],
   overlay(r),'黄色为顶层，青色为底层，白圈为过孔。焊盘按等电位处理。背景图来自 PCB1，线段由原生文件坐标绘制。',
   r.source+' → '+state.pin+' · '+roles[state.pin],
   r.rail+' 支路，共 '+r.vias+' 个过孔。仅对选中端点施加假设电流，不代表允许的引脚电流。未加上共用段其他负载和 GND 回流压降。',
   '按工程层叠约 35 µm 外层铜、20 °C 铜电阻率和假设 20 µm 孔壁铜计算。命令行支持同一供电域多个引脚叠加。')
 }
}
for(const key in names)$(key).onclick=()=>init(key)
$('reset').onclick=()=>init(tab)
init('heat')
