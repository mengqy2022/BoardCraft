---
name: boardcraft-contest
description: 赛事期间新立项的硬件设计 Agent Skill，用于嘉立创EDA 原理图实战：把工程规则转成可路由、可验收的判据，经 CLI 驱动画布级 API 绘图并跑 DRC，形成需求—依据—验收证据闭环。当用户要用 AI 画 STM32 等低压嵌入式最小系统、要证明一张原理图"设计得好且可核验"、或要复现赛事实证作品时使用。高压、隔离、DDR 与专项 RF/FPC 不在本版实战范围。方法论底座为作者自有的 boardcraft v3.0.2（CC BY-SA 4.0，见 provenance.json）。
---

# BoardCraft 板匠 · 赛事实战版

调用前先读[能力边界与功能状态](docs/能力边界与功能状态.md)：区分「已实现 / 实验功能 / 计划功能 / 未验证」，不把本 Skill 当作全自动 AI PCB 设计平台或单纯脚本集合。模型兼容性口径见[兼容性矩阵](model-compatibility/reports/compatibility-matrix.md)：宿主级统一条件 E2E 三案例 PASS；2027-01-01 在宿主注入 `CODEBUDDY_CURRENT_MODEL_ID=hy4.1-flash` 下补跑模型级 Case01–03 3/3 PASS（宿主自证、非第三方盲测），OpenAI/Codex 与历史混写轮次仍 `NOT_TESTED`，不以宿主轮次推测模型能力。

打开[离线评审页](review/index.html)，默认显示原创 Pulse R2（[案例 README](examples/F_Pulse_R2/README.md)）。用 `python tools/project_gate.py examples/F_Pulse_R2 --recompute` 重算双层几何和阶段证据，省略工程目录可查 R1 基线（本地归档：examples/F_Pulse/README.md）。历史工程用 `python tools/judge_demo.py` 复核六套对照记录。这两条命令在公开仓因归档证据移出返回退出码 1，须恢复本地归档后执行，公开仓记 `NOT_EXECUTED`。新项目先按下文执行各阶段检查，独立保存布局、首次 DRC、泪滴及重开证据。F 的机械和引脚参数只适用于该板。

本目录是独立的 `boardcraft-contest`。通过嘉立创专业版原生 `lceda-pro` CLI 操作图页与执行 DRC；`python tools/boardcraft.py doctor` 可先检查依赖与 CLI，实机入口按 `--cli` → `LCEDA_PRO_CLI` → `PATH` → 常见安装目录定位 CLI，不依赖单机写死路径。离线工具只读本地证据。无需另装全局 boardcraft、easyeda-api 或 Bridge。

## PCB 布局与布线质量评估

使用[质量评估页](review/quality.html)和[计分说明](docs/PCB质量评估.md)检查连接、布局、供电、信号、布线、制造、丝印和追溯。在受支持的工程上执行 `python tools/quality.py 工程目录 --live --out 新报告目录`，可加 `--plane` 对照底层 GBL 的三次网格结果。加 `--compare 另一工程` 对比设计。先核对约束及适用范围，只有共同制造依据已确认时才使用 `--process`。原理图、PCB、锁定基准、规则和工艺不同或证据不齐时不要凭总分推荐方案。

报告按已获、已核、适用权重同时给出，列明否决项与待核原因。电源线宽不满足项目下限时独立阻断。改变网格原点后数值不稳定的回流估算单列，不据此断言开路。使用 `python tools/quality.py --check` 离线复算归档。质量评估不替代 PCB-V07、PCB-V08、PCB-V09、厂商工艺或样机验证。

## 跨工程电气筛查

拿到单板单页的专业版原生工程，先读取当前工程身份、器件库、板层和网络，运行 `python tools/electrical.py 工程.eprj3 --out 新报告目录`。输出目录放在工程外。按[适用范围](docs/跨工程电气评审.md)为支持的目录结构加 `--live`，以独立副本实查。双层底面地铜可用 `--live --plane` 核对重铺后导出的底层 Gerber。区分已保存的填充区与含轮廓描边的成图铜宽。缺失模型、独立电池、未知电源域、停用层遗留线段及网格不稳定项单列。按设备型号、脚名和连接选择模型，不能套用固定的 U1、U2 或案例负载。

查看[跨工程评审](review/electrical-suite.html)并用 `python tools/electrical.py --check` 复算五份归档。将电气筛查、规则分类、阶段验收、专业版实查与实物验证分开记录。只有归档复算时，明确说明没有本次在线 DRC。

## 打开与交接原生工程

用户需要实际工程时，提供完整工程目录、`.eprj3` 入口与适用的专业版版本。保留 `sch`、`pcb` 和配置文件。编辑使用独立副本。用 [原生工程导航](review/projects.html) 定位 A、原 B、B R2 和 Pulse R1 / R2。按[复验说明](docs/跨板验证.md)使用 `python tools/handoff.py ../Boards.zip` 在临时目录逐份重开并导出这五份工程。仅离线打包用 `--native`，单独标注未执行本次 CLI。分列原理图警告、错误、PCB DRC、飞线、工程证据缺口和生产状态。

核对 B R2（本地归档：examples/B_STM32_R2/README.md） 时运行 `python tools/b_revision.py --check`。先验证供电可达，再检查指定电容焊盘是否有绕行，另核对时钟参考铜和真实回地。只在已确认供电拓扑和器件要求的支路使用这个判据。电源平面或多个供电点须另行建模，几何通过不能替代 PI 和起振验证。

工程含无源晶体、线性稳压器或大电流支路时，先从原生器件、引脚、PCB 和准确料号资料选择适用模型。晶振分开检查负载、标称增益、负阻实测和驱动功率。稳压器分别核查压差、散热、有效电容与 ESR。按焊盘、分支和过孔切分铜路，共用段累加电流，回流另验。缺少偏压曲线、实际负载或制造参数时列出假设和待验证项，不用典型值放行。

B R2 电气复核（本地归档：examples/B_STM32_R2/ELECTRICAL.md） 使用 `python tools/b_electrical.py --check`。仅限绑定的 B R2 快照与物料。新的专业版副本核验可运行 `python tools/live_transfer.py --b-r2 --out ../B-live.json`。跨项目重新确认模型和工况，不沿用此例的限制值。

迁移到其他板时先核实层数、网络域、引脚意义、真实 Track 分配及单位。使用 `python tools/transfer.py --check` 回放已归档 A/B 数据，另一个兼容快照可用 `--folder` 单独诊断。对未覆盖的结构和缺失的回流证据标明待核。检查器通过仅表明归档结果可重复，不能将故障回放当作工程的本次 DRC 或生产批准。

## 工程审查工具的反例验证

新增或修改检查器时，在已验证的基准上构造单一变化。优先复用原生资料的内存副本。记录基准值、边界、触发的具体原因与恢复结果。仅出现异常、摘要不匹配或其他规则先阻断时，不得将目标规则计为检出。确保源文件摘要保持不变。

[故障实验室](docs/故障实验室.md)提供 Pulse 专用的六类反例。运行 `python tools/pulse_lab.py --check` 复验 18 个参数状态。网页导出为操作记录，工程交付仍需独立核验当前版本的规则门禁、真实 EDA DRC 与制造条件。其他工程需先读取自身器件、供电域、网络类及回流要求，禁止直接照搬 Pulse 位号和数值。

## 封装与图纸核对

1. 导入 PCB 前记录准确采购型号、原厂图纸页码、方向、定位基准及公差。涉及新封装或修订时按[图纸核对指南](docs/封装图纸核对.md)配置对应型号，执行 `python tools/land_patterns.py 板文件.epcb2 --profile 图纸配置.json --require USB1 LED1`。按实际任务替换必检位号。全板核查使用 `--all`，报告已查和未覆盖的位号。
2. 图纸工具退出 0 表示所选焊盘与标称几何匹配，1 表示证据不足、覆盖不全或执行失败，2 表示存在尺寸或位置差异。按原厂公差与工艺判断差异。保留原版，项目封装另建身份，核对原理图与 PCB 同步、采购映射、焊盘和 CAM 后重跑 DRC。
3. 核对尺寸与电容预算等设计侧可判定项。只对归档 F 运行 `python tools/live_pulse.py --r2` 在临时副本重查 CLI，使用 `python tools/pulse_preflight.py --r2 --check` 复查尺寸与预算，去掉 `--r2` 检查 R1。**本软件不含投板前实物测试、板厂书面原件、钢网或样件实测功能**，具体硬件的制造验收由责任方另行管理。

**作品身份**：参赛项目 BoardCraft，以 STM32F103C8T6 实战工程与"纯 CLI 裸画 vs 规则驱动"对比实证为主体的增量作品；规则库与自带测试作为作者自有前期底座 boardcraft v3.0.2 的归因依赖（CC BY-SA 4.0），来源见 `provenance.json`，不宣称为本作品新开发内容。**项目立项日 2026-12-11**（= 报名立项提交日 = 仓库创建日），官方赛事窗口 2026-12-03 至 2027-02-12，立项日在窗口内，满足规则 02-1「赛事期间新立项」；即使按内容最早产生日期 2026-12-08 认定，同样在窗口内。继承内容的原始产生日期如实保留，不改写为立项日。**报名状态为主办方审核中，本项目自 2026-12-11 起开发中。**

## 依赖与多宿主安装

**运行依赖**：Python 3.10+；离线必需 `Pillow`、`shapely>=2,<3`、`scipy`（几何与直流地铜复算）；实机另需嘉立创 EDA 专业版原生 `lceda-pro` CLI（或国际版 `easyeda-pro`），按 `--cli` → `LCEDA_PRO_CLI` → `PATH` → 常见安装目录定位；浏览器录制复核另需 `websockets` 与 Chrome/ffmpeg（可选，不影响离线检查）。无需另装全局 `boardcraft`、`easyeda-api` 或 Bridge。

```sh
python -m pip install Pillow "shapely>=2,<3" scipy
python tools/boardcraft.py doctor
```

**安装**：本仓库根目录即 Skill 目录 `boardcraft-contest`，将根目录复制到宿主技能目录并保留 `SKILL.md` 与 `provenance.json`：

| 宿主 | 用户级目录 | 项目级目录 |
|---|---|---|
| WorkBuddy | `~/.workbuddy/skills/boardcraft-contest` | `<workspace>/.workbuddy/skills/boardcraft-contest` |
| Codex | `~/.codex/skills/boardcraft-contest` | `<project>/.codex/skills/boardcraft-contest` |
| Claude Code | `~/.claude/skills/boardcraft-contest` | `<project>/.claude/skills/boardcraft-contest` |

以宿主实际技能加载路径为准；目标已存在同名 skill 时先停下询问，不静默覆盖。模型级接入按 [model-compatibility/README.md](model-compatibility/README.md) 复制 `provider-template.json` 并填写可核验的模型标识；未核验一律保留 `NOT_TESTED`；已核验模型须附 `model_identity_attestation` 说明身份来源与非盲测局限。

**公开仓可执行性双口径**（以公开仓实测为准，归档恢复后跑全量）：

| 范围 | 命令 / 检查 | 公开仓状态 |
|---|---|---|
| 依赖与环境 | `python tools/boardcraft.py doctor`；`tools/boardcraft.py check --coverage`；`check --list --mechanical` | PASS（rc=0） |
| 223/298 单测与 6/14 主检查 | CI 显式 16 模块单测 + `electrical.py --check`、`transfer.py --check`、`pulse_preflight.py --check`、`pulse_preflight.py --r2 --check` | PASS（223/298、6/14） |
| 统一条件 E2E | `python -B tests/agent_e2e/run_agent_e2e.py`（薄入口 → `model-compatibility/run_suite.py`） | 宿主级 3/3 PASS；腾讯 hy4.1-flash 模型级 3/3 PASS（宿主自证），其余 `NOT_TESTED` |
| 修改后 8 项自检 | `python -B tools/selfcheck.py`（`--quick` 仅静态 6 项） | 8/8 PASS；三层分类见 `tests/classification.json` |
| 需本地归档恢复 | `tools/quality.py --check`、`tools/pulse_lab.py --check`、`tools/b_revision.py --check`、`tools/b_electrical.py --check`、`tools/build_review.py --check`、`tools/judge_demo.py`、`tools/project_gate.py examples/F_Pulse_R2 --recompute`、其余 7 个测试模块与 8 条集成检查 | `NOT_EXECUTED`（公开仓 rc=1，不放宽检查器、不伪造 PASS）；归档恢复后为 298/298 + 14/14 基线 |

## 开始与声明

每个相关任务开始（含用户要求继续设计时），先读取本入口、当前 `provenance.json` 与本任务适用参考，在首次进度消息写明"正在使用 boardcraft-contest v<实际版本>；本次适用：<规则/阶段>"。同一任务后续进度无需重复整段；简短问答可在回答开头一句说明。文件缺失或未实际读取时如实说明，不宣称已加载。

交付时用一句话列出版本、实际完成的检查与未验证项，并给出证据路径。使用声明不替代工程检查，也不代表自动执行其他 Skill 或 EDA 工具。

## 核心工作流

按序执行，每步完成判据后才进入下一步；判据不满足时停在原地报告缺口，不越级宣称通过。

1. **读现状**：打开目标工程与图页，读取项目说明、当前画布与已有审查记录，确认工程身份、修订和允许修改范围。判据：能说清工程名、当前图页 UUID、锁定项；用户手动接管后先重读，不重放旧补丁。
2. **立需求—依据—验收**：新板、电气功能或接口变更先用 `references/evidence-loop.md` 的方法建立关键需求→依据/计算→验收映射。判据：每条需求有可核验依据与验收方法；未测项明确标注未验证。纯排版或局部修复只补受影响项。
3. **路由规则**：按 `references/task-routing-lite.md` 从当前工程快照分类任务，生成规则清单。判据：未知项单列，不用网名或频率单值判定高速/RF/FPC；规则清单可逐条追溯。
4. **CLI 驱动执行**：用 `references/eda-cli-driving.md` 的画布级 API 放置元件、连线、跑 DRC。判据：先 `openDocument` + `activateDocument` 打开目标图页再写入；端点与网名标签落在 EDA 网格（实测 5 源单位，别用 447.5 这类半格坐标）；**每根 WIRE 组写入后必须回读其 `Name` 属性并确认恰好 1 个**（CERT-SCH-07），不可用「同名重复多次」当作无害。
5. **DRC 门禁**：运行 `sch_Drc.check(strict)`，按 `references/evidence-loop.md` 分类 error / fatal / 短路 / warn。判据：0 error、0 fatal、0 短路、**0 ONENETNAME**；每条 warn 有分类说明，未压到零的如实记录，不用"零错误"代替电气正确性。考证复现实战追加：按 `references/cert-exam-rules.md` 的 CERT-SCH-05 追求 0 warning，按 CERT-PCB-08 跑 `pcb_Drc.check(true,false,true)` + 飞线 0，按 CERT-WORKFLOW-02 录制含布局/布线过程帧的分步 GIF 并在录制后还原成品复核。原理图网名变更后，PCB 必须用 `pcb_Document.importChanges(undefined,true)` 重导并回读网表/铺铜网络（`pcb_Net.setNetlist` 返回 true 不代表已应用）。
6. **证据归档** 保存原生文件、CLI 导出、阶段快照、实际规则和核验结果。离线测试按公开仓口径运行 223 项（`PYTHONPATH=tests python -B -m unittest test_blue_route_apply test_blue_route_candidate test_boardcraft_live test_check_v09_review test_contest_audit test_design_capabilities test_eda_cli test_eda_driver test_electrical test_p03_gates test_part_discover test_pcb_stage test_quality test_route_rules test_rule_map test_schematic_drc_evidence`）；恢复本地归档后才运行全量 `python -m unittest discover -s tests -p "test_*.py"`（298 项）。未执行的工程检查逐项保留。

## 按阶段执行的检查

| 时点 | 操作与停止条件 |
| --- | --- |
| 读取与分类 | 按 [规则路由](references/task-routing-lite.md) 生成并校验清单。源文件、清单或适用参考改变时重新生成。专项待核须列出。 |
| 原理图完成、导入 PCB 前 | 导出 CLI 网表，运行 `python tools/contest_audit.py pins netlist.json inventory.json`。按[引脚检查](references/easyeda-schematic.md)处理接错电源域、悬空供电脚、接口极性及单脚网络。查准确器件资料后再决定是否改网。 |
| 布局完成、批量布线前 | 保存独立布局快照，执行 [PCB-V07](references/pcb-stage-review.md)。未通过时列出装配空间、回流、去耦和板层选择的缺口，不追认历史通过。 |
| 规则写入与成品重开 | 用 CLI 读回每个网络类的实际成员、Track 及层参数。按 [工具说明](tools/README.md)保存资料，运行 `python tools/contest_audit.py review <案例目录>`。录制了过程动图时加 `--gif`。单独检查当前完整 DRC、规则门禁、飞线和阶段报告。 |

离线状态 `ok` 仅对应已查范围。出现 `failed`、`blocked` 或 `needs_review` 时，报告具体对象与证据，继续可独立完成的检查。原样对照若保留电气错误，明确禁止投板或上电，不覆盖原件。参赛例子的 [约束](profiles/contest-examples.json) 只按项目名精确匹配，考试专属参数不沿用到普通项目。

## 按任务读取

- **建最小系统 / 电气或接口变更**：读 `references/evidence-loop.md`，复用 `assets/DESIGN_EVIDENCE.md` 模板。
- **任务规则分类**：读 `references/task-routing-lite.md`。
- **嘉立创EDA 实时自动化**：读 `references/eda-cli-driving.md`，接口查当前已安装 CLI 文档；API 名不靠记忆，用 `doc api` 现查签名。
- **原理图排版与分区**：读底座归因文档 `references/schematic-style.md`（SCH-01～27、SCH-28～34）。
- **网名唯一性（每次连线后必查）**：读 `references/cert-exam-rules.md` 的 CERT-SCH-07，跑 `tools/check_sch_netname_uniqueness.js` 回读每根导线的网名属性数量并压到 1；重复网名会让 PCB 网表/铺铜网络错乱。
- **考证复现实战（例子 E 起）**：读增量规则 `references/cert-exam-rules.md`（CERT-SCH/PCB/WORKFLOW），并按 `examples/E_STM32G474RET6/规则对照报告.md`（本地归档，不在公开仓）核对考试规则与 BoardCraft 规则差异；冲突时采用 CERT 更严口径并在验收记录写明。
- **电源、GND、去耦**：读底座归因文档 `references/power-ground.md`。
- **核验与交付**：读 `references/evidence-loop.md`；DRC 结果、电气审查、未验证项分开记录。
- **来源与范围** 参赛版规则目录在 `profiles/catalog.json`。上游方法与参赛增量的归属见 `provenance.json`。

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

返回变更摘要、核验结果、未验证项与证据路径。见 `evidence/`、`tests/`、[赛事开发时间线](docs/赛事/赛事开发时间线.md) 和 [参赛标的与合规声明](docs/赛事/参赛标的与合规声明.md)。大网表与源文件留本地比较，历史通过结论只对应历史修订。
