# 实例 D 复现对照实验 · 交接包（WorkBuddy → Codex）

> **用途**：记录当前实例（例子 D）由 **WorkBuddy 的 Hy4 glash 模型**（用户原话，疑为 Hy4 Flash / 混元快速版笔误，未擅改）完成这一事实，并为下一步「让 Codex 使用 BoardCraft、在**同等条件**下再次重新复现实例 D」做好交接准备。
>
> 本目录是**只读交接层**：只写可复核的文件状态、判据与路径，不写会话上下文。A 组基线已冻结，B 组产物须写入独立目录，不覆盖 A 组证据。
>
> 生成时间：2026-12-16 · 交接前 git HEAD：`ca1e195`

---

## 0. 一句话结论

- **当前实例 = 例子 D**（`examples/D_0_20mA/`，0-20mA 电流输出板重画，验收项 **G-18**）。
- 它是仓库内唯一完整闭环的复现实例：原理图 + PCB 重画、DRC 门禁全过、**32 帧含布局/布线过程**的分步 GIF。
- 例子 E 是另一道考证练习题（STM32G474RET6）且 PCB 完整口径 DRC 未清零，**不是**本次对照标的。
- A 组执行者：**WorkBuddy · Hy4 glash**；B 组：**Codex · 使用 BoardCraft**。自变量只有宿主/模型与 Agent 实现，其余条件必须对齐（见 §2）。

---

## 1. 交接包文件清单

| 文件 | 作用 | 谁读 |
|---|---|---|
| `README.md` | 本文件：实验定义、同等条件、开工步骤、隔离约定 | Codex / 用户 |
| `基线_实例D_A组.json` | A 组机器可读基线：身份、版本、验收口径、量化结果、证据路径、口径陷阱 | Codex |
| `给Codex的任务提示词.md` | **与 A 组等价**的可复制任务提示词（保证"同等条件"） | Codex / 用户 |
| `对照结果_模板.json` | B 组逐项回填的结果模板（含达标判定列） | Codex 填 |
| `对照结论_模板.md` | B 组写结论的 Markdown 模板（含诚实边界） | Codex 填 |

A 组全部证据在 `../examples/D_0_20mA/`（尤其 `evidence/`），**不在本目录复制**，通过路径引用，避免双份真相源。

---

## 2. "同等条件"的严格定义（本交接的核心）

对照实验是否有效，取决于条件是否对齐。分三类：

### 2.1 控制变量（B 组必须与 A 组一致，否则对照无效）

| # | 维度 | A 组取值 / 约束 | B 组要求 |
|---|---|---|---|
| C-1 | 复现对象 | 原云端工程 `孟庆瑶-10887693A-0-20mA 电流输出板`，uuid `d4bf8e61…`，teamUuid `eaa822d2b15440c59c90489f4ca61fcf` | 同一原工程/同一份只读快照，不得换题、不得改用例子 E |
| C-2 | 输入资料 | `evidence/原理图_逐脚网表与DRC.json`、`PCB_统计与DRC.json`、`raw_schematic.json`、`raw_pcb.json`、`raw_source_sch_primitives.json`、`网表_JLCEDA.json`、`网表_Protel2.net` | 从同一批只读文件起步；原工程**只读不修改** |
| C-3 | 任务要求 | 重新绘制原理图与 PCB；原理图须功能模块区分 + 文字提醒；DRC 通过；**一步一步绘制过程的 GIF**，PCB GIF 必须含**布局与布线过程** | 逐字等价，见 `给Codex的任务提示词.md` |
| C-4 | 规则体系 | boardcraft-contest v1.0.0（`../SKILL.md`）+ 底座 boardcraft v3.0.2；SCH-01~34、CERT-*、G-06/G-18 | 使用同一 BoardCraft 版本与规则文档，不新增/放宽规则 |
| C-5 | 工具链 | JLCEDA Pro `4.1.128.eafc08c8`（国内版）；CLI `lceda-pro`（`E:/Software/lceda-pro/lceda-pro.exe`）；配置目录 `E:/LCEDA-Pro` | 同一客户端与 CLI 版本；同一半离线执行模式 |
| C-6 | 验收口径 | 原理图 `0 error/0 fatal`；SCH-26 分框 14 个；PCB `pcb_Drc.check(true,false,true)` = 0 组 0 条；`getRatlines().total = 0`；45 网络全连通；逐脚网表与原理图一致 | **同一口径、同一签名**，不得用更松的 DRC 参数或跳过连通性 |
| C-7 | GIF 判据 | 真实 EDA 画布截图、帧哈希全部唯一、含原理图绘制 + PCB 布局 + PCB 布线过程 | 同类证据，帧唯一性可校验 |
| C-8 | 诚实边界 | 未验证项如实标注；原工程未改、非原创、归属云端署名；DRC 通过≠电气验证 | 同样不得把未测项报为通过 |

### 2.2 自变量（本次对照要观察的差异，允许不同）

| # | 维度 | A 组 | B 组 |
|---|---|---|---|
| V-1 | 执行宿主 | WorkBuddy | Codex |
| V-2 | 模型 | Hy4 glash（用户原话） | Codex 所用模型（**请在 `对照结果_模板.json` 中如实填写确切名称**） |
| V-3 | Agent 实现 | WorkBuddy 的会话/脚本编排 | Codex 的编排、脚本、返工策略 |
| V-4 | 过程量 | 四次返工、`evidence/` 下大量中间脚本 | 允许的返工次数、耗时、脚本数量由 B 组如实记录 |

> V-1～V-4 之外任何差异（换输入、放宽 DRC、改用现成 GIF 拼贴、跳过布局/布线过程帧）都构成条件不对等，须在对照结论中显式声明，不可默认等价。

### 2.3 因变量（对照要看的结果指标）

完成度（原理图 DRC / 功能分框 / PCB DRC / 飞线 / 网络连通）、GIF 帧数与过程帧覆盖、录制后还原校验、返工次数、耗时、证据完整性、诚实边界执行度。逐项落在 `对照结果_模板.json`。

---

## 3. 口径陷阱（A 组踩过，B 组务必沿用同一判据）

1. **`pcb_Drc.check` 第三参数是连通性开关**。原工程 `PCB_统计与DRC.json` 里 `drcErrors:0` 来自 `check(...,false)`，实为未开连通性；A 组发现原工程漏布 VBUS/+3V3/+12V。**必须用 `check(true,false,true)`**，第三参数 false 的 0 不算通过。
2. **严格布尔门禁会把 warning 计入 false**。原理图按「0 error/0 fatal + warn 逐条分类说明」口径，不用 `check(true,false,false)` 的布尔结果当"通过"。
3. **连通性基于内部连接树，不是纯几何**。几何端点命中仍可能 `disconnected`；`pcb_Net.setNetlist()` / `pcb_Document.importChanges()` 都修不了，必须按 `getRatlines()` 飞线清单实补走线。
4. **板框必须在 layer 11 (BOARD_OUTLINE) 且用 `pcb_PrimitivePolyline`**，不能用 `pcb_PrimitiveLine` 画在别的层，否则画布/自动布线/铺铜连锁失败。
5. **PCB 内部坐标单位是 mil**；原理图网名标签/端点落 5 源单位整数网格，半格坐标触发 `NETOBJECTONGRID`。
6. **每根 WIRE 组恰好一个网名**（CERT-SCH-07）：同名重复多次会生成多个 `Name`、报 `ONENETNAME`，并使 PCB 导入后 GND 焊盘错网。工具 `../tools/check_sch_netname_uniqueness.js`。
7. **画布重绘只有"关闭并重开标签页"可靠**；重开渲染的是上次保存版本，故每帧前先 `pcb_Document.save()`；删除走线延迟生效，清场须多轮循环到 0。
8. **共线走线会被 EDA 自动合并**（492→484），用铜长守恒 + 逐网络长度零差异判等价，不按段数硬比。
9. **PDF/表格分隔符易误读**：`|` 常是列分隔符（例子 E 曾把 `30mm` 读作 `3|0mm`）；遇坐标先回看原始页。
10. **原理图网名变更后**，PCB 须 `pcb_Document.importChanges(undefined,true)` 重导并回读网表/铺铜网络（`pcb_Net.setNetlist` 返回 true 不代表已应用）。

---

## 4. 给 Codex 的开工步骤（建议顺序）

1. **读交接层**：本目录全部文件 + 工作区根 `HANDOFF.md`（双宿主共用交接层）+ 根 `AGENTS.md`。
2. **读 BoardCraft**：`../SKILL.md`、`../provenance.json`、`../references/`（按 SKILL.md「按任务读取」路由）、`../examples/README.md`、`../examples/D_0_20mA/README.md`。首次回复按 AGENTS.md 要求声明「正在使用 boardcraft v<版本>；本次适用：<规则/阶段>」。
3. **确认同等条件**：以 `基线_实例D_A组.json` 的 C-1～C-8 为准；使用 `给Codex的任务提示词.md` 作为等价任务输入。
4. **接 EDA**：`lceda-pro activate` 重连桥接（隔天/断开时）；确认 `4.1.128.eafc08c8` 与半离线模式；原云端工程保持只读。
5. **独立产物目录**：B 组所有新工程与证据写入 `../examples/D_0_20mA/repro_codex/`（或用户指定目录），**不写入 A 组的 `evidence/`、`frames/`、根目录 GIF**。本地 EDA 工程建议命名 `BoardCraft_D_0_20mA_Codex_复现`，与 A 组工程区分。
6. **按 SKILL.md 核心工作流执行**：读现状 → 需求-依据-验收 → 路由规则 → CLI 驱动 → DRC 门禁 → 证据归档；每步判据不满足就停在原地报告缺口，不越级宣称通过。
7. **录制分步 GIF**：含原理图绘制、PCB 布局、PCB 布线过程；帧哈希唯一；录制后强制还原成品并复核计数/DRC/飞线与录制前一致。
8. **回填对照**：填 `对照结果_模板.json` 与 `对照结论_模板.md`，逐项给出证据路径与未验证项。
9. **留痕**：按 §5 隔离约定提交 git，不改写 A 组历史。

---

## 5. 隔离约定（沿用根 `HANDOFF.md` 双宿主机制）

| 项 | 约定 |
|---|---|
| A 组证据 | `examples/D_0_20mA/**` 为已冻结基线，**只追加不重写历史**；B 组不得覆盖/删除 |
| B 组产物 | `examples/D_0_20mA/repro_codex/**`（或用户指定），自含 `evidence/` + `gif_frames/manifest.json` + 分步 GIF + 验收 JSON |
| 交接总线 | Git 提交 + 根 `HANDOFF.md` + 本目录；不依赖自动共享上下文 |
| 规则公约数 | 根 `AGENTS.md` 保持中立，两边原生读取，不写宿主专属路径 |
| 宿主配置 | Codex 侧 `~/.codex/`、`~/.codex/skills/boardcraft` 由 Codex 维护；WorkBuddy 不改写；反之亦然 |
| Skill 源 | 底座 `~/.codex/skills/boardcraft` 为单一源；参赛版规则在 `contest/BoardCraft/` 仓库 |
| 提交 | 只追加不重写；B 组提交信息建议含 `repro-D-codex` 便于筛选 |

---

## 6. 交接检查清单

**开工前**
- [ ] 已读根 `HANDOFF.md` / `AGENTS.md` / `../SKILL.md` / `../provenance.json`
- [ ] 已读 `基线_实例D_A组.json` 与 `给Codex的任务提示词.md`
- [ ] 已确认 C-1～C-8 控制变量（含 CLI/EDA 版本、DRC 签名、GIF 判据）
- [ ] 已确认模型名（用户原话 'Hy4 glash' 的准确写法）并在模板中如实填写 B 组模型
- [ ] 已建立 B 组独立产物目录，原云端工程只读

**收工后**
- [ ] 逐项回填 `对照结果_模板.json`（含达标判定与证据路径）
- [ ] 写 `对照结论_模板.md`，未验证项如实标注
- [ ] B 组产物已提交 git，A 组证据未被改写
- [ ] 根 `HANDOFF.md` 已追加本次接手状态（当前主线/做到哪步/新证据路径/未验证项/下一步）

---

## 7. 诚实边界

- A 组「DRC 通过」仅代表**当前 EDA 版本与当前修订**下的设计规则层面通过，不等于电气功能已验证。
- 未做样机实测、SMT 装配核查、Gerber/制造规则核查、带载/温升/纹波/EMC 测试。
- 原云端工程无法直接落盘为本地 `eprj3`，仓库交付的是证据/截图/GIF/脚本，不含本地工程文件夹。
- 本例为初级考试板重画，非原创，原电路归属云端工程署名；离线复现不等于正式考试提交（考试规定网页端）。
- 「同等条件」是**尽量对齐**而非完全相同：工具链小版本、EDA 会话状态、云端数据快照时序可能存在客观差异，任何不对等项须在对照结论中显式声明，不得默认等价后直接比较优劣。
