# -*- coding: utf-8 -*-
"""
Prepare flipped (right-facing) 1728x2304 RGBA layers for the 3 new Hong outfits:
  bm (血月裝), nc (死靈裝), dg (龍裝)
Includes:
  - Lossless green (#00FF00) / magenta (#FF00FF) color-unmixing chroma keying
  - 45-degree look head placement (look.png, look_front.png) aligned via crop_box.json
  - Far-side limbs shaded gently (~6% darker per 2026-12-26 rule) + palm-side far hand
  - Rest-pose composite QA (including far leg) comparing against flipped reference
"""
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd

BASE = Path(r"G:\我的雲端硬碟\carrot-entertainment\carrot-games\紅_沒有名字的海\新服裝_交給agy")
W, H = 1728, 2304
FAR_TINT = np.array([0.94, 0.92, 0.93], dtype=np.float32)  # ~6% darker (within 4-8% rule)
ss = lambda t: np.clip(t, 0.0, 1.0) ** 2 * (3.0 - 2.0 * np.clip(t, 0.0, 1.0))

CONFIGS = {
    "bm": {
        "mode": "green",
        "ref": "血月裝_已定稿_蝴蝶紅鞋版_側面全身.jpg",
        "translucent": {"skirt_f", "skirt_b"},
        "far_leg_off": (56, 20),  # (dx_right, dy_up) on flipped right-facing canvas
        "leg_b_fade_y": 1140,
        "order": ["wings", "hair", "skirt_b", "leg_b", "leg", "head", "torso", "skirt_f", "arm"],
    },
    "nc": {
        "mode": "magenta",
        "ref": "死靈裝_側面全身_空手拆件用.jpg",
        "translucent": set(),
        "far_leg_off": (46, 18),
        "leg_b_fade_y": 1165,
        "order": ["hair", "leg_b", "leg", "head", "torso", "arm"],
    },
    "dg": {
        "mode": "magenta",
        "ref": "龍裝_已定稿_雙馬尾龍翼_側面全身.jpg",
        "translucent": set(),
        "far_leg_off": (26, 12),
        "leg_b_fade_y": 1080,
        "order": ["wings", "tail", "hair", "skirt_b", "leg_b", "leg", "head", "torso", "skirt_f", "arm"],
    },
}

def key_rgba(img_path: Path, mode: str, keep_translucent: bool = False, target_size=(W, H)) -> np.ndarray:
    im = Image.open(img_path).convert("RGB")
    p = np.asarray(im, dtype=np.float32)
    h, w = p.shape[:2]

    if mode == "green":
        mx_rb = np.maximum(p[..., 0], p[..., 2])
        e = np.clip((p[..., 1] - mx_rb) / 254.0, 0.0, 1.0)
        bg_col = np.array([0.0, 254.0, 0.0], dtype=np.float32)
        a = np.clip((1.0 - e - 0.06) / 0.88, 0.0, 1.0)
        if not keep_translucent:
            sure_bg = e > 0.55
            edge_zone = nd.binary_dilation(sure_bg, iterations=6)
            a = np.where(edge_zone, a, np.where(a > 0.35, 1.0, a))
        F = np.clip((p - (1.0 - a)[..., None] * bg_col) / np.maximum(a, 0.08)[..., None], 0.0, 255.0)
        F[..., 1] = np.minimum(F[..., 1], np.maximum(F[..., 0], F[..., 2]))
        if keep_translucent:
            # Extra despill for dark crimson/black sheer tulle so zero olive tint remains
            F[..., 1] = np.minimum(F[..., 1], 0.88 * np.maximum(F[..., 0], F[..., 2]))
    else:
        mn_rb = np.minimum(p[..., 0], p[..., 2])
        e = np.clip((mn_rb - p[..., 1]) / 254.0, 0.0, 1.0)
        bg_col = np.array([254.0, 0.0, 254.0], dtype=np.float32)
        sure_bg = e > 0.50
        edge_zone = nd.binary_dilation(sure_bg, iterations=6)
        a_raw = np.clip((1.0 - e - 0.06) / 0.88, 0.0, 1.0)
        a = np.where(edge_zone, a_raw, 1.0)
        F = np.where(
            edge_zone[..., None],
            np.clip((p - (1.0 - a)[..., None] * bg_col) / np.maximum(a, 0.08)[..., None], 0.0, 255.0),
            p,
        )
        despill = edge_zone & (a < 0.98)
        cap = np.maximum(F[..., 1] + 22.0, np.abs(F[..., 0] - F[..., 2]) + F[..., 1])
        F[..., 0] = np.where(despill & (F[..., 0] > cap) & (F[..., 2] > F[..., 1] + 18), np.minimum(F[..., 0], cap), F[..., 0])
        F[..., 2] = np.where(despill & (F[..., 2] > cap) & (F[..., 0] > F[..., 1] + 18), np.minimum(F[..., 2], cap), F[..., 2])

    mask = a > 0.08
    lab, n = nd.label(mask)
    if n > 1:
        sizes = nd.sum(np.ones_like(lab), lab, range(1, n + 1))
        keep = np.zeros(n + 1, dtype=bool)
        for idx, sz in enumerate(sizes, 1):
            if sz >= 40:
                keep[idx] = True
        a = np.where(keep[lab], a, 0.0)

    solid = a > 0.45
    if solid.any():
        idx = nd.distance_transform_edt(~solid, return_distances=False, return_indices=True)
        F = np.where(solid[..., None], F, F[idx[0], idx[1]])

    a[a < 8.0 / 255.0] = 0.0
    rgba = np.dstack([F, a * 255.0]).clip(0, 255).astype(np.float32)

    if target_size is not None and (w, h) != target_size:
        tw, th = target_size
        al = rgba[..., 3:] / 255.0
        pm = np.dstack([rgba[..., :3] * al, rgba[..., 3]])
        rs = np.dstack([
            np.asarray(Image.fromarray(pm[..., ch].astype(np.float32)).resize((tw, th), Image.LANCZOS))
            for ch in range(4)
        ])
        a2 = np.clip(rs[..., 3:], 0.0, 255.0)
        rgb2 = np.clip(rs[..., :3] * 255.0 / np.maximum(a2, 1.0), 0.0, 255.0)
        rgb2[a2[..., 0] < 8.0] = 0.0
        a2[a2 < 8.0] = 0.0
        rgba = np.dstack([rgb2, a2]).astype(np.float32)
    return rgba

def keep_largest_cc(rgba: np.ndarray) -> np.ndarray:
    m = rgba[..., 3] > 24
    lab, n = nd.label(m)
    if n <= 1:
        return rgba
    sizes = nd.sum(np.ones_like(lab), lab, range(1, n + 1))
    big = 1 + int(np.argmax(sizes))
    keep = nd.binary_dilation(lab == big, iterations=4)
    out = rgba.copy()
    out[..., 3] = np.where(keep, out[..., 3], 0.0)
    return out

def shade_far(rgba: np.ndarray) -> np.ndarray:
    out = rgba.copy()
    out[..., :3] = np.clip(out[..., :3] * FAR_TINT[None, None, :], 0, 255)
    return out

def prep_one(c: str):
    cfg = CONFIGS[c]
    out_root = BASE / "產出" / c
    raw_dir = out_root / "raw"
    lay_dir = out_root / "lay"
    look_dir = out_root / "look"
    qa_dir = out_root / "qa"
    lay_dir.mkdir(parents=True, exist_ok=True)
    qa_dir.mkdir(parents=True, exist_ok=True)

    # Collect raw files (prefer .png over .jpg if both exist)
    raw_map = {}
    for ext in (".jpg", ".jpeg", ".png"):
        for f in sorted(raw_dir.glob(f"*{ext}")):
            raw_map[f.stem] = f

    print(f"\n=== PREP {c} ({len(raw_map)} raw files) ===")
    O = {}
    for stem, f in sorted(raw_map.items()):
        if stem == "ko":
            im = Image.open(f)
            rgba = key_rgba(f, cfg["mode"], keep_translucent=False, target_size=im.size)
            # Save KO directly (not flipped — ko.png already has head at RIGHT, feet at LEFT)
            Image.fromarray(rgba.round().astype(np.uint8), "RGBA").save(lay_dir / "ko.png", compress_level=1)
            print(f"  ko -> {im.size}")
            continue
        rgba = key_rgba(f, cfg["mode"], keep_translucent=(stem in cfg["translucent"]), target_size=(W, H))
        # Flip horizontally so all Spine rigs face RIGHT (matching hong_side/kf/fd)
        rgba = rgba[:, ::-1, :].copy()
        O[stem] = rgba
        print(f"  {stem:14s} keyed+flipped")

    # Small outfit-specific cleanups
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    if c == "dg" and "torso" in O and "arm" in O:
        # Remove the duplicate dragon-head pauldron painted on torso behind near arm so raising arm never shows double pauldrons
        t = O["torso"]
        # On flipped 1728x2304 canvas, the pauldron sits on the left/back shoulder of torso (x < 928, y in 460..695)
        arm_pauldron = (O["arm"][..., 3] > 32) & (yy < 695)
        arm_pauldron = nd.binary_dilation(arm_pauldron, iterations=4)
        # Keep the crimson bodice/collar on the right (x > 920) and smooth shoulder slope; fade out duplicate pauldron
        cut_m = arm_pauldron & (xx < 928) & (yy > 460) & (yy < 700)
        soft_cut = nd.gaussian_filter(cut_m.astype(np.float32), 2.5)
        t[..., 3] *= (1.0 - np.clip(soft_cut * 1.35, 0.0, 1.0))
        O["torso"] = t

    # Far leg (6% darker, smooth hip top fade)
    if "leg" in O:
        lb = shade_far(O["leg"])
        lb[..., 3] *= ss((yy - cfg["leg_b_fade_y"]) / 55.0)
        O["leg_b"] = lb

    # Far arms: use palm-side hand_far for arm_b if available, else darkened arm
    for k in list(O.keys()):
        if k == "arm":
            src = O.get("hand_far", O["arm"])
            O["arm_b"] = shade_far(src)
        elif k in ("arm_cast", "arm_fist", "arm_palm"):
            O[k + "_b"] = shade_far(O[k])

    # Remove helper key hand_far from main export (already baked into arm_b)
    O.pop("hand_far", None)

    # 45-degree look head (look.png = bald base, look_front.png = hair cap)
    crop_json = look_dir / "crop_box.json"
    if crop_json.exists() and (look_dir / "look_bald.png").exists() and (look_dir / "look_front.png").exists():
        cb = json.loads(crop_json.read_text("utf-8"))
        x0, y0, cw, ch = cb["x0"], cb["y0"], cb["cw"], cb["ch"]
        for src_name, dst_name in (("look_bald.png", "look"), ("look_front.png", "look_front")):
            p = look_dir / src_name
            part = key_rgba(p, cfg["mode"], keep_translucent=False, target_size=(cw, ch))
            if c == "nc" and dst_name == "look_front":
                part = keep_largest_cc(part)
            full = np.zeros((H, W, 4), dtype=np.float32)
            full[y0:y0 + ch, x0:x0 + cw] = part
            O[dst_name] = full
            print(f"  {dst_name:14s} placed at ({x0},{y0}) size ({cw}x{ch})")

    # Save all flipped layers
    for k, v in O.items():
        v[v[..., 3] < 8] = 0
        Image.fromarray(v.clip(0, 255).round().astype(np.uint8), "RGBA").save(lay_dir / f"{k}.png", compress_level=1)

    # Rest-pose QA composite WITH far leg offset against flipped reference
    ref = Image.open(BASE / "01_角色參考" / cfg["ref"]).convert("RGB").resize((W, H), Image.LANCZOS).transpose(Image.FLIP_LEFT_RIGHT)
    ref_np = np.asarray(ref, dtype=np.int32)
    bg = np.median(ref_np[:20, :20].reshape(-1, 3), axis=0).astype(int)
    cv = Image.new("RGBA", (W, H), (int(bg[0]), int(bg[1]), int(bg[2]), 255))
    ox, oy = cfg["far_leg_off"]
    for k in cfg["order"]:
        p = lay_dir / f"{k}.png"
        if not p.exists():
            continue
        im = Image.open(p)
        if k == "leg_b":
            cv.paste(im, (ox, -oy), im)
        else:
            cv.alpha_composite(im)
    comp = cv.convert("RGB")
    comp_np = np.asarray(comp, dtype=np.int32)
    fg_ref = np.abs(ref_np - bg).max(-1) > 15
    fg_cmp = np.abs(comp_np - bg).max(-1) > 15
    iou = (fg_ref & fg_cmp).sum() / max((fg_ref | fg_cmp).sum(), 1)
    diff = np.abs(ref_np - comp_np).max(-1)
    big = ((diff > 40) & fg_ref).sum() / max(fg_ref.sum(), 1)
    print(f"  QA [{c}] IoU={iou:.4f} diff>40={big*100:.2f}% (far_leg_off={cfg['far_leg_off']})")
    side = Image.new("RGB", (W * 3, H))
    side.paste(ref, (0, 0))
    side.paste(comp, (W, 0))
    side.paste(Image.fromarray(np.clip(diff * 2, 0, 255).astype(np.uint8)), (W * 2, 0))
    side.resize((1944, 864), Image.LANCZOS).save(qa_dir / "lay_cmp.jpg", quality=90)

if __name__ == "__main__":
    targets = sys.argv[1:] if len(sys.argv) > 1 else ["bm", "nc", "dg"]
    for t in targets:
        prep_one(t)
