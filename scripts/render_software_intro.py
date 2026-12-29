#!/usr/bin/env python3
"""Render the BoardCraft software introduction video from real UI and real CLI output.

Optional runtime deps: websockets (browser capture), edge-tts (Chinese narration).
Without edge-tts the video is produced silent with burned-in Chinese subtitles.
"""
import argparse
import asyncio
from functools import lru_cache
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

W, H, FPS = 1600, 900, 12
BG, PANEL, INK, MUTED, MINT, LINE, AMBER = (
    "#07151e", "#0d212d", "#eff9fb", "#a7c2cf", "#5ef0bf", "#234454", "#ffc17a")
FONT_DIR = Path("C:/Windows/Fonts")
CHROME = Path("C:/Program Files/Google/Chrome/Application/chrome.exe")

CHAPTERS = [
    {
        "tag": "00 / 引子",
        "title": "零错误，不等于没问题",
        "narration": "DRC 零错误、零飞线，就真的没问题吗？"
                     "看 STM32 的地脚 U6.7：原理图和 PCB 都接到了 +3V3。"
                     "规则驱动的逐脚检查把它拦下来——这就是 BoardCraft 板匠，"
                     "让嘉立创 EDA 的工程检查有据可查",
        "scenes": [("intro", "intro_anchor", 1.0)],
    },
    {
        "tag": "01 / 使用场景",
        "title": "AI 画板，怎么验？",
        "narration": "用 AI 画原理图和 PCB，最怕的不是画不出来，而是画完不知道对不对。"
                     "不同模型、不同提示词，结果各不相同。BoardCraft 要解决的，"
                     "就是给 AI 画图留下一套可核验的工程底线。",
        "scenes": [("ui", "ui_home", 1.0)],
    },
    {
        "tag": "02 / 产品定位",
        "title": "规则驱动的工程检查",
        "narration": "BoardCraft 是面向嘉立创 EDA 专业版命令行的规则驱动检查套件。"
                     "八十六条规则映射、九条可机械判定的检查。"
                     "输入是工程与检查清单，输出是结构化报告。",
        "scenes": [("term", "python -B tools/boardcraft.py check --coverage", 0.55),
                   ("term", "python -B tools/boardcraft.py check --list --mechanical", 0.45)],
    },
    {
        "tag": "03 / 真实操作",
        "title": "一条命令，复放六套工程",
        "narration": "一条命令离线复放六套真实工程快照，核对符号脚名、逐脚网表、"
                     "原生 DRC 与飞线，并把检出的错网原样打印；"
                     "另一条命令核对故障实验室的六组隔离场景。",
        "scenes": [("term", "python -B tools/judge_demo.py", 0.58),
                   ("term", "python -B tools/pulse_lab.py --check", 0.42)],
    },
    {
        "tag": "04 / 真实操作",
        "title": "软件界面，逐脚核查",
        "narration": "打开离线评审页，对比 R1 与 R2 的封装修订；"
                     "选中去耦电容，追踪供电铜线与回地过孔；"
                     "拖动温度模拟分压与串口输出；再切到阶段门禁逐项核对。"
                     "这些全是页面上的真实操作，不是静态拼图。",
        "scenes": [("ui", "ui_compare", 0.24), ("ui", "ui_loops", 0.24),
                   ("ui", "ui_sim", 0.22), ("ui", "ui_stage", 0.30)],
    },
    {
        "tag": "05 / 异常处理",
        "title": "注入一处错网",
        "narration": "遇到异常怎么办？在故障实验室注入一处电源错网。"
                     "两张图看起来仍然一致，但独立的引脚要求会直接指出 U2.47 应接 GND；"
                     "点恢复原值，同一项检查随之通过，原工程始终不变。",
        "scenes": [("ui", "lab_baseline", 0.18), ("ui", "lab_inject", 0.52),
                   ("ui", "lab_restore", 0.30)],
    },
    {
        "tag": "06 / 异常处理",
        "title": "缺证据，不冒充通过",
        "narration": "如果输入缺失，或者规则无法机械判定，工具返回 blocked 与 HOLD，"
                     "明确列出需要补充的证据，而不是给出一个虚假的绿灯。"
                     "失败必须可观测，这是第一道底线。",
        "scenes": [("term", "python -B tools/boardcraft.py check --rules PCB-V08", 1.0)],
    },
    {
        "tag": "07 / 完成情况",
        "title": "金标准可判，模型中立",
        "narration": "两百九十三项离线单测、十四条 CI 主检查与独立打包解压全部通过。"
                     "Codex 和 WorkBuddy 分别做过 A 到 E 五套工程："
                     "两者都达到原理图与 PCB DRC 零错误、零飞线，"
                     "但铜线段数、过孔数与布局风格明显不同。"
                     "段数差异来自两套布线器与倒角后处理，不是性能评分；"
                     "按引脚网名、层数、过孔与铜长这些金标准判工程成品，Codex 轮在 B、C、E 更紧凑完整，"
                     "但非盲测且方法不同，不能给模型能力排名。"
                     "BoardCraft 把不同模型拉回同一条可核验基线上。",
        "scenes": [("term", 'python -B -m unittest discover -s tests -p "test_*.py"', 0.30),
                   ("card", "cross_model", 0.70)],
    },
    {
        "tag": "08 / 一键部署",
        "title": "三条命令跑起来",
        "narration": "怎么一键部署和使用？下载仓库后，一条命令装好依赖："
                     "git clone、进入目录、pip install Pillow、Shapely 和 SciPy。"
                     "再用三条最小命令复放测试案例：规则路由 10 项、阶段门槛 1 项、"
                     "原理图 DRC 实证 4 项，全部退出码 0，全量 293 项单测同样通过。"
                     "检查自己的工程用 live 指定工程、新输出目录与 evaluate，"
                     "缺证据返回 HOLD，报告里 production_release 恒为 false。",
        "scenes": [("card", "deploy", 0.50),
                   ("term", "python -B tests/test_route_rules.py", 0.25),
                   ("term", "python -B tools/boardcraft.py live --help", 0.25)],
    },
    {
        "tag": "09 / 入口与边界",
        "title": "让检查有据可查",
        "narration": "BoardCraft 板匠，让嘉立创 EDA 的工程检查有据可查。"
                     "仅提供绘图与静态设计检查，不含实物测试与制造放行。"
                     "完整仓库与复现步骤见 GitHub，#嘉立创EDA AI生态热身赛。",
        "scenes": [("card", "outro", 1.0)],
    },
]


@lru_cache(None)
def font(size, bold=False, mono=False):
    name = "consola.ttf" if mono else "msyhbd.ttc" if bold else "msyh.ttc"
    return ImageFont.truetype(str(FONT_DIR / name), size)


def wrap(draw, value, face, max_width):
    tokens = re.findall(r"[A-Za-z0-9_./#:+\-]+|\s+|.", value, re.S)
    out, line = [], ""
    for tk in tokens:
        if tk == "\n":
            out.append(line.rstrip())
            line = ""
            continue
        trial = line + tk
        if line and draw.textlength(trial, font=face) > max_width:
            out.append(line.rstrip())
            line = tk.lstrip()
        else:
            line = trial
    if line.rstrip():
        out.append(line.rstrip())
    return out


def draw_text(draw, x, y, value, size, color=INK, bold=False, mono=False):
    face = font(size, bold, mono)
    draw.text((x, y), value, fill=color, font=face, anchor="lt")
    return draw.textlength(value, font=face)


def capture_ui():
    import record_pulse as rp

    shots = {}
    with rp.browser(str(CHROME), name="index.html") as page:
        page.send("Emulation.setDeviceMetricsOverride", width=1280, height=760,
                  mobile=False, deviceScaleFactor=1)
        steps = [
            ("ui_home", "selectCase(0,'R1');scrollTo(0,0)"),
            ("ui_compare", "compareRevisions()"),
            ("ui_loops", "showPanel('loops');document.querySelectorAll('#branches button')[0].click()"),
            ("ui_sim", "showPanel('simulate');$('temperature').value=32;$('temperature').oninput()"),
            ("ui_stage", "showPanel('stage');$('stage').value='layout';$('stage').onchange()"),
        ]
        for key, js in steps:
            page.js(js)
            time.sleep(0.18)
            shots[key] = page.shot()

    with rp.browser(str(CHROME), name="lab.html", ready="!!document.querySelector('#lab')") as page:
        page.send("Emulation.setDeviceMetricsOverride", width=1280, height=760,
                  mobile=False, deviceScaleFactor=1)
        for key, js in [("lab_baseline", ""),
                        ("lab_inject", "document.getElementById('inject').click()"),
                        ("lab_restore", "document.getElementById('restore').click()")]:
            if js:
                page.js(js)
                time.sleep(0.15)
            shots[key] = page.shot()
    return shots


def run_command(cmd):
    proc = subprocess.run(cmd, shell=True, cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=180)
    lines = (proc.stdout + proc.stderr).splitlines()
    return ["$ " + cmd] + lines + [f"[exit {proc.returncode}]"]


def terminal_image(lines, progress):
    img = Image.new("RGB", (1280, 760), "#0a1620")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, 1279, 759), radius=14, fill="#0a1620", outline="#2b4c5c", width=2)
    d.rectangle((2, 2, 1277, 54), fill="#122a38")
    for i, c in enumerate(("#ff7b72", "#f2cc60", "#5ef0bf")):
        d.ellipse((24 + i * 26, 20, 38 + i * 26, 34), fill=c)
    draw_text(d, 118, 16, "Terminal  ·  BoardCraft / CLI", 19, MUTED)
    d.line((2, 55, 1277, 55), fill="#2b4c5c", width=2)

    max_lines = 28
    shown = lines[:max_lines]
    total = sum(max(1, len(s)) for s in shown)
    budget = max(1, int(total * min(1.0, progress)))
    y = 76
    for idx, line in enumerate(shown):
        need = max(1, len(line))
        if budget <= 0:
            break
        visible = line if budget >= need else line[:budget]
        cjk = any(ord(ch) > 127 for ch in visible)
        size = 21 if idx == 0 else 19
        if idx == 0:
            draw_text(d, 28, y, visible, size, MINT, mono=not cjk)
        elif line.startswith("[exit "):
            draw_text(d, 28, y, visible, 20, MINT if "exit 0" in line else AMBER, mono=not cjk)
        else:
            draw_text(d, 28, y, visible, size, "#dcecf2", mono=not cjk)
        budget -= need
        y += 26
        if y > 710:
            break
    return img


def intro_frame(progress):
    """Opening animation: real D-case wrong net -> rule scan -> the craft logo."""
    img = Image.new("RGB", (1280, 760), "#0b1c26")
    d = ImageDraw.Draw(img)
    for x in range(0, 1280, 40):
        d.line((x, 0, x, 760), fill="#122b36", width=1)
    for y in range(0, 760, 40):
        d.line((0, y, 1280, y), fill="#122b36", width=1)

    red = "#ff6b6b"
    draw_text(d, 40, 26, "真实反例 · D 例 0–20 mA · U6.7 电源脚错网", 24, MUTED, True)
    d.rounded_rectangle((960, 20, 1240, 62), radius=10, fill="#123038", outline="#2c6c66", width=2)
    draw_text(d, 978, 29, "DRC 0 error · 飞线 0", 20, MINT, True)

    # Left: schematic, right: PCB, both carrying the same wrong net.
    d.rounded_rectangle((36, 92, 616, 520), radius=12, fill=PANEL, outline=LINE, width=2)
    d.rounded_rectangle((664, 92, 1244, 520), radius=12, fill=PANEL, outline=LINE, width=2)
    draw_text(d, 58, 110, "原理图 · U6.7", 22, MINT, True)
    draw_text(d, 686, 110, "PCB · 逐脚网表", 22, MINT, True)

    d.rounded_rectangle((104, 190, 452, 420), radius=8, fill="#102a36", outline="#3b6b7d", width=2)
    draw_text(d, 226, 214, "U6 / STM32", 24, INK, True)
    d.ellipse((96, 292, 112, 308), fill=AMBER)
    draw_text(d, 52, 336, "VSS/VSSA", 18, AMBER)
    d.rounded_rectangle((510, 282, 588, 320), radius=8, fill="#3a1f26", outline=red, width=2)
    draw_text(d, 528, 289, "+3V3", 20, red, True)

    d.rounded_rectangle((700, 168, 1208, 468), radius=6, outline="#3b6b7d", width=3)
    draw_text(d, 724, 190, "BOARD_OUTLINE · layer 11", 16, MUTED, mono=True)
    d.ellipse((736, 292, 752, 308), fill=AMBER)
    draw_text(d, 762, 336, "U6.7", 18, AMBER, mono=True)

    wire = min(1.0, max(0.0, progress / 0.30))
    if wire > 0:
        d.line((112, 300, 112 + int(398 * wire), 300), fill=red, width=5)
        d.line((748, 300, 748 + int(340 * wire), 300), fill=red, width=5)

    # Phase 2: rule scan locates the wrong net.
    scan = min(1.0, max(0.0, (progress - 0.30) / 0.38))
    if scan > 0:
        sy = 130 + int(366 * scan)
        d.rectangle((40, max(130, sy - 34), 1240, sy), fill="#123a3a")
        d.line((40, sy, 1240, sy), fill=MINT, width=4)
        draw_text(d, 60, 508, f"规则扫描 · 86 条规则映射 / 9 条机械判据 · {int(9 * scan)}/9 已核", 21, MINT, True)
    else:
        draw_text(d, 60, 545, "DRC 零错误，但引脚用途与网名不一致", 21, AMBER, True)

    if progress >= 0.52:
        d.rectangle((88, 274, 604, 330), outline=red, width=3)
        d.rectangle((730, 274, 1096, 330), outline=red, width=3)
        d.rounded_rectangle((680, 368, 1220, 452), radius=10, fill="#3a1f26", outline=red, width=2)
        draw_text(d, 700, 382, "逐脚核对 → U6.7 应接 GND", 23, INK, True)
        draw_text(d, 700, 416, "检出 +3V3 错网 · BLOCKED", 21, red, True)

    # Phase 3: the scan converges into the craft anchor / logo.
    if progress >= 0.68:
        t = min(1.0, (progress - 0.68) / 0.24)
        d.rounded_rectangle((40, 556, 1240, 744), radius=14, fill="#07151e", outline="#2c6c66", width=2)
        size = 36 + int(20 * t)
        d.rounded_rectangle((78, 632 - (size - 48) // 2, 78 + size, 632 + size - (size - 48) // 2),
                            radius=12, fill=MINT)
        pad = size // 5
        d.ellipse((78 + pad, 632 - (size - 48) // 2 + pad,
                   78 + size - pad, 632 + size - (size - 48) // 2 - pad), fill="#07151e")
        draw_text(d, 138, 602, "BoardCraft 板匠", 52, INK, True)
        draw_text(d, 140, 672, "让嘉立创 EDA 的工程检查有据可查", 26, MINT, True)
        draw_text(d, 140, 712, "#嘉立创EDA AI生态热身赛", 20, MUTED)
    return img


def deploy_card():
    """Copy-pasteable deployment, minimal test cases and live usage."""
    img = Image.new("RGB", (1280, 760), "#0b1c26")
    d = ImageDraw.Draw(img)
    draw_text(d, 40, 28, "一键部署与使用 · 照抄可运行", 34, INK, True)
    draw_text(d, 40, 80, "Python 3.10+ · 离线复现无需打开 EDA / 无需账号", 20, MUTED)
    d.line((40, 126, 1240, 126), fill=LINE, width=2)

    draw_text(d, 40, 148, "① 一键部署", 24, MINT, True)
    draw_text(d, 40, 188, "$ git clone https://github.com/mengqy2022/BoardCraft.git", 21, INK, mono=True)
    draw_text(d, 40, 220, "$ cd BoardCraft", 21, INK, mono=True)
    draw_text(d, 40, 252, '$ python -m pip install Pillow "shapely>=2,<3" scipy', 21, INK, mono=True)
    d.line((40, 300, 1240, 300), fill=LINE, width=2)

    draw_text(d, 40, 318, "② 最小复现三例（实测预期）", 24, MINT, True)
    draw_text(d, 40, 358, "$ python tests/test_route_rules.py             -> Ran 10 tests ... OK", 19, INK, mono=True)
    draw_text(d, 40, 390, "$ python tests/test_pcb_stage.py               -> Ran 1 test ... OK", 19, INK, mono=True)
    draw_text(d, 40, 422, "$ python tests/test_schematic_drc_evidence.py  -> Ran 4 tests ... OK", 19, INK, mono=True)
    draw_text(d, 40, 454, '$ python -m unittest discover -s tests -p "test_*.py"  -> 293 tests OK', 19, MINT, mono=True)
    d.line((40, 502, 1240, 502), fill=LINE, width=2)

    draw_text(d, 40, 520, "③ 使用自己的工程", 24, MINT, True)
    draw_text(d, 40, 560, "$ python tools/boardcraft.py check --coverage", 21, INK, mono=True)
    draw_text(d, 40, 592, "$ python tools/boardcraft.py live --project <工程.eprj3> --out ../live-out --evaluate", 20, INK)
    draw_text(d, 40, 656, "--out 须为工程目录外新目录 · 缺证据返回 blocked/HOLD · production_release 恒为 false", 19, AMBER)
    return img


def cross_model_card():
    img = Image.new("RGB", (1280, 760), "#0b1c26")
    d = ImageDraw.Draw(img)
    draw_text(d, 40, 30, "同一工具链 · 两轮真实产出对照", 34, INK, True)
    draw_text(d, 40, 82, "WorkBuddy → Codex　|　A–E 五套工程　|　JLCEDA Pro 4.1.128", 21, MUTED)
    d.line((40, 128, 1240, 128), fill=LINE, width=2)
    headers = [("案例", 44), ("铜线段", 250), ("过孔", 510), ("总线长 mm", 700), ("相同铜段", 980)]
    for label, x in headers:
        draw_text(d, x, 152, label, 23, MINT, True)
    rows = [
        ("A 按键 LED", "6 → 9", "8 → 6", "26.0 → 28.4", "0"),
        ("B STM32F103", "259 → 131", "36 → 24", "581.3 → 247.9", "0"),
        ("C GD32E230", "540 → 382", "60 → 41", "847.2 → 848.1", "55"),
        ("D 0–20 mA", "484 → 482", "75 → 75", "1015.0 → 1012.6", "445"),
        ("E STM32G474", "1183 → 789", "177 → 128", "2257.7 → 1740.7", "0"),
    ]
    for i, row in enumerate(rows):
        y = 205 + i * 62
        d.rounded_rectangle((36, y - 10, 1244, y + 42), radius=10,
                            fill="#102a36" if i % 2 == 0 else "#0d222d")
        for (value, (_, x)) in zip(row, headers):
            draw_text(d, x, y, value, 22, INK, mono=(x != 44))
    d.rounded_rectangle((36, 535, 1244, 730), radius=14, fill="#123038", outline="#2c6c66", width=2)
    draw_text(d, 64, 560, "金标准判读 · 底线与边界", 26, MINT, True)
    draw_text(d, 64, 602, "底线一致：六套工程原理图 0 error / PCB DRC 0 / 飞线 0", 22, INK)
    draw_text(d, 64, 646, "工程成品：B/C/E Codex 胜；铜线段数受布线器与倒角影响，不作评分", 22, AMBER)
    draw_text(d, 64, 688, "模型能力：非盲测、网表与布线器不同 → 不排名；生产 HOLD", 22, INK)
    return img


def outro_card():
    img = Image.new("RGB", (1280, 760), "#0b1c26")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((44, 42, 92, 90), radius=12, fill=MINT)
    d.ellipse((58, 56, 78, 76), fill="#0b1c26")
    draw_text(d, 112, 40, "BoardCraft 板匠", 48, INK, True)
    draw_text(d, 46, 138, "让嘉立创 EDA 的工程检查有据可查", 32, MINT)
    d.line((46, 206, 1234, 206), fill=LINE, width=2)
    draw_text(d, 46, 250, "统一入口", 25, MUTED)
    draw_text(d, 46, 292, "python tools/boardcraft.py check / live", 30, INK, mono=True)
    draw_text(d, 46, 360, "公开仓库", 25, MUTED)
    draw_text(d, 46, 402, "github.com/mengqy2022/BoardCraft", 30, MINT, mono=True)
    draw_text(d, 46, 480, "293 项单测 · 14 条 CI 主检查 · 86 条规则映射", 24, INK)
    draw_text(d, 46, 530, "仅提供绘图与静态设计检查，不含实物测试与制造放行", 22, AMBER)
    draw_text(d, 46, 657, "#嘉立创EDA AI生态热身赛", 30, MINT, True)
    draw_text(d, 46, 708, "boardcraft-contest v1.0.0  ·  CC BY-SA 4.0", 20, MUTED)
    return img


def compose_frame(index, total_frames, chapter_idx, ch, progress, captions, active_idx, viewport):
    canvas = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(canvas)
    # top bar
    d.rectangle((0, 0, W, 74), fill="#0d212d")
    draw_text(d, 40, 20, "BoardCraft 板匠", 29, INK, True)
    draw_text(d, 275, 25, "软件演示  /  真实操作实录", 20, MUTED)
    draw_text(d, 1240, 25, ch["tag"], 22, MINT)
    d.line((0, 74, W, 74), fill=LINE, width=2)

    # sidebar
    d.rectangle((0, 76, 372, H - 54), fill="#0a1b25")
    draw_text(d, 36, 112, f"{chapter_idx + 1:02d} / {len(CHAPTERS):02d}", 26, MINT, True)
    y = 168
    for line in wrap(d, ch["title"], font(37, True), 305):
        draw_text(d, 36, y, line, 37, INK, True)
        y += 50
    d.line((36, y + 14, 330, y + 14), fill=LINE, width=2)
    y += 42
    for li, line in enumerate(captions):
        draw_text(d, 36, y, line, 21, MINT if li == active_idx else "#a9c5d1")
        y += 33
        if y > 760:
            break
    draw_text(d, 36, 782, "真实 CLI + 离线评审页实录", 17, MUTED)

    # viewport
    vx, vy, vw, vh = 394, 96, 1172, 720
    d.rounded_rectangle((vx - 4, vy - 4, vx + vw + 4, vy + vh + 4), radius=14,
                        fill="#0d212d", outline="#2b4c5c", width=2)
    fitted = ImageOps.contain(viewport, (vw, vh))
    canvas.paste(fitted, (vx + (vw - fitted.width) // 2, vy + (vh - fitted.height) // 2))

    # bottom bar
    d.rectangle((0, H - 54, W, H), fill="#0d212d")
    draw_text(d, 40, H - 40, "#嘉立创EDA AI生态热身赛", 21, MINT)
    draw_text(d, 1120, H - 40, "github.com/mengqy2022/BoardCraft", 19, MUTED, mono=True)
    d.rectangle((0, H - 4, int(W * (index + 1) / total_frames), H), fill=MINT)
    return canvas


def synthesize(text, dest):
    import edge_tts

    async def run():
        await edge_tts.Communicate(text, "zh-CN-XiaoxiaoNeural").save(str(dest))
    asyncio.run(run())


def probe_duration(path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path)], text=True)
    return float(out.strip())


def build(out_path, with_audio=True):
    shots = capture_ui()
    terms = {cmd: run_command(cmd) for ch in CHAPTERS
             for kind, cmd, _ in ch["scenes"] if kind == "term"}
    cards = {"cross_model": cross_model_card(), "outro": outro_card(),
             "deploy": deploy_card()}

    with tempfile.TemporaryDirectory(prefix="BoardCraft-intro-") as tmp:
        tmp = Path(tmp)
        segments = []
        total_frames = 0
        durations = []
        for ci, ch in enumerate(CHAPTERS):
            audio = tmp / f"ch_{ci:02d}.mp3"
            if with_audio:
                synthesize(ch["narration"], audio)
                secs = max(5.0, probe_duration(audio) + 0.6)
            else:
                secs = max(5.0, len(ch["narration"]) * 0.19)
            durations.append(secs)
        total_all = sum(int(round(s * FPS)) for s in durations)
        for ci, ch in enumerate(CHAPTERS):
            audio = tmp / f"ch_{ci:02d}.mp3"
            secs = durations[ci]
            frames = int(round(secs * FPS))
            scenes = ch["scenes"]
            weights = [w for _, _, w in scenes]
            total_w = sum(weights)
            bounds = []
            acc = 0.0
            for w in weights:
                acc += w / total_w
                bounds.append(acc)
            seg_dir = tmp / f"seg_{ci:02d}"
            seg_dir.mkdir()
            captions = wrap(ImageDraw.Draw(Image.new("RGB", (10, 10))), ch["narration"],
                            font(21), 300)
            for i in range(frames):
                t = (i + 0.5) / frames
                si = next(k for k, b in enumerate(bounds) if t <= b)
                kind, key, _ = scenes[si]
                lo = 0.0 if si == 0 else bounds[si - 1]
                local = min(1.0, max(0.0, (t - lo) / (bounds[si] - lo)))
                if kind == "ui":
                    viewport = shots[key]
                elif kind == "card":
                    viewport = cards[key]
                elif kind == "intro":
                    viewport = intro_frame(local)
                else:
                    viewport = terminal_image(terms[key], min(1.0, 0.15 + 1.4 * local))
                sub_idx = min(len(captions) - 1, int(t * len(captions)))
                frame = compose_frame(total_frames + i, total_all, ci, ch, t,
                                      captions, sub_idx, viewport)
                frame.save(seg_dir / f"{i:04d}.png", compress_level=2)
            seg_mp4 = tmp / f"seg_{ci:02d}.mp4"
            cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS),
                   "-i", str(seg_dir / "%04d.png")]
            if with_audio:
                cmd += ["-i", str(audio), "-filter_complex", "[1:a]apad[a]",
                        "-map", "0:v", "-map", "[a]"]
            cmd += ["-t", f"{secs:.3f}", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-crf", "18", "-preset", "veryfast", "-movflags", "+faststart"]
            if with_audio:
                cmd += ["-c:a", "aac", "-b:a", "128k"]
            cmd.append(str(seg_mp4))
            subprocess.run(cmd, check=True)
            segments.append(seg_mp4)
            total_frames += frames
            print(f"chapter {ci+1}/{len(CHAPTERS)}: {secs:.1f}s  {ch['title']}", flush=True)

        concat = tmp / "list.txt"
        concat.write_text("".join(f"file '{p.as_posix()}'\n" for p in segments), encoding="ascii")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
                        "-i", str(concat), "-c", "copy", str(out_path.resolve())], check=True)
    print("WROTE", out_path.resolve(), out_path.stat().st_size, "bytes")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=ROOT / "assets/boardcraft-software-intro.mp4")
    ap.add_argument("--silent", action="store_true", help="Skip TTS, keep burned-in subtitles")
    args = ap.parse_args()
    build(args.out, with_audio=not args.silent)
