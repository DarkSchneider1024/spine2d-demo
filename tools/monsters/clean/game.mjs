// 從 game.js 抽出騎士的 makeBoss / updBoss / drawBoss / legsOf，放進假環境執行
import fs from 'fs';
import { GAME, IMG, load } from './env.mjs';
const src = fs.readFileSync(GAME + '/game.js', 'utf8');
function grab(head) { const i = src.indexOf(head); if (i < 0) throw Error('找不到 ' + head); let j = src.indexOf('{', i), d = 0; for (let k = j; k < src.length; k++) { if (src[k] === '{') d++; else if (src[k] === '}') { d--; if (!d) return src.slice(i, k + 1); } } }
const line = head => { const i = src.indexOf(head); return src.slice(i, src.indexOf('\n', i)); };
const VQ = (src.match(/pose\.js(\?v=\d+)/) || [, ''])[1], U = f => `${GAME}/${f.replace('?v=86', VQ)}`;
const { hasPose, lordDraw, lordCut, loadPose, koDraw } = await import(U('pose.js?v=86'));
const { stride, solve, drawLeg, loadLegs, sideLegs } = await import(U('walk.js?v=86'));
const { cloth, limb, loadKin } = await import(U('kin.js?v=86'));
const META = JSON.parse(fs.readFileSync(GAME + '/art/meta.json', 'utf8'));
const V = '?v=1';
await loadPose(load, V); await loadLegs(load, V, IMG); await loadKin(load, V, IMG);
for (const k of ['k_cape', 'k_body', 'k_arm', 'k_top', 'k_leg_f', 'k_leg_b', 'knight']) await load(k, `art/${k}.webp`);
export const G = { t: 0, shots: [], fx: [], foes: [], shake: 0 }, P = { x: 900, y: 600, ground: true };
const stub = () => 0, Snd = { fx: stub, music: stub };
const code = [line('const makeBoss = '), grab('function updBoss(b, dt)'), line('const legsOf = '), (src.includes('function knightOld(b)') ? grab('function knightOld(b)').replace('function knightOld(b)', 'function drawBoss(b)') : grab('function drawBoss(b)'))].join('\n');   // 錄的是舊畫法
const names = { BULT: { step: () => 0 }, beasts: {}, P, G, lerp: (a, b, t) => a + (b - a) * t, clamp: (v, a, b) => Math.min(b, Math.max(a, v)), rnd: (a, b) => (a + b) / 2, hitBox: () => 0, plBox: () => [0, 0, 0, 0], hurt: () => 1, Snd, seq: stub, drop: stub, banner: stub, spawn: stub, GRAV: 2100, hasPose, lordDraw, lordCut, META, IMG, cloth, sideLegs, solve, stride, drawLeg, limb };
let CTX = null; const f = new Function(...Object.keys(names), 'ctxRef', `const ctx = new Proxy({}, { get(_, k) { const c = ctxRef(); const v = c[k]; return typeof v === 'function' ? v.bind(c) : v; }, set(_, k, v) { ctxRef()[k] = v; return true; } });\n${code}\nreturn { makeBoss, updBoss, drawBoss };`);
export const K = f(...Object.values(names), () => CTX);
export const setCtx = c => { CTX = c; };
export { IMG, META, koDraw, hasPose };
