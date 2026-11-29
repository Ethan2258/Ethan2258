"""Design tokens: tinted neutral ramp, accent ramp and semantic colours per theme, plus snapping.

Every generated colour is snapped to the nearest token (CIELAB distance) so the theme uses a small,
deliberate palette instead of ~170 near-duplicates inherited from Telegram's defaults.
"""
import colorsys, math, re


def _lin(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lab(rgb):
    r, g, b = (_lin(x) for x in rgb[:3])
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = f(x), f(y), f(z)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def de(a, b):
    la, lb = lab(a), lab(b)
    return math.sqrt(sum((p - q) ** 2 for p, q in zip(la, lb)))


def hx(s):
    s = s.lstrip('#')
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def hls_rgb(h, l, s):
    return tuple(round(x * 255) for x in colorsys.hls_to_rgb(h / 360, l, s))


NEUTRAL = {
    False: ['#ffffff', '#fbfcfe', '#f6f8fc', '#f1f4f9', '#eaeef5', '#e3e8f1', '#dde2ec', '#d5dbe7', '#c5ccda',
            '#a8b0c1', '#8a93a6', '#6e7689', '#5b6273', '#4c5262', '#3a3f4b', '#2a2e37', '#1e2128', '#07080a', '#000000'],
    True: ['#000000', '#0f0e15', '#15141d', '#1c1a26', '#211f2c', '#24222f', '#282636', '#2c2a3a', '#353347',
           '#4a4860', '#5f5d78', '#77758e', '#8d8fa5', '#a8aabd', '#c4c6d4', '#e6e7ee', '#f7f8fb', '#ffffff'],
}


def accent_ramp(spec):
    """Accent hue at fixed lightness steps, saturation easing off at the extremes, plus the spec's anchors."""
    a = hx(spec['accent'])
    h, l, s = colorsys.rgb_to_hls(*[x / 255 for x in a])
    steps = [0.97, 0.94, 0.89, 0.82, 0.74, 0.66, 0.58, 0.50, 0.42, 0.34, 0.26, 0.18, 0.12]
    def sat(L):
        k = 0.55 + 0.45 * (1 - abs(L - 0.55) / 0.45)
        if L < l:                       # below the accent: calmer, so deep shades don't turn electric blue
            k *= 0.55 + 0.45 * (L / l)
            if spec['dark']:
                k *= 0.62                # dark UI: deep accent shades sit on dusk surfaces, keep them muted
        return s * k
    generated = [hls_rgb(h * 360, L, sat(L)) for L in steps]
    anchors = [hx(x) for x in (spec['accent'], spec['accent_dark'], spec['text']['brand'], spec['title_color'],
                               spec['text']['link'], spec['out_accent'], spec['saved_avatar'][0], spec['saved_avatar'][1],
                               spec['selection'])]
    ramp = []
    ramp = list(dict.fromkeys(anchors))   # anchors are deliberate design choices: always kept
    for c in generated:                   # generated steps fill the gaps; drop near-duplicates and greys
        if all(de(c, x) >= 7 for x in ramp) and all(de(c, n) >= 5 for n in (hx(v) for v in NEUTRAL[spec['dark']])):
            ramp.append(c)
    return ramp


def _family(c, dark):
    bg = (255, 255, 255) if not dark else (28, 26, 38)
    return [c, tuple(round(c[i] * 0.16 + bg[i] * 0.84) for i in range(3)),       # tinted background
            tuple(round(c[i] * 0.78) for i in range(3)),                          # pressed / darker
            tuple(round(c[i] * 0.55 + 255 * 0.45) for i in range(3))]             # light (text on dark)


def semantic(spec):
    T = spec['text']; dk = spec['dark']
    fam = {'red': _family(hx(T['danger']), dk), 'green': _family(hx(T['online']), dk),
           'orange': _family(hx('#e3a23b' if not dk else '#f0b85c'), dk)}
    extra = [hx(x) for x in list(spec['tones'].values()) + list(spec['names'].values())]
    return fam, extra


def hue_family(rgb):
    h, l, s = colorsys.rgb_to_hls(*[x / 255 for x in rgb])
    h *= 360
    if h >= 340 or h < 16: return 'red'
    if 20 <= h < 52: return 'orange'
    if 80 <= h < 165: return 'green'
    return None


class Snapper:
    def __init__(self, spec):
        self.dark = spec['dark']
        self.neutral = [hx(x) for x in NEUTRAL[self.dark]]
        self.accent = accent_ramp(spec)
        self.fam, self.extra = semantic(spec)
        self.sem = [c for v in self.fam.values() for c in v] + self.extra
        self.ah = colorsys.rgb_to_hls(*[x / 255 for x in hx(spec['accent'])])[0] * 360
        self.cache = {}

    def family(self, rgb):
        L, A, B = lab(rgb)
        chroma = math.hypot(A, B)
        if chroma < 6 or L < 4 or L > 98.5:
            return self.neutral
        h = colorsys.rgb_to_hls(*[x / 255 for x in rgb])[0] * 360
        d = min(abs(h - self.ah), 360 - abs(h - self.ah))
        if d <= 32:
            return self.neutral + self.accent      # tinted greys and accent shades compete; nearest wins
        return None

    def snap(self, rgb):
        rgb = tuple(int(round(x)) for x in rgb[:3])
        if rgb in self.cache:
            return self.cache[rgb]
        fam = self.family(rgb)
        if fam is None:
            hf = hue_family(rgb)
            if hf and math.hypot(*lab(rgb)[1:]) > 12:     # every red/green/orange joins its semantic family
                res = min(self.fam[hf], key=lambda c: de(c, rgb))
            else:
                best = min(self.extra, key=lambda c: de(c, rgb))
                res = best if de(best, rgb) < 22 else rgb  # leave genuinely distinct hues alone
        else:
            res = min(fam, key=lambda c: de(c, rgb))
        self.cache[rgb] = res
        return res

    def candidates(self, rgb):
        """All tokens of the colour's family, nearest first (used by the contrast repair)."""
        fam = self.family(rgb) or self.sem
        return sorted(fam, key=lambda c: de(c, rgb))


# keys whose colours must not be snapped (identity colours, dedicated dark UIs, gradients, charts)
PROTECT = re.compile(
    r'^(avatar_|code_|statistic|premium|voipgroup_|color_|gift|stories_circle_live|stories_circle_closeFriends|calls_|'
    r'wallet_|key_chat_wallpaper|chat_wallpaper|chat_outBubble$|chat_outBubbleGradient\d?$|chat_outBubbleGradientAnimated|'
    r'historyPeer|settingsIconBg|mediaview|call[A-Z]|groupCall|credits|premiumButton|premiumIcon|statisticsChart|'
    r'youtube|stickerPan|walletTitle|walletTop|walletBalance|photoEditor|songCover|outdat|paymentsTip|currency|rank|'
    r'msgFile\dBg\w*|passport|returnToCall|chat_serviceBackground|msgServiceBg|historyComposeAreaBg_never|chat_attach\w*Background$|chat_attachContactText)')
