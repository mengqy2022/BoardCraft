# 例子 D · 0-20mA 电流输出板重画（嘉立创EDA初级考试）

> **来源与授权边界（2026-12-26 保守口径，合规核查 C2）**　源工程为提交人本人账号下的嘉立创 EDA 云端考试作答工程 `孟庆瑶-10887693A-0-20mA 电流输出板`（UUID `d4bf8e61a7ad4ea39ca9cc3be7bc13e2`，只读访问、未修改）。赛事官方规则未授予练习题/考试原题包的再分发权，本例亦未取得原题权利人或主办方出具的独立再分发授权文本。原题包、原云端考试工程与 5 个原始只读快照/截图**不随公开仓分发**（2026-12-27 已移出公开仓，仅提交人本地持有，映射见 `runs/private/D_0_20mA_readonly/MANIFEST.md`）；本目录公开的是提交人自有重画工程、脚本与 DRC/网表证据，原电路设计及原题权利归原权利人，不以「提交人表示可以公开」替代权属证明，也不授予超出权利人授权的再分发权。本地复现原始快照通过 `tools/d_readonly_source.py`（环境变量 `D_READONLY_DIR`）读取。查证记录见工作区 `runs/P0-Pulse-R2-BLUE/20261226-2130-c2-d-auth-check/D_AUTHORIZATION_CHECK.md`。

> **安全勘误，2026-12-18**　原样工程的 U6.7 VSS/VSSA 接 +3V3，禁止打样和上电。下文 DRC 清零只对应历史检查。请对照[原样版](repro_codex/README.md)、[单独的接地修正版](repro_codex/U6_GND/README.md)和[工程审查](../../evidence/contest-audit/README.md)。两版均未获生产放行。

> **状态（2026-12-15 四次返工）：原理图 DRC 0 error / 0 fatal，PCB DRC 完整口径（含连通性检查）0 组 0 条、飞线 0；原理图已按 SCH-26 补画 14 个功能分框；分步 GIF 升级为 32 帧真实画布截图（新增 PCB 布局 8 帧 + 布线 8 帧过程）。** 原始云端考试工程未被修改；重画在新工程中进行，源数据来自原工程的真实网表与图元读取。非原创设计，归属云端工程署名。

## 目标与边界

复现嘉立创EDA初级考试例子「孟庆瑶-10887693A-0-20mA 电流输出板」：**重新绘制电路原理图和 PCB**，并生成绘制过程动图。按 BoardCraft 规则保留逐脚网表、图元统计、DRC 与真实画布证据；未通过项不宣称通过。

## 阶段一 · 原工程只读复现（已完成，作为重画依据）

- 原工程 UUID：`d4bf8e61a7ad4ea39ca9cc3be7bc13e2`，teamUuid `eaa822d2b15440c59c90489f4ca61fcf`。
- 在 **ONLINE** 会话真实读取：原理图 P1 **78 器件 / 265 引脚项 / 45 网络**，DRC 0 error + 1 warn（ATTRMATCHCODE U3）；PCB1 **2 铜层 / 78 器件 / 401 走线 / 73 过孔 / 2 铺铜 / 板框 layer 11 闭合 / DRC 0**。
- 证据：`evidence/原理图_逐脚网表与DRC.json`、`evidence/PCB_统计与DRC.json`；原工程画布截图 `frames/原理图_P1_当前会话.png`、`frames/PCB_2D预览_当前会话.png` 与原始快照 `evidence/raw_schematic.json`、`evidence/raw_pcb.json` 已移出公开仓，仅本地私有留存（按历史文件名经 `tools/d_readonly_source.py` 读取）。
- 另存原始图元快照 `evidence/raw_source_sch_primitives.json`（159 器件、143 导线组、4570 属性、14 功能标题，已一并移出公开仓），用于阶段二精确重画。

## 阶段二 · 重新绘制（本次交付重点）

### 新工程

| 项 | 值 |
|---|---|
| 工程 UUID | `f668279e32c04ec3a2cac8228adccf6e` |
| 友好名 | `BoardCraft_D_0_20mA_重绘` |
| 说明 | 例子D：0-20mA电流输出板重新绘制（非原工程修改） |
| Board | `Board1` |
| 原理图 | `Schematic1` / 图页 `P1`，UUID `a27541d7d2fb3c61` |
| PCB | `PCB1`，UUID `7fa9757ebd1670d7` |

### 绘制方法（不是复制工程文件）

1. 用 API 在新工程中新建 Board/原理图/PCB。
2. 从阶段一读取的源图元数据重建：器件引用、坐标、旋转、镜像、位号；导线按正交线段展开并用画布 API 逐段创建（画布自动打断/合并同网）；14 个功能分区标题按原坐标重建。
3. PCB 按原几何重建：layer 11 闭合板框、78 个器件、401 铜层走线（Top 364 / Bottom 37）、73 过孔、2 个 GND 铺铜，并重建铺铜填充。
4. 每阶段用 `getCurrentRenderedAreaImage` 截真实画布；PCB 用 `openPcb2DPreview(tabId)` 截 2D 预览。
5. 由于系统库封装版本与原工程库不一致，4 个 SCREW 位号的封装尺寸明显偏大、造成大量间距错误，已从重画 PCB 中移除；此项作为未收敛项记录，不掩盖。

### 重画结果（当前版本）

| 对象 | 结果 |
|---|---|
| 原理图图元 | 82 器件（含 A4 图框）、116 导线组、14 功能标题 |
| 原理图网表 | 79 器件、267 引脚项、43 网络 |
| 原理图 DRC | **1 fatalError（OVERLAPPIN）+ 48 warn**（SHOWDANDLING×30、ONENETNAME×12、CHECKFLOATPIN×3、SHOWFLOATING×2、ATTRMATCHCODE×1）。严格门禁未通过，未隐藏或豁免 |
| PCB 图元 | 74 器件、387 走线、73 过孔、2 铺铜 + 2 填充、板框 layer 11 闭合 |
| PCB DRC | **456 项未通过**（Clearance 376、Connection 79、Netlist 1），主因是系统库封装/网络名与原工程差异；未宣称通过 |

原始证据：`evidence/redraw_final_checks.json`、`evidence/redraw_sch_final.json`、`evidence/redraw_pcb_final.json`、重画脚本 `evidence/redraw_*.js`。

### 过程 GIF

`重新绘制全过程.gif`：8 帧 / 960×620 / 循环。帧序：标题卡 → 空白原理图 → 器件放置 → 原理图完成 → 空白 PCB → 器件布局 → PCB 完成 → 核验结果卡。所有 EDA 画面均为真实截图；结果卡如实写出 DRC 未收敛。生成脚本 `make_redraw_gif.py`。

## 阶段三 · 二次返工（2026-12-14 23:23–2026-12-15 00:05）

- 用户明确指出「逐步绘制 GIF + 原理图/PCB DRC 必须过」才算完成，故另建半离线本地工程 `BoardCraft_D_0_20mA_重制`（uuid `f7a1e9c0ffbc195c1682e2424cb9c5b5b41acc019e5ff5b6b9f7d1a9af9afd12`），并按原工程 DRC=0 的**原始坐标与网名**重画，不再使用第一次返工的重排版坐标。
- 原理图：14 功能标题 + 81 器件 + 116 导线 + 77 网络符号，分 12 阶段写入；修复网络符号枚举值、引脚重叠、网名传播与 U4 多单元问题后，严格 DRC **0 error / 0 fatal / 4 warn**（`evidence/redraw_D_check8.json`）。逐脚网表 0 个丢失网名，但连通分区与原图仍有少量差异（`evidence/compare_partitions.py`）。
- PCB：78 器件 + layer 11 闭合板框 + 极速布线 181 线/22 孔；因原工程封装几何未随快照保留（SCREW 原封装 `M3螺丝` 缺失，系统库无同名封装），最终 DRC **384 项未通过**（No Connection 185 / SMD Pad 170 / TH Pad 14 / Safe Spacing 7 / 其它 8），如实记录于 `evidence/pcb_check_final.json`，不宣称通过。
- 分步 GIF：`D_分步绘制全过程.gif`（16 帧，1982×1164），在独立演示工程 `BoardCraft_D_0_20mA_演示` 中逐阶段真实绘制并截图；帧序列与动作见 `evidence/gif_frames/manifest.json`，生成脚本 `evidence/record_demo.py`、`evidence/record_pcb_frames.py`、`evidence/make_d_full_gif.py`。

## 阶段四 · 三次返工（2026-12-15 21:00–22:40）：DRC 归零 + 功能分框 + 分步帧重录

### 4.1 PCB DRC 从 205 项归零到 0 项（完整口径）

原工程 `PCB_统计与DRC.json` 里的 `drcErrors: 0` 是 **第三参数为 false**（未开启连通性检查）得到的；实测矩阵确认 `pcb_Drc.check(a,b,c)` 的第三参数即连通性开关。本工程按 `check(true,false,true)` 复核，原工程实际存在 VBUS / +3V3 / +12V 漏布。本轮修复链路：

| 阶段 | PCB DRC | 手段 |
|---|---|---|
| 初始 | 205 项 | 铜层网名用旧映射，`$1N69` 误映射为 GND |
| 重建铜层 | 3 项 | 401 走线 / 73 过孔 / 265 焊盘按新映射赋网重建，Netlist Error 消除 |
| 清除残留 | 2 项 | 删除 2 条旧自动布线残留走线（`$1N17`/`$1N19`），Clearance Error 整组消失 |
| 补线连通 | 4 项 | 按 `getRatlines()` 飞线清单补 23 条走线，飞线 31→1 |
| 修正 U6 簇 / GND | 0 项 | U6（LQFP48 0.5mm pitch）簇改 10mil 宽；GND 底层绕行补线；过孔由 (790,1590) 西移至 (729,1590) 避让 VBUS |
| **最终** | **0 组 0 条（含连通性）** | 剩余飞线 0，45 网络全部连通 |

> 关键认知：EDA 的连通性判定基于内部**连接树**而非纯几何，几何端点命中仍可能报 `disconnected`；`pcb_Net.setNetlist()` 与 `pcb_Document.importChanges()` 均无法修复，必须按飞线清单实补走线。

### 4.2 原理图 SCH-26 功能分框

原理图原有 14 个功能分区**标题文字**，但矩形框线数量为 0（不符合「按功能分框」要求）。本轮按器件主体位置计算包围盒、统一 28 边距后手工微调 2 处，画出 **14 个矩形框**，模块框重叠对归零：

`TYPE-C接口` / `DC-DC升压电路` / `LDO降压电路` / `USB转串口电路` / `OLED显示屏幕` / `分立器件电流输出电路` / `主控电路` / `功能按键` / `晶振电路` / `集成芯片电流输出电路` / `集成芯片` / `电压采集电路` / `ADC` / `M3螺丝孔`

画框后原理图 DRC 仍为 0 error。

### 4.3 分步 GIF 重录为 17 帧（阶段四）

原 16 帧中 `14_pcb_outline` 与 `15_pcb_routing` **字节完全相同**（436783 B），布线帧并未真实呈现布线结果。本轮改为工程化录制：

- PCB 三帧用「**删除铜层 → 抓帧 → 完整还原**」制造真实递进：14 器件布局（无铜、含飞线）→ 15 板框（激活 Board Outline 图层显示品红板框）→ 16 布线成品（484 线 / 75 过孔 / 2 铺铜）。
- 还原后强制校验 **DRC 0/0 + 飞线 0 + 铜长守恒（39962.1102，逐网络零差异）+ 计数一致**；8 段共线走线被 EDA 自动合并，铜箔覆盖与逐网络长度完全等价。
- 新增 `13_sch_frames`：原理图 SCH-26 功能分框帧，与 `12_final`（分框前）成对呈现。
- 全部 17 帧均为 EDA 真实画布截图，统一按宽度缩放为 1600×1000，帧序与动作见 `evidence/gif_frames/manifest.json`。

## 阶段五 · 四次返工（2026-12-15 22:45–23:45）：补齐 PCB 布局与布线过程帧

上一版 GIF 的 PCB 部分只有「布局完成 / 板框 / 布线完成」3 帧，**没有摆放器件与逐段走线的过程**。本轮把 PCB 段扩成 18 帧真实过程帧。

### 5.1 布局过程（9 帧）：空板 → 78 个器件分 8 批落位

- 78 个器件先用 `pcb_PrimitiveComponent.modify()` **整体暂存**到板框正上方的「料架区」（x 保持在板框宽度内，避免拉大视野），再按 `(Y 降序, X 升序)` 分 8 批逐批移回**原始坐标**。
- 全程无损：暂存与回位 78/78 成功，回位后坐标偏差为 0，位号/旋转/层/焊盘网络全部保持。
- 所有器件始终可见 ⇒ `zoomToAllPrimitives` 视野恒定 ⇒ GIF 中**无取景跳变**；帧序即摆放顺序（安装孔与连接器 → USB 接口与 Q2 输出级 → DC-DC 升压 → 采样运放 → 主控 U6 与电感 → 模拟前端 → 电压采集/晶振 → 按键与无源件）。

### 5.2 布线过程（9 帧）：0 → 484 段走线逐批推进

- 按网络优先级分 8 批创建 492 条走线 + 75 过孔：`VBUS`(59) → `+3V3`(80) → `+12V`(42) → `GND`(62) → 电流输出与采样(60) → 模拟前端(58) → 主控 IO(60) → 其余网络(71)，最后一批加 2 层铺铜并重算覆铜。
- 每帧对应的实际图元数单调递增：0 → 58 → 138 → 178 → 235 → 295 → 353 → 413 → 484（成品）。

### 5.3 录制链路上的三个关键坑（已固化进脚本）

| 坑 | 现象 | 解法 |
|---|---|---|
| 画布不重绘 | 连续改模型后 `getCurrentRenderedAreaImage` 一直返回旧位图，导致多帧雷同 | 切换激活图层 / 缩放抖动**完全无效**；唯一可靠手段是**关闭并重开该 PCB 标签页** |
| 重开=读旧版本 | 重开后渲染的是**上次保存**的版本，中间态全丢 | 每帧前先 `pcb_Document.save()`，再重开标签页抓帧 |
| 删除延迟生效 | 一轮 `delete` 后仍残留若干走线（484 → 剩 6 条） | 清场改为**多轮循环删除**直到 `lines/vias/pours/poured` 全为 0 |

### 5.4 结果

- **32 帧**（原理图 14 + PCB 18），帧哈希**全部唯一**（`gen_manifest.py` 内置唯一性校验，重复即中止）。
- GIF：`evidence/D_分步绘制全过程.gif`，32 帧 / 1600×1000 / 16.2 MB。
- 录制结束强制校验：**PCB DRC 0 组 0 条、飞线 0、器件 78、走线 484、过孔 75、铺铜 2 + 填充 2**，与录制前成品完全一致（`evidence/stage3/final_verify_after_process.json`）。

### 4.4 最终验收数据

| 对象 | 原理图 | PCB |
|---|---|---|
| 器件 / 焊盘 | 78 器件 / 265 引脚项（228 有网 + 37 NC） | 78 器件 / 269 焊盘（232 有网） |
| 网络 | 45 | 45 |
| 导线 / 走线 | 175 导线 | 484 走线（L1 424 / L2 60） |
| 过孔 / 铺铜 / 板框 | — | 75 过孔 / 2 铺铜（+2 填充）/ layer 11 闭合板框 |
| DRC | 0 error / 0 fatal（1 组 0 条，为 ATTRMATCHCODE 警告组） | **0 组 0 条**（`check(true,false,true)` 含连通性） |
| 飞线 ratline | — | **0** |
| 原理图 ↔ PCB 网表 | 逐脚一致（去重后；Q1.2/Q2.2 与 USB1.13/USB1.14 为同编号多物理焊盘） | 同左 |

证据：`evidence/例子D_最终验收证据.json`、`evidence/stage3/final_pcb_verify.json`、`evidence/stage3/final_sch_verify.json`、`evidence/stage3/final_netmatch.json`、`evidence/stage3/final_verify_after_recapture.json`。

## 交付清单

- [x] 独立新工程与 Board/Schematic/PCB 文档
- [x] 原理图重新绘制 + 6 张阶段截图（`frames/重绘_01…03`）
- [x] PCB 重新绘制 + 3 张阶段截图（`frames/重绘_04…06`）
- [x] 8 帧真实过程 GIF `重新绘制全过程.gif`
- [x] **32 帧原理图 + PCB 分步 GIF `D_分步绘制全过程.gif`（四次返工版：原理图 14 帧 + PCB 布局 9 帧 + PCB 布线 9 帧）**
- [x] PCB 布局/布线过程帧脚本 `evidence/stage3/recapture_pcb_process2.py`（器件暂存→分批落位→分批走线→铺铜→校验还原）
- [x] 原理图 SCH-26 功能分框 14 个矩形（模块框重叠对 0）
- [x] PCB DRC 完整口径 0 组 0 条、飞线 0（`evidence/stage3/final_verify_after_recapture.json`）
- [x] 逐脚网表、DRC、图元统计与原始读取快照
- [x] 验收表 G-18 与 examples 总览同步

## 未验证 / 未通过

- 原理图与 PCB 的 **DRC 已通过**（原理图 0 error/0 fatal；PCB 完整口径 0 组 0 条、飞线 0），但这是**设计规则层面**的通过，**不等于**电气功能已验证。
- 未做样机实测、SMT 装配核查、Gerber/制造规则核查、带载/温升/纹波/EMC 测试。
- 由于在线云端工程无法直接落盘为本地 `eprj3`，重画工程保存在账号云端；本目录交付的是证据、截图、GIF 与脚本，不含本地工程文件夹。
- 本例为初级考试板重画，非原创；原电路归属云端工程署名。
- 原理图 DRC 输出为 1 组 0 条：该组内为 ATTRMATCHCODE 警告（R14/R17/R18/R19/R20 本地符号副本属性码与系统库不同），**无 error / fatal 项**。
