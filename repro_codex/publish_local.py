from stage import *
from html import escape
from zipfile import ZipFile,ZIP_DEFLATED
from urllib.parse import unquote
from html.parser import HTMLParser
out=root/'repro_codex'
names=['5 V 按键指示灯','STM32F103 最小系统','GD32E230 双层开发板','0–20 mA 电流输出 · 原样对照','STM32G474 开发板','0–20 mA 电流输出 · U6 修正版']
cases2=[live(Board(k))for k in cases]+[live(fixed())]
notes=[
['6 个器件全部重排。J1 输入经 C1、C2 所在的电源节点送至 R1，按键闭合后 LED 亮。VCC 走 20 mil，两面 GND 铺铜。','在 5 V 输入、LED 正向压降假设 2 V 时，1 kΩ 限流电阻对应约 3 mA。LED 实际压降、按键内部接点和 J1 极性需按来料核实。'],
['19 个器件重排重布。修复 C9 两脚悬空、SW1 漏接脚和复位下拉。R3 改为 10 kΩ 上拉，C5、C6 从 100 nF 调到 30 pF。按两只等值电容与 5 pF 杂散估算，等效负载约 20 pF，仍需匹配晶体实物。','CH340C 仅保留 UART 侧连接。没有 USB 插座，USBFS_DM、USB_DP、USB_DM 各只有一个引脚。R2 为 5.1 kΩ，不能视为已完成 USB 全速上拉设计。J2 只有 SWDIO、SWCLK，调试还需共地及电压参考。'],
['以原作者双层图和 PCB 为依据，恢复双层并保持 53.34 × 22.86 mm。移动底面 U2，重画 USB 与串口扇出，调整 +5V 过孔并增设回流地孔。相对原始双层板保留 352 段几何。','原图保留 PB2、PF6、PF7 单脚网。USB 正负线各换层一次，双层地面有投影缺口，32 kHz 网络还连接排针。部分 MCU 电容在背面。最小过孔为 18/12 mil，应核对环宽和厂商能力。'],
['严禁打样或上电。原理图和原板快照均把 STM32G071C8T6 的 U6.7 标为 VSS/VSSA 并接到 +3V3。逐脚复现仍能通过 DRC。','保留原始 78 个器件坐标、265 个引脚项和 45 个网络。重画功能框和网标，局部重布 USB 与 VBUS。38 项引脚网名与 WorkBuddy 不同，按网络所含引脚集合比较，拓扑无变化。请优先审阅下方 U6 修正版。'],
['按题图重新分成 16 个功能区。分开两个 USB 口各自的 D+、D− 和 CC，接回 U5.45，修正 U3 稳压输出与编码器端子。45 × 70 mm，R3 圆角，4 个锁定安装孔。USB、UART 和晶振均在顶层，无换层过孔。','BOM 的 57 个商品编号全部吻合。USB 商品编号 C2765186 的表内封装文字写 6PIN，器件描述与库封装为 16PIN，须以实物图核对。P1 的 3V 标记表示 +3V3。U5.28 VREF+ 只引至 H1.14，使用 ADC 前需确认外部基准。U7 的外伸及配壳待确认。'],
['从 D 单独派生。原图与 PCB 同步将 U6.7 改为 GND，并接附近地过孔。只移动 C17，100 nF 正端至 U6.6 的焊盘中心距由 7.621 mm 降至 1.821 mm。铜对象检查可追溯 C17.2 到 U6.7 的回地路径。','与原图相比只有 U6.7 一处网名差异，单列评估。Q1、Q2 各有同号 2 脚双图元相交，须核对厂商复合焊盘。0–20 mA 精度、输出合规电压、短路保护和负载温升均未实测。']]
rules=['直流供电、极性、限流、按键与丝印','电源、复位、启动、晶振、SWD、USB 预留','双层可行性、USB 回流、双晶振、双面装配','升压换流、运放反馈、ADC、输出级、晶振与 USB','CERT-SCH / CERT-PCB、BOM、锁定坐标、供电、USB、晶振、丝印','承接 D 的检查项，另查 U6 地脚和 C17 回路']
def link(b,p):return '../'+(b.out/p).relative_to(root).as_posix()
def validate(b):
 ev=b.ev;s=load(ev/'summary.json');r=load(ev/'reopened.json')
 assert r['equal'] and sha(b.page)==r['sch_sha256'] and sha(b.pcb)==r['pcb_sha256']==s['source_sha256']
 assert not s['pcb_drc'] and not s['sch_errors'] and not s['rat'] and not s['sch_pcb_diff']
 assert met(b.p)==s['current']
 assert load(ev/'gate.json')['exit_code']==0
 assert not load(ev/'geometry.json')['disconnected_approx']
 assert sha(b.out/'gif_frames/manifest.json')==r['gif_manifest_sha256']
 assert all(sha(b.out/(b.k+'_'+k+'.gif'))==v['gif_sha256'] for k,v in load(ev/'gif-check.json').items())
 report=load(ev/'stage-final.json')
 assert all(sha(ev/q['path'])==q['sha256']for q in report['artifacts'].values())
 assert not load(ev/'stage-final-result.json')['exit_code']==0
 return s
def report():
 m=['# BoardCraft 参赛版 · 五例复现与对照','','**D 原样版禁止打样和上电。** U6.7 是 VSS/VSSA，源快照却把它接到 +3V3。保留对照版用于追踪原始错误，另附 U6 接地修正版。所有工程只供学习和工程审查。','','[打开离线动图与工程索引](index.html) · [D 组对照结论]('+link(cases2[3],'对照结论.md')+') · [D 组数据]('+link(cases2[3],'对照结果.json')+')','','使用独立 boardcraft-contest v1.0.0，嘉立创 EDA 专业版 4.1.128.eafc08c8，经 lceda-pro 原生 CLI 在半离线独立副本中执行。未调用 easyeda-api 或 Bridge。原项目与 WorkBuddy 成果保留。E 为考题复现学习用途，不是考试提交。','','## 成品验收','','| 案例 | 器件 | 引脚项 | 非空网 | 分框 | 原理图错误 / 警告 | PCB 错误 / 飞线 | 泪滴 | 回放帧 |','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
 comparison=[];body=[];cards=[];options=[];manifest=[]
 for j,b in enumerate(cases2):
  s=validate(b);w=load(b.ev/'workbuddy.json');a=s['current'];o=s['workbuddy'];warnings=sum(s['sch_warnings'].values());id0='D 修正' if j==5 else b.k
  m.append(f"| {id0} | {a['components']} | {s['pin_count']} | {a['nets']} | {s['boxes']} | 0 / {warnings} | 0 / 0 | {a['tears']} | {s['image_frames']} |")
  comparison.append(f"| {id0} | {o['layers']} → {a['layers']} | {o['lines']} → {a['lines']} | {o['vias']} → {a['vias']} | {o['length_mm']:.1f} → {a['length_mm']:.1f} | {len(w['placement'])} | {w['identical_segments']} |")
  files={'工程':b.name+'/'+b.path.name,'原理图':b.k+'_SCH.gif','PCB':b.k+'_PCB.gif','全程':b.k+'_ALL.gif','原理图成图':'evidence/schematic.png','PCB 成图':'evidence/pcb.png','原理图 DRC':'evidence/schematic.json','PCB DRC':'evidence/pcb.json','逐脚核对':'evidence/diff.json','规则':'evidence/rules.json','网表':'evidence/nets.csv','复核':'evidence/reopened.json','对照':'evidence/workbuddy.json','铜路':'evidence/geometry.json','参考地':'evidence/signal-review.json','阶段审查':'evidence/stage-final-result.json'}
  if b.k=='E':files['BOM 核对']='evidence/bom.json'
  if (b.ev/'width.json').exists():files['降宽位置']='evidence/width.json'
  paths={n:link(b,x)for n,x in files.items()};assert all((out/f).is_file()for f in paths.values())
  usb=load(b.ev/'signal-review.json')['nets']
  usbs=['%s %.2f / %.2f'%(n,t['all_segments_mm'],t['projection_without_gnd_mm'])for n,t in usb.items() if n.startswith('USB') and t['all_segments_mm']>0]
  sig='USB 铜线总长 / 对层地铜投影缺口估计值，单位 mm。'+'，'.join(usbs)+'。含分支，不能作为端到端偏斜或 90 Ω 证明。' if usbs else ''
  parts=[v['name'].split('(')[0]for z in load(b.ev/'schematic.json')['drc'] if z['rule']=='ATTRMATCHCODE'for v in z['primitives']]
  warn='供应商属性待核对，涉及 '+'、'.join(parts)+'。'if parts else '原理图无警告。'
  features='、'.join(load(b.ev/'rules.json')['stage_plans']['final']['modules'])
  detail=[*notes[j],warn,sig]
  if (b.ev/'width.json').exists():detail.append(f"按节点整段检查，{load(b.ev/'width.json')['changed']} 个直线图元加宽到 20 mil。保留 10 mil 的位置与相邻障碍见降宽记录。")
  body+=['## '+id0+' · '+names[j],'',rules[j]+'。','',*['- '+v for v in detail if v],'',' · '.join(f'[{n}]({f})'for n,f in paths.items()),'']
  summary=['# '+names[j],'',rules[j]+'。','',*['- '+v for v in detail if v],'',f"检查了 {s['pin_count']} 个引脚项和 {a['nets']} 个非空网络。原理图 0 错误、{warnings} 个警告项，PCB 完整 DRC 0、飞线 0。仅供复核，未放行生产。",'',' · '.join(f'[{n}]({f})'for n,f in files.items())]
  (b.out/'README.md').write_text('\n'.join(summary)+'\n',encoding='utf8')
  anchors=''.join(f'<a href="{f}">{n}</a>'for n,f in paths.items()if n not in ['全程','原理图','PCB'])
  buttons=''.join(f'<button data-src="{paths[n]}" aria-pressed="{str(i==0).lower()}">{n}</button>' for i,n in enumerate(['全程','原理图','PCB']))
  cards.append(f"""<article id="c{j}"><aside><b>{id0}</b><h2>{names[j]}</h2><p class="meta">{a['components']} 器件　{a['nets']} 网　{a['layers']} 层　{a['vias']} 过孔</p>
  <h3>{rules[j]}</h3><section>{''.join('<p>'+escape(t)+'</p>'for t in detail if t)}</section><footer>{anchors}</footer></aside>
  <figure><div>{buttons}<small>原理图警告 {warnings}　·　PCB 错误 0　·　飞线 0</small></div><a href="{paths['全程']}"><img loading="lazy" src="{paths['全程']}" alt="{names[j]} 画布回放"></a>
  <figcaption>WorkBuddy → 当前　 {o['layers']} → {a['layers']} 层　 /　 {o['lines']} → {a['lines']} 段　 /　 {o['vias']} → {a['vias']} 孔</figcaption></figure></article>""")
  options.append(f'<a href="#c{j}">{id0}</a>')
  manifest.append(dict(name=b.name,pcb=sha(b.pcb),project=sha(b.path),page=sha(b.page),sch_warning=warnings,pcb_drc=0,ratlines=0,frames=s['image_frames'],paths=paths))
 m+=['','原理图按 error、fatal 计错。警告按 EDA 返回条目计，供应商属性一条可包含多个位号。单脚网络即使未引出也可能没有飞线。每例完成 WIRE 唯一网名、逐脚有网网络一致性、原生完整检查、初检后加线条泪滴、重铺、重开和飞线复查。','','## WorkBuddy → 本轮','','| 案例 | 铜层 | 铜线段 | 过孔 | 总线长 mm | 位置或方向变化 | 相同铜段 |','|---|---:|---:|---:|---:|---:|---:|',*comparison,'','两侧均从工程文件读取有效铜层上的直线，排除文档层、铺铜及过孔纵向长度。相同铜段指同层、同宽和相同端点。分段数受折角及导出格式影响，不作为性能评分。WorkBuddy E 历史报告为 46 网、16 项间距与 2 项连通错误、1 根飞线。其磁盘 PCB 有 40 个非空网络，两者属于不同快照。本次 E 按题图重建 70 网，不能将变化解释为同网表布线效率。','','A、B、E 重排重布。C 基于原双层板，D 基于原始快照与 WorkBuddy 的几何复建，均做局部重设计。原始 D 对照保留位号坐标。未开展相同输入的独立盲测，未分别记录各轮耗时，无法从结果判定模型优劣。','','## 使用与证据','','解压全部文件后打开各目录的 .eprj3，保留同目录 sch/ 和 pcb/。按图纸分区、器件和连线逐组构造独立临时图页，原生画布截图合成 GIF。属于分步重建回放，帧间隔经过编排。原图哈希见 gif_frames/manifest.json，解码后帧校验见 evidence/gif-check.json。','','工作区文档检查通过。各版本 inventory.json 和 rules.json 记录逐器件、逐网、实际层数与阶段分类。参赛版目录没有打包部分目录索引所指的参考文件，缺项见 unbundled_profile_references。未将其他版本当成本版加载。','','**PCB-V07 阶段检查未通过。** 布线前未留存完整逐项门禁，本轮只能补做成品复核。stage-final.json 和 stage-final-result.json 明列每项状态。独立铜路检查按焊盘近似轮廓、导线、过孔和覆铜相交检索。形状投影缺口为复查线索。D 的 Q1、Q2 复合脚未见厂商确认，B、C、E 的部分 USB 走线对面缺少连续的地铜投影。没有验证全部器件的焊接工具间隙、MLCC 有效容量、载流温升、SI/PI、EMC、Gerber、钻孔与实物。**全部工程均未放行投板。**','',*body]
 (out/'README.md').write_text('\n'.join(m),encoding='utf8')
 write(out/'results.json',manifest)
 html=(out/'template.html').read_text('utf8').replace('<!--MENU-->',''.join(options)).replace('<!--CASES-->',''.join(cards))
 (out/'index.html').write_text(html,encoding='utf8')
if __name__=='__main__':report()
