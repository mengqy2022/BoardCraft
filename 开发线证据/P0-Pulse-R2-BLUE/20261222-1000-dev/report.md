# P0.3-Pulse-R2-BLUE · 反例验证报告

状态：ready_for_review｜生产：HOLD｜CLI live：BLOCKED

## 十项任务

- 01_first_pass_binding：PASS: bound schema p03-first-pass-v1 (project/PCB UUID, SHA-256, CLI version, stage, utc)
- 02_teardrop_first_pass：PASS: A-for-B / failed envelope / missing drc / unfinished rat / real DRC all rejected; clean bound record adds 5 BLUE teardrops
- 03_gerber_features：PASS: per-via centre+diameter, drill holes, pad flashes, real track segments+width, copper region pairing; four counterexamples rejected
- 04_cli_envelope：PASS: empty value / missing+non-int counters / inner failure / input mismatch / nonzero exit rejected; legal Electron banner readable
- 05_status_semantics：PASS: PASS=complete+clean, FAIL=real violation, BLOCKED=missing/identity/env; unknown=null
- 06_negative_regression：PASS: 21 new tests, full suite 209 tests green
- 07_historical_layout：PASS: 36 components / 143 PAD_NET / 60 LAYER / 112 ATTR / 18 RULE; layout.epcb2 sha256 54f147d8… matches stage-layout.json
- 08_single_decision_source：PASS: this decision object drives JSON/HTML/MD; ranking_blockers non-empty, score delta null, no ranking
- 09_blue_return：PASS: five supply-pin DC meshes stable on 6/4 mil grid; not a substitute for BLUE signal return or EMC; near-end return still pending
- 10_full_replay：BLOCKED: real A/B EDA terminal check not re-run this host; prior evidence retained offline

## 阻断

- 专业版证据不一致
- 制造条件未确认
- 当前宿主 CLI live 被安全策略阻断（WMIC.exe 黑名单），未取得本轮真实 EDA 终检

评分分差：null（未确认共同制造条件，禁止排名）。
