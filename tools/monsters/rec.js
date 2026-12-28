// 錄影：把每一格實際畫出的部件（圖、位置矩陣、透明度、網格）記下來
window.REC = (() => {
  const A = API(), { IMG, ctx, G } = A, name = new Map(), r1 = v => Math.round(v * 10) / 10, r4 = v => Math.round(v * 1e5) / 1e5; for (const k in IMG) if (IMG[k] instanceof HTMLImageElement) name.set(IMG[k], k);
  const R = { on: false, items_ok: /^it_bomb$/, items: [], miss: {} }, mul = (m, n) => [m[0] * n[0] + m[2] * n[1], m[1] * n[0] + m[3] * n[1], m[0] * n[2] + m[2] * n[3], m[1] * n[2] + m[3] * n[3], m[0] * n[4] + m[2] * n[5] + m[4], m[1] * n[4] + m[3] * n[5] + m[5]];
  const T = c => { const m = c.getTransform(); return [m.a, m.b, m.c, m.d, m.e, m.f]; }, add = (img, o, c = ctx) => { const n = name.get(img); if (!n || /^(atk_|fx_|bg_|it_)/.test(n) && !R.items_ok?.test(n)) { R.miss[n || '畫布'] = 1; return; } o.M = o.M.map((v, i) => i < 4 ? r4(v) : r1(v)); R.items.push({ n, a: Math.round(c.globalAlpha * 100) / 100, ...(c.globalCompositeOperation === 'lighter' ? { add: 1 } : {}), ...o }); };
  const pt = (m, x, y) => [m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]], inv = m => { const d = m[0] * m[3] - m[1] * m[2]; return [m[3] / d, -m[1] / d, -m[2] / d, m[0] / d, (m[2] * m[5] - m[3] * m[4]) / d, (m[1] * m[4] - m[0] * m[5]) / d]; };
  // 剪裁範圍：只記多邊形
  let path = [], clip = null, stack = []; const P0 = CanvasRenderingContext2D.prototype, W = (k, f) => { ctx[k] = function (...a) { if (R.on) f(...a); return P0[k].apply(this, a); }; };
  W('beginPath', () => { path = []; }); W('moveTo', (x, y) => path.push(pt(T(ctx), x, y))); W('lineTo', (x, y) => path.push(pt(T(ctx), x, y))); W('rect', (x, y, w, h) => { const m = T(ctx); path.push(pt(m, x, y), pt(m, x + w, y), pt(m, x + w, y + h), pt(m, x, y + h)); }); W('clip', () => { clip = path.slice(); }); W('save', () => stack.push(clip)); W('restore', () => { clip = stack.pop() ?? null; });
  ctx.drawImage = function (img, ...a) {
    if (!R.on) return P0.drawImage.call(this, img, ...a); if (!img) return; let s = null, x, y, w, h; if (a.length === 8) { s = a.slice(0, 4).map(r1); [x, y, w, h] = a.slice(4); } else [x, y, w = img.width, h = img.height] = a;
    const nw = s ? s[2] : img.width, nh = s ? s[3] : img.height, M = mul(T(ctx), [w / nw, 0, 0, h / nh, x + w / 2, y + h / 2]), o = { M, w: nw, h: nh }; if (s) o.s = s;
    if (clip && clip.length > 2 && !R.noclip) { const q = inv(mul(T(ctx), [w / nw, 0, 0, h / nh, x, y])), poly = clip.map(p => pt(q, ...p).map(v => Math.round(v * 2) / 2)); if (poly.some(([u, v]) => u > 1 && u < nw - 1 || v > 1 && v < nh - 1)) o.p = poly; } add(img, o);
  };
  R.rig = (r, c, x, y, dir, k) => { const s = r.s * k, B = mul(mul(T(c), [1, 0, 0, 1, x, y]), [-dir * s, 0, 0, -s, 0, 0]), bones = r.W.map(m => mul(B, m).map((v, i) => i < 4 ? r4(v) : r1(v))); for (const sl of r.d.slots) { const an = r.att[sl.name]; if (!an || !r.d.skin[sl.name][an]) continue; const im = r.bare && an === 'arm_b' && IMG[`m_${idOf(r)}_arm_b0`] ? 'arm_b0' : an, n = `m_${idOf(r)}_${im}`; R.items.push({ n, a: Math.round(c.globalAlpha * 100) / 100, rig: idOf(r), sl: sl.name, an, bones: R.lastB === bones ? 0 : bones }); } };
  let MONS; const idOf = r => { for (const k in MONS) if (MONS[k] === r.d) return k; };
  R.cloth = (c, img, x, y, w, h, pos, PAD, SZ, NX, NY) => { const v = []; for (let i = 0; i < pos.length; i += 2) v.push(r1(pos[i] * SZ - PAD), r1(pos[i + 1] * SZ - PAD)); add(img, { M: mul(T(c), [1, 0, 0, 1, x, y]), w, h, grid: [NX, NY], v }, c); };
  R.strip = (c, o, H, len, flip, img) => { const N = 40, n = o.length - 1, sp = len ? o.L / len : 1, u0 = 1 - sp, v = [], at = s => { const q = Math.max(0, Math.min(n - 1e-6, s * n)), i = q | 0, f = q - i, dx = o[i + 1][0] - o[i][0], dy = o[i + 1][1] - o[i][1]; let x = o[i][0] + dx * f, y = o[i][1] + dy * f; if (s < 0) { x += dx * s * n; y += dy * s * n; } return [x, y]; };
    const row = [[], []]; for (let j = 0; j <= N; j++) { const s = (j / N - u0) / sp, a = at(s - .012), b = at(Math.min(1, s + .012)), l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = -(b[1] - a[1]) / l * H / 2 * flip, ny = (b[0] - a[0]) / l * H / 2 * flip, p = at(s); row[0].push(r1(p[0] - nx), r1(p[1] - ny)); row[1].push(r1(p[0] + nx), r1(p[1] + ny)); } add(img, { M: T(c), w: img.width, h: img.height, grid: [N, 1], v: [...row[0], ...row[1]] }, c); };
  R.init = async () => { MONS = (await import('./foes.js')).MON; R.pose = await import('./pose.js'); };
  // 一格：fn 畫圖，(ox,oy) 是原點、k 是倍率
  R.shot = (fn, ox, oy, k = 1) => { R.items = []; stack = []; clip = null; ctx.save(); ctx.setTransform(1 / k, 0, 0, 1 / k, -ox / k, -oy / k); ctx.globalAlpha = 1; ctx.filter = 'none'; R.on = true; try { fn(); } finally { R.on = false; ctx.restore(); } return R.items; };
  return R;
})();
