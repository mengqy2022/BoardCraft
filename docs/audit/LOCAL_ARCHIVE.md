# 本地归档说明（公开仓不含大体量证据与视频）

按赛事提交表单口径，BoardCraft 的 **GitHub 公开仓库地址** 与 **项目演示视频链接** 是两个独立字段；视频链接不限平台，因此公开仓只保留必须代码源、核心配置、测试与三个核心案例主工程。演示视频、逐帧证据、开发线归档与扩展案例快照全部保存在本地归档，未删除、未销毁。

- 本地归档路径：`E:\BoardCraft-Local-Evidence-20261230\`（按原相对目录镜像，1775 文件 / 316.64 MB）
- Phase 0 完整备份（含 `.git` 与全部未提交改动）：`E:\Temp\BoardCraft-Phase0-Backup-20261230-110641\BoardCraft`（570 MB）
- 公开仓工作区（不含 `.git`）：759 文件 / 42.17 MB；`.git` 207.29 MB 仍含历史对象，浅克隆可用 `git clone --depth 1 https://github.com/mengqy2022/BoardCraft.git`。

## 归档内容
- 6 个演示 MP4（12.12 MB，含现行主片 `assets/boardcraft-software-intro.mp4`）
- 39 个 GIF（110.11 MB）与 238 个 `gif_frames/` 逐帧 PNG（42.89 MB，含逐帧 SHA 清单）
- `开发线证据/` 844 文件 / 89.01 MB（与开发线真源逐字节一致）
- 扩展案例 A/C/E/F_Pulse 与 B/D/F_Pulse_R2 的过程证据、快照、仿真中间文件（`.58`/`.msh`/`.elements`/`.nodes` 等）

## 恢复完整验证环境
把 `E:\BoardCraft-Local-Evidence-20261230\` 下的全部文件按原相对路径复制回 BoardCraft 仓库根目录即可恢复 Phase 3 前的文件树；随后可运行完整 298/298 单测与 14 项 CI 主检查。详见 [Phase 3 报告](phase3-report.md)。

## 链接口径
公开仓 Markdown 中原本指向本地归档文件的 221 处相对链接已降级为保留原始路径的纯文本标注「（本地归档：…）」，未改动任何历史时间、SHA、结论或日志原文；仓内剩余 Markdown 链接 0 断链。
