import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1]
F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', s)
def load(n):
    d = {}
    for l in open(os.path.join(OUT, f'Discord {n}.attheme')):
        k, v = l.strip().split('=')
        if v.startswith('#'):
            x = int(v[1:], 16); d[k] = ((x >> 16) & 255, (x >> 8) & 255, x & 255)
    return d
def hgrad(cols, w, h):
    t = np.linspace(0, 1, w); segs = len(cols) - 1
    arr = np.zeros((h, w, 3))
    for i in range(w):
        p = t[i] * segs; j = min(int(p), segs - 1); f = p - j
        arr[:, i] = np.array(cols[j]) * (1 - f) + np.array(cols[j + 1]) * f
    return Image.fromarray(arr.astype('uint8'), 'RGB')
def card(n, title):
    d = load(n); W, H = 680, 420
    im = Image.new('RGB', (W, H), d['windowBackgroundWhite']); dr = ImageDraw.Draw(im)
    dr.text((24, 18), title, fill=d['chats_name'], font=F(24))
    rows = [('强调色（Telegram 限定单色）', [d['chats_actionBackground']]),
            ('我的消息 · 4 色动态渐变', [d['chat_outBubble'], d['chat_outBubbleGradient'], d['chat_outBubbleGradient2'], d['chat_outBubbleGradient3']]),
            ('聊天背景 · 4 色动态渐变', [d['chat_wallpaper'], d['chat_wallpaper_gradient_to'], d['key_chat_wallpaper_gradient_to2'], d['key_chat_wallpaper_gradient_to3']]),
            ('Premium 星标 / 按钮 · 5 色渐变', [d[f'premiumGradient{i}'] for i in range(5)]),
            ('快拍头像圈 · 双色渐变', [d['stories_circle1'], d['stories_circle2']])]
    y = 66
    for lab, cols in rows:
        dr.text((24, y), lab, fill=d['chats_message'], font=F(17))
        bar = hgrad(cols if len(cols) > 1 else cols * 2, 380, 40)
        m = Image.new('L', (380, 40), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, 379, 39), 20, fill=255)
        im.paste(bar, (276, y - 8), m); dr = ImageDraw.Draw(im)
        y += 68
    return im
a, b = card('Retro Raincloud', '复古雨云 · 主题色组合'), card('Dusk', '黄昏 · 主题色组合')
out = Image.new('RGB', (a.width, a.height * 2 + 20), (128, 128, 128)); out.paste(a, (0, 0)); out.paste(b, (0, a.height + 20))
out.save(os.path.join(OUT, 'swatch.png')); print('ok')
