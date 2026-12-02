import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import textfx  # noqa: F401  (font fallback for symbols and emoji)
OUT = sys.argv[1]
F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', s)
def hx(s): s = s.lstrip('#'); return tuple(int(s[i:i+2], 16) for i in (0, 2, 4))
def freeform(cols, w, h):
    pts = [(0.80, 0.90), (0.35, 0.75), (0.20, 0.10), (0.65, 0.25)]
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float64)
    cx = xs / w - 0.5; cy = ys / h - 0.5
    th = (0.35 * np.sqrt(cx * cx + cy * cy)) ** 2 * 6.4
    px = np.clip(0.5 + cx * np.cos(th) - cy * np.sin(th), 0, 1)
    py = np.clip(0.5 + cx * np.sin(th) + cy * np.cos(th), 0, 1)
    acc = np.zeros((h, w, 3)); ws = np.zeros((h, w))
    for (qx, qy), col in zip(pts, cols):
        dd = np.maximum(0, 0.9 - np.sqrt((px - qx) ** 2 + (py - qy) ** 2)) ** 4
        acc += dd[..., None] * np.array(hx(col)); ws += dd
    return Image.fromarray((acc / ws[..., None]).astype('uint8'), 'RGB')
THEMES = {
 'light': dict(wall=['#bfcdd7', '#c9cadc', '#aec0cc', '#cfd2e1'], inb='#ffffff', intext='#1e2128', time='#6e7689',
   cands=[('现在（太丑）', ['#d6e1ec', '#dfdeee', '#d5e5e6', '#d9dff0'], '#1e2128', '#4f5a70'),
          ('A 雾蓝紫（主题色系）', ['#e0e4f7', '#d5dbf2', '#dde2f6', '#d2d9f0'], '#1e2128', '#525c7a'),
          ('B 晨雾（蓝→淡紫）', ['#d9e5f3', '#e3e0f5', '#d5e2f1', '#dfdcf3'], '#1e2128', '#525c7a'),
          ('C 薄荷雾蓝', ['#d4eaed', '#d8e2f4', '#cfe5ea', '#d4ddf1'], '#1e2128', '#4f5f70'),
          ('D 主题色实心（白字）', ['#6f78b6', '#626ba9', '#6a73b2', '#5e67a4'], '#ffffff', '#dde0f0'),
          ('E 奶白（极简）', ['#f0f1fa', '#e9ecf8', '#eceff8', '#e6e9f6'], '#1e2128', '#5d6680')]),
 'dark': dict(wall=['#323c53', '#31374c', '#2d2839', '#2e2d40'], inb='#211f2c', intext='#e6e7ee', time='#8d8fa5',
   cands=[('现在（太丑）', ['#4e4668', '#3e4a66', '#544b6e', '#3b4862'], '#ffffff', '#cfd2e4'),
          ('A 雾蓝紫（主题色系）', ['#4a5079', '#41476f', '#4d537d', '#3e446a'], '#ffffff', '#cdd0e6'),
          ('B 暮色（紫→蓝）', ['#4b4470', '#3c4a70', '#4f476f', '#3a4669'], '#ffffff', '#cdd0e6'),
          ('C 深海蓝', ['#34495f', '#3a4a6c', '#31465b', '#374767'], '#ffffff', '#c9d3e2'),
          ('D 主题色实心', ['#6a70a6', '#5e649a', '#666ca3', '#5a6096'], '#ffffff', '#e0e2f2'),
          ('E 低调深灰', ['#34323f', '#302f3c', '#33313e', '#2f2d3a'], '#ffffff', '#b8bacb')]),
}
for key, T in THEMES.items():
    tiles = []
    for name, cols, otext, otime in T['cands']:
        W, H = 420, 330
        im = freeform(T['wall'], W, H); bub = freeform(cols, W, H)
        m = Image.new('L', (W, H), 0); md = ImageDraw.Draw(m)
        md.rounded_rectangle((120, 112, W - 14, 186), 18, fill=255); md.rounded_rectangle((170, 246, W - 14, 316), 18, fill=255)
        im.paste(bub, (0, 0), m); d = ImageDraw.Draw(im)
        d.rectangle((0, 0, W, 40), fill=(0, 0, 0) if False else hx(T['inb'])); d.text((14, 8), name, fill=hx(T['intext']), font=F(18))
        d.rounded_rectangle((14, 52, 280, 100), 18, fill=hx(T['inb'])); d.text((30, 64), '晚上一起吃饭吗？', fill=hx(T['intext']), font=F(18))
        d.text((234, 78), '20:01', fill=hx(T['time']), font=F(12))
        d.text((136, 124), '好呀，七点见～', fill=hx(otext), font=F(18)); d.text((136, 152), '老地方那家火锅', fill=hx(otext), font=F(18))
        d.text((W - 76, 164), '20:02 ✓', fill=hx(otime), font=F(12))
        d.rounded_rectangle((14, 196, 240, 236), 18, fill=hx(T['inb'])); d.text((30, 205), '👍 好的', fill=hx(T['intext']), font=F(18))
        d.text((186, 258), '记得带伞，今晚有雨', fill=hx(otext), font=F(18)); d.text((W - 76, 294), '20:03 ✓', fill=hx(otime), font=F(12))
        tiles.append(im)
    sheet = Image.new('RGB', (420 * 3 + 40, 330 * 2 + 20), (128, 128, 128))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % 3) * 440, (i // 3) * 350))
    sheet.save(os.path.join(OUT, f'bubbles_{key}.png'))
print('ok')
