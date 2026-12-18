# 例子 E · STM32G474RET6 开发板（初级考证练习题二复现）

> **区分两个工程修订。** 12 月 16 日的 [WorkBuddy 后续核验](PCB_DRC卡点诊断报告.md) 有 16 条间距、2 条连接错误及 1 条飞线。12 月 18 日的[独立复现副本](repro_codex/README.md)记录 PCB DRC 0、飞线 0。两版拓扑不同，保留各自的结果，不能据此比较模型效率。

> **用途声明**：本例为**离线复现与能力验证**，不是正式考试提交。考试说明第 1 页明确要求使用嘉立创EDA专业版**网页端**、不能用客户端（否则 0 分）；本环境为桌面客户端 `JLCEDA Pro 4.1.128.eafc08c8` 半离线模式 + CLI 驱动，仅用于验证 Agent 的规则层与画布级绘图能力。见 `references/cert-exam-rules.md` CERT-WORKFLOW-01。

## 1. 任务与输入

用户提供的考试包：`初级考证练习题二：STM32G474RET6 开发板.zip`，解压到 `输入资料/`：

| 文件 | 用途 |
|---|---|
| `PCB Layout 工程师（初级）专业技术证书考试说明.pdf` | 6 页考试说明，全文提取到 `输入资料/_extract/考试说明.md` |
| `原理图.pdf` | 参考原理图，提取到 `输入资料/_extract/原理图.md` + 200dpi 页面图 |
| `物料清单 .xlsx` | BOM：27 行 61 件、26 个立创商品编号 |

要求：复现开发板**原理图与 PCB**；所有元器件在 BOM 中且可在立创商城查到；满足考试说明全部原理图与 PCB 要求；把元器件布局、布线、PCB 一步制作过程录成 GIF；核对 BoardCraft 规则与考试规则是否一致并补充规则；原理图注意**功能模块的区分和文字提醒**。

## 2. 工程身份

| 项 | 值 |
|---|---|
| 工程名 | `孟庆瑶-10887693A-STM32G474RET6开发板` |
| 工程 UUID | `854a3cb86c0de82f8ac01d7852dc8262f70eb9a6106261e3b8fd7162524dbb7e` |
| 板/图/PCB | `Board2` / `Schematic2 (P1)` / `PCB2`（`Board1/Schematic1/PCB1` 为空板，勿误用） |
| EDA | JLCEDA Pro 4.1.128.eafc08c8，半离线 `HALF_OFFLINE`，会话 `e5fe2407-…` |

## 3. 原理图（16 个功能模块 + 中文文字提醒）

按 SCH-26 / CERT-SCH-02 绘制 **16 个功能分框**，每框配中文功能标题；另加 4 处 M3 螺丝孔文字标注。分框脚本：`evidence/tmp/draw_sch_frames.js`。

![原理图 16 功能模块与中文标题](evidence/原理图_16功能模块.png)

> 上图为 `Schematic2/P1` 当前画布可视区域截图，可直接看到「USB-TYPE-C接口 / LDO降压模块 / FLASH / USB转串口电路 / 主控电路」等中文功能标题与分框；部分分框在缩放视图下有交叠，分框数量与标题以 `evidence/原理图阶段验收.json`（16/16）和 `evidence/tmp/draw_sch_frames.js` 的坐标表为准。

| # | 功能分框 | # | 功能分框 |
|---|---|---|---|
| 1 | USB-TYPE-C接口 | 9 | LED指示灯 |
| 2 | UART-TYPE-C接口 | 10 | 功能按键 |
| 3 | 防倒灌二极管 | 11 | 屏幕排母 |
| 4 | LDO降压模块 | 12 | 功能电阻 |
| 5 | FLASH | 13 | 蜂鸣器 |
| 6 | 晶振电路 | 14 | 滚轮 |
| 7 | 主控电路 | 15 | 扩展排针 |
| 8 | USB转串口电路 | 16 | M3螺丝孔 |

- **器件选型**：58 器件，26 个立创 C 编号经 `lib_Device.getByLcscIds` **26/26 命中**；M3 螺丝孔属常用库，在 PCB 侧用独立 NPTH pad 实现（常用库 M3 搜索会误映射到 SMA 射频连接器）。
- **网表**：按 PDF 提取 47 网络、208 连接点，逐脚有效性校验；NC 未用脚累计补标 50+ 脚。权威映射见 `evidence/网络表.json`。
- **DRC**：`sch_Drc.check(true,false,true)` → **0 error / 0 fatal**；168 warn（SHOWDANDLING 160 / SHOWFLOATING 7 / CHECKFLOATPIN 1）。按 CERT-SCH-05 考试要求应为 **0 warning**，这 168 条是 EDA v4.1.128 对「标签贴引脚」连接的固有提示，电气连通已逐网核验正确，但**如实记为未关闭项**，不用「零错误」代替电气正确性。

## 4. PCB

### 4.1 设计规则（CERT-PCB-01）

| 项 | 考试要求 | 落地 |
|---|---|---|
| 安全间距 | `copperThickness1oz` 导线到导线 6mil | 已设置并回读 |
| 导线 | `copperThickness1oz` 最小/默认 10mil | 已设置并回读 |
| PWR 导线规则 | 默认 20mil / 最小 10mil | 已 `saveRuleConfiguration(cfg,'PWR',true)` |
| PWR_Class 网络类 | 全部电源网络，分配 PWR | `+3V3 / +5V / VBUS1 / VBUS2 / VBAT / A3V3` |
| 过孔 | 外径≥24mil、内径≥12mil | 已设置 |

### 4.2 板框与定位件

- 板框：`BOARD_OUTLINE`(layer 11) 闭合圆角矩形 **45×70mm**、R3、线宽 10mil(0.254mm)、原点左下角、锁定。
- 4 个 M3 NPTH 安装孔 `(3,67) (42,67) (3,3) (42,3)` mm，孔径 3.2mm。
- 考试指定锁定件：**USB1(30,5)** / USB2(15,5)、SW1(32.5,67.5)/SW2(22.5,67.5)/SW3(12.5,67.5)、P1(22.5,63)、H1(3,35) rot270、U5 单片机(22.5,35)、U7 编码器 X=38.5 rot270。
- **坐标勘误**：PDF 第 3 页表格被文本提取器按 `|` 拆列，`(3 | 0mm，5mm)` 应读作 `(30mm, 5mm)` 而非 `(3mm,5mm)`；已用 `evidence/tmp/fix_usb1_pos.js` 从误读的 (3,5) 修正到 (30,5) 并重新锁定。同页 `(32 | .5mm)`=(32.5mm)、`(1 | 5mm)`=(15mm) 为同一现象。

### 4.3 布局 / 布线 / 铺铜

| 项 | 结果 |
|---|---|
| 器件 | 57 个 PCB 器件，全部顶层，板框内 |
| 走线 / 过孔 | 1729 段 / 208 个 |
| 铺铜 | `GND_TOP`(layer1) + `GND_BOTTOM`(layer2)，0.5mm 内缩矩形，`preserveSilos:false` |
| 飞线 | `startCalculatingRatline()` → `getRatlines()` **total=0**，布通率 100% |
| DRC 完整口径 | `pcb_Drc.check(true,false,true)`：Connection Error 0、**Clearance Error 5**、**Netlist Error 1** |

**PCB 网表修复**：初版 PCB 无 GND、136 pads 误挂 `+3V3`、82 脚 no-net。依据 `evidence/网络表.json` 用 `pcb_PrimitivePad.modify` 重映射 **110 个焊盘网络**，恢复 `GND(51) / AGND(6) / VBAT(3) / NRST(4) / A3V3(5)` 等；记录见 `evidence/PCB网表修复记录.json`。

**剩余 DRC 说明**：5 条 Clearance 均为 USB Type-C 封装内部安装槽（Slot Region）与 GND/USB_D- 走线在 USB1/USB2 安装耳区域的固有间距冲突（约 11.8mil）；1 条 Netlist Error 来自 Import Changes 标记——原理图用画布导线/网络标签构建，其 `sch_Netlist` 读回仍显示旧网络，而 PCB 侧已按考试 PDF 修正为权威网表。两者**未清零**，按 CERT-PCB-08 记为未关闭项，不宣称 DRC 完全通过。

## 5. 分步制作 GIF

沿用例子 D 的收敛式抓帧管线（`evidence/stage3/record_e_pcb_process.py`）：

- 器件用 `pcb_PrimitiveComponent.modify` 整体暂存到板框上方「料架区」，再按 Y 降序 **8 批移回原位**，形成元器件布局过程。
- 铜层清空后按网络优先级 **8 批创建** 1729 段走线 + 208 过孔，形成布线过程；末帧还原 2 块 GND 铺铜并重算覆铜。
- 每帧流程 `save → closeDocument → openDocument → zoomToAllPrimitives → getCurrentRenderedAreaImage`，并校验帧指纹与上一帧不同（EDA 画布在 CLI 驱动下只有关闭重开标签页才会强制重绘）。
- 录制结束强制还原成品并校验计数 / DRC / 飞线与录制前一致。
- 产物：**`evidence/E_分步制作全过程.gif`（18 帧 / 1600×1000 / 17.4 秒 / 4.8 MB）**，帧清单 `evidence/gif_frames/manifest.json`，18 帧哈希全部唯一；帧序列为「空板 → 布局 8 批 → 布线 8 批 → 铺铜成品」。
- 录制前后一致性核验 `evidence/stage3/e_process_final_verify.json`：器件 57 / 过孔 208 / 铺铜 2 / 板框 1 / 焊盘 287 / 飞线 0 / DRC 口径（Clearance 5 + Netlist 1）**全部一致**；走线数由 1729 变为 1724，根因是 `pcb_PrimitiveLine.create` 对共线段原生合并（7 条长段覆盖 14 条短段，净 −5 段），几何覆盖与电气连通等价，非漏布。

## 6. 规则对照与补充

`规则对照报告.md` 逐条核对考试说明与 BoardCraft 规则，结论：**原理图 DRC 口径更严、PCB 覆盖原先不命中、设计规则参数/板框定位/布局布线约束/丝印/工程命名/AMS1117 改绘/分步 GIF 均缺失**。

本轮已把缺失规则正式补入规则层（不是仅列建议）：

- 新增 `references/cert-exam-rules.md`：CERT-SCH-01～06、CERT-PCB-01～08、CERT-WORKFLOW-01～02，含检查方法、与既有 SCH/G 口径差异、例子 E 逐条落地状态。
- 修订根目录 `SKILL.md`：按任务读取新增考证复现实战；核心工作流第 5 步追加 CERT 门禁；触发边界把「PCB 布局布线本版不覆盖」修订为「CERT-PCB-* 之外的阻抗/叠层/制造规则不覆盖」，消除与例子 E 的直接冲突。

## 7. 已知限制 / 未验证（不宣称通过）

- 原理图 168 warn 未压到 0（CERT-SCH-05 未满足）；AMS1117-3.3(C347222) 用库符号、未按 PDF 改绘（CERT-SCH-06 未验证）。
- PWR_Class 的 Track 规则回读仍为 `default`（CERT-PCB-01 部分）；接口功能丝印未逐项核验（CERT-PCB-07 部分）。
- PCB 完整口径 DRC 剩 5 条 USB Slot Region 间距 + 1 条 Import Changes 网表标记（CERT-PCB-08 未满足）。
- 无样机实测：电源电压纹波、SWD、HSE 起振、USB 枚举、温升、EMC、Gerber/制造核查、SMT 装配均未做。DRC 通过仅代表设计规则层面。
- 考试规定网页端，本例为桌面客户端半离线复现，不能代替正式考试。

## 8. 证据路径

| 证据 | 文件 |
|---|---|
| 工程身份 / BOM 命中 | `evidence/project_identity.json` |
| 引脚几何 / 权威网表 | `evidence/引脚几何.json`、`evidence/网络表.json` |
| 原理图阶段验收 | `evidence/原理图阶段验收.json` |
| PCB 网表修复 / 导入变更前备份 | `evidence/PCB网表修复记录.json`、`evidence/PCB状态备份_导入变更前.json` |
| PCB 最终验收 | `evidence/PCB最终验收.json` |
| 分步帧与录制日志 | `evidence/gif_frames/`、`evidence/stage3/record_e_pcb_process.py`、`evidence/stage3/record_e_process.log` |
| 规则对照与补充 | `规则对照报告.md`、`../../references/cert-exam-rules.md`、`../../SKILL.md` |
