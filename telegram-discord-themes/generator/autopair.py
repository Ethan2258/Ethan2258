"""Automatic foreground/background pairing + contrast checks for Telegram theme files."""
import re

def _lum(c):
    f = lambda x: (x / 255) / 12.92 if x / 255 <= 0.03928 else (((x / 255) + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])

def cr(a, b):
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)

def over(fg, bg):
    a = fg[3] / 255 if len(fg) > 3 else 1
    return tuple(fg[i] * a + bg[i] * (1 - a) for i in range(3))

def tokens(name):
    return re.findall(r'[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])|_', name)

SKIP = re.compile(r'(Shadow|Ripple|Border|Line(?!ar)|Separator|Divider|scrollBar|Scroll|Glow|Selector|Overlay|Gradient|Placeholder|Hint|Disabled|Inactive|Cursor|Selection|Highlight|Waveform|Seekbar|Progress|Shimmer|Stroke|Dot|Mask|Fade|voipgroup_|groupCall|call[A-Z]|calls_|mediaview|premium|Premium|statistic|wallet|code_|color_|chart|Chart|stories_|gift|Gift|avatar_|intro|passport|Image|Placeholder|Empty)')

def desktop_pairs(names):
    """Fg -> Bg by name: windowSubTextFg -> windowSubTextBg/windowSubBg/windowBg, keeping Over/Active/Selected suffix."""
    pairs = []
    for k in names:
        if 'Fg' not in k or SKIP.search(k):
            continue
        pre, post = k.split('Fg', 1)
        t = tokens(pre)
        found = None
        for n in range(len(t), 0, -1):
            base = ''.join(t[:n])
            for cand in (base + 'Bg' + post, base + 'Bg'):
                if cand in names and cand != k:
                    found = cand; break
            if found: break
        if found:
            pairs.append((k, found))
    return pairs

ANDROID_FG = re.compile(r'(Text|Icon|Check|Title|Name|Fg|Counter.*Text|Phone|Subtitle|Search)$')
def android_pairs(names):
    pairs = []
    for k in names:
        if SKIP.search(k) or not ANDROID_FG.search(k):
            continue
        t = tokens(k)
        found = None
        # strip trailing tokens: chats_unreadCounterText -> chats_unreadCounterBackground / chats_unreadCounter
        for n in range(len(t) - 1, 0, -1):
            base = ''.join(t[:n]).rstrip('_')
            for cand in (base + 'Background', base + 'Bg', base):
                if cand in names and cand != k and not ANDROID_FG.search(cand) and not SKIP.search(cand):
                    found = cand; break
            if found: break
        if not found:
            if k.startswith('chat_in'): found = 'chat_inBubble'
            elif k.startswith('chat_out'): found = 'chat_outBubble'
            elif k.startswith('dialog'): found = 'dialogBackground'
            elif k.startswith('actionBarDefault'): found = 'actionBarDefault'
            elif k.startswith(('windowBackgroundWhite', 'chats_', 'profile_', 'contacts_', 'groupcreate_')): found = 'windowBackgroundWhite'
        if found and found in names:
            pairs.append((k, found))
    return pairs
