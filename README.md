<div align="center">

# BoardCraft — 规则驱动的 AI 硬件设计

[English](README_EN.md) · **简体中文**

![license](https://img.shields.io/badge/license-CC%20BY--SA%204.0-blue.svg)
![status](https://img.shields.io/badge/status-%E5%BC%80%E5%8F%91%E4%B8%AD-orange.svg)
![contest](https://img.shields.io/badge/contest-%23%E5%98%89%E7%AB%8B%E5%88%9BEDA%20AI%E7%94%9F%E6%80%81%E7%83%AD%E8%BA%AB%E8%B5%9B-red.svg)
![commits](https://img.shields.io/badge/commits-30%2B-brightgreen.svg)
![eda](https://img.shields.io/badge/EDA-JLCEDA%20Pro%20v4.1.128-blueviolet.svg)

> 把硬件工程规则固化成可路由、可验收的知识库，让 AI 用嘉立创EDA CLI 画图时自动遵循规则，并把「需求—依据—验收」逐条留痕。

</div>

> 参赛项目｜赛道：AI Agent 赛道（Agent / Skill / Workflow）
> 统一参赛话题：`#嘉立创EDA AI生态热身赛`
> **项目立项日：2026-12-11**（= 报名立项提交日 = 本仓库创建日）；项目层所有日期自本日起计算
> 报名表单项目名：**BoardCraft**｜独立 skill 标识：`boardcraft-contest`（同一项目，见 `报名立项文案.md` 第二节）
> **官方赛事窗口**：报名立项与作品提交时间 2026-12-03 至 2027-02-12（外部事实，不随项目日期变更）；报名状态 **主办方审核中**；**本项目自 2026-12-11 起开发中**
> 入口 `SKILL.md`；合规说明见 `参赛标的与合规声明.md`；真实来源见 `provenance.json`；开发连续性见 `赛事开发时间线.md`

## 目录

- [它解决什么问题](#它解决什么问题)
- [一图看懂项目](#一图看懂项目)
- [安装与运行](#安装与运行)
- [测试案例（4 个）](#测试案例4-个)
- [提示词示例库与绘制能力工具](#提示词示例库与绘制能力工具)
- [实例全过程 GIF（本页直接预览）](#实例全过程gif本页直接预览)
- [实证作品：STM32F103C8T6 最小系统](#实证作品stm32f103c8t6-最小系统)
- [目录结构](#目录结构)
- [许可与来源](#许可与来源)
- [参赛信息与当前状态](#参赛信息与当前状态)

BoardCraft 是一个面向嵌入式原理图 / PCB 设计的 Agent Skill。它把硬件工程规则固化成可路由、可验收的知识库，让 AI 在调用嘉立创EDA CLI 绘图时自动遵循这些规则，并把"需求—依据—验收"逐条留痕。

**参赛作品主体**：STM32F103C8T6 最小系统实战工程（5V/SWD/USB/串口、5 功能分区、15 关键网名、DRC 0 error）、"纯 CLI 裸画 vs 规则驱动"对比实证方法、以及可运行的验证套件。该主体于立项日 2026-12-11 纳入本项目范围，**其原始产生日期（2026-12-08 / 12-10）如实保留、不改写**。规则库本身作为方法论底座依赖，来源与许可完整披露，不作为已有项目直接参赛。

**本项目不修改嘉立创EDA 本身**：BoardCraft 不是 EDA 插件，不出现在 EDA 菜单里。它工作在 Agent 层，通过 CLI 驱动 EDA，规则与证据落在工作区文件中。

## 它解决什么问题

用纯 CLI 指令画图只能保证"连通"，无法保证"设计得好"：元件散落、导线交叉、网名压字、电源脚漏连。BoardCraft 补上规则层：

- 布局规则（SCH-23～27）：功能分区、对齐避让、不遮挡、连续同网单标签；
- 连接规则（HW-01～07 / SCH-28～34）：电源树、全电源脚、网名一致、DRC 门禁；
- 验收规则（PCB-V07/V08/V09 等）：规则门禁与 EDA DRC 分别留证。

## 一图看懂项目

### 开发活跃度（真实 git 提交）

下图按天统计本仓库自立项日（2026-12-11）起的提交数，数据取自 `git log`，可用 `python tools/generate_readme_charts.py` 复现。

![开发活跃度曲线](assets/commit-activity.svg)

### 验收状态总览（G-00 ～ G-19）

20 项验收中，19 项「通过 / 已完成」，第 20 项 G-19（例子 E 考证复现）为「已实施（含如实未关闭项）」——其未清零的 DRC 与 warn 见 `目标验收表.md`。箭头标注各阶段的代表性交付，原始逐条结论见 [`目标验收表.md`](目标验收表.md)。

```mermaid
flowchart LR
    subgraph A["立项与合规 · G-00~G-02, G-07~G-12"]
        direction TB
        A1["G-00 赛事期新立项"]:::pass
        A2["G-01 公开仓库可复现"]:::pass
        A3["G-07/G-08 演示动画与话题"]:::pass
        A4["G-09~G-12 许可/表单/接线/日期"]:::pass
    end
    subgraph B["能力与工具 · G-02~G-04, G-13"]
        direction TB
        B1["G-02 3 个可运行测试"]:::pass
        B2["G-03/G-04 路由与 PCB 门禁"]:::pass
        B3["G-13 提示词库 + 5 项绘制能力"]:::pass
    end
    subgraph C["实证与交付 · G-05~G-06, G-14~G-19"]
        direction TB
        C1["G-05/G-06 原理图实证与 DRC"]:::pass
        C2["G-14 例子A 全过程 GIF"]:::pass
        C3["G-15/G-16 例子B 原理图和 PCB"]:::pass
        C4["G-17 例子C 四层对照"]:::pass
        C5["G-18 例子D 重画 32 帧"]:::pass
        C6["G-19 例子E 考证复现 + CERT 规则"]:::pass
    end
    A --> B --> C
    classDef pass fill:#1a7f37,stroke:#116329,color:#fff,font-size:12px;
```

### 例子 D 的 PCB DRC 收敛（205 → 0）

完整口径 `check(true, false, true)`（含连通性）下的真实收敛过程。中间「补线」阶段从 2 升到 4，是因为补齐飞线时暴露新的未连通项，随后一次修复归零——如实呈现、不修饰为单调下降。

![DRC 收敛曲线](assets/drc-convergence.svg)

> 图表数据均可核验：活跃度来自 `git log`；DRC 序列来自 [`例子 D README 第 4.1 节`](examples/D_0_20mA/README.md)；验收结论来自 [`目标验收表.md`](目标验收表.md)。

## 安装与运行

### 环境
- Windows，Python 3.10+（本项目实测 3.13.14）；
- 嘉立创EDA 专业版桌面客户端 v4.1.70+（本项目实测 v4.1.128），已安装 easyeda-cli skill；
- 已打开一个 EDA 窗口（CLI 通过本地桥接驱动它）。

### 安装 boardcraft skill
把 `boardcraft/` 技能目录放到宿主 Agent 的 skills 目录之一：
- WorkBuddy：`~/.workbuddy/skills/boardcraft`
- Codex：`~/.codex/skills/boardcraft`

（本项目里两者是指向同一实体的目录联接，实体位于 `E:\Software\WorkBuddy\skills\boardcraft`。）

### 运行测试案例

进入本目录（`cd contest/BoardCraft`）后执行：

```bash
python tests/test_route_rules.py
python tests/test_pcb_stage.py
python tests/test_schematic_drc_evidence.py
python -m unittest tests.test_design_capabilities -v
```

各案例的预期结果见下方"测试案例"和 `目标验收表.md`。

## 测试案例（4 个，均可运行）

| # | 案例 | 运行命令 | 预期结果 |
|---|---|---|---|
| 1 | 规则自动路由 | `python tests/test_route_rules.py` | 10 个用例全部 OK，退出码 0 |
| 2 | PCB 阶段门槛校验 | `python tests/test_pcb_stage.py` | 1 个用例 OK，退出码 0；缺证据时正确判失败 |
| 3 | 原理图 DRC 实证核对 | `python tests/test_schematic_drc_evidence.py` | 从 `SCHEMATIC_REVIEW.md` 解析 DRC 记录：0 error / 0 短路 / 11 warn，且 15 个关键网名齐全 |
| 4 | 绘制能力工具自测 | `python -m unittest tests.test_design_capabilities -v` | 14 个用例 OK：封装引脚映射 / 端点转角规则 / PCB-V07-V08 证据 / step-capture 清单 |

案例 1、2 直接复用 boardcraft v3.0.2 自带测试（位于 `<skill>/scripts/`），本项目以复制方式纳入并原样运行；案例 3、4 是本项目新增：案例 3 核对真实 STM32 工程的 DRC 证据文件，案例 4 自测 `tools/design_checks.py` 的四项绘制能力。均无需 EDA 在线。

## 提示词示例库与绘制能力工具

- [`examples/`](examples/README.md)：五个递进例子的**详细提示词**（可直接复制）+ 需求—依据—验收映射 + 逐步操作清单 + 录制分镜——A 按键控制 LED（基础）、B STM32 最小系统（进阶）、C GD32 四层对照（叠层/差分）、D 0-20mA 电流输出板重画（考试板复现，32 帧分步 GIF）、E STM32G474RET6 开发板（初级考证练习题二复现，16 功能模块分框 + 规则补充）。
- [`tools/`](tools/README.md)：四项绘制能力工具——封装/引脚映射回读校验、网名/端点/转角规则脚本化、PCB-V07/V08 证据自动化、step-capture 录制清单。针对的是现有教学/实战工程暴露过的真实短板，只做检查与留证，不修改工程。
- **真实全过程 GIF（五例全部完成）**：A/B/C/D/E 五例均已把 EDA 里原理图+PCB 每一步真实操作抓成帧序列再合成 GIF，取代旧的 8~12 帧"逐段回放"。A 为 10 帧；B 为原理图 10 帧 + PCB 5 帧；C 为双/四层对照 + 四层布线；D 为 **32 帧**（原理图 14 + PCB 布局 9 + PCB 布线 9，1600×1000）；E 为 **18 帧**（PCB 空板 → 布局 8 批 → 布线 8 批 → 铺铜成品，1600×1000）。每帧均为真实画布/2D 预览截图，帧哈希唯一。状态见 `目标验收表.md` G-14～G-19。

## 实例全过程 GIF（本页直接预览）

五例全过程 GIF 随仓库交付，以下动图可在本页直接预览；每帧均为真实 EDA 画布 / 2D 预览截图，非静态拼贴。

**例子 A · 5V 按键控制 LED**（10 帧，PCB DRC 0）

![例子 A 全过程](examples/A_Button_LED/全过程录制.gif)

**例子 B · STM32F103C8T6 最小系统**

原理图全过程（10 帧，15 网名 / DRC 0 error）：

![例子 B 原理图全过程](examples/B_STM32_MinSys/全过程录制.gif)

PCB 全过程（5 帧，259 线 / 36 孔 / DRC 0）：

![例子 B PCB 全过程](examples/B_STM32_MinSys/PCB全过程录制.gif)

**例子 C · GD32E230 双/四层对照**

双/四层对照：

![例子 C 双四层对照](examples/C_GD32_4Layer/双四层对照.gif)

四层布线过程：

![例子 C 四层布线过程](examples/C_GD32_4Layer/四层布线过程.gif)

**例子 D · 0-20mA 电流输出板重画**（32 帧分步：原理图 14 + PCB 布局 9 + PCB 布线 9，1600×1000）

![例子 D 分步绘制全过程](examples/D_0_20mA/evidence/D_分步绘制全过程.gif)

**例子 E · STM32G474RET6 开发板（初级考证练习题二复现）**（18 帧分步：PCB 空板 → 布局 8 批 → 布线 8 批 → 铺铜成品，1600×1000）

![例子 E 分步制作全过程](examples/E_STM32G474RET6/evidence/E_分步制作全过程.gif)

> 例子 E 为离线复现学习用途，非考试提交（考试规定网页端）。原理图按 16 个功能模块分框 + 中文标题（[画布截图](examples/E_STM32G474RET6/evidence/原理图_16功能模块.png)）；规则缺口已补入 `references/cert-exam-rules.md`（CERT-*）并修订 `SKILL.md`。PCB 飞线 0；完整口径 DRC 剩 5 条 USB 安装槽间距 + 1 条 Import Changes 网表标记，如实记录于 `evidence/DRC残留处置记录.md`。

**项目演示动画**（约 15.5 秒循环）

![BoardCraft 演示动画](demo.gif)

## 实证作品：STM32F103C8T6 最小系统

用 BoardCraft + CLI 在嘉立创EDA 里真实建的工程。证据副本随仓库一并交付，位于 `evidence/`（clone 后可直接查看，测试案例3 也读这里的副本）：

- `evidence/DESIGN_EVIDENCE.md`：需求—依据—验收映射表（PWR/CLK/RST/BOOT/DBG/UART/USB/SCH）；
- `evidence/SCHEMATIC_REVIEW.md`：两轮 DRC 记录与最终 0 error / 0 短路 / 11 warn；
- `evidence/schematic_canvas.png`：5 功能分区最终画布；`evidence/schematic_before.png`：改造前对比；
- `evidence/schematic_cli_raw.png`：纯 CLI 裸画效果（无规则约束）对比证据。

原始工程位于作者工作区 `projects/STM32F103C8T6_MinSys_R1/`，本仓库 `evidence/` 为其真实副本。

未验证项（不宣称通过）：无样机实测；USB 信号完整性、SI/PI、PCB 制造规则未做；ONENETNAME 警告未压到零；USB-C CC 下拉未实际放置。

## 目录结构

```
BoardCraft/                          ← 本仓库即一个独立 skill 包 boardcraft-contest
├── SKILL.md                      skill 入口（增量为主体，三段式 description）
├── README.md                     本文件（中文）
├── README_EN.md                  英文版（与本文件互链）
├── 目标验收表.md                  需求—依据—验收
├── 报名立项文案.md                已提交定稿（2026-12-11）+ 名称一致性说明
├── 视频脚本.md                    项目演示脚本（GIF 动画 / MP4 通用）
├── demo.gif                       演示动画（主交付，循环动态图）
├── demo.mp4                       演示视频（备选，带中文配音）
├── 质检与触发边界.md               锻造台流程留痕（复用判定/许可/质检）
├── 参赛标的与合规声明.md            回应规则 02：立项定义、逐条合规、待办
├── 赛事开发时间线.md                立项前开发（原始日期）+ 立项后连续记录 + 推送命令
├── LICENSE.txt                    CC BY-SA 4.0（底座原许可）
├── provenance.json                项目真实来源：立项日 2026-12-11，继承内容标注 inherited_on
├── assets/                        图表与底座模板
│   ├── commit-activity.svg         开发活跃度曲线（脚本生成）
│   ├── drc-convergence.svg         例子D DRC 收敛曲线（脚本生成）
│   └── DESIGN_EVIDENCE.md         底座归因模板（原样复制+来源标注）
├── examples/                      五个递进例子的提示词库与全过程证据（A/B/C/D/E）
├── tools/                         四项绘制能力工具 + step-capture + 图表生成脚本
├── profiles/catalog.json          案例1 依赖：规则路由目录（底座原样复制）
├── references/                    规则参考
│   ├── eda-cli-driving.md         本项目新增：CLI 画布级驱动经验
│   ├── evidence-loop.md           本项目新增：需求—依据—验收闭环
│   ├── task-routing-lite.md       本项目新增：精简规则路由
│   ├── cert-exam-rules.md         本项目新增：考证复现实战增量规则（CERT-SCH/PCB/WORKFLOW）
│   ├── task-routing.md            底座归因（原样复制+来源标注）
│   ├── schematic-style.md         底座归因
│   ├── power-ground.md            底座归因
│   ├── verification.md            底座归因
│   └── sources.md                 底座归因
├── scripts/README.md              脚本目录说明（测试脚本在 tests/）
├── evidence/                      STM32 实证证据副本（clone 后可查看/复现）
│   ├── DESIGN_EVIDENCE.md
│   ├── SCHEMATIC_REVIEW.md
│   ├── schematic_canvas.png
│   ├── schematic_before.png
│   └── schematic_cli_raw.png
└── tests/
    ├── test_route_rules.py         案例1：boardcraft 自带（归因依赖）
    ├── test_pcb_stage.py           案例2：boardcraft 自带（归因依赖）
    ├── check_pcb_stage.py          案例2 依赖：boardcraft 自带
    ├── route_rules.py              案例1 依赖：boardcraft 自带
    ├── test_schematic_drc_evidence.py  案例3：本项目新增
    └── test_design_capabilities.py 案例4：本项目新增，四项能力自测
```

> **日期口径**：项目层日期一律自 2026-12-11 起（立项日 = 报名提交日 = 仓库创建日）。继承内容的原始产生日期（2026-12-08 / 12-10）如实保留并在 `provenance.json` 标注 `inherited_on=2026-12-11`，**不改写为立项日**——改写属规则 03「材料造假」。`provenance.json` 同样如实保留底座 v3.0.2 的真实日期（2026-11-01 / 11-19）与官方赛事窗口（2026-12-03 至 2027-02-12）。

## 许可与来源

BoardCraft 及其文档、辅助代码采用 **CC BY-SA 4.0**（见 `LICENSE.txt`）。版权与来源归属见 `<skill>/references/sources.md` 与 `CHANGELOG.md`。本参赛材料包为 BoardCraft 的适配与演示，按同一许可共享，并保留原作者署名。厂商资料与外部插件不在许可范围内，其权利归各自作者。

## 参赛信息与当前状态

- **已提交（2026-12-11）**：姓名 孟庆瑶、电话 158\*\*\*\*4851（脱敏）、赛道 AI Agent 赛道、项目名 BoardCraft、模型厂商腾讯（混元/WorkBuddy）与 OpenAI（Codex）、已勾选同意条款。逐字段见 `报名立项文案.md` 第一节。
- **官方赛事窗口**：2026-12-03 至 2027-02-12；本项目报名立项提交 2026-12-11，**作品尚未提交**（截止 2027-02-12）。
- **报名状态**：主办方审核中（客观事实）。
- **开发状态**：2026-12-11 起**开发中**（用户已确认解除冻结）。
- **公开仓库**：<https://github.com/mengqy2022/BoardCraft>（Public，2026-12-11 赛事期内新建；截至 2026-12-16 30+ 条提交，与 `origin/main` 同步；干净 clone 后三条测试命令复跑 3/3 通过）。
- **演示动画**：主交付 `demo.gif`（960×540，约 15.5 秒循环动态图，413 KB，含标题淡入/擦除揭示/打字机/逐条点亮动画，无声音）；备选 `demo.mp4`（约 105 秒，H.264/AAC 1280×720，带中文配音）。脚本见 `视频脚本.md`、素材来源与制作口径见 `视频说明.md`；发布时简介须含 `#嘉立创EDA AI生态热身赛`。
- **待办**：发布演示动画、在 2027-02-12 前提交作品（若赛事明确要求视频文件格式，用 `demo.mp4`）。
- **待本人核实**：非嘉立创集团员工自查、赛事社群入群。
