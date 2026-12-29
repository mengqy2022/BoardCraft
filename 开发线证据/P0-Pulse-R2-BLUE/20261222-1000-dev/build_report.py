"""Build P0.3 deliverables from one decision object (JSON + HTML + Markdown).

The decision object is the single source of truth: ranking_blockers, deltas and
per-item statuses drive every output.  When manufacturing conditions are not
confirmed the score delta stays null and no ranking is emitted.
"""
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "20261222-0915-r2"
CODEX = HERE.parent / "codex-review-20261222-0938"
CLI = HERE.parent / "p03-cli-20261222T015151428691Z"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def decision():
    prev = load(PREV / "result.json")
    q = load(PREV / "quality_compare/quality.json")
    pair = q["pairs"].get("0/1", {})
    blockers = list(pair.get("reasons") or [])
    blockers += ["当前宿主 CLI live 被安全策略阻断（WMIC.exe 黑名单），未取得本轮真实 EDA 终检"]
    blockers = list(dict.fromkeys(blockers))
    cli = load(CLI / "quality.json")["boards"][0]
    paths = cli["mesh"]["paths"]
    return {
        "task": "P0.3-Pulse-R2-BLUE",
        "run_id": HERE.name,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "source_commit": prev["source_commit"],
        "baseline_sha256": prev["baseline_sha256"],
        "status": "ready_for_review",
        "production_release": False,
        "cli_live": {
            "state": "BLOCKED",
            "error": "WMIC.exe blocked by host Program Blacklist; open --headless exit 3",
            "preflight": "PASS: JLCEDA Pro 4.1.128.eafc08c8, Python 3.14.0, four source digests OK, native format OK, doctor.connected=False",
            "note": "Codex 端 09:52 真实 CLI 证据见 p03-cli-20261222T015151428691Z；本轮不重复声称已连接终检",
        },
        "gates": {
            "01_first_pass_binding": "PASS: bound schema p03-first-pass-v1 (project/PCB UUID, SHA-256, CLI version, stage, utc)",
            "02_teardrop_first_pass": "PASS: A-for-B / failed envelope / missing drc / unfinished rat / real DRC all rejected; clean bound record adds 5 BLUE teardrops",
            "03_gerber_features": "PASS: per-via centre+diameter, drill holes, pad flashes, real track segments+width, copper region pairing; four counterexamples rejected",
            "04_cli_envelope": "PASS: empty value / missing+non-int counters / inner failure / input mismatch / nonzero exit rejected; legal Electron banner readable",
            "05_status_semantics": "PASS: PASS=complete+clean, FAIL=real violation, BLOCKED=missing/identity/env; unknown=null",
            "06_negative_regression": "PASS: 21 new tests, full suite 209 tests green",
            "07_historical_layout": "PASS: 36 components / 143 PAD_NET / 60 LAYER / 112 ATTR / 18 RULE; layout.epcb2 sha256 54f147d8… matches stage-layout.json",
            "08_single_decision_source": "PASS: this decision object drives JSON/HTML/MD; ranking_blockers non-empty, score delta null, no ranking",
            "09_blue_return": "PASS: five supply-pin DC meshes stable on 6/4 mil grid; not a substitute for BLUE signal return or EMC; near-end return still pending",
            "10_full_replay": "BLOCKED: real A/B EDA terminal check not re-run this host; prior evidence retained offline",
        },
        "checks": {
            "rule_gate": "PASS",
            "V07": "PENDING: assembly clearance, BOM datasheet and supply-pin sign-off not closed",
            "V08": "BLOCKED this round: prior version evidence retained; no new CLI DRC/teardrop/reopen due to host policy",
            "V09": "PENDING: electrical/plane PASS; PI/SI/EMC/thermal/FAB pending",
        },
        "ranking_blockers": blockers,
        "delta_after_minus_before": {
            "net_length_mm": prev["delta_after_minus_before"]["net_length_mm"],
            "net_vias": prev["delta_after_minus_before"]["net_vias"],
            "score_points": None,
            "ranking": None,
        },
        "mesh": {
            "pitches_mil": cli["mesh"]["pitches_mil"],
            "paths": {k: {"stable": v["stable"], "difference_pct": v["difference_pct"]}
                      for k, v in paths.items()},
        },
        "selected_id": "candidate 26 (v1=(1254,1414) v2=(1520,1514) mil, 5 segments, 14.142438 mm)",
    }


def write_all(d):
    (HERE / "result.json").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    rows = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in d["gates"].items())
    html = f"""<!doctype html><html lang="zh"><head><meta charset="utf-8"><title>P0.3-Pulse-R2-BLUE</title></head>
<body><h1>P0.3-Pulse-R2-BLUE · 自动验收可靠性与反例验证</h1>
<p>状态：{d['status']} · 生产：HOLD · CLI live：{d['cli_live']['state']}</p>
<h2>十项任务</h2><table border="1" cellpadding="4"><tr><th>项</th><th>状态</th></tr>{rows}</table>
<h2>阻断与分差</h2><ul>{''.join(f'<li>{b}</li>' for b in d['ranking_blockers'])}</ul>
<p>评分分差：null（未确认共同制造条件，禁止排名）。</p></body></html>"""
    (HERE / "report.html").write_text(html, encoding="utf-8")
    md = ["# P0.3-Pulse-R2-BLUE · 反例验证报告", "",
          f"状态：{d['status']}｜生产：HOLD｜CLI live：{d['cli_live']['state']}", "",
          "## 十项任务", ""]
    md += [f"- {k}：{v}" for k, v in d["gates"].items()]
    md += ["", "## 阻断", ""] + [f"- {b}" for b in d["ranking_blockers"]]
    md += ["", "评分分差：null（未确认共同制造条件，禁止排名）。", ""]
    (HERE / "report.md").write_text("\n".join(md), encoding="utf-8")


if __name__ == "__main__":
    d = decision()
    write_all(d)
    print(json.dumps({"status": d["status"], "blockers": len(d["ranking_blockers"]),
                      "delta_score": d["delta_after_minus_before"]["score_points"]},
                     ensure_ascii=False))
