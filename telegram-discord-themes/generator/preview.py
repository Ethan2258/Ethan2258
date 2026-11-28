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
    d.text((480, 44), '⌕', fill=c(P['interactive']), font=f(30))
    tabs = [('全部', True), ('私聊', False), ('群组', False)]
    x = 24
    for t, a in tabs:
        d.text((x, 108), t, fill=c(P['brand'] if a else P['muted']), font=f(22))
        if a:
            d.rectangle((x, 140, x + 46, 144), fill=c('#5865f2'))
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
            rr(d, (bx, y + 48, W - 24, y + 80), 16, c(P['muted_badge'] if on == 'muted' else '#5865f2'))
            d.text((bx + (W - 24 - bx - tw) / 2, y + 52), s, fill=(255, 255, 255), font=f(18))
        d.line((110, y + 96, W, y + 96), fill=c(P['divider']), width=1)
        y += 98
    d.ellipse((W - 108, H - 120, W - 28, H - 40), fill=c('#5865f2'))
    d.text((W - 82, H - 104), '✎', fill=(255, 255, 255), font=f(36))
    return im

def chat(P, wall):
    im = Image.open(wall).convert('RGB').resize((W, H))
    d = ImageDraw.Draw(im, 'RGBA')
    d.rectangle((0, 0, W, 110), fill=c(P['list']))
    d.text((20, 40), '←', fill=c(P['interactive']), font=f(32))
    d.ellipse((70, 28, 126, 84), fill=c('#f47b67'))
    d.text((140, 30), 'Nelly', fill=c(P['header']), font=f(26))
    d.text((140, 64), '在线', fill=c(P['brand']), font=f(18))
    svc = c(P['service'])
    rr(d, (W / 2 - 50, 130, W / 2 + 50, 162), 16, svc if len(svc) == 4 else svc + (255,))
    d.text((W / 2 - 22, 134), '今天', fill=(255, 255, 255), font=f(18))
    msgs = [('in', '嗨！你到巴塞罗那了吗？', '1:02'), ('out', '刚到！天气超好 ☀️', '1:05'),
            ('in', '记得去圣家堂看看', '1:06'), ('out', '已经订好票了，明天上午去', '1:10'),
            ('in', '享受您的西班牙之旅！', '1:20')]
    y = 190
    for side, t, tm in msgs:
        tw = d.textlength(t, font=f(23))
        bw = tw + 100
        if side == 'in':
            box = (16, y, 16 + bw, y + 64); fill = c(P['bubble_in']); tc = c(P['normal']); tmc = c(P['muted'])
        else:
            box = (W - 16 - bw, y, W - 16, y + 64); fill = c(P['bubble_out'])
            tc = c(P['header']) if sum(c(P['bubble_out'])) < 384 else c(P['normal']); tmc = c(P['out_time'])
        rr(d, box, 18, fill)
        d.text((box[0] + 18, y + 18), t, fill=tc, font=f(23))
        d.text((box[2] - 62 if side == 'in' else box[2] - 80, y + 36), tm + ('' if side == 'in' else ' ✓✓'), fill=tmc, font=f(15))
        y += 84
    d.rectangle((0, H - 90, W, H), fill=c(P['panel']))
    d.text((24, H - 66), '☺', fill=c(P['interactive']), font=f(30))
    d.text((74, H - 62), '讯息', fill=c(P['muted']), font=f(24))
    d.ellipse((W - 76, H - 74, W - 20, H - 18), fill=c('#5865f2'))
    d.text((W - 60, H - 66), '➤', fill=(255, 255, 255), font=f(26))
    return im

for name, data in pal.items():
    P = data['P']
    title = 'Retro Raincloud' if name == 'retro_raincloud' else 'Dusk'
    a = chat_list(P, title)
    b = chat(P, os.path.join(OUT, f'Discord {title} wallpaper (phone).png'))
    sheet = Image.new('RGB', (W * 2 + 60, H + 40), (128, 128, 128))
    sheet.paste(a, (20, 20)); sheet.paste(b, (W + 40, 20))
    sheet.save(os.path.join(OUT, f'preview {title}.png'))
    print('ok', title)
