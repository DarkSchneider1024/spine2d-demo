"""Split each side-view arm image into upper arm / forearm / hand (new files in side_v3; originals untouched).
Elbow: both pieces get a round cap around the sleeve centre at the elbow, so a bent arm overlaps cleanly.
Wrist: the hand is cut just below the white cuff and given a short skin stub that hides under the cuff."""
import json, sys
import numpy as np
from PIL import Image
SRC, DST = sys.argv[1], sys.argv[2]
ARMS = {'arm_far': ((777, 630), (657, 886)), 'arm_near': ((880, 615), (1017, 886))}
info = {}
def ss(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
for f, (S, E0) in ARMS.items():
    a = np.array(Image.open(f'{SRC}/{f}.png').convert('RGBA')).astype(np.float32)
    H, W_ = a.shape[:2]; yy, xx = np.mgrid[0:H, 0:W_]
    al = a[:, :, 3] > 128; rgb = a[:, :, :3]
    S = np.array(S, float); E0 = np.array(E0, float)
    d1 = (E0 - S) / np.linalg.norm(E0 - S); n = np.array([-d1[1], d1[0]])
    ts = [t for t in range(-140, 141) if al[int(E0[1] + n[1] * t), int(E0[0] + n[0] * t)]]
    E = E0 + n * (min(ts) + max(ts)) / 2; R = (max(ts) - min(ts)) / 2 + 3
    # cuff: white band; its centre is the wrist pivot
    white = al & (rgb.min(2) > 200) & ((rgb.max(2) - rgb.min(2)) < 25)
    wy, wx = np.nonzero(white)
    C0 = np.array([wx.mean(), wy.mean()])
    keep = np.hypot(wx - C0[0], wy - C0[1]) < 70; wx, wy = wx[keep], wy[keep]
    C = np.array([wx.mean(), wy.mean()])
    d2 = (C - E) / np.linalg.norm(C - E)
    s2c = (xx - C[0]) * d2[0] + (yy - C[1]) * d2[1]          # along the forearm from the cuff centre
    skin = al & (rgb[:, :, 0] > 190) & (rgb[:, :, 0] - rgb[:, :, 2] > 25) & (np.hypot(xx - C[0], yy - C[1]) < 140)
    s_cuff_bot = float(np.percentile(s2c[skin], 3)) + 1      # where the hand comes out of the cuff
    s1 = (xx - E[0]) * d1[0] + (yy - E[1]) * d1[1]           # along the upper arm from the elbow
    sE2 = (xx - E[0]) * d2[0] + (yy - E[1]) * d2[1]
    rE = np.hypot(xx - E[0], yy - E[1])
    cut = s_cuff_bot - 3
    handm = (s2c > cut).astype(np.float32) * ss((s2c - cut) / 2.0 + 0.5)
    hand = a.copy(); hand[:, :, 3] *= handm
    # skin stub under the cuff: repeat the first rows of the hand back up the forearm
    band = (s2c > cut + 3) & (s2c < cut + 9) & (hand[:, :, 3] > 200) & skin
    stub = np.zeros_like(a)
    by, bx = np.nonzero(band)
    for k in range(0, 34):
        sx = np.round(bx - d2[0] * k).astype(int); sy = np.round(by - d2[1] * k).astype(int)
        ok = (sx >= 0) & (sx < W_) & (sy >= 0) & (sy < H)
        stub[sy[ok], sx[ok]] = a[by[ok], bx[ok]]
    stub[:, :, 3] *= (s2c <= cut + 2)
    hand_out = stub.copy(); m = hand[:, :, 3:4] / 255
    hand_out[:, :, :3] = hand[:, :, :3] * m + stub[:, :, :3] * (1 - m)
    hand_out[:, :, 3] = np.maximum(hand[:, :, 3], stub[:, :, 3])
    rest = a.copy(); rest[:, :, 3] *= (1 - handm)
    upm = ((s1 <= 0) | (rE <= R)).astype(np.float32)
    upper = rest.copy(); upper[:, :, 3] *= upm
    fom = ((sE2 >= 0) | (rE <= R)).astype(np.float32) * (1 - ((skin) & (s2c > -40)))
    fore = rest.copy(); fore[:, :, 3] *= fom
    # a soft dark rim on the forearm's cap reads as the elbow crease
    rim = ((sE2 < 0) & (rE > R - 7) & (rE <= R)).astype(np.float32) * 0.8
    fore[:, :, :3] = fore[:, :, :3] * (1 - rim[..., None]) + np.array([16, 14, 20]) * rim[..., None]
    for nm, im in [('upper', upper), ('fore', fore), ('hand', hand_out)]:
        Image.fromarray(np.clip(im, 0, 255).astype(np.uint8), 'RGBA').save(f'{DST}/{f}_{nm}.png')
    info[f] = {'elbow': [round(float(v), 1) for v in E], 'wrist': [round(float(v), 1) for v in C], 'R': round(R, 1)}
json.dump(info, open(f'{DST}/arm_split.json', 'w'), indent=1)
print(info)
