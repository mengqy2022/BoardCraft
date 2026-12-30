# 路径依赖与引用地图（Phase 1 基线）

统计范围：工作区中 <= 2 MB 的文本文件（py/js/json/yml/md/html/css/txt/sh），按目录前缀计数，用于识别高风险移动区域。

| 目录前缀 | 被引用次数 | 示例引用方 |
| --- | ---: | --- |
| `examples/` | 3102 | `.github/workflows/contest-review.yml`, `CHANGELOG.md`, `README.md` |
| `evidence/` | 3040 | `CHANGELOG.md`, `README.md`, `README_EN.md` |
| `references/` | 1915 | `CHANGELOG.md`, `LICENSE.txt`, `SKILL.md` |
| `开发线证据/` | 1270 | `CHANGELOG.md`, `README.md`, `docs/ROADMAP.md` |
| `repro_codex/` | 1048 | `CHANGELOG.md`, `README.md`, `README_EN.md` |
| `tools/` | 753 | `.github/workflows/contest-review.yml`, `CHANGELOG.md`, `README.md` |
| `docs/` | 449 | `CHANGELOG.md`, `README.md`, `README_EN.md` |
| `review/` | 257 | `CHANGELOG.md`, `README.md`, `README_EN.md` |
| `tests/` | 244 | `CHANGELOG.md`, `README.md`, `README_EN.md` |
| `assets/` | 224 | `CHANGELOG.md`, `README.md`, `README_EN.md` |
| `profiles/` | 176 | `CHANGELOG.md`, `README.md`, `SKILL.md` |
| `handoff/` | 52 | `CHANGELOG.md`, `docs/ROADMAP.md`, `docs/audit/dependency-map.md` |
| `scripts/` | 50 | `CHANGELOG.md`, `README.md`, `docs/ROADMAP.md` |
| `赛事交付包/` | 17 | `CHANGELOG.md`, `README.md`, `docs/audit/dependency-map.md` |
| `LICENSES/` | 10 | `README.md`, `README_EN.md`, `docs/SOURCES.md` |

## 可疑断链（出现路径字面量但在工作区与 HEAD 中均不存在，前 200 条）

- 共发现 834 条（可能含模板占位、外部路径或 URI 片段，需人工复核）。

- `CHANGELOG.md` → `repro_codex/BoardCraft_Contest_A-E.zip`
- `CHANGELOG.md` → `evidence/cam.json`
- `CHANGELOG.md` → `tools/check_preflight_closure.py`
- `CHANGELOG.md` → `tools/check_preflight_closure.py`
- `CHANGELOG.md` → `tests/test_check_preflight_closure.py`
- `CHANGELOG.md` → `evidence/equivalence-v2.json`
- `CHANGELOG.md` → `evidence/equivalence.json`
- `CHANGELOG.md` → `evidence/engineering-review.json`
- `CHANGELOG.md` → `evidence/最终PCB核验.json`
- `docs/ROADMAP.md` → `tools/check_preflight_closure.py`
- `docs/ROADMAP.md` → `tests/test_check_preflight_closure.py`
- `docs/ROADMAP.md` → `tools/check_preflight_closure.py`
- `docs/ROADMAP.md` → `tools/check_preflight_closure.py`
- `docs/SOURCES.md` → `evidence/stage-final.json`
- `docs/SOURCES.md` → `evidence/project-gate.json`
- `docs/audit/dependency-map.md` → `repro_codex/BoardCraft_Contest_A-E.zip`
- `docs/audit/dependency-map.md` → `evidence/cam.json`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tests/test_check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `evidence/equivalence-v2.json`
- `docs/audit/dependency-map.md` → `evidence/equivalence.json`
- `docs/audit/dependency-map.md` → `evidence/engineering-review.json`
- `docs/audit/dependency-map.md` → `evidence/最终PCB核验.json`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tests/test_check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `evidence/stage-final.json`
- `docs/audit/dependency-map.md` → `evidence/project-gate.json`
- `docs/audit/dependency-map.md` → `repro_codex/BoardCraft_Contest_A-E.zip`
- `docs/audit/dependency-map.md` → `evidence/cam.json`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tests/test_check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `evidence/equivalence-v2.json`
- `docs/audit/dependency-map.md` → `evidence/equivalence.json`
- `docs/audit/dependency-map.md` → `evidence/engineering-review.json`
- `docs/audit/dependency-map.md` → `evidence/最终PCB核验.json`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tests/test_check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `evidence/stage-final.json`
- `docs/audit/dependency-map.md` → `evidence/project-gate.json`
- `docs/audit/dependency-map.md` → `repro_codex/BoardCraft_Contest_A-E.zip`
- `docs/audit/dependency-map.md` → `evidence/cam.json`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tests/test_check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `evidence/equivalence-v2.json`
- `docs/audit/dependency-map.md` → `evidence/equivalence.json`
- `docs/audit/dependency-map.md` → `evidence/engineering-review.json`
- `docs/audit/dependency-map.md` → `evidence/最终PCB核验.json`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tests/test_check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `evidence/stage-final.json`
- `docs/audit/dependency-map.md` → `evidence/project-gate.json`
- `docs/audit/dependency-map.md` → `repro_codex/BoardCraft_Contest_A-E.zip`
- `docs/audit/dependency-map.md` → `evidence/cam.json`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tests/test_check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `evidence/equivalence-v2.json`
- `docs/audit/dependency-map.md` → `evidence/equivalence.json`
- `docs/audit/dependency-map.md` → `evidence/engineering-review.json`
- `docs/audit/dependency-map.md` → `evidence/最终PCB核验.json`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tests/test_check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `evidence/stage-final.json`
- `docs/audit/dependency-map.md` → `evidence/project-gate.json`
- `docs/audit/dependency-map.md` → `repro_codex/BoardCraft_Contest_A-E.zip`
- `docs/audit/dependency-map.md` → `evidence/cam.json`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tests/test_check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `evidence/equivalence-v2.json`
- `docs/audit/dependency-map.md` → `evidence/equivalence.json`
- `docs/audit/dependency-map.md` → `evidence/engineering-review.json`
- `docs/audit/dependency-map.md` → `evidence/最终PCB核验.json`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tests/test_check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `tools/check_preflight_closure.py`
- `docs/audit/dependency-map.md` → `evidence/stage-final.json`
- `docs/audit/dependency-map.md` → `evidence/project-gate.json`
- `docs/audit/dependency-map.md` → `evidence/preflight.json`
- `docs/audit/dependency-map.md` → `evidence/板框修复_最终证据.json`
- `docs/audit/dependency-map.md` → `evidence/板框修复_PCB_DRC.json`
- `docs/audit/dependency-map.md` → `evidence/原理图网表_JLCEDA.json`
- `docs/audit/dependency-map.md` → `evidence/原理图DRC.json`
- `docs/audit/dependency-map.md` → `evidence/当前会话_四层副本回读.json`
- `docs/audit/dependency-map.md` → `evidence/当前会话_四层副本回读.json`
- `docs/audit/dependency-map.md` → `evidence/PCB_STAGE_FINAL.json`
- `docs/audit/dependency-map.md` → `evidence/D_分步绘制全过程.gif`
- `docs/audit/dependency-map.md` → `evidence/D_分步绘制全过程.gif`
- `docs/audit/dependency-map.md` → `evidence/gif_frames/manifest.json`
- `docs/audit/dependency-map.md` → `evidence/例子D_最终验收证据.json`
- `docs/audit/dependency-map.md` → `evidence/stage3/final_verify_after_process.json`
- `docs/audit/dependency-map.md` → `evidence/stage3/final_netmatch.json`
- `docs/audit/dependency-map.md` → `evidence/E_分步制作全过程.gif`
- `docs/audit/dependency-map.md` → `evidence/DRC残留处置记录.md`
- `docs/audit/dependency-map.md` → `evidence/PCB最终验收.json`
- `docs/audit/dependency-map.md` → `evidence/原理图阶段验收.json`
- `docs/audit/dependency-map.md` → `evidence/DRC残留处置记录.md`
- `docs/audit/dependency-map.md` → `evidence/E_分步制作全过程.gif`
- `docs/audit/dependency-map.md` → `evidence/stage3/e_process_final_verify.json`
- `docs/audit/dependency-map.md` → `evidence/DRC残留处置记录.md`
- `docs/audit/dependency-map.md` → `evidence/重做_立创C编号选型.json`
- `docs/audit/dependency-map.md` → `evidence/重做_原理图网表_JLCEDA.json`
- `docs/audit/dependency-map.md` → `evidence/重做_PCB_DRC.json`
- `docs/audit/dependency-map.md` → `evidence/板框修复_最终证据.json`
- `docs/audit/dependency-map.md` → `evidence/板框修复_最终证据.json`
- `docs/audit/dependency-map.md` → `evidence/板框修复_PCB_DRC.json`
- `docs/audit/dependency-map.md` → `evidence/板框修复_PCB_2D预览.png`
- `docs/audit/dependency-map.md` → `evidence/器件清单.json`
- `docs/audit/dependency-map.md` → `evidence/原理图网表_JLCEDA.json`
- `docs/audit/dependency-map.md` → `evidence/原理图DRC.json`
- `docs/audit/dependency-map.md` → `evidence/PCB_DRC_当前未收敛.json`
- `docs/audit/dependency-map.md` → `evidence/PCB迭代_基线布局.json`
- `docs/audit/dependency-map.md` → `evidence/PCB迭代_布局v2_回读.json`
- `docs/audit/dependency-map.md` → `evidence/PCB迭代_布局v2_DRC.json`
- `docs/audit/dependency-map.md` → `evidence/布局间隙检查_布局v2.json`
- `docs/audit/dependency-map.md` → `evidence/PCB迭代_最终状态_DRC.json`
- `docs/audit/dependency-map.md` → `evidence/project_identity.json`
- `docs/audit/dependency-map.md` → `evidence/网络表.json`
- `docs/audit/dependency-map.md` → `evidence/引脚几何.json`
- `docs/audit/dependency-map.md` → `evidence/原理图阶段验收.json`
- `docs/audit/dependency-map.md` → `evidence/tmp/draw_sch_frames.js`
- `docs/audit/dependency-map.md` → `evidence/tmp/fix_usb1_pos.js`
- `docs/audit/dependency-map.md` → `evidence/tmp/rebuild_screws_final.js`
- `docs/audit/dependency-map.md` → `evidence/PCB最终验收.json`
- `docs/audit/dependency-map.md` → `evidence/PCB网表修复记录.json`
- `docs/audit/dependency-map.md` → `evidence/PCB状态备份_导入变更前.json`
- `docs/audit/dependency-map.md` → `evidence/tmp/netfix_apply.js`
- `docs/audit/dependency-map.md` → `evidence/DRC残留处置记录.md`
- `docs/audit/dependency-map.md` → `evidence/PCB最终验收.json`
- `docs/audit/dependency-map.md` → `evidence/E_分步制作全过程.gif`
- `docs/audit/dependency-map.md` → `evidence/gif_frames/manifest.json`
- `docs/audit/dependency-map.md` → `evidence/stage3/record_e_pcb_process.py`
- `docs/audit/dependency-map.md` → `evidence/stage3/e_process_final_verify.json`
- `docs/audit/dependency-map.md` → `evidence/schematic.png`
- `docs/audit/dependency-map.md` → `evidence/pcb.png`
- `docs/audit/dependency-map.md` → `evidence/schematic.json`
- `docs/audit/dependency-map.md` → `evidence/pcb.json`
- `docs/audit/dependency-map.md` → `evidence/diff.json`
- `docs/audit/dependency-map.md` → `evidence/rules.json`
- `docs/audit/dependency-map.md` → `evidence/nets.csv`
- `docs/audit/dependency-map.md` → `evidence/reopened.json`
- `docs/audit/dependency-map.md` → `evidence/workbuddy.json`
- `docs/audit/dependency-map.md` → `evidence/geometry.json`
- `docs/audit/dependency-map.md` → `evidence/signal-review.json`
- `docs/audit/dependency-map.md` → `evidence/stage-final-result.json`
- `docs/audit/dependency-map.md` → `evidence/板框修复_PCB_2D预览.png`
- `docs/audit/dependency-map.md` → `evidence/重做_立创C编号选型.json`
- `docs/audit/dependency-map.md` → `evidence/板框修复_最终证据.json`
- `docs/audit/dependency-map.md` → `evidence/板框修复_PCB_DRC.json`
- `docs/audit/dependency-map.md` → `evidence/重做_立创C编号选型.json`
- `docs/audit/dependency-map.md` → `evidence/重做_原理图网表_JLCEDA.json`
- `docs/audit/dependency-map.md` → `evidence/重做_PCB_DRC.json`
- `docs/audit/dependency-map.md` → `evidence/重做_最终证据.json`
- `docs/audit/dependency-map.md` → `evidence/PCB最终_DRC0_布线证据.json`
- `docs/audit/dependency-map.md` → `evidence/pcb_inventory.json`
- `docs/audit/dependency-map.md` → `evidence/布局间隙检查_布局v2.json`
- `docs/audit/dependency-map.md` → `evidence/PCB迭代_布局v2_回读.json`
- `docs/audit/dependency-map.md` → `evidence/PCB迭代_最终状态_DRC.json`
- `docs/audit/dependency-map.md` → `evidence/PCB迭代_最终状态_DRC.json`
- `docs/audit/dependency-map.md` → `evidence/PCB迭代_基线布局.json`
- `docs/audit/dependency-map.md` → `evidence/PCB_DRC_当前未收敛.json`
- `docs/audit/dependency-map.md` → `evidence/PCB迭代_布局v2_回读.json`
- `docs/audit/dependency-map.md` → `evidence/PCB迭代_布局v2_DRC.json`
- `docs/audit/dependency-map.md` → `evidence/布局间隙检查_布局v2.json`
- `docs/audit/dependency-map.md` → `evidence/PCB迭代_最终状态_DRC.json`
- `docs/audit/dependency-map.md` → `evidence/原理图DRC.json`
- `docs/audit/dependency-map.md` → `evidence/PCB最终_DRC0_布线证据.json`
- `docs/audit/dependency-map.md` → `evidence/schematic.png`
- `docs/audit/dependency-map.md` → `evidence/pcb.png`
- `docs/audit/dependency-map.md` → `evidence/schematic.json`
- `docs/audit/dependency-map.md` → `evidence/pcb.json`
- `docs/audit/dependency-map.md` → `evidence/diff.json`
- `docs/audit/dependency-map.md` → `evidence/rules.json`
- `docs/audit/dependency-map.md` → `evidence/nets.csv`
- `docs/audit/dependency-map.md` → `evidence/reopened.json`
- `docs/audit/dependency-map.md` → `evidence/workbuddy.json`
- `docs/audit/dependency-map.md` → `evidence/geometry.json`
- `docs/audit/dependency-map.md` → `evidence/signal-review.json`
- `docs/audit/dependency-map.md` → `evidence/stage-final-result.json`
- `docs/audit/dependency-map.md` → `evidence/width.json`
- `docs/audit/dependency-map.md` → `evidence/原理图网表_JLCEDA.json`
- `docs/audit/dependency-map.md` → `evidence/electrical.json`
- `docs/audit/dependency-map.md` → `evidence/electrical-cli.json`
- `docs/audit/dependency-map.md` → `evidence/electrical-gate.json`
- `docs/audit/dependency-map.md` → `evidence/stage-final.json`
- `docs/audit/dependency-map.md` → `evidence/schematic.png`
- `docs/audit/dependency-map.md` → `evidence/pcb.png`
- `docs/audit/dependency-map.md` → `evidence/comparison.json`
