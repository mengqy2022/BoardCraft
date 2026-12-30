# Phase 2 文件分类定稿与瘦身方案（只读方案，未执行任何清理）

- 执行时间：2026-12-30 11:12
- 依据：`D:/OneDrive/BoardCraft-v2.md` §3.2、§4、§2.4、§15
- 基线：HEAD `83392f16e416930889f4eef5dca536a17ce824ca`；工作区已存在 259 项未提交改动（245 D + 13 M + 1 ??），已完整备份至 `E:\Temp\BoardCraft-Phase0-Backup-20261230-110641\BoardCraft`
- 说明：本方案文件生成于 `inventory.csv` / `sha256-manifest.txt` 之后，未计入其文件数统计；所有数值均来自 `docs/audit/` 的实测清单

## 1. 分类定稿（A–L）

| 分类 | 名称 | 文件数 | 体积 | 判定要点 |
| --- | --- | ---: | ---: | --- |
| A | CORE_SOURCE | 51 | 545.08 KB | `tools/*.py/.js/.html/.md`、`scripts/` 非 legacy；含 47 个工具与统一入口 `boardcraft.py` |
| B | CORE_CONFIG | 27 | 1.57 MB | `profiles/*.json`、`.gitattributes`、`.gitignore`、`.github/workflows/`、`provenance.json`、根门面文件、`docs/audit/` |
| C | AGENT_SKILL | 34 | 287.31 KB | `SKILL.md`、`references/`、项目规则文档 |
| D | REQUIRED_TEST | 33 | 3.41 MB | `tests/` 与 `tests/fixtures/`（含 SHA 绑定夹具） |
| E | ACCEPTANCE_EVIDENCE | 62 | 6.56 MB | 根 `evidence/`、`review/`、`赛事交付包/`、`docs/赛事/` |
| F | REPRESENTATIVE_EXAMPLE | 531 | 127.90 MB | 三个核心案例（B_STM32_MinSys、D_0_20mA、F_Pulse_R2）及其过程证据与复现脚本 |
| G | HISTORICAL_EVIDENCE | 1586 | 185.76 MB | `开发线证据/`（844 文件 89.01 MB，SHA 绑定）、`evidence/dev/`、扩展案例 A/C/E/F_Pulse、历史日志与复现帧 |
| H | DEMO_ASSET | 10 | 9.73 MB | 现行主片 `assets/boardcraft-software-intro.mp4`（4.75 MB）与演示图/封面 |
| I | GENERATED_ARTIFACT | 162 | 22.51 MB | 全部为已被 `.gitignore` 排除的 `examples/E_STM32G474RET6/evidence/tmp/` 与 `backup_*/` 产物（**未入库**） |
| K | THIRD_PARTY_ASSET | 36 | 511.58 KB | `LICENSES/`、`repro_codex/` 复现材料；许可核对通过前不得删除 |
| L | UNKNOWN_REVIEW | 1 | 9.90 KB | `examples/清理候选清单.json`（含原始扫描与 2026-12-30 执行记录，禁止删除） |

**关键修正**：Phase 1 初版按扩展名把 `examples/E_STM32G474RET6/evidence/tmp/*.js` 与 `开发线证据/**/*.log` 归入 J/CACHE_TEMP；Phase 2 结合 `.gitattributes`、SHA 绑定与 `repro_codex/` 引用复核后，将其改判 G/HISTORICAL_EVIDENCE（归档保留）或 I/GENERATED_ARTIFACT（已忽略产物）。这印证 §4.1「不能仅根据扩展名判断文件是否可以删除」。

## 2. GitHub 主仓库体积结构

- 工作区总量（不含 `.git`）：358.68 MB；`.git`：207.29 MB；合计 565.97 MB。
- **已跟踪文件（真正进入 GitHub 主仓库的体积）**：2327 个文件，**327.22 MB**；另有 194 个被忽略文件（22.51 MB 属于 I 类）。
- 已跟踪文件按扩展名集中在：GIF 39 个 **110.11 MB**、PNG 295 个 **57.10 MB**、`.epcb2` 56 个 **43.10 MB**、`.esch2` 35 个 **25.75 MB**、JSON 780 个 **25.08 MB**、`.58` 6 个 **14.31 MB**、MP4 6 个 **12.12 MB**、`.elements/.msh/.nodes` 24 个 **21.22 MB**。
- 已跟踪主要目录：`开发线证据/P0-Pulse-R2-BLUE` 89.01 MB、`examples/D_0_20mA` 82.17 MB、`examples/E_STM32G474RET6` 32.84 MB、`examples/B_STM32_MinSys` 23.04 MB、`examples/C_GD32_4Layer` 20.82 MB、`examples/F_Pulse_R2` 19.21 MB、`examples/F_Pulse` 18.09 MB、`examples/A_Button_LED` 12.97 MB。

## 3. 瘦身方案（按风险从低到高，全部等待 Phase 3 用户确认）

### 方案 S1：确认并落定既有 245 项未提交删除（0 B 新增释放，消除工作区脏状态）

- 内容：244 个 `examples/D_0_20mA/evidence/` 中间产物 + 1 个误跟踪 `.miora`，均为 2026-12-30 早前按 `examples/清理候选清单.json` 的 A+B 250 候选逐项核验后删除，工具/测试/CI 无引用；另有 81.4 MB 可再生成 `BoardCraft_Contest_A-E.zip`（`repro_codex/bundle.py` 可重建）、`.miora` 与 `__pycache__` 已清理。早前估算释放约 89 MB（659→570 MB）。
- 证据：`examples/清理候选清单.json` 的 `execution_20261230` 记录；本轮复核 6 个有名称/SHA 绑定的候选与 `开发线证据/` 844 个归档文件字节未动。
- 风险：低；但须用户确认后才提交，本轮不代为提交或推送。
- 状态：**待用户确认（Phase 3 门槛）**。

### 方案 S2：清理已被 `.gitignore` 排除的 I 类 162 个临时/备份产物（本地释放 22.51 MB，GitHub 主仓库 0 B）

- 内容：`examples/E_STM32G474RET6/evidence/tmp/`（约 154 个 JS/JSON/TXT）与 `examples/E_STM32G474RET6/evidence/backup_*/`（含 `.bak` 大文件）。
- 依据：`.gitignore` 已显式排除，未进入公开仓；`backup_*` 为中间快照。
- 风险：低，但需先确认 `examples/E_STM32G474RET6/README.md` 与 `stage3` 脚本不依赖这些文件（当前 `stage3/record_e_pcb_process.log` 仅提及 manifest 路径，未指向 tmp 脚本）。
- 状态：**待用户确认**。

### 方案 S3：演示 GIF 与逐帧 PNG 精选（潜在 30–60 MB，需逐项核对 SHA 绑定，禁止按扩展名批量删）

- 事实：39 个 GIF 共 110.11 MB；238 个 `gif_frames/` 逐帧 PNG 共 42.89 MB。最大单文件 `examples/D_0_20mA/evidence/D_分步绘制全过程.gif` 16.21 MB；D 目录另有 `D_ALL.gif` 7.20 MB、`D_SCH.gif` 4.34 MB 等近似回放。
- **反证（不可直接删）**：`gif_frames/manifest.json` 逐帧记录 SHA256，`repro_codex/checks.py`、`repro_codex/movie.py`、`repro_codex/finalize_replay.py`、`examples/D_0_20mA/evidence/make_d_full_gif.py` 及多个 README/G-18 验收表均引用帧清单；直接删帧会破坏可复现性与 293/298 单测或证据清单。
- 可选路径（需用户选择）：
  - **S3a（保守推荐）**：保留三个核心案例的 GIF 与帧清单；将扩展案例 A/C/E/F_Pulse 的 5 个大 GIF（合计约 22.8 MB）与对应逐帧 PNG 移至 GitHub Release，仓内保留 `manifest.json` 与外链说明。
  - **S3b（激进）**：所有逐帧 PNG 移出主仓，仅保留成片 GIF + `manifest.json` 索引；需同步改写 `repro_codex/checks.py` 与证据清单，风险高，须专项验证。
- 状态：**REVIEW_REQUIRED，等待用户选择**。

### 方案 S4：EDA 工程与开发线归档（89.01 MB + 68.85 MB，原则上保留）

- `开发线证据/` 844 文件 / 89.01 MB：与 `runs/` 真源逐字节一致，`.gitattributes` 保护，CHANGELOG 62 处链接与 517/517 证据清单绑定；含 `fort.58` 14.31 MB、`.msh/.elements/.nodes` 21.22 MB 等仿真中间文件，**但属于真实开发证据，按 §2.1/§4.2 不得删除**。若确需瘦身，只能整目录迁至 GitHub Release 并同步改写 62 处链接与证据清单，且需用户明确批准。
- `.eprj3/.epcb2/.esch2` 共 68.85 MB：须按 §4.2 逐项分析主案例可打开性、依赖与参赛证明价值；当前三个核心案例（B/D/F_Pulse_R2）主工程必须完整保留，历史快照与扩展案例可评估迁 Release。
- 状态：**REVIEW_REQUIRED，本轮不建议直接删除**。

### 方案 S5：重复文件 133 组 / 43.50 MB（禁止自动去重）

- 重复组绝大多数是 `开发线证据/` 不同时间戳节点对同一 `P1.esch2`/`PCB1.epcb2`/`mesh.nodes` 的快照，以及 `tests/fixtures/p03/` 与开发线的同源副本。它们承担「某次运行输入/输出逐字节可复验」的证据职责，去重会破坏时间线与 SHA 绑定。
- 结论：**仅列入报告，不执行去重**；如需外置，随 S4 整体迁 Release。

### 方案 S6：Git 历史瘦身（本轮不执行）

- `.git` 207.29 MB；LFS 跟踪 0 个对象。按 §4.4 优先普通文件删除与后续提交，不自行重写历史；若用户希望压缩历史体积，须另行分析 Git 对象分布并单独提交方案等待批准（`git filter-repo` / `reset --hard` 属 §2.3 禁止项，未经明确批准不得执行）。

## 4. 目标可达性评估（§4.5 口径）

- §4.5「正式源码仓库尽量控制在 50 MB 以内」是工程优化目标、非赛事官方限制。以当前已跟踪 327.22 MB 计，仅靠清理未引用中间产物与精选演示资产，**安全可实现**的降幅约 20–60 MB；要达到 50 MB 必须把 `开发线证据/`（89 MB）、核心案例 EDA 工程与逐帧证据整体迁至 Release 并重写证据索引，会显著削弱「可下载、打开、复验」能力。
- **建议口径**：优先保住「核心案例完整可复现 + 证据链不断」，不为了追求 50 MB 数字牺牲证据真实性；把 §4.5 作为长期目标而非本轮硬指标。

## 5. Phase 3 待用户确认清单

| 编号 | 事项 | 影响 | 建议 |
| --- | --- | --- | --- |
| C-1 | 是否确认并落定既有 245 项删除（13 M 改动 + 1 新增审计/能力文件一并提交？） | 工作区 clean 与否 | 建议确认后提交内层仓；推送需用户另行授权 |
| C-2 | 是否清理 I 类 162 个已忽略产物（22.51 MB 本地空间） | 仅本地，不影响 GitHub | 建议清理 |
| C-3 | 演示资产选 S3a（扩展案例 GIF/帧迁 Release）还是 S3b（全部帧迁 Release）或保持现状 | 20–60 MB | 建议 S3a 或保持现状，不选 S3b |
| C-4 | `开发线证据/` 与历史 EDA 快照是否迁 Release 并改 62 处链接 | 89 MB+ | 建议保留在主仓，不迁移 |
| C-5 | 是否另行启动 Git 历史瘦身分析（只出方案，不执行重写） | `.git` 207 MB | 视需要，默认不启动 |

**下一阶段**：等待用户对 C-1～C-5 的明确决定后进入 Phase 3；在此之前不执行任何文件删除、移动或提交。
