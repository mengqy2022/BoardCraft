"""合成例子 B PCB 阶段 GIF（2026-12-14）。

帧来源均为真实嘉立创EDA专业版画布/2D预览截图；文字卡仅复述已落盘的
evidence/PCB最终_DRC0_布线证据.json 与 PCB收敛报告_20261214.md 数据。
"""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(BASE, "pcb_frames")
OUT = os.path.join(BASE, "PCB全过程录制.gif")
W, H = 960, 620

FONT_PATH = next(
    (p for p in ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf",
                 "C:/Windows/Fonts/arial.ttf"] if os.path.exists(p)),
    None,
)


def font(size):
    try:
        return ImageFont.truetype(FONT_PATH, size) if FONT_PATH else ImageFont.load_default()
    except Exception:
        return ImageFont.load_default()


def textcard(title, lines):
    im = Image.new("RGB", (W, H), (18, 24, 38))
    d = ImageDraw.Draw(im)
    d.text((40, 60), title, font=font(46), fill=(120, 200, 255))
    y = 150
    for line in lines:
        d.text((46, y), line, font=font(26), fill=(225, 232, 242))
        y += 50
    d.rectangle((40, H - 70, W - 40, H - 40), fill=(30, 90, 60))
    d.text((56, H - 64), "BoardCraft · 例子B · 嘉立创EDA专业版",
           font=font(20), fill=(210, 255, 220))
    return im


def fit(path):
    im = Image.open(path).convert("RGB")
    im.thumbnail((W - 40, H - 90))
    canvas = Image.new("RGB", (W, H), (10, 12, 18))
    canvas.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
    return canvas


def main():
    p2 = os.path.join(FRAMES, "P2_layout.png")
    seq = [
        ("标题", textcard("例子 B · PCB 阶段", [
            "STM32F103C8T6 最小系统", "2 层板 · 19 器件 · 15 网络",
            "从布局到布线完整收敛，DRC = 0"])),
        ("导入", fit(os.path.join(FRAMES, "P1_import.png"))),
        ("布局", fit(p2)),
        ("布线完成", fit(os.path.join(FRAMES, "P6_2D预览_布线完成.png"))),
        ("DRC0", textcard("布线完成 · DRC 0", [
            "走线 259 段（Top 16538mil / Bottom 6348mil）",
            "过孔 36 个 · 板框 layer 11 闭合",
            "严格 DRC：0 error / 0 warning",
            "根因修复：板框层 20→11 + Polyline"])),
    ]
    durations = [1400, 900, 900, 1400, 2200]
    seq[0][1].save(
        OUT, save_all=True,
        append_images=[im for _, im in seq[1:]],
        duration=durations, loop=0, optimize=True,
    )
    print("saved", OUT, os.path.getsize(OUT), "bytes", len(seq), "frames")


if __name__ == "__main__":
    main()
