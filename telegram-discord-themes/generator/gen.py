"""Generate Telegram themes (Android .attheme, Desktop .tdesktop-theme) that
reproduce Discord's Retro Raincloud (light) and Dusk (dark) gradient themes.

Sources of the Discord values:
  - gradient stops: Discord client CSS vars (--bg-gradient-*-hsl), via docs.betterdiscord.app
  - gradient angle/positions: --custom-theme-background, community copies of the client CSS
  - overlay colour/opacity: --bg-overlay-* of .theme-dark/.theme-light.custom-theme-background
  - text colours: Discord semantic tokens (text-normal, text-muted, header-primary ...)
"""
import colorsys, io, math, os, re, sys, zipfile
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fixers import fix_android, fix_desktop, fix_ios
from ramps import Snapper, PROTECT
SRC = os.path.join(HERE, 'src')
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'out')
os.makedirs(OUT, exist_ok=True)


# ---------------------------------------------------------------- colour utils
def hsl(h, s, l):
    r, g, b = colorsys.hls_to_rgb(h / 360, l / 100, s / 100)
    return tuple(round(x * 255) for x in (r, g, b))

def hexc(rgb, a=255):
    s = '#%02x%02x%02x' % tuple(int(round(v)) for v in rgb[:3])
    return s if a == 255 else '#%02x' % a + s[1:]

def parse(h):
    h = h.lstrip('#')
    if len(h) == 6:
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)), 255
    if len(h) == 8:  # tdesktop: RRGGBBAA
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)), int(h[6:8], 16)
    raise ValueError(h)

def mix(top, bottom, a):
    """`top` painted with opacity a over `bottom`."""
    return tuple(t * a + b * (1 - a) for t, b in zip(top, bottom))

WHITE, BLACK = (255, 255, 255), (0, 0, 0)


def _lum(c):
    f = lambda x: (x / 255) / 12.92 if x / 255 <= 0.03928 else (((x / 255) + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])


def contrast(a, b):
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def ensure_contrast(fg, bgs, ratio):
    """Keep the hue, move lightness away from the backgrounds until every one meets `ratio`."""
    fg = tuple(fg[:3])
    h, l, s = colorsys.rgb_to_hls(*[x / 255 for x in fg])
    darker = _lum(bgs[0]) > 0.4
    for _ in range(100):
        if all(contrast(fg, b) >= ratio for b in bgs):
            return fg
        l = max(0.0, l - 0.01) if darker else min(1.0, l + 0.01)
        fg = tuple(round(x * 255) for x in colorsys.hls_to_rgb(h, l, s))
    return fg


# ---------------------------------------------------------------- theme specs
THEMES = {
    'retro_raincloud': dict(
        title='Retro Raincloud', zh='复古雨云', dark=False,
        stops=[(hsl(202, 47, 42.9), 5.64), (hsl(241, 29.6, 61), 26.38),
               (hsl(241, 29.6, 61), 49.92), (hsl(202, 47, 42.9), 73.12)],
        angle=148.71,
        overlay=WHITE,
        # Discord .theme-light.custom-theme-background
        op=dict(o1=0.9, o2=0.8, o3=0.7, o4=0.6, o5=0.3, chat=0.9, home=0.7, card=0.9),
        wall_op=0.7,      # bg-overlay-home (the big app background)
        list_op=0.85,     # Discord light overlay steps: 0.8 gaps/search, 0.85 surface, 0.95 floating
        text=dict(header='#07080a', normal='#1e2128', muted='#4c5262',
                  interactive='#3a3f4b', link='#4c5591', brand='#4c5591',
                  online='#3f8f62', danger='#cc4b50'),
        tint_h=222, tint_s=0.22,
        # accent: a clean mist blue leaning to Discord's own Retro Raincloud primary (#3a7ca1), no violet cast
        # Morandi: greyed blue-violet, calm rather than vivid
        accent='#606aa9', accent_dark='#525b96', on_accent='#ffffff',
        title_color='#3e4680', saved_avatar=['#8f96c6', '#5a6299'],
        surfaces=dict(list='#eaeef5', raised='#f6f8fc', panel='#f6f8fc', menu='#f6f8fc', sunken='#dde2ec',
                      step='#e3e8f1', search='#e3e8f1', divider='#d5dbe7', bubble_in='#ffffff',
                      bubble_in_sel='#eaeef5', hover='#e3e8f1', ripple='#d5dbe7', muted_badge='#8a93a6'),
        tertiary='#6e7689', selection='#dfe1ef',
        story_ring=['#5b8199', '#8c8ab3'],          # Retro Raincloud's stops, greyed
        # Premium gradient (Premium badge/star, Premium buttons and pages): steel teal -> sky -> lavender
        premium=['#5a8a9a', '#6a82b8', '#606aa9', '#7468a3', '#86729e'],
        # wallpaper points (c1 bottom-right, c2 lower-left, c3 top-left, c4 upper-right): strongest blue
        # top-left like Discord's 5.64% stop, lavender band, lighter blue/lavender for movement
        wall_light=['#bfcdd7', '#c9cadc', '#aec0cc', '#cfd2e1'],
        tones=dict(gallery='#606aa9', file='#5a849c', location='#5a8a7c', contact='#a17d63',
                   poll='#8580ac', audio='#a8768b'),
        out_text='#1e2128', out_text2='#525c7a', out_accent='#3f4b84', bubble_in='#ffffff',
        out_ctl='#606aa9', out_ctl_on='#ffffff',     # controls inside the pastel outgoing bubbles
        service=(42, 60, 98, 0xb3),
        # Telegram 4-colour animated wallpaper: gradient colours at Discord's 0.5-0.7 white overlay
        wall_ff_op=0.58,
        # outgoing bubble gradient (gradient colours at 0.3 white overlay)
        # outgoing bubbles = Retro Raincloud's own gradient (steel blue <-> lavender), deep enough for white text
        # Morandi pastels: dusty blue / dusty lavender / grey aqua / dusty periwinkle (dark text)
        # mist blue-violet: one hue family around the accent, so the gradient stays clean (no muddy hue mixing)
        out_grad=['#e0e4f7', '#d5dbf2', '#dde2f6', '#d2d9f0'],
        names=dict(Red='#a8606f', Orange='#a57455', Violet='#7469a6', Green='#4f8576',
                   Cyan='#4f8199', Blue='#5d68a1', Pink='#9e6488', Yellow='#94804c'),
    ),
    'dusk': dict(
        title='Dusk', zh='黄昏', dark=True,
        stops=[(hsl(293, 13.5, 36.3), 12.84), (hsl(223, 41, 69.4), 85.99)],
        angle=180,
        overlay=BLACK,
        # Discord .theme-dark.custom-theme-background
        op=dict(o1=0.85, o2=0.8, o3=0.7, o4=0.5, o5=0.4, chat=0.8, home=0.85, card=0.8),
        wall_op=0.8,      # bg-overlay-chat
        list_op=0.8,      # bg-overlay-2 / chat
        text=dict(header='#f7f8fb', normal='#e6e7ee', muted='#a8aabd',
                  interactive='#c4c6d4', link='#aab1e0', brand='#b3b8e0',
                  online='#6bb38c', danger='#de716a'),
        # surfaces: dusk purple-navy instead of neutral grey/black; search fields sit one step lighter
        surfaces=dict(list='#1c1a26', raised='#282636', sunken='#15141d', step='#24222f',
                      divider='#2e2c3d', bubble_in='#211f2c', bubble_in_sel='#2c2a3a',
                      panel='#232130', menu='#282636', muted_badge='#77758e',
                      hover='#24222f', ripple='#2c2a3a', search='#2b2939'),
        wall_top='#2d2839', wall_bottom='#323c53', tertiary='#8d8fa5', selection='#2e3150',
        story_ring=['#a493b3', '#95a3c6'],          # Dusk's purple -> periwinkle, greyed
        premium=['#6f8fb0', '#7c82b8', '#857cb0', '#8f78a8', '#9a78a0'],
        tones=dict(gallery='#9aa0d0', file='#8fb0c8', location='#8fbfae', contact='#cfae94',
                   poll='#aaa2d0', audio='#cf9fb2'),
        tint_h=255, tint_s=0.14,
        accent='#7c82b8', accent_dark='#6a70a6', on_accent='#ffffff',
        title_color='#c8ccec', saved_avatar=['#9aa0d0', '#666ca0'],
        out_text='#ffffff', out_text2='#cdd0e6', out_accent='#dfe1f2', bubble_in=None,
        out_ctl='#ffffff', out_ctl_on='#4b4664',
        service=(34, 30, 52, 0xb3),
        # gradient colours at Discord's 0.6-0.7 black overlay
        wall_ff_op=0.62,
        out_grad=['#4a5079', '#41476f', '#4d537d', '#3e446a'],   # mist blue-violet, the accent's family
        names=dict(Red='#d89aa6', Orange='#d6ae90', Violet='#b2a7d6', Green='#94c2b3',
                   Cyan='#94bcd0', Blue='#a7afd6', Pink='#d0a2c2', Yellow='#d0be90'),
    ),
}
AVATAR_TONES = dict(Red='#d06478', Orange='#d58a55', Violet='#8a6fd2', Green='#47a08a',
                    Cyan='#4593b8', Blue='#6273cc', Pink='#c665b0', Yellow='#c9a046')


def avatar_pair(tone):
    """Top/bottom of a default-avatar gradient: lighter and hue-shifted on top, deeper at the bottom."""
    h, l, s = colorsys.rgb_to_hls(*[x / 255 for x in parse(tone)[0]])
    top = colorsys.hls_to_rgb((h + 14 / 360) % 1, min(0.80, l + 0.11), min(1, s * 0.98))
    bot = colorsys.hls_to_rgb((h - 6 / 360) % 1, max(0.25, l - 0.05), min(1, s * 1.06))
    return tuple(round(x * 255) for x in top), tuple(round(x * 255) for x in bot)
BRAND = (0x58, 0x65, 0xf2)
BRAND_DARK = (0x47, 0x52, 0xc4)


def grad_at(stops, t):
    """Colour of the CSS gradient at position t (0..100)."""
    if t <= stops[0][1]:
        return stops[0][0]
    for (c0, p0), (c1, p1) in zip(stops, stops[1:]):
        if t <= p1:
            f = 0 if p1 == p0 else (t - p0) / (p1 - p0)
            return mix(c1, c0, f)
    return stops[-1][0]


def render(spec, w, h, op):
    """Render CSS linear-gradient(angle, stops) for a w*h box with the Discord overlay."""
    th = math.radians(spec['angle'])
    dx, dy = math.sin(th), -math.cos(th)          # CSS: 0deg = to top, clockwise
    L = abs(w * dx) + abs(h * dy)
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float64)
    proj = ((xs + 0.5 - w / 2) * dx + (ys + 0.5 - h / 2) * dy) / L + 0.5   # 0..1
    t = proj * 100
    pos = np.array([p for _, p in spec['stops']])
    cols = np.array([c for c, _ in spec['stops']], dtype=np.float64)
    img = np.empty((h, w, 3))
    for ch in range(3):
        img[..., ch] = np.interp(t, pos, cols[:, ch])
    ov = np.array(spec['overlay'], dtype=np.float64)
    img = img * (1 - op) + ov * op
    # triangular dither to kill banding
    rng = np.random.default_rng(1)
    img += rng.random(img.shape) - rng.random(img.shape)
    return Image.fromarray(np.clip(np.round(img), 0, 255).astype(np.uint8), 'RGB')


# Telegram's animated-wallpaper point positions for phase 0 (y already flipped as in image.cpp)
TG_POINTS = [(0.80, 0.90), (0.35, 0.75), (0.20, 0.10), (0.65, 0.25)]


def tg_freeform(cols, w, h):
    """Render Telegram's 4-colour free-form gradient exactly like image.cpp generateGradient."""
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float64)
    cx = xs / w - 0.5; cy = ys / h - 0.5
    dist = np.sqrt(cx * cx + cy * cy)
    theta = (0.35 * dist) ** 2 * 0.8 * 8.0
    px = np.clip(0.5 + cx * np.cos(theta) - cy * np.sin(theta), 0, 1)
    py = np.clip(0.5 + cx * np.sin(theta) + cy * np.cos(theta), 0, 1)
    acc = np.zeros((h, w, 3)); wsum = np.zeros((h, w))
    for (qx, qy), col in zip(TG_POINTS, cols):
        d = np.maximum(0.0, 0.9 - np.sqrt((px - qx) ** 2 + (py - qy) ** 2)) ** 4
        acc += d[..., None] * np.array(parse(col)[0], dtype=np.float64); wsum += d
    img = acc / wsum[..., None]
    rng = np.random.default_rng(2)
    img += rng.random(img.shape) - rng.random(img.shape)
    return Image.fromarray(np.clip(np.round(img), 0, 255).astype(np.uint8), 'RGB')


def wall_colors(spec, w=1080, h=2400):
    """Pick the 4 animated-wallpaper colours by sampling Discord's CSS gradient at Telegram's points."""
    th = math.radians(spec['angle'])
    dx, dy = math.sin(th), -math.cos(th)
    L = abs(w * dx) + abs(h * dy)
    out = []
    for qx, qy in TG_POINTS:
        t = (((qx - 0.5) * w) * dx + ((qy - 0.5) * h) * dy) / L * 100 + 50
        out.append(hexc(mix(spec['overlay'], grad_at(spec['stops'], t), spec['wall_ff_op'])))
    return out


def surface(spec, op, t=None):
    """Solid colour of the gradient + overlay at position t (default: centre / dominant)."""
    if t is None:
        t = 38 if not spec['dark'] else 50
    return mix(spec['overlay'], grad_at(spec['stops'], t), op)


def palette(spec):
    o = spec['op']; T = spec['text']; ov = spec['overlay']
    P = {}
    P['wall_mid'] = surface(spec, spec['wall_op'])
    P['list'] = surface(spec, spec['list_op'])
    P['raised'] = surface(spec, o['o1'])
    P['sunken'] = surface(spec, o['o3'])
    if spec['dark']:
        P['sunken'] = surface(spec, o['home'])                 # darker gaps (0.85)
        P['raised'] = surface(spec, o['o3'])                   # lighter panels (0.7)
        P['bubble_in'] = surface(spec, o['o4'])                # lighter than wall (0.5)
        P['bubble_in_sel'] = surface(spec, o['o5'])
        g0, g1 = parse(spec['out_grad'][0])[0], parse(spec['out_grad'][1])[0]
        P['bubble_out'] = mix(g0, g1, 0.5)
        P['bubble_out_sel'] = mix(WHITE, P['bubble_out'], 0.08)
        P['hover'] = mix(WHITE, P['list'], 0.06)
        P['ripple'] = mix(WHITE, P['list'], 0.10)
        P['divider'] = mix(WHITE, P['list'], 0.08)
        P['panel'] = surface(spec, o['o3'])
        P['menu'] = surface(spec, o['o3'])
        P['sel_overlay'] = (255, 255, 255, 0x14)
        P['muted_badge'] = parse('#4e5058')[0]
        P['out_time'] = parse(spec['out_text2'])[0]
        P['active_row'] = mix(BLACK, parse(spec['accent'])[0], 0.35)
        P['service'] = spec['service']
    else:
        P['bubble_in'] = parse(spec['bubble_in'])[0]
        P['bubble_in_sel'] = surface(spec, o['o2'])
        g0, g1 = parse(spec['out_grad'][0])[0], parse(spec['out_grad'][1])[0]
        P['bubble_out'] = mix(g0, g1, 0.5)
        P['bubble_out_sel'] = mix(BLACK, P['bubble_out'], 0.08)
        P['hover'] = mix(BLACK, P['list'], 0.04)
        P['ripple'] = mix(BLACK, P['list'], 0.08)
        P['divider'] = mix(BLACK, P['list'], 0.08)
        P['panel'] = surface(spec, o['o1'])
        P['menu'] = surface(spec, o['o1'])
        P['sel_overlay'] = (0, 0, 0, 0x10)
        P['muted_badge'] = parse('#8b8ea1')[0]
        P['out_time'] = parse(spec['out_text2'])[0]
        P['active_row'] = parse(spec['accent'])[0]
        P['service'] = spec['service']
    for k, v in T.items():
        P[k] = parse(v)[0]
    for k, v in spec.get('surfaces', {}).items():
        P[k] = parse(v)[0]
    P['tertiary'] = parse(spec['tertiary'])[0]
    P.setdefault('search', P['sunken'])
    return P


# ---------------------------------------------------------------- generic recolouring
def recolor(rgb, spec, key=''):
    r, g, b = [x / 255 for x in rgb]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    hd = h * 360
    dark = spec['dark']
    bluish = 185 <= hd <= 250
    ah, al, as_ = colorsys.rgb_to_hls(*[x / 255 for x in parse(spec['accent'])[0]])
    greenish_out = (60 <= hd <= 170 and s > 0.12 and
                    re.search(r'(chat_out|chat_msgIv\w*Out|Out(?=[A-Z_]|$)|^historyScroll|SentIconFg)', key) is not None)
    if (bluish and s > 0.35 and (l > 0.28 or not dark)) or greenish_out:
        # Telegram blue / outgoing green -> the theme accent hue, never more saturated than the accent
        nh, ns, nl = ah, min(s, as_), l
    elif s < 0.14 or (dark and bluish and l <= 0.28) or (bluish and s <= 0.35):
        # neutrals / blue-grey surfaces -> theme tint at same lightness
        nh, nl = spec['tint_h'] / 360, l
        ns = spec['tint_s'] if (dark or l > 0.8) else 0.05
        if dark and l > 0.85:
            ns = 0.05
        if dark and l < 0.09 and any(t in key for t in ('ackground', 'Bg', 'actionBar', 'divider', 'Panel', 'Search')):
            nl = 0.09
        if not dark and l > 0.97 and ('ackground' in key or key.endswith('Bg')):
            nl = 0.965
    else:
        return rgb
    r, g, b = colorsys.hls_to_rgb(nh, nl, ns)
    return (round(r * 255), round(g * 255), round(b * 255))


# ---------------------------------------------------------------- Android
def android_base(dark):
    tc = open(os.path.join(SRC, 'ThemeColors.java')).read()
    names = dict(re.findall(r'colorKeysMap\.put\((key_\w+),\s*"(\w+)"\)', tc))
    consts = {k: int(v, 16) for k, v in re.findall(r'(DEFAULT_\w+)\s*=\s*0x([0-9A-Fa-f]{8})', tc)}
    base = {}
    for key, val in re.findall(r'defaultColors\[(key_\w+)\]\s*=\s*([^;]+);', tc):
        val = val.strip()
        if val.lower().startswith('0x'):
            v = int(val, 16)
        elif val in consts:
            v = consts[val]
        else:
            continue
        if key in names:
            base[names[key]] = v & 0xffffffff
    if dark:
        night = {}
        for line in open(os.path.join(SRC, 'night.attheme')):
            if '=' in line:
                k, v = line.strip().split('=', 1)
                try:
                    night[k] = int(v) & 0xffffffff
                except ValueError:
                    pass
        base = night  # Telegram's own Night theme: what Telegram itself ships for dark
    return base


def android_overrides(spec, P):
    T = P
    d = spec['dark']
    ov = {
        # window / lists
        'windowBackgroundWhite': P['list'], 'windowBackgroundGray': P['sunken'],
        'windowBackgroundGrayShadow': mix(BLACK, P['sunken'], 0.2),
        'windowBackgroundWhiteBlackText': T['normal'], 'windowBackgroundWhiteHintText': T['muted'],
        'windowBackgroundWhiteGrayText': T['muted'], 'windowBackgroundWhiteGrayText2': T['muted'],
        'windowBackgroundWhiteGrayText3': T['muted'], 'windowBackgroundWhiteGrayText4': T['muted'],
        'windowBackgroundWhiteGrayText5': T['muted'], 'windowBackgroundWhiteGrayText6': T['muted'],
        'windowBackgroundWhiteGrayText7': T['muted'], 'windowBackgroundWhiteGrayText8': T['muted'],
        'windowBackgroundWhiteGrayIcon': T['interactive'],
        'windowBackgroundWhiteBlueText': BRAND, 'windowBackgroundWhiteBlueText2': BRAND,
        'windowBackgroundWhiteBlueText3': BRAND, 'windowBackgroundWhiteBlueText4': BRAND,
        'windowBackgroundWhiteBlueText5': BRAND, 'windowBackgroundWhiteBlueText6': BRAND,
        'windowBackgroundWhiteBlueText7': BRAND, 'windowBackgroundWhiteBlueHeader': T['brand'],
        'windowBackgroundWhiteBlueButton': BRAND, 'windowBackgroundWhiteBlueIcon': BRAND,
        'windowBackgroundWhiteLinkText': T['link'], 'windowBackgroundWhiteValueText': T['brand'],
        'windowBackgroundWhiteInputField': P['divider'], 'windowBackgroundWhiteInputFieldActivated': BRAND,
        'windowBackgroundChecked': BRAND, 'windowBackgroundCheckText': WHITE,
        'divider': P['divider'], 'listSelectorSDK21': P['sel_overlay'],
        'switchTrack': mix(T['muted'], P['list'], 0.6), 'switchTrackChecked': BRAND,
        'switchThumb': WHITE if not d else parse('#ffffff')[0], 'switchThumbChecked': WHITE,
        'checkboxSquareBackground': BRAND, 'checkbox': BRAND, 'checkboxCheck': WHITE,
        'radioBackgroundChecked': BRAND, 'featuredStickers_addButton': BRAND,
        'featuredStickers_addButtonPressed': BRAND_DARK, 'featuredStickers_buttonText': WHITE,
        # action bar
        'actionBarDefault': P['list'], 'actionBarDefaultTitle': T['header'],
        'actionBarDefaultIcon': T['interactive'], 'actionBarDefaultSubtitle': T['muted'],
        'actionBarDefaultSelector': P['sel_overlay'], 'actionBarDefaultSearch': T['normal'],
        'actionBarDefaultSearchPlaceholder': T['muted'], 'actionBarWhiteSelector': P['sel_overlay'],
        'actionBarDefaultSubmenuBackground': P['menu'], 'actionBarDefaultSubmenuItem': T['normal'],
        'actionBarDefaultSubmenuItemIcon': T['interactive'],
        'actionBarActionModeDefault': P['list'], 'actionBarActionModeDefaultIcon': T['interactive'],
        'actionBarActionModeDefaultTop': P['list'],
        'actionBarTabActiveText': T['brand'], 'actionBarTabUnactiveText': T['muted'],
        'actionBarTabLine': BRAND, 'actionBarTabSelector': P['sel_overlay'],
        'avatar_backgroundActionBarBlue': P['list'], 'avatar_actionBarIconBlue': T['interactive'],
        'avatar_actionBarSelectorBlue': P['sel_overlay'], 'avatar_subtitleInProfileBlue': T['muted'],
        'profile_title': T['header'], 'profile_actionBackground': BRAND, 'profile_actionIcon': WHITE,
        'profile_actionPressedBackground': BRAND_DARK, 'profile_status': T['online'],
        # chat list
        'chats_name': T['header'], 'chats_message': T['muted'], 'chats_message_threeLines': T['muted'],
        'chats_nameMessage': T['normal'], 'chats_nameMessage_threeLines': T['normal'],
        'chats_actionMessage': T['brand'], 'chats_attachMessage': T['brand'],
        'chats_date': P['tertiary'], 'chats_draft': T['danger'],
        'chats_unreadCounter': BRAND, 'chats_unreadCounterMuted': P['muted_badge'],
        'chats_unreadCounterText': WHITE, 'chats_onlineCircle': T['online'],
        'chats_sentCheck': T['brand'], 'chats_sentReadCheck': T['brand'], 'chats_sentClock': T['muted'],
        'chats_muteIcon': T['muted'], 'chats_pinnedIcon': T['muted'],
        'chats_pinnedOverlay': (0, 0, 0, 0x08) if not d else (255, 255, 255, 0x08),
        'chats_tabletSelectedOverlay': P['sel_overlay'],
        'chats_secretName': T['online'], 'chats_secretIcon': T['online'],
        'chats_verifiedBackground': BRAND, 'chats_verifiedCheck': WHITE,
        'chats_actionBackground': BRAND, 'chats_actionPressedBackground': BRAND_DARK,
        'chats_actionIcon': WHITE, 'chats_actionUnreadBackground': BRAND,
        'chats_menuBackground': P['list'], 'chats_menuTopBackground': P['sunken'],
        'chats_menuTopBackgroundCats': BRAND, 'chats_menuName': T['header'],
        'chats_menuPhone': T['muted'], 'chats_menuPhoneCats': T['muted'],
        'chats_menuItemText': T['normal'], 'chats_menuItemIcon': T['interactive'],
        'chats_menuTopShadow': P['divider'], 'chats_menuTopShadowCats': P['divider'],
        'chats_tabUnreadActiveBackground': BRAND, 'chats_tabUnreadUnactiveBackground': P['muted_badge'],
        'chats_archiveBackground': mix(T['muted'], P['list'], 0.7), 'chats_archivePinBackground': P['muted_badge'],
        'chats_archiveIcon': WHITE, 'chats_archiveText': WHITE,
        'chats_mentionIcon': WHITE, 'chats_unreadCounterMutedText' if False else '_x': None,
        # chat
        'chat_wallpaper': parse(spec['wall4'][0])[0],
        'chat_wallpaper_gradient_to': parse(spec['wall4'][1])[0],
        'key_chat_wallpaper_gradient_to2': parse(spec['wall4'][2])[0],
        'key_chat_wallpaper_gradient_to3': parse(spec['wall4'][3])[0],
        'chat_outBubbleGradient': parse(spec['out_grad'][1])[0],
        'chat_outBubbleGradientSelectedOverlay': (0, 0, 0, 0x14),
        'chat_inBubble': P['bubble_in'], 'chat_inBubbleSelected': P['bubble_in_sel'],
        'chat_outBubble': parse(spec['out_grad'][0])[0], 'chat_outBubbleSelected': P['bubble_out_sel'],
        'chat_messageTextIn': T['normal'], 'chat_messageTextOut': T['normal'] if not d else T['header'],
        'chat_messageLinkIn': T['link'], 'chat_messageLinkOut': T['link'] if not d else parse('#d3dbf2')[0],
        'chat_inTimeText': P['tertiary'], 'chat_outTimeText': P['out_time'],
        'chat_inTimeSelectedText': P['tertiary'], 'chat_outTimeSelectedText': P['out_time'],
        'chat_outSentCheck': T['brand'] if not d else parse('#d3dbf2')[0],
        'chat_outSentCheckRead': T['brand'] if not d else parse('#d3dbf2')[0],
        'chat_outSentCheckSelected': T['brand'] if not d else parse('#d3dbf2')[0],
        'chat_outSentCheckReadSelected': T['brand'] if not d else parse('#d3dbf2')[0],
        'chat_outSentClock': P['out_time'], 'chat_inSentClock': T['muted'],
        'chat_inReplyLine': BRAND, 'chat_outReplyLine': BRAND if not d else T['brand'],
        'chat_inReplyNameText': T['brand'], 'chat_outReplyNameText': BRAND_DARK if not d else T['brand'],
        'chat_inReplyMessageText': T['normal'], 'chat_outReplyMessageText': T['normal'],
        'chat_inForwardedNameText': T['brand'], 'chat_outForwardedNameText': BRAND_DARK if not d else T['brand'],
        'chat_inViaBotNameText': T['brand'], 'chat_outViaBotNameText': T['brand'],
        'chat_messagePanelBackground': P['panel'], 'chat_messagePanelText': T['normal'],
        'chat_messagePanelHint': T['muted'], 'chat_messagePanelIcons': T['interactive'],
        'chat_messagePanelSend': BRAND, 'chat_messagePanelCursor': BRAND,
        'chat_messagePanelVoiceBackground': BRAND, 'chat_recordedVoiceBackground': BRAND,
        'chat_emojiPanelBackground': P['panel'], 'chat_emojiPanelIcon': T['interactive'],
        'chat_emojiPanelIconSelected': BRAND, 'chat_emojiPanelNewTrending': BRAND,
        'chat_goDownButton': P['panel'], 'chat_goDownButtonCounterBackground': BRAND,
        'chat_serviceBackground': P['service'], 'chat_serviceText': WHITE,
        'chat_serviceLink': WHITE, 'chat_serviceIcon': WHITE,
        'chat_unreadMessagesStartBackground': (*P['raised'], 0xcc), 'chat_unreadMessagesStartText': T['brand'],
        'chat_unreadMessagesStartArrowIcon': T['brand'],
        'chat_topPanelBackground': P['panel'], 'chat_topPanelLine': BRAND,
        'chat_topPanelTitle': T['brand'], 'chat_topPanelMessage': T['muted'],
        'chat_inLoader': BRAND, 'chat_outLoader': BRAND if not d else T['brand'],
        'chat_inFileBackground': mix(BRAND, P['bubble_in'], 0.15),
        'chat_outFileBackground': mix(BRAND, P['bubble_out'], 0.2),
        'chat_inAudioSeekbarFill': BRAND, 'chat_outAudioSeekbarFill': BRAND if not d else T['brand'],
        'chat_inVoiceSeekbarFill': BRAND, 'chat_outVoiceSeekbarFill': BRAND if not d else T['brand'],
        'chat_inMenu': T['muted'], 'chat_outMenu': P['out_time'],
        'chat_inPreviewLine': BRAND, 'chat_outPreviewLine': BRAND if not d else T['brand'],
        'chat_inSiteNameText': T['brand'], 'chat_outSiteNameText': BRAND_DARK if not d else T['brand'],
        'chat_inContactNameText': T['brand'], 'chat_outContactNameText': BRAND_DARK if not d else T['brand'],
        'chat_inBubbleShadow': (0, 0, 0, 0x14) if not d else (0, 0, 0, 0x33),
        'chat_outBubbleShadow': (0, 0, 0, 0x14) if not d else (0, 0, 0, 0x33),
        'chat_inBubbleSelectedOverlay': (*BRAND, 0x1a), 'chat_outBubbleSelectedOverlay': (*BRAND, 0x1a),
        'chat_selectedBackground': (*BRAND, 0x24),
        'chat_attachActiveTab': BRAND, 'chat_attachUnactiveTab': T['muted'],
        'chat_attachCheckBoxBackground': BRAND,
        'dialogBackground': P['menu'], 'dialogBackgroundGray': P['sunken'],
        'dialogTextBlack': T['normal'], 'dialogTextGray': T['muted'], 'dialogTextGray2': T['muted'],
        'dialogTextGray3': T['muted'], 'dialogTextBlue': T['brand'], 'dialogTextBlue2': T['brand'],
        'dialogTextLink': T['link'], 'dialogButton': T['brand'], 'dialogIcon': T['interactive'],
        'dialogRadioBackgroundChecked': BRAND, 'dialogCheckboxSquareBackground': BRAND,
        'dialogLineProgress': BRAND, 'dialogTextHint': T['muted'],
        'dialogInputField': P['divider'], 'dialogInputFieldActivated': BRAND,
        'dialogFloatingButton': BRAND, 'dialogFloatingIcon': WHITE,
        'dialogSearchBackground': P['search'], 'dialogSearchText': T['normal'],
        'chat_emojiSearchBackground': P['search'], 'groupcreate_cursor': BRAND,
        'dialogSearchHint': T['muted'], 'dialogSearchIcon': T['muted'],
        'dialogScrollGlow': P['list'], 'dialogTopBackground': BRAND,
        'key_graySectionText' if False else 'graySectionText': T['muted'], 'graySection': P['sunken'],
        'windowBackgroundWhiteRedText': T['danger'], 'windowBackgroundWhiteGreenText': T['online'],
        'fastScrollActive': BRAND, 'progressCircle': BRAND, 'login_progressInner': P['divider'],
        'login_progressOuter': BRAND, 'changephoneinfo_image2': BRAND,
        'contextProgressInner1': mix(BRAND, P['list'], 0.3), 'contextProgressOuter1': BRAND,
        'player_progress': BRAND, 'player_button': T['interactive'], 'player_buttonActive': BRAND,
        'inappPlayerPlayPause': BRAND, 'inappPlayerBackground': P['panel'],
        'inappPlayerTitle': T['normal'], 'inappPlayerPerformer': T['muted'],
        'inappPlayerClose': T['interactive'],
        'returnToCallBackground': BRAND, 'undo_background': parse('#2a2e37' if not d else '#353347')[0],
        'undo_cancelColor': parse('#c3c8ea' if not d else '#aab3ff')[0], 'undo_infoColor': WHITE,
        'location_sendLocationBackground': BRAND, 'location_sendLiveLocationBackground': T['danger'],
        'sharedMedia_linkPlaceholder': P['sunken'], 'sharedMedia_linkPlaceholderText': T['muted'],
        'stickers_menu': T['muted'], 'stickers_menuSelector': P['sel_overlay'],
        'chat_searchPanelIcons': T['interactive'], 'chat_searchPanelText': T['normal'],
        'chat_fieldOverlayText': T['brand'], 'chat_stickersHintPanel': P['panel'],
        'chat_botKeyboardButtonBackground': P['bubble_in'], 'chat_botKeyboardButtonText': T['normal'],
        'chat_botButtonText': WHITE, 'chat_inlineResultIcon': BRAND,
        'chat_status': T['online'] if False else T['muted'],
        'chat_replyPanelIcons': BRAND, 'chat_replyPanelLine': P['divider'],
        'chat_replyPanelName': T['brand'], 'chat_replyPanelClose': T['muted'],
        'chat_reportSpam': T['danger'], 'chat_addContact': T['brand'],
        'avatar_backgroundSaved': BRAND, 'avatar_backgroundArchived': P['muted_badge'],
        'avatar_backgroundArchivedHidden': P['muted_badge'],
        'chats_onlineCircle_' if False else 'windowBackgroundWhiteGrayLine': P['divider'],
        'key_chat_wallpaper_gradient_rotation' if False else '_y': None,
    }
    A = BRAND; ON = parse(spec['on_accent'])[0]; OA = parse(spec['out_accent'])[0]
    O2 = parse(spec['out_text2'])[0]; OT = parse(spec['out_text'])[0]
    sv = spec['saved_avatar']
    ov.update({
        # new glass UI (floating tab bar, bottom navigation) and the "Telegram" title
        'telegram_color': A, 'telegram_color_text': parse(spec['title_color'])[0],
        'telegram_color_dialogsLogo': A,
        'glass_tabSelected': A, 'glass_tabSelectedText': T['brand'],
        'glass_tabUnselected': T['interactive'],
        'glass_defaultIcon': T['interactive'], 'glass_defaultText': T['normal'],
        'glass_targetMainTabs': P['raised'] if not d else P['panel'],
        'glass_targetMainTopPanel': P['raised'] if not d else P['panel'],
        'chats_actionIcon': ON, 'chat_messagePanelVoiceBackground': A,
        'chat_messagePanelSend': A, 'chats_unreadCounterText': ON if d else WHITE,
        'avatar_backgroundSaved': parse(sv[0])[0], 'avatar_background2Saved': parse(sv[1])[0],
        # outgoing bubble contents: no green leftovers
        'chat_outFileNameText': OA, 'chat_outFileInfoText': O2, 'chat_outFileInfoSelectedText': O2,
        'chat_outFileBackground': mix(A, P['bubble_out'], 0.18), 'chat_outFileBackgroundSelected': mix(A, P['bubble_out'], 0.26),
        'chat_outFileProgress': ON, 'chat_outFileProgressSelected': ON,
        'chat_outLoader': A, 'chat_outLoaderSelected': BRAND_DARK, 'chat_outMediaIcon': ON, 'chat_outMediaIconSelected': ON,
        'chat_outAudioTitleText': OA, 'chat_outAudioPerfomerText': OT, 'chat_outAudioPerfomerSelectedText': OT,
        'chat_outAudioDurationText': O2, 'chat_outAudioDurationSelectedText': O2,
        'chat_outAudioSeekbar': mix(A, P['bubble_out'], 0.3), 'chat_outAudioCacheSeekbar': (*A, 0x40),
        'chat_outAudioSeekbarSelected': mix(A, P['bubble_out'], 0.4), 'chat_outAudioSeekbarFill': A,
        'chat_outAudioProgress': ON, 'chat_outAudioSelectedProgress': ON,
        'chat_outVoiceSeekbar': mix(A, P['bubble_out'], 0.3), 'chat_outVoiceSeekbarSelected': mix(A, P['bubble_out'], 0.4),
        'chat_outVoiceSeekbarFill': A,
        'chat_outContactBackground': A, 'chat_outContactIcon': ON, 'chat_outContactNameText': OA,
        'chat_outContactPhoneText': OT, 'chat_outContactPhoneSelectedText': OT,
        'chat_outReplyLine': OA, 'chat_outReplyLine2': OA, 'chat_outQuote': OA,
        'chat_outReplyNameText': OA, 'chat_outForwardedNameText': OA, 'chat_outViaBotNameText': OA,
        'chat_outSiteNameText': OA, 'chat_outPreviewLine': OA,
        'chat_outReplyMediaMessageText': O2, 'chat_outReplyMediaMessageSelectedText': O2,
        'chat_outInstant': OA, 'chat_outInstantSelected': OA, 'chat_outPreviewInstantText': OA,
        'chat_outReactionButtonBackground': A, 'chat_outReactionButtonText': OA,
        'chat_outReactionButtonTextSelected': ON,
        'chat_outTimeText': O2, 'chat_outTimeSelectedText': O2, 'chat_outAdminText': O2, 'chat_outAdminSelectedText': O2,
        'chat_outSentClock': O2, 'chat_outSentClockSelected': O2,
        'chat_outSentCheck': OA, 'chat_outSentCheckRead': OA, 'chat_outSentCheckSelected': OA, 'chat_outSentCheckReadSelected': OA,
        'chat_outMenu': O2, 'chat_outMenuSelected': O2, 'chat_outLocationIcon': OA,
        'chat_outTextSelectionCursor': OA, 'chat_outTextSelectionHighlight': (*A, 0x40),
        'chat_outLinkSelectBackground': (*A, 0x33), 'chat_messageLinkOut': OA,
        'chat_outTableBackground': mix(A, P['bubble_out'], 0.08), 'chat_outTableBorder': mix(A, P['bubble_out'], 0.2),
        'chat_outDivider': (*O2, 0x33), 'chat_outPsaNameText': OA,
        'chat_outBubbleGradient': parse(spec['out_grad'][1])[0],
        'chat_messageTextOut': OT, 'chat_outReplyMessageText': OT,
        'chat_outCodeBackground': (*A, 0x14),
        'chat_outPollCorrectAnswer': T['online'],
    })
    tn = {k: parse(v)[0] for k, v in spec['tones'].items()}
    nm = {k: ensure_contrast(parse(v)[0], [P['list'], P['bubble_in']], 4.5) for k, v in spec['names'].items()}
    og = [parse(c_)[0] for c_ in spec['out_grad']]
    for col in ('Red', 'Orange', 'Violet', 'Green', 'Cyan', 'Blue', 'Pink'):
        top, bot = avatar_pair(AVATAR_TONES[col])
        ov['avatar_nameInMessage' + col] = nm[col]          # group sender names + folder tags
        ov['avatar_background' + col] = top
        ov['avatar_background2' + col] = bot
    pg = [parse(c_)[0] for c_ in spec['premium']]
    ov.update({**{f'premiumGradient{i}': pg[i] for i in range(5)},
               **{f'premiumGradientBackground{i}': pg[i] for i in range(1, 5)},
               'premiumGradientBottomSheet1': pg[1], 'premiumGradientBottomSheet2': pg[2], 'premiumGradientBottomSheet3': pg[4]})
    ov.update({
        # emoji status / verified badge next to names (chat header and lists)
        'profile_verifiedBackground': A, 'profile_verifiedCheck': ON,
        'profile_tabSelectedText': T['brand'], 'profile_tabSelectedLine': A, 'profile_tabText': T['muted'],
        'chats_menuItemCheck': A, 'checkboxSquareCheck': ON, 'dialogCheckboxSquareCheck': ON,
        'dialogRoundCheckBoxCheck': ON, 'featuredStickers_addButton2': A, 'featuredStickers_buttonProgress': ON,
        'featuredStickers_unread': A, 'featuredStickers_removeButtonText': T['brand'],
        'location_actionBackground': P['raised'], 'location_actionPressedBackground': P['hover'],
        'location_actionIcon': T['interactive'], 'location_actionActiveIcon': A,
        'location_sendLocationIcon': WHITE, 'location_sendLocationText': T['brand'],
        'chat_compact_background': P['list'],
        # --- small details: one secondary-text colour per bubble, consistent meta row ---
        'chat_inViews': P['tertiary'], 'chat_inViewsSelected': P['tertiary'],
        'chat_outViews': P['out_time'], 'chat_outViewsSelected': P['out_time'],
        'chat_inReplyMediaMessageText': P['tertiary'], 'chat_inReplyMediaMessageSelectedText': P['tertiary'],
        'chat_inAudioDurationText': P['tertiary'], 'chat_inAudioDurationSelectedText': P['tertiary'],
        'chat_inVenueInfoText': P['tertiary'], 'chat_inVenueInfoSelectedText': P['tertiary'],
        'chat_inFileInfoText': P['tertiary'], 'chat_inFileInfoSelectedText': P['tertiary'],
        # reactions
        'chat_inReactionButtonBackground': A, 'chat_inReactionButtonText': T['brand'], 'chat_inReactionButtonTextSelected': ON,
        'chat_outReactionButtonBackground': A, 'chat_outReactionButtonText': OA, 'chat_outReactionButtonTextSelected': ON,
        # inline bot buttons sit on the service (date-pill) background: white text like the pills
        'chat_botButtonText': WHITE,
        # online / typing in the chat header
        'chat_status': T['brand'],
        # dialogs
        'dialogTextRed': T['danger'], 'dialogTextRed2': T['danger'], 'dialogRedIcon': T['danger'],
        # code syntax in the theme's own tones
        'code_keyword': nm['Violet'], 'code_constant': nm['Pink'], 'code_string': nm['Green'],
        'code_number': nm['Orange'], 'code_function': nm['Cyan'], 'code_operator': T['muted'],
        'code_comment': (*T['normal'], 0x8c),
        'chat_outBubbleSelected': mix(A, P['bubble_out'], 0.14), 'chat_inDivider': mix(WHITE if d else BLACK, P['bubble_in'], 0.1),
        'chat_outDivider': (*O2, 0x40), 'chat_outFileBackground': mix(A, P['bubble_out'], 0.22),
        'chat_outTableBackground': mix(A, P['bubble_out'], 0.08), 'chat_outTableBorder': mix(A, P['bubble_out'], 0.22),
        'chat_outArticleDetailsLine': mix(OA, P['bubble_out'], 0.3), 'chat_outArticleDetailsArrow': OA,
        'chat_outArticleCodeScrollbar': mix(OA, P['bubble_out'], 0.3), 'chat_outArticleCodeScrollbarBackground': mix(OA, P['bubble_out'], 0.1),
        'chat_outBubbleLocationPlaceholder': (*A, 0x1e), 'chat_inBubbleLocationPlaceholder': (*A, 0x1e),
        'chat_editMediaButton': A, 'chat_recordedVoiceDarkerBackground': mix(A, P['bubble_out'], 0.5),
        'chat_inTextSelectionHighlight': (*A, 0x40), 'chat_textSelectBackground': (*A, 0x40),
        'chat_TextSelectionCursor': A, 'chat_inContactBackground': A,
        'switchTrackBlue': mix(T['muted'], P['list'], 0.6), 'switchTrackBlueChecked': A,
        'switchTrackBlueThumb': WHITE, 'switchTrackBlueThumbChecked': WHITE,
        'chat_inCodeBackground': WHITE if d else mix(A, T['muted'], 0.5),   # app applies its own alpha
        'chat_compact_reactionBackgroundSelected': A, 'chat_compact_reactionTextSelected': ON, 'sharedMedia_photoPlaceholder': P['raised'] if d else P['sunken'],
        'dialogGiftsBackground': P['sunken'], 'chat_inTableBackground': mix(A, P['bubble_in'], 0.08),
        'chat_inTableBorder': mix(A, P['bubble_in'], 0.2),
        'chat_inArticleCodeBackground': mix(A, P['bubble_in'], 0.1),
        'chat_mediaTimeBackground': (0, 0, 0, 0x66), 'chat_mediaInfoText': WHITE, 'chat_mediaTimeText': WHITE,
        'chat_mediaLoaderPhoto': (0, 0, 0, 0x66), 'chat_mediaLoaderPhotoSelected': (0, 0, 0, 0x80),
        'chat_mediaLoaderPhotoIcon': WHITE, 'chat_mediaLoaderPhotoIconSelected': WHITE,
        'chat_mediaProgress': WHITE, 'chat_mediaSentCheck': WHITE, 'chat_mediaViews': WHITE,
        'chats_verifiedBackground': A, 'chats_verifiedCheck': ON,
        'avatar_backgroundInProfileBlue': parse(AVATAR_TONES['Blue'])[0],
        # outgoing bubbles: 4-colour animated gradient, like Telegram's own message-colour picker
        'chat_outBubble': og[0], 'chat_outBubbleGradient': og[1],
        'chat_outBubbleGradient2': og[2], 'chat_outBubbleGradient3': og[3],
        # attach menu: one harmonised family instead of Telegram's rainbow
        'chat_attachGalleryBackground': tn['gallery'], 'chat_attachPhotoBackground': tn['gallery'],
        'chat_attachAudioBackground': tn['audio'], 'chat_attachLocationBackground': tn['location'],
        'chat_attachContactBackground': tn['contact'], 'chat_attachPollBackground': tn['poll'],
        'chat_attachIcon': WHITE if not d else parse('#14131c')[0], 'chat_attachContactText': tn['contact'],
        'chat_attachCheckBoxBackground': A, 'chat_attachCheckBoxCheck': ON,
        'chat_attachPermissionMark': T['danger'], 'chat_attachPermissionImage': T['muted'],
        'chat_attachPermissionText': T['muted'], 'chat_attachEmptyImage': T['muted'],
        # story rings follow the theme
        'stories_circle1': parse(spec['story_ring'][0])[0], 'stories_circle2': parse(spec['story_ring'][1])[0],
        'stories_circle_dialog1': parse(spec['story_ring'][0])[0], 'stories_circle_dialog2': parse(spec['story_ring'][1])[0],
        # admin / owner tags, topics, invite
        'chat_tagAdmin': T['brand'], 'chat_tagCreator': BRAND_DARK if not d else A,
        'topics_unreadCounter': A, 'topics_unreadCounterMuted': P['muted_badge'],
        'contacts_inviteBackground': A, 'contacts_inviteText': ON,
        # bot / instant-view buttons inside messages
        'chat_msgIvButtonDefaultIn': (*A, 0x1f), 'chat_msgIvButtonDefaultInPressed': (*A, 0x33),
        'chat_msgIvButtonDefaultInText': T['brand'],
        'chat_msgIvButtonDefaultOut': (*A, 0x1f), 'chat_msgIvButtonDefaultOutPressed': (*A, 0x33),
        'chat_msgIvButtonDefaultOutText': OA,
        'chat_msgIvButtonDefaultInlineIn': (*A, 0x1f), 'chat_msgIvButtonDefaultInlineInPressed': (*A, 0x33),
        'chat_msgIvButtonDefaultInlineInText': T['brand'],
        'chat_msgIvButtonDefaultInlineOut': (*A, 0x1f), 'chat_msgIvButtonDefaultInlineOutPressed': (*A, 0x33),
        'chat_msgIvButtonDefaultInlineOutText': OA,
        'chat_msgIvButtonPrimaryIn': A, 'chat_msgIvButtonPrimaryInPressed': BRAND_DARK, 'chat_msgIvButtonPrimaryInText': ON,
        'chat_msgIvButtonPrimaryOut': A, 'chat_msgIvButtonPrimaryOutPressed': BRAND_DARK, 'chat_msgIvButtonPrimaryOutText': ON,
        'chat_botKeyboardButtonBackground': P['raised'], 'chat_botKeyboardButtonBackgroundPressed': P['step'] if 'step' in P else P['hover'],
        'chat_botKeyboardButtonText': T['normal'],
    })
    # controls inside the (now saturated, multi-colour) outgoing bubbles: white circles / fills, deep glyphs
    OC, OCN, BO = parse(spec['out_ctl'])[0], parse(spec['out_ctl_on'])[0], P['bubble_out']
    ov.update({
        'chat_messageTextOut': OT, 'chat_outReplyMessageText': OT, 'chat_outAudioPerfomerText': OT,
        'chat_outAudioPerfomerSelectedText': OT, 'chat_outContactPhoneText': O2, 'chat_outContactPhoneSelectedText': O2,
        'chat_outLoader': OC, 'chat_outLoaderSelected': mix(BLACK, OC, 0.08), 'chat_outMediaIcon': OCN, 'chat_outMediaIconSelected': OCN,
        'chat_outFileBackground': OC, 'chat_outFileBackgroundSelected': mix(BLACK, OC, 0.08),
        'chat_outFileProgress': OCN, 'chat_outFileProgressSelected': OCN,
        'chat_outAudioSeekbar': mix(OC, BO, 0.35), 'chat_outAudioSeekbarSelected': mix(OC, BO, 0.45),
        'chat_outAudioCacheSeekbar': (*OC, 0x40), 'chat_outAudioSeekbarFill': OC,
        'chat_outVoiceSeekbar': mix(OC, BO, 0.35), 'chat_outVoiceSeekbarSelected': mix(OC, BO, 0.45), 'chat_outVoiceSeekbarFill': OC,
        'chat_outAudioProgress': OCN, 'chat_outAudioSelectedProgress': OCN,
        'chat_outReactionButtonBackground': OC, 'chat_outReactionButtonText': OT, 'chat_outReactionButtonTextSelected': OCN,
        'chat_outContactBackground': OC, 'chat_outContactIcon': OCN,
        'chat_outTextSelectionHighlight': (*OC, 0x40), 'chat_outTextSelectionCursor': OC,
        'chat_outLinkSelectBackground': (*OC, 0x33), 'chat_outCodeBackground': (*OC, 0x26),
        'chat_outTableBackground': mix(OC, BO, 0.12), 'chat_outTableBorder': mix(OC, BO, 0.3),
        'chat_outDivider': (*OC, 0x40), 'chat_outBubbleSelected': mix(BLACK, BO, 0.12),
        'chat_outArticleDetailsLine': mix(OA, BO, 0.4), 'chat_outArticleDetailsArrow': OA,
        'chat_outArticleCodeScrollbar': mix(OA, BO, 0.4), 'chat_outArticleCodeScrollbarBackground': mix(OA, BO, 0.15),
        'chat_outBubbleLocationPlaceholder': (*OC, 0x1e), 'chat_outViews': O2, 'chat_outViewsSelected': O2,
        'chat_outVenueInfoText': O2, 'chat_outVenueInfoSelectedText': O2, 'chat_outMenu': O2, 'chat_outMenuSelected': O2,
        'chat_outPollCorrectAnswer': OC, 'chat_outPollWrongAnswer': mix(T['danger'], OC, 0.5),
        'chat_msgIvButtonDefaultOut': (*OC, 0x26), 'chat_msgIvButtonDefaultOutPressed': (*OC, 0x40),
        'chat_msgIvButtonDefaultOutText': OA, 'chat_msgIvButtonDefaultInlineOut': (*OC, 0x26),
        'chat_msgIvButtonDefaultInlineOutPressed': (*OC, 0x40), 'chat_msgIvButtonDefaultInlineOutText': OA,
        'chat_msgIvButtonPrimaryOut': OC, 'chat_msgIvButtonPrimaryOutPressed': mix(BLACK, OC, 0.08), 'chat_msgIvButtonPrimaryOutText': OCN,
    })
    ov.update(android_dark_ui(spec))
    ov.update(android_identity(spec, P))
    return {k: v for k, v in ov.items() if v is not None and not k.startswith('_')}


# ---------------------------------------------------------------- always-dark screens
# Telegram draws the photo/video viewer dialogs, voice chats, call windows and the desktop media viewer
# dark in every theme, from their own key families (voipgroup_*, mediaview*, call*, groupCall*).
# Left alone they show Telegram's stock blue-grey (#1c2229) with sky-blue buttons; give them the theme's own
# dark surfaces and Morandi accents instead.
def dark_ui(spec):
    if spec['dark']:       # Dusk: the theme's own dusk-violet surfaces
        R = dict(bar='#15141d', bg='#1c1a26', raised='#24222f', field='#2c2a3a', ripple='#353347', line='#4a4860',
                 text='#f7f8fb', soft='#c4c6d4', sub='#a8aabd', icon='#8d8fa5',
                 accent='#aab1e0', accent_mid='#7c82b8', sky='#8aa9c6', violet='#a197cc', rose='#b98aa8',
                 green='#8fcca9', green_mid='#62a983', teal='#6aa7a5', red='#ec8a83', red_mid='#d0605d')
    else:                  # Retro Raincloud: slate in the theme's blue-grey tint
        R = dict(bar='#13161c', bg='#1a1e26', raised='#222731', field='#2a303b', ripple='#353c49', line='#4a5263',
                 text='#f6f8fc', soft='#c5ccda', sub='#a8b0c1', icon='#8a93a6',
                 accent='#a7aee0', accent_mid='#6c76b8', sky='#6f9cbd', violet='#8e84c2', rose='#a8768b',
                 green='#8fcca9', green_mid='#56a07c', teal='#5c9a9c', red='#ec8a83', red_mid='#cf5d5c')
    return {k: parse(v)[0] for k, v in R.items()}


def _r(c, a=None):
    c = tuple(int(round(x)) for x in c[:3])
    return c if a is None else c + (a,)


def android_dark_ui(spec):
    R = dark_ui(spec); m = lambda a, b, t: _r(mix(R[a] if isinstance(a, str) else a, R[b], t))
    return {
        # dialogs over the photo viewer (save / delete media) and voice-chat sheets
        'voipgroup_dialogBackground': _r(R['raised']), 'voipgroup_listeningText': _r(R['accent']),
        'voipgroup_actionBarItems': _r(R['text']), 'voipgroup_nameText': _r(R['text']),
        'voipgroup_actionBarItemsSelector': _r(R['accent'], 0x1e), 'voipgroup_listSelector': (255, 255, 255, 0x0e),
        # voice chat screen
        'voipgroup_actionBar': m(BLACK, 'bar', 0.25), 'voipgroup_actionBarUnscrolled': _r(R['bar']),
        'voipgroup_listViewBackground': _r(R['bg']), 'voipgroup_listViewBackgroundUnscrolled': _r(R['raised']),
        'voipgroup_inviteMembersBackground': _r(R['raised']), 'voipgroup_scrollUp': _r(R['field']),
        'voipgroup_lastSeenText': _r(R['sub']), 'voipgroup_lastSeenTextUnscrolled': _r(R['sub']),
        'voipgroup_mutedIcon': _r(R['icon']), 'voipgroup_mutedIconUnscrolled': _r(R['icon']),
        'voipgroup_speakingText': _r(R['green']), 'voipgroup_mutedByAdminIcon': _r(R['red']),
        'voipgroup_checkMenu': _r(R['accent']), 'voipgroup_leaveCallMenu': _r(R['red']),
        'voipgroup_connectingProgress': _r(R['accent']),
        'voipgroup_searchText': _r(R['text']), 'voipgroup_searchPlaceholder': _r(R['icon']),
        'voipgroup_searchBackground': _r(R['field']),
        'voipgroup_windowBackgroundWhiteInputField': _r(R['line']),
        'voipgroup_windowBackgroundWhiteInputFieldActivated': _r(R['accent']),
        # the big mute button: speaking = sage -> teal -> sky, muted = periwinkle -> sky
        'voipgroup_muteButton': _r(R['green_mid']), 'voipgroup_muteButton2': _r(R['teal']),
        'voipgroup_muteButton3': _r(R['sky']),
        'voipgroup_unmuteButton': _r(R['accent_mid']), 'voipgroup_unmuteButton2': _r(R['sky']),
        'voipgroup_disabledButton': _r(R['bg']), 'voipgroup_disabledButtonActive': _r(R['field']),
        'voipgroup_disabledButtonActiveScrolled': _r(R['accent_mid'], 0x82),
        'voipgroup_rtmpButton': m('accent_mid', 'raised', 0.25),
        # round buttons beside it (translucent over the blob)
        'voipgroup_soundButton': m('accent_mid', 'raised', 0.22) + (0x7d,),
        'voipgroup_soundButtonActive': _r(R['accent_mid'], 0x7d), 'voipgroup_soundButtonActiveScrolled': _r(R['accent_mid'], 0x82),
        'voipgroup_soundButton2': m('green_mid', 'raised', 0.25) + (0x7d,),
        'voipgroup_soundButtonActive2': _r(R['green_mid'], 0x7d), 'voipgroup_soundButtonActive2Scrolled': _r(R['green_mid'], 0x82),
        'voipgroup_leaveButton': _r(R['red_mid'], 0x7d), 'voipgroup_leaveButtonScrolled': _r(R['red_mid'], 0x82),
        # raise hand / muted by admin
        'voipgroup_mutedByAdminGradient': _r(R['sky']), 'voipgroup_mutedByAdminGradient2': _r(R['rose']),
        'voipgroup_mutedByAdminGradient3': _r(R['violet']),
        'voipgroup_mutedByAdminMuteButton': _r(R['accent'], 0x7f), 'voipgroup_mutedByAdminMuteButtonDisabled': _r(R['accent'], 0x33),
        # floating voice-chat bubble and its alert, and the bar on top of chats during a call
        'voipgroup_overlayBlue1': _r(R['sky']), 'voipgroup_overlayBlue2': _r(R['accent_mid']),
        'voipgroup_overlayGreen1': _r(R['green_mid']), 'voipgroup_overlayGreen2': _r(R['teal']),
        'voipgroup_overlayAlertGradientMuted': m('sky', 'bar', 0.45), 'voipgroup_overlayAlertGradientMuted2': m('accent_mid', 'bar', 0.35),
        'voipgroup_overlayAlertGradientUnmuted': m('teal', 'bar', 0.5), 'voipgroup_overlayAlertGradientUnmuted2': m('accent_mid', 'bar', 0.35),
        'voipgroup_overlayAlertMutedByAdmin': m('violet', 'bar', 0.55), 'voipgroup_overlayAlertMutedByAdmin2': m('accent_mid', 'bar', 0.35),
        'voipgroup_topPanelBlue1': m('sky', 'accent_mid', 0.55), 'voipgroup_topPanelBlue2': _r(R['accent_mid']),
        'voipgroup_topPanelGreen1': _r(R['green_mid']), 'voipgroup_topPanelGreen2': _r(R['teal']),
        'voipgroup_topPanelGray': _r(R['icon']),
    }


def tdesk_dark_ui(spec, P):
    R = dark_ui(spec)
    return {
        # media viewer
        'mediaviewBg': _r(R['bg'], 0xeb), 'mediaviewCaptionBg': _r(R['bar'], 0x80),
        'mediaviewMenuBg': _r(R['raised']), 'mediaviewMenuBgOver': _r(R['field']), 'mediaviewMenuBgRipple': _r(R['ripple']),
        'mediaviewMenuFg': _r(R['text']), 'mediaviewTextLinkFg': _r(R['accent']),
        'mediaviewPlaybackActive': _r(R['soft']), 'mediaviewPlaybackActiveOver': _r(R['text']),
        'mediaviewPlaybackInactive': _r(R['raised']), 'mediaviewPlaybackInactiveOver': _r(R['line']),
        # one-to-one call window
        'callBg': _r(R['bg'], 0xf2), 'callBgOpaque': _r(R['bg']), 'callBgButton': _r(R['bg'], 0x7f),
        'callNameFg': _r(R['text']), 'callStatusFg': _r(R['sub']), 'callIconFgActive': _r(R['bar']),
        'callAnswerBg': _r(R['green_mid']), 'callAnswerRipple': _r(mix(BLACK, R['green_mid'], 0.15)),
        'callAnswerBgOuter': _r(R['green_mid'], 0x26),
        'callHangupBg': _r(R['red_mid']), 'callHangupRipple': _r(mix(BLACK, R['red_mid'], 0.15)),
        # call list arrows sit in the normal (themed) UI
        'callArrowFg': _r(P['online']), 'callArrowMissedFg': _r(P['danger']), 'callBarBgMuted': _r(P['muted_badge']),
        # voice chat window
        'groupCallBg': _r(R['bg']), 'groupCallActiveFg': _r(R['accent']),
        'groupCallMembersBg': _r(R['raised']), 'groupCallMembersBgOver': _r(R['field']),
        'groupCallMembersBgRipple': _r(R['ripple']), 'groupCallMembersFg': _r(R['text']),
        'groupCallMemberActiveIcon': _r(R['green']), 'groupCallMemberActiveStatus': _r(R['green']),
        'groupCallMemberInactiveIcon': _r(R['icon']), 'groupCallMemberInactiveStatus': _r(R['accent']),
        'groupCallMemberMutedIcon': _r(R['red']), 'groupCallMemberNotJoinedStatus': _r(R['sub']),
        'groupCallIconFg': _r(R['text']),
        'groupCallLive1': _r(R['green_mid']), 'groupCallLive2': _r(R['teal']),
        'groupCallMuted1': _r(R['accent_mid']), 'groupCallMuted2': _r(R['sky']),
        'groupCallForceMutedBar1': _r(R['rose']), 'groupCallForceMutedBar2': _r(R['violet']),
        'groupCallForceMutedBar3': _r(R['accent_mid']),
        'groupCallForceMuted1': _r(R['sky']), 'groupCallForceMuted2': _r(R['violet']), 'groupCallForceMuted3': _r(R['red_mid']),
        'groupCallMenuBg': _r(R['raised']), 'groupCallMenuBgOver': _r(R['field']), 'groupCallMenuBgRipple': _r(R['ripple']),
        'groupCallLeaveBg': _r(R['red_mid'], 0x7f), 'groupCallLeaveBgRipple': _r(R['red_mid'], 0x9e),
    }


# identity colours Telegram keeps outside the accent (colour pickers, story rings, call arrows): Morandi versions
IDENTITY = {
    False: dict(color_lightblue='#6b9cc9', color_blue='#6273b8', color_green='#5a9e73', color_lightgreen='#86a95a',
                color_red='#cf6064', color_orange='#d0864f', color_yellow='#c49a3e', color_purple='#8a72c4',
                color_cyan='#4f9fa3', stories_circle_closeFriends1='#93bf6a', stories_circle_closeFriends2='#4f9f72',
                stories_circle_live1='#e3806e', stories_circle_live2='#cf5d72',
                file_red='#c9646a', file_yellow='#cf9a55', file_green='#5a9a78', file_blue='#5a849c'),
    True: dict(color_lightblue='#86acd4', color_blue='#8590cc', color_green='#74b48a', color_lightgreen='#9cbc72',
               color_red='#de716a', color_orange='#dc976a', color_yellow='#d2b064', color_purple='#a38bd6',
               color_cyan='#6fb4b4', stories_circle_closeFriends1='#b4d48a', stories_circle_closeFriends2='#6cb88e',
               stories_circle_live1='#ec907e', stories_circle_live2='#de7088',
               file_red='#d88585', file_yellow='#dcae74', file_green='#7fb79a', file_blue='#86aac0'),
}


def android_identity(spec, P):
    I = {k: parse(v)[0] for k, v in IDENTITY[spec['dark']].items()}
    ov = {k: v for k, v in I.items() if k.startswith(('color_', 'stories_circle'))}
    ov.update({'calls_callReceivedGreenIcon': _r(P['online']), 'calls_callReceivedRedIcon': _r(P['danger']),
               'wallet_inputCurrency': _r(P['online'])})
    return ov


def tdesk_identity(spec, P):
    I = {k: parse(v)[0] for k, v in IDENTITY[spec['dark']].items()}
    return {'mediaviewFileRedCornerFg': I['file_red'], 'mediaviewFileYellowCornerFg': I['file_yellow'],
            'mediaviewFileGreenCornerFg': I['file_green'], 'mediaviewFileBlueCornerFg': I['file_blue'],
            'paymentsTipActive': _r(P['online']),
            # chat search highlight: soft apricot instead of lemon yellow (snapped into the orange family)
            'searchedTextMatchBg': parse('#f1d58f' if not spec['dark'] else '#efd49a')[0],
            # text on the highlight: the theme's deepest ink, never grey-on-apricot
            'searchedTextMatchFg': parse('#1e2128' if not spec['dark'] else '#15141d')[0],
            'searchedTextCurrentMatchFg': parse('#1e2128' if not spec['dark'] else '#15141d')[0]}


def argb_hex(v):
    if isinstance(v, int):
        return '#%08x' % (v & 0xffffffff)
    if len(v) == 4:
        r, g, b, a = v
        return '#%02x%02x%02x%02x' % (a, int(round(r)), int(round(g)), int(round(b)))
    return '#ff%02x%02x%02x' % tuple(int(round(x)) for x in v)


def darkify(v, spec, key):
    """Turn a light-theme default into its dusk counterpart (for keys Telegram's Night file lacks)."""
    a = (v >> 24) & 0xff
    rgb = ((v >> 16) & 0xff, (v >> 8) & 0xff, v & 0xff)
    h, l, s_ = colorsys.rgb_to_hls(*[x / 255 for x in rgb])
    if a < 0xf0:                            # translucent overlays (scrims, selections) keep their tone
        rgb = recolor(rgb, spec, key) if s_ >= 0.14 else rgb
        return (a << 24) | (rgb[0] << 16) | (rgb[1] << 8) | rgb[2]
    if s_ < 0.14:
        nl = 0.09 + (1 - l) * 0.86 if l > 0.5 else 1 - l * 0.9   # white bg -> dusk surface, dark text -> light text
        if l > 0.5 and nl < 0.09: nl = 0.09
        r, g, b = colorsys.hls_to_rgb(spec['tint_h'] / 360, nl, spec['tint_s'] if nl < 0.6 else 0.06)
        rgb = (round(r * 255), round(g * 255), round(b * 255))
    else:
        rgb = recolor(rgb, spec, key)
        h2, l2, s2 = colorsys.rgb_to_hls(*[x / 255 for x in rgb])
        if l2 > 0.85:                       # pale tints become deep tints
            r, g, b = colorsys.hls_to_rgb(h2, 0.2, min(s2, 0.22))
            rgb = (round(r * 255), round(g * 255), round(b * 255))
        elif l2 < 0.62 and re.search(r'(Text|Icon|Arrow|Line|Name|Progress|Check|Title)', key):
            r, g, b = colorsys.hls_to_rgb(h2, 0.72, min(s2, 0.6))   # readable on dark surfaces
            rgb = (round(r * 255), round(g * 255), round(b * 255))
    return (a << 24) | (rgb[0] << 16) | (rgb[1] << 8) | rgb[2]


def build_android(name, spec, P, wall):
    base = android_base(spec['dark'])
    if spec['dark']:
        skip = ('voipgroup_', 'premium', 'statisticChart', 'color_', 'wallpaperFileOffset')
        for k, v in android_base(False).items():
            if k not in base and not k.startswith(skip):
                base[k] = darkify(v, spec, k)
        base = {k: v for k, v in base.items()}
        base['__darkified__'] = 0
    out = {}
    darkified = set()
    if spec['dark']:
        night_keys = set(android_base(True))
        darkified = {k for k in base if k not in night_keys}
    base.pop('__darkified__', None)
    for k, v in base.items():
        if k in darkified:
            out[k] = v
            continue
        a = (v >> 24) & 0xff
        rgb = ((v >> 16) & 0xff, (v >> 8) & 0xff, v & 0xff)
        if k in ('wallpaperFileOffset',) or 'avatar_background' in k and k[-3:] in ('Red', 'Ora', 'Vio', 'een', 'Cya', 'ink', 'lue'):
            out[k] = v
            continue
        nr = recolor(rgb, spec, k)
        out[k] = (a << 24) | (nr[0] << 16) | (nr[1] << 8) | nr[2]
    for k, v in android_overrides(spec, P).items():
        out[k] = v
    out.pop('wallpaperFileOffset', None)
    def norm(v):
        if isinstance(v, int):
            return ((v >> 16) & 255, (v >> 8) & 255, v & 255, (v >> 24) & 255)
        return tuple(v) if len(v) == 4 else tuple(v) + (255,)
    colors = {k: norm(v) for k, v in out.items()}
    snapper = Snapper(spec)
    for k, c_ in colors.items():
        if not PROTECT.search(k) and c_[3] > 0:
            colors[k] = tuple(snapper.snap(c_[:3])) + (c_[3],)
    out.update(colors)
    repaired = fix_android(colors, snapper)
    out.update(repaired)
    print(f'   android {spec["title"]}: {len(repaired)} contrast repairs', sorted(repaired)[:60])
    out['chat_outBubbleGradientAnimated'] = 1
    lines = [f'{k}={argb_hex(v)}' if k != 'chat_outBubbleGradientAnimated' else f'{k}=1' for k, v in sorted(out.items())]
    data = ('\n'.join(lines) + '\n').encode()
    path = os.path.join(OUT, f'Discord {spec["title"]}.attheme')
    open(path, 'wb').write(data)
    return path, len(out)


# ---------------------------------------------------------------- Desktop
def tdesk_base(dark):
    fn = os.path.join(SRC, 'nightdt', 'colors.tdesktop-theme') if dark else os.path.join(SRC, 'colors.palette')
    entries = []
    for line in open(fn, encoding='utf-8'):
        m = re.match(r'^(\w+):\s*([#\w]+)(?:\s*\|\s*\w+)?;', line)   # 'value | fallbackKey;' lines too
        if m:
            entries.append((m.group(1), m.group(2)))
    return entries


def tdesk_overrides(spec, P):
    T = P; d = spec['dark']
    out_text = parse(spec['out_text'])[0]
    ov = {
        'windowBg': P['list'], 'windowFg': T['normal'], 'windowBgOver': P['hover'],
        'windowBgRipple': P['ripple'], 'windowFgOver': T['normal'], 'windowSubTextFg': T['muted'],
        'windowSubTextFgOver': T['muted'], 'windowBoldFg': T['header'], 'windowBoldFgOver': T['header'],
        'windowBgActive': BRAND, 'windowFgActive': WHITE, 'windowActiveTextFg': T['brand'],
        'windowShadowFgFallback': P['list'],
        'activeButtonBg': BRAND, 'activeButtonBgOver': BRAND_DARK, 'activeButtonBgRipple': mix(BLACK, BRAND, 0.25),
        'activeButtonFg': WHITE, 'activeButtonFgOver': WHITE, 'lightButtonFg': T['brand'],
        'lightButtonBgOver': P['hover'], 'lightButtonBgRipple': P['ripple'],
        'titleBg': P['sunken'], 'titleBgActive': P['sunken'], 'titleFg': T['muted'], 'titleFgActive': T['normal'],
        'dialogsBg': P['list'], 'dialogsBgOver': P['hover'], 'dialogsRippleBg': P['ripple'],
        'dialogsBgActive': P['active_row'], 'dialogsNameFg': T['header'], 'dialogsTextFg': T['muted'],
        'dialogsTextFgService': T['brand'], 'dialogsDraftFg': T['danger'], 'dialogsDateFg': P['tertiary'],
        'dialogsUnreadBg': BRAND, 'dialogsUnreadBgMuted': P['muted_badge'], 'dialogsUnreadFg': WHITE,
        'dialogsOnlineBadgeFg': T['online'], 'dialogsSentIconFg': T['brand'],
        'dialogsVerifiedIconBg': BRAND, 'dialogsVerifiedIconFg': WHITE,
        'dialogsNameFgActive': WHITE, 'dialogsTextFgActive': mix(WHITE, P['active_row'], 0.8),
        'dialogsTextFgServiceActive': WHITE, 'dialogsDateFgActive': mix(WHITE, P['active_row'], 0.8),
        'dialogsUnreadBgActive': WHITE, 'dialogsUnreadFgActive': BRAND,
        'dialogsMenuIconFg': T['interactive'], 'dialogsMenuIconFgOver': T['normal'],
        'filterInputInactiveBg': P['sunken'], 'filterInputActiveBg': P['raised'],
        'filterInputBorderFg': BRAND,
        'sideBarBg': P['sunken'], 'sideBarBgActive': P['list'], 'sideBarBgRipple': P['ripple'],
        'sideBarTextFg': T['muted'], 'sideBarTextFgActive': T['header'],
        'sideBarIconFg': T['interactive'], 'sideBarIconFgActive': BRAND if not d else T['brand'],
        'sideBarBadgeBg': BRAND, 'sideBarBadgeBgMuted': P['muted_badge'], 'sideBarBadgeFg': WHITE,
        'topBarBg': P['list'], 'historyComposeAreaBg': P['panel'], 'historyComposeAreaFg': T['normal'],
        'historyComposeAreaFgService': T['muted'], 'historyComposeIconFg': T['interactive'],
        'historyComposeIconFgOver': T['normal'], 'historySendIconFg': BRAND, 'historySendIconFgOver': BRAND_DARK,
        'historyComposeButtonBg': P['panel'], 'historyComposeButtonBgOver': P['hover'],
        'historyComposeButtonBgRipple': P['ripple'], 'historyPinnedBg': P['panel'],
        'historyReplyBg': P['panel'], 'historyReplyIconFg': BRAND, 'historyToDownBg': P['panel'],
        'msgInBg': P['bubble_in'], 'msgInBgSelected': P['bubble_in_sel'],
        'msgOutBg': P['bubble_out'], 'msgOutBgSelected': P['bubble_out_sel'],
        'historyTextInFg': T['normal'], 'historyTextOutFg': out_text,
        'msgInDateFg': P['tertiary'], 'msgOutDateFg': P['out_time'],
        'msgInDateFgSelected': P['tertiary'], 'msgOutDateFgSelected': P['out_time'],
        'historyOutIconFg': parse(spec['out_accent'])[0],
        'historyOutIconFgSelected': parse(spec['out_accent'])[0],
        'historyLinkInFg': T['link'], 'historyLinkOutFg': parse(spec['out_accent'])[0],
        'msgInReplyBarColor': BRAND, 'msgOutReplyBarColor': BRAND if not d else T['brand'],
        'msgInServiceFg': T['brand'], 'msgOutServiceFg': parse(spec['out_accent'])[0],
        'msgServiceBg': P['service'], 'msgServiceFg': WHITE,
        'msgServiceBgSelected': (*BRAND_DARK, 0xb3), 'msgServiceFgSelected': WHITE,
        'msgInShadow': (0, 0, 0, 0x14) if not d else (0, 0, 0, 0x33),
        'msgOutShadow': (0, 0, 0, 0x14) if not d else (0, 0, 0, 0x33),
        'historyUnreadBarBg': P['panel'], 'historyUnreadBarFg': T['brand'],
        'menuBg': P['menu'], 'menuBgOver': P['hover'], 'menuBgRipple': P['ripple'],
        'menuIconFg': T['interactive'], 'menuIconFgOver': T['normal'],
        'boxBg': P['menu'], 'boxTextFg': T['normal'], 'boxTitleFg': T['header'],
        'boxSearchBg': P['menu'], 'boxDivider': P['divider'],
        'scrollBarBg': (*T['muted'], 0x55), 'scrollBarBgOver': (*T['muted'], 0x88),
        'checkboxFg': T['muted'], 'sliderBgActive': BRAND, 'mediaPlayerActiveFg': BRAND,
        'emojiPanBg': P['menu'], 'emojiIconFgActive': BRAND,
        'profileVerifiedCheckBg': BRAND, 'profileVerifiedCheckFg': WHITE,
        'notificationBg': P['menu'],
        'introTitleFg': T['header'], 'introDescriptionFg': T['muted'],
    }
    base = P['list']
    step = mix(BLACK if not d else WHITE, base, 0.035)
    sel = parse(spec['selection'])[0]
    ov.update({
        # everything sits on the same surface; only hairlines and a faint step separate sections
        'boxBg': base, 'menuBg': base, 'boxSearchBg': base, 'contactsBg': base, 'introBg': base,
        'lightButtonBg': base, 'filterInputActiveBg': base, 'emojiPanBg': base, 'notificationBg': base,
        'windowShadowFgFallback': base, 'titleBg': base, 'titleBgActive': base, 'topBarBg': base,
        'historyComposeAreaBg': base, 'historyComposeButtonBg': base, 'historyPinnedBg': base,
        'historyReplyBg': base, 'sideBarBg': step, 'sideBarBgActive': base,
        'boxDividerBg': step, 'boxDividerFg': (0, 0, 0, 0x0a) if not d else (0, 0, 0, 0x33),
        'windowBgOver': step, 'dialogsBgOver': step, 'menuBgOver': step, 'contactsBgOver': step,
        'filterInputInactiveBg': step, 'sliderBgInactive': mix(BLACK if not d else WHITE, base, 0.1),
        # hover keeps every foreground exactly as at rest; only the row background shifts
        'dialogsNameFgOver': T['header'], 'dialogsDateFgOver': P['tertiary'], 'dialogsTextFgOver': T['muted'],
        'dialogsTextFgServiceOver': T['brand'], 'dialogsDraftFgOver': T['danger'],
        'dialogsVerifiedIconBgOver': BRAND, 'dialogsVerifiedIconFgOver': parse(spec['on_accent'])[0],
        'dialogsSentIconFgOver': T['brand'], 'dialogsUnreadBgOver': BRAND,
        'dialogsUnreadBgMutedOver': P['muted_badge'], 'dialogsUnreadFgOver': parse(spec['on_accent'])[0],
        'dialogsVerifiedIconFg': parse(spec['on_accent'])[0], 'dialogsVerifiedIconFgActive': parse(spec['on_accent'])[0],
        'dialogsOnlineBadgeFg': T['online'], 'dialogsOnlineBadgeFgActive': T['online'],
        'dialogsSendingIconFg': P['tertiary'], 'dialogsSendingIconFgOver': P['tertiary'],
        'dialogsSendingIconFgActive': P['tertiary'], 'dialogsRippleBgActive': mix(WHITE if d else BLACK, sel, 0.06),
        'dialogsRippleBg': P['ripple'],
        'dialogsBgActive': sel, 'dialogsNameFgActive': T['header'],
        'dialogsTextFgActive': ensure_contrast(T['muted'], [sel], 4.5),
        'dialogsTextFgServiceActive': ensure_contrast(T['brand'], [sel], 4.5),
        'dialogsDateFgActive': ensure_contrast(T['muted'], [sel], 3),
        'dialogsUnreadBgActive': BRAND, 'dialogsUnreadFgActive': parse(spec['on_accent'])[0],
        'dialogsSentIconFgActive': T['brand'], 'dialogsUnreadBgMutedActive': P['muted_badge'],
        'dialogsDraftFgActive': T['danger'], 'dialogsVerifiedIconBgActive': BRAND,
        'activeButtonFg': parse(spec['on_accent'])[0], 'activeButtonFgOver': parse(spec['on_accent'])[0],
        'activeButtonSecondaryFg': mix(parse(spec['on_accent'])[0], BRAND, 0.72),
        'activeButtonSecondaryFgOver': mix(parse(spec['on_accent'])[0], BRAND_DARK, 0.72),
        'windowFgActive': WHITE,
        'dialogsUnreadFg': parse(spec['on_accent'])[0], 'sideBarBadgeFg': parse(spec['on_accent'])[0],
        'historyToDownBg': P['raised'], 'shadowFg': (0, 0, 0, 0x14) if not d else (0, 0, 0, 0x40),
        'rankAdminFg': T['brand'], 'rankOwnerFg': BRAND_DARK if not d else BRAND,
        **{f'historyPeer{i}NameFg': ensure_contrast(parse(spec['names'][c_])[0], [P['list'], P['bubble_in']], 4.5) for i, c_ in
           enumerate(['Red', 'Green', 'Yellow', 'Blue', 'Violet', 'Pink', 'Cyan', 'Orange'], 1)},
        **{f'historyPeer{i}NameFgSelected': ensure_contrast(parse(spec['names'][c_])[0], [P['list'], P['bubble_in']], 4.5) for i, c_ in
           enumerate(['Red', 'Green', 'Yellow', 'Blue', 'Violet', 'Pink', 'Cyan', 'Orange'], 1)},
        **{f'historyPeer{i}UserpicBg': avatar_pair(AVATAR_TONES[c_])[0] for i, c_ in
           enumerate(['Red', 'Green', 'Yellow', 'Blue', 'Violet', 'Pink', 'Cyan', 'Orange'], 1)},
        **{f'historyPeer{i}UserpicBg2': avatar_pair(AVATAR_TONES[c_])[1] for i, c_ in
           enumerate(['Red', 'Green', 'Yellow', 'Blue', 'Violet', 'Pink', 'Cyan', 'Orange'], 1)},
        **{k_: parse(AVATAR_TONES[c_])[0] for k_, c_ in (('settingsIconBg1', 'Red'), ('settingsIconBg2', 'Green'),
            ('settingsIconBg3', 'Orange'), ('settingsIconBg4', 'Cyan'), ('settingsIconBg5', 'Blue'),
            ('settingsIconBg6', 'Violet'), ('settingsIconBg8', 'Yellow'))},
        'settingsIconBgArchive': P['muted_badge'], 'settingsIconFg': WHITE,
        'historyPeerUserpicFg': WHITE, 'historyPeerSavedMessagesBg': parse(spec['saved_avatar'][0])[0],
        'historyPeerSavedMessagesBg2': parse(spec['saved_avatar'][1])[0],
        'historyScrollBarBg': (*T['muted'], 0x55), 'historyScrollBarBgOver': (*T['muted'], 0x88),
        'historyScrollBg': (*T['muted'], 0x18), 'historyScrollBgOver': (*T['muted'], 0x28),
        'msgFileOutBg': parse(spec['out_ctl'])[0], 'msgFileOutBgOver': mix(BLACK, parse(spec['out_ctl'])[0], 0.08),
        'msgFileOutBgSelected': mix(BLACK, parse(spec['out_ctl'])[0], 0.08),
        'msgFileThumbLinkOutFg': parse(spec['out_accent'])[0], 'msgFileThumbLinkOutFgSelected': parse(spec['out_accent'])[0],
        'callArrowFg': T['online'], 'callArrowMissedFg': T['danger'],
        'premiumButtonBg1': parse(spec['premium'][1])[0], 'premiumButtonBg2': parse(spec['premium'][2])[0],
        'premiumButtonBg3': parse(spec['premium'][3])[0], 'premiumButtonFg': WHITE,
        'dialogsPollIconFg': T['brand'], 'dialogsPollIconFgActive': T['brand'], 'dialogsPollIconFgOver': T['brand'],
        'historyFileInIconFg': parse(spec['on_accent'])[0], 'historyFileInIconFgSelected': parse(spec['on_accent'])[0],
        'historyFileOutIconFg': parse(spec['out_ctl_on'])[0], 'historyFileOutIconFgSelected': parse(spec['out_ctl_on'])[0],
        'historyFileInRadialFg': parse(spec['on_accent'])[0], 'historyFileOutRadialFg': parse(spec['out_ctl_on'])[0],
        'msgOutReplyBarColor': parse(spec['out_accent'])[0], 'profileStatusFgOver': T['muted'],
        'dialogsArchiveFg': T['normal'], 'dialogsArchiveFgOver': T['normal'],
        'emojiPanCategories': P['menu'], 'emojiPanHeaderBg': (*P['menu'], 0xf2),
        'msgInMonoFg': ensure_contrast(T['brand'], [P['bubble_in']], 4.5), 'msgInMonoFgSelected': ensure_contrast(T['brand'], [P['bubble_in']], 4.5),
        'boxTextFgGood': ensure_contrast(T['online'], [P['list']], 3), 'contactsStatusFgOnline': T['brand'],
        'msgWaveformInActive': BRAND, 'msgWaveformInActiveSelected': BRAND_DARK,
        'msgWaveformInInactive': mix(BRAND, P['bubble_in'], 0.35), 'msgWaveformInInactiveSelected': mix(BRAND, P['bubble_in'], 0.45),
        'msgFileInBg': BRAND, 'msgFileInBgOver': BRAND_DARK, 'msgFileInBgSelected': BRAND_DARK,
        'msgSelectOverlay': (*BRAND, 0x30), 'msgStickerOverlay': (*BRAND, 0x30), 'overviewPhotoSelectOverlay': (*BRAND, 0x40),
        'msgDateImgBgSelected': (*BRAND_DARK, 0xb3),
        'msgWaveformOutActive': parse(spec['out_ctl'])[0], 'msgWaveformOutActiveSelected': parse(spec['out_ctl'])[0],
        'msgWaveformOutInactive': mix(parse(spec['out_ctl'])[0], P['bubble_out'], 0.4),
        'msgWaveformOutInactiveSelected': mix(parse(spec['out_ctl'])[0], P['bubble_out'], 0.5),
        'msgOutMonoFg': parse(spec['out_accent'])[0], 'historySendingOutIconFg': parse(spec['out_text2'])[0],
        'msgOutServiceFgSelected': parse(spec['out_accent'])[0], 'msgOutShadowSelected': (0, 0, 0, 0x20),
        'historyCallArrowInFg': T['online'], 'dialogsSentIconFgOver': T['brand'],
        'msgFile1Bg': parse(spec['tones']['file'])[0], 'msgFile2Bg': parse(spec['tones']['location'])[0],
        'msgFile3Bg': parse(spec['tones']['audio'])[0], 'msgFile4Bg': parse(spec['tones']['contact'])[0],
        **{f'msgFile{i}Bg{sfx}': mix(BLACK, parse(spec['tones'][t])[0], 0.18) for i, t in
           enumerate(['file', 'location', 'audio', 'contact'], 1) for sfx in ('Over', 'Selected')},
        **{f'msgFile{i}BgDark': mix(BLACK, parse(spec['tones'][t])[0], 0.3) for i, t in
           enumerate(['file', 'location', 'audio', 'contact'], 1)},
    })
    ov.update(tdesk_dark_ui(spec, P))
    ov.update(tdesk_identity(spec, P))
    return ov


def tdesk_hex(v):
    if len(v) == 4:
        r, g, b, a = v
        return '#%02x%02x%02x%02x' % (int(round(r)), int(round(g)), int(round(b)), a)
    return hexc(v)


def build_desktop(name, spec, P, wall):
    base = tdesk_base(spec['dark'])
    keys = {k for k, _ in base}
    ov = tdesk_overrides(spec, P)
    lines = [f'// Discord {spec["title"]} ({spec["zh"]}) for Telegram Desktop',
             '// Colours from Discord client CSS: gradient stops, angle, overlay opacities, text tokens.', '']
    for k, v in base:
        if k in ov:
            val = tdesk_hex(ov[k])
        elif v.startswith('#'):
            rgb, a = parse(v)
            val = hexc(recolor(rgb, spec, k)) + ('' if a == 255 else '%02x' % a)
        else:
            val = v  # reference to another key: keep
        lines.append(f'{k}: {val};')
    light_base = tdesk_base(False)
    light_keys = {k for k, _ in light_base}
    for k, v in ov.items():
        if k not in keys and k in light_keys:
            lines.append(f'{k}: {tdesk_hex(v)};')   # keys the base theme lacks would otherwise fall back to light defaults
    if spec['dark']:
        # keys Telegram's Night file lacks whose light default is a literal colour: write a dusk version
        for k, v in light_base:
            if k in keys or k in ov or not v.startswith('#') or PROTECT.search(k):
                continue
            rgb, a = parse(v)
            argb = darkify((a << 24) | (rgb[0] << 16) | (rgb[1] << 8) | rgb[2], spec, k)
            lines.append(f'{k}: {hexc(((argb >> 16) & 255, (argb >> 8) & 255, argb & 255))}'
                         + ('' if a == 255 else '%02x' % a) + ';')
    snapper = Snapper(spec)
    for i, l in enumerate(lines):
        m = re.match(r'^(\w+): #([0-9a-fA-F]{6})([0-9a-fA-F]{2})?;$', l)
        if m and not PROTECT.search(m.group(1)):
            rgb = parse('#' + m.group(2))[0]
            lines[i] = f'{m.group(1)}: {hexc(snapper.snap(rgb))}{m.group(3) or ""};'
    final = dict(re.findall(r'^(\w+): ([#\w]+);', '\n'.join(lines), re.M))
    fallback = dict(light_base)
    def get(k, depth=0):
        v = final.get(k, fallback.get(k))
        if v is None or depth > 30:
            return None
        if v.startswith('#'):
            rgb, a = parse(v)
            return tuple(rgb) + (a,)
        return get(v, depth + 1)
    repaired = fix_desktop(get, set(final) | light_keys, snapper)
    print(f'   desktop {spec["title"]}: {len(repaired)} contrast repairs', sorted(repaired))
    idx = {re.match(r'^(\w+):', l).group(1): i for i, l in enumerate(lines) if re.match(r'^\w+:', l)}
    # freeze keys that merely reference a repaired key, so a repair never ripples into other places
    def chain(k, depth=0):
        v = final.get(k, fallback.get(k))
        if v is None or v.startswith('#') or depth > 30:
            return []
        return [v] + chain(v, depth + 1)
    for k in list(set(final) | light_keys):
        if k in repaired:
            continue
        if any(r in repaired for r in chain(k)):
            old = get(k)
            val = hexc(old[:3]) + ('' if old[3] == 255 else '%02x' % old[3])
            if k in idx:
                lines[idx[k]] = f'{k}: {val};'
            else:
                lines.append(f'{k}: {val};'); idx[k] = len(lines) - 1
    for k, v in repaired.items():
        if k in idx:
            lines[idx[k]] = f'{k}: {hexc(v)};'
        else:
            lines.append(f'{k}: {hexc(v)};')
    buf = io.BytesIO()
    tg_freeform(spec['wall4'], 2560, 1600).save(buf, 'JPEG', quality=94, subsampling=0, optimize=True)
    path = os.path.join(OUT, f'Discord {spec["title"]}.tdesktop-theme')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('colors.tdesktop-theme', '\n'.join(lines) + '\n')
        z.writestr('background.jpg', buf.getvalue())
    return path, len(base)


# ---------------------------------------------------------------- iOS
def ios_hex(v, a=None):
    if isinstance(v, str):
        v = parse(v)[0]
    if len(v) == 4:
        v, a = v[:3], v[3]
    rgb = '%02x%02x%02x' % tuple(int(round(x)) for x in v[:3])
    return rgb if a is None or a == 255 else '%02x' % a + rgb


def build_ios(spec, P):
    d = spec['dark']; A = parse(spec['accent'])[0]; base = P['list']
    step = mix(BLACK if not d else WHITE, base, 0.035) if not d else P['step']
    V = dict(
        name=f'Discord {spec["title"]}', basedOn='night' if d else 'day', dark='true' if d else 'false',
        statusBar='white' if d else 'black', keyboard='dark' if d else 'light', bgType='dark' if d else 'light',
        header=ios_hex(P['header']), normal=ios_hex(P['normal']), muted=ios_hex(P['muted']), tertiary=ios_hex(P['tertiary']),
        muted_a=ios_hex(P['muted'], 0x80), interactive=ios_hex(P['interactive']), brand=ios_hex(P['brand']),
        link=ios_hex(P['link']), accent=ios_hex(A), onAccent=ios_hex(spec['on_accent']),
        accentSoft=ios_hex(mix(A, base, 0.4)), accentFaint=ios_hex(A, 0x2e),
        online=ios_hex(P['online']), danger=ios_hex(P['danger']), muted_badge=ios_hex(P['muted_badge']),
        list=ios_hex(base), list_a=ios_hex(base, 0xeb), raised=ios_hex(P['raised']), raised_a=ios_hex(P['raised'], 0xeb),
        sunken=ios_hex(step if not d else P['sunken']), step=ios_hex(step if not d else P['step']),
        search=ios_hex(P['search']), pinned=ios_hex(mix(BLACK if not d else WHITE, base, 0.02)),
        selected=ios_hex(mix(A, base, 0.2)), divider=ios_hex(P['divider']), sectionSep=ios_hex(P['divider']),
        switchFrame=ios_hex(mix(P['muted'], base, 0.35)), scroll=ios_hex(P['muted'], 0x66),
        sv0=ios_hex(spec['saved_avatar'][0]), sv1=ios_hex(spec['saved_avatar'][1]), ring0=ios_hex(spec['story_ring'][0]), ring1=ios_hex(spec['story_ring'][1]),
        inBubble=ios_hex(P['bubble_in']), inBubbleSel=ios_hex(P['bubble_in_sel']),
        out0=ios_hex(spec['out_grad'][0]), out1=ios_hex(spec['out_grad'][1]), out2=ios_hex(spec['out_grad'][2]), out3=ios_hex(spec['out_grad'][3]), outSel=ios_hex(P['bubble_out_sel']),
        outText=ios_hex(spec['out_text']), outText2=ios_hex(spec['out_text2']),
        outCtl=ios_hex(spec['out_ctl']), outCtlOn=ios_hex(spec['out_ctl_on']),
        outCtlSoft=ios_hex(mix(parse(spec['out_ctl'])[0], P['bubble_out'], 0.4)), outFaint=ios_hex(spec['out_ctl'], 0x33),
        outAccent=ios_hex(spec['out_accent']),
        service=ios_hex(P['service']) if len(P['service']) == 4 else ios_hex(P['service'], 0x99),
        wallpaper=' '.join(c.lstrip('#').lower() for c in spec['wall4']) + ' motion',
        w0=ios_hex(spec['wall4'][0]), w3=ios_hex(spec['wall4'][2]),
    )
    tpl = open(os.path.join(HERE, 'ios_template.tgios-theme'), encoding='utf-8').read()
    path = os.path.join(OUT, f'Discord {spec["title"]}.tgios-theme')
    snapper = Snapper(spec)
    raw_lines = tpl.format(**V).splitlines()
    stack = []
    for i, l in enumerate(raw_lines):
        m = re.match(r'^(\s*)(\w+):\s*(\S*)$', l)
        if not m:
            continue
        stack = stack[:len(m.group(1)) // 2] + [m.group(2)]
        kpath, v = '.'.join(stack), m.group(3)
        if re.search(r'(^chart\.|defaultWallpaper|bgList|outgoing\.bubble\.with\w+\.(bg|gradientBg)$|passcode|'
                     r'serviceMessage|actionButtonsBg|shareButtonBg|stickerPlaceholder)', kpath):
            continue
        if re.fullmatch(r'[0-9a-f]{6}', v):
            raw_lines[i] = l[: l.rfind(v)] + '%02x%02x%02x' % snapper.snap(parse('#' + v)[0])
        elif re.fullmatch(r'[0-9a-f]{8}', v):
            raw_lines[i] = l[: l.rfind(v)] + v[:2] + '%02x%02x%02x' % snapper.snap(parse('#' + v[2:])[0])
    text, rep_ = fix_ios('\n'.join(raw_lines) + '\n', V['list'], [parse(c_)[0] for c_ in spec['wall4']], snapper)
    print(f'   ios {spec["title"]}: {len(rep_)} contrast repairs', rep_)
    open(path, 'w', encoding='utf-8').write(text)
    return path


# ---------------------------------------------------------------- main
summary = {}
for name, spec in THEMES.items():
    # Telegram points: c1 bottom-right, c2 lower-left, c3 top-left, c4 upper-right.
    # Raincloud (148.71deg): blue corners top-left/bottom-right, lavender band across the middle.
    # Dusk (180deg): purple at the top, periwinkle at the bottom.
    g = [mix(spec['overlay'], c, spec['wall_ff_op']) for c, _ in spec['stops']]
    c_a, c_b = g[0], g[1] if len(g) == 2 else g[1]
    if spec['dark']:
        c_a, c_b = parse(spec['wall_top'])[0], parse(spec['wall_bottom'])[0]
        spec['wall4'] = [hexc(c_b), hexc(mix(c_b, c_a, 0.75)), hexc(c_a), hexc(mix(c_b, c_a, 0.25))]
    else:
        spec['wall4'] = list(spec['wall_light'])
    BRAND = parse(spec['accent'])[0]
    BRAND_DARK = parse(spec['accent_dark'])[0]
    P = palette(spec)
    a = build_android(name, spec, P, None)
    d = build_desktop(name, spec, P, None)
    build_ios(spec, P)
    P['wall4'] = spec['wall4']; P['out_grad'] = spec['out_grad']; P['accent'] = spec['accent']
    for k in ('title_color', 'on_accent', 'out_accent', 'out_text2', 'saved_avatar', 'accent_dark', 'names', 'dark', 'tones', 'out_text', 'out_ctl', 'out_ctl_on'): P[k] = spec[k]
    P['bg_link'] = 'https://t.me/bg/' + '~'.join(c.lstrip('#').lower() for c in spec['wall4'])
    summary[name] = dict(android=a, desktop=d, P={k: (tdesk_hex(v) if isinstance(v, tuple) else v) for k, v in P.items()})
    print(spec['title'], a, d)
    for k, v in summary[name]['P'].items():
        print('   ', k, v)
import json
json.dump(summary, open(os.path.join(OUT, 'palette.json'), 'w'), indent=1, default=str)
