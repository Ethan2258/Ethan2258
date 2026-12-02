"""Mock-up preview of the generated Telegram themes, laid out like the current
Telegram Android UI (floating folder tabs, glass bottom navigation, pill header)."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import textfx  # noqa: F401  (font fallback for symbols and emoji)

OUT = sys.argv[1]
pal = json.load(open(os.path.join(OUT, 'palette.json')))
FONT = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
f = lambda s: ImageFont.truetype(FONT, s)
W, H = 540, 1170


def c(h, a=None):
    if isinstance(h, (list, tuple)):
        return tuple(h)
    h = h.lstrip('#')
    if len(h) == 8:
        v = tuple(int(h[i:i+2], 16) for i in (0, 2, 4, 6))
    else:
        v = tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
    return v if a is None else v[:3] + (a,)


def shadow(im, box, r, alpha=40, blur=10):
    sh = Image.new('L', im.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle((box[0], box[1] + 4, box[2], box[3] + 4), r, fill=alpha)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    im.paste(Image.new('RGB', im.size, (0, 0, 0)), (0, 0), sh)


def grad_fill(im, box, r, c0, c1, vertical=False):
    x0, y0, x1, y1 = [int(v) for v in box]
    w, h = x1 - x0, y1 - y0
    t = np.linspace(0, 1, h if vertical else w)
    a, b = np.array(c(c0)[:3]), np.array(c(c1)[:3])
    line = (a + (b - a) * t[:, None]).astype('uint8')
    arr = np.repeat(line[:, None, :], w, 1) if vertical else np.repeat(line[None, :, :], h, 0)
    g = Image.fromarray(arr, 'RGB')
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    im.paste(g, (x0, y0), m)


def freeform(cols, w, h):
    """Telegram's free-form gradient (port of image.cpp generateGradient, phase 0)."""
    pts = [(0.80, 0.90), (0.35, 0.75), (0.20, 0.10), (0.65, 0.25)]
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float64)
    cx = xs / w - 0.5; cy = ys / h - 0.5
    th = (0.35 * np.sqrt(cx * cx + cy * cy)) ** 2 * 6.4
    px = np.clip(0.5 + cx * np.cos(th) - cy * np.sin(th), 0, 1)
    py = np.clip(0.5 + cx * np.sin(th) + cy * np.cos(th), 0, 1)
    acc = np.zeros((h, w, 3)); wsum = np.zeros((h, w))
    for (qx, qy), col in zip(pts, cols):
        d = np.maximum(0, 0.9 - np.sqrt((px - qx) ** 2 + (py - qy) ** 2)) ** 4
        acc += d[..., None] * np.array(c(col)[:3]); wsum += d
    return Image.fromarray((acc / wsum[..., None]).astype('uint8'), 'RGB')


# ---------------------------------------------------------------- icons
def i_search(d, x, y, col):
    d.ellipse((x - 11, y - 11, x + 6, y + 6), outline=col, width=3); d.line((x + 4, y + 4, x + 12, y + 12), fill=col, width=4)

def i_dots(d, x, y, col):
    for k in (-10, 0, 10): d.ellipse((x - 3, y + k - 3, x + 3, y + k + 3), fill=col)

def i_send(d, x, y, col):
    d.polygon([(x - 11, y - 11), (x + 13, y), (x - 11, y + 11), (x - 6, y)], fill=col)

def i_mic(d, x, y, col):
    d.rounded_rectangle((x - 6, y - 13, x + 6, y + 4), 6, fill=col)
    d.arc((x - 11, y - 6, x + 11, y + 10), 0, 180, fill=col, width=3); d.line((x, y + 10, x, y + 15), fill=col, width=3)

def i_smile(d, x, y, col):
    d.rounded_rectangle((x - 13, y - 13, x + 13, y + 13), 7, outline=col, width=3)
    d.ellipse((x - 7, y - 5, x - 3, y - 1), fill=col); d.ellipse((x + 3, y - 5, x + 7, y - 1), fill=col)
    d.arc((x - 7, y - 3, x + 7, y + 8), 20, 160, fill=col, width=3)

def i_clip(d, x, y, col):
    d.arc((x - 8, y - 14, x + 8, y + 14), 200, 520, fill=col, width=3)

def i_chat(d, x, y, col):
    d.ellipse((x - 14, y - 12, x + 14, y + 10), fill=col); d.polygon([(x - 10, y + 4), (x - 14, y + 15), (x - 2, y + 8)], fill=col)

def i_person(d, x, y, col):
    d.ellipse((x - 14, y - 14, x + 14, y + 14), outline=col, width=3)
    d.ellipse((x - 5, y - 9, x + 5, y + 1), outline=col, width=3); d.arc((x - 9, y + 1, x + 9, y + 15), 200, 340, fill=col, width=3)

def i_gear(d, x, y, col):
    for a in range(0, 360, 45):
        r = np.radians(a); d.line((x, y, x + 14 * np.cos(r), y + 14 * np.sin(r)), fill=col, width=5)
    d.ellipse((x - 10, y - 10, x + 10, y + 10), fill=col)

def i_back(d, x, y, col):
    d.line((x - 10, y, x + 10, y), fill=col, width=3); d.line((x - 10, y, x - 2, y - 8), fill=col, width=3); d.line((x - 10, y, x - 2, y + 8), fill=col, width=3)

def i_bookmark(d, x, y, col):
    d.polygon([(x - 8, y - 11), (x + 8, y - 11), (x + 8, y + 11), (x, y + 5), (x - 8, y + 11)], outline=col, width=3)

def i_down(d, x, y, col):
    d.line((x, y - 10, x, y + 9), fill=col, width=3); d.line((x - 8, y + 2, x, y + 10), fill=col, width=3); d.line((x + 8, y + 2, x, y + 10), fill=col, width=3)

def logo(d, x, y, P):
    d.ellipse((x - 18, y - 18, x + 18, y + 18), fill=c(P['accent']))
    d.polygon([(x - 10, y), (x + 9, y - 8), (x + 4, y + 9), (x - 1, y + 3)], fill=c(P['on_accent']))


# ---------------------------------------------------------------- screens
def chat_list(P):
    im = Image.new('RGB', (W, H), c(P['list']))
    d = ImageDraw.Draw(im, 'RGBA')
    logo(d, 40, 76, P)
    d.text((66, 58), 'Telegram', fill=c(P['title_color']), font=f(30))
    i_search(d, 440, 74, c(P['interactive'])); i_dots(d, 500, 74, c(P['interactive']))
    # floating folder tabs
    shadow(im, (14, 116, W - 14, 168), 26, 30, 8)
    d = ImageDraw.Draw(im, 'RGBA')
    d.rounded_rectangle((14, 116, W - 14, 168), 26, fill=c(P['raised']))
    d.rounded_rectangle((20, 122, 150, 162), 20, fill=c(P['accent'], 0x2e))
    d.text((42, 128), '全部', fill=c(P['brand']), font=f(22))
    d.ellipse((96, 129, 122, 155), fill=c(P['accent'])); d.text((104, 129), '4', fill=c(P['on_accent']), font=f(19))
    d.text((180, 128), '常用', fill=c(P['interactive']), font=f(22))
    d.ellipse((232, 129, 262, 155), fill=c(P['muted_badge'])); d.text((237, 130), '11', fill=(255, 255, 255), font=f(18))
    d.text((300, 128), '拼车', fill=c(P['interactive']), font=f(22))
    d.text((390, 128), '模块/软件', fill=c(P['interactive']), font=f(22))
    rows = [('Setupの闲聊聚落', 'YangTao: /bin 44173781', '09:33', 18, 'muted', '#f7a8c8'),
            ('SIMHub官方交流群', '纸船: 因为小白易上手', '09:33', 12, 'muted', '#4f7cff'),
            ('Project X', '😠: 贴图', '09:32', 1, 'muted', '#8a6a4a'),
            ('我的收藏', 'Discord Retro Raincloud.attheme', '09:32', 0, 'saved', None),
            ('Nelly', '享受您的西班牙之旅！', '09:30', 2, 'unread', '#f47b67'),
            ('猫头鹰俱乐部', 'XUWU: 干tm的', '09:31', 1, 'muted', '#222222'),
            ('Esim.Kim中文交流群', '🍑 ™: 送我 感恩', '09:30', 0, None, '#f3d9ec')]
    y = 184
    for n, m, t, u, kind, av in rows:
        if kind == 'saved':
            grad_fill(im, (18, y + 6, 82, y + 70), 32, P['saved_avatar'][0], P['saved_avatar'][1], vertical=True)
            d = ImageDraw.Draw(im, 'RGBA'); i_bookmark(d, 50, y + 38, (255, 255, 255))
        else:
            d.ellipse((18, y + 6, 82, y + 70), fill=c(av))
        d.text((98, y + 10), n, fill=c(P['header']), font=f(23))
        d.text((98, y + 44), m, fill=c(P['brand'] if kind == 'saved' else P['muted']), font=f(20))
        tag = {'Setupの闲聊聚落': ('常用', 'Green'), 'SIMHub官方交流群': ('常用', 'Green'), 'Project X': ('拼车', 'Violet'),
               'Nelly': ('私聊', 'Blue'), '猫头鹰俱乐部': ('常用', 'Green'), 'Esim.Kim中文交流群': ('模块', 'Orange')}.get(n)
        if tag:
            tc = c(P['names'][tag[1]]); tw = d.textlength(tag[0], font=f(14))
            d.rounded_rectangle((98, y + 70, 98 + tw + 14, y + 90), 6, fill=tc[:3] + (0x33 if P['dark'] else 0x1a,))
            d.text((105, y + 71), tag[0], fill=tc, font=f(14))
        d.text((W - 22 - d.textlength(t, font=f(17)), y + 14), t, fill=c(P['muted']), font=f(17))
        if u:
            s = str(u); tw = d.textlength(s, font=f(17))
            bx = W - 22 - max(30, tw + 18)
            d.rounded_rectangle((bx, y + 42, W - 22, y + 72), 15, fill=c(P['accent'] if kind == 'unread' else P['muted_badge']))
            d.text((bx + (W - 22 - bx - tw) / 2, y + 46), s, fill=c(P['on_accent']) if kind == 'unread' else (255, 255, 255), font=f(17))
        y += 100
    # floating action + glass bottom navigation
    shadow(im, (60, H - 120, W - 60, H - 46), 37, 40, 10)
    d = ImageDraw.Draw(im, 'RGBA')
    d.rounded_rectangle((60, H - 120, W - 60, H - 46), 37, fill=c(P['raised']))
    d.rounded_rectangle((68, H - 114, 176, H - 52), 31, fill=c(P['accent'], 0x2e))
    i_chat(d, 122, H - 94, c(P['brand'])); d.text((100, H - 78), '聊天室', fill=c(P['brand']), font=f(15))
    d.ellipse((134, H - 116, 158, H - 92), fill=c(P['accent'])); d.text((141, H - 116), '4', fill=c(P['on_accent']), font=f(16))
    for x, lab, ic in ((222, '联络人', i_person), (322, '设定', i_gear), (420, '资料页', None)):
        if ic: ic(d, x, H - 94, c(P['interactive']))
        else: d.ellipse((x - 14, H - 108, x + 14, H - 80), fill=c('#e0453a'))
        d.text((x - d.textlength(lab, font=f(15)) / 2, H - 78), lab, fill=c(P['interactive']), font=f(15))
    return im


def chat(P):
    im = freeform(P['wall4'], W, H)
    d = ImageDraw.Draw(im, 'RGBA')
    # pill header
    for box in ((12, 50, 72, 110), (82, 50, 410, 110), (420, 50, W - 12, 110)):
        shadow(im, box, 30, 30, 8)
    d = ImageDraw.Draw(im, 'RGBA')
    d.rounded_rectangle((12, 50, 72, 110), 30, fill=c(P['raised']))
    i_back(d, 42, 80, c(P['interactive']))
    d.rounded_rectangle((82, 50, 410, 110), 30, fill=c(P['raised']))
    grad_fill(im, (88, 56, 136, 104), 24, P['saved_avatar'][0], P['saved_avatar'][1], vertical=True)
    d = ImageDraw.Draw(im, 'RGBA'); i_bookmark(d, 112, 80, (255, 255, 255))
    d.text((150, 66), '我的收藏', fill=c(P['header']), font=f(24))
    d.rounded_rectangle((420, 50, W - 12, 110), 30, fill=c(P['raised']))
    i_search(d, 460, 78, c(P['interactive'])); i_dots(d, 500, 80, c(P['interactive']))
    # messages
    svc = c(P['service'])
    d.rounded_rectangle((W / 2 - 58, 600, W / 2 + 58, 632), 16, fill=svc if len(svc) == 4 else svc + (255,))
    d.text((W / 2 - 38, 604), '11月28日', fill=(255, 255, 255), font=f(18))
    y = 650
    files = [('Dusk.attheme', '62.0 KB ATTHEME', '08:37', False),
             ('Retro-Raincloud.attheme', '273.8 KB ATTHEME', '08:38', False),
             ('Discord Retro Raincloud.attheme', '28.0 KB ATTHEME', '09:32', True)]
    for name, size, tm, done in files:
        box = (96, y, W - 14, y + 82)
        grad_fill(im, box, 20, P['out_grad'][(files.index((name, size, tm, done))) % 4], P['out_grad'][(files.index((name, size, tm, done)) + 1) % 4])
        d = ImageDraw.Draw(im, 'RGBA')
        d.ellipse((108, y + 13, 164, y + 69), fill=c(P['out_ctl']))
        if done: d.rounded_rectangle((126, y + 27, 146, y + 55), 3, fill=c(P['out_ctl_on']))
        else: i_down(d, 136, y + 41, c(P['out_ctl_on']))
        d.text((178, y + 14), name, fill=c(P['out_accent']), font=f(21))
        d.text((178, y + 46), size, fill=c(P['out_text2']), font=f(16))
        d.text((W - 92, y + 54), tm + ' ✓', fill=c(P['out_text2']), font=f(15))
        y += 90
    d.rounded_rectangle((14, y + 6, 360, y + 96), 20, fill=c(P['bubble_in']))
    d.text((32, y + 14), 'monitor', fill=c(P['names']['Violet']), font=f(19))
    d.text((32, y + 42), '收到啦，晚点试试', fill=c(P['normal']), font=f(21))
    d.text((296, y + 72), '09:40', fill=c(P['muted']), font=f(15))
    # emoji status after the chat title, like the screenshot
    d.ellipse((262, 66, 290, 94), fill=c(P['accent']))
    # input bar + mic
    shadow(im, (12, H - 96, W - 86, H - 30), 33, 30, 8)
    d = ImageDraw.Draw(im, 'RGBA')
    d.rounded_rectangle((12, H - 96, W - 86, H - 30), 33, fill=c(P['raised']))
    i_smile(d, 46, H - 63, c(P['interactive'])); d.text((76, H - 77), '输入讯息', fill=c(P['muted']), font=f(22))
    i_clip(d, W - 122, H - 63, c(P['interactive']))
    d.ellipse((W - 78, H - 98, W - 12, H - 32), fill=c(P['accent']))
    i_mic(d, W - 45, H - 66, c(P['on_accent']))
    return im


def desktop(P, title):
    import zipfile, io
    DW, DH = 1280, 760
    z = zipfile.ZipFile(os.path.join(OUT, f'Discord {title}.tdesktop-theme'))
    cols = dict(l.split(': ', 1) for l in z.read('colors.tdesktop-theme').decode().splitlines() if ': ' in l and not l.startswith('//'))
    def k(name):
        v = cols[name].rstrip(';')
        while not v.startswith('#'):
            v = cols[v].rstrip(';')
        return c(v[:7])
    im = Image.new('RGB', (DW, DH), k('windowBg'))
    bg = Image.open(io.BytesIO(z.read('background.jpg'))).convert('RGB').resize((DW - 420, DH - 60))
    im.paste(bg, (420, 60))
    d = ImageDraw.Draw(im, 'RGBA')
    d.rectangle((0, 0, 72, DH), fill=k('sideBarBg'))
    for i, lab in enumerate(['全部', '常用', '拼车']):
        y = 20 + i * 76
        if i == 0: d.rectangle((0, y - 6, 72, y + 64), fill=k('sideBarBgActive'))
        i_chat(d, 36, y + 18, k('sideBarIconFgActive') if i == 0 else k('sideBarIconFg'))
        d.text((36 - d.textlength(lab, font=f(14)) / 2, y + 38), lab, fill=k('sideBarTextFgActive') if i == 0 else k('sideBarTextFg'), font=f(14))
    d.rounded_rectangle((86, 14, 406, 48), 17, fill=k('filterInputInactiveBg'))
    d.text((112, 20), '搜索', fill=k('windowSubTextFg'), font=f(18))
    names = [('Setupの闲聊聚落', 'YangTao: /bin 44173781', 18, False), ('我的收藏', 'Discord Retro Raincloud.attheme', 0, True),
             ('SIMHub官方交流群', '纸船: 因为小白易上手', 12, False), ('Nelly', '享受您的西班牙之旅！', 2, False), ('Project X', '贴图', 1, False)]
    av = ['#f7a8c8', None, '#4f7cff', '#f47b67', '#8a6a4a']
    for i, (n, m, u, act) in enumerate(names):
        y = 62 + i * 72
        hov = (i == 3)
        if act: d.rectangle((72, y, 420, y + 72), fill=k('dialogsBgActive'))
        if hov: d.rectangle((72, y, 420, y + 72), fill=k('dialogsBgOver'))
        if av[i]: d.ellipse((86, y + 10, 138, y + 62), fill=c(av[i]))
        else:
            d.ellipse((86, y + 10, 138, y + 62), fill=c(P['saved_avatar'][1])); i_bookmark(d, 112, y + 36, (255, 255, 255))
        d.text((152, y + 12), n, fill=k('dialogsNameFgActive') if act else k('dialogsNameFg'), font=f(19))
        d.text((152, y + 40), m, fill=k('dialogsTextFgActive') if act else k('dialogsTextFg'), font=f(16))
        if u:
            s_ = str(u); tw = d.textlength(s_, font=f(15))
            d.rounded_rectangle((404 - tw - 18, y + 40, 404, y + 64), 12, fill=k('dialogsUnreadBgMuted') if i != 3 else k('dialogsUnreadBgOver'))
            d.text((404 - tw - 9, y + 43), s_, fill=k('dialogsUnreadFgOver') if hov else k('dialogsUnreadFg'), font=f(15))
    d.line((420, 0, 420, DH), fill=k('shadowFg')[:3] + (40,), width=1)
    d.rectangle((420, 0, DW, 60), fill=k('topBarBg'))
    d.text((440, 10), '我的收藏', fill=k('dialogsNameFg'), font=f(20)); d.text((440, 36), '3 个文件', fill=k('windowSubTextFg'), font=f(14))
    # selection-mode buttons (forward / delete with counter), as in the screenshot
    bx = 900
    for lab in ('转发', '删除'):
        d.rounded_rectangle((bx, 12, bx + 112, 50), 8, fill=k('activeButtonBg'))
        d.text((bx + 22, 19), lab, fill=k('activeButtonFg'), font=f(18))
        d.text((bx + 76, 19), '1', fill=k('activeButtonSecondaryFg'), font=f(18))
        bx += 126
    y = 380
    for name, size in (('Dusk.attheme', '62.0 KB'), ('Retro-Raincloud.attheme', '273.8 KB'), ('Discord Retro Raincloud.attheme', '28.0 KB')):
        box = (DW - 420, y, DW - 24, y + 64)
        d.rounded_rectangle(box, 14, fill=k('msgOutBg'))
        d.ellipse((box[0] + 10, y + 8, box[0] + 58, y + 56), fill=c(P['accent']))
        i_down(d, box[0] + 34, y + 32, c(P['on_accent']))
        d.text((box[0] + 70, y + 10), name, fill=c(P['out_accent']), font=f(17))
        d.text((box[0] + 70, y + 36), size, fill=k('msgOutDateFg'), font=f(14))
        y += 74
    d.rounded_rectangle((440, y + 6, 780, y + 56), 14, fill=k('msgInBg'))
    d.text((458, y + 18), '收到啦，晚点试试', fill=k('historyTextInFg'), font=f(17))
    d.rectangle((420, DH - 56, DW, DH), fill=k('historyComposeAreaBg'))
    d.text((450, DH - 40), '输入讯息…', fill=k('historyComposeAreaFgService'), font=f(18))
    i_send(d, DW - 40, DH - 28, k('historySendIconFg'))
    # settings box over everything, like the screenshot
    sb = (60, 200, 470, 560)
    d.rectangle((0, 0, DW, DH), fill=(0, 0, 0, 0x50))
    d.rounded_rectangle(sb, 10, fill=k('boxBg'))
    rows = [('语言', '简体中文'), None, ('默认界面缩放比例', ''), ('slider', ''), None, ('Telegram 高级版', ''), ('我的星星', '16.85')]
    y = sb[1] + 10
    for r in rows:
        if r is None:
            d.rectangle((sb[0], y, sb[2], y + 12), fill=k('boxDividerBg')); y += 12; continue
        if r[0] == 'slider':
            d.rounded_rectangle((sb[0] + 60, y + 20, sb[2] - 90, y + 24), 2, fill=k('sliderBgInactive'))
            d.rounded_rectangle((sb[0] + 60, y + 20, sb[0] + 170, y + 24), 2, fill=k('sliderBgActive'))
            d.ellipse((sb[0] + 162, y + 14, sb[0] + 178, y + 30), fill=k('sliderBgActive'))
            d.text((sb[2] - 70, y + 12), '125%', fill=k('windowActiveTextFg'), font=f(16)); y += 46; continue
        d.text((sb[0] + 60, y + 12), r[0], fill=k('windowBoldFg'), font=f(17))
        if r[1]: d.text((sb[2] - 20 - d.textlength(r[1], font=f(16)), y + 13), r[1], fill=k('windowActiveTextFg'), font=f(16))
        y += 46
    return im


def settings(P):
    """Settings page + context menu + snackbar + attach sheet, to review secondary surfaces."""
    im = Image.new('RGB', (W, H), c(P['sunken']))
    d = ImageDraw.Draw(im, 'RGBA')
    d.rectangle((0, 0, W, 110), fill=c(P['list']))
    i_back(d, 34, 74, c(P['interactive'])); d.text((70, 58), '设置', fill=c(P['header']), font=f(28))
    # profile card
    d.rectangle((0, 110, W, 230), fill=c(P['list']))
    grad_fill(im, (24, 124, 112, 212), 44, P['saved_avatar'][0], P['saved_avatar'][1], vertical=True)
    d = ImageDraw.Draw(im, 'RGBA')
    d.text((130, 140), 'Zyh', fill=c(P['header']), font=f(26)); d.text((130, 178), '在线', fill=c(P['brand']), font=f(19))
    tones = P['tones']
    sections = [[('通知与声音', tones['audio'], '', 'sw1'), ('隐私与安全', tones['location'], '', '>'), ('数据与存储', tones['file'], '1.2 GB', '>')],
                [('聊天设置', tones['gallery'], '复古雨云', '>'), ('自动夜间模式', tones['poll'], '', 'sw0'), ('语言', tones['contact'], '简体中文', '>')]]
    y = 246
    for sec in sections:
        d.text((24, y), '常规' if y < 300 else '外观', fill=c(P['brand']), font=f(17)); y += 30
        for i, (lab, tone, val, kind) in enumerate(sec):
            d.rectangle((0, y, W, y + 64), fill=c(P['list']))
            d.rounded_rectangle((22, y + 14, 58, y + 50), 9, fill=c(tone))
            d.text((76, y + 18), lab, fill=c(P['normal']), font=f(21))
            if val: d.text((W - 44 - d.textlength(val, font=f(19)), y + 20), val, fill=c(P['brand']), font=f(19))
            if kind == '>': d.text((W - 30, y + 16), '›', fill=c(P['tertiary']), font=f(26))
            if kind.startswith('sw'):
                on = kind == 'sw1'
                d.rounded_rectangle((W - 78, y + 20, W - 24, y + 44), 12, fill=c(P['accent']) if on else c(P['divider']))
                d.ellipse((W - 48 if on else W - 76, y + 22, W - 28 if on else W - 56, y + 42), fill=(255, 255, 255))
            if i < len(sec) - 1: d.line((76, y + 64, W, y + 64), fill=c(P['divider']), width=1)
            y += 65
        y += 16
    # context menu
    mx, my = 250, 300
    shadow(im, (mx, my, mx + 250, my + 200), 16, 50, 14)
    d = ImageDraw.Draw(im, 'RGBA')
    d.rounded_rectangle((mx, my, mx + 250, my + 200), 16, fill=c(P['menu']))
    for j, lab in enumerate(['回复', '复制', '转发', '删除']):
        yy = my + 14 + j * 46
        col = c(P['danger']) if lab == '删除' else c(P['normal'])
        d.ellipse((mx + 18, yy + 8, mx + 34, yy + 24), outline=c(P['danger']) if lab == '删除' else c(P['interactive']), width=2)
        d.text((mx + 50, yy + 4), lab, fill=col, font=f(20))
    # checkbox row + snackbar
    d.rounded_rectangle((24, 778, 50, 804), 6, fill=c(P['accent']))
    d.line((30, 791, 36, 798), fill=c(P['on_accent']), width=3); d.line((36, 798, 45, 784), fill=c(P['on_accent']), width=3)
    d.text((62, 778), '同时删除对方的记录', fill=c(P['normal']), font=f(19))
    d.rounded_rectangle((16, 830, W - 16, 884), 12, fill=(42, 46, 55) if not P['dark'] else (53, 51, 71))
    d.text((34, 845), '消息已删除', fill=(255, 255, 255), font=f(19))
    d.text((W - 80, 845), '撤销', fill=c('#c3c8ea' if not P['dark'] else '#aab3ff'), font=f(19))
    # attach sheet
    d.rounded_rectangle((0, 910, W, H + 30), 24, fill=c(P['raised']))
    for j, (lab, tk) in enumerate([('相册', 'gallery'), ('文件', 'file'), ('位置', 'location'), ('联系人', 'contact'), ('投票', 'poll'), ('音乐', 'audio')]):
        cx = 50 + j * 88
        d.ellipse((cx - 28, 950, cx + 28, 1006), fill=c(tones[tk]))
        d.rounded_rectangle((cx - 9, 969, cx + 9, 987), 4, outline=(255, 255, 255) if not P['dark'] else (20, 19, 28), width=3)
        d.text((cx - d.textlength(lab, font=f(16)) / 2, 1016), lab, fill=c(P['muted']), font=f(16))
    d.rounded_rectangle((W / 2 - 30, 922, W / 2 + 30, 928), 3, fill=c(P['divider']))
    return im


for name, data in pal.items():
    P = data['P']
    title = 'Retro Raincloud' if name == 'retro_raincloud' else 'Dusk'
    a, b = chat_list(P), chat(P)
    sheet = Image.new('RGB', (W * 3 + 80, H + 40), (128, 128, 128))
    sheet.paste(a, (20, 20)); sheet.paste(b, (W + 40, 20)); sheet.paste(settings(P), (2 * W + 60, 20))
    sheet.save(os.path.join(OUT, f'preview {title}.png'))
    desktop(P, title).save(os.path.join(OUT, f'preview {title} desktop.png'))
    print('ok', title)
