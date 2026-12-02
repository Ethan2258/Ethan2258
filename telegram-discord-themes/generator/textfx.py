"""Font fallback for the preview scripts: importing this makes ImageDraw.text draw characters the CJK font
lacks (check marks, chevrons, arrows, emoji) with DejaVu Sans or Noto Color Emoji instead of empty boxes.

Single-line text only, which is all the mock-ups draw. Coverage is detected by comparing a character's
bitmap with the font's missing-glyph box, so no extra Python packages are needed.
"""
import os
from PIL import Image, ImageDraw, ImageFont

SYMBOLS = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
EMOJI = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'
_orig_text = ImageDraw.ImageDraw.text
_cache, _fonts = {}, {}


def _bitmap(font, ch):
    m = font.getmask(ch)
    return m.size, bytes(m)


def _has(font, ch):
    key = (getattr(font, 'path', None), getattr(font, 'size', None), ch)
    if key not in _cache:
        box = _bitmap(font, '')            # a private-use code point: the font's missing-glyph box
        _cache[key] = ch.isspace() or _bitmap(font, ch) != box
    return _cache[key]


def _font(path, size):
    if (path, size) not in _fonts:
        _fonts[(path, size)] = ImageFont.truetype(path, size)
    return _fonts[(path, size)]


def _is_emoji(ch):
    return ord(ch) >= 0x1f000 or ch in '❤⭐'


def _runs(s, font):
    runs = []
    for ch in s:
        kind = 'base' if _has(font, ch) else ('emoji' if _is_emoji(ch) and os.path.exists(EMOJI) else 'sym')
        if runs and runs[-1][0] == kind:
            runs[-1][1] += ch
        else:
            runs.append([kind, ch])
    return runs


def _emoji_image(s, size):
    """Noto Color Emoji only renders at 109 px: draw there, then scale to the text size."""
    f = _font(EMOJI, 109)
    w = int(f.getlength(s)) + 4
    im = Image.new('RGBA', (w, 128), (0, 0, 0, 0))
    _orig_text(ImageDraw.Draw(im), (2, 0), s, font=f, embedded_color=True)
    im = im.crop(im.getbbox() or (0, 0, 1, 1))
    h = max(1, round(size * 0.95))
    return im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)


def text(self, xy, s, fill=None, font=None, anchor=None, *args, **kw):
    if font is None or not isinstance(s, str) or '\n' in s or not hasattr(font, 'path') \
            or all(_has(font, ch) for ch in s):
        return _orig_text(self, xy, s, fill, font, anchor, *args, **kw)
    size = font.size
    pieces = []                                   # (kind, text, font or image, width)
    for kind, run in _runs(s, font):
        if kind == 'emoji':
            im = _emoji_image(run, size)
            pieces.append((kind, run, im, im.width + 2))
        else:
            f = font if kind == 'base' else _font(SYMBOLS, round(size * 0.92))
            pieces.append((kind, run, f, f.getlength(run)))
    anchor = anchor or 'la'
    total = sum(p[3] for p in pieces)
    x = xy[0] - {'l': 0, 'm': total / 2, 'r': total}.get(anchor[0], 0)
    vert = anchor[1]
    asc, desc = font.getmetrics()
    top = xy[1] - {'a': 0, 't': 0, 'm': (asc + desc) / 2, 's': asc, 'b': asc + desc, 'd': asc + desc}.get(vert, 0)
    for kind, run, f, w in pieces:
        if kind == 'emoji':
            self._image.paste(f, (round(x), round(top + (asc + desc - f.height) / 2)), f)
        else:
            _orig_text(self, (x, xy[1]), run, fill, f, anchor='l' + vert, **kw)
        x += w


ImageDraw.ImageDraw.text = text
