import sys
out = sys.argv[1]
HEAD = '''<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Shippori+Mincho:wght@400;600&display=swap">
<style>
body{{margin:0}}
.scr{{position:relative;overflow:hidden;background:radial-gradient(ellipse 80% 60% at 50% 45%,#2a2826,#121110);font-family:"Hiragino Mincho ProN","Shippori Mincho",serif}}
.paper{{position:absolute;background:#BCCDE8}}
.frame{{position:absolute;top:0;left:0;width:390px;height:844px;pointer-events:none}}
{extra_css}</style>
</helmet>
<div class="scr" style="width: 390px; height: 844px">
'''
TAIL = '''</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{props}'>
{script}
</script>
</body>
</html>
'''
# jotter geometry
JX, JY, JW, JH = 14, 118, 362, 598
PX, PY, PW, PH = JX+11, JY+16, JW-22, JH-29
PK = 94
CP = 40
FRAME = '/_blob/8697b085ddd8d348d2caeda4669505c4'
def jotter(paper_inner='', above=''):
    return (f'<div class="paper" style="top: {PY}px; left: {PX}px; width: {PW}px; height: {PH}px{{PAPERSTYLE}}">\n{paper_inner}</div>\n'
            f'<img class="frame" src="{FRAME}" alt="">\n' + above)
STAMP = '<div style="position: absolute; top: 26px; right: 104px; font-size: 12px; letter-spacing: 0.04em; color: #46506a">2026.12.11 Fri 18:29</div>\n'
MEMO = 'ジョッターの紙、もう少し明るい青でもいい\n朝の散歩コースに小さな本の交換箱\n週末：試作の使い心地をメモにまとめる'
TEXT = f'<div style="position: absolute; top: 72px; left: 32px; right: 28px; font-size: 17px; line-height: 32px; color: #1d2330; white-space: pre-line">{MEMO}</div>\n'
ARCH = (f'<div style="position: absolute; left: 14px; right: 14px; top: {JY+JH+22}px; height: 48px; display: flex; align-items: center; justify-content: space-between; gap: 12px">'
  '<a href="Archive.dc.html" style="height: 44px; padding: 0 16px; display: flex; align-items: center; gap: 8px; border: 1px solid rgba(233,213,150,.45); border-radius: 22px; color: #ecdcab; text-decoration: none; font-size: 14px">'
  '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><rect x="5" y="7" width="14" height="14" rx="1"></rect><path d="M8 4h11a2 2 0 0 1 2 2v11"></path></svg>過去のメモ</a>'
  '<div style="display: flex; flex-direction: column; align-items: flex-end; gap: 4px; font-size: 11px; color: rgba(255,255,255,.6); letter-spacing: 0.03em"><span>← スワイプで新しい紙</span><span>金具を長押しでメール</span></div></div>\n')
EMPTY = '{"$preview":{"width":390,"height":844}}'
NOSCRIPT = 'class Component extends DCLogic {\nrenderVals() { return {}; }\n}'
def write(name, title, body, props=EMPTY, script=NOSCRIPT, extra_css=''):
    open(f'{out}/{name}', 'w').write(HEAD.format(title=title, extra_css=extra_css) + body + TAIL.format(props=props, script=script))

# 1 Main
main_inner = STAMP + ('<label for="memo" style="position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%)">メモ</label>\n'
  f'<textarea id="memo" style="position: absolute; top: 72px; left: 32px; right: 28px; bottom: 40px; margin: 0; padding: 0; border: none; outline: none; resize: none; background: transparent; font-family: inherit; font-size: 17px; line-height: 32px; color: #1d2330">{MEMO}</textarea>\n')
body = jotter(main_inner, '').replace('{PAPERSTYLE}', '; background-color: {{paper}}')
body += ARCH
write('Main.dc.html', '紙（書いているところ）', body,
  props='{"paper":{"editor":"color","default":"#BCCDE8","options":["#BCCDE8","#C5CEDC","#B2C4E4"]},"$preview":{"width":390,"height":844}}',
  script="class Component extends DCLogic {\nrenderVals() {\nreturn { paper: this.props.paper ?? '#BCCDE8' };\n}\n}")

# 2 Swipe
slide = (f'<div class="paper" style="top: {PY+16}px; left: {PX}px; width: {PW}px; height: {PH}px; transform: translateX(-215px) rotate(-7deg); box-shadow: 8px 10px 24px rgba(0,0,0,.6)">\n' + STAMP.replace('right: 92px','right: 26px') + TEXT + '</div>\n')
hint = ('<div style="position: absolute; top: 380px; right: 44px; display: flex; align-items: center; gap: 8px; color: rgba(29,35,48,.7); font-size: 13px">'
        '<svg width="28" height="16" viewBox="0 0 28 16" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M27 8H2M8 2L2 8l6 6"></path></svg>指で左へ</div>\n')
toast = lambda icon, txt: (f'<div style="position: absolute; top: 64px; left: 50%; transform: translateX(-50%); height: 32px; padding: 0 16px; display: flex; align-items: center; gap: 8px; border-radius: 16px; background: #2a282e; color: #ecdcab; font-size: 13px; white-space: nowrap">{icon}{txt}</div>\n')
check = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 12l5 5L20 6"></path></svg>'
write('Swipe.dc.html', 'スワイプで新しい紙', jotter('', hint + slide).replace('{PAPERSTYLE}', '') + ARCH + toast(check, '保存しました'))

# 3 LongPress
mail = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="1.5"></rect><path d="M3 7l9 6 9-6"></path></svg>'
card = ('<div style="position: absolute; left: 48px; right: 48px; top: 440px; padding: 16px 18px; display: flex; flex-direction: column; gap: 8px; border-radius: 10px; background: rgba(18,17,16,.94); color: #ecdcab; font-size: 13px; line-height: 1.5">'
  + ''.join(f'<div style="display: flex; gap: 10px"><span style="color: rgba(236,220,171,.7); width: 40px; flex-shrink: 0">{a}</span><span>{b}</span></div>' for a,b in [('宛先','登録したアドレス'),('件名','ジョッター 2026.12.11 Fri 18:29'),('本文','日時＋この紙のメモ')]) + '</div>\n')
ring = (f'<svg width="96" height="96" viewBox="0 0 96 96" style="position: absolute; left: {JX+JW-58}px; top: {JY+JH-58}px" aria-hidden="true">'
  '<circle cx="48" cy="48" r="26" fill="rgba(243,220,147,.16)"></circle><circle cx="48" cy="48" r="38" fill="none" stroke="rgba(243,220,147,.25)" stroke-width="3"></circle>'
  '<circle cx="48" cy="48" r="38" fill="none" stroke="#f0d68a" stroke-width="3" stroke-linecap="round" stroke-dasharray="239" stroke-dashoffset="76" transform="rotate(-90 48 48)"></circle></svg>\n')
write('LongPress.dc.html', '金具を長押しでメール', jotter(STAMP + TEXT, card).replace('{PAPERSTYLE}', '') + ring + ARCH + toast(mail, 'そのまま押し続けるとメールを開きます'))

# 5 Setup
setup = ('<div style="position: absolute; top: 72px; left: 32px; right: 32px; display: flex; flex-direction: column; gap: 24px; color: #1d2330">'
  '<h1 style="margin: 0; font-size: 24px; font-weight: 600; letter-spacing: 0.1em">はじめに</h1>'
  '<p style="margin: 0; font-size: 15px; line-height: 30px; color: #2b3242">メモを送る先のメールアドレスを入れてください。アドレスはこのiPhoneの中にだけ保存されます。</p>'
  '<div style="display: flex; flex-direction: column; gap: 4px"><label for="addr" style="font-size: 13px; color: #46506a">送り先</label>'
  '<input id="addr" type="email" placeholder="you@example.com" style="height: 44px; padding: 0 2px; border: none; border-bottom: 1.5px solid #46506a; background: transparent; font-family: inherit; font-size: 17px; color: #1d2330; outline: none"></div>'
  '<button style="align-self: flex-start; height: 48px; padding: 0 28px; border: none; border-radius: 24px; background: #121110; color: #ecdcab; font-family: inherit; font-size: 15px; letter-spacing: 0.06em">はじめる</button></div>\n')
write('Setup.dc.html', '初回：送り先の入力', jotter(setup).replace('{PAPERSTYLE}', ''))
