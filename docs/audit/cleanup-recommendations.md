# 清理建议（Phase 1 只读建议，未执行任何删除）

| 分类 | 名称 | 文件数 | 体积 | 处理原则 |
| --- | --- | ---: | ---: | --- |
| A | CORE_SOURCE | 51 | 545.08 KB | 保留 |
| B | CORE_CONFIG | 28 | 1.59 MB | 保留 |
| C | AGENT_SKILL | 34 | 287.31 KB | 保留/复核口径 |
| D | REQUIRED_TEST | 33 | 3.41 MB | 保留 |
| E | ACCEPTANCE_EVIDENCE | 62 | 6.56 MB | 保留 |
| F | REPRESENTATIVE_EXAMPLE | 531 | 127.90 MB | 保留并复验 |
| G | HISTORICAL_EVIDENCE | 1586 | 185.76 MB | 归档保留，勿删历史 |
| H | DEMO_ASSET | 10 | 9.73 MB | 精选保留，大视频可外链 |
| I | GENERATED_ARTIFACT | 162 | 22.51 MB | 评估可重建性后移出主仓 |
| K | THIRD_PARTY_ASSET | 36 | 511.58 KB | 核对许可证后保留/归档 |
| L | UNKNOWN_REVIEW | 1 | 9.90 KB | REVIEW_REQUIRED，禁止直接删除 |

## 建议优先级（全部需 Phase 3 用户确认）

1. **I / GENERATED_ARTIFACT（162 个已忽略产物）与 J / CACHE_TEMP（当前 0 个）**：先核对代码/README/测试引用与可重建性，再清理；不按扩展名一刀切。
2. **重复文件（SHA256 精确重复）**：共 133 组、约 43.50 MB；需逐组判断是否为证据引用副本，禁止自动去重。
3. **演示视频/逐帧 PNG**：逐案例保留必要演示，不同时保留大量重复帧与成片；重要证据必须保留结构化 JSON。
4. **EDA 工程（.eprj3/.epcb2/.esch2）**：按 §4.2 逐项分析主案例可打开性与依赖关系，不得仅按体积删除。
5. **Git 历史**：本轮不重写历史；若需历史瘦身，单独输出 Git 对象分析与 LFS 建议等待批准。
6. **既有未提交删除（245 项）**：属于用户既有工作，纳入 Phase 3 确认清单，本轮不复核删除、不提交、不回退。
