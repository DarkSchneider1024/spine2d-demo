// 深淵海龍（最終型態）：上半身從海溝竄出來，身體在後面一圈一圈游，會潛下去換邊
//   lbeam 光柱貼著地面往外掃　lbite 撲咬（咬完頭留在低處，傷害加倍）　lclaw 巨爪拍地　ltail 尾巴從腳下竄出來　ldive 潛下去，身體像拱門一樣橫越過去
// 圖：0 站立　1 吸氣　2 噴吐　3 撲咬　4 舉爪　5 拍地　6 倒下；body 直的身體（沿著曲線一片一片貼）　tail 尾巴
const { sin, cos, PI, abs, min, max, random, atan2, hypot } = Math, clamp = (v, a, b) => min(b, max(a, v)), ease = u => 1 - (1 - clamp(u, 0, 1)) ** 3, hit = (a, b) => a[0] < b[2] && a[2] > b[0] && a[1] < b[3] && a[3] > b[1];
let D = null, strip = null, dark = null; const im = {};
export async function loadLevi(load, V) {
  try { D = await (await fetch('assets/levi/levi.json' + V)).json(); } catch { return; }
  await Promise.all([...D.f.map((_, i) => load('lv_' + i, `assets/levi/p${i}.webp${V}`)), load('lv_body', `assets/levi/body.webp${V}`), load('lv_tail', `assets/levi/tail.webp${V}`)]);
}
export function createLevi({ G, IMG, ctx, Snd, hurt, glow, warn, shot, fx, plBox, quake }) {
  const P = () => G.P, K = () => D.s, foam = [];
  // 身體長條：鏡射接成可以一直捲的貼圖；遠處那條先染暗
  function prep() { const b = IMG.lv_body; if (strip || !b) return; const mk = tint => { const c = document.createElement('canvas'); c.width = b.width * 2; c.height = b.height; const g = c.getContext('2d'); g.drawImage(b, 0, 0); g.translate(b.width * 2, 0); g.scale(-1, 1); g.drawImage(b, 0, 0); g.setTransform(1, 0, 0, 1, 0, 0); if (tint) { g.globalCompositeOperation = 'source-atop'; g.fillStyle = tint; g.fillRect(0, 0, c.width, c.height); } return c; }; strip = mk(0); dark = mk('#0b2238a8'); }
  const splash = (x, n = 10, w = 120) => { for (let i = 0; i < n; i++) foam.push({ x: x + (random() - .5) * w * 2, y: 600, vx: (random() - .5) * 360, vy: -random() * 620 - 120, r: 2 + random() * 5, t: .8 }); };
  // 沿著拱形貼身體：cx 中心、rx 半寬、ry 高、th 粗細
  function arch(cx, rx, ry, th, scroll, far, dir = 1) {
    if (!strip) return; const src = far ? dark : strip, N = Math.ceil((rx + ry) * 1.55 / 15), s = th / src.height; let q = null, L = scroll / s;
    for (let i = 0; i <= N; i++) { const a = PI - i / N * PI, x = cx + cos(a) * rx * dir, y = 640 - sin(a) * ry; if (q) { const l = hypot(x - q[0], y - q[1]), w = l / s, r = atan2(y - q[1], x - q[0]); if (min(y, q[1]) < 660) { const sx = ((L % src.width) + src.width) % src.width, sw = min(w * 1.7, src.width - sx); ctx.save(); ctx.translate(q[0], q[1]); ctx.rotate(r); if (dir < 0) ctx.scale(1, -1); ctx.drawImage(src, sx, 0, sw, src.height, -l * .1, -th * .62, sw * s, th); ctx.restore(); } L += w; } q = [x, y]; }
  }
  const pi = b => b.dead || b.fall ? 6 : b.st === 'stagger' ? 6 : b.st === 'rage' || b.wait > 0 ? 1 : b.mv === 'lbeam' ? b.st === 'wind' ? 1 : b.st === 'act' ? 2 : b.st === 'rest' && b.t > b.T - .5 ? 2 : 0 : b.mv === 'lbite' ? b.st === 'wind' ? 0 : b.st === 'act' || b.st === 'rest' && b.t > .4 ? 3 : 0 : b.mv === 'lclaw' ? b.st === 'wind' ? 4 : b.st === 'act' || b.st === 'rest' && b.t > .4 ? 5 : 0 : b.st === 'wind' ? 1 : b.st === 'act' ? 4 : 0;
  // 身體上下移動的量：出場、潛水
  const sunk = b => { const m = clamp((G.morph || 0) / 1.7, 0, 1); let v = b.wait > 0 ? m ** 2 : 0; if (b.mv === 'ldive' && b.st === 'act') { const u = b.T - b.t; v = u < .5 ? (u / .5) ** 2 : b.t < .55 ? (b.t / .55) ** 2 : 1; } return v; };
  const dip = b => b.mv !== 'lbite' ? 0 : b.st === 'act' ? ease((b.T - b.t) / .16) : b.st === 'rest' ? clamp((b.t - .25) / .25, 0, 1) : 0;
  const at = b => ({ x: b.x + (b.mv === 'lbite' && b.st === 'act' ? b.dir * 190 * ease((b.T - b.t) / .16) : b.mv === 'lbite' && b.st === 'rest' && b.t > .4 ? b.dir * 190 : b.st === 'wind' && b.mv !== 'ltail' ? -b.dir * 26 * ease((b.T - b.t) / .4) + sin(b.a * 48) * 2 : 0), y: 610 + dip(b) * 150 + sin(b.a * 1.3) * 7 + sunk(b) * 720 });
  const pt = (b, i, k) => { const f = D.f[i], q = at(b), m = f[k]; return [q.x + (f.bx - m[0]) * -(-b.dir) * K(), q.y - (f.h - m[1]) * K()]; };
  const mouth = b => { const f = D.f[2], q = at(b); return [q.x + b.dir * (f.bx - f.m[0]) * K(), q.y - (f.h - f.m[1]) * K()]; };
  const gx = b => { const u = clamp((b.T - b.t - .25) / 1.25, 0, 1), a = abs(mouth(b)[0] - b.x) + 40; return b.x + b.dir * (a + u * u * (1750 - a)); };
  const START = go => ({
    lbeam: b => { go(b, 'act', 1.65); Snd.tone(70, 260, 1.6, .5, 'sawtooth'); Snd.hiss(400, 1600, 1.5, .4); G.shake = 16; },
    lbite: b => { go(b, 'act', .42); Snd.fx('growl', b.x); Snd.fx('swing'); G.shake = 10; },
    lclaw: b => { go(b, 'act', .3); const x = b.x; b.x += b.dir * 330; quake(b, 430, 15); b.x = x; Snd.fx('big'); G.shake = 26; },
    ltail: b => { const n = b.phase; go(b, 'act', .9 + n * .5); b.tl = Array.from({ length: n + 1 }, (_, i) => ({ x: 0, t: -.05 - i * .62, i })); },
    ldive: b => { go(b, 'act', 3.6); b.vis = 0; b.x0 = b.x; b.d0 = b.dir; b.swap = 0; Snd.fx('big'); splash(b.x, 40, 200); G.shake = 20; },
  });
  function act(b, p, dt, rest) {
    const m = b.mv, bx = plBox();
    if (m === 'lbeam') { const u = b.T - b.t; if (u > .25 && b.t > .1) { const [mx, my] = mouth(b), g = gx(b); if (random() < .9) splash(g, 2, 50); const cy = (bx[1] + bx[3]) / 2, cx = (bx[0] + bx[2]) / 2, k = clamp((cy - my) / (604 - my), 0, 1.02), lx = mx + (g - mx) * k; if (cy > my && abs(cx - lx) < 46 && !b.did && P().dash <= 0) b.did = hurt(23, b.dir); G.shake = max(G.shake || 0, 7); } if (b.t <= 0) rest(1.25); }
    else if (m === 'lbite') { b.reach = 700; const q = head(b); if (b.T - b.t > .08 && !b.did && hit(q, bx)) b.did = hurt(22, b.dir); if (b.t <= 0) { G.shake = 14; rest(1.7); } }
    else if (m === 'lclaw') { const x = b.x + b.dir * 330; if (!b.did && hit([x - 170, 330, x + 170, 600], bx)) b.did = hurt(24, b.dir); if (b.t <= 0) rest(1.5); }
    else if (m === 'ltail') { for (const s of b.tl) { const o = s.t; s.t += dt; if (o < 0 && s.t >= 0) { s.x = clamp(p.x + p.vx * .25, 80, 1820); Snd.fx('warn'); } if (o < .62 && s.t >= .62) { Snd.fx('big'); G.shake = 18; splash(s.x, 26, 90); } if (s.t > .62 && s.t < .95 && !s.did && hit([s.x - 74, 90, s.x + 74, 600], bx)) s.did = hurt(20, Math.sign(p.x - s.x) || 1); } if (b.t <= 0 && b.tl.every(s => s.t > 1.35)) { b.tl = 0; rest(1.1); } }
    else if (m === 'ldive') {
      const u = b.T - b.t; b.hoop = u > .7 && u < 3 ? b.x0 + b.d0 * (-520 + (u - .7) / 2.3 * 2300) : null;
      if (b.hoop !== null) for (const s of [-1, 1]) { const x = b.hoop + s * 250; if (random() < .5) splash(x, 1, 40); if (x > -60 && x < 1960 && hit([x - 40, 330, x + 40, 600], bx)) hurt(17, Math.sign(p.x - x) || 1); }
      if (u > 2 && !b.swap) { b.swap = 1; b.fix = b.fix > 950 ? 400 : 1500; b.x = b.fix; b.dir = b.fix > 950 ? -1 : 1; } if (b.t < .55 && b.swap === 1) { b.swap = 2; b.vis = 1; Snd.fx('growl', b.x); Snd.fx('big'); splash(b.x, 46, 220); G.shake = 26; if (abs(p.x - b.x) < 240) hurt(16, b.dir); } if (b.t <= 0) rest(.7);
    } else return 0; return 1;
  }
  const head = b => { const f = D.f[3], q = at(b), x = q.x + b.dir * (f.bx - f.m[0]) * K(), y = q.y - (f.h - f.m[1]) * K(); return [min(x - 150, x - 150 * b.dir - b.dir * 330), y - 130, max(x + 150, x - b.dir * 480), y + 130]; };
  // 低頭的時候，打得到的範圍往前伸到頭
  const low = b => b.st === 'rest' && b.t > .4 && /lbite|lclaw/.test(b.mv);
  function box(b) { if (!b.vis || sunk(b) > .4) return [0, 0, 0, 0]; const w = b.w / 2; let x0 = b.x - w, x1 = b.x + w; if (low(b)) { const e = b.x + b.dir * (b.mv === 'lbite' ? 640 : 480); x0 = min(x0, e); x1 = max(x1, e); } return [x0, 600 - b.h, x1, 600]; }
  function draw(b, al = 1) {
    if (!D) return; prep(); const q = at(b), i = pi(b), f = D.f[i], S = sunk(b), a = b.a, ph = b.phase || 1, up = b.fall ? max(0, 1 - b.fall * .9) : 1 - S * .35;
    ctx.save(); ctx.beginPath(); ctx.rect(-600, -500, 3200, 1108); ctx.clip(); ctx.globalAlpha = al;
    // 後面三圈身體
    const d = b.dir, X = b.d0 && b.hoop ? b.x0 : b.x; arch(X + d * 1010, 230, (330 + sin(a * .7) * 26) * up, 118, a * 70, 1, -d); arch(X + d * 560, 270, (450 + sin(a * .8 + 1) * 24) * up, 150, a * 84, 1, -d); arch(X - d * 300, 250, (400 + sin(a * .9 + 2) * 22) * up, 170, a * 96, 0, -d);
    if (b.hoop != null) arch(b.hoop, 250, 470, 170, a * 900, 0, b.d0 || 1);
    if (S < 1 && f) {
      const [mx, my] = [q.x + d * (f.bx - f.m[0]) * K(), q.y - (f.h - f.m[1]) * K()]; glow(q.x, q.y - 330, 420, '#1fd0ff', ph > 1 ? .3 : .18);
      if (b.ppi !== i) { b.ppi = i; b.ppt = a; } const e = max(0, 1 - (a - b.ppt) / .16) ** 2, br = sin(a * 1.7) * .009; ctx.save(); ctx.translate(q.x, q.y); ctx.rotate(sin(a * 1.1) * .012 * d); ctx.scale(-d * K() * (1 + .05 * e - br), K() * (1 - .04 * e + br)); if (b.flash > 0) ctx.filter = 'brightness(1.9)'; ctx.drawImage(IMG['lv_' + i], -f.bx, -f.h); ctx.restore();
      if (b.st === 'wind' && b.mv === 'lbeam') { const u = 1 - b.t / b.T; glow(mx, my, 120 + u * 240, '#8ff6ff', .5 + u * .5); for (let j = 0; j < 7; j++) { const v = (a * 1.8 + j / 7) % 1, r = (1 - v) * 260, z = j * 2.4 + a; ctx.fillStyle = '#c8fbff'; ctx.beginPath(); ctx.arc(mx + cos(z) * r, my + sin(z) * r, 3 + v * 4, 0, 7); ctx.fill(); } }
    }
    if (b.tl) for (const s of b.tl) if (s.t > .55 && s.t < 1.35) { const T = IMG.lv_tail, h = 560, w = T.width * h / T.height, u = s.t < .95 ? ease((s.t - .55) / .16) : 1 - ((s.t - .95) / .4) ** 2; ctx.drawImage(T, s.x - w * D.tx, 612 - h * u + 0, w, h); }
    ctx.restore();
    // 水花邊，蓋住身體接地的切口
    if (S < 1 && !b.fall) wash(q.x, 230); if (b.hoop != null) for (const s of [-1, 1]) wash(b.hoop + s * 250, 110); wash(X + d * 830, 100); wash(X + d * 290, 110);
    if (b.tl) for (const s of b.tl) if (s.t > 0 && s.t < .62) warn(s.x, 190); if (b.st === 'wind' && b.mv === 'lclaw') warn(b.x + d * 330, 340); if (b.st === 'wind' && b.mv === 'lbite') warn(b.x + d * 480, 420);
    if (b.mv === 'lbeam' && b.st === 'act' && b.T - b.t > .2) beam(b);
    const dt = 1 / 60; for (let j = foam.length; j--;) { const o = foam[j]; o.t -= dt; o.x += o.vx * dt; o.y += o.vy * dt; o.vy += 1500 * dt; if (o.t <= 0) { foam.splice(j, 1); continue; } ctx.globalAlpha = min(1, o.t * 2) * .85; ctx.fillStyle = '#d6f8ff'; ctx.beginPath(); ctx.arc(o.x, o.y, o.r, 0, 7); ctx.fill(); } ctx.globalAlpha = 1; if (foam.length > 260) foam.splice(0, foam.length - 260);
  }
  function wash(x, w) { ctx.save(); const t = G.t * 5; for (const [k, c] of [[1, '#2b7f9c'], [.7, '#bff2ff']]) { ctx.fillStyle = c; ctx.globalAlpha = .75; ctx.beginPath(); ctx.moveTo(x - w, 608); for (let i = 0; i <= 16; i++) { const u = i / 16; ctx.lineTo(x - w + u * w * 2, 606 - (sin(u * PI) * 20 + sin(u * 19 + t) * 5 * sin(u * PI)) * k); } ctx.lineTo(x + w, 610); ctx.fill(); } ctx.restore(); }
  function beam(b) {
    const [x, y] = mouth(b), g = gx(b), fade = clamp(b.t / .25, 0, 1) * clamp((b.T - b.t - .2) / .12, 0, 1), w = (1 + sin(b.a * 60) * .1) * fade; ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.lineCap = 'round';
    for (const [k, c] of [[92, '#0a5aa055'], [60, '#18b4e888'], [32, '#8ff4ffcc'], [13, '#ffffff']]) { ctx.strokeStyle = c; ctx.lineWidth = k * w; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(g, 604); ctx.stroke(); } ctx.restore(); glow(x, y, 200, '#9ff8ff', fade); glow(g, 590, 260, '#6fe8ff', fade);
  }
  function fall(b, t) { b.fall = t; b.a += 1 / 60; b.st = 'stagger'; b.vis = 1; ctx.save(); ctx.translate(0, max(0, t - .5) ** 2 * 420); draw(b, max(0, 1 - max(0, t - 1) / .7)); ctx.restore(); glow(b.x, 330, 520 * min(1, t), '#c8fbff', max(0, .9 - t * .5)); if (random() < .5) splash(b.x + (random() - .5) * 700, 6, 100); }
  return { START, act, box, low, draw, fall };
}
