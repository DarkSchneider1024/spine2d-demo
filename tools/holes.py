import sys, numpy as np, cv2, json
from PIL import Image
sheet = np.array(Image.open(sys.argv[1]).convert('RGB')).astype(int); shots = json.load(open(sys.argv[2])); tw, th = int(sys.argv[3]), int(sys.argv[4])
out = []
for i, (a, t) in enumerate(shots):
    r, c = divmod(i, 4); tile = sheet[r*th:(r+1)*th, c*tw:(c+1)*tw]
    bg = (np.abs(tile - [25, 229, 51]).sum(2) < 60).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(bg, connectivity=4)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
    holes = [(int(st[k, 4]), int(st[k, 0] + st[k, 2] / 2), int(st[k, 1] + st[k, 3] / 2)) for k in range(1, n) if k not in border and st[k, 4] >= 12]
    holes.sort(reverse=True)
    out.append((a, t, sum(h[0] for h in holes), holes[:4]))
for o in out: print(*o)
