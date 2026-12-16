"""Rebuild 紅's layer set at 1662x2496 (NB3 canvas) from the NB3 parts + the 2K PSD source layers,
using the same processing as build_hong_full_school_psd.py. Writes layers/*.png and out/prep_composite.png."""
import sys
from pathlib import Path
import numpy as np, cv2
from PIL import Image
R = Path(sys.argv[1]); IN = R/'in'; L2 = R/'l2d'; OUT = R/'layers'; OUT.mkdir(exist_ok=True)
W, H, CX = 1662, 2496, 831   # 2K x=832 -> NB3 x=831

def ld(p): return Image.open(p).convert('RGBA')
def c2k(im):
    assert im.size == (1664, 2496), im.size
    return im.crop((1, 0, 1663, 2496))
def defringe(im):
    a = np.array(im); al = a[:, :, 3].astype(np.float32); lum = a[:, :, :3].astype(np.float32).mean(2)
    rim = (al > 0) & (al < 235)
    for c in range(3):
        a[:, :, c] = np.where(rim & (lum > 68), np.clip(a[:, :, c] * 0.42, 0, 255), a[:, :, c]).astype(np.uint8)
    er = cv2.erode(a[:, :, 3], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)), iterations=1)
    a[:, :, 3] = np.where(al < 210, np.minimum(a[:, :, 3], er), a[:, :, 3]); return Image.fromarray(a, 'RGBA')
def split(im, cx):  # -> (viewer-left = character Right, viewer-right = character Left)
    a = np.array(im); r = a.copy(); r[:, cx:] = 0; l = a.copy(); l[:, :cx] = 0
    return Image.fromarray(r, 'RGBA'), Image.fromarray(l, 'RGBA')
def clip(fg, m):
    a = np.array(fg); a[:, :, 3] = (a[:, :, 3].astype(np.float32) * np.array(m)[:, :, 3] / 255).astype(np.uint8)
    return Image.fromarray(a, 'RGBA')
def salpha(im, f):
    a = np.array(im); a[:, :, 3] = (a[:, :, 3] * f).astype(np.uint8); return Image.fromarray(a, 'RGBA')

lay = {}
for n in ['hair_back', 'skirt', 'arm_R', 'arm_L', 'torso']: lay[n] = ld(IN/f'{n}.png')
lay['leg_R'], lay['leg_L'] = split(c2k(ld(L2/'legs2k.png')), CX)
# legs: drop the hip tops that stick out past the skirt's sides (they peek out when an arm swings)
sk = np.array(lay['skirt'])[:, :, 3]
for k in ('leg_R', 'leg_L'):
    a = np.array(lay[k])
    for y in range(1072, 1340):
        xs = np.where(sk[y] > 100)[0]
        if len(xs) == 0: a[y, :, 3] = 0; continue
        a[y, :xs.min() + 2, 3] = 0; a[y, xs.max() - 1:, 3] = 0
    lay[k] = Image.fromarray(a, 'RGBA')
lay['face'] = c2k(ld(L2/'bald_face.png'))
# neck (same recipe as the PSD script, in NB3 coords)
fa = np.array(lay['face']); sk = fa[(fa[:, :, 3] > 200) & (fa[:, :, 0] > 220) & (fa[:, :, 1] > 195)]
col = np.median(sk[:, :3], 0).astype(int)
Yn, Xn = np.mgrid[0:H, 0:W].astype(np.float32)
m = (Yn >= 490) & (Yn <= 610) & (np.abs(Xn - CX) <= 34)
na = np.zeros((H, W, 4), np.uint8); na[m] = (*col, 255)
sh = np.clip((560 - Yn) / 36, 0, 1) * m
for c, d in zip(range(3), (16, 20, 16)): na[:, :, c] = np.clip(na[:, :, c] - sh * d, 0, 255).astype(np.uint8)
lay['neck'] = Image.fromarray(na, 'RGBA')
for s in 'RL':
    sc = c2k(ld(L2/f'sclera_{s}.png')); lay[f'sclera_{s}'] = sc
    lay[f'iris_{s}'] = clip(c2k(ld(L2/f'iris_{s}.png')), sc)
    lay[f'hi_{s}'] = clip(c2k(ld(L2/f'hi_{s}.png')), sc)
    for n in ['lower_lash', 'wing', 'upper_lash', 'crease']: lay[f'{n}_{s}'] = c2k(ld(L2/f'{n}_{s}.png'))
    lay[f'brow_{s}'] = salpha(c2k(ld(L2/f'brow_{s}.png')), 0.78)
lay['bangs'] = defringe(c2k(ld(L2/'bangs.png')))
sR, sL = split(defringe(c2k(ld(L2/'sidelocks.png'))), CX)
a = np.array(sR); Ys, Xs = np.mgrid[0:H, 0:W].astype(np.float32); Xs += 1  # wisp mask was in 2K coords
keep = 1 - np.clip((Xs - 734) / 10, 0, 1) * np.clip((500 - Ys) / 16, 0, 1) * np.clip((Ys - 365) / 16, 0, 1)
a[:, :, 3] = (a[:, :, 3] * keep).astype(np.uint8); lay['side_R'] = Image.fromarray(a, 'RGBA'); lay['side_L'] = sL

ORDER = ['hair_back', 'leg_R', 'leg_L', 'skirt', 'arm_R', 'arm_L', 'neck', 'torso', 'face',
         'sclera_R', 'sclera_L', 'iris_R', 'iris_L', 'hi_R', 'hi_L', 'lower_lash_R', 'lower_lash_L',
         'wing_R', 'wing_L', 'upper_lash_R', 'upper_lash_L', 'crease_R', 'crease_L',
         'bangs', 'side_R', 'side_L', 'brow_R', 'brow_L']
comp = Image.new('RGBA', (W, H), (0, 0, 0, 0))
for n in ORDER:
    im = lay[n]; assert im.size == (W, H), (n, im.size)
    bb = im.getchannel('A').getbbox()
    print(n, bb)
    if bb: im.save(OUT/f'{n}.png'); comp.alpha_composite(im)
comp.save(R/'out/prep_composite.png')
