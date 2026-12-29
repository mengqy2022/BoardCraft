# P0.3 第二方复核流程恢复：两个修复门禁重跑

- 时间：2026-12-22 15:20 GMT+8（UTC 07:20Z）。
- 复核主体：WorkBuddy，按**第二方流程**执行——隔离副本、独立探针、原始 JSON 留证；**不是 Codex 跨主体独立复核**，不替代用户另行指定的第三方。
- 范围：仅重跑第三轮红队挖出并修复的两个门禁：① Gerber 焊盘 aperture/shape/size 核对；② CLI 声明 `summary` 时拒绝 `null`。
- 约束：候选 26、原版、既有运行证据未改；未重布、未降门槛、未改安全策略、未关用户 EDA 窗口、未关机；本轮未修改工具源码，只新增复核证据并同步交接文档。

## 一、隔离环境与证据绑定

- 独立副本：`E:\Temp\BC-secondparty-jI7wH8\BoardCraft`，从当前 `contest/BoardCraft` 整体复制。
- 副本内 `tests/`、`tools/` 无工作区 `runs/` 依赖（grep 检查为空）。
- 工具与夹具 SHA-256（源目录与副本一致）：

| 文件 | SHA-256 |
|---|---|
| `tools/eda_cli.py` | `4d8338e3fbf453300c39230e1e377c8603f59a10b1ffcc526b534c8564db4ee9` |
| `tools/gerber_consistency.py` | `e40945b0780e8aee2dc1b90453326f7e89d75bb323a656f35ac8d09290504890` |
| `tests/test_p03_gates.py` | `9c2b584f563b412fa5a642765ec47f79f56da71a308d792aaf56fde96fd86c43` |
| `tests/fixtures/p03/PCB_B.epcb2` | `0343af426f904608dfe89237bf2e5e55cf64f45fbb28be10b7ca43bf26b0cf26` |
| `tests/fixtures/p03/B-bottom.GBL` | `c5227678785c557e00889d49690e6dca75774329e96247e1bb519faa5e75ed91` |

## 二、独立探针方法

探针 `probes/second_party_probe.py` 不复用 `tests/test_p03_gates.py` 的断言路径，直接构造新信封和新 Gerber ZIP 副本调用工具函数：

- CLI：构造 `summary=null` 与合法 `summary={"error":0,"warning":0}` 两个信封，调用 `eda_cli.check(..., FORMAT_EXPECT)`。
- Gerber：以 `PCB_B.epcb2` + `B-bottom.GBL` 为干净基线，生成 4 个单变量反例：
  1. `aperture_id_16_to_12`：Pad 段 D16 改 D12；
  2. `aperture_size_c16_1p7_to_2p2`：D16 圆 aperture 直径 1.7→2.2 mm；
  3. `pad_shape_d14_to_d16`：Pad 段 D14（矩形）改 D16（圆）；
  4. `aperture_shape_r14_to_c14`：D14 定义由 R 改 C。
- 所有反例只写入临时目录；原始夹具只读。

## 三、重跑结果

原始机器可读结果：`probes/second-party-results.json`。

### 门禁 1：Gerber 焊盘 aperture/shape/size

- 干净基线：`pass_gate=true`，`failures=[]`，48 via、20 Gerber pad flash 对 20 native bottom pad。
- 4 个反例全部 `pass_gate=false` 且 `failures=["pad_aperture_mismatch"]`：
  - aperture_id 替换：3 个 pad 形状/尺寸不符；
  - aperture 尺寸篡改：9 个 pad 尺寸不符；
  - D14→D16 形状替换：1 个 pad 不符；
  - R14→C14 定义篡改：3 个 pad 不符。
- 判定：**PASS**。

### 门禁 2：CLI `summary=null`

- `summary=null` 被拒，原始消息：`second-party format validate: summary is not an object: None`。
- 合法零计数 summary 被接受，`value.ok=true`，`summary={"error":0,"warning":0}`。
- 判定：**PASS**。

### 补充回归（同一独立副本）

- 定向单测 5 项：`probes/targeted-unittest.log`，`Ran 5 tests ... OK`。
- 全套单测：`probes/full-suite.log`，`Ran 221 tests in 69.256s ... OK`。
- 独立探针总判定：`overall=PASS`。

## 四、边界与未验证项

- 本轮只复核两个工具修复；`counts_collision_mutated_pcb` 仍是**结构性残留**：首检信封没有内容摘要，需上游 CLI 首检契约变更，未修。
- 未重跑 CLI live：本机 `WMIC.exe` 黑名单阻断仍未改变，未重试未绕过。
- 未验证：V07 装配净空/物料依据、V09 PI/SI/EMC/thermal/FAB、共同制造条件、BLUE 近端回流场求解。
- 生产 HOLD、不排名、分差 null。若需要组织意义上的独立复核，仍需 Codex 或用户另行指定的第三方接手。
