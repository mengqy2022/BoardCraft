<div align="center">

# BoardCraft — Rule-Driven AI Hardware Design

[简体中文](README.md) · **English**

![license](https://img.shields.io/badge/license-CC%20BY--SA%204.0-blue.svg)
![status](https://img.shields.io/badge/status-in%20development-orange.svg)
![contest](https://img.shields.io/badge/contest-JLCEDA%20AI%20Ecosystem%20Heat-up-red.svg)
![commits](https://img.shields.io/badge/commits-30%2B-brightgreen.svg)
![eda](https://img.shields.io/badge/EDA-JLCEDA%20Pro%20v4.1.128-blueviolet.svg)

> Hardware engineering rules, captured as a routable and verifiable knowledge base — so an AI driving JLCEDA through its CLI follows the rules automatically, leaving a requirement → evidence → acceptance trail for every step.

</div>

> Contest entry｜Track: AI Agent Track (Agent / Skill / Workflow)
> Official topic: `#嘉立创EDA AI生态热身赛`
> **Project start: 2026-12-11** (= registration submission date = repository creation date); all project-level dates are counted from this day.
> Registration name: **BoardCraft**｜Standalone skill ID: `boardcraft-contest` (same project; see `报名立项文案.md` §2)
> **Official contest window**: registration and submission from 2026-12-03 to 2027-02-12 (external fact, independent of project dates); registration status **under organizer review**; **development ongoing since 2026-12-11**.
> Entry point `SKILL.md`; compliance notes in `参赛标的与合规声明.md`; provenance in `provenance.json`; development continuity in `赛事开发时间线.md`.

*Chinese-language documents (compliance, acceptance table, timeline, registration) are the authoritative originals; this English README is a readable translation. Where wording differs, the Chinese version prevails.*

## Table of contents

- [What it solves](#what-it-solves)
- [Project at a glance](#project-at-a-glance)
- [Installation & usage](#installation--usage)
- [Test cases (4)](#test-cases-4)
- [Prompt library & drawing-capability tools](#prompt-library--drawing-capability-tools)
- [Full-process GIFs (preview inline)](#full-process-gifs-preview-inline)
- [Reference build: STM32F103C8T6 minimum system](#reference-build-stm32f103c8t6-minimum-system)
- [Repository layout](#repository-layout)
- [License & provenance](#license--provenance)
- [Contest info & current status](#contest-info--current-status)

BoardCraft is an Agent Skill for embedded schematic / PCB design. It turns hardware engineering rules into a routable, verifiable knowledge base, so that when the AI draws through the JLCEDA CLI it follows those rules automatically and records a requirement → evidence → acceptance trail step by step.

**Primary contest artifact**: a real STM32F103C8T6 minimum-system project (5V / SWD / USB / UART, 5 functional zones, 15 key net names, DRC 0 errors), a "bare CLI vs. rule-driven" comparison method, and a runnable verification suite. This artifact was brought into project scope on 2026-12-11; **its original creation dates (2026-12-08 / 12-10) are preserved unchanged**. The rule library itself is disclosed as an upstream methodological dependency, not submitted as an existing project.

**BoardCraft does not modify JLCEDA itself**: it is not an EDA plugin and never appears in an EDA menu. It works at the Agent layer, drives EDA via the CLI, and stores rules and evidence in workspace files.

## What it solves

Drawing with raw CLI commands guarantees only "connected", not "well designed": scattered parts, crossing wires, overlapping net labels, missing power pins. BoardCraft adds the rule layer:

- Layout rules (SCH-23–27): functional zoning, alignment and clearance, no occlusion, single label per continuous net;
- Connectivity rules (HW-01–07 / SCH-28–34): power tree, all power pins, consistent net names, DRC gates;
- Acceptance rules (PCB-V07/V08/V09 etc.): rule gates and EDA DRC evidenced separately.

## Project at a glance

### Development activity (real git commits)

Commits per day since project start (2026-12-11), counted from `git log`. Reproduce with `python tools/generate_readme_charts.py`.

![Development activity](assets/commit-activity.svg)

### Acceptance overview (G-00 – G-19)

Of 20 acceptance items, 19 are **passed / completed**; the 20th, G-19 (example E exam reproduction), is **implemented with explicitly listed open items** (uncleared DRC / warnings in `目标验收表.md`). Arrows group representative deliverables by phase. Full per-item conclusions are in [`目标验收表.md`](目标验收表.md) (Chinese).

```mermaid
flowchart LR
    subgraph A["Compliance · G-00~G-02, G-07~G-12"]
        direction TB
        A1["G-00 contest-eligible new project"]:::pass
        A2["G-01 reproducible public repo"]:::pass
        A3["G-07/G-08 demo + official topic"]:::pass
        A4["G-09~G-12 license/form/EDA/date"]:::pass
    end
    subgraph B["Capability & tools · G-02~G-04, G-13"]
        direction TB
        B1["G-02 3 runnable test cases"]:::pass
        B2["G-03/G-04 routing & PCB gates"]:::pass
        B3["G-13 prompt library + 5 capabilities"]:::pass
    end
    subgraph C["Artifacts & delivery · G-05~G-06, G-14~G-19"]
        direction TB
        C1["G-05/G-06 schematic evidence & DRC"]:::pass
        C2["G-14 example A full-process GIF"]:::pass
        C3["G-15/G-16 example B sch & PCB"]:::pass
        C4["G-17 example C 4-layer comparison"]:::pass
        C5["G-18 example D 32-frame rebuild"]:::pass
        C6["G-19 example E exam rebuild + CERT rules"]:::pass
    end
    A --> B --> C
    classDef pass fill:#1a7f37,stroke:#116329,color:#fff,font-size:12px;
```

### Example D PCB DRC convergence (205 → 0)

Real convergence under the full check `check(true, false, true)` (connectivity enabled). The "ratline fix" stage rises from 2 to 4 because filling ratlines exposed additional unconnected items, all resolved in the final step — shown honestly rather than smoothed into a monotonic decline.

![DRC convergence](assets/drc-convergence.svg)

> Chart data is verifiable: activity from `git log`; DRC sequence from [`Example D README §4.1`](examples/D_0_20mA/README.md); acceptance conclusions from [`目标验收表.md`](目标验收表.md).

## Installation & usage

### Environment
- Windows, Python 3.10+ (tested here with 3.13.14);
- JLCEDA Pro desktop client v4.1.70+ (tested here with v4.1.128), with the `easyeda-cli` skill installed;
- An open EDA window (the CLI drives it through a local bridge).

### Install the boardcraft skill
Place the `boardcraft/` skill directory into one of the host Agent's skill folders:
- WorkBuddy: `~/.workbuddy/skills/boardcraft`
- Codex: `~/.codex/skills/boardcraft`

(In this project both are directory junctions to the same entity, located at `E:\Software\WorkBuddy\skills\boardcraft`.)

### Run the test cases

From this directory (`cd contest/BoardCraft`) run:

```bash
python tests/test_route_rules.py
python tests/test_pcb_stage.py
python tests/test_schematic_drc_evidence.py
python -m unittest tests.test_design_capabilities -v
```

Expected results are in [Test cases](#test-cases-4) below and in `目标验收表.md`.

## Test cases (4, all runnable)

| # | Case | Command | Expected |
|---|---|---|---|
| 1 | Rule auto-routing | `python tests/test_route_rules.py` | 10 cases OK, exit code 0 |
| 2 | PCB stage-gate check | `python tests/test_pcb_stage.py` | 1 case OK, exit code 0; correctly fails when evidence is missing |
| 3 | Schematic DRC evidence | `python tests/test_schematic_drc_evidence.py` | Parses `SCHEMATIC_REVIEW.md`: 0 errors / 0 shorts / 11 warnings, 15 key net names present |
| 4 | Drawing-capability self-test | `python -m unittest tests.test_design_capabilities -v` | 14 cases OK: footprint pin mapping / endpoint-corner rules / PCB-V07-V08 evidence / step-capture manifest |

Cases 1–2 reuse tests bundled with boardcraft v3.0.2 (under `<skill>/scripts/`), copied unchanged into this repo; cases 3–4 are added by this project: case 3 checks the real STM32 DRC evidence file, case 4 self-tests the four drawing capabilities of `tools/design_checks.py`. None require EDA to be online.

## Prompt library & drawing-capability tools

- [`examples/`](examples/README.md): **detailed, copy-paste prompts** for five progressive examples + requirement–evidence–acceptance mapping + step-by-step checklists + recording storyboards — A key-controlled LED (basic), B STM32 minimum system (intermediate), C GD32 4-layer comparison (stackup / differential), D 0-20mA current-output board rebuild (exam-board reproduction, 32-frame step GIF), E STM32G474RET6 dev board (junior certification exercise #2 reproduction, 16 functional blocks + rule additions).
- [`tools/`](tools/README.md): four drawing-capability tools — footprint/pin mapping read-back verification, net-name / endpoint / corner rule scripting, PCB-V07/V08 evidence automation, step-capture manifest. These target real weaknesses exposed by existing teaching / practical projects; they only check and record evidence, never modify a project.
- **Full-process GIFs (all five complete)**: A/B/C/D/E each capture every real EDA operation into a frame sequence, replacing the old 8–12 frame "segment replay". A: 10 frames; B: schematic 10 + PCB 5; C: 2/4-layer comparison + 4-layer routing; D: **32 frames** (schematic 14 + PCB placement 9 + PCB routing 9); E: **18 frames** (bare PCB → 8 placement batches → 8 routing batches → copper pours, 1600×1000). Every frame is a real canvas / 2D-preview capture, with unique hashes. See `目标验收表.md` G-14–G-19.

## Full-process GIFs (preview inline)

All five full-process GIFs ship with the repo and preview inline below; every frame is a real EDA canvas / 2D-preview capture, not a static collage.

**Example A · 5V key-controlled LED** (10 frames, PCB DRC 0)

![Example A full process](examples/A_Button_LED/全过程录制.gif)

**Example B · STM32F103C8T6 minimum system**

Schematic full process (10 frames, 15 nets / DRC 0 errors):

![Example B schematic](examples/B_STM32_MinSys/全过程录制.gif)

PCB full process (5 frames, 259 tracks / 36 vias / DRC 0):

![Example B PCB](examples/B_STM32_MinSys/PCB全过程录制.gif)

**Example C · GD32E230 2/4-layer comparison**

2/4-layer comparison:

![Example C 2/4-layer](examples/C_GD32_4Layer/双四层对照.gif)

4-layer routing process:

![Example C 4-layer routing](examples/C_GD32_4Layer/四层布线过程.gif)

**Example D · 0-20mA current-output board rebuild** (32 frames: schematic 14 + PCB placement 9 + PCB routing 9, 1600×1000)

![Example D step-by-step](examples/D_0_20mA/evidence/D_分步绘制全过程.gif)

**Example E · STM32G474RET6 dev board (junior certification exercise #2 reproduction)** (18 frames: bare PCB → 8 placement batches → 8 routing batches → copper pours, 1600×1000)

![Example E step-by-step](examples/E_STM32G474RET6/evidence/E_分步制作全过程.gif)

> Example E is an offline reproduction for learning, not an exam submission (the exam requires the web editor). The schematic uses 16 functional-block frames with Chinese captions ([canvas capture](examples/E_STM32G474RET6/evidence/原理图_16功能模块.png)); rule gaps were closed via `references/cert-exam-rules.md` (CERT-*) and `SKILL.md` updates. PCB ratlines 0; full-scope DRC still has 5 USB mounting-slot clearance items + 1 Import Changes netlist flag, documented in `evidence/DRC残留处置记录.md`.

**Project demo animation** (~15.5 s loop)

![BoardCraft demo](demo.gif)

## Reference build: STM32F103C8T6 minimum system

A real project built in JLCEDA with BoardCraft + CLI. Evidence copies ship with the repo under `evidence/` (viewable after clone; test case 3 also reads these copies):

- `evidence/DESIGN_EVIDENCE.md`: requirement–evidence–acceptance mapping (PWR/CLK/RST/BOOT/DBG/UART/USB/SCH);
- `evidence/SCHEMATIC_REVIEW.md`: two DRC rounds, final 0 errors / 0 shorts / 11 warnings;
- `evidence/schematic_canvas.png`: final 5-zone canvas; `evidence/schematic_before.png`: before comparison;
- `evidence/schematic_cli_raw.png`: bare-CLI drawing (no rules) comparison evidence.

The original project lives in the author's workspace at `projects/STM32F103C8T6_MinSys_R1/`; `evidence/` here is its faithful copy.

Not verified (not claimed as passing): no hardware prototype testing; USB signal integrity, SI/PI and PCB manufacturability rules not run; ONENETNAME warnings not reduced to zero; USB-C CC pull-downs not physically placed.

## Repository layout

```
BoardCraft/                          ← this repo is itself a standalone skill package boardcraft-contest
├── SKILL.md                      skill entry (incremental body, three-part description)
├── README.md                     this file (Chinese)
├── README_EN.md                  English version (interlinked with this file)
├── 目标验收表.md                  requirement–evidence–acceptance table (Chinese)
├── 报名立项文案.md                registration text, finalized 2026-12-11
├── 视频脚本.md                    demo script (GIF / MP4)
├── demo.gif                       demo animation (primary deliverable, looping)
├── demo.mp4                       demo video (alternative, Chinese voiceover)
├── 质检与触发边界.md               skill-forge trace (reuse triage / license / QA)
├── 参赛标的与合规声明.md            rule-02 compliance statement
├── 赛事开发时间线.md               pre-start trace + continuous log + push commands
├── LICENSE.txt                   CC BY-SA 4.0 (upstream license)
├── provenance.json                true provenance: start 2026-12-11, inherited items tagged inherited_on
├── assets/                        charts and upstream template
│   ├── commit-activity.svg         development activity curve (generated)
│   ├── drc-convergence.svg         example D DRC convergence curve (generated)
│   └── DESIGN_EVIDENCE.md         upstream attribution template (verbatim copy)
├── examples/                      five progressive examples: prompts + full evidence (A/B/C/D/E)
├── tools/                         four drawing capabilities + step-capture + chart generator
├── profiles/catalog.json          case 1 dependency: rule routing catalog (upstream copy)
├── references/                    rule references
│   ├── eda-cli-driving.md         added here: CLI canvas-level driving notes
│   ├── evidence-loop.md           added here: requirement–evidence–acceptance loop
│   ├── task-routing-lite.md       added here: lightweight rule routing
│   ├── cert-exam-rules.md         added here: CERT-* exam-reproduction rules
│   ├── task-routing.md            upstream attribution (verbatim + source)
│   ├── schematic-style.md         upstream attribution
│   ├── power-ground.md            upstream attribution
│   ├── verification.md            upstream attribution
│   └── sources.md                 upstream attribution
├── scripts/README.md              scripts directory note (tests live in tests/)
├── evidence/                      STM32 evidence copies (viewable / reproducible after clone)
│   ├── DESIGN_EVIDENCE.md
│   ├── SCHEMATIC_REVIEW.md
│   ├── schematic_canvas.png
│   ├── schematic_before.png
│   └── schematic_cli_raw.png
└── tests/
    ├── test_route_rules.py         case 1: bundled with boardcraft (upstream dependency)
    ├── test_pcb_stage.py           case 2: bundled with boardcraft (upstream dependency)
    ├── check_pcb_stage.py          case 2 dependency: bundled with boardcraft
    ├── route_rules.py              case 1 dependency: bundled with boardcraft
    ├── test_schematic_drc_evidence.py  case 3: added here
    └── test_design_capabilities.py case 4: added here, four-capability self-test
```

> **Date convention**: all project-level dates start at 2026-12-11 (project start = registration submission = repo creation). Inherited content keeps its original creation dates (2026-12-08 / 12-10) and is tagged `inherited_on=2026-12-11` in `provenance.json`; dates are **not rewritten** to the project start — doing so would violate rule 03 (falsification). `provenance.json` likewise preserves the upstream v3.0.2 dates (2026-11-01 / 11-19) and the official contest window (2026-12-03 to 2027-02-12).

## License & provenance

BoardCraft and its documents and helper code are licensed under **CC BY-SA 4.0** (see `LICENSE.txt`). Copyright and attribution are documented in `<skill>/references/sources.md` and `CHANGELOG.md`. This contest material package is an adaptation and demonstration of BoardCraft, shared under the same license with the original author's attribution retained. Vendor materials and external plugins are outside this license; their rights remain with their respective authors.

## Contest info & current status

- **Submitted (2026-12-11)**: name Meng Qingyao, phone 158\*\*\*\*4851 (masked), AI Agent track, project name BoardCraft, model vendors Tencent (Hunyuan / WorkBuddy) and OpenAI (Codex), terms agreed. Field-by-field details in `报名立项文案.md` §1.
- **Official contest window**: 2026-12-03 to 2027-02-12; registration submitted 2026-12-11; **entry not yet submitted** (deadline 2027-02-12).
- **Registration status**: under organizer review (objective fact).
- **Development status**: **in development** since 2026-12-11 (freeze lifted, user confirmed).
- **Public repository**: <https://github.com/mengqy2022/BoardCraft> (Public, created in-contest 2026-12-11; 30+ commits as of 2026-12-16, in sync with `origin/main`; clean-clone rerun of the three test commands 3/3 passed).
- **Demo animation**: primary `demo.gif` (960×540, ~15.5 s loop, 413 KB, title fade-in / wipe reveal / typewriter / sequential highlight, silent); alternative `demo.mp4` (~105 s, H.264/AAC 1280×720, Chinese voiceover). Script in `视频脚本.md`, sources and method in `视频说明.md`; the published description must include `#嘉立创EDA AI生态热身赛`.
- **To do**: publish the demo animation; submit the entry before 2027-02-12 (use `demo.mp4` if the contest explicitly requires a video file).
- **To verify personally**: non-JLCEDA-employee self-check; join the contest community.
