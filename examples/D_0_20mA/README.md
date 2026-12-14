# 例子 D · 0-20mA 电流输出板重画（嘉立创EDA初级考试）

> **状态：已完成重新绘制并生成 8 帧真实过程 GIF；DRC 尚未收敛，已如实标注。** 原始云端考试工程未被修改；重画在新工程中进行，源数据来自原工程的真实网表与图元读取。非原创设计，归属云端工程署名。

## 目标与边界

复现嘉立创EDA初级考试例子「孟庆瑶-10887693A-0-20mA 电流输出板」：**重新绘制电路原理图和 PCB**，并生成绘制过程动图。按 BoardCraft 规则保留逐脚网表、图元统计、DRC 与真实画布证据；未通过项不宣称通过。

## 阶段一 · 原工程只读复现（已完成，作为重画依据）

- 原工程 UUID：`d4bf8e61a7ad4ea39ca9cc3be7bc13e2`，teamUuid `eaa822d2b15440c59c90489f4ca61fcf`。
- 在 **ONLINE** 会话真实读取：原理图 P1 **78 器件 / 265 引脚项 / 45 网络**，DRC 0 error + 1 warn（ATTRMATCHCODE U3）；PCB1 **2 铜层 / 78 器件 / 401 走线 / 73 过孔 / 2 铺铜 / 板框 layer 11 闭合 / DRC 0**。
- 证据：`evidence/原理图_逐脚网表与DRC.json`、`evidence/PCB_统计与DRC.json`、`frames/原理图_P1_当前会话.png`、`frames/PCB_2D预览_当前会话.png`、`evidence/raw_schematic.json`、`evidence/raw_pcb.json`。
- 另存原始图元快照 `evidence/raw_source_sch_primitives.json`（159 器件、143 导线组、4570 属性、14 功能标题），用于阶段二精确重画。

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

## 交付清单

- [x] 独立新工程与 Board/Schematic/PCB 文档
- [x] 原理图重新绘制 + 6 张阶段截图（`frames/重绘_01…03`）
- [x] PCB 重新绘制 + 3 张阶段截图（`frames/重绘_04…06`）
- [x] 8 帧真实过程 GIF `重新绘制全过程.gif`
- [x] 逐脚网表、DRC、图元统计与原始读取快照
- [x] 验收表 G-18 与 examples 总览同步

## 未验证 / 未通过

- 原理图与 PCB 的当前版本 **DRC 门禁未通过**，具体见上表；不把“已绘制完成”写成“电气验证通过”。
- 未做样机实测、SMT 装配核查、Gerber/制造规则核查、带载/温升/纹波/EMC 测试。
- 由于在线云端工程无法直接落盘为本地 `eprj3`，重画工程保存在账号云端；本目录交付的是证据、截图、GIF 与脚本，不含本地工程文件夹。
- 本例为初级考试板重画，非原创；原电路归属云端工程署名。
