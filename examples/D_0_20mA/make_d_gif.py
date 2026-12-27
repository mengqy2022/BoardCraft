"""合成例子 D 复现 GIF（2026-12-14）。

帧来源均为 JLCEDA Pro 4.1.128 ONLINE 会话的真实画布/2D 预览截图；
文字卡仅复述已落盘的 evidence/原理图_逐脚网表与DRC.json 与
evidence/PCB_统计与DRC.json 数据，不虚构过程。
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, "..", "..", "tools"))
from d_readonly_source import require
FRAMES = os.path.join(BASE, "frames")
OUT = os.path.join(BASE, "复现全过程.gif")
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


def textcard(title, lines, footer="BoardCraft · 例子D · JLCEDA Pro ONLINE"):
    im = Image.new("RGB", (W, H), (18, 24, 38))
    d = ImageDraw.Draw(im)
    d.text((40, 52), title, font=font(42), fill=(120, 200, 255))
    y = 145
    for line in lines:
        d.text((46, y), line, font=font(25), fill=(225, 232, 242))
        y += 52
    d.rectangle((40, H - 70, W - 40, H - 40), fill=(30, 90, 60))
    d.text((56, H - 64), footer, font=font(20), fill=(210, 255, 220))
    return im


def fit(path):
    im = Image.open(path).convert("RGB")
    im.thumbnail((W - 40, H - 90))
    canvas = Image.new("RGB", (W, H), (10, 12, 18))
    canvas.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
    return canvas


def main():
    seq = [
        ("标题", textcard("例子 D · 0-20mA 电流输出板", [
            "嘉立创EDA初级考试例子复现",
            "云端在线工程实时读取，原工程未修改",
            "原理图 P1 → PCB1 → 逐脚网表 → DRC 证据",
        ])),
        ("原理图", fit(str(require("原理图_P1_当前会话.png")))),
        ("PCB", fit(str(require("PCB_2D预览_当前会话.png")))),
        ("核验", textcard("复现核验完成", [
            "原理图：78 器件 / 265 引脚 / 45 网络",
            "PCB：2 层 / 401 走线 / 73 过孔 / 2 铺铜",
            "原理图 DRC：0 error，1 warn（ATTRMATCHCODE U3）",
            "PCB DRC：0 violation；板框 layer 11 闭合",
        ])),
    ]
    durations = [1600, 1200, 1200, 2400]
    seq[0][1].save(
        OUT,
        save_all=True,
        append_images=[im for _, im in seq[1:]],
        duration=durations,
        loop=0,
        optimize=True,
    )
    print("saved", OUT, os.path.getsize(OUT), "bytes", len(seq), "frames")


if __name__ == "__main__":
    main()
