"""Review sheet of small round elements and gradients, read straight from the generated .attheme files."""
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
            x = int(v[1:], 16)
            d[k] = ((x >> 16) & 255, (x >> 8) & 255, x & 255)
    return d


def vgrad(im, box, c0, c1, radius=None):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    t = np.linspace(0, 1, h)[:, None, None]
    arr = (np.array(c0) * (1 - t) + np.array(c1) * t).astype('uint8')
    g = Image.fromarray(np.repeat(arr, w, 1), 'RGB')
    m = Image.new('L', (w, h), 0)
    if radius is None:
        ImageDraw.Draw(m).ellipse((0, 0, w - 1, h - 1), fill=255)
    else:
        ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius, fill=255)
    im.paste(g, (x0, y0), m)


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
        acc += dd[..., None] * np.array(col); ws += dd
    return Image.fromarray((acc / ws[..., None]).astype('uint8'), 'RGB')


def sheet(n):
    d = load(n)
    W, H = 760, 980
    im = Image.new('RGB', (W, H), d['windowBackgroundWhite'])
    dr = ImageDraw.Draw(im)
    txt, mut = d['chats_name'], d['chats_message']
    dr.text((24, 18), f'{n}：小圆球与渐变', fill=txt, font=F(24))
    # default avatars
    dr.text((24, 64), '默认头像渐变（群成员 / 联系人）', fill=mut, font=F(16))
    for i, c in enumerate(['Red', 'Orange', 'Violet', 'Green', 'Cyan', 'Blue', 'Pink']):
        x = 24 + i * 100
        vgrad(im, (x, 92, x + 76, 168), d['avatar_background' + c], d['avatar_background2' + c])
        dr = ImageDraw.Draw(im)
        dr.text((x + 26, 112), 'AB'[i % 2], fill=(255, 255, 255), font=F(30))
        dr.text((x + 8, 174), c, fill=mut, font=F(14))
    # saved / archive / story ring
    dr.text((24, 210), '收藏夹头像 · 快拍头像圈 · 在线点', fill=mut, font=F(16))
    vgrad(im, (24, 240, 100, 316), d['avatar_backgroundSaved'], d['avatar_background2Saved'])
    ring = Image.new('RGB', (88, 88)); vgrad(ring, (0, 0, 88, 88), d['stories_circle1'], d['stories_circle2'])
    m = Image.new('L', (88, 88), 0); ImageDraw.Draw(m).ellipse((0, 0, 87, 87), fill=255); ImageDraw.Draw(m).ellipse((5, 5, 82, 82), fill=0)
    im.paste(ring, (130, 234), m)
    dr = ImageDraw.Draw(im)
    dr.ellipse((141, 245, 207, 311), fill=(244, 123, 103))
    vgrad(im, (240, 240, 316, 316), d['avatar_backgroundBlue'], d['avatar_background2Blue'])
    dr = ImageDraw.Draw(im)
    dr.ellipse((294, 294, 322, 322), fill=d['windowBackgroundWhite']); dr.ellipse((299, 299, 317, 317), fill=d['chats_onlineCircle'])
    # badges
    dr.text((24, 350), '未读圆标 · 静音 · @提及 · 文件夹标签数字', fill=mut, font=F(16))
    for j, (bg, fg, t) in enumerate([('chats_unreadCounter', 'chats_unreadCounterText', '3'), ('chats_unreadCounterMuted', 'chats_unreadCounterText', '12'),
                                     ('chats_unreadCounter', 'chats_mentionIcon', '@'), ('chats_tabUnreadActiveBackground', 'chats_unreadCounterText', '4'),
                                     ('chats_tabUnreadUnactiveBackground', 'chats_unreadCounterText', '11')]):
        x = 24 + j * 90
        dr.rounded_rectangle((x, 380, x + 52, 412), 16, fill=d[bg]); dr.text((x + 18, 383), t, fill=d[fg], font=F(20))
    # round buttons
    dr.text((24, 446), '圆形按钮：新建 · 发送 · 语音 · 下载 · 跳到底部', fill=mut, font=F(16))
    for j, (bg, fg) in enumerate([('chats_actionBackground', 'chats_actionIcon'), ('chat_messagePanelSend', 'chats_actionIcon'),
                                  ('chat_messagePanelVoiceBackground', 'chats_actionIcon'), ('chat_inLoader', 'chat_inMediaIcon'),
                                  ('chat_goDownButton', 'chat_messagePanelIcons')]):
        x = 24 + j * 100
        dr.ellipse((x, 476, x + 64, 540), fill=d[bg]); dr.ellipse((x + 24, 500, x + 40, 516), fill=d[fg])
    # checks
    dr.text((24, 574), '勾选框 · 单选 · 开关 · 附件图标', fill=mut, font=F(16))
    dr.ellipse((24, 604, 56, 636), fill=d['checkboxSquareBackground']); dr.line((32, 620, 38, 627), fill=d['checkboxSquareCheck'], width=3); dr.line((38, 627, 49, 612), fill=d['checkboxSquareCheck'], width=3)
    dr.ellipse((80, 604, 112, 636), outline=d['radioBackground'], width=3)
    dr.ellipse((130, 604, 162, 636), outline=d['radioBackgroundChecked'], width=3); dr.ellipse((138, 612, 154, 628), fill=d['radioBackgroundChecked'])
    dr.rounded_rectangle((186, 608, 238, 632), 12, fill=d['switchTrackChecked']); dr.ellipse((214, 610, 234, 630), fill=d['windowBackgroundWhite'])
    dr.rounded_rectangle((256, 608, 308, 632), 12, fill=d['switchTrack']); dr.ellipse((260, 610, 280, 630), fill=d['windowBackgroundWhite'])
    for j, k in enumerate(['Gallery', 'Location', 'Contact', 'Poll', 'Audio']):
        x = 340 + j * 80
        dr.ellipse((x, 600, x + 44, 644), fill=d[f'chat_attach{k}Background']); dr.rounded_rectangle((x + 15, 615, x + 29, 629), 3, outline=d['chat_attachIcon'], width=2)
    # gradients
    dr.text((24, 676), '背景动态渐变 · 发出气泡 4 色渐变', fill=mut, font=F(16))
    wall = [d['chat_wallpaper'], d['chat_wallpaper_gradient_to'], d['key_chat_wallpaper_gradient_to2'], d['key_chat_wallpaper_gradient_to3']]
    im.paste(freeform(wall, 340, 260), (24, 704))
    ob = [d['chat_outBubble'], d['chat_outBubbleGradient'], d['chat_outBubbleGradient2'], d['chat_outBubbleGradient3']]
    bub = freeform(ob, 340, 260)
    bg = freeform(wall, 340, 260)
    m = Image.new('L', (340, 260), 0); md = ImageDraw.Draw(m)
    for y in (24, 104, 184):
        md.rounded_rectangle((60, y, 320, y + 60), 18, fill=255)
    bg.paste(bub, (0, 0), m)
    im.paste(bg, (396, 704))
    dr = ImageDraw.Draw(im)
    for y in (24, 104, 184):
        dr.text((396 + 80, 704 + y + 18), '发出的消息', fill=d['chat_messageTextOut'], font=F(18))
    return im


a, b = sheet('Retro Raincloud'), sheet('Dusk')
out = Image.new('RGB', (a.width * 2 + 20, a.height), (128, 128, 128))
out.paste(a, (0, 0)); out.paste(b, (a.width + 20, 0))
out.save(os.path.join(OUT, 'circles.png'))
print('ok')
