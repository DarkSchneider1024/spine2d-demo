"""把遊戲騎士錄下來的每格部件，整理成有父子階層、可在 Spine 編輯器改的骨架。
用法：python3 build_knight.py <錄影資料夾> <遊戲 hong-plaza 資料夾> <輸出資料夾>
"""
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image
REC, GAME, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]); OUT.mkdir(parents=True, exist_ok=True)
META = json.loads((GAME/'art/meta.json').read_text()); PJ = json.loads((GAME/'art/pose/pose.json').read_text())
LJ = json.loads((GAME/'art/walk/legs.json').read_text())['knight']; BJ = json.loads((GAME/'art/bone/bone.json').read_text())
H = 330; KH = META['knight']['knight'][3]; SG = H / KH            # 遊戲把騎士畫成 330px 高；骨架單位＝原圖 px
FOOT = META['knight']['pivot']['foot']; WK = META['walk']['knight']
NX, NY = 26, 30
F = np.diag([1.0, -1.0, 1.0])
def M3(m): return np.array([[m[0], m[2], m[4]], [m[1], m[3], m[5]], [0, 0, 1.0]])
def Tr(x, y): return np.array([[1, 0, x], [0, 1, y], [0, 0, 1.0]])
def Sc(x, y): return np.array([[x, 0, 0], [0, y, 0], [0, 0, 1.0]])
def sp(B, bx, by): return F @ Sc(1 / SG, 1 / SG) @ Tr(-bx, -by) @ B @ F      # 畫面座標 → Spine（y 朝上、骨架單位）
def dec(L):
    a, b, c, d = L[0, 0], L[0, 1], L[1, 0], L[1, 1]
    r = math.degrees(math.atan2(c, a)); sx = math.hypot(a, c); r2 = math.degrees(math.atan2(d, b)); sy = math.hypot(b, d)
    sh = (r2 - r - 90 + 180) % 360 - 180
    return dict(x=L[0, 2], y=L[1, 2], r=r, sx=sx, sy=sy, shy=sh)
IMGSZ = {}
def isz(n):
    if n not in IMGSZ:
        p = {'kn_n_arm_u': 'art/bone/n_arm_u.webp', 'kn_n_arm_f': 'art/bone/n_arm_f.webp', 'kn_n_arm_h': 'art/bone/n_arm_h.webp', 'wl_knight_f': 'art/walk/knight_f.webp', 'wl_knight_n': 'art/walk/knight_n.webp'}.get(n, f'art/{n}.webp')
        IMGSZ[n] = (GAME/p, Image.open(GAME/p).size)
    return IMGSZ[n]
# 每個部件：關節在自己圖上的位置（px）
def pivots():
    P = {}
    for k in ('k_leg_b', 'k_leg_f'):
        w, h = isz(k)[1]; bx, by, bw, bh = WK[k]['box']; f = lambda p: ((p[0] - bx) * w / bw, (p[1] - by) * h / bh)
        P[k] = dict(hip=f(WK[k]['hip']), knee=f(WK[k]['knee']))
    for q in ('f', 'n'): P['wl_knight_' + q] = dict(hip=tuple(LJ[q]['hip']), knee=tuple(LJ[q]['knee']))
    A = BJ['n_arm']; o = lambda n: BJ[n]['o']
    P['kn_n_arm_u'] = (A['p'][0] - o('n_arm_u')[0], A['p'][1] - o('n_arm_u')[1])
    P['kn_n_arm_f'] = (A['e'][0] - o('n_arm_f')[0], A['e'][1] - o('n_arm_f')[1])
    P['kn_n_arm_h'] = (A['wr'][0] - o('n_arm_h')[0], A['wr'][1] - o('n_arm_h')[1])
    return P
PIV = pivots()
LEG = {'k_leg_b': 'leg_b', 'k_leg_f': 'leg_f', 'wl_knight_f': 'leg_b', 'wl_knight_n': 'leg_f'}
ARM = {'kn_n_arm_u': ('arm_u', 'hip'), 'kn_n_arm_f': ('arm_f', 'arm_u'), 'kn_n_arm_h': ('arm_h', 'arm_f')}
BONES = [('root', None), ('body', 'root'), ('hip', 'body'), ('leg_b_thigh', 'hip'), ('leg_b_shin', 'leg_b_thigh'), ('leg_f_thigh', 'hip'), ('leg_f_shin', 'leg_f_thigh'), ('arm_u', 'hip'), ('arm_f', 'arm_u'), ('arm_h', 'arm_f'), ('pose', 'root')]
PARENT = dict(BONES)
CROP = {}                                                          # (圖, 'thigh'/'shin') → 剪裁的列範圍（圖上 px）
def frame_bones(fr):
    """一格 → {骨頭: Spine 世界矩陣}、{布料: 骨頭座標的頂點}、這格用的腿"""
    bx, by = fr['b']['x'], fr['b']['y']; W = {'root': np.eye(3)}; mesh = {}; legs = set()
    for o in fr['items']:
        n = o['n']; M = M3(o['M'])
        if n == 'k_cape': W['body'] = sp(M @ Tr(*FOOT), bx, by); mesh['k_cape'] = (M, o['mesh'])
        elif n == 'k_top': W['hip'] = sp(M @ Tr(*FOOT), bx, by); mesh['k_top'] = (M, o['mesh'])
    for o in fr['items']:
        n = o['n']
        if n in LEG:
            M = M3(o['M']); w, h = isz(n)[1]; ys = [p[1] for p in o['p']]; part = 'thigh' if min(ys) < 1 else 'shin'
            lo, hi = max(0, min(ys)), min(h, max(ys)); CROP.setdefault((n, part), (lo, hi)); legs.add(n)
            pv = PIV[n]['hip' if part == 'thigh' else 'knee']
            k = math.hypot(*sp(M, bx, by)[:2, 0]) / math.hypot(*W['hip'][:2, 0])          # 圖上 1px ＝ 骨架幾單位
            W[f"{LEG[n]}_{part}"] = sp(M @ Tr(*pv), bx, by) @ Sc(1 / k, 1 / k)
        elif n in ARM:
            W[ARM[n][0]] = sp(M3(o['M']) @ Tr(*PIV[n]), bx, by)
    loc = {}
    for b, p in BONES:
        if b in W and (p is None or p in W): loc[b] = dec(np.linalg.inv(W[p]) @ W[b]) if p else dec(W[b])
    # 布料頂點 → 所屬骨頭的座標（y 朝上）
    mv = {}
    for k, (M, v) in mesh.items():
        bone = 'body' if k == 'k_cape' else 'hip'; Bw = W[bone]; inv = np.linalg.inv(Bw)
        arr = np.array(v, float).reshape(-1, 2); scr = (M @ np.c_[arr, np.ones(len(arr))].T)
        spc = F @ Sc(1 / SG, 1 / SG) @ Tr(-bx, -by) @ scr          # 點的換算：右邊的 F 不作用在點上
        lv = (inv @ spc).T[:, :2]; mv[k] = lv
    return loc, mv, legs
# 粗網格：從 27×31 的布料網格取樣
CI = [0, 3, 6, 9, 12, 15, 18, 21, 24, 26]; CJ = list(range(0, NY + 1, 3))
def coarse_idx(): return [j * (NX + 1) + i for j in CJ for i in CI]
def hull_order():
    nc, nr = len(CI), len(CJ); per = [(0, c) for c in range(nc)] + [(r, nc - 1) for r in range(1, nr)] + [(nr - 1, c) for c in range(nc - 2, -1, -1)] + [(r, 0) for r in range(nr - 2, 0, -1)]
    inner = [(r, c) for r in range(1, nr - 1) for c in range(1, nc - 1)]; order = per + inner
    return order, len(per)
ORDER, HULL = hull_order(); NC = len(CI)
def mesh_setup(k):
    x, y, w, h = META['knight'][k] if k == 'k_cape' else WK['k_top']['box']
    if k == 'k_cape': x, y, w, h = META['knight']['k_cape']
    uv, vs = [], []
    for r, c in ORDER:
        i, j = CI[c], CJ[r]; uv += [i / NX, j / NY]; vs += [x + i / NX * w - FOOT[0], -(y + j / NY * h - FOOT[1])]
    pos = {rc: n for n, rc in enumerate(ORDER)}; tri = []
    for r in range(len(CJ) - 1):
        for c in range(NC - 1):
            a, b, d, e = pos[(r, c)], pos[(r, c + 1)], pos[(r + 1, c)], pos[(r + 1, c + 1)]; tri += [a, b, d, b, e, d]
    return dict(uv=uv, v=np.array(vs).reshape(-1, 2), tri=tri, w=w, h=h)
MS = {k: mesh_setup(k) for k in ('k_cape', 'k_top')}
CIDX = coarse_idx(); RC = {(r, c): CIDX[r * NC + c] for r in range(len(CJ)) for c in range(NC)}
def mesh_pick(lv): return np.array([lv[RC[rc]] for rc in ORDER])
# ── 讀錄影，算每格的區域值 ──
def load(id):
    Fs = json.loads((REC/f'{id}.json').read_text()); out = []
    for fr in Fs:
        loc, mv, legs = frame_bones(fr); out.append(dict(t=fr['t'], loc=loc, mesh={k: mesh_pick(v) for k, v in mv.items()}, legs=legs))
    return out
def unwrap(vals): return list(np.degrees(np.unwrap(np.radians(vals))))
def loop_fix(fr, T, XF):
    """錄了 T+XF 秒；把尾巴疊回開頭，做成長 T 的無縫循環，回傳 [(t, 值)]"""
    ts = np.array([f['t'] for f in fr]); n = int(round(T * 30)); res = []
    def at(t):
        i = int(np.clip(np.searchsorted(ts, t) - 1, 0, len(ts) - 2)); u = (t - ts[i]) / (ts[i + 1] - ts[i]); return i, min(1, max(0, u))
    return ts, n, at
def blend(a, b, w): return a * (1 - w) + b * w
def series(fr, T, XF, get):
    """get(f) → 數值向量（角度已展開）；回傳每 1/30 秒的循環值"""
    vals = np.array([get(f) for f in fr], float); ts = np.array([f['t'] for f in fr]); n = int(round(T * 30)); out = []
    def at(t): return np.array([np.interp(t, ts, vals[:, j]) for j in range(vals.shape[1])])
    for i in range(n + 1):
        t = i / 30
        if t < XF - 1e-9: w = t / XF; out.append(blend(at(t + T), at(t), w))
        elif i == n: out.append(at(T))
        else: out.append(at(t))
    return np.array(out)
SETUP = None
def parts_anim(id, T, XF, walk=False):
    fr = load(id); A = {'bones': {}, 'slots': {}, 'deform': {}}; S = SETUP
    for b, _ in BONES:
        if b in ('root', 'pose') or b not in fr[0]['loc']: continue
        rot = unwrap([f['loc'][b]['r'] for f in fr])
        for f, r in zip(fr, rot): f['loc'][b]['r'] = r
        v = series(fr, T, XF, lambda f: [f['loc'][b][q] for q in ('x', 'y', 'r', 'sx', 'sy', 'shy')])
        A['bones'][b] = v
    for k in ('k_cape', 'k_top'):
        A['deform'][k] = series(fr, T, XF, lambda f: f['mesh'][k].reshape(-1))
    A['legs'] = 'walk' if walk else 'stand'; A['T'] = T
    return A
# ── 縮減關鍵影格：線性插值誤差在容許範圍內就拿掉 ──
def reduce(vals, tol):
    n = len(vals); keep = [0, n - 1]
    def rec(a, b):
        if b - a < 2: return
        t = np.arange(a, b + 1); u = (t - a) / (b - a); lin = vals[a][None] * (1 - u[:, None]) + vals[b][None] * u[:, None]
        err = np.max(np.abs(vals[a:b + 1] - lin) / tol, axis=1); i = int(np.argmax(err))
        if err[i] > 1: keep.append(a + i); rec(a, a + i); rec(a + i, b)
    rec(0, n - 1); return sorted(set(keep))
def r4(x): return round(float(x), 3)
# ── 組骨架 ──
idle = load('idle'); f0 = idle[0]['loc']
def first_loop_value(A, b, i=0): return A['bones'][b][i]
IDLE = None
def build():
    global SETUP
    wm = json.loads((REC/'walk_meta.json').read_text())
    anims = {}
    IA = parts_anim('idle', 4, .6)
    # 骨頭的預設姿勢＝待機第 0 格
    bones = []
    for b, p in BONES:
        o = {'name': b}
        if p: o['parent'] = p
        if b in IA['bones']:
            x, y, r, sx, sy, shy = IA['bones'][b][0]; o.update(x=r4(x), y=r4(y), rotation=r4(r))
            if abs(sx - 1) > 1e-3: o['scaleX'] = r4(sx)
            if abs(sy - 1) > 1e-3: o['scaleY'] = r4(sy)
            if abs(shy) > 1e-2: o['shearY'] = r4(shy)
        bones.append(o)
    SETUP = {o['name']: o for o in bones}
    parts = {'idle': IA, 'rest': parts_anim('rest', 4, .6), 'stagger': parts_anim('stagger', 4, .6), 'walk': parts_anim('walk', wm['T'], .6, walk=True)}
    return bones, parts, wm
bones, parts, wm = build()
# ── 圖：裁腿、打包圖集 ──
regions = {}                                                          # 名稱 → (PIL 圖, 關節 px, 圖上 1px＝骨架幾單位)
def addimg(name, im): regions[name] = im
for (n, part), (lo, hi) in CROP.items():
    path, (w, h) = isz(n); im = Image.open(path).convert('RGBA'); lo_i, hi_i = int(math.floor(lo)), int(math.ceil(hi)); addimg(f"{LEG[n]}_{part}_{'walk' if n.startswith('wl') else 'stand'}", (im.crop((0, lo_i, w, hi_i)), n, part, lo_i))
for n in ('k_cape', 'k_top', 'kn_n_arm_u', 'kn_n_arm_f', 'kn_n_arm_h'):
    path, _ = isz(n); regions[n] = (Image.open(path).convert('RGBA'), n, None, 0)
POSES = ['knight_wind', 'knight_mid1', 'knight_cut1', 'knight_mid2', 'knight_cut2', 'knight_mid3', 'knight_cut3', 'ko_knight']
for k in POSES: regions['ps_' + k] = (Image.open(GAME/f'art/pose/{k}.webp').convert('RGBA'), k, 'pose', 0)
def pack(items, S=2048, pad=4):
    pages = []; cur = None
    for name, im in sorted(items, key=lambda t: -t[1].size[1]):
        w, h = im.size
        placed = False
        for pg in pages:
            x, y, rh = pg['cur']
            if x + w + pad > S: x, y, rh = 0, y + rh + pad, 0
            if y + h + pad <= S: pg['pos'][name] = (x, y, w, h); pg['img'].paste(im, (x, y)); pg['cur'] = (x + w + pad, y, max(rh, h)); placed = True; break
        if not placed:
            pg = {'img': Image.new('RGBA', (S, S)), 'pos': {}, 'cur': (0, 0, 0)}; pages.append(pg); pg['pos'][name] = (0, 0, w, h); pg['img'].paste(im, (0, 0)); pg['cur'] = (w + pad, 0, h)
    return pages
pages = pack([(k, v[0]) for k, v in regions.items()])
atlas = []
for i, pg in enumerate(pages):
    ys = [y + h for (x, y, w, h) in pg['pos'].values()]; hh = 1 << max(8, int(math.ceil(math.log2(max(ys) + 2)))); img = pg['img'].crop((0, 0, 2048, min(2048, hh)))
    fn = 'knight.webp' if i == 0 else f'knight_{i + 1}.webp'; img.save(OUT/fn, 'WEBP', quality=92, method=6)
    atlas += [fn, f'size: {img.size[0]},{img.size[1]}', 'filter: Linear,Linear']
    for n, (x, y, w, h) in pg['pos'].items(): atlas += [n, f'bounds: {x},{y},{w},{h}']
    atlas.append('')
(OUT/'knight.atlas').write_text('\n'.join(atlas))
# ── 附件 ──
def region(name, px, py, iw, ih, k):
    return {'x': r4((iw / 2 - px) * k), 'y': r4(-(ih / 2 - py) * k), 'width': iw, 'height': ih, **({'scaleX': r4(k), 'scaleY': r4(k)} if abs(k - 1) > 1e-4 else {})}
def legk(n):
    if n.startswith('wl'):
        q = n[-1]; L = FOOT[1] - 292; return L / (LJ[q]['foot'][1] - LJ[q]['hip'][1])
    w, h = isz(n)[1]; return WK[n]['box'][2] / w
skin = {}
SLOTS = [('cape', 'body', 'k_cape'), ('leg_b_shin', 'leg_b_shin', 'leg_b_shin_stand'), ('leg_b_thigh', 'leg_b_thigh', 'leg_b_thigh_stand'), ('leg_f_shin', 'leg_f_shin', 'leg_f_shin_stand'), ('leg_f_thigh', 'leg_f_thigh', 'leg_f_thigh_stand'), ('top', 'hip', 'k_top'), ('arm_u', 'arm_u', 'kn_n_arm_u'), ('arm_f', 'arm_f', 'kn_n_arm_f'), ('arm_h', 'arm_h', 'kn_n_arm_h'), ('pose', 'pose', None)]
for name, (im, src, part, lo) in regions.items():
    iw, ih = im.size
    if name in ('k_cape', 'k_top'):
        m = MS[name]; skin.setdefault('cape' if name == 'k_cape' else 'top', {})[name] = {'type': 'mesh', 'uvs': [r4(u) for u in m['uv']], 'triangles': m['tri'], 'vertices': [r4(v) for v in m['v'].reshape(-1)], 'hull': HULL, 'width': iw, 'height': ih}
    elif name.startswith('kn_n_arm'):
        px, py = PIV[name]; skin.setdefault(name[5:].replace('n_', '', 0).replace('n_arm', 'arm'), {})
        skin.setdefault({'kn_n_arm_u': 'arm_u', 'kn_n_arm_f': 'arm_f', 'kn_n_arm_h': 'arm_h'}[name], {})[name] = region(name, px, py, iw, ih, 1)
    elif part in ('thigh', 'shin'):
        px, py = PIV[src]['hip' if part == 'thigh' else 'knee']; skin.setdefault(f"{LEG[src]}_{part}", {})[name] = region(name, px, py - lo, iw, ih, legk(src))
    elif part == 'pose':
        m = PJ[src]
        if src.startswith('ko_'): s = H * m.get('len', 1.05) / m['w']; k = s / SG; skin.setdefault('pose', {})[name] = region(name, m['w'] / 2, m['fy'], iw, ih, k)
        else: s = H / m['hh']; k = s / SG; skin.setdefault('pose', {})[name] = region(name, m['fx'], m['fy'], iw, ih, k)
for k in [k for k in skin if k.startswith('n_arm') or k.startswith('arm_u') and False]: pass
skin = {k: v for k, v in skin.items() if k in {s[0] for s in SLOTS}}
# ── 動畫 ──
TOL = dict(x=.25, y=.25, r=.12, sx=.002, sy=.002, shy=.1)
def bone_tl(v, b):
    S = SETUP[b]; base = [S.get('x', 0), S.get('y', 0), S.get('rotation', 0), S.get('scaleX', 1), S.get('scaleY', 1), S.get('shearY', 0)]; out = {}
    tr = v[:, 0:2]; keep = reduce(tr, np.array([TOL['x'], TOL['y']]))
    if np.max(np.abs(tr - base[:2])) > .05: out['translate'] = [{**({'time': r4(i / 30)} if i else {}), 'x': r4(tr[i, 0] - base[0]), 'y': r4(tr[i, 1] - base[1])} for i in keep]
    ro = v[:, 2:3]; keep = reduce(ro, np.array([TOL['r']]))
    if np.max(np.abs(ro - base[2])) > .05: out['rotate'] = [{**({'time': r4(i / 30)} if i else {}), 'value': r4(ro[i, 0] - base[2])} for i in keep]
    sc = v[:, 3:5]; keep = reduce(sc, np.array([TOL['sx'], TOL['sy']]))
    if np.max(np.abs(sc - base[3:5])) > 5e-4: out['scale'] = [{**({'time': r4(i / 30)} if i else {}), 'x': r4(sc[i, 0] / base[3]), 'y': r4(sc[i, 1] / base[4])} for i in keep]
    sh = v[:, 5:6]; keep = reduce(sh, np.array([TOL['shy']]))
    if np.max(np.abs(sh - base[5])) > .05: out['shear'] = [{**({'time': r4(i / 30)} if i else {}), 'y': r4(sh[i, 0] - base[5])} for i in keep]
    return out
def deform_tl(v, k):
    base = MS[k]['v'].reshape(-1); d = v - base[None]; keep = reduce(d, np.full(d.shape[1], .4))
    return [{**({'time': r4(i / 30)} if i else {}), 'vertices': [r4(x) for x in d[i]]} for i in keep]
PART_SLOTS = [s for s in SLOTS if s[0] != 'pose']
def vis(legs):
    sl = {'pose': {'attachment': [{'name': None}]}}
    for s, _, a in PART_SLOTS:
        if s.startswith('leg'): sl[s] = {'attachment': [{'name': f"{s}_{legs}"}]}
        else: sl[s] = {'attachment': [{'name': a}]}
    return sl
animations = {}
for id, A in parts.items():
    an = {'slots': vis(A['legs']), 'bones': {b: tl for b, v in A['bones'].items() if (tl := bone_tl(v, b))}, 'attachments': {'default': {'cape': {'k_cape': {'deform': deform_tl(A['deform']['k_cape'], 'k_cape')}}, 'top': {'k_top': {'deform': deform_tl(A['deform']['k_top'], 'k_top')}}}}}
    animations[id] = an
def hidden(att):
    sl = {s: {'attachment': [{'name': None}]} for s, _, _ in PART_SLOTS}; sl['pose'] = {'attachment': att}; return sl
# 換圖：wind 出手前（一直微抖）、cutN 出刀（先 0.075 秒過渡圖，再換圖彈一下）、ko 倒地
def squash(t0, n=8, T=.13):
    return [(t0 + T * i / n, (1 - i / n) ** 2) for i in range(n + 1)]
def sq_keys(pts, extra=()):
    return [{**({'time': r4(t)} if t else {}), 'x': r4(1 + .07 * e), 'y': r4(1 - .05 * e)} for t, e in pts]
Tw = 2 * math.pi / 46
wind_x = [{**({'time': r4(i * Tw / 8)} if i else {}), 'x': r4(math.sin(46 * (i * Tw / 8)) * 1.6 / SG), 'y': 0} for i in range(int(2.0 / (Tw / 8)) + 1)]
animations['wind'] = {'slots': hidden([{'name': 'ps_knight_wind'}]), 'bones': {'pose': {'translate': wind_x, 'scale': sq_keys(squash(0)) + [{'time': 2, 'x': 1, 'y': 1}]}}}
for n in (1, 2, 3):
    animations[f'cut{n}'] = {'slots': hidden([{'name': f'ps_knight_mid{n}'}, {'time': .075, 'name': f'ps_knight_cut{n}'}]), 'bones': {'pose': {'scale': [{'x': 1, 'y': 1}, {'time': .0749, 'x': 1, 'y': 1}] + sq_keys(squash(.075)) + [{'time': .5, 'x': 1, 'y': 1}]}}}
ko = [(i / 30, math.sin(min(1, i / 9) * math.pi) * .06 if i < 9 else 0) for i in range(10)]
animations['ko'] = {'slots': hidden([{'name': 'ps_ko_knight'}]), 'bones': {'pose': {'scale': [{**({'time': r4(t)} if t else {}), 'x': r4(1 + b), 'y': r4(1 - 1.6 * b)} for t, b in ko] + [{'time': 1.2, 'x': 1, 'y': 1}]}}}
slots = [{'name': s, 'bone': b, **({'attachment': a} if a else {})} for s, b, a in SLOTS]
sk = {'skeleton': {'hash': 'knight-clean', 'spine': '4.2.43', 'x': -700, 'y': -60, 'width': 1400, 'height': 900, 'images': './images/', 'audio': ''}, 'bones': bones, 'slots': slots, 'skins': [{'name': 'default', 'attachments': skin}], 'animations': animations}
# 給遊戲的附加資訊：遊戲畫騎士的高度、走路基準速度
sk['skeleton']['fps'] = 30
(OUT/'knight.json').write_text(json.dumps(sk, ensure_ascii=False, separators=(',', ':')))


print('bones', len(bones), 'slots', len(slots), 'regions', len(regions), 'pages', len(pages), 'json KB', (OUT/'knight.json').stat().st_size // 1024, {k: sum(len(t) for tl in a.get('bones', {}).values() for t in tl.values()) for k, a in animations.items()})
