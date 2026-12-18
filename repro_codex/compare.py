from checks import *
def compare(b):
 a=b.raw[1];d=b.p
 def pins(d):
  return {attr(d,'Designator')[j]+'.'+n:v['padNet'] or ''for i,v in records(d,'PAD_NET').items() for _,j,n,q in [json.loads(i)]}
 def parts(d):
  return {attr(d,'Designator')[i]:[v['x'],v['y'],v['layerId'],v['angle']%360]for i,v in records(d,'COMPONENT').items()}
 def tracksig(d):
  return {tuple([v['layerId'],v['width'],*sorted([(round(v['startX'],4),round(v['startY'],4)),(round(v['endX'],4),round(v['endY'],4))])])for v in tracks(d)}
 def groups(p):
  return set(tuple(sorted(k for k,v in p.items() if v==net)) for net in set(p.values())-{''})
 p=pins(a);q=pins(d);m=parts(a);n=parts(d)
 def changes(p,q):return {x:[p.get(x),q.get(x)]for x in sorted(set(p)|set(q))if p.get(x)!=q.get(x)}
 ev=b.ev
 f=load(ev/'summary.json')
 origin='磁盘 WorkBuddy 只读模板，按位号与脚号合并重复焊盘。网络组以有网脚的集合对比，忽略网名。坐标单位 mil。铜段匹配仅比较层、宽度、四位小数端点，忽略走向和网名。'
 result=dict(notes=origin,workbuddy=met(a),codex=met(d),changed_pin_labels=changes(p,q),placement=changes(m,n),lost_groups=sorted(groups(p)-groups(q)),new_groups=sorted(groups(q)-groups(p)),identical_segments=len(tracksig(d)&tracksig(a)),schematic_wire_groups=[len(records(b.raw[0],'WIRE')),len(records(b.s,'WIRE'))],workbuddy_files=f['workbuddy_source'])
 if b.k=='C':
  p0=root.parent.parent/'projects/Skill_Demo_GD32E230_R1/review/ORIGINAL.epcb'
  orig=documents(p0)[0][1]
  result['vs_original_2L']=dict(file=p0.name,sha256=sha(p0),unchanged_segments=len(tracksig(d)&tracksig(orig)),placement=changes(parts(orig),n),pin_labels=changes(pins(orig),q))
 write(ev/'workbuddy.json',result)
 print(b.name,'placement',len(result['placement']),'labels',len(result['changed_pin_labels']),'groups',len(result['lost_groups']),len(result['new_groups']),'identical',result['identical_segments'],'original',str(result.get('vs_original_2L',''))[:260])
def d_report():
 b=Board('D');j=load(root/'handoff/对照结果_模板.json');s=load(b.ev/'summary.json');a=s['current'];g=load(b.ev/'gif-check.json')['ALL']
 j['文档用途']='例 D 复现组。A 组数据保留交接时表述。控制条件和归属以实测、源快照和使用说明为准。'
 j['B组'].update(模型='用户界面称 6.3 Astra Extra High，宿主未独立核验具体档位',BoardCraft版本='boardcraft-contest v1.0.0 独立参赛版',EDA客户端版本='JLCEDA Pro 4.1.128.eafc08c8',CLI='lceda-pro.exe',运行模式='HALF_OFFLINE 本地副本',开始时间='本例未独立计量',结束时间=load(b.ev/'reopened.json')['time'],返工次数='多轮，未独立计量',耗时='未独立计量')
 values=['0-20mA 电流输出板 d4bf8e61…','原始只读快照与 WorkBuddy 成品几何、符号及封装','重建原理图、PCB、功能分框，局部重布与分步回放','独立 boardcraft-contest v1.0.0，另执行工作区检查','JLCEDA Pro 4.1.128.eafc08c8 / lceda-pro','check(true,false,true)、getRatlines 及逐脚对照','原生 CLI 分步画布，PNG 与 GIF 解码帧分别校验','独立离线复现，保留原始设计归属与缺陷']
 for i,v in enumerate(j['控制变量核对']):
  v['B组实际']=values[i];v['是否对齐']='否' if i in (1,2,3) else '是'
  v['不对等说明']={1:'额外参考了前次成品',2:'沿用基准坐标及较多走线，局部重新设计',3:'用户明确参赛版独立，不混用 v3.0.2'}.get(i,'')
 c=j['因变量结果']
 c['原理图'].update(器件=a['components'],引脚项=s['pin_count'],有网引脚=s['connected_pins'],NC引脚=s['NC'],导线组=s['wire_groups'],网络=a['nets'],功能分框=s['boxes'],分框重叠对=len(s['overlap']),DRC='0 error / 0 fatal / 1 组 ATTRMATCHCODE，涉及 U3、R14、R17～R20',证据路径='evidence/schematic.json')
 c['PCB'].update(器件=a['components'],焊盘=a['pads'],有网焊盘=a['routed_pads'],网络=a['nets'],走线=a['lines'],过孔=a['vias'],铺铜=a['pours'],覆铜填充=a['fills'],板框='层 11，90 × 50 mm，R3',DRC完整口径='0 组 0 条',飞线=s['rat'],证据路径='evidence/pcb.json')
 c['分步GIF'].update(文件='D_ALL.gif',帧数=g['frames'],画布='1120 × 820',帧唯一性=f"{g['unique']}/{g['frames']}",是否含原理图绘制过程='是',是否含PCB布局过程='是',是否含PCB布线过程='是',帧清单='gif_frames/manifest.json',证据路径='evidence/gif-check.json')
 c['录制后还原校验'].update(结论='回放使用临时工程，成品重开后计数、DRC 与飞线相符。',证据路径='evidence/reopened.json')
 c['过程量'].update(返工次数='多轮，未独立计量',耗时='未独立计量',提交次数=0)
 evidence=['schematic.json','summary.json','pcb.json','pcb.json','diff.json','gif-check.json','gif-check.json','reopened.json','summary.json','stage-final-result.json']
 assert not s['vs_original'] and not s['placement_changes'] and s['boxes']==14 and a['nets']==45
 for i,v in enumerate(j['达标判定']):
  v['B组']='达标' if i!=8 else '本次只使用本地副本，未写入云端。未复查云端变更历史'
  v['证据']='evidence/'+evidence[i]
 j['不对等项声明']='额外参考 WorkBuddy 几何，坐标受限。采用独立参赛版，回放帧数及分辨率不同。未盲测，不能据此比较模型能力和效率。'
 j['未验证项'][1]='原始 U6.7 VSS/VSSA 接 +3V3，原样对照版禁止打样。U6_GND 修正版另列，不用于逐脚一致性评分。'
 j['结论']='原样版达到 DRC、网表及分步回放判据，继承了原图的电源脚错误。修正版单独验证。过程效率没有可比计时。'
 assert '【待填' not in dump(j)
 write(b.out/'对照结果.json',j)
 body=['# D 组对照结论','','**原样对照版严禁打样或上电。** '+j['未验证项'][1],'',values[0]+'。保留源工程归属。本次仅作半离线学习。','','## 条件比较','','| 项目 | WorkBuddy | Codex | 对齐 |','|---|---|---|---|']
 for v in j['控制变量核对']:body.append('| '+' | '.join(v[n]for n in ('维度','A组','B组实际','是否对齐'))+' |')
 body+=['',j['不对等项声明'],'','## 验收对照','','| 项目 | 交接基线 | 本次结果 | 依据 |','|---|---|---|---|']
 for v in j['达标判定']:body.append(f"| {v['判据']} | {v['A组']} | {v['B组']} | [查看]({v['证据']}) |")
 body+=['',f"两版均为 78 件、265 个引脚项、45 个非空网络、14 个分框。交接版 484 段铜线、75 孔、32 帧。本次 {a['lines']} 段铜线、{a['vias']} 孔、{g['frames']} 帧。复现版保留 1 组供应商属性警告。",'','## 电气风险与效率','','原快照标明 U6 为 STM32G071C8T6。7 脚名为 VSS/VSSA，原图与原板均将其接上 +3V3。逐脚复现仍能通过 DRC。修正版把 7 脚接地，将 C17 靠近 U6.6，并核对回地对象。另见 [修正差异](U6_GND/evidence/summary.json) 和 [逐脚检查](U6_GND/evidence/geometry.json)。','',j['结论']+' WorkBuddy 记录四次返工，Codex 未单独计时计次，未提交 Git。制造、装配、精度、温升、负载调整率及 EMC 均未验证。']
 (b.out/'对照结论.md').write_text('\n'.join(body)+'\n',encoding='utf8')
if __name__=='__main__':
 for k in sys.argv[1]:compare(live(fixed()if k=='F'else Board(k)))
 if 'D'in sys.argv[1]:d_report()
