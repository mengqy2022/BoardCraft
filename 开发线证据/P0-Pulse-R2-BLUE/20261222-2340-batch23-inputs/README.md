# 批次 2 / 3 外部输入补齐（③ ④ ⑤，未伪造关闭）

**结论**：`EXECUTED_NO_FABRICATED_CLOSURE`。三份可直接发出的正式请求作业单 + 槽位 manifest + 回填脚本就绪；`apply_batch23.py` dry-run 三个槽位 `can_close=false`，契约 SHA `bb922d51…` 未变，6/6 反例探针通过。

## 覆盖了什么

| 输入 | 责任方 | 目标判据 | 作业单 |
|---|---|---|---|
| ③ | 贴片厂 / 钢网厂 | `L2`（并支撑 U4b/S2） | `requests/B2_3_stencil_assembly.md` |
| ④ | 样件装配 / 结构 | `U3` `U4b` `S2` | `requests/B2_4_sample_mechanical.md` |
| ⑤ | 样机实测 | `L3` `C1c` `C1d` | `requests/B3_5_prototype_measurement.md` |

批次 1 已覆盖 ①（U1）、②（U2）、⑥（C1b 官方逐点曲线）；本轮补齐后，契约 `external_inputs_required` 的 6 类责任方全部有可直接发出的作业单与收件槽位。槽位在 `../20261222-2240-batch1-external-inputs/inbox/3|4|5/`，各含 `attestation.template.json`；填写规范见 `inbox/ATTESTATION_GUIDE.md`。

## 产物与复放

- `batch23_inputs_manifest.json`：3 个 inputs，逐条登记 owner / request_doc / target_criteria / evidence_type / attestation_required / required_fields / inbox_path / current_gap / can_close_now；`binding.closure_contract.sha256` 绑定当前契约。
- `apply_batch23.py`：**复用** `apply_batch1.validate_inbox`（同一份真实校验器，不重写），dry-run 默认；`--apply` 校验原件 SHA 与 attestation 后回填判据、重放 `check_preflight_closure.py`，门禁失败恢复契约原字节。不碰 `preflight.json`、`effective_uf` 与生产状态。
- `probe_negative.py` / `negative_probes.json`：模板占位符、attestation 缺失、SHA 占位、原件 SHA 不符均被拒，完整填写被接受，dry-run 不关闭任何槽位且契约 SHA 不变。
- `batch23_result.json`：dry-run 机器结果。

```bash
"D:/software/FreeCAD 1.1/bin/python.exe" -B runs/P0-Pulse-R2-BLUE/20261222-2340-batch23-inputs/apply_batch23.py
"D:/software/FreeCAD 1.1/bin/python.exe" -B runs/P0-Pulse-R2-BLUE/20261222-2340-batch23-inputs/probe_negative.py
```

## 边界

责任方原件未到位，**不得**代签 attestation、不得用 OCR/器件页/设计复算/族级典型曲线冒充书面确认或实测；`blocked` 不得带 attestation。全部 16 项 closed 前 `--require-ready` 必须退出 2、`production_release`/`hardware_tested` 为 false。四组实质关闭、共同制造条件、组织意义独立复核、P1-2/P1-3 仍未解除；生产 HOLD、不排名、分差 null。
