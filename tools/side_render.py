import json, sys, numpy as np, cv2
from PIL import Image
dir_, inp, outp = sys.argv[1], sys.argv[2], sys.argv[3]
crop = [int(v) for v in sys.argv[4].split(',')]
scale = float(sys.argv[5]) if len(sys.argv) > 5 else 1
pages = [np.array(Image.open(f'{dir_}/{n}').convert('RGBA')).astype(np.float32)/255 for n in ('hong_side.png','hong_side_2.png')]
H, Wd = 2900, 2600
tiles = []
for shot in json.load(open(inp)):
    canvas = np.zeros((H, Wd, 3), np.float32); canvas[:] = (247/255, 239/255, 232/255)
    clip = None; clip_end = None
    for s in shot['slots']:
        v = np.array(s['verts']).reshape(-1, 2); P = np.stack([v[:, 0] + 1200, 2700 - v[:, 1]], 1)
        if s.get('clip'):
            clip = np.zeros((H, Wd), np.float32)
            cv2.fillPoly(clip, [np.round(P * 16).astype(np.int32)], 1.0, lineType=cv2.LINE_AA, shift=4)
            clip_end = s['end']; continue
        pg = pages[s['page']]; uv = np.array(s['uvs']).reshape(-1, 2); T = uv * 2048
        for t in np.array(s['tris']).reshape(-1, 3):
            src = T[t].astype(np.float32); dst = P[t].astype(np.float32)
            x0, y0 = np.floor(dst.min(0)).astype(int) - 1; x1, y1 = np.ceil(dst.max(0)).astype(int) + 2
            x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, Wd), min(y1, H)
            if x1 <= x0 or y1 <= y0: continue
            M = cv2.getAffineTransform(src, (dst - [x0, y0]).astype(np.float32))
            patch = cv2.warpAffine(pg, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
            mask = np.zeros((y1 - y0, x1 - x0), np.float32)
            cv2.fillConvexPoly(mask, np.round((dst - [x0, y0]) * 16).astype(np.int32), 1.0, lineType=cv2.LINE_AA, shift=4)
            if clip is not None: mask = mask * clip[y0:y1, x0:x1]
            a = patch[:, :, 3:4] * mask[:, :, None] * s.get('alpha', 1)
            reg = canvas[y0:y1, x0:x1]; reg[:] = reg * (1 - a) + patch[:, :, :3] * a
        if clip is not None and s['name'] == clip_end: clip = None
    x0, y0, x1, y1 = crop
    im = (canvas[y0:y1, x0:x1] * 255).clip(0, 255).astype(np.uint8)
    im = cv2.resize(im, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    cv2.putText(im, f"{shot['anim']} {shot['t']}", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
    tiles.append(im)
cols = 4; rows = (len(tiles) + cols - 1) // cols
h, w = tiles[0].shape[:2]; sheet = np.full((rows * h, cols * w, 3), 255, np.uint8)
for i, t in enumerate(tiles): sheet[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w] = t
Image.fromarray(sheet).save(outp)
