"""Airborne hair + new windmill for 紅's side rig, added to an already built hong_side.json / .atlas.

  飄髮   離地時換成往後橫飄的後髮（flow），上升時髮尾往下拖、下墜時往上揚；落地淡回原本垂下的後髮
  風車   翻身雙手撐地倒立，兩腿像螺旋槳轉，外面是腿的黑色殘影（後半圈在背後、前半圈在前面）

Textures live in assets/hong_side/hong_side_air.png (made once with --art, an extra atlas page).
Usage: python3 tools/side_air_flow.py            (safe to run again; build_hong_side.py calls apply() itself)
       python3 tools/side_air_flow.py --art RAW_DIR VIEW_DIR      (repack the textures from the transparent source art)
"""
import json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / 'assets/hong_side'
r = lambda v, n=2: round(float(v), n)
FRAMES, RING = 12, (508, 150)
FLOW_FIT = (.50, .70)                                          # 飄髮縮到和垂下的後髮一樣長（到屁股，使用者 2026-12-23）：長度、寬度
FLOW_BOX, STEP, NB = (-692, 153, 1711, 1117), 225, 6            # flow art in the side drawing's pixel space
SHORT_H, LONG_H, PELVIS = 300, 390, (790, 975, 260, 178)
STACK = [(.02, .52), (.14, .68), (.28, .85), (.43, 1.02), (.62, 1.2), (.90, 1.34)]          # whirlwind rings: height, width
KICKS = ('atk1_sweep', 'atk2_roundhouse', 'atk3_axe_launcher', 'air_kick', 'skill_tenzan_kick', 'skill_arashi_kick', 'ultimate_crimson_kick', 'skill_hyakuretsu', 'front_kick', 'leg_check')
FAN = [-90, -60, -30, 0, 30, 60, 90]                           # split skirt: one bone per pleat group, turned with the legs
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
    im = clean(Image.open(raw / 'look_head.png')); b = box(im); parts['look'] = im.crop(b); at['look'] = b          # head turned 45 degrees to the viewer
    # handstand windmill: body without legs, two legs, and the black scribble the legs leave behind
    im = clean(Image.open(raw / 'hs_body.png')); b = box(im); parts['hs_body'] = im.crop(b); at['hs_body'] = b
    for n in ('hs_front', 'hs_back'): im = clean(Image.open(raw / f'{n}_a.png')); b = box(im); parts[n] = im.crop(b); at[n] = b
    g = np.asarray(clean(Image.open(raw / 'hs_legs.png'))); xm = np.mgrid[0:g.shape[0], 0:g.shape[1]][1]
    for n, m in (('hs_leg_l', xm < 588), ('hs_leg_r', xm >= 588)): q = g.copy(); q[~m] = 0; im = Image.fromarray(q); b = box(im); parts[n] = im.crop(b); at[n] = b
    parts['hs_spin'] = Image.open(raw / 'fx_spin.png').resize((640, 640), Image.LANCZOS)
    # 安全褲: opaque black cloth over the top of both legs (own shading and outline kept) plus a pelvis piece, so a split never shows skin
    src = (HERE / 'hong_side.atlas').read_text(encoding='utf-8').splitlines(); sheet = Image.open(HERE / 'hong_side.png').convert('RGBA')
    for n, hem, S_H, tag in (('leg_f', 229, SHORT_H, ''), ('leg_b', 195, SHORT_H, ''), ('leg_f', None, LONG_H, '_k'), ('leg_b', None, LONG_H, '_k')):      # _k: worn during kicks, reaches the stockings
        x, y, w, _ = map(int, src[src.index(n) + 1][7:].split(',')); a = np.asarray(sheet.crop((x, y, x + w, y + S_H)), np.float32).copy(); y, x = np.mgrid[0:S_H, 0:w]; hem = hem + 7 * np.sin(x / 70) if hem else 352 - .15 * (x - 40) if n == 'leg_f' else 284 + 34 * (1 - np.exp(-np.clip(x - 240, 0, None) / 60))
        lum = a[..., :3].mean(-1) / 255; base = np.array([25, 23, 31]) * (.72 + 1.15 * lum[..., None]); line = np.exp(-((y - hem + 3) / 3.2) ** 2)[..., None]; seam = np.exp(-((y - hem + 17) / 1.8) ** 2)[..., None] * .35
        a[..., :3] = base * (1 - .65 * line) + np.array([70, 66, 80]) * seam; a[..., 3] *= np.clip((hem - y) / 2 + .5, 0, 1); parts[f'so_{n}{tag}'] = Image.fromarray(np.clip(a, 0, 255).astype('uint8'))
    from PIL import ImageDraw, ImageFilter
    w, h = PELVIS[2:]; im = Image.new('L', (w * 2, h * 2), 0); d = ImageDraw.Draw(im); d.rounded_rectangle([44, 12, w * 2 - 44, h * 2 - 12], 156, fill=255); d.rectangle([48, 12, w * 2 - 52, 120], fill=255)
    m = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255; y, x = np.mgrid[0:h, 0:w]; e = np.asarray(Image.fromarray((m * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(4)), np.float32) / 255
    sh = (1.05 - .35 * np.abs(x - w * .55) / (w * .5) - .12 * y / h) * (.45 + .55 * np.clip((e - .5) * 2, 0, 1)); parts['so_pelvis'] = Image.fromarray(np.dstack([np.clip(np.array([33, 30, 39]) * sh[..., None], 0, 255), m * 255]).astype('uint8'))
    page = Image.new('RGBA', (2048, 4096)); x = y = row = 0; txt = []
    for n, im in sorted(parts.items(), key=lambda p: -p[1].height):
        if x + im.width > 2048: x, y, row = 0, y + row + 4, 0
        page.paste(im, (x, y)); txt += [n, f'bounds:{x},{y},{im.width},{im.height}']; x += im.width + 4; row = max(row, im.height)
    h = y + row; assert h <= 4096, h; page = page.crop((0, 0, 2048, h)); page.save(HERE / 'hong_side_air.png', optimize=True)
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
    mine = lambda n: n.startswith(('fl_', 'wr_', 'flow', 'ring_', 'so_', 'look', 'hs_', 'sp_front', 'sp_back', 'sq_'))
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
        bx, by = X(740 - i * STEP * FLOW_FIT[0]), Y(470 + (150 + 20 * i) * FLOW_FIT[1]); add.append({'name': f'fl_{i}', 'parent': prev[0], 'x': r(bx - prev[1]), 'y': r(by - prev[2])}); prev = (f'fl_{i}', bx, by); pos.append((bx, by))
    for i, _ in enumerate(STACK): add.append({'name': f'wr_{i}', 'parent': 'root', 'x': 0, 'y': 0})
    sx, sy = X(916) - W['hip'][0], Y(1010) - W['hip'][1]; add += [{'name': 'sq_c', 'parent': 'hip', 'x': r(sx), 'y': r(sy)}] + [{'name': f'sq_{i}', 'parent': 'sq_c', 'rotation': a} for i, a in enumerate(FAN)]
    skel['bones'] += add; idx = {b['name']: i for i, b in enumerate(skel['bones'])}; names = ['fl_root'] + [f'fl_{i}' for i in range(1, NB + 1)]
    x0, y0, w, h = FLOW_BOX; nx, ny = 30, 12; uv, vt, tri = [], [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            px, py = x0 + w * i / nx, y0 + h * j / ny; uv += [r(i / nx, 4), r(j / ny, 4)]; t = min(NB - .001, max(0, (740 - px) / STEP)); a = int(t); f = t - a; f = f * f * (3 - 2 * f); L = [(a, 1 - f), (a + 1, f)]
            L = [(q, u) for q, u in L if u > .001]; vt.append(len(L))
            qx, qy = 740 + (px - 740) * (FLOW_FIT[0] if px < 740 else 1), 470 + (py - 470) * (1 + (FLOW_FIT[1] - 1) * min(1, max(0, (900 - px) / 500)))
            for q, u in L: vt += [idx[names[q]], r(X(qx) - pos[q][0]), r(Y(qy) - pos[q][1]), r(u, 4)]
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
    A4 = json.loads((HERE / 'hong_side_air.json').read_text(encoding='utf-8'))['at']
    for name, before in (('sp_back', 'leg_b'), ('sp_front', 'skirt')):
        a, b, c, d_ = A4[name]; gx, gy, uv2, vs2, tr2 = 16, 8, [], [], []; st = lambda e0, e1, v: (lambda q: q * q * (3 - 2 * q))(max(0, min(1, (v - e0) / (e1 - e0))))
        for j in range(gy + 1):
            for i in range(gx + 1):
                px, py = a + (c - a) * i / gx, b + (d_ - b) * j / gy; uv2 += [r(i / gx, 4), r(j / gy, 4)]; dx, dy = px - 916, py - 1010; w_ = st(.3, .62, max(abs(dx) / 320, dy / 215)); an = max(-90, min(89.99, math.degrees(math.atan2(dx, dy)))); k_ = int((an + 90) // 30); f_ = (an + 90) / 30 - k_; L = [('sq_c', 0, 1 - w_), (f'sq_{k_}', FAN[k_], w_ * (1 - f_)), (f'sq_{k_ + 1}', FAN[k_ + 1], w_ * f_)]; L = [q for q in L if q[2] > .001]; rot = lambda a: (lambda c, s: (r(c * dx - s * dy), r(-s * dx - c * dy)))(math.cos(math.radians(a)), math.sin(math.radians(a)))
                vs2.append(len(L)); [vs2.extend([idx[q], *rot(a_), r(u, 4)]) for q, a_, u in L]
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

    def part(a, vs, H, S_H):                           # the top S_H rows of a leg mesh
        ok = [a['uvs'][2 * q + 1] * H <= S_H for q in range(len(vs))]; T = [a['triangles'][q:q + 3] for q in range(0, len(a['triangles']), 3)]; T = [q for q in T if all(ok[c] for c in q)]
        use = sorted({c for q in T for c in q}); new = {c: i for i, c in enumerate(use)}
        return {'type': 'mesh', 'uvs': [u for c in use for u in (a['uvs'][2 * c], r(a['uvs'][2 * c + 1] * H / S_H, 5))], 'triangles': [new[c] for q in T for c in q], 'vertices': [u for c in use for u in vs[c]], 'hull': 0, 'width': a['width'], 'height': S_H}
    for n in ('leg_f', 'leg_b'):                       # shorts legs: the top rows of the leg mesh, same bones and weights
        a = att[n][n]; H = a['height']; vs, i = [], 0
        while i < len(a['vertices']): q = 1 + 4 * a['vertices'][i]; vs.append(a['vertices'][i:i + q]); i += q
        S_ = {}
        for tag, S_H in (('', SHORT_H), ('_k', LONG_H)): S_[f'so_{n}{tag}'] = part(a, vs, H, S_H)
        att[f'so_{n}'] = S_
    a, b, w, h = PELVIS; att['so_pelvis'] = {'so_pelvis': {'x': r(X(a + w / 2) - W['hip'][0]), 'y': r(Y(b + h / 2) - W['hip'][1]), 'width': w, 'height': h}}
    put('torso', {'name': 'so_leg_b', 'bone': 'thigh_b', 'attachment': 'so_leg_b'}); put('torso', {'name': 'so_pelvis', 'bone': 'hip', 'attachment': 'so_pelvis'}); put('skirt', {'name': 'so_leg_f', 'bone': 'thigh_f', 'attachment': 'so_leg_f'})
    skel['animations'].pop('look_camera', None)
    for an in skel['animations'].values():
        for n, m in (('leg_f', 'so_leg_f'), ('leg_b', 'so_leg_b'), ('leg_b', 'so_pelvis')):
            an['slots'].pop(m, None)
            if 'attachment' in an['slots'].get(n, {}): an['slots'][m] = {'attachment': [{**k, 'name': k['name'] and m} for k in an['slots'][n]['attachment']]}

    # ---- 看鏡頭 look_camera：疊在待機上播（track 1），五官往鏡頭滑過去、中段換成斜正面的臉，最後停住 ----
    names_ = [b['name'] for b in skel['bones']]; hm = att['head']['head']; hv, i = [], 0
    if len(hm['vertices']) == len(hm['uvs']): o = W[next(s['bone'] for s in skel['slots'] if s['name'] == 'head')]; hv = [[(names_.index('head'), o[0] + hm['vertices'][q], o[1] + hm['vertices'][q + 1], 1)] for q in range(0, len(hm['vertices']), 2)]
    else:
        while i < len(hm['vertices']):
            q = hm['vertices'][i]; i += 1; hv.append([(lambda b, x, y, w: (b, W[names_[b]][0] + x, W[names_[b]][1] + y, w))(*hm['vertices'][i + 4 * k:i + 4 * k + 4]) for k in range(q)]); i += 4 * q
    hp = [(sum(x * w for _, x, _, w in v), sum(y * w for _, _, y, w in v)) for v in hv]; a, b, c, d = at['look']; gx, gy, uv, vs, tri, lp = 14, 20, [], [], [], []
    for j in range(gy + 1):
        for i in range(gx + 1):
            px, py = a + (c - a) * i / gx, b + (d - b) * j / gy; wx, wy = X(px), Y(py); uv += [r(i / gx, 4), r(j / gy, 4)]; lp.append((px, py)); near = sorted(range(len(hp)), key=lambda q: (hp[q][0] - wx) ** 2 + (hp[q][1] - wy) ** 2)[:4]; inf = {}
            for q in near:
                k = 1 / (30 + math.dist(hp[q], (wx, wy)))
                for bn, _, _, w in hv[q]: inf[bn] = inf.get(bn, 0) + w * k
            inf = sorted(inf.items(), key=lambda z: -z[1])[:4]; tot = sum(w for _, w in inf); vs.append([(bn, w / tot) for bn, w in inf])
            if i < gx and j < gy: q = j * (gx + 1) + i; tri += [q, q + 1, q + gx + 2, q, q + gx + 2, q + gx + 1]
    vt = []
    for (px, py), inf in zip(lp, vs): vt.append(len(inf)); [vt.extend([bn, r(X(px) - W[names_[bn]][0]), r(Y(py) - W[names_[bn]][1]), r(w, 4)]) for bn, w in inf]
    att['look'] = {'look': {'type': 'mesh', 'uvs': uv, 'triangles': tri, 'vertices': vt, 'hull': 0, 'width': c - a, 'height': d - b}}; slots.insert(next(i for i, q in enumerate(slots) if q['name'] == 'head') + 1, {'name': 'look', 'bone': 'head'})
    s3 = lambda e0, e1, v: (lambda q: q * q * (3 - 2 * q))(max(0, min(1, (v - e0) / (e1 - e0)))); face = lambda x, y: s3(820, 940, x) * s3(230, 350, y) * (1 - s3(500, 600, y))
    off_h = [z for (wx, wy), v in zip(hp, hv) for z in [r(-38 * face(wx + CX, CY - wy) + 34 * s3(930, 1030, wx + CX) * (1 - s3(300, 370, CY - wy))), 0] * (1 if len(hm['vertices']) == len(hm['uvs']) else len(v))]
    off_l = [z for (px, py), inf in zip(lp, vs) for z in [r(38 * face(px, py) - 34 * s3(940, 1050, px)), 0] * len(inf)]
    hbm, off_b, i = att['hair_back']['hair_back'], [], 0          # long back hair follows the turn: pulled in towards the neck
    while i < len(hbm['vertices']):
        q = hbm['vertices'][i]; inf = [hbm['vertices'][i + 1 + 4 * k:i + 5 + 4 * k] for k in range(q)]; i += 1 + 4 * q; px = sum((W[names_[b]][0] + x) * w for b, x, _, w in inf) + CX; py = CY - sum((W[names_[b]][1] + y) * w for b, _, y, w in inf)
        off_b += [r(max(0, 820 - px) * (.2 + .2 * s3(300, 620, py))), 0] * q
    T_ = .5; ease = [i / 10 for i in range(11)]; key = lambda off, f: [{'time': r(T_ * u, 4), 'vertices': [r(z * f(s3(0, 1, u))) for z in off]} for u in ease]; rgb = lambda f: [{'time': r(T_ * i / 30, 4), 'color': 'ffffff%02x' % round(255 * f(s3(0, 1, i / 30)))} for i in range(31)]
    skel['animations']['look_camera'] = {'slots': {'look': {'attachment': [{'time': 0, 'name': 'look'}], 'rgba': rgb(lambda u: s3(.2, .3, u))}, 'head': {'rgba': rgb(lambda u: 1 - s3(.3, .38, u))}},
        'attachments': {'default': {'hair_back': {'hair_back': {'deform': key(off_b, lambda u: u)}}, 'head': {'head': {'deform': key(off_h, lambda u: u)}}, 'look': {'look': {'deform': key(off_l, lambda u: 1 - u)}}}}}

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
        up_ = [min(v, (N - i) / 14) for i, v in enumerate(up_)]          # 動作結束前一定換回垂髮，接下一個動作時才不會閃一下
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

    # ---- 待機呼吸：吸氣時胸廓、肩膀和頭一起微微升高 ----
    for name, dur in (('battle_idle', 2.4), ('idle', 2.4)):
        if name in A: A[name]['bones'].setdefault('chest', {})['translate'] = [{'time': r(dur * i / 24, 4), 'x': 0, 'y': r(7 - 7 * math.cos(2 * math.pi * i / 24))} for i in range(25)]

    # ---- 踢腿：腿抬高時換上前後兩層的裙子，前緣跟著踢的腿、後緣跟著站的腿 ----
    for name in KICKS:
        an = A[name]; dur = max(k.get('time', 0) for b in an['bones'].values() for tl in b.values() for k in tl); N = round(dur * 60); tf, tb = sample(an, 'thigh_f', 'rotate'), sample(an, 'thigh_b', 'rotate')
        for b in [b for b in an['bones'] if b.startswith('sq_')]: del an['bones'][b]
        sk_ = [{**k, 'name': k['name'] and 'skirt'} for k in an['slots'].get('skirt', {}).get('attachment', [{'time': 0, 'name': 'skirt'}])]
        on_, st_, h, l, keys = False, [], None, None, {i: ([], []) for i in range(len(FAN))}
        for i in range(N + 1):
            t = dur * i / N; q = (wrap(tf(t)) - 7, wrap(tb(t)) + 5); hi, lo = max(q), min(q); on_ = hi > (50 if on_ else 56); st_.append(on_); k = .4
            h, l = (hi, lo) if h is None or not on_ else (h + (hi - h) * k, l + (lo - l) * k); H = max(40, min(126, h + 4)); L = max(-92, min(-34, l - 40)); M = (H + L) / 2; shut = max(0, 1 - (H - L) / 180)
            for j, a in enumerate(FAN):
                e = abs(a) / 90; g_ = M + ((L if a < 0 else H) - M) * e; keys[j][0].append({'time': r(t, 4), 'value': r(g_ - a + 3 * e * math.sin(t * 21 + j))}); keys[j][1].append({'time': r(t, 4), 'x': 1.12, 'y': r(1.24 * (1 + shut * (.42 - .62 * e)) * (1 + .03 * math.sin(t * 17 + j)), 3)})
        for i in range(1, N + 1):                      # no flicker back to the plain skirt between rapid kicks
            if st_[i - 1] and not st_[i] and any(st_[i:i + 10]): st_[i] = True
        for j in keys: an['bones'][f'sq_{j}'] = {'rotate': keys[j][0], 'scale': keys[j][1]}
        an['bones']['sq_c'] = {'scale': [{'time': 0, 'x': 1.1, 'y': 1.1}]}
        see = lambda t: next((k['name'] for k in reversed(sk_) if k.get('time', 0) <= t + 1e-6), None); T_ = sorted({r(k.get('time', 0), 4) for k in sk_} | {r(dur * i / N, 4) for i in range(1, N + 1) if st_[i] != st_[i - 1]} | {0}); cur = lambda t: st_[min(N, round(t / dur * N))]
        dd = lambda L_: [k for i, k in enumerate(L_) if i == 0 or k['name'] != L_[i - 1]['name']]
        an['slots']['skirt'] = {**an['slots'].get('skirt', {}), 'attachment': dd([{'time': t, 'name': see(t) and ('sp_front' if cur(t) else 'skirt')} for t in T_])}
        for n in ('leg_f', 'leg_b'):
            b0 = [{'time': 0, **k} for k in an['slots'].get(n, {}).get('attachment', [{'time': 0, 'name': n}])]; vis = lambda t: next((k['name'] for k in reversed(b0) if k['time'] <= t + 1e-6), None)
            an['slots'][f'so_{n}'] = {'attachment': dd([{'time': t, 'name': vis(t) and f'so_{n}' + ('_k' if cur(t) else '')} for t in sorted(set(T_) | {r(k['time'], 4) for k in b0})])}
        an['slots']['sp_back'] = {'attachment': dd([{'time': t, 'name': 'sp_back' if see(t) and cur(t) else None} for t in T_])}

    # ---- 風車：倒立螺旋槳 ----
    # drawing pixels of the handstand art (1152 x 864) -> units below hs_root; mirrored, because she flips backwards onto her hands
    S_, PX, PY, GY = 2.5, 588, 268, 803; hx_ = lambda x: r((x - PX) * S_); hy_ = lambda y: r((GY - y) * S_); DISC = [(.52, 292, .8), (.8, 250, .85), (1.08, 214, .95)]; GH = 3
    nb = [{'name': 'hs_root', 'parent': 'root', 'scaleX': -1}, {'name': 'hs_body', 'parent': 'hs_root'}, {'name': 'hs_hair', 'parent': 'hs_body', 'x': hx_(500), 'y': hy_(652)}, {'name': 'hs_piv', 'parent': 'hs_root', 'y': hy_(PY)}]
    nb += [{'name': f'hs_l{k}', 'parent': 'hs_piv'} for k in range(GH)]
    for k, (_, cy, _) in enumerate(DISC): nb += [{'name': f'hs_f{k}', 'parent': 'hs_piv', 'y': r((PY - cy) * S_), 'scaleY': .27}, {'name': f'hs_s{k}', 'parent': f'hs_f{k}'}]
    skel['bones'] += nb; idx = {b['name']: i for i, b in enumerate(skel['bones'])}; at = json.loads((HERE / 'hong_side_air.json').read_text(encoding='utf-8'))['at']; add_ = lambda n, b: put('ring_f0', {'name': n, 'bone': b}); vals = []
    def discs(tag):
        for k, (rad, cy, _) in enumerate(DISC):
            y0 = r((PY - cy) * S_); far = 1200 if tag == 'b' else -1200; add_(f'hs_c{tag}{k}', 'hs_piv'); att[f'hs_c{tag}{k}'] = {f'hs_c{tag}{k}': {'type': 'clipping', 'end': f'hs_d{tag}{k}', 'vertexCount': 4, 'vertices': [-2200, y0, 2200, y0, 2200, r(y0 + far), -2200, r(y0 + far)]}}
            add_(f'hs_d{tag}{k}', f'hs_s{k}'); att[f'hs_d{tag}{k}'] = {'hs_spin': {'width': r(1080 * rad * S_), 'height': r(1080 * rad * S_)}}
    def legs_(tag):
        for k in reversed(range(GH)):
            for n in ('hs_leg_l', 'hs_leg_r'):
                a, b, c, d = at[n]; add_(f'{n}_{tag}{k}', f'hs_l{k}'); att[f'{n}_{tag}{k}'] = {n: {'x': hx_((a + c) / 2), 'y': r((PY - (b + d) / 2) * S_), 'width': r((c - a) * S_), 'height': r((d - b) * S_)}}
    discs('b'); legs_('b'); add_('hs_body', 'hs_body'); a, b, c, d = at['hs_body']; gx, gy, uv, vt, tri = 16, 24, [], [], []
    for j in range(gy + 1):
        for i in range(gx + 1):
            px, py = a + (c - a) * i / gx, b + (d - b) * j / gy; uv += [r(i / gx, 4), r(j / gy, 4)]; q = max(0, min(1, (py - 640) / 130)) ** 1.6 * max(0, min(1, (528 - px) / 26)); L = [('hs_body', hx_(px), hy_(py), 1 - q), ('hs_hair', r(hx_(px) - hx_(500)), r(hy_(py) - hy_(652)), q)]; L = [z for z in L if z[3] > .001]
            vt.append(len(L)); [vt.extend([idx[n], x_, y_, r(w, 4)]) for n, x_, y_, w in L]
            if i < gx and j < gy: q = j * (gx + 1) + i; tri += [q, q + 1, q + gx + 2, q, q + gx + 2, q + gx + 1]
    att['hs_body'] = {'hs_body': {'type': 'mesh', 'uvs': uv, 'triangles': tri, 'vertices': vt, 'hull': 0, 'width': c - a, 'height': d - b}}
    for n in ('hs_front', 'hs_back'): a, b, c, d = at[n]; att['hs_body'][n] = {'x': hx_((a + c) / 2), 'y': hy_((b + d) / 2), 'width': r((c - a) * S_), 'height': r((d - b) * S_)}
    discs('f'); legs_('f')

    DUR, T0, T1, SPIN, FPS = 1.5, .17, 1.16, 25.9, 60; g = {k: sample(A['battle_idle'], k, 'rotate')(0) for k in ('hip', 'chest', 'head', 'thigh_f', 'shin_f', 'foot_f', 'thigh_b', 'shin_b', 'foot_b', 'upper_f', 'fore_f', 'hand_f', 'upper_b', 'fore_b', 'hand_b')}
    sm = lambda a, b, t: (lambda u: u * u * (3 - 2 * u))(max(0, min(1, (t - a) / (b - a)))); UP = 535 * S_ - W['hip'][1]
    reach = dict(g, hip=-14, chest=-10, thigh_f=40, shin_f=-50, foot_f=16, thigh_b=6, shin_b=-24, foot_b=20, upper_f=110, fore_f=10, upper_b=118, fore_b=8)
    hand = dict(hip=172, chest=0, head=20, thigh_f=70, shin_f=2, foot_f=-32, thigh_b=-70, shin_b=-2, foot_b=-20, upper_f=172, fore_f=4, hand_f=0, upper_b=176, fore_b=4, hand_b=0)
    land = dict(g, hip=36, chest=-4, thigh_f=60, shin_f=-46, foot_f=0, thigh_b=2, shin_b=-40, foot_b=10, upper_f=120, fore_f=10, upper_b=130, fore_b=10)
    def pose(t):
        K = [(0, g, -40), (.06, reach, -110), (T0, hand, UP), (T1, hand, UP), (1.27, land, 20), (1.36, dict(reach, upper_f=40, upper_b=50), -130), (DUR, g, -40)]
        for (a, p, y), (b, q, z) in zip(K, K[1:]):
            if t <= b: u = sm(a, b, t); return {k: p[k] + (q[k] - p[k]) * u for k in p}, y + (z - y) * u
        return g, -40
    ch = {b: {'rotate': []} for b in g}; ch['hip']['translate'] = []; N = round(DUR * FPS); ch['root'] = {'translate': [{'time': 0, 'x': 0, 'y': 0}]}
    for i in range(N + 1):
        t = i / FPS; q, y = pose(t)
        for b, a in q.items(): ch[b]['rotate'].append({'time': r(t, 4), 'value': r(a)})
        ch['hip']['translate'].append({'time': r(t, 4), 'x': 0, 'y': r(y)})
    slots_ = {}; swap = lambda n, only=(0, 9): [k for k in ([{'time': 0, 'name': n if only[0] == 0 else None}] + ([{'time': only[0], 'name': n}] if only[0] else []) + [{'time': T0, 'name': None}, {'time': T1, 'name': n}] + ([{'time': only[1], 'name': None}] if only[1] < 9 else []))]
    for s in ('neck', 'arm_b_upper', 'arm_b_hand', 'arm_b_fore', 'torso', 'arm_f_upper', 'arm_f_hand', 'arm_f_fore', 'head', 'leg_f', 'leg_b', 'so_pelvis'): slots_[s] = {'attachment': swap(s)}
    slots_['hair_back'] = {'attachment': [{'time': 0, 'name': 'hair_back'}, {'time': .08, 'name': None}, {'time': 1.40, 'name': 'hair_back'}]}
    o_, c_ = .10, 1.24; slots_['skirt'] = {'attachment': [{'time': 0, 'name': 'skirt'}, {'time': o_, 'name': 'sp_front'}, {'time': T0, 'name': None}, {'time': T1, 'name': 'sp_front'}, {'time': c_, 'name': 'skirt'}]}
    slots_['sp_back'] = {'attachment': [{'time': 0, 'name': None}, {'time': o_, 'name': 'sp_back'}, {'time': T0, 'name': None}, {'time': T1, 'name': 'sp_back'}, {'time': c_, 'name': None}]}
    for n in ('leg_f', 'leg_b'): slots_[f'so_{n}'] = {'attachment': [{'time': 0, 'name': f'so_{n}'}, {'time': o_, 'name': f'so_{n}_k'}, {'time': T0, 'name': None}, {'time': T1, 'name': f'so_{n}_k'}, {'time': c_, 'name': f'so_{n}'}]}
    for i, a in enumerate(FAN): ch[f'sq_{i}'] = {'rotate': [{'time': 0, 'value': 0}]}
    ch['sq_c'] = {'scale': [{'time': 0, 'x': 1.16, 'y': 1.3}]}
    mill = {'bones': ch, 'slots': slots_}; up = lambda t: sm(.04, .1, t) * (1 - sm(1.30, 1.44, t)); hair(mill, DUR, up)
    fine = [r(i / 60, 4) for i in range(N + 1)]; ts = [r(i / 30, 4) for i in range(round(DUR * 30) + 1)]
    slots_['flow'] = {'attachment': [{'time': 0, 'name': None}, {'time': .05, 'name': 'flow'}, {'time': T0, 'name': None}, {'time': T1, 'name': 'flow'}, {'time': 1.46, 'name': None}], 'rgba': [{'time': t, 'color': hexa(min(1, up(t) * 8))} for t in fine]}
    # the spin itself: every leg copy is an affine squash of the drawn leg (x towards cos, tilted by sin), older copies fade
    yaw = lambda t: max(0, min(8 * math.pi, (t - T0) * SPIN)); go = lambda t: sm(T0 - .02, .30, t) * (1 - sm(1.02, T1, t)); on_ = [t for t in fine if T0 <= t <= T1 + .001]; st = {'curve': 'stepped'}; deg = math.degrees; vis = lambda n: [{'time': 0, 'name': None}, {'time': T0, 'name': n}, {'time': T1, 'name': None}]
    ch['hs_piv'] = {'rotate': [{'time': t, 'value': r(2.4 * math.sin(t * 13))} for t in on_]}
    # the body turns with the legs: side -> front -> other side (mirrored) -> back, squashed inside each quarter turn; four full turns end on the side view
    view = lambda t: round(yaw(t) / (math.pi / 2)); ch['hs_body'] = {'scale': [{'time': t, 'x': r((-1 if view(t) % 4 == 2 else 1) * (1 - .3 * abs(math.sin(yaw(t) - view(t) * math.pi / 2))), 4), 'y': 1, **st} for t in on_]}; bv = [{'time': 0, 'name': None}]
    for t in on_[:-1]:
        v = ('hs_body', 'hs_front', 'hs_body', 'hs_back')[view(t) % 4]
        if v != bv[-1]['name']: bv.append({'time': t, 'name': v})
    ch['hs_hair'] = {'rotate': [{'time': t, 'value': r(-go(t) * (12 + 9 * math.sin(t * 15)))} for t in on_]}; slots_['hs_body'] = {'attachment': bv + [{'time': T1, 'name': None}]}
    for k in range(GH):
        sc, sh = [], []; ang = lambda t: yaw(t) - k * math.radians(17) * go(t)
        for t in on_:
            x_, y_ = math.cos(ang(t)), -.27 * math.sin(ang(t)); sc.append({'time': t, 'x': r(math.hypot(x_, y_), 4), 'y': r(1 - .12 * abs(math.sin(ang(t))), 4), **st}); sh.append({'time': t, 'x': r(deg(math.atan2(y_, x_))), 'y': 0, **st})
        ch[f'hs_l{k}'] = {'scale': sc, 'shear': sh}
        for n, sg in (('hs_leg_l', -1), ('hs_leg_r', 1)):
            for tag, want in (('f', True), ('b', False)):
                L = [{'time': 0, 'name': None}]
                for t in on_[:-1]:
                    v = n if ((math.sin(ang(t)) * sg > 0) == want) and (k == 0 or go(t) > .05) else None
                    if v != L[-1]['name']: L.append({'time': t, 'name': v})
                slots_[f'{n}_{tag}{k}'] = {'attachment': L + [{'time': T1, 'name': None}], **({'rgba': [{'time': t, 'color': hexa((.34, .18)[k - 1] * go(t))} for t in on_]} if k else {})}
    for k, (rad, _, al) in enumerate(DISC):
        ch[f'hs_s{k}'] = {'rotate': [{'time': t, 'value': r(-deg(yaw(t) - (1.08 - rad) * .9))} for t in on_], 'scale': [{'time': t, 'x': r(.7 + .3 * go(t), 3), 'y': r(.7 + .3 * go(t), 3)} for t in on_]}
        for tag in 'bf': slots_[f'hs_c{tag}{k}'] = {'attachment': vis(f'hs_c{tag}{k}')}; slots_[f'hs_d{tag}{k}'] = {'attachment': vis('hs_spin'), 'rgba': [{'time': t, 'color': hexa(go(t) * al * (.5 if tag == 'f' else 1))} for t in on_]}
    F, Bk = (.8, .6, .4, .2, .12, .1), (.6, .6, .6, .6, .5, .4)
    for i, (hh, ww) in enumerate(STACK):
        env = lambda t: sm(.1, .28, t) * (1 - sm(1.12, 1.34, t)); tick = [t for t in ts if .1 <= t <= 1.38]
        ch[f'wr_{i}'] = {'translate': [{'time': t, 'x': r(60 * hh * math.sin(t * 9 + i * .8)), 'y': r(20 + hh * 1950 * (.6 + .4 * env(t)))} for t in tick], 'scale': [{'time': t, 'x': r(ww * (.55 + .45 * env(t)) * (1 + .05 * math.sin(t * 19 + i)), 3), 'y': r(ww * (.55 + .45 * env(t)), 3)} for t in tick]}
        for n, al in (('b', Bk), ('f', F)):
            slots_[f'ring_{n}{i}'] = {'attachment': [{'time': 0, 'name': None}] + [{'time': t, 'name': f'ring_{n}{(k + i * 5) % FRAMES}'} for k, t in enumerate(tick)] + [{'time': 1.42, 'name': None}], 'rgba': [{'time': t, 'color': hexa(env(t) * al[i])} for t in tick]}
    A['skill_windmill'] = mill
    return sorted(AIR) + ['skill_windmill']


if __name__ == '__main__':
    if len(sys.argv) > 3 and sys.argv[1] == '--art': art(sys.argv[2], sys.argv[3])
    f = HERE / 'hong_side.json'; d = json.loads(f.read_text(encoding='utf-8')); print(apply(d)); patch_atlas(HERE / 'hong_side.atlas')
    f.write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')), encoding='utf-8'); print('KB', f.stat().st_size // 1024)
