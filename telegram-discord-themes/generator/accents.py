import sys, colorsys
from PIL import Image, ImageDraw, ImageFont
F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', s)
def hx(s): s = s.lstrip('#'); return tuple(int(s[i:i+2], 16) for i in (0, 2, 4))
def lum(c):
    f = lambda x: (x / 255) / 12.92 if x / 255 <= 0.03928 else (((x / 255) + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])
def cr(a, b):
    la, lb = lum(a), lum(b); return (max(la, lb) + .05) / (min(la, lb) + .05)
def mix(a, b, t): return tuple(round(a[i] * t + b[i] * (1 - t)) for i in range(3))
def text_on(bg_list, acc, dark):
    # accent-hued text with >= 4.5:1 on the list surface
    h, l, s = colorsys.rgb_to_hls(*[x / 255 for x in acc])
    for _ in range(80):
        c = tuple(round(x * 255) for x in colorsys.hls_to_rgb(h, l, s))
        if cr(c, bg_list) >= 4.5: return c
        l = l + 0.01 if dark else l - 0.01
    return c
L = dict(name='浅色', list='#eaeef5', raised='#f6f8fc', text='#1e2128', muted='#4c5262', dark=False,
         cands=[('A 雾蓝（现在）', '#4f7fc4'), ('B 钢蓝（Discord 复古雨云原版主色）', '#3a7ca1'), ('C 晴空蓝', '#2f7bd9'),
                ('D 矢车菊蓝', '#4d74e6'), ('E 青石蓝', '#2f8aa6')])
D = dict(name='深色', list='#1c1a26', raised='#282636', text='#e6e7ee', muted='#a8aabd', dark=True,
         cands=[('A 雾紫（现在）', '#8b97e0'), ('B Discord 蓝紫', '#5865f2'), ('C 亮蓝紫', '#6f7cf5'),
                ('D 薰衣草紫', '#9d8cf0'), ('E 星空蓝', '#7aa2f7')])
cols = []
for T in (L, D):
    W, H = 760, 120 * len(T['cands']) + 50
    im = Image.new('RGB', (W, H), hx(T['list'])); d = ImageDraw.Draw(im)
    d.text((20, 12), f"{T['name']}候选", fill=hx(T['text']), font=F(22))
    for i, (nm, a) in enumerate(T['cands']):
        y = 50 + i * 120; acc = hx(a)
        on = (255, 255, 255) if cr((255, 255, 255), acc) >= 3 else hx('#14131c')
        txt = text_on(hx(T['list']), acc, T['dark'])
        d.text((20, y), nm + f'  {a}', fill=hx(T['text']), font=F(18))
        d.text((20, y + 30), '链接文字 discord.com', fill=txt, font=F(18))
        d.text((20, y + 58), '“正在输入…”  在线', fill=txt, font=F(16))
        d.rounded_rectangle((260, y + 34, 300, y + 60), 13, fill=acc); d.text((274, y + 36), '3', fill=on, font=F(18))
        d.ellipse((320, y + 26, 384, y + 90), fill=acc); d.line((340, y + 58, 364, y + 58), fill=on, width=4); d.line((352, y + 46, 352, y + 70), fill=on, width=4)
        d.rounded_rectangle((404, y + 44, 456, y + 70), 13, fill=acc); d.ellipse((430, y + 46, 452, y + 68), fill=(255, 255, 255))
        d.rounded_rectangle((476, y + 38, 600, y + 76), 19, fill=hx(T['raised']))
        d.rounded_rectangle((480, y + 42, 552, y + 72), 15, fill=mix(acc, hx(T['raised']), 0.18)); d.text((496, y + 45), '全部', fill=txt, font=F(17))
        d.rounded_rectangle((620, y + 40, 650, y + 70), 7, fill=acc); d.line((627, y + 55, 634, y + 62), fill=on, width=3); d.line((634, y + 62, 644, y + 47), fill=on, width=3)
        d.ellipse((670, y + 30, 726, y + 86), fill=acc); d.polygon([(688, y + 46), (712, y + 58), (688, y + 70)], fill=on)
    cols.append(im)
out = Image.new('RGB', (760 * 2 + 20, max(c.height for c in cols)), (128, 128, 128))
out.paste(cols[0], (0, 0)); out.paste(cols[1], (780, 0))
out.save(sys.argv[1]); print('ok')
