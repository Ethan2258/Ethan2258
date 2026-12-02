"""Automatic contrast repair for generated Telegram themes (Android, Desktop, iOS).

Every foreground colour (text / icon) is paired with the background it is drawn on: by naming rules
(autopair.py), corrected by an explicit table where Telegram's names mislead, then any pair under
the target ratio gets its foreground moved in lightness (hue kept) until it passes.
"""
import colorsys, re
from autopair import android_pairs, desktop_pairs, cr, over, _lum

TARGET = 3.0          # icons, secondary text, labels on coloured buttons
TARGET_MAIN = 4.5     # body text


def scrim(bg):
    """A dark translucent layer drawn over photos and video (date pills, progress rings, pickers). What shows
    through is the media, not the window, so its text stays white as Telegram designs it: skip the check."""
    return len(bg) > 3 and bg[3] < 0xc0 and _lum(bg[:3]) < 0.05


def fix_color(fg, bgs, ratio, snapper=None):
    """Nearest colour that reaches `ratio` against every background: a design token if one fits,
    otherwise the same hue moved in lightness (both directions tried)."""
    fg = tuple(fg[:3])
    if all(cr(fg, b) >= ratio for b in bgs):
        return None
    if snapper is not None:
        for c in snapper.candidates(fg)[:12]:
            if all(cr(c, b) >= ratio for b in bgs):
                return tuple(c)
    h, l, s = colorsys.rgb_to_hls(*[x / 255 for x in fg])
    best, best_score = None, -1
    for step in (-0.01, 0.01):
        ll = l
        for _ in range(101):
            ll = min(1.0, max(0.0, ll + step))
            c = tuple(round(x * 255) for x in colorsys.hls_to_rgb(h, ll, s))
            score = min(cr(c, b) for b in bgs)
            if score >= ratio:
                d = abs(ll - l)
                if best is None or d < best[1]:
                    best = (c, d)
                break
            if score > best_score:
                best_score, fallback = score, c
            if ll in (0.0, 1.0):
                break
    return best[0] if best else fallback


# ------------------------------------------------------------------------------------------ Android
A_EXPLICIT = {
    'chat_inMediaIcon': ['chat_inLoader'], 'chat_inMediaIconSelected': ['chat_inLoaderSelected'],
    'chat_outMediaIcon': ['chat_outLoader'], 'chat_outMediaIconSelected': ['chat_outLoaderSelected'],
    'chat_inContactIcon': ['chat_inContactBackground'], 'chat_outContactIcon': ['chat_outContactBackground'],
    'dialogRoundCheckBoxCheck': ['dialogRoundCheckBox'], 'dialogFloatingIcon': ['dialogFloatingButton'],
    'chats_mentionIcon': ['chats_unreadCounter'],
    'chats_unreadCounterText': ['chats_unreadCounter', 'chats_unreadCounterMuted'],
    'location_sendLiveLocationText': ['windowBackgroundWhite'], 'location_sendLocationText': ['windowBackgroundWhite'],
    'actionBarDefaultSubmenuItemIcon': ['actionBarDefaultSubmenuBackground'],
    'actionBarDefaultSubmenuItem': ['actionBarDefaultSubmenuBackground'],
    'chat_inContactNameText': ['chat_inBubble'], 'chat_outContactNameText': ['chat_outBubble'],
    'chat_inContactPhoneText': ['chat_inBubble'], 'chat_inContactPhoneSelectedText': ['chat_inBubbleSelected'],
    'chat_outContactPhoneText': ['chat_outBubble'], 'chat_outContactPhoneSelectedText': ['chat_outBubbleSelected'],
    'chat_inReactionButtonText': ['chat_inBubble'], 'chat_outReactionButtonText': ['chat_outBubble'],
    'chat_inReactionButtonTextSelected': ['chat_inReactionButtonBackground'],
    'chat_outReactionButtonTextSelected': ['chat_outReactionButtonBackground'],
    'glass_tabSelectedText': ['glass_targetMainTabs'], 'glass_tabUnselected': ['glass_targetMainTabs'],
    'glass_defaultIcon': ['glass_targetMainTabs'], 'glass_defaultText': ['glass_targetMainTabs'],
    'chat_inFileInfoText': ['chat_inBubble'], 'chat_inFileInfoSelectedText': ['chat_inBubbleSelected'],
    'chat_outFileInfoText': ['chat_outBubble'], 'chat_outFileInfoSelectedText': ['chat_outBubbleSelected'],
    'chat_inFileNameText': ['chat_inBubble'], 'chat_outFileNameText': ['chat_outBubble'],
    'chats_actionIcon': ['chats_actionBackground'], 'profile_actionIcon': ['profile_actionBackground'],
    'undo_cancelColor': ['undo_background'], 'undo_infoColor': ['undo_background'],
    'chat_serviceText': ['chat_serviceBackground'], 'chat_serviceLink': ['chat_serviceBackground'],
    'chat_botButtonText': ['chat_serviceBackground'],
    'returnToCallText': ['returnToCallBackground'], 'chats_archiveText': ['chats_archiveBackground'],
    'chats_archiveIcon': ['chats_archiveBackground'], 'contacts_inviteText': ['contacts_inviteBackground'],
    'featuredStickers_buttonText': ['featuredStickers_addButton'],
    'chat_botKeyboardButtonText': ['chat_botKeyboardButtonBackground'],
    'chat_status': ['actionBarDefault'], 'code_keyword': ['chat_inBubble'], 'code_string': ['chat_inBubble'],
    'code_number': ['chat_inBubble'], 'code_function': ['chat_inBubble'], 'code_constant': ['chat_inBubble'],
    'chat_attachIcon': ['chat_attachGalleryBackground', 'chat_attachFileBackground', 'chat_attachLocationBackground',
                        'chat_attachContactBackground', 'chat_attachPollBackground', 'chat_attachAudioBackground'],
}
A_SKIP = {'chat_attachContactText'}
A_MAIN = {'chat_messageTextIn', 'chat_messageTextOut', 'chats_name', 'windowBackgroundWhiteBlackText',
          'dialogTextBlack', 'chat_messagePanelText', 'actionBarDefaultTitle', 'chats_message', 'chats_nameMessage',
          'windowBackgroundWhiteGrayText', 'chats_message_threeLines', 'chat_messageLinkIn', 'chat_messageLinkOut',
          'chat_inFileNameText', 'chat_outFileNameText', 'chat_inReplyNameText', 'chat_outReplyNameText',
          'chat_inReplyMessageText', 'chat_outReplyMessageText', 'chat_inForwardedNameText', 'chat_outForwardedNameText'}
OUT_BUBBLE = ['chat_outBubble', 'chat_outBubbleGradient', 'chat_outBubbleGradient2', 'chat_outBubbleGradient3']


def fix_android(colors, snapper=None):
    """colors: key -> (r, g, b, a). Returns {key: (r, g, b, 255)} of repaired foregrounds."""
    names = set(colors)
    pairs = {}
    for f, b in android_pairs(names):
        pairs.setdefault(f, [b])
    for f, bs in A_EXPLICIT.items():
        if bs:
            pairs[f] = bs
    base = colors['windowBackgroundWhite'][:3]
    fixed = {}
    for f, bs in pairs.items():
        if f in A_SKIP or f not in colors:
            continue
        if any(b in colors and scrim(colors[b]) for b in bs):
            continue
        bgs = []
        for b in bs:
            for bb in (OUT_BUBBLE if b == 'chat_outBubble' else [b]):
                if bb in colors:
                    bgs.append(over(colors[bb], base))
        if not bgs:
            continue
        fg = colors[f]
        comp = [over(fg, b) for b in bgs]
        ratio = TARGET_MAIN if f in A_MAIN else TARGET
        if all(cr(c, b) >= ratio for c, b in zip(comp, bgs)):
            continue
        new = fix_color(comp[0], bgs, ratio, snapper)
        if new:
            fixed[f] = new + (255,)
    return fixed


# ------------------------------------------------------------------------------------------ Desktop
D_SKIP = {'trayCounterFgMacInvert', 'outlineButtonOutlineFg', 'dialogsOnlineBadgeFgActive', 'dialogsOnlineBadgeFg',
          'windowFgActive'}   # a fallback many keys reference on dark scrims; buttons set their own text
D_EXPLICIT = {'dialogsTextFgActive': ['dialogsBgActive'], 'dialogsNameFgActive': ['dialogsBgActive'],
              'activeButtonSecondaryFg': ['activeButtonBg'], 'activeButtonSecondaryFgOver': ['activeButtonBgOver'],
              'dialogsUnreadFg': ['dialogsUnreadBg', 'dialogsUnreadBgMuted']}
D_MAIN = {'windowFg', 'windowBoldFg', 'dialogsNameFg', 'historyTextInFg', 'historyTextOutFg', 'boxTextFg',
          'dialogsTextFg', 'dialogsTextFgActive', 'dialogsNameFgActive', 'windowSubTextFg',
          'historyLinkInFg', 'historyLinkOutFg', 'msgInServiceFg', 'msgOutServiceFg'}


def fix_desktop(get, names, snapper=None):
    """get(key) -> (r, g, b, a) resolving references. Returns {key: (r, g, b)} repaired."""
    pairs = {f: [b] for f, b in desktop_pairs(names)}
    pairs.update(D_EXPLICIT)
    base = get('windowBg')[:3]
    fixed = {}
    for f, bs in pairs.items():
        if f in D_SKIP:
            continue
        fv = get(f)
        if any(get(b) and scrim(get(b)) for b in bs):
            continue
        bgs = [over(get(b), base) for b in bs if get(b)]
        if not fv or not bgs:
            continue
        comp = over(fv, bgs[0])
        ratio = TARGET_MAIN if f in D_MAIN else TARGET
        if all(cr(over(fv, b), b) >= ratio for b in bgs):
            continue
        new = fix_color(comp, bgs, ratio, snapper)
        if new:
            fixed[f] = new
    return fixed


# ------------------------------------------------------------------------------------------ iOS
def ios_parse(text):
    """path -> (line_index, value) for every leaf of a .tgios-theme file."""
    out, stack = {}, []
    for i, line in enumerate(text.splitlines()):
        m = re.match(r'^(\s*)(\w+):\s*(.*)$', line)
        if not m:
            continue
        depth = len(m.group(1)) // 2
        stack = stack[:depth] + [m.group(2)]
        if m.group(3).strip():
            out['.'.join(stack)] = (i, m.group(3).strip())
    return out


def ios_rgba(v):
    if v == 'clear':
        return (0, 0, 0, 0)
    if len(v) == 8:
        return (int(v[2:4], 16), int(v[4:6], 16), int(v[6:8], 16), int(v[0:2], 16))
    if len(v) == 6:
        return (int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16), 255)
    return None


IOS_SIBLING = [('fg', 'bg'), ('Fg', 'Bg'), ('Text', 'Bg'), ('Text', 'Background'), ('Text', 'Fill'),
               ('Foreground', 'Fill'), ('Foreground', 'Background'), ('Fg', 'Fill')]
IOS_CONTEXT = [
    (r'^chatList\.(title|dateText|authorName|messageText|messageHighlightedText|messageDraftText|checkmark|muteIcon|pinnedBadge|secretTitle)$', ['chatList.bg']),
    (r'^list\.(primaryText|secondaryText|accent|destructive|placeholderText)$', ['list.itemBlocksBg']),
    (r'^list\.(freeText|sectionHeaderText|freeTextError|freeTextSuccess)$', ['list.blocksBg']),
    (r'^root\.navBar\.(button|primaryText|secondaryText|accentText|control|clearButtonForeground)$', ['root.navBar.opaqueBackground']),
    (r'^root\.tabBar\.(icon|text|selectedIcon|selectedText)$', ['root.tabBar.background']),
    (r'^root\.searchBar\.(inputText|inputPlaceholderText|inputIcon|accent)$', ['root.searchBar.inputFill']),
    (r'^chat\.message\.incoming\.(primaryText|secondaryText|linkText|accentText|accentControl|fileTitle|fileDescription|fileDuration)$',
     ['chat.message.incoming.bubble.withWp.bg']),
    (r'^chat\.message\.outgoing\.(primaryText|secondaryText|linkText|accentText|accentControl|fileTitle|fileDescription|fileDuration)$',
     ['chat.message.outgoing.bubble.withWp.bgList.0', 'chat.message.outgoing.bubble.withWp.bgList.1',
      'chat.message.outgoing.bubble.withWp.bgList.2', 'chat.message.outgoing.bubble.withWp.bgList.3']),
    (r'^chat\.message\.outgoingCheck$', ['chat.message.outgoing.bubble.withWp.bgList.0', 'chat.message.outgoing.bubble.withWp.bgList.1']),
    (r'^chat\.inputPanel\.(inputText_v2|inputPlaceholder_v2|inputControl_v2)$', ['chat.inputPanel.inputBg']),
    (r'^chat\.inputPanel\.(panelControl_v2|panelControlAccent)$', ['chat.inputPanel.panelBgNoWallpaper']),
    (r'^actionSheet\.(standardActionText|primaryText|secondaryText|destructiveActionText|controlAccent)$', ['actionSheet.opaqueItemBg']),
    (r'^contextMenu\.(primary|secondary|destructive)$', ['contextMenu.background']),
    (r'^notification\.primaryText$', ['notification.bg']),
    (r'^chat\.historyNav\.fg$', ['chat.historyNav.bg']),
    (r'^chat\.serviceMessage\.components\.with(Custom|Default)Wp\.primaryText$', ['__service__']),
]
IOS_MAIN = re.compile(r'(primaryText|inputText_v2|title|linkText|fileTitle|messageText)$')
IOS_SKIP = re.compile(r'(segmented|disabled|Disabled|placeholder|Placeholder|reactionInactive|Separator|separator|stroke|Stroke|Highlight|highlight|knob|Selection|scam|textHighlight)')


def fix_ios(text, base_hex, wall, snapper=None):
    leaves = ios_parse(text)
    base = ios_rgba(base_hex)[:3]
    pairs = {}
    for path in leaves:
        parent, _, leaf = path.rpartition('.')
        for a, b in IOS_SIBLING:
            if leaf.endswith(a):
                cand = (parent + '.' if parent else '') + leaf[: -len(a)] + b
                if cand in leaves and cand != path:
                    pairs[path] = [cand]; break
        for rx, bgs in IOS_CONTEXT:
            if re.match(rx, path):
                pairs[path] = bgs
    lines = text.splitlines()
    report = []
    for path, bgs in pairs.items():
        if IOS_SKIP.search(path.rpartition('.')[2]):
            continue
        fg = ios_rgba(leaves[path][1])
        if not fg or fg[3] == 0:
            continue
        if bgs == ['__service__']:
            svc = ios_rgba(leaves[path.rpartition('.')[0] + '.bg'][1])
            bcols = [over(svc, w) for w in wall]
        else:
            if any(b in leaves and ios_rgba(leaves[b][1]) and scrim(ios_rgba(leaves[b][1])) for b in bgs):
                continue
            bcols = [over(ios_rgba(leaves[b][1]), base) for b in bgs if b in leaves and ios_rgba(leaves[b][1])]
        if not bcols:
            continue
        ratio = TARGET_MAIN if IOS_MAIN.search(path) else TARGET
        if all(cr(over(fg, b), b) >= ratio for b in bcols):
            continue
        new = fix_color(over(fg, bcols[0]), bcols, ratio, snapper)
        if new:
            i = leaves[path][0]
            lines[i] = re.sub(r':\s*\S+$', ': %02x%02x%02x' % new, lines[i])
            report.append(path)
    return '\n'.join(lines) + '\n', report
