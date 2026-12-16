import json, sys, numpy as np, cv2
from PIL import Image
dir_, inp, outp = sys.argv[1], sys.argv[2], sys.argv[3]
crop = [int(v) for v in sys.argv[4].split(',')] if len(sys.argv) > 4 else [281, 60, 1381, 2480]
pages = [np.array(Image.open(f'{dir_}/{n}').convert('RGBA')).astype(np.float32)/255 for n in ('hong.png','hong_2.png')]
H, Wd = 2496, 1662
canvas = np.zeros((H, Wd, 3), np.float32); canvas[:] = (247/255, 239/255, 232/255)
for s in json.load(open(inp)):
    pg = pages[s['page']]; v = np.array(s['verts']).reshape(-1, 2); uv = np.array(s['uvs']).reshape(-1, 2)
    P = np.stack([v[:, 0] + 831, 2436 - v[:, 1]], 1); T = uv * 2048
    tris = np.array(s['tris']).reshape(-1, 3)
    for t in tris:
        src = T[t].astype(np.float32); dst = P[t].astype(np.float32)
        x0, y0 = np.floor(dst.min(0)).astype(int) - 1; x1, y1 = np.ceil(dst.max(0)).astype(int) + 2
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, Wd), min(y1, H)
        if x1 <= x0 or y1 <= y0: continue
        M = cv2.getAffineTransform(src, (dst - [x0, y0]).astype(np.float32))
        patch = cv2.warpAffine(pg, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        mask = np.zeros((y1 - y0, x1 - x0), np.float32)
        cv2.fillConvexPoly(mask, np.round((dst - [x0, y0]) * 16).astype(np.int32), 1.0, lineType=cv2.LINE_AA, shift=4)
        a = patch[:, :, 3:4] * mask[:, :, None]
        reg = canvas[y0:y1, x0:x1]; reg[:] = reg * (1 - a) + patch[:, :, :3] * a
x0, y0, x1, y1 = crop
Image.fromarray((canvas[y0:y1, x0:x1] * 255).clip(0, 255).astype(np.uint8)).save(outp)
