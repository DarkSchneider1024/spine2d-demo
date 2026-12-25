"""Extra side-view moves for 紅, added to an already built hong_side.json (textures and other moves untouched).

  skill_hyakuretsu  百裂腿：抬膝後小腿快速連彈 14 下，高低交錯，最後一記高踢收尾
  front_kick        前踢    crouch  蹲下    hurt  受擊

Kicks only, no hand attacks.  The standing foot is pinned with two-bone IK, so it never slides or floats.
Usage: python3 tools/side_moves_extra.py [assets/hong_side/hong_side.json]     (safe to run again)
build_hong_side.py calls add_moves() itself, so a full rebuild keeps these moves.
"""
import copy, json, math, sys
from pathlib import Path

r = lambda v, n=2: round(float(v), n)
GUARD = {'hip': 0, 'chest': -6, 'head': 4, 'thigh_f': 14, 'shin_f': -14, 'foot_f': 0, 'thigh_b': -16, 'shin_b': -8, 'foot_b': 6,
         'upper_f': 55, 'fore_f': 82, 'hand_f': -15, 'upper_b': 35, 'fore_b': 78, 'hand_b': -15}
LIMBS = list(GUARD)
LAG = {'chest': .015, 'head': .03, 'upper_f': .03, 'upper_b': .035, 'fore_f': .045, 'fore_b': .05, 'hand_f': .06, 'hand_b': .065}
ease = {'io': lambda u: u * u * (3 - 2 * u), 'out': lambda u: 1 - (1 - u) ** 3, 'in': lambda u: u ** 2.2}
rot = lambda a, v: (v[0] * math.cos(math.radians(a)) - v[1] * math.sin(math.radians(a)), v[0] * math.sin(math.radians(a)) + v[1] * math.cos(math.radians(a)))


def flat_idle(skel, dur=2.4, near=70, far=-96, sink=-11, breath=4, tilt=19.5, high=98):
    """戰鬥待機：兩腳平踩在同一條地面線上，只有上半身呼吸。
    near / far: 腳踝相對髖關節的前後位置；tilt: 後腳鞋底在原圖裡踮起的角度，轉平後腳踝離地 high"""
    B = {b['name']: (b.get('x', 0), b.get('y', 0)) for b in skel['bones']}; n = 48
    out = {f'{p}_{s}': [] for p in ('thigh', 'shin', 'foot') for s in 'fb'}; hip = []
    for i in range(n + 1):
        t = r(dur * i / n, 4); hy = sink - breath * math.sin(2 * math.pi * i / n); hip.append({'time': t, 'x': 0, 'y': r(hy)})
        for s, dx, flat, h in (('f', near, 0, sum(B[k][1] for k in ('hip', 'thigh_f', 'shin_f', 'foot_f'))), ('b', far, tilt, high)):
            v1, v2 = B[f'shin_{s}'], B[f'foot_{s}']; l1, l2 = math.hypot(*v1), math.hypot(*v2); ty = h - (B['hip'][1] + hy + B[f'thigh_{s}'][1])
            d = min(math.hypot(dx, ty), (l1 + l2) * .9995); up = math.degrees(math.atan2(ty, dx)) + math.degrees(math.acos((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))
            low = math.degrees(math.atan2(ty - l1 * math.sin(math.radians(up)), dx - l1 * math.cos(math.radians(up)))); wrap = lambda a: (a + 180) % 360 - 180
            th = wrap(up - math.degrees(math.atan2(v1[1], v1[0]))); sh = wrap(low - math.degrees(math.atan2(v2[1], v2[0])) - th)
            for p, v in (('thigh', th), ('shin', sh), ('foot', wrap(flat - th - sh))): out[f'{p}_{s}'].append({'time': t, 'value': r(v)})
    for name in ('battle_idle', 'idle'):
        an = skel['animations'][name]['bones']
        for k, v in out.items(): an[k] = {'rotate': copy.deepcopy(v)}
        an['hip']['translate'] = copy.deepcopy(hip); an['skirt_f'] = {'rotate': [{'time': 0, 'value': 0}]}; an['skirt_b'] = {'rotate': [{'time': 0, 'value': 0}]}


def add_moves(skel):
    B = {b['name']: (b.get('x', 0), b.get('y', 0)) for b in skel['bones']}
    base = skel['animations']['battle_idle']

    def ankle(side):                                   # setup ankle, relative to the setup hip
        return tuple(sum(B[f'{p}_{side}'][i] for p in ('thigh', 'shin', 'foot')) for i in (0, 1))

    def ik(side, hx, hy, hrot, dx=0):
        """thigh / shin / foot rotations that keep the setup ankle (moved by dx) on its spot, knee bending forward"""
        jx, jy = rot(hrot, B[f'thigh_{side}']); ax, ay = ankle(side)
        tx, ty = ax + dx - hx - jx, ay - hy - jy
        v1, v2 = B[f'shin_{side}'], B[f'foot_{side}']; l1, l2 = math.hypot(*v1), math.hypot(*v2)
        d = min(math.hypot(tx, ty), (l1 + l2) * .9995)
        k = math.degrees(math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))))
        aim = math.degrees(math.atan2(ty, tx)); up = aim + k          # upper leg swung forward of the hip-ankle line
        kx, ky = l1 * math.cos(math.radians(up)), l1 * math.sin(math.radians(up))
        low = math.degrees(math.atan2(ty - ky, tx - kx))
        wrap = lambda a: (a + 180) % 360 - 180
        th = wrap(up - math.degrees(math.atan2(v1[1], v1[0])) - hrot)
        sh = wrap(low - math.degrees(math.atan2(v2[1], v2[0])) - hrot - th)
        return th, sh, wrap(-hrot - th - sh)

    def build(dur, keys, plant, over=None, vfx=None, skirt=(), fps=60):
        """keys: [(t, pose, hip dx, hip dy, ease)]; plant: [(side, dx)] legs solved by IK; over(t, pose) edits a sampled pose"""
        def val(f, t):
            if t <= keys[0][0]: return f(keys[0])
            for a, b in zip(keys, keys[1:]):
                if t <= b[0]: return f(a) + (f(b) - f(a)) * ease[b[4]]((t - a[0]) / (b[0] - a[0]))
            return f(keys[-1])
        n = round(dur * fps); rots = {k: [] for k in LIMBS}; tr = []; f_, b_ = [], []
        for i in range(n + 1):
            t = dur * i / n
            p = {k: val(lambda K, k=k: {**GUARD, **K[1]}.get(k, 0), max(0, t - LAG.get(k, 0) * (t < dur))) for k in LIMBS}
            hx, hy = val(lambda K: K[2], t), val(lambda K: K[3], t)
            if over: over(t, p)
            for side, dx in plant:
                p[f'thigh_{side}'], p[f'shin_{side}'], p[f'foot_{side}'] = ik(side, hx, hy, p['hip'], dx(t) if callable(dx) else dx)
            T = r(t, 4)
            for k in LIMBS: rots[k].append({'time': T, 'value': r(p[k])})
            tr.append({'time': T, 'x': r(hx), 'y': r(hy)})
            hi, lo = max(p['thigh_f'], p['thigh_b']), max(-p['thigh_f'], -p['thigh_b'])     # skirt flaps, same rule as the builder
            f_.append({'time': T, 'value': r(min(32, max(0, .4 * (hi - 35))))}); b_.append({'time': T, 'value': r(-min(40, max(0, .5 * (lo - 20))))})
        bones = {k: {'rotate': v} for k, v in rots.items()}
        bones['hip'].update(translate=tr, scale=[{'time': 0, 'x': 1, 'y': 1}])
        bones['root'] = {'translate': [{'time': 0, 'x': 0, 'y': 0}]}
        bones['skirt'] = {'rotate': [{'time': r(t, 4), 'value': v} for t, v in (skirt or [(0, 0)])]}
        bones['skirt_f'] = {'rotate': f_}; bones['skirt_b'] = {'rotate': b_}
        slots = copy.deepcopy({k: v for k, v in base['slots'].items() if k != 'vfx'})
        if vfx:                                        # [(on, off, dx, dy, angle, scale)]
            at, col, mv, an, sc = [{'time': 0, 'name': None}], [], [], [], []
            for on, off, x, y, ang, s in vfx:
                at += [{'time': r(on, 4), 'name': 'vfx_slash'}, {'time': r(off, 4), 'name': None}]
                col += [{'time': r(on, 4), 'color': 'ffffffff'}, {'time': r(off - .002, 4), 'color': 'ffffff00', 'curve': 'stepped'}]
                mv.append({'time': r(on, 4), 'x': r(x), 'y': r(y), 'curve': 'stepped'}); an.append({'time': r(on, 4), 'value': r(ang), 'curve': 'stepped'})
                sc.append({'time': r(on, 4), 'x': r(s, 3), 'y': r(s, 3), 'curve': 'stepped'})
            slots['vfx'] = {'attachment': at, 'rgba': col}; bones['vfx'] = {'translate': mv, 'rotate': an, 'scale': sc}
        return {'bones': bones, 'slots': slots}

    A = skel['animations']
    # 踢人的是前面那條腿（_f）；後腳（_b）站穩
    lean = dict(hip=6, chest=18, head=-14, upper_f=40, fore_f=100, upper_b=10, fore_b=104)
    CH = dict(lean, thigh_f=92, shin_f=-98, foot_f=6)

    # ---- 百裂腿 ----
    T0, RATE, AIM = .16, .085, [82, 104, 66, 116, 92, 58, 108, 76, 120, 88, 64, 112, 80, 98]
    T1 = T0 + RATE * len(AIM); END = T1 + .62
    def flurry(t, p):
        if not T0 <= t < T1: return
        n = int((t - T0) / RATE); u = (t - T0) / RATE - n; a = AIM[n]; prev = AIM[n - 1] if n else 92
        e = math.sin(u * math.pi) ** .6; q = ease['out'](min(1, u / .45)); aim = prev + (a - prev) * q
        p['thigh_f'] = aim - p['hip'] - 4 - 6 * e; p['shin_f'] = -98 + 101 * e; p['foot_f'] = 6 - 30 * e      # 膝蓋抬高，小腿彈出
        w = math.sin(t * 40); p['chest'] += (a - 84) * .10 * e + 1.5 * w; p['head'] -= 1.5 * w
        p['upper_f'] += 4 * w; p['upper_b'] -= 4 * w; p['fore_f'] += 5 * w
    def foot(a, reach=1010):                            # 踢出時腳的位置（相對 vfx 骨頭的原點）
        x, y = B['thigh_f'][0] - 110 + reach * math.sin(math.radians(a + 7)), B['hip'][1] + B['thigh_f'][1] - reach * math.cos(math.radians(a + 7))
        return x - B['vfx'][0], y - B['vfx'][1]
    fx = [(T0 + RATE * (i + .35), T0 + RATE * (i + .95), *foot(a), a - 80, .34) for i, a in enumerate(AIM)]
    fx.append((T1 + .16, T1 + .46, *foot(118, 800), 24, .95))
    A['skill_hyakuretsu'] = build(END, [
        (0, {}, 0, -40, 'io'), (T0 * .55, dict(CH, thigh_f=60, shin_f=-88, chest=4), -60, -46, 'io'), (T0, CH, -110, -30, 'out'), (T1, CH, -100, -30, 'io'),
        (T1 + .10, dict(CH, thigh_f=72, shin_f=-112, chest=2, head=-2), -110, -62, 'io'),
        (T1 + .17, dict(lean, hip=9, chest=28, head=-20, thigh_f=122, shin_f=6, foot_f=-30, upper_b=-24, fore_b=60), -80, -16, 'out'),
        (T1 + .34, dict(lean, hip=8, chest=24, head=-17, thigh_f=114, shin_f=2, foot_f=-24, upper_b=-14, fore_b=70), -80, -20, 'io'),
        (T1 + .48, dict(thigh_f=48, shin_f=-62, chest=2), -40, -44, 'io'), (END, {}, 0, -40, 'io')],
        [('b', 0)], flurry, fx, [(0, 0), (T0, 12), (T1, 12), (T1 + .17, 22), (T1 + .34, 18), (END, 0)], fps=120)

    # ---- 前踢 ----
    out = dict(lean, chest=14, thigh_f=82, shin_f=4, foot_f=8, upper_f=20, fore_f=90)
    A['front_kick'] = build(.5, [(0, {}, 0, -40, 'io'), (.10, dict(CH, thigh_f=78, shin_f=-104, chest=2), -60, -44, 'io'), (.17, out, -50, -26, 'out'),
                                 (.27, dict(out, thigh_f=79, shin_f=0), -45, -28, 'io'), (.37, dict(thigh_f=52, shin_f=-70), -30, -42, 'io'), (.5, {}, 0, -40, 'io')],
                            [('b', 0)], None, [(.16, .32, *foot(86), 4, .42)], [(0, 0), (.17, 12), (.27, 12), (.5, 0)])

    # ---- 蹲下（蹲、停住呼吸、站起） ----
    low = dict(hip=-6, chest=-14, head=3, upper_f=48, fore_f=88, upper_b=30, fore_b=92)
    A['crouch'] = build(1.5, [(0, {}, 0, -40, 'io'), (.16, dict(low, chest=-18), -60, -455, 'out'), (.30, low, -60, -425, 'io'), (.72, dict(low, chest=-12.5), -60, -415, 'io'),
                              (1.14, low, -60, -425, 'io'), (1.36, dict(chest=-2), 0, -22, 'io'), (1.5, {}, 0, -40, 'io')], [('f', 0), ('b', 0)])

    # ---- 受擊 ----
    A['hurt'] = build(.6, [(0, {}, 0, -40, 'io'), (.07, dict(hip=10, chest=24, head=-6, upper_f=20, fore_f=62, upper_b=62, fore_b=50), -120, -70, 'out'),
                           (.20, dict(hip=5, chest=12, head=-8, upper_f=36, fore_f=74, upper_b=52, fore_b=62), -135, -90, 'io'),
                           (.38, dict(hip=-3, chest=-12, head=4, upper_f=60, fore_f=86), -60, -80, 'io'), (.6, {}, 0, -40, 'io')], [('f', 0), ('b', 0)])
    # ---- 提膝格擋（泰拳 check）：前腳提膝、小腿直立擋下踢擊，雙手護頭；0.15 秒接招時震一下 ----
    ck = dict(hip=4, chest=2, head=-4, thigh_f=99, shin_f=-107, foot_f=12, upper_f=52, fore_f=112, hand_f=-6, upper_b=44, fore_b=112, hand_b=-6)
    A['leg_check'] = build(.62, [(0, {}, 0, -40, 'io'), (.10, ck, -70, -24, 'out'), (.15, dict(ck, thigh_f=97), -70, -26, 'io'),
                                 (.20, dict(ck, hip=9, chest=9, head=-9, thigh_f=103, shin_f=-121), -112, -40, 'out'), (.30, dict(ck, hip=5, chest=3), -88, -28, 'io'),
                                 (.42, ck, -80, -26, 'io'), (.52, dict(thigh_f=56, shin_f=-66, foot_f=6), -36, -42, 'io'), (.62, {}, 0, -40, 'io')],
                           [('b', 0)], None, None, [(0, 0), (.10, 10), (.20, 16), (.42, 10), (.62, 0)])
    flat_idle(skel)
    return ['skill_hyakuretsu', 'front_kick', 'crouch', 'hurt', 'leg_check']


if __name__ == '__main__':
    f = Path(sys.argv[1] if len(sys.argv) > 1 else 'assets/hong_side/hong_side.json')
    d = json.loads(f.read_text(encoding='utf-8')); names = add_moves(d)
    f.write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print('added', names, 'total', len(d['animations']), 'KB', f.stat().st_size // 1024)
