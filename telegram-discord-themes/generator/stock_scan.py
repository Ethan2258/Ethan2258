"""Find colours that still look like Telegram's stock palette (vivid sky-blue / green / cyan) in the outputs."""
import colorsys, os, re, sys, zipfile
OUT = sys.argv[1]
def vivid(r, g, b):
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    h *= 360
    return (s > float(os.environ.get("S", "0.5")) and 0.3 < l < 0.85 and (os.environ.get("ALL") or 185 <= h <= 215 or 95 <= h <= 175)), round(h), round(s, 2), round(l, 2)
for n in ('Retro Raincloud', 'Dusk'):
    hits = []
    for l in open(os.path.join(OUT, f'Discord {n}.attheme')):
        k, v = l.strip().split('=')
        if v.startswith('#') and len(v) == 9:
            x = int(v[1:], 16); a = x >> 24
            ok, *info = vivid((x >> 16) & 255, (x >> 8) & 255, x & 255)
            if ok and a > 0x30: hits.append((k, v, *info))
    print(f'== android {n}: {len(hits)}'); [print('  ', *h) for h in hits]
    txt = zipfile.ZipFile(os.path.join(OUT, f'Discord {n}.tdesktop-theme')).read('colors.tdesktop-theme').decode()
    hits = []
    for k, v in re.findall(r'^(\w+): #([0-9a-fA-F]{6,8});', txt, re.M):
        ok, *info = vivid(int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16))
        a = int(v[6:8], 16) if len(v) == 8 else 255
        if ok and a > 0x30: hits.append((k, v, *info))
    print(f'== desktop {n}: {len(hits)}'); [print('  ', *h) for h in hits]
    hits = []
    for i, l in enumerate(open(os.path.join(OUT, f'Discord {n}.tgios-theme'))):
        m = re.match(r'^(\s*)(\w+): ([0-9a-fA-F]{6,8})\s*$', l)
        if m:
            v = m.group(3); ok, *info = vivid(int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16))
            if ok: hits.append((i + 1, m.group(2), v, *info))
    print(f'== ios {n}: {len(hits)}'); [print('  ', *h) for h in hits]
