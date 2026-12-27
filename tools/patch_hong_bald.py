"""紅的側面骨架：頭改成「光頭＋前髮」兩層，後髮換成側面後髮。
沿用原本 head／hair_back 的網格、權重與動作（前髮＝head 網格的複本），只換貼圖。
用法：patch_hong_bald.py <部件夾：head.png hair_front.png hair_back.png，1752x2336 畫布> <hong_side 夾>"""
import json, math, re, sys, copy
from pathlib import Path
import numpy as np
from PIL import Image
P, O = Path(sys.argv[1]), Path(sys.argv[2]); J = O/'hong_side.json'; d = json.loads(J.read_text('utf8')); A = d['skins'][0]['attachments']
assert 'hair_front' not in A, '已經改過了'
CX, FOOT = 876.0, 2266.0; bones = d['bones']; ix = {b['name']: i for i, b in enumerate(bones)}; M = []
for b in bones:
    a = math.radians(b.get('rotation', 0)); sx, sy = b.get('scaleX', 1), b.get('scaleY', 1)
    m = np.array([[math.cos(a)*sx, -math.sin(a)*sy, b.get('x', 0)], [math.sin(a)*sx, math.cos(a)*sy, b.get('y', 0)], [0, 0, 1]])
    M.append(M[ix[b['parent']]] @ m if 'parent' in b else m)
slot = {s['name']: s for s in d['slots']}
def rect(name):                                            # 原網格在畫布上的框
    a = A[name][name]; v = a['vertices']; n = len(a['uvs'])//2; pts = []; i = 0
    if len(v) == n*2:
        m = M[ix[slot[name]['bone']]]; pts = [(m @ [v[k*2], v[k*2+1], 1])[:2] for k in range(n)]
    else:
        for _ in range(n):
            c = int(v[i]); i += 1; w = np.zeros(2)
            for _ in range(c): w += (M[int(v[i])] @ [v[i+1], v[i+2], 1])[:2]*v[i+3]; i += 4
            pts.append(w)
    p = np.array(pts); return CX+p[:, 0].min(), FOOT-p[:, 1].max(), CX+p[:, 0].max(), FOOT-p[:, 1].min()
hr, br = rect('head'), rect('hair_back'); print('head', hr, 'hair_back', br)
img = {k: Image.open(P/f'{k}.png').convert('RGBA') for k in ('head', 'hair_front', 'hair_back')}
box = [round(v) for v in hr]; bb = [img[k].getchannel('A').point(lambda x: 255*(x > 10)).getbbox() for k in ('head', 'hair_front')]; print(box, bb)
nb = img['hair_back'].getchannel('A').point(lambda x: 255*(x > 10)).getbbox(); nb = (nb[0]-3, nb[1]-3, nb[2]+3, nb[3]+3)
x0, y0, x1, y1 = [min(b[i] for b in [box]+bb) if i < 2 else max(b[i] for b in [box]+bb) for i in range(4)]; hb = (x0-2, y0-2, x1+2, y1+2)
def remap(name, new):                                      # 網格框搬到新圖的框，權重照舊
    a = A[name][name]; r = rect(name); v = a['vertices']; fx = lambda X: new[0]+(X-r[0])/(r[2]-r[0])*(new[2]-new[0]); fy = lambda Y: new[1]+(Y-r[1])/(r[3]-r[1])*(new[3]-new[1]); n = len(a['uvs'])//2
    mv = lambda m, lx, ly: (lambda w: (np.linalg.inv(m) @ [fx(CX+w[0])-CX, FOOT-fy(FOOT-w[1]), 1])[:2])(m @ [lx, ly, 1])
    if len(v) == n*2:
        m = M[ix[slot[name]['bone']]]
        for k in range(n): v[k*2], v[k*2+1] = [round(float(q), 2) for q in mv(m, v[k*2], v[k*2+1])]
    else:
        i = 0
        for _ in range(n):
            c = int(v[i]); i += 1
            for _ in range(c): v[i+1], v[i+2] = [round(float(q), 2) for q in mv(M[int(v[i])], v[i+1], v[i+2])]; i += 4
    a['width'], a['height'] = new[2]-new[0], new[3]-new[1]
remap('head', hb); remap('hair_back', nb)
f = copy.deepcopy(A['head']['head']); f['path'] = 'hair_front'; A['hair_front'] = {'hair_front': f}
k = [s['name'] for s in d['slots']].index('head'); s = copy.deepcopy(d['slots'][k]); s['name'] = 'hair_front'; s['attachment'] = 'hair_front'; d['slots'].insert(k+1, s)
for a in d['animations'].values():
    t = a.get('slots', {})
    if 'head' in t:
        c = copy.deepcopy(t['head'])
        for q in c.get('attachment', []):
            if q.get('name'): q['name'] = 'hair_front'
        t['hair_front'] = c
    for sk in a.get('attachments', {}).values():
        if 'head' in sk: sk['hair_front'] = {'hair_front': copy.deepcopy(sk['head']['head'])}
    assert not a.get('drawOrder')
J.write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')), 'utf8')
t = (O/'hong_side.atlas').read_text('utf8')
for n in ('head', 'hair_back'): t, c = re.subn(rf'(?m)^{n}\nbounds:.*\n', '', t); assert c == 1
im = [('hair_back', img['hair_back'].crop(nb)), ('head', img['head'].crop(hb)), ('hair_front', img['hair_front'].crop(hb))]; x = 0; pg = Image.new('RGBA', (sum(i.width+2 for _, i in im), max(i.height for _, i in im))); L = ''
for n, i in im: pg.paste(i, (x, 0)); L += f'{n}\nbounds:{x},0,{i.width},{i.height}\n'; x += i.width+2
pg.save(O/'hong_side_hair.png', optimize=True); (O/'hong_side.atlas').write_text(t.rstrip('\n')+f'\n\nhong_side_hair.png\nsize:{pg.width},{pg.height}\nfilter:Linear,Linear\n{L}', 'utf8', newline='\n'); print('ok', pg.size)
