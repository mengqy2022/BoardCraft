# 演示视频提交清单（C11 · 待本人操作）

> **口径时点**：2027-01-02 17:28（B 站已发布，BV17RmMzsEWs）。视频文件属本人本地归档，**不在公开仓**；公开仓只保留说明、脚本与 B 站链接，见 [视频说明](../视频/视频说明.md)、[视频脚本](../视频/视频脚本.md)、[评审指南](../评审指南.md)。
> **官方依据**：活动页与官方 FAQ 五·09「发布作品演示视频时，可以 @嘉立创 EDA」「公开展示不替代赛事页面的正式提交」，见 [官方规则原件与条款摘录](official-rules-archive.md)。

## 1. 主片规格（已核验）

| 项 | 值 |
|---|---|
| 文件 | `E:/BoardCraft-Local-Evidence-20261230/BoardCraft_v3_视觉整改交付包/BoardCraft_v3_static_background.mp4`（本地归档，不在公开仓） |
| 时长 / 分辨率 | 223.916667 秒 / 1920×1080 |
| 编码 | H.264 + AAC 48 kHz stereo，中文配音与烧录字幕，5374 帧，82,978,967 B |
| 主片 SHA-256 | `e41ed54ee7ee4a424cfe3c4b851aa9e69a9e6854bef73dfe96ada92360c78e9e`（完整 8 文件登记见交付包 `现行发布基线_SHA登记.md`） |
| 现行封面 | `BoardCraft_v3_clean_cover.png`（1920×1080，SHA-256 `a4eaeb60875cf526ac2eff3ad44212296d5ae8c970187a9e20520acd6d8426dd`；通用副本 `BoardCraft_v3_clean_cover.jpg` SHA-256 `e2559eff280ead441ed44901cadc21c67b8bdb9f4d3afc62fed3cc2378ad49e5`） |
| 内容 | 真实 D 例错网开屏动画引出「BoardCraft 板匠」、真实浏览器交互与 CLI 实录、一键部署与使用说明、赛事话题 `#嘉立创EDA AI生态热身赛`；封面重排 + 静态深蓝渐变背景，AAC 音轨流复制自初版 v3（MD5 `417e4b364a0e02002edaf93d43e208e3` 一致），旁白字幕时间轴未改 |
| 核验 | 初版 v3 已通过 Phase 4 复检 PASS / Phase 5 放行；2027-01-02 视觉整改实测 ffprobe 参数、8 文件 SHA 与音频流复制一致性；本次未逐帧逐字重新听审。历史 v1 (`0a52162b…68c7`)、初版 v3 (`c6df7348…acf4cff`)、55.4 秒 `assets/boardcraft-contest.mp4` 与 GIF 保留为历史归档，非现行发布主片 |
| 生成脚本 | `scripts/render_software_intro.py`（公开仓内，权威旁白文本） |

## 2. 发布动作（本人完成）

1. 将主片上传 **Bilibili**（封面 `BoardCraft_v3_clean_cover.png` 或 `BoardCraft_v3_clean_cover.jpg`，标签栏填 `#嘉立创EDA AI生态热身赛`），标题、简介与投稿栏位见本地归档 `E:/BoardCraft-Local-Evidence-20261230/赛事交付包/C11_视频发布包/v3/发布简介_Bilibili_v3.txt`、`发布文案_v3.md`（不在公开仓）。**视频文件不进 GitHub 公开仓**，GitHub 侧只提供说明与 B 站链接。
2. ✅ B 站已发布并回填：[https://www.bilibili.com/video/BV17RmMzsEWs/](https://www.bilibili.com/video/BV17RmMzsEWs/)（BV17RmMzsEWs，2027-01-02 17:09:21），[README.md](../../README.md) 顶部与第 3 节、[视频说明](../视频/视频说明.md)、[提交清单](submission-checklist.md) 与本文件已同步；**下一步**：在赛事活动页以**独立视频链接字段**提交该链接并留存回执（不要把 B 站公开演示或 GitHub 链接替代赛事页正式提交）。
3. 按官方 FAQ 五·09 在简介/动态中保留 `@嘉立创 EDA`（B 站能否直接 @ 到官方账号以平台实操为准，无法 @ 时保留文字并截图归档）；公开展示**不替代**赛事页面正式提交，两者都要完成。
4. 提交截止 **2027-02-12**；提交后把 BV 号、公开链接、发布时间与截图归档到本人记录，并同步更新 [目标验收表](../赛事/目标验收表.md) G-07 与根 `HANDOFF.md`。

## 3. 合规校验

| 检查项 | 状态 |
|---|---|
| 画面均为真实 EDA 操作与真实浏览器/CLI 实录 | 已核验（抽帧） |
| 不虚构功能、不把未执行项剪成通过 | 已核验，主片口径与 [能力边界与功能状态](../能力边界与功能状态.md) 一致 |
| README 与视频说明话题一致 | 已核验，两处保留 `#嘉立创EDA AI生态热身赛` |
| 素材来源与许可披露 | 见 [SOURCES.md](../SOURCES.md) |
| B 站公开演示已发布 | **PASS** — https://www.bilibili.com/video/BV17RmMzsEWs/（BV17RmMzsEWs，2027-01-02 17:09:21，页面标题与话题实测） |
| 视频链接在赛事页正式发布 | **NOT_EXECUTED（C11，待本人；截止 2027-02-12）** |
