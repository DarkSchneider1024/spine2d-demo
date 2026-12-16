"""Copy the 側面_NB3 parts and paint the bare thighs back on the two legs.

The NB3 legs carry the black stockings all the way up, but the answer image shows bare skin between the skirt hem
and the stocking band. For each leg: where the answer image shows this leg and the colours differ, take the answer's
pixels; the rest of the thigh above the band (hidden under the skirt) gets a skin colour mapped from the leg's own
shading. The originals are not touched; output goes to a new folder.
Usage: prep_side.py <側面_NB3 dir> <out dir>
"""
import sys, shutil, numpy as np, cv2
from pathlib import Path
from PIL import Image
SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
ORDER = ['hair_back', 'arm_near', 'leg_far', 'leg_near', 'torso', 'skirt', 'arm_far', 'head']
for n in ORDER + ['answer']: shutil.copy(SRC / f'{n}.png', OUT / f'{n}.png')
ans = np.array(Image.open(SRC / 'answer.png').convert('RGBA')).astype(np.float32)
P = {n: np.array(Image.open(SRC / f'{n}.png').convert('RGBA')).astype(np.float32) for n in ORDER}
A = ans[..., 3] > 230
comp = np.zeros(ans.shape[:2] + (3,), np.float32); top = np.full(A.shape, -1)
for i, n in enumerate(ORDER):
    a = P[n][..., 3:] / 255; comp = comp * (1 - a) + P[n][..., :3] * a; top[a[..., 0] > 0.5] = i
d = np.abs(comp - ans[..., :3]).mean(-1)
H, W = A.shape; YY, XX = np.mgrid[0:H, 0:W]
for leg in ('leg_far', 'leg_near'):
    L = P[leg]; la = L[..., 3] > 128
    bad = (top == ORDER.index(leg)) & A & (d > 30) & la
    n, lab, st, _ = cv2.connectedComponentsWithStats(bad.astype(np.uint8))
    keep = np.zeros_like(bad)
    for k in range(1, n):
        if st[k, 4] > 400: keep |= lab == k
    keep = cv2.morphologyEx(keep.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)).astype(bool) & la
    ys, xs = np.nonzero(keep)
    # stocking band top: lowest skin pixel per column, fitted with a line
    cols = {}
    for x, y in zip(xs, ys): cols[x] = max(cols.get(x, 0), y)
    cx = np.array(sorted(cols)); cy = np.array([cols[x] for x in cx])
    m, b = np.polyfit(cx, cy, 1)
    lum = L[..., :3].mean(-1)
    # stocking band top in this part: per column, the strongest light->dark step near the fitted line
    gy = cv2.Sobel(cv2.GaussianBlur(lum, (0, 0), 1.5), cv2.CV_32F, 0, 1, ksize=5)
    band = np.full(W, np.nan)
    xs_l = np.nonzero(la.any(0))[0]
    for x in xs_l:
        y0 = int(m * x + b)
        lo, hi = max(0, y0 - 45), min(H - 1, y0 + 30)
        col = gy[lo:hi, x] * la[lo:hi, x]
        if col.size and col.min() < -20: band[x] = lo + int(np.argmin(col))
    ok = ~np.isnan(band[xs_l]); bx = xs_l[ok]; byv = band[xs_l][ok]
    med = cv2.medianBlur(byv.astype(np.float32).reshape(1, -1), 5).ravel() if len(byv) > 5 else byv
    bandf = np.interp(np.arange(W), bx, med)
    above = YY < bandf[None, :] - 1
    thigh = la & above
    keep &= above & (ans[..., :3].mean(-1) > 90)
    edge = la & ~cv2.erode(la.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    line = edge & (lum < 40)                       # keep the outline of the leg
    out = L.copy()
    region = thigh & ~line
    vis = keep & ~line
    # hidden thigh: extend the visible skin upward column by column, then smooth
    fill = np.zeros((H, W, 3), np.float32); have = np.zeros(W, bool); colc = np.zeros((W, 3), np.float32)
    for x in np.nonzero(region.any(0))[0]:
        ys_ = np.nonzero(vis[:, x])[0]
        if len(ys_) >= 6: colc[x] = np.median(ans[ys_[len(ys_) // 3:], x, :3], 0); have[x] = True
    hx = np.nonzero(have)[0]
    for x in np.nonzero(region.any(0))[0]:
        if not have[x]: colc[x] = colc[hx[np.argmin(np.abs(hx - x))]]
    colc = cv2.GaussianBlur(colc.reshape(1, -1, 3), (0, 0), 22).reshape(-1, 3)
    fill[:] = colc[None, :, :]
    # gentle top-to-bottom shading so the hidden part is not flat
    yt = np.nonzero(region.any(1))[0]
    shade = 0.93 + 0.07 * np.clip((YY - yt.min()) / max(1, yt.max() - yt.min()), 0, 1)
    fill *= shade[..., None]
    out[..., :3][region] = fill[region]
    out[..., :3][vis] = ans[..., :3][vis]
    seam = cv2.dilate(vis.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool) & region & \
           ~cv2.erode(vis.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
    blur = cv2.GaussianBlur(out[..., :3], (0, 0), 2.5)
    out[..., :3][seam] = blur[seam]
    Image.fromarray(out.astype(np.uint8), 'RGBA').save(OUT / f'{leg}.png')
    print(leg, 'skin px visible', int(keep.sum()), 'thigh px', int(thigh.sum()), 'band line y = %.3f x + %.1f' % (m, b))
