BoardCraft 工程评审体验升级 v1.1
打开 index.html。建议在完整项目中替换原 review 目录。
本包不含 examples 工程资源；原生工程链接和逐帧回放依赖原仓库。
主要修改 index.html / style.css / app.js。未改变 data.js 或其他证据数据。
浏览器交互验收需在本地完成。

2027-01-02 补充：examples 下 178 张回放帧 PNG 与 24 个 GIF 已按 manifest.json 的 sha256 逐帧校验恢复（0 失配）；app.js 已扩展为全部 7 个案例提供「布线图 / 原理图 / PCB 回放」三模式；Chrome --headless=new --no-sandbox 浏览器交互验收已通过（7 案例 × 3 模式 = 21/21 视图真实加载，0 失败）。
