# 安装与环境配置

> **口径时点**：2027-01-01（`HEAD=cad58ab`）。命令与路径均取自 [SKILL.md](../SKILL.md)、[README.md](../README.md) 第 8 节与 [tools/README.md](../tools/README.md)，只列实测可执行入口。

## 1. 依赖

```bash
python -m pip install Pillow "shapely>=2,<3" scipy
```

- Python 3.10+；离线规则映射、单测与静态检查只需上述三项。
- 实机 EDA 操作另需嘉立创 EDA 专业版原生 `lceda-pro` CLI；`tools/boardcraft.py doctor` 按 `--cli` → `LCEDA_PRO_CLI` → `PATH` → 常见安装目录定位。
- 浏览器录制与复核另需 `websockets` 与 Chrome/ffmpeg（可选，不影响离线单测与规则检查）。

## 2. 作为 Agent Skill 安装

仓库根目录本身即 Skill 目录（`boardcraft-contest v1.0.0`），直接复制、不需打包或再生成：

1. 克隆/解压本仓库，确认根目录含 [SKILL.md](../SKILL.md) 与 [provenance.json](../provenance.json)。
2. 按宿主复制到技能目录（若已存在同名 skill，先停下询问，不静默覆盖）：
   - **WorkBuddy**：`~/.workbuddy/skills/boardcraft-contest`（项目级 `<workspace>/.workbuddy/skills/boardcraft-contest`）
   - **Codex**：`~/.codex/skills/boardcraft-contest`
   - **Claude Code**：`~/.claude/skills/boardcraft-contest`（项目级 `<project>/.claude/skills/boardcraft-contest`）
3. 安装后自检：`python tools/boardcraft.py doctor`。
4. 调用前按 [SKILL.md](../SKILL.md)「开始与声明」先读 [能力边界与功能状态](能力边界与功能状态.md)，声明版本与本次适用规则/阶段。

## 3. 安装后验证（公开仓可执行）

```bash
python -B tools/selfcheck.py --quick    # 静态 6 项，约 1 秒
python -B tools/selfcheck.py            # 八项统一自检，223/223 单测 + 9/9 已执行集成检查
python -B tools/boardcraft.py check --coverage
python -B tests/test_route_rules.py
python -B tests/test_pcb_stage.py
python -B tests/test_schematic_drc_evidence.py
```

完整 298/298 单测与 14/14 主检查需把本地归档 `E:\BoardCraft-Local-Evidence-20261230\` 按原相对路径回仓后执行 `python -B tools/selfcheck.py --full`；未恢复前保持 `NOT_EXECUTED`，见 [验收标准](contest/acceptance-criteria.md)。

## 4. 实机 EDA 运行条件

- 使用一次性独立副本目录：`lceda-pro open --path` 须传**正斜杠**路径；打开后原理图文档树异步加载，需轮询 `dmt_Schematic.getAllSchematicPagesInfo()` 至非空。
- 同一路径反复打开会命中 EDA 文档树缓存，统一条件 E2E 使用 `model-compatibility/run_suite.py` 自动生成一次性副本。
- `ONLINE` 模式下 `mode switch` 被锁，首次打开本地工程会自动切 `HALF_OFFLINE`；写操作完成后保存并 `session close --destroy`，再从磁盘重开核对。
