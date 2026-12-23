"""Swap repaired NB3 art into the built side rig, in place (same canvas, same mesh bounds, same atlas rectangles).
  neck   只有脖子的圖層（取代 neck_fill 墊片），上端跟著頭、下端跟著胸口
  torso  沒有脖子和下巴的身體      head  去掉下巴下面那撮頭髮和脖子殘塊      leg_f / leg_b  裙下是乾淨的大腿
  look   45 度頭（遠側側髮重畫）
Usage: python3 tools/side_fix_parts.py <修正_20261223 dir>   then   python3 tools/side_air_flow.py"""
import json, re, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent)); import side_moves_extra as mv
D = Path(sys.argv[1]); S = Path(__file__).resolve().parent.parent / 'assets/hong_side'; r = lambda v, n=2: round(float(v), n)
sk = json.loads((S / 'hong_side.json').read_text(encoding='utf-8').replace('"neck_fill"', '"neck"')); atl = (S / 'hong_side.atlas').read_text(encoding='utf-8').replace('neck_fill\n', 'neck\n')
bones = [b['name'] for b in sk['bones']]; W = {}
for b in sk['bones']:
    p = W.get(b.get('parent'), (0, 0)); W[b['name']] = (p[0] + b.get('x', 0), p[1] + b.get('y', 0))
att = sk['skins'][0]['attachments']; slot_bone = {s['name']: s['bone'] for s in sk['slots']}; page, rect = {}, {}; cur = None
L = atl.splitlines()
for i, l in enumerate(L):
    if l.endswith('.png'): cur = l
    elif l.startswith('bounds:'): page[L[i - 1]] = cur; rect[L[i - 1]] = list(map(int, l[7:].split(',')))
def verts(n):
    a = att[n][n]; v = a['vertices']; o = W[slot_bone[n]]
    if len(v) == len(a['uvs']): return [(o[0] + v[i], o[1] + v[i + 1]) for i in range(0, len(v), 2)]
    out, i = [], 0
    while i < len(v):
        k = v[i]; i += 1; x = y = 0
        for _ in range(k): b, bx, by, w = v[i:i + 4]; x += (W[bones[b]][0] + bx) * w; y += (W[bones[b]][1] + by) * w; i += 4
        out.append((x, y))
    return out
def load(n):
    im = Image.open(D / f'{n}.png').convert('RGBA')
    if im.size != (1752, 2336):                         # the web page returns the same picture on its own pixel grid
        a = np.asarray(im, np.float32) / 255; a = np.dstack([a[..., :3] * a[..., 3:], a[..., 3:]]); a = np.dstack([np.asarray(Image.fromarray(a[..., c]).resize((1752, 2336), Image.LANCZOS)) for c in range(4)]).clip(0, 1)
        a = np.dstack([np.divide(a[..., :3], a[..., 3:], out=np.zeros_like(a[..., :3]), where=a[..., 3:] > .004), a[..., 3:]]); im = Image.fromarray((a.clip(0, 1) * 255).astype('uint8'))
    a = np.asarray(im).copy(); a[a[..., 3] < 6] = 0; return Image.fromarray(a)
sheets = {}
sheet = lambda p: sheets.setdefault(p, Image.open(S / p).convert('RGBA'))
# only the repaired box (x0, y0, x1, y1 on the 1752x2336 canvas) comes from the new art, with a soft edge; the rest keeps the original full-resolution pixels
AREA = {'leg_f': (0, 0, 1752, 1352), 'leg_b': (0, 0, 1752, 1375), 'head': (905, 486, 1100, 620)}
def keep(n, im, box):
    if n not in AREA: return im
    x0, y0, w, h = box; x, y, _, _ = rect[n]; old = Image.new('RGBA', im.size); old.paste(sheet(page[n]).crop((x, y, x + w, y + h)), (x0, y0))
    a, b, c, d = AREA[n]; yy, xx = np.mgrid[0:im.height, 0:im.width]; e = lambda v: np.clip(v / 10 + .5, 0, 1); m = (e(xx - a) * e(c - xx) * e(yy - b) * e(d - yy))[..., None] if a else e(d - yy)[..., None]
    f = lambda i: (lambda q: np.dstack([q[..., :3] * q[..., 3:], q[..., 3:]]))(np.asarray(i, np.float32) / 255); q = f(old) * (1 - m) + f(im) * m
    return Image.fromarray((np.dstack([np.divide(q[..., :3], q[..., 3:], out=np.zeros_like(q[..., :3]), where=q[..., 3:] > .004), q[..., 3:]]).clip(0, 1) * 255).astype('uint8'))
for n, f in (('neck', 'neck'), ('torso', 'torso'), ('head', 'head'), ('leg_f', 'leg_near'), ('leg_b', 'leg_far'), ('qb_torso', 'qb_torso')):
    if not (D / f'{f}.png').exists(): print(n, 'skip'); continue
    x0 = min(x for x, _ in verts(n)) + 876; y0 = 2266 - max(y for _, y in verts(n)); x0, y0 = round(x0), round(y0); x, y, w, h = rect[n]; im = keep(n, load(f), (x0, y0, w, h)); full = np.asarray(im)[..., 3]; c = im.crop((x0, y0, x0 + w, y0 + h))
    lost = int((full > 40).sum() - (np.asarray(c)[..., 3] > 40).sum()); sheet(page[n]).paste(c, (x, y)); print(n, (x0, y0, w, h), 'lost px', lost)
# 後髮髮絲之間的小破洞會透出背景，看起來像白點：只補封閉的小洞，用旁邊的髮色墊在後面
def plug(n, most=600):
    from scipy import ndimage as nd
    x, y, w, h = rect[n]; box = (x, y, x + w, y + h); a = np.asarray(sheet(page[n]).crop(box), np.float32) / 255; al = a[..., 3]
    lab, k = nd.label(nd.binary_fill_holes(al > .5) & (al <= .5)); size = nd.sum(np.ones_like(al), lab, range(k + 1)); m = nd.binary_dilation((lab > 0) & (size[lab] < most), iterations=3) & nd.binary_erosion(nd.binary_fill_holes(al > .5), iterations=2)
    g = lambda v: nd.gaussian_filter(v, 5); u = np.dstack([g(a[..., c] * al) / np.maximum(g(al), 1e-3) for c in range(3)]) * .8
    a[m, :3] = (a[..., :3] * al[..., None] + u * (1 - al[..., None]))[m]; a[m, 3] = 1
    was = int((np.asarray(sheet(page[n]).crop(box))[..., 3][m] < 128).sum())
    if m.any(): sheet(page[n]).paste(Image.fromarray((a.clip(0, 1) * 255).astype('uint8')), box[:2])
    print(n, 'plugged px', was)
# 側面後髮：之前補背後藏圖時把髮絲間的空隙和髮尖也填滿，髮尾變成鋸齒平口。y>480 的髮絲範圍換回原圖，只留身體後面那一塊補圖
if (D.parent / 'hair_back.png').exists():
    x0 = round(min(x for x, _ in verts('hair_back')) + 876); y0 = round(2266 - max(y for _, y in verts('hair_back'))); x, y, w, h = rect['hair_back']; box = (x, y, x + w, y + h)
    o = np.asarray(Image.open(D.parent / 'hair_back.png').convert('RGBA').crop((x0, y0, x0 + w, y0 + h))); a = np.asarray(sheet(page['hair_back']).crop(box)).copy()
    for i in range(480 - y0, h):
        q = np.nonzero(o[i, :, 3] > 200)[0]; e = w if i + y0 > 1015 or not len(q) else q[-1] - 3; a[i, :e] = o[i, :e]
    sheet(page['hair_back']).paste(Image.fromarray(a), box[:2])
for n in ('hair_back', 'qb_hair_back', 'bk_hair_back', 'sf_hair_back'): plug(n)
# the neck bends between the head and the chest, like the torso's collar did
px = verts('neck'); vt = []; st = lambda t: (lambda q: q * q * (3 - 2 * q))(max(0, min(1, t)))
for x, y in px:
    k = st((2266 - y - 470) / 90)
    inf = [(b, w) for b, w in (('head', 1 - k), ('chest', k)) if w > 1e-4]; vt.append(len(inf))
    for b, w in inf: vt += [bones.index(b), r(x - W[b][0]), r(y - W[b][1]), r(w, 4)]
att['neck']['neck']['vertices'] = vt; att['neck']['neck']['path'] = 'neck'
# 斜背面的脖子也獨立一層（畫在斜背面的身體後面），出現時機和 qb_torso 一樣
if (D / 'qb_neck.png').exists():
    A = json.loads((S / 'hong_side_air.json').read_text(encoding='utf-8')); im = load('qb_neck'); b = Image.fromarray(((np.asarray(im)[..., 3] > 8) * 255).astype('uint8')).getbbox(); w, h = b[2] - b[0], b[3] - b[1]; p = sheet('hong_side_air.png')
    if 'qb_neck' in A['atlas']: x, y = map(int, A['atlas'][A['atlas'].index('qb_neck') + 1][7:].split(',')[:2])
    else: x, y = 0, p.height + 4; q = Image.new('RGBA', (2048, y + h)); q.paste(p, (0, 0)); sheets['hong_side_air.png'] = p = q; A['atlas'] += ['qb_neck', f'bounds:{x},{y},{w},{h}']; A['atlas'][1] = f'size:2048,{p.height}'; assert p.height <= 4096
    p.paste(im.crop(b), (x, y)); A['at']['qb_neck'] = list(b); (S / 'hong_side_air.json').write_text(json.dumps(A, ensure_ascii=False), encoding='utf-8')
    att['qb_neck'] = {'qb_neck': {'x': r((b[0] + b[2]) / 2 - 876 - W['chest'][0]), 'y': r(2266 - (b[1] + b[3]) / 2 - W['chest'][1]), 'width': w, 'height': h}}
    if not any(s['name'] == 'qb_neck' for s in sk['slots']): sk['slots'].insert(next(i for i, s in enumerate(sk['slots']) if s['name'] == 'qb_torso'), {'name': 'qb_neck', 'bone': 'chest'})
    for an in sk['animations'].values():
        if 'attachment' in an.get('slots', {}).get('qb_torso', {}): an['slots']['qb_neck'] = {'attachment': [{**k, 'name': k.get('name') and 'qb_neck'} for k in an['slots']['qb_torso']['attachment']]}
if (D / 'look.png').exists():
    A = json.loads((S / 'hong_side_air.json').read_text(encoding='utf-8')); im = load('look'); b = Image.fromarray(((np.asarray(im)[..., 3] > 8) * 255).astype('uint8')).getbbox(); x, y, w, h = rect['look']; p = sheet('hong_side_air.png')
    p.paste((0, 0, 0, 0), (x, y, x + w, y + h)); w2, h2 = b[2] - b[0], b[3] - b[1]
    if w2 > w or h2 > h:                                # does not fit its old place: give it a new strip at the bottom
        y = p.height + 4; x = 0; q = Image.new('RGBA', (2048, y + h2)); q.paste(p, (0, 0)); assert q.height <= 4096; sheets['hong_side_air.png'] = p = q
    p.paste(im.crop(b), (x, y)); A['at']['look'] = list(b); i = A['atlas'].index('look'); A['atlas'][i + 1] = f'bounds:{x},{y},{w2},{h2}'; A['atlas'][1] = f'size:2048,{p.height}'
    (S / 'hong_side_air.json').write_text(json.dumps(A, ensure_ascii=False), encoding='utf-8'); print('look', b)
# 後腿（還沒有重生的 leg_far.png 時）：裙下皮膚那道斷掉的陰影，換成新前腿同一套左右明暗的平順膚色；外框、襪口不動
if not (D / 'leg_far.png').exists() and (D / 'leg_near.png').exists():
    from scipy import ndimage as nd
    skin = lambda n, rows: (lambda a: (a, (a[..., 0] > 125) & (a[..., 3] > 200) & (np.arange(a.shape[0])[:, None] < rows)))(np.asarray(sheet(page[n]).crop((rect[n][0], rect[n][1], rect[n][0] + rect[n][2], rect[n][1] + rect[n][3])), np.float32).copy())
    f, fm = skin('leg_f', 300); b, bm = skin('leg_b', 306); t = np.linspace(0, 1, 64); prof = []
    for i in range(60, 280, 10): q = np.nonzero(fm[i])[0]; prof.append([np.interp(t, np.linspace(0, 1, q[-1] - q[0] + 1), f[i, q[0]:q[-1] + 1, c]) for c in range(3)])
    prof = nd.gaussian_filter1d(np.median(prof, 0), 2, axis=1); bm = nd.binary_closing(bm, iterations=3)
    for i in range(306):
        q = np.nonzero(bm[i])[0]
        if len(q) > 8: u = (q - q[0]) / (q[-1] - q[0]); b[i, q, :3] = np.stack([np.interp(u, t, prof[c]) for c in range(3)], 1)
    sheet(page['leg_b']).paste(Image.fromarray(b.astype('uint8')), tuple(rect['leg_b'][:2])); print('leg_b skin', int(bm.sum()))
# 45 度頭（還沒有重生的 look.png 時）：遠側側髮收成一束尖尾、拿掉下巴下面懸空的碎髮、補齊下巴線和脖子
A = json.loads((S / 'hong_side_air.json').read_text(encoding='utf-8'))
if not (D / 'look.png').exists() and not A.get('look_trim'):
    from PIL import ImageDraw
    x, y, w, h = map(int, A['atlas'][A['atlas'].index('look') + 1][7:].split(',')); X, Y = A['at']['look'][:2]; p = sheet('hong_side_air.png'); im = p.crop((x, y, x + w, y + h)); K = 8
    def curve(pts, n=24):                               # Catmull-Rom through the points
        q = [pts[0], *pts, pts[-1]]; out = []
        for i in range(1, len(q) - 2):
            a, b, c, d = (np.array(v, float) for v in q[i - 1:i + 3])
            for t in np.linspace(0, 1, n, endpoint=False): out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
        return out + [pts[-1]]
    def shape(pts, line=0):
        m = Image.new('L', (w * K, h * K)); d = ImageDraw.Draw(m); q = [((u - X) * K, (v - Y) * K) for u, v in pts]
        d.line(q, fill=255, width=round(line * K), joint='curve') if line else d.polygon(q, fill=255)
        return np.asarray(m.resize((w, h), Image.BOX), np.float32)[..., None] / 255
    jaw = curve([(877, 459), (891, 469), (911, 480), (931, 489), (944, 494.5), (956, 497), (963, 495), (972, 488), (985, 477), (1000, 464), (1009, 451), (1014, 438)])
    lock_near = curve([(877, 459), (879, 500), (884, 516), (888, 535), (891, 546), (896, 572), (906, 612)]); far_l = curve([(1009, 451), (1014, 478), (1019, 512), (1027, 558)]); far_r = curve([(1026.5, 556), (1031, 528), (1035, 498), (1037.5, 465), (1038.5, 430), (1039, 400), (1041, 384)])
    a = np.asarray(im, np.float32).copy(); rgb, al = a[..., :3], a[..., 3:] / 255
    drop = shape([*lock_near, (1067, 612), (1067, 384), *far_r[::-1], *far_l[::-1], *jaw[::-1][8:]])
    skin = np.array([212, 151, 141.]); shade = np.array([181, 111, 107.]); ink = np.array([72, 16, 19.]); face = np.array([254, 236, 224.])
    def over(m, c):
        global rgb, al
        out = m + al * (1 - m); rgb = np.divide(c * m + rgb * al * (1 - m), out, out=rgb.copy(), where=out > 1e-3); al = out
    over(shape([(930, 478), (942, 490), (956, 494), (966, 489), (970, 480)]) * shape([*jaw, (1014, 430), (877, 430)]), face)     # 下巴線上兩個小缺口
    al = al * (1 - drop); edge = curve([(942, 494), (939, 510), (932, 527), (930, 541)]); hem = [(930, 541), (909, 529), (905, 534), (888, 526)]
    neck = [*[q for q in jaw if q[0] <= 943], *edge, *hem, (880, 505)]; over(shape(neck) * drop, skin); over(shape([(905, 477), (943, 494), (938, 514), *curve([(938, 514), (921, 500), (905, 477)])]) * shape(neck) * drop, shade); over(shape(edge, 1.7), ink); over(shape([q for q in jaw if q[0] >= 890], 1.7), ink)
    im = Image.fromarray(np.dstack([rgb, al * 255]).clip(0, 255).astype('uint8')); p.paste(im, (x, y)); A['look_trim'] = 1; (S / 'hong_side_air.json').write_text(json.dumps(A, ensure_ascii=False), encoding='utf-8'); print('look trimmed')
for n, im in sheets.items(): im.save(S / n, optimize=True)
# 平常的裙子加長，跟踢腿、跳躍時換上的裙子一樣長（使用者 2026-12-23）；四個角度一起改
LONG = 1.2
for n in ('skirt', 'bk_skirt', 'qb_skirt', 'sf_skirt'):
    a = att[n][n]; k = LONG / a.get('lengthened', 1); a['lengthened'] = LONG; v = a['vertices']; top = max(y for _, y in verts(n)) - 45
    if abs(k - 1) < 1e-6: continue
    if len(v) == len(a['uvs']): o = W[slot_bone[n]][1]; a['vertices'] = [r(top + (q + o - top) * k - o) if i % 2 and q + o < top else q for i, q in enumerate(v)]; continue
    i = 0
    for _, y in verts(n):
        c = v[i]; dy = (y - top) * (k - 1) if y < top else 0
        for z in range(c): v[i + 3 + 4 * z] = r(v[i + 3 + 4 * z] + dy)
        i += 1 + 4 * c
mv.flat_idle(sk)
(S / 'hong_side.json').write_text(json.dumps(sk, ensure_ascii=False, separators=(',', ':')), encoding='utf-8'); (S / 'hong_side.atlas').write_text(atl, encoding='utf-8', newline='\n')
