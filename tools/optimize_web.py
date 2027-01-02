"""網頁版瘦身：把建置出來的 Spine 骨架（原尺寸 PNG 圖集＋JSON）轉成網頁播放用的小檔。

用法：python tools/optimize_web.py [角色 ...]   （不給就做全部 RIGS）

每個角色讀 assets/<角色>/<角色>.json 與 .atlas（建置腳本的原始輸出，留著不動，之後重建仍照舊），
輸出到 assets/<角色>/web/：
  1. 貼圖依 SCALE 縮小（在預乘 alpha 下縮，邊緣不會發黑或發白），裁掉透明邊（留 1px），
     透明處補上鄰近顏色（線性取樣時不會出現暗邊），重新緊密打包，存成 WebP。
     圖集用 Spine 的 offsets 記錄裁掉的邊，網格與區域附件的位置、UV 都不受影響。
  2. 動作精簡：同一條時間軸上可以用直線內插取代的關鍵影格拿掉（旋轉 0.15°、位移 0.5、縮放 0.002、
     網格變形 0.5 以內），數字四捨五入，JSON 壓成一行。帶曲線的時間軸不動。
  3. 檔名帶內容雜湊（例如 hong_side.3fa21c9e.json），內容變了網址就變，不會拿到舊檔。
     同時寫 assets/web.json（角色 → 檔名），hong.html 讀它。
骨架的骨頭、插槽、權重、物理、動作名稱都不變。
"""
import json, sys, hashlib, re
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
RIGS = ['hong', 'hong_side', 'hong_kungfu', 'hong_feather', 'hong_bloodmoon', 'hong_necro', 'hong_dragon']
SCALE = 0.5          # 網頁上紅最多約 1000px 高，骨架高 2150～2300，0.5 仍有餘裕
PAD = 2              # 區塊之間的空隙
MAXPAGE = 2048
TOL = {'rotate': .15, 'translate': .5, 'translatex': .5, 'translatey': .5, 'scale': .002, 'scalex': .002, 'scaley': .002,
       'shear': .15, 'shearx': .15, 'sheary': .15}
DEFORM_TOL = .5


# ---------- 圖集 ----------
def read_atlas(path):
    pages, cur, reg = [], None, None
    for l in path.read_text(encoding='utf-8').splitlines():
        s = l.strip()
        if not s: cur = reg = None; continue
        if ':' not in s:
            if cur is None: cur = {'name': s, 'props': {}, 'regions': []}; pages.append(cur); reg = None
            else: reg = {'name': s, 'props': {}}; cur['regions'].append(reg)
            continue
        k, v = [x.strip() for x in s.split(':', 1)]
        (reg or cur)['props'][k] = v
    return pages


def premul_resize(im, w, h):
    a = np.asarray(im.convert('RGBA'), np.float32) / 255.
    pm = np.concatenate([a[..., :3] * a[..., 3:4], a[..., 3:4]], -1)
    out = []
    for c in range(4):
        out.append(np.asarray(Image.fromarray(pm[..., c]).resize((w, h), Image.LANCZOS), np.float32))
    pm = np.clip(np.stack(out, -1), 0, 1)
    al = pm[..., 3:4]
    rgb = np.where(al > 1e-4, pm[..., :3] / np.maximum(al, 1e-4), 0)
    return np.concatenate([np.clip(rgb, 0, 1), al], -1)


def bleed(a, it=6):
    """透明處填上鄰近不透明像素的顏色（alpha 維持 0），線性取樣時邊緣不會混到黑色。"""
    rgb, al = a[..., :3].copy(), a[..., 3]
    known = al > 0.02
    for _ in range(it):
        if known.all(): break
        acc = np.zeros_like(rgb); cnt = np.zeros(al.shape, np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if not dx and not dy: continue
                k = np.roll(np.roll(known, dy, 0), dx, 1); c = np.roll(np.roll(rgb, dy, 0), dx, 1)
                acc += c * k[..., None]; cnt += k
        new = (~known) & (cnt > 0)
        rgb[new] = acc[new] / cnt[new][:, None]; known = known | new
    return np.concatenate([rgb, al[..., None]], -1)


class MaxRects:
    def __init__(s, w, h): s.w, s.h, s.free, s.used = w, h, [(0, 0, w, h)], []
    def insert(s, w, h):
        best = None
        for fx, fy, fw, fh in s.free:
            if w <= fw and h <= fh:
                sc = (min(fw - w, fh - h), max(fw - w, fh - h), fy, fx)
                if best is None or sc < best[0]: best = (sc, fx, fy)
        if best is None: return None
        x, y = best[1], best[2]; r = (x, y, w, h); s.used.append(r); nf = []
        for f in s.free:
            fx, fy, fw, fh = f
            if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy: nf.append(f); continue
            if x > fx: nf.append((fx, fy, x - fx, fh))
            if x + w < fx + fw: nf.append((x + w, fy, fx + fw - x - w, fh))
            if y > fy: nf.append((fx, fy, fw, y - fy))
            if y + h < fy + fh: nf.append((fx, y + h, fw, fy + fh - y - h))
        s.free = [a for a in nf if not any(a != b and a[0] >= b[0] and a[1] >= b[1] and a[0] + a[2] <= b[0] + b[2] and a[1] + a[3] <= b[1] + b[3] for b in nf)]
        return x, y


def pack(items):
    """items: [(key, w, h)] → [(key, page, x, y)], 頁面尺寸列表。先試用一頁放完的最小尺寸。"""
    area = sum((w + PAD) * (h + PAD) for _, w, h in items)
    order = sorted(items, key=lambda t: (-max(t[1], t[2]), -t[1] * t[2]))
    side = 256
    while side * side < area * 1.05 and side < MAXPAGE: side *= 2
    for W, H in [(side, side // 2), (side, side)] + ([(MAXPAGE, MAXPAGE)] if side < MAXPAGE else []):
        if W < max(w for _, w, _ in items) + PAD or H < max(h for _, _, h in items) + PAD: continue
        mr = MaxRects(W, H); res = []
        for k, w, h in order:
            p = mr.insert(w + PAD, h + PAD)
            if p is None: break
            res.append((k, 0, p[0], p[1]))
        else:
            return res, [(W, H)]
    pages, res, rest = [], [], order
    while rest:
        mr = MaxRects(MAXPAGE, MAXPAGE); left = []
        for k, w, h in rest:
            p = mr.insert(w + PAD, h + PAD)
            if p is None: left.append((k, w, h)); continue
            res.append((k, len(pages), p[0], p[1]))
        if len(left) == len(rest): raise SystemExit('區塊放不進 2048 頁面')
        pages.append((MAXPAGE, MAXPAGE)); rest = left
    return res, pages


def crop_pages(res, items, pages):
    """頁面裁到實際用到的範圍（四的倍數）。"""
    size = {k: (w, h) for k, w, h in items}; out = []
    for i, (W, H) in enumerate(pages):
        mw = mh = 4
        for k, p, x, y in res:
            if p == i: mw = max(mw, x + size[k][0]); mh = max(mh, y + size[k][1])
        out.append((int((mw + 3) // 4 * 4), int((mh + 3) // 4 * 4)))
    return out


def optimize_atlas(src_atlas, stem):
    pages = read_atlas(src_atlas); regions = {}
    for pg in pages:
        img = Image.open(src_atlas.parent / pg['name'])
        for r in pg['regions']:
            pr = r['props']
            assert 'rotate' not in pr and 'offsets' not in pr, f"{r['name']}: 已旋轉或已裁切的區塊不支援"
            x, y, w, h = map(int, pr['bounds'].split(','))
            sw, sh = max(1, round(w * SCALE)), max(1, round(h * SCALE))
            a = premul_resize(img.crop((x, y, x + w, y + h)), sw, sh)
            ys, xs = np.nonzero(a[..., 3] > 1 / 255)
            if len(xs): x0, x1, y0, y1 = max(xs.min() - 1, 0), min(xs.max() + 2, sw), max(ys.min() - 1, 0), min(ys.max() + 2, sh)
            else: x0, y0, x1, y1 = 0, 0, 1, 1
            a = bleed(a[y0:y1, x0:x1])
            regions[r['name']] = dict(img=a, ox=x0, oyt=y0, ow=sw, oh=sh, w=x1 - x0, h=y1 - y0)
    items = [(k, v['w'], v['h']) for k, v in regions.items()]
    res, psz = pack(items)
    psz = crop_pages(res, items, psz)
    canv = [np.zeros((H, W, 4), np.float32) for W, H in psz]
    for k, p, x, y in res:
        v = regions[k]; canv[p][y:y + v['h'], x:x + v['w']] = v['img']; v['at'] = (p, x, y)
    names, blobs = [], []
    for i, c in enumerate(canv):
        im = Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')
        tmp = ROOT / 'tools' / '_tmp.webp'; im.save(tmp, 'WEBP', quality=90, method=6, alpha_quality=100)
        b = tmp.read_bytes(); tmp.unlink(); blobs.append(b)
        names.append(f"{stem}{'' if i == 0 else '_' + str(i + 1)}.{hashlib.sha1(b).hexdigest()[:8]}.webp")
    lines = []
    for i, (W, H) in enumerate(psz):
        if lines: lines.append('')
        lines += [names[i], f'size:{W},{H}', 'filter:Linear,Linear']
        for k, v in regions.items():
            p, x, y = v['at']
            if p != i: continue
            lines += [k, f"bounds:{x},{y},{v['w']},{v['h']}"]
            if (v['w'], v['h']) != (v['ow'], v['oh']):
                lines.append(f"offsets:{v['ox']},{v['oh'] - v['oyt'] - v['h']},{v['ow']},{v['oh']}")
    return '\n'.join(lines) + '\n', list(zip(names, blobs)), [tuple(s) for s in psz]


# ---------- 動作精簡 ----------
def dp_keep(T, V, tol):
    keep = {0, len(T) - 1}; st = [(0, len(T) - 1)]
    while st:
        i, j = st.pop()
        if j - i < 2: continue
        u = ((T[i + 1:j] - T[i]) / max(T[j] - T[i], 1e-9))[:, None]
        e = np.abs(V[i + 1:j] - (V[i] * (1 - u) + V[j] * u)).max(1); k = int(e.argmax())
        if e[k] > tol: k += i + 1; keep.add(k); st += [(i, k), (k, j)]
    return sorted(keep)


def linear(keys): return all(('curve' not in k) for k in keys)


def simplify_tl(typ, keys):
    if len(keys) < 3 or not linear(keys) or typ not in TOL: return keys
    fields = sorted({f for k in keys for f in k if f not in ('time', 'curve')})
    if not fields: return keys
    dflt = 1. if typ.startswith('scale') else 0.
    T = np.array([k.get('time', 0.) for k in keys]); V = np.array([[k.get(f, dflt) for f in fields] for k in keys], float)
    return [keys[i] for i in dp_keep(T, V, TOL[typ])]


def simplify_deform(keys, n):
    if len(keys) < 3 or not linear(keys): return keys
    n = max([n] + [k.get('offset', 0) + len(k.get('vertices', [])) for k in keys])
    V = np.zeros((len(keys), n))
    for i, k in enumerate(keys):
        o = k.get('offset', 0); v = k.get('vertices', []); V[i, o:o + len(v)] = v
    T = np.array([k.get('time', 0.) for k in keys])
    return [keys[i] for i in dp_keep(T, V, DEFORM_TOL)]


def rnd(o, nd):
    if isinstance(o, float): r = round(o, nd); return int(r) if r == int(r) else r
    if isinstance(o, list): return [rnd(x, nd) for x in o]
    if isinstance(o, dict): return {k: (rnd(v, 4) if k == 'time' else rnd(v, nd)) for k, v in o.items()}
    return o


def optimize_json(d):
    before = after = 0
    vlen = {}
    for sk in d.get('skins', []):
        for slot, atts in sk.get('attachments', {}).items():
            for an, a in atts.items():
                if a.get('type') == 'mesh' and 'uvs' in a: vlen[(sk['name'], slot, an)] = len(a['uvs'])
    for an, A in d.get('animations', {}).items():
        for b, tls in A.get('bones', {}).items():
            for typ, keys in tls.items():
                before += len(keys); tls[typ] = rnd(simplify_tl(typ, keys), 3 if typ.startswith('scale') else 2); after += len(tls[typ])
        for skin, slots in A.get('attachments', {}).items():
            for slot, atts in slots.items():
                for att, tls in atts.items():
                    if 'deform' in tls:
                        n = vlen.get((skin, slot, att))
                        keys = tls['deform']; before += len(keys)
                        if n: keys = simplify_deform(keys, n)
                        tls['deform'] = rnd(keys, 2); after += len(keys)
    return before, after


def run(rig):
    src = ASSETS / rig; out = src / 'web'
    d = json.loads((src / f'{rig}.json').read_text(encoding='utf-8'))
    b, a = optimize_json(d)
    atlas, pages, psz = optimize_atlas(src / f'{rig}.atlas', rig)
    js = json.dumps(d, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    jn = f'{rig}.{hashlib.sha1(js).hexdigest()[:8]}.json'
    at = atlas.encode('utf-8'); an = f'{rig}.{hashlib.sha1(at).hexdigest()[:8]}.atlas'
    out.mkdir(exist_ok=True)
    for f in out.iterdir(): f.unlink()
    (out / jn).write_bytes(js); (out / an).write_bytes(at)
    for n, blob in pages: (out / n).write_bytes(blob)
    old = (src / f'{rig}.json').stat().st_size + sum((src / p['name']).stat().st_size for p in read_atlas(src / f'{rig}.atlas'))
    new = sum(f.stat().st_size for f in out.iterdir())
    oldpx = sum(Image.open(src / p['name']).size[0] * Image.open(src / p['name']).size[1] for p in read_atlas(src / f'{rig}.atlas'))
    newpx = sum(w * h for w, h in psz)
    print(f'{rig}: 關鍵影格 {b}→{a}，檔案 {old / 1e6:.1f}MB→{new / 1e6:.1f}MB，貼圖 {oldpx * 4 / 1e6:.0f}MB→{newpx * 4 / 1e6:.0f}MB 顯示記憶體，頁面 {psz}')
    return {'json': f'assets/{rig}/web/{jn}', 'atlas': f'assets/{rig}/web/{an}'}


if __name__ == '__main__':
    todo = sys.argv[1:] or RIGS
    mf = ASSETS / 'web.json'
    man = json.loads(mf.read_text(encoding='utf-8')) if mf.exists() else {}
    for r in todo: man[r] = run(r)
    mf.write_text(json.dumps(man, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
