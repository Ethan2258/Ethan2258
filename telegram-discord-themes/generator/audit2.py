import re,zipfile
exec(open('audit.py').read().split('def load')[0])
def hx(v):
    v=v.lstrip('#'); a=255
    if len(v)==8 and not hasattr(hx,'argb'): a=int(v[6:8],16); v=v[:6]
    return (int(v[0:2],16),int(v[2:4],16),int(v[4:6],16),a)
DP=[('windowFg','windowBg',7),('windowSubTextFg','windowBg',4.5),('windowBoldFg','windowBg',7),('windowActiveTextFg','windowBg',3),
('dialogsNameFg','dialogsBg',7),('dialogsTextFg','dialogsBg',4.5),('dialogsDateFg','dialogsBg',3),('dialogsUnreadFg','dialogsUnreadBg',3),
('dialogsUnreadFg','dialogsUnreadBgMuted',3),('dialogsNameFgActive','dialogsBgActive',7),('dialogsTextFgActive','dialogsBgActive',4.5),
('historyTextInFg','msgInBg',7),('historyTextOutFg','msgOutBg',4.5),('msgInDateFg','msgInBg',3),('msgOutDateFg','msgOutBg',3),
('activeButtonFg','activeButtonBg',3),('historyComposeAreaFgService','historyComposeAreaBg',3),('sideBarTextFg','sideBarBg',4.5),
('boxTextFg','boxBg',7),('lightButtonFg','boxBg',3),('historyLinkInFg','msgInBg',4.5),('historyLinkOutFg','msgOutBg',4.5),('msgServiceFg','msgServiceBg',3)]
for n in ['Retro Raincloud','Dusk']:
    c=zipfile.ZipFile(f'out/Discord {n}.tdesktop-theme').read('colors.tdesktop-theme').decode()
    raw=dict(re.findall(r'^(\w+): ([#\w]+);',c,re.M))
    light={}
    for l in open('src/colors.palette'):
        m=re.match(r'^(\w+):\s*([#\w]+)(?:\s*\|\s*\w+)?;',l)
        if m: light[m.group(1)]=m.group(2)
    def get(k,depth=0):
        v=raw.get(k, light.get(k))
        return hx(v) if v.startswith('#') else get(v,depth+1)
    bad=[]
    for f,b,need in DP:
        bg=get(b)[:3]
        if f=='msgServiceFg': bg=comp(get(b), get('windowBg')[:3])
        r=cr(comp(get(f),bg),bg)
        if r<need: bad.append((f,b,round(r,2),need))
    print('== desktop',n,bad)
# iOS
def iosget(t,path):
    lines=t.splitlines(); stack=[]
    for l in lines:
        m=re.match(r'^(\s*)(\w+):\s*(\S*)',l)
        if not m: continue
        ind=len(m.group(1))//2; stack=stack[:ind]+[m.group(2)]
        if '.'.join(stack)==path: return m.group(3)
def ih(v):
    if len(v)==8: return (int(v[2:4],16),int(v[4:6],16),int(v[6:8],16),int(v[0:2],16))
    return (int(v[0:2],16),int(v[2:4],16),int(v[4:6],16),255)
IP=[('chatList.title','chatList.bg',7),('chatList.messageText','chatList.bg',4.5),('chatList.dateText','chatList.bg',3),
('chatList.unreadBadgeActiveText','chatList.unreadBadgeActiveBg',3),('chatList.unreadBadgeInactiveText','chatList.unreadBadgeInactiveBg',3),
('root.navBar.primaryText','root.navBar.opaqueBackground',7),('root.navBar.accentText','root.navBar.opaqueBackground',3),
('root.tabBar.selectedText','root.tabBar.background',3),('root.tabBar.text','root.tabBar.background',3),
('list.primaryText','list.itemBlocksBg',7),('list.secondaryText','list.itemBlocksBg',4.5),('list.accent','list.itemBlocksBg',3),
('chat.message.incoming.primaryText','chat.message.incoming.bubble.withWp.bg',7),('chat.message.incoming.secondaryText','chat.message.incoming.bubble.withWp.bg',3),
('chat.message.outgoing.primaryText','chat.message.outgoing.bubble.withWp.bg',4.5),('chat.message.outgoing.secondaryText','chat.message.outgoing.bubble.withWp.bg',3),
('chat.message.outgoing.fileTitle','chat.message.outgoing.bubble.withWp.bg',4.5),('chat.inputPanel.inputText_v2','chat.inputPanel.inputBg',7),
('chat.inputPanel.inputPlaceholder_v2','chat.inputPanel.inputBg',3),('chat.inputPanel.actionControlFg','chat.inputPanel.actionControlBg',3),
('actionSheet.standardActionText','actionSheet.opaqueItemBg',3),('root.searchBar.inputText','root.searchBar.inputFill',7)]
for n in ['Retro Raincloud','Dusk']:
    t=open(f'out/Discord {n}.tgios-theme').read(); bad=[]
    for f,b,need in IP:
        fv,bv=iosget(t,f),iosget(t,b)
        if not fv or not bv: bad.append((f,b,'missing',fv,bv)); continue
        bg=ih(bv)[:3]; r=cr(comp(ih(fv),bg),bg)
        if r<need: bad.append((f,b,round(r,2),need))
    print('== ios',n,bad)
