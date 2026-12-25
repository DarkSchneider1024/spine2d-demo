"""Build 紅 (hong) side-view fight rig (Spine 4.2) from the 側面_NB3 parts.

Every move is bone rotation + weighted mesh deform on the same 8 parts; no whole-pose image swaps.
Parts (1752x2336 canvas, true 90-degree side view facing right):
  hair_back, arm_b (file arm_near, drawn behind the body), leg_b (leg_far), leg_f (leg_near), torso, skirt,
  arm_f (file arm_far, drawn in front of the body), head.  The draw order follows the answer image.
Usage: build_hong_side.py <parts dir> <out dir> [vfx png]
"""
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image

LAY = Path(sys.argv[1]); OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
VFX = Path(sys.argv[3]) if len(sys.argv) > 3 else None
CX, FOOT = 876.0, 2266.0
def W(x, y): return (x - CX, FOOT - y)
def sstep(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def r(v, n=2): return round(float(v), n)
FILES = {'hair_back': 'hair_back', 'neck_fill': 'neck_fill', 'arm_b': 'arm_near', 'leg_b': 'leg_far', 'leg_f': 'leg_near',
         'torso': 'torso', 'skirt': 'skirt', 'arm_f': 'arm_far', 'head': 'head'}
for _s, _f in (('b', 'arm_near'), ('f', 'arm_far')):
    for _p in ('upper', 'fore', 'hand'): FILES[f'arm_{_s}_{_p}'] = f'{_f}_{_p}'
# back (bk) and 3/4-back (qb, facing up-right) NB3 parts on the same canvas, shown only while she turns in the air.
# Draw orders follow the handoff: back = near arm on screen left; 3/4 back = near arm on screen right.
import os
VIEW_DIR = {'bk': Path(os.environ.get('BACK_DIR', LAY.parent / 'back_nb3')), 'qb': Path(os.environ.get('QBACK_DIR', LAY.parent / 'qback_nb3')),
            'sf': Path(os.environ.get('SFRONT_DIR', LAY.parent / 'sfront_nb3'))}
VIEW_ORDER = {'bk': ['leg_far', 'leg_near', 'torso', 'skirt', 'arm_near', 'arm_far', 'hair_back', 'head'],
              'qb': ['leg_far', 'leg_near', 'arm_far', 'torso', 'skirt', 'arm_near', 'hair_back', 'head'],
              'sf': ['hair_back', 'leg_far', 'leg_near', 'arm_far', 'torso', 'skirt', 'arm_near', 'head']}
VIEW_SLOTS = {v: [f'{v}_{p}' for p in VIEW_ORDER[v]] for v in VIEW_ORDER}
for _v, _ps in VIEW_ORDER.items():
    for _p in _ps: FILES[f'{_v}_{_p}'] = str(VIEW_DIR[_v] / _p)

# ---------------- bones (setup rotation 0: world = translation only) ----------------
bones, BW = [], {}
def bone(name, parent, x, y, length=0, **kw):
    wx, wy = W(x, y); BW[name] = (wx, wy)
    b = {'name': name}
    if parent:
        px, py = BW[parent]; b['parent'] = parent; b['x'] = r(wx - px); b['y'] = r(wy - py)
    if length: b['length'] = r(length)
    b.update(kw); bones.append(b); return name
def to_local(b, wx, wy): bx, by = BW[b]; return wx - bx, wy - by
J = {'hip': (880, 1060), 'chest': (880, 760), 'neck': (872, 505),
     'thigh_f': (920, 1130), 'shin_f': (985, 1627), 'foot_f': (1043, 2106),
     'thigh_b': (830, 1140), 'shin_b': (782, 1616), 'foot_b': (600, 2138),
     'upper_b': (880, 615), 'fore_b': (987.5, 900.9), 'hand_b': (1149.5, 1120.3),
     'upper_f': (777, 630), 'fore_f': (694.6, 903.6), 'hand_f': (588.6, 1150.6),   # elbow = sleeve centre, wrist = cuff centre (split_arms.py)
     'skirt': (885, 1005), 'skirt_hem': (870, 1290)}
bone('root', None, CX, FOOT)
bone('hip', 'root', *J['hip'])
bone('chest', 'hip', *J['chest'])
bone('head', 'chest', *J['neck'])
for s in 'fb':
    bone(f'thigh_{s}', 'hip', *J[f'thigh_{s}']); bone(f'shin_{s}', f'thigh_{s}', *J[f'shin_{s}']); bone(f'foot_{s}', f'shin_{s}', *J[f'foot_{s}'])
    bone(f'upper_{s}', 'chest', *J[f'upper_{s}']); bone(f'fore_{s}', f'upper_{s}', *J[f'fore_{s}']); bone(f'hand_{s}', f'fore_{s}', *J[f'hand_{s}'])
bone('skirt', 'hip', *J['skirt']); bone('skirt_hem', 'skirt', *J['skirt_hem'])
bone('skirt_f', 'skirt', 1060, 1010); bone('skirt_b', 'skirt', 700, 1010)   # front / back flaps lift with the legs
bone('sp_legs', 'hip', 880, 1150)                                              # back-view legs: shortened while tucked
bone('bk_arm_n', 'chest', 720, 572); bone('bk_arm_f', 'chest', 1030, 572)      # back-view shoulders
bone('qb_arm_n', 'chest', 990, 575); bone('qb_arm_f', 'chest', 760, 572)       # 3/4-back shoulders
bone('sf_arm_n', 'chest', 735, 580); bone('sf_arm_f', 'chest', 975, 575)       # 3/4-front shoulders
HB = [(800, 250), (760, 610), (660, 800), (575, 980), (520, 1120)]   # hair_1 starts below where the head layer's hair ends
for i in range(4):
    (x0, y0), (x1, y1) = HB[i], HB[i + 1]
    ang = math.degrees(math.atan2(-(y1 - y0), x1 - x0))
    bone(f'hair_{i}', 'head' if i == 0 else f'hair_{i-1}', x0, y0, math.hypot(x1 - x0, y1 - y0), rotation=0)
    bones[-1]['_dir'] = ang
bone('vfx', 'root', 1150, 1200)
for b in bones: b.pop('_dir', None)
BI = {b['name']: i for i, b in enumerate(bones)}

# ---------------- textures ----------------
crops = {}
def crop(name, file):
    im = Image.open(LAY / f'{file}.png').convert('RGBA'); a = np.array(im)
    ys, xs = np.nonzero(a[:, :, 3] >= 16)
    x0, y0 = max(0, xs.min() - 3), max(0, ys.min() - 3); x1, y1 = min(im.width, xs.max() + 4), min(im.height, ys.max() + 4)
    c = a[y0:y1, x0:x1].copy(); c[c[:, :, 3] < 6] = 0
    crops[name] = (Image.fromarray(c, 'RGBA'), x0, y0)
    return int(x0), int(y0), int(x1 - x0), int(y1 - y0)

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

slots, skin = [], {}
def attach(name, slot_bone, cell, weights=None):
    x0, y0, w, h = crop(name, FILES[name])
    px, uv, tris, hull = grid(x0, y0, w, h, cell)
    verts = []
    if weights is None:
        for p in px: lx, ly = to_local(slot_bone, *W(*p)); verts += [r(lx), r(ly)]
    else:
        for p, inf in zip(px, weights(px)):
            inf = [(b, wt) for b, wt in inf if wt > 1e-4]; tot = sum(wt for _, wt in inf)
            verts.append(len(inf))
            for b, wt in inf:
                lx, ly = to_local(b, *W(*p)); verts += [BI[b], r(lx), r(ly), r(wt / tot, 4)]
    slots.append({'name': name, 'bone': slot_bone, 'attachment': name})
    skin[name] = {name: {'type': 'mesh', 'path': name, 'uvs': [r(v, 5) for v in uv.ravel()], 'triangles': tris,
                         'vertices': verts, 'hull': hull, 'width': w, 'height': h}}

def limb(b0, b1, b2, bw1, bw2, root=None, ra=-70, rb=90):
    """three-bone limb: soft blend of width bw1 around the middle joint, bw2 around the end joint.
    root: the part of the limb above its pivot (ra..rb along the limb from the pivot) stays with that bone,
    so the thigh stub tucked under the skirt folds in place instead of swinging out behind the hip"""
    P0, P1, P2 = (np.array(J[b]) for b in (b0, b1, b2))
    d1 = (P1 - P0) / np.linalg.norm(P1 - P0); d2 = (P2 - P1) / np.linalg.norm(P2 - P1)
    u1 = d1 + d2; u1 /= np.linalg.norm(u1)
    def f(px):
        out = []
        for p in px:
            s1 = float(np.dot(p - P1, u1)); s2 = float(np.dot(p - P2, d2))
            w1 = float(sstep((s1 + bw1) / (2 * bw1))); w2 = float(sstep((s2 + bw2) / (2 * bw2)))
            wr = 0.0
            if root:
                s0 = float(np.dot(p - P0, d1)); wr = 1 - float(sstep((s0 - ra) / (rb - ra)))
            inf = [(b0, (1 - w1) * (1 - wr)), (b1, w1 * (1 - w2) * (1 - wr)), (b2, w1 * w2 * (1 - wr))]
            out.append(inf + ([(root, wr)] if root else []))
        return out
    return f
def by_y(names, ys):
    def f(px):
        out = []
        for _, y in px:
            if y <= ys[0]: out.append([(names[0], 1)]); continue
            if y >= ys[-1]: out.append([(names[-1], 1)]); continue
            i = int(np.searchsorted(ys, y)) - 1; t = float(sstep((y - ys[i]) / (ys[i + 1] - ys[i])))
            out.append([(names[i], 1 - t), (names[i + 1], t)])
        return out
    return f

hair_ys = [y for _, y in HB[:4]]
import os
ARM_BW = float(os.environ.get('ARM_BW', 70))   # wide blend at the elbow so a bent arm curves instead of creasing
attach('hair_back', 'hair_0', 30, by_y([f'hair_{i}' for i in range(4)], hair_ys))
attach('neck_fill', 'chest', 24)
# arm split into upper arm / hand / forearm (separate images, rigid on their own bones; the forearm's round cap
# overlaps the upper arm at the elbow and the cuff hides the hand's wrist stub)
attach('arm_b_upper', 'upper_b', 30); attach('arm_b_hand', 'hand_b', 30); attach('arm_b_fore', 'fore_b', 30)
attach('leg_b', 'thigh_b', 30, limb('thigh_b', 'shin_b', 'foot_b', 55, 30, 'hip'))
attach('torso', 'chest', 24, by_y(['head', 'chest', 'hip'], [470, 560, 960]))
attach('leg_f', 'thigh_f', 30, limb('thigh_f', 'shin_f', 'foot_f', 55, 30, 'hip'))   # near leg in front of the body (high kicks), still under the skirt
def skirt_w(px):
    base = by_y(['skirt', 'skirt_hem'], [1030, 1290])(px); out = []
    for (x, y), inf in zip(px, base):
        v = float(sstep((y - 1030) / 200))
        wf = float(sstep((x - 840) / 200)) * v; wb = float(sstep((800 - x) / 120)) * v
        k = max(0.0, 1 - wf - wb)
        out.append([(b, w * k) for b, w in inf] + [('skirt_f', wf), ('skirt_b', wb)])
    return out
attach('skirt', 'skirt', 22, skirt_w)
# arm split into upper arm / hand / forearm (separate images, rigid on their own bones; the forearm's round cap
# overlaps the upper arm at the elbow and the cuff hides the hand's wrist stub)
attach('arm_f_upper', 'upper_f', 30); attach('arm_f_hand', 'hand_f', 30); attach('arm_f_fore', 'fore_f', 30)
attach('head', 'head', 40)
SIDE_SLOTS = [sl['name'] for sl in slots]
VIEW_BONE = {'head': 'head', 'hair_back': 'head', 'torso': 'chest', 'skirt': 'skirt', 'leg_near': 'sp_legs', 'leg_far': 'sp_legs'}
for _v, _ps in VIEW_ORDER.items():
    for _p in _ps:
        attach(f'{_v}_{_p}', VIEW_BONE.get(_p, f'{_v}_arm_' + ('n' if _p == 'arm_near' else 'f')), 40)
        slots[-1].pop('attachment')          # hidden in the setup pose
if VFX:
    im = Image.open(VFX).convert('RGBA'); im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
    crops['vfx_slash'] = (im, 0, 0)
    slots.append({'name': 'vfx', 'bone': 'vfx', 'blend': 'additive'})
    skin['vfx'] = {'vfx_slash': {'width': im.width, 'height': im.height, 'scaleX': 1.4, 'scaleY': 1.4}}

physics = []
for i in (1, 2, 3):
    physics.append({'name': f'hair_{i}', 'bone': f'hair_{i}', 'rotate': 1, 'inertia': 0.5,
                    'strength': 80 + 20 * i, 'damping': 0.75, 'mass': 1.2, 'limit': 4000})
physics.append({'name': 'skirt_hem', 'bone': 'skirt_hem', 'x': 1, 'y': 0.4, 'inertia': 0.5, 'strength': 130,
                'damping': 0.7, 'mass': 1.0, 'limit': 3000})

# ---------------- animation helpers ----------------
def Kf(keys):
    def f(u):
        if u <= keys[0][0]: return keys[0][1]
        for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
            if u <= t1: return v0 + (v1 - v0) * float(sstep((u - t0) / max(1e-6, t1 - t0)))
        return keys[-1][1]
    return f
def sample(n, dur): return [dur * i / n for i in range(n + 1)]
class Anim:
    def __init__(s, dur, fps=30): s.dur = dur; s.t = sample(max(2, round(dur * fps)), dur); s.b = {}; s.sl = {}
    def rot(s, bone, f): s.b.setdefault(bone, {})['rotate'] = [{'time': r(t, 4), 'value': r(f(t))} for t in s.t]
    def pos(s, bone, fx, fy): s.b.setdefault(bone, {})['translate'] = [{'time': r(t, 4), 'x': r(fx(t)), 'y': r(fy(t))} for t in s.t]
    def scl(s, bone, fx, fy): s.b.setdefault(bone, {})['scale'] = [{'time': r(t, 4), 'x': r(fx(t), 3), 'y': r(fy(t), 3)} for t in s.t]
    def json(s):
        a = {'bones': s.b}
        if s.sl: a['slots'] = s.sl
        return a
def P(*keys): return Kf(list(keys))
C = lambda v: (lambda t: v)
POSES = {   # bone rotations (deg, + = counter-clockwise; she faces right so + swings a limb forward/up)
    'rest': {},
    'guard': {'hip': 0, 'chest': -6, 'head': 4, 'thigh_f': 14, 'shin_f': -14, 'foot_f': 0, 'thigh_b': -16, 'shin_b': -8, 'foot_b': 6,
              **json.loads(os.environ.get('GUARD_ARMS', '{"upper_f": 55, "fore_f": 82, "hand_f": -15, "upper_b": 35, "fore_b": 78, "hand_b": -15}'))},
}
def pose_keys(an, seq, extra=()):
    """seq: [(t, pose dict, hip (dx, dy))]; interpolates every bone used in any pose"""
    names = sorted({k for _, p, _ in seq for k in p} | set(extra))
    for n in names:
        an.rot(n, Kf([(t, p.get(n, 0)) for t, p, _ in seq]))
    an.pos('hip', Kf([(t, h[0]) for t, _, h in seq]), Kf([(t, h[1]) for t, _, h in seq]))
def G(**kw): d = dict(POSES['guard']); d.update(kw); return d
anims = {}

# ready_stance (準備戰鬥架勢): guard stance with a breathing bob (loop)
a = Anim(1.2)
bob = lambda t: math.sin(2 * math.pi * t / 1.2)
for n, v in POSES['guard'].items():
    if n == 'hip': continue
    amp = {'chest': 1.5, 'head': -1.0, 'upper_f': 3, 'upper_b': 3, 'fore_f': -3, 'fore_b': -3, 'thigh_f': 1.5, 'thigh_b': -1.5, 'shin_f': -3, 'shin_b': -2}.get(n, 0)
    a.rot(n, lambda t, v=v, amp=amp: v + amp * bob(t))
a.pos('hip', C(0), lambda t: -40 - 8 * bob(t))
a.rot('skirt', lambda t: -1.5 * bob(t))
anims['ready_stance'] = a.json()

# battle_idle (戰鬥待機): relaxed, arms down at the sides, light breathing and arm sway (loop)
a = Anim(2.4)
bob = lambda t: math.sin(2 * math.pi * t / 2.4)
RELAX = {'chest': -2, 'head': 2, 'thigh_f': 6, 'shin_f': -6, 'thigh_b': -8, 'shin_b': -4, 'foot_b': 3,
         'upper_f': 4, 'fore_f': 10, 'hand_f': -4, 'upper_b': -2, 'fore_b': 8, 'hand_b': -4}
for n, v in RELAX.items():
    amp = {'chest': 1.0, 'head': -0.8, 'upper_f': 1.5, 'upper_b': -1.5, 'fore_f': 1.5, 'fore_b': 1.5, 'shin_f': -1.5, 'shin_b': -1}.get(n, 0)
    a.rot(n, lambda t, v=v, amp=amp: v + amp * bob(t))
a.pos('hip', C(0), lambda t: -12 - 5 * bob(t))
a.rot('skirt', lambda t: -1.0 * bob(t))
anims['battle_idle'] = a.json()

def fk_sole(hip_rot, thigh, shin, foot, side):
    """world (x, y) of the sole of leg <side> relative to the hip joint, for given rotations (degrees)"""
    def R(a, v): a = math.radians(a); return (v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a))
    hx, hy = BW['hip']; t = BW[f'thigh_{side}']; s_ = BW[f'shin_{side}']; f = BW[f'foot_{side}']
    a1 = hip_rot; p = R(a1, (t[0] - hx, t[1] - hy))
    a2 = a1 + thigh; q = R(a2, (s_[0] - t[0], s_[1] - t[1])); p = (p[0] + q[0], p[1] + q[1])
    a3 = a2 + shin; q = R(a3, (f[0] - s_[0], f[1] - s_[1])); p = (p[0] + q[0], p[1] + q[1])
    a4 = a3 + foot
    sole = [R(a4, v) for v in ((-40, -150), (90, -160))]       # heel and toe, from the ankle
    return min(p[1] + v[1] for v in sole) + hy

def cycle(dur, lean, stride, knee, arm, flight):
    """run cycle: legs half a cycle apart, knee folds most while the leg swings through,
    hip height solved so the lower sole is on the ground (plus a short flight between steps)"""
    a = Anim(dur, 60)
    leg = {}
    for side, off in (('f', 0.0), ('b', math.pi)):
        th = lambda t, off=off: stride * math.sin(2 * math.pi * t / dur + off) + 6
        sh = lambda t, off=off: -(22 + knee * max(0.0, math.cos(2 * math.pi * t / dur + off)) ** 1.4)
        ft = lambda t, off=off: 18 * max(0.0, math.cos(2 * math.pi * t / dur + off)) - 6 * math.sin(2 * math.pi * t / dur + off)
        a.rot(f'thigh_{side}', th); a.rot(f'shin_{side}', sh); a.rot(f'foot_{side}', ft); leg[side] = (th, sh, ft)
    hip_rot = lean * 0.45
    def hip_y(t):
        low = min(fk_sole(hip_rot, *(g(t) for g in leg[sd]), sd) for sd in 'fb')
        return -low + flight * max(0.0, math.sin(4 * math.pi * t / dur + 0.6)) ** 2
    a.rot('hip', C(hip_rot)); a.pos('hip', C(0), hip_y)
    a.rot('chest', lambda t: lean * 0.55 + 1.5 * math.sin(4 * math.pi * t / dur)); a.rot('head', C(-lean * 0.6))
    a.rot('upper_f', lambda t: -arm * math.sin(2 * math.pi * t / dur) + 15); a.rot('fore_f', C(95)); a.rot('hand_f', C(-10))
    a.rot('upper_b', lambda t: arm * math.sin(2 * math.pi * t / dur) + 15); a.rot('fore_b', C(95)); a.rot('hand_b', C(-10))
    a.rot('skirt', lambda t: 3 + 3 * math.sin(4 * math.pi * t / dur))
    return a.json()
anims['run'] = cycle(0.72, -8, 22, 52, 24, 4)
anims['dash'] = cycle(0.36, -30, 44, 120, 26, 30)

def oneshot(dur, seq, extra=(), root=None, vfx=None, skirt=None):
    a = Anim(dur, 40)
    pose_keys(a, seq, extra)
    if root: a.pos('root', Kf(root[0]), Kf(root[1]))
    else: a.pos('root', C(0), C(0))
    if skirt: a.rot('skirt', Kf(skirt))
    j = a.json()
    if vfx:
        on, peak, off, ang, pos = vfx
        av = Anim(dur, 40)
        av.pos('vfx', C(pos[0]), C(pos[1])); av.rot('vfx', C(ang)); av.scl('vfx', Kf([(on, 0.6), (peak, 1.0), (off, 1.15)]), Kf([(on, 0.6), (peak, 1.0), (off, 1.15)]))
        j['bones'].update(av.b)
        j['slots'] = {'vfx': {'attachment': [{'time': 0, 'name': None}, {'time': r(on, 3), 'name': 'vfx_slash'}, {'time': r(off, 3), 'name': None}],
                              'rgba': [{'time': r(on, 3), 'color': 'ffffff00'}, {'time': r(peak, 3), 'color': 'ffffffff'},
                                       {'time': r(off, 3), 'color': 'ffffff00'}]}}
    return j
g = POSES['guard']; Z = (0, -40)
# jump: crouch, take off, tuck, land (one-shot)
anims['jump'] = oneshot(0.8, [(0, g, Z), (0.1, G(thigh_f=40, shin_f=-70, thigh_b=10, shin_b=-60, chest=-14), (0, -170)),
                              (0.3, G(thigh_f=55, shin_f=-95, thigh_b=30, shin_b=-100, chest=-4), (20, 330)),
                              (0.45, G(thigh_f=60, shin_f=-100, thigh_b=35, shin_b=-105), (30, 360)),
                              (0.66, G(thigh_f=30, shin_f=-30, thigh_b=0, shin_b=-20), (40, 40)),
                              (0.72, G(thigh_f=40, shin_f=-70, thigh_b=10, shin_b=-60, chest=-12), (40, -150)), (0.8, g, (40, -40))])
anims['jump_up'] = oneshot(0.8, [(0, g, Z), (0.08, G(thigh_f=35, shin_f=-60, thigh_b=10, shin_b=-50, chest=-10), (0, -150)),
                                 (0.3, G(thigh_f=95, shin_f=-130, thigh_b=60, shin_b=-120, chest=6, upper_f=-30, fore_f=20, upper_b=95, fore_b=10), (0, 420)),
                                 (0.5, G(thigh_f=90, shin_f=-125, thigh_b=55, shin_b=-115, chest=4, upper_f=-25, fore_f=20, upper_b=90, fore_b=10), (0, 450)),
                                 (0.66, G(thigh_f=25, shin_f=-30, thigh_b=-5, shin_b=-20), (0, 30)),
                                 (0.72, G(thigh_f=40, shin_f=-70, thigh_b=10, shin_b=-60), (0, -140)), (0.8, g, Z)])
# atk1_sweep: drop low on the back leg and sweep the front leg out straight
sweep = G(chest=8, head=-4, thigh_f=78, shin_f=10, foot_f=-20, thigh_b=95, shin_b=-150, foot_b=55, upper_b=-20, fore_b=30, upper_f=60, fore_f=100)
anims['atk1_sweep'] = oneshot(0.5, [(0, g, Z), (0.08, G(thigh_b=60, shin_b=-110, thigh_f=40, shin_f=-60), (0, -330)),
                                    (0.16, sweep, (20, -900)), (0.34, sweep, (20, -900)), (0.42, G(thigh_b=60, shin_b=-110, thigh_f=40, shin_f=-60), (10, -330)), (0.5, g, Z)], skirt=[(0, 0), (0.16, 10), (0.34, 10), (0.5, 0)])
# atk2_roundhouse: chamber, then the front leg snaps out level
rh = G(chest=22, head=-14, thigh_f=102, shin_f=4, foot_f=-25, thigh_b=-6, shin_b=-4, upper_f=50, fore_f=110, upper_b=20, fore_b=105)
anims['atk2_roundhouse'] = oneshot(0.55, [(0, g, Z), (0.08, G(thigh_f=95, shin_f=-120, chest=12), (0, -10)),
                                          (0.16, rh, (30, 20)), (0.36, rh, (30, 20)), (0.55, g, Z)], skirt=[(0, 0), (0.16, 16), (0.36, 16), (0.55, 0)])
# atk3_axe_launcher: the front leg swings straight up overhead
up = G(chest=30, head=-18, thigh_f=158, shin_f=6, foot_f=-30, thigh_b=-10, shin_b=-2, upper_f=40, fore_f=100, upper_b=-35, fore_b=20)
anims['atk3_axe_launcher'] = oneshot(0.6, [(0, g, Z), (0.1, G(thigh_f=70, shin_f=-60, chest=10), (0, -20)),
                                           (0.2, up, (20, 30)), (0.4, up, (20, 30)), (0.6, g, Z)], skirt=[(0, 0), (0.2, 22), (0.4, 22), (0.6, 0)])
# air_kick: in the air, the front leg stabs down-forward, back knee tucked
ak = G(chest=-8, head=2, thigh_f=58, shin_f=2, foot_f=-15, thigh_b=85, shin_b=-120, foot_b=20, upper_f=55, fore_f=110, upper_b=25, fore_b=100)
anims['air_kick'] = oneshot(0.5, [(0, g, Z), (0.08, G(thigh_f=50, shin_f=-90, thigh_b=40, shin_b=-90), (0, 200)),
                                  (0.16, ak, (60, 380)), (0.32, ak, (140, 300)), (0.42, G(thigh_f=30, shin_f=-40, thigh_b=10, shin_b=-30), (140, 20)), (0.5, g, (140, -40))])
# skill_tenzan_kick (天殘腳): jump with knees up, raise the front leg overhead, heel drop on landing
tz_up = G(chest=26, head=-12, thigh_f=150, shin_f=4, foot_f=-25, thigh_b=70, shin_b=-110, upper_f=40, fore_f=100, upper_b=-20, fore_b=40)
tz_dn = G(chest=-18, head=8, thigh_f=40, shin_f=-4, foot_f=10, thigh_b=60, shin_b=-110, upper_f=-20, fore_f=60, upper_b=60, fore_b=60)
anims['skill_tenzan_kick'] = oneshot(0.9, [(0, g, Z), (0.08, G(thigh_f=40, shin_f=-70, thigh_b=10, shin_b=-60), (0, -140)),
                                           (0.22, G(thigh_f=95, shin_f=-120, thigh_b=70, shin_b=-110), (20, 380)),
                                           (0.38, tz_up, (40, 430)), (0.52, tz_dn, (80, 180)),
                                           (0.62, G(thigh_f=40, shin_f=-20, thigh_b=60, shin_b=-120, chest=-14), (90, -200)), (0.9, g, (90, -40))],
                                     skirt=[(0, 0), (0.38, 20), (0.52, -6), (0.9, 0)])
# skill_arashi_kick (嵐腳): duck, then a fast high kick that throws a crimson slash
ar = G(chest=24, head=-14, thigh_f=120, shin_f=6, foot_f=-30, thigh_b=-8, shin_b=-2, upper_f=55, fore_f=110, upper_b=-10, fore_b=60)
anims['skill_arashi_kick'] = oneshot(0.7, [(0, g, Z), (0.12, G(chest=-20, thigh_f=40, shin_f=-80, thigh_b=20, shin_b=-70), (-40, -220)),
                                           (0.22, ar, (20, 0)), (0.46, ar, (20, 0)), (0.7, g, Z)],
                                     vfx=(0.2, 0.28, 0.6, 18, (700, 1250)), skirt=[(0, 0), (0.22, 18), (0.46, 18), (0.7, 0)])
# skill_windmill (風車): drop to a hand, flip upside down and spin the legs in a wide split
a = Anim(1.25, 40)
up_t = Kf([(0, 0), (0.15, 1), (1.05, 1), (1.25, 0)])
spin = lambda t: max(0.0, min(1.0, (t - 0.15) / 0.9))
a.rot('hip', lambda t: -175 * up_t(t) - 360 * float(sstep(spin(t))) * 0 )
a.pos('hip', lambda t: 60 * math.sin(2 * math.pi * 2 * spin(t)) * up_t(t), lambda t: -40 + 560 * up_t(t))
a.rot('thigh_f', lambda t: g['thigh_f'] * (1 - up_t(t)) + up_t(t) * (55 + 35 * math.sin(2 * math.pi * 2 * spin(t))))
a.rot('thigh_b', lambda t: g['thigh_b'] * (1 - up_t(t)) + up_t(t) * (-55 + 35 * math.sin(2 * math.pi * 2 * spin(t))))
a.rot('shin_f', lambda t: g['shin_f'] * (1 - up_t(t)) + up_t(t) * 2); a.rot('shin_b', lambda t: g['shin_b'] * (1 - up_t(t)) + up_t(t) * -2)
a.rot('chest', lambda t: g['chest'] * (1 - up_t(t)) + 12 * up_t(t)); a.rot('head', lambda t: g['head'] * (1 - up_t(t)) - 20 * up_t(t))
a.rot('upper_b', lambda t: g['upper_b'] * (1 - up_t(t)) + 175 * up_t(t)); a.rot('fore_b', lambda t: g['fore_b'] * (1 - up_t(t)) + 5 * up_t(t))
a.rot('upper_f', lambda t: g['upper_f'] * (1 - up_t(t)) + 130 * up_t(t)); a.rot('fore_f', lambda t: g['fore_f'] * (1 - up_t(t)) + 30 * up_t(t))
for n in ('hand_f', 'hand_b', 'foot_f', 'foot_b'): a.rot(n, C(g.get(n, 0)))
a.rot('skirt', lambda t: 25 * up_t(t)); a.pos('root', C(0), C(0)); a.rot('hair_1', lambda t: 150 * up_t(t))
anims['skill_windmill'] = a.json()
# skill_dodge: hop back and lean away
anims['skill_dodge'] = oneshot(0.55, [(0, g, Z), (0.1, G(chest=24, head=-10, thigh_f=40, shin_f=-50, thigh_b=-30, shin_b=-40, upper_f=-10, fore_f=60, upper_b=-30, fore_b=40), (-180, 40)),
                                      (0.3, G(chest=18, thigh_f=25, shin_f=-60, thigh_b=-20, shin_b=-50), (-300, -120)), (0.55, g, (-300, -40))])
# ultimate_crimson_kick: roundhouse > launcher > air kick, each with a slash
a = oneshot(1.35, [(0, g, Z), (0.1, G(thigh_f=95, shin_f=-120, chest=12), (40, -10)), (0.18, rh, (80, 20)), (0.4, rh, (80, 20)),
                   (0.5, G(thigh_f=70, shin_f=-60, chest=10), (110, -20)), (0.6, up, (130, 30)), (0.8, up, (130, 60)),
                   (0.9, G(thigh_f=50, shin_f=-90, thigh_b=40, shin_b=-90), (170, 300)), (1.0, ak, (230, 420)), (1.18, ak, (300, 260)),
                   (1.28, G(thigh_f=30, shin_f=-40, thigh_b=10, shin_b=-30), (320, 0)), (1.35, g, (320, -40))],
            vfx=(0.16, 0.24, 1.3, 15, (850, 1300)), skirt=[(0, 0), (0.18, 16), (0.6, 22), (1.0, 4), (1.35, 0)])
vt = a['slots']['vfx']
vt['attachment'] = [{'time': 0, 'name': None}, {'time': 0.16, 'name': 'vfx_slash'}, {'time': 1.3, 'name': None}]
vt['rgba'] = [{'time': 0.16, 'color': 'ffffff00'}, {'time': 0.22, 'color': 'ffffffff'}, {'time': 0.42, 'color': 'ffffff30'},
              {'time': 0.6, 'color': 'ffffffff'}, {'time': 0.8, 'color': 'ffffff30'}, {'time': 1.0, 'color': 'ffffffff'}, {'time': 1.3, 'color': 'ffffff00'}]
av = Anim(1.35, 40)
av.pos('vfx', Kf([(0, 850), (0.5, 850), (0.6, 620), (0.9, 620), (1.0, 900)]), Kf([(0, 1300), (0.5, 1300), (0.6, 2000), (0.9, 2000), (1.0, 1300)]))
av.rot('vfx', Kf([(0, 15), (0.5, 15), (0.6, 70), (0.9, 70), (1.0, -25)]))
a['bones'].update(av.b)
anims['ultimate_crimson_kick'] = a

# ---- ultimate_crimson_kick (緋紅迴旋踢) v2: anticipation, snap with overshoot, moving holds,
# overlapping arms/chest/head, a spin in the air (hip scaleX through -1) and a landing that settles
EASE = {'io': lambda u: float(sstep(u)), 'out': lambda u: 1 - (1 - u) ** 3, 'in': lambda u: u ** 2.2, 'lin': lambda u: u}
def EK(keys):
    """keys: [(t, value, ease)]; ease shapes the segment arriving at that key"""
    def f(t):
        if t <= keys[0][0]: return keys[0][1]
        for (t0, v0, _), (t1, v1, e) in zip(keys, keys[1:]):
            if t <= t1: return v0 + (v1 - v0) * EASE[e](max(0.0, min(1.0, (t - t0) / max(1e-6, t1 - t0))))
        return keys[-1][1]
    return f
UL = 1.75
seqU = [  # (t, pose, hip dx, hip dy or None = solve so the standing foot stays on the ground, ease, standing leg)
    (0.00, G(), 0, None, 'io', 'fb'),
    (0.15, G(hip=-8, chest=-14, head=8, thigh_f=36, shin_f=-80, foot_f=12, thigh_b=-4, shin_b=-34, foot_b=14,
             upper_f=72, fore_f=96, upper_b=14, fore_b=96), -25, None, 'io', 'fb'),
    (0.22, G(hip=-4, chest=4, head=0, thigh_f=96, shin_f=-128, foot_f=10, thigh_b=-8, shin_b=-12, foot_b=8,
             upper_f=55, fore_f=102, upper_b=28, fore_b=92), 0, None, 'in', 'b'),
    (0.27, G(hip=10, chest=27, head=-17, thigh_f=106, shin_f=8, foot_f=-32, thigh_b=-8, shin_b=-2, foot_b=4,
             upper_f=44, fore_f=116, upper_b=-6, fore_b=112), 25, None, 'out', 'b'),
    (0.42, G(hip=8, chest=22, head=-13, thigh_f=102, shin_f=2, foot_f=-24, thigh_b=-6, shin_b=-4, foot_b=4,
             upper_f=50, fore_f=110, upper_b=6, fore_b=104), 40, None, 'io', 'b'),
    (0.52, G(hip=-3, chest=6, head=-2, thigh_f=76, shin_f=-98, foot_f=4, thigh_b=-12, shin_b=-18, foot_b=8,
             upper_f=62, fore_f=96, upper_b=26, fore_b=90), 60, None, 'io', 'b'),
    (0.60, G(hip=12, chest=34, head=-22, thigh_f=168, shin_f=8, foot_f=-34, thigh_b=-12, shin_b=-2, foot_b=6,
             upper_f=34, fore_f=104, upper_b=-48, fore_b=24), 80, None, 'out', 'b'),
    (0.76, G(hip=10, chest=30, head=-18, thigh_f=157, shin_f=4, foot_f=-28, thigh_b=-10, shin_b=-3, foot_b=6,
             upper_f=40, fore_f=100, upper_b=-36, fore_b=26), 90, None, 'io', 'b'),
    (0.88, G(hip=-6, chest=-18, head=9, thigh_f=58, shin_f=-84, foot_f=8, thigh_b=6, shin_b=-62, foot_b=22,
             upper_f=74, fore_f=90, upper_b=42, fore_b=82), 110, None, 'io', 'fb'),
    (1.00, G(hip=-4, chest=-6, head=4, thigh_f=62, shin_f=-112, foot_f=10, thigh_b=82, shin_b=-122, foot_b=20,
             upper_f=20, fore_f=125, upper_b=5, fore_b=120), 170, 380, 'out', ''),
    (1.12, G(hip=-6, chest=-11, head=3, thigh_f=64, shin_f=6, foot_f=-20, thigh_b=90, shin_b=-126, foot_b=20,
             upper_f=48, fore_f=116, upper_b=14, fore_b=106), 230, 430, 'out', ''),
    (1.26, G(hip=-6, chest=-8, head=2, thigh_f=56, shin_f=0, foot_f=-14, thigh_b=84, shin_b=-120, foot_b=18,
             upper_f=52, fore_f=112, upper_b=18, fore_b=104), 285, 300, 'io', ''),
    (1.38, G(hip=4, chest=-16, head=7, thigh_f=46, shin_f=-80, foot_f=12, thigh_b=14, shin_b=-72, foot_b=14,
             upper_f=68, fore_f=90, upper_b=42, fore_b=84), 310, None, 'in', 'fb'),
    (1.54, G(hip=0, chest=-3, head=3, thigh_f=18, shin_f=-22, thigh_b=-18, shin_b=-12,
             upper_f=56, fore_f=84, upper_b=34, fore_b=80), 315, None, 'out', 'fb'),
    (UL, G(), 315, None, 'io', 'fb'),
]
LAG = {'chest': 0.025, 'head': 0.05, 'upper_f': 0.035, 'upper_b': 0.045, 'fore_f': 0.06, 'fore_b': 0.07,
       'hand_f': 0.08, 'hand_b': 0.09, 'foot_f': 0.02, 'foot_b': 0.02}
LIMBS = ['hip', 'chest', 'head', 'thigh_f', 'shin_f', 'foot_f', 'thigh_b', 'shin_b', 'foot_b',
         'upper_f', 'fore_f', 'hand_f', 'upper_b', 'fore_b', 'hand_b']
a = Anim(UL, 60)
RK = {n: EK([(t, p.get(n, 0), e) for t, p, _, _, e, _ in seqU]) for n in LIMBS}
for n in LIMBS:
    a.rot(n, lambda t, n=n: RK[n](max(0.0, t - LAG.get(n, 0))))
hx = EK([(t, x, e) for t, _, x, _, e, _ in seqU])
def ground_y(t):
    rr = {n: RK[n](t) for n in ('hip', 'thigh_f', 'shin_f', 'foot_f', 'thigh_b', 'shin_b', 'foot_b')}
    return -min(fk_sole(rr['hip'], rr[f'thigh_{s}'], rr[f'shin_{s}'], rr[f'foot_{s}'], s) for s in 'fb')
def stand_y(t, legs):
    rr = {n: RK[n](t) for n in ('hip', 'thigh_f', 'shin_f', 'foot_f', 'thigh_b', 'shin_b', 'foot_b')}
    return -min(fk_sole(rr['hip'], rr[f'thigh_{s}'], rr[f'shin_{s}'], rr[f'foot_{s}'], s) for s in legs)
# hip height: planted keys solved from the standing leg, airborne keys as given; the air part follows a parabola
def hy(t):
    if 0.90 <= t <= 1.34:
        t0, t1 = 0.90, 1.34; u = (t - t0) / (t1 - t0)
        y0 = stand_y(t0, 'fb'); y1 = stand_y(t1, 'fb')
        return y0 + (y1 - y0) * u + 4 * 620 * u * (1 - u)
    legs = 'b' if 0.2 <= t <= 0.84 else 'fb'
    return stand_y(t, legs)
a.pos('hip', hx, hy)
a.pos('root', C(0), C(0))
# turn in the air (full 360): side -> 3/4 back -> back -> 3/4 back mirrored -> 3/4 front mirrored -> 3/4 front -> side,
# swapping to the back-view parts; each mirror flip happens on a view change or as a stepped key, never edge-on
SPIN = [(0.92, 'qb'), (0.95, 'bk'), (0.98, 'qb'), (1.01, 'sf'), (1.07, 'side')]
a.rot('bk_arm_n', EK([(0, 0, 'io'), (0.94, 10, 'out'), (0.98, 6, 'io')])); a.rot('bk_arm_f', EK([(0, 0, 'io'), (0.94, -10, 'out'), (0.98, -6, 'io')]))
a.rot('qb_arm_n', EK([(0, 0, 'io'), (0.92, -12, 'out'), (1.01, -8, 'io')])); a.rot('qb_arm_f', EK([(0, 0, 'io'), (0.92, 8, 'out'), (1.01, 6, 'io')]))
a.rot('sf_arm_n', EK([(0, 0, 'io'), (1.0, 14, 'out'), (1.07, 8, 'io')])); a.rot('sf_arm_f', EK([(0, 0, 'io'), (1.0, -12, 'out'), (1.07, -6, 'io')]))
a.scl('sp_legs', C(1), EK([(0, 1, 'io'), (0.9, 1, 'io'), (0.94, 0.72, 'out'), (1.03, 0.74, 'io'), (1.08, 1, 'io')]))
a.rot('skirt', EK([(0, 0, 'io'), (0.27, 18, 'out'), (0.42, 14, 'io'), (0.60, 24, 'out'), (0.76, 20, 'io'), (0.88, -4, 'io'),
                   (1.12, 8, 'out'), (1.38, -8, 'in'), (1.54, 3, 'out'), (UL, 0, 'io')]))
a.rot('hair_1', EK([(0, 0, 'io'), (0.15, -10, 'io'), (0.27, 18, 'out'), (0.6, 22, 'out'), (0.88, -15, 'io'), (1.0, 30, 'out'),
                    (1.38, -20, 'in'), (1.6, 4, 'out'), (UL, 0, 'io')]))
j = a.json()
j['bones']['hip']['scale'] = [{'time': 0, 'x': 1, 'y': 1}, {'time': 0.9, 'x': 1, 'y': 1}, {'time': 0.93, 'x': 0.94, 'y': 1},
                             {'time': 0.975, 'x': 0.96, 'y': 1, 'curve': 'stepped'}, {'time': 0.98, 'x': -0.96, 'y': 1},
                             {'time': 1.035, 'x': -0.94, 'y': 1, 'curve': 'stepped'}, {'time': 1.04, 'x': 0.92, 'y': 1},
                             {'time': 1.07, 'x': 0.95, 'y': 1}, {'time': 1.1, 'x': 1, 'y': 1}]
def view_keys(view):
    on = {'side': [(0, True)], 'qb': [(0, False)], 'bk': [(0, False)], 'sf': [(0, False)]}
    for t, v in SPIN:
        for k in on: on[k].append((t, k == v))
    return on[view]
SPIN_SLOTS = {}
for vw, names in (('side', SIDE_SLOTS), ('qb', VIEW_SLOTS['qb']), ('bk', VIEW_SLOTS['bk']), ('sf', VIEW_SLOTS['sf'])):
    for n in names:
        SPIN_SLOTS[n] = {'attachment': [{'time': t, 'name': n if vis else None} for t, vis in view_keys(vw)]}
av = Anim(UL, 40)
av.pos('vfx', EK([(0, 850, 'lin'), (0.5, 850, 'lin'), (0.6, 620, 'out'), (1.0, 620, 'lin'), (1.1, 900, 'out')]),
       EK([(0, 1300, 'lin'), (0.5, 1300, 'lin'), (0.6, 2000, 'out'), (1.0, 2000, 'lin'), (1.1, 1450, 'out')]))
av.rot('vfx', EK([(0, 15, 'lin'), (0.5, 15, 'lin'), (0.6, 70, 'out'), (1.0, 70, 'lin'), (1.1, -25, 'out')]))
av.scl('vfx', EK([(0, 0.7, 'lin'), (0.26, 1.0, 'out'), (0.5, 1.05, 'lin'), (0.6, 1.0, 'out'), (1.1, 1.1, 'out'), (1.5, 1.2, 'lin')]),
       EK([(0, 0.7, 'lin'), (0.26, 1.0, 'out'), (0.5, 1.05, 'lin'), (0.6, 1.0, 'out'), (1.1, 1.1, 'out'), (1.5, 1.2, 'lin')]))
j['bones'].update(av.b)
j['slots'] = {'vfx': {'attachment': [{'time': 0, 'name': None}, {'time': 0.24, 'name': 'vfx_slash'}, {'time': 1.5, 'name': None}],
                      'rgba': [{'time': 0.24, 'color': 'ffffff00'}, {'time': 0.28, 'color': 'ffffffff'}, {'time': 0.46, 'color': 'ffffff20'},
                               {'time': 0.6, 'color': 'ffffffff'}, {'time': 0.8, 'color': 'ffffff20'}, {'time': 1.11, 'color': 'ffffffff'},
                               {'time': 1.5, 'color': 'ffffff00'}]}}
j['slots'].update(SPIN_SLOTS)
anims['ultimate_crimson_kick'] = j
anims['idle'] = anims['battle_idle']

# every animation keys every limb bone so switching moves never leaves a stale pose
ALL = ['hip', 'chest', 'head', 'thigh_f', 'shin_f', 'foot_f', 'thigh_b', 'shin_b', 'foot_b', 'upper_f', 'fore_f', 'hand_f',
       'upper_b', 'fore_b', 'hand_b', 'skirt']
for an in anims.values():
    for n in ALL:
        an['bones'].setdefault(n, {}).setdefault('rotate', [{'time': 0, 'value': 0}])
    an['bones'].setdefault('hip', {}).setdefault('translate', [{'time': 0, 'x': 0, 'y': 0}])
    an['bones'].setdefault('root', {}).setdefault('translate', [{'time': 0, 'x': 0, 'y': 0}])
    an['bones'].setdefault('hip', {}).setdefault('scale', [{'time': 0, 'x': 1, 'y': 1}])
    sl = an.setdefault('slots', {})     # side parts visible, back-view parts hidden, so a move cut mid-spin never leaves a back view
    for n in SIDE_SLOTS: sl.setdefault(n, {}).setdefault('attachment', [{'time': 0, 'name': n}])
    for v in VIEW_SLOTS.values():
        for n in v: sl.setdefault(n, {}).setdefault('attachment', [{'time': 0, 'name': None}])

def keyval(keys, t):
    if t <= keys[0]['time']: return keys[0]['value']
    for k0, k1 in zip(keys, keys[1:]):
        if t <= k1['time']:
            u = (t - k0['time']) / max(1e-6, k1['time'] - k0['time']); return k0['value'] + (k1['value'] - k0['value']) * u
    return keys[-1]['value']
for an in anims.values():
    tf, tb = an['bones']['thigh_f']['rotate'], an['bones']['thigh_b']['rotate']
    times = sorted({k['time'] for k in tf} | {k['time'] for k in tb})
    fr, bk = [], []
    for t in times:
        f_, b_ = keyval(tf, t), keyval(tb, t)
        fr.append({'time': t, 'value': r(min(32, max(0, 0.4 * (max(f_, b_) - 35))))})
        bk.append({'time': t, 'value': r(-min(40, max(0, 0.5 * (max(-f_, -b_) - 20))))})
    an['bones'].setdefault('skirt_f', {})['rotate'] = fr; an['bones'].setdefault('skirt_b', {})['rotate'] = bk

# ---------------- atlas ----------------
items = sorted(crops.items(), key=lambda kv: -kv[1][0].height)
PAGE = 2048; pages = []; regions = {}
for name, (im, _, _) in items:
    w, h = im.size; placed = False
    for pi, pg in enumerate(pages):
        if pg['x'] + w + 2 <= PAGE and pg['y'] + h + 2 <= PAGE:
            pg['im'].paste(im, (pg['x'], pg['y'])); regions[name] = (pi, pg['x'], pg['y'], w, h)
            pg['x'] += w + 2; pg['row'] = max(pg['row'], h); placed = True; break
        if pg['y'] + pg['row'] + 2 + h + 2 <= PAGE:
            pg['y'] += pg['row'] + 2; pg['x'] = 0; pg['row'] = h
            pg['im'].paste(im, (0, pg['y'])); regions[name] = (pi, 0, pg['y'], w, h); pg['x'] = w + 2; placed = True; break
    if not placed:
        pg = {'im': Image.new('RGBA', (PAGE, PAGE), (0, 0, 0, 0)), 'x': w + 2, 'y': 0, 'row': h}
        pg['im'].paste(im, (0, 0)); pages.append(pg); regions[name] = (len(pages) - 1, 0, 0, w, h)
lines = []
for pi, pg in enumerate(pages):
    fn = 'hong_side.png' if pi == 0 else f'hong_side_{pi + 1}.png'
    pg['im'].save(OUT / fn, optimize=True)
    if lines: lines.append('')
    lines += [fn, f'size:{PAGE},{PAGE}', 'filter:Linear,Linear']
    for name, (p2, x, y, w, h) in regions.items():
        if p2 == pi: lines += [name, f'bounds:{x},{y},{w},{h}']
(OUT / 'hong_side.atlas').write_text('\n'.join(lines) + '\n', encoding='utf-8')
skel = {'skeleton': {'hash': 'hong-side-duet-v1', 'spine': '4.2.43', 'x': -500, 'y': 0, 'width': 1000, 'height': 2200,
                     'images': './', 'audio': ''},
        'bones': bones, 'slots': slots, 'skins': [{'name': 'default', 'attachments': skin}],
        'physics': physics, 'animations': anims}
from side_moves_extra import add_moves
add_moves(skel)          # 百裂腿、前踢、蹲下、受擊
import side_air_flow
side_air_flow.apply(skel); side_air_flow.patch_atlas(OUT / 'hong_side.atlas')          # 飄髮、風車
(OUT / 'hong_side.json').write_text(json.dumps(skel, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
import subprocess
subprocess.run(['node', str(Path(__file__).with_name('side_skirt.mjs')), str(OUT)], check=True)          # 裙子差分
print('bones', len(bones), 'slots', len(slots), 'pages', len(pages), 'anims', len(anims), 'json KB', (OUT / 'hong_side.json').stat().st_size // 1024)
