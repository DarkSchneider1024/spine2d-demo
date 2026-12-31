# -*- coding: utf-8 -*-
"""
Unified Spine 4.2 builder for the 3 new Hong outfits:
  bm -> hong_bloodmoon (血月裝・蝶翼法師系)
  nc -> hong_necro     (死靈裝・龍骨法杖法師系)
  dg -> hong_dragon    (龍裝・龍翼龍尾近戰拳腳系)

Usage:
  python -X utf8 build_new_outfits.py bm|nc|dg [out_dir]
"""
import json
import math
import os
import shutil
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BASE_OUT = Path(r"G:\我的雲端硬碟\carrot-entertainment\carrot-games\紅_沒有名字的海\新服裝_交給agy\產出")
DEMO_ASSETS = Path(r"C:\GitRoot\CarrotStudio\spine2d-demo\assets")

NAMES = {"bm": "hong_bloodmoon", "nc": "hong_necro", "dg": "hong_dragon"}
WD = 1728

# Measured anatomical joint coordinates on the flipped (right-facing) 1728x2304 canvas
SPECS = {
    "bm": dict(
        FOOT=2187, CX=915, OFF=(56, 20),
        hip=(910, 1005), chest=(920, 845), head=(900, 445),
        thigh=(915, 1045), shin=(918, 1550), foot=(892, 1985),
        upper=(852, 565), fore=(848, 846), hand=(892, 1085),
        hair=[(845, 220), (795, 440), (765, 640), (745, 840)],
        wings=[(845, 610), (540, 515)],
        skf=[(920, 910), (960, 1180), (995, 1440)],
        skb=[(810, 950), (720, 1280), (595, 1620), (450, 1940)],
        arms=["arm", "arm_cast"],
        head_before_torso=True,
        archetype="mage",
    ),
    "nc": dict(
        FOOT=2185, CX=905, OFF=(46, 18),
        hip=(900, 1015), chest=(910, 845), head=(895, 455),
        thigh=(905, 1055), shin=(900, 1565), foot=(872, 1985),
        upper=(856, 560), fore=(848, 842), hand=(890, 1085),
        hair=[(845, 230), (795, 450), (765, 660), (745, 860)],
        arms=["arm", "arm_cast", "arm_fist"],
        head_before_torso=True,
        archetype="necro",
        staff_grip_frac=0.49,  # bottom tip sits cleanly on floor y=0 while dragon skull rises above head
    ),
    "dg": dict(
        FOOT=2184, CX=910, OFF=(26, 12),
        hip=(905, 1005), chest=(915, 840), head=(895, 445),
        thigh=(908, 1045), shin=(895, 1555), foot=(872, 1985),
        upper=(860, 560), fore=(848, 842), hand=(892, 1085),
        hair=[(815, 220), (755, 445), (710, 680), (670, 910)],
        wings=[(855, 585), (520, 445)],
        tail=[(805, 975), (670, 1140), (505, 1345), (300, 1430)],
        skf=[(915, 920), (960, 1120), (990, 1295)],
        skb=[(820, 940), (760, 1150), (710, 1380)],
        arms=["arm", "arm_fist", "arm_palm"],
        head_before_torso=True,
        archetype="melee",
    ),
}

ss = lambda t: float(np.clip(t, 0.0, 1.0) ** 2 * (3.0 - 2.0 * np.clip(t, 0.0, 1.0)))
r = lambda v, n=2: round(float(v), n)

def make_vfx_bolt(color_core, color_mid, color_outer, size=(520, 220)):
    """Crisp glowing magic energy bolt pointing RIGHT."""
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cy = h / 2.0
    # Comet/bolt shape: bright head on right (x=0.78*w), tapering glowing tail to left
    nx = (xx - w * 0.76) / (w * 0.22)
    ny = (yy - cy) / (h * 0.34)
    head = np.exp(-(nx * nx + ny * ny) * 2.2)
    tail_x = np.clip((w * 0.76 - xx) / (w * 0.74), 0.0, 1.0)
    tail_w = (1.0 - tail_x * 0.85) * (h * 0.28)
    tail = np.exp(-((yy - cy) / np.maximum(tail_w, 4.0)) ** 2 * 2.4) * (1.0 - tail_x) ** 1.3 * (xx <= w * 0.80)
    wave = 0.88 + 0.12 * np.sin(xx * 0.09 + np.abs(yy - cy) * 0.15)
    g = np.clip((head * 1.15 + tail * 0.85) * wave, 0.0, 1.0)
    al = np.clip(g ** 0.78, 0.0, 1.0)
    c0, c1, c2 = [np.array(x, np.float32) for x in (color_outer, color_mid, color_core)]
    t1 = np.clip(g * 1.6, 0.0, 1.0)[..., None]
    t2 = np.clip((g - 0.55) / 0.45, 0.0, 1.0)[..., None]
    rgb = c0 * (1 - t1) + c1 * t1
    rgb = rgb * (1 - t2) + c2 * t2
    rgba = np.dstack([rgb, al * 255.0]).clip(0, 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")

def make_vfx_mote(kind="butterfly"):
    """Crisp orbiting mote: crimson butterfly petal (bm) or spectral cyan soul flame (nc)."""
    S = 140
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    if kind == "butterfly":
        # Stylized glowing crimson-gold butterfly silhouette
        dr.polygon([(70, 68), (22, 26), (14, 58), (44, 78)], fill=(210, 24, 48, 230))
        dr.polygon([(70, 68), (118, 26), (126, 58), (96, 78)], fill=(210, 24, 48, 230))
        dr.polygon([(70, 74), (34, 82), (40, 112), (66, 94)], fill=(150, 12, 34, 215))
        dr.polygon([(70, 74), (106, 82), (100, 112), (74, 94)], fill=(150, 12, 34, 215))
        dr.ellipse((63, 46, 77, 94), fill=(255, 210, 140, 250))
        glow = im.filter(ImageFilter.GaussianBlur(7))
        out = Image.alpha_composite(glow, im)
        return out
    else:
        # Spectral cyan soul-wisp flame
        dr.polygon([(70, 14), (42, 68), (52, 112), (70, 126), (88, 112), (98, 68)], fill=(45, 225, 235, 220))
        dr.ellipse((54, 54, 86, 104), fill=(195, 255, 255, 245))
        glow = im.filter(ImageFilter.GaussianBlur(8))
        return Image.alpha_composite(glow, im)

def make_vfx_slash():
    """Fiery crimson-gold dragon slash arc for melee attacks."""
    S = 520
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    cx, cy = S * 0.36, S * 0.50
    dx, dy = xx - cx, yy - cy
    rad = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    arc = np.exp(-((rad - S * 0.38) / (S * 0.085)) ** 2) * np.exp(-((ang) / 0.85) ** 2)
    g = np.clip(arc * 1.25, 0.0, 1.0)
    al = np.clip(g ** 0.72, 0.0, 1.0)
    c0 = np.array([190, 20, 25], np.float32)
    c1 = np.array([255, 120, 30], np.float32)
    c2 = np.array([255, 245, 190], np.float32)
    t1 = np.clip(g * 1.5, 0.0, 1.0)[..., None]
    t2 = np.clip((g - 0.55) / 0.45, 0.0, 1.0)[..., None]
    rgb = (c0 * (1 - t1) + c1 * t1) * (1 - t2) + c2 * t2
    return Image.fromarray(np.dstack([rgb, al * 255.0]).clip(0, 255).astype(np.uint8), "RGBA")

def build_one(c: str, out_dir: Path | None = None):
    sp = SPECS[c]
    NAME = NAMES[c]
    LAY = BASE_OUT / c / "lay"
    OUT = out_dir or (DEMO_ASSETS / NAME)
    OUT.mkdir(parents=True, exist_ok=True)

    FOOT, CX, OFF = sp["FOOT"], sp["CX"], sp["OFF"]
    def W(x, y): return x - CX, FOOT - y

    # ---------- BONES ----------
    bones = []
    BW = {}
    def bone(n, p, x, y, rot=0.0):
        w = W(x, y)
        BW[n] = w
        b = dict(name=n)
        if p:
            b.update(parent=p, x=r(w[0] - BW[p][0]), y=r(w[1] - BW[p][1]))
        if rot:
            b["rotation"] = r(rot)
        bones.append(b)

    bone("root", None, CX, FOOT)
    bone("hip", "root", *sp["hip"])
    bone("chest", "hip", *sp["chest"])
    bone("head", "chest", *sp["head"])

    for s in "fb":
        ox, oy = (0, 0) if s == "f" else OFF
        for n, p in (("thigh", "hip"), ("knee", "thigh"), ("shin", "thigh"), ("foot", "shin")):
            x, y = sp["shin" if n == "knee" else n]
            bone(f"{n}_{s}", p if p == "hip" else f"{p}_{s}", x + ox, y - oy)
        ox = 0 if s == "f" else 20
        for n, p in (("upper", "chest"), ("elbow", "upper"), ("fore", "upper"), ("hand", "fore")):
            x, y = sp["fore" if n == "elbow" else n]
            bone(f"{n}_{s}", p if p == "chest" else f"{p}_{s}", x + ox, y)

    # Hair chain (4 bones under head)
    for i, (x, y) in enumerate(sp["hair"]):
        bone(f"hair_{i}", "head" if i == 0 else f"hair_{i - 1}", x, y)

    # Optional wings (2 bones under chest)
    if "wings" in sp:
        for i, (x, y) in enumerate(sp["wings"]):
            bone(f"wing_{i}", "chest" if i == 0 else f"wing_{i - 1}", x, y)

    # Optional dragon tail (4 bones under hip)
    if "tail" in sp:
        for i, (x, y) in enumerate(sp["tail"]):
            bone(f"tail_{i}", "hip" if i == 0 else f"tail_{i - 1}", x, y)

    # Optional skirts
    if "skf" in sp:
        for i, (x, y) in enumerate(sp["skf"]):
            bone(f"skf_{i}", "hip" if i == 0 else f"skf_{i - 1}", x, y)
    if "skb" in sp:
        for i, (x, y) in enumerate(sp["skb"]):
            bone(f"skb_{i}", "hip" if i == 0 else f"skb_{i - 1}", x, y)

    # Optional Necromancer staff bone (parented to hand_f at fist grip!) + inner crotch helper bone
    if c == "nc":
        hx, hy = sp["hand"]
        bone("staff", "hand_f", hx + 16, hy + 58)
        bone("crotch", "hip", 1018, 1005)

    # VFX & Ring bones
    bone("fx", "root", CX + 420, 1100)
    has_ring = c in ("bm", "nc")
    if has_ring:
        bone("ring", "hip", sp["hip"][0], sp["hip"][1] - 100)
        for i in range(8):
            a = i * math.pi / 4
            bone(f"fe_{i}", "ring", sp["hip"][0] + 520 * math.cos(a), sp["hip"][1] - 100 - 520 * math.sin(a))

    bone("ko", "root", CX, FOOT)
    BI = {b["name"]: i for i, b in enumerate(bones)}

    # ---------- MESH & ATTACHMENT HELPERS ----------
    crops = {}
    slots = []
    skin = {}

    def grid(x0, y0, w, h, cell):
        C, R = max(2, round(w / cell)), max(2, round(h / cell))
        pts = [(x0 + i / C * w, y0 + j / R * h) for j in range(R + 1) for i in range(C + 1)]
        id_ = lambda i, j: j * (C + 1) + i
        hull = (
            [(i, 0) for i in range(C + 1)]
            + [(C, j) for j in range(1, R + 1)]
            + [(i, R) for i in range(C - 1, -1, -1)]
            + [(0, j) for j in range(R - 1, 0, -1)]
        )
        order = [id_(*k) for k in hull] + [id_(i, j) for j in range(1, R) for i in range(1, C)]
        inv = {k: n for n, k in enumerate(order)}
        tr = []
        for j in range(R):
            for i in range(C):
                a, b, d, e = inv[id_(i, j)], inv[id_(i + 1, j)], inv[id_(i, j + 1)], inv[id_(i + 1, j + 1)]
                tr += [a, b, d, b, e, d]
        return [pts[k] for k in order], tr, len(hull)

    def attach_im(slot, img, im, wf, cell, off=(0, 0), show=True, bone_="root"):
        bb = im.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
        bb = (max(0, bb[0] - 3), max(0, bb[1] - 3), min(im.width, bb[2] + 3), min(im.height, bb[3] + 3))
        crops[img] = im.crop(bb)
        x0, y0, w, h = bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1]
        px, tr, hull = grid(x0, y0, w, h, cell)
        v = []
        for x, y in px:
            inf = [(b, k) for b, k in wf(x, y) if k > 1e-3]
            if not inf:
                inf = [("hip", 1.0)]
            t = sum(k for _, k in inf)
            v.append(len(inf))
            wx, wy = W(x + off[0], y - off[1])
            for b, k in inf:
                v += [BI[b], r(wx - BW[b][0]), r(wy - BW[b][1]), r(k / t, 4)]
        if not any(s["name"] == slot for s in slots):
            slots.append(dict(name=slot, bone=bone_, **({"attachment": img} if show else {})))
        skin.setdefault(slot, {})[img] = dict(
            type="mesh", path=img,
            uvs=[r(q, 5) for x, y in px for q in ((x - x0) / w, (y - y0) / h)],
            triangles=tr, vertices=v, hull=hull, width=w, height=h,
        )

    def attach(slot, img, wf, cell, off=(0, 0), show=True, bone_="root"):
        p = LAY / f"{img}.png"
        if not p.exists():
            raise FileNotFoundError(f"Missing layer: {p}")
        attach_im(slot, img, Image.open(p), wf, cell, off=off, show=show, bone_=bone_)

    def merge(f):
        def g(x, y):
            d = {}
            for b, w in f(x, y):
                d[b] = d.get(b, 0) + w
            return list(d.items())
        return g

    def limb(n0, mid, n1, n2, s, p0, p1, p2, bw, bw2, root=None):
        p0, p1, p2 = map(np.array, (p0, p1, p2))
        d1 = (p1 - p0) / np.linalg.norm(p1 - p0)
        d2 = (p2 - p1) / np.linalg.norm(p2 - p1)
        u = (d1 + d2) / np.linalg.norm(d1 + d2)
        def f(x, y):
            q = np.array((x, y))
            a = float((q - p1) @ u)
            e = ss((float((q - p2) @ d2) + bw2) / (2 * bw2))
            k1 = ss((a + bw) / bw)
            k2 = ss(a / bw)
            o = [(n0 + s, 1 - k1), (mid + s, k1 * (1 - k2)), (n1 + s, k2 * (1 - e)), (n2 + s, k2 * e)]
            if root:
                k = 1 - ss((float((q - p0) @ d1) + 70) / 130)
                o = [(b, w * (1 - k)) for b, w in o] + [(root, k)]
            return o
        return f

    def chain_y(names, pts):
        ys = [p[1] for p in pts[:len(names)]]
        def f(x, y):
            if y <= ys[0]:
                return [(names[0], 1.0)]
            for i in range(len(names) - 1):
                if y <= ys[i + 1]:
                    t = ss((y - ys[i]) / max(1.0, ys[i + 1] - ys[i]))
                    return [(names[i], 1 - t), (names[i + 1], t)]
            return [(names[-1], 1.0)]
        return f

    def chain_dist(names, pts):
        """Weight along arbitrary curved polyline (wings, dragon tail)."""
        P = [np.array(p, float) for p in pts[:len(names)]]
        seg = [0.0]
        for a, b in zip(P, P[1:]):
            seg.append(seg[-1] + float(np.linalg.norm(b - a)))
        def f(x, y):
            q = np.array((x, y), float)
            best_s, best_d = 0.0, 1e18
            for i, (a, b) in enumerate(zip(P, P[1:])):
                ab = b - a
                l2 = float(ab @ ab)
                t = float(np.clip(((q - a) @ ab) / max(l2, 1.0), 0.0, 1.0))
                proj = a + t * ab
                d = float(np.linalg.norm(q - proj))
                if d < best_d:
                    best_d = d
                    best_s = seg[i] + t * (seg[i + 1] - seg[i])
            if best_s <= seg[0]:
                return [(names[0], 1.0)]
            for i in range(len(names) - 1):
                if best_s <= seg[i + 1]:
                    t = ss((best_s - seg[i]) / max(1.0, seg[i + 1] - seg[i]))
                    return [(names[i], 1 - t), (names[i + 1], t)]
            return [(names[-1], 1.0)]
        return f

    arm_wf = lambda s: limb("upper_", "elbow_", "fore_", "hand_", s, sp["upper"], sp["fore"], sp["hand"], 28, 28)
    leg_wf = lambda s: limb("thigh_", "knee_", "shin_", "foot_", s, sp["thigh"], sp["shin"], sp["foot"], 36, 40, "hip")

    def torso_wf(x, y):
        a = ss((y - (sp["chest"][1] - 110)) / 260.0)
        return [("chest", 1 - a), ("hip", a)]

    def head_wf(x, y):
        n = sp["head"][1]
        a = ss((y - (n - 25)) / 70.0)
        return [("head", 1 - a), ("chest", a)]

    hb = [f"hair_{i}" for i in range(4)]
    hx = sp["hair"][0][0]
    def hair_wf(x, y):
        k = ss((x - (hx - 10)) / 60.0) if y < sp["head"][1] + 25 else 0.0
        return [("head", k)] + [(b, w * (1 - k)) for b, w in chain_y(["head"] + hb[1:], sp["hair"])(x, y)]

    # Wings weight function: innermost root anchored smoothly to chest so wing root NEVER detaches or clips out of back!
    if "wings" in sp:
        w0, w1 = np.array(sp["wings"][0], float), np.array(sp["wings"][1], float)
        wdir = (w1 - w0) / np.linalg.norm(w1 - w0)
        wlen = float(np.linalg.norm(w1 - w0))
        def wing_wf(x, y):
            q = np.array((x, y), float)
            proj = float((q - w0) @ wdir)
            # Blend chest -> wing_0 across the first 75px from spine, then wing_0 -> wing_1 along outer wing
            k_root = ss((proj + 10.0) / 85.0)
            k_tip = ss((proj - wlen * 0.30) / (wlen * 0.85))
            return [("chest", 1.0 - k_root), ("wing_0", k_root * (1.0 - k_tip)), ("wing_1", k_root * k_tip)]

    if "tail" in sp:
        tail_wf = chain_dist(["tail_0", "tail_1", "tail_2", "tail_3"], sp["tail"])

    if "skb" in sp:
        skb_names = [f"skb_{i}" for i in range(len(sp["skb"]))]
        skb_wf = chain_y(skb_names, sp["skb"])
    if "skf" in sp:
        skf_names = [f"skf_{i}" for i in range(len(sp["skf"]))]
        def skf_wf(x, y):
            k = ss((y - (sp["skf"][0][1] - 10)) / 180.0)
            return [("hip", 1 - k)] + [(b, w * k) for b, w in chain_y(skf_names, sp["skf"])(x, y)]

    # ---------- BUILD SLOTS IN EXACT DRAW ORDER ----------
    def put_arm(s):
        for a in sp["arms"]:
            attach("arm_" + s, a + ("_b" if s == "b" else ""), merge(arm_wf(s)), 24, (20, 0) if s == "b" else (0, 0), a == "arm")

    # Background ring motes (bm, nc)
    if has_ring:
        mote = make_vfx_mote("butterfly" if c == "bm" else "soul")
        crops["mote"] = mote
        for i in range(8):
            slots.append(dict(name=f"fe_{i}", bone=f"fe_{i}", color="ffffff00", attachment="mote"))
            skin[f"fe_{i}"] = {"mote": dict(path="mote", width=mote.width, height=mote.height, scaleX=1.15, scaleY=1.15, rotation=i * 45 - 60)}

    if "wings" in sp:
        attach("wings", "wings", merge(wing_wf), 34)
    if "tail" in sp:
        attach("tail", "tail", merge(tail_wf), 28)

    attach("hair_back", "hair", merge(hair_wf), 32)
    put_arm("b")

    if "skb" in sp:
        attach("skirt_b", "skirt_b", merge(skb_wf), 34)

    attach("leg_b", "leg_b", merge(leg_wf("b")), 26, OFF)

    # For nc, split pants.png into inner front-crotch (between leg_b and leg_f, driven by crotch bone)
    # and outer bone-belt/hip-arch (in front of leg_f) so the black crotch NEVER protrudes past the front thigh!
    nc_pants_outer = None
    if c == "nc" and (LAY / "pants.png").exists():
        from scipy import ndimage
        p_arr = np.array(Image.open(LAY / "pants.png").convert("RGBA"))
        ph, pw = p_arr.shape[:2]
        pyy, pxx = np.mgrid[0:ph, 0:pw]
        pr, pg, pb, pa = p_arr[..., 0].astype(int), p_arr[..., 1].astype(int), p_arr[..., 2].astype(int), p_arr[..., 3]
        is_bone = (pa > 20) & (pr > 110) & (pg > 95)
        bone_solid = ndimage.binary_fill_holes(ndimage.binary_closing(is_bone, iterations=4))
        bone_protect = ndimage.binary_dilation(bone_solid, iterations=3)
        cand = (pa > 20) & (~bone_protect) & (pxx >= 992) & (pxx <= 1082) & (pyy >= 1008) & (pr < 95) & (pg < 90) & (pb < 100)
        lbl, n_cc = ndimage.label(cand)
        main_cc = int(np.argmax(ndimage.sum(cand, lbl, range(1, n_cc + 1)))) + 1
        crotch_clean = ndimage.binary_dilation(lbl == main_cc, iterations=2) & (pa > 8) & (~bone_protect) & (pxx >= 990) & (pxx <= 1084)
        # Outer belt: original pants minus crotch_clean
        p_out = p_arr.copy()
        p_out[crotch_clean, 3] = 0
        nc_pants_outer = Image.fromarray(p_out, "RGBA")
        # Inner crotch: crotch_clean + 6px tuck upward under skull, keep only largest connected blob
        inner_raw = ndimage.binary_dilation(crotch_clean, iterations=6) & (pa > 8) & (pr < 95) & (pg < 90) & (pb < 100) & (pxx >= 988) & (pxx <= 1085) & (pyy >= 995)
        lbl_i, n_i = ndimage.label(inner_raw)
        main_i = int(np.argmax(ndimage.sum(inner_raw, lbl_i, range(1, n_i + 1)))) + 1
        p_in = np.zeros_like(p_arr)
        p_in[lbl_i == main_i] = p_arr[lbl_i == main_i]
        def crotch_wf(x, y):
            k = ss((y - 996.0) / 40.0)
            return [("hip", 1.0 - k), ("crotch", k)]
        attach_im("pants_crotch", "pants_crotch", Image.fromarray(p_in, "RGBA"), merge(crotch_wf), 14)

    attach("leg_f", "leg", merge(leg_wf("f")), 26)

    has_look = (LAY / "look.png").exists() and (LAY / "look_front.png").exists()
    if sp["head_before_torso"]:
        attach("head", "head", merge(head_wf), 32)
        if has_look:
            attach("look", "look", merge(head_wf), 32, show=False)
            attach("look_front", "look_front", merge(head_wf), 32, show=False)
        attach("torso", "torso", merge(torso_wf), 28)
    else:
        attach("torso", "torso", merge(torso_wf), 28)

    if nc_pants_outer is not None:
        # Outer bone belt + hip chains: front skull stays on hip, back/side hip trim blends gently with thigh_f
        def pants_outer_wf(x, y):
            k_front = ss((x - 950.0) / 45.0)
            k_low = ss((y - 970.0) / 110.0)
            w_th = 0.55 * k_low * (1.0 - k_front)
            return [("hip", 1.0 - w_th), ("thigh_f", w_th)]
        attach_im("pants", "pants", nc_pants_outer, merge(pants_outer_wf), 16)
    elif (LAY / "pants.png").exists():
        # Match upper front-thigh (hip <-> thigh_f) blend verbatim so the bottom edge of pants stays 100% aligned with the front leg contour in every stride!
        p0_t, p1_t = np.array(sp["thigh"], float), np.array(sp["shin"], float)
        d1_t = (p1_t - p0_t) / np.linalg.norm(p1_t - p0_t)
        def pants_wf(x, y):
            a = float((np.array((x, y), float) - p0_t) @ d1_t)
            k_hip = 1.0 - ss((a + 70.0) / 130.0)
            return [("hip", k_hip), ("thigh_f", 1.0 - k_hip)]
        attach("pants", "pants", merge(pants_wf), 16)

    if "skf" in sp:
        attach("skirt_f", "skirt_f", merge(skf_wf), 26)

    if not sp["head_before_torso"]:
        attach("head", "head", merge(head_wf), 32)
        if has_look:
            attach("look", "look", merge(head_wf), 32, show=False)
            attach("look_front", "look_front", merge(head_wf), 32, show=False)

    # Necromancer weapon_staff sits right behind near forearm/hand so the gripping fist wraps in front!
    if c == "nc" and (LAY / "weapon_staff.png").exists():
        sim = Image.open(LAY / "weapon_staff.png")
        sbb = sim.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
        sbb = (max(0, sbb[0] - 3), max(0, sbb[1] - 3), min(sim.width, sbb[2] + 3), min(sim.height, sbb[3] + 3))
        scrop = sim.crop(sbb)
        sw, sh = scrop.size
        crops["weapon_staff"] = scrop
        # Place grip at ~41% from top (middle of shaft) right on 'staff' bone origin
        # In Spine region coords, y=0 is center of image; moving region down/up shifts grip
        grip_y_from_center = sh * (sp["staff_grip_frac"] - 0.5)
        slots.append(dict(name="weapon_staff", bone="staff", attachment="weapon_staff"))
        skin["weapon_staff"] = {
            "weapon_staff": dict(path="weapon_staff", x=0, y=r(grip_y_from_center), width=sw, height=sh, scaleX=1.0, scaleY=1.0)
        }

    put_arm("f")

    # VFX slot
    def add_region(slot, b, img, im, sc=1.0, show=False, color=None, **kw):
        crops[img] = im
        sd = dict(name=slot, bone=b)
        if color:
            sd["color"] = color
        if show:
            sd["attachment"] = img
        slots.append(sd)
        skin[slot] = {img: dict(path=img, width=im.width, height=im.height, scaleX=sc, scaleY=sc, **kw)}

    if c == "bm":
        bolt = make_vfx_bolt((255, 235, 210), (245, 40, 75), (120, 8, 28))
        add_region("fx", "fx", "bolt", bolt, sc=1.25, show=True, color="ffffff00")
    elif c == "nc":
        bolt = make_vfx_bolt((230, 255, 255), (45, 230, 240), (12, 110, 155))
        add_region("fx", "fx", "bolt", bolt, sc=1.25, show=True, color="ffffff00")
    else:
        slash = make_vfx_slash()
        add_region("fx", "fx", "slash", slash, sc=1.15, show=True, color="ffffff00")

    # KO region slot (scaled to standing character height ~2185 so character NEVER shrinks!)
    has_ko = (LAY / "ko.png").exists()
    if has_ko:
        kim = Image.open(LAY / "ko.png")
        kbb = kim.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
        kbb = (max(0, kbb[0] - 4), max(0, kbb[1] - 4), min(kim.width, kbb[2] + 4), min(kim.height, kbb[3] + 4))
        kcrop = kim.crop(kbb)
        kw, kh = kcrop.size
        target_len = 2215.0  # matches hong_kungfu & hong_feather exact standing body length
        ksc = target_len / max(kw, 1)
        crops["ko"] = kcrop
        slots.append(dict(name="ko", bone="ko"))
        skin["ko"] = {
            "ko": dict(path="ko", x=0, y=r(kh * ksc * 0.48), width=r(kw * ksc), height=r(kh * ksc), scaleX=-1, scaleY=1)
        }

    # ---------- ANIMATION ENGINE ----------
    EZ = {"lin": lambda u: u, "io": ss, "out": lambda u: 1 - (1 - u) ** 3, "in": lambda u: u ** 2.2}
    def K(keys):
        def f(t):
            if t <= keys[0][0]:
                return keys[0][1]
            for a, b in zip(keys, keys[1:]):
                if t <= b[0]:
                    return a[1] + (b[1] - a[1]) * EZ[b[2]]((t - a[0]) / max(1e-6, b[0] - a[0]))
            return keys[-1][1]
        return f

    LEG = ["thigh_f", "shin_f", "foot_f", "thigh_b", "shin_b", "foot_b"]
    ROT = ["hip", "chest", "head"] + LEG + [a + s for a in ("upper_", "fore_", "hand_") for s in "fb"]
    if c == "nc":
        ROT.append("staff")

    def sole(R, s):
        def rot(a, v):
            a = math.radians(a)
            return np.array((v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a)))
        ps = [np.array(BW[n]) for n in ("hip", "thigh_" + s, "shin_" + s, "foot_" + s)]
        a = R["hip"]
        p = ps[0].copy()
        for i, n in enumerate(("thigh_", "shin_", "foot_")):
            p = p + rot(a, ps[i + 1] - ps[i])
            a += R[n + s]
        y0 = OFF[1] if s == "b" else 0
        return min((p + rot(a, (dx, -(ps[3][1]) + y0)))[1] for dx in (-60, 110)) - y0

    def plant(p):
        p = dict(p)
        R = {n: p.get(n, 0) for n in ROT}
        if R["thigh_f"] > 62 or R["foot_f"] < -8 or R["foot_b"] < -8:
            if R["foot_b"] > -8 and R["foot_f"] > -40 and R["thigh_f"] > 62:
                p["foot_b"] = -(R["hip"] + R["thigh_b"] + R["shin_b"])
            return p
        def flat():
            for s in "fb":
                R["foot_" + s] = -(R["hip"] + R["thigh_" + s] + R["shin_" + s])
        flat()
        lo = "f" if sole(R, "f") < sole(R, "b") else "b"
        hi = "b" if lo == "f" else "f"
        t0, s0 = R["thigh_" + lo], R["shin_" + lo]
        a, z = 0.0, 60.0
        for _ in range(24):
            m = (a + z) / 2
            R["thigh_" + lo] = t0 + m * 0.55
            R["shin_" + lo] = s0 - m * 1.1
            flat()
            if sole(R, lo) < sole(R, hi):
                a = m
            else:
                z = m
        p.update({n: R[n] for n in LEG})
        return p

    # Skirt floor clamp sampling for bm long trailing tulle skirt
    def hem_bm():
        if not hasattr(hem_bm, "v"):
            A_ = np.asarray(Image.open(LAY / "skirt_b.png"))[..., 3] > 60
            P_, w_ = [], []
            for x in range(0, A_.shape[1], 24):
                ys = np.where(A_[:, x])[0]
                if len(ys):
                    for y in {int(ys.max()), int(np.percentile(ys, 85))}:
                        d = dict(skb_wf(x, y))
                        P_.append(W(x, y))
                        w_.append([d.get(f"skb_{i}", 0.0) for i in range(4)])
            hem_bm.v = (np.array(P_, float), np.array(w_))
        return hem_bm.v

    anims = {}

    def make(name, seq, loop=False, fx=None, arm_f=None, arm_b=None, ring=None, wing_amp=1.0, wing_bias=0.0, tail_whip=None, lag=True, hy=None):
        if hy is None and name != "run":
            if name == "walk":
                seq = [(t, plant(p) if i in (2, 6) else p, dx, dy, e) for i, (t, p, dx, dy, e) in enumerate(seq)]
            else:
                seq = [(t, plant(p), dx, dy, e) for t, p, dx, dy, e in seq]
        dur = seq[-1][0]
        steps = max(2, round(dur * 30))
        T = [dur * i / steps for i in range(steps + 1)]
        f = {n: K([(t, p.get(n, 0), e) for t, p, _, _, e in seq]) for n in ROT}
        L = {"head": 0.03, "fore_f": 0.02, "fore_b": 0.02, "hand_f": 0.035, "hand_b": 0.035} if (lag and not loop) else {}
        fx_ = K([(t, d, e) for t, _, d, _, e in seq])
        air = K([(t, (y or 0), e) for t, _, _, y, e in seq])
        V = {n: [f[n](max(0.0, t - L.get(n, 0))) for t in T] for n in ROT}

        # For loop animations, enforce exact t=0 == t=dur closure so check_spine.py warns 0!
        if loop:
            for n in ROT:
                V[n][-1] = V[n][0]

        B = {n: dict(rotate=[dict(time=r(t, 4), value=r(v)) for t, v in zip(T, V[n])]) for n in ROT}
        for s in "fb":
            for h, g in (("elbow_", "fore_"), ("knee_", "shin_")):
                B[h + s] = dict(rotate=[dict(time=r(t, 4), value=r(v / 2)) for t, v in zip(T, V[g + s])])

        ty = []
        for i, t in enumerate(T):
            R = {n: V[n][i] for n in ROT}
            ty.append(K(hy)(t) if hy else -min(sole(R, s) for s in "fb") + air(t))
        if loop:
            ty[-1] = ty[0]
        B["hip"]["translate"] = [dict(time=r(t, 4), x=r(fx_(t)), y=r(y)) for t, y in zip(T, ty)]

        def key(b, vals):
            if loop and len(vals) > 1:
                vals = list(vals)
                vals[-1] = vals[0]
            B[b] = dict(rotate=[dict(time=r(t, 4), value=r(v)) for t, v in zip(T, vals)])

        mx = [max(V["thigh_f"][i], V["thigh_b"][i]) for i in range(len(T))]
        mn = [min(V["thigh_f"][i], V["thigh_b"][i]) for i in range(len(T))]
        dt = T[1] - T[0]
        n_ = len(T)
        hw = [V["hip"][i] + V["chest"][i] + V["head"][i] for i in range(n_)]
        X = [fx_(t) for t in T]
        tr = {"run": -24, "walk": -7, "float_dash": -30}.get(name, 0)

        def spring(tar, w, z):
            x, v = tar[0], 0.0
            o = []
            for _ in range(3 if loop else 1):
                o = []
                for i in range(n_):
                    o.append(x)
                    for _ in range(4):
                        v += (w * w * (tar[i] - x) - 2 * z * w * v) * dt / 4
                        x += v * dt / 4
            if loop:
                o = [q + (o[0] - o[-1]) * i / (n_ - 1) for i, q in enumerate(o)]
            else:
                o = [q * (1 - ss((t - (dur - 0.22)) / 0.22)) + tar[-1] * ss((t - (dur - 0.22)) / 0.22) for q, t in zip(o, T)]
            return o

        def tgt(k, lim):
            o = []
            for i, t in enumerate(T):
                j0, j1 = max(0, i - 1), min(n_ - 1, i + 1)
                vx = (X[j1] - X[j0]) / max(1e-5, (j1 - j0) * dt)
                vy = (ty[j1] - ty[j0]) / max(1e-5, (j1 - j0) * dt)
                o.append(max(-lim, min(lim, -k * hw[i] - 0.02 * vx + tr + 0.005 * vy * (-1 if vy < 0 else -0.6) + (3 * math.sin(2 * math.pi * t / dur) if loop else 0))))
            return o

        # Hair follow-through
        ht = tgt(0.85, 40)
        for i, (k, w) in enumerate(((0.34, 11), (0.36, 9), (0.34, 7.5))):
            key(f"hair_{i + 1}", spring([q * k for q in ht], w, 0.55))

        # Wings articulation (bm butterfly / dg dragon wings): bounded root angle so wing NEVER clips or detaches, flexible outer wing tip
        if "wings" in sp:
            cyc_n = 2 if dur >= 1.5 else 1
            w0_vals, w1_vals = [], []
            eff_amp = min(wing_amp, 2.0)
            eff_bias = max(-8.0, min(8.0, wing_bias * 0.6))
            for i, t in enumerate(T):
                ph = 2 * math.pi * cyc_n * t / max(dur, 0.1)
                a0 = eff_bias + eff_amp * 5.2 * math.sin(ph) - 0.08 * V["chest"][i]
                a1 = eff_amp * 8.5 * math.sin(ph - 0.75)
                w0_vals.append(a0)
                w1_vals.append(a1)
            key("wing_0", w0_vals)
            key("wing_1", w1_vals)

        # Dragon tail S-wave + whip override
        if "tail" in sp:
            if tail_whip is not None:
                tf = K(tail_whip)
                for idx, mult in enumerate((0.45, 0.42, 0.36, 0.30)):
                    lag_t = idx * 0.025
                    key(f"tail_{idx}", [tf(max(0.0, t - lag_t)) * mult for t in T])
            else:
                st_t = tgt(0.30, 26)
                for idx, (amp, w_sp, phase) in enumerate(((5.0, 9.0, 0.0), (7.5, 8.0, 0.7), (9.5, 7.0, 1.4), (11.0, 6.5, 2.1))):
                    base_w = [amp * math.sin(2 * math.pi * t / max(dur, 0.4) - phase) + 0.22 * q for t, q in zip(T, st_t)]
                    key(f"tail_{idx}", spring(base_w, w_sp, 0.6))

        # Skirt kinematics (bm translucent gown / dg pleated armor skirt)
        st = tgt(0.22, 24)
        if c == "bm":
            key("skf_0", [0.18 * max(0, m) for m in mx])
            key("skf_1", [0.58 * max(0, m) for m in mx])
            key("skf_2", [0.15 * max(0, m) for m in mx])
            key("skb_0", [min(0, 0.32 * m) - 0.06 * max(0, h) for m, h in zip(mn, V["hip"])])
            key("skb_1", [min(0, 0.14 * m) for m in mn])
            key("skb_2", spring([q * 0.22 for q in st], 8, 0.65))
            key("skb_3", spring([max(-9, min(4, q * 0.20)) for q in st], 7, 0.65))
            # Floor clamp on bm long tulle back skirt when grounded
            if not hy:
                nb = [f"skb_{i}" for i in range(4)]
                R0 = np.array([BW[n] for n in nb])
                hp0 = np.array(BW["hip"])
                PT, WT = hem_bm()
                up_n = []
                for i in range(n_):
                    rotm = lambda d: np.array([[math.cos(math.radians(d)), -math.sin(math.radians(d))], [math.sin(math.radians(d)), math.cos(math.radians(d))]])
                    a = V["hip"][i]
                    o = hp0 + np.array((0.0, ty[i]))
                    prev = hp0
                    Y = []
                    for j, n in enumerate(nb):
                        o = o + rotm(a) @ (R0[j] - prev)
                        prev = R0[j]
                        a += B[n]["rotate"][i]["value"]
                        Y.append((o + (PT - R0[j]) @ rotm(a).T)[:, 1])
                    Y = np.stack(Y, 1)
                    y_hem = (Y * WT).sum(1)
                    sh = WT @ np.array((0.0, 0.35, 0.75, 1.0))
                    ok = sh > 0.15
                    up_n.append(max(0.0, float(((-6.0 - y_hem[ok]) / sh[ok]).max())) if ok.any() else 0.0)
                up_n = np.convolve(np.pad(up_n, 2, "edge"), [0.1, 0.2, 0.4, 0.2, 0.1], "valid")
                if loop:
                    up_n[-1] = up_n[0]
                for j, k in ((1, 0.35), (2, 0.40), (3, 0.25)):
                    B[f"skb_{j}"]["translate"] = [dict(time=r(t, 4), x=0, y=r(float(u) * k)) for t, u in zip(T, up_n)]
        elif c == "dg":
            key("skf_0", [0.65 * max(0, m) for m in mx])
            key("skf_1", [0.22 * max(0, m) for m in mx])
            key("skf_2", spring([q * 0.25 for q in st], 9, 0.6))
            key("skb_0", [min(0, 0.55 * m) for m in mn])
            key("skb_1", [min(0, 0.15 * m) for m in mn])
            key("skb_2", spring([q * 0.35 for q in st], 9, 0.6))
        elif c == "nc":
            cr_vals = []
            cr_tx = []
            for i in range(n_):
                tf = V["thigh_f"][i]
                # Always keep pants_crotch strictly aligned with front leg (thigh_f):
                # never switch to thigh_b, so the black crotch NEVER pops out in front of leg_f!
                ang = max(-68.0, min(-6.0, -42.0 + 0.95 * tf))
                tx = max(-22.0, min(0.0, 0.55 * min(0.0, tf)))
                cr_vals.append(ang)
                cr_tx.append(tx)
            key("crotch", cr_vals)
            if loop and len(cr_tx) > 1:
                cr_tx[-1] = cr_tx[0]
            B["crotch"]["translate"] = [dict(time=r(t, 4), x=r(vx), y=0) for t, vx in zip(T, cr_tx)]

        # Slot timelines
        S = {}
        for sl, k, suf in (("arm_f", arm_f, ""), ("arm_b", arm_b, "_b")):
            if k and k[0][0] == 0:
                S[sl] = dict(attachment=[dict(time=t, name=n + suf) for t, n in k])
            else:
                S[sl] = dict(attachment=[dict(time=0, name="arm" + suf)] + [dict(time=t, name=n + suf) for t, n in (k or []) if t > 0])

        S["fx"] = dict(rgba=[dict(time=0, color="ffffff00")])
        B["fx"] = dict(translate=[dict(time=0, x=0, y=0)], scale=[dict(time=0, x=1, y=1)], rotate=[dict(time=0, value=0)])
        if fx:
            S["fx"] = dict(rgba=([dict(time=0, color="ffffff00")] if fx[0][0] > 0 else []) + [dict(time=t, color="ffffff%02x" % round(a * 255)) for t, _, _, _, _, a in fx])
            B["fx"] = dict(
                translate=[dict(time=t, x=x, y=y) for t, x, y, *_ in fx],
                scale=[dict(time=q[0], x=q[3], y=q[3]) for q in fx],
                rotate=[dict(time=q[0], value=q[4]) for q in fx],
            )
        if has_ring:
            q = ring or [(0, 0, 1, 0)]
            B["ring"] = dict(rotate=[dict(time=t, value=a) for t, a, _, _ in q], scale=[dict(time=t, x=k, y=k) for t, _, k, _ in q])
            for i in range(8):
                S[f"fe_{i}"] = dict(rgba=[dict(time=t, color="ffffff%02x" % round(al * 255)) for t, _, _, al in q])

        anims[name] = dict(slots=S, bones=B)

    def mk(base):
        return lambda **k: {**base, **k}
    I = lambda b, **k: {**b, **{n: b.get(n, 0) + v for n, v in k.items()}}

    # ---------- ARCHETYPE ANIMATION SETS ----------
    if c in ("bm", "nc"):
        # Mage (bm) / Necromancer Staff Mage (nc)
        STF = dict(staff=-62) if c == "nc" else {}
        REST = dict(thigh_f=3, shin_f=-4, foot_f=1, thigh_b=-3, shin_b=-2, foot_b=5,
                    upper_f=10 if c == "nc" else 2, fore_f=52 if c == "nc" else 12, upper_b=2, fore_b=14, **STF)
        G_base = dict(hip=0, chest=-2, head=1, thigh_f=8, shin_f=-10, foot_f=2, thigh_b=-8, shin_b=-6, foot_b=14,
                      upper_f=24 if c == "nc" else 20, fore_f=62 if c == "nc" else 58, hand_f=6,
                      upper_b=62, fore_b=34, hand_b=6)
        if c == "nc":
            G_base["staff"] = -72  # keeps staff vertical upright in ready_stance!
        G = mk(G_base)
        g = G()
        CA = [(0, "arm_cast")]
        AF = [(0, "arm_fist")] if c == "nc" else CA  # nc grips staff with fist!
        AF_IDLE = [(0, "arm_fist")] if c == "nc" else None

        make("idle", [(0, REST, 0, 0, "io"), (1.3, I(REST, chest=-1.5, head=1, upper_f=2, fore_f=3, upper_b=2), 0, 0, "io"), (2.6, REST, 0, 0, "io")], True, arm_f=AF_IDLE, wing_amp=0.65)
        make("ready_stance", [(0, g, 0, 0, "io"), (0.8, I(g, chest=-2, upper_f=4, fore_f=5, upper_b=5, hand_b=6), 0, 0, "io"), (1.6, g, 0, 0, "io")], True, arm_f=AF, arm_b=CA, wing_amp=1.0)

        def cyc(name, dur, lean, st, kn, ar, fl, h):
            ks = []
            for i in range(9):
                u = i / 8
                a = 2 * math.pi * u
                p = dict(chest=lean, head=-lean * 0.7)
                for s, q in (("f", 0), ("b", math.pi)):
                    sw = math.sin(a + q)
                    lift = max(0, math.cos(a + q))
                    p["thigh_" + s] = st * sw + kn * 0.18 * lift
                    p["shin_" + s] = -6 - kn * lift
                    p["foot_" + s] = -(p["thigh_" + s] + p["shin_" + s]) * 0.7 * (1 - lift * 0.6)
                    if c == "nc" and s == "f":
                        p["upper_f"] = 22 - ar * 0.35 * sw
                        p["fore_f"] = 54 + 8 * sw
                        p["staff"] = -(p["chest"] + p["upper_f"] + p["fore_f"]) + 10
                    else:
                        p["upper_" + s] = -ar * sw + 4
                        p["fore_" + s] = h
                ks.append((dur * u, p, 0, fl * abs(math.sin(a)), "io"))
            make(name, ks, True, arm_f=AF_IDLE, wing_amp=1.1 if name == "walk" else 1.8)

        cyc("walk", 1.1, -1, 18, 28, 14, 0, 14)
        cyc("run", 0.7, -9, 34, 62, 30, 22, 60)

        make("float_dash", [
            (0, g, 0, 0, "io"),
            (0.15, G(chest=-20, head=12, thigh_f=22, shin_f=-40, foot_f=-20, thigh_b=-22, shin_b=-30, foot_b=-20, upper_f=-28 if c == "nc" else -40, fore_f=26 if c == "nc" else 16, upper_b=-34, fore_b=14, **({"staff": -68} if c == "nc" else {})), 60, 120, "out"),
            (0.50, G(chest=-22, head=14, thigh_f=18, shin_f=-44, foot_f=-22, thigh_b=-26, shin_b=-30, foot_b=-20, upper_f=-32 if c == "nc" else -46, fore_f=26 if c == "nc" else 16, upper_b=-40, fore_b=14, **({"staff": -65} if c == "nc" else {})), 320, 130, "io"),
            (0.75, g, 360, 0, "io"),
        ], arm_f=AF, arm_b=CA, wing_amp=2.4, wing_bias=-12)

        make("jump", [
            (0, g, 0, 0, "io"),
            (0.14, G(chest=-12, thigh_f=38, shin_f=-66, foot_f=28, thigh_b=14, shin_b=-60, foot_b=46), 0, 0, "io"),
            (0.40, G(chest=4, thigh_f=30, shin_f=-54, foot_f=-14, thigh_b=-8, shin_b=-34, foot_b=-18, upper_f=70, fore_f=20, upper_b=94, fore_b=14, **({"staff": -60} if c == "nc" else {})), 0, 420, "out"),
            (0.70, G(chest=0, thigh_f=24, shin_f=-46, foot_f=-10, thigh_b=-4, shin_b=-36, foot_b=-10, upper_f=60, upper_b=84, **({"staff": -55} if c == "nc" else {})), 0, 340, "io"),
            (0.90, G(chest=-10, thigh_f=34, shin_f=-58, foot_f=24, thigh_b=10, shin_b=-52, foot_b=42), 0, 0, "in"),
            (1.15, g, 0, 0, "out"),
        ], arm_f=AF, arm_b=CA, wing_amp=2.6)

        cs = G(chest=-9, head=6, thigh_f=24, shin_f=-22, foot_f=-2, thigh_b=-22, shin_b=-4, foot_b=26,
               upper_f=96, fore_f=6, hand_f=4, upper_b=20, fore_b=70, **({"staff": -186} if c == "nc" else {}))
        wd = G(chest=9, head=-4, upper_f=-14, fore_f=86, upper_b=78, fore_b=26, **({"staff": -95} if c == "nc" else {}))
        make("cast_bolt", [(0, g, 0, 0, "io"), (0.20, wd, -20, 0, "io"), (0.30, cs, 30, 0, "out"), (0.60, cs, 34, 0, "io"), (0.85, g, 0, 0, "io")],
             arm_f=AF, arm_b=CA, fx=[(0.22, 360, 530, 0.15, 0, 0), (0.32, 470, 530, 0.55, 0, 1), (0.60, 1300, 530, 0.72, 0, 1), (0.72, 1680, 530, 0.76, 0, 0)], wing_amp=1.6)

        ks, fxs = [(0, g, 0, 0, "io")], []
        cs2 = G(chest=-4, head=4, thigh_f=22, shin_f=-20, foot_f=-2, thigh_b=-20, shin_b=-4, foot_b=24,
                upper_b=96, fore_b=2, upper_f=34 if c == "nc" else 0, fore_f=66 if c == "nc" else 80, **({"staff": -68} if c == "nc" else {}))
        for i in range(3):
            t = 0.16 + i * 0.28
            ks.append((t, cs if i % 2 == 0 else cs2, 20 + i * 8, 0, "out"))
            fxs += [(t - 0.03, 360, 530 + (i - 1) * 70, 0.22, 0, 0), (t + 0.02, 440, 530 + (i - 1) * 70, 0.48, 0, 1), (t + 0.20, 1220, 530 + (i - 1) * 90, 0.56, 0, 1), (t + 0.22, 1320, 530 + (i - 1) * 90, 0.56, 0, 0)]
        make("triple_cast", ks + [(0.95, cs, 40, 0, "io"), (1.20, g, 0, 0, "io")], arm_f=AF, arm_b=CA, fx=fxs, wing_amp=1.8)

        chg = G(chest=6, head=10, thigh_f=4, shin_f=-6, foot_f=2, upper_f=126, fore_f=28, hand_f=6, upper_b=140, fore_b=26, hand_b=6, **({"staff": -120} if c == "nc" else {}))
        make("charge", [(0, g, 0, 0, "io"), (0.35, chg, 0, 0, "io"), (1.10, I(chg, chest=2, upper_f=3, upper_b=3), 0, 0, "io"), (1.40, g, 0, 0, "io")],
             arm_f=AF, arm_b=CA, ring=[(0, 0, 1.5, 0), (0.3, 60, 1.15, 1), (1.0, 230, 0.45, 1), (1.2, 280, 0.2, 0), (1.4, 300, 0.2, 0)], wing_amp=2.0, wing_bias=10)

        sh = G(chest=5, head=-3, thigh_f=14, shin_f=-20, foot_f=6, upper_f=86, fore_f=24, hand_f=24, upper_b=96, fore_b=14, hand_b=30, **({"staff": -95} if c == "nc" else {}))
        shield_name = "blood_shield" if c == "bm" else "soul_shield"
        make(shield_name, [(0, g, 0, 0, "io"), (0.12, sh, -16, 0, "out"), (0.80, I(sh, chest=1), -20, 0, "io"), (1.05, g, 0, 0, "io")],
             arm_f=AF, arm_b=CA, ring=[(0, 0, 0.3, 0), (0.12, 40, 1.05, 1), (0.8, 220, 1.1, 1), (1.0, 280, 1.4, 0)], wing_amp=1.5, wing_bias=16)

        if c == "bm":
            st_p = G(chest=6, head=6, thigh_f=16, shin_f=-34, foot_f=-24, thigh_b=-12, shin_b=-24, foot_b=-24, upper_f=96, fore_f=14, upper_b=112, fore_b=12)
            make("blood_storm", [(0, g, 0, 0, "io"), (0.18, st_p, 0, 220, "out"), (1.05, I(st_p, chest=3, upper_f=6, upper_b=6), 0, 250, "io"), (1.35, g, 0, 0, "io")],
                 arm_f=CA, arm_b=CA, ring=[(0, 0, 0.4, 0), (0.16, 90, 1.15, 1), (1.05, 860, 1.25, 1), (1.32, 960, 1.6, 0)], wing_amp=2.8)
        else:
            # Necromancer signature Staff Sweep melee/wave move (dragon skull swings forward & down!)
            sw_up = G(chest=14, head=-6, upper_f=148, fore_f=18, staff=-115, upper_b=22, fore_b=72)
            sw_dn = G(chest=-18, head=10, thigh_f=34, shin_f=-34, foot_f=0, thigh_b=-26, shin_b=-8, foot_b=34, upper_f=46, fore_f=10, staff=-138, upper_b=-18, fore_b=82)
            make("staff_sweep", [(0, g, 0, 0, "io"), (0.18, sw_up, -20, 0, "io"), (0.28, sw_dn, 95, 0, "out"), (0.50, sw_dn, 100, 0, "io"), (0.76, g, 0, 0, "io")],
                 arm_f=AF, arm_b=CA, fx=[(0.24, 420, 420, 0.3, -20, 0), (0.30, 560, 360, 0.95, -18, 1), (0.52, 1180, 320, 1.1, -15, 0)])

        make("dodge", [(0, g, 0, 0, "io"), (0.14, G(chest=14, head=-6, thigh_f=22, shin_f=-34, foot_f=-6, thigh_b=-16, shin_b=-24, foot_b=-4, upper_f=50, upper_b=64), -140, 70, "out"), (0.36, G(chest=8), -280, 20, "io"), (0.60, g, -280, 0, "io")], arm_f=AF, arm_b=CA, wing_amp=2.0)
        make("hurt", [(0, g, 0, 0, "io"), (0.08, G(chest=18, head=16, thigh_f=2, shin_f=-14, foot_f=12, thigh_b=-18, shin_b=-16, foot_b=34, upper_f=-10, fore_f=40, upper_b=10, fore_b=40, **({"staff": -30} if c == "nc" else {})), -50, 0, "out"), (0.28, G(chest=12, head=9), -80, 0, "io"), (0.55, g, -80, 0, "io")], arm_f=AF_IDLE)
        make("victory", [(0, g, 0, 0, "io"), (0.5, {**REST, "chest": 4, "head": 4, "upper_f": 28 if c == "nc" else 8, "fore_f": 68 if c == "nc" else 20, "upper_b": 146, "fore_b": 18, **({"staff": -95} if c == "nc" else {})}, 0, 0, "io"), (1.6, {**REST, "chest": 5, "head": 5, "upper_f": 30 if c == "nc" else 8, "fore_f": 70 if c == "nc" else 22, "upper_b": 150, "fore_b": 16, **({"staff": -96} if c == "nc" else {})}, 0, 0, "io"), (2.1, REST, 0, 0, "io")],
             arm_f=AF_IDLE, arm_b=[(0, "arm_cast"), (1.9, "arm")], ring=[(0, 0, 0.4, 0), (0.5, 60, 1.1, 1), (1.6, 190, 1.35, 0.9), (1.9, 230, 1.5, 0)], wing_amp=1.4)

        fl = G(chest=8, head=8, thigh_f=16, shin_f=-34, foot_f=-24, thigh_b=-12, shin_b=-24, foot_b=-24, upper_f=132, fore_f=22, upper_b=146, fore_b=16, **({"staff": -115} if c == "nc" else {}))
        make("ultimate", [
            (0, g, 0, 0, "io"),
            (0.40, fl, 0, 260, "io"),
            (1.05, I(fl, chest=3, upper_f=5, upper_b=5), 0, 300, "io"),
            (1.20, {**cs, "foot_f": -24, "foot_b": -20, "upper_b": 84, "fore_b": 10}, 30, 290, "out"),
            (1.75, {**cs, "foot_f": -24, "foot_b": -20, "upper_b": 84, "fore_b": 10}, 20, 270, "io"),
            (2.10, g, 0, 0, "io"),
        ], arm_f=AF, arm_b=CA,
             ring=[(0, 0, 0.4, 0), (0.3, 60, 1.0, 1), (0.7, 220, 1.25, 1), (1.05, 420, 0.4, 1), (1.15, 450, 0.25, 0), (2.1, 450, 0.25, 0)],
             fx=[(0.75, -200, 1320, 0.15, 0, 0), (1.05, -200, 1320, 0.72, 0, 1), (1.20, 560, 820, 1.0, 0, 1), (1.70, 1300, 820, 1.5, 0, 1), (1.90, 1800, 820, 1.6, 0, 0)],
             wing_amp=3.0, wing_bias=8)
    else:
        # Dragon Knight Melee + Wings + Tail (dg)
        REST = dict(thigh_f=4, shin_f=-5, foot_f=1, thigh_b=-6, shin_b=-3, foot_b=9, upper_f=3, fore_f=14, upper_b=-2, fore_b=12)
        G = mk(dict(hip=0, chest=-5, head=3, thigh_f=24, shin_f=-30, foot_f=6, thigh_b=-20, shin_b=-14, foot_b=34, upper_f=38, fore_f=92, hand_f=0, upper_b=58, fore_b=62, hand_b=0))
        g = G()
        FI, PA, OP = [(0, "arm_fist")], [(0, "arm_palm")], [(0, "arm")]

        make("idle", [(0, REST, 0, 0, "io"), (1.2, I(REST, chest=-1.5, head=1, upper_f=2, upper_b=-2, fore_f=3), 0, 0, "io"), (2.4, REST, 0, 0, "io")], True, wing_amp=0.6)
        make("ready_stance", [(0, g, 0, 0, "io"), (0.6, I(g, chest=-2, thigh_f=3, shin_f=-6, foot_f=3, shin_b=-5, foot_b=5, upper_f=4, upper_b=3), 0, 0, "io"), (1.2, g, 0, 0, "io")], True, arm_f=OP, arm_b=OP, wing_amp=1.0)

        def cyc(name, dur, lean, st, kn, ar, fl, h):
            ks = []
            for i in range(9):
                u = i / 8
                a = 2 * math.pi * u
                p = dict(chest=lean, head=-lean * 0.7)
                for s, q in (("f", 0), ("b", math.pi)):
                    sw = math.sin(a + q)
                    lift = max(0, math.cos(a + q))
                    p["thigh_" + s] = st * sw + kn * 0.18 * lift
                    p["shin_" + s] = -8 - kn * lift - (6 if sw < 0 else 0)
                    p["foot_" + s] = -(p["thigh_" + s] + p["shin_" + s]) * 0.75 * (1 - lift * 0.6)
                    p["upper_" + s] = -ar * sw + 4
                    p["fore_" + s] = h + ar * 0.3 * max(0, -sw)
                ks.append((dur * u, p, 0, fl * abs(math.sin(a)), "io"))
            make(name, ks, True, arm_f=FI if name != "walk" else None, arm_b=FI if name != "walk" else None, wing_amp=1.0 if name == "walk" else 2.0)

        cyc("walk", 1.0, -2, 22, 34, 20, 0, 14)
        cyc("run", 0.62, -14, 46, 82, 46, 34, 88)

        make("jump", [(0, g, 0, 0, "io"), (0.14, G(chest=-18, thigh_f=52, shin_f=-88, foot_f=36, thigh_b=22, shin_b=-84, foot_b=60, upper_f=-20, upper_b=-14), 0, 0, "io"), (0.36, G(chest=2, thigh_f=52, shin_f=-76, foot_f=-10, thigh_b=-8, shin_b=-46, foot_b=-10, upper_f=70, upper_b=88), 0, 420, "out"), (0.60, G(chest=-8, thigh_f=60, shin_f=-90, foot_f=0, thigh_b=20, shin_b=-70, foot_b=0), 0, 350, "io"), (0.78, G(chest=-16, thigh_f=46, shin_f=-78, foot_f=32, thigh_b=14, shin_b=-70, foot_b=56), 0, 0, "in"), (1.0, g, 0, 0, "out")], arm_f=FI, arm_b=FI, wing_amp=2.8)
        make("dodge", [(0, g, 0, 0, "io"), (0.12, G(chest=20, head=-10, thigh_f=34, shin_f=-46, foot_f=12, thigh_b=-26, shin_b=-20, foot_b=46), -150, 30, "out"), (0.32, G(chest=12), -280, 0, "out"), (0.55, g, -280, 0, "io")], arm_f=PA, arm_b=PA, wing_amp=1.8)
        make("hurt", [(0, g, 0, 0, "io"), (0.08, G(chest=22, head=18, thigh_f=8, shin_f=-24, foot_f=16, thigh_b=-26, shin_b=-22, foot_b=48, upper_f=-14, fore_f=48, upper_b=20, fore_b=40), -60, 0, "out"), (0.26, G(chest=15, head=10, upper_f=10, upper_b=26), -90, 0, "io"), (0.50, g, -90, 0, "io")])
        make("guard", [(0, g, 0, 0, "io"), (0.10, G(chest=6, head=-6, thigh_f=20, upper_f=74, fore_f=74, upper_b=82, fore_b=62), -20, 0, "out"), (0.50, G(chest=8, head=-7, upper_f=72, fore_f=76, upper_b=80, fore_b=64), -26, 0, "io"), (0.65, g, 0, 0, "io")], arm_f=FI, arm_b=FI, wing_bias=16)

        LN = dict(chest=-16, head=11, thigh_f=44, shin_f=-46, foot_f=2, thigh_b=-34, shin_b=-6, foot_b=40)
        pun = G(**LN, upper_f=104, fore_f=2, upper_b=-16, fore_b=98)
        pun2 = G(**{**LN, "chest": -6}, upper_b=95, fore_b=2, upper_f=-20, fore_f=102)
        H = lambda t, x, y, s, a=0: [(t, x, y, s * 0.5, a, 0), (t + 0.03, x, y, s, a, 1), (t + 0.16, x + 30, y, s * 1.15, a, 0)]

        make("punch", [(0, g, 0, 0, "io"), (0.09, G(chest=10, upper_f=-26, fore_f=118), -10, 0, "io"), (0.16, pun, 70, 0, "out"), (0.28, pun, 76, 0, "io"), (0.48, g, 0, 0, "io")], arm_f=FI, arm_b=FI, fx=H(0.13, 330, 470, 0.55))
        ks = [(0, g, 0, 0, "io")]
        for i in range(6):
            ks.append((0.12 + i * 0.10, pun if i % 2 else pun2, 40 + i * 10, 0, "out"))
        ks += [(0.74, G(chest=12, upper_f=-30, fore_f=120), 60, 0, "io"), (0.84, pun, 130, 0, "out"), (1.0, pun, 134, 0, "io"), (1.25, g, 0, 0, "io")]
        fxs = []
        for i in range(6):
            fxs += [(0.09 + i * 0.10, 300 + i * 10, 470 + (40 if i % 2 else -30), 0.4, 20 * (i % 3 - 1), 1), (0.17 + i * 0.10, 340 + i * 10, 470 + (40 if i % 2 else -30), 0.5, 20 * (i % 3 - 1), 0)]
        make("rapid_punch", ks, arm_f=FI, arm_b=FI, fx=fxs + H(0.81, 390, 470, 0.72), wing_amp=1.8)

        up = G(chest=10, head=8, thigh_f=22, shin_f=-10, foot_f=-4, thigh_b=-16, shin_b=-4, foot_b=20, upper_f=138, fore_f=30, upper_b=10, fore_b=100)
        make("uppercut", [(0, g, 0, 0, "io"), (0.14, G(chest=-26, head=14, thigh_f=52, shin_f=-86, foot_f=34, thigh_b=6, shin_b=-70, foot_b=64, upper_f=-14, fore_f=96), 20, 0, "io"), (0.24, up, 80, 90, "out"), (0.42, up, 86, 120, "io"), (0.56, G(chest=-12, thigh_f=38, shin_f=-60, foot_f=22), 86, 0, "in"), (0.75, g, 0, 0, "io")], arm_f=FI, arm_b=FI, fx=H(0.20, 40, 860, 0.85, 70), wing_amp=2.6)

        pal = G(**LN, upper_f=104, fore_f=2, hand_f=-6, upper_b=30, fore_b=96)
        make("palm_strike", [(0, g, 0, 0, "io"), (0.18, G(chest=14, head=-6, thigh_f=30, shin_f=-44, foot_f=14, upper_f=-10, fore_f=112), -30, 0, "io"), (0.27, pal, 110, 0, "out"), (0.50, pal, 118, 0, "io"), (0.74, g, 0, 0, "io")], arm_f=PA, arm_b=PA, fx=H(0.24, 440, 480, 0.95), wing_amp=2.0)

        elb = G(**{**LN, "chest": -20}, upper_f=80, fore_f=130, upper_b=20, fore_b=110)
        make("elbow", [(0, g, 0, 0, "io"), (0.10, G(chest=8, upper_f=10, fore_f=130), 0, 0, "io"), (0.18, elb, 130, 0, "out"), (0.32, elb, 136, 0, "io"), (0.52, g, 0, 0, "io")], arm_f=FI, arm_b=FI, fx=H(0.15, 210, 480, 0.6))

        ST = dict(thigh_b=-10, shin_b=-6, foot_b=16)
        hk = G(chest=22, head=-14, thigh_f=112, shin_f=-6, foot_f=-22, **ST, upper_f=22, fore_f=88, upper_b=50, fore_b=80)
        ch = G(chest=8, thigh_f=94, shin_f=-112, foot_f=-6, **ST)
        make("high_kick", [(0, g, 0, 0, "io"), (0.13, ch, 20, 0, "io"), (0.21, hk, 40, 0, "out"), (0.38, hk, 42, 0, "io"), (0.50, ch, 20, 0, "io"), (0.70, g, 0, 0, "io")], arm_f=PA, arm_b=PA, fx=H(0.17, 480, 330, 0.9, 30), wing_amp=2.2)

        sd = G(chest=26, head=-16, thigh_f=84, shin_f=-4, foot_f=-8, **ST, upper_f=6, fore_f=70, upper_b=44, fore_b=84)
        make("side_kick", [(0, g, 0, 0, "io"), (0.12, ch, 10, 0, "io"), (0.19, sd, 60, 0, "out"), (0.36, sd, 64, 0, "io"), (0.46, ch, 20, 0, "io"), (0.65, g, 0, 0, "io")], arm_f=FI, arm_b=FI, fx=H(0.16, 560, -60, 0.75))

        lc = G(chest=4, thigh_f=104, shin_f=-104, foot_f=-6, **ST, upper_f=56, fore_f=84, upper_b=70, fore_b=66)
        make("leg_check", [(0, g, 0, 0, "io"), (0.10, lc, 0, 0, "out"), (0.42, lc, -6, 0, "io"), (0.60, g, 0, 0, "io")], arm_f=FI, arm_b=FI)

        # Signature Dragon Tail Whip!
        tw_p = G(chest=-22, head=14, thigh_f=36, shin_f=-44, foot_f=8, thigh_b=-28, shin_b=-12, foot_b=40, upper_f=16, fore_f=82, upper_b=68, fore_b=52)
        make("tail_whip", [(0, g, 0, 0, "io"), (0.14, G(chest=12, head=-6), -20, 0, "io"), (0.24, tw_p, 80, 0, "out"), (0.46, tw_p, 85, 0, "io"), (0.72, g, 0, 0, "io")],
             arm_f=PA, arm_b=PA, tail_whip=[(0, 0, "io"), (0.14, -45, "io"), (0.25, 118, "out"), (0.46, 105, "io"), (0.72, 0, "io")],
             fx=H(0.22, 420, -140, 0.95, -18), wing_amp=2.4)

        make("victory", [(0, g, 0, 0, "io"), (0.4, {**REST, "chest": 4, "head": 4, "upper_f": 56, "fore_f": 78, "upper_b": 124, "fore_b": 24}, 0, 0, "io"), (1.3, {**REST, "chest": 6, "head": 6, "upper_f": 58, "fore_f": 80, "upper_b": 132, "fore_b": 20}, 0, 0, "io"), (2.0, REST, 0, 0, "io")], arm_f=[(0, "arm_fist"), (1.6, "arm")], arm_b=[(0, "arm_palm"), (1.6, "arm")], wing_amp=2.2, wing_bias=10)

        make("ultimate", [
            (0, g, 0, 0, "io"),
            (0.22, G(chest=12, thigh_f=40, shin_f=-66, foot_f=26, thigh_b=-10, shin_b=-46, foot_b=56, upper_f=-24, fore_f=118), -40, 0, "io"),
            (0.32, pun, 60, 0, "out"), (0.42, pun2, 90, 0, "out"), (0.52, pun, 120, 0, "out"),
            (0.64, elb, 170, 0, "out"), (0.78, ch, 170, 0, "io"), (0.87, hk, 190, 40, "out"), (1.0, hk, 190, 30, "io"),
            (1.14, G(chest=14, thigh_f=34, shin_f=-60, foot_f=26, upper_f=-14, fore_f=114), 170, 0, "io"),
            (1.26, pal, 320, 0, "out"), (1.60, pal, 330, 0, "io"), (1.90, g, 0, 0, "io"),
        ], arm_f=[(0, "arm_fist"), (1.1, "arm_palm")], arm_b=[(0, "arm_fist"), (1.1, "arm_palm")],
             tail_whip=[(0, 0, "io"), (0.78, -40, "io"), (0.90, 110, "out"), (1.26, 95, "io"), (1.90, 0, "io")],
             fx=H(0.29, 320, 470, 0.55) + H(0.49, 390, 470, 0.55) + H(0.84, 640, 330, 0.9, 30) + [(1.22, 650, 470, 0.7, 0, 0), (1.27, 660, 470, 1.35, 0, 1), (1.50, 720, 470, 1.55, 0, 0.7), (1.66, 760, 470, 1.65, 0, 0)],
             wing_amp=3.0, wing_bias=8)

    # ---------- 45-DEGREE CAMERA LOOK ANIMATION (matches hong_kungfu & hong_feather) ----------
    if has_look:
        ts = [round(i / 60.0, 4) for i in range(19)]  # 0.0 .. 0.30s
        look_rgba, head_rgba = [], []
        for t in ts:
            a_l = ss((t - 0.13) / 0.055)
            a_h = 1.0 - ss((t - 0.155) / 0.055)
            look_rgba.append(dict(time=t, color=f"ffffff{round(a_l * 255):02x}"))
            head_rgba.append(dict(time=t, color=f"ffffff{round(a_h * 255):02x}"))
        anims["look_camera"] = dict(
            slots=dict(
                look=dict(attachment=[dict(time=0, name="look")], rgba=look_rgba),
                look_front=dict(attachment=[dict(time=0, name="look_front")], rgba=look_rgba),
                head=dict(rgba=head_rgba),
            )
        )

    # ---------- KO ANIMATION (matches hong_kungfu & hong_feather) ----------
    if has_ko:
        ko_slots = {}
        for s in slots:
            if s["name"] != "ko":
                ko_slots[s["name"]] = dict(attachment=[dict(time=0, name=None)])
        ko_slots["ko"] = dict(
            attachment=[dict(time=0, name="ko")],
            rgba=[
                dict(time=0.0, color="ffffffff"),
                dict(time=0.9, color="ffffffff"),
                dict(time=1.05, color="ffffff44"),
                dict(time=1.20, color="ffffffff"),
                dict(time=1.35, color="ffffff33"),
                dict(time=1.50, color="ffffffff"),
                dict(time=1.70, color="ffffff22"),
                dict(time=2.00, color="ffffff00"),
            ],
        )
        anims["ko"] = dict(
            slots=ko_slots,
            bones=dict(
                ko=dict(
                    translate=[dict(time=0.0, x=0, y=90), dict(time=0.14, x=0, y=0), dict(time=0.22, x=0, y=24), dict(time=0.32, x=0, y=0)],
                )
            ),
        )

    # ---------- PACK ATLAS (max 2048x2048, 8px pad, premultiplied resize -> unpremultiplied PNG) ----------
    SC = 0.72
    PG = 2048
    pages = []
    reg = []
    for n, im in sorted(crops.items(), key=lambda q: -max(q[1].height, q[1].width)):
        im = im.convert("RGBA")
        # Scale normal parts by SC; keep ko/vfx fitting cleanly inside PG
        sc_local = SC
        if im.width * sc_local > PG - 24 or im.height * sc_local > PG - 24:
            sc_local = min((PG - 24) / im.width, (PG - 24) / im.height)
        A = np.asarray(im, dtype=np.float32)
        al = A[..., 3:] / 255.0
        w2, h2 = max(1, round(im.width * sc_local)), max(1, round(im.height * sc_local))
        pm = np.dstack([A[..., :3] * al, A[..., 3]])
        q = np.dstack([np.asarray(Image.fromarray(pm[..., i]).resize((w2, h2), Image.LANCZOS)) for i in range(4)])
        a2 = np.clip(q[..., 3:], 0.0, 255.0)
        im_s = Image.fromarray(np.dstack([np.clip(q[..., :3] * 255.0 / np.maximum(a2, 1.0), 0.0, 255.0), a2]).astype(np.uint8), "RGBA")
        for p in pages + [None]:
            if p is None:
                p = dict(im=Image.new("RGBA", (PG, PG)), x=0, y=0, row=0)
                pages.append(p)
            if p["x"] + w2 + 8 > PG and p["y"] + p["row"] + h2 + 16 <= PG:
                p["y"] += p["row"] + 8
                p["x"] = 0
                p["row"] = 0
            if p["x"] + w2 + 8 <= PG and p["y"] + h2 + 8 <= PG:
                p["im"].paste(im_s, (p["x"], p["y"]))
                reg.append((pages.index(p), n, p["x"], p["y"], w2, h2))
                p["x"] += w2 + 8
                p["row"] = max(p["row"], h2)
                break

    atlas_lines = []
    for i, p in enumerate(pages):
        fn = NAME + ("" if i == 0 else f"_{i + 1}") + ".png"
        p["im"].save(OUT / fn, compress_level=6)
        atlas_lines += ([""] if atlas_lines else []) + [fn, f"size:{PG},{PG}", "filter:Linear,Linear"]
        for q in reg:
            if q[0] == i:
                atlas_lines += [q[1], "bounds:%d,%d,%d,%d" % q[2:]]
    (OUT / f"{NAME}.atlas").write_text("\n".join(atlas_lines) + "\n", encoding="utf-8")

    skel = dict(
        skeleton=dict(hash=NAME + "-v1", spine="4.2.43", x=-700, y=0, width=1400, height=2200),
        bones=bones,
        slots=slots,
        skins=[dict(name="default", attachments=skin)],
        physics=[],
        animations=anims,
    )
    (OUT / f"{NAME}.json").write_text(json.dumps(skel, separators=(",", ":")), encoding="utf-8")

    # Mirror Spine output to Google Drive archive folder 產出/{c}/spine/
    drv_spine = BASE_OUT / c / "spine"
    drv_spine.mkdir(parents=True, exist_ok=True)
    for f in OUT.iterdir():
        if f.is_file():
            shutil.copy2(f, drv_spine / f.name)

    js_kb = (OUT / f"{NAME}.json").stat().st_size // 1024
    print(f"BUILT {NAME}: bones={len(bones)} slots={len(slots)} anims={len(anims)} pages={len(pages)} json={js_kb}KB -> {OUT}")

if __name__ == "__main__":
    targets = sys.argv[1:] if len(sys.argv) > 1 else ["bm", "nc", "dg"]
    for t in targets:
        build_one(t)
