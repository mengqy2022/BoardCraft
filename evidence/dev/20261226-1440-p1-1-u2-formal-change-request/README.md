# U2 正式变更说明（草案）

主文档：[U2_FORMAL_CHANGE_REQUEST.md](U2_FORMAL_CHANGE_REQUEST.md)（变更单号 `CR-P1-1-U2-20261226`）。

## 性质

- **方案 A 已签批并执行生效**（2026-12-26 15:03，见主文档第 9 节生效记录）。仅对齐 U2 判据文本至现行 `0.60 mm 钻刀 / 0.60 mm 刀程（PTH 有铜槽 0.60×1.20 mm）`，并补充 `remaining` 说明；不构造 attestation、不放宽门禁、不代签。
- U2 仍 `blocked`，`WAIVED_BY_USER` 继续生效，生产 HOLD、`--require-ready` 退出 2 均不变。方案 B（风险接受）未选择、未执行。

## 生效验证与登记

1. `check_preflight_closure.py` OK；刷新 `evidence_pack_manifest.py` 并复验 `verify_evidence_pack.py`（474/474 SHA 零漂移）。
2. `p1_readiness.py --self-test` 11/11；全量离线回归 `48/48 PASS`。
3. 生效契约 SHA-256 `b9e1402c6295b564fc2a389de1b5d6e4ffecad3484342f81b58846467bbc4905`（改前 `7725b866…`），已登记于 HANDOFF 与当日日志。

## 当前状态（本目录落盘后未变）

`7 closed / 1 partial / 8 blocked`（U2 之外 8 项非 closed）、`production_release=false`、`hardware_tested=false`、不排名、分差 null、`ABC_NOT_ADMITTED` 10 项阻断、`dev=READY_FOR_OFFLINE_DEVELOPMENT | release=BLOCKED`。
