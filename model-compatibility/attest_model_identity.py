"""采集 Codex/OpenAI 宿主的底层模型身份自证证据（Phase 6 §8.4）。

只输出身份自证，不生成 16 字段 PASS 运行记录：身份可核验 != 统一条件 E2E 通过。
只读环境变量白名单、~/.codex/config.toml 与可选调用日志，绝不输出密钥类变量值。
"""

import argparse
import datetime
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tomllib

MODEL_ENV_KEYS = (
    "CODEX_MODEL",
    "CODEX_CURRENT_MODEL_ID",
    "OPENAI_MODEL",
    "OPENAI_MODEL_ID",
    "CODEBUDDY_CURRENT_MODEL_ID",
)

FORBIDDEN_MODEL = {
    "codex", "codex cli", "workbuddy", "claude code", "claude",
    "unverified_by_harness", "openai", "tencent", "hunyuan", "",
}

SENSITIVE_KEY = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD|AUTH)", re.I)
LOG_MODEL_RE = re.compile(
    r'"model"\s*:\s*"([A-Za-z0-9._\-:/]+)"|\bmodel\s*=\s*"?([A-Za-z0-9._\-:/]+)"?', re.I
)
LEVEL_ORDER = {
    "unverified": 0, "user-declared": 1, "config-declared": 2,
    "runtime-env": 3, "harness-log": 4,
}
ATTESTATION_LEVEL = {
    "harness-log": "external harness log with model field; not third-party blind harness unless the harness is independently controlled",
    "runtime-env": "host-injected self-report, not third-party blind harness",
    "config-declared": "config-declared self-report, not runtime-verified, not third-party blind harness",
    "user-declared": "user-declared, not independently verifiable",
}


def codex_version() -> str:
    exe = shutil.which("codex")
    if not exe:
        return "UNRECORDED"
    try:
        out = subprocess.check_output([exe, "--version"], text=True, timeout=5, stderr=subprocess.STDOUT)
        return out.strip().splitlines()[0] if out.strip() else "UNRECORDED"
    except Exception:
        return "UNRECORDED"


def collect_signals(environ, codex_home: pathlib.Path, evidence_log: pathlib.Path | None,
                    override_model: str | None):
    """按来源强度采集彼此独立的模型标识信号，不做任何推测性补全。"""
    signals = []

    for key in MODEL_ENV_KEYS:
        val = (environ.get(key) or "").strip()
        if val and not SENSITIVE_KEY.search(key):
            signals.append({
                "source": "runtime-env", "key": key, "value": val,
                "note": "仅用于识别非 OpenAI 宿主" if key == "CODEBUDDY_CURRENT_MODEL_ID" else "宿主运行时注入",
            })

    cfg = codex_home / "config.toml"
    if cfg.is_file():
        try:
            data = tomllib.loads(cfg.read_text(encoding="utf-8"))
            declared = data.get("model")
            if isinstance(declared, str) and declared.strip():
                signals.append({
                    "source": "config-declared", "key": "model", "value": declared.strip(),
                    "path": str(cfg), "note": "静态配置声明，不能证明运行时未被 --model 覆盖",
                })
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
            signals.append({
                "source": "config-declared", "key": "model", "value": "",
                "path": str(cfg), "note": f"配置解析失败：{type(exc).__name__}",
            })

    if evidence_log is not None:
        if not evidence_log.is_file():
            raise FileNotFoundError(f"evidence log not found: {evidence_log}")
        for lineno, line in enumerate(evidence_log.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            m = LOG_MODEL_RE.search(line)
            if m:
                val = (m.group(1) or m.group(2) or "").strip()
                if val:
                    signals.append({
                        "source": "harness-log", "key": "model", "value": val,
                        "path": str(evidence_log), "line": lineno,
                        "note": "仅记录提取到的模型字段与行号，不回写原始日志行",
                    })

    if override_model:
        signals.append({
            "source": "user-declared", "key": "--override-model", "value": override_model.strip(),
            "note": "运行者手工声明，无独立证据",
        })

    return signals


def pick_identity(signals, provider_arg: str | None, model_version_arg: str | None):
    """选定最强可信信号，并保守判定 provider；拒绝把产品名/宿主名当模型。"""
    blockers = []
    usable = [s for s in signals if s["source"] != "runtime-env" or s["key"] != "CODEBUDDY_CURRENT_MODEL_ID"]

    best = None
    for s in usable:
        if s["value"].lower() in FORBIDDEN_MODEL:
            blockers.append(f"拒绝将 {s['source']} 中的 {s['value']!r} 当作底层模型（产品名/宿主名/占位符）")
            continue
        if best is None or LEVEL_ORDER[s["source"]] > LEVEL_ORDER[best["source"]]:
            best = s

    if best is None:
        return {
            "model_identity_verified": False, "verification_level": "unverified",
            "provider": "UNVERIFIED_BY_HARNESS", "model": "UNVERIFIED_BY_HARNESS",
            "model_version": "", "source_signal": None, "provider_basis": "无可用模型标识信号",
            "blockers": blockers + ["未提供可核验的底层模型标识；按 Phase 6 §8.4 必须保持 NOT_TESTED"],
        }
    if any(b["source"] == "runtime-env" and b["key"] == "CODEBUDDY_CURRENT_MODEL_ID" for b in signals) \
            and best["source"] == "config-declared":
        blockers.append("当前运行环境检测到 WorkBuddy 宿主标识；config.toml 的静态声明不能证明 Codex 运行时使用该模型")

    provider = "UNVERIFIED_BY_HARNESS"
    provider_basis = "无显式 provider 声明；禁止按模型名称或厂商宣传推测 provider"
    if provider_arg:
        provider = provider_arg.strip()
        provider_basis = f"运行者显式声明 provider={provider}；模型标识来自 {best['source']}"
    elif "openai" in (best.get("path") or "").lower() or "openai" in best["key"].lower():
        provider = "OpenAI"
        provider_basis = f"信号来源标注 openai：{best['source']}/{best['key']}"
    else:
        blockers.append("provider 未显式声明且信号来源未标注厂商；请传 --provider OpenAI 确认")

    if best["source"] == "user-declared":
        blockers.append("仅运行者口头声明，缺少 env/config/harness 日志来源")
    verified = provider != "UNVERIFIED_BY_HARNESS" and not blockers
    warnings = []
    if not model_version_arg:
        warnings.append("未提供 model_version 版本快照；正式 16 字段记录需补充版本快照")

    return {
        "model_identity_verified": verified,
        "verification_level": best["source"],
        "provider": provider,
        "model": best["value"],
        "model_version": model_version_arg or "",
        "source_signal": {k: v for k, v in best.items() if k != "value"},
        "provider_basis": provider_basis,
        "blockers": blockers,
        "warnings": warnings,
    }


def build_attestation(identity, signals, host_version: str):
    source = identity["source_signal"]
    if source:
        source_desc = f"{source['source']}/{source['key']}" + (f" ({source['path']})" if source.get("path") else "")
    else:
        source_desc = "no verifiable signal"
    return {
        "schema_version": "1.0",
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "attestation_status": "IDENTITY_VERIFIED" if identity["model_identity_verified"] else "UNVERIFIED",
        "model_identity_verified": identity["model_identity_verified"],
        "verification_level": identity["verification_level"],
        "provider": identity["provider"],
        "model": identity["model"],
        "model_version": identity["model_version"],
        "agent_host": "Codex CLI",
        "agent_host_version": host_version,
        "agent_product": "Codex",
        "signals": signals,
        "model_identity_attestation": {
            "source": source_desc,
            "provider_basis": identity["provider_basis"],
            "attestation_level": ATTESTATION_LEVEL.get(identity["verification_level"], "unverified"),
            "limitations": (
                "身份自证仅证明底层模型标识的来源，不代表统一条件 E2E 通过；"
                "静态配置可能被 --model 或会话参数覆盖；同一会话内自评不构成跨会话、跨版本保证或模型能力排名。"
            ),
        },
        "blockers": identity["blockers"],
        "warnings": identity.get("warnings", []),
        "next_step": (
            "在 Codex CLI 宿主内以该模型按 cases/Case01-03.json 统一提示词执行三案例，"
            "生成 16 字段记录并更新 compatibility-matrix.md 与 e2e-summary.json；"
            "身份自证文件本身不得作为 PASS 依据。"
            if identity["model_identity_verified"] else
            "按 blockers 补齐可核验模型标识与版本快照后重新采集；在此之前 OpenAI/Codex 保持 NOT_TESTED。"
        ),
        "governing_rule": "Phase 6 §8.4",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="采集 Codex/OpenAI 底层模型身份自证（仅身份，不判 E2E）")
    ap.add_argument("--codex-home", type=pathlib.Path, default=pathlib.Path.home() / ".codex")
    ap.add_argument("--provider", help="显式声明 provider，如 OpenAI；不传则不做厂商推断")
    ap.add_argument("--model-version", help="底层模型版本快照；未知留空")
    ap.add_argument("--evidence-log", type=pathlib.Path, help="可选调用日志，仅提取 model 字段与行号")
    ap.add_argument("--override-model", help="运行者手工声明的模型标识（最低可信级）")
    ap.add_argument("--out", type=pathlib.Path, help="输出 JSON 路径；默认打印到 stdout")
    ap.add_argument("--self-test", action="store_true", help="用临时夹具验证判定纪律")
    args = ap.parse_args()

    if args.self_test:
        return run_self_test()
    try:
        signals = collect_signals(os.environ, args.codex_home, args.evidence_log, args.override_model)
        identity = pick_identity(signals, args.provider, args.model_version)
        result = build_attestation(identity, signals, codex_version())
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(text)
    return 0 if result["model_identity_verified"] else 1


def run_self_test() -> int:
    import tempfile
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)

        # 1) 仅 WorkBuddy 宿主标识：不得误判为 OpenAI
        s1 = collect_signals({"CODEBUDDY_CURRENT_MODEL_ID": "hy4.1-flash"}, root, None, None)
        i1 = pick_identity(s1, None, None)
        results.append(("workbuddy_env_not_openai", not i1["model_identity_verified"] and i1["model"] == "UNVERIFIED_BY_HARNESS"))

        # 2) config.toml 声明 + 显式 provider + 版本快照：通过，级别 config-declared
        cfg = root / "config.toml"
        cfg.write_text('model = "gpt-6.3-astra"\n', encoding="utf-8")
        s2 = collect_signals({}, root, None, None)
        i2 = pick_identity(s2, "OpenAI", "gpt-6.3-astra-2027")
        results.append(("config_declared_verified", i2["model_identity_verified"] and i2["verification_level"] == "config-declared" and i2["model"] == "gpt-6.3-astra"))

        # 3) 产品名不得当模型
        cfg.write_text('model = "Codex"\n', encoding="utf-8")
        s3 = collect_signals({}, root, None, None)
        i3 = pick_identity(s3, "OpenAI", "v1")
        results.append(("reject_product_name", not i3["model_identity_verified"] and i3["model"] == "UNVERIFIED_BY_HARNESS"))

        # 4) harness 日志优先于静态配置
        log = root / "harness.log"
        log.write_text('{"event":"request","model":"gpt-6.3-astra","messages":[]}\n', encoding="utf-8")
        s4 = collect_signals({}, root, log, None)
        i4 = pick_identity(s4, "OpenAI", "gpt-6.3-astra-2027")
        results.append(("harness_log_wins", i4["verification_level"] == "harness-log" and i4["model"] == "gpt-6.3-astra"))

        # 5) 敏感环境变量绝不进入结果 JSON
        s5 = collect_signals({"OPENAI_API_KEY": "sk-SHOULD-NEVER-APPEAR", "CODEX_MODEL": "gpt-6.3-astra"}, root, None, None)
        r5 = build_attestation(pick_identity(s5, "OpenAI", "v1"), s5, "0.160.1")
        results.append(("no_secret_leak", "sk-SHOULD-NEVER-APPEAR" not in json.dumps(r5, ensure_ascii=False) and "OPENAI_API_KEY" not in json.dumps(r5, ensure_ascii=False)))

    for name, ok in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    return 0 if all(ok for _, ok in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
