# 命令与输出留证（2026-12-22 16:07）

## 1. 仓库与远端状态
```
git -C contest/BoardCraft status -sb          -> ## main...origin/main
git -C contest/BoardCraft rev-parse HEAD      -> 9413a8c5dba4aabd062ef87d903a44a3e465bf58
git -C contest/BoardCraft rev-parse origin/main -> 9413a8c5dba4aabd062ef87d903a44a3e465bf58
git -C contest/BoardCraft ls-remote origin refs/heads/main -> 9413a8c5... refs/heads/main
git -C contest/BoardCraft ls-files | wc -l    -> 1668
```

## 2. 设计文件 / 截图分类（`git ls-files` 按扩展名统计）
```
.json 431  .js 416  .png 289  .py 137  .md 104  .out 44  .gif 39  .epcb2 38
.esch2 25  .ecfg 24  .txt 21  .eprj3 21  .raw 15  .html 12  .epan2 10
.csv 8  .mp4 5  .gbl 5  .log 4  .css 3  (no ext) 2  .svg 2  .jpg 2
.pdf 2  .zip 2  .yml 1  .miora 1  .net 1  .xlsx 1  .ld 1  .c 1  .cpp 1
TOTAL 1668
```

## 3. 原题包文件（远端 tree 实测）
```
git -C contest/BoardCraft ls-tree -r -l origin/main -- examples/E_STM32G474RET6/输入资料
100644 blob 40ae589c... 236910  PCB Layout 工程师（初级）专业技术证书考试说明.pdf
100644 blob fda1eb3a... 231998  原理图.pdf
100644 blob 14f8fd89...  12243  物料清单 .xlsx
100644 blob 1a0887a0... 605777  _extract/sch_pages/page-0001.png
... 共 9 个文件
```
`grep -nEi "版权|著作权|许可|授权|再分发|转载|复制|公开|保密|知识产权|不得"` 对
`references/cert-exam-rules.md` 与 `输入资料/_extract/考试说明.md`：仅命中设计规则中的「不得」，**无版权/再分发条款**。

## 4. 官方 FAQ 条款（WebFetch，https://oshwhub.com/article/article_lmhssouw）
```
四·10 开发期间可使用私有仓库，提交作品时须在 GitHub 公开源码，并确保评审期间可访问。
      赛事不指定某一种开源协议，但不接受仅以闭源形式交付的作品。
五·05 立项完赛后可用于参加挑战杯、三创赛等赛事吗？答 可以的，知识产权归作者所有。
五·07 允许部分闭源吗？答 不允许。
五·02 赛事要求必须开源交付（不开源影响社区影响力分数），开发时可不开源。
```

## 5. 无登录客户端公开源核验（curl，无凭据）
首次尝试：
```
curl -sS -L https://raw.githubusercontent.com/.../boardcraft-contest.mp4
  -> curl: (35) schannel: ... CRYPT_E_NO_REVOCATION_CHECK (0x80092012)，http=000 size=0
```
改用客户端选项后：
```
curl -sS -L --ssl-no-revoke -o boardcraft-contest.mp4 -w "..." <raw mp4>
  -> video http=200 size=1324579 type=application/octet-stream
sha256sum 本地 assets/boardcraft-contest.mp4
  -> 376fbfe7d7f3676e5098250828a4799fc4d60908604b560abb2067dd41f7a7d1
sha256sum 下载副本
  -> 376fbfe7d7f3676e5098250828a4799fc4d60908604b560abb2067dd41f7a7d1  (一致)
head -c 16 -> 00 00 00 20 66 74 79 70 69 73 6f 6d 00 00 02 00  (ftypisom)

curl -sS -L --ssl-no-revoke -r 0-1023 <github archive main.zip>
  -> zip http=200 size=188795848 type=application/zip
head -c 8 -> 50 4b 03 04 0a 00 00 00  (PK\x03\x04)

curl -sS -L --ssl-no-revoke https://api.github.com/repos/mengqy2022/BoardCraft
  -> api http=200
  -> {'full_name': 'mengqy2022/BoardCraft', 'private': False,
      'created_at': '2026-12-11T07:32:43Z', 'pushed_at': '2026-12-22T07:47:42Z',
      'default_branch': 'main', 'size': 154455,
      'license': {'key': 'other', 'spdx_id': 'NOASSERTION'}}
```

## 6. 从公开副本运行演示
```
python -B -c "zipfile.ZipFile(...).extractall('E:/Temp/BC-material-check-1607/checkout')"
  -> extracted 1846 entries in 3.2 s
cd E:/Temp/BC-material-check-1607/checkout/BoardCraft-main
python -B tools/judge_demo.py
  -> case pins PCB DRC rats SCH warns frames: A 14/0/0/1/17, B 64/0/0/4/23,
     C 174/0/0/4/23, D 228/0/0/1/23, E 271/0/0/0/23, D_U6_GND 228/0/0/1/23
     D GROUND_TO_POSITIVE U6.7 VSS/VSSA -> +3V3
     D fix U6.7 VSS/VSSA -> GND
     E PWR_Class / 7 nets / Track PWR
     Demo verified. PCB-V07 blocked on all six. No live DRC.
  -> exit=0
本地工作副本 python -B tools/judge_demo.py -> exit=0，输出一致
```

## 7. 其他只读核对
```
python -B tools/pulse_preflight.py --r2 --require-ready
  -> Pulse R2 | drawing comparison reproducible | production HOLD
     USB1 插合深度 / LED1 RGB 亮度与钢网 / SW1,SW2 按键装配 / C1,C3 稳压器有效电容
  -> exit=2
```
