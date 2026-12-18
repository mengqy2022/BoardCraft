"""Rebuild the silent, subtitled review video from the public snapshots and real CLI output."""
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets"
FONT = Path("C:/Windows/Fonts")
INK, WHITE, MUTED, MINT, ALERT = "#091822", "#f0f7fa", "#b4c8d6", "#63edc0", "#ffb575"
W, H, FPS = 1600, 900, 12


@lru_cache(None)
def font(size, bold, mono):
    name = "consola.ttf" if mono else "msyhbd.ttc" if bold else "msyh.ttc"
    return ImageFont.truetype(str(FONT / name), size)


def text(canvas, x, y, value, size, color=WHITE, bold=False, mono=False):
    draw = ImageDraw.Draw(canvas)
    face = font(size, bold, mono)
    if x + draw.textlength(value, font=face) > W - 25:
        raise ValueError(f"Text exceeds frame: {value}")
    draw.text((x, y), value, fill=color, font=face, anchor="lt")


def base(chapter, title):
    frame = Image.new("RGB", (W, H), INK)
    draw = ImageDraw.Draw(frame)
    draw.rounded_rectangle((56, 41, 88, 73), radius=7, fill=MINT)
    draw.ellipse((66, 51, 78, 63), fill=INK)
    text(frame, 105, 39, "BoardCraft", 33, bold=True)
    text(frame, 340, 44, "板匠   /   参赛版   1.0.0", 25, MUTED)
    text(frame, 1260, 44, chapter, 24, MINT)
    draw.line((55, 104, 1545, 104), fill="#274553", width=2)
    text(frame, 55, 142, title, 51, bold=True)
    text(frame, 57, 834, "#嘉立创EDA AI生态热身赛", 25, MINT)
    text(frame, 1020, 834, "github.com/mengqy2022/BoardCraft", 27, MUTED, mono=True)
    return frame


def caption(frame, y, title, desc, color=MINT):
    text(frame, 65, y, title, 33, color, True)
    text(frame, 65, y+65, desc, 28, MUTED)


def build(tmp):
    demo = subprocess.check_output([sys.executable, "-B", "tools/judge_demo.py"], cwd=ROOT)
    lines = demo.decode("utf-8").splitlines()
    report = json.loads((ROOT / "evidence/contest-audit/results.json").read_text("utf-8"))
    case = report["cases"][1]
    folder = ROOT / case["folder"]
    gif = Image.open(next(folder.glob("*_ALL.gif")))
    rows = json.loads((folder / "gif_frames/manifest.json").read_text("utf-8"))
    scenes = []

    def hold(image, duration):
        path = tmp / f"{len(scenes):03}.png"
        image.save(path, compress_level=2)
        scenes.append((path, duration))

    frame = base("01   /   设计问题", "原理图和 PCB 都接错了，DRC 能发现吗？")
    crop = Image.open(folder / "evidence/schematic.png").convert("RGB")
    frame.paste(ImageOps.contain(crop, (825, 535)), (735, 245))
    caption(frame, 305, "六套工程  ·  两份对照", "从真实符号脚名追到 PCB 焊盘。")
    caption(frame, 495, "一次可重复的离线检查", "用正反例验证检查器能否发现错网。")
    hold(frame, 5)
    frame = base("02   /   规则选择", "从器件、网络和实际板层选择规则")
    route = case["checks"]["routing"]
    text(frame, 64, 277, "B    STM32F103    /    19 个器件     15 个网络     双层板", 37, WHITE, True)
    text(frame, 64, 378, "python tests/route_rules.py inventory.json --stage final --output plan.json", 31, MINT, mono=True)
    for n, module in enumerate(route["modules"]):
        x, y = 65 + n % 4 * 365, 470 + n // 4 * 91
        ImageDraw.Draw(frame).rounded_rectangle((x, y, x+338, y+69), 13, fill="#173541")
        text(frame, x+20, y+19, module, 30, MINT, mono=True)
    text(frame, 64, 710, "清单绑定工程与参考文件摘要。工程或规则变更后，重新生成并核对。", 30, MUTED)
    hold(frame, 6)
    for i, row in enumerate(rows):
        pcb = row["stage"] == "PCB"
        title = "先布局，再布线，最后检查铺铜" if pcb else "按功能分区放置元件，再逐组连接"
        frame = base("03   /   画布回放", title)
        gif.seek(i)
        view = gif.convert("RGB").crop((0, 70, 1120, 758))
        frame.paste(ImageOps.contain(view, (943, 575)), (596, 225))
        text(frame, 65, 306, "PCB" if pcb else "原理图", 37, MINT, True)
        text(frame, 65, 385, row["action"], 34, WHITE, True)
        text(frame, 65, 475, f"第 {i+1} 帧   /   {len(rows)} 帧", 27, MUTED)
        text(frame, 65, 650, "嘉立创 EDA 专业版 4.1.128", 26, MUTED)
        text(frame, 65, 703, "B 例阶段回放，已加速", 26, MUTED)
        hold(frame, 2.4 if i in (10, 22) else 0.6)
    frame = base("04   /   命令实证", "在仓库根目录运行一次复核")
    text(frame, 65, 245, "$ python tools/judge_demo.py", 37, MINT, mono=True)
    for i, line in enumerate(lines[:8]):
        text(frame, 69, 335+i*47, line, 31, WHITE if i > 1 else MUTED, mono=True)
    text(frame, 65, 751, "上方是命令的实际输出。PCB DRC 和飞线列取自保存的 CLI 报告。", 30, MUTED)
    hold(frame, 7)
    frame = base("05   /   电气检查", "D 例中，地脚误接了正电源")
    text(frame, 65, 250, "原图与 PCB 的 228 个有网引脚逐一一致。两边都把同一个地脚接错了。", 31, MUTED)
    for i, (heading, line, color) in enumerate([("原样版    /    禁止上电", lines[8], ALERT),
                                               ("独立修正版    /    接地", lines[9], MINT)]):
        y = 362+i*192
        text(frame, 65, y, heading, 36, color, True)
        text(frame, 65, y+65, line, 39, WHITE, mono=True)
    hold(frame, 7)
    frame = base("06   /   规则落地", "E 例中，检查电源规则是否应用到每个网络")
    rule = report["cases"][4]["checks"]["track_classes"]["checked"][0]
    text(frame, 65, 284, lines[10], 38, MINT, mono=True)
    text(frame, 65, 387, "   ".join(rule["nets"]), 37, WHITE, mono=True)
    limits = rule["layers"]["1"]
    text(frame, 65, 500, f"最小 {limits[0]} mil     默认 {limits[1]} mil     上限 {limits[2]} mil", 35, WHITE, True)
    text(frame, 65, 646, "对照 CLI 回读与原生文件中的网络类、成员和线宽配置。", 30, MUTED)
    text(frame, 65, 705, "本例参数仅用于这块板。实际电流、压降和温升仍需核算。", 30, MUTED)
    hold(frame, 6)
    frame = base("07   /   结果边界", "检查器检出了错误，六套工程仍需工程审查")
    text(frame, 65, 290, lines[11], 34, MINT, mono=True)
    caption(frame, 412, "PCB-V07    /    未通过", "缺少独立布线前快照及逐项装配、供电和回地审查。", ALERT)
    caption(frame, 605, "下载仓库，运行同一条命令", "演示只读取已有证据，不需要启动 EDA。所有示例仅供复核。")
    hold(frame, 7)
    gif.close()
    with (tmp / "frames.txt").open("w", encoding="ascii") as output:
        for path, duration in scenes:
            print(f"file '{path.name}'\nduration {duration}", file=output)
        print(f"file '{scenes[-1][0].name}'", file=output)
    dest = OUT / "boardcraft-contest.mp4"
    if dest.exists():
        raise FileExistsError("Keep the archived video. Choose a new output name before rebuilding.")
    subprocess.run(["ffmpeg", "-v", "error", "-f", "concat", "-safe", "1", "-i", "frames.txt",
                    "-vf", f"fps={FPS},format=yuv420p", "-c:v", "libx264", "-threads", "3",
                    "-crf", "17", "-movflags", "+faststart", "-an", str(dest)], cwd=tmp, check=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        build(Path(work))
