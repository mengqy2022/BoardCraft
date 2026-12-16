# 给 Codex 的等价任务提示词（与 A 组同等条件）

> 用途：把 A 组（WorkBuddy · Hy4 glash 完成例子 D）当时收到的任务，整理成**一份可直接复制、可验收**的等价提示词，交给 Codex 使用 BoardCraft 复现，以保证对照实验的"同等条件"。
>
> 结构遵循 `../examples/README.md` 的「统一提示词结构」五问（场景与目标 / 器件与依据 / 规则与约束 / 逐步操作 / 验收证据）。A 组的原始要求是分散在多轮对话中的（"重新绘制原理图与 PCB 并生成绘制过程动图"→"原理图要有功能模块且通过 DRC、PCB 要通过 DRC"→"PCB 要有布局和布线的过程"），这里合并为等价单份输入，**不增加、不删减判据**。
>
> 使用方式：连同一句「请先读 `contest/BoardCraft/handoff/` 交接包、根 `HANDOFF.md`、`AGENTS.md`、`contest/BoardCraft/SKILL.md` 与 `provenance.json`」一起交给 Codex。

---

## 可复制提示词（正文）

```
请使用 BoardCraft 规则体系，在嘉立创EDA专业版中复现「例子 D · 0-20mA 电流输出板」
（原云端工程：孟庆瑶-10887693A-0-20mA 电流输出板，uuid d4bf8e61a7ad4ea39ca9cc3be7bc13e2）。

【交接与前置】
1. 先读工作区根 HANDOFF.md、AGENTS.md，以及 contest/BoardCraft/handoff/ 交接包、
   contest/BoardCraft/SKILL.md、provenance.json。按 AGENTS.md 要求在首次回复声明
   「正在使用 boardcraft v<实际版本>；本次适用：<规则/阶段>」。
2. 以 contest/BoardCraft/handoff/基线_实例D_A组.json 为同等条件基线；
   对照结果写入 contest/BoardCraft/handoff/对照结果_模板.json 与 对照结论_模板.md。
3. 原云端工程只读，不修改；另建独立本地工程（建议 BoardCraft_D_0_20mA_Codex_复现）
   与独立产物目录 examples/D_0_20mA/repro_codex/，不覆盖 A 组 evidence/、frames/、GIF。

【场景与目标】
- 目标：重新绘制该考试板的电路原理图与 PCB，并生成「一步一步绘制」的过程动图。
- 是"重新绘制/复现"，不是复制工程文件、不是静态拼贴。
- 能力边界：低压嵌入式/模拟电流输出板；高压、隔离、DDR、专项 RF/FPC 不在范围内。

【器件与依据】
- 依据阶段一真实读取的只读快照：evidence/原理图_逐脚网表与DRC.json、
  PCB_统计与DRC.json、raw_schematic.json、raw_pcb.json、raw_source_sch_primitives.json、
  网表_JLCEDA.json、网表_Protel2.net（均在 examples/D_0_20mA/evidence/ 下）。
- 基线：原理图 78 器件 / 265 引脚项 / 45 网络；PCB 2 铜层 / 78 器件 / 401 走线 /
  73 过孔 / 2 铺铜 / 板框 layer 11 闭合。逐脚网名、坐标、位号不得擅自改名或增删。
- 原理图须做功能模块区分（SCH-26 按功能分框 14 个矩形 + 中文功能标题文字提醒）：
  TYPE-C接口 / DC-DC升压 / LDO降压 / USB转串口 / OLED显示 / 分立器件电流输出 /
  主控 / 功能按键 / 晶振 / 集成芯片电流输出 / 集成芯片 / 电压采集 / ADC / M3螺丝孔；
  模块框互不重叠（重叠对 0）。

【规则与约束】
- 使用 boardcraft-contest v1.0.0（SKILL.md）与底座 boardcraft v3.0.2；
  按「按任务读取」路由 references/（SCH-01~34、CERT-*、task-routing-lite、
  eda-cli-driving、evidence-loop、power-ground、verification）。
- 工具链：JLCEDA Pro 4.1.128.eafc08c8（国内版）、CLI lceda-pro、半离线本地工程执行。
- 板框画在 layer 11 (BOARD_OUTLINE)，用 pcb_PrimitivePolyline，闭合。
- 每根 WIRE 组恰好一个网名（CERT-SCH-07），用 tools/check_sch_netname_uniqueness.js 回读校验。
- 原云端工程只读；非原创，电路归属云端署名；考试规定网页端，本例为离线复现学习用途，
  非考试提交。

【逐步操作】
- 按 SKILL.md 核心工作流执行：读现状 → 需求-依据-验收映射 → 路由规则 →
  CLI 驱动执行 → DRC 门禁 → 证据归档。每步判据不满足就停在原地报告缺口，不越级宣称通过。
- 原理图：放件 → 功能分区标题与分框 → 连线 → 网名核对 → DRC。
- PCB：板框 → 布局（器件逐批落位）→ 非 GND 布线 → GND 铺铜 → DRC/泪滴。
- 全过程录成分步 GIF：每帧 = 一次真实操作后的 EDA 画布截图
  （getCurrentRenderedAreaImage / CLI screenshot），不回放静态拼贴。
  **PCB 段必须包含"布局过程"与"布线过程"**（分批落位、分批走线、铺铜覆铜），
  不能只给"布局完成 / 布线完成"两张结果帧。
- 录制结束强制还原成品并校验计数、DRC、飞线与录制前一致。

【验收证据】
- 原理图 DRC：0 error / 0 fatal（warn 逐条分类说明，不宣称 0 warning）。
- SCH-26 功能分框 14 个矩形，模块框重叠对 0。
- PCB DRC：pcb_Drc.check(true,false,true)（第三参数=连通性开关，必须 true）
  完整口径 0 组 0 条；startCalculatingRatline() 后 getRatlines().total = 0；
  45 网络全部连通；逐脚网表与原理图一致（去重后）。
- 分步 GIF：真实画布截图、帧哈希全部唯一、含原理图绘制 + PCB 布局 + PCB 布线过程，
  帧清单 manifest.json 记录每帧动作与明细。
- 交付：独立产物目录下的 evidence/（逐脚网表、DRC、图元统计、阶段截图）、
  gif_frames/manifest.json、分步 GIF、验收 JSON；再回填对照模板。
- 诚实边界：DRC 通过仅代表设计规则层面；样机/SMT/Gerber/制造/带载/温升/纹波/EMC
  一律未验证；未通过项如实标注，不用"零错误"代替电气正确性。
```

---

## 与 A 组原始要求的等价性核对

| A 组原始要求（分散在多轮） | 本提示词对应位置 |
|---|---|
| "重新绘制电路原理图和 PCB 并生成绘制过程的动图" | 【场景与目标】+【逐步操作】 |
| "电路原理图要绘制功能模块 / 功能模块区分和文字提醒" | 【器件与依据】SCH-26 分框 14 + 中文标题 |
| "原理图没有通过 DRC 报错…PCB 也没有通过 DRC 检查，不算完成任务" | 【验收证据】原理图 0 error/0 fatal + PCB check(true,false,true) 0 组 0 条 |
| "需要一步一步绘制电路原理图和 PCB 过程的 GIF 文件" | 【逐步操作】每帧真实截图 + 帧清单 |
| "PCB 没有连线和布局的过程，补充上" | 【逐步操作】PCB 段必须含布局过程与布线过程 |
| "32 帧导出成 GIF" | 【验收证据】分步 GIF + 帧哈希唯一（帧数作为结果指标记录，不预设为达标值） |
| 用户强调功能模块区分/文字提醒 | 【器件与依据】+【验收证据】分框重叠对 0 |

> 注意：帧数 32、器件 78、走线 484 等是 **A 组的结果指标**，不是给 B 组预设的"必须相同"达标值；B 组按同等判据自行完成并如实回填，用于对照，不要求数字完全一致。
