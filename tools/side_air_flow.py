"""Airborne hair + new windmill for 紅's side rig, added to an already built hong_side.json / .atlas.

  飄髮   離地時換成往後橫飄的後髮（flow），上升時髮尾往下拖、下墜時往上揚；落地淡回原本垂下的後髮
  風車   空中一字馬連轉四圈，經過斜背、背面、斜正面，外面包一圈圈龍捲風（後半圈在背後、前半圈在前面）

Textures live in assets/hong_side/hong_side_air.png (made once with --art, an extra atlas page).
Usage: python3 tools/side_air_flow.py            (safe to run again; build_hong_side.py calls apply() itself)
       python3 tools/side_air_flow.py --art RAW_DIR VIEW_DIR      (repack the textures from the transparent source art)
"""
import json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / 'assets/hong_side'
r = lambda v, n=2: round(float(v), n)
FRAMES, RING = 12, (508, 150)
FLOW_BOX, STEP, NB = (-692, 153, 1711, 1117), 225, 6            # flow art in the side drawing's pixel space
SHORT_H, PELVIS = 300, (790, 975, 260, 178)
STACK = [(.02, .52), (.14, .68), (.28, .85), (.43, 1.02), (.62, 1.2), (.90, 1.34)]          # whirlwind rings: height, width
AIR = {'jump': 1, 'jump_up': 1, 'air_kick': 1, 'skill_tenzan_kick': 1, 'ultimate_crimson_kick': 1}


def art(raw, views):
    import numpy as np
    from PIL import Image
    raw, views = Path(raw), Path(views); parts = {}
    box = lambda im, t=8: Image.fromarray(((np.asarray(im)[..., 3] > t) * 255).astype('uint8')).getbbox()
    def clean(im):                                     # kill near-invisible dust
        a = np.asarray(im.convert('RGBA')).copy(); a[a[..., 3] < 6] = 0; return Image.fromarray(a)
    x, y, w, h = FLOW_BOX; k = 1152 / 2400
    parts['flow'] = clean(Image.open(raw / 'hair_flow.png')).crop([round(v * k) for v in (x + 800, y - 20, x + 800 + w, y - 20 + h)])
    def tips(im):                                      # back views: ragged lock tips instead of the flat cut that the hanging hair used to cover
        a = np.asarray(im, np.float32).copy(); H, W = a.shape[:2]; y, x = np.mgrid[0:H, 0:W]; b = box(im)[3]
        f = np.abs(((x + (y - 440) * .12) / 47 + .35 * np.sin(x / 61.)) % 1 - .5) * 2; cut = b - 14 - 120 * f ** 1.3 - 26 * np.sin(x / 38.) ** 2
        a[..., 3] *= np.clip((cut - y) / 7 + .5, 0, 1); return Image.fromarray(a.astype('uint8'))
    def sleeve(im):                                    # 3/4 front body: cloth colour in the armhole, seen when the arm is up
        from PIL import ImageFilter
        a = np.asarray(im, np.float32).copy(); H, W = a.shape[:2]; y, x = np.mgrid[0:H, 0:W]; lum = a[..., :3].mean(-1)
        m = ((x < 860) & (y > 555) & (y < 830) & (lum > 62) & (a[..., 0] > a[..., 2] + 14) & (a[..., 3] > 8)).astype('uint8') * 255
        m = np.asarray(Image.fromarray(m).filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1.5)), np.float32)[..., None] / 255
        a[..., :3] = a[..., :3] * (1 - m) + np.array([34, 30, 37]) * (.6 + .55 * np.clip(lum / 230, 0, 1))[..., None] * m; return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))
    at = {}
    for v, d, n, f in (('bk', '背面_NB3_無髮夾', 'head', tips), ('qb', '斜背面_NB3_無髮夾', 'head', tips), ('sf', '斜正面_NB3', 'torso', sleeve)):
        im = clean(Image.open(views / d / f'{n}.png')); b = box(im); parts[f'{v}_{n}_air'] = f(im).crop(b); at[f'{v}_{n}_air'] = b
    im = clean(Image.open(raw / 'fx_whirl.png')); im = im.crop(box(im)); s = 900; ring = im.resize((s, s), Image.LANCZOS)       # un-squash: the ellipse becomes a circle, spins, then gets flattened again
    W, H = RING; pre = np.asarray(ring, np.float32) / 255; pre[..., :3] *= pre[..., 3:]; pre = [Image.fromarray(pre[..., c]) for c in range(4)]
    for i in range(FRAMES):
        q = np.stack([np.asarray(c.rotate(-360 / FRAMES * i, Image.BICUBIC).resize((W, H), Image.LANCZOS)) for c in pre], -1).clip(0, 1)
        g = np.clip((np.arange(H)[:, None, None] - H / 2) / (H * .3) + .5, 0, 1)
        for n, m in (('f', g), ('b', 1 - g)):
            o = q * m; al = o[..., 3:]; o = np.concatenate([np.divide(o[..., :3], al, out=np.zeros_like(o[..., :3]), where=al > .004), al], -1); parts[f'ring_{n}{i}'] = Image.fromarray((o.clip(0, 1) * 255).astype('uint8'))
    for n, f in (('sp_front', 'skirt_split_f'), ('sp_back', 'skirt_split_b')):      # split skirt: outer front layer / inner back layer
        im = clean(Image.open(raw / f'{f}.png')).resize((800, 600), Image.LANCZOS); b = box(im); parts[n] = im.crop(b); at[n] = [b[0] + 496, b[1] + 900, b[2] + 496, b[3] + 900]
    # 安全褲: opaque black cloth over the top of both legs (own shading and outline kept) plus a pelvis piece, so a split never shows skin
    src = (HERE / 'hong_side.atlas').read_text(encoding='utf-8').splitlines(); sheet = Image.open(HERE / 'hong_side.png').convert('RGBA')
    for n, hem in (('leg_f', 229), ('leg_b', 195)):
        x, y, w, _ = map(int, src[src.index(n) + 1][7:].split(',')); a = np.asarray(sheet.crop((x, y, x + w, y + SHORT_H)), np.float32).copy(); y, x = np.mgrid[0:SHORT_H, 0:w]; hem = hem + 7 * np.sin(x / 70)
        lum = a[..., :3].mean(-1) / 255; base = np.array([25, 23, 31]) * (.72 + 1.15 * lum[..., None]); line = np.exp(-((y - hem + 3) / 3.2) ** 2)[..., None]; seam = np.exp(-((y - hem + 17) / 1.8) ** 2)[..., None] * .35
        a[..., :3] = base * (1 - .65 * line) + np.array([70, 66, 80]) * seam; a[..., 3] *= np.clip((hem - y) / 2 + .5, 0, 1); parts[f'so_{n}'] = Image.fromarray(np.clip(a, 0, 255).astype('uint8'))
    from PIL import ImageDraw, ImageFilter
    w, h = PELVIS[2:]; im = Image.new('L', (w * 2, h * 2), 0); d = ImageDraw.Draw(im); d.rounded_rectangle([44, 12, w * 2 - 44, h * 2 - 12], 156, fill=255); d.rectangle([48, 12, w * 2 - 52, 120], fill=255)
    m = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255; y, x = np.mgrid[0:h, 0:w]; e = np.asarray(Image.fromarray((m * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(4)), np.float32) / 255
    sh = (1.05 - .35 * np.abs(x - w * .55) / (w * .5) - .12 * y / h) * (.45 + .55 * np.clip((e - .5) * 2, 0, 1)); parts['so_pelvis'] = Image.fromarray(np.dstack([np.clip(np.array([33, 30, 39]) * sh[..., None], 0, 255), m * 255]).astype('uint8'))
    page = Image.new('RGBA', (2048, 2048)); x = y = row = 0; txt = []
    for n, im in sorted(parts.items(), key=lambda p: -p[1].height):
        if x + im.width > 2048: x, y, row = 0, y + row + 4, 0
        page.paste(im, (x, y)); txt += [n, f'bounds:{x},{y},{im.width},{im.height}']; x += im.width + 4; row = max(row, im.height)
    h = y + row; page = page.crop((0, 0, 2048, h)); page.save(HERE / 'hong_side_air.png', optimize=True)
    (HERE / 'hong_side_air.json').write_text(json.dumps({'atlas': ['hong_side_air.png', f'size:2048,{h}', 'filter:Linear,Linear'] + txt, 'at': at}, ensure_ascii=False), encoding='utf-8')
    print('page', page.size, len(parts), 'parts')


def patch_atlas(path):
    t = Path(path).read_text(encoding='utf-8').rstrip('\n'); i = t.find('hong_side_air.png')
    if i >= 0: t = t[:i].rstrip('\n')
    Path(path).write_text(t + '\n\n' + '\n'.join(json.loads((HERE / 'hong_side_air.json').read_text(encoding='utf-8'))['atlas']) + '\n', encoding='utf-8', newline='\n')


def facing(yaw):
    y = yaw % 360; c = math.cos(math.radians(y))
    v = '' if y < 24 or y > 336 or 156 < y < 204 else 'qb' if y < 68 or 112 < y < 180 else 'bk' if y <= 112 else 'sf'
    return v, 1 if c >= 0 else -1, max(.34, abs(c))


def apply(skel):
    mine = lambda n: n.startswith(('fl_', 'wr_', 'flow', 'ring_', 'so_', 'sp_front', 'sp_back', 'sq_'))
    skel['bones'] = [b for b in skel['bones'] if not mine(b['name'])]; skel['slots'] = [s for s in skel['slots'] if not mine(s['name'])]
    att = skel['skins'][0]['attachments']
    for k in [k for k in att if mine(k)]: del att[k]
    W = {}
    for b in skel['bones']:
        p = W.get(b.get('parent'), (0, 0)); W[b['name']] = (p[0] + b.get('x', 0), p[1] + b.get('y', 0))
    X = lambda x: x - CX; Y = lambda y: CY - y
    # drawing pixels -> skeleton units, read back from an untouched view head
    def world(slot, name):
        a = att[slot][name]; v, out, i = a['vertices'], [], 0; names = [b['name'] for b in skel['bones']]
        if len(v) == len(a['uvs']):
            o = W[next(s['bone'] for s in skel['slots'] if s['name'] == slot)]; return [(o[0] + v[k], o[1] + v[k + 1]) for k in range(0, len(v), 2)]
        while i < len(v):
            n, x, y = v[i], 0, 0; i += 1
            for _ in range(n): b, bx, by, w = v[i:i + 4]; o = W[names[b]]; x += (o[0] + bx) * w; y += (o[1] + by) * w; i += 4
            out.append((x, y))
        return out
    p = world('bk_head', 'bk_head'); CX = 721 - 3 - min(q[0] for q in p); CY = 162 - 3 + max(q[1] for q in p)
    # ---- bones, slots, meshes ----
    hx, hy = W['head']; fx, fy = X(740), Y(470); add = [{'name': 'fl_root', 'parent': 'head', 'x': r(fx - hx), 'y': r(fy - hy)}]; prev = ('fl_root', fx, fy); pos = [(fx, fy)]
    for i in range(1, NB + 1):
        bx, by = X(740 - i * STEP), Y(470 + 150 + 20 * i); add.append({'name': f'fl_{i}', 'parent': prev[0], 'x': r(bx - prev[1]), 'y': r(by - prev[2])}); prev = (f'fl_{i}', bx, by); pos.append((bx, by))
    for i, _ in enumerate(STACK): add.append({'name': f'wr_{i}', 'parent': 'root', 'x': 0, 'y': 0})
    sx, sy = X(916) - W['hip'][0], Y(1010) - W['hip'][1]; add += [{'name': 'sq_c', 'parent': 'hip', 'x': r(sx), 'y': r(sy)}, {'name': 'sq_l', 'parent': 'sq_c', 'x': -90, 'y': 0}, {'name': 'sq_r', 'parent': 'sq_c', 'x': 90, 'y': 0}, {'name': 'sq_d', 'parent': 'sq_c', 'x': 0, 'y': -40}]
    skel['bones'] += add; idx = {b['name']: i for i, b in enumerate(skel['bones'])}; names = ['fl_root'] + [f'fl_{i}' for i in range(1, NB + 1)]
    x0, y0, w, h = FLOW_BOX; nx, ny = 30, 12; uv, vt, tri = [], [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            px, py = x0 + w * i / nx, y0 + h * j / ny; uv += [r(i / nx, 4), r(j / ny, 4)]; t = min(NB - .001, max(0, (740 - px) / STEP)); a = int(t); f = t - a; f = f * f * (3 - 2 * f); L = [(a, 1 - f), (a + 1, f)]
            L = [(q, u) for q, u in L if u > .001]; vt.append(len(L))
            for q, u in L: vt += [idx[names[q]], r(X(px) - pos[q][0]), r(Y(py) - pos[q][1]), r(u, 4)]
            if i < nx and j < ny: q = j * (nx + 1) + i; tri += [q, q + 1, q + nx + 2, q, q + nx + 2, q + nx + 1]
    border = [*range(nx + 1), *[j * (nx + 1) + nx for j in range(1, ny + 1)], *[ny * (nx + 1) + i for i in range(nx - 1, -1, -1)], *[j * (nx + 1) for j in range(ny - 1, 0, -1)]]
    # hull vertices must come first in the list
    order = border + [q for q in range((nx + 1) * (ny + 1)) if q not in set(border)]; back = {q: i for i, q in enumerate(order)}
    split, i = [], 0
    while i < len(vt): n = 1 + 4 * vt[i]; split.append(vt[i:i + n]); i += n
    mesh = {'type': 'mesh', 'path': 'flow', 'uvs': [u for q in order for u in uv[2 * q:2 * q + 2]], 'triangles': [back[q] for q in tri], 'vertices': [u for q in order for u in split[q]], 'hull': len(border), 'width': w, 'height': h}
    slots = skel['slots']; put = lambda before, s: slots.insert(next(i for i, q in enumerate(slots) if q['name'] == before), s)
    for name, before in (('flow', 'hair_back'), ('flow_bk', 'bk_head'), ('flow_qb', 'qb_head')): put(before, {'name': name, 'bone': 'head'}); att[name] = {'flow': mesh}
    RW = 1720
    A4 = json.loads((HERE / 'hong_side_air.json').read_text(encoding='utf-8'))['at']; so = {'sq_c': (X(916), Y(1010)), 'sq_l': (X(826), Y(1010)), 'sq_r': (X(1006), Y(1010)), 'sq_d': (X(916), Y(1050))}
    for name, before in (('sp_back', 'leg_b'), ('sp_front', 'skirt')):
        a, b, c, d_ = A4[name]; gx, gy, uv2, vs2, tr2 = 16, 8, [], [], []; st = lambda e0, e1, v: (lambda q: q * q * (3 - 2 * q))(max(0, min(1, (v - e0) / (e1 - e0))))
        for j in range(gy + 1):
            for i in range(gx + 1):
                px, py = a + (c - a) * i / gx, b + (d_ - b) * j / gy; uv2 += [r(i / gx, 4), r(j / gy, 4)]; side = st(70, 260, abs(px - 916)); dn = st(1030, 1180, py) * (1 - side); L = [('sq_l' if px < 916 else 'sq_r', side), ('sq_d', dn), ('sq_c', 1 - side - dn)]; L = [q for q in L if q[1] > .001]
                vs2.append(len(L)); [vs2.extend([idx[q], r(X(px) - so[q][0]), r(Y(py) - so[q][1]), r(u, 4)]) for q, u in L]
                if i < gx and j < gy: q = j * (gx + 1) + i; tr2 += [q, q + 1, q + gx + 2, q, q + gx + 2, q + gx + 1]
        mesh2 = {'type': 'mesh', 'uvs': uv2, 'triangles': tr2, 'vertices': vs2, 'hull': 0, 'width': c - a, 'height': d_ - b}
        if name == 'sp_back': put(before, {'name': name, 'bone': 'sq_c'}); att[name] = {name: mesh2}
        else:                                          # the front layer sits in the skirt slot of every view, so waist and torso overlap correctly
            for q in ('skirt', 'bk_skirt', 'qb_skirt', 'sf_skirt'): att[q]['sp_front'] = mesh2
    for n, before in (('b', 'flow'), ('f', 'vfx')):
        for i, _ in enumerate(STACK):
            put(before, {'name': f'ring_{n}{i}', 'bone': f'wr_{i}'}); att[f'ring_{n}{i}'] = {f'ring_{n}{q}': {'width': RW, 'height': RW * .27} for q in range(FRAMES)}
    at = json.loads((HERE / 'hong_side_air.json').read_text(encoding='utf-8'))['at']
    for name, bone in (('bk_head', 'head'), ('qb_head', 'head'), ('sf_torso', 'chest')):
        a, b, c, d = at[name + '_air']; o = W[bone]; att[name][name + '_air'] = {'x': r(X((a + c) / 2) - o[0]), 'y': r(Y((b + d) / 2) - o[1]), 'width': c - a, 'height': d - b}

    for n in ('leg_f', 'leg_b'):                       # shorts legs: the top rows of the leg mesh, same bones and weights
        a = att[n][n]; H = a['height']; vs, i = [], 0
        while i < len(a['vertices']): q = 1 + 4 * a['vertices'][i]; vs.append(a['vertices'][i:i + q]); i += q
        ok = [a['uvs'][2 * q + 1] * H <= SHORT_H for q in range(len(vs))]; T = [a['triangles'][q:q + 3] for q in range(0, len(a['triangles']), 3)]; T = [q for q in T if all(ok[c] for c in q)]
        use = sorted({c for q in T for c in q}); new = {c: i for i, c in enumerate(use)}
        att[f'so_{n}'] = {f'so_{n}': {'type': 'mesh', 'uvs': [u for c in use for u in (a['uvs'][2 * c], r(a['uvs'][2 * c + 1] * H / SHORT_H, 5))], 'triangles': [new[c] for q in T for c in q], 'vertices': [u for c in use for u in vs[c]], 'hull': 0, 'width': a['width'], 'height': SHORT_H}}
    a, b, w, h = PELVIS; att['so_pelvis'] = {'so_pelvis': {'x': r(X(a + w / 2) - W['hip'][0]), 'y': r(Y(b + h / 2) - W['hip'][1]), 'width': w, 'height': h}}
    put('torso', {'name': 'so_leg_b', 'bone': 'thigh_b', 'attachment': 'so_leg_b'}); put('torso', {'name': 'so_pelvis', 'bone': 'hip', 'attachment': 'so_pelvis'}); put('skirt', {'name': 'so_leg_f', 'bone': 'thigh_f', 'attachment': 'so_leg_f'})
    for an in skel['animations'].values():
        for n, m in (('leg_f', 'so_leg_f'), ('leg_b', 'so_leg_b'), ('leg_b', 'so_pelvis')):
            an['slots'].pop(m, None)
            if 'attachment' in an['slots'].get(n, {}): an['slots'][m] = {'attachment': [{**k, 'name': k['name'] and m} for k in an['slots'][n]['attachment']]}

    # ---- sampled values of an existing animation ----
    A = skel['animations']
    def sample(anim, bone, tl, key='value', dflt=0):
        k = anim['bones'].get(bone, {}).get(tl) or [{'time': 0, key: dflt}]
        def f(t):
            if t <= k[0].get('time', 0): return k[0].get(key, dflt)
            for a, b in zip(k, k[1:]):
                if t <= b['time']: return a.get(key, dflt) + (b.get(key, dflt) - a.get(key, dflt)) * (0 if a.get('curve') == 'stepped' else (t - a.get('time', 0)) / max(1e-6, b['time'] - a.get('time', 0)))
            return k[-1].get(key, dflt)
        return f
    wrap = lambda a: (a + 180) % 360 - 180
    hexa = lambda a: 'ffffff%02x' % round(255 * max(0, min(1, a)))

    def hair(anim, dur, up, spin=None):
        """bones and slot colours for the streaming hair; up(t) 0..1 is how much of it shows"""
        rots = {n: [] for n in names}; lean = [sample(anim, b, 'rotate') for b in ('hip', 'chest', 'head')]; hy = sample(anim, 'hip', 'translate', 'y'); a = 0; N = round(dur * 60)
        for i in range(N + 1):
            t = dur * i / N; vy = (hy(min(dur, t + .02)) - hy(max(0, t - .02))) / .04; to = 4 * math.sin(t * 11) if spin and spin(t) else max(-42, min(26, vy * .012)); a += (to - a) * .2
            c = max(-40, min(40, wrap(sum(f(t) for f in lean)))) if not (spin and spin(t)) else 0; low = 50 * (1 - up(t))
            for q, n in enumerate(names):
                rots[n].append({'time': r(t, 4), 'value': r((a + low - c) * (.4 if q == 0 else .10) + math.sin(t * 8.5 - q * .95) * (.6 + q * 1.1))})
        for n in names: anim['bones'][n] = {'rotate': rots[n]}
        return N

    # ---- existing airborne moves ----
    for name in AIR:
        an = A[name]; hy = sample(an, 'hip', 'translate', 'y'); dur = max(k.get('time', 0) for k in an['bones']['hip']['translate']); N = round(dur * 60)
        fly = [hy(dur * i / N) > 60 for i in range(N + 1)]; u, up_ = 0, []
        for f in fly: u = min(1, u + .2) if f else max(0, u - .14); up_.append(u)
        up = lambda t, U=up_, d=dur, n=N: U[min(n, round(t / d * n))]
        for b in names: an['bones'].pop(b, None)
        hair(an, dur, up); s = an['slots']; view = [(0, '')]; seen = {v: [(k['time'], k['name']) for k in s.get(f'{v}_head', {}).get('attachment', [])] for v in ('bk', 'qb', 'sf')}
        ts = sorted({t for L in seen.values() for t, _ in L}); view = [(t, next((v for v, L in seen.items() if [n for q, n in L if q <= t][-1:] not in ([], [None])), '')) for t in ts] or view
        col = [{'time': r(dur * i / N, 4), 'color': hexa(min(1, up_[i] * 5))} for i in range(N + 1)]; inv = [{'time': r(dur * i / N, 4), 'color': hexa(1 - max(0, min(1, up_[i] * 5 - 1)))} for i in range(N + 1)]
        s['flow'] = {'attachment': [{'time': r(t, 4), 'name': 'flow' if v in ('', 'sf') else None} for t, v in view], 'rgba': col}
        if len(view) > 1:
            for v in ('bk', 'qb'):
                s[f'flow_{v}'] = {'attachment': [{'time': r(t, 4), 'name': 'flow' if q == v else None} for t, q in view], 'rgba': col}
                for k in s[f'{v}_head']['attachment']: k['name'] = k['name'] and f'{v}_head_air'
        for v in ('', 'bk_', 'qb_', 'sf_'):
            if f'{v}hair_back' in s: s[f'{v}hair_back']['rgba'] = inv

    # ---- 風車 ----
    DUR, T0, T1, TURNS, FPS = 1.6, .16, 1.26, 4, 60; g = {k: sample(A['battle_idle'], k, 'rotate')(0) for k in ('hip', 'chest', 'head', 'thigh_f', 'shin_f', 'foot_f', 'thigh_b', 'shin_b', 'foot_b', 'upper_f', 'fore_f', 'hand_f', 'upper_b', 'fore_b', 'hand_b')}
    split_ = dict(hip=0, chest=0, head=0, thigh_f=84, shin_f=-1, foot_f=-42, thigh_b=-85, shin_b=12, foot_b=-34, upper_f=172, fore_f=8, hand_f=0, upper_b=128, fore_b=-16, hand_b=0)
    duck = dict(g, hip=-4, chest=-14, thigh_f=62, shin_f=-88, foot_f=30, thigh_b=24, shin_b=-72, foot_b=52, upper_f=-20, fore_f=40, upper_b=-30, fore_b=40)
    sm = lambda a, b, t: (lambda u: u * u * (3 - 2 * u))(max(0, min(1, (t - a) / (b - a))))
    def pose(t):
        K = [(0, g, -40), (.10, duck, -235), (.24, split_, 330), (T1, split_, 400), (1.42, duck, -190), (DUR, g, -40)]
        for (a, p, y), (b, q, z) in zip(K, K[1:]):
            if t <= b: u = sm(a, b, t); return {k: p[k] + (q[k] - p[k]) * u for k in p}, y + (z - y) * u
        return g, -40
    def yaw(t):
        if t <= T0 or t >= T1: return None
        u = (t - T0) / (T1 - T0); return 360 * TURNS * (u * 1.09 if u < .85 else .9265 + (1 - (1 - (u - .85) / .15) ** 2) * .0735)
    ch = {b: {'rotate': []} for b in split_}; ch['hip'].update(translate=[], scale=[]); sk = []; legs = []; views = []; N = round(DUR * FPS)
    arms = {'bk_arm_n': (-1, -7), 'bk_arm_f': (1, 7), 'qb_arm_n': (1, 12), 'qb_arm_f': (-1, -10), 'sf_arm_n': (-1, -8), 'sf_arm_f': (1, 8)}; ar = {b: [] for b in arms}
    for i in range(N + 1):
        t = i / FPS; T = r(t, 4); q, y = pose(t); w_ = yaw(t); v, flip, ext = facing(w_) if w_ is not None else ('', 1, 1); views.append((T, v)); open_ = sm(.12, .24, t) * (1 - sm(T1, 1.42, t))
        for b, a in q.items(): ch[b]['rotate'].append({'time': T, 'value': r(a)})
        ch['hip']['translate'].append({'time': T, 'x': 0, 'y': r(y)}); ch['hip']['scale'].append({'time': T, 'x': flip, 'y': 1, 'curve': 'stepped'})
        legs.append({'time': T, 'x': 1, 'y': r(ext, 3), 'curve': 'stepped'}); sk.append({'time': T, 'x': r(1 + .72 * open_, 3), 'y': r(1 - .4 * open_, 3)})
        for b, (sd, r0) in arms.items(): ar[b].append({'time': T, 'value': r(sd * (146 + 5 * math.sin(t * 9)) - r0)})
    step = [views[0]] + [b for a, b in zip(views, views[1:]) if a[1] != b[1]]
    for b in ('thigh_f', 'thigh_b'): ch[b]['scale'] = legs
    for b in arms: ch[b] = {'rotate': ar[b]}
    ch['skirt'] = {'scale': sk}; ch['root'] = {'translate': [{'time': 0, 'x': 0, 'y': 0}]}
    slots_ = {}; on = lambda f: {'attachment': [{'time': t, 'name': f(v)} for t, v in step]}
    for s in ('neck_fill', 'arm_b_upper', 'arm_b_hand', 'arm_b_fore', 'torso', 'skirt', 'arm_f_upper', 'arm_f_hand', 'arm_f_fore', 'head', 'hair_back'): slots_[s] = on(lambda v, s=s: None if v else s)
    for v in ('bk', 'qb', 'sf'):
        for p in ('torso', 'skirt', 'arm_near', 'arm_far', 'head'):
            n = f'{v}_{p}'; slots_[n] = on(lambda q, v=v, n=n: (n + '_air' if n + '_air' in att[n] else n) if q == v else None)
    for s, ok in (('flow', ('', 'sf')), ('flow_bk', ('bk',)), ('flow_qb', ('qb',))): slots_[s] = on(lambda q, ok=ok: 'flow' if q in ok else None)
    o_, c_ = .20, 1.32                                 # 裙子換成一字馬專用的前後兩層
    slots_['sp_back'] = {'attachment': [{'time': 0, 'name': None}, {'time': o_, 'name': 'sp_back'}, {'time': c_, 'name': None}]}
    for q, v in (('skirt', ''), ('bk_skirt', 'bk'), ('qb_skirt', 'qb'), ('sf_skirt', 'sf')):
        ks = sorted({t for t, _ in step} | {o_, c_}); at_ = lambda t: [w for a, w in step if a <= t][-1]
        slots_[q] = {'attachment': [{'time': t, 'name': None if at_(t) != v else 'sp_front' if o_ <= t < c_ else q} for t in ks]}
    ff = [r(i / 60, 4) for i in range(round(DUR * 60) + 1)]; lift = lambda t: 1 - sm(.16, .3, t) * (1 - sm(1.24, 1.36, t))
    ch['sq_l'] = {'rotate': [{'time': t, 'value': r(5 * math.sin(t * 23) + 38 * lift(t))} for t in ff]}; ch['sq_r'] = {'rotate': [{'time': t, 'value': r(-5 * math.sin(t * 23 + .8) - 38 * lift(t))} for t in ff]}
    ch['sq_d'] = {'scale': [{'time': t, 'x': 1, 'y': r(1 + .06 * math.sin(t * 19), 3)} for t in ff]}
    ch['sq_c'] = {'scale': [{'time': 0, 'x': 1.16, 'y': 1.38}]}          # this rig's thighs sit lower than the drawing the skirt was painted on
    mill = {'bones': ch, 'slots': slots_}; up = lambda t: sm(.08, .2, t) * (1 - sm(1.30, 1.5, t)); hair(mill, DUR, up, lambda t: T0 < t < T1)
    fine = [r(i / 60, 4) for i in range(round(DUR * 60) + 1)]; ts = [r(i / 30, 4) for i in range(round(DUR * 30) + 1)]
    for s in ('flow', 'flow_bk', 'flow_qb'): slots_[s]['rgba'] = [{'time': t, 'color': hexa(min(1, up(t) * 8))} for t in fine]
    slots_['hair_back']['rgba'] = [{'time': t, 'color': hexa(1 - max(0, min(1, up(t) * 8 - 1)))} for t in fine]
    F, Bk = (.95, .95, .9, .75, .28, .2), (.7, .7, .75, .85, .95, .75)
    for i, (hh, ww) in enumerate(STACK):
        env = lambda t: sm(.12, .28, t) * (1 - sm(1.22, 1.46, t)); tick = [t for t in ts if .1 <= t <= 1.5]
        ch[f'wr_{i}'] = {'translate': [{'time': t, 'x': r(60 * hh * math.sin(t * 9 + i * .8)), 'y': r(20 + hh * 1950 * (.6 + .4 * env(t)))} for t in tick], 'scale': [{'time': t, 'x': r(ww * (.55 + .45 * env(t)) * (1 + .05 * math.sin(t * 19 + i)), 3), 'y': r(ww * (.55 + .45 * env(t)), 3)} for t in tick]}
        for n, al in (('b', Bk), ('f', F)):
            slots_[f'ring_{n}{i}'] = {'attachment': [{'time': 0, 'name': None}] + [{'time': t, 'name': f'ring_{n}{(k + i * 5) % FRAMES}'} for k, t in enumerate(tick)] + [{'time': 1.52, 'name': None}], 'rgba': [{'time': t, 'color': hexa(env(t) * al[i])} for t in tick]}
    A['skill_windmill'] = mill
    return sorted(AIR) + ['skill_windmill']


if __name__ == '__main__':
    if len(sys.argv) > 3 and sys.argv[1] == '--art': art(sys.argv[2], sys.argv[3])
    f = HERE / 'hong_side.json'; d = json.loads(f.read_text(encoding='utf-8')); print(apply(d)); patch_atlas(HERE / 'hong_side.atlas')
    f.write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')), encoding='utf-8'); print('KB', f.stat().st_size // 1024)
