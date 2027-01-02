// 用遊戲自己的騎士程式跑每一個畫面狀態，記錄每 1/30 秒畫了什麼，並存「改之前」的畫面
import { K, G, P, setCtx } from './game.mjs'; import { recorder } from './env.mjs'; import fs from 'fs';
const OUT = process.argv[2] || 'rec'; fs.mkdirSync(OUT + '/png', { recursive: true });
const W = 1100, H = 760, X0 = 550, D = 1 / 60; const r = recorder(W, H); setCtx(r.ctx);
const nb = () => { G.t = 0; const b = K.makeBoss(); b.x = X0; b.y = 600; b.dir = -1; b.wait = 0; b.a = 0; b.t = 99; b.st = 'idle'; P.x = X0 - 150; return b; };
const step = (b, f) => { K.updBoss(b, D); G.t += D; f && f(b); r.R.on = false; r.clear(); K.drawBoss(b); r.R.on = true; };
function run(id, b, T, f, pre = 0, png = 1) { for (let i = 0; i < pre * 60; i++) step(b, f); const F = [];
  for (let i = 0; i <= Math.round(T * 60); i++) { if (i % 2 === 0) { r.clear(); K.drawBoss(b); F.push({ t: i * D, b: { x: b.x, y: b.y, tilt: b.tilt, arm: b.arm, a: b.a, st: b.st, pk: b.pk, pa: b.pa, ph: b.wk?.ph }, items: r.R.items }); if (png) fs.writeFileSync(`${OUT}/png/${id}_${String(i / 2).padStart(3, '0')}.png`, r.cv.toBuffer('image/png')); } step(b, f); }
  fs.writeFileSync(`${OUT}/${id}.json`, JSON.stringify(F)); console.log(id, F.length, 'frames', [...new Set(F.flatMap(f => f.items.map(o => o.n)))].join(' ')); return F; }
const hold = (st, extra) => b => { b.st = st; b.t = 99; b.vx = 0; b.x = X0; b.y = 600; P.x = X0 - 150; extra && extra(b); };
const LOOP = 4, XF = .6;            // 待機類：錄 LOOP+XF 秒，之後把尾巴疊回開頭做無縫循環
let b = nb(); run('idle', b, LOOP + XF, hold('idle'), 1.5);
b = nb(); run('rest', b, LOOP + XF, hold('rest'), 1.5);
b = nb(); run('stagger', b, LOOP + XF, hold('stagger'), 1.5);
// 走路：一直往左走，離開畫面前把位置和步伐一起挪回來
b = nb(); const wk = b => { P.x = b.x - 700; b.t = 99; if (b.x < 350) { const m = X0 - b.x; b.x += m; if (b.wk) b.wk.x += m; } };
for (let i = 0; i < 90; i++) step(b, wk); const ph0 = b.wk.ph; let n = 0; while (Math.abs(b.wk.ph - ph0) < Math.PI * 2) { step(b, wk); n++; } const TW = n / 60; console.log('walk cycle', TW, 's  vx', b.vx);
fs.writeFileSync(OUT + '/walk_meta.json', JSON.stringify({ T: TW, vx: Math.abs(b.vx) }));
run('walk', b, TW + XF, wk, 0);
// 換圖招式：直接把狀態設好停住，從換圖那一刻錄
const pose = (id, st, cn, T) => { const b = nb(); for (let i = 0; i < 90; i++) step(b, hold('idle')); b.cn = cn; run(id, b, T, hold(st, b => { b.cn = cn; })); };
pose('wind', 'slash1', 0, 1.2); pose('cut1', 'slash2', 0, .6); pose('cut2', 'slash2', 1, .6); pose('cut3', 'slash2', 2, .6);
