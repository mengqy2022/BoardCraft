> 来源标注：**本文件为赛事增量新编写**（2026-12-16），不是 boardcraft v3.0.2 底座归因内容。依据 `examples/E_STM32G474RET6/输入资料/PCB Layout 工程师（初级）专业技术证书考试说明.pdf` 全文提取（`输入资料/_extract/考试说明.md`）与用户「核对 BoardCraft 规则与考试规则是否一致并补充规则」的要求。对照过程见 `examples/E_STM32G474RET6/规则对照报告.md`。

# 考证复现实战扩展规则（CERT-*）

适用范围：以「嘉立创EDA 专业版（初级）PCB Layout 考试题」为蓝本做**离线复现与能力验证**的例子（当前为例子 E `STM32G474RET6 开发板`）。编号 `CERT-SCH-*` / `CERT-PCB-*` / `CERT-WORKFLOW-*` 为新增编号，**不改写**既有 `SCH-xx`、`PCB-Vxx`、`G-xx` 编号，避免破坏历史证据引用。与既有规则冲突时，**考证复现实战采用本文件更严口径**，并在验收记录中写明差异。

## 0. 与既有规则的差异（为什么要补）

| 维度 | 既有 BoardCraft 口径 | 考试口径 | 本扩展的处理 |
|---|---|---|---|
| 原理图 DRC | G-06：0 error / 0 fatal / 0 短路，warn 允许逐条分类说明 | 第 2 页(6)：DRC **无报错警告**，设计规则用默认规则 | CERT-SCH-05 提高为 0 error + 0 warning；未压零的 warn 如实记为未关闭项 |
| PCB 覆盖 | SKILL.md 原「触发边界」写 PCB 布局布线/阻抗/制造规则本版不覆盖 | PCB 占 75/100 分，DRC 不通过直接 0 分 | 新增 CERT-PCB-* 全域；SKILL.md 触发边界同步修订为「考证复现扩展覆盖」 |
| PCB DRC 门禁 | 实践已用 `pcb_Drc.check(true,false,true)` + 飞线 0，未写入规则 | 完全无错误、100% 布通 | CERT-PCB-08 把实践口径固化为门禁 |
| 功能模块 | SCH-02/SCH-26 已有分框与标题 | 第 1 页(3) 布局连线与 PDF 一致；用户要求功能模块区分与文字提醒 | CERT-SCH-02 落实为「分框 + 中文功能标题」，例子 E 共 16 块 |

## 1. CERT-SCH：原理图考证口径

| 编号 | 规则 | 检查方法与边界 |
|---|---|---|
| CERT-SCH-01 | 按 BOM 位号 + 立创商品编号逐件选型 | 每个位号的封装、值、商品编号与 BOM 逐行一致；用 `lib_Device.getByLcscIds` 核验编号命中。例子 E：26 个 C 编号 26/26 命中 |
| CERT-SCH-02 | 按参考原理图划分功能模块，每块加**分框 + 中文功能标题文字** | 沿用 SCH-26：框线弱于电气连线，模块框互不重叠；标题说明该块功能，接口块可加提示文字。例子 E：16 分框 / 16 中文标题 / 4 处螺丝孔文字标注 |
| CERT-SCH-03 | 电阻/电容/LED/蜂鸣器等显示属性按参考 PDF | 值、单位、封装与 PDF 显示一致，不擅自改值 |
| CERT-SCH-04 | 网络标识符、网络标签、非连接标识符与参考图一致 | 不得改名、增删；按 PDF 未用脚补 NC 标记。例子 E：47 网络、累计补标 50+ 脚 |
| CERT-SCH-05 | DRC 门禁 **0 error + 0 warning**，设计规则用默认规则 | 比 G-06 更严；未压零的 warn 必须逐条分类并写入验收记录的「已知限制」，不得用「零错误」代替电气正确性 |
| CERT-SCH-06 | 指定器件符号按参考图改绘 | 例子 E：AMS1117-3.3（C347222）需按 PDF 第 2 页前后对照图改绘；用库符号代替须明确标为未验证项 |
| CERT-SCH-07 | **一个 WIRE 组恰好一个网名**；连线写入后立即回读校验 | 用 `sch_PrimitiveWire.create/add(..., net)` 合并进既有 WIRE 组时，`net` 是「追加候选名」而非重命名：同名重复多次仍会在源层生成多个 `ATTR key=NET`（画布 `Name`），DRC 报 `ONENETNAME`（即使 3 个都是 GND），并使 PCB 导入后 GND 焊盘错网。校验：`tools/check_sch_netname_uniqueness.js`；修复：保留 1 个 `Name`，其余用 `sch_SourcePrimitiveAttribute.removeNetLabel({projectId,schematicName,pageName,primitiveId})` 删除，需改名用 `updateNetLabel`。禁止把不同网名传给会并入同一组的线段；不同网走线不得共线重叠（会静默短接）。网名标签/端点用 5 源单位整数网格，半格坐标会触发 `NETOBJECTONGRID`。 |

## 2. CERT-PCB：PCB 考证口径

| 编号 | 规则 | 检查方法与边界 |
|---|---|---|
| CERT-PCB-01 | 设计规则参数：间距 6mil；`copperThickness1oz` 最小/默认线宽 10mil；新建 `PWR` 导线规则（默认 20mil / 最小 10mil）；新建 `PWR_Class` 网络类并分配 PWR（含项目全部电源网络）；过孔外径≥24mil、内径≥12mil | 用 `getCurrentRuleConfiguration` / `overwriteCurrentRuleConfiguration` / `saveRuleConfiguration` / `createNetClass` 设置并回读核对；1mm=39.3701mil。PWR_Class 例子 E：`+3V3/+5V/VBUS1/VBUS2/VBAT/A3V3` |
| CERT-PCB-02 | 板框：`BOARD_OUTLINE`(layer 11) 闭合矩形 45×70mm、线宽 0.254mm(10mil)、圆角 R3、原点左下角、完成后锁定 | `pcb_MathPolygon.createPolygon(['R',x,y,w,h,rot,R])` + `pcb_PrimitivePolyline.create`；回读 `primitiveLock=true`、layer=11 |
| CERT-PCB-03 | 定位件坐标与锁定（单位 mm）：SCREW1(3,67)/SCREW2(42,67)/SCREW3(3,3)/SCREW4(42,3)；**USB1(30,5)**/USB2(15,5)；SW1(32.5,67.5)/SW2(22.5,67.5)/SW3(12.5,67.5)；P1(22.5,63)；H1(3,35) 旋转 270；U5 单片机(22.5,35)；U7 编码器 X=38.5 旋转 270 | 全部锁定并回读坐标。**PDF 表格 `|` 是列分隔符不是数字**：`(3 | 0mm，5mm)` 应读作 `(30mm,5mm)`；同理 `(32 | .5mm)`=(32.5mm)、`(1 | 5mm)`=(15mm)。M3 螺丝孔用独立 NPTH pad（常用库 M3 搜索会误映射到 SMA 射频连接器） |
| CERT-PCB-04 | 所有器件顶层（旋转编码器除外），不得超出板外；晶振靠近 MCU 且不在板边；滤波电容按 Near pin 提示贴近芯片电源脚，电源先经电容再入芯片；LED 摆放整齐、整体紧凑均匀 | 逐器件回读 `layer=1` 与坐标包围盒；不允许「其他器件超出板外」 |
| CERT-PCB-05 | 2 层板；信号线≥10mil、电源首选≥20mil（局部可 10mil）；USB 与串口信号顶层连接、禁止换层过孔、类差分；晶振走线短直、避免底层、顶层包地净空 | 按网名/层统计线宽与过孔；USB Slot Region 与走线间距冲突须逐条说明 |
| CERT-PCB-06 | 信号线过孔≤2 个；添加圆弧/线条泪滴；顶层与底层 GND 铺铜完整；适当缝合地过孔；布通率 100% | `pcb_PrimitivePour.rebuildAllCopperRegions()` 后回读铺铜；`startCalculatingRatline()` → `getRatlines()` 的 `total` 必须为 0 |
| CERT-PCB-07 | 字符 Times New Roman、高度≥1.2mm、顶层丝印、朝向≤2 方向、接口加功能提示丝印 | 位号可隐藏，但功能提示丝印需存在（USB/按键/排母/排针） |
| CERT-PCB-08 | DRC 门禁 `pcb_Drc.check(true,false,true)` = 0 组 0 条且飞线 0（沿用例子 D 实践口径） | 完整口径含连通性；第三参数=false 时 `drcErrors:0` 不可信。未清零的条目写入验收记录「已知限制」，不宣称通过 |

## 3. CERT-WORKFLOW：工程与证据口径

| 编号 | 规则 | 检查方法与边界 |
|---|---|---|
| CERT-WORKFLOW-01 | 工程命名 `真实姓名-客户编号-<板名>`；考证复现须标注「复现学习用途，非考试提交」 | 考试说明第 1 页明确**必须使用网页端、不能用客户端，否则 0 分**；本环境为桌面客户端半离线 + CLI 驱动，仅作离线能力验证，不代替正式考试 |
| CERT-WORKFLOW-02 | 分步 GIF 必须含原理图分框/放置/连线与 PCB **布局**、**布线**过程帧 | 帧来自真实 EDA 画布（`getCurrentRenderedAreaImage`）、帧哈希唯一；录制结束强制还原成品并校验计数/DRC/飞线与录制前一致（沿用例子 D 的收敛式抓帧管线） |

## 4. 例子 E 落地状态（2026-12-16）

| 编号 | 状态 | 证据 |
|---|---|---|
| CERT-SCH-01 | 通过（26/26 C 编号命中） | `evidence/project_identity.json` |
| CERT-SCH-02 | 通过（16 分框 / 16 中文标题） | `evidence/原理图阶段验收.json` |
| CERT-SCH-03/04 | 通过（47 网络、NC 补标 50+ 脚） | `evidence/网络表.json`、`evidence/引脚几何.json` |
| CERT-SCH-05 | **部分**：2026-12-16 网名修复后 0 error/0 fatal/0 ONENETNAME，剩 6 条单端预留网线 `SHOWDANDLING`（原 168 warn 已消除 162 条） | `evidence/最终原理图核验.json` |
| CERT-SCH-06 | **未验证**（用 C347222 库符号） | `evidence/原理图阶段验收.json` |
| CERT-SCH-07 | **通过（2026-12-16 修复后）**：181/181 导线恰好 1 个网名，ONENETNAME 0；修复前 181 条导线共 679 个重复网名 | `evidence/最终原理图核验.json`、`evidence/网名修复计划.json`、CERT-SCH-07 规则正文 |
| CERT-PCB-01 | 部分（PWR 规则已保存，PWR_Class Track 回读仍 default） | `evidence/tmp/rule_cfg_detail.js` |
| CERT-PCB-02/03 | 通过（板框 45×70 R3 锁定；USB1 已修正到 30,5） | `evidence/PCB最终验收.json`、`evidence/tmp/fix_usb1_pos.js` |
| CERT-PCB-04/05/06 | 通过（57 器件全顶层、1729 走线/208 过孔/2 铺铜、飞线 0） | `evidence/PCB最终验收.json` |
| CERT-PCB-07 | 部分（接口丝印提示未逐项核验） | —— |
| CERT-PCB-08 | **部分**：网名修复并重导后 Netlist Error 0、双面铺铜均为 GND、GND 焊盘 53；剩 Clearance 16、Connection 2、飞线 1（未清零，不宣称通过） | `evidence/最终PCB核验.json` |
| CERT-WORKFLOW-01/02 | 通过 / 见 `evidence/gif_frames/manifest.json` | 本仓库 README 标注复现用途 |

## 5. 重开复核补充（2026-12-18）

以上例子 E 落地表只对应 12 月 16 日的历史工程。新复现副本独立验收，不回写旧结论。

- CERT-PCB-01 写入网络类后必须回读实际成员。例 E 复现副本还包含 `EXT_BAT`，共 7 个电源网络。以 [E 例约束](../profiles/contest-examples.json) 对照父类、子网、PCB 原生选择器及 Track 参数。若成员为空、指向 default、写入后重开丢失，均不能通过。
- CERT-SCH-07 原生导出 WIRE 的网名属性键为 NET。检查属性数量，同时标出值为空的导线组，逐脚核对自动生成的网络，禁止给空值批量补同名。
- CERT-WORKFLOW-02 使用 [离线成品复核](../tools/README.md) 核对原理图连线、PCB 布局与布线中间帧。保留真实截图或回放标记、重开前后读数和阶段证据。历史 DRC、当前 DRC、阶段审查和电气正确性分别记录。

## 6. 边界

- 本扩展只覆盖「按考试说明复现并自证」这一场景，不宣称覆盖板厂叠层、阻抗计算、SI/PI 仿真、Gerber 制造核查或样机实测。
- 考试说明 PDF 第 1/2 页的符号改绘前后对照图、坐标示意图为图片，未逐像素核验；涉及图形细节处需在 EDA 中按页面渲染图复核。
- 规则与检查不替代 ERC/DRC 或实测；未运行的检查一律写未验证。
