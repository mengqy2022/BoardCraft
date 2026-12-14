"""例子 D 重新绘制过程 GIF（2026-12-14）。

所有画面帧均来自 JLCEDA Pro 4.1.128 ONLINE 会话的真实画布/2D 预览。
文字卡只复述已落盘证据，DRC 未通过项如实标注，不宣称通过。
"""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(BASE, "frames")
OUT = os.path.join(BASE, "重新绘制全过程.gif")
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


def textcard(title, lines, footer="BoardCraft · 例子D · 重新绘制（原工程未修改）"):
    im = Image.new("RGB", (W, H), (18, 24, 38))
    d = ImageDraw.Draw(im)
    d.text((40, 50), title, font=font(40), fill=(120, 200, 255))
    y = 138
    for line in lines:
        d.text((46, y), line, font=font(23), fill=(225, 232, 242))
        y += 48
    d.rectangle((40, H - 70, W - 40, H - 40), fill=(30, 90, 60))
    d.text((56, H - 64), footer, font=font(19), fill=(210, 255, 220))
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
            "重新绘制原理图与 PCB",
            "独立新工程 f668279e32c04ec3a2cac8228adccf6e",
            "源数据来自在线考试工程，原工程未改动",
        ])),
        ("空白原理图", fit(os.path.join(FRAMES, "重绘_01_空白原理图.png"))),
        ("放置器件", fit(os.path.join(FRAMES, "重绘_02_器件放置.png"))),
        ("原理图完成", fit(os.path.join(FRAMES, "重绘_03_原理图完成.png"))),
        ("空白PCB", fit(os.path.join(FRAMES, "重绘_04_空白PCB.png"))),
        ("PCB布局", fit(os.path.join(FRAMES, "重绘_05_器件布局.png"))),
        ("PCB完成", fit(os.path.join(FRAMES, "重绘_06_PCB完成.png"))),
        ("核验", textcard("重画完成 · DRC 未收敛（如实标注）", [
            "原理图：159 图元 / 79 网表器件 / 43 网络",
            "原理图 DRC：1 fatal（OVERLAPPIN）+ 48 warn",
            "PCB：74 器件 / 387 走线 / 73 过孔 / 2 铺铜",
            "PCB DRC：456 项（系统库封装与原板差异待收敛）",
        ])),
    ]
    durations = [1500, 900, 900, 1400, 800, 1100, 1400, 2600]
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
