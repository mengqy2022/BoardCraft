from checks import *
def stage_check(b):
 ev=b.ev
 get=lambda f:load(ev/(f+'.json'))
 inv=get('inventory');info=get('summary');geo=get('geometry');g=get('gate')
 status={}
 def item(s,why,*e):return dict(status=s,rationale=why,evidence=list(e or ['summary']))
 def test(cond,why,*e):return item('pass' if cond else 'pending',why,*e)
 pending=lambda why,*e:item('pending',why,*e)
 na=lambda why:item('not_applicable',why,'summary')
 ic=[t['ref']for t in inv['components']]
 allobj=ic+(['NPTH'+str(i+1) for i in range(len(info['mounts']))])
 write(ev/'stage-inventory.json',dict(components=allobj,power_pins=sorted(geo['power_pins'])))
 comp={}
 for r in allobj:
  gap=geo['nearest_other_pad_mm'].get(r)
  comp[r]=pending(('与相邻器件最近焊盘间隙 %.4f mm，%s 对 %s。'%tuple(gap) if gap else '独立机械开孔。')+'未取得装配工具及本体三维净空验收依据。','geometry')
 rail={}
 for n,r in geo['power_pins'].items():
  rail[n]=pending(f"{r['pin_name']} / {r['net']}。候选电容 {r.get('nearest_parallel_cap','—')}，去程与回程见 geometry。尚无全套料号、偏压曲线及稳定性依据。",'geometry')
  if any(t[0]==n for t in geo['pin_net_conflict']):rail[n]=item('fail','源图电源脚定义冲突，禁止用于打样。','geometry')
 refs={n:ev/(n+'.json')for n in ('summary','geometry','gate','rules','names','reopened','diff','first_pass','native-rules','gif-check')}
 refs.update(pcb=b.pcb,inventory=ev/'stage-inventory.json',schematic=b.page,pcb_drc=ev/'pcb.json',sch_drc=ev/'schematic.json',pcb_png=ev/'pcb.png')
 art={n:dict(path=os.path.relpath(f,ev).replace('\\','/'),sha256=sha(f))for n,f in refs.items()}
 exposed=[]
 pads=list(refpads(b));vias=list(records(b.p,'VIA').values())
 for n,l,x,y in info['corners_to_review']:
  if not any(z['netName']==n and hypot(x-z['centerX'],y-z['centerY'])<z['viaDiameter']/2 for z in vias) and not any(p[7]==n and outline(*p[2:6]).contains(Point(x,y))for p in pads):exposed.append([n,l,x,y])
 status.update({
 'INVENTORY':pending('已从成品逐脚分析电源、偏置及接口候选，待对照各器件数据手册核对覆盖。','rules','geometry'),
 'RULE_GATE':test(g['exit_code']==0 and g['pcb_sha256']==sha(b.pcb),'工作区文档检查与当前源文件绑定。','gate'),
 'PCB-P01':pending('成品板框及安装孔见 summary。外壳、装配方向和板厚未做实物配合。','summary','pcb_png'),
 'PCB-P09':na('仅有 Top 与 Bottom 两个铜层，无内电层。'),
 'PCB-P10':na('双面仅 GND 大面积覆铜，未分割内层电源区。'),
 'PCB-P11':pending('布线闭合，未完成全部工艺与独立设计复核。'),
 'PCB-V04':test(not geo['pad_touch'] and geo['pad_count']==info['current']['pads'],'逐对几何相交初检，矩形取包络，近似椭圆。相同位号与脚号的复合焊盘需确认封装图。','geometry'),
 'PCB-L01/L17/L20':pending('焊盘、供电与回地对象逐项列出，装配工具和去耦资料未闭合。','geometry'),
 'PCB-L18':na('无晶振器件与网络。') if b.k=='A' else pending('晶振线面与过孔已统计，负载、起振裕量及屏蔽待核。'),
 'PCB-R18':pending('仅做拓扑与几何检查，未完成全部供电及干扰审查。'),
 'NETLIST':test(not info['sch_pcb_diff'],'原理图与 PCB 有网引脚逐项对齐。空脚和机械脚分开统计。','diff','sch_drc','pcb_drc'),
 'CONNECTIVITY':test(not info['rat'] and not geo['disconnected_approx'],'原生飞线和二次铜对象相交搜索。单引脚网络另列。','geometry','pcb_drc'),
 'DRC':test(not info['pcb_drc'] and sha(b.pcb)==get('reopened')['pcb_sha256'],'重开、重铺、保存、完整 DRC。','pcb_drc','reopened'),
 'PCB-G06/G08':pending('重铺 GND 后飞线已核对，敏感信号参考平面连续性未经场分析。','geometry'),
 'PCB-R07':test(not exposed,'同层二价节点直角筛查，不含焊盘及过孔内交点。待复核点 '+str(exposed)),
 'PCB-R11/R12':pending('已统计线宽、线长与过孔，未取得全部负载、温升及压降预算。','native-rules','summary'),
 'PCB-R14/R17':na('无差分接口。') if b.k=='A' else pending('已统计 USB 过孔与铜长，支线合计不能代替端到端时差。没有确认 90 Ω。'),
 'PCB-L21':pending('缺制造及器件级评审依据。'),
 'PCB-V02':pending('已检查正面截图，未验证最终 Gerber 字形与阻焊。','pcb_png'),
 'PCB-V06':test(info['current']['tears'] and not get('first_pass')['result']['drc'],'首检、泪滴、重铺、再检查，限此流程。','first_pass','reopened'),
 'PI':pending('逐脚检查电容候选与回地，供电损耗、动态压降、MLCC 有效容量和稳定性未验证。','geometry'),
 'SI':na('按键、限流 LED 和直流电源，无高速链路。') if b.k=='A' else pending('未核实板材、边沿与端到端偏斜。'),
 'EMC':pending('静电泄放、通道耦合和回流风险未完成专项验证。'),
 'THERMAL':pending('未提供最坏工况与实测温升。'),
 'FAB':pending('未输出并复核完整 Gerber、钻孔、钢网及装配资料。')})
 for stage in ('layout','final'):
  checks=check_pcb_stage.LAYOUT_CHECKS if stage=='layout' else check_pcb_stage.FINAL_CHECKS
  p=ev/('stage-'+stage+'.json')
  write(p,dict(schema_version=1,stage=stage,project=b.name,revision=inv['revision'],artifacts=art,checks={k:status[k] for k in sorted(checks)},components=comp,power_pins=rail,notice='当前版本补审，不追认布线前已通过。' if stage=='layout' else '仅供学习与评审，禁止按量产结论引用。'))
  r=subprocess.run([sys.executable,standards/'tools/check_pcb_stage.py',p,'--pcb',b.pcb,'--stage',stage],capture_output=True,encoding='utf8')
  write(ev/('stage-'+stage+'-result.json'),dict(exit_code=r.returncode,output=r.stdout+r.stderr,pending_checks=[k for k in sorted(checks)if status[k]['status'] in ('pending','fail')],pending_component_count=len(comp),pending_pin_count=len(rail)))
 print(b.name,'exposed',exposed,'gate',g['exit_code'],'stage',r.returncode,flush=True)
if __name__=='__main__':
 for k in sys.argv[1]:stage_check(live(fixed() if k=='F' else Board(k)))
