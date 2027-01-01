# BoardCraft 绘制能力工具（tools/）

## 命令速查：先找入口

| 目标 | 命令 | 前提 / 说明 |
| --- | --- | --- |
| 统一入口总览 | `python tools/boardcraft.py --help` | 中文帮助与示例，包含 `doctor` / `check` / `live` |
| 环境自检 | `python tools/boardcraft.py doctor` | 离线；检查 Python 依赖与原生 CLI 发现结果 |
| 修改后 8 项自检 | `python -B tools/selfcheck.py` | 离线；语法/单测/集成/JSON/配置/链接/路径/Skill 引用；`--quick` 仅静态 6 项，`--full` 归档恢复后跑 298+14 |
| 规则映射覆盖校验 | `python tools/boardcraft.py check --coverage` | 离线；校验 86 条规则与源文件 SHA 绑定 |
| 机械规则清单 | `python tools/boardcraft.py check --list --mechanical` | 离线；列出 9 条可机械判定规则 |
| 实机全链编排 | `python tools/boardcraft.py live --project <工程.eprj3> --out ../live-out --evaluate` | 需 `lceda-pro` CLI；`--out` 须新目录且在工程外 |
| 单板质量评审 | `python tools/quality.py <工程.eprj3> --live --out ../新评审` | 需 `lceda-pro` CLI；离线复算用 `--check` |
| 单板电气评审 | `python tools/electrical.py <工程.eprj3> --out ../新报告` | 加 `--live` 走临时副本；离线复算用 `--check` |
| 原创 F 工程门禁 | `python tools/project_gate.py examples/F_Pulse_R2 --recompute` | 离线；需 Pillow / Shapely |
| 故障实验室 | `python tools/pulse_lab.py --check` | 离线；6 场景 18 状态 |
| 单测（公开仓 / 归档恢复） | 公开仓 223 项（模块清单见 `tests/classification.json`，由 `tools/selfcheck.py` 驱动）；`python -m unittest discover -s tests -p "test_*.py"` | 公开仓 223/298、9/9 已执行集成检查（含 6/14 主检查）PASS，其余 `NOT_EXECUTED`；归档恢复后 298/298 + 14/14；需 Pillow / Shapely / SciPy |

**代码分层**（文件保持原路径，以契约分层阅读）：

| 层 | 模块 | 职责 |
| --- | --- | --- |
| 统一入口 | `boardcraft.py` | `check` 离线规则 / `live` 实机全链编排 |
| F1 会话 | `eda_driver.py`、`eda_cli.py`、`check_sch_netname_uniqueness.js` | CLI 会话生命周期、画布原语、网名唯一性 |
| F2 门禁 | `single_page_gate.py`、`project_gate.py` | 通用单页证据门禁 + Pulse R1/R2 适配 |
| F3 发现 | `part_discover.py` | 器件库属性查询与候选草稿 |
| F4 规则 | `rule_map.py`、`profiles/rule_check_map.json` | 86 条规则 → 9 条机械检查器的声明式映射 |
| 设计侧评审 | `quality.py`、`electrical.py`、`design_checks.py`、`pulse_geometry.py` | 质量评分、电气模型、绘制能力检查 |
| 归档与页面 | `package_pulse.py`、`build_review.py`、`pulse_lab.py` | 评审包、离线 HTML、故障实验室 |
| 历史案例 | `contest_audit.py`、`transfer.py`、`b_revision.py`、`b_electrical.py`、`land_patterns.py` | A–E 历史证据复核与跨板实验 |

## 通用会话驱动层（F1）

`tools/eda_driver.py` 是与具体工程解耦的嘉立创专业版 CLI 会话驱动，只负责会话生命周期和画布级通用原语，不含 Pulse 位号、网络、板框尺寸或 CAM 步骤。

**原生 CLI 跨环境定位**：`python tools/boardcraft.py doctor` 报告离线依赖（Pillow / Shapely / SciPy）与 CLI 解析结果。`live` 按 `--cli` → 环境变量 `LCEDA_PRO_CLI` → `PATH`（`lceda-pro` / `easyeda-pro`）→ 常见安装目录的顺序定位原生 CLI，并在导入 `eda_driver` 前注入 `LCEDA_PRO_CLI`；离线复现与 CI 完全不需要安装 EDA。示例：

```sh
LCEDA_PRO_CLI="/path/to/lceda-pro" python tools/boardcraft.py live --project <工程.eprj3> --out ../live-out --evaluate
```

`tools/eda_cli.py` 的历史默认路径被冻结证据按 SHA 绑定，未改动；上述解析层使同一套工具可在不同机器上运行而不篡改历史证据。

```python
from eda_driver import session

with session("path/to/Project.eprj3") as s:
    page = s.open_page("schematic", name="P1")   # 或 kind="pcb"
    comp = s.place(device, 200, 300, rotation=0, mirror=False, grid=5)
    s.wire([200, 300, 240, 300], net="+3V3", grid=5)
    names = s.netname(expected_nets=["+3V3"])
    drc = s.drc("schematic")
    netlist = s.netlist("schematic")
    s.snapshot(page["tabId"], path="shot.png", zoom_all=True)
    s.save("schematic")
```

会话约束与判据：

- 默认 `headless=True` 打开独立 `origin:cli` 会话，进入与退出都校验 `session list` 的身份（origin、headless、path）；拒绝驱动或关闭 `origin:user` 窗口。退出必带 `--destroy`，仅当启动前无 owner 且退出后列表只剩本会话已关闭记录时才停止 owner。
- 复用 `eda_cli` 的严格 JSON envelope 与 `summary.error == 0` 判定；每个画布原语在 JS 侧和 Python 侧双重校验返回值，`ok:true` 信封不等于业务成功。
- `open_page` 按名称精确唯一匹配，多页未给 `name` 时报错；`place` / `wire` 可选 `grid` 参数拒绝半格坐标，器件关键字不唯一时拒绝猜测；`wire` 只接受正交连续折线。
- `netname` 复用 `tools/check_sch_netname_uniqueness.js`（CERT-SCH-07），回读每根 WIRE 组的 `Name` 属性数量与实际网名，可选核对期望网名清单；`drc` 始终走详细模式并按 fatal/error/warn/other 分类，非空违规如实返回，不转为通过。
- `netlist` 返回原始网表与通用的 `{位号: {脚号: 网络}}` 映射；`snapshot` 校验 PNG 魔数，默认不覆盖已有文件；`eval_js` 供工程专属脚本复用同一会话。

所有 API 名与参数按本机 `lceda-pro doc api` 现查确认；EDA 升级后须重新查询，不凭记忆调用。本层离线单测 `python -m unittest tests.test_eda_driver` 覆盖参数校验、判据与会话生命周期；真实画布写入与导出仍由具体工程的实查证据验证。

## 工程门禁与 Pulse CAM 解耦（F2）

`tools/single_page_gate.py` 是通用单页、单 PCB 的离线证据门禁，不含 Pulse 位号、网络、BOM 采购映射、铜路、泪滴或 Gerber CAM 归档。它按 `StageSpec` / `CaseSpec` 描述每个阶段的证据映射、豁免集合、必过检查与几何阈值，提供 `verify_stage`、`verify_sequence`、`verify_format`：

- 证据路径不得越出案例目录，逐项校验清单路径与 SHA，豁免项与必过检查按规格判定。
- 检查分类清单与规则路由/门禁一致性、位号唯一与封装焊盘覆盖、几何覆盖与装配/同网间隙、供电与回地覆盖、原理图/PCB DRC 与引脚映射、网名唯一性、NC 标记、UID 一致性与层决策一致；布局阶段可选断言尚未布线。
- `load` / `sha` / `require` 由调用方注入，适配层可保留自己的测试补丁点；不启动 EDA，不宣称生产放行。

`tools/project_gate.py` 现为 Pulse R1/R2 适配层：由 `pulse_spec()` 生成两版阶段规格并调用通用门禁，再叠加 Pulse 专属的 `verify_parts` 采购映射、R2 本地封装复核、泪滴时序、`copper.json` / `cam.json` 与 `Pulse_R*_Review.zip` 归档校验及 `pulse_geometry` 重算。其 `required_paths`、`verify_parts`、`stage_objects`、`complete`、`run` 接口与 CLI 参数保持不变。

```bash
python -m unittest tests.test_single_page_gate
python tools/project_gate.py examples/F_Pulse --recompute
python tools/project_gate.py examples/F_Pulse_R2 --recompute
```

通用门禁已在 Pulse 归档证据上以独立规格跑通（不读取 BOM/CAM/铜路文件）；其他工程的真实单页证据尚未实跑，需按自身证据结构建立 `StageSpec` 后核验。离线门禁不替代当前版本 EDA DRC 或制造条件。

## 器件模型发现（F3）

`python tools/electrical.py <project.eprj3> --discover --out <新目录> [--lcsc C14663] [--device AP2112K-3.3TRG1] [--value 100nF]` 为 profile 未覆盖的器件生成**候选模型草稿**，由 `tools/part_discover.py` 复用 F1 会话驱动完成真实器件库查询。

- 查询顺序：精确 LCSC（`LIB_Device.getByLcscIds`，冷启动可用）→ 属性精确检索（`searchByProperties`）→ 模糊回退（`search`，库列表初始化期重试）。当前客户端的 `batchSearchDevices` 报响应结构错误，不使用。
- 逐字段核对 `Manufacturer Part`、`Manufacturer`、`Supplier Part`、`Supplier Footprint`（及两边都非空时的 `Value`）：一致才产出 `candidate` 草稿；profile 或库身份不符记 `identity_mismatch`，查无记录/库报错记 `library_unresolved`，均 `approval: blocked` 并保留差异与查询尝试。
- 草稿只含工程观测属性、引脚—网络观测（明确标注不是引脚角色）与库属性（含 Datasheet URL）；`profile_draft` 的 `kind / sources / pins / grounds / bypass / thermal` 全部留空，须人工按数据手册核准后才能并入 `profiles/electrical-parts.json`。工具永不修改 profile 或工程，`approval_required: true`、`profile_written: false`、`production_release: false`。
- `--lcsc/--device/--value` 可重复，既可按工程内器件筛选，也可独立探测库内器件（`candidate_probe`，标记 `requires_project_observation: true`）。未传 selector 时扫描工程全部未建模器件。
- 离线单测 `python -m unittest tests.test_part_discover` 覆盖身份判据、草稿留空、查询失败与 JS 语法；实机查询依赖已安装并可连接 CLI 的嘉立创 EDA 专业版。本能力在 skill 仓内可用，未加入历史评审包 `TRANSFER_FILES`。

## 规则映射与单一检查入口（F4）

`profiles/rule_check_map.json` 是 `规则ID → 检查函数 → 是否可机械判定` 的声明式映射，覆盖 `profiles/catalog.json` 展开的 68 条、`references/cert-exam-rules.md` 的 17 条 CERT-* 与 `references/verification.md` 要求但目录漏收的 `PCB-R07`，共 86 条；其中 9 条有真实检查器、可机械判定，其余 77 条明确 `mechanical: false` 并给出 `handoff`（人工/视觉/数据手册/专家专项/实测证据）。

- 映射绑定 `catalog.json` 与 `cert-exam-rules.md` 的 SHA-256；目录或证书规则改动后未重算映射即报 `Stale rule map`，同时校验无漏项、无多余 ID、机械规则必须有已注册检查器与覆盖 `scope`、非机械规则不得挂检查器。
- 9 条机械规则：`PCB-V07`（`pcb_stage_evidence` + `layout_clearance`）、`PCB-V08`（`pcb_stage_evidence`）、`PCB-V09`（`check_v09_review.validate`）、`PCB-R07`（`net_endpoint_check`）、`SCH-28`（`part_discover.verify_identity`）、`SCH-30`（`footprint_pin_map`）、`CERT-SCH-05`（F1 `Session.drc`）、`CERT-SCH-07`（F1 `Session.netname`）、`CERT-WORKFLOW-02`（`build_manifest`）。每条只声明其实际覆盖范围，不把局部检查冒充整条规则通过。
- 单一入口：`python tools/boardcraft.py check --coverage` / `--list --mechanical` / `--rules PCB-V08,CERT-SCH-05,CERT-SCH-07 --case case.json --project <工程.eprj3> [--page P1] [--out report.json]`。`--case` 为各离线检查器提供结构化输入；live 规则复用 F1 会话并自动打开原理图页。
- 缺输入一律 `blocked`、检查器报错如实 `fail`、非机械规则显式 `not_mechanical`，任何情况都不因缺证据默认通过；报告 `production_release: false`，有 fail / blocked 时退出码 2。

```bash
python -m unittest tests.test_rule_map
python tools/boardcraft.py check --coverage
python tools/boardcraft.py check --list --mechanical
```

## 统一 live 入口（F5）

`python tools/boardcraft.py live` 是实机编排的统一入口：一次调用按序串联规则检查（F4）、质量与电气实查、评审包打包和故障实验室复验，产出一份结构化报告 `live.json`（或 `--report` 新文件）。`check` 保留为离线规则子命令，不改既有 CI。

```bash
python -m unittest tests.test_boardcraft_live
python tools/boardcraft.py live --project examples/F_Pulse_R2/BoardCraft_F_Pulse_R2/BoardCraft_F_Pulse_R2.eprj3 \
  --out ../f5-live-out --rules CERT-SCH-05,CERT-SCH-07 --evaluate --lab
python tools/boardcraft.py live --project <工程.eprj3> --out ../f5-live-out --evaluate --plane
python tools/boardcraft.py live --project <工程.eprj3> --out ../f5-live-out --package ../Pulse-review.zip --transfer --lab
```

- **会话串行**：先在单个 F1 `origin:cli` 会话内打开原理图页并跑选中的机械规则，退出 `--destroy` 后才执行 `quality.single(..., live=True)` 与 `electrical.single(..., live=True)`（两者各自在私有临时副本开 CLI 会话）；任何阶段都不嵌套 EDA 会话，不触碰 `origin:user` 窗口。
- **阶段选择**：默认跑 `rules`；`--evaluate` 依次追加 `quality`、`electrical`，`--package <新.zip>` 追加 `package`，`--lab` 追加 `lab`；`--no-rules` 跳过规则阶段。`--plane/--loads/--cap-points` 需配 `--evaluate`，`--transfer/--native` 需配 `--package`。
- **目录约束**：`--out` 必须是新目录且位于 `.eprj3` 所在项目目录之外，与 `quality.py` / `electrical.py` 的口径一致；`--package` 必须是新 `.zip`。
- **判据**：报告逐阶段记 `pass / fail / blocked`，任一 `fail` 或 `blocked` 返回退出码 2；`production_release: false` 恒定，质量否决计 `fail`，规则缺输入计 `blocked`，不因其他阶段通过而掩盖失败。`--package` 与 `--lab` 仅适用于 Pulse 历史归档，打包不是制造放行；其他工程只用 `--rules/--evaluate`。
- **实机冒烟（2026-12-28，Pulse R2 临时副本）**：`--rules CERT-SCH-05,CERT-SCH-07 --evaluate --package --lab` 五阶段 `5/5 PASS`（live DRC 0/0/0、111 根 WIRE 网名唯一、质量 51/51 无否决、电气 140 脚/5 路径/1 条 review item、评审包 33.6 MB、实验室 6 场景 18 状态），工程 4 文件 SHA 零变化，所有 CLI 会话 `closed`。不代替当前版本 PCB DRC、板厂资料或实物验证。

## 原生工程与跨板验证

- `python tools/quality.py --check` 复算[PCB 质量评估](../review/quality.html)。单板或双板复查见[计分与使用说明](../docs/PCB质量评估.md)。支持工程外新目录、CLI 专业版副本、底层 Gerber 与网格敏感性筛查。

- `python tools/electrical.py --check` 复算[五份电气报告](../review/electrical-suite.html)，需要 Shapely 2.x、SciPy 和 Pillow。使用 `python tools/electrical.py 工程目录 --out ../新报告` 检查自己的工程。[单工程实查、并发负载、有效容量与地铜模型说明](../docs/跨工程电气评审.md)。

- `python tools/b_electrical.py --check` 复核 B R2 电气模型（本地归档：../examples/B_STM32_R2/ELECTRICAL.md），`--write` 仅更新派生数据。真实副本检查用 `python tools/live_transfer.py --b-r2 --out ../B-live.json`。

- `python tools/handoff.py ../Boards.zip` 调用专业版 CLI 核对五份工程，通过后写出 ZIP 和同名 JSON。请为两个输出选用新文件名。
- `python tools/b_revision.py --check` 从原 B、试布及 R2 复算指定焊盘绕行、晶体参考铜与 B R2 板级证据（本地归档：../examples/B_STM32_R2/README.md）。
- `python tools/package_pulse.py --native ../Native.zip` 离线生成五工程包。用 `python tools/live_native.py ../Native.zip --out ../live.json` 核对解压文件并实际打开工程。须安装嘉立创专业版 CLI。
- `python tools/package_pulse.py --transfer ../Review.zip` 生成 A、B 两版与 Pulse 两版的评审包。用 `python tools/transfer.py --check` 离线复核归档。见[验证范围](../docs/跨板验证.md)。

## 故障实验室

运行 `python tools/pulse_lab.py --check`，从 R1、R2 和工程约束核对 6 个场景、18 种输入与恢复结果。仅经复核后使用 `--write` 重建 `review/lab-data.js`。[判据、命令与边界](../docs/故障实验室.md)列出每个实验的预期输出。完整仓库可用 `python tools/record_lab.py` 检查浏览器、下载和数据不一致时的阻断；录制参数见[视频说明](../docs/视频/视频说明.md)。浏览器复核与录制为可选能力，需另行安装 `websockets` 与 Chrome/ffmpeg；缺少依赖时给出明确提示，不影响离线单测与规则检查。

## 原创 F 的完整工程检查

`python tools/project_gate.py examples/F_Pulse_R2` 检查 R2，省略目录时检查 R1。工具使用 Pillow 核验快照。加入 `--recompute` 后，使用 Shapely 2.x 从原生 PCB 和 Gerber 重算装配、同网焊盘、铜路、回地与制造文件数据。加入 `--report <新文件>` 可保存报告。退出码 1 表示存在失败、阻断或待核。报告复算不调用 EDA。

当前完整几何程序只支持 Pulse 的两层、直线板框和顶面元件。移植到新项目时应替换板级几何参数、引脚约束、NC 处理及制造档案结构。通用入口 `contest_audit.py review` 继续适用于符合其输入结构的单页案例。历史审查证据缺失时不补填。

使用 `python tools/build_review.py --check` 检查页面索引。新修订须另存并取得对应阶段的原生证据，再运行两版工程门禁和 `python tools/build_review.py`。保留历史报告。

### 封装图纸与设计侧预算核对

- [通用图纸工具](../docs/封装图纸核对.md)对照人工核准的 JSON 和单个 PCB 的嵌入封装。R2 有 4 个位号、24 个焊盘匹配。使用 `--all` 会因另 32 个器件缺配置返回 1。
- `python tools/pulse_preflight.py --r2 --check` 复查 R2 的尺寸记录和电容预算，去掉 `--r2` 可检查 R1。本软件不提供投板前实物测试或制造放行判定。
- `python tools/live_pulse.py --r2` 使用原生 CLI 操作临时副本。它会重铺、执行原理图与 PCB 检查、回读飞线并复查 140 个逻辑脚。
- `python tools/package_pulse.py ../Pulse-review.zip` 打包两版原生工程、证据、测试、离线评审页及视频。输出必须是新文件名。

## 参赛版 CLI 证据检查

`contest_audit.py` 不启动 EDA，也不写工程。标准输出为 UTF-8 JSON。退出码 0 表示所请求范围内未发现阻断，1 表示有错误、待核或证据缺失。命令参数错误由 argparse 返回 2。单项状态 `not_specified` 和 `not_requested` 不计作已验证。

### 导入前逐脚检查

```sh
python tools/contest_audit.py pins netlist.json inventory.json --policy project-policy.json
```

使用嘉立创 CLI 导出的 v2 网表，支持原始 `components` 或 `value.nl` 内嵌 JSON。每个元件提供 `props.Designator` 和 `pinInfoMap[脚号].name/net`。输入清单按[规则路由](../references/task-routing.md)建立。若 `source_sha256` 绑定其他工程文件，在清单单列原始网表文件的 `netlist_sha256`。若所有网络含 `pins` 列表，另核对有网引脚归属。

可省略 `--policy`。以下是单个项目约束的格式示意，实际值须取自项目资料。

```json
{
  "basis": "器件数据手册对应页码、引脚表和接口定义",
  "positive_rails": ["+3V3"],
  "expected_pins": {"U1.1": "VIN_5V", "U1.2": "+3V3"},
  "pairs": [{"plus": ["USB1.A6", "U2.1"], "minus": ["USB1.A7", "U2.2"]}]
}
```

优先核对明确脚位约束，通用筛查覆盖常见 VDD、VCC、GND 和 VSS 变体。只有网络类别有依据且正电源明确时才报告地脚误接正电源。负电源、不同接地域、VREF、VIN/VOUT、复用脚与特殊偏置需按资料确认，另列 `expected_pins`。差分约束按直连段给出两边端点，串阻两侧分段列出。单脚网络列待核。未列入约束的无名脚、负载、外部条件和电气极限仍须审查。

### 保存与重开复核

```sh
python tools/contest_audit.py review examples/E_STM32G474RET6/repro_codex --gif
python tools/contest_audit.py examples
```

三个命令都接受 `--report 新文件.json`，保存完整结果后只在终端显示摘要。已有文件会保留。成品含泪滴时，另读 `first_pass.json`，校验首检时间顺序、首检 DRC 和飞线、两次逐脚网表及重铺记录。没有初次源板快照时只能核对记录，无法复原当时铜形。

第二条命令需要本地 A～E 六套完整复现目录及 Pillow。缺少原生工程的副本仍可运行下方单元测试。完整示例包含禁用的 D 反例，预期退出码为 1。参阅[结果](../evidence/contest-audit/README.md)。

| 证据 | 核验范围 |
| --- | --- |
| 案例目录下以工程名命名的文件夹 | 单工程、单图页、单 PCB，分别为 `.eprj3`、`.esch2`、`.epcb2`。核对工程名、UUID、实际启用铜层、符号脚名、原生 PAD_NET 与 WIRE 的 NET 属性数量。自动命名空值单列。 |
| `evidence/inventory.json`、`schematic.json`、`pcb.json` | 前者含 `schematic_sha256` 与绑定 PCB 的 `source_sha256`。后两者使用 `pins[位号].pins[脚号]`、`drc` 及 PCB 的 `rat`。比较四份有网引脚表。空脚和机械脚单独审查。 |
| `evidence/reopened.json` | 核对三个源文件摘要、CLI 版本和完整连通性口径、前后图元计数、错误、警告及飞线。不能据此追认新一次 DRC。 |
| `evidence/native-rules.json` | 按[项目约束](../profiles/contest-examples.json)对照 CLI 类成员、父类及子网 Track、原生 NET/RULE_SELECTOR/RULE、单位与各配置行的最小/默认/最大值。只检查已配置规则，实际铜宽和载流能力另审。可通过 `--policy` 提供单项目对象。 |
| `evidence/gate.json`、`stage-layout.json`、`stage-final.json` | 分开记录规则门禁、布线前独立快照和最终 PCB-V07 审查。阶段报告引用的文件都需在案例目录内。不能用最终快照追认布局阶段通过。 |
| 可选 `--gif` | 读取 `gif_frames/manifest.json`、PNG、`evidence/gif-check.json` 与三份 `*_SCH.gif`、`*_PCB.gif`、`*_ALL.gif`。检查阶段次序、渐进的连线和布局、终帧计数、文件摘要及 GIF 解码帧唯一性。仅适用于参赛版逐步回放格式。不能证明截图构图、原始采集真实性或与渲染成品逐像素一致。 |

离线复核只判断已有证据是否一致。授予生产放行前仍须核对当前实际板件、工程审查、制造文件与必要的实测。

## 绘制辅助函数

`design_checks.py` 把现有教学/实战工程暴露过的真实短板固化为可运行检查。全部离线、纯标准库，不修改工程，只做检查与留证。

## 五项能力

| 能力 | 函数 | 针对的真实短板 | 严重度 |
|---|---|---|---|
| 封装/引脚映射校验 | `footprint_pin_map()` | LED 教学工程曾靠人工发现 6 处符号—焊盘关联错误、重复网名 | 缺脚/网表越界=error；封装多脚=warn（可能 NC，需人工确认） |
| 网名/端点/转角规则 | `net_endpoint_check()` | STM32 工程端点不在 10 网格、flag 过密、网名端点重合导致全局短接；90° 转角 | 非网格/不同网端点重合=error；90° 转角=warn |
| PCB-V07/V08 证据 | `pcb_stage_evidence()` | 规则门禁与 EDA DRC 是两个独立验收，曾存在只跑其一的风险 | 门禁或 DRC 未过、修订不一致、缺逐脚供电/回地证据=issue |
| step-capture 清单 | `build_manifest()` / `write_manifest()` | 旧 GIF 只有 8–12 帧"逐段回放"，非真实连续过程 | 缺任一帧 `complete=false`，帧哈希+字节数落盘 |
| 布局间隙与最小通道 | `layout_clearance()` | 例子 B 首轮布局 Y1 与 C5/C6 实体重叠、C8 贴住 U2、去耦电容挤在 U1 一侧堵死逃线；只按"能否连上"布件，后续布线 155 处间距冲突 | 实体重叠=OVERLAP、通道<40mil=TIGHT、超板框边距=BOARD |

## 用法示例

```python
from tools.design_checks import (
    footprint_pin_map, net_endpoint_check, pcb_stage_evidence,
    CaptureStep, build_manifest, write_manifest,
)

# ① 引脚映射（数据从 EDA 符号/封装/网表导出，不臆造）
r = footprint_pin_map(
    symbol_pins={"U1": {"1", "2", "3"}},
    footprint_pads={"U1": {"1", "2", "3"}},
    netlist_pins={"U1": {"1": "3V3", "2": "GND", "3": "SWDIO"}},
)
assert r.ok, r.to_dict()

# ② 端点规则
r = net_endpoint_check(
    endpoints=[{"net": "3V3", "x": 100, "y": 100}, {"net": "GND", "x": 120, "y": 100}],
    segments=[{"net": "SIG", "points": [(0, 0), (10, 0), (10, 10)]}],  # 90° -> warn
    grid=10,
)

# ③ PCB 阶段门禁（规则门禁与 EDA DRC 分别传入，修订必须一致）
r = pcb_stage_evidence(
    rule_gate={"passed": True, "revision": "R1"},
    eda_drc={"passed": True, "errors": 0, "shorts": 0, "revision": "R1"},
    power_pins=[{"pin": "U1.1", "net": "3V3", "connected": True, "evidence": "..."}],
    return_paths=[{"net": "GND", "ok": True, "evidence": "..."}],
)

# ④ 录制清单（每步真实截图落 frames/）
steps = [CaptureStep(1, "schematic", "place U1", "s1.png")]
m = build_manifest(steps, "demo", Path("frames"), "demo.gif")
assert m["complete"]
write_manifest(m, Path("frames/frames_manifest.json"))

# ⑤ 布局间隙（布局先行：先过这关再连线、再板框铺铜）
r = layout_clearance({
    "U1": (1150, -700, "LQFP-48_L7.0-W7.0-P0.50-LS9.0-BL"),
    "C2": (1050, -410, "C0603"),
    "Y1": (400, -700, "CRYSTAL-SMD_L11.4-W4.7-LS12.7"),
    "C5": (220, -900, "C0603"),
})
assert r.ok, r.to_dict()   # 0 项违规：无重叠、通道 >=40mil、板框内缩 30mil
```

`layout_clearance()` 的 `layout` 为 `{位号: (x, y, 封装名)}`（单位 mil）；封装实体半宽/半高由
`DEFAULT_BODY_HALF` 提供，可用 `body_half=` 覆盖。`channel` 默认 40mil（容纳 10mil 线宽 +
两侧间距），`board` 默认与例子 B 板框一致，`board_margin` 默认 30mil。默认线宽/间距口径来自
EDA 实读的设计规则（最小线宽 5mil、默认 10mil、DRC 要求间距 0.40157）。

## 与 boardcraft 规则的关系

这些函数不替代规则，而是把规则里**可机械判定的部分**自动化：SCH-01~34 的焊盘映射与网名端点、PCB-G06/R07/R11 的过孔/转角/线宽、PCB-V07/V08 的证据分离、以及"布局阶段为连线预留最小距离"这一流程约束。不可机械判定的部分（封装 3D 是否匹配实物、电容偏压有效值、装配空间是否真的够手焊、密脚扇出是否可制造）仍按 boardcraft 原文由工程审查完成，工具不宣称覆盖。

## 测试与 CI

```bash
python -m pip install Pillow "shapely>=2,<3" scipy
# 公开仓可执行 223/298 项（与 CI 一致）：
PYTHONPATH=tests python -B -m unittest test_blue_route_apply test_blue_route_candidate \
  test_boardcraft_live test_check_v09_review test_contest_audit test_design_capabilities \
  test_eda_cli test_eda_driver test_electrical test_p03_gates test_part_discover \
  test_pcb_stage test_quality test_route_rules test_rule_map test_schematic_drc_evidence
# 恢复本地归档后跑全量 298 项：
python -m unittest discover -s tests -p "test_*.py"
python tools/boardcraft.py check --coverage
```

`.github/workflows/contest-review.yml` 在每次 push / PR 时统一运行 `python -B tools/selfcheck.py --json selfcheck-report.json`（Phase 8 八项自检：语法、223/298 单测、9/9 已执行集成检查、JSON、配置、Markdown 链接、文件路径与 Skill 引用），并上传结构化报告；依赖本地归档的 7 个测试模块与 8 条集成检查明确 `NOT_EXECUTED`（不伪造 PASS、不放宽检查器）。新增工具模块时同步更新[命令速查](#命令速查先找入口)与所需打包清单，避免独立评审包缺依赖。
