# easyeda-cli 运行模式口径澄清（供 Codex / WorkBuddy 共用）

日期：2026-12-22　依据：`~/.workbuddy/skills/easyeda-cli/SKILL.md`（44 KB 官方技能文档）+ 本机 `E:/Software/lceda-pro/lceda-pro.exe` 实测。

## 一句话结论

**easyeda-cli 不要求离线或半离线。** 客户端三种运行模式（ONLINE / HALF_OFFLINE / OFFLINE）**全部支持 CLI**（桌面客户端 v4.1.70+）。"进入半离线模式"从来不是 CLI 前提；`open --headless true` 可以在后台无界面运行。本机之所以需要人为打开一次客户端，是**安全策略导致的冷启动阻断**，不是技能设计约束。

## 1. 官方"运行模式"：只有 3 种

`mode query` 是权威来源，返回 `ONLINE | OFFLINE | HALF_OFFLINE`：

| 模式 | 含义 | 可否切换 |
| --- | --- | --- |
| `ONLINE` | 在线 | **固定**，既不能切走，也不能作为 `mode switch` 的目标 |
| `HALF_OFFLINE` | 半离线；本地文件为主，在线服务可能可用 | 可切 |
| `OFFLINE` | 全离线；假定无云/团队服务 | 可切 |

- `mode switch --target offline|half_offline`：立即生效、**全局所有窗口**、持久化到 `config.json`、不重启不重载窗口、在途 invoke 照常跑完；不支持逐窗口切换。
- **浏览器版 EasyEDA 完全没有 CLI**；桌面 ONLINE 与浏览器版是两回事，不要混淆。
- 模式只影响**数据目录与云服务可用性**：半离线/离线用 `%USERPROFILE%\Documents\LCEDA-Pro`（大陆版）/ `EasyEDA-Pro`（国际版）；个别 API 在非全离线环境会拒绝，例如 `eda.sys_FileSystem.getProjectsPaths()` 报"非全离线客户端环境无法调用本接口"。

## 2. 需要区分的另外 4 个正交维度

把"到底有多少种模式"数清楚，必须分层；否则会把模式、连接、会话、进程形态混为一谈。

### 2.1 桥接连接态（`doctor`）：2 态

| 字段 | 含义 |
| --- | --- |
| `connected:true` | 至少有一个编辑器窗口在跑 |
| `connected:false` | 无编辑器窗口 |

**不需要窗口也能跑的命令**：`--help`、`doctor`、`doc api`、`doc format`、`format validate`。
本项目 `tools/eda_cli.py` 的原生格式门禁就属于这一类，客户端未连接时照样可用。
**作用于窗口的命令**（`invoke` / `open` / `session` / `activate`）才需要 bridge。

### 2.2 会话来源与窗口形态：2 × 2

- `session list` 的 `origin`：`cli`（CLI `open` 创建）/ `user`（用户手动开窗口）。**不要关闭或 abort `origin:user` 的会话**。
- `open --headless true`：隐藏渲染、无可见窗口；默认 `false` 开 GUI。
- `session close --session <id> --destroy`：脚本自建会话**必须带 `--destroy`**，否则窗口与 renderer 残留。
- `.eprj3` 目录工程用 `--path` 打开后与编辑器**双向同步**：磁盘改动自动重载、编辑器保存自动落盘。

### 2.3 CLI 自身的服务形态：3 种

| 形态 | 命令 | 用途 |
| --- | --- | --- |
| 普通命令行 | `lceda-pro <command>` | 本项目一直使用 |
| MCP stdio | `lceda-pro --mcp stdio` | 本地 Agent（Claude Code / Cursor） |
| MCP HTTP | `lceda-pro --mcp http --port 3030 --token <t> [--host <addr>] [--cors <origin>]` | 远程/浏览器 Agent，默认 127.0.0.1:3030 |

### 2.4 免编辑器命令子集

见 2.1。这一层是"完全不打开客户端也能干活"的真实边界——能做格式校验、文档查询、帮助，不能做 DRC/网表/画布类 invoke。

## 3. 本机实测（2026-12-22 09:43）

```
lceda-pro doctor        → {"ok":true,"value":{"endpoint":"JLCEDAPro77507ed2","connected":false,...}}
lceda-pro mode query    → SPAWN_OWNER_FAILED: Failed to spawn the server copy: spawn EPERM
                          (start the client manually and retry, or run "doctor" to diagnose)
lceda-pro session list  → []
```

同时 `mode query` 触发：`PROGRAM BLOCKED BY SECURITY POLICY — WMIC.exe (C:\WINDOWS\System32\wbem\WMIC.exe)` 在 Program Blacklist，工具明确提示"cannot be approved or bypassed from the current command"，需用户到 **Security Center → Command Security → Program Blacklist** 自行移除。

**结论**：CLI 冷启动需要 spawn server copy（内部调用 WMIC.exe），在本机被安全策略硬拦，因此 `open --headless true` 这条"零人为操作"路径当前走不通。用户手动开一次 GUI 客户端后，`doctor` 变 `connected:true`，此后 `open --headless true` 与全部 `invoke` 均可后台静默执行——P0.2 的两次首检 DRC、泪滴重建、重铺、保存关闭、重开终检、Gerber 导出共 6 次以上 invoke 全部无界面完成，无需任何中途人为操作。

## 4. 纠正此前交接口径

此前多份状态说明把"打开客户端 + 进入半离线模式"写成 CLI 的必要条件，**不准确**，准确口径为：

1. "半离线模式"不是 CLI 前提，只影响数据目录与云/团队服务可用性。
2. "打开客户端"是**本机环境兜底**（WMIC 黑名单 + EPERM），不是技能要求。
3. 只要客户端进程在跑或 headless 冷启动可用，全流程可无人值守。

## 5. 若要实现真正零人为操作（按代价排序）

| 方案 | 操作 | 代价/风险 |
| --- | --- | --- |
| A（推荐，零策略改动） | 保持客户端进程常驻一次（登录即可），其余全部 `open --headless true` + `invoke` | 仅一次人为；已验证可用 |
| B（完全无人） | 用户到 Security Center → Command Security → Program Blacklist 移除 `WMIC.exe`，之后 `lceda-pro open --path <...> --headless true` 冷启动 | 放宽本机安全策略，WMIC 为系统组件，需用户自行权衡 |
| C（换宿主） | 在不受该黑名单约束的环境跑 CLI（如 CI 容器/另一台机器） | 需另配 EDA 客户端与授权 |

## 6. 操作口径速查

```bash
CLI="E:/Software/lceda-pro/lceda-pro.exe"
"$CLI" doctor                 # 连接态，不需要窗口
"$CLI" mode query             # ONLINE / HALF_OFFLINE / OFFLINE
"$CLI" session list           # origin: cli|user
"$CLI" open --path "<...>.eprj3" --headless true
"$CLI" invoke --session <id> --code-file op.js --timeout 300000
"$CLI" session close --session <id> --destroy
"$CLI" format validate --file <...>.epcb2     # 免编辑器
```

**门禁**：所有命令先读顶层 `ok`；`format validate` 还要读嵌套 `value.ok` / `value.summary` / `value.problems`；`invoke` 的 `ok:true` 只代表代码跑完，业务成功与否必须看 `value`。
