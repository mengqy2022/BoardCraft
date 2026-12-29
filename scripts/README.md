# 脚本目录说明

当前评审使用仓库根目录下的 `python tools/judge_demo.py`。全部单测使用 `python -m unittest discover -s tests -p "test_*.py"`。视频源程序为 `scripts/render_contest_demo.py`，详见[视频说明](../docs/视频/视频说明.md)。以下为立项时的三组测试记录。

本 skill 的可运行测试脚本统一放在仓库根 `tests/`，按赛事要求"3 个可运行测试案例"组织：

- `tests/test_route_rules.py`（10 tests，底座自带，归因依赖）
- `tests/test_pcb_stage.py`（1 test，底座自带，归因依赖）
- `tests/test_schematic_drc_evidence.py`（4 tests，赛事新增，离线可复现）

运行方式（在仓库根）：

```bash
python tests/test_route_rules.py
python tests/test_pcb_stage.py
python tests/test_schematic_drc_evidence.py
```

本目录保留占位说明，避免在 skill 包里出现空目录。若后续新增执行脚本（如导出 DRC 的 CLI 脚本），放入本目录并在 SKILL.md「按任务读取」补充指针。
