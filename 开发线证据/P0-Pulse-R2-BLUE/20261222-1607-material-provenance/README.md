# 2026-12-22 16:07 · P0「确认材料归属与评审可访问性」核对

用户指令：按 1+4 来，先做「确认材料归属与评审可访问性」。本轮只做第 1 项，第 4 项（补交 7 个实例 E evidence JSON）留待下一步。

依据 ROADMAP「工程与参赛准备」P0 第 3 行验收方法：**核对原题的再分发条款，区分设计文件和截图。定稿时记录提交 SHA，使用无登录客户端从公开源重新下载、播放视频和运行演示。**

本轮为纯离线/只读合规核对：未改候选 26、原版、工具源码、全局 Skill、宿主安全策略；未执行 git 提交/推送；未实际播放视频画面。

## 一、原题再分发条款核对

### 官方规则（已取得原文）
来源：[EDA AI工具开发生态热身赛 FAQ](https://oshwhub.com/article/article_lmhssouw)（更新 2026-12-08）、[灵感库/活动说明](https://oshwhub.com/article/article_lmecuseu)、[活动页](https://activity.jlc-bbs.com/activity-detail/26120400562)。

- FAQ 四·10 原文：「开发期间可使用私有仓库，提交作品时须在 GitHub 公开源码，并确保评审期间可访问。GitLab、Codeberg 等平台不能替代 GitHub 作为正式交付平台。**赛事不指定某一种开源协议，但不接受仅以闭源形式交付的作品。**」
- FAQ 五·05：「立项完赛后可用于参加挑战杯、三创赛等赛事吗？答 可以的，**知识产权归作者所有**。」
- FAQ 五·07：「允许部分闭源吗？答 **不允许**。」FAQ 五·02：「赛事要求**必须开源交付**」。
- 灵感库「01 · 开源交付」：「项目提交后，应确保仓库及相关材料在赛事评审期间正常访问」「开源材料 提供中文 README 和目标验收表」「复现说明 仓库须包含至少 3 个可运行的测试案例」「统一参赛话题」。

### 结论
赛事规则要求**参赛作品**在 GitHub 公开交付、不指定协议、知识产权归作者所有；**未提供 D/E 练习题、考试原题包的再分发授权条款**。`docs/SOURCES.md` 现有谨慎声明（「未找到可独立确认的原题开源许可文本」「本文不授予超出权利人授权的再分发权」）与官方规则一致，继续成立。仓库内 `references/cert-exam-rules.md` 与 `输入资料/_extract/考试说明.md` 中**无版权/再分发条款文本**，只有设计规则与考试说明正文。

### 新发现：声明口径与公开仓库实际内容存在范围差异（需提交人确认，未擅自处理）
`docs/SOURCES.md` 写「未将原题包、供应商 PDF 或私人备份作为发布包提供」，但公开 GitHub `main` 分支**实际跟踪并发布** `examples/E_STM32G474RET6/输入资料/` 下 9 个文件：

| 文件 | 类型 | 远端 blob 大小 |
| --- | --- | --- |
| `PCB Layout 工程师（初级）专业技术证书考试说明.pdf` | 原题 PDF | 236,910 B |
| `原理图.pdf` | 原题 PDF | 231,998 B |
| `物料清单 .xlsx` | 原题 BOM | 12,243 B |
| `_extract/sch_pages/page-0001.png` | 原题页面截图派生 | 605,777 B |
| `_extract/原理图.md`、`_extract/考试说明.md` | 提取文本派生 | 6,425 / 11,340 B |
| `_extract/sch_png.log`、`原理图.log`、`考试说明.log` | 提取日志 | 0 / 102 / 101 B |

即「发布包」若指 ZIP 交付包则声明成立；若指公开 Git 仓库，则声明需澄清。这属于**材料归属范围待确认项**，不是已判定的违规：不擅自删除文件、不改写合规声明、不替提交人认定授权。建议向原题权利人/主办方确认再分发范围后再决定保留、移除或改写声明。

## 二、区分设计文件与截图（`git ls-files`，共 1668 个被跟踪文件）

| 类别 | 扩展名与数量 | 说明 |
| --- | --- | --- |
| 原生设计/工程文件 | `.epcb2` 38、`.eprj3` 21、`.esch2` 25、`.ecfg` 24、`.epan2` 10、`.gbl` 5、`.net` 1、`.csv` 8、`.c/.cpp/.ld` 3 | 约 135 个，是复现工程与规则配置的主体 |
| 规则/证据/代码/文档 | `.json` 431、`.js` 416、`.py` 137、`.md` 104、`.html` 12、`.txt` 21、`.out` 44、`.raw` 15 等 | 自有开发内容，按 CC BY-SA 4.0 |
| 截图与演示产物 | `.png` 289、`.gif` 39、`.mp4` 5、`.jpg` 2、`.svg` 2 | 约 337 个；`视频说明.md` 明确 4 个资产 mp4 由浏览器截帧合成，`gif_frames/`、`frames/` 为过程回放帧 |
| 原题包及派生 | 2 `.pdf` + 1 `.xlsx` + 9 个目录下派生文件 | 见上表，第三方输入资料，非原创设计文件 |

关键区分：`输入资料/_extract/` 下的 `.md`/`.png` 是**从原题 PDF 提取的派生物**，不是原创设计文件；`assets/` 下 mp4 与 `review/` 下 PNG/GIF 是**演示/截图产物**，不是设计源文件。建议在 `SOURCES.md` 或单独清单中把「原创设计文件 / 演示截图 / 第三方输入资料」三类显式分列（属文档改动，待用户确认后执行）。

许可现状：`LICENSE.txt` 明确 `SPDX-License-Identifier: CC-BY-SA-4.0`，保留底座署名，厂商资料与外部插件不在许可范围；C 例另带 `LICENSES/GPL-3.0.txt`。GitHub API 返回 `license = Other / NOASSERTION`（未自动识别，因 LICENSE.txt 为自定义声明文本），是否补标准 LICENSE 文件待定。

## 三、定稿提交 SHA 与评审可访问性（无登录客户端）

**定稿提交 SHA**：`9413a8c5dba4aabd062ef87d903a44a3e465bf58`（`HEAD` = 本地 `origin/main` = `git ls-remote` 远端 `refs/heads/main` 三者一致），远端 `pushed_at = 2026-12-22T07:47:42Z`。

无凭据 `curl` 核验（首次被 Windows `schannel: CRYPT_E_NO_REVOCATION_CHECK` 阻断 `http=000`，改用客户端选项 `--ssl-no-revoke` 后成功；未改宿主安全策略、未绕过黑名单）：

| 核验 | 结果 |
| --- | --- |
| `raw.githubusercontent.com/.../assets/boardcraft-contest.mp4` | http 200，1,324,579 B，sha256 `376fbfe7d7f3676e5098250828a4799fc4d60908604b560abb2067dd41f7a7d1` 与本地**完全一致**；魔数 `ftypisom`，MP4 容器有效 |
| `github.com/.../archive/refs/heads/main.zip` | http 200，188,795,848 B，`PK\x03\x04`；解压 1846 条目至 `E:/Temp/BC-material-check-1607/checkout` |
| 从**公开副本**运行 `tools/judge_demo.py` | 退出 0；六套快照、D 检出 `GROUND_TO_POSITIVE U6.7 VSS/VSSA -> +3V3`、D fix 接 GND、E 的 PWR_Class；`Demo verified. PCB-V07 blocked on all six. No live DRC.` |
| 本地工作副本运行 `tools/judge_demo.py` | 退出 0，输出与公开副本一致 |
| `api.github.com/repos/mengqy2022/BoardCraft` | http 200；`private=false`、`created_at=2026-12-11T07:32:43Z`、`pushed_at=2026-12-22T07:47:42Z`、`default_branch=main`、`license=Other/NOASSERTION` |

**未验证**：未调用 GUI 播放器实际播放视频画面（仅验证公开源可下载、字节一致、容器有效）；视频规格与录制方法见 `视频说明.md`。未做无登录客户端在浏览器中的人工点击演示；`judge_demo.py` 是文档指定的可运行演示命令。

## 四、判定与下一步

- 本项 P0 的**可核验部分已完成并留证**：官方条款口径明确、设计/截图/第三方输入三类已区分、提交 SHA 已记录、无登录公开源重新下载 + 视频可访问 + 演示运行通过。
- **材料归属本身仍未关闭**：① D/E 原题包再分发授权无独立确认文本；② 公开仓库实际含原题 PDF/BOM，与 `SOURCES.md` 口径存在范围差异，需提交人/主办方确认；③ 未实际播放视频；④ GitHub 许可识别为 NOASSERTION。
- 下一步（按用户 1+4）：先做第 4 项补交 7 个实例 E evidence JSON，修复 `repro_codex/checks.py` 在干净 clone 后缺 `最终PCB核验.json` 的问题；材料归属的授权确认与声明澄清作为独立决策项单独提出，不擅自改合规文件。

## 五、边界

生产 HOLD、不排名、分差 null；CLI live 仍被 `WMIC.exe` 黑名单阻断；V07/V09 仍 BLOCKED；`counts_collision` 结构性残留未修；候选 26、原版、工具源码未改；未提交、未推送。
