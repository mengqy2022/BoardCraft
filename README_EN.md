# BoardCraft  ·  Contest edition

Start with [Pulse R1](examples/F_Pulse/README.md), an original two-layer STM32 temperature board. Extract the repository and open [review/index.html](review/index.html) locally for the interactive review. Run `python tools/project_gate.py --recompute` with Pillow and Shapely 2.x to replay the design evidence. The firmware was cross-compiled. Physical operation and production readiness remain unverified.

[简体中文](README.md) · [51-second Pulse walkthrough](assets/pulse-review.mp4) · [55-second fault demo](assets/boardcraft-contest.mp4) · [Review guide](docs/评审指南.md) · [Snapshots](repro_codex/README.md)

**Fabrication on hold.** The [CLI recheck](examples/F_Pulse/evidence/live-cli.json) matched all 140 logical pins with no schematic or PCB DRC findings and no unrouted connections. The [drawing checks](examples/F_Pulse/PREFLIGHT.md) flag four open groups covering USB-C, RGB, buttons and regulator capacitors. Run `python tools/pulse_preflight.py --check` to verify the comparison. With JLCEDA Pro CLI installed, `python tools/live_pulse.py` rebuilds copper and runs DRC on a temporary copy.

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

![B schematic and board replay](examples/B_STM32_MinSys/repro_codex/B_ALL.gif)

<details>
<summary>A · LED</summary>

[Source and evidence](examples/A_Button_LED/repro_codex/README.md)

![A · LED](examples/A_Button_LED/repro_codex/A_ALL.gif)

</details>

<details>
<summary>C · GD32E230</summary>

[Source and evidence](examples/C_GD32_4Layer/repro_codex/README.md)

![C · GD32E230](examples/C_GD32_4Layer/repro_codex/C_ALL.gif)

</details>

<details>
<summary>D · 0–20 mA · 禁止上电 / Do not power</summary>

[Source and evidence](examples/D_0_20mA/repro_codex/README.md)

![D · 0–20 mA · 禁止上电 / Do not power](examples/D_0_20mA/repro_codex/D_ALL.gif)

</details>

<details>
<summary>D · U6 GND</summary>

[Source and evidence](examples/D_0_20mA/repro_codex/U6_GND/README.md)

![D · U6 GND](examples/D_0_20mA/repro_codex/U6_GND/D_ALL.gif)

</details>

<details>
<summary>E · STM32G474</summary>

[Source and evidence](examples/E_STM32G474RET6/repro_codex/README.md)

![E · STM32G474](examples/E_STM32G474RET6/repro_codex/E_ALL.gif)

</details>

## Installation & usage

Install the repository as `~/.codex/skills/boardcraft-contest` or `~/.workbuddy/skills/boardcraft-contest`. Keep the separate global skill in its own directory. The contest skill uses the native `lceda-pro` CLI for editing and live DRC. The saved examples used JLCEDA Pro 4.1.128.

Use `python tools/contest_audit.py pins netlist.json inventory.json` before layout and `python tools/contest_audit.py review <case-folder> --gif` after reopening. Omit `--gif` when no recording was requested. See the [input formats](tools/README.md) and [saved results](evidence/contest-audit/README.md). Offline checks never start EDA.

## Offline tests

Run from the repository root with Python 3.10 or later. Pillow enables GIF decoding.

```bash
python -m pip install Pillow
python -m unittest discover -s tests -p "test_*.py"
```

| # | Case | Command | Expected |
|---|---|---|---|
| 1 | Rule auto-routing | `python tests/test_route_rules.py` | 10 cases OK, exit code 0 |
| 2 | PCB stage-gate check | `python tests/test_pcb_stage.py` | 1 case OK, exit code 0; correctly fails when evidence is missing |
| 3 | Schematic DRC evidence | `python tests/test_schematic_drc_evidence.py` | Parses `SCHEMATIC_REVIEW.md`: 0 errors / 0 shorts / 11 warnings, 15 key net names present |
| 4 | Drawing checks | `python tests/test_design_capabilities.py` | 19 cases including assembly clearance and capture manifests |
| 5 | Contest regression | `python tests/test_contest_audit.py` | 16 cases covering pin roles, stale rules, native readback and animation evidence |

Cases 1–2 reuse the upstream tests with a locally extended rule selector. Cases 3–5 are contest contributions. Passing tests demonstrate tool behavior. Engineering acceptance remains a separate decision.

## Project history and attribution

This independent contest skill began on 2026-12-11. [Provenance](provenance.json) identifies the author's earlier method library, the December 8 and 10 materials and the contest additions. See the [actual commits](https://github.com/mengqy2022/BoardCraft/commits/main/), [change log](CHANGELOG.md), [earlier case studies](examples/README.md), [six-snapshot comparison](repro_codex/README.md) and [next steps](docs/ROADMAP.md).

The new snapshots reuse prior work to varying degrees. C reuses much of the original board, D keeps substantial existing routing, and E differs in topology between revisions. The comparison does not rank model efficiency.

Original documentation and helper code use [CC BY-SA 4.0](LICENSE.txt). See [third-party sources and terms](docs/SOURCES.md), including [GPL 3.0](LICENSES/GPL-3.0.txt) for C. Redistribution terms for the original D and E exercise materials have not been independently verified. The organizers determine eligibility.
