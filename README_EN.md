# BoardCraft  ·  Contest edition

`boardcraft-contest v1.0.0`　·　AI Agent track　·　#嘉立创EDA AI生态热身赛

[![BoardCraft offline evidence](https://github.com/mengqy2022/BoardCraft/actions/workflows/contest-review.yml/badge.svg)](https://github.com/mengqy2022/BoardCraft/actions/workflows/contest-review.yml)

▶ 3m44s software intro（本地归档：assets/boardcraft-software-intro.mp4） · [Open the editable projects](review/projects.html) · [Replay the A/B experiment](review/transfer.html) · [CLI evidence](evidence/transfer-width.json)

## Quick start for code

`tools/boardcraft.py` is the unified entry point: `check` verifies offline rule mapping, `live` serially orchestrates live rules, quality, electrical review, packaging and fault-lab replay. See [tools/README.md](tools/README.md) for a grouped command index.

```sh
python -m pip install Pillow "shapely>=2,<3" scipy
python tools/boardcraft.py doctor                    # offline dependencies and native CLI discovery
python tools/boardcraft.py check --coverage          # 86 mapped rules, 9 mechanical checkers
python -m unittest discover -s tests -p "test_*.py"  # 298 offline tests
```

With the native `lceda-pro` CLI installed: `python tools/boardcraft.py live --project <board.eprj3> --out ../live-out --evaluate` (`--out` must be a new directory outside the project). The CLI is resolved via `--cli`, `LCEDA_PRO_CLI`, `PATH` (`lceda-pro` / `easyeda-pro`), then common install locations; offline reproduction and CI need no EDA installation. Every report keeps `production_release: false`.

Extract the entire archive. In JLCEDA Pro, open the local `.eprj3` file with its sibling `sch` and `pcb` directories intact. Start with Pulse R2. Run `python tools/package_pulse.py --native ../Native.zip` to export five projects, or use `--transfer` for the full A/B and Pulse review. All five extracted projects opened in Pro 4.1.128. PCB DRC errors and ratlines were zero. A has one schematic warning. Both versions of B have four each. Fabrication remains on hold.

## PCB layout and routing assessment

[Open the interactive report](review/quality.html) · [Scoring criteria and limits](docs/PCB质量评估.md) · [Evidence](evidence/quality.json)

Explore eight dimensions and 29 checks, highlight individual nets and replay the 8 mil power trace experiment. A's native DRC reported zero errors while B's reported five. Both triggered the project width veto. The report separates verified points from unknowns and withholds rankings when design constraints or evidence differ.

[![BoardCraft quality review](review/quality.gif)](review/quality.html)

Run `python tools/quality.py --check` to replay archived evidence. Use `python tools/quality.py path/to/board.eprj3 --live --out ../quality-report` to inspect a supported project in an isolated CLI copy.

## What does a clean DRC miss?

[Compare five native projects](review/electrical-suite.html) · [Inputs and engineering limits](docs/跨工程电气评审.md) · [Archived CLI checks](evidence/electrical-suite-cli.json)

Switch between the original B and B R2 to see which capacitor serves VBAT. Both revisions have a mesh-sensitive return near U1.35. The report flags it for review. It also distinguishes the AP2112 on Pulse from the AMS1117 on B and skips the crystal calculation when HSE is unconnected.

[![Capacitors, HSE, thermal estimates and return paths](review/electrical-suite.gif)](review/electrical-suite.html)

Run `python tools/electrical.py --check` to replay all five reports. Use `python tools/electrical.py path/to/board.eprj3 --out ../new-report` for a single-board, single-sheet project. Add `--live` to recheck a compatible Main/P1 and PCB1 project through the professional CLI. Use `--live --plane` for a DC sheet estimate based on its bottom Gerber. All reports remain on hold for fabrication.

[Try the B R2 electrical review](review/b-electrical.html) · Models and references（本地归档：examples/B_STM32_R2/ELECTRICAL.md）

Compare 27 regulator scenarios, 24 crystal load combinations and eight positive supply paths from the native PCB. At 5 V, 500 mA and 25 °C ambient, the datasheet thermal model estimates 137 °C junction temperature. Actual current and thermal resistance remain unverified. Run `python tools/b_electrical.py --check` offline. The production gate still returns 2.

[Compare the three PCB snapshots](review/b-revision.html) · B R2 evidence and native design（本地归档：examples/B_STM32_R2/README.md）

The B trial passed PCB DRC but four of eight selected capacitor lands had alternate copper paths. B R2 routes the supply through all eight lands and restores bottom ground coverage under both oscillator traces. The revised board adds four capacitors and five vias over the original. Oscillator startup, effective capacitance and power integrity still need independent checks. Replay the archived geometry with `python tools/b_revision.py --check`. With JLCEDA Pro CLI installed, `python tools/handoff.py ../Boards.zip` creates a verified archive and a matching JSON after reopening all five designs.

The [cross-board comparison](docs/跨板验证.md) explains why the same 8 mil power trace passed the 5 mil default on A and triggered five track errors on B. The project power rule rejected both. Run `python tools/transfer.py --check` to verify the saved observations offline.

[Try the fault lab](review/lab.html) · 42-second walkthrough（本地归档：assets/pulse-lab.mp4） · [Checks and limitations](docs/故障实验室.md)

Open `review/lab.html` after extraction. Select a fault, click **注入故障** to inject it and **恢复原值** to restore the baseline. Six exercises cover a wrong supply connection, displaced decoupler, touching pads, USB footprint regression, missing local return via and undersized power traces. The browser checks local measurements against Python results. Run `python tools/pulse_lab.py --check` to verify all 18 inputs against the archived designs. No EDA files are edited or live DRC triggered by these exercises.

Start with Pulse R2（本地归档：examples/F_Pulse_R2/README.md）, an original two-layer STM32 temperature board. Extract the repository and open [review/index.html](review/index.html) locally. Click **对比 ↔** to compare USB1, LED1, SW1 and SW2 at the same scale. The dashed outlines show nominal pad dimensions from the manufacturers’ drawings.

[简体中文](README.md) · 56-second R2 walkthrough（本地归档：assets/pulse-r2.mp4） · R1 baseline（本地归档：examples/F_Pulse/README.md） · 55-second fault demo（本地归档：assets/boardcraft-contest.mp4） · [Review guide](docs/评审指南.md)

[![Compare the two USB footprints](review/revisions.png)](assets/pulse-r2.mp4)

**Design-side checks complete.** The [CLI recheck](examples/F_Pulse_R2/evidence/live-cli.json) matched all 140 logical pins with no schematic or PCB DRC findings and no unrouted connections. All 24 targeted pads now match the [drawing profiles](docs/封装图纸核对.md). The other 32 parts are outside that comparison. This software provides drawing and static design checks only; it does not include pre-fabrication physical tests, supplier confirmations, or prototype measurements.

```sh
python -m pip install Pillow "shapely>=2,<3" scipy
python tools/project_gate.py examples/F_Pulse_R2 --recompute
python tools/pulse_preflight.py --r2 --check
python tools/build_review.py --check
```

With JLCEDA Pro CLI installed, `python tools/live_pulse.py --r2` rebuilds copper and runs DRC on a temporary copy. See the procurement list（本地归档：examples/F_Pulse_R2/purchase.csv） for the four custom footprint assignments.

!Pulse R2 schematic and PCB replay（本地归档：examples/F_Pulse_R2/F_ALL.gif）

**Can the schematic and the PCB agree on the wrong connection?** In example D, all 228 connected pins match and the saved PCB DRC reports zero errors. Comparing symbol pin functions with supply classifications catches VSS/VSSA on +3V3. The corrected copy preserves a separate reference for testing.

> **Do not fabricate or power the original D reproduction.** All six snapshots still have open engineering reviews. This is a learning and verification project.

## Run the demo

Download the [full ZIP](https://github.com/mengqy2022/BoardCraft/archive/refs/heads/main.zip), extract it and run these commands from its root using Python 3.10+.

```sh
python -m pip install Pillow
python tools/judge_demo.py
```

Exit 0 confirms that the saved findings, including the negative case, were reproduced. The underlying engineering audit `python tools/contest_audit.py examples` intentionally returns 1. This offline demo uses archived CLI evidence, without running a new EDA DRC.

[![Contest video](assets/contest-cover.jpg)](https://raw.githubusercontent.com/mengqy2022/BoardCraft/main/assets/boardcraft-contest.mp4)

### STM32F103 example

!B schematic and board replay（本地归档：examples/B_STM32_MinSys/repro_codex/B_ALL.gif）

<details>
<summary>A · LED</summary>

Source and evidence（本地归档：examples/A_Button_LED/repro_codex/README.md）

!A · LED（本地归档：examples/A_Button_LED/repro_codex/A_ALL.gif）

</details>

<details>
<summary>C · GD32E230</summary>

Source and evidence（本地归档：examples/C_GD32_4Layer/repro_codex/README.md）

!C · GD32E230（本地归档：examples/C_GD32_4Layer/repro_codex/C_ALL.gif）

</details>

<details>
<summary>D · 0–20 mA · 禁止上电 / Do not power</summary>

Source and evidence（本地归档：examples/D_0_20mA/repro_codex/README.md）

!D · 0–20 mA · 禁止上电 / Do not power（本地归档：examples/D_0_20mA/repro_codex/D_ALL.gif）

</details>

<details>
<summary>D · U6 GND</summary>

Source and evidence（本地归档：examples/D_0_20mA/repro_codex/U6_GND/README.md）

!D · U6 GND（本地归档：examples/D_0_20mA/repro_codex/U6_GND/D_ALL.gif）

</details>

<details>
<summary>E · STM32G474</summary>

Source and evidence（本地归档：examples/E_STM32G474RET6/repro_codex/README.md）

!E · STM32G474（本地归档：examples/E_STM32G474RET6/repro_codex/E_ALL.gif）

</details>

## Installation & usage

Install the repository as `~/.codex/skills/boardcraft-contest` or `~/.workbuddy/skills/boardcraft-contest`. Keep the separate global skill in its own directory. The contest skill uses the native `lceda-pro` CLI for editing and live DRC. The saved examples used JLCEDA Pro 4.1.128.

Use `python tools/contest_audit.py pins netlist.json inventory.json` before layout and `python tools/contest_audit.py review <case-folder> --gif` after reopening. Omit `--gif` when no recording was requested. See the [input formats](tools/README.md) and [saved results](evidence/contest-audit/README.md). Offline checks never start EDA.

## Offline tests

Run from the repository root with Python 3.10 or later. The full suite contains 298 tests. Geometry and DC sheet replay use Shapely 2.x and SciPy; `python tools/boardcraft.py check --coverage` verifies the rule map (86 rules, 9 mechanical checkers).

```bash
python -m pip install Pillow "shapely>=2,<3" scipy
python -m unittest discover -s tests -p "test_*.py"
```

| # | Case | Command | Expected |
|---|---|---|---|
| 1 | Rule auto-routing | `python tests/test_route_rules.py` | 10 cases OK, exit code 0 |
| 2 | PCB stage-gate check | `python tests/test_pcb_stage.py` | 1 case OK, exit code 0; correctly fails when evidence is missing |
| 3 | Schematic DRC evidence | `python tests/test_schematic_drc_evidence.py` | Parses `SCHEMATIC_REVIEW.md`: 0 errors / 0 shorts / 11 warnings, 15 key net names present |
| 4 | Drawing checks | `python tests/test_design_capabilities.py` | 19 cases including assembly clearance and capture manifests |
| 5 | Contest regression | `python tests/test_contest_audit.py` | 17 cases covering pin roles, stale rules, native readback and animation evidence |
| 6 | Pulse project checks | `python tests/test_project_gate.py` | 11 cases for parts, stale evidence and CLI cleanup |
| 7 | Pulse R2 revision | `python tests/test_pulse_r2.py` | 10 cases for slots, pin numbers, purchasing and revision identity |
| 8 | Interactive fault lab | `python tests/test_pulse_lab.py` | 8 cases covering injection, recovery, boundary conditions and evidence drift |
| 9 | Cross-board evidence | `python tests/test_transfer.py` | 12 cases covering power width, connectivity and export |
| 10 | STM32 B R2 | `python tests/test_b_revision.py` | 12 cases covering supply paths, crystal reference, BOM and delivery failures |
| 11 | B R2 electrical review | `python tests/test_b_electrical.py` | 15 cases for HSE, LDO, copper losses, shared sections and archive checks |
| 12 | Cross-project electrical review | `python tests/test_electrical.py` | 25 cases for renamed devices, topology, slot handling, evidence and output integrity |
| 13 | PCB quality | `python tests/test_quality.py` | 25 cases covering vetoes, geometry, mesh shifts and comparability |
| 14 | F1–F5 and archived replay (10 new modules) | `python -m unittest discover -s tests -p "test_*.py"` | 124 cases: F1 driver 16 / CLI 7, F2 gate 7, F3 discovery 9, F4 rule map 14, F5 live 13, V09 review 3, P0.3 gates 43, blue routing 12 |

Cases 1–2 reuse the upstream tests with a locally extended rule selector. Cases 3–14 are contest contributions (298 tests in total). Passing tests demonstrate tool behavior. Engineering acceptance remains a separate decision.

## Project history and attribution

This independent contest skill began on 2026-12-11. [Provenance](provenance.json) identifies the author's earlier method library, the December 8 and 10 materials and the contest additions. See the [actual commits](https://github.com/mengqy2022/BoardCraft/commits/main/), [change log](CHANGELOG.md), [earlier case studies](examples/README.md), six-snapshot comparison（本地归档：repro_codex/README.md） and [next steps](docs/ROADMAP.md).

The new snapshots reuse prior work to varying degrees. C reuses much of the original board, D keeps substantial existing routing, and E differs in topology between revisions. The comparison does not rank model efficiency.

Original documentation and helper code use [CC BY-SA 4.0](LICENSE.txt). Because this repository mixes original and third-party material, GitHub license detection may report `NOASSERTION`; the directory-level terms below and [third-party sources and terms](docs/SOURCES.md) are authoritative.

- `examples/C_GD32_4Layer/repro_codex/BoardCraft_C_Codex/` (the two-layer copy retaining upstream geometry) is provided under upstream GPL 3.0（本地归档：LICENSES/GPL-3.0.txt）; other original C documentation remains CC BY-SA 4.0.
- JLCEDA library objects, footprints, vendor specifications and external tools remain under their respective rights holders' terms; bundling them in reproduction projects grants no new license.
- Original D/E exercise packages, original exam projects, vendor PDFs and user attachments are not distributed here, and no independent redistribution authorization has been verified.
- `examples/F_Pulse/Pulse_R1_Review.zip` and `examples/F_Pulse_R2/Pulse_R2_Review.zip` are historical review archives only — not software deliverables or manufacturing release evidence.

This software provides PCB drawing and static design checks only; it does not carry pre-production physical testing, fab written originals, stencil or sample-measurement gates. The organizers determine contest eligibility.
