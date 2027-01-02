BoardCraft 工程评审体验升级 v1.1
打开 index.html。建议在完整项目中替换原 review 目录。
本包不含 examples 工程资源；原生工程链接和逐帧回放依赖原仓库。
主要修改 index.html / style.css / app.js。未改变 data.js 或其他证据数据。
浏览器交互验收需在本地完成。

2027-01-02 补充：examples 下 178 张回放帧 PNG 与 24 个 GIF 已按 manifest.json 的 sha256 逐帧校验恢复（0 失配）；app.js 已扩展为全部 7 个案例提供「布线图 / 原理图 / PCB 回放」三模式；Chrome --headless=new --no-sandbox 浏览器交互验收已通过（7 案例 × 3 模式 = 21/21 视图真实加载，0 失败）。

2027-01-02 14:50 补充：右侧栏 tab 导航按原创案例 F 对齐——历史快照 A/B/C/D/E/D′ 补齐「门禁 / 投板前 / 去耦 / 分项 / 器件 / 体验」并保留「基线对比」共 7 个 tab；历史快照新增面板仅依据真实证据如实标注未提供对应结构化数据（不伪造通过），门禁摘要补「9 组门禁（不含工程证据链）、CLI 副本复查未提供、生产放行未授权」。CDP 逐项点击验证历史 7 + 原创 6 个 tab 全部正常渲染、0 JS 异常。

2027-01-02 15:30 补充：历史快照 A/B/C/D/E/D′ 的布线图已统一为原创案例 F 同款深色板面矢量交互视图。新增 tools/build_review_v12_scenes.py 从各案例原生 PCB1.epcb2 抽取真实坐标（layer 11 板框 + PAD_NET + LINE + VIA + STRING/ATTR）写入 data.js 的 scene / scene_meta；C、E 的原生文件按 Phase 3 归档路径从本地证据目录读取，D、D′ 各 4 个焊盘因封装库缺项按原样跳过并在说明中标注，不伪造几何。app.js 的 draw() 改为按各案例真实板框自适应 viewBox、按层着色、支持网络高亮与位号点击定位；器件面板同步提供历史快照的位号/网络交互查询。CDP 逐案例验证 7/7 案例矢量 SVG 渲染、网络高亮、位号定位、三模式切换，0 JS 异常；统一自检 8/8 PASS。

2027-01-02 18:50 补充：新增「评委 3 分钟导览」引导层（index.html 的 #tourBtn / #tourBar、style.css 的 .tour、app.js 的 TOUR 与 tourGo/tourToggle）。默认收起，不干扰原有交互与 hash 路由；展开后按「① D 例错网（DRC 0/飞线 0 仍检出 U6.7 错接 +3V3）→ ② F R1/R2 焊盘对照 → ③ 去耦铜路追踪 → ④ 故障实验室」四步驱动现有真实证据视图。CDP 逐项点击验证 14/14 PASS、0 JS 异常；review/ 与 review_v1.2/ 逐文件一致。

2027-01-02 19:05 补充：评审页首屏新增「一图看懂 BoardCraft 检查链路」可点击流程图（index.html #flowBar/#flowTrack/#flowDetail、style.css .flow*、app.js FLOW 渲染与 flowShow/flowJump）。新增 tools/build_review_flow.py 从 profiles/rule_check_map.json 派生 review/flow-data.js 与 review_v1.2/flow-data.js，真实数据为 86 条规则（目录 68 + 考证 17 + 补充 PCB-R07）、9 条机械判据（offline 6 / live 2 / evidence 1，其余 77 条 manual）、规则前缀与模块分布及源文件 SHA；四节点「任务路由 → 机械判据 → 证据阻断 → 可点击验证」均可点击展开明细，并直达 D 例 U6.7 错网门禁（pcb_drc=0、ratlines=0 仍 failed/blocked）、规则映射 JSON、故障实验室与 3 分钟导览。CDP 逐项点击验证 23/23 PASS、0 JS 异常，原有 14 项导览与 hash 路由不变；review/ 与 review_v1.2/ 逐文件一致。

2027-01-02 21:30 补充：按用户要求去掉 GitHub 上重复的两版评审页，删除 `review_v1.2/`，`review/` 成为唯一且最新版评审页入口（内容即原 v1.2 全部能力：7 案例三模式、原生坐标矢量布线图、评委 3 分钟导览、首屏可点击检查链路流程图、故障实验室）。同步更新 `.gitattributes`、`tools/build_review_flow.py`、`tools/build_review_v12_scenes.py` 指向唯一目录；上方历史段落中的 `review_v1.2` 为当时口径留痕，不改写。CDP 23/23 PASS、0 JS 异常。
