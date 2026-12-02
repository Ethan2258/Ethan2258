"""Chat-detail mock (pinned bar, typing, reply quote, forward, link preview, reactions, bot buttons,
voice, code, unread divider, reply panel), colours read from the generated .attheme files."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import textfx  # noqa: F401  (font fallback for symbols and emoji)

OUT = sys.argv[1]
F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', s)
W, H = 560, 1240


def load(n):
    d = {}
    for l in open(os.path.join(OUT, f'Discord {n}.attheme')):
        k, v = l.strip().split('=')
        if v.startswith('#'):
            x = int(v[1:], 16)
            d[k] = ((x >> 16) & 255, (x >> 8) & 255, x & 255, (x >> 24) & 255)
    return d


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
        acc += dd[..., None] * np.array(col[:3]); ws += dd
    return Image.fromarray((acc / ws[..., None]).astype('uint8'), 'RGB')


def a(c, alpha=None):
    return c[:3] + ((c[3] if alpha is None else alpha),)


def screen(n):
    d = load(n)
    wall = [d['chat_wallpaper'], d['chat_wallpaper_gradient_to'], d['key_chat_wallpaper_gradient_to2'], d['key_chat_wallpaper_gradient_to3']]
    ob = [d['chat_outBubble'], d['chat_outBubbleGradient'], d['chat_outBubbleGradient2'], d['chat_outBubbleGradient3']]
    im = freeform(wall, W, H)
    outbg = freeform(ob, W, H)
    dr = ImageDraw.Draw(im, 'RGBA')
    # header
    dr.rectangle((0, 0, W, 96), fill=a(d['actionBarDefault'], 255))
    dr.ellipse((60, 20, 112, 72), fill=(244, 123, 103))
    dr.text((126, 22), 'Nelly', fill=d['actionBarDefaultTitle'][:3], font=F(24))
    dr.text((126, 56), '正在输入…', fill=d['chat_status'][:3], font=F(17))
    # pinned bar
    dr.rectangle((0, 96, W, 150), fill=a(d['chat_topPanelBackground'], 255))
    dr.rectangle((14, 104, 18, 142), fill=d['chat_topPanelLine'][:3])
    dr.text((30, 102), '置顶消息', fill=d['chat_topPanelTitle'][:3], font=F(16))
    dr.text((30, 124), '周六晚上 8 点一起打球', fill=d['chat_topPanelMessage'][:3], font=F(16))
    dr.text((W - 34, 110), '×', fill=d['chat_topPanelClose'][:3], font=F(24))
    y = 170
    # date pill
    dr.rounded_rectangle((W / 2 - 50, y, W / 2 + 50, y + 30), 15, fill=a(d['chat_serviceBackground']))
    dr.text((W / 2 - 22, y + 4), '今天', fill=d['chat_serviceText'][:3], font=F(17)); y += 46
    # incoming with reply quote + reactions
    dr.rounded_rectangle((14, y, 400, y + 150), 18, fill=a(d['chat_inBubble'], 255))
    dr.rounded_rectangle((26, y + 12, 388, y + 64), 8, fill=a(d['chat_inReplyLine'], 0x1f))
    dr.rectangle((26, y + 12, 30, y + 64), fill=d['chat_inReplyLine'][:3])
    dr.text((40, y + 14), '你', fill=d['chat_inReplyNameText'][:3], font=F(16))
    dr.text((40, y + 38), '图片', fill=d['chat_inReplyMediaMessageText'][:3], font=F(15))
    dr.text((28, y + 74), '这张照片拍得真好！', fill=d['chat_messageTextIn'][:3], font=F(20))
    dr.rounded_rectangle((28, y + 108, 96, y + 138), 15, fill=a(d['chat_inReactionButtonBackground'], 0x26))
    dr.text((40, y + 111), '❤ 2', fill=d['chat_inReactionButtonText'][:3], font=F(16))
    dr.rounded_rectangle((104, y + 108, 172, y + 138), 15, fill=a(d['chat_inReactionButtonBackground'], 255))
    dr.text((116, y + 111), '👍 1', fill=d['chat_inReactionButtonTextSelected'][:3], font=F(16))
    dr.text((300, y + 118), '👁 12  21:02', fill=d['chat_inTimeText'][:3], font=F(14))
    y += 166
    # outgoing with forward + link preview
    box = (130, y, W - 14, y + 196)
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle(box, 18, fill=255)
    im.paste(outbg, (0, 0), m); dr = ImageDraw.Draw(im, 'RGBA')
    dr.text((144, y + 10), '转发自 Discord 中文社区', fill=d['chat_outForwardedNameText'][:3], font=F(15))
    dr.text((144, y + 34), '看看这个 ', fill=d['chat_messageTextOut'][:3], font=F(19))
    dr.text((230, y + 34), 'discord.com/themes', fill=d['chat_messageLinkOut'][:3], font=F(19))
    dr.rounded_rectangle((144, y + 66, W - 28, y + 156), 8, fill=a(d['chat_outPreviewLine'], 0x1f))
    dr.rectangle((144, y + 66, 148, y + 156), fill=d['chat_outPreviewLine'][:3])
    dr.text((158, y + 72), 'Discord', fill=d['chat_outSiteNameText'][:3], font=F(15))
    dr.text((158, y + 96), '用渐变主题装扮你的 Discord', fill=d['chat_messageTextOut'][:3], font=F(16))
    dr.text((158, y + 122), 'Nitro 主题，多种颜色可选', fill=d['chat_outTimeText'][:3], font=F(14))
    dr.text((W - 110, y + 168), '21:05 ✓✓', fill=d['chat_outTimeText'][:3], font=F(14))
    y += 210
    # bot inline buttons (service background)
    for j, lab in enumerate(['查看详情', '下载主题']):
        x0 = 130 + j * 214
        dr.rounded_rectangle((x0, y, x0 + 206, y + 40), 12, fill=a(d['chat_serviceBackground']))
        dr.text((x0 + 66, y + 9), lab, fill=d['chat_botButtonText'][:3], font=F(17))
    y += 56
    # unread divider
    dr.rectangle((0, y, W, y + 34), fill=a(d['chat_unreadMessagesStartBackground']))
    dr.text((W / 2 - 40, y + 6), '未读消息', fill=d['chat_unreadMessagesStartText'][:3], font=F(17)); y += 48
    # incoming voice + code
    dr.rounded_rectangle((14, y, 380, y + 74), 18, fill=a(d['chat_inBubble'], 255))
    dr.ellipse((26, y + 12, 76, y + 62), fill=d['chat_inLoader'][:3])
    dr.polygon([(44, y + 26), (62, y + 37), (44, y + 48)], fill=d['chat_inMediaIcon'][:3])
    for i in range(36):
        h = 6 + int(14 * abs(np.sin(i * 0.7)))
        col = d['chat_inVoiceSeekbarFill'] if i < 14 else d['chat_inVoiceSeekbar']
        dr.rectangle((90 + i * 6, y + 30 - h // 2, 93 + i * 6, y + 30 + h // 2), fill=col[:3])
    dr.text((90, y + 48), '0:14', fill=d['chat_inAudioDurationText'][:3], font=F(14))
    y += 88
    dr.rounded_rectangle((14, y, 420, y + 120), 18, fill=a(d['chat_inBubble'], 255))
    cb = d['chat_inCodeBackground']
    dr.rounded_rectangle((26, y + 12, 408, y + 106), 8, fill=a(cb, 0x1a))
    yy = y + 20
    for parts in [[('def ', 'code_keyword'), ('theme', 'code_function'), ('(name):', 'code_operator')],
                  [('    return ', 'code_keyword'), ('"Dusk"', 'code_string'), (' * ', 'code_operator'), ('2', 'code_number')],
                  [('    # 黄昏主题', 'code_comment')]]:
        x = 38
        for t, k in parts:
            c = d[k]
            col = c[:3] if c[3] == 255 else tuple(int(c[i] * c[3] / 255 + d['chat_inBubble'][i] * (1 - c[3] / 255)) for i in range(3))
            dr.text((x, yy), t, fill=col, font=F(16)); x += dr.textlength(t, font=F(16))
        yy += 26
    # reply panel above the input
    dr.rectangle((0, H - 150, W, H), fill=a(d['chat_messagePanelBackground'], 255))
    dr.line((0, H - 150, W, H - 150), fill=d['chat_replyPanelLine'][:3])
    dr.text((18, H - 140), '↩', fill=d['chat_replyPanelIcons'][:3], font=F(24))
    dr.rectangle((52, H - 140, 55, H - 100), fill=d['chat_replyPanelIcons'][:3])
    dr.text((64, H - 142), '回复 Nelly', fill=d['chat_replyPanelName'][:3], font=F(16))
    dr.text((64, H - 120), '这张照片拍得真好！', fill=d['chat_messagePanelHint'][:3], font=F(15))
    dr.text((W - 34, H - 136), '×', fill=d['chat_replyPanelClose'][:3], font=F(24))
    dr.text((24, H - 70), '输入消息', fill=d['chat_messagePanelHint'][:3], font=F(20))
    dr.ellipse((W - 72, H - 86, W - 16, H - 30), fill=d['chat_messagePanelVoiceBackground'][:3])
    # scroll-down button with counter
    dr.ellipse((W - 70, H - 230, W - 18, H - 178), fill=d['chat_goDownButton'][:3])
    dr.text((W - 52, H - 220), '⌄', fill=d['chat_messagePanelIcons'][:3], font=F(26))
    dr.ellipse((W - 46, H - 242, W - 18, H - 214), fill=d['chat_goDownButtonCounterBackground'][:3])
    dr.text((W - 37, H - 240), '3', fill=d['chat_goDownButtonCounter'][:3], font=F(16))
    return im


x, y_ = screen('Retro Raincloud'), screen('Dusk')
out = Image.new('RGB', (W * 2 + 20, H), (128, 128, 128))
out.paste(x, (0, 0)); out.paste(y_, (W + 20, 0))
out.save(os.path.join(OUT, 'details.png'))
print('ok')
