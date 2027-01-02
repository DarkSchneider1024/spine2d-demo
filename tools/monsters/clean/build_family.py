"""一個家族（同一副 FoeRig 骨架的小怪）→ 一份 Spine 4.2 骨架：原本的骨頭和網格、每種怪一個造型（skin，裝備和換頭都在裡面）、
每個狀態一段動作（遊戲錄下來的，含盾牌、雙手武器、瞄準等姿勢）。
用法：python3 build_family.py <家族錄影 family.json> <hong-plaza> <骨架名，如 werewolf> <基本種類，如 wolf> <輸出資料夾>
"""
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image
FJ, GAME, RIG, BASEK, OUT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4], Path(sys.argv[5]); OUT.mkdir(parents=True, exist_ok=True)
MON = json.loads((GAME/'art/mon/mon.json').read_text())[RIG]; FAM = json.loads(FJ.read_text())
KIND_BASE = {'hv': 70, 'combo': 145}
BEAST = (GAME/'beasts.js').read_text()
def kind(k):
    import re
    m = re.search(r"\n  " + k + r": \{([^\n]*)\},?\n", BEAST); s = m.group(1) if m else ''
    g = lambda n, d=None: (float(re.search(n + r": ([\d.]+)", s).group(1)) if re.search(r"\b" + n + r": ([\d.]+)", s) else d)
    return dict(spd=g('spd', 100), hv='hv: 1' in s, combo='combo: 1' in s)
F = np.diag([1.0, -1.0, 1.0])
def M3(m): return np.array([[m[0], m[2], m[4]], [m[1], m[3], m[5]], [0, 0, 1.0]])
def Tr(x, y): return np.array([[1, 0, x], [0, 1, y], [0, 0, 1.0]])
def dec(L):
    a, b, c, d = L[0, 0], L[0, 1], L[1, 0], L[1, 1]; r = math.degrees(math.atan2(c, a)); sx = math.hypot(a, c); r2 = math.degrees(math.atan2(d, b)); sy = math.hypot(b, d)
    return [L[0, 2], L[1, 2], r, sx, sy, (r2 - r - 90 + 180) % 360 - 180]
BN = [b['name'] for b in MON['bones']]; PAR = {b['name']: b.get('parent') for b in MON['bones']}; IX = {n: i for i, n in enumerate(BN)}
def r4(x): return round(float(x), 3)
# ── 每格：骨頭的區域值、裝備的世界矩陣（骨架座標）、附件 ──
def frame(fr):
    rig = next(o for o in fr['items'] if o.get('rig') == RIG); base = M3(rig['base']); ib = np.linalg.inv(base); W = [M3(m) for m in rig['W']]
    loc = {}
    for i, n in enumerate(BN): p = PAR[n]; loc[n] = dec(np.linalg.inv(W[IX[p]]) @ W[i]) if p else dec(W[i])
    gear = {}; order = []; seen_rig = False
    for o in fr['items']:
        if o.get('rig'): seen_rig = True; order.append('@rig'); continue
        n = o.get('n', '')
        if not n.startswith('gr_'): continue
        g = n[3:]; gear[g] = ib @ M3(o['M']) @ Tr(o['w'] / 2, o['h'] / 2) @ F; order.append(('back' if not seen_rig else 'front', g))
    return dict(loc=loc, W=W, gear=gear, att=dict(rig['att']), order=order)
DATA = {k: {a: [dict(s=f['s'], **frame(f)) for f in fr] for a, fr in A.items()} for k, A in FAM.items()}
# ── 裝備：找最貼合的骨頭當父骨（相對矩陣變化最小）──
GEAR = {}                                                                     # 名稱 → dict(parent, side, size)
for k, A in DATA.items():
    for a, fr in A.items():
        for f in fr:
            for side, g in [o for o in f['order'] if o != '@rig']: GEAR.setdefault(g, dict(side=side, kinds=set()))['kinds'].add(k)
for g, o in GEAR.items():
    samples = [f for A in DATA.values() for fr in A.values() for f in fr if g in f['gear']][::3]; best = None
    for n in BN:
        R = np.array([(np.linalg.inv(f['W'][IX[n]]) @ f['gear'][g])[:2, :].reshape(-1) for f in samples]); v = R.std(0)[[2, 5]].max() + 100 * R.std(0)[[0, 1, 3, 4]].max()
        if best is None or v < best[0]: best = (v, n)
    o['parent'] = best[1]; rel = np.linalg.inv(samples[0]['W'][IX[best[1]]]) @ samples[0]['gear'][g]; d = dec(rel); o['scale'] = (d[3], d[4])
    im = Image.open(GAME/f'art/gear/{g}.webp'); o['size'] = im.size
    print('裝備', g, '→', best[1], '變化', round(best[0], 2), '縮放', round(d[3], 3), o['side'])
def gear_loc(f, g):
    o = GEAR[g]; rel = np.linalg.inv(f['W'][IX[o['parent']]]) @ f['gear'][g]; d = dec(rel); sx, sy = o['scale']; return [d[0], d[1], d[2], d[3] / sx, d[4] / sy, d[5]]
ALLB = BN + ['g_' + g for g in GEAR]
# ── 動作取樣 ──
def interp_frames(fr, ts, t):
    i = int(np.clip(np.searchsorted(ts, t) - 1, 0, len(ts) - 2)); u = float(np.clip((t - ts[i]) / max(1e-9, ts[i + 1] - ts[i]), 0, 1)); return fr[i], fr[i + 1], u
def vec(f, gs):
    v = []
    for n in BN: v += f['loc'][n]
    for g in gs: v += gear_loc(f, g) if g in f['gear'] else [0, 0, 0, 1, 1, 0]
    return np.array(v)
def unwrap_cols(V):
    for j in range(2, V.shape[1], 6): V[:, j] = np.degrees(np.unwrap(np.radians(V[:, j])))
    return V
def loop_series(fr, T, XF, gs, tf):
    ts = np.array([tf(f) for f in fr]); V = unwrap_cols(np.array([vec(f, gs) for f in fr])); n = int(round(T * 30)); out = []
    at = lambda t: np.array([np.interp(t, ts, V[:, j]) for j in range(V.shape[1])])
    for i in range(n + 1):
        t = ts[0] + i / 30
        out.append((1 - (t - ts[0]) / XF) * at(t + T) + (t - ts[0]) / XF * at(t) if i / 30 < XF else at(t) if i < n else at(ts[0] + T))
    return np.array(out), n / 30
def prog_series(fr, st, Tof, gs):
    seg = []
    for f in fr:
        if f['s']['st'] == st: seg.append(f)
        elif seg: break
    if len(seg) < 2: return None
    T = Tof(seg[0]['s']); us = np.array([1 - f['s']['t'] / T for f in seg]); V = unwrap_cols(np.array([vec(f, gs) for f in seg]))
    us[0] = min(us[0], 0); out = [np.array([np.interp(u, us, V[:, j]) for j in range(V.shape[1])]) for u in np.linspace(0, 1, 31)]
    return np.array(out), 1.0
def recover_series(fr, gs):
    seg = [f for f in fr if f['s']['st'] == 'rest' and f['s']['rest'] - f['s']['t'] < .249]
    if len(seg) < 2: return None
    es = np.array([f['s']['rest'] - f['s']['t'] for f in seg]); es[0] = min(es[0], 0); V = unwrap_cols(np.array([vec(f, gs) for f in seg]))
    return np.array([np.array([np.interp(e, es, V[:, j]) for j in range(V.shape[1])]) for e in np.linspace(0, es[-1], 9)]), float(es[-1])
def atts(fr): return fr[len(fr) // 2]['att']
ANIM = {}                                                                     # (種類, 狀態) → (值矩陣, 長度, 用到的裝備)
for k, A in DATA.items():
    gs = [g for g in GEAR if k in GEAR[g]['kinds']]; kd = kind(k); base = 70 if kd['hv'] else 145 if kd['combo'] else 110; rate = min(1.7, kd['spd'] / base)
    ANIM[(k, 'idle')] = loop_series(A['idle'], 4, .6, gs, lambda f: f['s']['a'] - A['idle'][0]['s']['a'])
    ANIM[(k, 'walk')] = loop_series(A['walk'], 2.24, .3, gs, lambda f: (f['s']['a'] - A['walk'][0]['s']['a']) * rate)
    ANIM[(k, 'recover')] = recover_series(A['attack'], gs)
    if 'throw' in A: ANIM[(k, 'throw_recover')] = recover_series(A['throw'], gs)
    for st, Tof in (('wind', lambda s: s['T0']), ('act', lambda s: s['a0'] or .2)):
        r = prog_series(A['attack'], st, Tof, gs)
        if r is not None: ANIM[(k, st)] = r
        if 'throw' in A:
            r = prog_series(A['throw'], st, Tof, gs)
            if r is not None: ANIM[(k, 'throw_' + st)] = r
    r = prog_series(A['stun'], 'stun', lambda s: .34, gs)
    if r is not None: ANIM[(k, 'stun')] = r
# ── 圖集 ──
regions = {}
for sl, at in MON['skin'].items():
    for an in at: regions[an] = Image.open(GAME/f'art/mon/{RIG}_{an}.webp').convert('RGBA')
for x in ('arm_b0', 'arm_b1'):
    p = GAME/f'art/mon/{RIG}_{x}.webp'
    if p.exists(): regions[x] = Image.open(p).convert('RGBA')
for g in GEAR: regions[g] = Image.open(GAME/f'art/gear/{g}.webp').convert('RGBA')
def pack(items, S=2048, pad=4):
    pages = []
    for name, im in sorted(items, key=lambda t: -t[1].size[1]):
        w, h = im.size; ok = False
        for pg in pages:
            x, y, rh = pg['cur']
            if x + w + pad > S: x, y, rh = 0, y + rh + pad, 0
            if y + h + pad <= S: pg['pos'][name] = (x, y, w, h); pg['img'].paste(im, (x, y)); pg['cur'] = (x + w + pad, y, max(rh, h)); ok = True; break
        if not ok: pg = {'img': Image.new('RGBA', (S, S)), 'pos': {name: (0, 0, w, h)}, 'cur': (w + pad, 0, h)}; pg['img'].paste(im, (0, 0)); pages.append(pg)
    return pages
pages = pack(list(regions.items())); atlas = []
for i, pg in enumerate(pages):
    hh = max(y + h for (x, y, w, h) in pg['pos'].values()); hh = 1 << int(math.ceil(math.log2(hh + 2))); img = pg['img'].crop((0, 0, 2048, min(2048, hh))); fn = f'{RIG}.webp' if i == 0 else f'{RIG}_{i + 1}.webp'; img.save(OUT/fn, 'WEBP', quality=92, method=6)
    atlas += [fn, f'size: {img.size[0]},{img.size[1]}', 'filter: Linear,Linear'] + [x for n, (x0, y0, w, h) in pg['pos'].items() for x in (n, f'bounds: {x0},{y0},{w},{h}')] + ['']
(OUT/f'{RIG}.atlas').write_text('\n'.join(atlas))
# ── 骨頭、插槽、造型 ──
bones = []
for b in MON['bones']:
    o = {'name': b['name']}
    if b.get('parent'): o['parent'] = b['parent']
    for k2, k3 in (('x', 'x'), ('y', 'y'), ('rotation', 'rotation')):
        if b.get(k2): o[k3] = r4(b[k2])
    bones.append(o)
SETUP = {b['name']: [b.get('x', 0), b.get('y', 0), b.get('rotation', 0), 1, 1, 0] for b in MON['bones']}
for g, o in GEAR.items():
    k0 = sorted(o['kinds'])[0]; f0 = next(f for f in DATA[k0]['idle'] if g in f['gear']); v = gear_loc(f0, g); SETUP['g_' + g] = v
    bones.append({'name': 'g_' + g, 'parent': o['parent'], 'x': r4(v[0]), 'y': r4(v[1]), 'rotation': r4(v[2])})
slot_names = [s['name'] for s in MON['slots']]
back = [g for g, o in GEAR.items() if o['side'] == 'back']; front = [g for g, o in GEAR.items() if o['side'] == 'front']
slots = [{'name': 'g_' + g, 'bone': 'g_' + g, 'attachment': 'g_' + g} for g in back] + [{'name': s['name'], 'bone': s['bone'], 'attachment': s['attachment']} for s in MON['slots']] + [{'name': 'g_' + g, 'bone': 'g_' + g, 'attachment': 'g_' + g} for g in front]
def conv(a, path=None, name=None):
    a = dict(a); t = a.get('type', 'region'); o = {k: a[k] for k in a if k in ('x', 'y', 'rotation', 'width', 'height', 'scaleX', 'scaleY', 'uvs', 'triangles', 'vertices', 'hull', 'edges')}
    if t == 'mesh': o['type'] = 'mesh'
    if path: o['path'] = path
    if name: o['name'] = name
    return o
VAR = {'arm_b', 'arm_f', 'head'}                                              # 每種怪可能不一樣的部位放在各自的造型
default = {sl: {an: conv(a) for an, a in MON['skin'][sl].items() if an in ('arm_b', 'leg_b', 'leg_f', 'torso')} for sl in MON['skin'] if sl not in VAR}
skins = [{'name': 'default', 'attachments': default}]
for k, A in DATA.items():
    at = atts(A['idle']); s = {}
    for sl in VAR:
        a = at.get(sl)
        if not a: continue                                                    # 沒畫＝這種怪不顯示這個部位（雙手武器）
        src = MON['skin'][sl]['arm_b' if sl == 'arm_b' else a if a in MON['skin'][sl] else sl]
        s[sl] = {sl: conv(src, path=a if a != sl else None, name=a if a != sl else None)}
    for g, o in GEAR.items():
        if k in o['kinds']: w, h = o['size']; sx, sy = o['scale']; s['g_' + g] = {'g_' + g: {'name': g, 'path': g, 'width': w, 'height': h, 'scaleX': r4(sx), 'scaleY': r4(sy)}}
    skins.append({'name': k, 'attachments': s})
# ── 動作 ──
TOL = np.array([.3, .3, .15, .003, .003, .15])
def reduce(vals, tol):
    n = len(vals); keep = [0, n - 1]
    def rec(a, b):
        if b - a < 2: return
        u = (np.arange(a, b + 1) - a) / (b - a); lin = vals[a][None] * (1 - u[:, None]) + vals[b][None] * u[:, None]; err = np.max(np.abs(vals[a:b + 1] - lin) / tol, axis=1); i = int(np.argmax(err))
        if err[i] > 1: keep.append(a + i); rec(a, a + i); rec(a + i, b)
    rec(0, n - 1); return sorted(set(keep))
def timelines(V, dur, gs):
    n = len(V); times = np.linspace(0, dur, n); out = {}
    cols = BN + ['g_' + g for g in gs]
    for j, b in enumerate(cols):
        v = V[:, j * 6:(j + 1) * 6]; S = SETUP[b]; tl = {}
        for key, sl, fmt in (('translate', slice(0, 2), lambda r: {'x': r4(r[0] - S[0]), 'y': r4(r[1] - S[1])}), ('rotate', slice(2, 3), lambda r: {'value': r4(r[0] - S[2])}), ('scale', slice(3, 5), lambda r: {'x': r4(r[0]), 'y': r4(r[1])}), ('shear', slice(5, 6), lambda r: {'y': r4(r[0])})):
            x = v[:, sl]; ref = np.array(S[sl]) if key in ('translate', 'rotate') else np.array([1, 1]) if key == 'scale' else np.array([0])
            if np.max(np.abs(x - ref)) < (.05 if key != 'scale' else 5e-4): continue
            tl[key] = [{**({'time': r4(times[i])} if i else {}), **fmt(x[i])} for i in reduce(x, TOL[sl])]
        if tl: out[b] = tl
    return out
animations = {}; base_v = {}
for (k, st), vd in ANIM.items():
    if vd is None: continue
    V, dur = vd
    gs = [g for g in GEAR if k in GEAR[g]['kinds']]
    if k == BASEK: animations[st] = {'bones': timelines(V, dur, gs)}; base_v[st] = V; continue
    b = base_v.get(st if not st.startswith('throw_') else st[6:]); nr = len(BN) * 6
    rig_same = b is not None and b.shape[0] == V.shape[0] and np.max(np.abs(b[:, :nr] - V[:, :nr])[:, [c for c in range(nr) if c % 6 == 2]]) < .6 and np.max(np.abs(b[:, :nr] - V[:, :nr])[:, [c for c in range(nr) if c % 6 in (0, 1)]]) < .8
    tl = timelines(V, dur, gs); gear_static = not any(n.startswith('g_') for n in tl)
    if not (rig_same and gear_static): animations[f'{k}/{st}'] = {'bones': tl}
sk = {'skeleton': {'hash': RIG + '-clean', 'spine': '4.2.43', 'x': -400, 'y': -50, 'width': 800, 'height': 700, 'images': './images/', 'audio': '', 'fps': 30}, 'bones': bones, 'slots': slots, 'skins': skins, 'animations': animations}
(OUT/f'{RIG}.json').write_text(json.dumps(sk, ensure_ascii=False, separators=(',', ':')))
print('anims', sorted(animations), 'skins', [s['name'] for s in skins], 'KB', (OUT/f'{RIG}.json').stat().st_size // 1024)
