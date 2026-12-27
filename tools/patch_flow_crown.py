"""飄髮層的頭頂固定在頭上，只有頭後面的長髮飄；背面、斜背面的頭頂位置也對齊。用法：patch_flow_crown.py <hong_side.json>"""
import json, math, sys
import numpy as np
F = sys.argv[1]; d = json.load(open(F, encoding='utf8')); B = d['bones']; ix = {b['name']: i for i, b in enumerate(B)}; M = []
for b in B:
    a = math.radians(b.get('rotation', 0)); sx, sy = b.get('scaleX', 1), b.get('scaleY', 1); m = np.array([[math.cos(a)*sx, -math.sin(a)*sy, b.get('x', 0)], [math.sin(a)*sx, math.cos(a)*sy, b.get('y', 0)], [0, 0, 1]]); M.append(M[ix[b['parent']]] @ m if 'parent' in b else m)
for n, a in d['animations'].items():
    for sk in a.get('attachments', {}).values(): assert not any('flow' in k for k in sk), n
H = ix['head']
for s, off in (('flow', 0), ('flow_bk', 41), ('flow_qb', 17)):
    a = d['skins'][0]['attachments'][s]['flow']; v = a['vertices']; u = a['uvs']; o = []; i = 0
    for k in range(len(u)//2):
        c = int(v[i]); i += 1; w = {}; p = np.zeros(2)
        for _ in range(c): w[int(v[i])] = v[i+3]; p += (M[int(v[i])] @ [v[i+1], v[i+2], 1])[:2]*v[i+3]; i += 4
        t = min(1, max(0, (-692+u[k*2]*1711-560)/180)); t = t*t*(3-2*t); p[0] += off*t
        w = {b: q*(1-t) for b, q in w.items() if q*(1-t) > .002}; w[H] = w.get(H, 0)+t; w = {b: q for b, q in w.items() if q > .002}; z = sum(w.values()); o.append(len(w))
        for b, q in w.items(): l = np.linalg.inv(M[b]) @ [p[0], p[1], 1]; o += [b, round(float(l[0]), 2), round(float(l[1]), 2), round(q/z, 4)]
    a['vertices'] = o; print(s, len(v), len(o))
json.dump(d, open(F, 'w', encoding='utf8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
