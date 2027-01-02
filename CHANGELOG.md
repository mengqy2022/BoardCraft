# BoardCraft 参赛版变更记录

> **历史轨迹说明（2026-12-27 C8）**　以下按时间倒序保留，早期变更中涉及的硬件实测、投板门禁与生产阻断措辞仅反映当时历史口径；软件侧现行范围仅为 PCB 绘图与静态设计检查，详见 README 许可表与 `docs/SOURCES.md`。

## 2027-01-02 21:30 · 评审页去重：只保留唯一最新版 review/

- 用户指出 GitHub 上同时存在两版评审页（`review/` 与 `review_v1.2/`），要求只提交最新版。两目录此前逐文件一致，故保留外部链接指向的 `review/` 作为唯一入口（内容即原 v1.2 全部能力），删除重复的 `review_v1.2/`（31 文件）。
- 活跃构建配置同步指向唯一目录：`.gitattributes` 删除 `review_v1.2/** -text`（保留 `review/** -text`）、`tools/build_review_flow.py` 只生成 `review/flow-data.js`、`tools/build_review_v12_scenes.py` 改指向 `review/data.js`。历史条目中的 `review_v1.2` 为当时口径留痕，不改写。
- CDP 实测唯一评审页 **23/23 PASS / 0 JS 异常**（含 3 分钟导览与首屏检查链路流程图）。

## 2027-01-02 19:05 · 评审页首屏：可点击检查链路流程图

- 评审页首屏新增「一图看懂 BoardCraft 检查链路」四节点可点击流程图（`review_v1.2` 与公开仓 `review/` 同步）：`① 任务路由 · 86 条规则映射 → ② 9 条机械判据 → ③ 证据阻断 → ④ 可点击验证`，默认收起明细，可整条折叠，不影响原有导览与 `#case-N` / `#compare` hash 路由。
- 新增 `tools/build_review_flow.py` 从 `profiles/rule_check_map.json` 派生 `review/flow-data.js`（86 条规则 = 目录 68 + 考证 17 + 补充 `PCB-R07`；机械判据 9 条 = offline 6 / live 2 / evidence 1，其余 77 条 manual；附前缀/模块分布与源文件 SHA），杜绝手写示意图数字。
- 节点明细全部指向真实证据：机械判据列 9 条规则 ID / mode / checker；证据阻断节点动态读取 D 例归档检查（`pcb_drc=0`、`ratlines=0` 但 `pin_roles=failed GROUND_TO_POSITIVE U6.7 VSS/VSSA -> +3V3`、`layout`/`final` `blocked`），按钮直达 D 例门禁、规则映射 JSON、故障实验室与 3 分钟导览。
- CDP 逐项点击实测 `review_v1.2` 与公开仓 `review/` 均 **23/23 PASS / 0 JS 异常**（含原 14 项导览与 legacy hash 路由）。

## 2027-01-02 18:55 · P1 先行优化：评委导览、README 门面与高光速览

- 用户确认 P1 软件侧优化可先于 P0 赛事本人操作执行。评审页 `review_v1.2` 新增「评委 3 分钟导览」引导层（`index.html` `#tourBtn`/`#tourBar`、`style.css` `.tour`、`app.js` `TOUR`/`tourGo`/`tourToggle`），默认收起、不干扰原有 hash 路由；展开后依次驱动「① D 例错网（DRC 0/飞线 0 仍检出 U6.7 错接 +3V3）→ ② F R1/R2 焊盘对照 → ③ 去耦铜路追踪 → ④ 故障实验室」。CDP 逐项点击 `review_v1.2` 与公开仓 `review/` 均 **14/14 PASS / 0 JS 异常**，两目录逐文件一致。
- `README.md` / `README_EN.md` 首屏收敛为「B 站主片 + 交互评审页导览 + 故障实验室 + 3 条复现命令」，本地 E 盘路径与 SHA-256 元数据移至正文演示章节（英文版新增基线登记段，信息零丢失）；中英 README 与 `docs/视频/视频说明.md` 补 B 站时间点直达 `?t=0` / `?t=90` / `?t=170`。
- 本地现行基线目录新增 40 秒高光速览 `BoardCraft_v3_highlight_40s.mp4`（从现行主片裁 00–21s 与 90–109s 拼合，1920×1080 / 24 fps / 960 帧 / 5,639,477 B / SHA `88e20d86…0eaa`），登记于 `现行发布基线_SHA登记.md` 第五节；**不替换现行发布基线**，主片 SHA `e41ed54e…78e9e` 前后未变，公开仓不保存 MP4。
- P0 赛事侧本人操作（活动页独立视频链接提交与回执、C10 确认函、发布截图与 @ 提及实测、资格自查、GitHub About/Topics/Release）状态不变，截止 2027-02-12。

## 2027-01-02 17:28 · 现行主片已在 Bilibili 发布并回填链接

- 用户发布静态背景版 v3 主片：https://www.bilibili.com/video/BV17RmMzsEWs/ （BV 号 `BV17RmMzsEWs`，页面实测发布时间 2027-01-02 17:09:21，标题 `BoardCraft 板匠｜AI 画板怎么验？真实 CLI 与软件界面演示 #嘉立创EDA AI生态热身赛`）。主片 SHA-256 `e41ed54ee7ee4a424cfe3c4b851aa9e69a9e6854bef73dfe96ada92360c78e9e` 与登记一致。
- 回填 `README.md`（中英两版）、`docs/视频/视频说明.md`、`docs/赛事/目标验收表.md` G-07/G-08 与待完成、`docs/赛事/参赛标的与合规声明.md`、`docs/contest/` 三份清单与本地 `发布文案_v3.md`「发布记录」，统一标注 B 站已发布、赛事活动页独立视频链接提交与回执仍待本人完成（截止 2027-02-12）。

## 2027-01-02 16:10 · 现行发布基线切换为静态背景版 v3 并登记全量 SHA

- 用户确认以 `E:/BoardCraft-Local-Evidence-20261230/BoardCraft_v3_视觉整改交付包/` 为现行参赛发布基线（封面重排 + 静态深蓝渐变背景版 v3）。实测 ffprobe：1920×1080 / 24 fps / 5374 帧 / 223.916667 s / H.264 + AAC 48 kHz stereo / 82,978,967 B；AAC 流复制 MD5 `417e4b364a0e02002edaf93d43e208e3` 与初版 v3 一致，旁白/字幕/时间轴未改。
- 新增 `现行发布基线_SHA登记.md` 登记 8 文件 SHA-256：主片 `e41ed54ee7ee4a424cfe3c4b851aa9e69a9e6854bef73dfe96ada92360c78e9e`、高清封面 `a4eaeb60875cf526ac2eff3ad44212296d5ae8c970187a9e20520acd6d8426dd`、通用 JPG 副本 `e2559eff280ead441ed44901cadc21c67b8bdb9f4d3afc62fed3cc2378ad49e5` 等；初版 v3 目录新增 `基线变更说明.md`，历史 QA 报告与字幕表不改写。
- 同步回填本地发布物料（`发布简介_Bilibili_v3.txt`、`发布文案_v3.md`、`包装授权与披露.md` 新增第 0 节）与公开仓现行口径（`README.md`、`README_EN.md`、`docs/视频/视频说明.md`、`docs/赛事/目标验收表.md` G-07/G-08、`docs/赛事/参赛标的与合规声明.md`、`docs/contest/` 四份清单与映射、`docs/评审指南.md`）。如实标注为已合成 MP4 的视觉包装修订、未逐帧逐字重新听审；历史 v1 与初版 v3 保留归档，不用于投稿。

## 2027-01-02 15:30 · review_v1.2 历史快照布线图统一为原生坐标矢量交互视图

- 承接右侧栏对齐补齐，用户要求历史快照布线图与原创案例 F 同风格、同交互。新增可复现脚本 `tools/build_review_v12_scenes.py`，从各案例原生 `PCB1.epcb2` 抽取 layer 11 板框、PAD_NET、LINE、VIA、STRING/ATTR 写入 `review_v1.2/data.js` 的 `scene` / `scene_meta`（含源文件路径与 SHA-256）。C、E 的原生文件按 Phase 3 归档口径从本地证据目录读取；D、D′ 各 4 个焊盘因封装库缺项按原样跳过并在说明中标注，不伪造几何。
- `review_v1.2/app.js` 的 `draw()` 改为按每案例真实板框自适应 viewBox、按铜层着色、支持网络高亮与位号点击定位；器件面板 `legacyPartsPanel()` 提供历史快照位号/网络交互查询，并如实标注未提供 F 的器件测量表与邻件净距对照。
- 验证：`node --check` OK；CDP 逐案例 7/7 矢量 SVG 渲染、网络高亮、位号定位、三模式切换全部正常，0 JS 异常；`tools/selfcheck.py` 8/8 PASS。随后用户确认同步到公开仓 `review/`，`app.js`、`data.js`、`README_升级说明.txt` 已与 `review_v1.2/` 逐文件一致，公开仓页面同口径 CDP 7/7 通过、0 JS 异常；连同 `7b86cb5` 一并推送至 `origin/main`（`5153a22..4d41637`），远端干净 clone 948/948 SHA256 0 失配，`.gitattributes` 补锁 `review_v1.2/** -text` 消除 Windows CRLF 漂移。

## 2027-01-01 12:05 · B 站视频发布口径统一（MP4 不进 GitHub）

- 用户明确：主片先上传 Bilibili，视频文件不进 GitHub 公开仓，GitHub 侧只提供说明与 B 站链接（待本人上传后回填）。
- 同步现行口径：`README.md`（中英两版）、`docs/视频/视频说明.md`、`docs/赛事/目标验收表.md`、`docs/赛事/参赛标的与合规声明.md`、`docs/contest/` 四份清单与映射文件；修正「主片随公开仓库分发 / raw 直链」等过时表述，补齐 B 站标签栏 `#嘉立创EDA AI生态热身赛` 与 `@嘉立创 EDA` 要求，并同步 `cad58ab`→`06c9d8f` 推送状态。
- 本地归档新增 `发布简介_Bilibili.txt`（含可直接复制简介与投稿栏位，其中 293 单测 / 14 CI 标为录制当时画面并补现行 223/298 + 8 项自检口径）；历史报告与旧版文案不改写。

## 2027-01-01 11:48 · 路径 A 模型身份自证脚本落盘（OpenAI/Codex 暂缓）

- 新增 `model-compatibility/attest_model_identity.py`：只读采集环境变量白名单、`~/.codex/config.toml` 与可选调用日志的 `model` 字段，按 `harness-log > runtime-env > config-declared > user-declared > unverified` 输出 `model_identity_attestation`；拒绝产品名/宿主名当模型、不输出密钥类变量、只证明身份而不生成 PASS 运行记录。`--self-test` 5/5 PASS。
- 同步 `model-compatibility/README.md` 第 5 节、`model-compatibility/reports/compatibility-matrix.md` §1.1、`docs/contest/model-compatibility-report.md`、`docs/ROADMAP.md` 与最终清单。
- 本机 `~/.codex/config.toml` 声明 `gpt-6.3-astra`、`codex-cli 0.160.1`，但当前环境为 WorkBuddy 宿主，脚本保守判 `UNVERIFIED`；**目前无法完成 Codex 宿主自证，OpenAI/Codex 维持 `NOT_TESTED`，日后有条件再进行**。

## 2027-01-01 11:40 · 模型级统一条件 E2E（腾讯 `hy4.1-flash` 3/3 PASS）

- **身份证据**：WorkBuddy 宿主运行时注入 `CODEBUDDY_CURRENT_MODEL_ID=hy4.1-flash`，结合系统身份 `Tencent Hunyuan Hy` 确定 `provider=腾讯`；不是从厂商宣传资料、模型名称或 API 文档推测。
- **模型驱动执行**：同一会话由该底层模型按 `cases/Case01–03.json` 的统一提示词执行；Case01 工程理解 9/9、Case02 工程修改 11/11（模型分析缺陷并编写/执行 `driver_case02.py`，在一次性独立副本上实机改 U6.7 为 GND、保存、销毁会话从磁盘重开核对，输入哈希不变）、Case03 闭环验收 9/9 全部 PASS。
- **16 字段记录**：新增 `runs/Case01–03-tencent-hy4.1-flash-20270101.json`，`status=PASS`、`host_execution.model_identity_verified=true` 并附 `model_identity_attestation`；证据在 `runs/model-hy4.1-flash-20270101/`（`logs/`、`outputs/Case01–03/` 与实机副本）。
- **口径分层**：同步 [兼容性矩阵](model-compatibility/reports/compatibility-matrix.md)、`e2e-summary.json`（`model_level_status=PARTIAL`）、`provider-tencent.json` 与各现行文档；明确宿主自证、非第三方盲测、不构成跨会话/跨版本保证；OpenAI/Codex 与历史表单混写轮次保持 `NOT_TESTED`。

## 2027-01-01 11:25 · 统一自检纳入 CI

- `.github/workflows/contest-review.yml` 改为统一运行 `python -B tools/selfcheck.py --json selfcheck-report.json` 并上传结构化报告，替换原有 223/298 单测与 6 条主检查的重复步骤；8 项自检由 `tests/classification.json` 驱动，避免两处口径漂移。
- GitHub Actions `#53081564591`（`b60e0bf`，Ubuntu）`completed / success`，全部步骤通过；同步 `tools/README.md` 与 `docs/ROADMAP.md` 的 CI 口径。

## 2027-01-01 11:15 · 最终清单与行尾口径修复（远端干净 clone 复验后）

- **问题定位**：`cad58ab` 与 `16515ab` 推送后远端干净 clone 自检 8/8 PASS，但 `sha256sum -c docs/audit/sha256-manifest-final.txt` 有 318 条失配：清单混入 127 个 `.gitignore` 忽略文件（clone 后缺失），另有 191 个已跟踪文件行尾漂移（Windows `core.autocrlf=true`）。
- **可执行修复**：`tools/generate_final_manifest.py` 改为以 `git ls-files -z`（`core.quotepath=false`）已跟踪文件为唯一范围；`.gitattributes` 顶部加 `* text=auto eol=lf`（后续 `-text`/`binary` 例外优先，保护原始证据字节）；恢复 90 处工作区行尾漂移（0 实质内容变化）；重生成清单为 **694 文件 / 43.23 MB**，本地 0 失配。
- **口径同步**：`docs/audit/final-audit-report.md`、`final-cleanup-report.md` 同步 694 文件、748 链接、340 Skill 引用与已推送状态，并给出 `sha256sum -c` 复验命令。

## 2027-01-01 10:55 · P1-5/6 赛事合规文档与 Phase 12 最终交付物（检查点 `cad58ab` 之后）

- **P1-5 `docs/contest/` 7 份 + 官方规则存档口径**：新增 `contest-rules-mapping.md`（13 条核对项逐项映射）、`eligibility-review.md`、`submission-checklist.md`、`acceptance-criteria.md`、`model-compatibility-evidence.md`、`originality-and-provenance.md`、`video-submission-checklist.md`，另补 `official-rules-archive.md` 与 `github-release-checklist.md`。所有条款仅引用工作区已留存的官方摘录，未取得原件不推测；C10 规则 02-1 认定标记 `NEEDS_ORGANIZER_CONFIRMATION`。
- **P1-6 新旧项目功能差异表**：在 `originality-and-provenance.md` 第三节给出完整四列（功能 / 旧项目已有 / 本次新增 / 实际验证），只把有明确证据支持的项目计入新增；`docs/质检与触发边界.md` 补交叉引用，历史原文不改。
- **Phase 12 九份规定交付物**：新增 `docs/architecture.md`、`installation.md`、`usage.md`、`limitations.md`、`docs/audit/final-audit-report.md`、`final-cleanup-report.md`、`docs/contest/contest-compliance-report.md`、`model-compatibility-report.md`、`acceptance-report.md`；原有 `docs/SOURCES.md` 与 `CHANGELOG.md` 保留并衔接。另生成整改后最终文件清单 `docs/audit/final-file-list.txt` 与 `sha256-manifest-final.txt`（Git 已跟踪文件口径，排除两份清单自身；该口径于 11:15 修正为 694 文件 / 43.23 MB）。
- **口径衔接**：P0-1～P1-4 已随 `cad58ab` 本地提交；推送因 `schannel` 与代理 504 阻塞，远端仍为 `ecb61df`，网络恢复后直接 `git push origin main`。赛事侧 C10/C11/活动页仍待本人操作（截止 2027-02-12）。

## 2026-12-30 16:40 · P1-4 测试三层分类与 8 项统一自检（未提交未推送）

- **测试分析**（Phase 8 要求）：23 个 `test_*.py` 共 298 项用例，重复方法名 0，公开仓可执行 16 文件 / 223 项，依赖本地归档 7 文件 / 75 项；运行时间 223 项约 58s、6 条主检查 + 3 最小案例约 14s。离线/在线边界：全部 298 项与 14 条主检查只做静态回放或模型复算，在线 EDA 归 `agent_e2e`。
- **三层分类（不移动文件）**：`tests/classification.json` 为唯一事实源，逐文件记 `layer` / `cases` / `public_checkout` / `dependencies`；建立 `tests/unit/`、`tests/integration/`、`tests/agent_e2e/` 三层 README 与 `tests/agent_e2e/run_agent_e2e.py` 薄入口（指向 `model-compatibility/run_suite.py`，不复制实现）。不移动原文件的原因：`tools/package_pulse.py` 的 `FILES`/`TRANSFER_FILES` 打包清单硬编码 `tests/test_*.py`，CI 用 `PYTHONPATH=tests` 显式模块名。
- **统一自检 `tools/selfcheck.py`**：一次跑完 Phase 8 的 8 项检查（Python 语法、单元测试、集成测试、JSON 格式、配置文件、Markdown 链接含外部 raw URL、文件路径含打包清单、Skill 引用），逐项输出 `PASS` / `FAIL` / `NOT_EXECUTED`，`--quick` 仅静态 6 项、`--full` 归档恢复后跑 298 + 14、`--json` 落盘结构化报告。
- **诚实口径**：136 个历史 CLI 原始输出 JSON 带 Electron `NODE_OPTIONS` stderr 前缀（或尾随单行错误文本），自检识别后原样保留并在摘要中明示，验证剥离前缀后首个 JSON 对象合法；真实坏 JSON、多对象拼接仍报 `FAIL`。8 条归档依赖集成检查保持 `NOT_EXECUTED`。
- **验证**：`python -B tools/selfcheck.py` → **8/8 PASS / 0 FAIL / 0 NOT_EXECUTED**（223/223 单测、9/9 已执行集成检查、503 链接、108 打包/分类路径、322 Skill 路径引用）；归一化 `model-compatibility/` 下 12 个新增文本文件的行尾为 LF，全部改动/新增文本文件 CRLF=0。中英 README、SKILL.md、`tools/README.md` 已同步自检入口与三层分类。

## 2026-12-30 16:30 · P1-1 / P1-2 文档口径与 Skill 接入完善（未提交未推送）

- **P1-1**：`README.md` 新增「6. 核心能力（7 条）」「7. 技术架构」「8. Agent Skill 接入方式」三节，原 6/7/8 顺延为 9/10/11；能力清单逐条给出公开仓可核验落点与边界（第 7 条明确模型级 NOT_TESTED），架构给出四层组件、数据流与运行依赖，接入节给出 WorkBuddy / Codex / Claude Code 复制目录步骤与同名 skill 不覆盖规则。`README_EN.md` 同步三节与公开仓 223/298 + 6/14 双口径。
- **P1-2**：`SKILL.md` 新增「依赖与多宿主安装」节（依赖清单、`pip install`、三类宿主安装表、公开仓可执行性双口径表）；核心工作流第 6 步改为 223 项公开仓命令 + 归档恢复后 298 项全量命令；交付与证据节两处裸文件名改为 `docs/赛事/赛事开发时间线.md` 与 `docs/赛事/参赛标的与合规声明.md`；修正 `examples/F_Pulse_R2/README.md` 误标「本地归档」（该文件在公开仓内）；对 `project_gate.py ... --recompute`、`judge_demo.py` 与 `examples/E_STM32G474RET6/规则对照报告.md` 明确归档依赖。`tools/README.md` 同步全量单测双口径与 CI 范围说明。
- **实测校准**：逐条运行 SKILL.md 中 11 条离线命令，公开仓 rc=0 者为 `boardcraft.py doctor`、`check --coverage`、`check --list --mechanical`、`pulse_preflight.py --check/--r2 --check`、`transfer.py --check`、`electrical.py --check`；`quality.py --check`、`pulse_lab.py --check`、`b_revision.py --check`、`b_electrical.py --check`、`build_review.py --check`、`judge_demo.py`、`project_gate.py examples/F_Pulse_R2 --recompute` 返回 rc=1，均如实标 `NOT_EXECUTED`，不放宽检查器。
- **验证**：223/223 单测 OK、6/6 主检查 rc=0、三最小案例 10/1/4 OK、487 条 Markdown 链接（含外部 raw URL）0 错误、改动文件全 LF。备份 `E:\Temp\BoardCraft-P1-1-2-backup-20261230-1630\`（4 文件原字节）。

## 2026-12-30 15:45 · P0-2 模型兼容性与统一条件 E2E 落地（未提交未推送）

- 按用户选定路线 A 建立 [model-compatibility/](model-compatibility/README.md)：`schema/run-record.schema.json`（Phase 6 §8.1 的 **16 字段**规范，此前对标报告误计为 17）、`providers/`（腾讯与 OpenAI 独立配置 + 通用模板，厂商/模型/版本/宿主/产品严格分层）、`cases/Case01–03.json`（真实输入工程、统一提示词、验收标准）、`expected/Case01–03.json`（机器可判定预期）、`runs/`（16 字段记录、日志、工程输出）与 `reports/`（兼容性矩阵、E2E 汇总）。
- 新增一键复跑套件 `model-compatibility/run_suite.py`，在统一条件（`1.0.0@ecb61df`、`JLCEDA Pro 4.1.128.eafc08c8`、Python 3.13.14、`model-compatibility-suite-v1`）下实测三案例宿主级全 PASS：Case01 工程理解 19 器件/102 引脚/15 网/6 警告；Case02 在 D 例独立副本上经 EDA API 把 U6.7 从 `+3V3` 改为 `GND` 并删除错接铜线、重铺铜补 GND 连线，保存后销毁会话从磁盘重开核对 U6.7 原理图/PCB 均 `GND`、原理图 0 error、PCB DRC 0、飞线 0、原始输入哈希不变；Case03 闭环验收列出 3 项残余问题并保持 `production_release=false`。
- 纪律：`provider`/`model`/`model_version` 无法由宿主反推核验，故模型级状态全部 `NOT_TESTED`，真实宿主级结果隔离在 `host_execution.host_status`；`provenance.json` 保留表单原文并新增 `model_vendors_clarification`；`docs/赛事/目标验收表.md` G-10 诚实降级为「表单字段真实，模型级兼容性未验证」；中英 README 与 SKILL.md 同步模型兼容性口径。
- 工程发现：`lceda-pro open --path` 须用正斜杠，文档树异步加载需轮询，同一路径重复打开会命中缓存；`ONLINE` 模式首次打开本地工程自动切 `HALF_OFFLINE`。本轮未提交未推送，待授权。

## 2026-12-30 15:10 · Phase 4–12 对标后 P0-1 / P1-3 / P0-3 修复（未提交未推送）

- 依据外层 `deliverables/BoardCraft-Phase4-12-对标检查报告.md` 修复 3 处外部 raw 死链：`README_EN.md`、`docs/评审指南.md`、`docs/视频/视频说明.md` 原指向 Phase 3 已移出公开仓的 `assets/boardcraft-contest.mp4`，改为赛事提交页视频链接单独查看与本地归档说明。此前 336 链接校验只查相对链接，现校验口径补上外部仓库 URL。
- 同步现行口径至 `ecb61df` 已推送与公开仓 223/298 单测 + 6/14 主检查（完整 298/298 + 14/14 为归档恢复基线）：`docs/能力边界与功能状态.md`、`docs/质检与触发边界.md`；审计报告中 `83392f1` 基线按原日期与历史时点保留。
- 新增 3 份核心案例公开仓 README（`examples/B_STM32_MinSys/README.md`、`examples/D_0_20mA/README.md`、`examples/F_Pulse_R2/README.md`），只列实测 rc=0 的复现命令，归档依赖的深度门禁如实标 `NOT_EXECUTED`；中英 README 首页收敛为三个代表案例，其余案例归入「扩展案例与历史对照组」，不丢历史记录。
- 验证：223/223 源码级单测 OK、6/6 主检查 OK、三最小案例 10/1/4 OK、**423 条 Markdown 链接（含外部 raw URL）0 越界 0 断链**。本轮未提交未推送，待授权。

## 2026-12-30 11:35 · Phase 3 公开仓代码源化与本地证据归档（未提交未推送）

- 按用户新口径与赛事提交表单（GitHub 仓库地址与项目演示视频链接为独立字段）执行「代码源 + 三核心案例 EDA 主工程」：2185 个非代码源文件移出至本地归档 `E:\BoardCraft-Local-Evidence-20261230\`（按原相对路径镜像、零删除），其中 410 个结构化 JSON 证据为通过源码级检查再移回。公开仓工作区由 358.79 MB / 2534 文件降至 **42.17 MB / 759 文件**，本地归档 316.64 MB / 1775 文件，Phase 0 完整备份保留。
- 视频不入库：`tools/package_pulse.py` 移除 3 个打包 MP4 引用，`README.md` 与 C11 发布口径改为赛事提交页视频链接单独查看，首页原样保留 `#嘉立创EDA AI生态热身赛`；221 处指向归档的 Markdown 链接降级为保留原路径的纯文本标注，仓内 332 条链接 0 断链、0 越界，未改历史时间/SHA/结论。
- CI 改为源码级：`.github/workflows/contest-review.yml` 运行 223/298 单测与 6/14 主检查；依赖归档证据的 7 个测试模块与 8 条集成检查明确标 `NOT_EXECUTED`（不伪造 PASS、不放宽检查器），完整 298/298 与 14/14 须本地归档恢复后验证。`.git` 207.29 MB 历史不重写（保护 101 次连续提交），README 提供 `--depth 1` 浅克隆。详见 [Phase 3 报告](docs/audit/phase3-report.md)与[本地归档说明](docs/audit/LOCAL_ARCHIVE.md)。
- 验证：223/223 源码级单测 OK、6/6 主检查 OK、3 个最小案例 10/1/4 OK、332 Markdown 链接 0 断链；未提交未推送，待用户授权。

## 2026-12-30 11:12 · 总提示词 Phase 0–2 审计与瘦身方案（只读，待用户确认）

- 依据 `D:/OneDrive/BoardCraft-v2.md` 完成 Phase 0（环境与状态检查、完整备份 `E:\Temp\BoardCraft-Phase0-Backup-20261230-110641\BoardCraft`，含 259 项既有未提交改动、HEAD `83392f1`）与 Phase 1（全量审计，输出 `docs/audit/` 下 9 份规定报告 + Phase 0/1 报告）。基线 2534 文件 / 444 目录 / 358.79 MB（不含 `.git`），`.git` 207.29 MB，已跟踪 2327 文件 / 327.22 MB，精确重复 133 组 / 43.50 MB，Git LFS 跟踪 0 对象。
- Phase 2 输出 `docs/audit/phase2-slimming-plan.md`：A–L 分类定稿与 S1–S6 瘦身方案；纠正 Phase 1 按扩展名误判证据日志/脚本为缓存的问题；确认 `gif_frames/` 与 `开发线证据/` 均存在 SHA/清单绑定，禁止按扩展名删除或自动去重；50 MB 目标需外迁 SHA 绑定证据才可达，与「可下载、打开、复验」冲突，建议不牺牲证据链。
- 本轮**未执行任何新增删除、移动或提交**；既有 245 项删除与 13 项修改原样保护，Phase 3 清理须用户逐项确认（C-1～C-5）。发现 4 个 EOL stat 缓存漂移文件，提交前需核对行尾口径。

## 2026-12-30 · 全面整改、仓库瘦身与跨环境 CLI 兼容性

- **瘦身后不丢证据**：按 [清理候选清单](examples/清理候选清单.json) 对 A+B 共 250 个候选逐项做全仓文本名称引用与 64 位 SHA 绑定双重核验，确认 `tools/tests/CI` 无引用、stage3 无动态文件名构造、证据包清单未收录后，删除 244 个未引用中间产物（4.64 MB）与 1 个已跟踪但被 `.gitignore` 声明不入库的会话录屏；另清理可再生成的 `repro_codex/BoardCraft_Contest_A-E.zip`（81.4 MB，可由 `repro_codex/bundle.py` 重建）、`.miora` 录屏与 `__pycache__`。工作区由 659 MB 降至 570 MB。保留 6 个有名称/SHA 绑定的候选及 `开发线证据/` 全部 844 个归档文件字节不变，追加执行记录而不改写原始扫描结论。
- **跨环境兼容**：`tools/boardcraft.py` 新增 `doctor` 环境自检、`live --cli` 与 `resolve_cli()`（显式 `--cli` → `LCEDA_PRO_CLI` → `PATH` → 常见安装目录），在导入 `eda_driver` 前注入 `LCEDA_PRO_CLI` 并在 `live.json` 记录 `cli`；不修改被冻结证据按 SHA 绑定的 `tools/eda_cli.py`。同步 `SKILL.md`、`README.md`/`README_EN.md`、`tools/README.md`。
- **口径校正**：`README.md` 与 `目标验收表.md` G-01 的提交数由 95 更新为「截至 2026-12-30 整改前 `HEAD=83392f1` 累计 101 次连续提交」；现行文档的全量单测数由 293 更新为 298（视频画面/脚本中已渲染的 293 如实保留，不冒充视频内容已重渲染）。
- **验证**：298/298 单测 OK、CI 14 条主检查 OK、3 个官方最小案例（10/1/4 tests OK）、独立 Pulse 包 36/36 + 4 项检查、Transfer 包 125/125 + 6 项检查 + `Native.zip` 完整性、920 个 Markdown 链接 0 越界 0 断链、`doctor` 报告离线依赖齐备。本轮在 BoardCraft 内层仓未提交未推送。

## 2026-12-29 21:05 · 修复 clone 视角的仓外断链

- 干净 clone 复验发现：本地工作区外层恰好存在 `runs/` 与根 `README.md`，使结构整理时的链接校验出现「本地能解析、评委 clone 后全断」的假通过。修复 `docs/ROADMAP.md` 57 处 `../../../runs/P0-Pulse-R2-BLUE/...` → `../开发线证据/P0-Pulse-R2-BLUE/...`（目标 57/57 存在）、`docs/展示案例详解.md` 1 处 `../../../README.md` → `../README.md`。
- 改用严格校验（路径解析后必须落在仓根内）：全仓 930 链接、0 越界、0 断链；`CHANGELOG.md` 开发线链接 62/62 可达，归档 844/844 文件字节一致。

## 2026-12-29 20:45 · 根目录与 README 结构整理

- 回应用户「GitHub 文件很乱、README 很乱」：根目录仅保留 6 个门面文件（`README.md`、`README_EN.md`、`LICENSE.txt`、`CHANGELOG.md`、`SKILL.md`、`provenance.json`），9 个过程文档按用途归入 `docs/赛事/`、`docs/视频/`、`docs/质检与触发边界.md`，历史 `demo.gif`/`demo.mp4` 归入 `assets/legacy/`，一次性 `update_g18.py` 归入 `scripts/legacy/`；全仓 930 个 Markdown 链接自动重算并复核 0 断链，`provenance.json` 与 `update_g18.py` 路径同步。
- `README.md` 由 306 行压至约 100 行：去掉重复的安装/三案例表/主片规格段落，按「快速开始 → 功能演示主片与官方四项对照 → 交互演示一览 → 五例对照 → 文档导航 → 许可与边界」六段组织；原详细案例讲解迁至 `docs/展示案例详解.md`，14 项离线测试表迁至 `docs/离线测试案例.md`，信息不丢。
- 验证：全仓 930 链接 0 断链、293/293 单测 OK、CI `check --coverage` rc=0；同步工作区仓根目录（两个零散 JSON 归入 `engineering/`，README 改为目录速览 + 仓库分层两表）。

## 2026-12-29 17:10 · 赛事交付包与开发线证据整理入库

- 按「将所有内容整理上传到 GitHub 仓库」要求，新增公开 赛事交付包（本地归档：赛事交付包/README.md）：C11 视频发布文案/简介/封面、跨模型结论详版、规则 02-1 脱敏口径说明；不含报名客编、个人联系方式、待发邮件草稿、主办方私聊渠道与原题包/原始只读快照。
- 新增公开 开发线证据（本地归档：开发线证据/README.md）：归档 64 个 P0-Pulse-R2-BLUE 可复现验证目录（91 MB），并把 `CHANGELOG.md` 中 62 处仓外 `runs/` 相对路径统一改为仓内可达路径（校验 62/62 存在）；C1/C2 私有目录 `runs/private/` 与 C10 私聊材料继续不随公开仓分发。
- README、目标验收表同步交付包与开发线证据入口；293/293 单测与 CI 14 条主检查口径不变。

## 2026-12-29 16:40 · 主片补有意义开屏动画与一键部署章

- 用户指出主片缺完整一键部署/使用说明，且开头应以有意义的动画引出「BoardCraft 板匠」。`scripts/render_software_intro.py` 新增 00 引子动画：真实 D 例 U6.7 错网（DRC 0 error / 飞线 0 仍错接 +3V3）→ 86 条规则映射 / 9 条机械判据扫描锁定 → 扫描线收束为绿色检查锚点并引出品牌与话题；Logo 语义来自「检出并落证」，三段因果即产品定位，不是装饰动画。
- 新增 08 一键部署与使用章：`git clone` → `cd BoardCraft` → `pip install Pillow "shapely>=2,<3" scipy`，三条最小复现案例实测预期（10 / 1 / 4 tests OK）与全量 293，实跑 `test_route_rules.py` 与 `live --help`，标明 `--out` 工程外新目录与 `production_release: false`。
- 重渲染 `assets/boardcraft-software-intro.mp4`（223.91 秒 / 1600×900 / H.264 + AAC / 2685 帧 / 4,980,432 B / SHA-256 `0a52162b…68c7`，音轨 mean −19.7 / max −1.1 dB），抽帧核验开屏三拍、部署卡、结尾话题无重叠；同步 `视频说明.md`、README 中英两版、目标验收表 G-07、合规声明 02-7 与 C11 发布简介/封面。

## 2026-12-29 16:15 · 三条官方交付要求逐项对齐（文档）

- 按官方「开源交付 / 功能演示 / 统一参赛话题」逐项核对并补齐：中文 `README.md` 新增「复现说明（评委快速路径）」，集中写明 Python 3.10+ 安装步骤、统一入口、3 个最小可运行测试案例的命令与实测预期输出（`Ran 10 / 1 / 4 tests ... OK`，退出码均为 0）、293 项全量单测与 CI 14 条主检查。
- `README.md` 顶部与正文直达现行软件介绍主片 `assets/boardcraft-software-intro.mp4`，新增官方功能演示四项对照表（使用场景、操作演示、条件变化与异常处理、完成情况与现有限制/复现方法）；`视频说明.md` 同步时间轴对照，并移除公开仓中不可访问的私有区路径。
- `目标验收表.md` G-01/G-02/G-07/G-08 与「未验证/未关闭」口径同步（截至 2026-12-29 累计 95 次连续提交、三例实测输出、现行主片与话题）；README 中英两版顶部及视频画面/发布简介均完整保留 `#嘉立创EDA AI生态热身赛`。

## 2026-12-29 15:25 · 跨模型结论详版与主片结论口径升级

- 用户追问铜线段数差异与「按金标准判谁更强」，详版证据 `赛事交付包/跨模型结论_详版.md`（现已随公开仓提供） 扩为详版：明确两轮布线器不同（WorkBuddy 原生极速引擎 10 mil 网格 vs Codex 自研 2 mil 网格 A* 路由器 + 倒角/加宽后处理），倒角本身增段数，A 例为少过孔换多段权衡，D 例 445 段相同证明同路径统计稳定；按金标准逐项判定工程成品（B/C/E Codex 胜、A 平、D 均不合格），同时保留「非盲测、输入与布线器不同，不能排名模型能力」的边界。
- 同步重渲染 `assets/boardcraft-software-intro.mp4`（167.72 秒 / 2011 帧 / 3,699,766 B / SHA-256 `162fa54e…d9f3`），第 7 章改为「金标准可判，模型中立」，抽帧与音轨核验通过；`视频说明.md`、目标验收表 G-07、合规声明 02-7 与 C11 发布文案同步更新。

## 2026-12-29 13:45 · 软件介绍主片重做与跨模型结论（`39f0e4e`）

- 新增 `assets/boardcraft-software-intro.mp4`（154.61 秒 / 1600×900 / H.264 + AAC 中文配音与烧录字幕 / 1854 帧 / SHA-256 `c64da06b…52d2b`），以真实浏览器交互截帧、真实 CLI 终端输出与实测对照卡合成，替代「动态图片」叙事；旧 `boardcraft-contest.mp4` 等保留历史归档。
- 新增可复现录制脚本 `scripts/render_software_intro.py`；8 章覆盖使用场景、规则覆盖、真实操作、故障注入/恢复、缺证据 HOLD、完成情况与跨模型中立结论、入口与边界，完整保留 `#嘉立创EDA AI生态热身赛`。
- `视频说明.md`、目标验收表 G-07、合规声明 02-7 同步现行主片口径；跨模型对照逐项证据见 `赛事交付包/跨模型结论_详版.md`。

## 2026-12-28 14:20 · 远端全链复验收口与可选依赖体验修复（`0b2dbce`）

- 补跑 `4d11a5e` 默认配置远端干净 clone 全链复验全绿；线上 GitHub Actions #29 成功，README 徽章与全部相对链接核对无损坏。
- `tools/record_pulse.py` 将可选 `websockets` 改为 `browser()` 进入时延迟导入，缺依赖时输出中文安装提示；`tools/record_lab.py`（复用该模块）与两个脚本的 `--help` 不再抛原始堆栈。`tools/README.md` 补可选依赖说明。
- 推送 `0b2dbce` 后再次默认配置干净 clone 全链复验全绿（293/293 单测、CI 14 条主检查、Pulse 36/36、Transfer 125/125、`Native.zip`）。

## 2026-12-28 10:45 · 统一入口契约、中文交互与仓库门面优化（`815d874`）

- `tools/rule_map.py` 抽出 `add_arguments()` 作为 `check` 参数的唯一定义，消除与 `tools/boardcraft.py` 的双份维护；CLI 帮助、阻断提示与摘要中文化（机器可读 JSON 字段不变）。
- `tools/boardcraft.py` 增中文 `--help` 与示例、`live.json` 增 `status` / `failed_stages`（兼容既有字段）、终端摘要输出阶段通过数、未通过阶段与报告路径，合并重复异常分支；新增 4 项单测断言。
- `.github/workflows/contest-review.yml` 加入 `boardcraft.py check --coverage` 与 `--list --mechanical`；`README.md` / `README_EN.md` 补 CI 徽章、「快速开始」并修正 169→293 项测试与新增 10 组 124 项；`tools/README.md` 顶部增命令速查与代码分层表。47 个工具文件物理路径未变。
- 默认配置远端干净 clone（`origin/main = 815d874`）：293/293 单测、CI 14 条主检查、独立 Pulse 包 36/36、Transfer 包 125/125 与 Native.zip 全绿。

## 2026-12-28 01:08 · F1–F5 提交推送与远端干净 clone 全链复验通过（`8e8713b`）

- F1–F5 共 18 个改动/新增文件以 `6b94256` 提交推送；默认配置 `git clone --depth 1` 复验暴露两处只在真实 clone/打包链路显现的问题并已修复推送：
  - `2ea5da7`：`.gitattributes` 为 `profiles/catalog.json` 与 `profiles/rule_check_map.json` 加 `-text whitespace=cr-at-eol`。Windows `core.autocrlf` 将 catalog 由 LF 转 CRLF 导致 `source_catalog_sha256` 不匹配（`Stale rule map: catalog.json changed`，8 项单测失败）；按既有字节敏感口径关闭转换。
  - `8e8713b`：`package_pulse.FILES` 补 `tools/single_page_gate.py` 与 `tests/test_single_page_gate.py`。F2 的 `project_gate.py` 依赖 `single_page_gate`，独立评审包漏列导致解压后 `build_review.py --check` 与单测导入失败。
- **最终远端干净 clone 复验（`origin/main = 8e8713b`，默认配置）**：293/293 单测 OK、CI 13 条主检查 + `boardcraft.py check --coverage` 全绿、独立 Pulse 包 36/36 OK 且 4 项检查通过、Transfer 包 125/125 OK 且 6 项检查 + `Native.zip` 完整性通过；C1/C2 移出文件确认不在公开仓。

## 2026-12-28 00:36 · F5 统一 live 入口完成（293/293 + 实机 5/5 + 42/42）

- `tools/boardcraft.py` 新增 `live` 子命令，以 F1 独立会话跑 F4 机械规则，退出销毁后再串行执行 `quality.single(..., live=True)`、`electrical.single(..., live=True)`、`package_pulse.package` 与 `pulse_lab.replay/verify`，产出统一 `live.json`（`production_release: false`，任一 `fail`/`blocked` 退出 2）；`check` 子命令与 CI 参数不变。
- 新增 `tests/test_boardcraft_live.py` 13 项离线单测（阶段顺序、会话不嵌套、参数拒绝、失败传播、`--report` 与 CLI 退出码）；`tools/README.md` 增 F5 章节。
- 实机冒烟（Pulse R2 临时副本，工程 4 文件 SHA 零变化、CLI 会话全 closed、用户窗口未动）：5/5 阶段 PASS（CERT-SCH-05 live DRC 0/0/0、CERT-SCH-07 111 线网名唯一、质量 51/51 无否决、电气 140 脚/5 路径/1 review item、评审包 33,578,102 B、实验室 6 场景 18 状态）。
- 验证：全量单测 **293/293 OK**（280 + 13）、CI 13 条主检查全绿、全量离线回归 **42/42 PASS**（`manifest_drift=0`）。本轮未提交未推送；F1–F5 共 18 个改动/新增文件（7 M + 11 ??），`HEAD=origin/main=a88fa45`。

## 2026-12-27 17:35 · C10 规则 02-1 认定口径确认函草稿落盘（未外发，待本人审核）

- 工作区私有目录 `runs/P0-Pulse-R2-BLUE/20261227-C10-organizer-rule-clarification/规则02-1认定口径确认函.md`（不随公开仓分发；公开脱敏口径见 `赛事交付包/C10_规则02-1认定口径说明.md`）：基于规则 02-1 原文、官方窗口 2026-12-03～2027-02-12、底座 v3.0.2（11-01/11-19）、立项与内容日期分层及 HEAD `9bc6421` 起草，含 Q1–Q3 待确认问题、可复制正文、200 字短版与备答口径；不自动外发，不改写任何历史日期。
- 本笔仅进度记录，内层 `origin/main` 仍 `9bc6421`；收到主办方书面答复后再回写 `参赛标的与合规声明.md` 第三节与 `目标验收表.md` G-00。

## 2026-12-27 16:50 · 推送完成与远端干净 clone 复验通过（234/234，42/42；`14cf678`）

- 推送 `853c7e9`（C4–C14 合规收口 + 34 个历史工程修订，82 文件）与 `14cf678`（`.gitattributes` 补 `tests/fixtures/**`、`review/** -text` 禁止 autocrlf 行尾转换）。
- 远端干净 clone（默认配置）复验：234/234 单测、CI 13 主检查 + 2 打包解压步骤全绿；C1/C2 移出的 14 个原题/只读文件不在仓内。本地 512/512 清单与 42/42 回归仍全绿。

## 2026-12-27 14:25 · 公开仓合规核查收口 C5–C16（234/234，42/42；远端同步已于 16:50 关闭）

- C5/C6/C7/C14：`README.md`、`README_EN.md` 许可段改为目录级分层表并明示 `NOASSERTION` 属混合内容识别结果；C 例 GPL 3.0 边界限定在 `examples/C_GD32_4Layer/repro_codex/BoardCraft_C_Codex/`；`docs/SOURCES.md` 与 `references/sources.md` 统一三类来源口径及库对象分发边界。
- C8/C9：`目标验收表.md`、`参赛标的与合规声明.md`、`docs/ROADMAP.md`、`CHANGELOG.md` 文首加历史轨迹说明；`docs/评审指南.md` 明示冻结 `PREFLIGHT.md`/`preflight.json` 为历史设计记录、非软件入口，字节未动。
- C10–C13：声明补规则 02-1 待主办方书面确认项；02-7 与 G-07 统一视频状态，实际抽帧核验 `assets/boardcraft-contest.mp4`（2/15/30/48 秒画面正常）；个人信息与密钥扫描通过；交接推送状态更正已存在。
- C15/C16：本地 worktree 234/234、CI 全步骤、512/512 清单、42/42 回归全绿；远端干净 clone（`bc8af02`）暴露 19 个 `test_p03_gates` error，根因是本地 34 个历史工程修订未提交推送，非本轮合规改动或行尾转换，待用户授权一并提交推送后复验。

## 2026-12-27 13:49 · 合规核查 C3 历史评审包标注 + C2 后续 D 只读快照移出与绑定修复（234/234，42/42）

- C3：`Pulse_R1_Review.zip` / `Pulse_R2_Review.zip` 含 Gerber/钻孔，因与 CAM 证据及清单绑定保留原字节；`examples/F_Pulse/README.md`、`examples/F_Pulse_R2/README.md`、`docs/SOURCES.md` 标注「历史评审包」，明确非软件交付条件、非制造放行依据、非可复现制造级导出。
- C2 后续：D 的 5 个原始只读快照/截图从公开仓移出并中性重命名至 `runs/private/D_0_20mA_readonly/`（SHA 映射见 `MANIFEST.md`），`.gitignore` 排除原路径；新增 `tools/d_readonly_source.py` 统一读取入口，修复 `repro_codex/checks.py`、`more.py`、`make_d_gif.py` 与 9 个历史录制脚本的路径绑定，同步实例 README 与 `handoff/基线_实例D_A组.json`。冻结证据字节不动。
- 验证：单测 234/234、CI 13 条主检查 + 2 个打包解压步骤、证据清单 512/512、全量离线回归 42/42 PASS；`source_files` 7 键 SHA 与历史 `summary.json` 一致；未提交未推送。

## 2026-12-26 21:30 · 合规核查 C2：例子 D 原题授权查证与保守口径声明（234/234，42/42）

- 查证结果 `NOT_FOUND`：赛事 FAQ 与全工作区均无 D 原题包/原云端考试工程的书面再分发授权；D 无独立原题包文件随仓分发，源自提交人本人账号云端作答工程（UUID `d4bf8e61…`）只读重画，原电路设计及原题权利归原权利人。
- `docs/SOURCES.md` D 行与顶部声明、`examples/D_0_20mA/README.md` 文首收紧口径：删除「提交人表示可以公开」作为公开依据，明确原题包及原考试工程不随公开仓分发、无独立再分发授权文本、仓内仅为自有重画与只读过程证据；`.gitignore` 增补 D 原题包/原始考试资料拦截规则。5 个原始只读快照/截图因多处证据绑定保持字节不动。
- 验证：单测 234/234、CI 13 条主检查 + 2 个打包解压步骤、证据清单 512/512、全量离线回归 42/42 PASS；未提交未推送。

## 2026-12-26 20:30 · 合规核查 C1：例子 E 原题包移出公开仓（234/234，42/42）

- 用户明示「C1 先移出仓，把 9 个原题文件改名重命名」。从 git 索引移除 `examples/E_STM32G474RET6/输入资料/` 9 文件并加入 `.gitignore`，本地移至 `runs/private/E_STM32G474RET6_input/` 中性编号重命名（`01_brief.pdf` ～ `09_reference_page1.log`），SHA-256 逐文件一致，映射留 `MANIFEST.md`；公开仓不再与 `docs/SOURCES.md`「未将原题包作为发布包提供」冲突。
- `docs/SOURCES.md`、`examples/E_STM32G474RET6/README.md` 与 `规则对照报告.md` 同步本地持有口径；`repro_codex/bom.py` 改读 `E_INPUT_DIR`，缺目录明确报错。`references/cert-exam-rules.md` 因被规则路由 SHA 绑定保持原字节。
- 验证：234/234 单测、CI 全步骤（含两个打包解压复验）、512/512 清单、42/42 离线回归全绿。未提交未推送；C2/C3 待用户明示。

## 2026-12-26 20:00 · 合规核查 C4：修复 CI 假绿并移除残余 `--require-ready`（234/234，42/42）

- 公开仓 16 项合规核查清单的 P0 之一：`.github/workflows/contest-review.yml` 两个 hold 步骤依赖已移除的 `pulse_preflight.py --require-ready`，argparse 未知参数同样退 2 导致 `test "$code" = 2` 假绿；`tools/b_electrical.py` 仍保留该退出 2 门禁。
- 删除 CI 两个 hold 步骤并将 job 名改为 `Replay saved evidence and design-side checks`；`tools/b_electrical.py` 删除 `--require-ready` 参数与退出 2 分支（冻结报告字段 `production_release=False` 未改，归档证据字节不变）；`docs/评审指南.md` 与 `examples/B_STM32_R2/ELECTRICAL.md` 同步为 234 项单测、设计侧静态复核口径。
- 验证：CI 全部步骤（单测 234/234、13 条主检查、Pulse/Transfer 两个解压复验）本地全绿；证据清单仅刷新 `tools/b_electrical.py` 单条 SHA（`f0582ad3…→bd953bb8…`）后 **512/512 PASS**，全量离线回归 **42/42 PASS**。历史文档与冻结 `PREFLIGHT.md` 中残留为历史口径、不改字节。本轮未提交未推送。

## 2026-12-26 18:40 · 软件侧剥离成品资料与样件实测门禁（234/234，42/42）

- 用户明确「需要成品资料的功能全部去除，例如 P0-Pulse-R2-BLUE」「不涉及样件实测」。删除 `check_preflight_closure.py`、`test_check_preflight_closure.py` 与 U2 变更单归档；移除 `pulse_preflight.py --require-ready`、`AGENTS.md` preflight 门禁、规则门禁契约断言、重放包/回归中的投板门禁用例；同步 `SKILL.md`、`README.md`、`README_EN.md`、`tools/README.md`、`docs/SOURCES.md` 等产品口径。
- `PREFLIGHT.md` / `preflight.json` 保留为冻结 V07/V09 证据链的历史设计记录，不作为软件功能入口；`runs/` 历史不物理删除。单测 234/234、重放包 5/5 + 负例 8/8、清单 512/512、全量回归 42/42；本轮未推送。

## 2026-12-26 15:03 · U2 正式变更方案 A 签批执行（文本对齐，状态不变）

- 用户明示「选 A，按推荐方案执行」。字节级精确替换 `preflight_closure.json` 中 U2 的 `criterion`（旧 `0.50/0.70` → 现行 `0.60/0.60`，PTH 有铜槽 `0.60×1.20 mm`）与 `remaining`（补公开页与软件 DFM 已证实落在工艺窗口内、仅缺双主体可比书面原件），保留 CRLF 476 行无 BOM、+197 字节；SHA `7725b866…` → `b9e1402c6295b564fc2a389de1b5d6e4ffecad3484342f81b58846467bbc4905`。其余 14 项判据、U2 其余 6 字段、汇总、门禁契约与 `preflight.json` 未改。
- 变更单 `CR-P1-1-U2-20261226` 转 `APPROVED_AND_APPLIED · 方案 A` 并追加第 9 节生效记录。联动同步：首轮回归 39/48（9 项 `contract_sha_drift`），只同步 9 个活跃 `.py` 的 closure 绑定与 `stage_c_plan.json` / `stage_c_result_runner.py` 的 `EXPECTED_PLAN_SHA`（新计划 SHA `071d2f16…`），不改判据状态/门禁逻辑/历史结果。最终门禁 OK（7/1/8、`expected_exit_now=2`）、474 份 SHA 零漂移、`dev=READY_FOR_OFFLINE_DEVELOPMENT | release=BLOCKED | contract=b9e1402c6295`、全量回归 48/48；U2 `blocked`、生产 HOLD、10 项阻断、`--require-ready` 退出 2 均不变。

## 2026-12-26 10:41 · 软件侧 DFM 判定口径统一为「直接使用通过规则」（22/22，48/48）

- 用户明确「直接使用通过规则，暂时规定这个」。判定由 `GENERIC_FAB_CAPABILITY_DFM_RULE_CHECK_NOT_PRODUCTION_RELEASE` 改为 `DFM_FAB_CAPABILITY_RULES_PASS`，markers 收敛为 `[DFM_FAB_CAPABILITY_RULES_PASS, RULE_TABLE_DRIVEN_STATIC_GEOMETRY_ONLY, NO_PHYSICAL_TEST_IN_SOFTWARE]`；同步 `dfm_rules_check.py`、README、结果 JSON/MD/verdict 与 P11 探针。
- 通过口径为 0 FAIL（10 PASS / 1 NOT_APPLICABLE / 1 MANUAL_REVIEW，丝印不自动 PASS）；禁止措辞负例保留，防软件输出越界。项目投板放行契约未改、未代签（U2 `blocked`、生产 HOLD、10 项阻断、`--require-ready` 退出 2）；探针 22/22、全量回归 48/48、474 份 SHA 零漂移。本口径为暂时规定，后续变更走正式变更。

## 2026-12-26 10:10 · 软件定位纠偏与通用板厂工艺 DFM 规则预检（22/22，48/48）

- 用户给出嘉立创 `vtechnology.html` 工艺能力页并明确「投板前实物测试功能，绘图 PCB 的软件不必添加」。核对官方快照确认 `0.60×1.20 mm` 有铜槽落在工艺窗口内（含「槽宽 0.6mm 时槽长需 ≥1.2mm」原文举例），但页面无电镀后成品槽宽公差、无版本号、非本设计书面确认，不能替代 U2 原件；U2 判据文字仍写旧 `0.50/0.70` 刀参，属契约变更问题；另有 9 项实测/钢网阻断。
- 新增独立目录（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261226-1010-fab-capability-dfm-rules/README.md）：可消费规则表 `fab_capability_rules.json`（12 条，逐条带官方 quote/anchor）+ 只读预检器 `dfm_rules_check.py`（阈值全读规则表、不硬编码）+ 结果 JSON/MD、探针 22/22、verdict、README。冻结 PCB 实测 PASS 10 / FAIL 0 / NOT_APPLICABLE 1 / MANUAL_REVIEW 1（丝印字号需人工复核）。
- 判定 `GENERIC_FAB_CAPABILITY_DFM_RULE_CHECK_NOT_PRODUCTION_RELEASE`；全量离线回归新增 DEV 项后 **48/48 PASS**，474 份 SHA 零漂移；U2 blocked、生产 HOLD、10 项阻断、`--require-ready` 退出 2 不变。

## 2026-12-25 13:20 · 候选点放置可行性细化与提交收口（27/27，47/47）

- 新增独立目录（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261225-1300-p1-2-a2-candidate-placement-feasibility/README.md）：`placement_feasibility.py`、`placement_feasibility.json`、`CANDIDATE_PLACEMENT_FEASIBILITY.md`、`placement_probes.json`（27/27 PASS）、`verdict.json`，判定 `HYPOTHETICAL_PLACEMENT_FEASIBILITY_GEOMETRY_ONLY_NOT_EVIDENCE`。
- 只读静态几何 + 现有 3 个 GND 过孔基线校准：6 项硬门禁基线 3/3 通过；整盘铺铜覆盖、22 mil 热焊盘环带、元件本体降为信息性；同网接触不计违规。重点 9 点中 `HYP_395/412/128/102/194/355` 通过硬门禁，`HYP_411`（异网盘-线 4.213<6.0 mil）、`HYP_354`、`HYP_189` 失败；全量 192 中 167 过 / 25 败、整盘两面铜 90/192、环带 73/192、阻焊不桥接 192/192。
- 全量离线回归 **47/47 PASS**、证据清单 474 份 SHA 零漂移；按用户确认仅交接口径提交本地 `main`（未推送），runs/ 与 contest/ 产物不入库；U2 blocked、生产 HOLD、10 项阻断不变。

## 2026-12-25 11:25 · A2 回流几何诊断汇总（29/29，14/14 一致性）

- 新增独立目录（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261225-1120-p1-2-a2-return-geometry-diagnosis/README.md）：`diagnosis.py`、`a2_return_geometry_diagnosis.json`、`A2_RETURN_GEOMETRY_DIAGNOSIS.md`、`diagnosis_probes.json`（**29/29 PASS**）、`verdict.json`，判定 `A2_RETURN_GEOMETRY_DIAGNOSIS_SUMMARY_NOT_EVIDENCE`。
- 9 份只读 SHA 绑定，只读串联拓扑可达性 → 缺口区间 → 假设性缝合过孔敏感性 → 192 候选距离排序；14/14 交叉一致性 PASS（上游绑定与冻结真源一致、V1/V2 距离、总缺口、覆盖比例、铺铜面积、485/192 候选池、top3 等）。
- 按严重度输出 W1–W5 几何薄弱环节清单与 5 段逐段画像：V2 `(1520,1514)` `415.0301 mil` minimax 瓶颈、`29ebc9cc` 唯一 `DIRECT_WEAK`（覆盖 `0.192049`、段内缺口 `134.1199 mil`，同参考层最长连续缺口链 `108.023 mil`）、V1 `147.8513 mil` 且 BLUE 专用回流过孔 0、最近 GND 过孔 `35636d88` 投影落缺口内、整体 `DIRECT_CONTINUOUS 0 / PARTIAL 4 / WEAK 1` 覆盖 `0.522903` 不变。附假设性改进敏感性（485→192，两目标相对基线 Δ `-365.7798 / -330.725 mil`，共同关键点 `(1520.0,1484.0)`，最近 3 `HYP_395/411/412`）。
- 排障：上游 `delta_target_mil` 为相对上一步增量，改为末值减基线；禁止措辞检查排除上游 `interpretation_limits` 否定句但保留 `scope` 校验。全量离线回归新增该条 DEV 项后 **46/46 PASS**（含 244 项单测，474 份 SHA 零漂移）。U2 blocked、生产 HOLD、不排名、分差 null、10 项阻断、`--require-ready` 2、未提交未推送均不变。

## 2026-12-25 10:55 · 192 个候选点按换层点距离排序（28/28）

- 新增独立目录（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261225-1042-p1-2-candidate-distance-ranking/README.md）：`distance_ranking.py`、`candidate_ranking.json`（192 行全表）、`CANDIDATE_RANKING.md`（★ 标出最近 3）、`ranking_probes.json`（**28/28 PASS**）、`verdict.json`，判定 `HYPOTHETICAL_GEOMETRY_DISTANCE_RANKING_ONLY_NOT_EVIDENCE`。
- 口径依据普通多层板换层回流特性：主距离取候选点到 BLUE 换层点 V1 `(1254,1414)` / V2 `(1520,1514)` 的最短欧氏距离 `min(d_V1, d_V2)`；到 BLUE 中心线距离仅反映沿线邻近度，到现有 GND 过孔距离仅作 ≥24 mil 不相交约束，仅作辅助对照。并列时 `d_V2` 优先（V2 基线 `415.0301 mil` 为 minimax 瓶颈）→ `d_V1` → 坐标升序。
- 最近 3 个：`HYP_395 (1498.7868,1535.2132)`、`HYP_411 (1520.0,1484.0)`、`HYP_412 (1520.0,1544.0)`，全在 V2 侧 `30.0000 mil`。最小距离上共 5 点并列（另含 V1 侧 `HYP_128`、`HYP_102`），报告完整披露并按瓶颈优先规则确定前 3。
- 7 份只读 SHA 绑定，复用 `stitching_sensitivity` 同源铺铜与 485→192 候选；自检 18 正例 + 10 负例。全量离线回归新增该条 DEV 项后 **45/45 PASS**（CI 16 + GATE 6 + ABC 11 + DEV 12，含 244 项单测，474 份 SHA 零漂移）。U2 blocked、生产 HOLD、不排名、分差 null、10 项阻断、`--require-ready` 2、未提交未推送均不变。

## 2026-12-25 09:10 · 假设性 GND 缝合过孔位置纯几何敏感性评估（30/30）

- 新增独立目录（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261225-0910-p1-2-stitching-sensitivity/README.md）：`stitching_sensitivity.py`、`stitching_sensitivity.json`、`sensitivity_probes.json`（**30/30 PASS**）、`verdict.json`、`README.md`，判定 `HYPOTHETICAL_GEOMETRY_SENSITIVITY_ONLY_NOT_EVIDENCE`。
- 明确物理边界：新增 GND 缝合过孔不改变已铺铜多边形，对面层覆盖 `0.522903` **不变**、不声称覆盖率提升；只量化换层点/沿线到最近 GND 过孔的最短几何距离，非回流路径长度/电感/阻抗/场量。
- 7 份只读 SHA 绑定，复用 A2 同源铺铜（按层 union 面积 `1771.498 / 2208.52 mm²` 一致，现有 3 个 GND 过孔全在两层铜内）。485 个几何不相交候选（距 BLUE 中心线 ≥17 mil、距现有过孔 ≥24 mil）中 **192 个**中心点严格位于两层 GND 铺铜内；主 `objectives` 仅用 192 可行点，`objectives_unfiltered_reference` 保留 485 点理论下界对照（不得作布局建议）。
- 基线 V1 `147.8513` / V2 `415.0301` mil、沿线 max `443.0011` / mean `227.9716`（59 采样点）。`MINIMAX_LAYER_CHANGE` +3 颗降至 `49.2503 mil`（-88.13%）；`MINIMAX_ROUTE_COVERAGE` +3 颗降至 `112.2761 mil`（-74.65%）；两目标共同关键点 `(1520.0,1484.0)`。17/24 mil 与两面铜 `within` 均为几何条件，非 DRC/DFM/电气连接。
- 排障留痕：初版按 `fill:` 键覆盖单层铺铜误判「0 个可行候选」，按层 `union_all` 修正为 192/485；无约束首步点不在两面铜内，证明约束生效。全量离线回归新增该条 DEV 项后 **44/44 PASS**（CI 16 + GATE 6 + ABC 11 + DEV 11，含 244 项单测，474 份 SHA 零漂移）。U2 blocked、生产 HOLD、10 项阻断、`--require-ready` 2、未提交未推送均不变。

## 2026-12-25 08:45 · A2 参考铜缺口区间精确化：换层点与 GND 过孔投影落点判定（23/23）

- 新增独立目录（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261225-0845-p1-2-a2-gap-intervals/README.md）：`gap_intervals.py`、`gap_intervals.json`、`gap_interval_probes.json`（**23/23 PASS**）、`verdict.json`、`README.md`，判定 `GAP_INTERVALS_RESOLVED_NOT_RETURN_PROOF`。用户取消关机，继续开发线；阶段 C 全为外部实测，故补 A2 拓扑分析明确留白的缺口位置问题。
- 复用 `stage_a_geometry` / `pulse_geometry` 同源口径（6 份只读 SHA 绑定），把逐段覆盖比例分解到 BLUE 折线坐标区间：总覆盖 291.1465 mil、总缺口 265.6424 mil = 6.747317 mm、加权覆盖率 0.522903，与 A2 逐段及总缺口 6.747318 mm 一致。
- **关键判定**：V1 `(1254,1414)`、V2 `(1520,1514)` 两换层点的 4 个相邻段端点中心线**全部 `GAP`**；3 个 GND 缝合过孔中最近 `35636d88`（74.0 mil）投影落点 `(1200,1340)` 位于 `fa009a02` 缺口内（`GAP`），另两个在开放端覆盖区（`COVERED`）；同参考层连续缺口链 6 条（跨换层断开），最长 108.023 mil = 2.743784 mm 位于 `29ebc9cc` 中段。
- 口径收紧：`TOL=1e-3 mil` 吸收 4 位小数舍入避免换层点误判 `UNDEFINED`；缺口链仅在同一 `reference_layer` 内合并，不构造跨层绕行代理量。标 `GEOMETRY_INTERVAL_ANALYSIS_ONLY_NOT_EVIDENCE` / `NOT_EVIDENCE` / `NOT_FIELD_SOLVE` / `NOT_RETURN_CURRENT_PROOF`；不调 `validate_solve_result`、不写 `solve_result.json`。全量离线回归新增该条 DEV 项后 **43/43 PASS**（CI 16 + GATE 6 + ABC 11 + DEV 10，含 244 项单测，474 份 SHA 漂移 0）。U2 blocked、生产 HOLD、10 项阻断、`--require-ready` 2、未提交未推送均不变。

## 2026-12-24 23:55 · 开发线全量离线回归（42/42，关机前收口）

- 新增独立目录（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261224-2355-p1-2-offline-regression/README.md）：`offline_regression.py`、`offline_regression.json` **42/42 PASS**，证据清单 474 份 SHA 前后漂移 0，判定 `OFFLINE_REGRESSION_PASS_NOT_EVIDENCE`。覆盖 CI 16（含 244 项单测）+ GATE 6 + ABC 13 + DEV 7。
- 修复 3 类真实问题：① 0.60 槽合入漏刷的 `examples/F_Pulse_R2/evidence/project-gate.json`（三字段 SHA）、`review/data.js`、`review/lab-data.js`，按官方写回工具同步至当前 PCB `ad55990d…`，`build_review.py --check`、`pulse_lab.py --check` 与 244 单测转绿；② `stage_a_geometry.py --self-test` 会写回真实 `stage_a_geometry.json`（now() utc + CRLF），致冻结 SHA `833c285a…` 漂移，已精确还原原件并改为只读核对；③ `check_formal_backfill_readiness.py` 三处 U1 入槽前过时断言按现状修正（9/9）。
- 证据清单刷新 474/474 + `--self-test` 6/6；U2 blocked、waive ≠ closed、生产 HOLD、不排名、分差 null、10 项阻断、`--require-ready` 2、未提交未推送均不变。

## 2026-12-24 23:50 · 阶段 B/C 离线门禁硬化与通用参数冒充反例（20/20）

- 用户要求跳过板厂继续后续优化与阶段。新增独立目录（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261224-2350-p1-2-dev-bc-gate-hardening/README.md）：`bc_gate_hardening.py`、`hardening_probes.json` **20/20 PASS**、`verdict.json`。
- 两处可判定形式缺口披露：D1 `a3_b_skeleton.validate_solve_result` 仅验 64 位 hex + 非空字符串，A1/A3 SHA、solver 版本、10.0% 容差、输入 `.sif` SHA 未与冻结锁/来源文件绑定，演练标记未拦截；D2 `stage_c_plan.validate_stage_c_result` 禁用来源清单不含 `elmer_simulation` 且未交叉校验禁止仿真声明，自签 SHA 对齐后开发线 `.vtu` 可形式上过关。
- 新增只增不减的 `hardened_validate_solve_result`（12 类来源链与锁绑定）与 `hardened_validate_stage_c_result`（仿真冒充交叉校验）；主入口 `validate_sourced_inputs(allow_synthetic=False)` 拒绝 20 项通用参数（25 项错误）已复核。3 基线 + 1 正例 + 1 真实锁拒 + 14 冒充/篡改拒绝 + 2 披露，判定 `DEV_BC_GATE_HARDENING_PROBES_PASS_NOT_EVIDENCE`。强化层仍不验 signer 身份/原件来源。
- 冻结真源全未改、未写 `solve_result.json`、未调 `validate_solve_result` 关闭正式判据；U2 blocked、生产 HOLD、不排名、分差 null、10 项阻断、`--require-ready` 2、未提交未推送均不变。

## 2026-12-24 23:40 · 跳过板厂信息，用通用参数继续开发：参数化 `.sif` 两档真跑（14/14）

- 用户明示无法获得板厂信息，要求跳过板厂内容、用通用参数继续开发。新增独立目录（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261224-2340-p1-2-dev-parameterized-sif/README.md）：`dev_sif_renderer.py`、`dev_sif_comparison.json`、`dev_sif_parameter_map.json`、`dev_sif_probes.json` **14/14 PASS**、`verdict.json`、`work/coarse|fine`。
- 相对假设工况演练的增量：按 `mesh.header` 实体表码 `202`/`303`（百位为 body 号）识别真实 Elmer 2-body 分区（`2=WINDOW_VIEW_L1` 窗口介质、`3=BLUE/GND 铜合并体`），`mesh.names` 的 7 BLUE + 6 GND Gmsh 物理组合并如实登记；Dk 4.3 / Df 0.02 / 铜厚 3.5e-5 真正进入 `Material` 段并被 Elmer 解析；20 项通用参数逐项核对 13 项 `sif_keyword` + 7 项注释登记。
- 两档真跑 exit 0、2× `.vtu`、RELC 2.0→0.0；NRM `1.4798958e+11` / `1.4652613e+11`（相对差 0.9889%）、CPU 0.36 / 0.83 s。排障留痕：误把 Gmsh 物理组当 Elmer body 致 fine NaN，按 `mesh.header` 修正后稳定。判定 `DEV_PARAMETERIZED_SIF_ONLY_NOT_EVIDENCE` / `SYNTHETIC_NOT_PHYSICAL`；正式模板 20 占位符未动、未调 `validate_solve_result`、未写 `solve_result.json`；U2 blocked、生产 HOLD、10 项阻断、`--require-ready` 2、未提交未推送均不变。

## 2026-12-24 23:20 · U2 门禁反例：为什么一直 blocked（16 条探针）

- 用户「先做门禁反例，看 U2 为什么一直 blocked」。新增独立目录（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261224-2320-p1-1-u2-gate-counterexamples/README.md）：`u2_gate_counterexamples.py`、`u2_gate_counterexamples.json`、`u2_gate_probes.json`、`verdict.json`、`README.md`。只读真实工作区，临时契约副本调用真实 `check_preflight_closure.py` 与 `pulse_preflight.py --r2 --require-ready`，哨兵 SHA 零漂移。
- **根因**：U2 属 `supplier_confirmation` 高信任双主体比对判据（板厂镀后成品槽宽公差 + 连接器厂家配合尺寸可比 + 原件 SHA + 三字段 `attestation`）；`inbox/U2/` 仅有空模板，`batch1_result.json` 判 `can_close=false`，用户明示无法取得板厂回函并选 `WAIVED_BY_USER`（waive ≠ closed）。
- **反例 PASS 16/16**：2 基线 + 11 拒绝/状态不变 + 2 形式边界披露。CAM 0.60 复核、典型参数、waiver、A2 拓扑分析四类真实文件 SHA 命中仍因高信任缺签署被拒；追加证据不改 blocked；编造原件被 SHA 绑定挡住。诚实披露：机器门禁不验 signer 身份/原件来源、不锁定判据 `evidence_type`，自签或降级类型属伪造/篡改且 `--require-ready` 仍退出 2。收尾刷新证据清单 474/474（6/6）、修正 `p1_readiness.py` 两处过时自测断言（11/11）；全链 `PASS_REPLAY_ONLY`、负例 10/10。全部状态不变，未提交未推送。

## 2026-12-24 23:10 · A2 拓扑回流路径可达性分析（26/26）

- 用户「先做 A2，把拓扑回流路径可达性分析做出来」。新增独立目录（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261224-2310-p1-2-a2-topology-reachability/README.md）：`topology_reachability.py`（12 份 SHA 绑定 + 信号链/参考面图模型 + 点-线段距离矩阵 + 红线校验 + 26 探针）、`topology_reachability.json`、`verdict.json`、`topology_probes.json` **26/26 PASS**、`README.md`。
- 唯一几何真源 A2 冻结基线；信号链 6 junction 单一简单路径（换层点 35.8067% / 91.0199%）、参考面 2 节点经 3 个 GND 缝合过孔 1 连通分量（模型假设）；加权直接投影覆盖 0.522903、缺口 6.747317 mm、最长缺口段覆盖 0.192049；3 个 GND 过孔点-线段距离复算与 A2 逐点一致；换层点 V1/V2 最近 GND 过孔 147.8513 / 415.0301 mil。
- 判定 `TOPOLOGY_REACHABLE_DIRECT_PROJECTION_DEGRADED_NOT_RETURN_PROOF`；`NOT_EVIDENCE` / `NOT_FIELD_SOLVE` / `NOT_RETURN_CURRENT_PROOF`，不构造绕行代价代理量、不调 `validate_solve_result`、不写 `solve_result.json`。全部绑定与门禁状态不变，未提交未推送。

## 2026-12-24 16:55 · 两档收敛对照演练：NRM 与耗时比较（27/27）

- 用户「先做两档收敛对照演练，比较收敛范数和耗时」。新增独立目录（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261224-1655-p1-2-two-level-convergence-drill/README.md）：`convergence_drill.py`（14 份 SHA 绑定 + 隔离副本两档各 3 次真跑 + 序列/耗时解析 + 对照 + 红线校验 + 探针）、`convergence_comparison.json`（主交付）、`verdict.json`、`convergence_probes.json` **27/27 PASS**、`work/coarse|fine`、`README.md`。
- **先探测再设计**：`Steady State Max Iterations=10` 实测 NRM 仍只有 ITER=1/2、RELC 在 ITER=2 归零后提前收敛（`Static Current` 线性稳态 + UMFPack 直接解），**不存在迭代衰减曲线**，故对照定为内部收敛健康 + 两档范数差 + 3 次重复耗时统计，不编造曲线。
- **实测**：coarse（0.254 mm / 6,383 节点 / 12,315 单元）NRM `[0.22797574, 0.22797574]`、CPU 0.40/0.43/0.38 s（中位 0.40）、0.0627 s/千节点；fine（0.127 mm / 25,015 节点 / 49,188 单元）NRM `[0.22905601, 0.22905601]`、CPU 0.91/0.92/0.88 s（中位 0.91）、0.0364 s/千节点。NRM 相对差 **0.4739%**、CPU 比 **2.275×**、节点比 **3.919×**、`healthy_refinement=true`；两档 exit 0、stderr 空、结果 25 B 二进制 VTU 占位、NRM 有限非增且 3 次重复一致。
- **口径与边界**：NRM 是 Elmer 数值迭代范数，不是 BLUE 回流场量；两档范数差 ≠ A3-4 三项关键量 10% 收敛验收；耗时含进程启动与网格加载，是本机该规模区间观察、非性能基准。标 `TWO_LEVEL_CONVERGENCE_DRILL_ONLY_NOT_EVIDENCE` / `SYNTHETIC_NOT_PHYSICAL` / `NOT_EVIDENCE`；`a3_4_convergence_acceptance_performed=false`、`validate_solve_result_called=false`，不写 `solve_result.json`、正式模板 20 占位符逐字节未动、14 份绑定 SHA 一致、未改上轮目录与任何门禁。U2 仍 blocked、waive ≠ closed、生产 HOLD、不排名、分差 null、`ABC_NOT_ADMITTED` 10 项阻断、`--require-ready` 退出 2、未提交未推送不变。

## 2026-12-24 16:16 · 按 A 走：补齐演练典型参数与 case.sif 交付（只读校验 17/17）

- 用户「就按 A 走，先出演练用的典型参数和 case.sif」。核实 15:05 两样已落盘并真跑通过，但 `assumed_inputs.json` 仅 7 项数值方法参数，未覆盖正式模板 20 个 `<REQUIRED_*>` 占位符的典型值映射 → 在同目录（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261224-1455-p1-2-assumed-condition-drill/TYPICAL_PARAMETERS.md）补齐，不另起目录。
- 新增 `typical_parameters.json`（20 项：19 项 `ENGINEERING_ASSUMPTION_NOT_SOURCED`，`U2.30` 单列 `TOPOLOGY_CLUE_NOT_SOURCED_EXCITATION`；每项带 `sif_keyword`/`basis`/`drill_counterpart`/`unit_of_truth`/`drill_consumption`）、`TYPICAL_PARAMETERS.md`（参数表 + 两档 case.sif 全文 + 参数→sif 映射 + 真跑结果 + 6 条红线 + 复放命令）、`check_typical_parameters.py`、`typical_parameters_probes.json` **17/17 PASS**。
- **技术事实**：典型参数不能让正式模板可执行（`Voltage`/`Frequency`/`Rise Time`/Dk/Df 非 `StatCurrentSolve` 输入；BC1/BC2 的 `Target Boundaries(1)` 编号冲突；求解器结构由 A3-3 决定）。正式模板 20 占位符逐字节未动；`drill.py::render_sif()` 为唯一真源，校验器 importlib 调它做逐字节比对，禁止手改漂移。
- 复验：`check_typical_parameters.py` errors=0 / 17/17；`drill.py` 真跑两档 exit 0（NRM 0.22797574 / 0.22905601）、`--self-test` 19/19、`--verify-only` errors=0、`case.sif` SHA `c974c51f…` 与 verdict 一致。状态不变：`does_not_fill_formal_template=true`、`SYNTHETIC_NOT_PHYSICAL`/`NOT_EVIDENCE`、U2 仍 blocked、waive ≠ closed、生产 HOLD、不排名、分差 null、`ABC_NOT_ADMITTED` 10 项阻断、`--require-ready` 退出 2、未提交未推送。

## 2026-12-24 15:05 · 无法获得板厂回函：开发线换思路（假设工况演练 + 外部原件放弃声明）

- 用户明示拿不到 U2 板厂回函，选择「A 假设工况演练 + B 放弃声明」。新增 `开发线证据/P0-Pulse-R2-BLUE/20261224-1455-p1-2-assumed-condition-drill/`：`EXTERNAL_ORIGINALS_WAIVER.md`（`WAIVED_BY_USER`）、`assumed_inputs.json`、`drill.py`、`verdict.json`、`drill_probes.json`、`work/coarse|fine`、`README.md`。
- 两档网格**真跑**：`StatCurrentSolve` 非平凡解，coarse exit 0 / 2 结果 / NRM 0.22797574 / 0.43s，fine exit 0 / 2 结果 / NRM 0.22905601 / 0.87s；`--self-test` 19/19。仅验证求解链/工具链/网格可用，标 `SYNTHETIC_NOT_PHYSICAL` / `NOT_EVIDENCE`，不产出 BLUE 回流场量、不调用 `validate_solve_result`、不写 `solve_result.json`；正式 `.sif` 模板与 20 个 `<REQUIRED_*>` 占位符逐字节未动。
- **waive ≠ closed**：U2 仍 blocked、16 项契约与 `preflight.json` 不动、门禁一条不放宽、不代签；投板/排名线永久 BLOCKED（除非用户明示撤销并补齐原件）。生产 HOLD、不排名、分差 null、`ABC_NOT_ADMITTED` 10 项阻断、`--require-ready` 退出 2、未提交未推送不变。下一阶段只做不依赖外部原件的内容（A2 纯几何回流路径分析、归档复核、门禁反例等）。

## 2026-12-24 14:20 · P1-2 阶段 A 正式测试执行清单落盘（只读顺序固化）

- 新增 `开发线证据/P0-Pulse-R2-BLUE/20261224-1420-p1-2-stage-a-formal-test-checklist/`：`FORMAL_TEST_CHECKLIST.md`（15 项可勾选 + 6 条红线 + 5 项已完成冻结项 + 9 份可并行作业单）、`stage_a_checklist.py`、`stage_a_checklist.json`、`stage_a_checklist_probes.json`、`README.md`；`--self-test` 23/23 PASS、绑定链 9/9、作业单 9/9、verdict `FORMAL_TEST_CHECKLIST_READY_NOT_EXECUTED`。
- 顺序按 SOP 8 步与阶段 A 执行器：`A1（与 U2 共用签署原件）→ A3-4 容差/GND 签署 → A3-1/2/3 来源值 → --run 只读验收 → 人工确认回填 → 复放门禁`；A2 已完成冻结禁止重做。当前 `next_step=1`、槽位 1/5、A3-4 未确认、stage_a PARTIAL、10 项阻断。
- 边界：清单不执行任何回填、不代签、不填 `effective_uf`、不改契约/preflight/5 槽/A2/A3-B/A3-4/总准入/PCB/主线 CAM 归档与 `cam.json`；生产 HOLD、不排名、分差 null、`--require-ready` 退出 2、未提交未推送不变。执行器验收通过 ≠ 阶段 A 关闭，阶段 A 关闭 ≠ 投板放行。

## 2026-12-24 12:55 · 当前版一键 CAM/Gerber 重导出与 0.60 mm 槽命令复核（PASS）

- 新增 `开发线证据/P0-Pulse-R2-BLUE/20261224-1250-cam-060-reexport/`：隔离 headless 副本真调 `pcb_ManufactureData.getGerberFile`（一键导出默认参数）重出 15 成员包（215,207 B），`--self-test` 9/9、verdict `CAM_060_REEXPORT_SLOT_CHECK_PASS`。
- 复核以 PCB 实测为准：4 个 SLOT PAD `hole.height=0.6000 mm` / `width=1.20 mm`；新 `Drill_PTH_Through.DRL` 为 `T02C0.60000`、4 条 `G85` 刀程 0.60 mm、槽心 Δ=0、`T01`/`T03` 与 NPTH/Via 孔数刀具及 7 层 Gerber 格式不变；旧归档为 `T02C0.50000` + 刀程 0.70 mm。`fabrication()` 不校验槽钻刀直径，此前 recompute 通过不等于导出随改版重录。
- 边界：15 成员仅 `PCB下单必读.txt` 字节相同，其余 14 SHA 全变（导出时间戳 + 临时副本重铺铜非确定），故不登记为可复现制造级导出、不替换主线 `Pulse_R2_Review.zip` 与 `evidence/cam.json`；正式更新留正式测试/放行时由提交人执行。生产 HOLD、不排名、分差 null、U2 blocked、10 项阻断、未提交未推送不变。

## 2026-12-24 12:39 · 一键重放包清单补齐 U1 原件（self-test 5/6 → 6/6）

- `evidence_pack_manifest.py` 的 `EVIDENCE` 组补入 `inbox/U1/HRO_TYPE-C-3-1-M-17_hroparts.pdf` 与 `inbox/U1/attestation.json`：U1 入槽后契约 `USB1/U1.evidence[1]` 指向该原件，`check_preflight_closure` 要求其存在且 SHA 匹配，原清单漏收导致隔离骨架的 `preflight_closure_gate` 报 stale、`skeleton_replay_pass` 探针失败。清单 472→474，`verify --self-test` 6/6 PASS、474/474 ok。仅补收录范围，未改判据/契约/attestation/生产状态；生产 HOLD、U2 blocked、10 项阻断不变。

## 2026-12-24 12:11 · 同一 4 处槽孔补丁合入主线 A/B、同步 profile 并完成冻结证据链收敛

- 用户授权将隔离候选已验证的同一 4 处 `PAD.hole.height`（19.685→23.622 mil，0.50→0.60 mm）补丁应用到参赛版 A（`0ee4813d…`→`ad55990d…`）与候选 26 B（`0343af42…`→`2e186399…`），并同步 `profiles/pulse-land-patterns.json`（`9a197100…`→`ca9b770b…`：C283540 4 行 `OVAL_SLOT` 槽宽 0.5→0.6 + `slot_width_revision`）。闭环另需同步原理图 `P1.esch2`（`eac30833…`→`9313c6a6…`）与 layout 阶段快照 `layout.epcb2` 内嵌的同一封装各 4 处；实测差异仅这 4 个 `hole.height`，无其他字段变化。
- 派生证据与登记按官方工具重生成/收敛：`land_patterns.inspect` matched 24/24 differences 0、`pulse_preflight.py --r2 --write`、`electrical.py --refresh-suite`、`quality.py --refresh-suite`（R2 83/83 点 coverage 92.2%）、`route_rules.select` 重算内容哈希、57 处 PCB SHA 绑定 + 19 处 sch SHA 绑定 + artifacts/契约证据绑定迭代收敛 + 活跃基线常量 10 轮同步。历史结果 JSON 与 codex/second-party 包按惯例保留留证，改版前副本全部在 `20261224-1132-mainline-slot-060-merge/backup/`。
- 当前版 EDA 复核（`20261224-1155-mainline-a-final-live-drc/`）：`sch.drc=[]`、`pcb.drc=[]`、飞线 0、36 器件/140 脚/22 网、走线 200/过孔 48、GBL 37,488 B SHA 吻合、质量 51/51 veto [] HOLD；`cli.json.sources` 已绑定新 A 与新原理图 SHA。
- 全链回归恢复一致：`verify_evidence_pack` 472/472、`replay_all` `PASS_REPLAY_ONLY`（7 gates 全 PASS）、`project_gate --recompute` ok、`p1_2_stage_gate` 10 项阻断且 `binding_chain ok=True`（自检 17/17）、V07/V09/契约/规则/质量/电气门禁与 27/27、48 项自检全绿、`--require-ready` 退出 2。
- **诚实边界**：U2 仍 `blocked`（无板厂签署原件/attestation；0.20 mm 环宽、镀后成品槽宽公差与检验口径待书面确认），U3 槽心到板边 1.8616 mm 待样件实测，`Pulse_R2_Review.zip` 仍为改版前 CAM 归档（钻孔文件对应 0.50 mm 槽宽，制造级导出未重录）；阶段 A 未推进、生产 HOLD、不排名、分差 null、未提交未推送。详见 `开发线证据/P0-Pulse-R2-BLUE/20261224-1132-mainline-slot-060-merge/README.md`。

## 2026-12-24 09:50 · USB1 槽孔 0.60×1.20 最小裕度修正（隔离候选）、U2 作业单更正与板厂确认请求

- 新增 `开发线证据/P0-Pulse-R2-BLUE/20261224-0950-slot-060-revision/`：可复跑 `revision_patch.py` 在完整工程副本中把 4 个 USB1 槽 PAD `hole.height` 19.685→23.622 mil（0.50→0.60 mm），焊盘 1.00×1.70、槽长 1.20 不变，X 环宽 0.20、长宽比 2.0；候选 PCB SHA `ad55990d…`，`land_patterns.inspect` matched 24/24 differences=0，净距不变。
- U2 作业单更正为 PTH 金属化有铜槽（`NPTH_Through=4` 为四角 Ø3.20 安装孔），新增正式板厂确认请求 `fab_confirmation_request.md`；未代造回函/attestation，U2 仍 blocked。
- 主线 PCB/profile/契约/生产状态未改（47 处冻结证据绑定 + EDA 桥接不可用，当前版 DRC 不能重跑）；生产 HOLD、不排名、分差 null、`--require-ready` 退出 2 均不变。

## 2026-12-24 09:30 · USB1 槽孔归类更正与 1.0 mm 改版影响评估（只读）

- 更正 09:20 节：`PCB1.epcb2` 实测 USB1 4 槽为 `plated=true` PTH 金属化槽 0.50×1.20 mm（焊盘 1.00×1.70、环宽 0.25、槽心到板边 1.8616 mm）；`NPTH_Through=4` 是四角 Ø3.20 mm 安装孔，非 USB1 槽。嘉立创有铜槽最小宽 0.5 / 长 1.0 / 长≥2×宽三项满足；HRO 原厂推荐 0.60×1.20。
- 新增 `开发线证据/P0-Pulse-R2-BLUE/20261224-0930-slot-width-impact/`（只读脚本/JSON/README）：量化槽宽→1.00 焊环归零、扩焊盘 1.50 铜间距 0.62→0.37、槽长→2.00 槽端距板边 0.8616、槽长→1.00 刀程 0.50 等 6 情景；推荐最小改动 0.50→0.60 并索取 U2 书面公差确认。未改 PCB/契约/生产状态，全链 SHA 绑定与 U4a 未重验。

## 2026-12-24 09:20 · U1 按用户明示授权入槽回填；U2 槽孔 DFM 冲突待修

- 新增公开原件核查目录 `开发线证据/P0-Pulse-R2-BLUE/20261224-0915-public-source-probe/`：HRO 官网 TYPE-C-31-M-17 原版图纸 PDF（含尺寸箭头，REV. A / DRAWN 2015.5.13，SHA `a0596b55…`）与嘉立创工艺参数/技术指导离线快照。读图确认 `2.60±0.1` 与 `3.80±0.1` 为相邻两段水平尺寸、`PCB EDGE` 单独标注不共用基准；U1 第 3/4 问无厂家文字覆盖。嘉立创公开参数显示无铜槽孔最小槽宽 1.0 mm（本设计 NPTH 0.50/0.70 差 0.50 mm）、有铜槽最小槽长 1.0 mm（0.70 不足），无版本号与针对本设计的槽宽换算检验口径。
- 用户明示选「U1 按图纸入槽」：原件入 `inbox/U1/`、按标题栏转录四字段 `attestation.json`、`apply_batch1.py --apply` 回填 U1（`closed 7 / partial 1 / blocked 8`）。契约 SHA `bb922d51…` → `51fdcafa…`，同步 7 处活跃基线登记；全链回归 472/472、`PASS_REPLAY_ONLY`、`ABC_NOT_ADMITTED` 10 项阻断、`--require-ready` 退出 2、执行器自测 27/27 与 48/48 通过。阶段 A 未推进（A1 与 U2 共用原件、U2 仍缺；A3 来源与容差确认仍缺），生产 HOLD、不排名、分差 null、未提交未推送不变。

## 2026-12-23 23:35 · 阶段 A 正式回填输入验收执行器主体（27/27 探针，未跳步）

- 用户「不可以先跳过这些内容！做其他的阶段的开发！」。先只读复放正式回填就绪判定（`FORMAL_BACKFILL_WAITING_EXTERNAL`、5 槽 0/5 及逐槽缺件），再补齐 8 步中第③步的专属离线主体 `开发线证据/P0-Pulse-R2-BLUE/20261223-2335-p1-2-stage-a-input-runner/`（README、verdict、`stage_a_input_runner.py`、全 `null` 模板、27 探针、拒解实证）。
- 主线串联 7 份冻结绑定 SHA 与生产 HOLD → 复用 `apply_batch1.validate_inbox("U2")` 保证 A1 与 U2 共用签署原件 → A3-1..3 有来源数值/引文/责任人/源文件 SHA（禁 guess/设计复算/典型曲线/模板冒充）→ A3-4 容差责任人明示确认与 GND 口径；默认只读、绝不写回阶段 A 状态/锁/契约/`preflight.json`。实测 `--self-test` 27/27 PASS、空白模板 `--run` `REFUSED_PAYLOAD` 退出 2（26 错），全链回归 472/472、`PASS_REPLAY_ONLY`、`ABC_NOT_ADMITTED` 10 项阻断、`--require-ready` 退出 2 不变。未执行回填、未代签、未填 `effective_uf`；生产 HOLD、不排名、分差 null、未提交未推送。

## 2026-12-23 23:16 · 正式回填顺序 SOP 与只读就绪判定（等待责任方原件与实测）

- 用户决策「等责任方原件和实测到位，按正式顺序执行 A/B/C 回填」。新增 `开发线证据/P0-Pulse-R2-BLUE/20261223-2315-p1-2-formal-backfill-sop/`（README、verdict、只读 `check_formal_backfill_readiness.py`、`readiness_probes.json`），固化 8 步正式顺序与 5 条禁止捷径，明确 A1 与 U2 共用板厂能力版本、C3 五项前置依赖、成果包验收 ≠ 阶段 C 关闭。
- 只读判定 `FORMAL_BACKFILL_WAITING_EXTERNAL`（5 槽 0/5、B/C 输入 0/3、A3-4 未确认），9/9 探针 PASS，读前后 7 份关键文件 SHA 不变、真实 inbox 未生成 `attestation.json`。本轮未执行任何回填，未改契约/preflight/5 槽/阶段 A-B-C 计划与骨架/PCB/工具源码/安全策略，未代签、未填 `effective_uf`；生产 HOLD、不排名、分差 null、`--require-ready` 退出 2、`ABC_NOT_ADMITTED` 10 项阻断不变、未提交未推送。

## 2026-12-23 23:02 · 阶段 C 成果包执行器主体落盘（48/48 探针，未产出真实成果包）

- 用户「继续开发！」。新增 `开发线证据/P0-Pulse-R2-BLUE/20261223-2302-p1-2-stage-c-result-runner/`：`stage_c_result_runner.py` + `result_package.template.json` + `runner_state.json`/`runner_probes.json`/`refusal_probe.json`/`README.md`/`verdict.json`，对应 A/B/C 总准入 `c_validate_result_called` 无主体。主线串联冻结绑定 SHA 校验（计划书 `9412a28b…`、脚本 `7fee0bf6…`、11 份输入绑定、生产 HOLD）、成果包来源/attestation/原件与 raw 数据双 SHA 门禁、直接委派 `stage_c_plan.validate_stage_c_result`、默认只读与显式 `--emit-to` 精确落盘复验；执行器不生成任何实测/DFM/attestation，不写回阶段 C 计划、契约或生产状态。
- 实测 `--self-test` **48/48 PASS**（隔离合成夹具 + 39 类负例）；空白模板 `--run` `REFUSED_PAYLOAD` 退出 2（28 错）；真实 `stage_c_results/` 不存在、`result_packages_emitted=0`；`ABC_NOT_ADMITTED` 10 项阻断不变、阶段 C 计划 28/28、阶段 B 执行器 26/26、规则门禁 OK。未改契约/preflight/候选 26/阶段 C 计划/阶段 B 执行器/工具源码/安全策略，未调 EDA 写操作、未代签、未填 `effective_uf`；生产 HOLD、不排名、分差 null、未提交未推送。至此 A/B/C 离线机器主体齐备，剩余 10 项阻断均需现实依据或正式回填。

## 2026-12-23 22:49 · 阶段 B 求解执行器主体落盘（26/26 探针，未跑真实场求解）

- 用户选「阶段 B 求解执行器主体」。新增 `开发线证据/P0-Pulse-R2-BLUE/20261223-2250-p1-2-stage-b-runner/`：`stage_b_runner.py` + 两份全 `null` 接口模板 + `runner_state.json`/`runner_probes.json`/`refusal_probe.json`/`README.md`/`verdict.json`。主线串联绑定 SHA 校验、20 占位符来源值/引文/A1 attestation/A3 来源文件/容差确认、占位符渲染、真调锁定 `ElmerSolver.exe` 两档并收原始输出与日志 SHA、关键量出处校验（执行器绝不生成/估算场量）、既有 `a3_b_skeleton.validate_solve_result`，通过才写 `solve_result.json`，不写回骨架。
- 验证：`--self-test` **26/26 PASS**（真实 ElmerSolver 拒解 + 隔离合成全链 + 21 类负例）；空白模板 `--run` 退出 2 `REFUSED sourced_inputs`；`replay_all` `PASS_REPLAY_ONLY`（26/9/7、hold=OK）、规则门禁 OK、`ABC_NOT_ADMITTED`（10 项阻断不变，主体就绪 ≠ 场求解执行）。合成 stub 标注 `SYNTHETIC_NOT_PHYSICAL`、不落盘为真实证据；骨架仍 `NOT_EXECUTED`、A1/A3 仍缺、A3-4 容差未确认；未改契约/preflight/候选 26/A3-4 锁/模板/网格/骨架/工具源码/全局 Skill/安全策略，未调 EDA 写操作、未代签、未填 `effective_uf`；生产 HOLD、不排名、分差 null、未提交未推送。因 `HANDOFF.md` SHA 更新同步重生成 472 文件清单并复放 `verify_evidence_pack.py` / `p1_readiness.py`。

## 2026-12-23 22:42 · 全项目只读勘察与下一阶段判定（开发线 P1-2 离线主体）

- 用户「浏览整个项目，接下来可以进行那个阶段的开发！」。实测 `p1_readiness`=`READY_FOR_OFFLINE_DEVELOPMENT | BLOCKED`（10 项非 closed、5 槽空）、`replay_all`=`PASS_REPLAY_ONLY`（26/9/7、hold=OK、`--require-ready` 退出 2）、`ABC_NOT_ADMITTED`（10 项阻断、`can_enter_p1_3=false`）；22:08 后无新实质开发产物。
- 判定：可进 **P1-2 开发线离线机器主体**，首选阶段 B「参数化场求解执行器 + 两档网格收敛自动跑通」（Elmer 26.2.1、两档网格、A3-4 锁、20 占位符 `.sif`、`validate_solve_result`/`validate_stage_c_result` 已就绪，缺执行器主体），次选阶段 C 成果包校验器主体；不可进 P1-3/排名/分差/投板，A 3 项与 C 4 项需现实依据已按 22:06 明示 `DEFERRED_TO_FORMAL_TEST`，方案③不替代现实依据。红线：独立新目录、不改绑定链、A1/A3 保持 null/占位符、未填时真实拒解留证、合成夹具非物理结论且不落盘为真实证据。备选 P0.4 提交推送需当次确认。纯只读勘察 + 记录，未改契约/preflight/PCB/工具源码/生产状态，未提交未推送，生产 HOLD、不排名、分差 null、不关机。

## 2026-12-23 22:07 · 「需现实依据延后到正式测试」只读口径记录

- 新增 `开发线证据/P0-Pulse-R2-BLUE/20261223-2207-deferred-to-formal-test/`：`deferred_to_formal_test.py` / `.json` / `deferred_probes.json` / `README.md`，探针 **11/11 PASS**。
- 13 项需现实依据判据标 `DEFERRED_TO_FORMAL_TEST`（开发阶段不填不催不代签），5 项未延后（接口占位符、机器门禁、生产 HOLD、离线成果、禁止捷径）；9 份作业单可并行发出。
- 投板/排名线仍 `BLOCKED`，`ABC_NOT_ADMITTED`（10 项阻断）、6/2/8、生产 HOLD、不排名、分差 null、`--require-ready` 退出 2 不变。

## 2026-12-23 17:10 · A3-4 求解器/网格/容差锁定与阶段 B 参数化 .sif 模板

- 新增 `开发线证据/P0-Pulse-R2-BLUE/20261223-1710-p1-2-stage-b-sif/`：`stage_b_sif.py` / `a3_4_lock.json` / `sif_template_manifest.json` / `sif_template_probes.json` / `sif_refusal_check.json` / `sif/{coarse,fine}/case.sif` / `README.md`。
- 独立锁定 A3-4（Elmer 26.2-main Rev b9ae2cf、SHA `5c482392…`、GPL-2.0、两档网格 0.254/0.127 mm、三项关键量 10% 工程预设容差且 `owner_confirmed=false`），不改动 15:18 骨架 `a3_b_skeleton.json`（`filled_values=0`、SHA `9615a183…`），不破坏下游哈希绑定链。
- 两档 `.sif` 各 20 个 `<REQUIRED_A1_*>` / `<REQUIRED_A3_*>` 占位符、无物理数值；探针 **14/14 PASS**，隔离目录真实调用 `ElmerSolver.exe` 拒解（退出 1、无结果文件）。全套复验通过，证据包 472/472。
- 边界：A1 原件与 A3-1..A3-3 有来源数值仍缺，阶段 B `NOT_EXECUTED`、阶段 C `PLANNING_ONLY_NOT_EXECUTED`；6/2/8、生产 HOLD、不排名、分差 null、`--require-ready` 退出 2 不变。

## 2026-12-23 16:47 · A/B/C 三阶段总准入检查（只读编排）

- 新增 `开发线证据/P0-Pulse-R2-BLUE/20261223-1647-p1-2-stage-gate/`：`p1_2_stage_gate.py` / `.json` / `gate_probes.json` / `README.md`，直接编排 `mesh_input_generator.validate_inputs`、`a3_b_skeleton.validate_solve_result`、`stage_c_plan.validate_inputs` / `validate_stage_c_result`，并核对 A 阶段 verdict/探针、全链 SHA 绑定与生产 HOLD，不重写底层判据。
- 当前 `ABC_NOT_ADMITTED`、阻断 10 项（A 3 / B 2 / C 5）、绑定链与生产 HOLD 完整；探针 17/17 PASS（隔离副本篡改与底层检出正/负例）。
- 边界：`stage_abc_admitted=true` 不等于 P1-3 可进；6/2/8、生产 HOLD、不排名、分差 null、`--require-ready` 退出 2 不变。

## 2026-12-23 16:36 · 阶段 C 实测 / DFM 计划框架（离线前置，无实测或 DFM 结论）

- 新增 `开发线证据/P0-Pulse-R2-BLUE/20261223-1636-p1-2-stage-c-plan/`：`stage_c_plan.py` / `.json` / `stage_c_probes.json` / `README.md` 与 `requests/` 三份空作业单模板。绑定 PCB `0343af42…`、A2 `5e36f70b…` 等 11 份输入 SHA，探针 **28/28 PASS**（含隔离副本篡改 A2 几何、翻转生产状态、填入 A3 值、以场求解冒充实测、模板当原件等负例）。
- 三类条目：`C1_fab_assembly_dfm`（能力版本/DFM/钢网/1:1 贴装/共同制造条件双方确认）、`C2_prototype_measurement`（6 个 BLUE 测量点锚定 A2 实测坐标，采样/带宽/激励全 null）、`C3_emc_thermal`（五项前置全冻结才允许执行）。未来成果须过 `validate_stage_c_result`。
- 边界：`PLANNING_ONLY_NOT_EXECUTED`、`measured_values_filled=0`，未出 DFM 报告、未测样机、未跑 EMC/热、未替代 inbox 5 槽原件与 attestation；6/2/8、生产 HOLD、不排名、分差 null、`--require-ready` 退出 2 不变。

## 2026-12-23 16:35 · BLUE 近端两档网格输入与自检（离线前置，非场求解）

- 新增 `开发线证据/P0-Pulse-R2-BLUE/20261223-1625-p1-2-mesh-inputs/`：`mesh_input_generator.py` 严格绑定 A2 `5e36f70b…` / PCB `0343af42…`，按用户 GND 口径生成 L1/L2 2D 视图；coarse 0.254 mm（12,782 节点 / 25,558 单元 / 580 边界元）、fine 0.127 mm（50,053 节点 / 100,100 单元 / 1,160 边界元），经 `gmsh 4.15.0` 与 `ElmerGrid 26.2-main (Rev: b9ae2cf)` 生成并互校。
- `case_template.sif` 无 Equation/Solver/Material/BodyForce，实证 `ElmerSolver` 退出 1 且无结果文件；探针 19/19 PASS（含负例拒绝与隔离副本真实生成）。边界：不填 A1/A3 数值、未写 A3-4、无 3D 层叠、无场量，`field_solve_executed=false`、`proven_return_for_blue=false`；6/2/8、生产 HOLD、不排名、分差 null、`--require-ready` 退出 2 不变。

## 2026-12-23 16:18 · 复用本地工具链编译 Elmer 26.2.1（工具链就绪，非 BLUE 场求解）

- 用户要求优先复用本地已装软件、否则装工作目录。命中 Rtools45 GCC 14.3.0 + gfortran + 静态 OpenBLAS 0.3.30 + cmake 3.31.8、Espressif ninja 1.12.1、FreeCAD gmsh 4.15.0；未安装 MSYS2，产物全在工作目录 `.toolchain/elmer/`。
- `elmerfem-release-26.2.1` 编译安装退出 0（1246 步）：`ElmerSolver.exe` / `ElmerGrid.exe` / `libelmersolver.dll` / 141 求解器模块，版本 `26.2-main (Rev: b9ae2cf)`；链接需 `-Wl,--exclude-libs,ALL`。官方 `AnalyticalTest` PASSED（相对误差 `2.185219e-08`）。溯源 `.toolchain/elmer/build_provenance.json`。
- 边界：仅工具链就绪；A1 原件与 A3 有依据数值仍未落盘，B 仍 `NOT_EXECUTED`，未写 A3-4、未生成 BLUE 两档网格与场量。6/2/8、生产 HOLD、不排名、分差 null、`--require-ready` 退出 2 不变。

## 2026-12-23 15:18 · GND 结构口径登记与 A3 / B 参数化骨架

- 新增 `开发线证据/P0-Pulse-R2-BLUE/20261223-1518-p1-2-a3-b-skeleton/`（开发线纯离线产出）：A3 四项参数槽位（`value` 全 `null`、`filled_values=0`）+ 来源登记 + 校验规则；B 求解器契约 / 输入 SHA 绑定 / 两档网格收敛计划 / 输出留痕要求 + `validate_solve_result` 严格结果校验器（`NOT_EXECUTED`、`results=[]`，无任何场量数值）。探针 21/21 PASS。
- 用户明示 GND 结构口径（节点连线阶段不刻意连 GND 节点；两层板双 GND 铺铜 + 过孔缝合即完成 GND 布局）登记为 `DESIGN_TOPOLOGY_POLICY`，作为 B 的参考面建模假设；仅覆盖拓扑/直流连续性，不证明高频回流或 EMC，不豁免 A1 原件、A3 有依据数值、B 两档收敛、C 实测/DFM 与 16 项契约。
- `docs/ROADMAP.md` 15:18 段同步记录；契约 `bb922d51…` / preflight `63707777…` / PCB `0343af42…` 不变，6/2/8、生产 HOLD、不排名、分差 null、`--require-ready` 退出 2 不变。

## 2026-12-23 14:53 · 就绪判定拆分为「开发线」与「投板/排名线」

- `开发线证据/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/p1_readiness.py` 升级 `p1-readiness-v2`（11/11 探针）：开发线 `READY_FOR_OFFLINE_DEVELOPMENT`（离线可复放门禁/探针/证据包 + 生产 HOLD 完整性，不以责任方原件或 `--require-ready` 退出 0 为前提，另列任务级 `external_inputs_pending`）；投板/排名线 `BLOCKED`（兼容 `verdict` 字段，死守 16 项全 closed + `--require-ready` 退出 0 + 共同制造条件 + 材料授权澄清 + P1-2 A/B/C）。新增反例 `development_cannot_bypass_production_hold`。
- `docs/ROADMAP.md` 14:53 段明确两条线口径：更正把 `manufacturing review pending` 门禁误作开发门禁的混淆；开发线可继续推进 P1-2 离线可验证部分与门禁/证据硬化，投板 HOLD、不排名、分差 null 原封不动。

## 2026-12-23 13:13 · 责任方原件优先：只读入槽管道与人工确认门槛

- 新增 `开发线证据/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/intake_pipeline.py`（只读，4/4 探针）：一键合并 5 槽预检、两批 dry-run、batch23 manifest binding 判定，输出 `WAITING_EXTERNAL_ORIGINALS` 并打印人工确认后的逐条命令（含 batch1 `--apply` 后刷新 binding 的显式步骤）；`INTAKE_STATUS.md` 同步修正引号笔误并补刷新步骤。
- 实跑现状仍为 5 槽全 `EMPTY_ORIGINAL`、两批 dry-run 6 项全 false；未执行 `--apply`、未构造 attestation、未刷新 binding；契约 `bb922d51…`、6/2/8、`--require-ready` 退出 2、生产 HOLD、不排名、分差 null 不变。

## 2026-12-23 13:08 · 用户明示走方案③：接受机器门禁替代组织意义独立复核

- `docs/SOURCES.md` 与工作区 `HANDOFF.md` 同步写入用户明示决策：接受「机器门禁 + 可重放证据」替代组织意义独立复核；仅替代复核主体独立性，不替代 6 类责任方原件、实测、场求解、共同制造条件或生产放行，改回须用户再次明示并留痕。
- `p1_readiness.py` 的 `organizational_independent_review` 改为 `ACCEPTED_BY_EXPLICIT_DECLARATION`（`blocks_p1_gate=false`），新增 `independent_review_decision=OPTION_3_ACCEPT_MACHINE_GATE`；探针 9/9（含无声明退回阻断、仅凭声明不解锁 P1）。证据包清单纳入 `HANDOFF.md` 与 `docs/SOURCES.md` 两份口径输入，472/472 SHA 一致、`PASS_REPLAY_ONLY`、反例 10/10。verdict 仍 `BLOCKED`、契约 6/2/8、`--require-ready` 退出 2、生产 HOLD、不排名、分差 null。

## 2026-12-23 13:00 · 方案①会话隔离闭环与就绪判定口径补细

- 新会话只读复放回填 `second_session_result.json`（PASS_REPLAY_ONLY、[0,0,2,0]、26/9/7、10/10、6/6），独立核验 470/470、契约/preflight/PCB 哈希未漂移、两仓库干净。
- `p1_readiness.py` 新增 `option_1_session_isolation` 区分项（7/7 探针）：方案①会话隔离闭环 ≠ 组织意义独立复核，verdict 仍 `BLOCKED`、生产 HOLD、6/2/8。

## 2026-12-23 11:33 · 方案①复放实跑与回填

- 按 `SECOND_SESSION_REQUEST.md` 实跑四条命令全过（26/9/7、10/10、`--require-ready` 退出 2、阶段 A 6/6），关键 SHA 前后一致、除结果文件外零字节改动。
- `second_session_result.json` 如实回填为 `PASS_REPLAY_ONLY`，并显式标注 `independent_second_session=false`（执行主体为编写重放包的同一会话）；`p1_readiness` 复判仍 `BLOCKED`，方案①仍待新会话按 `MESSAGE_TO_NEW_SESSION.md` 覆盖回填闭环。

## 2026-12-23 11:19 · 下一阶段就绪只读判定与失效指令标注

- 新增 `p1_readiness.py`（重放包只读脚本，6/6 反例探针）：枚举 16 项契约、5 槽位、`--require-ready` 退出码、B 组对照实验与独立复核决策、P1-2 A1/A3，输出 `BLOCKED` / `READY_FOR_P1` 与按责任归属分组的缺口清单；同步纳入证据包清单（470 文件）。
- 判定：B 组对照实验与 P1 门禁正交，跳过不影响 P1；组织意义独立复核非 Codex 专属，需用户明示处置；真正阻断是 6 类责任方原件与共同制造条件、材料授权与 `SOURCES.md` 澄清、P1-2 A1/A3 与阶段 B/C。
- 原地标注 `HANDOFF.md` 4 处已失效的行动指令；门禁复放全绿（244 项单测 OK、`PASS_REPLAY_ONLY`、规则门禁 OK、`--require-ready` 退出 2、470/470）。未改产品工具/测试源码、契约、`preflight.json`、生产状态或候选 26。

## 2026-12-23 10:41 · 6 槽位 dry-run 判定与隔离副本演练

- 真实 dry-run 6 项全 `can_close=false`（`attestation.json missing`；C1b 另需 `--accept-c1b` 明示口径决策），预检 `{'EMPTY_ORIGINAL': 5}`。
- 新增 `dryrun_proof.py`（作业单入口（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/INTAKE_STATUS.md））：用 `evidence_pack_manifest.json` 的 469 文件清单在临时根构造隔离副本，副本 5 槽放**明确标注 `PROBE PLACEHOLDER / NOT A REAL SIGNATURE` 的演练占位原件**与合规 attestation，沙箱结束删除，绝不进入真实 inbox。`dryrun_proof.json` 记录 **7/7 探针**：沙箱 6 项全 true、两 batch 各自 `--apply` 退出 0 且 `gate_exit=0`、真实工作区契约 SHA 与 inbox 未变；并实测顺序 `--apply` 时第二个 batch 因 `manifest binding stale` 被拒（真实回填须刷新 `binding.closure_contract.sha256`）。
- 演练只证明管道在合规输入下可用，**不关闭任何真实判据**、不构成组织意义独立复核或任何实测/签署证据。全量复放：244 项单测 OK、`PASS_REPLAY_ONLY`、预检 6/6、`--require-ready` 退出 2、契约 `6/2/8`、production HOLD。

## 2026-12-23 10:17 · 复放通过；责任方原件入槽位判定为外部动作

- 复放：`replay_all.py` → `PASS_REPLAY_ONLY`（26 artifacts / 9 证据 / 7 门禁 / hold=OK），`--r2 --require-ready` 退出 2，规则门禁 OK、`verify` 469/469、244 项单测 OK；契约 `6/2/8`、SHA `bb922d51…` 未改。
- **判定**：「把责任方原件入槽位」是 6 类外部责任方产生签署文件的动作，执行方无原件且铁律禁止代签、禁止构造 `signer`/`date`/`original_sha256`。机器判定 5 槽全 `EMPTY_ORIGINAL`，`apply_batch1.py` / `apply_batch23.py` dry-run 全 `can_close=false`（`attestation.json missing`），C1b 另需 `--accept-c1b` 明示口径决策。
- 新增（作业单入口（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/INTAKE_STATUS.md））：`intake_precheck.py` 纯只读四态预检（`EMPTY_ORIGINAL`/`ATTESTATION_MISSING`/`ATTESTATION_INVALID`/`READY_FOR_DRY_RUN`），列原件 SHA、按 `validate_inbox` 同套规则验 4 字段、给每槽下一步；`--self-test` **6/6 PASS**，主运行 `{'EMPTY_ORIGINAL': 5}`。探针检出 `validate_inbox` 对 `signer` 只判非空、模板占位符会被放行，预检器**加严**拒绝 `<填：…>`/尖括号值（加严非放宽，`READY_FOR_DRY_RUN` 仅表示可跑 dry-run）。
- 边界：预检器不写 `attestation.json`、不代签、不改契约与生产状态；未改产品工具/测试源码、`preflight.json`、`effective_uf`、候选 26 正式字节、全局 Skill、安全策略；未调 EDA 写操作、未进 P1-3、未代决独立复核替代方案。生产 HOLD、不排名、分差 null 不变。

## 2026-12-23 10:05 · 可验证证据包清单（判定不能进下一阶段后的离线优化）

- 用户「继续优化，还是可以先进入下一阶段？」。判定 **P1-3 / P1 功能开发 / 排名 / 分差不能进**：`pulse_preflight.py --r2 --require-ready` 退出 2、契约 6/2/8、preflight 四组未关闭、共同制造条件与组织意义独立复核缺位。按 ROADMAP 边界继续做离线可复放优化。
- **新增**（指南（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/REPLAY_GUIDE.md））：`evidence_pack_manifest.py` 生成 469 文件清单（相对工作区根 + SHA-256 + 分组）；`verify_evidence_pack.py --root <目标根> --self-test` 校验缺项/字节一致性并在隔离骨架上跑真实 `replay_all.py`；`REPLAY_GUIDE.md` 追加「干净环境取回证据包」三步用法。分组：`replay_pack` 8 / `gates` 7 / `gate_modules` 28（门禁源码递归解析 import，含函数内动态 import）/ `evidence` 9 / `rule_gate_deps` 15 / `contract_evidence` 33 / `check_data` 345 / `native_projects` 72 / `artifacts` 26。
- **完备性由机器逐轮检出**：初版 60 文件 `5/6`，隔离骨架复放暴露 4 个门禁失败；按报错补齐 import 链、契约 evidence、R2 证据目录、`native_files()` 原生工程、`project_gate` 案例 evidence、`profiles/evidence/review/references` 与 F_Pulse/F_Pulse_R2 案例目录，最终 **469 文件、6/6 探针**。`skeleton_replay_pass` 证明只含清单文件的隔离骨架能跑出 `PASS_REPLAY_ONLY`；另含缺文件被拒、SHA 篡改被拒、无关文件不误伤、真实根基线。
- 口径：清单是**当前工作区字节状态快照**，证据更新后须重生成，否则 `verify` 报 `sha_mismatch`（预期行为）；覆盖 7 门禁在骨架上实际读取的全部文件，不声称覆盖未来新增门禁，新增后 `--self-test` 会检出。
- 复放：244 项单测 OK、重放包 `PASS_REPLAY_ONLY`（26/9/7、hold=OK）、`verify` 469/469 ok、规则门禁 OK、`--require-ready` 退出 2、production HOLD。边界：未改产品工具/测试源码、契约、`preflight.json`、生产状态、候选 26 正式字节、全局 Skill、安全策略；未调 EDA 写操作、未构造 attestation、未进 P1-3、未代决独立复核替代方案。

## 2026-12-23 09:40 · 独立复核替代方案选型（推荐方案①，不代决口径不变）

- 用户「独立复核那套，你帮我挑一个最合适的」。从 ROADMAP/HANDOFF 列出的三方案中推荐 **① 另一会话重放探针**：会话隔离、只读、完全可逆、零口径让步、一条命令几十秒；产出正好是将来若走 ③ 的实证输入。明确声明执行主体仍属同一账号/模型体系，**不构成组织意义独立复核**。
- 不选另两个的理由：② 第三方只读签署虽唯一真正跨主体，但 Codex 不可用、无现成第三方、成本最高且当前四组未关闭时**不解锁 P1**，保留为最终选项；③ 明示接受「机器门禁 + 可重放证据」替代本质是口径让步，须写入 HANDOFF 与 `docs/SOURCES.md`（公开仓库对外口径、不可逆、改回留痕），而 `SOURCES.md` 材料归属授权澄清本身未解除、证据未齐全，提前认输不解锁 P1。**③ 仍需用户明示，不代决口径不变**。
- 落地：作业单（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/SECOND_SESSION_REQUEST.md）（复用重放包目录）——给新会话的可复制提示词、6 条可判定验收判据（`PASS_REPLAY_ONLY` 退出 0、7 门禁、`--require-ready` 必须 2、HOLD 断言、10/10 与 6/6 探针、除两份结果文件外无字节改动）、`second_session_result.json` 回填模板与 `declared_not` 清单、三方案选型留痕表；含禁止改证据/契约/生产状态、禁止代签 attestation、禁止因复放通过宣称可进 P1 等禁止项。
- 边界：只落作业单与记录，**不等于已完成复放**；未写 `docs/SOURCES.md`、未改「留给用户决策、不代决」口径、未关闭任何判据、未进 P1-3；生产 HOLD、不排名、分差 null 不变。下一步：用户开新会话按提示词复放并回填结果，之后仍按责任方原件 → 契约全 closed → P1-2 阶段 B/C 顺序推进。

## 2026-12-23 09:28 · P1-2 阶段 A 离线准备（A2 完成、A3 登记、A1 如实 BLOCKED）

- 用户说明 Codex 无法使用、要求替代其工作；判定 Codex 的活分三类：① B 组「同等条件复现实例 D」对照实验自变量是执行宿主/模型，WorkBuddy/Hy4 同宿主代跑即实验失效，不代跑；② 组织意义独立复核不能由同一主体自证，替代方案仍不代决；③ 接手方工程执行可替。用户在决策项中选「先做阶段 A 离线准备（推荐）」，本轮据此执行 `PLAN.md` 阶段 A 中**不依赖责任方原件**的部分，不进 P1-3、不改任何结论或生产状态。
- **A2 几何细化**：入口（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/README.md） · 机器结论（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/verdict.json） · 几何结果（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261223-0920-p1-2-stage-a/stage_a_geometry.json）。`stage_a_geometry.py` 从候选 26 当前 PCB 重算，6 份输入逐份记 SHA，`pcb_sha256` 五方（PCB 实测 / stage.artifacts.pcb / copper / geometry / 离线基线）一致才通过。结果：BLUE 5 段 / 2 过孔 / 2 焊盘网，总长 **14.142438 mm**（与 `selected_c26.json` 精确值一致）；近端窗口半径 200 mil；窗口内 8 过孔（GND 3，最近 74 mil）、同层异网 LINE 对 BLUE 最小边缘距 **10.0 mil**、对面层 GND 参考铜缺口 **6.747318 mm（265.64 mil）**、最低覆盖率 0.192049。三条诚实边界：邻近 GND 过孔 `proven_return_for_blue=false`（与基线 `loops_mentioning_blue` 为空一致）；参考铜覆盖比例只是轮廓与中心线几何相交，不是回流路径/平面完整性/场求解结论；10.0 mil 是同层异网 LINE 局部口径，不含焊盘/过孔，与发布全局最小异网间距 9.217 mil 不冲突、不替换。
- **A3 来源登记**：`SOURCES_REGISTERED_NO_VALUES_FILLED`，`filled_values=0`。激励波形/频率/上升沿、端口定义、边界条件与求解域、求解器与网格收敛 4 项全部 `missing_sourced_value`/`not_executed`；唯一线索是 `PCB_STAGE_FINAL.json` 的整板 SI 条件「SWD ≤1 MHz / I²C 100 kHz，实测与仿真未做」，明示不可用作 BLUE 专用激励定义。**A1 层叠与材料** `BLOCKED_EXTERNAL_INPUT`：需板厂能力版本 + 责任方原件与 attestation，设计侧复算不得冒充。故 `stage_a_status=PARTIAL_A2_A3_REGISTERED_ONLY`，**阶段 A 未关闭**。
- 探针 **6/6**（改基线 SHA / 改 copper SHA / 改发布舍入长度 / 删一段 BLUE 走线 / 改近端半径 / 未变异基线），隔离副本、真实 PCB 与证据只读。全量复放：`unittest discover` **244 项 OK（72.795s）**、一键重放包 `PASS_REPLAY_ONLY`（26/9/7、hold=OK）、规则门禁 OK、`--r2 --require-ready` 退出 2、production HOLD。
- 边界：纯离线几何重算与来源登记，不跑 EDA、不做场求解、不测样机、不证明仿真/合规；几何改动需重跑脚本生成新基线、不得改写候选 26 正式字节。未改产品工具/测试源码、V09 六类结论、契约、`preflight.json`、`effective_uf`、生产状态、全局 Skill、安全策略；未调 EDA 写操作、未构造 attestation。下一步 A1 原件入槽位 → A3 设计侧给来源 → 阶段 B 求解器与两档网格收敛 → 阶段 C 实测/DFM；阶段 B/C 未执行前不进入 P1-3。独立复核替代方案仍留用户决策、不代决。

## 2026-12-22 23:42 · Codex 无法接手后的三项离线优化（不进 P1-3）

- 用户说明 Codex 暂时无法接手并要求执行后续一系列优化。判定 **P1 功能开发 / 排名 / 分差仍不能进**：`pulse_preflight.py --r2 --require-ready` 退出 2、四组未关闭、共同制造条件与组织意义独立复核缺位；Codex 无法接手不改变硬阻断。本轮只做离线、可复放、不需外部责任方输入的优化，不降门槛、不伪造关闭、不代决独立复核替代方案。
- **优化 1 · 一键证据重放包**：入口（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/README.md） · 第二方指南（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261222-2335-replay-pack/REPLAY_GUIDE.md）。`replay_all.py` 只读复放 26 artifacts SHA 新鲜度、9 份关键证据、7 个门禁（规则门禁 / V07 stage final / V09 六类 / closure 契约门禁退出 0，`--r2 --require-ready` 必须退出 2，quality/electrical `--check` 退出 0）与生产 HOLD 断言；基线 `PASS_REPLAY_ONLY`。`probe_negative.py` **10/10**（3 正对照 + 7 类篡改：artifact SHA 不符 / 文件缺失 / 证据缺失 / 伪造 `production_release` / 伪造 require-ready 退出 0 / 伪造全 closed / 伪造 `effective_uf`），隔离临时夹具、真实工作区只读。这是「机器门禁 + 可重放证据」的机器侧准备，**不等于组织意义独立复核**；替代方案仍留用户/第三方明示决定并写入 HANDOFF 与 `SOURCES.md`。
- **优化 2 · 批次 2/3 外部输入补齐路径打通（未伪造关闭）**：入口（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261222-2340-batch23-inputs/README.md）。3 份可直接发出的正式请求作业单（③ 贴片厂/钢网厂 → `L2`；④ 样件装配/结构 → `U3` `U4b` `S2`；⑤ 样机实测 → `L3` `C1c` `C1d`）+ `batch23_inputs_manifest.json` + `apply_batch23.py`（复用 `apply_batch1.validate_inbox`，dry-run 默认，`--apply` 校验原件 SHA 与 attestation 后回填判据、重放门禁、失败回滚原字节；不碰 `preflight.json`/`effective_uf`/生产状态）+ `inbox/3|4|5/` 槽位与 attestation 模板。至此契约 `external_inputs_required` 的 6 类责任方全部有作业单与收件槽位。实测 dry-run 三槽 `can_close=false`、契约 SHA `bb922d51…` 未变、**6/6 探针**（占位符 / attestation 缺失 / SHA 占位 / 原件 SHA 不符被拒，完整填写接受，dry-run 不改契约）。
- **优化 3 · P1-2 计划与 BLUE 近端回流离线可复放基线**：入口（本地归档：开发线证据/P0-Pulse-R2-BLUE/20261222-2350-p1-2-plan/README.md）。`PLAN.md` 把阶段 A 输入准备 / B 场求解与收敛 / C 实测 & DFM 计划展开为逐阶段输入、验收、责任方与依赖；`blue_return_baseline.py` 从 6 份当前证据重算并校验 `pcb_sha256` 跨证据一致，自检 **3/3**。数值口径已避免两套差值：`copper.json` 的 BLUE 为舍入值 14.142，精确候选长度取 `selected_c26.json` = **14.142438 mm**，基线 14.320985，差 **0.178547 mm / 1.2468%（约 1.25%）**；0 直角、117 paths、7 loops、GND 1771.498/2208.52 mm²、48 过孔、55 泪滴、13 neckdowns、最小焊盘间距 9.044 mil。**7 个 loops 全是电源脚去耦回路、`loops_mentioning_blue` 为空**，当前证据无 BLUE 近端回流专用路径/过孔与层叠材料/激励/边界条件/网格收敛/场分布数值，故**场求解本身、实测与 DFM 未执行**，不构成 P1-2 关闭。
- 验证：`unittest discover` **244 项 OK（70.993s）**、重放包 `PASS_REPLAY_ONLY`（26 artifacts / 9 证据 / 7 门禁 / hold=OK）、规则门禁 / V07 stage final / V09 门禁 / closure 门禁全通过、`--require-ready` 退出 2、quality/electrical `--check` 通过且 production HOLD。本轮**未改产品工具/测试源码**，未改候选 26、原版、工程 PCB、`preflight.json`、`preflight_closure.json`、全局 Skill 与安全策略，未调 EDA 写操作、未构造 attestation。
- 边界不变：生产 HOLD、不排名、分差 null、`ranking_blockers` 非空；四组实质关闭需 6 类责任方输入，共同制造条件、材料授权与 `SOURCES.md` 澄清、组织意义独立复核、P1-2 场求解/实测/EMC/热/DFM 仍未解除，**P1-3 未进入**。下一步按 `PLAN.md` 与批次作业单补齐外部输入，证据齐全前不排名、不算分差、不放行生产。

## 2026-12-22 23:20 · P0-4 提交推送与全套回归环境闭合

- 用户「交接工作，并且完成下一步的优化」。按 23:08 交接段与 ROADMAP「下一阶段建议（P1-1 后更新）」判定本轮做 **P0-4 提交推送积压交付**，并闭合 22:40 起悬置的全套回归复现缺口；**不进入 P1 功能开发**。
- **回归环境根因与固化口径**：默认 `python` 3.13.14 不含 shapely，`E:/Temp/BoardCraftGeometry` 的扩展是 `cp314-win_amd64`（ABI 不匹配，此前 7 个 loader ImportError + 2 个 FAIL）；`D:/software/FreeCAD 1.1/bin/python.exe` 为 Python 3.11.14 + shapely 2.2.0（P0 离线复算原环境）。用它复放 `unittest discover -s tests -p "test_*.py"`：**244 项 OK、0 ERROR（84.708s）**，未改任何工具/测试源码即闭合「全套 244 项回归未复现」。后续接手统一用该解释器跑几何/质量/电气类门禁，勿用 `PYTHONPATH=E:/Temp/BoardCraftGeometry` 配 3.13 解释器。
- **同环境门禁复放**：规则门禁 OK、V09 六类门禁 OK、closure 门禁 OK（4 组 16 项 `{'closed':6,'partial':2,'blocked':8}`、无伪造关闭、expected exit 2）、`pulse_preflight.py --r2 --require-ready` 实测退出 **2**、`quality.py --check` 与 `electrical.py --check` 通过且 `production HOLD`。V07/V09 证据包、`PCB_STAGE_FINAL.json` 与 `preflight_closure.json` 的字节与 SHA 未改。
- **提交推送**：代码笔 `0814a03` 合入 `tools/check_v09_review.py`、`tools/check_preflight_closure.py` 与两份自包含回归测试（4 文件 960 行）；本笔文档笔（CHANGELOG、ROADMAP）一并推送到 `origin/main`。根仓库按约定仅本地提交（无 remote）。21:42～23:08 积压的文档口径与新工具全部落盘。
- 边界不变：生产 HOLD、不排名、分差 null；U1/U2 仍 `awaiting_original`、C1b 严格口径；preflight 四组实质关闭需 6 类责任方输入，BLUE 近端回流场求解、实测/EMC 认证/热实测/DFM、共同制造条件、材料授权与 `SOURCES.md` 澄清、组织意义独立复核仍待处理。未改候选 26/原版/工程 PCB/`preflight.json`/全局 Skill/安全策略，未调 EDA 写操作、未构造 attestation。
- 下一步：责任方原件入 `inbox/U1|U2/` 并照 `inbox/ATTESTATION_GUIDE.md` 填 `attestation.json` → `apply_batch1.py` dry-run → `--apply`；之后批次 2（③ ④）、批次 3（⑤）；证据齐全前不排名、不计算分差、不放行生产。

## 2026-12-22 22:40 · 批次 1 外部输入补齐（① ② ⑥，U1/U2/C1b 未伪造关闭）

- 用户「先执行批次 1，①②⑥ 先关 U1/U2/C1b」。正在使用 boardcraft-contest v1.0.0（底座 boardcraft v3.0.2）；适用制造核验与证据归档 / P1-1 批次 1。证据入口 `开发线证据/P0-Pulse-R2-BLUE/20261222-2240-batch1-external-inputs/README.md`、`verdict.json`（`EXECUTED_NO_FABRICATED_CLOSURE`）。
- **U1 / U2 不能由执行方关闭**：两者 `evidence_type=supplier_confirmation` 属高信任类，关闭需责任方原件 + `attestation{signer,date,original_sha256}`，`blocked` 不得携带 attestation；代签、用 OCR/公开器件页/设计复算冒充书面确认或把 partial 写 closed 均为契约禁止捷径。本轮改为产出三份可直接发出的正式请求作业单（① 厂家 2.60 mm 基线定义与配合尺寸 4 问；② 板厂镀后成品槽宽公差与能力版本 4 问；⑥ 剩余缺口与关闭口径）、`batch1_inputs_manifest.json` 槽位、`inbox/` 收件目录与 `apply_batch1.py`（dry-run 默认；`--apply` 校验原件 SHA 与 attestation 后回填契约、重放门禁、失败回滚原字节）。
- **⑥ 实质进展**：从 Samsung 官方 weblib 规格书页内嵌 `datasheetData` 抽取两个精确 BOM 料号族的**逐点**曲线——`CL21A475KAQNNNE`（族 `CL21A475KAQNNN`，DCBias 111 点，0–25 V，5.25 V 插算 DeltaC 约 **-33.96%**）与 `CL21A106KAYNNNE`（121 点，3.37 V 约 **-31.40%**），另含 TCC/ACVolt/RippleCurr/|Z|_R；条件 1 kHz/1 Vrms/25 °C、DeltaC(%)。源页面 HTML、抽取脚本 `extract_official_curves.py` 与 `c1b_official_curves.json` 留 SHA-256，检索过程与能证明/不能证明写入 `web_search_results.json`。第三方托管规格书 PDF 的 DC Bias 是 "Sample: X5R 10uF, 6.3V" 示例曲线，已明确不能用于本 BOM 插算。
- **C1b 仍不擅自 closed**：缺独立老化（aging）逐点系列、精确封装码 `...E` 归属族数据的官方确认，且官方页标注族级典型数据、仅供设计参考、可变更；按验收口径需用户当次决策是否接受「族级官方逐点数据 + 老化项列为 open caveat」（接受则 `--apply --accept-c1b` 一键关闭，datasheet 类不需 attestation）。铁律不变：不得用该数据直接填 `preflight.json` 的 `effective_uf`，不得据此关闭 `C1c` 等 measurement 类判据。
- 验证：closure 门禁 OK（4 组 16 项、`{'blocked': 8, 'closed': 6, 'partial': 2}`、无伪造关闭、expected exit 2）、规则门禁 OK、`pulse_preflight.py --r2 --require-ready` 实测退出 2、dry-run `can_close` 三项全 false、纯标准库定向单测 10/10 与 3/3 OK。**全套 244 项回归本轮未复现**：当前 `python` 3.13.14 与 `E:/Temp/BoardCraftGeometry` 的 `cp314` shapely 扩展 ABI 不匹配（7 个 loader ImportError、2 个 FAIL，quality/electrical `--check` 报 `No module named shapely`），属环境问题非代码回归；本轮未改 `contest/BoardCraft` 任何工具/测试源码，待恢复匹配 Python 3.14 环境后重跑。
- 边界（22:56 更新）：按用户「C1b 严格口径」决策，22:56 仅向 `preflight_closure.json` 追加 C1b 官方曲线 evidence、收窄 `remaining` 与 `batch1_updates`（status 仍 partial、status_counts 6/2/8、expected exit 2 不变，契约 SHA `bfec9775…` → `bb922d51…`），并同步 manifest binding 与 verdict 的 `closure_change`；`register_c1b_evidence.py` 幂等可复放、门禁失败回滚，改前快照留存。未改 `preflight.json`、`bom.json`、`purchase.csv`、工程 PCB、工具源码、全局 Skill 与安全策略；未调 EDA 写操作、未构造任何 attestation；设计复算、公开资料入口与厂家典型数据不构成共同制造条件或实测。生产 HOLD、不排名、分差 null、**未提交、未推送**。下一步：① ② 签署原件入 `inbox/` 后回填；⑥ 保持严格口径继续补老化逐点系列与精确封装码归属确认；之后才批次 2（③ ④）、批次 3（⑤），或先做 P0-4 提交推送（需当次确认）。**23:05 补（U1/U2 attestation 模板）**：新增 `inbox/U1/attestation.template.json`、`inbox/U2/attestation.template.json` 与 `inbox/ATTESTATION_GUIDE.md`（4 步填写、`sha256sum` 求法、字段校验规则、报错对照、铁律）；发现并修正 `apply_batch1.py` 槽位口径不一致——原按输入 id 查 `inbox/1|2/`，与 manifest/作业单/README/HANDOFF 全写 `inbox/U1|U2/` 冲突，改为按判据 id，`--apply` 逻辑未改，改前快照 `probes/apply_batch1_before_inbox_fix.py.bak`（SHA `ef9df5a7…`→`356a23f4…`）。`probes/probe_attestation_template.py` 复用真实 `validate_inbox` 做正反探针 PASS（占位符拒绝 2/2、填好接受 2/2，隔离临时目录）；复放 dry-run 三项 `can_close=false`、closure 门禁 OK、规则门禁 OK、`--require-ready` 退出 2，契约 SHA `bb922d51…` 与 `preflight.json` 未变。U1/U2 仍 `awaiting_original`，未构造任何 attestation。

## 2026-12-22 22:18 · P1-1 preflight 四组收敛为验收契约（未关闭，生产 HOLD）

- 用户「先做 P1-1 的 preflight 四组收敛」。正在使用 boardcraft-contest v1.0.0（底座 boardcraft v3.0.2）；适用制造核验与证据归档 / P1-1。证据入口 `开发线证据/P0-Pulse-R2-BLUE/20261222-2218-p1-1-preflight-closure/README.md`、`verdict.json`（`CONVERGED_WITH_BLOCKED_INPUTS`）。
- **不冒充关闭**：四组关闭条件全是外部输入（供应商确认、1:1 贴装图与样件、钢网文件、实测、准确料号降容曲线）；`production_release`/`hardware_tested` 在 `pulse_preflight.py` 中硬编码 false 且 `verify()` 逐字段比对，改成 true 或填 `effective_uf` 即伪造实测。本轮把模糊待办收敛为逐项可判定验收契约 + 机器门禁，并做掉可离线闭环与可外部查证的部分。
- `preflight_closure.json`：16 项判据（closed 6 全为 design_recheck / partial 2 / blocked 8），逐项含 `criterion`/`evidence_type`/`owner`/`status`/`evidence`/`acceptance_test`/`remaining`；6 类 `external_inputs_required` 与 4 条禁止捷径；`--require-ready` 退出 0 需全部 closed 且高信任类带 attestation。
- `offline_recheck.json` 全部从当前 PCB 重算：USB1 槽心到板边 1.862 mm 与发布值一致、`patterns.json` 24 焊盘/0 差异/matched、2.60 基线含义未确认；LED1 angle=180、公共阴极 1–3 脚、22 处 Arial 丝印、无钢网层；SW 净距 7.0104/4.0386 mm；C1/C3 4.23 µF/23.64% 与 9.00 µF/11.11% 复算吻合，`effective_uf` 仍 null。
- `external_sources.json`：韩荣厂家图纸 OCR 同图出现 `PCB EDGE` 与 `2.60±0.1`/`3.80±0.1`，能证明图纸有 2.60 基线但不能证明箭头对应与板边含义；Samsung 官方 `CL21A106KAYNNN` 页确认 DC Bias/Bias TCC 图表与测量条件（1kHz 1Vrms / 12.5Vdc），未取得逐点曲线数值。WebFetch 取厂家 PDF 原文失败，未重试、未绕过，逐条写明 `cannot_prove`。
- 新增 `tools/check_preflight_closure.py`（纯标准库）与 `tests/test_check_preflight_closure.py`（自包含合成夹具 10 项）。核心防伪造：`measurement`/`physical_sample`/`supplier_confirmation`/`assembly_document` 类不得由设计复算或资料页冒充 closed，关闭需带 signer/date/original_sha256 的 attestation；`expected_exit_now` 与关闭状态绑定；未全 closed 时生产状态必须 false；外部输入须覆盖所有 partial/blocked。注册进 `AGENTS.md`、`HARDWARE_RULE_ROUTING.md`、`PCB_STAGE_REVIEW.md` 与 `engineering/tools/check_pcb_rule_gate.py`（缺项报错）。
- 验证：真实契约 PASS；16/16 反例 + 正对照、11/11 规则门禁反例 + 正对照、全套 244 项单测 OK（70.810s）；规则门禁、V07 stage final、V09 门禁、closure 门禁、`pulse_preflight --r2 --check`、quality/electrical `--check` 全通过；`--r2 --require-ready` 实测退出 2；`doctor connected:true`。
- 边界：未改 `preflight.json`/`bom.json`/`purchase.csv`/工程 PCB/`pulse_preflight.py`/候选 26/全局 Skill/安全策略，未调 EDA 写操作；设计复算与公开资料入口不构成共同制造条件；四组实质关闭、BLUE 场求解、实测/EMC 认证/热实测/DFM、`ranking_blockers`、材料授权与 `SOURCES.md` 澄清、组织意义独立复核仍待处理。生产 HOLD、不排名、分差 null。**未提交、未推送**。

## 2026-12-22 · P0-3 完成：两处门禁注册进规则门禁/规则路由，v2 登记进 artifacts

- 用户「进行下一步」。正在使用 boardcraft-contest v1.0.0（底座 boardcraft v3.0.2）；适用规则维护 / P0.4 证据硬化 P0-3。证据入口 `开发线证据/P0-Pulse-R2-BLUE/20261222-2206-p0-3-registration/README.md`。
- **5 处最小必要改动**：`PCB_STAGE_FINAL.json` artifacts 追加 `equivalence_v2`（`evidence/equivalence-v2.json`，实测 SHA `b7fa9e81…`，25→26，纯追加）；`engineering/tools/check_pcb_rule_gate.py` 追加 P0-3 检查段（`check_v09_review.py`/回归测试/evidence/阶段记录 4 文件存在，`AGENTS.md`/`HARDWARE_RULE_ROUTING.md`/`PCB_STAGE_REVIEW.md` 三处必须含 `check_v09_review.py` 与 `equivalence-v2.json` 入口，artifacts 登记的 path 与 SHA-256 实测一致）；三处规范/约定文档补门禁命令、回归入口、v2 登记要求与「不跑 EDA/不测几何/不证明性能合规」边界。缺项报错而非静默通过。
- **契约变更显式留证**：登记改写阶段记录 `9b7cc0eb…` → `40d12bcb…`，v2 `inputs.stage_record.sha256` 是 21:42 历史快照、现不匹配；写入 `stage_record_change.json`，**不改写任何历史证据**，另三份 v2 inputs 仍字节一致且为当前值，grep 确认无常驻门禁把该快照当当前值校验；v2 文件本身未改。
- **9/9 反例探针 + 1 正对照**：`probe_negative.py` 在隔离临时骨架上跑真实规则门禁，逐项删 V09 工具/测试/v2 证据、抹三处文档入口、删登记/改 SHA/改 path，均退出码 1 命中预期报错标签；未变异骨架返回 0。结果落 `negative_probes.json`。真实工作区全程只读。
- 回归 234 项单测 OK（84.309s）；新版规则门禁、`check_pcb_stage.py --stage final`（26 artifacts）、V09 门禁、quality/electrical `--check` 全通过，veto [] production HOLD。
- 已知边界：规则门禁新增检查引用本机 `runs/` 与 `contest/BoardCraft/` 证据/工具，干净 clone 需先取回证据包（缺项报错即预期行为）；门禁只做静态注册检查，不在其中跑 V09 子进程。本轮未改 v2/equivalence.json/两份 PCB/候选 26/原版/`check_v09_review.py`/全局 Skill/安全策略，未调 EDA 写操作。
- 边界不变：P0-1～P0-3 落地 ≠ 组织意义独立复核；生产 HOLD、不排名、分差 null、preflight 退出 2；`ranking_blockers`、共同制造条件、材料授权与 `SOURCES.md` 澄清、BLUE 场求解、实测/DFM 待处理。**未提交、未推送**；下一步 P0-4（确认后提交推送）。

## 2026-12-22 · P0-2 完成：V09 六类机器门禁（关闭自行复核 P1-2）

- 用户「接着做 P0-2，check_v09_review.py 加 ≥5 反例探针」。正在使用 boardcraft-contest v1.0.0（底座 boardcraft v3.0.2）；适用核验与证据归档 / P0.4 证据硬化 P0-2。证据入口：`开发线证据/P0-Pulse-R2-BLUE/20261222-2155-p0-2-v09-gate/README.md`。
- 新增 `tools/check_v09_review.py`（纯标准库，无需 shapely/几何工具链）：校验信封绑定、审查文件必须是阶段记录注册的 `engineering` artifact、25 个 artifacts 实测 SHA 新鲜度、六类 8 文本 + 3 列表字段完整、evidence 键可解析且与 checks evidence 有交集、`checks_keys` 并集恰为 8 必需键、**27 个数值锚点**由 geometry/copper/gerber/pin_check 重算并逐类比对 result/margin、open_items 与假通过措辞/THERMAL 估算声明/na 分类依据纪律。门禁明确不跑 EDA、不测几何、不证明样机性能/仿真/合规。
- 新增 `tests/test_check_v09_review.py`：仓库内自包含合成夹具（不依赖 `runs/`），3 个测试含 16 个负例子测试与 PCB SHA 绑定改动/恢复；纳入 `unittest discover` 回归入口（**未改 `quality.py --check`**，避免把仓库外路径硬编码进产品工具，网关注册属 P0-3）。
- 真实证据包探针：`probe_negative.py` baseline PASS、**15/15 反例按预期拒绝**、2/2 正对照放行；结果落 `negative_probes.json`、`gate_result.json`（`status=PASS`）、`verdict.json`。探针暴露并修复一处判定范围过宽：THERMAL「估算」声明原覆盖 `acceptance`，已收紧为只查 `result`/`margin`。
- 回归：`unittest discover` 231→**234 项 OK**（66.424s）；`check_pcb_rule_gate.py`、`check_pcb_stage.py --stage final`、新 V09 门禁、`quality.py --check`、`electrical.py --check` 全通过，veto [] production HOLD。
- 边界：P1-2 关闭的是机器门禁缺失，**不等于组织意义独立复核**；本轮未调 EDA 写操作，未改历史证据/候选 26/原版/工具源码/全局 Skill/安全策略；生产 HOLD、不排名、分差 null 不变。下一步 P0-3 注册 v2 与 V09 门禁进规则路由/规则门禁并登记 v2 进 artifacts。**未提交、未推送**。

## 2026-12-22 · P0-1 完成：补 equivalence-v2.json（证据硬化）

- 用户「先做 P0-1，把 equivalence-v2.json 补上」。追加 `开发线证据/P0-Pulse-R2-BLUE/20261222-2046-v07-v09/evidence/equivalence-v2.json`；脚本与探针在 `开发线证据/P0-Pulse-R2-BLUE/20261222-2142-p0-1-equivalence-v2/`（`build_equivalence_v2.py`、`negative_probes.json`、`README.md`）。使用 boardcraft-contest v1.0.0（底座 boardcraft v3.0.2）；适用核验与证据归档。**只追加不重写**：`equivalence.json`、`PCB_STAGE_FINAL.json`、两份 PCB、工具源码、安全策略未改。
- 数值规范化全字段签名：canonical = `[type, header(除 ticket), attrs(全字段)]`，逐类排序 SHA-256；覆盖 8 类 529 条记录，含 `path`/`pourFill` 数值轮廓/`refs`/`attrs`/`footprintPrimitives`/`padNet`；排除 `ticket`、`DOCHEAD.client/updateTime/version`、`pourFill[].id`；浮点 `.15g`。候选 26 与当前 EDA 等价态签名完全一致 `d0c95b3ce68cc4a4…`，补上旧签名（POUR/POURED 只签 netName+layerId）无法检出铺铜轮廓改写的缺口。
- 8 行差异归因表：5 行 TEARDROP `ticket` 重编号、1 行 DOCHEAD 元数据、2 行 POURED `pourFill[].id` 重生成；数值序列 2748/605 个数 `max_abs_diff=0.0`、`sequence_equal=true`。`corrigendum` 更正 `equivalence.json` 的 "save/repour metadata" 措辞为非铺铜几何变化的元数据 + 段 id 再生。
- 反例/对照探针 **7/7 通过**：4 类几何改动（pourFill 坐标、泪滴 path、LINE.startX、COMPONENT.x）签名变化被拒；3 类元数据噪声（ticket、DOCHEAD.client、pourFill 段 id）签名不变放行。`check_pcb_stage.py --stage final` 复验 OK。
- v2 `inputs` 双向记录四份实测 SHA 与 `supersedes_nothing` 声明；**尚未登记进 `PCB_STAGE_FINAL.json` 的 artifacts**，登记与规则路由一并放 P0-3。边界不变：生产 HOLD、不排名、分差 null、preflight 退出 2、独立复核缺位；实测/DFM/共同制造条件/材料授权与 `SOURCES.md` 澄清待处理。下一步 P0-2 `tools/check_v09_review.py` + 反例探针、P0-3 注册门禁。**未提交、未推送**。

## 2026-12-22 · Codex 复核缺位后的自行复核与下一阶段建议（只读自检）

- 用户「Codex 已经无法复核，你先自行复核，给出下一步阶段开发的建议」。只读自检落到 `开发线证据/P0-Pulse-R2-BLUE/20261222-2057-self-review/`：`SELF-REVIEW.md`、`verdict.json`（`SELF_REVIEW_PASS_WITH_FINDINGS`）、`self_review_probe.py`（不 import 生成脚本、独立解析 epcb2）、`diff_forensics.py`。**不冒称 Codex/第三方组织意义上的独立复核**；未改候选 26、工具源码与安全策略。
- 26/27 独立复算通过：25 artifacts SHA、12 份 CLI 捕获 SHA+字节、两份 PCB SHA 与不字节相同、发布 7 类弱签名可复现、2563 条/35 类直方图、measure/copper 复算 == 发布证据、235.208 mm / 55.56 mV / 81.36 mV / BLUE 14.142 mm / 0.7797 mm / 0.5588 mm 等全部重算复现、25/40/67 覆盖与 evidence 键可解析；常数出处可追（REVIEW.md:8、DESIGN.md:28、result.json:19），非编造。
- 唯一失败为增强检查：全字段签名下 `POURED` 不一致。逐字段定位 8 行差异为 5 行 TEARDROP `ticket` 重编号、1 行 DOCHEAD 元数据、2 行 POURED 的 `pourFill` 段 `id` 重生成而数值序列完全一致（2748/605 个数，max abs diff 0.0）。几何数值相同、等价性结论成立，但差异归因不准确。
- **P1-1**：`equivalence.json` 的 POUR/POURED 签名只取 netName/layerId、TEARDROP 不含 path，无法单独证明铺铜轮廓一致；若轮廓被改写而网名/层不变仍会误判等价。建议追加 `equivalence-v2.json`（数值规范化全字段签名 + 差异归因表 + 反例），不重写历史。**P1-2**：`check_pcb_stage.py` 只校验覆盖与哈希新鲜度，V09 六类无机器门禁、属自证，建议新增 `tools/check_v09_review.py` + ≥5 反例探针并纳入回归。P2：THERMAL/PI 均明确"估算非实测"、14 项 open_items 与 4 项 na 有依据，措辞诚实。
- 真实阻塞态：`pulse_preflight.py --r2 --require-ready` 退出码 2、`production_release=false`，四组未关闭；生产 HOLD、不排名、分差 null 不变。
- **下一阶段建议 `P0.4 证据硬化与制造条件收敛`**：P0-1 等价性 v2 → P0-2 V09 门禁 → P0-3 注册进规则路由/规则门禁 → P0-4 用户确认后提交推送 → P1-1 关闭 preflight 四组与共同制造条件 → P1-2 BLUE 近端回流场求解与实测计划 → P1-3 才谈分差与 P1 功能。P0-1～P0-3 落地前不排名、不计算分差、不放行生产。独立复核替代方案（另一会话重放/第三方签署/明示接受门禁替代）留给用户决策，本轮不代决。**未提交、未推送**。

## 2026-12-22 · 候选 26 V07 final 阶段记录与 V09 六类证据（门禁 PASS）

- 用户「先给候选 26 建 V07 stage 记录，补齐 V09 六类证据」。新目录 `开发线证据/P0-Pulse-R2-BLUE/20261222-2046-v07-v09/`：`build_v07_v09.py`（可复现、SHA 全实测）、`PCB_STAGE_FINAL.json`、`verdict.json`、`README.md`、候选 26 PCB 字节副本与 8 份 `evidence/`。使用 boardcraft v3.0.2；适用 PCB-V07 final 与 PCB-V09 六类。
- `artifacts.pcb` 与 `--pcb` 同指 `0343af426f904608…`（`20261222-0915-r2/result.json` 的 `after.source_sha256`），关闭历史 BLOCKED 项 `pcb artifact must be the current source passed with --pcb`。当前 EDA 等价态 `241079ca…` 的适用性由 `evidence/equivalence.json` 的逐类几何签名与复算报告比对支撑；**两者不字节相同被显式记录，未替换摘要**（CLI 捕获属 20:20 A/B 终检等价态）。
- 证据按当前铜路重算而非复制原版 stage-final：`measure` 40 装配对象/1126 对同网焊盘/7 组试布；`copper_review` 117 铜路/7 去耦回流/0 直角/48 过孔/55 泪滴/13 处 10 mil 降宽；inventory 从当前 PCB 原生属性导出 40 对象并按同工程分类与 `pin-check.json` 脚名导出 67 电源脚、逐项覆盖比较。25 项 checks、40 项 components、67 项 power_pins 的 rationale 均由重算结果生成。
- V09 六类（`evidence/engineering-review.json`）：电气 140/140、飞线 0、sch/pcb DRC 空、格式 0/0；PI 235.208 mm / 55.56 mV 主项 / 约 81.36 mV < 100 mV 预算 / 7/7 回流；SI BLUE 14.142 mm（基线 14.320985）、0 直角；EMC 线性电源无 SW、CC 保护先于下拉；THERMAL 沿用 31 °C 温升 / 81 °C 结温估算；FAB 0.7797 mm 工具净距 / 0.5588 mm 板边距 / 9.044 mil 焊盘间隙、GBL `pass_gate=true`、failures/pending 空。每类列对象/修订/依据/方法/验收值/结果裕量/证据/未关闭项；`not_applicable` 仅 4 项有分类依据者。
- 门禁 `check_pcb_stage.py --stage final` OK（退出码 0）；5/5 反例探针按预期拒绝（过期哈希、PI 未通过、缺逐器件记录、pcb 与 --pcb 不一致、错阶段）；231 项单测 OK、规则门禁 PASS、`quality.py --check`、`electrical.py --check` 通过、`production HOLD`。
- 边界：关闭的是 V07 证据门禁与 V09 六类当前修订设计审查证据，**不等于 P0.3 关闭**；仍缺 Codex/第三方组织意义上的独立复核，BLUE 近端回流场求解、实测/EMC 认证/热实测/DFM、共同制造条件、`ranking_blockers`、preflight 四组、材料归属授权确认与 `SOURCES.md` 澄清均待处理。生产 HOLD、不排名、分差 null；候选 26、原版、工具源码、全局 Skill、安全策略未改；**未提交、未推送**。

## 2026-12-22 · P0.3 第 10 项完整 A/B 终检链路复验 PASS（新契约）

- 用户「接着跑完整 A/B 终检链路」。落盘可复现编排 `开发线证据/P0-Pulse-R2-BLUE/20261222-2020-ab-terminal/run_ab_terminal.py`：串行两侧、每侧单 headless 会话、全部 `session close --destroy`、历史目录只读；`verdict.json overall=PASS`。
- 三个环境坑与解法：① headless 会话刚打开时 `getAllPcbsInfo`/`getAllSchematicPagesInfo`/`getAllSchematicsInfo` 全返回 `undefined`（`diagnose.py` 实测约 3 秒就绪），补 `activate.js` 轮询 + 激活文档，否则业务脚本 `pcbs[0]` 报 `EXECUTION_ERROR`；② `eda_first_pass.js` 的 `rebuildAllCopperRegions()` 经 `.eprj3` 目录工程双向同步改写副本 PCB（A `0f8c4bad…`→`dfc59441…`，聚合 counts 不变，即 `counts_collision` 现实版），故**首检前冻结输入快照**，seal/bind/rebuild 以快照为唯一输入；③ `sys_FileSystem.saveFile` 报告 saved 但不落盘，改用 `eda_gerber.js` 取 Gerber zip 的 base64 由宿主侧写 GBL。两次中间失败与两次编排失败均留证，未改写历史证据。
- 链路结果：A 快照 `0f8c4bad…`、B 快照 `3961f7fc…`（加泪滴前 50 泪滴）；两侧首检 DRC 0/飞线 0；seal+bind 均 `p03-first-pass-v1`（旧未 seal 捕获全部作废并真实重跑）；**B rebuild 新增 5 个 BLUE 泪滴**；重铺+保存 DRC 0/飞线 0；关闭重开终检 sch 140 / pcb 140、`pins_match=true`、飞线 0；GBL A 11,448 B / B 11,516 B，Gerber 一致性两侧 `pass_gate=true`、failures/pending 空（A 27 线段、B 26 线段、48 过孔）。`pcb_uuid=3f1ac29b33a177de`、CLI `4.1.128.eafc08c8`。
- 回归：全套 **231 项 OK**（64.167s）、规则门禁 PASS、`quality.py --check` 与 `electrical.py --check` 五份归档复算 PASS、production HOLD；`session list` 仅用户窗口 alive，其余 CLI 会话全 `closed`。
- 边界：关闭的是第 10 项 A/B 终检链路本身，**不等于 P0.3 关闭**，仍缺 Codex/第三方组织意义上的独立复核；V07 仍 BLOCKED（候选 26 stage 记录未绑定、装配净空与逐电源脚依据缺），V09 六类当前修订证据、BLUE 场求解、共同制造条件与分差仍 pending；`ranking_blockers` 非空、preflight 四组、材料归属授权确认与 `SOURCES.md` 澄清仍为独立决策项。生产 HOLD、不排名、分差 null；候选 26、原版、工具源码、全局 Skill、安全策略未改；**未提交、未推送**。

## 2026-12-22 · CLI live 黑名单根因查明，选 A 后复跑真实 live DRC

- 用户先问「CLI live 被黑名单怎么绕过，先查下原因」。只读排查定位到打包 CLI 源 `E:/Software/lceda-pro/resources/app/cli-node.js`：`z9()` 分发先 `EA(endpoint)` 探测桥接，`J6=new Set([...])` 仅 5 个命令免 bootstrap；连不上则 `t.bootstrap()`→`W9()`→`Bh()`，Windows 上硬编码 `spawn(C:\Windows\System32\wbem\WMIC.exe, ["process","call","create",cmdline], {windowsHide:true,stdio:"ignore"})` 拉起 `--no-sandbox` 的 server copy，`H9()` 把 `spawn EPERM` 包成 `SPAWN_OWNER_FAILED`。EPERM 指 WMIC 自身，不是 EDA 进程。CLI 内置 `Yh()` 两级回退（PowerShell `Invoke-CimMethod Win32_Process Create` → `X9()` detached spawn），但宿主明文禁止「launch it through another shell or script, or attempt an equivalent workaround」，这些回退属被禁的等价绕过，未触发。
- 用户选 A（手动开一次 GUI 客户端，不改安全策略）。`doctor` 返回 `connected:true / bridgeVersion:4.1.128.eafc08c8 / versionMatch:true / resultChannel:true` → `EA` 直接成功、不进 bootstrap、WMIC 零调用，黑名单不再成为触发条件。`check_cli.py` 预检 PASS；`check_cli.py --live` 返回 `C26 verified on a temporary copy. Production HOLD.`。
- 新证据目录 `开发线证据/P0-Pulse-R2-BLUE/p03-cli-20261222T115413477580Z/`：`method=CLI copy / rebuildAllCopperRegions / check(true,false,true) / getRatlines`、`utc=2026-12-22T11:54:39.015630+00:00`；`sch.drc=[]`、`pcb.drc=[]`、`pcb.rat.total=0`；`sch.pins==pcb.pins`（36 器件 UID/逐脚网表一致）、140 逻辑脚、22 网、199 线、48 过孔；四文件 `sources` 与 `cli-profile.json` 完全一致；`gbl_sha256=6fcb24af…`；`quality.json` 的 `boards[0].cli`=`{pcb:0,rat:0,errors:0,warnings:[]}`，51/51 点、coverage 51.0%、veto []、HOLD。会话：自建 headless `origin:cli, status:closed` 已 destroy，用户窗口 `origin:user, alive` 未动，因 `idle_before=false` 未调 `stop`。
- 离线 `quality.py --check`、`electrical.py --check` 带 `PYTHONPATH=E:/Temp/BoardCraftGeometry` 通过（首次漏带报 `ModuleNotFoundError: shapely`，环境问题非回归）。入口与机器可读结论：`开发线证据/P0-Pulse-R2-BLUE/20261222-1954-live-drc/README.md`、`verdict.json`。
- **范围边界**：本轮是 `electrical.sample()`→`live_pulse.inspect_copy()` 的单板连通性复测，按 `engineering/notes/workbuddy-p03/README.md` **不能替代 P0.3 第 10 项 A/B 验收**（首检/适用泪滴/重铺/保存/关闭重开/终检）。只读复现候选 26 的 stage-final 门禁仍 BLOCKED `pcb artifact must be the current source passed with --pcb`；V07 缺候选 26 绑定的 stage 记录与装配/逐电源脚依据，V09 六类当前修订证据、A/B live 对照、BLUE 场求解、共同制造条件与分差仍 pending。
- 边界不变：生产 HOLD、不排名、分差 null；`ranking_blockers` 非空、preflight 四组未关闭；新契约下历史未 seal 首检捕获不再可用，A/B 终检须重跑首检并 seal；材料归属授权确认与 `SOURCES.md` 澄清、组织意义上的独立复核仍待处理。本轮未改工具源码/候选 26/原版/全局 Skill/安全策略，**未提交、未推送**。下一步：在已连接环境跑完整 A/B 终检链路，再为候选 26 新建 V07 stage 记录并补齐 V09 六类证据。

## 2026-12-22 · P0.3-04 关闭 `counts_collision_mutated_pcb`（上游首检内容摘要契约）

- 用户指令「把 counts_collision_mutated_pcb 也一起修了」。根因确认：上游 `eda_first_pass.js` 的 `value` 只有 `pcb_uuid / counts / drc / rat / ok`，无内容摘要；`bind` 的外层 `pcb_sha256` 由工具自算，故「改一条 LINE 坐标、计数不变」后旧首检可重新绑定内容已变的 PCB（红队 T2 记为 FALSE_PASS）。
- 上游契约：新增 `tools/first_pass_probe.py` 宿主侧 **seal**，CLI 返回后把被检查 PCB 字节的 SHA-256 写入 `value.pcb_sha256`（先核 uuid/counts，已有摘要时拒绝异版或畸形值，幂等）；EDA 内 `getDocumentSource()` 是裁剪视图，摘要由宿主侧产出而非 JS。
- 门禁：`tools/blue_teardrop_rebuild.py` 的 `_verify_envelope` 强制 `value.pcb_sha256` 为 64 位小写 hex 且等于输入 PCB 摘要，否则 `inner_sha_missing` / `inner_sha_mismatch`；bind/validate 双向生效。`SCHEMA` 仍 `p03-first-pass-v1`，该字段现为必需。
- 回归：两个首检夹具注入合法摘要；`tests/test_p03_gates.py` 新增 10 项（counts_collision 反例、摘要缺失/错值/格式、seal 正例及 `FirstPassSealGate` 5 项）。全套 **231 项 OK**，独立副本 231 项 OK、0 ERROR；规则门禁、`quality.py --check`（83/83、veto []、HOLD）、`electrical.py --check`（140 pins、5 paths、HOLD）通过。
- 新契约探针 `开发线证据/P0-Pulse-R2-BLUE/20261222-1650-counts-collision/`：`counts_collision_mutated_pcb` 由 FALSE_PASS 转 **rejected `inner_sha_mismatch`**，未 seal 的历史捕获被 `inner_sha_missing` 拒绝，合法 seal→bind→rebuild 正例通过，`overall=PASS`、`false_pass=[]`。旧红队脚本使用未 seal 的历史捕获，新契约下 teardrop 段被阻断，属预期，未改写历史证据。
- 边界：本轮为自测、非独立复核；CLI live 仍被 `WMIC.exe` 黑名单阻断，未取得真实 EDA 首检/live DRC；V07/V09、`ranking_blockers`、preflight 四组、共同制造条件、BLUE 场求解与实测未验证。生产 HOLD、不排名、分差 null；候选 26、原版、全局 Skill、安全策略未改。

## 2026-12-22 · 实例 E evidence 全目录行尾对齐（用户授权把其余 21 个一起改）

- 用户指令「先按行尾对齐，把 21 个也一起改」。动手前扫描仓库内 121 处文件名引用，**无一处包含这些文件的 SHA-256**（均为路径/描述性引用），唯一哈希锚点 `verification-1216.json` 的两个核验文件已在上一轮修复集合内，故改行尾不会破坏已入库校验。
- 规则升级：因 gitattributes 的 `*` 不跨目录，根层 `*.json` 只覆盖 19 个；改为递归 `examples/E_STM32G474RET6/evidence/**/*.json -text whitespace=cr-at-eol`，`check-attr` 确认 **36/36 为 `text: unset`**（根层 19 + `gif_frames/` 1 + `stage3/` 5 + `tmp/` 11），不误伤同目录 257 个非 JSON 文件。
- `git add --renormalize` 全部 36 个后，实际变化恰为 **21 个 JSON + `.gitattributes`**（+32925/−32930），即原本 blob LF / worktree CRLF 的全部文件；索引与 worktree 36/36 逐字节一致，7 件原始证据 SHA 与 `verification-1216.json` 的 `source_sha256` 仍吻合。
- 提交前回归：6 个 `tmp/` CLI 原始捕获信封（空行 + Electron `NODE_OPTIONs` 报错行 + `{"ok":…}`）改前即非标准 JSON，信封行解析保持一致，非本次回归；规则门禁 PASS，`quality.py --check`（83/83、veto []、HOLD）与 `electrical.py --check`（140 pins、5 paths、HOLD）通过。
- 提交 `9569408`，推送 `8c4bada..9569408`。验证：`git archive HEAD` 干净导出 1675 条目、36 个 JSON 全部字节一致、`checks.py:109` 仍解析 46 nets；无登录 raw 抽查 `tmp/rules.json` http 200 / 7175 B 与 worktree 完全相同。
- 边界不变：生产 HOLD、不排名、分差 null；CLI live、V07/V09 仍 BLOCKED；`counts_collision` 残留未修；候选 26、原版、工具源码、安全策略未改。材料归属授权确认与 `SOURCES.md` 声明澄清仍为独立决策项。

## 2026-12-22 · 实例 E evidence 字节一致性加固（用户授权加 -text 规则并重提 7 文件）

- 用户指令「加那条 -text whitespace=cr-at-eol 规则，重新提交这 7 个文件」。影响面先评估：`examples/E_STM32G474RET6/evidence/` 下 36 个已跟踪 JSON 中 **28 个处于 worktree CRLF / blob LF**（`core.autocrlf=true` 既有状态）；若按 `*.json` 通配加规则，这 28 个会全部变 M 并可能被误提交，超出授权。故**收窄为 7 条精确路径**并加注释说明，对照组 `verification-1216.json` 的 `check-attr` 仍为 `unspecified`。
- `git add --renormalize` 按新属性重写索引：7 个 blob 与 worktree 原始字节逐字节一致；`最终PCB核验.json`（`2667bf7cd8d5…`）、`最终原理图核验.json`（`f20bb247d44c…`）的 blob SHA-256 与 `verification-1216.json` 的 `source_sha256` **完全吻合（ANCHOR_MATCH=True）**；另 5 个 SHA 与最初清单一致。
- 提交 `c2accd2`「fix(evidence): 加 -text 规则并以原始字节重新提交 7 件实例 E 证据」（8 文件 / +840 −830），推送 `5bae887..c2accd2`。验证：`git archive HEAD` 干净导出 1675 条目，7 文件与 worktree 逐字节一致（`CLEAN_CHECKOUT_BYTE_EXACT=True`），`checks.py:109` 仍解析出 46 nets；无登录 raw 取 `最终PCB核验.json` http 200 / 424 B / sha `2667bf7cd8d5…`、`规则清单_final.json` 3673 B / sha `5058de49b1ac…`，均与 worktree 完全相同。前述 SHA 漂移边界已闭环。
- 边界不变：生产 HOLD、不排名、分差 null；CLI live、V07/V09 仍 BLOCKED；`counts_collision` 残留未修；候选 26、原版、工具源码、安全策略未改。材料归属授权确认与 `SOURCES.md` 声明澄清仍为独立决策项。

## 2026-12-22 · ROADMAP 第 4 项：补交实例 E 历史 evidence JSON（用户指定 1+4，第 4 项）

- 用户指令「先补交那 7 个实例 E evidence JSON」。按显式路径补交为一笔独立提交 `3fc0962`「evidence: 补交实例 E 规则清单与核验证据 7 件（历史遗漏）」，7 文件 / 833 insertions；未用 `git add -A`、未跳 hooks。补交前复核 7 文件时间戳仍为 2026-12-16、合计 261,207 B、SHA-256 与上一轮清单完全一致，其中 `最终PCB核验.json`=`2667bf7c…`、`最终原理图核验.json`=`f20bb247…` 与已入库 `verification-1216.json` 的 `source_sha256` 吻合。
- 修复目标已验证：`repro_codex/checks.py:109` 依赖 `evidence/最终PCB核验.json` 的 `{"ok"` 信封行。用 `git archive HEAD` 等价干净 checkout 导出 1675 条目后，成功解析出 `baseline_drc`（46 nets / 53 gndPins / 双面 GND 铺铜 / 1 ratline / Clearance 16 + Connection 2），不再缺文件。
- **新发现（待授权，未擅自处理）**：本机 `core.autocrlf=true`，`.gitattributes` 已有大量 `-text whitespace=cr-at-eol` 保护字节敏感文件，但未覆盖 `examples/E_STM32G474RET6/evidence/`。3 个 CLI 原始捕获为混合行尾，入库 blob 被规范化为 LF（如 `最终PCB核验.json` 422 B），干净导出又转 CRLF（425 B）；语义与 `checks.py` 读取正常，但**仓库 blob 的 SHA-256 与 `verification-1216.json` 记录的原始 `source_sha256` 不再逐字节一致**。若要严格对齐，需在该目录加 `-text` 规则并重新提交这 7 个文件；属额外契约改动，留待用户决策。
- 边界不变：生产 HOLD、不排名、分差 null；CLI live、V07/V09 仍 BLOCKED；`counts_collision` 残留未修；候选 26、原版、工具源码、安全策略未改。材料归属授权确认与 `SOURCES.md` 声明澄清仍为独立决策项。

## 2026-12-22 · ROADMAP P0「确认材料归属与评审可访问性」核对（只读，未改仓库文件）

- 用户判定暂不进入下一开发阶段后指定 1+4，先做材料归属核对。入口 `开发线证据/P0-Pulse-R2-BLUE/20261222-1607-material-provenance/README.md`；本轮未修改参赛仓库任何文件、未提交未推送。
- 取得[赛事 FAQ](https://oshwhub.com/article/article_lmhssouw) 原文：四·10「赛事不指定某一种开源协议，但不接受仅以闭源形式交付的作品」、五·05「知识产权归作者所有」、五·07「不允许部分闭源」。结论：规则约束参赛作品 GitHub 公开交付，**未提供 D/E 练习题与考试原题包的再分发授权条款**，`docs/SOURCES.md` 的谨慎声明继续成立。
- 待确认的口径差异：`SOURCES.md` 写「未将原题包、供应商 PDF 或私人备份作为发布包提供」，但公开 `main` 跟踪 `examples/E_STM32G474RET6/输入资料/` 9 个文件（2 原题 PDF、1 BOM XLSX 与 `_extract/` 派生物）。未删除文件、未改写合规声明，需提交人/主办方确认再分发范围。
- 材料分类（`git ls-files` 1668）：约 135 个原生工程文件、约 337 个截图/演示产物、9 个第三方原题包；`LICENSE.txt` 为 CC-BY-SA-4.0，GitHub API 返回 `Other/NOASSERTION`。
- 定稿提交 SHA `9413a8c5dba4aabd062ef87d903a44a3e465bf58`。无登录客户端：raw 演示视频 http 200 且 sha256 与本地一致、`ftypisom` 有效；GitHub archive ZIP 188,795,848 B 解压 1846 条目后运行 `tools/judge_demo.py` 退出 0（`Demo verified. PCB-V07 blocked on all six. No live DRC.`），本地副本同结果；仓库元数据 `private=false`。首次 curl 被 Windows schannel 吊销检查阻断，改 `--ssl-no-revoke` 成功，未改宿主安全策略。
- 判定 PARTIAL：可核验部分完成；原题包授权范围、声明澄清、视频画面实际播放仍未验证。下一步按用户 1+4 做第 4 项补交 7 个实例 E evidence JSON。生产 HOLD、不排名、CLI live/V07/V09 仍 BLOCKED。

## 2026-12-22 · P0.3 成果提交与推送完成（用户确认后执行）

- 用户先要求列出待提交/待推送清单，确认后执行。BoardCraft 落 2 笔：`b432942` 门禁修复与自包含回归（13 文件，含 `tests/fixtures/p03/` 8 个夹具）、`ae5349e` 文档同步；工作区根另落 `e300ef9` 交接记录。
- `git push origin main` 成功：`5f3044e..ae5349e`，累计 23 笔推送（历史积压 21 + 本轮 2），`origin/main` 现为 `ae5349e`。
- 7 个 `examples/E_STM32G474RET6/evidence/` 中文名 JSON（2026-12-16 实例 E 历史产物）按用户确认不纳入本轮，仍保持未跟踪；清单与边界见 `开发线证据/P0-Pulse-R2-BLUE/20261222-1535-commit-plan/README.md`。
- 生产 HOLD、不排名、分差 null；CLI live、V07/V09、共同制造条件、BLUE 场求解及 `counts_collision` 结构性残留状态不变。

## 2026-12-22 · P0.3 CLI live 启动尝试 + V07/V09 验证启动（BLOCKED）

- 用户要求先开 CLI live 再跑 V07/V09。检测 JLCEDA Pro 4.1.128、doctor.connected=false、无 EDA 进程；执行一次 `lceda-pro activate` 返回 `SPAWN_OWNER_FAILED / EPERM`，底层 `WMIC.exe` 被 Program Blacklist 拦截。按策略停止，不重试不绕过，入口 `开发线证据/P0-Pulse-R2-BLUE/20261222-1522-live-v07-v09/README.md`。
- 离线检查：规则门禁 PASS；原始 F R2 layout/final stage 门禁 PASS；候选 26 stage 门禁 BLOCKED（阶段记录未绑定当前 PCB）；`project_gate.py --recompute` PASS；quality/electrical `--check` PASS；候选 26 离线 quality 31/31 coverage 31.0% veto [] HOLD，electrical 140 pins / 5 bypass / 5 paths / 2 review items HOLD。
- V07/V09 对候选 26 仍 BLOCKED：原始 stage-final 六类 pass 只绑定原版，不可移植；候选 26 缺 live DRC、装配/逐电源脚依据、PI/SI/EMC/THERMAL/FAB 当前修订证据与场求解。生产 HOLD、不排名、未改工具源码/候选 26/原版/全局配置、未提交未推送。

## 2026-12-22 · P0.3 第二方复核流程恢复（两个修复门禁重跑）

- 用户要求恢复第二方复核并重跑两个门禁。按隔离副本 + 独立探针执行，入口 `开发线证据/P0-Pulse-R2-BLUE/second-party-20261222-1517/README.md`；执行主体仍是 WorkBuddy，不冒称 Codex 跨主体独立复核。
- 隔离副本 `/e/Temp/BC-secondparty-jI7wH8/BoardCraft`；工具与夹具 SHA-256 和源目录一致，副本无 `runs/` 依赖。独立探针不复用 `tests/test_p03_gates.py` 断言。
- Gerber 门禁：干净基线 PASS（48 via、20 pad flash 对 20 native pad），4 个 aperture/shape/size 单变量反例全部被 `pad_aperture_mismatch` 拒绝。CLI 门禁：`summary=null` 被明确拒绝，合法零计数 summary 放行。探针 `overall=PASS`。
- 定向单测 5 项 OK；独立副本全套 221 项 OK。本轮未改工具源码、未改候选 26 或原版；`counts_collision` 结构性残留未修（需上游首检契约加内容摘要）。生产 HOLD、不排名、未提交未推送。

## 2026-12-22 · P0.3 第三轮红队自测（Codex 断额度后 WorkBuddy 接手；非独立复核）

- Codex 断额度，无法担任第二方复核。修复方自用 12 个新反例攻击三个门禁（**自测，不替代独立复核**），入口 `开发线证据/P0-Pulse-R2-BLUE/20261222-1530-redteam/README.md`。
- 修复 2 个真漏洞：①`gerber_consistency.py` 焊盘此前只核坐标不核孔径/形状——`_apertures` 扩展解析 C/O/R 三形状宽高，`_flash_events` 返回形状+双尺寸，新增 `_pad_spec`/`_match_pads` 按坐标一对一后再核形状+尺寸，新增失败项 `pad_aperture_mismatch`；aperture 替换、形状替换、坐标互换三类篡改全检出，真实候选 26 仍通过。②`eda_cli.py` 声明的 `summary=null` 此前被跳过——`check` 在 `expect.fields` 含 summary 时强制其为 dict。
- 3 个 FALSE_PASS 经核实为测试构造错误非漏洞：`doctor_connected_false`（读回 false 合法）、`envelope_suffix_injection`（取末行 JSON 是设计且 check 会拒）、`input_path_other_file`（路径核对在 validate_source 不在 check）。
- 1 项结构性残留未修：`counts_collision_mutated_pcb`——首检信封无内容摘要字段，聚合计数无法表达"内容变而数量不变"，修复需在上游 CLI 首检脚本加被检查文件 SHA-256 并改 bind/validate 契约，超出本轮工具范围，未臆造方案。
- `tests/test_p03_gates.py` 新增 3 项回归（null summary、焊盘 aperture 替换、焊盘尺寸篡改）。P0.3 反例回归 33 项、全套单测 221 项全绿；独立副本复跑 33/33 OK、0 ERROR；规则门禁与 quality/electrical --check PASS。生产 HOLD，不排名。

## 2026-12-22 · P0.3 第二轮修复（回应 Codex 14:41 独立复核退回）

- Codex `codex-p03-review-20261222-1441/adversarial-checks.json` 用新对抗样本打穿上一轮修复：A 原始首检重新绑成 B（counts.lines 200 vs 199）、负飞线计数、非法 UTC、内层 UUID 错误仍生成泪滴；删焊盘闪、多一条走线、删铜区、缺钻孔文件仍 `pass_gate=true`；CLI 缺 `input.path` 仍通过。独立副本跑 `tests.test_p03_gates` 时另有 14 项 FileNotFoundError ERROR。
- `blue_teardrop_rebuild.py` 新增 `_counts`/`_verify_envelope`/`_verify_utc`，bind 与 validate 双向核对信封内 `pcb_uuid` 与 `counts.(lines,vias,pours,pads)` 对真实 PCB；UTC 必须合法带时区且不在未来；飞线计数器非负。A 原始信封绑 B 被 `counts_mismatch:lines` 拒绝。
- `gerber_consistency.py`：缺钻孔判失败；底层 16 SMD + 4 安装孔共 20 焊盘坐标双向核对；Track 双向核对；Copper region=底层 POUR 数、TearDrop region=底层 TEARDROP 数（8）。四类新反例全部检出。
- `eda_cli.py`：`FORMAT_EXPECT` 必填 `input`，`validate_source` 强制 `input.path` 非空且与目标文件一致。
- `tests/test_p03_gates.py` 扩到 30 项（新增 Codex 9 类反例）；证据样本收进仓库内 `tests/fixtures/p03/`（8 文件 / 3.3 MB），脱离工作区 `runs/` 依赖。`test_eda_cli.py` 夹具补 `input.path`，语义不变。
- 独立副本（仅仓库内容）复跑 30/30 OK、0 ERROR；全套 218 项单测绿、规则门禁与 quality/electrical --check PASS。回交入口 `开发线证据/P0-Pulse-R2-BLUE/20261222-1500-r2/README.md`。生产 HOLD，不排名。

## 2026-12-22 · P0.3 反例修复完成（WorkBuddy 开发，回交 Codex）

- 修复三个优先误放行：`eda_cli.py` 按命令类型校验返回结构，空 value/缺计数/非整数/内部失败/输入不符/非零退出码均拒绝，缺项不默认为 0；`gerber_consistency.py` 按 Pad/Via/Track/Copper 分段逐坐标+孔径核对 48 过孔并另对钻孔文件、逐线段+线宽核对 26 底铜线、保留铜区配对，删孔/平移/改宽/断中段四类反例全部检出；`blue_teardrop_rebuild.py` 新增 `p03-first-pass-v1` 绑定记录与 `bind` 子命令，A 首检用于 B、失败信封、缺 drc、未算完飞线、真实 DRC、版本不符全部拒绝且不产出文件，干净绑定记录在加泪滴前副本生成 5 个 BLUE 泪滴。
- 新增 `tests/test_p03_gates.py` 21 项反例回归（正常/单一错误/恢复后三组）；全套 209 项单测绿，规则门禁与 quality/electrical --check PASS。
- 单一判定数据驱动 `result.json`/`report.html`/`report.md`：`ranking_blockers` 非空、分差 null、无排名、生产 HOLD；补 F R2 历史布局复核（36/143/60/112/18）与 BLUE 回流边界说明。
- 本宿主 CLI 预检 PASS，live 因 `WMIC.exe` 被安全策略阻断（error exit 3），未重试未绕过；候选 26、原版、旧运行目录只读。证据 `开发线证据/P0-Pulse-R2-BLUE/20261222-1000-dev/README.md`。

## 2026-12-22 · P0.3 自动验收可靠性与反例验证交接

- Codex 复核候选 26 的几何、原生 DRC 和底层 Gerber，确认局部收益。新增 [WorkBuddy 任务书](handoff/workbuddy-same-project/P0.3.md)，明确错版首检、过孔漏检和空返回值的反例及回归要求。修复待执行。
- 更新 CLI 运行说明（本地归档：handoff/CLI运行模式口径.md），分别记录 Codex 冷启动和 WorkBuddy 已连接时的实测。生产继续 HOLD。

## 2026-12-22 · P0-Pulse-R2-BLUE · P0.1 修复 + P0.2 完整 EDA 验收（回交 Codex）

- 合入 Codex 验证的原生格式修复补丁；新增 `tools/eda_cli.py`（原生格式强制门禁、headless 冷启动、invoke/session，检查嵌套 `value.ok` 与 `summary.error`）与 7 项回归。
- 修复候选器三类几何缺陷：圆形线端、按真实边距计算间距、邻网间距不退化优先、同网过孔孔口不得压焊盘；候选 0 因 9.217→8.456 mil 退化被拒，修复后 56 个安全候选，其中 10 个短于基线。新增 `tools/blue_teardrop_rebuild.py`、`tools/gerber_consistency.py`。
- 候选 26（v1=(1254,1414)、v2=(1520,1514)、5 段、14.142438 mm、间距 9.217 mil）在仓库外独立副本完成首检 DRC 0/0、5 个 BLUE 泪滴重建、重铺、保存关闭、headless 重开终检（原理图 0/0、PCB 0、飞线 0、140 脚一致）、Gerber 端点覆盖 1.0、6/4 mil 回流网格五路径稳定（A/B 差异 ≤0.011%）。194 条其他线与 46 个其他过孔逐项不变；整板走线 516.946239→516.767691 mm。
- 全套 188 项单测绿；规则门禁与质量/电气归档复算通过。状态 `ready_for_review`，生产 HOLD；V07 装配净空/物料依据与 V09 的 PI/SI/EMC/thermal/FAB 仍 pending，未降低门槛。运行目录 `开发线证据/P0-Pulse-R2-BLUE/20261222-0915-r2/`，`result.json` 与 `V07_V08_V09_核验.json` 已填。原工程未改。交回 Codex 独立复核。

## 2026-12-22 · P0-Pulse-R2-BLUE 接手：只读候选与离线对照完成，CLI 阻断

- WorkBuddy 接手同工程单网优化。新增只读候选生成器 `tools/blue_route_candidate.py`、副本应用器 `tools/blue_route_apply.py`、前后差异渲染器 `tools/blue_route_diff.py`，以及候选配置 `handoff/workbuddy-same-project/blue_config.json` 与 9 项回归测试。
- 两份同源副本空白对照几何差为零；408 候选、38 个短于基线，最优 BLUE 走线 13.785342 mm（较 14.320985 mm 缩短 3.7%），确定性重跑一致、基线六段两孔反检通过。仅对 after 副本替换 6 线+2 孔、删除 4 泪滴，其他 194 条线与 46 个过孔逐项不变。
- 规则门禁 OK、质量与电气归档复算通过、全套 178 项单测绿。嘉立创专业版 CLI 端点未连接、无进程与会话，本轮两侧 DRC/飞线/重铺/重开/泪滴重建/V07-V09/回流与同工艺证据均未取得。按口径标 blocked：不排名、不采纳候选、不放行生产。结果见 `开发线证据/P0-Pulse-R2-BLUE/20261222-0831/result.json`。

## 2026-12-22 · 同工程优化计划交接

- 向 WorkBuddy 提供 [Pulse R2 单网试点](handoff/workbuddy-same-project/README.md)、源文件摘要、允许改动范围和回交模板。首个目标为 BLUE，原版保持只读。
- 用相同工程的两份临时副本跑通离线对照。几何一致，缺少制造条件与新版 CLI 记录时未给出分差。五份质量归档复算通过。自动生成候选、实际改线和新一轮 EDA 检查仍待执行。

## 2026-12-22 · PCB 布局与布线质量评估

- 新增[八维质量评估页](review/quality.html)，提供 29 项判据、证据覆盖、否决、单网高亮、同条件对比和线宽实验。[用法与范围](docs/PCB质量评估.md)
- 从五份原生工程临时副本重新检查 506 个逻辑脚。四个稳压器工程复用匹配的底层 Gerber，增加网格原点平移测试。B 两版各保留一条网格敏感路径。
- 新增 25 项测试，完整评审包及 CI 纳入离线复算。原始案例、版本号和暂缓生产状态保持不变。

## 2026-12-21 · 跨工程电气评审

- 支持从单板单页工程输出独立 HTML 和 JSON，增加专业版临时副本复查、引脚电流、有效容量点与地铜估算。[用法和边界](docs/跨工程电气评审.md)
- 在[五份原生工程](review/electrical-suite.html)核对 506 个逻辑脚、22 个去耦候选和 24 条正向供电路径。四份带稳压器的工程已从专业版重铺导出底层 GBL，计入圆形光圈描边。两版 B 均保留一项网格敏感回流以及停用层遗留线段。原始工程保持不变。
- 增加 25 项自动测试。完整评审包与持续集成均复算归档。未新增生产放行、硬件实测或发行版本。

## 2026-12-21 · B R2 电气复核

- 增加[交互页](review/b-electrical.html)和计算依据（本地归档：examples/B_STM32_R2/ELECTRICAL.md），核对 27 个稳压工况、24 个晶振负载组合、8 条正向供电路径，支持同一供电域多个引脚同时加载。
- 用原生 CLI 在副本重开 B R2。保留 4 条原理图警告、零 PCB 错误和零飞线。五组工程问题仍待核，原生工程没有改动。
- 增加 15 项回归测试、页面数据检查、完整评审包与生产阻断复验。未新增 Release。

## 2026-12-19 · B R2 双层板修订与五工程复验

- 保留原 B，增加 B R2（本地归档：examples/B_STM32_R2/README.md） 原理图、PCB、BOM 和两张阶段动图。新增四只旁路电容，调整 C4，按原厂图修订晶体符号和焊盘，保留原有 102 个逻辑脚连接。
- [同尺度对照](review/b-revision.html)展示原 B、试布和 R2。试布与 R2 的 PCB DRC 均无报错，指定电源焊盘的路径检查从 4/8 提升到 8/8。该判据只针对本板的 3V3 铜路。
- 增加 `tools/handoff.py`，在临时目录中重开五份解压工程并核对 20 个原生文件。新增 12 项回归测试，补充完整评审包与离线 CI。B R2 原理图保留 4 条警告，阶段审查未通过，生产暂缓。

## 2026-12-19 · 可编辑工程交付与跨板验证

- 增加[原生工程导航](review/projects.html)、四工程精简包和 A/B/F 评审包。嘉立创专业版 4.1.128 实际重开解压后的四份工程，核对网表、重铺、DRC 与飞线。保留 A、B 的原理图警告和所有投板限制。
- 在 A、B 独立副本上改变并恢复电源线宽。[跨板实验](review/transfer.html)可逐步查看默认 Track、电源专项规则与错误图元的区别。
- 增加 12 项回归测试。35 个指定状态含 11 个目标故障，线宽实验使用实际 CLI，其余为内存反例。当时 92 项仓库测试及两种评审包的复验方法见[评审指南](docs/评审指南.md)。

## 2026-12-19 · Pulse 故障实验室

- 新增[六个可交互场景](review/lab.html)，支持切换 18 种参数状态、恢复、诊断、工程证据链接及导出本轮 JSON 记录。
- 复用引脚约束、真实封装和铜路检查器，加入错误原因校验、复原检查及源数据摘要对照。浏览器局部判据与 Python 结果不符时停止展示。
- 新增 42 秒演示（本地归档：assets/pulse-lab.mp4）、[复验说明](docs/故障实验室.md)和 8 项测试。全仓共 80 项，独立 Pulse 包 29 项。独立包及持续集成均包含实验复算。
- 保留 Pulse R1 / R2 原生工程与生产暂缓状态。实验不代表故障变体通过或执行过 EDA DRC。

## Pulse R2 · 从图纸差异到原生工程修订

- 新增独立 R2 原生工程（本地归档：examples/F_Pulse_R2/README.md）。USB1、LED1 和 SW1/SW2 采用三种项目封装，调整局部地孔与走线，修正 USB 外轮廓和 C6、R6 周围丝印。保留 R1 的板框、安装孔、位置、锁定、网络和固件。
- 加入[图纸比对](docs/封装图纸核对.md)和 36 个位号的采购清单（本地归档：examples/F_Pulse_R2/purchase.csv）。24 个目标焊盘均与标称几何相符，另有 32 个器件未覆盖。新增 10 项回归测试，完整仓库共 72 项。
- 记录先铺铜、后补 GND 的中间证据。首次检查、54 个泪滴后的重铺检查及重新打开复查均无 PCB DRC 错误。独立 CLI 副本复核 140 个逻辑脚，原理图与 PCB 检查为空、飞线为零。
- [离线页面](review/index.html#compare)支持 R1/R2 同比例对照、图纸轮廓及两版分步回放。新增 56 秒演示（本地归档：assets/pulse-r2.mp4）及双版本独立评审包生成命令。
- 两版的投板前事项（本地归档：examples/F_Pulse_R2/PREFLIGHT.md）仍有四组待核。未发布新 Release。

## Pulse R1 · 厂家图纸核对与独立复查

- 补齐两阶段强制证据、物料身份、网名、坐标锁定和不适用项检查。新增 6 项回归测试，覆盖遗漏 BOM、替换物料、错误豁免、过期报告与 CLI 出错后的清理。复查脚本仅在启动前无服务且没有其他会话时退出本次启动的服务。
- 增加 `tools/live_pulse.py`，仅在临时副本重建铜区及检查双 DRC、飞线和网表。保存[本次 140 脚复查结果](examples/F_Pulse/evidence/live-cli.json)。
- 新增投板前核对（本地归档：examples/F_Pulse/PREFLIGHT.md）。四组事项尚未关闭。保留原始设计和终检证据。
- [交互页](review/index.html)增加厂家推荐焊盘对照、七个去耦支路、NTC 故障与串口预览。修正 USB 外壳槽孔的显示方向。提供 51 秒演示（本地归档：assets/pulse-review.mp4）及可复现的浏览器检查。
- 修复 Git 导出时两份参考文档的换行符与原始证据摘要不一致的问题，保留原始文字和校验标准。增加全新检出目录的离线检查工作流。

## 工作区更新 · Pulse、阶段审查与离线评审页

- 新增原创 F，保留 36 个器件的原生双层工程、两阶段审查、泪滴前后记录、23 帧回放、Gerber 评审包及可编译示例固件。
- 新增 `tools/project_gate.py` 和独立几何复算，检查未连接标记、物理脚覆盖、时间顺序、原生网络类、局部限宽、旁路回地及制造资料。保留 A 至 E 及 D 修正的历史结果。
- 新增 [离线页面](review/index.html)，支持七套工程、逐帧回放、历史基线对比、F 器件与网络定位，以及温度计算体验。未发布新 Release。

记录基于现有文件和 [Git 历史](https://github.com/mengqy2022/BoardCraft/commits/main/)。日期按项目本地开发日。版本沿用 boardcraft-contest v1.0.0，尚未创建正式发行包。

## 2026-12-18 · 复现、反例与工程检查

- 新收录 A～E 五例和 D 独立修正版的原生文件、CLI 导出、阶段检查及动图。保留 WorkBuddy 历史材料。
- 补齐 9 份规则参考。清单 v2 增加 Skill 身份、清单与参考摘要，未确认的专项进入待核。
- 新增引脚语义、原生网络类和成员参数、重开前后读数、逐脚对照及 GIF 检查。原样 D 的 U6.7 是明确失败用例。
- 增加 [可直接运行的评审入口](tools/judge_demo.py)、演示视频（本地归档：assets/boardcraft-contest.mp4）、[使用说明](docs/评审指南.md)和 [50 项离线测试](tests/)。
- 已知边界包括缺少独立布线前快照、工程阶段未关闭及 D、E 上游许可待核。见[完整复核记录](evidence/contest-audit/README.md)。

## 2026-12-15 至 16 日 · 练习题复现

- 记录 D 的连通性修复、E 的功能分框与规则配置，保留各轮 DRC 和未关闭项。冻结用于对照的历史基线。
- D 历史记录（本地归档：examples/D_0_20mA/README.md） · E 历史记录（本地归档：examples/E_STM32G474RET6/README.md） · 交接材料（本地归档：handoff/README.md）

## 2026-12-12 至 14 日 · 案例与工具

- 新增 LED、STM32 及 GD32 板层比较案例，记录装配间隙、端点、铺铜及演示过程。[案例总览](examples/README.md)

## 2026-12-11 · 立项

- [首次提交](https://github.com/mengqy2022/BoardCraft/commit/5757150) 纳入作者的既有方法与 12 月 8 日、10 日的实证及测试素材。保留其[原始来源与日期](provenance.json)。
