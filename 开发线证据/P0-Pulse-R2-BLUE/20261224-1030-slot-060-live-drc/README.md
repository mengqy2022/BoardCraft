# 2026-12-24 10:30 · USB1 槽孔 0.60×1.20 隔离候选实时 EDA DRC 与 Gerber 导出

- 范围：仅对隔离候选工程 `runs/P0-Pulse-R2-BLUE/20261224-0950-slot-060-revision/project/` 重跑实时 EDA DRC 与底铜 Gerber 导出；主线参赛版 A（`0ee4813d…`）与候选 26 B（`0343af42…`）逐字节未动。
- 前提：用户在安全中心移除 `wmic.exe` 后，`lceda-pro activate` 恢复桥接（`connected:true`、`4.1.128.eafc08c8`）；模式仍为 `ONLINE`（桌面版 ONLINE 支持 CLI，半离线非 CLI 前提）。
- 命令（只读隔离副本，经 `TemporaryDirectory` 复制后 headless 打开）：
  ```bash
  PY="D:/software/Programming/python.exe"
  OUT="runs/P0-Pulse-R2-BLUE/20261224-1030-slot-060-live-drc"
  PYTHONPATH="E:/Temp/BoardCraftGeometry" "$PY" -B contest/BoardCraft/tools/quality.py \
    "runs/P0-Pulse-R2-BLUE/20261224-0950-slot-060-revision/project" --live --plane --out "$OUT"
  ```
  Python 3.14.0 + shapely 2.2.0 / scipy 1.17.1 / PIL 12.2.0 / numpy 2.3.4（与 `engineering/notes/workbuddy-p03/cli-profile.json` 一致；FreeCAD 自带 Python 因 `shapely.lib` ABI 不匹配不可用）。

## 实测结果

| 项 | 结果 |
|---|---|
| 方法 | `CLI copy / rebuildAllCopperRegions / check(true,false,true) / getRatlines` |
| 工具 / UTC | `JLCEDA Pro 4.1.128.eafc08c8` / `2026-12-24T02:32:43.823563+00:00` |
| 候选 PCB SHA | `ad55990d24eb561c070ba0b49fb686650d506806d73abc50fbeeb432243a050f` |
| 原理图 DRC | `[]`（0 错误、0 警告） |
| PCB DRC | `[]`（0 报错组） |
| 飞线 | `total: 0`，`items: []`，`hasMore: false` |
| 网表/引脚 | 36 器件 / 140 脚 / 22 网；原理图与 PCB 引脚及 UID 一致；走线 200、过孔 48 |
| Gerber 导出 | `Gerber_BottomLayer.GBL`（37,488 B），SHA `9527b6feebd9b79a148ec3d5532ea8b882bdedf082c5e8de6d0da93811df48a2`，与 `cli.json.gbl_sha256` 一致 |
| 质量复核 | 51/51 点、coverage 51.0%、`veto: []`、`production HOLD` |

## 边界与后续

- 这是**隔离候选副本**的实时 EDA 证据，证明 0.60×1.20 槽宽改动在当前 EDA 引擎下不引入 DRC/飞线/网表回归；**不替代主线 A/B 合入后的当前版 DRC 与 26 等价性复核**。
- X 向 0.20 mm 环宽与镀后成品槽宽公差仍待板厂书面确认（U2 `blocked`）；下排槽心到板边 1.8616 mm 仍属 U3 样件实测缺口。
- 观察：headless 临时会话 `--destroy` 后宿主客户端曾退出（bridge 短暂 `connected:false`、`session list` 空），已用 `lceda-pro activate` 重连恢复（当前 `origin:user` 会话 `53c0f42b-…` alive）。
- 生产 HOLD、不排名、分差 null、阶段 A 未推进、`--require-ready` 退出 2 均不变。
