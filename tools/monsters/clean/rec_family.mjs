// 錄一整個家族（同一副骨架的小怪）每個狀態：node rec_family.mjs <輸出> <種類…>
import { B, G, setCtx, setRec } from './foe.mjs'; import { recorder } from './env.mjs'; import fs from 'fs';
const [,, OUT, ...KS] = process.argv; fs.mkdirSync(OUT + '/png', { recursive: true });
const W = 900, H = 760, X0 = 450, Y0 = 640, D = 1 / 60; const r = recorder(W, H); setCtx(r.ctx); setRec(r);
r.raw.ellipse = () => {};                                         // 影子是遊戲畫的，不錄
const upd = f => { f.t -= D; f.a += D; f.flash = 0; B.foe(f, D); G.t += D; };
const snap = f => ({ st: f.st, t: f.t, T0: f.T0, a0: f.act0, rest: f.rest, a: f.a, vx: f.vx, x: f.x, y: f.y });
function run(k, id, f, n, step, png = 0) { const F = []; for (let i = 0; i < n; i++) { r.clear(); B.drawFoe(f); F.push({ s: snap(f), items: r.R.items }); if (png && i % 2 === 0) fs.writeFileSync(`${OUT}/png/${k}_${id}_${String(i / 2).padStart(3, '0')}.png`, r.cv.toBuffer('image/png')); step(f); } return F; }
const nf = k => { G.foes.length = 0; G.shots.length = 0; const f = B.make(k, X0, Y0 - 40); f.y = 600; f.dir = -1; f.a = 0; f.t = 9; f.ground = true; f.vy = 0; return f; };
const out = {};
for (const k of KS) {
  const R = out[k] = {}; let f;
  // 待機：只讓時間走（錄 4.6 秒，之後疊成 4 秒循環）
  f = nf(k); G.P.x = X0 - 2000; R.idle = run(k, 'idle', f, 276, f => { f.a += D; }, 1);
  // 走路：往左走，位置固定在畫面中間
  f = nf(k); const sp = f.spd || 100; R.walk = run(k, 'walk', f, 240, f => { f.a += D; f.vx = -sp; f.x = X0; }, 1);
  // 出手：玩家站在面前 → 預備、出手、收招
  const atk = (id, far) => { f = nf(k); G.P.x = X0 - (far ? 330 : f.shoot ? 420 : (f.rch || 150) * .6); G.P.y = 600; G.P.ground = true; f.hunt = 1; f.t = 0; for (let i = 0; i < 3 && f.st !== 'wind'; i++) upd(f); if (far) { f.far = 1; } let s = 0, F = []; F = run(k, id, f, 420, f => { upd(f); if (f.st === 'idle') { f.t = 9; f.hunt = 0; G.P.x = X0 - 2000; s++; } f.x = X0; }, 1); R[id] = F.filter((q, i) => i < F.length && !(q.s.st === 'idle' && i > 60)); };
  atk('attack', 0); if (B.KIND[k].throws) atk('throw', 1);
  // 被打
  f = nf(k); f.st = 'stun'; f.t = .34; f.vx = 0; R.stun = run(k, 'stun', f, 24, f => { f.t -= D; f.a += D; f.x = X0; }, 1);
  console.log(k, Object.entries(R).map(([a, F]) => a + ':' + F.length + '[' + [...new Set(F.map(q => q.s.st))].join(',') + ']').join(' '));
}
fs.writeFileSync(OUT + '/family.json', JSON.stringify(out));
