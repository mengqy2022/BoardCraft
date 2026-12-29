# USB1 槽孔 0.60×1.20 最小裕度修正（隔离候选副本，2026-12-24 09:50）

**结论：候选副本已真实改版并复核通过；冻结主线未改，保持生产 HOLD。**

用户指示「按 0.60×1.20 做最小裕度修正，同步更正 U2 作业单中的槽类型表述，再索取板厂对镀后槽宽公差的书面确认后才按 SOP 第①步→第③步推进」。本目录以隔离副本完成第 1 项，U2 作业单与板厂确认请求见 `../20261222-2240-batch1-external-inputs/requests/U2_pcb_fab_confirmation.md` 与 `../20261224-0950-slot-060-revision/fab_confirmation_request.md`。

## 1. 为什么在隔离副本执行而非直接覆盖主线

- 主线参赛版 `contest/BoardCraft/examples/F_Pulse_R2/BoardCraft_F_Pulse_R2/pcb/PCB1.epcb2`（SHA `0ee4813d…`）被 47 处冻结证据引用，包含 `preflight.json`、`patterns.json`、`cam.json`、`geometry.json`、`copper.json`、`inventory.json`、`before-teardrops.epcb2`、导出 CAM ZIP、`format0/1.json`、`stage-layout.json`、`electrical-planes/*.json` 及 `preflight_closure.json`（U4a 已 closed 判据）。
- 候选 26 冻结版 `runs/P0-Pulse-R2-BLUE/20261222-2046-v07-v09/pcb/PCB1.epcb2`（SHA `0343af42…`）的 4 个 USB1 槽 PAD 与参赛版**完全相同**；`PCB_STAGE_FINAL.json` 的 26 个 artifacts 与 `replay_all.py` 均绑定该 SHA。
- 当前 `lceda-pro activate` 返回 `SPAWN_OWNER_FAILED` + `WMIC.exe` 被安全策略黑名单拦截，**EDA 桥接不可用**：无法重跑 EDA DRC、导出 CAM、重生成录制链与 `project_gate.py --recompute` 所需的历史中间产物。按 PCB-V08「规则门禁与当前版 EDA DRC 必须分别通过并留证」，直接覆盖主线会使当前版 DRC 证据失效且无法重建。
- 因此本轮只交付**可复跑的精确补丁 + 隔离候选副本 + 实测复核**，把主线合入登记为阻塞项，等待桥接恢复后统一执行。

## 2. 改版内容（最小必要改动）

只改 USB1 的 4 个 PTH 金属化槽 PAD（`e35..e38`）的 `hole.height`：

| 字段 | 改前 | 改后 | 说明 |
|---|---|---|---|
| `hole.height` | `19.685` mil = 0.50 mm | `23.622` mil = 0.600 mm（0.001 mm 分辨率） | 按 HRO 官网原版图纸 REV.A `4×0.60 / 4×1.20` 对齐 |
| `hole.width` | `47.2441` mil = 1.20 mm | 不变 | 槽长 1.20 mm |
| `defaultPad` | `39.3701 × 66.9291` mil = 1.00 × 1.70 mm | 不变 | 与 HRO 推荐外壳焊盘一致 |
| 焊环 X / Y | 0.25 / 0.25 mm | **0.20 / 0.25 mm** | X 向 0.20 mm 需板厂 DFM 确认 |
| 钻刀 / 刀程 | 0.50 / 0.70 mm | **0.60 / 0.60 mm** | 槽长 1.20 = 0.60 + 0.60 |
| 长宽比 | 2.4 | **2.0** | 满足嘉立创有铜槽「槽长宜 ≥ 2×槽宽」 |

焊盘、坐标、走线、过孔、铺铜、泪滴、丝印、钻孔 OTHER 全部逐字节不变。候选副本 SHA：`ad55990d24eb561c070ba0b49fb686650d506806d73abc50fbeeb432243a050f`；候选 profile SHA 见 `revision.json`。

**为什么焊盘不扩到 1.10**：HRO 原厂图纸推荐的外壳焊盘是 1.00×1.70 mm；扩到 1.10 会偏离厂家依据。按最小必要改动保留 1.00×1.70，把 X 向 0.20 mm 环宽是否可镀/可焊作为 U2 板厂书面确认的明确问题，不自行假定。

## 3. 实测复核（`revision_patch.py` 输出 `revision.json`）

- 主线 `land_patterns.inspect(candidate_pcb, candidate_profile)`：`status=matched`、`pads=24`、`differences=0`、`blocked={}`；候选 profile 只把 C283540 的 4 个 `OVAL_SLOT` 槽宽 0.5→0.6（依据 HRO 原版图纸 REV.A，SHA `a0596b55…`）。
- 嘉立创公开双面板有铜槽能力：槽宽 0.60 ≥ 0.5、槽长 1.20 ≥ 1.0、长宽比 2.0 ≥ 2.0，**三项全过且槽宽 +0.10 mm 裕度**。
- 净距与改前完全一致（焊盘外框未变）：槽焊盘到 1 脚铜 **0.62 mm**、到最近走线（GND, L1, 0.508 mm）**0.8228 mm**、到最近过孔 **0.8248 mm**；下排槽心到板边 **1.8616 mm**（比 HRO 图示 2.60 近 0.7384 mm，仍属 U3 样件实测缺口）；槽端/焊盘下沿到板边 1.2616 / 1.0116 mm。

## 4. 主线合入的前置条件（全部未执行）

1. 恢复 `lceda-pro` 桥接（手动启动客户端或解除 WMIC 黑名单）；
2. 将同一 4 处 `hole.height` 补丁应用到参赛版 A 与候选 26 B 两份 PCB，保持 A/B 槽几何一致；
3. 同步主线 `profiles/pulse-land-patterns.json`（slot_w 0.5→0.6，注明 HRO 原版图纸依据）与 `pulse_preflight.py` 的 USB 来源/target；
4. 重跑 EDA DRC、导出 CAM、重生成 `preflight.json`/`patterns.json`/`cam.json`/`geometry.json`/`copper.json`/`offline_recheck.json`/`preflight_closure.json`（U4a 重验）/`stage_a_geometry.json`、7 处活跃基线登记与证据包清单；
5. 待板厂签署原件入槽后，才按 SOP 第①步（U2）→ 第③步（阶段 A）推进。

## 5. 状态声明

本轮**未修改主线 PCB、profile、契约、生产状态**；未代造板厂回函或 attestation。生产 HOLD、不排名、分差 null、`--require-ready` 退出 2、`ABC_NOT_ADMITTED` 10 项阻断、5 槽 `attested=1/5`（仅 U1）均不变。

复跑入口：`python -B runs/P0-Pulse-R2-BLUE/20261224-0950-slot-060-revision/revision_patch.py`（只读主线、幂等重写隔离候选与 `revision.json`）。
