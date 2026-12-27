> 本文沿用 boardcraft v3.0.2 的资料索引（作者自有前期底座，CC BY-SA 4.0，created 2026-11-01）。参赛版修正许可链接，来源见 provenance.json / upstream_dependency。

# 来源、许可与适用范围

来源表更新：2026-11-15；当前规则包版本见provenance.json。基于原工作区已保存的核读记录与用户手动布局样本；没有重新全文核读所有网页/PDF。下列页码均为 PDF 文件页序，具体应用还需核对准确器件与版本。

| 编号 | 来源与已核读范围 | 支持的内容和边界 |
|---|---|---|
| S01 | SparkFun Electronics / jimblom，[How to Read a Schematic](https://learn.sparkfun.com/tutorials/how-to-read-a-schematic/all)，连接点、网络名与 Schematic Reading Tips | 功能分块、阅读方向和器件资料回查；CC BY-SA 4.0。字体尺寸及 SCH 编号为本地建议 |
| S03 | [KiCad Schematic Editor 手册](https://docs.kicad.org/master/en/eeschema/eeschema.html)，既有快照 10.99 开发版、修订 e7c04bc7，Connections/Labels/NC/ERC、Symbol units、Hidden power pins、Printing/Plotting | 连接表达和检查边界；手册 GPL v3+ 或 CC BY 3.0+。嘉立创网络作用域和连接行为须按当前版本验证，本文为概括 |
| S04 | SparkFun [Pro Micro](https://github.com/sparkfun/Pro_Micro/tree/df836f3bf2955c4f1199a852f618d2ac80866d47/Hardware/v20)，既有固定提交与结构核对 | 开源硬件示例入口，硬件 CC BY-SA 4.0；没有完成全量电气认证，不迁移其参数 |
| S14 | 嘉立创 [easyeda-enhanced-schematic-skill](https://github.com/easyeda/easyeda-enhanced-schematic-skill/tree/0c4b9a0ad94d532923dee5c828a6efa7444f4506)，SKILL/README/ESP32示例共3文件全文读取；对照本机 easyeda-api 1.1.56 的 LIB_Device、SCH_PrimitiveComponent/Text/Wire/Rectangle、ISCH_PrimitiveWire及文本对齐枚举 | SCH-28～34及嘉立创自动化方法；上游frontmatter声明MIT，仓库本次无独立LICENSE，本包只发布原创概括/取舍，不复制上游原文或示例网表。API与坐标未进行本轮实时验证 |
| S15 | 2026-11-02用户空间九个工程副本，84图页全页概览、21代表页放大/局部核看；[工程名称、页序与取舍](schematic-examples.md) | 层次导航、重复通道、多单元、字段显隐和配置说明；原始主页/完整作者/许可未逐项核实，不再分发源工程或截图，不认证电气参数 |
| U03 | 用户手动原理图排版要求，2026-10-25 | SCH-23～27：本体/引脚一致、不遮挡、连续同网单标签、功能分框和简洁连接；原始工程与截图不公开 |
| U04 | 2026-11-14 用户PCB手动优化要求与当前板只读观察 | PCB-V02：Arial、适配字号/笔画、孔/开窗避让与同面走线投影优先避让；PCB-V04：独立同网焊盘分离并用合规铜线连接。字体/排版为用户默认，同网DRC不能代替装配审查；只发布规则摘要，私有工程、截图、坐标与网表留在本地。该次观察未运行DRC/制造或实测核验 |
| S16 | Murata [DC偏压FAQ](https://www.murata.com/en-global/support/faqs/capacitor/ceramiccapacitor/char/0005)，2026-11-04核读正文及首张示意图；ADI/Maxim [Temperature and Voltage Variation of Ceramic Capacitors](https://www.analog.com/en/resources/technical-articles/temperature-and-voltage-variation-ceramic-capacitor.html)，2012-12-04，正文/图1/表2已核对，网页无PDF页码 | PCB-L22：封装不设固定容值上限，按准确MPN/工作条件查有效容量；X5R/X7R不定义统一DC偏压损失。ADI历史样本数据非当前所有同封装保证值；未取得的动态产品页/目录不作料号上限证据。只发布原创摘述/链接，不再分发原图 |
| S02 | SparkFun Electronics / jimblom，[Using EAGLE: Board Layout](https://learn.sparkfun.com/tutorials/using-eagle-board-layout/all)，Arranging/Routing/Checking/Finishing/Generating Gerbers | 布局→布线→检查→生产输出的流程；CC BY-SA 4.0。此处为中文概括重组并加入用户检查要求，旧软件快捷键和制造例值不沿用 |
| S05 | TI [SLLA414A](https://www.ti.com/lit/an/slla414a/slla414a.pdf)，2026-01修订；p5–6、6–10、12–13、15–18、20–22 | 偏斜、短路径、回流、耦合、过孔、转角与保护。既有记录目视p5/6/8/13/18，其余部分核读正文；不能代替目标芯片、DDR或SerDes专用指南 |
| S06 | TI [SLYT499](https://www.ti.com/lit/an/slyt499/slyt499.pdf)，p1–4，重点p4图4–5 | 混合信号分区与回流，AGND/DGND不机械分割 |
| S07 | TI [SNVA021C / AN-1149](https://www.ti.com/lit/an/snva021c/snva021c.pdf)，p2–4，目视p3 | 开关电源回路、反馈与热；Boost例图不推广成所有拓扑，旧固定线宽/过孔载流经验不作为通用规格 |
| S08 | ADI [MT-101 Rev.0, 03/09](https://www.analog.com/media/en/training-seminars/tutorials/MT-101.pdf)，p1、6–7，目视p6–7 | 去耦、连接寄生和谐振；不统一照抄电容数量与容量 |
| S12 | 嘉立创[设计/生产入口](https://wiki.lceda.cn/zh-hans/design-production/free-pcb.html)、[等长调节](https://prodocs.lceda.cn/cn/pcb/route-equal-length-tuning/)、[差分对等长调节](https://prodocs.lceda.cn/cn/pcb/route-differential-pair-equal-length-tuning/) | 既有Wiki记录枚举70链接，59有正文、2仅标题、9获取失败，不能声称全站图文已读完；等长工具定义不能证明任何接口的电气容差 |
| S13 | ST [AN2867 Rev.25](https://www.st.com/resource/en/application_note/cd00221665-oscillator-design-guide-for-stm8afals-stm32-mcus-and-mpus-stmicroelectronics.pdf)，p45–47、图13–16已目视 | STM32振荡回路、护地与其他层局部地；不能直接作为WCH等其他芯片的专用铜皮规范 |
| U01 | 用户明确规则，2026-10-25至2026-11-02 | GND过孔优先、非过孔90°限制、20→10→20mil、MCU同层去耦、丝印及机械锁定等。它们是用户设计约定，不冒称厂家强制标准 |
| U02 | 用户手动完成后的实时PCB/DSN样本，2026-11-01；结合用户要求逐层观察并绘制几何图 | 差分端点/匹配器件顺通道摆放、顶层直通、晶振沿敏感回路勾勒禁铜及外围GND孔。只提炼方法，不分发用户工程；样本尚有DRC待修项，不把孔距、蛇形或电气容差视为已验证通用值 |

| U05 | 用户分三批提供《硬件工程师必备的PCB布局布线规则！》，2026-11-15；正文及8张配图已审阅，原始URL/作者/图片出处未确认 | 二次资料只作审查线索；原创概括并与既有S05～S08/S13及下列S17～S19交叉核查。未知去耦评级、差分勾号、SW尺寸不作为标准，不公开全文、图片或用户路径 |
| S17 | TI [ADS8860](https://www.ti.com/lit/ds/symlink/ads8860.pdf)，SBAS569B，2019-02；p31～33，图62/63，目视p32～33 | ADC源阻抗、RC、获取建立与驱动稳定性；运放后RC是实例，非通用元值/拓扑。p32倍率和示例算术不一致，未采用其值，未做目标电路仿真/实测 |
| S18 | TI [ESD Protection Layout Guide](https://www.ti.com/lit/an/slva680a/slva680a.pdf)，SLVA680A，2022-04；p4、6～8，目视p4/7 | 入口→保护→指定返回及L·di/dt，位置近不足以验收；不跨隔离或套用ESD波形到雷击浪涌，不承诺EMC等级 |
| S19 | JLCPCB [Via Covering](https://jlcpcb.com/help/article/pcb-via-covering)，2026-11-15取得；页面更新2026-11-10，工艺表及§2/3/4，无PDF页码 | 盖油、油墨塞孔、树脂填孔盖铜不同；准确封装/焊接工艺另核，不将所有QFN一律填孔。只公开原创概括及链接 |

TI/ST/ADI与嘉立创资料保留各自版权；本仓库仅保存整理后的文字、链接及适用性说明，不随包分发厂商 PDF、图片、用户附件或用户/厂商原始 EDA 工程。公开仓内的 `.epcb2`/`.esch2`/`.eprj3` 为提交人自建或重画的复现工程，其所引用的库对象与第三方内容另适用各自条款；目录级许可与三类来源统一口径见 [来源清单](../docs/SOURCES.md) 与 [README 许可表](../README.md)。原工作区三份二次 PDF 只作交叉审查，不作为独立数值权威，也不随包分发。

本规则文档对原工作区 CC BY-SA 4.0 规范进行压缩、去重、按任务重组，保留来源归属。许可见 [LICENSE](../LICENSE.txt)。引用不表示原作者认可本 Skill 或任何 PCB。

## 更新一条规则时

记录规则编号、触发条件、做法、原厂文件名/修订/页码或用户要求日期、适用芯片/接口及证据状态。区分“物理原则”“用户偏好”“项目参数”“待验证建议”。与旧规则冲突时标明替代关系，同步项目适用版本；不得把一次失败或未知规格固化为跨项目硬限制。

发布源码的来源指纹在 [provenance.json](../provenance.json)。它用于追溯提炼依据，不证明设计或研究已经全面验证。规则变更修改源码、记录变更、重新核对相关条款，再生成新版本；不要直接修改已安装副本后丢失同步。

2026-11-02 技术澄清：PCB-L17/L20 不统一规定所有电源域使用 100 nF，不把并联去耦当作串联器件，不认为直接平面供电必然使去耦失效。大小电容顺序仅在不损害原厂布局、低电感回路与稳定性时采用。此为基于既有 S07/S08 的规则纠偏，未新增声称 STM32/ME6210 特定参数已经原厂核验。
