// 分件骨架（2D 畫布，不占繪圖環境）：骨頭馬、骨頭鳥、哥布林狼騎、巨大哥布林、長老哥布林、骷髏王兩型態；以及小怪的武器與頭盔
// 原圖一律臉朝左；旋轉正值＝順時針，往下垂的腿轉正值就是往前伸
import { cloth } from './cloth.js';
let SRC = {};
const B = {}, I = {}, cos = Math.cos, sin = Math.sin, PI = Math.PI, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), ease = u => u * u * (3 - 2 * u);
const GEAR = 'bow arrow axe greathelm xbow hatchet wshield claws sling pot hammer dagger tower mace wolfhelm redcap cleaver wizhat staff fireball club hornhelm spear magecape gbomb wa_whx wa_asn wa_gred wa_gmage wa_axe wa_bsw wa_arch wa_tank wt_gxb wt_wxb wt_arch'.split(' ');
export async function loadKin(load, V, IMG) {
  Object.assign(B, await (await fetch('assets/boss/bone.json' + V)).json()); const dark = ['h_fu_d', 'h_fl_d', 'h_bu_d', 'h_bl_d', 'b_wing_d', 'w_fl_d', 'w_hl_d', 'd_fl_d', 'd_hl_d'];
  await Promise.all([...[...Object.keys(B).filter(k => !k.endsWith('_d')), ...dark].map(k => load('kn_' + k, `art/bone/${k}.webp${V}`)), ...GEAR.map(k => load('gr_' + k, `art/gear/${k}.webp${V}`))]);
  SRC = IMG; for (const k in IMG) if (k.startsWith('kn_')) I[k.slice(3)] = IMG[k]; else if (k.startsWith('gr_')) I['g:' + k.slice(3)] = IMG[k];
}
export const gearImg = k => I['g:' + k];
// 會隨風飄的地方（圖上座標）：固定點、末端、半寬、擺幅、速度、慣性。披風是獨立圖層，腰布、鬍子、燈籠直接在身體圖上飄
const FLOW = {
  k_cape: [[354, 200, 690, 440, 900, 30, 1]], t_cape: [[285, 165, 385, 555, 900, 30, .85]], r_cape: [[190, 145, 200, 512, 900, 26, .9]], l_cape: [[190, 125, 195, 520, 900, 24, .95]], c_cape: [[400, 190, 520, 370, 900, 20, 1]],
  k_ride: [[385, 465, 430, 615, 95, 8, 1.15, .35]], t_body: [[275, 480, 300, 700, 170, 11, .9, .5]], r_body: [[120, 490, 130, 612, 120, 8, 1.1, .35], [18, 238, 20, 312, 15, 5, 1.3, .3], [228, 240, 228, 312, 16, 5, 1.2, .3]], l_body: [[250, 385, 252, 442, 45, 5, 1.2, .3]],
  c_body: [[228, 610, 236, 706, 55, 8, 1, .35], [58, 300, 56, 385, 20, 6, 1.1, .3], [135, 95, 140, 0, 60, 7, 2.6, .25]], e_body: [[178, 330, 176, 550, 42, 9, .9, .45], [300, 70, 368, 85, 40, 7, 1.2, .3], [230, 560, 232, 700, 260, 8, .9, .45]], g_body: [[112, 405, 116, 546, 140, 7, 1.1, .3]],
  d_body: [[330, 88, 440, 45, 26, 7, 1.5, .25]], d_tail: [[24, 24, 225, 195, 200, 17, 1.2, .5]], h_tail: [[14, 60, 120, 262, 200, 15, 1.1, .6]], w_tail: [[18, 18, 170, 150, 200, 11, 1.4, .4]], e_fire: 0,
};
let cur = { a: 0 };
const dr = (c, n, im = n) => { const o = B[n], f = FLOW[n]; f ? cloth(c, I[im] || I[n], 0, 0, o.w, o.h, f, cur) : c.drawImage(I[im] || I[n], 0, 0, o.w, o.h); };
const cape = (c, n) => { const o = B[n], f = FLOW[n]; if (o && I[n]) cloth(c, I[n], o.o[0], o.o[1], o.w, o.h, f.map(r => [r[0] - o.o[0], r[1] - o.o[1], r[2] - o.o[0], r[3] - o.o[1], ...r.slice(4)]), cur); };
export { cloth }; export const limb = (c, b, ...a) => arm(c, b, ...a);
const rv = (x, y, a) => [x * cos(a) - y * sin(a), x * sin(a) + y * cos(a)];
// 把一個部件的關節放到目前座標的 (x,y)，轉 r；fn 裡的座標就是這個部件的圖上座標
function J(c, n, x, y, r = 0, fn, piv = 'p', im = n) { const i = I[im] || I[n], p = B[n][piv]; c.save(); c.translate(x, y); if (r) c.rotate(r); c.translate(-p[0], -p[1]); if (i) dr(c, n, im); fn && fn(); c.restore(); }

// 大王的手臂：上臂 → 手肘 → 前臂 → 手腕 → 手掌。肩膀先動，前臂和手掌慢半拍跟上；el、wr＝出招時額外的彎曲
function arm(c, b, k, x, y, r, el = 0, wr = 0, fx) {
  const m = B[k], S = b.arm3 ||= {}, q = S[k] ||= { a: b.a, s: r, t: r, e: el, w: wr }, dt = clamp(b.a - q.a, 0, .05), f = v => 1 - Math.exp(-v * dt); q.a = b.a; q.s += (r - q.s) * f(13); q.t += (q.s - q.t) * f(11); q.e += (el - q.e) * f(16); q.w += (wr - q.w) * f(13);
  const E = m.e, W = m.wr, e = q.e + clamp((q.s - r) * .55, -.55, .55), w = q.w + clamp((q.t - q.s) * .7, -.5, .5), P = n => { const o = B[k + n], i = I[k + n]; i && c.drawImage(i, o.o[0], o.o[1], o.w, o.h); }, at = (p, a, fn) => { c.save(); c.translate(p[0], p[1]); c.rotate(a); c.translate(-p[0], -p[1]); fn(); c.restore(); };
  c.save(); c.translate(x, y); c.rotate(r); c.translate(-m.p[0], -m.p[1]); const hand = () => at(W, w, () => { P('_h'); fx && fx(); });
  if (m.m === 'robe') { P('_f'); hand(); } else if (m.m === 'bone') { at(E, e, hand); P('_u'); at(E, e, () => P('_f')); } else if (m.m === 'sword') { P('_u'); at(E, e, () => { P('_f'); hand(); }); } else { at(E, e, () => P('_f')); P('_u'); at(E, e, () => { P('_g'); hand(); }); } c.restore();
}

// ───── 四足 ─────
const Q = { h: { body: 'h_body', head: 'h_head', tail: 'h_tail', F: ['h_fu', 'h_fl'], H: ['h_bu', 'h_bl'], A: .5, bend: .95 }, w: { body: 'w_body', head: 'w_head', tail: 'w_tail', F: ['w_fl'], H: ['w_hl'], A: .52, bend: .5 }, d: { body: 'd_body', head: 'd_head', tail: 'd_tail', F: ['d_fl'], H: ['d_hl'], A: .52, bend: .5 } };
const OFF = [[0, .45], [.1, .55]];                                            // [遠, 近] 的 [後腿, 前腿] 相位
const legLen = L => { let s = 0; L.forEach((n, i) => { const b = B[n], e = i === L.length - 1 ? b.hoof : b.k; s += Math.hypot(e[0] - b.p[0], e[1] - b.p[1]); }); return s; };
function gait(u, A, bend, d) { u = (u % 1 + 1) % 1; if (u < d) return [A * (1 - 2 * u / d), 0]; const s = (u - d) / (1 - d); return [-A + 2 * A * ease(s), -bend * sin(PI * s)]; }
// o：k 種類、K 縮放、ph 相位、run 0～1 步幅、pitch 身體仰角（正＝前身抬起）、head、tail、air 騰空收腿、rider(c)
function quad(c, o) {
  const q = Q[o.k], b = B[q.body], A = q.A * (o.run ?? 1), d = o.run > .9 ? .42 : .6, cx = (b.sh[0] + b.hip[0]) / 2, cy = (b.sh[1] + b.hip[1]) / 2, P = o.pitch || 0, L = []; let low = -1e9;
  for (const far of [1, 0]) for (const fr of [0, 1]) { const N = fr ? q.F : q.H, j = fr ? b.sh : b.hip; let [t, k] = gait((o.ph || 0) + OFF[1 - far][fr], A, q.bend, d); if (o.air) { const z = o.air; t = t * (1 - z) + (fr ? .85 : -.6) * z; k = k * (1 - z) + (fr ? -1.15 : -.35) * z; }
    if (!o.run && !o.air) { t = (far ? .07 : -.03) * (fr ? 1 : -1); k = 0; }
    const x = j[0] - cx + (far ? 15 : 0), y = j[1] - cy - (far ? 7 : 0), at = rv(x, y, P); let e = at, a = P * .25 + t; N.forEach((n, i) => { const m = B[n], f = i === N.length - 1 ? m.hoof : m.k; if (i) a += k; const v = rv(f[0] - m.p[0], f[1] - m.p[1], a); e = [e[0] + v[0], e[1] + v[1]]; });
    const up = N.length === 1 ? k * 34 : 0; low = Math.max(low, e[1] + up); L.push({ N, x: at[0], y: at[1] + up, t: P * .25 + t, k, far, fr }); }
  c.save(); c.scale(o.K, o.K); c.translate(0, -low + (o.bob || 0)); const leg = l => J(c, l.N[0], l.x, l.y, l.t, l.N[1] && (() => { const m = B[l.N[0]]; J(c, l.N[1], m.k[0], m.k[1], l.k, 0, 'p', l.N[1] + (l.far ? '_d' : '')); }), 'p', l.N[0] + (l.far ? '_d' : ''));
  L.filter(l => l.far).forEach(leg); c.save(); c.rotate(P); c.translate(-cx, -cy); J(c, q.tail, b.tail[0], b.tail[1], o.tail || 0); c.restore();
  if (q.N) 0; const all = L.filter(l => !l.far), big = o.claw && all.find(l => l.fr), near = all.filter(l => l !== big); if (o.k === 'h') near.forEach(leg);
  c.save(); c.rotate(P); c.translate(-cx, -cy); if (o.k === 'h') J(c, q.head, b.neck[0], b.neck[1], o.head || 0); dr(c, q.body); c.restore(); if (o.k !== 'h') near.forEach(leg);
  c.save(); c.rotate(P); c.translate(-cx, -cy); if (o.k !== 'h') J(c, o.headN || q.head, b.neck[0], b.neck[1], o.head || 0, o.headFx); if (o.rider) { c.translate(b.seat[0], b.seat[1]); o.rider(c); } c.restore();
  if (big) { c.save(); c.translate(big.x, big.y); c.rotate(o.claw.r); c.scale(o.claw.s, o.claw.s); J(c, 'd_claw', 0, 0); c.restore(); } c.restore();
}
// 依實際移動距離推進腳步，腳不會在地上滑
function walk(o, k, K, run) { const q = Q[k], d = run > .9 ? .42 : .6, st = 2 * sin(q.A * run) * legLen(q.F) * K / d, dx = Math.abs(o.x - (o.qx ?? o.x)); o.qx = o.x; if (dx < 90) o.ph = (o.ph || 0) + dx / st; return o.ph || 0; }
const fxm = (c, o) => { if (o.flash > 0) c.filter = 'brightness(1.9)'; else if (o.ph3) c.filter = o.ph3; };

const BL = o => o.st === 'wind' ? 1 - clamp(o.t / (o.T0 || o.wind || o.T || .5), 0, 1) : 0;
export const KIN = {
  // 骨頭馬：平常小跑，出手前刨地仰頭，衝刺時全速奔跑
  horse(c, f) { const mv = Math.abs(f.vx) > 12, run = f.st === 'act' ? 1 : mv ? .55 : 0, w = BL(f), ph = walk(f, 'h', .45, run || 1); quad(c, { k: 'h', K: .45, run, ph, pitch: f.st === 'wind' ? .3 * sin(w * PI * .9) : f.st === 'act' ? .05 * sin(ph * PI * 2) : 0, air: f.st === 'wind' ? .55 * sin(w * PI * .9) : 0, head: f.st === 'stun' ? .3 : f.st === 'act' ? -.22 + .06 * sin(ph * PI * 2) : .05 * sin(f.a * 2), tail: f.st === 'act' ? -.75 + .12 * sin(f.a * 14) : .1 * sin(f.a * 2.2) }); },
  grider(c, f) { const mv = Math.abs(f.vx) > 12, run = f.st === 'act' ? 1 : mv ? .6 : 0, w = BL(f), ph = walk(f, 'w', .43, run || 1), air = f.ground === false ? .8 : 0; quad(c, { k: 'w', K: .43, run, ph, air, pitch: f.st === 'wind' ? -.1 * w : air ? .16 : f.st === 'act' ? .07 * sin(ph * PI * 2) : 0, bob: f.st === 'wind' ? 14 * w : 0, head: f.st === 'wind' ? .18 * w : f.st === 'act' ? -.12 : .05 * sin(f.a * 2.3), tail: f.st === 'act' ? -.5 + .12 * sin(f.a * 12) : .16 * sin(f.a * 3), rider: g => J(g, 'w_gob', 8, 6, f.st === 'act' ? -.16 : f.st === 'wind' ? .14 * w : .03 * sin(f.a * 2)) }); },
  // 骨頭鳥：翅膀從肩膀拍，身體跟著反向浮沉；俯衝時收翅
  bird(c, f) { const dive = f.st === 'act', K = .42, u = f.a * (f.st === 'wind' ? 15 : 8.5), fl = dive ? .1 + .05 * sin(f.a * 20) : .55 + .75 * sin(u), b = B.b_body; c.scale(K, K); c.rotate(dive ? -.5 : f.st === 'stun' ? .4 : .08 * sin(f.a * 2)); c.translate(-b.wn[0], -b.wn[1] - 60 + (dive ? 0 : 12 * cos(u))); J(c, 'b_wing', b.w2[0], b.w2[1], fl - .2, 0, 'p', 'b_wing_d'); c.drawImage(I.b_body, 0, 0, b.w, b.h); J(c, 'b_wing', b.wn[0], b.wn[1], fl); },
  // 巨大哥布林：兩腿交替走，棍子舉過頭再砸下來
  giant(c, f) { const K = .35, b = B.g_body, w = BL(f), mv = Math.abs(f.vx) > 8 && f.st !== 'act', L = 340 * K, A = .3, dx = Math.abs(f.x - (f.qx ?? f.x)); f.qx = f.x; if (dx < 60) f.ph = (f.ph || 0) + dx / (4 * sin(A) * L); const s = mv ? sin((f.ph || 0) * PI * 2) * A : 0, sw = f.st === 'act' ? 1 - f.t / f.act0 : 0; let club = .06 * sin(f.a * 2) + s * .5; if (f.st === 'wind') club = 1.15 * ease(Math.min(1, w * 1.5)); if (f.st === 'act') club = 1.15 - 2.2 * Math.min(1, sw * 2.2); if (f.st === 'rest') club = -1.05 * clamp(f.t / f.rest, 0, 1);
    const lean = f.st === 'wind' ? .1 * w : f.st === 'act' ? -.12 : f.st === 'stun' ? .1 : 0, hy = Math.max(...[['g_ll', b.hl, s], ['g_lr', b.hr, -s]].map(([n, h, a]) => h[1] + rv(B[n].hoof[0] - B[n].p[0], B[n].hoof[1] - B[n].p[1], a)[1])), mid = (b.hl[0] + b.hr[0]) / 2;
    c.scale(K, K); c.translate(-mid, -hy); J(c, 'g_lr', b.hr[0], b.hr[1], -s); J(c, 'g_ll', b.hl[0], b.hl[1], s); c.translate(mid, b.hl[1]); c.rotate(lean); c.translate(-mid, -b.hl[1] + 4 * sin(f.a * 2.4)); J(c, 'g_al', b.sl[0], b.sl[1], club); dr(c, 'g_body'); J(c, 'g_ar', b.sr[0], b.sr[1], f.st === 'act' ? .5 : -s * .8 + .05 * sin(f.a * 2)); },
  // 狼人第一型態：獵人首領（大斧）；巨魔第一型態：守橋巨魔王（橋墩石柱）
  werewolf(c, b) { biped(c, b, 'l', .37 * (b.grow1 ?? 1)); }, troll(c, b) { biped(c, b, 'r', .41); },
  // 狼人第二型態：四腳的血月巨狼。平常齜牙垂涎，出招時嘴裂到眼後；巨爪＝人立起來、前爪變大再砸下
  dire(c, b) { const K = .62 * (b.grow ?? 1), up = b.y < 598, wind = b.st === 'wind', act = b.st === 'act', fast = act && /charge|rush/.test(b.mv), run = fast ? 1 : Math.abs(b.vx) > 12 ? .65 : 0, ph = walk(b, 'd', .62, run || 1), w = BL(b), low = /pounce|charge/.test(b.mv), bite = b.mv === 'bite', gc = b.mv === 'gclaw', sp = b.mv === 'swipe', howl = /howl|pack|wave|phantom/.test(b.mv) && (wind || act), sw = act ? 1 - b.t / (b.T || 1) : 0; let pitch = 0, head = .05 * sin(b.a * 2), bob = 0, claw = 0;
    if (wind) { if (low) { pitch = -.08 * w; bob = 34 * w; head = .16 * w; } else if (bite) head = .5 * ease(w); else if (sp) pitch = .24 * ease(w); else if (gc) { const e = ease(Math.min(1, w * 1.35)); pitch = .5 * e; head = .12 * e + .03 * sin(b.a * 34) * e; claw = { r: 2.2 * e, s: 1 + .6 * e }; } }
    if (howl) { pitch = .1; head = wind ? .55 * ease(w) : .55 + .04 * sin(b.a * 30); } if (act && bite) head = .5 - .85 * Math.min(1, sw * 2); if (act && sp) pitch = .24 - .34 * Math.min(1, sw * 2);
    if (act && gc) { const e = ease(Math.min(1, sw * 2.8)); pitch = .5 - .56 * e; head = .12 - .3 * e; bob = 20 * e; claw = { r: 2.2 - 1.55 * e, s: 1.6 }; } if (b.st === 'rest' && gc) { const e = ease(clamp(b.t / b.T * 1.6 - .6, 0, 1)); pitch = -.06 * e; bob = 20 * e; claw = { r: .65 * e, s: 1 + .6 * e }; }
    if (sp && (wind || act)) claw = { r: wind ? 1.7 * ease(w) : 1.7 - 2 * Math.min(1, sw * 2), s: wind ? 1 + .3 * w : 1.3 }; if (up) { pitch = clamp(-b.vy * .0004, -.32, .32); if (act && b.mv === 'pounce') claw = { r: 1.25 + .25 * sin(b.a * 9), s: 1.3 }; } if (b.st === 'stagger') { head = -.35; bob = 40; }
    const mad = wind || act || b.st === 'rage' || (b.wait > 0);
    quad(c, { k: 'd', K, run: up ? 0 : run, ph, air: up ? 1 : 0, claw, pitch: pitch + (fast ? .06 * sin(ph * PI * 2) : 0), bob, headN: b.st === 'stagger' ? 'd_head' : mad ? 'd_head2' : 'd_head1', head, headFx: () => drool(c, b, mad), tail: fast || up ? -.55 + .1 * sin(b.a * 13) : .18 * sin(b.a * 2.4) });
    if (act && gc) gash(c, sw, 470, -330, -215); if (act && sp) gash(c, sw, 330, -270, -170); },
  // 巨魔第二型態：和斷橋、熔岩融合的巨體
  colossus(c, b) { titan(c, b, 'c', .54, .78, 'c_body', [10, 0], [402.5, 257.5]); },
  // 長老哥布林：盤腿飄浮，左手法杖、右手火焰
  elder(c, b) { const K = .37, m = B.e_body, cast = !/staff/.test(b.mv || ''), w = BL(b), sw = b.st === 'act' ? 1 - b.t / (b.T || 1) : 0; let s = .04 * sin(b.a * 1.7), h = .06 * sin(b.a * 1.4); if (b.st === 'wind') { s = cast ? .28 * w : .8 * ease(w); h = cast ? -.55 * w : 0; } if (b.st === 'act') { s = cast ? .28 : .8 - .65 * Math.min(1, sw * 2); h = cast ? -.55 + .1 * sin(b.a * 20) : .2; } if (b.st === 'stagger') { s = -.4; h = .7; }
    c.translate(0, -30 + 7 * sin(b.a * 2)); c.rotate(b.st === 'stagger' ? .2 : clamp(b.vx * b.dir, -400, 400) * -.0003); c.scale(K, K); c.translate(-m.c[0], -m.h + 14); arm(c, b, 'e_al', m.sl[0], m.sl[1], s, 0, b.st === 'wind' ? (cast ? .1 : .4) * w : b.st === 'act' ? (cast ? .1 : .4 - 1.5 * Math.min(1, sw * 2)) : .04 * sin(b.a * 1.7 - 1)); dr(c, 'e_body'); arm(c, b, 'e_ar', m.sr[0], m.sr[1], h, 0, b.st === 'wind' && cast ? -.3 * w : b.st === 'stagger' ? .5 : .07 * sin(b.a * 1.4 - 1), b.st === 'stagger' ? 0 : () => { const e = B.e_ar.palm, z = 1 + .12 * sin(b.a * 17) + (b.st === 'wind' ? w * .9 : 0); c.save(); c.translate(e[0], e[1] - 12); c.rotate(-h); c.scale(z * (1 + .06 * sin(b.a * 23)), z); J(c, 'e_fire', 0, 0, 0); c.restore(); }); },
  // 骷髏王　第一型態：騎著骨頭馬，近側手揮大劍（手臂從肩甲底下伸出來）
  king(c, b) { const K = .56, run = b.st === 'act' && /charge|leap/.test(b.mv) ? 1 : Math.abs(b.vx) > 12 ? .6 : 0, ph = walk(b, 'h', K, run || 1), w = BL(b), sw = b.st === 'act' ? 1 - b.t / (b.T || 1) : 0, up = b.y < 598, rear = /leap|bones|pack|skulls/.test(b.mv) && b.st === 'wind' ? sin(Math.min(1, w * 1.3) * PI * .55) : 0; let ar = .05 * sin(b.a * 2) - .1; if (b.st === 'wind') ar = .75 * ease(w); if (b.st === 'act') ar = b.mv === 'cut' ? .75 - .45 * Math.min(1, sw * 1.7) : b.mv === 'charge' ? .35 : .75; if (b.st === 'rest') ar = -.1 + .4 * clamp(b.t / b.T, 0, 1); if (b.st === 'stagger') ar = -1.3;
    quad(c, { k: 'h', K, run: up ? 0 : run, ph, air: up ? 1 : rear * .75, pitch: up ? clamp(-b.vy * .0004, -.3, .35) : rear * .42 + (run > .9 ? .05 * sin(ph * PI * 2) : 0), head: b.st === 'stagger' ? .35 : run > .9 ? -.2 : .05 * sin(b.a * 1.8), tail: run > .9 ? -.75 + .1 * sin(b.a * 13) : .1 * sin(b.a * 2), rider: g => { g.rotate((run > .9 ? -.08 : 0) - rear * .2 + (b.st === 'stagger' ? .2 : 0) + .012 * sin(b.a * 2)); g.scale(.64, .64); const r = B.k_ride; g.translate(-r.seat[0] - 10, -r.seat[1] + 40); cape(g, 'k_cape'); dr(g, 'k_ride'); arm(g, b, 'k_arm', 412, 232, ar, b.st === 'wind' ? .5 * w : b.st === 'act' && b.mv === 'cut' ? .5 - 1.75 * Math.min(1, sw * 1.7) : b.st === 'act' && b.mv === 'charge' ? -.75 : b.st === 'rest' && b.mv === 'cut' ? -1.25 * clamp(b.t / b.T, 0, 1) : b.st === 'stagger' ? -.4 : .05 * sin(b.a * 2 - .8), b.st === 'wind' ? .3 * w : b.st === 'act' && b.mv === 'cut' ? .3 - .85 * Math.min(1, sw * 1.7) : b.st === 'act' && b.mv === 'charge' ? -.5 : b.st === 'rest' && b.mv === 'cut' ? -.55 * clamp(b.t / b.T, 0, 1) : 0); pad(g, 'k_ride', [[384, 214], [430, 172], [476, 158], [560, 180], [560, 330], [500, 352], [402, 338]]); } }); },
  // 骷髏王　第二型態：骨刺巨體，兩隻大手撐地
  king2(c, b) { titan(c, b, 't', .5, .72, 't_body', [18, 10], [330, 250], [[222, 128], [300, 70], [372, 56], [452, 170], [456, 262], [380, 306], [300, 286], [226, 306]]); },
};
// 巨體：兩腿交替走、上身以腰為軸彎下去；q＝腿的比例
const HIP = { c: [[141, 571], [360, 583], [69, 955], [474, 996]], t: [[251, 523], [348, 523], [57, 1117], [639, 1142]] };
function titan(c, b, p, K, q, body, dl, R, cover) {
  K *= b.grow ?? 1; const m = B[body], [hl, hr, fl, fr] = HIP[p], w = BL(b), sw = b.st === 'act' ? 1 - b.t / (b.T || 1) : 0, slam = b.mv === 'fist', wide = b.mv === 'rake', idle = sin(b.a * 1.5), mv = Math.abs(b.vx) > 12 && b.st === 'idle', A = .2, L = Math.hypot(fr[0] - hr[0], fr[1] - hr[1]) * q * K, dx = Math.abs(b.x - (b.qx ?? b.x)); b.qx = b.x; if (dx < 60) b.ph = (b.ph || 0) + dx / (4 * sin(A) * L);
  const st = mv ? sin((b.ph || 0) * PI * 2) : 0; let l = .05 * idle + st * .16, r = -.05 * idle - st * .16, le = .06 * sin(b.a * 1.5 - .7), re = -.06 * sin(b.a * 1.5 - .7), lw = 0, rw = 0, lean = mv ? -.05 + .025 * Math.abs(st) : .012 * idle, dip = .01 * idle;
  if (b.st === 'wind') { const e = ease(Math.min(1, w * 1.25)); if (slam) { l = 2.35 * e; le = .75 * e; lw = .35 * e; r = -.3 * e; re = .25 * e; lean = .16 * e; } else if (wide) { l = -.85 * e; le = .5 * e; lw = -.3 * e; r = -.25 * e; lean = .14 * e; dip = .06 * e; } else { l = 1.15 * e; le = .8 * e; lw = .3 * e; r = -1.15 * e; re = -.7 * e; rw = -.3 * e; lean = .08 * e; } }
  if (b.st === 'act') { const e = ease(Math.min(1, sw * 2.8)); if (slam) { l = 2.35 - 1.5 * e; le = .75 - .75 * e; lw = .35 - .5 * e; r = -.3; re = .25; lean = .16 - .82 * e; dip = .15 * e; } else if (wide) { l = -.85 + 2.15 * e; le = .5 - .5 * e; lw = -.3 + .5 * e; r = .1; lean = .14 - .7 * e; dip = .06 + .1 * e; } else { l = 1.15 - 1.05 * e; le = .8 - .7 * e; r = -1.15 + 1.05 * e; re = -.7 + .6 * e; lean = .08 - .2 * e; dip = .05 * e; } }
  if (b.st === 'rest' && (slam || wide)) { const e = ease(clamp(b.t / b.T * 1.6 - .3, 0, 1)); l = (slam ? .85 : 1.3) * e; lw = (slam ? -.15 : .2) * e; lean = (slam ? -.66 : -.56) * e; dip = .15 * e; } if (b.st === 'stagger') { l = .5; le = .35; lw = .3; r = .4; re = .35; rw = .3; lean = -.24 + .02 * sin(b.a * 6); dip = .1; } if (b.st === 'rage' || b.wait > 0) { l = .75; le = .9; r = -.75; re = -.9; lean = .06 + .02 * sin(b.a * 24); }
  const Q = q * (1 - dip), la = st * A, foot = (h, f, a) => h[1] + rv((f[0] - h[0]) * q, (f[1] - h[1]) * Q, a)[1], hy = Math.max(foot(hl, fl, la), foot(hr, fr, -la)), mx = (hl[0] + hr[0]) / 2, my = hl[1], leg = (n, h, a) => { c.save(); c.translate(h[0], h[1]); c.rotate(a); c.scale(q, Q); c.translate(-h[0], -h[1]); const o = B[n]; c.drawImage(I[n], o.o[0], o.o[1], o.w, o.h); c.restore(); };
  const top = () => { c.translate(mx, my); c.rotate(lean); c.translate(-mx, -my + 3 * sin(b.a * 2)); };
  c.scale(K, K); c.translate(-mx, -hy); c.save(); top(); cape(c, p + '_cape'); arm(c, b, p + '_al', m.l[0] + dl[0], m.l[1] + dl[1], l, le, lw); c.restore(); leg(p + '_ll', hl, la); leg(p + '_lr', hr, -la); top(); dr(c, body); arm(c, b, p + '_ar', R[0], R[1], r, re, rw); if (cover) pad(c, body, cover);
}
// 兩腳站立的關主：腳步照移動距離走；遠側手拿武器，近側手是爪子／拳頭
function biped(c, b, p, K) {
  const m = B[p + '_body'], w = BL(b), up = b.y < 598, act = b.st === 'act', wep = /cut|smash|axes|howl|pack|quarry|leap/.test(b.mv), dash = act && /rush|bull/.test(b.mv), mv = Math.abs(b.vx) > 12 && (b.st === 'idle' || dash), A = dash ? .55 : .32, L = Math.hypot(B[p + '_ll'].hoof[0] - B[p + '_ll'].p[0], B[p + '_ll'].hoof[1] - B[p + '_ll'].p[1]) * K, dx = Math.abs(b.x - (b.qx ?? b.x)); b.qx = b.x; if (dx < 90) b.ph = (b.ph || 0) + dx / (4 * sin(A) * L);
  const s = up ? 0 : mv ? sin((b.ph || 0) * PI * 2) * A : 0, sw = act ? 1 - b.t / (b.T || 1) : 0; let far = .05 * sin(b.a * 1.9) + s * .35, near = -.05 * sin(b.a * 1.7) - s * .8, lean = mv ? dash ? -.24 : -.04 : 0, fe = .05 * sin(b.a * 1.9 - .8), ne = .1 + .06 * sin(b.a * 1.7 - .8), fw = 0, nw = 0;
  if (b.st === 'wind') { const e = ease(Math.min(1, w * 1.2)); if (wep) { far = 1.15 * e; near = -.35 * e; } else { near = -.95 * e; far = .3 * e; } lean = .13 * e; }
  if (act && !dash) { const e = Math.min(1, sw * 2.4); if (wep && !up) { far = 1.15 - .85 * e; near = .3; } else if (!up) { near = -.95 + 2.3 * e; far = -.25 * e; } else { far = 1.15; near = -.9; } lean = up ? -.12 : .13 - .3 * e; }
  if (b.st === 'rest') { const e = clamp(b.t / b.T, 0, 1); far = wep ? .3 * e : far; near = wep ? near : 1.2 * e; lean = -.12 * e; } if (b.st === 'stagger') { far = -.9; near = .35; lean = -.2 + .02 * sin(b.a * 7); }
  if (b.st === 'wind') { const e = ease(Math.min(1, w * 1.2)); if (wep) { fe = .45 * e; fw = .3 * e; ne = .4 * e; } else { ne = 1.05 * e; nw = -.35 * e; fe = .2 * e; } } if (act && !dash) { const e = Math.min(1, sw * 2.4); if (wep) { fe = .45 - 1.2 * e; fw = .3 - .95 * e; ne = .3; } else { ne = 1.05 - 1.05 * e; nw = -.35 + .6 * e; } } if (dash) { ne = .7; fe = .2; } if (b.st === 'stagger') { fe = -.3; fw = -.3; ne = .5; nw = .4; }
  if (b.st === 'rest') { const e = clamp(b.t / b.T, 0, 1); if (wep) { fe = -.75 * e; fw = -.65 * e; } } 
  const la = up ? .5 : s + (b.st === 'idle' ? 0 : .06), lb = up ? -.45 : -s - (b.st === 'idle' ? 0 : .06), foot = (n, h, a) => h[1] + rv(B[n].hoof[0] - B[n].p[0], B[n].hoof[1] - B[n].p[1], a)[1], hy = Math.max(foot(p + '_ll', m.hl, la), foot(p + '_lr', m.hr, lb)), mid = (m.hl[0] + m.hr[0]) / 2;
  const top = () => { c.translate(mid, m.hl[1]); c.rotate(lean); c.translate(-mid, -m.hl[1] + 4 * sin(b.a * 2.2)); };
  c.scale(K, K); c.translate(-mid, -hy); c.save(); top(); cape(c, p + '_cape'); arm(c, b, p + '_al', m.sl[0], m.sl[1], far, fe, fw); c.restore(); J(c, p + '_ll', m.hl[0], m.hl[1], la); J(c, p + '_lr', m.hr[0], m.hr[1], lb); top(); dr(c, p + '_body'); arm(c, b, p + '_ar', m.sr[0], m.sr[1], near, ne, nw);
}
// 把肩甲那一塊再蓋一次，手臂才會像從肩甲底下伸出來
function pad(c, n, pts) { c.save(); c.beginPath(); pts.forEach((p, i) => i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])); c.closePath(); c.clip(); c.drawImage(I[n], 0, 0, B[n].w, B[n].h); c.restore(); }
// 口水：從下顎尖拉長、滴落（座標是狼頭圖上的位置）
function drool(c, b, mad) { c.save(); c.lineCap = 'round'; for (let i = 0; i < 3; i++) { const u = (b.a * (mad ? 1.5 : .8) + i * .37) % 1, x = 58 + i * 15, y = 200 - i * 5, d = u < .4 ? 0 : (u - .4) ** 2 * 420, e = y + 18 + Math.min(u, .4) * 90 + d; c.globalAlpha = .8 * (1 - Math.max(0, u - .7) / .3); c.strokeStyle = '#dfe9f2'; c.lineWidth = 2.2; if (u < .45) { c.beginPath(); c.moveTo(x, y); c.lineTo(x, e); c.stroke(); } c.fillStyle = '#f4f9ff'; c.beginPath(); c.ellipse(x, e, 3.2, 5.4, 0, 0, 7); c.fill(); } c.restore(); }
// 五道爪痕（生成圖）：從右上劈到左下，先由上往下露出再淡掉；(x,y)＝中心，L＝長度
function gash(c, u, L, x, y) { const i = SRC.atk_gash, a = clamp(u * 3.4, 0, 1), o = 1 - clamp((u - .5) / .5, 0, 1); if (!i || o <= 0) return; const w = L * 1.2, h = w * i.height / i.width; c.save(); c.globalAlpha = o; c.translate(x, y); c.scale(1.02 - .02 * a, 1); c.beginPath(); c.rect(-w / 2, -h / 2, w, h * a); c.clip(); c.drawImage(i, -w / 2, -h / 2, w, h); c.restore(); }
export function drawKin(ctx, k, o, x, y, dir) { cur = o; ctx.save(); fxm(ctx, o); ctx.translate(x, y); ctx.scale(-dir, 1); KIN[k](ctx, o); ctx.restore(); }

// ───── 小怪裝備：武器握在遠側手（畫在身體後面，手會蓋住握把），頭盔盾牌蓋在前面 ─────
const PALM = { skeleton: ['arm_b2', -108.4, 12.8], goblin: ['arm_b2', -61.7, 3], werewolf: ['arm_b2', -118, 50], troll: ['arm_b2', -184, 92] };
const D = PI / 180;
// 在骨頭座標（y 向上）畫一張圖：px,py＝圖上握點（比例）、h＝高、r＝角度（度，逆時針為正）
function put(c, rig, s, bone, x, y, n, h, px, py, r = 0) { const i = gearImg(n), m = rig.W[rig.ix[bone]]; if (!i || !m) return; const w = i.width * h / i.height; c.save(); c.transform(s, 0, 0, -s, 0, 0); c.transform(...m); c.translate(x, y); c.rotate(r * D); c.scale(1, -1); c.drawImage(i, -w * px, -h * py, w, h); c.restore(); }
// 雙手武器（弩、拉弓）：雙臂連武器一整張，取代兩隻手；平常槍口放低、瞄準時抬平、放箭後往後頓一下
const twoOn = f => f.gear?.two && (!f.gear.two.wind || f.st === 'wind');
export const armsOf = (f, bare) => twoOn(f) ? 3 : f.gear?.w?.arm ? 2 : bare;
function twoHands(c, rig, s, f) {
  const t = f.gear.two, g = f.st === 'wind' ? 0 : f.st === 'act' ? -7 : t.low ?? 20; f.gr = f.gr === undefined ? g : f.gr + (g - f.gr) * (f.st === 'act' ? .5 : .16); const r = f.gr + sin(f.a * 2.4) * 1.2, k = f.st === 'act' ? 9 : 0;
  put(c, rig, s, 'torso', t.x + k, t.y, t.n, t.h, t.px, t.py, r); if (t.arrow) put(c, rig, s, 'torso', t.x, t.y, 'arrow', t.arrow[0], t.arrow[1], t.arrow[2], r);
}
export function equip(c, rig, k, f, S, back) {
  const E = f.gear; if (!E) return; const s = rig.s * k, id = f.m, [pb, px, py] = PALM[id]; c.save(); c.translate(f.x, f.y); c.scale(-f.dir, 1);
  if (back) { const cape = E.cape; if (cape) put(c, rig, s, cape.b || 'head', cape.x, cape.y, cape.n, cape.h, .5, .1); const w = E.w; if (w && !w.on && !twoOn(f)) { put(c, rig, s, pb, px + (w.x || 0), py + (w.y || 0), w.n, w.h, w.px ?? .5, w.py ?? .8, w.r || 0); if (w.arrow && f.st === 'wind') put(c, rig, s, pb, px + 60 - 50 * BL(f), py, w.arrow, w.ah || 30, .18, .5, w.r || 0); } }
  else { if (twoOn(f)) twoHands(c, rig, s, f); const w = E.w; if (w?.on && !(w.n === 'gbomb' && (f.st === 'act' || f.st === 'rest' && f.t > .7))) put(c, rig, s, pb, px + (w.x || 0), py + (w.y || 0), w.n, w.h, w.px, w.py, w.r); const d = E.sh; if (d) put(c, rig, s, d.b || 'arm_f2', (d.x || 0) + (f.st === 'act' ? 120 : 0), d.y || 0, d.n, d.h, .5, .5, d.r || 0); }
  c.restore();
}
