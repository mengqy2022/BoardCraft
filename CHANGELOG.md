# BoardCraft 参赛版变更记录

## 2026-12-22 · P0.3-04 关闭 `counts_collision_mutated_pcb`（上游首检内容摘要契约）

- 用户指令「把 counts_collision_mutated_pcb 也一起修了」。根因确认：上游 `eda_first_pass.js` 的 `value` 只有 `pcb_uuid / counts / drc / rat / ok`，无内容摘要；`bind` 的外层 `pcb_sha256` 由工具自算，故「改一条 LINE 坐标、计数不变」后旧首检可重新绑定内容已变的 PCB（红队 T2 记为 FALSE_PASS）。
- 上游契约：新增 `tools/first_pass_probe.py` 宿主侧 **seal**，CLI 返回后把被检查 PCB 字节的 SHA-256 写入 `value.pcb_sha256`（先核 uuid/counts，已有摘要时拒绝异版或畸形值，幂等）；EDA 内 `getDocumentSource()` 是裁剪视图，摘要由宿主侧产出而非 JS。
- 门禁：`tools/blue_teardrop_rebuild.py` 的 `_verify_envelope` 强制 `value.pcb_sha256` 为 64 位小写 hex 且等于输入 PCB 摘要，否则 `inner_sha_missing` / `inner_sha_mismatch`；bind/validate 双向生效。`SCHEMA` 仍 `p03-first-pass-v1`，该字段现为必需。
- 回归：两个首检夹具注入合法摘要；`tests/test_p03_gates.py` 新增 10 项（counts_collision 反例、摘要缺失/错值/格式、seal 正例及 `FirstPassSealGate` 5 项）。全套 **231 项 OK**，独立副本 231 项 OK、0 ERROR；规则门禁、`quality.py --check`（83/83、veto []、HOLD）、`electrical.py --check`（140 pins、5 paths、HOLD）通过。
- 新契约探针 `runs/P0-Pulse-R2-BLUE/20261222-1650-counts-collision/`：`counts_collision_mutated_pcb` 由 FALSE_PASS 转 **rejected `inner_sha_mismatch`**，未 seal 的历史捕获被 `inner_sha_missing` 拒绝，合法 seal→bind→rebuild 正例通过，`overall=PASS`、`false_pass=[]`。旧红队脚本使用未 seal 的历史捕获，新契约下 teardrop 段被阻断，属预期，未改写历史证据。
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

- 用户判定暂不进入下一开发阶段后指定 1+4，先做材料归属核对。入口 `../../../runs/P0-Pulse-R2-BLUE/20261222-1607-material-provenance/README.md`；本轮未修改参赛仓库任何文件、未提交未推送。
- 取得[赛事 FAQ](https://oshwhub.com/article/article_lmhssouw) 原文：四·10「赛事不指定某一种开源协议，但不接受仅以闭源形式交付的作品」、五·05「知识产权归作者所有」、五·07「不允许部分闭源」。结论：规则约束参赛作品 GitHub 公开交付，**未提供 D/E 练习题与考试原题包的再分发授权条款**，`docs/SOURCES.md` 的谨慎声明继续成立。
- 待确认的口径差异：`SOURCES.md` 写「未将原题包、供应商 PDF 或私人备份作为发布包提供」，但公开 `main` 跟踪 `examples/E_STM32G474RET6/输入资料/` 9 个文件（2 原题 PDF、1 BOM XLSX 与 `_extract/` 派生物）。未删除文件、未改写合规声明，需提交人/主办方确认再分发范围。
- 材料分类（`git ls-files` 1668）：约 135 个原生工程文件、约 337 个截图/演示产物、9 个第三方原题包；`LICENSE.txt` 为 CC-BY-SA-4.0，GitHub API 返回 `Other/NOASSERTION`。
- 定稿提交 SHA `9413a8c5dba4aabd062ef87d903a44a3e465bf58`。无登录客户端：raw 演示视频 http 200 且 sha256 与本地一致、`ftypisom` 有效；GitHub archive ZIP 188,795,848 B 解压 1846 条目后运行 `tools/judge_demo.py` 退出 0（`Demo verified. PCB-V07 blocked on all six. No live DRC.`），本地副本同结果；仓库元数据 `private=false`。首次 curl 被 Windows schannel 吊销检查阻断，改 `--ssl-no-revoke` 成功，未改宿主安全策略。
- 判定 PARTIAL：可核验部分完成；原题包授权范围、声明澄清、视频画面实际播放仍未验证。下一步按用户 1+4 做第 4 项补交 7 个实例 E evidence JSON。生产 HOLD、不排名、CLI live/V07/V09 仍 BLOCKED。

## 2026-12-22 · P0.3 成果提交与推送完成（用户确认后执行）

- 用户先要求列出待提交/待推送清单，确认后执行。BoardCraft 落 2 笔：`b432942` 门禁修复与自包含回归（13 文件，含 `tests/fixtures/p03/` 8 个夹具）、`ae5349e` 文档同步；工作区根另落 `e300ef9` 交接记录。
- `git push origin main` 成功：`5f3044e..ae5349e`，累计 23 笔推送（历史积压 21 + 本轮 2），`origin/main` 现为 `ae5349e`。
- 7 个 `examples/E_STM32G474RET6/evidence/` 中文名 JSON（2026-12-16 实例 E 历史产物）按用户确认不纳入本轮，仍保持未跟踪；清单与边界见 `../../../runs/P0-Pulse-R2-BLUE/20261222-1535-commit-plan/README.md`。
- 生产 HOLD、不排名、分差 null；CLI live、V07/V09、共同制造条件、BLUE 场求解及 `counts_collision` 结构性残留状态不变。

## 2026-12-22 · P0.3 CLI live 启动尝试 + V07/V09 验证启动（BLOCKED）

- 用户要求先开 CLI live 再跑 V07/V09。检测 JLCEDA Pro 4.1.128、doctor.connected=false、无 EDA 进程；执行一次 `lceda-pro activate` 返回 `SPAWN_OWNER_FAILED / EPERM`，底层 `WMIC.exe` 被 Program Blacklist 拦截。按策略停止，不重试不绕过，入口 `../../../runs/P0-Pulse-R2-BLUE/20261222-1522-live-v07-v09/README.md`。
- 离线检查：规则门禁 PASS；原始 F R2 layout/final stage 门禁 PASS；候选 26 stage 门禁 BLOCKED（阶段记录未绑定当前 PCB）；`project_gate.py --recompute` PASS；quality/electrical `--check` PASS；候选 26 离线 quality 31/31 coverage 31.0% veto [] HOLD，electrical 140 pins / 5 bypass / 5 paths / 2 review items HOLD。
- V07/V09 对候选 26 仍 BLOCKED：原始 stage-final 六类 pass 只绑定原版，不可移植；候选 26 缺 live DRC、装配/逐电源脚依据、PI/SI/EMC/THERMAL/FAB 当前修订证据与场求解。生产 HOLD、不排名、未改工具源码/候选 26/原版/全局配置、未提交未推送。

## 2026-12-22 · P0.3 第二方复核流程恢复（两个修复门禁重跑）

- 用户要求恢复第二方复核并重跑两个门禁。按隔离副本 + 独立探针执行，入口 `../../../runs/P0-Pulse-R2-BLUE/second-party-20261222-1517/README.md`；执行主体仍是 WorkBuddy，不冒称 Codex 跨主体独立复核。
- 隔离副本 `/e/Temp/BC-secondparty-jI7wH8/BoardCraft`；工具与夹具 SHA-256 和源目录一致，副本无 `runs/` 依赖。独立探针不复用 `tests/test_p03_gates.py` 断言。
- Gerber 门禁：干净基线 PASS（48 via、20 pad flash 对 20 native pad），4 个 aperture/shape/size 单变量反例全部被 `pad_aperture_mismatch` 拒绝。CLI 门禁：`summary=null` 被明确拒绝，合法零计数 summary 放行。探针 `overall=PASS`。
- 定向单测 5 项 OK；独立副本全套 221 项 OK。本轮未改工具源码、未改候选 26 或原版；`counts_collision` 结构性残留未修（需上游首检契约加内容摘要）。生产 HOLD、不排名、未提交未推送。

## 2026-12-22 · P0.3 第三轮红队自测（Codex 断额度后 WorkBuddy 接手；非独立复核）

- Codex 断额度，无法担任第二方复核。修复方自用 12 个新反例攻击三个门禁（**自测，不替代独立复核**），入口 `../../../runs/P0-Pulse-R2-BLUE/20261222-1530-redteam/README.md`。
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
- 独立副本（仅仓库内容）复跑 30/30 OK、0 ERROR；全套 218 项单测绿、规则门禁与 quality/electrical --check PASS。回交入口 `../../../runs/P0-Pulse-R2-BLUE/20261222-1500-r2/README.md`。生产 HOLD，不排名。

## 2026-12-22 · P0.3 反例修复完成（WorkBuddy 开发，回交 Codex）

- 修复三个优先误放行：`eda_cli.py` 按命令类型校验返回结构，空 value/缺计数/非整数/内部失败/输入不符/非零退出码均拒绝，缺项不默认为 0；`gerber_consistency.py` 按 Pad/Via/Track/Copper 分段逐坐标+孔径核对 48 过孔并另对钻孔文件、逐线段+线宽核对 26 底铜线、保留铜区配对，删孔/平移/改宽/断中段四类反例全部检出；`blue_teardrop_rebuild.py` 新增 `p03-first-pass-v1` 绑定记录与 `bind` 子命令，A 首检用于 B、失败信封、缺 drc、未算完飞线、真实 DRC、版本不符全部拒绝且不产出文件，干净绑定记录在加泪滴前副本生成 5 个 BLUE 泪滴。
- 新增 `tests/test_p03_gates.py` 21 项反例回归（正常/单一错误/恢复后三组）；全套 209 项单测绿，规则门禁与 quality/electrical --check PASS。
- 单一判定数据驱动 `result.json`/`report.html`/`report.md`：`ranking_blockers` 非空、分差 null、无排名、生产 HOLD；补 F R2 历史布局复核（36/143/60/112/18）与 BLUE 回流边界说明。
- 本宿主 CLI 预检 PASS，live 因 `WMIC.exe` 被安全策略阻断（error exit 3），未重试未绕过；候选 26、原版、旧运行目录只读。证据 `../../../runs/P0-Pulse-R2-BLUE/20261222-1000-dev/README.md`。

## 2026-12-22 · P0.3 自动验收可靠性与反例验证交接

- Codex 复核候选 26 的几何、原生 DRC 和底层 Gerber，确认局部收益。新增 [WorkBuddy 任务书](handoff/workbuddy-same-project/P0.3.md)，明确错版首检、过孔漏检和空返回值的反例及回归要求。修复待执行。
- 更新 [CLI 运行说明](handoff/CLI运行模式口径.md)，分别记录 Codex 冷启动和 WorkBuddy 已连接时的实测。生产继续 HOLD。

## 2026-12-22 · P0-Pulse-R2-BLUE · P0.1 修复 + P0.2 完整 EDA 验收（回交 Codex）

- 合入 Codex 验证的原生格式修复补丁；新增 `tools/eda_cli.py`（原生格式强制门禁、headless 冷启动、invoke/session，检查嵌套 `value.ok` 与 `summary.error`）与 7 项回归。
- 修复候选器三类几何缺陷：圆形线端、按真实边距计算间距、邻网间距不退化优先、同网过孔孔口不得压焊盘；候选 0 因 9.217→8.456 mil 退化被拒，修复后 56 个安全候选，其中 10 个短于基线。新增 `tools/blue_teardrop_rebuild.py`、`tools/gerber_consistency.py`。
- 候选 26（v1=(1254,1414)、v2=(1520,1514)、5 段、14.142438 mm、间距 9.217 mil）在仓库外独立副本完成首检 DRC 0/0、5 个 BLUE 泪滴重建、重铺、保存关闭、headless 重开终检（原理图 0/0、PCB 0、飞线 0、140 脚一致）、Gerber 端点覆盖 1.0、6/4 mil 回流网格五路径稳定（A/B 差异 ≤0.011%）。194 条其他线与 46 个其他过孔逐项不变；整板走线 516.946239→516.767691 mm。
- 全套 188 项单测绿；规则门禁与质量/电气归档复算通过。状态 `ready_for_review`，生产 HOLD；V07 装配净空/物料依据与 V09 的 PI/SI/EMC/thermal/FAB 仍 pending，未降低门槛。运行目录 `../../runs/P0-Pulse-R2-BLUE/20261222-0915-r2/`，`result.json` 与 `V07_V08_V09_核验.json` 已填。原工程未改。交回 Codex 独立复核。

## 2026-12-22 · P0-Pulse-R2-BLUE 接手：只读候选与离线对照完成，CLI 阻断

- WorkBuddy 接手同工程单网优化。新增只读候选生成器 `tools/blue_route_candidate.py`、副本应用器 `tools/blue_route_apply.py`、前后差异渲染器 `tools/blue_route_diff.py`，以及候选配置 `handoff/workbuddy-same-project/blue_config.json` 与 9 项回归测试。
- 两份同源副本空白对照几何差为零；408 候选、38 个短于基线，最优 BLUE 走线 13.785342 mm（较 14.320985 mm 缩短 3.7%），确定性重跑一致、基线六段两孔反检通过。仅对 after 副本替换 6 线+2 孔、删除 4 泪滴，其他 194 条线与 46 个过孔逐项不变。
- 规则门禁 OK、质量与电气归档复算通过、全套 178 项单测绿。嘉立创专业版 CLI 端点未连接、无进程与会话，本轮两侧 DRC/飞线/重铺/重开/泪滴重建/V07-V09/回流与同工艺证据均未取得。按口径标 blocked：不排名、不采纳候选、不放行生产。结果见 `runs/P0-Pulse-R2-BLUE/20261222-0831/result.json`。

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

- 增加[交互页](review/b-electrical.html)和[计算依据](examples/B_STM32_R2/ELECTRICAL.md)，核对 27 个稳压工况、24 个晶振负载组合、8 条正向供电路径，支持同一供电域多个引脚同时加载。
- 用原生 CLI 在副本重开 B R2。保留 4 条原理图警告、零 PCB 错误和零飞线。五组工程问题仍待核，原生工程没有改动。
- 增加 15 项回归测试、页面数据检查、完整评审包与生产阻断复验。未新增 Release。

## 2026-12-19 · B R2 双层板修订与五工程复验

- 保留原 B，增加 [B R2](examples/B_STM32_R2/README.md) 原理图、PCB、BOM 和两张阶段动图。新增四只旁路电容，调整 C4，按原厂图修订晶体符号和焊盘，保留原有 102 个逻辑脚连接。
- [同尺度对照](review/b-revision.html)展示原 B、试布和 R2。试布与 R2 的 PCB DRC 均无报错，指定电源焊盘的路径检查从 4/8 提升到 8/8。该判据只针对本板的 3V3 铜路。
- 增加 `tools/handoff.py`，在临时目录中重开五份解压工程并核对 20 个原生文件。新增 12 项回归测试，补充完整评审包与离线 CI。B R2 原理图保留 4 条警告，阶段审查未通过，生产暂缓。

## 2026-12-19 · 可编辑工程交付与跨板验证

- 增加[原生工程导航](review/projects.html)、四工程精简包和 A/B/F 评审包。嘉立创专业版 4.1.128 实际重开解压后的四份工程，核对网表、重铺、DRC 与飞线。保留 A、B 的原理图警告和所有投板限制。
- 在 A、B 独立副本上改变并恢复电源线宽。[跨板实验](review/transfer.html)可逐步查看默认 Track、电源专项规则与错误图元的区别。
- 增加 12 项回归测试。35 个指定状态含 11 个目标故障，线宽实验使用实际 CLI，其余为内存反例。当时 92 项仓库测试及两种评审包的复验方法见[评审指南](docs/评审指南.md)。

## 2026-12-19 · Pulse 故障实验室

- 新增[六个可交互场景](review/lab.html)，支持切换 18 种参数状态、恢复、诊断、工程证据链接及导出本轮 JSON 记录。
- 复用引脚约束、真实封装和铜路检查器，加入错误原因校验、复原检查及源数据摘要对照。浏览器局部判据与 Python 结果不符时停止展示。
- 新增 [42 秒演示](assets/pulse-lab.mp4)、[复验说明](docs/故障实验室.md)和 8 项测试。全仓共 80 项，独立 Pulse 包 29 项。独立包及持续集成均包含实验复算。
- 保留 Pulse R1 / R2 原生工程与生产暂缓状态。实验不代表故障变体通过或执行过 EDA DRC。

## Pulse R2 · 从图纸差异到原生工程修订

- 新增独立 [R2 原生工程](examples/F_Pulse_R2/README.md)。USB1、LED1 和 SW1/SW2 采用三种项目封装，调整局部地孔与走线，修正 USB 外轮廓和 C6、R6 周围丝印。保留 R1 的板框、安装孔、位置、锁定、网络和固件。
- 加入[图纸比对](docs/封装图纸核对.md)和 [36 个位号的采购清单](examples/F_Pulse_R2/purchase.csv)。24 个目标焊盘均与标称几何相符，另有 32 个器件未覆盖。新增 10 项回归测试，完整仓库共 72 项。
- 记录先铺铜、后补 GND 的中间证据。首次检查、54 个泪滴后的重铺检查及重新打开复查均无 PCB DRC 错误。独立 CLI 副本复核 140 个逻辑脚，原理图与 PCB 检查为空、飞线为零。
- [离线页面](review/index.html#compare)支持 R1/R2 同比例对照、图纸轮廓及两版分步回放。新增 [56 秒演示](assets/pulse-r2.mp4)及双版本独立评审包生成命令。
- 两版的[投板前事项](examples/F_Pulse_R2/PREFLIGHT.md)仍有四组待核。未发布新 Release。

## Pulse R1 · 厂家图纸核对与独立复查

- 补齐两阶段强制证据、物料身份、网名、坐标锁定和不适用项检查。新增 6 项回归测试，覆盖遗漏 BOM、替换物料、错误豁免、过期报告与 CLI 出错后的清理。复查脚本仅在启动前无服务且没有其他会话时退出本次启动的服务。
- 增加 `tools/live_pulse.py`，仅在临时副本重建铜区及检查双 DRC、飞线和网表。保存[本次 140 脚复查结果](examples/F_Pulse/evidence/live-cli.json)。
- 新增[投板前核对](examples/F_Pulse/PREFLIGHT.md)。四组事项尚未关闭。保留原始设计和终检证据。
- [交互页](review/index.html)增加厂家推荐焊盘对照、七个去耦支路、NTC 故障与串口预览。修正 USB 外壳槽孔的显示方向。提供 [51 秒演示](assets/pulse-review.mp4)及可复现的浏览器检查。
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
- 增加 [可直接运行的评审入口](tools/judge_demo.py)、[演示视频](assets/boardcraft-contest.mp4)、[使用说明](docs/评审指南.md)和 [50 项离线测试](tests/)。
- 已知边界包括缺少独立布线前快照、工程阶段未关闭及 D、E 上游许可待核。见[完整复核记录](evidence/contest-audit/README.md)。

## 2026-12-15 至 16 日 · 练习题复现

- 记录 D 的连通性修复、E 的功能分框与规则配置，保留各轮 DRC 和未关闭项。冻结用于对照的历史基线。
- [D 历史记录](examples/D_0_20mA/README.md) · [E 历史记录](examples/E_STM32G474RET6/README.md) · [交接材料](handoff/README.md)

## 2026-12-12 至 14 日 · 案例与工具

- 新增 LED、STM32 及 GD32 板层比较案例，记录装配间隙、端点、铺铜及演示过程。[案例总览](examples/README.md)

## 2026-12-11 · 立项

- [首次提交](https://github.com/mengqy2022/BoardCraft/commit/5757150) 纳入作者的既有方法与 12 月 8 日、10 日的实证及测试素材。保留其[原始来源与日期](provenance.json)。
