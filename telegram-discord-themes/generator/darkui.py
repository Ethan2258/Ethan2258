"""Mock of the always-dark screens (photo-viewer save dialog, voice chat), colours read from the .attheme files."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import contrast
OUT = sys.argv[1]
F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', s)
W, H = 520, 1000


def load(n):
    d = {}
    for l in open(os.path.join(OUT, f'Discord {n}.attheme')):
        k, v = l.strip().split('=')
        if v.startswith('#'):
            x = int(v[1:], 16)
            d[k] = ((x >> 16) & 255, (x >> 8) & 255, x & 255, (x >> 24) & 255)
    return d


def screen(n):
    d = load(n); c = lambda k: d[k][:3]
    im = Image.new('RGB', (W, H), (12, 12, 14)); dr = ImageDraw.Draw(im, 'RGBA')
    # photo behind the dialog
    for y in range(60, 420):
        t = (y - 60) / 360
        dr.line((0, y, W, y), fill=(int(90 + 60 * t), int(110 + 40 * t), int(130 - 20 * t)))
    dr.rectangle((0, 0, W, 470), fill=(0, 0, 0, 120))
    # save dialog
    x0, y0, x1, y1 = 40, 120, W - 40, 400
    dr.rounded_rectangle((x0, y0, x1, y1), 22, fill=c('voipgroup_dialogBackground'))
    dr.text((x0 + 28, y0 + 26), '儲存媒體', fill=c('voipgroup_actionBarItems'), font=F(24))
    dr.text((x0 + 28, y0 + 70), '要儲存這張照片，還是全部 2 張照片？', fill=c('voipgroup_actionBarItems'), font=F(17))
    for i, (lab, k) in enumerate([('這張照片', 'voipgroup_listeningText'), ('全部 2 張照片', 'voipgroup_listeningText'), ('取消', 'text_RedBold')]):
        dr.text((x1 - 28 - dr.textlength(lab, font=F(19)), y0 + 128 + i * 44), lab, fill=c(k), font=F(19))
    # voice chat
    y = 480
    dr.rectangle((0, y, W, H), fill=c('voipgroup_listViewBackground'))
    dr.rectangle((0, y, W, y + 64), fill=c('voipgroup_actionBarUnscrolled'))
    dr.text((24, y + 18), '語音聊天', fill=c('voipgroup_actionBarItems'), font=F(22))
    y += 80
    for name, st, k in [('Nelly', '正在說話', 'voipgroup_speakingText'), ('你', '正在聆聽', 'voipgroup_listeningText'), ('Alex', '已靜音', 'voipgroup_lastSeenText')]:
        dr.rounded_rectangle((16, y, W - 16, y + 62), 14, fill=c('voipgroup_inviteMembersBackground'))
        dr.ellipse((28, y + 10, 70, y + 52), fill=(160, 140, 200))
        dr.text((84, y + 8), name, fill=c('voipgroup_nameText'), font=F(19))
        dr.text((84, y + 34), st, fill=c(k), font=F(15))
        y += 72
    # big button + side buttons
    cx, cy = W // 2, H - 150
    for i in range(60, 0, -1):
        t = i / 60
        a, b = c('voipgroup_muteButton'), c('voipgroup_muteButton2')
        col = tuple(int(a[j] * t + b[j] * (1 - t)) for j in range(3))
        dr.ellipse((cx - i - 20, cy - i - 20, cx + i + 20, cy + i + 20), fill=col)
    for sx, k in [(cx - 160, 'voipgroup_soundButtonActive'), (cx + 160, 'voipgroup_leaveButton')]:
        dr.ellipse((sx - 34, cy - 34, sx + 34, cy + 34), fill=d[k])
    # muted-state button, small
    a, b = c('voipgroup_unmuteButton'), c('voipgroup_unmuteButton2')
    dr.ellipse((W - 90, H - 90, W - 30, H - 30), fill=tuple((a[j] + b[j]) // 2 for j in range(3)))
    return im, [(k, round(contrast(c(k), c('voipgroup_dialogBackground')), 2)) for k in ('voipgroup_listeningText', 'voipgroup_actionBarItems', 'text_RedBold')]


a, ca = screen('Retro Raincloud'); b, cb = screen('Dusk')
out = Image.new('RGB', (W * 2 + 20, H), (128, 128, 128)); out.paste(a, (0, 0)); out.paste(b, (W + 20, 0))
out.save(os.path.join(OUT, 'darkui.png')); print(ca, cb)
