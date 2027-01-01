# 技术架构

> **口径时点**：2027-01-01（`HEAD=cad58ab`）。本文由 [README.md](../README.md) 第 7 节、[SKILL.md](../SKILL.md)、[tools/README.md](../tools/README.md) 与 [能力边界与功能状态](能力边界与功能状态.md) 重编，不改写历史口径。

## 1. 系统定位

BoardCraft 是面向嘉立创 EDA 的 **AI Agent Skill + 硬件工程工具体系**：把工程规则、CLI 会话驱动、静态设计检查、证据门禁与反例验证组织成一套可被 Agent 按阶段调用的工作流。它不是 EDA 插件，也不自主决策电路拓扑与器件选型；`production_release` 恒为 `false`。

## 2. 四层结构

| 层 | 组件与路径 | 职责 |
|---|---|---|
| Agent 契约层 | [SKILL.md](../SKILL.md)、`references/`、`profiles/catalog.json`、`provenance.json` | 定义工作流、能力边界、规则目录、来源归属与许可边界 |
| 统一入口与工具层 | `tools/boardcraft.py`（`doctor` / `check` / `live`）；F1 会话、F2 门禁、F3 器件发现、F4 规则映射、F5 实机编排，以及质量/电气/绘制检查 | 离线规则映射与复算、实机串行编排、结构化报告；分层索引见 [tools/README.md](../tools/README.md) |
| 证据与展示层 | `evidence/`、`examples/`（三核心案例原生工程与结构化 JSON）、`review/*.html`、`docs/` | 离线可浏览的评审页、逐项证据与能力边界说明 |
| 复验与兼容层 | `.github/workflows/contest-review.yml`、`model-compatibility/run_suite.py`、16 字段 Schema 与三案例定义、`tools/selfcheck.py` | 源码级 CI、统一条件 E2E 一键复跑与八项统一自检 |

## 3. 数据流

1. 读取原生工程（`.eprj3` / `.esch2` / `.epcb2`）与已保存证据 JSON。
2. 按任务路由与 86 条声明式规则映射分类，未知项单列，不以规则门禁通过代替 EDA DRC 或阶段审查。
3. 需要实机时，由 F1 会话层通过原生 `lceda-pro` CLI 在**一次性独立副本**上激活文档树、执行画布级 API 读写与 DRC，不触碰用户 `origin:user` 会话；操作后销毁会话并从磁盘重开核对一致性。
4. 输出结构化报告（含 `blocked` / `needs_review` / `NOT_EXECUTED` / `production_release: false`），归档到 `evidence/` 与离线 HTML 评审页。
5. 统一条件 E2E 与 `tools/selfcheck.py` 复核宿主级闭环和仓内一致性；模型级身份未核验时保留 `NOT_TESTED`，宿主注入可核验标识时附 `model_identity_attestation` 分层记录。

## 4. 依赖与运行边界

- Python 3.10+；离线必需 `Pillow`、`shapely>=2,<3`、`scipy`；实机另需 `lceda-pro` CLI（`--cli` → `LCEDA_PRO_CLI` → `PATH` → 常见安装目录）；浏览器录制复核可选 `websockets` 与 Chrome/ffmpeg。
- 公开仓 223/298 单测与 6/14 主检查为**离线静态回放或模型复算**，不是本次在线 EDA DRC；在线闭环见 [模型兼容性证据](contest/model-compatibility-evidence.md)。
- 测试三层分类为契约分层（[tests/classification.json](../tests/classification.json)），不移动被 `tools/package_pulse.py` 打包清单与 CI 显式引用的原测试文件。
- 软件仅提供绘图与静态设计检查，不含投板前实物测试、板厂书面原件、钢网或样件实测；限制详见 [limitations.md](limitations.md)。
