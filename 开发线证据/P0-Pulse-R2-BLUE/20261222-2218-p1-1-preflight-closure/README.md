# P1-1 · preflight 四组收敛（契约化，未关闭）

**结论：四组从"叙述性待办"收敛为可判定、可复放、防伪造的验收契约；16 项判据中 6 项设计侧闭环、2 项部分收敛、8 项仍被外部输入阻塞。`--require-ready` 实测仍退出 2，生产 HOLD。本轮不冒充关闭。**

正在使用 boardcraft-contest v1.0.0（底座 boardcraft v3.0.2）；本次适用制造核验与证据归档 / P1-1。

## 为什么不能"关闭"

`PREFLIGHT.md` 与 `pulse_preflight.py` 的四组关闭条件全部是外部输入：供应商书面确认、1:1 贴装图与样件、钢网文件、电气实测、准确料号的偏压/温度/老化曲线。`production_release` 与 `hardware_tested` 在工具里是硬编码 false，`verify()` 要求报告与磁盘逐字段一致。把它们改成 true 或填 `effective_uf` 就是伪造实测，违反工作区铁律「不能编造板厂规则或实测值」。因此本轮"收敛"取的是可交付且诚实的含义：**把模糊待办变成逐项可验真的作业单 + 机器门禁**，并把能离线闭环/能外部查证的部分真做掉。

## 16 项判据状态

| 组 | 已闭环（design_recheck） | 部分（partial） | 阻塞（blocked） |
| --- | --- | --- | --- |
| USB1 插合深度 | U4a 推荐焊盘/槽孔 CAD 一致性 | U1 厂家 2.60 mm 基线定义 | U2 镀后成品槽宽、U3 插合深度与外伸、U4b 实物焊脚覆盖 |
| LED1 亮度与钢网 | L1 极性/脚网映射设计侧自洽、L4 六垫几何 | — | L2 钢网开口与首件极性、L3 3.3 V/560 Ω 三色实测 |
| SW1/SW2 按键装配 | S1 3.75 mm 行距、S3 净距/板边可达性 | — | S2 1:1 贴装图与样件焊端/按压空间 |
| C1/C3 有效电容 | C1a 公差/1 µF 预算/最小保持率复算 | C1b 准确料号降容曲线 | C1c 最差工况有效容量、C1d 启动与负载阶跃 |

每项含 `criterion` / `evidence_type` / `owner` / `status` / `evidence` / `acceptance_test` / `remaining`，即"谁给什么、什么格式、如何验真、还差什么"。

## 离线复核（`offline_recheck.json`，全部从当前 PCB 重算）

- USB1 下排槽心到板边 **1.862 mm** 独立复算与 `preflight.json` 发布值一致；4 个屏蔽焊脚、板框下边 100 mil、`cam.json` 钻孔统计、`patterns.json` 24 焊盘 / 0 差异 / status matched 全部实测登记。**2.60 mm 基线含义仍未确认**（`baseline_meaning_confirmed=false`）。
- LED1：`angle=180`、公共阴极 1–3 脚接地、4–6 脚 G/R/B 与 R6/R7/R8 对应、22 处 Arial 丝印、`patterns` 差异 0；**`steel_stencil_layer_present=false`**（cam.json 无钢网层）。
- SW1/SW2：脚网映射、`tool_gap_mm` 7.0104 / 4.0386、`edge_mm` 4.6788、邻居对象。
- C1/C3：4.7×0.90=4.23 µF / 100÷4.23=**23.64%**、10×0.90=9.00 µF / **11.11%**，`matches_published=true`；`effective_uf` 保持 null。

## 外部查证（`external_sources.json`）

- 韩荣厂家图纸 OCR 文本（`hroparts.com/item/filedown.asp?...id=4928`）同图出现 `PCB EDGE`、`8.64`、`2.60±0.1`、`3.80±0.1`、`4*1.20` 等 —— **证明图纸确有 2.60 基线且存在板边标注，但 OCR 丢失尺寸箭头对应关系，不能证明 2.60 是否指板边、也不能证明镀后槽宽与插合深度**。WebFetch 取该 PDF 原文失败，未重试、未换 shell、未绕过。
- Samsung 官方 `CL21A106KAYNNN` 产品页确认料号族、10 µF/25 V/X5R/0805，且列有 **DC Bias Characteristics**（LCR meter 1 kHz 1 Vrms）、**Bias TCC**（12.5 Vdc）、TCC 图表 —— **定位到官方图表入口与测量条件，但未取得逐点曲线数值，故不得填 `effective_uf`**。
- 另登记嘉立创 C283540 器件页、element14 CL21A475KAQNNNE 页作为料号/规格佐证，并逐条写明 `cannot_prove`。

## 门禁与反例

`contest/BoardCraft/tools/check_preflight_closure.py`（纯标准库）校验信封/绑定 SHA 新鲜度、四组与 16 项字段完整、状态自洽，以及**核心防伪造规则**：`measurement`/`physical_sample`/`supplier_confirmation`/`assembly_document` 类判据不得由设计复算或资料页冒充 closed，关闭需带 `signer`/`date`/`original_sha256` 的 attestation；`expected_exit_now` 与真实关闭状态绑定；未全 closed 时 `production_release`/`hardware_tested` 必须为 false；外部输入清单须覆盖所有 partial/blocked 项。

- 真实契约 baseline **PASS**（`gate_result.json`）。
- `probe_negative.py`：**16/16 反例按预期拒绝** + 1 正对照；含"高信任判据无 attestation 声称关闭""用设计证据冒充""partial 提为 closed""blocked 塞假 attestation""退出码造假""生产状态造假""SHA 过期""外部输入覆盖不足"等。
- `probe_rule_gate.py`：**11/11 反例** + 1 正对照，验证规则门禁对 P1-1 入口/契约缺项报错而非静默（隔离骨架，真实门禁子进程）。
- `tests/test_check_preflight_closure.py`：自包含合成夹具 10 项单测，纳入回归，另一台机无需 runs 目录或几何工具链即可重放。
- 全套回归 **244 项 OK**（70.810s）；规则门禁、V07 stage final、V09 门禁、closure 门禁、`pulse_preflight.py --r2 --check`、`quality.py --check`、`electrical.py --check` 全通过；`--r2 --require-ready` 实测**退出 2**；`doctor connected:true`。

## 剩余外部输入（6 类，须由对应责任方提供）

1. 连接器供应商/厂家 AE：2.60 mm 基线定义与公差带、配合尺寸、推荐插合深度（U1/U3）
2. PCB 板厂：镀后成品槽宽公差与阻焊/钢网能力版本（U2/L2）
3. 贴片厂/钢网厂：钢网开口图、1:1 贴装图、首件贴片极性照片（L2/U4b/S2）
4. 样件装配/结构：插合深度、本体外伸、焊端重叠、按压空间与触点方向实测记录（U3/U4b/S2）
5. 样机实测：3.3 V/560 Ω 三色电流与可辨识性、最差工况有效容量、启动与负载阶跃波形（L3/C1c/C1d）
6. 器件厂家/采购：两个精确料号的 DC Bias/TCC/老化逐点曲线或 PDF 原件 + 页码 + SHA-256（C1b/C1c）

全部 16 项 closed 且高信任类带 attestation 后，才由提交人正式改写 `preflight.json` 的 `production_release`/`status` 并重放 `--require-ready`；契约列出 4 条禁止捷径。

## 边界

未改 `preflight.json`、`bom.json`、`purchase.csv`、工程 PCB、`pulse_preflight.py` 与全局 Skill/安全策略；新增证据与工具均为追加。设计侧复算与公开资料入口**不构成共同制造条件**；共同制造条件仍需板厂/装配厂能力版本与双方确认。P1-1 的四组实质关闭、BLUE 近端回流场求解、实测/EMC 认证/热实测/DFM、`ranking_blockers`、材料归属授权与 `SOURCES.md` 澄清、组织意义上的独立复核仍待处理。生产 HOLD、不排名、分差 null。**未提交、未推送**。

复现：`PYTHONPATH=E:/Temp/BoardCraftGeometry python -B build_closure.py`（幂等），随后 `python -B probe_negative.py`、`python -B probe_rule_gate.py` 与门禁命令。
