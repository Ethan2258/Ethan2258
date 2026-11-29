import sys
def lum(c):
    def ch(x):
        x/=255; return x/12.92 if x<=0.03928 else ((x+0.055)/1.055)**2.4
    return 0.2126*ch(c[0])+0.7152*ch(c[1])+0.0722*ch(c[2])
def cr(a,b):
    la,lb=lum(a),lum(b); return (max(la,lb)+0.05)/(min(la,lb)+0.05)
def comp(fg,bg):
    a=fg[3]/255; return tuple(fg[i]*a+bg[i]*(1-a) for i in range(3))
def load(n):
    d={}
    for l in open(f'out/Discord {n}.attheme'):
        k,v=l.strip().split('=')
        if v.startswith('#'):
            v=int(v[1:],16); d[k]=((v>>16)&255,(v>>8)&255,v&255,(v>>24)&255)
    return d
PAIRS=[('chats_name','windowBackgroundWhite',4.5),('chats_message','windowBackgroundWhite',4.5),('chats_date','windowBackgroundWhite',3),
('chats_nameMessage','windowBackgroundWhite',4.5),('telegram_color_text','windowBackgroundWhite',3),('actionBarDefaultTitle','actionBarDefault',4.5),
('actionBarDefaultIcon','actionBarDefault',3),('windowBackgroundWhiteGrayText','windowBackgroundWhite',4.5),('windowBackgroundWhiteBlueText4','windowBackgroundWhite',3),
('windowBackgroundWhiteBlueHeader','windowBackgroundWhite',3),('windowBackgroundWhiteLinkText','windowBackgroundWhite',4.5),
('chats_unreadCounterText','chats_unreadCounter',3),('chats_unreadCounterText','chats_unreadCounterMuted',3),('chats_actionIcon','chats_actionBackground',3),
('chat_messageTextIn','chat_inBubble',7),('chat_inTimeText','chat_inBubble',3),('chat_messageLinkIn','chat_inBubble',4.5),
('chat_messageTextOut','chat_outBubble',4.5),('chat_messageTextOut','chat_outBubbleGradient',4.5),('chat_outTimeText','chat_outBubble',3),
('chat_outFileNameText','chat_outBubble',4.5),('chat_messageLinkOut','chat_outBubbleGradient',4.5),('chat_outReplyNameText','chat_outBubble',4.5),
('chat_messagePanelText','chat_messagePanelBackground',7),('chat_messagePanelHint','chat_messagePanelBackground',3),
('glass_tabSelectedText','glass_targetMainTabs',3),('glass_tabUnselected','glass_targetMainTabs',4.5),
('dialogTextBlack','dialogBackground',7),('dialogTextGray','dialogBackground',4.5),('dialogTextBlue','dialogBackground',3),
('chat_outLoader','chat_outBubble',2),('chat_outMediaIcon','chat_outLoader',3),('chat_inLoader','chat_inBubble',2),
('chat_serviceText','chat_wallpaper',3)]
for nm in ['Red','Orange','Violet','Green','Cyan','Blue','Pink']:
    PAIRS.append(('avatar_nameInMessage'+nm,'chat_inBubble',4.5)); PAIRS.append(('avatar_nameInMessage'+nm,'windowBackgroundWhite',4.5))
for n in ['Retro Raincloud','Dusk']:
    d=load(n); bad=[]
    for f,b,need in PAIRS:
        if f not in d or b not in d: bad.append((f,b,'missing')); continue
        bg=d[b][:3]
        if f=='chat_serviceText': bg=comp(d['chat_serviceBackground'],bg)
        r=cr(comp(d[f],bg),bg)
        if r<need: bad.append((f,b,round(r,2),need))
    print('====',n); [print('  ',x) for x in bad]
