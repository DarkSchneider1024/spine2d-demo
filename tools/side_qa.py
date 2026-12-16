import sys, numpy as np, cv2
from PIL import Image
D = sys.argv[1]
ORDER = ['hair_back', 'arm_far', 'leg_far', 'leg_near', 'skirt', 'torso', 'head', 'arm_near']
ans = np.array(Image.open(f'{D}/answer.png').convert('RGBA')).astype(np.float32) / 255
H, W = ans.shape[:2]
L = {n: np.array(Image.open(f'{D}/{n}.png').convert('RGBA')).astype(np.float32) / 255 for n in ORDER}
comp = np.zeros((H, W, 3), np.float32); ca = np.zeros((H, W), np.float32)
top = np.full((H, W), -1)
for i, n in enumerate(ORDER):
    a = L[n][..., 3]; comp = comp * (1 - a[..., None]) + L[n][..., :3] * a[..., None]; ca = ca + a * (1 - ca)
    top[a > 0.5] = i
A = ans[..., 3]
hole = (A > 0.9) & (ca < 0.5); extra = (A < 0.1) & (ca > 0.5)
print('answer px', int((A > 0.5).sum()), 'holes', int(hole.sum()), 'extra', int(extra.sum()))
both = (A > 0.9) & (ca > 0.9)
d = np.abs(comp - ans[..., :3]).mean(-1)
print('mean colour diff where both opaque', round(float(d[both].mean() * 255), 1), ' >40/255 px', int((d[both] > 40 / 255).sum()))
for i, n in enumerate(ORDER):
    vis = (top == i) & (A > 0.9)
    a = L[n][..., 3] > 0.5
    print(f'{n:10s} visible {int(vis.sum()):7d} diff {float(d[vis].mean()*255) if vis.any() else 0:5.1f} bad>40 {int((d[vis] > 40/255).sum()):6d}  outside-answer {int((a & (A < 0.1)).sum()):5d}')
# hole clusters
n, lab, st, cen = cv2.connectedComponentsWithStats(hole.astype(np.uint8))
big = sorted([(st[k, 4], tuple(st[k, :4])) for k in range(1, n) if st[k, 4] > 80], reverse=True)[:12]
print('hole blobs (area, x,y,w,h):', big)
n, lab, st, cen = cv2.connectedComponentsWithStats(extra.astype(np.uint8))
big = sorted([(st[k, 4], tuple(st[k, :4])) for k in range(1, n) if st[k, 4] > 80], reverse=True)[:12]
print('extra blobs:', big)
# visual: composite over grey, answer, and diff heat
bg = np.full((H, W, 3), 0.85, np.float32)
c1 = bg * (1 - ca[..., None]) + comp * ca[..., None]
c0 = bg * (1 - A[..., None]) + ans[..., :3] * A[..., None]
heat = c0.copy(); heat[hole] = [0, 0.6, 1]; heat[extra] = [1, 0, 1]; bad = (d > 40 / 255) & both; heat[bad] = [1, 0.1, 0.1]
out = np.concatenate([c0, c1, heat], 1)[100:2300, 400:]
out = cv2.resize((out * 255).astype(np.uint8), None, fx=0.4, fy=0.4, interpolation=cv2.INTER_AREA)
Image.fromarray(out).save(sys.argv[2])
