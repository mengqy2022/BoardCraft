# 同一工程的自动优化与前后对照

**WorkBuddy 接手 P0，Codex 负责后续复核。当前待接手。** 本轮交付计划和基准。没有修改原板，没有候选板通过验收。

> WorkBuddy，请接手 P0-Pulse-R2-BLUE。先读工作区 HANDOFF.md 末尾同名条目和本目录，复核基线，先实现只读候选生成与同版对照。确认边界后只在优化副本尝试 BLUE 单网改线，保留原版和全部证据。结束时回填独立结果，追加交接记录，交回 Codex 复核。

从 `contest/BoardCraft` 执行。沿用独立参赛版 `boardcraft-contest v1.0.0`、[项目路线图](../../docs/ROADMAP.md)和[质量评估说明](../../docs/PCB质量评估.md)。嘉立创 EDA 专业版仅用原生 `lceda-pro` CLI。此次不改全局 Skill，不上传工程或发布版本。

## 从哪块板开始

选用原创 Pulse R2（本地归档：../../examples/F_Pulse_R2/README.md）。它有完整的双层工程、明确的端点和归档记录。R1 与 R2 封装有差异，不能互作本次前后版本。这里的 A、B 都复制自同一份 R2，分别表示原始基准和试改副本，与历史案例 A、B 无关。

| 首次实验 | 冻结的输入或验收要求 |
| --- | --- |
| 基准 | [四个源文件的 SHA-256 与目标图元](baseline.json)，代码基线 `abd71ee`。36 个器件、140 个逻辑脚、22 个网络，55.88 × 45.72 mm，双层 |
| 唯一变量 | 只尝试缩短 U2.30 到 R8.1 的 `BLUE` 布线路径。现有 6 段直线、10 mil、总长 14.320985 mm、2 个 24/12 mil 过孔。长度为两层中心线之和，不含孔筒 |
| 允许变动 | 仅 B 的 BLUE 直线、该网过孔的位置或数量及受影响的泪滴。重铺引起的派生铜形差异单列，复核回流。宽度、孔径、端点和层叠不变，禁止新增支线或增加过孔数 |
| 必须固定 | 原理图、网表与 UID、全部器件的位置/角度/面/封装/焊盘、锁定状态、板框、孔位、规则、工艺、丝印、铺铜边界及其他网络的线和孔。现有评分只检查部分条件，需另核未锁定器件与非目标几何 |
| 成立条件 | 同口径复算后有可分辨的缩短，未增加过孔、未使间距或回流恶化，所有必要核验均有本轮证据。无安全改进可保留基准并报告原因。线长和过孔不直接计分，允许总分持平 |

### 已跑通的空白对照

Codex 已用两份相同的临时副本生成离线 HTML 和 JSON，保留[对照摘要](control.json)。两侧几何、判据一致，活动直线总长均为 516.946 mm，整板均为 48 个过孔。离线已获/已核/适用为 31/31/100，未载入装配阶段数据和实时 CLI，分差为空。该结果只验证对照入口，后续仍需对本轮副本重新取证。

## P0 开发顺序

1. **读基线，做空白对照。** 校验原件后，复制整个工程到一个全新、位于仓库外的运行目录，分别放入 `before/BoardCraft_F_Pulse_R2` 和 `after/BoardCraft_F_Pulse_R2`。保留原工程名。比对前两份摘要必须一致。先对两份未改副本运行离线对照，确认几何差为零。不对原件或 A 保存编辑。
2. **自动找方案。** 为单网入口实现只读预演。以原走线作保底，枚举有限的轴向和 45° 路径，检查端点连通、其他铜与焊盘避让、参考地和过孔。按长度、过孔数、稳定的坐标次序选择，记录每个候选的坐标、长度、孔数和淘汰依据。同输入重跑应产生相同选择。无安全候选即停止，不换网、不放宽规则。
3. **在新副本验证。** 记录基准和变体各自的规则清单、门禁与 PCB-V07/V08/V09 证据。只对 B 应用入选方案。先查完整 DRC，清零后处理受影响泪滴，重新铺铜、保存、重开，复查原理图、逐脚网络、PCB 完整 DRC 和飞线。两侧用相同 CLI 版本、同一检查范围独立取证。电源/GND 原有 20→10→20 mil 按节点分段规则保持，禁用 8 mil。禁止调整计分或 DRC 门槛。
4. **交回可复核的差异。** 用现有对照页输出同尺度、同方向、同层可切换的局部前后图，高亮 BLUE 并列出增删改线、孔及关联泪滴。复核临近 GREEN、RED 和底层地铜。回流网格只覆盖工具已识别的路径，不能单独证明 BLUE 回流。原件与 A 应始终和基线摘要相符。B 除允许项外有任何变化即拒绝，保留差异证据。
5. **回归与停止条件。** 覆盖相同输入、重复预演、基线变化、非目标网或器件被改、无解、缺 CLI/工艺、DRC 报错及失败回退。完整单测和归档复算后交回。缺证据标待核，失败时不覆盖原件或历史报告，不将候选标为已采纳。

## 复用现有工具

PowerShell 在参赛仓库根目录执行。先校验原件和质量归档。运行环境见[依赖与命令](../../docs/PCB质量评估.md#运行方式)。

~~~powershell
$m = Get-Content -LiteralPath 'handoff/workbuddy-same-project/baseline.json' -Raw -Encoding UTF8 | ConvertFrom-Json
foreach ($item in $m.sha256.PSObject.Properties) {
    $file = Join-Path $m.project_dir $item.Name
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256 -ErrorAction Stop).Hash -ne $item.Value) {
        throw "基线已变化 $file"
    }
}
python -B tools/quality.py --check
if ($LASTEXITCODE -ne 0) { throw '质量归档复算失败' }
~~~

正式验证时，先将 `$run` 设为本次独立运行目录的绝对路径，`report` 必须尚不存在。首次空白对照去掉 `--live --plane`，改用独立的 `control` 输出目录。

~~~powershell
$before = Join-Path $run 'before/BoardCraft_F_Pulse_R2'
$after = Join-Path $run 'after/BoardCraft_F_Pulse_R2'
python -B ../../engineering/tools/check_pcb_rule_gate.py
if ($LASTEXITCODE -ne 0) { throw '规则入口未通过' }
python -B tools/quality.py $before --compare $after --live --plane --out (Join-Path $run 'report')
if ($LASTEXITCODE -ne 0) { throw '检查输入、报告与否决项，暂停采纳' }
python -B tools/electrical.py --check
if ($LASTEXITCODE -ne 0) { throw '电气归档复算失败' }
python -B -m unittest discover -s tests -p "test_*.py"
if ($LASTEXITCODE -ne 0) { throw '回归测试失败' }
~~~

只有确认两份工程共用真实制造条件后才附加 `--process` 和对应文件。未确认时展示客观几何差和阻断理由，分差留空。单工程模式不会自动套用[历史归档](../../evidence/quality.json)中的阶段证据，禁止将历史 83/83/90、92.2% 覆盖率或旧 DRC 当作本轮 A 的实测值。两版已核项、适用项或 CLI 不一致时不排名。

## WorkBuddy 回交 Codex

将[结果模板](result-template.json)复制到本次运行目录的 `result.json`，保留模板原样。填入代码提交号、复现命令、四文件摘要、冻结项差异、候选清单、前后指标、各项证据路径与结论。模板中的 `baseline_sha256` 按 `baseline.json` 的 UTF-8、LF 文本计算，四个原生文件分别按原始字节校验。差值统一用优化后减优化前。未知项保留 `null`，不得填 0。使用以下状态区分结论。

- `blocked` 表示缺关键证据或冻结条件不符，说明阻断项。
- `no_improvement` 表示找不到可安全采纳的改进，列出候选被拒原因。
- `ready_for_review` 表示候选已完成本轮核验，等待 Codex 独立复核。

交回前在工作区根 `HANDOFF.md` 和 WorkBuddy 当日日志追加状态、运行目录、代码提交、证据与下一步。更新路线图和变更记录。保留独立工程、`report/index.html`、`quality.json`、两份 CLI 记录和导出的 GBL。原有投板前四组待核事项（本地归档：../../examples/F_Pulse_R2/PREFLIGHT.md）继续保留，不自动放行生产。

**后续顺序**　P1 将已验证的单网流程推广到其他普通网络，再单独做未锁定器件的布局实验，分开记录移位与随之产生的重布线。P2 在原创 G 验证陌生器件的保守判定，再对 B 的回流路径做局部网格细化。P0 不同时优化多块板。
