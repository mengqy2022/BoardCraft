# 主线 A（0.60×1.20 合入后）最终实时 EDA DRC 与 Gerber 导出

**日期**：2026-12-24 12:11（UTC 04:11:17）
**命令**：`D:/software/Programming/python.exe -B contest/BoardCraft/tools/quality.py contest/BoardCraft/examples/F_Pulse_R2/BoardCraft_F_Pulse_R2 --live --plane --out <本目录>`，`PYTHONPATH=E:/Temp/BoardCraftGeometry`
**工具/方法**：`JLCEDA Pro 4.1.128.eafc08c8`；`CLI copy / rebuildAllCopperRegions / check(true,false,true) / getRatlines`

## 与主线的一致性（cli.json.sources 实测）

| 源 | SHA-256 |
|---|---|
| `BoardCraft_F_Pulse_R2.eprj3` | `31d93d1b838568bc9c244a301ac0bbac9007fcca738928225899a87f2b8e3963` |
| `pcb/PCB1.epcb2` | `ad55990d24eb561c070ba0b49fb686650d506806d73abc50fbeeb432243a050f`（合入后 A） |
| `sch/Main/P1.esch2` | `9313c6a60c771796dd1d43978d4d219b41c40cd088a64fd5b6eb256ef3fb0e48`（同步后的原理图） |
| `sch/Main/Main.ecfg` | `06207cec5ebc6767a17ef738e2e5b8831a1f09fc0c98f4335a5b953da4aeaa9d` |

## 实测结果

- 原理图 DRC `[]`、PCB DRC `[]`、飞线 `total=0`（`items=[]`、`hasMore=false`）。
- 36 器件 / 140 脚 / 22 网，原理图与 PCB 引脚 UID 一致；走线 200、过孔 48。
- `Gerber_BottomLayer.GBL` 37,488 B，SHA `4c6c976b5794470d414b423abf9c4f0ce9d82a9f4edb0f9f222a8c251363c488` 与 `cli.json.gbl_sha256` 一致。
- 质量 51/51 点、coverage 51.0%、`veto=[]`、**production HOLD**。

## 边界与观察

- 三次 headless 运行（隔离候选 `9527b6fe…`、11:40 主线 A `b1d74c9d…`、本次 `4c6c976b…`）的 GBL SHA 各不相同，但四个 `sources` 文件、DRC/飞线/网表/质量点全部一致；差异来自临时副本 `rebuildAllCopperRegions` 重铺铜的非确定性，**不作为可复现制造级导出**。
- 本证据是设计侧当前版 EDA DRC/导出复核，不等于 CAM 制造包重录、样件实测、板厂书面确认或投板放行；U2 仍 `blocked`、U3 待样件实测、阶段 A 未推进、生产 HOLD。
- 完整主线合入说明见 `../20261224-1132-mainline-slot-060-merge/README.md` 与 `verdict.json`。

产物：`cli.json`、`quality.json`、`Gerber_BottomLayer.GBL`、`index.html`、`README.md`。
