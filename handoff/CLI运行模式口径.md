# easyeda-cli 运行模式口径澄清（供 Codex / WorkBuddy 共用）

日期：2026-12-22　依据：`~/.workbuddy/skills/easyeda-cli/SKILL.md`（44 KB 官方技能文档）+ 本机 `E:/Software/lceda-pro/lceda-pro.exe` 实测。

## 一句话结论

桌面版支持原生 CLI。保留当前模式即可，检查无需切到半离线。客户端是否已运行与能否创建无界面会话需要分别验证。两种宿主的复测记录见第 3 节，后续开发见 [P0.3](workbuddy-same-project/P0.3.md)。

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
| `connected:true` | 当前 CLI 服务可达，具体窗口另查 session list |
| `connected:false` | 本次未连上服务，尚未测试能否启动 |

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

## 3. 同一台电脑的两次实测

### WorkBuddy · 2026-12-22 09:43

```
lceda-pro doctor        → {"ok":true,"value":{"endpoint":"JLCEDAPro77507ed2","connected":false,...}}
lceda-pro mode query    → SPAWN_OWNER_FAILED: Failed to spawn the server copy: spawn EPERM
                          (start the client manually and retry, or run "doctor" to diagnose)
lceda-pro session list  → []
```

这次 WorkBuddy 的 `mode query` 同时出现了 WMIC.exe 被宿主策略拒绝的提示。保留原始观察，现有证据不足以断言所有 CLI 命令都依赖该程序。客户端已运行时，WorkBuddy 此前已完成临时无界面会话的 P0.2 检查。

### Codex · 2026-12-22 09:51

使用 JLCEDA Pro 4.1.128.eafc08c8 原生 CLI 和 [临时副本流程](../tools/live_pulse.py)。起始 doctor.connected=false，完成源文件格式检查后，直接用 open --path 指向临时工程入口并指定 --headless true。候选 26 原理图和 PCB 均无报错，零飞线。清理后 doctor.connected=false。未运行 mode switch，未调整任何安全策略。这只验证了 Codex 的运行环境。

## 4. WorkBuddy 复测

1. 在共享工作区打开 `engineering/notes/workbuddy-p03/README.md`，先进行版本、依赖和格式预检。未连接时，按宿主允许的方式测试正常的 open 命令。无需先调用 mode query。
2. 若宿主拒绝启动，记录命令、错误码及运行环境，标记该项 BLOCKED。可在已有客户端上另开自己的无界面副本，单独记录已有服务下的结果。保留现有安全策略，不循环重试。
3. 回报实际启动状态、版本、受检项目摘要、DRC 及飞线、证据路径和会话清理结果。配置可复用，宿主权限不会随配置移交。

## 5. 操作口径速查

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
