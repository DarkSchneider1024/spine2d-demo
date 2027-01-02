// 在 node 裡建遊戲的 beasts（小怪、關主），FoeRig 改成記錄骨頭＋用 2D 三角形畫
import fs from 'fs'; import { GAME, IMG, load, recorder } from './env.mjs';
const src = fs.readFileSync(GAME + '/game.js', 'utf8'), VQ = (src.match(/pose\.js(\?v=\d+)/) || [, ''])[1], U = f => `${GAME}/${f}${VQ}`;
const FO = await import(U('foes.js')), KI = await import(U('kin.js')), PO = await import(U('pose.js')), WA = await import(U('walk.js'));
const V = '?v=1'; await FO.loadFoes(load, V); await KI.loadKin(load, V, IMG); await PO.loadPose(load, V); await WA.loadLegs(load, V, IMG);
const SG = JSON.parse(fs.readFileSync(GAME + '/art/stage/stage.json', 'utf8')); IMG.dm = SG.dm; for (const k of SG.img) await load(k, `art/stage/${k}.webp`);
export let REC = null; export const setRec = r => { REC = r; };
// FoeRig：render 記下附件、draw 記下矩陣並用三角形畫出來
const P0 = FO.FoeRig.prototype, oR = P0.render; P0.render = function (tint, bare, hd) { this._rb = [tint, bare, hd]; if (hd) this.att.head = hd; };
P0.draw = function (ctx, x, y, dir, k = 1) {
  const s = this.s * k, [tint, bare] = this._rb || [], id = Object.keys(FO.MON).find(n => FO.MON[n] === this.d);
  const m = ctx.getTransform(), B = [m.a, m.b, m.c, m.d, m.e, m.f], mul = (m, n) => [m[0]*n[0]+m[2]*n[1], m[1]*n[0]+m[3]*n[1], m[0]*n[2]+m[2]*n[3], m[1]*n[2]+m[3]*n[3], m[0]*n[4]+m[2]*n[5]+m[4], m[1]*n[4]+m[3]*n[5]+m[5]];
  const base = mul(mul(B, [1, 0, 0, 1, x, y]), [-dir * s, 0, 0, -s, 0, 0]);             // 骨架（y 朝上）→ 畫面
  const items = []; for (const sl of this.d.slots) { const an = this.att[sl.name], a = an && this.d.skin[sl.name][an]; if (!a || bare === 3 && sl.name.startsWith('arm_')) continue; const img = IMG[`m_${id}_${bare && an === 'arm_b' ? 'arm_b' + (bare === 2 ? 1 : 0) : an}`] || IMG[`m_${id}_${an}`]; if (!img) continue;
    const p = []; let uv, tri; if (a.type === 'mesh') { const v = a.vertices; for (let i = 0; i < v.length;) { const n = v[i++]; let X = 0, Y = 0; for (let j = 0; j < n; j++, i += 4) { const M = this.W[v[i]], w = v[i+3]; X += (M[0]*v[i+1]+M[2]*v[i+2]+M[4])*w; Y += (M[1]*v[i+1]+M[3]*v[i+2]+M[5])*w; } p.push(X, Y); } uv = a.uvs; tri = a.triangles; }
    else { const M = this.W[this.ix[sl.bone]], w = a.width/2, h = a.height/2; for (const [q, r] of [[-w, h], [w, h], [w, -h], [-w, -h]]) { const X = q+(a.x || 0), Y = r+(a.y || 0); p.push(M[0]*X+M[2]*Y+M[4], M[1]*X+M[3]*Y+M[5]); } uv = [0, 0, 1, 0, 1, 1, 0, 1]; tri = [0, 1, 2, 0, 2, 3]; }
    const sp = []; for (let i = 0; i < p.length; i += 2) sp.push(base[0]*p[i]+base[2]*p[i+1]+base[4], base[1]*p[i]+base[3]*p[i+1]+base[5]); items.push({ sl: sl.name, an, img: img === IMG[`m_${id}_${an}`] ? an : 'arm_b' + (bare === 2 ? 1 : 0), sp, uv, tri, I: img }); }
  if (REC) { REC.R.items.push({ rig: id, base, W: this.W.map(a => [...a]), att: items.map(o => [o.sl, o.img]), tint, a: ctx.globalAlpha }); ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); for (const o of items) REC.R.tri(o.I, o.sp, o.uv, o.tri); ctx.restore(); }
};
export const G = { t: 0, shots: [], fx: [], foes: [], parts: [], texts: [], shake: 0, P: { x: 0, y: 600, gy: 600, hp: 100, max: 100, vx: 0, ground: true, inv: 99 }, room: { id: 'w4', h: 720, S: [[0, 600, 4000, 100]] } };
let CTX; const ctx = new Proxy({}, { get(_, k) { const v = CTX[k]; return typeof v === 'function' ? v.bind(CTX) : v; }, set(_, k, v) { CTX[k] = v; return true; } });
export const setCtx = c => { CTX = c; };
const stub = () => 0, Snd = { fx: stub, music: stub };
const { createBeasts } = await import(U('beasts.js'));
export const B = createBeasts({ G, IMG, ctx, Snd, hurt: () => 1, floorAt: (x, y, d = 0) => (Math.abs(y - 600) <= Math.abs(d) + 8 ? 600 : null), solidAt: () => 0, plBox: () => [G.P.x - 20, 530, G.P.x + 20, 600], ember: stub, text: stub, drop: stub, spawn: (k, x, y) => B.make(k, x, y), glow: stub, sheet: stub, banner: stub });
G.beasts = B; export { IMG, FO, KI };
