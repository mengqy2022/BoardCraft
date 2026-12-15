"""按 manifest 重建例子D 分步绘制全过程 GIF。

帧尺寸不统一（原理图 1982x1164 / 1982x855，PCB 1321x800），
统一按「宽度缩放到 1600 + 顶部对齐 + 黑底补齐到 1600x1000」，
保证相邻帧之间只有内容变化、没有缩放跳变。
"""
import json, os
from PIL import Image, ImageDraw, ImageFont

EV = os.path.dirname(os.path.abspath(__file__))
FR = os.path.join(EV, 'gif_frames')
W, H = 1600, 1000

manifest = json.load(open(os.path.join(FR, 'manifest.json'), encoding='utf-8'))
frames = [m for m in manifest if os.path.exists(m['file'])]
print('frames', len(frames))

font_path = 'C:/Windows/Fonts/simhei.ttf'
font = ImageFont.truetype(font_path, 24) if os.path.exists(font_path) else ImageFont.load_default()
font2 = ImageFont.truetype(font_path, 19) if os.path.exists(font_path) else ImageFont.load_default()

out = []
for i, m in enumerate(frames):
    im = Image.open(m['file']).convert('RGB')
    sc = W / im.size[0]
    im = im.resize((W, max(1, int(im.size[1] * sc))), Image.LANCZOS)
    canvas = Image.new('RGB', (W, H), (0, 0, 0))
    canvas.paste(im, (0, 0))
    d = ImageDraw.Draw(canvas, 'RGBA')
    label = '%02d/%02d  %s' % (i + 1, len(frames), m['action'])
    tw = d.textlength(label, font=font)
    d.rectangle((10, 8, 10 + tw + 26, 50), fill=(0, 0, 0, 190))
    d.text((23, 13), label, font=font, fill=(255, 255, 255, 255))
    if m.get('detail'):
        dw = d.textlength(m['detail'], font=font2)
        d.rectangle((10, 52, 10 + dw + 22, 82), fill=(0, 0, 0, 170))
        d.text((21, 56), m['detail'], font=font2, fill=(215, 225, 245, 255))
    out.append(canvas)

dur = [1100] + [750] * (len(out) - 2) + [2000]
dst = os.path.join(EV, 'D_分步绘制全过程.gif')
out[0].save(dst, save_all=True, append_images=out[1:], duration=dur, loop=0, optimize=False)
print('saved', dst, os.path.getsize(dst), 'bytes')
