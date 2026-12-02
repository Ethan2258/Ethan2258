"""Validate the generated theme files against Telegram's own key lists and the theme's design rules.

    python check.py [theme_dir]        (default: the folder above this one, where the released files live)

Checks, per theme and platform:
  - keys: every key is one Telegram knows; nothing Telegram would fill with a stock default is missing
  - format: every line parses the way Telegram's loaders parse it
  - contrast: body text >= 4.5:1, secondary text and icons >= 3:1 on the surface they are drawn on
  - stock colours: no Telegram sky-blue / green left over (statistics charts excepted)
Exits with status 1 if anything fails.
"""
import colorsys, os, re, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'src')
DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(HERE)
THEMES = ('Retro Raincloud', 'Dusk')
errors = []


def fail(msg):
    errors.append(msg)
    print('  FAIL', msg)


# ------------------------------------------------------------------------------------------ colour maths
def lum(c):
    f = lambda x: (x / 255) / 12.92 if x / 255 <= 0.03928 else (((x / 255) + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])


def cr(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def over(fg, bg):
    a = fg[3] / 255 if len(fg) > 3 else 1
    return tuple(fg[i] * a + bg[i] * (1 - a) for i in range(3))


def stock(rgb):
    """Telegram's vivid sky-blue / green family."""
    h, l, s = colorsys.rgb_to_hls(*[x / 255 for x in rgb[:3]])
    h *= 360
    return s > 0.5 and 0.3 < l < 0.85 and (185 <= h <= 215 or 95 <= h <= 175)


# ------------------------------------------------------------------------------------------ Telegram sources
def android_known():
    tc = open(os.path.join(SRC, 'ThemeColors.java')).read()
    names = dict(re.findall(r'colorKeysMap\.put\((key_\w+),\s*"(\w+)"\)', tc))
    with_default = {names[k] for k in re.findall(r'defaultColors\[(key_\w+)\]', tc) if k in names}
    return set(names.values()), with_default


def desktop_palette():
    pal = {}
    for line in open(os.path.join(SRC, 'colors.palette'), encoding='utf-8'):
        m = re.match(r'^(\w+):\s*([#\w]+)(?:\s*\|\s*(\w+))?;', line)
        if m:
            pal[m.group(1)] = m.group(2)
    return pal


# keys Telegram reads as numbers / leaves unset on purpose, or whose stock value suits every theme
ANDROID_OPTIONAL = re.compile(r'^(wallpaperFileOffset|chat_wallpaper_gradient_rotation|statisticChart\w*|premium\w*)$')
ANDROID_PAIRS = [   # (foreground, background, minimum ratio)
    ('chats_name', 'windowBackgroundWhite', 4.5), ('chats_message', 'windowBackgroundWhite', 4.5),
    ('chats_nameMessage', 'windowBackgroundWhite', 4.5), ('chats_date', 'windowBackgroundWhite', 3),
    ('telegram_color_text', 'windowBackgroundWhite', 3), ('actionBarDefaultTitle', 'actionBarDefault', 4.5),
    ('actionBarDefaultIcon', 'actionBarDefault', 3), ('windowBackgroundWhiteBlackText', 'windowBackgroundWhite', 4.5),
    ('windowBackgroundWhiteGrayText', 'windowBackgroundWhite', 4.5), ('windowBackgroundWhiteBlueHeader', 'windowBackgroundWhite', 3),
    ('windowBackgroundWhiteLinkText', 'windowBackgroundWhite', 4.5), ('key_graySectionText', 'graySection', 3),
    ('chats_unreadCounterText', 'chats_unreadCounter', 3), ('chats_unreadCounterText', 'chats_unreadCounterMuted', 3),
    ('chats_actionIcon', 'chats_actionBackground', 3),
    ('chat_messageTextIn', 'chat_inBubble', 4.5), ('chat_inTimeText', 'chat_inBubble', 3), ('chat_messageLinkIn', 'chat_inBubble', 4.5),
    ('chat_inFileNameText', 'chat_inBubble', 4.5), ('chat_inInstant', 'chat_inBubble', 3),
    ('chat_messageTextOut', '@out', 4.5), ('chat_outTimeText', '@out', 3), ('chat_messageLinkOut', '@out', 4.5),
    ('chat_outFileNameText', '@out', 4.5), ('chat_outReplyNameText', '@out', 4.5),
    ('chat_messagePanelText', 'chat_messagePanelBackground', 4.5), ('chat_messagePanelHint', 'chat_messagePanelBackground', 3),
    ('glass_tabSelectedText', 'glass_targetMainTabs', 3), ('glass_tabUnselected', 'glass_targetMainTabs', 3),
    ('dialogTextBlack', 'dialogBackground', 4.5), ('dialogTextGray', 'dialogBackground', 4.5), ('dialogTextBlue', 'dialogBackground', 3),
    ('text_RedRegular', 'windowBackgroundWhite', 3), ('dialogRoundCheckBoxCheck', 'dialogRoundCheckBox', 3),
    ('chat_outMediaIcon', 'chat_outLoader', 3), ('chat_serviceText', '@service', 3),
] + [(f'avatar_nameInMessage{c}', bg, 4.5) for c in ('Red', 'Orange', 'Violet', 'Green', 'Cyan', 'Blue', 'Pink')
     for bg in ('chat_inBubble', 'windowBackgroundWhite')]
# text and icons drawn on dark translucent scrims over photos/video must stay light whatever the theme
ANDROID_ON_MEDIA = ('chat_mediaTimeText', 'chat_mediaInfoText', 'chat_mediaLoaderPhotoIcon', 'chat_mediaProgress',
                    'chat_mediaViews', 'chat_mediaSentCheck')
DESKTOP_ON_MEDIA = ('msgDateImgFg', 'radialFg', 'historyForwardChooseFg')
OUT_BUBBLE = ('chat_outBubble', 'chat_outBubbleGradient', 'chat_outBubbleGradient2', 'chat_outBubbleGradient3')
WALL = ('chat_wallpaper', 'chat_wallpaper_gradient_to', 'key_chat_wallpaper_gradient_to2', 'key_chat_wallpaper_gradient_to3')


def check_android(name):
    path = os.path.join(DIR, f'Discord {name}.attheme')
    known, with_default = android_known()
    d, seen = {}, []
    for i, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.rstrip('\n')
        m = re.fullmatch(r'(\w+)=(#[0-9a-f]{8}|-?\d+)', line)
        if not m:
            fail(f'android {name}:{i}: unparsable line {line!r}')
            continue
        k, v = m.groups()
        seen.append(k)
        if v.startswith('#'):
            x = int(v[1:], 16)
            d[k] = ((x >> 16) & 255, (x >> 8) & 255, x & 255, x >> 24)
    if len(seen) != len(set(seen)):
        fail(f'android {name}: duplicate keys')
    unknown = sorted(set(seen) - known)
    missing = sorted(k for k in with_default - set(seen) if not ANDROID_OPTIONAL.match(k))
    if unknown:
        fail(f'android {name}: keys Telegram does not know: {unknown}')
    if missing:
        fail(f'android {name}: keys left on Telegram defaults: {missing}')
    if d.get('chat_outBubbleGradientAnimated') is None and 'chat_outBubbleGradientAnimated' not in seen:
        fail(f'android {name}: outgoing bubble gradient is not animated')
    base = d['windowBackgroundWhite'][:3]
    bad = []
    for f, b, need in ANDROID_PAIRS:
        if b == '@out':
            bgs = [over(d[k], base) for k in OUT_BUBBLE]
        elif b == '@service':
            bgs = [over(d['chat_serviceBackground'], d[w][:3]) for w in WALL]
        else:
            bgs = [over(d[b], base)] if b in d else []
        if f not in d or not bgs:
            bad.append(f'{f} / {b} missing')
            continue
        r = min(cr(over(d[f], bg), bg) for bg in bgs)
        if r < need:
            bad.append(f'{f} on {b} {r:.2f} < {need}')
    if bad:
        fail(f'android {name}: low contrast: {bad}')
    dim = [k for k in ANDROID_ON_MEDIA if lum(d[k]) < 0.7]
    if dim:
        fail(f'android {name}: text on media scrims is not light: {dim}')
    hits = [k for k, c in d.items() if c[3] > 0x30 and stock(c) and not k.startswith(('statisticChart', 'calls_', 'avatar_'))]
    if hits:
        fail(f'android {name}: stock Telegram colours left: {hits}')
    print(f'  android {name}: {len(seen)} keys, {len(ANDROID_PAIRS)} contrast pairs checked')


DESKTOP_PAIRS = [
    ('windowFg', 'windowBg', 4.5), ('windowSubTextFg', 'windowBg', 4.5), ('windowBoldFg', 'windowBg', 4.5),
    ('windowActiveTextFg', 'windowBg', 3), ('dialogsNameFg', 'dialogsBg', 4.5), ('dialogsTextFg', 'dialogsBg', 4.5),
    ('dialogsDateFg', 'dialogsBg', 3), ('dialogsUnreadFg', 'dialogsUnreadBg', 3), ('dialogsUnreadFg', 'dialogsUnreadBgMuted', 3),
    ('dialogsNameFgActive', 'dialogsBgActive', 4.5), ('dialogsTextFgActive', 'dialogsBgActive', 4.5),
    ('historyTextInFg', 'msgInBg', 4.5), ('historyTextOutFg', 'msgOutBg', 4.5), ('msgInDateFg', 'msgInBg', 3),
    ('msgOutDateFg', 'msgOutBg', 3), ('activeButtonFg', 'activeButtonBg', 3), ('historyComposeAreaFgService', 'historyComposeAreaBg', 3),
    ('sideBarTextFg', 'sideBarBg', 3), ('boxTextFg', 'boxBg', 4.5), ('lightButtonFg', 'boxBg', 3),
    ('historyLinkInFg', 'msgInBg', 4.5), ('historyLinkOutFg', 'msgOutBg', 4.5), ('msgServiceFg', 'msgServiceBg', 3),
    ('searchedTextMatchFg', 'searchedTextMatchBg', 4.5),
]


def check_desktop(name):
    path = os.path.join(DIR, f'Discord {name}.tdesktop-theme')
    pal = desktop_palette()
    z = zipfile.ZipFile(path)
    if sorted(z.namelist()) != ['background.jpg', 'colors.tdesktop-theme']:
        fail(f'desktop {name}: unexpected archive contents {z.namelist()}')
    raw, keys = {}, []
    for i, line in enumerate(z.read('colors.tdesktop-theme').decode('utf-8').splitlines(), 1):
        if not line or line.startswith('//'):
            continue
        m = re.fullmatch(r'(\w+): (#[0-9a-f]{6}(?:[0-9a-f]{2})?|\w+);', line)
        if not m:
            fail(f'desktop {name}:{i}: unparsable line {line!r}')
            continue
        keys.append(m.group(1)); raw[m.group(1)] = m.group(2)
    if len(keys) != len(set(keys)):
        fail(f'desktop {name}: duplicate keys')
    unknown = sorted(set(keys) - set(pal))
    if unknown:
        fail(f'desktop {name}: keys Telegram does not know: {unknown}')
    dangling = sorted(k for k, v in raw.items() if not v.startswith('#') and v not in pal)
    if dangling:
        fail(f'desktop {name}: references to unknown keys: {dangling}')

    def get(k, depth=0):
        v = raw.get(k, pal.get(k))
        if not v.startswith('#'):
            return get(v, depth + 1)
        v = v[1:]
        return (int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16), int(v[6:8], 16) if len(v) == 8 else 255)
    base = get('windowBg')[:3]
    bad = []
    for f, b, need in DESKTOP_PAIRS:
        bg = over(get(b), base)
        r = cr(over(get(f), bg), bg)
        if r < need:
            bad.append(f'{f} on {b} {r:.2f} < {need}')
    if bad:
        fail(f'desktop {name}: low contrast: {bad}')
    dim = [k for k in DESKTOP_ON_MEDIA if lum(get(k)) < 0.7]
    if dim:
        fail(f'desktop {name}: text on media scrims is not light: {dim}')
    hits = [k for k in pal if get(k)[3] > 0x30 and stock(get(k))      # keys the file omits fall back to stock
            and not k.startswith(('statisticsChart', 'mediaview', 'call', 'groupCall', 'historyPeer', 'settingsIconBg'))]
    if hits:
        fail(f'desktop {name}: stock Telegram colours left: {hits}')
    print(f'  desktop {name}: {len(keys)} keys, {len(DESKTOP_PAIRS)} contrast pairs checked')


# ------------------------------------------------------------------------------------------ iOS
def ios_leaves(text):
    out, stack = {}, []
    for i, line in enumerate(text.splitlines(), 1):
        m = re.fullmatch(r'( *)(\w+):(?: (.*))?', line)
        if not m:
            fail(f'unparsable iOS line {i}: {line!r}')
            continue
        depth, rem = divmod(len(m.group(1)), 2)
        if rem or depth > len(stack):
            fail(f'bad iOS indentation at line {i}: {line!r}')
            continue
        stack = stack[:depth] + [m.group(2)]
        if m.group(3) is not None:
            out['.'.join(stack)] = m.group(3).strip()
    return out


def ios_rgba(v):
    if v == 'clear':
        return (0, 0, 0, 0)
    if re.fullmatch(r'[0-9a-f]{8}', v):
        return (int(v[2:4], 16), int(v[4:6], 16), int(v[6:8], 16), int(v[0:2], 16))
    if re.fullmatch(r'[0-9a-f]{6}', v):
        return (int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16), 255)
    return None


IOS_TEXT = {'name', 'basedOn', 'dark', 'statusBar', 'keyboard', 'defaultWallpaper', 'animateMessageColors', 'bgType'}
IOS_PAIRS = [
    ('chatList.title', 'chatList.bg', 4.5), ('chatList.messageText', 'chatList.bg', 4.5), ('chatList.dateText', 'chatList.bg', 3),
    ('chatList.unreadBadgeActiveText', 'chatList.unreadBadgeActiveBg', 3),
    ('chatList.unreadBadgeInactiveText', 'chatList.unreadBadgeInactiveBg', 3),
    ('root.navBar.primaryText', 'root.navBar.opaqueBackground', 4.5), ('root.navBar.accentText', 'root.navBar.opaqueBackground', 3),
    ('root.tabBar.selectedText', 'root.tabBar.background', 3), ('root.tabBar.text', 'root.tabBar.background', 3),
    ('list.primaryText', 'list.itemBlocksBg', 4.5), ('list.secondaryText', 'list.itemBlocksBg', 4.5), ('list.accent', 'list.itemBlocksBg', 3),
    ('chat.message.incoming.primaryText', 'chat.message.incoming.bubble.withWp.bg', 4.5),
    ('chat.message.incoming.secondaryText', 'chat.message.incoming.bubble.withWp.bg', 3),
    ('chat.message.outgoing.primaryText', '@out', 4.5), ('chat.message.outgoing.secondaryText', '@out', 3),
    ('chat.message.outgoing.fileTitle', '@out', 4.5),
    ('chat.inputPanel.inputText_v2', 'chat.inputPanel.inputBg', 4.5), ('chat.inputPanel.inputPlaceholder_v2', 'chat.inputPanel.inputBg', 3),
    ('chat.inputPanel.actionControlFg', 'chat.inputPanel.actionControlBg', 3),
    ('actionSheet.standardActionText', 'actionSheet.opaqueItemBg', 3), ('root.searchBar.inputText', 'root.searchBar.inputFill', 4.5),
]


def check_ios(name):
    path = os.path.join(DIR, f'Discord {name}.tgios-theme')
    text = open(path, encoding='utf-8').read()
    tpl = ios_leaves(open(os.path.join(HERE, 'ios_template.tgios-theme'), encoding='utf-8').read())
    leaves = ios_leaves(text)
    if set(leaves) != set(tpl):
        fail(f'iOS {name}: key tree differs from the template: {sorted(set(leaves) ^ set(tpl))[:20]}')
    for k, v in leaves.items():
        leaf = k.rpartition('.')[2]
        if leaf in IOS_TEXT or k.startswith(('passcode', 'chart')) and ios_rgba(v) is None:
            continue
        if ios_rgba(v) is None:
            fail(f'iOS {name}: {k}: {v!r} is not a colour')
    base = ios_rgba(leaves['list.itemBlocksBg'])[:3]
    outs = [k for k in leaves if re.fullmatch(r'chat\.message\.outgoing\.bubble\.withWp\.bgList\.\d', k)] \
        or ['chat.message.outgoing.bubble.withWp.bg']
    bad = []
    for f, b, need in IOS_PAIRS:
        if f not in leaves or (b != '@out' and b not in leaves):
            bad.append(f'{f} / {b} missing')
            continue
        bgs = [over(ios_rgba(leaves[k]), base) for k in (outs if b == '@out' else [b])]
        r = min(cr(over(ios_rgba(leaves[f]), bg), bg) for bg in bgs)
        if r < need:
            bad.append(f'{f} on {b} {r:.2f} < {need}')
    if bad:
        fail(f'iOS {name}: low contrast: {bad}')
    hits = [k for k, v in leaves.items() if ios_rgba(v) and ios_rgba(v)[3] > 0x30 and stock(ios_rgba(v))
            and not k.startswith('chart')]
    if hits:
        fail(f'iOS {name}: stock Telegram colours left: {hits}')
    print(f'  iOS {name}: {len(leaves)} values')


for n in THEMES:
    print(f'== {n}')
    check_android(n)
    check_desktop(n)
    check_ios(n)
print('OK' if not errors else f'{len(errors)} problem(s)')
sys.exit(1 if errors else 0)
