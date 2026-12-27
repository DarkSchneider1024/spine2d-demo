// 展示頁的大王、血月惡魔與小怪：畫法直接用遊戲的程式（kin／beasts／foes），這裡只負責排演動作
import { loadKin, drawKin, limb, cloth } from './kin.js';
import { stride, solve, drawLeg } from './walk.js';
import { loadFoes, drawBat } from './foes.js';
import { createBeasts, KIND } from './beasts.js';
const IMG = {}, A = 'assets/boss/';
// 名字、身高（遊戲單位）、走路速度、招式 [代號, 名稱]
export const BOSS = {
  knight: ['惡魔騎士', 340, 90, [['slash', '大劍劈砍'], ['wave', '劍氣'], ['charge', '衝刺']]],
  king: ['骷髏王（騎馬）', 440, 130, [['cut', '揮劍'], ['charge', '騎馬衝鋒'], ['spikes', '召喚骨刺']]],
  king2: ['骨刺骷髏王', 520, 60, [['fist', '重拳砸地'], ['impale', '骨刺穿地'], ['cage', '骨刺牢籠']]],
  werewolf: ['狼人獵人首領', 330, 110, [['cut', '大斧劈砍'], ['claw', '利爪']]],
  dire: ['血月巨狼', 360, 170, [['gclaw', '巨爪'], ['swipe', '橫掃'], ['bite', '撕咬'], ['howl', '長嚎']]],
  elder: ['長老哥布林', 330, 60, [['staff', '法杖敲擊'], ['ring', '火焰環']]],
  troll: ['守橋巨魔王', 370, 80, [['smash', '石柱砸地'], ['swipe', '揮拳']]],
  colossus: ['熔岩巨魔', 520, 55, [['fist', '重拳砸地'], ['rake', '橫掃'], ['lava', '熔岩噴發']]],
};
export const DEMON = {
  demon1: ['第一型態　血月伯爵', 300, 90, [['blade', '血刃劈砍'], ['orbs', '血珠']]],
  demon2: ['第二型態　血翼魔', 330, 120, [['swoop', '俯衝'], ['claw', '利爪']]],
  demon3: ['最終型態　赤月真身', 560, 0, [['slam', '雙掌砸地'], ['sweep', '橫掃']]],
};
const N = { wolf: '狼人', wxb: '弩手狼人', whx: '飛斧狼人', wtk: '盾牌狼人', wcl: '利爪狼人', asn: '刺客狼人', bone: '骷髏兵', arch: '弓箭骷髏', axe: '巨斧骷髏', bsw: '劍士骷髏', bird: '骨頭鳥', horse: '骨頭馬', gob: '哥布林', gobb: '炸彈哥布林', gred: '紅帽哥布林', gmage: '法師哥布林', gxb: '弩手哥布林', grider: '哥布林狼騎', giant: '巨大哥布林', brute: '巨魔', tank: '重甲巨魔', soldier: '長槍騎士', bat: '蝙蝠', wraith: '怨靈' };
const HIT = { arch: '射箭', wxb: '射弩', gxb: '射弩', gmage: '火球', gobb: '丟炸彈', bird: '俯衝', bat: '俯衝', horse: '衝刺', grider: '衝刺', soldier: '長槍突刺', wraith: '施法' };
const AIR = /^(bird|bat|wraith)$/, X = { soldier: [216, 90], bat: [128, 90], wraith: [208, 60] };
export const MOB = Object.fromEntries(Object.entries(N).map(([k, n]) => [k, [n, X[k]?.[0] || Math.max(150, KIND[k].h * 1.3), X[k]?.[1] || Math.max(60, Math.min(170, KIND[k].spd)), [['hit', HIT[k] || '攻擊']]]]));
export const ALL = { ...BOSS, ...DEMON, ...MOB };
export const movesOf = k => [['idle', '待機'], ...(ALL[k][2] ? [['walk', AIR.test(k) || k === 'demon2' ? '飛行' : '走路']] : []), ...ALL[k][3], ['stagger', '受擊']];

const img = (n, src) => new Promise(r => { const i = new Image(); i.onload = () => { IMG[n] = i; r(); }; i.onerror = r; i.src = src; });
let K, W, BE, c, cv, kind = '', mv = 'idle', b, z = 1, ready;
const G = { P: { x: -1e9, y: 600 }, room: { id: '' }, foes: [], shots: [], fx: [], flags: {}, t: 0, shake: 0, cry() {} }, no = () => {};
function glow(x, y, r, col, a) { if (!(kind in DEMON)) return; c.save(); c.globalCompositeOperation = 'lighter'; c.globalAlpha = a; const g = c.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, col); g.addColorStop(1, '#0000'); c.fillStyle = g; c.fillRect(x - r, y - r, r * 2, r * 2); c.restore(); }
export function init(canvas) {
  return ready ||= (async () => {
    cv = canvas; c = cv.getContext('2d'); const load = (n, p) => img(n, A + p.replace(/^art\/(bone\/)?/, ''));
    [K, W] = await Promise.all(['knight.json', 'mob/mob.json'].map(async f => (await fetch(A + f)).json())); IMG.dm = W.dm;
    await Promise.all([loadKin(load, '', IMG), loadFoes(load, ''), ...['k_cape', 'k_top', 'k_leg_f', 'k_leg_b'].map(k => img(k, `${A}kt_${k}.webp`)), img('atk_gash', A + 'atk_gash.webp'), ...['s_top', 's_leg_far', 's_leg_near', 's_wind', 's_thrust', 'bat_fly', 'wraith', 'it_bomb', 'dm_arm1', 'dm_f1', 'dm_f2', 'dm_f3', 'dm_hand', 'dm_wl', 'dm_wr'].map(k => img(k, `${A}mob/${k}.webp`))]);
    BE = createBeasts({ G, IMG, ctx: c, Snd: { fx: no }, hurt: no, floorAt: () => 600, solidAt: () => false, plBox: () => [0, 0, 0, 0], ember: no, text: no, drop: no, spawn: no, glow, sheet: no, banner: no });
  })();
}
export const moveNow = () => mv;
export function choose(k) {
  kind = k; const f = DEMON[k] && +k[5], base = { kind: k, x: 0, y: 600, vx: 0, vy: 0, dir: -1, a: 0, st: 'idle', t: 9, T: 9, mv: '', flash: 0, phase: 1, wait: 0, arm: 0, tilt: 0, poise: 0, vis: 1 };
  if (f) Object.assign(b = BE.form(f), { x: 0, dir: -1, a: 0, st: 'idle', t: 9, T: 9, wait: 0 }); else if (KIND[k]) Object.assign(b = BE.make(k, 0, 600), { st: 'idle', t: 9, a: 0, ground: true }); else { b = base; if (k in MOB) Object.assign(b, { k, ground: true }); }
  start('idle'); z = 0;
}
const go = (st, t) => { b.st = st; b.t = b.T = t; if (st === 'wind') b.T0 = t; if (st === 'act') b.act0 = t; if (st === 'rest') b.rest = t; };
export function start(m) {
  mv = m; b.vx = 0; b.wait = 0; const mob = kind in MOB;
  if (m === 'idle' || m === 'walk') { b.mv = ''; go('idle', 9); b.vx = m === 'walk' ? -ALL[kind][2] : 0; } else if (m === 'stagger') go(mob ? 'stun' : 'stagger', mob ? .7 : 1.2); else { b.mv = m; go(kind === 'knight' ? m + '1' : 'wind', .7); }
}
let done = no; export const onDone = f => { done = f; };
export function tick(dt) {
  if (!b) return; const n = kind === 'knight', mob = kind in MOB, dash = /^(horse|grider)$/.test(kind);
  G.t += dt; b.a += dt; b.t -= dt; b.x += b.vx * dt; if (b.st === 'idle') b.t = 9;
  if (kind === 'demon2') { const u = 1 - b.t / b.T; b.y = 600 + (mv === 'swoop' ? b.st === 'wind' ? -110 * u : b.st === 'act' ? -110 + 150 * Math.sin(Math.min(1, u * 1.2) * Math.PI * .5) - 40 * u : 0 : mv === 'walk' ? -50 + 8 * Math.sin(b.a * 3) : 0); }
  if (AIR.test(kind)) b.y = (kind === 'bird' ? 545 : 470) + Math.sin(b.a * 2.4) * 10;
  if (b.t <= 0) {
    if (b.st === 'wind' || /1$/.test(b.st)) { go(n ? mv + '2' : 'act', mob ? dash ? .95 : kind === 'bird' ? .85 : kind === 'giant' ? .34 : /soldier|bat|wraith/.test(kind) ? .4 : .2 : /charge|howl|ring|lava|cage|swoop/.test(mv) ? .9 : .4); if (/charge/.test(mv) || dash) b.vx = -420; }
    else if (b.st === 'act' || /2$/.test(b.st)) { b.vx = 0; go('rest', .9); } else if (b.st === 'rest') start(mv); else { start('idle'); done('idle'); }
  }
  if (n) { const to = /^(slash|wave)1$/.test(b.st) ? 150 : /^(slash|wave)2$/.test(b.st) ? 8 : b.st === 'charge1' ? 60 : b.st === 'charge2' ? 78 : b.st === 'stagger' ? -30 : 4 + 3 * Math.sin(b.a * 1.8); b.arm += (to - b.arm) * (1 - Math.exp(-(/2$/.test(b.st) ? 20 : 7) * dt)); }
  if (kind === 'demon3') for (const [h, s] of [[b.L, -1], [b.Rr, 1]]) { const u = 1 - b.t / b.T, w = b.st === 'wind' ? u : 0, act = b.st === 'act' ? Math.min(1, u * 2.2) : b.st === 'rest' ? 1 : 0; let x = s * 390, y = 330 + 14 * Math.sin(b.a * 1.6 + s), r = .06 * Math.sin(b.a * 1.3 + s); if (mv === 'slam') { y -= 120 * w; r -= .3 * w; if (act) { y = 210 + 260 * act; x = s * 330; r = 0; } } if (mv === 'sweep') { x += s * 60 * w; if (act) { x = s * (450 - 330 * act); y = 440; r = -.5 * act; } } if (b.st === 'stagger') y += 60; const q = 1 - Math.exp(-14 * dt); h.x += (x - h.x) * q; h.y += (y - h.y) * q; h.r += (r - h.r) * q; }
}
function knight(c) {
  const M = K.m, w0 = K.w, s = 330 / M.knight[3], p = M.pivot, L = ['k_leg_b', 'k_leg_f'].map(k => ({ ...w0[k], img: IMG[k] })), w = stride(b, Math.abs(b.vx) > 25, w0.leg * s, 21, b.a), q = solve(L, w), m = M.k_cape, t = w0.k_top.box;
  c.save(); c.scale(s, s); c.translate(-p.foot[0], -p.foot[1]); cloth(c, IMG.k_cape, m[0], m[1], m[2], m[3], [[p.cape[0] - m[0], p.cape[1] - m[1], m[2] * .86, m[3] * .8, 900, 26, 1]], b);
  c.translate(0, q.dy); drawLeg(c, L[0], q.q[0]); drawLeg(c, L[1], q.q[1]); cloth(c, IMG.k_top, t[0], t[1], t[2], t[3], [[t[2] * .42, t[3] * .63, t[2] * .42, t[3], t[2] * .15, 8, 1.1, .3]], b);
  const up = /1$/.test(b.st), hit = /2$/.test(b.st); limb(c, b, 'n_arm', p.sh[0], p.sh[1], Math.max(-16, b.arm) * Math.PI / 180, up ? .32 : hit ? -.12 : .05 * Math.sin(b.a * 1.8 - .8), up ? .22 : hit ? -.15 : .04 * Math.sin(b.a * 1.8 - 1.5)); c.restore();
}
// 長槍騎士、蝙蝠、怨靈：和遊戲主程式同一套畫法
function plain(c) {
  const h = X[kind][0]; if (kind === 'bat') return void drawBat(c, IMG, h, b.a, b.st === 'act');
  if (kind === 'wraith') { const i = IMG.wraith, w = i.width * h / i.height, u = b.st === 'wind' ? 1 - b.t / b.T : b.st === 'act' ? 1 : 0; c.rotate(Math.sin(b.a * 1.3) * .05 + (b.st === 'stun' ? .25 : -.08 * u)); c.scale(1, 1 + Math.sin(b.a * 2) * .02); c.drawImage(i, -w / 2, -h / 2, w, h); return; }
  const lan = b.st === 'wind' && b.t < .4 || b.st === 'rest' && b.t > .4 && b.t < .6 ? ['s_wind', 440] : b.st === 'act' || b.st === 'rest' && b.t >= .6 ? ['s_thrust', 505] : 0; if (b.st === 'stun') c.rotate(.18);
  if (lan) { const i = IMG[lan[0]], s = h / 640; c.drawImage(i, -lan[1] * s, -532 * s, i.width * s, i.height * s); return; }
  const M = W.soldier, s = h / M.h, L = ['s_leg_far', 's_leg_near'].map(k => ({ ...M[k], img: IMG[k] })), w = stride(b, Math.abs(b.vx) > 8, M.leg * s, 19, b.a), { q, dy } = solve(L, w), t = M.s_top.box;
  c.scale(s, s * (1 + Math.sin(b.a * 2.4) * .008)); c.translate(-M.foot[0], -M.foot[1] + dy); drawLeg(c, L[0], q[0]); drawLeg(c, L[1], q[1]); c.translate(M.hip[0], M.hip[1]); c.rotate(w.k * Math.sin(w.ph * 2) * .018); c.translate(-M.hip[0], -M.hip[1]); c.drawImage(IMG.s_top, t[0], t[1], t[2], t[3]);
}
export function draw() {
  if (!b) return; const r = cv.getBoundingClientRect(), D = Math.min(2, devicePixelRatio || 1), w = Math.round(r.width * D), H = Math.round(r.height * D); if (!w || !H) return; if (cv.width !== w || cv.height !== H) { cv.width = w; cv.height = H; z = 0; }
  const h = ALL[kind][1], dm = kind in DEMON, wide = kind === 'demon3' ? 2 : dm ? 1.6 : 1.75, want = Math.min(H * .8 / (h * 1.25), w * .92 / (h * wide)); z = z ? z + (want - z) * .2 : want; if (Math.abs(want - z) < .001) z = want;
  const gy = H * .87, col = dm ? ['#2a1420', '#1c0c15', '#43202f'] : ['#f7efe8', '#eaddd2', '#dccdc2'];
  c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = col[0]; c.fillRect(0, 0, w, H); c.fillStyle = col[1]; c.fillRect(0, gy, w, H - gy);
  c.fillStyle = col[2]; const sp = 170 * z, off = (((-b.x * z) % sp) + sp) % sp; for (let x = off - sp; x < w + sp; x += sp) c.fillRect(x, gy, 3 * D, 12 * D);
  c.save(); c.translate(w * .52, gy); c.scale(z, z);
  if (!dm && (!KIND[kind] || AIR.test(kind))) { c.fillStyle = 'rgba(60,35,35,.16)'; c.beginPath(); c.ellipse(0, 4, h * (AIR.test(kind) ? .25 : .42), h * .035, 0, 0, 7); c.fill(); }
  if (kind === 'knight') knight(c); else if (kind in BOSS) drawKin(c, kind, b, 0, 0, b.dir); else if (X[kind]) { c.translate(0, b.y - 600); plain(c); }
  else { c.translate(-b.x, -600); dm ? BE.draw(b) : BE.drawFoe(b); }
  c.restore();
}
export const state = () => b;
