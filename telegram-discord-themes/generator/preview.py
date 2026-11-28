"""Mock-up preview of the generated Telegram themes (chat list + chat screen)."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1]
pal = json.load(open(os.path.join(OUT, 'palette.json')))
FONT = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
f = lambda s: ImageFont.truetype(FONT, s)
W, H = 540, 1170

def c(h):
    h = h.lstrip('#')
    if len(h) == 8:
        return tuple(int(h[i:i+2], 16) for i in (0, 2, 4, 6))
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def rr(d, box, r, fill):
    d.rounded_rectangle(box, r, fill=fill)

def chat_list(P, title):
    im = Image.new('RGB', (W, H), c(P['list']))
    d = ImageDraw.Draw(im)
    d.text((24, 40), '≡', fill=c(P['interactive']), font=f(34))
    d.text((80, 44), 'Telegram', fill=c(P['header']), font=f(30))
    icon_search(d, 496, 62, c(P['interactive']))
    tabs = [('全部', True), ('私聊', False), ('群组', False)]
    x = 24
    for t, a in tabs:
        d.text((x, 108), t, fill=c(P['brand'] if a else P['muted']), font=f(22))
        if a:
            d.rectangle((x, 140, x + 46, 144), fill=c(P['accent']))
        x += 100
    d.line((0, 146, W, 146), fill=c(P['divider']), width=1)
    rows = [('Nelly', '享受您的西班牙之旅！', '1:20', 2, True), ('生物学习群组', 'graggle: 有人能解释一下 #4 吗？', '0:58', 5, False),
            ('phibi', '我会把它们加入伺服器', '昨天', 0, False), ('躲避球', 'cap: 三号开始报名！', '周三', 12, 'muted'),
            ('mac', '今晚该几点开始？', '周二', 0, True), ('Wumpus 和 Locke', 'Locke: 好，到时候见', '周一', 0, False),
            ('amanda', '没问题', '11/20', 0, False)]
    av = ['#f47b67', '#5865f2', '#45ddc0', '#faa61a', '#eb459e', '#3ba55c', '#9b84ec']
    y = 160
    for i, (n, m, t, u, on) in enumerate(rows):
        d.ellipse((20, y + 8, 92, y + 80), fill=c(av[i]))
        if on is True:
            d.ellipse((72, y + 60, 96, y + 84), fill=c(P['list']))
            d.ellipse((76, y + 64, 92, y + 80), fill=c(P['online']))
        d.text((110, y + 14), n, fill=c(P['header']), font=f(25))
        d.text((110, y + 50), m, fill=c(P['muted']), font=f(21))
        d.text((W - 24 - d.textlength(t, font=f(18)), y + 18), t, fill=c(P['muted']), font=f(18))
        if u:
            s = str(u); tw = d.textlength(s, font=f(18))
            bx = W - 24 - max(32, tw + 18)
            rr(d, (bx, y + 48, W - 24, y + 80), 16, c(P['muted_badge'] if on == 'muted' else P['accent']))
            d.text((bx + (W - 24 - bx - tw) / 2, y + 52), s, fill=(255, 255, 255), font=f(18))
        d.line((110, y + 96, W, y + 96), fill=c(P['divider']), width=1)
        y += 98
    d.ellipse((W - 108, H - 120, W - 28, H - 40), fill=c(P['accent']))
    icon_pencil(d, W - 68, H - 80, (255, 255, 255))
    return im

def freeform(cols, w, h):
    import numpy as np
    pts = [(0.80, 0.10), (0.35, 0.25), (0.20, 0.90), (0.65, 0.75)]   # Telegram's initial point layout (approx.)
    ys, xs = np.mgrid[0:h, 0:w] / np.array([h, w]).reshape(2, 1, 1)
    acc = np.zeros((h, w, 3)); wsum = np.zeros((h, w))
    for (px, py), col in zip(pts, cols):
        d2 = (xs - px) ** 2 + ((ys - py) * h / w * 0.6) ** 2
        wgt = 1 / (d2 + 0.02) ** 2
        acc += wgt[..., None] * np.array(c(col)[:3]); wsum += wgt
    return Image.fromarray((acc / wsum[..., None]).astype('uint8'), 'RGB')

def hgrad(d, box, r, c0, c1, im):
    x0, y0, x1, y1 = [int(v) for v in box]
    g = Image.new('RGB', (x1 - x0, y1 - y0))
    gd = ImageDraw.Draw(g)
    for i in range(x1 - x0):
        t = i / max(1, x1 - x0 - 1)
        gd.line((i, 0, i, y1 - y0), fill=tuple(int(a + (b - a) * t) for a, b in zip(c(c0), c(c1))))
    m = Image.new('L', g.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, g.size[0] - 1, g.size[1] - 1), r, fill=255)
    im.paste(g, (x0, y0), m)

def icon_send(d, cx, cy, col):
    d.polygon([(cx - 12, cy - 12), (cx + 14, cy), (cx - 12, cy + 12), (cx - 7, cy)], fill=col)

def icon_pencil(d, cx, cy, col):
    d.line((cx - 12, cy + 12, cx + 10, cy - 10), fill=col, width=7)
    d.polygon([(cx - 16, cy + 16), (cx - 13, cy + 6), (cx - 6, cy + 13)], fill=col)

def icon_search(d, cx, cy, col):
    d.ellipse((cx - 12, cy - 12, cx + 6, cy + 6), outline=col, width=3)
    d.line((cx + 4, cy + 4, cx + 13, cy + 13), fill=col, width=4)

def icon_smile(d, cx, cy, col):
    d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), outline=col, width=3)
    d.ellipse((cx - 7, cy - 6, cx - 3, cy - 2), fill=col); d.ellipse((cx + 3, cy - 6, cx + 7, cy - 2), fill=col)
    d.arc((cx - 8, cy - 4, cx + 8, cy + 9), 20, 160, fill=col, width=3)

def chat(P, wall):
    im = freeform(P['wall4'], W, H)
    d = ImageDraw.Draw(im, 'RGBA')
    d.rectangle((0, 0, W, 110), fill=c(P['list']))
    d.text((20, 40), '←', fill=c(P['interactive']), font=f(32))
    d.ellipse((70, 28, 126, 84), fill=c('#f47b67'))
    d.text((140, 30), 'Nelly', fill=c(P['header']), font=f(26))
    d.text((140, 64), '在线', fill=c(P['brand']), font=f(18))
    svc = c(P['service'])
    rr(d, (W / 2 - 50, 130, W / 2 + 50, 162), 16, svc if len(svc) == 4 else svc + (255,))
    d.text((W / 2 - 22, 134), '今天', fill=(255, 255, 255), font=f(18))
    msgs = [('in', '嗨！你到巴塞罗那了吗？', '1:02'), ('out', '刚到！天气超好', '1:05'),
            ('in', '记得去圣家堂看看', '1:06'), ('out', '已经订好票了，明天上午去', '1:10'),
            ('in', '享受您的西班牙之旅！', '1:20')]
    y = 190
    for side, t, tm in msgs:
        tw = d.textlength(t, font=f(23))
        bw = tw + 100
        if side == 'in':
            box = (16, y, 16 + bw, y + 64); fill = c(P['bubble_in']); tc = c(P['normal']); tmc = c(P['muted'])
        else:
            box = (W - 16 - bw, y, W - 16, y + 64); fill = None
            tc = c(P['header']) if sum(c(P['bubble_out'])) < 384 else c(P['normal']); tmc = c(P['out_time'])
        if fill: rr(d, box, 18, fill)
        else: hgrad(d, box, 18, P['out_grad'][0], P['out_grad'][1], im)
        d.text((box[0] + 18, y + 18), t, fill=tc, font=f(23))
        d.text((box[2] - 62 if side == 'in' else box[2] - 80, y + 36), tm , fill=tmc, font=f(15))
        y += 84
    d.rectangle((0, H - 90, W, H), fill=c(P['panel']))
    icon_smile(d, 40, H - 45, c(P['interactive']))
    d.text((74, H - 62), '讯息', fill=c(P['muted']), font=f(24))
    d.ellipse((W - 76, H - 74, W - 20, H - 18), fill=c(P['accent']))
    icon_send(d, W - 46, H - 46, (255, 255, 255))
    return im

for name, data in pal.items():
    P = data['P']
    title = 'Retro Raincloud' if name == 'retro_raincloud' else 'Dusk'
    a = chat_list(P, title)
    b = chat(P, None)
    sheet = Image.new('RGB', (W * 2 + 60, H + 40), (128, 128, 128))
    sheet.paste(a, (20, 20)); sheet.paste(b, (W + 40, 20))
    sheet.save(os.path.join(OUT, f'preview {title}.png'))
    print('ok', title)
