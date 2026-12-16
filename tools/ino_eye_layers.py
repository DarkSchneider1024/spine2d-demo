"""Resample the Inochi2D 紅's eye layers (眼白/虹膜/眼高光/下睫毛/上眼影紅尾/上睫毛) onto the Spine canvas.
Read-only on the .inp; writes ino_<part>_<side>.png (1662x2496 canvas) into the output folder.
Placement: one similarity for the whole head, from the face layer (素臉 alpha box -> face.png alpha box),
so the eyes land where the Inochi2D model has them relative to the face.
  python3 ino_eye_layers.py <hong.inp> <spine layers dir> <out dir>"""
import json, struct, sys, io, numpy as np, cv2
from PIL import Image
from pathlib import Path
inp, lay, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
b = open(inp, 'rb').read(); n = struct.unpack('>I', b[8:12])[0]; j = json.loads(b[12:12 + n])
o = 12 + n + 8; cnt = struct.unpack('>I', b[o:o + 4])[0]; o += 4; tex = []
for i in range(cnt):
    ln = struct.unpack('>I', b[o:o + 4])[0]; tex.append(b[o + 5:o + 5 + ln]); o += 5 + ln
nodes = {}
def walk(nd, off=np.zeros(2)):
    t = np.array(nd.get('transform', {}).get('trans', [0, 0, 0])[:2], float); w = off + t
    nodes[nd['name']] = (nd, w)
    for c in nd.get('children', []): walk(c, w)
walk(j['nodes'])
PART = {'brow': '眉', 'sclera': '眼白', 'iris': '虹膜', 'hi': '眼高光', 'lower_lash': '下睫毛', 'wing': '上眼影紅尾', 'upper_lash': '上睫毛'}
def tex_of(nd): return np.array(Image.open(io.BytesIO(tex[nd['textures'][0]])).convert('RGBA'))
def alpha_box(nd, w):
    V = np.array(nd['mesh']['verts']).reshape(-1, 2) + w; UV = np.array(nd['mesh']['uvs']).reshape(-1, 2)
    im = tex_of(nd)[..., 3]; th, tw = im.shape
    X = np.hstack([UV * [tw, th], np.ones((len(UV), 1))]); A, *_ = np.linalg.lstsq(X, V, rcond=None)
    ys, xs = np.nonzero(im > 32); P = np.stack([xs, ys, np.ones_like(xs)], 1) @ A
    return P.min(0), P.max(0)
lo, hi = alpha_box(*nodes['紅_素臉'])
a = np.array(Image.open(lay / 'face.png').getchannel('A')); ys, xs = np.nonzero(a > 32)
S = (ys.max() - ys.min()) / (hi[1] - lo[1])
OFF = np.array([(xs.min() + xs.max()) / 2 - S * (lo[0] + hi[0]) / 2, ys.min() - S * lo[1]])
info = {'S': float(S), 'off': OFF.tolist()}
for s in 'RL':
    info[s] = {}
    for part, zh in PART.items():
        nd, w = nodes[f'紅_{"右" if s == "R" else "左"}眉' if part == 'brow' else f'紅_{zh}_{s}']
        V = np.array(nd['mesh']['verts']).reshape(-1, 2) + w; UV = np.array(nd['mesh']['uvs']).reshape(-1, 2)
        im = tex_of(nd).astype(np.float32)
        th, tw = im.shape[:2]
        P = OFF + V * S                                  # canvas px
        T = UV * [tw, th]                                # texture px
        X = np.hstack([T, np.ones((len(T), 1))]); A, res, *_ = np.linalg.lstsq(X, P, rcond=None)
        err = np.abs(X @ A - P).max()
        M = A.T                                          # 2x3 texture -> canvas
        # premultiply so the downscale doesn't bleed dark fringes
        pm = im.copy(); pm[..., :3] *= pm[..., 3:4] / 255
        big = cv2.warpAffine(pm, M.astype(np.float32), (1662, 2496), flags=cv2.INTER_LINEAR)
        al = big[..., 3:4]; rgb = np.where(al > 0, big[..., :3] * 255 / np.maximum(al, 1e-3), 0)
        res_im = np.concatenate([np.clip(rgb, 0, 255), np.clip(al, 0, 255)], 2).astype(np.uint8)
        Image.fromarray(res_im).save(out / f'ino_{part}_{s}.png')
        info[s][part] = {'fit_err_px': round(float(err), 2)}
json.dump(info, open(out / 'ino_eye_layers.json', 'w'), indent=1)
print(json.dumps(info))
