---
name: boardcraft-contest
description: 赛事期间新立项的硬件设计 Agent Skill，用于嘉立创EDA 原理图实战：把工程规则转成可路由、可验收的判据，经 CLI 驱动画布级 API 绘图并跑 DRC，形成需求—依据—验收证据闭环。当用户要用 AI 画 STM32 等低压嵌入式最小系统、要证明一张原理图"设计得好且可核验"、或要复现赛事实证作品时使用。高压、隔离、DDR 与专项 RF/FPC 不在本版实战范围。方法论底座为作者自有的 boardcraft v3.0.2（CC BY-SA 4.0，见 provenance.json）。
---

# BoardCraft 板匠 · 赛事实战版

工作于 Agent 规则层，不是 EDA 插件：不出现在嘉立创EDA 菜单，而是经 CLI 调用画布级 API 绘图、跑 DRC，把规则与证据落在工作区文件里。

**作品身份**：参赛项目 BoardCraft，以 STM32F103C8T6 实战工程与"纯 CLI 裸画 vs 规则驱动"对比实证为主体的增量作品；规则库与自带测试作为作者自有前期底座 boardcraft v3.0.2 的归因依赖（CC BY-SA 4.0），来源见 `provenance.json`，不宣称为本作品新开发内容。**项目立项日 2026-12-11**（= 报名立项提交日 = 仓库创建日），官方赛事窗口 2026-12-03 至 2027-02-12，立项日在窗口内，满足规则 02-1「赛事期间新立项」；即使按内容最早产生日期 2026-12-08 认定，同样在窗口内。继承内容的原始产生日期如实保留，不改写为立项日。**报名状态为主办方审核中，本项目自 2026-12-11 起开发中。**

## 开始与声明

每个相关任务开始（含用户要求继续设计时），先读取本入口、当前 `provenance.json` 与本任务适用参考，在首次进度消息写明"正在使用 boardcraft-contest v<实际版本>；本次适用：<规则/阶段>"。同一任务后续进度无需重复整段；简短问答可在回答开头一句说明。文件缺失或未实际读取时如实说明，不宣称已加载。

交付时用一句话列出版本、实际完成的检查与未验证项，并给出证据路径。使用声明不替代工程检查，也不代表自动执行其他 Skill 或 EDA 工具。

## 核心工作流

按序执行，每步完成判据后才进入下一步；判据不满足时停在原地报告缺口，不越级宣称通过。

1. **读现状**：打开目标工程与图页，读取项目说明、当前画布与已有审查记录，确认工程身份、修订和允许修改范围。判据：能说清工程名、当前图页 UUID、锁定项；用户手动接管后先重读，不重放旧补丁。
2. **立需求—依据—验收**：新板、电气功能或接口变更先用 `references/evidence-loop.md` 的方法建立关键需求→依据/计算→验收映射。判据：每条需求有可核验依据与验收方法；未测项明确标注未验证。纯排版或局部修复只补受影响项。
3. **路由规则**：按 `references/task-routing-lite.md` 从当前工程快照分类任务，生成规则清单。判据：未知项单列，不用网名或频率单值判定高速/RF/FPC；规则清单可逐条追溯。
4. **CLI 驱动执行**：用 `references/eda-cli-driving.md` 的画布级 API 放置元件、连线、跑 DRC。判据：先 `openDocument` + `activateDocument` 打开目标图页再写入；端点严格落在 10 网格；连线后逐条核查网名清单。
5. **DRC 门禁**：运行 `sch_Drc.check(strict)`，按 `references/evidence-loop.md` 分类 error / fatal / 短路 / warn。判据：0 error、0 fatal、0 短路；每条 warn 有分类说明，未压到零的如实记录，不用"零错误"代替电气正确性。考证复现实战追加：按 `references/cert-exam-rules.md` 的 CERT-SCH-05 追求 0 warning，按 CERT-PCB-08 跑 `pcb_Drc.check(true,false,true)` + 飞线 0，按 CERT-WORKFLOW-02 录制含布局/布线过程帧的分步 GIF 并在录制后还原成品复核。
6. **证据归档**：导出画布截图、更新审查记录、跑离线可复现测试。判据：证据文件与 commit 留痕；`tests/` 三条命令本地全绿；clone 后测试案例 3 仍能读到 `evidence/` 副本。

## 按任务读取

- **建最小系统 / 电气或接口变更**：读 `references/evidence-loop.md`，复用 `assets/DESIGN_EVIDENCE.md` 模板。
- **任务规则分类**：读 `references/task-routing-lite.md`。
- **嘉立创EDA 实时自动化**：读 `references/eda-cli-driving.md`，接口查当前已安装 CLI 文档；API 名不靠记忆，用 `doc api` 现查签名。
- **原理图排版与分区**：读底座归因文档 `references/schematic-style.md`（SCH-01～27、SCH-28～34）。
- **考证复现实战（例子 E 起）**：读增量规则 `references/cert-exam-rules.md`（CERT-SCH/PCB/WORKFLOW），并按 `examples/E_STM32G474RET6/规则对照报告.md` 核对考试规则与 BoardCraft 规则差异；冲突时采用 CERT 更严口径并在验收记录写明。
- **电源、GND、去耦**：读底座归因文档 `references/power-ground.md`。
- **核验与交付**：读 `references/evidence-loop.md`；DRC 结果、电气审查、未验证项分开记录。
- **底座完整规则库**：`references/` 中标"底座归因"的文档来自 boardcraft v3.0.2 原样复制；需要 underside 规则编号全表时以底座 `CHANGELOG.md`、`provenance.json` 为准，本 skill 不复制其历史日期。

## 触发边界

命中：用 AI 在嘉立创EDA 画/改原理图并要规则约束与可验收证据；复现或讲解 STM32 赛事实证作品；核对一张原理图的分区、网名、连接与 DRC；按考试说明做**考证复现实战**（原理图功能模块分框 + 中文标题、BOM 选型、PCB 规则/板框/布局/布线/铺铜/DRC 门禁、分步 GIF）。

不命中（交给别处）：打开/关闭 EDA 窗口、CLI 会话管理交给 easyeda-cli；查准确器件参数与电气数值交给数据手册与原厂资料；**考证复现扩展（CERT-PCB-*）之外的** PCB 阻抗、叠层、制造规则本版实战不覆盖；高压/隔离/DDR/专项 RF/FPC 另查专项指南。不抢这些任务的活。

## 红线与降级

- 不伪造时间、日期、来源或验证结果。`provenance.json` 的底座真实日期原样保留，赛事增量用真实日期，任何核查都应能对上 git 历史与证据文件。
- 规则与检查不替代 ERC/DRC/SI/PI 或实测；未运行的检查一律写未验证，不宣称通过。
- 不静默覆盖已有同名 skill；安装时本机若已有 `boardcraft-contest`，先停下询问。
- 修改前留回退点；写操作只针对授权工程，不触碰用户已打开窗口以外的会话，不 close/abort 用户 origin:user 会话。
- 许可：CC BY-SA 4.0，保留底座原署名；厂商资料与外部插件不在许可范围内。

## 交付与证据

返回变更摘要、核验结果、未验证项与证据路径。本作品证据：`evidence/`（DESIGN_EVIDENCE、SCHEMATIC_REVIEW、三张画布 PNG）、`tests/`（3 个可运行测试）、`赛事开发时间线.md`（真实 commit）、`参赛标的与合规声明.md`（规则 02 逐条回应）。大网表与源文件留本地比较，历史通过结论只对应历史修订。
