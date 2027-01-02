// 在 node 裡跑遊戲的騎士程式：假的 DOM / WebGL（布料只抓網格），真的 2D 畫布（@napi-rs/canvas）
import { createCanvas, loadImage } from '/opt/node-tools/node_modules/@napi-rs/canvas/index.js';
import fs from 'fs';
export const GAME = process.env.GAME || '/home/user/repos/carrot-games/public/games/hong-plaza';
const NX = 26, NY = 30, SZ = 1024;
function makeGL(cv) {
  const S = {}; return new Proxy(S, { get(_, k) {
    if (k === 'bufferSubData') return (t, o, d) => { cv._pos = Float32Array.from(d); };
    if (k === 'bindTexture') return (t, x) => { cv._cur = x; };
    if (k === 'texImage2D') return (...a) => { if (cv._cur) cv._cur.img = a[5]; };
    if (k === 'createTexture') return () => ({});
    if (k === 'getContextAttributes') return () => ({});
    if (typeof k === 'string' && /^[A-Z_0-9]+$/.test(k)) return 1;
    return () => ({});
  } });
}
globalThis.window = globalThis;
globalThis.document = { createElement: t => { const cv = createCanvas(300, 150); const g = cv.getContext.bind(cv); return new Proxy(cv, { get(o, k) { if (k === 'getContext') return (t, a) => t === '2d' ? g('2d', a) : (o._gl ||= makeGL(o)); if (k === 'addEventListener') return () => {}; const v = o[k]; return typeof v === 'function' ? v.bind(o) : v; }, set(o, k, v) { o[k] = v; return true; } }); }, addEventListener() {} };
globalThis.fetch = async u => ({ json: async () => JSON.parse(fs.readFileSync(GAME + '/' + u.split('?')[0], 'utf8')) });
export const IMG = {}; const NAME = new Map();
export const load = async (k, u) => { try { const i = await loadImage(GAME + '/' + u.split('?')[0]); IMG[k] = i; NAME.set(i, k); } catch (e) { } };
export { createCanvas };
// 記錄用的畫布：每次 drawImage 記下圖名、矩陣（圖上 px → 畫面）、剪裁多邊形；布料記網格
export function recorder(W, H) {
  const cv = createCanvas(W, H), x = cv.getContext('2d'); const R = { on: true, items: [] }; let path = [], clip = null, stack = [];
  const T = () => { const m = x.getTransform(); return [m.a, m.b, m.c, m.d, m.e, m.f]; }, mul = (m, n) => [m[0]*n[0]+m[2]*n[1], m[1]*n[0]+m[3]*n[1], m[0]*n[2]+m[2]*n[3], m[1]*n[2]+m[3]*n[3], m[0]*n[4]+m[2]*n[5]+m[4], m[1]*n[4]+m[3]*n[5]+m[5]], pt = (m, a, b) => [m[0]*a+m[2]*b+m[4], m[1]*a+m[3]*b+m[5]];
  const inv = m => { const d = m[0]*m[3]-m[1]*m[2]; return [m[3]/d, -m[1]/d, -m[2]/d, m[0]/d, (m[2]*m[5]-m[3]*m[4])/d, (m[1]*m[4]-m[0]*m[5])/d]; };
  function tri(img, P, U, I) { // 貼圖三角形
    for (let k = 0; k < I.length; k += 3) { const [a, b, c] = [I[k], I[k+1], I[k+2]]; const x0 = P[a*2], y0 = P[a*2+1], x1 = P[b*2], y1 = P[b*2+1], x2 = P[c*2], y2 = P[c*2+1];
      const u0 = U[a*2]*img.width, v0 = U[a*2+1]*img.height, u1 = U[b*2]*img.width, v1 = U[b*2+1]*img.height, u2 = U[c*2]*img.width, v2 = U[c*2+1]*img.height;
      const d = (u1-u0)*(v2-v0)-(u2-u0)*(v1-v0); if (Math.abs(d) < 1e-9) continue; const A = ((x1-x0)*(v2-v0)-(x2-x0)*(v1-v0))/d, C = ((x2-x0)*(u1-u0)-(x1-x0)*(u2-u0))/d, B = ((y1-y0)*(v2-v0)-(y2-y0)*(v1-v0))/d, D2 = ((y2-y0)*(u1-u0)-(y1-y0)*(u2-u0))/d;
      x.save(); const cx = (x0+x1+x2)/3, cy = (y0+y1+y2)/3, gr = q => [q[0]+(q[0]-cx)*.02+Math.sign(q[0]-cx)*.35, q[1]+(q[1]-cy)*.02+Math.sign(q[1]-cy)*.35]; const p0 = gr([x0,y0]), p1 = gr([x1,y1]), p2 = gr([x2,y2]); x.beginPath(); x.moveTo(...p0); x.lineTo(...p1); x.lineTo(...p2); x.closePath(); x.clip(); x.transform(A, B, C, D2, x0-A*u0-C*v0, y0-B*u0-D2*v0); x.drawImage(img, 0, 0); x.restore(); }
  }
  R.tri = tri;
  const P0 = { drawImage: x.drawImage.bind(x), beginPath: x.beginPath.bind(x), moveTo: x.moveTo.bind(x), lineTo: x.lineTo.bind(x), rect: x.rect.bind(x), clip: x.clip.bind(x), save: x.save.bind(x), restore: x.restore.bind(x) };
  const ctx = new Proxy(x, { get(o, k) {
    if (k === 'beginPath') return () => { path = []; P0.beginPath(); };
    if (k === 'moveTo') return (a, b) => { path.push(pt(T(), a, b)); P0.moveTo(a, b); };
    if (k === 'lineTo') return (a, b) => { path.push(pt(T(), a, b)); P0.lineTo(a, b); };
    if (k === 'rect') return (a, b, w, h) => { const m = T(); path.push(pt(m, a, b), pt(m, a+w, b), pt(m, a+w, b+h), pt(m, a, b+h)); P0.rect(a, b, w, h); };
    if (k === 'clip') return () => { clip = path.slice(); P0.clip(); };
    if (k === 'save') return () => { stack.push(clip); P0.save(); };
    if (k === 'restore') return () => { clip = stack.pop() ?? null; P0.restore(); };
    if (k === 'drawImage') return (img, ...a) => {
      if (!img) return;
      if (img._gl) { // 布料
        const [, , W, H, dx, dy] = a, t = img._cur?.img, ps = img._pos; if (!t || !ps) return; const v = [], U = [], I = [];
        for (let j = 0, n = 0; j <= NY; j++) for (let i = 0; i <= NX; i++, n++) { v.push(dx + ps[n*2]*SZ, dy + ps[n*2+1]*SZ); U.push(i/NX, j/NY); }
        for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) { const q = j*(NX+1)+i, r = q+NX+1; I.push(q, q+1, r, q+1, r+1, r); }
        if (R.on) R.items.push({ n: NAME.get(t), M: T(), mesh: v, a: x.globalAlpha });
        x.save(); const M = T(); const vs = []; for (let i = 0; i < v.length; i += 2) vs.push(...pt(M, v[i], v[i+1])); x.setTransform(1, 0, 0, 1, 0, 0); tri(t, vs, U, I); x.restore(); return;
      }
      let s = null, X, Y, w, h; if (a.length === 8) { s = a.slice(0, 4); [X, Y, w, h] = a.slice(4); } else [X, Y, w = img.width, h = img.height] = a;
      const nw = s ? s[2] : img.width, nh = s ? s[3] : img.height, M = mul(T(), [w/nw, 0, 0, h/nh, X, Y]);
      if (R.on) { const o = { n: NAME.get(img) || '?', M, w: nw, h: nh, a: x.globalAlpha }; if (s) o.s = s; if (clip && clip.length > 2) { const q = inv(M); o.p = clip.map(p => pt(q, ...p)); } R.items.push(o); }
      P0.drawImage(img, ...a);
    };
    const v = o[k]; return typeof v === 'function' ? v.bind(o) : v; }, set(o, k, v) { o[k] = v; return true; } });
  return { cv, ctx, R, raw: x, clear() { x.save(); x.setTransform(1, 0, 0, 1, 0, 0); x.clearRect(0, 0, W, H); x.restore(); R.items = []; stack = []; clip = null; } };
}
