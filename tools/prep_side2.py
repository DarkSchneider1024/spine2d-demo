"""Second pass on the side parts (copies only): fill hidden regions so motion never shows the background.
  hair_back: paint hair where the head and the neck/back cover it at rest (it was left empty in the source art),
             and close the ear notch.
  neck_fill: a new backing layer for the gap between the chin, the hanging side lock and the collar.
Usage: prep_side2.py <side_v1 dir> <out dir>"""
import sys, numpy as np, cv2
from pathlib import Path
from PIL import Image
src, dst = Path(sys.argv[1]), Path(sys.argv[2]); dst.mkdir(parents=True, exist_ok=True)
load = lambda n: np.array(Image.open(src / f'{n}.png').convert('RGBA'))
for p in src.glob('*.png'):
    Image.open(p).save(dst / p.name)
hb, head, torso = load('hair_back'), load('head'), load('torso')
A = lambda im: im[:, :, 3].astype(np.float32) / 255
H, C = A(hb) > 0.5, (A(head) > 0.5) | (A(torso) > 0.5)
ys = np.nonzero(H.any(1))[0]
F = np.zeros_like(H)
for y in range(ys.min(), ys.max() + 1):
    xs = np.nonzero(H[y])[0]
    if not len(xs): continue
    reach = 90 if y < 600 else (70 if y < 900 else 40)
    F[y, xs.min():xs.max() + reach] = True
F &= C | cv2.morphologyEx(H.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((31, 31), np.uint8)).astype(bool)
F &= ~H
F = cv2.morphologyEx(F.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
rgb = hb[:, :, :3].copy()
mask = (~H).astype(np.uint8) * 255
filled = cv2.inpaint(rgb, mask, 9, cv2.INPAINT_TELEA)
Fd = cv2.dilate(F.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32)
fa = cv2.GaussianBlur(Fd, (5, 5), 1.0) * (Fd > 0)
oa = A(hb)
alpha = 1 - (1 - oa) * (1 - fa)
fill_rgb = filled.astype(np.float32) * 0.9
rgb_o = (hb[:, :, :3] * oa[..., None] + fill_rgb * ((1 - oa) * fa)[..., None]) / np.maximum(alpha, 1e-4)[..., None]
out = np.dstack([rgb_o.clip(0, 255), alpha[..., None] * 255]).astype(np.uint8)
Image.fromarray(out, 'RGBA').save(dst / 'hair_back.png')
print('hair_back filled px', int(F.sum()))

# neck_fill: closing of head+torso around the neck, minus what they already cover
U = ((A(head) > 0.5) | (A(torso) > 0.5)).astype(np.uint8)
clos = cv2.morphologyEx(U, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61))).astype(bool)
yy, xx = np.mgrid[0:U.shape[0], 0:U.shape[1]]
zone = (yy > 430) & (yy < 700) & (xx > 760) & (xx < 1010)
N = cv2.dilate((clos & zone).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & zone
# shadowed neck skin, darker toward the hair at the back
skin = torso[(yy > 440) & (yy < 520) & (xx > 820) & (xx < 900) & (A(torso) > 0.9)][:, :3].reshape(-1, 3).astype(np.float32)
base = np.median(skin, 0) * 0.62 if len(skin) else np.array([140., 95, 92])
dark = np.array([34., 30, 38])
t = np.clip((960 - xx) / 160.0, 0, 1)[..., None]
col = base * (1 - t) + dark * t
nf = np.zeros_like(hb); nf[N, :3] = col[N].astype(np.uint8)
nf[:, :, 3] = (cv2.GaussianBlur(N.astype(np.float32), (7, 7), 1.6) * N * 255).astype(np.uint8)
Image.fromarray(nf, 'RGBA').save(dst / 'neck_fill.png')
print('neck_fill px', int(N.sum()))
