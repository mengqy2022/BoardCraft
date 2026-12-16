"""把例子 E 的 PCB 布局/布线过程帧合成分步 GIF。

帧为竖长板画面 643x1000，等比居中贴到 1600x1000 黑底，
顶部叠加「帧号 / 动作 / 明细」，保证相邻帧之间只有内容变化、无缩放跳变。
"""
import json, os
from PIL import Image, ImageDraw, ImageFont

EV = os.path.dirname(os.path.abspath(__file__))
FR = os.path.join(EV, 'gif_frames')
W, H = 1600, 1000

manifest = json.load(open(os.path.join(FR, 'manifest.json'), encoding='utf-8'))
frames = [m for m in manifest if os.path.exists(m['file'])]
print('frames', len(frames))

fp = 'C:/Windows/Fonts/simhei.ttf'
font = ImageFont.truetype(fp, 26) if os.path.exists(fp) else ImageFont.load_default()
font2 = ImageFont.truetype(fp, 20) if os.path.exists(fp) else ImageFont.load_default()

out = []
for i, m in enumerate(frames):
    im = Image.open(m['file']).convert('RGB')
    if im.size != (643, 1000):
        im = im.resize((643, 1000), Image.LANCZOS)
    canvas = Image.new('RGB', (W, H), (0, 0, 0))
    canvas.paste(im, ((W - 643) // 2, 0))
    d = ImageDraw.Draw(canvas, 'RGBA')
    label = '%02d/%02d  %s' % (i + 1, len(frames), m['action'])
    tw = d.textlength(label, font=font)
    d.rectangle((14, 10, 14 + tw + 30, 56), fill=(0, 0, 0, 200))
    d.text((29, 16), label, font=font, fill=(255, 255, 255, 255))
    if m.get('detail'):
        dw = d.textlength(m['detail'], font=font2)
        d.rectangle((14, 60, 14 + dw + 26, 96), fill=(0, 0, 0, 180))
        d.text((27, 65), m['detail'], font=font2, fill=(215, 225, 245, 255))
    # 左侧竖排阶段说明，避免大片黑边空旷
    d.text((30, H - 60), 'STM32G474RET6 开发板 · 嘉立创EDA 专业版 · 分步制作', font=font2, fill=(150, 165, 190, 220))
    out.append(canvas)

dur = [1400] + [850] * (len(out) - 2) + [2400]
dst = os.path.join(EV, 'E_分步制作全过程.gif')
out[0].save(dst, save_all=True, append_images=out[1:], duration=dur, loop=0, optimize=False)
print('saved', dst, os.path.getsize(dst), 'bytes', 'duration', sum(dur) / 1000.0, 's')
