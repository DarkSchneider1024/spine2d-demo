"""Build 紅 (hong) as a Spine 4.2 skeleton: hong.json + hong.atlas + hong*.png + hong.turn.json.

Front-view rig made from the NB3 parts and the 2K PSD layers (1662x2496 canvas, aligned to the base drawing).
- Bones: root > hip > (skirt > skirt_hem), (spine_upper > chest > shoulders > elbows > wrists, head > ...)
- Weighted meshes: torso (hip-pinned waist / upper body / chest), arms (shoulder / elbow / wrist),
  skirt (waist / hem), back hair and side locks (bone chains with physics constraints).
- 2.5D paper fold: the face and the bangs are weighted to a 3x4 grid of fold bones (soft-crease tent weights).
  Turning moves the centre column more than the edges (fold along the vertical centre line) and the middle row
  more than the top/bottom rows (fold along the horizontal line through the eyes). Each layer has a depth, so
  front layers (bangs, brows, pupils) move more than the face and the back hair moves the other way.
- Eyes: the same six-layer split as the Inochi2D 紅 (眼白 sclera, 虹膜 iris, 眼高光 hi, 下睫毛 lower_lash,
  上眼影紅尾 wing, 上睫毛 upper_lash), drawn in the same order. The iris and the highlight are clipped by the
  eye white (a clipping attachment that follows the eye white), like the Inochi2D mask.
  Blink, 眼睛變大 (上吊眼) and 果凍眼 reuse the Inochi2D deforms (ino_eye_fields.json, from ino_eye_fields.py).
- Animations: idle, touch, head_turn, blink, big_eyes, jelly_eyes, eyes_closed and the shared actions.
Usage: build_hong_spine.py <layers dir> <out dir>
"""
import json, math, sys
from pathlib import Path
import numpy as np
import cv2
from PIL import Image
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator

LAY = Path(sys.argv[1]); OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
CX, FOOT = 831.0, 2436.0
def W(x, y): return (x - CX, FOOT - y)              # canvas px -> Spine world (y up, feet at 0)
def sstep(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def r(v, n=2): return round(float(v), n)

# ---------------- bones (setup rotation 0 everywhere: world = translation only) ----------------
bones, BW, BR = [], {}, {}                            # BW: world position (Spine coords), BR: world rotation (deg)
def rot(vx, vy, deg):
    c, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return vx * c - vy * s_, vx * s_ + vy * c
def bone(name, parent, x, y, wrot=0.0, length=0):
    wx, wy = W(x, y); BW[name] = (wx, wy); BR[name] = wrot
    b = {'name': name}
    if parent:
        px, py = BW[parent]; lx, ly = rot(wx - px, wy - py, -BR[parent])
        b['parent'] = parent; b['x'] = r(lx); b['y'] = r(ly)
        if wrot != BR[parent]: b['rotation'] = r(wrot - BR[parent])
    if length: b['length'] = r(length)
    bones.append(b); return name
def to_local(b, wx, wy):
    bx, by = BW[b]; return rot(wx - bx, wy - by, -BR[b])
bone('root', None, CX, FOOT)
bone('hip', 'root', 831, 1072)
bone('skirt', 'hip', 831, 1072); bone('skirt_hem', 'skirt', 831, 1392)
bone('waist', 'hip', 831, 1072)
bone('spine_upper', 'hip', 831, 1072)
bone('chest', 'spine_upper', 831, 760)
SH = {'R': (690, 660), 'L': (972, 660)}; EL = {'R': (548, 1000), 'L': (1114, 1000)}; WR = {'R': (440, 1250), 'L': (1224, 1250)}
for s in 'RL':
    bone(f'shoulder_{s}', 'chest', *SH[s]); bone(f'elbow_{s}', f'shoulder_{s}', *EL[s]); bone(f'wrist_{s}', f'elbow_{s}', *WR[s])
bone('head', 'chest', 831, 560)
HC = (831.0, 428.0); HW, HH = 150.0, 175.0
COLS = {'L': -1, 'C': 0, 'R': 1}; ROWS = {'T': -1, 'M': 0, 'B': 1, 'X': 2.2}   # L/R here = viewer left/right
DEPTH = {'face': 1.0, 'bangs': 1.3}
for g in DEPTH:
    for rn, rv in ROWS.items():
        for cn, cv in COLS.items():
            bone(f'fold_{g}_{cn}{rn}', 'head', HC[0] + cv * HW, HC[1] + rv * HH)
EYE_C = {}
for s in 'RL':
    a = np.array(Image.open(LAY / f'sclera_{s}.png').getchannel('A')); ys, xs = np.nonzero(a > 32)
    EYE_C[s] = (float(xs.mean()), float(ys.mean()))
    bone(f'eye_{s}', 'head', *EYE_C[s]); bone(f'pupil_{s}', f'eye_{s}', *EYE_C[s])
    a = np.array(Image.open(LAY / f'brow_{s}.png').getchannel('A')); ys, xs = np.nonzero(a > 32)
    bone(f'brow_{s}', 'head', float(xs.mean()), float(ys.mean()))
HB = [430, 700, 950, 1200]
for i, y in enumerate(HB): bone(f'hair_back_{i}', 'head' if i == 0 else f'hair_back_{i-1}', 831, y, -90, (HB[i+1] if i < 3 else 1300) - y)
SL = {'R': 728.0, 'L': 937.0}; SY = [440, 640, 830]
for s in 'RL':
    for i, y in enumerate(SY): bone(f'side_{s}_{i}', 'head' if i == 0 else f'side_{s}_{i-1}', SL[s], y, -90, (SY[i+1] if i < 2 else 900) - y)
BI = {b['name']: i for i, b in enumerate(bones)}

# ---------------- textures: crop each layer, pack into atlas pages ----------------
crops = {}
def crop(layer):
    im = Image.open(LAY / f'{layer}.png').convert('RGBA'); a = np.array(im)
    ys, xs = np.nonzero(a[:, :, 3] >= 16)
    x0, y0 = max(0, xs.min() - 3), max(0, ys.min() - 3); x1, y1 = min(im.width, xs.max() + 4), min(im.height, ys.max() + 4)
    c = a[y0:y1, x0:x1].copy(); c[c[:, :, 3] < 6] = 0
    crops[layer] = (Image.fromarray(c, 'RGBA'), x0, y0)
    return x0, y0, x1 - x0, y1 - y0

# ---------------- meshes ----------------
def grid(x0, y0, w, h, cell):
    cols, rows = max(2, round(w / cell)), max(2, round(h / cell))
    pts = {(c, rr): (x0 + c / cols * w, y0 + rr / rows * h) for rr in range(rows + 1) for c in range(cols + 1)}
    hull = [(c, 0) for c in range(cols + 1)] + [(cols, rr) for rr in range(1, rows + 1)] + \
           [(c, rows) for c in range(cols - 1, -1, -1)] + [(0, rr) for rr in range(rows - 1, 0, -1)]
    inner = [(c, rr) for rr in range(1, rows) for c in range(1, cols)]
    order = hull + inner; idx = {k: i for i, k in enumerate(order)}
    tris = []
    for rr in range(rows):
        for c in range(cols):
            a, b, cc, d = idx[(c, rr)], idx[(c + 1, rr)], idx[(c, rr + 1)], idx[(c + 1, rr + 1)]
            tris += [a, b, cc, b, d, cc]
    px = np.array([pts[k] for k in order]); uv = np.array([((p[0] - x0) / w, (p[1] - y0) / h) for p in px])
    return px, uv, tris, len(hull)

slots, skin, MESH = [], {}, {}
def attach(name, layer, slot_bone, cell, weights=None):
    """weights(px) -> list per vertex of [(bone, w), ...]; None = rigid on slot_bone."""
    x0, y0, w, h = crop(layer)
    px, uv, tris, hull = grid(x0, y0, w, h, cell)
    verts = []
    if weights is None:
        for p in px:
            lx, ly = to_local(slot_bone, *W(*p)); verts += [r(lx), r(ly)]
    else:
        for p, inf in zip(px, weights(px)):
            inf = [(b, wt) for b, wt in inf if wt > 1e-4]; tot = sum(wt for _, wt in inf)
            verts.append(len(inf))
            for b, wt in inf:
                lx, ly = to_local(b, *W(*p))
                verts += [BI[b], r(lx), r(ly), r(wt / tot, 4)]
    slots.append({'name': name, 'bone': slot_bone, 'attachment': name})
    skin[name] = {name: {'type': 'mesh', 'path': layer, 'uvs': [r(v, 5) for v in uv.ravel()], 'triangles': tris,
                         'vertices': verts, 'hull': hull, 'width': w, 'height': h}}
    MESH[name] = {'px': px, 'weighted': weights is not None, 'nverts': len(px)}

def chain(names, ys):           # weights along a vertical bone chain (linear between joints)
    def f(px):
        out = []
        for _, y in px:
            if y <= ys[0]: out.append([(names[0], 1)]); continue
            if y >= ys[-1]: out.append([(names[-1], 1)]); continue
            i = int(np.searchsorted(ys, y)) - 1; t = (y - ys[i]) / (ys[i + 1] - ys[i])
            out.append([(names[i], 1 - t), (names[i + 1], t)])
        return out
    return f
def fold_w(g):
    def f(px):
        out = []
        for x, y in px:
            u = (x - HC[0]) / HW; v = (y - HC[1]) / HH
            wc = float(sstep(1 - abs(u))); xs = [('C', wc), ('L' if u < 0 else 'R', 1 - wc)]
            if v <= 1:
                wm = float(sstep(1 - abs(v))); ys_ = [('M', wm), ('T' if v < 0 else 'B', 1 - wm)]
            else:
                t = min(1.0, (v - 1) / 1.2); ys_ = [('B', 1 - t), ('X', t)]
            out.append([(f'fold_{g}_{cn}{rn}', a * b) for cn, a in xs for rn, b in ys_])
        return out
    return f

attach('hair_back', 'hair_back', 'hair_back_0', 26, chain([f'hair_back_{i}' for i in range(4)], HB))
attach('leg_R', 'leg_R', 'root', 28); attach('leg_L', 'leg_L', 'root', 28)
def torsow(px):
    out = []
    for x, y in px:
        wp = float(sstep((y - 922) / 140))
        wc = (1 - wp) * float(np.clip((y - 560) / 60, 0, 1) * np.clip((1072 - y) / 320, 0, 1))
        out.append([('waist', wp), ('chest', wc), ('spine_upper', 1 - wp - wc)])
    return out
# waist under the skirt (NB3 torso extended 80px): drawn behind the skirt so a bend never opens a gap
def underw(px):
    out = []
    for (x, y), inf in zip(px, torsow(px)):
        ws = float(sstep((y - 1085) / 70))
        out.append([(b, w * (1 - ws)) for b, w in inf] + [('skirt', ws)])
    return out
attach('torso_under', 'torso_under', 'waist', 20, underw)
attach('skirt', 'skirt', 'skirt', 22, lambda px: [[('skirt', 1 - w), ('skirt_hem', w)] for w in
                                                    sstep((px[:, 1] - 1090) / 300) ** 1.3])
for s in 'RL':
    def armw(px, s=s):
        out = []
        for _, y in px:
            wf = float(sstep((y - (EL[s][1] - 35)) / 70)); wh = float(sstep((y - (WR[s][1] - 20)) / 40))
            out.append([(f'shoulder_{s}', 1 - wf), (f'elbow_{s}', wf * (1 - wh)), (f'wrist_{s}', wf * wh)])
        return out
    attach(f'arm_{s}', f'arm_{s}', f'shoulder_{s}', 20, armw)
# ---------------- neck backing (fills the gap under the jaw when the head turns) ----------------
def make_neck_back():
    al = lambda n: np.array(Image.open(LAY / f'{n}.png').getchannel('A')).astype(np.float32) / 255
    cover = np.maximum.reduce([al('face'), al('torso'), al('neck')])
    H_, W_ = cover.shape; yy, xx = np.mgrid[0:H_, 0:W_]
    box = (xx >= 768) & (xx <= 894) & (yy >= 480) & (yy <= 640)
    m = np.where(box, cover, 0)
    from PIL import ImageFilter
    m = np.array(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32) / 255
    t = np.clip((yy - 480) / 120.0, 0, 1)[..., None]
    top, bot = np.array([186, 118, 116]), np.array([222, 168, 158])
    rgb = top * (1 - t) + bot * t
    img = np.dstack([rgb, m[..., None] * 255]).astype(np.uint8)
    Image.fromarray(img, 'RGBA').save(LAY / 'neck_back.png')
make_neck_back()
attach('neck_back', 'neck_back', 'chest', 18)
# (the flat neck layer is replaced by the shaded backing above)
attach('torso', 'torso', 'spine_upper', 20, torsow)
attach('face', 'face', 'head', 14, fold_w('face'))
# mouth shapes (NB3 whole-face set from the other computer, cut to a feathered patch over the mouth)
MOUTHS = ['closed', 'A', 'I', 'U', 'E', 'O']
for mn in MOUTHS:
    attach(f'mouth_{mn}', f'mouth_{mn}', 'head', 12, fold_w('face'))
_ms = [sl for sl in slots if sl['name'].startswith('mouth_')]
slots[:] = [sl for sl in slots if not sl['name'].startswith('mouth_')]
slots.insert([i for i, sl in enumerate(slots) if sl['name'] == 'face'][0] + 1, {'name': 'mouth', 'bone': 'head', 'attachment': 'mouth_closed'})
skin['mouth'] = {}
for mn in MOUTHS: skin['mouth'].update(skin.pop(f'mouth_{mn}'))
EYE_PARTS = []; CLIP = {}
def clip_poly(s):
    """outline of the eye white, 1 px wider, as the clipping polygon for the iris and highlight"""
    a = (np.array(Image.open(LAY / f'sclera_{s}.png').getchannel('A')) > 24).astype(np.uint8)
    a = cv2.dilate(a, np.ones((3, 3), np.uint8))
    cs, _ = cv2.findContours(a, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cs, key=cv2.contourArea)
    return cv2.approxPolyDP(c, 0.6, True).reshape(-1, 2).astype(float)
for s in 'RL':                 # per eye, same order as the Inochi2D model: white, iris, highlight, lower lash, wing, upper lash
    for n in ['sclera', 'iris', 'hi', 'lower_lash', 'wing', 'upper_lash', 'crease']:
        if not (LAY / f'{n}_{s}.png').exists(): continue
        if n == 'iris':
            poly = clip_poly(s); CLIP[s] = poly; vs = []
            for x, y in poly: vs += [r(v) for v in to_local(f'eye_{s}', *W(x, y))]
            slots.append({'name': f'eyeclip_{s}', 'bone': f'eye_{s}', 'attachment': f'eyeclip_{s}'})
            skin[f'eyeclip_{s}'] = {f'eyeclip_{s}': {'type': 'clipping', 'end': f'hi_{s}', 'vertexCount': len(poly), 'vertices': vs,
                                                     'color': 'ce3a3aff'}}
        attach(f'{n}_{s}', f'{n}_{s}', f'pupil_{s}' if n in ('iris', 'hi') else f'eye_{s}', 6); EYE_PARTS.append(f'{n}_{s}')
for s in 'RL': attach(f'brow_{s}', f'brow_{s}', f'brow_{s}', 6)
attach('bangs', 'bangs', 'head', 14, fold_w('bangs'))
for s in 'RL': attach(f'side_{s}', f'side_{s}', f'side_{s}_0', 16, chain([f'side_{s}_{i}' for i in range(3)], SY))

# ---------------- head turn table (paper fold + parallax) ----------------
def fold_off(x, y, d, yaw, pitch):
    """screen-space offset (px, y down) of a point at the given depth, same maths as the Inochi2D rig."""
    u = (x - HC[0]) / HW; v = (y - HC[1]) / HH
    tx = sstep(1 - abs(u)); ty = sstep(1 - abs(v)); wy = sstep(1.6 - abs(v))
    dx = yaw * d * (10 + 18 * tx * wy)
    if np.sign(u) == np.sign(yaw) and yaw != 0: dx -= yaw * d * 6 * min(abs(u), 1) * np.sign(u)
    dy = -pitch * d * (6 + 11 * ty * sstep(1.6 - abs(u)))
    return float(dx), float(dy)
TURN = {}                                  # bone -> {'yp': [dx,dy] at yaw=+1, 'yn': at yaw=-1, 'p': at pitch=+1} (Spine y up)
def reg(b, x, y, d):
    a = fold_off(x, y, d, 1, 0); bneg = fold_off(x, y, d, -1, 0); c = fold_off(x, y, d, 0, 1)
    TURN[b] = {'yp': [r(a[0]), r(-a[1])], 'yn': [r(bneg[0]), r(-bneg[1])], 'p': [r(c[0]), r(-c[1])]}
for g, d in DEPTH.items():
    for rn, rv in ROWS.items():
        for cn, cv in COLS.items():
            x, y = HC[0] + cv * HW, HC[1] + rv * HH
            if rn == 'X':      # far below the face: parallax only, no fold
                TURN[f'fold_{g}_{cn}{rn}'] = {'yp': [r(10 * d), 0], 'yn': [r(-10 * d), 0], 'p': [0, r(6 * d)]}
            else: reg(f'fold_{g}_{cn}{rn}', x, y, d)
for s in 'RL':
    reg(f'eye_{s}', *EYE_C[s], 1.12)
    TURN[f'pupil_{s}'] = {'yp': [r(4.5), 0], 'yn': [r(-4.5), 0], 'p': [0, r(3.0)]}      # eyes lead the head (iris is clipped by the eye white)
    bx, by = BW[f'brow_{s}']; reg(f'brow_{s}', bx + CX, FOOT - by, 1.2)
TURN['hair_back_0'] = {'yp': [r(-6.6), 0], 'yn': [r(6.6), 0], 'p': [0, r(-2.75)]}
for s in 'RL': TURN[f'side_{s}_0'] = {'yp': [r(4.5), 0], 'yn': [r(-4.5), 0], 'p': [0, r(2.7)]}
def turn_at(b, yaw, pitch):
    t = TURN[b]; v = t['yp'] if yaw >= 0 else t['yn']; k = abs(yaw)
    return v[0] * k + t['p'][0] * pitch, v[1] * k + t['p'][1] * pitch

# ---------------- animations ----------------
TAU = 2 * math.pi
def setup_xy(b):
    return 0.0, 0.0      # Spine translate keys are offsets from the setup pose
def sample(n, dur):
    return [i * dur / n for i in range(n + 1)]
def anim_turn(times, yawf, pitchf):
    out = {}
    for b in TURN:
        sx, sy = setup_xy(b)
        out[b] = {'translate': [{'time': r(t, 4), 'x': r(sx + turn_at(b, yawf(t), pitchf(t))[0]),
                                 'y': r(sy + turn_at(b, yawf(t), pitchf(t))[1])} for t in times]}
    return out
def keys_rot(times, f): return [{'time': r(t, 4), 'value': r(f(t))} for t in times]
def merge(a, b):
    for k, v in b.items(): a.setdefault(k, {}).update(v)
    return a
# ---------------- eyes: Inochi2D deforms moved onto the Spine eye meshes ----------------
FIELDS = json.load(open(Path(__file__).resolve().parent / 'ino_eye_fields.json'))
FS, FOFF = FIELDS['S'], np.array(FIELDS['off'])
_interp = {}
def field(part, key, px):
    """offset (canvas px, y down) that the Inochi2D model gives `part` at param `key` = 1, sampled at px"""
    e = FIELDS['parts'].get(part)
    if not e or key not in e: return np.zeros((len(px), 2))
    if (part, key) not in _interp:
        V = FOFF + np.array(e['verts']).reshape(-1, 2) * FS; D = np.array(e[key]).reshape(-1, 2) * FS
        _interp[(part, key)] = (LinearNDInterpolator(V, D), NearestNDInterpolator(V, D))
    lin, near = _interp[(part, key)]
    d = lin(px); bad = np.isnan(d[:, 0]); d[bad] = near(px[bad]); return d
EYE_MESHES = [f'{n}_{s}' for s in 'RL' for n in ('sclera', 'iris', 'hi', 'lower_lash', 'wing', 'upper_lash', 'brow')]
FADE = FIELDS['opacity'].get('blink', {})          # layers that fade out as the eye shuts
_base = {}
def eye_vectors(closed=0.0, big=0.0, jelly=0.0):
    """{attachment: flat Spine-space deform} for a mix of 閉眼 / 眼睛變大 / 果凍眼"""
    out = {}
    for name in EYE_MESHES + [f'eyeclip_{s}' for s in 'RL']:
        if name.startswith('eyeclip'): part, px = f'sclera_{name[-1]}', CLIP[name[-1]]
        elif name in MESH: part, px = name, MESH[name]['px']
        else: continue
        if (name) not in _base: _base[name] = {k: field(part, k, px) for k in ('blink', 'big', 'jelly')}
        B = _base[name]; d = B['blink'] * closed + B['big'] * big + B['jelly'] * jelly
        out[name] = np.stack([d[:, 0], -d[:, 1]], 1)          # y down -> Spine y up
    return out
def eye_tracks(keys):
    """keys: [(t, closed, big, jelly)] -> (attachment deform timelines, slot colour timelines)"""
    keys = [tuple(k) + (0.0,) * (4 - len(k)) for k in keys]
    att, slt = {}, {}
    used = set()
    for t, c, bg, jl in keys:
        for name, d in eye_vectors(c, bg, jl).items():
            if np.abs(d).max() > 1e-3: used.add(name)
    for t, c, bg, jl in keys:
        vecs = eye_vectors(c, bg, jl)
        for name in used:
            k = {'time': r(t, 4)}; d = vecs[name]
            if np.abs(d).max() > 1e-3: k['vertices'] = [r(v) for v in d.ravel()]
            att.setdefault(name, {name: {'deform': []}})[name]['deform'].append(k)
        for sl in FADE:
            if sl in MESH:
                a = int(round(255 * (1 - c)))
                slt.setdefault(sl, {'rgba': []})['rgba'].append({'time': r(t, 4), 'color': f'ffffff{a:02x}'})
    if not any(k[1] > 1e-3 for k in keys): slt = {}
    return att, slt
def with_eyes(anim, keys):
    att, slt = eye_tracks(keys)
    if att: anim['attachments'] = {'default': att}
    if slt: anim['slots'] = slt
    return anim
def blink_keys(t0, closed=0.08, hold=0.06, opn=0.1):
    return [(t0, 0), (t0 + closed, 1), (t0 + closed + hold, 1), (t0 + closed + hold + opn, 0)]

anims = {}
# idle: 6 s loop
T6 = sample(36, 6.0)
idle_b = anim_turn(T6, lambda t: 0.22 * math.sin(TAU * t / 6), lambda t: 0.10 * math.sin(TAU * t / 3 + 0.6))
merge(idle_b, {
    'chest': {'translate': [{'time': r(t, 4), 'x': setup_xy('chest')[0], 'y': r(setup_xy('chest')[1] + 4.5 * (0.5 - 0.5 * math.cos(TAU * t / 3)))} for t in T6]},
    'spine_upper': {'rotate': keys_rot(T6, lambda t: -1.4 * math.sin(TAU * t / 6 - 0.5))},
    'head': {'rotate': keys_rot(T6, lambda t: -2.2 * math.sin(TAU * t / 6 + 1.2))},
    'hip': {'translate': [{'time': r(t, 4), 'x': r(setup_xy('hip')[0] + 2.5 * math.sin(TAU * t / 6)), 'y': setup_xy('hip')[1]} for t in T6]},
    'shoulder_R': {'rotate': keys_rot(T6, lambda t: -3.0 * math.sin(TAU * t / 6))},
    'shoulder_L': {'rotate': keys_rot(T6, lambda t: 3.0 * math.sin(TAU * t / 6 + 0.4))},
    'elbow_R': {'rotate': keys_rot(T6, lambda t: -(7 + 3 * math.sin(TAU * t / 6 - 0.8)))},
    'elbow_L': {'rotate': keys_rot(T6, lambda t: 7 + 3 * math.sin(TAU * t / 6 - 0.3))},
    'wrist_R': {'rotate': keys_rot(T6, lambda t: -4 * math.sin(TAU * t / 6 - 1.8))},
    'wrist_L': {'rotate': keys_rot(T6, lambda t: 4 * math.sin(TAU * t / 6 - 1.4))},
})
anims['idle'] = with_eyes({'bones': idle_b}, blink_keys(2.2))
# head_turn: the paper-fold loop, 5 s
T5 = sample(40, 5.0)
yawf = lambda t: 0.85 * math.sin(TAU * t / 5); pitchf = lambda t: 0.45 * math.sin(TAU * t / 2.5)
turn_b = anim_turn(T5, yawf, pitchf)
merge(turn_b, {'spine_upper': {'rotate': keys_rot(T5, lambda t: -1.8 * math.sin(TAU * t / 5 - 0.35))},
               'head': {'rotate': keys_rot(T5, lambda t: 3.5 * math.sin(TAU * t / 5))}})
anims['head_turn'] = with_eyes({'bones': turn_b}, blink_keys(1.25))
# touch: 2.4 s flinch
def lerp_keys(pts, n=24, dur=2.4):
    ts = sample(n, dur); fs = [p[0] for p in pts]; vs = [p[1] for p in pts]
    return ts, (lambda t: float(np.interp(t, fs, vs)))
ts, yawk = lerp_keys([(0, 0), (0.2, 0.45), (0.8, 0.3), (1.6, -0.1), (2.4, 0)])
_, pitk = lerp_keys([(0, 0), (0.2, 0.35), (1.0, 0.15), (2.4, 0)])
touch_b = anim_turn(ts, yawk, pitk)
def rk(pts): return [{'time': r(t, 4), 'value': r(v)} for t, v in pts]
merge(touch_b, {
    'head': {'rotate': rk([(0, 0), (0.2, 8), (0.6, 5), (1.3, -2.5), (2.4, 0)])},
    'spine_upper': {'rotate': rk([(0, 0), (0.25, -2.5), (1.0, -1.2), (2.4, 0)])},
    'shoulder_R': {'rotate': rk([(0, 0), (0.25, 12), (1.3, 7), (2.4, 0)])},
    'shoulder_L': {'rotate': rk([(0, 0), (0.25, -12), (1.3, -7), (2.4, 0)])},
    'elbow_R': {'rotate': rk([(0, -7), (0.3, -30), (1.5, -20), (2.4, -7)])},
    'elbow_L': {'rotate': rk([(0, 7), (0.3, 30), (1.5, 20), (2.4, 7)])},
})
anims['touch'] = with_eyes({'bones': touch_b}, blink_keys(0.02, 0.06, 0.1, 0.12))
anims['blink'] = with_eyes({}, blink_keys(0.0))
# 眼睛變大 (Inochi2D 表情/上吊眼): eyes open wider, iris + highlight grow 24 %, lids and brows lift at the outer corners
BIG = Kf_ = None
def _kf(keys):
    def f(u):
        if u <= keys[0][0]: return keys[0][1]
        for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
            if u <= t1: return v0 + (v1 - v0) * float(sstep((u - t0) / max(1e-6, t1 - t0)))
        return keys[-1][1]
    return f
_big = _kf([(0, 0), (0.4, 1), (2.5, 1), (3.0, 0)])
anims['big_eyes'] = with_eyes({}, [(t, 0, _big(t)) for t in sample(30, 3.0)])
# 果凍眼 (Inochi2D 表情/果凍眼): the iris and highlight wobble like jelly, then settle
def _jelly(t): return math.sin(TAU * 2.2 * t) * (1 - float(sstep((t - 2.2) / 0.8))) * min(1.0, t / 0.2)
anims['jelly_eyes'] = with_eyes({}, [(t, 0, 0, _jelly(t)) for t in sample(90, 3.0)])
# 閉眼 (Inochi2D 表情/閉眼)
_cl = _kf([(0, 0), (0.25, 1), (2.6, 1), (3.0, 0)])
anims['eyes_closed'] = with_eyes({}, [(t, _cl(t)) for t in sample(30, 3.0)])

# ---------------- more actions (ported from the shared motion library used by the other characters) ----------------
def eye_keys(keys):
    """keys: [(t, closed 0 open .. 1 shut)] -> attachments + slot timelines (used by action())"""
    return eye_tracks(keys)
def blinks(*ts): return sorted([(t - 0.08, 0), (t, 1), (t + 0.05, 1), (t + 0.15, 0)] for t in ts) and \
    [k for t in ts for k in [(max(0, t - 0.08), 0), (t, 1), (t + 0.05, 1), (t + 0.15, 0)]]
def Kf(keys):
    def f(u):
        if u <= keys[0][0]: return keys[0][1]
        for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
            if u <= t1: return v0 + (v1 - v0) * float(sstep((u - t0) / max(1e-6, t1 - t0)))
        return keys[-1][1]
    return f
def envf(a, b, fade=0.25): return Kf([(a, 0), (a + fade, 1), (b - fade, 1), (b, 0)])
NODK = Kf([(0, 0), (0.22, -1.0), (0.45, 0.15), (0.68, -0.85), (0.92, 0.1), (1.3, 0)])
HOP1 = Kf([(0, 0), (0.14, -13), (0.3, 6), (0.45, 30), (0.62, 2), (0.7, -12), (0.88, 1), (1.0, 0)])

def action(name, dur, yaw=lambda u: 0, pitch=lambda u: 0, rot=None, tr=None, sc=None, eyes=None, fps=20):
    ts = sample(max(2, round(dur * fps)), dur)
    b = anim_turn(ts, yaw, pitch)
    for bn, f in (rot or {}).items():
        b.setdefault(bn, {})['rotate'] = keys_rot(ts, f)
    for bn, (fx, fy) in (tr or {}).items():
        if bn in TURN:      # add on top of the fold offsets
            for k, t in zip(b[bn]['translate'], ts): k['x'] = r(k['x'] + fx(t)); k['y'] = r(k['y'] + fy(t))
        else:
            b.setdefault(bn, {})['translate'] = [{'time': r(t, 4), 'x': r(fx(t)), 'y': r(fy(t))} for t in ts]
    for bn, f in (sc or {}).items():
        b.setdefault(bn, {})['scale'] = [{'time': r(t, 4), 'x': r(f(t), 4), 'y': r(f(t), 4)} for t in ts]
    anims[name] = {'bones': b}
    if eyes: with_eyes(anims[name], eyes)

sinw = lambda u, p, ph=0: math.sin(TAU * (u - ph) / p)
Z = lambda u: 0.0
# 點頭
action('nod', 1.8, pitch=NODK, rot={'head': lambda u: 2.0 * NODK(u)}, eyes=[(0.15, 0), (0.3, 0.45), (1.3, 0.45), (1.5, 0)])
# 搖頭
action('shake', 1.9, yaw=lambda u: 0.75 * envf(0, 1.9)(u) * sinw(u, 0.55), pitch=lambda u: -0.1 * envf(0, 1.9)(u),
       tr={'brow_R': (Z, lambda u: -4 * envf(0, 1.9)(u)), 'brow_L': (Z, lambda u: -4 * envf(0, 1.9)(u))},
       rot={'brow_R': lambda u: -7 * envf(0, 1.9)(u), 'brow_L': lambda u: 7 * envf(0, 1.9)(u)})
# 歪頭想想
th = envf(0, 3.2, 0.5)
action('think', 3.2, yaw=lambda u: 0.3 * th(u), pitch=lambda u: 0.4 * th(u),
       rot={'head': lambda u: -th(u) * (6 + 1.2 * sinw(u, 1.4)), 'spine_upper': lambda u: -1.5 * th(u),
            'brow_R': lambda u: 4 * th(u), 'brow_L': lambda u: -4 * th(u)},
       tr={'brow_R': (Z, lambda u: 5 * th(u)), 'brow_L': (Z, lambda u: 3 * th(u)),
           'pupil_R': (lambda u: 1.5 * th(u), lambda u: 2 * th(u)), 'pupil_L': (lambda u: 1.5 * th(u), lambda u: 2 * th(u))},
       eyes=blinks(1.6))
# 開心（搖頭晃腦、瞇眼、手臂擺）
hp = envf(0, 2.4, 0.3)
action('happy', 2.4, yaw=lambda u: 0.15 * hp(u) * sinw(u, 0.8), pitch=lambda u: 0.15 * hp(u),
       rot={'head': lambda u: 4.5 * hp(u) * sinw(u, 0.8), 'spine_upper': lambda u: 1.5 * hp(u) * sinw(u, 0.8, 0.1),
            'shoulder_R': lambda u: -6 * hp(u) * sinw(u, 0.8), 'shoulder_L': lambda u: -6 * hp(u) * sinw(u, 0.8),
            'elbow_R': lambda u: -7 - 6 * hp(u), 'elbow_L': lambda u: 7 + 6 * hp(u)},
       tr={'brow_R': (Z, lambda u: 3 * hp(u)), 'brow_L': (Z, lambda u: 3 * hp(u))},
       eyes=[(0, 0), (0.25, 0.55), (2.15, 0.55), (2.4, 0)])
# 開心跳（跳兩下）
action('happy_hop', 2.0, yaw=Kf([(0, 0), (0.5, -0.15), (1, 0), (1.5, 0.15), (2, 0)]), pitch=Kf([(0, 0), (0.5, 0.25), (1, 0), (1.5, 0.25), (2, 0)]),
       tr={'root': (Z, lambda u: 1.6 * HOP1(u % 1.0))},
       rot={'head': lambda u: 5 * Kf([(0, 0), (0.45, 1), (0.75, 0.7), (1, 0)])(u % 1) * (1 if u < 1 else -1),
            'shoulder_R': lambda u: 0.45 * HOP1(u % 1), 'shoulder_L': lambda u: -0.45 * HOP1(u % 1),
            'elbow_R': lambda u: -7 - 0.4 * max(0, HOP1(u % 1)), 'elbow_L': lambda u: 7 + 0.4 * max(0, HOP1(u % 1))},
       eyes=[(0, 0), (0.1, 0.55), (1.9, 0.55), (2.0, 0)])
# 生氣
ag = envf(0, 2.2, 0.2)
action('angry', 2.2, yaw=lambda u: 0.08 * ag(u) * math.sin(u * 23), pitch=lambda u: -0.15 * ag(u),
       rot={'head': lambda u: 1.3 * ag(u) * math.sin(u * 31), 'brow_R': lambda u: -10 * ag(u), 'brow_L': lambda u: 10 * ag(u),
            'elbow_R': lambda u: -7 - 14 * ag(u), 'elbow_L': lambda u: 7 + 14 * ag(u),
            'shoulder_R': lambda u: 4 * ag(u), 'shoulder_L': lambda u: -4 * ag(u)},
       tr={'brow_R': (lambda u: 2 * ag(u), lambda u: -6 * ag(u)), 'brow_L': (lambda u: -2 * ag(u), lambda u: -6 * ag(u)),
           'chest': (Z, lambda u: 2.5 * ag(u) * abs(math.sin(u * 9)))},
       eyes=[(0, 0), (0.2, 0.3), (2.0, 0.3), (2.2, 0)])
# 嚇一跳
sp = Kf([(0, 0), (0.12, 1), (1.5, 0.85), (2.0, 0)])
action('surprise', 2.0, pitch=lambda u: 0.35 * sp(u),
       rot={'shoulder_R': lambda u: -9 * sp(u), 'shoulder_L': lambda u: 9 * sp(u), 'spine_upper': lambda u: 0},
       tr={'brow_R': (Z, lambda u: 9 * sp(u)), 'brow_L': (Z, lambda u: 9 * sp(u)), 'root': (Z, lambda u: 14 * Kf([(0, 0), (0.1, 1), (0.35, 0.25), (2, 0)])(u))},
       sc={'eye_R': lambda u: 1 + 0.07 * sp(u), 'eye_L': lambda u: 1 + 0.07 * sp(u),
           'pupil_R': lambda u: 1 - 0.18 * sp(u), 'pupil_L': lambda u: 1 - 0.18 * sp(u)},
       eyes=blinks(0.06))
# 東張西望
LY = Kf([(0, 0), (0.55, -1.0), (1.45, -1.0), (2.15, 1.0), (3.0, 1.0), (3.6, 0.35), (4.35, 0.3), (5.2, 0)])
LP = Kf([(0, 0), (0.55, 0), (1.45, -0.15), (2.15, 0), (3.0, -0.1), (3.6, 1.0), (4.35, 0.9), (5.2, 0)])
LR = Kf([(0, 0), (0.55, 0.18), (1.45, 0.18), (2.15, -0.18), (3.0, -0.18), (3.6, -0.27), (4.35, -0.27), (5.2, 0)])
action('look_around', 5.2, yaw=LY, pitch=LP, rot={'head': lambda u: -11 * LR(u), 'spine_upper': lambda u: -2 * LY(u)},
       tr={'pupil_R': (lambda u: 2 * LY(u), lambda u: 1.5 * LP(u)), 'pupil_L': (lambda u: 2 * LY(u), lambda u: 1.5 * LP(u))},
       eyes=blinks(1.7, 4.6))
# 左右搖擺
rk_ = envf(0, 2.4, 0.3)
action('rock', 2.4, yaw=lambda u: 0.2 * rk_(u) * sinw(u, 1.2), rot={'spine_upper': lambda u: 4 * rk_(u) * sinw(u, 1.2),
       'head': lambda u: 6 * rk_(u) * sinw(u, 1.2, 0.08), 'shoulder_R': lambda u: 3 * rk_(u) * sinw(u, 1.2, 0.15),
       'shoulder_L': lambda u: 3 * rk_(u) * sinw(u, 1.2, 0.15)},
       tr={'hip': (lambda u: -6 * rk_(u) * sinw(u, 1.2), Z)}, eyes=[(0, 0), (0.3, 0.5), (2.1, 0.5), (2.4, 0)])
# 揮手（角色左手，畫面右邊）
WV_UP = Kf([(0.08, 0), (0.74, 1), (3.22, 1), (3.86, 0)])
wv = lambda u: sinw(u, 0.56, 0.84) * envf(0.84, 2.9, 0.3)(u)
action('wave', 4.4, yaw=Kf([(0, 0), (0.75, 0.22), (3.3, 0.18), (4.2, 0)]), pitch=Kf([(0, 0), (0.75, 0.12), (3.3, 0.1), (4.2, 0)]),
       rot={'shoulder_L': lambda u: 52 * WV_UP(u), 'elbow_L': lambda u: 7 + 108 * WV_UP(u) + 14 * wv(u),
            'wrist_L': lambda u: 10 * sinw(u, 0.56, 0.92) * envf(0.84, 2.9, 0.3)(u),
            'head': lambda u: 4.5 * Kf([(0, 0), (0.75, -0.4), (1.8, -0.27), (2.6, -0.45), (3.4, -0.18), (4.2, 0)])(u) * -1},
       eyes=[(0.7, 0), (0.85, 0.5), (3.2, 0.5), (3.35, 0)])

# ---------------- mouth shapes: 說話 / 對嘴 ----------------
# syllables: (mouth, length s); 'closed' = lips together. "Konnichiwa, Kurenai desu. Yoroshiku ne!"
SYL = [('O', .14), ('closed', .07), ('I', .12), ('I', .12), ('A', .2), ('closed', .28),
       ('U', .12), ('E', .12), ('A', .12), ('I', .14), ('E', .12), ('U', .16), ('closed', .3),
       ('O', .13), ('O', .12), ('I', .12), ('U', .12), ('E', .22), ('closed', .25)]
def lip_keys(t0=0.15):
    t, out = t0, [{'time': 0, 'name': 'mouth_closed'}]
    for m, d in SYL:
        out.append({'time': r(t, 4), 'name': f'mouth_{m}'}); t += d
    out.append({'time': r(t, 4), 'name': 'mouth_closed'})
    return out, t
LIP, LIP_END = lip_keys()
TALK_D = round(LIP_END + 0.45, 2)
def with_mouth(anim, keys):
    anim.setdefault('slots', {})['mouth'] = {'attachment': keys}
    return anim
tk = envf(0, TALK_D, 0.35)
beat = Kf([(0, 0), (0.25, 0), (0.45, 1), (0.85, 0.2), (1.2, 0.3), (1.6, 1), (2.1, 0.2), (2.5, 0.4), (2.9, 1), (3.3, 0.3), (TALK_D, 0)])
action('talk', TALK_D, yaw=lambda u: 0.12 * tk(u) * sinw(u, 2.6, 0.3), pitch=lambda u: 0.12 * tk(u) - 0.12 * beat(u),
       rot={'head': lambda u: 2.5 * tk(u) * sinw(u, 2.6), 'spine_upper': lambda u: -0.8 * tk(u) * sinw(u, 2.6, 0.2),
            'brow_R': lambda u: 3 * beat(u), 'brow_L': lambda u: -3 * beat(u)},
       tr={'brow_R': (Z, lambda u: 3 * beat(u)), 'brow_L': (Z, lambda u: 3 * beat(u))},
       eyes=blinks(1.55))
with_mouth(anims['talk'], LIP)
anims['lipsync'] = with_mouth({}, LIP)
for mn in MOUTHS[1:]:
    anims[f'say_{mn}'] = with_mouth({}, [{'time': 0, 'name': f'mouth_{mn}'}, {'time': 1.0, 'name': 'mouth_closed'}])

# ---------------- physics (Spine 4.2 physics constraints) ----------------
physics = []
for i in (1, 2, 3):
    physics.append({'name': f'hair_back_{i}', 'bone': f'hair_back_{i}', 'rotate': 1, 'inertia': 0.6,
                    'strength': 90 + 20 * i, 'damping': 0.8, 'mass': 1.2, 'limit': 3000})
for s in 'RL':
    for i in (1, 2):
        physics.append({'name': f'side_{s}_{i}', 'bone': f'side_{s}_{i}', 'rotate': 1, 'inertia': 0.6,
                        'strength': 120, 'damping': 0.8, 'mass': 1.0, 'limit': 3000})
physics.append({'name': 'skirt_hem', 'bone': 'skirt_hem', 'x': 1, 'inertia': 0.5, 'strength': 140, 'damping': 0.75, 'mass': 1.0})

# ---------------- atlas (shelf packing into 2048x2048 pages) ----------------
items = sorted(crops.items(), key=lambda kv: -kv[1][0].height)
PAGE = 2048; pages = []; regions = {}
cur = None
for name, (im, _, _) in items:
    w, h = im.size
    placed = False
    for pi, pg in enumerate(pages):
        if pg['x'] + w + 2 <= PAGE and pg['y'] + h + 2 <= PAGE:
            pg['im'].paste(im, (pg['x'], pg['y'])); regions[name] = (pi, pg['x'], pg['y'], w, h)
            pg['x'] += w + 2; pg['row'] = max(pg['row'], h); placed = True; break
        if pg['y'] + pg['row'] + 2 + h + 2 <= PAGE and w + 2 <= PAGE:
            pg['y'] += pg['row'] + 2; pg['x'] = 0; pg['row'] = h
            pg['im'].paste(im, (0, pg['y'])); regions[name] = (pi, 0, pg['y'], w, h); pg['x'] = w + 2; placed = True; break
    if not placed:
        pg = {'im': Image.new('RGBA', (PAGE, PAGE), (0, 0, 0, 0)), 'x': w + 2, 'y': 0, 'row': h}
        pg['im'].paste(im, (0, 0)); pages.append(pg); regions[name] = (len(pages) - 1, 0, 0, w, h)
lines = []
for pi, pg in enumerate(pages):
    fn = 'hong.png' if pi == 0 else f'hong_{pi + 1}.png'
    pg['im'].save(OUT / fn, optimize=True)
    if lines: lines.append('')
    lines += [fn, f'size:{PAGE},{PAGE}', 'filter:Linear,Linear']
    for name, (p2, x, y, w, h) in regions.items():
        if p2 == pi: lines += [name, f'bounds:{x},{y},{w},{h}']
(OUT / 'hong.atlas').write_text('\n'.join(lines) + '\n', encoding='utf-8')

# ---------------- write ----------------
skel = {'skeleton': {'hash': 'hong-duet-v1', 'spine': '4.2.43', 'x': -400, 'y': 0, 'width': 800, 'height': 2300,
                     'images': './', 'audio': ''},
        'bones': bones, 'slots': slots, 'skins': [{'name': 'default', 'attachments': skin}],
        'physics': physics, 'animations': anims}
(OUT / 'hong.json').write_text(json.dumps(skel, ensure_ascii=False, separators=(',', ':'), default=lambda o: o.item()), encoding='utf-8')
(OUT / 'hong.turn.json').write_text(json.dumps(TURN, separators=(',', ':')), encoding='utf-8')
print('bones', len(bones), 'slots', len(slots), 'pages', len(pages), 'json KB', (OUT / 'hong.json').stat().st_size // 1024)
