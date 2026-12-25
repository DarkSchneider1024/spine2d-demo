// 側面骨架的裙子差分（2026-12-25）：三片裙子（自然、抬腿約 45 度、抬腿約 100 度）依大腿角度換片，
// 每片都是綁在 hip／thigh_f／thigh_b 的權重網格，所以換片之間裙襬還是跟著大腿動。
// 取代舊的 skirt／sp_front／sp_back 和安全褲 so_*。可重複執行：node tools/side_skirt.mjs [assets/hong_side]
import fs from 'node:fs'; import vm from 'node:vm'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url)), dir = process.argv[2] || path.join(here, '../assets/hong_side');
const PARTS = JSON.parse(fs.readFileSync(path.join(here, 'side_skirt_parts.json'), 'utf8')), PAGE = 'hong_side_skirt.png', W = 1350, H = 750, REG = 'skirt_sheet';
const jf = path.join(dir, 'hong_side.json'), af = path.join(dir, 'hong_side.atlas'), d = JSON.parse(fs.readFileSync(jf, 'utf8')), A = d.skins[0].attachments;
const OLD = ['sp_back', 'so_leg_b', 'so_pelvis', 'so_leg_f'], r2 = x => Math.round(x * 100) / 100, r5 = x => Math.round(x * 1e5) / 1e5;
const bone = n => d.bones.findIndex(b => b.name === n), HIP = bone('hip'), LEG = { f: bone('thigh_f'), b: bone('thigh_b') };
const JF = [40, -70], JB = [-50, -80], org = { f: JF, b: JB };                  // 兩條大腿在 hip 座標裡的關節
for (const k of ['f', 'b']) { const b = d.bones[LEG[k]]; if (b.x !== org[k][0] || b.y !== org[k][1]) throw new Error('thigh joint moved'); }

// 1. 圖集加一頁
let atlas = fs.readFileSync(af, 'utf8').replace(/\r\n/g, '\n').trimEnd();
if (!atlas.includes(PAGE)) atlas += `\n\n${PAGE}\nsize:${W},${H}\nfilter:Linear,Linear\n${REG}\nbounds:0,0,${W},${H}`;
fs.writeFileSync(af, atlas + '\n');

// 2. 每片裙子兩個版本：_f 是 thigh_f 在前，_b 是 thigh_b 在前（跑步兩腿會交錯）
const seg = (p, a, b) => { const dx = b[0] - a[0], dy = b[1] - a[1], t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy))); return Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy); };
const knee = (j, g) => [j[0] + Math.sin(g * Math.PI / 180) * 430, j[1] - Math.cos(g * Math.PI / 180) * 430];
const unrot = (x, y, g) => { const r = -g * Math.PI / 180; return [x * Math.cos(r) - y * Math.sin(r), x * Math.sin(r) + y * Math.cos(r)]; };
const skirt = {};
PARTS.forEach((P, i) => { for (const lead of ['f', 'b']) {
  const front = lead, back = lead === 'f' ? 'b' : 'f', uvs = [], vertices = [];
  for (const v of P.v) {
    const [x, y, u, w] = v, df = seg(v, JF, knee(JF, P.f)), db = seg(v, JB, knee(JB, P.b));
    let k = Math.max(0, Math.min(1, (seg(v, P.w[0], P.w[1]) - 12) / 170)); k = k * k * (3 - 2 * k) * .98;      // 腰線固定在 hip，往下才跟腿
    const s = db * db / (df * df + db * db + 1e-6), wf = k * s, wb = k * (1 - s), wh = 1 - wf - wb;
    const a = unrot(x - JF[0], y - JF[1], P.f), b = unrot(x - JB[0], y - JB[1], P.b), of = org[front], ob = org[back];
    // 兩腿交錯時關節差的那段位移由 hip 補回來，轉動中心維持在裙子原本的位置
    const hx = x + (wf * (JF[0] - of[0]) + wb * (JB[0] - ob[0])) / wh, hy = y + (wf * (JF[1] - of[1]) + wb * (JB[1] - ob[1])) / wh;
    const w5f = r5(wf), w5b = r5(wb);
    vertices.push(3, HIP, r2(hx), r2(hy), r5(1 - w5f - w5b), LEG[front], r2(a[0]), r2(a[1]), w5f, LEG[back], r2(b[0]), r2(b[1]), w5b); uvs.push(r5(u), r5(w));
  }
  skirt[`skirt_${i}_${lead}`] = { type: 'mesh', path: REG, uvs, triangles: P.t, vertices, hull: 0, width: W, height: H };
} });
A.skirt = skirt;

// 3. 拿掉舊的襯裙和安全褲
for (const n of OLD) { delete A[n]; for (const a of Object.values(d.animations)) if (a.slots) delete a.slots[n]; }
d.slots = d.slots.filter(s => !OLD.includes(s.name)); d.slots.find(s => s.name === 'skirt').attachment = 'skirt_0_f';
const off = {}; for (const [n, a] of Object.entries(d.animations)) { const t = a.slots?.skirt?.attachment; if (t) { off[n] = t.map(k => [k.time || 0, !k.name]); delete a.slots.skirt; } }

// 4. 用官方核心量每個動作的大腿角度，決定換片時間
const el = () => new Proxy(function () {}, { get: (t, k) => k === Symbol.toPrimitive ? () => '' : el(), apply: () => el(), set: () => true });
const ctx = { console, navigator: { userAgent: '' }, setTimeout, Math, Float32Array, Uint16Array, Int16Array }; ctx.window = ctx.self = ctx; ctx.document = { createElement: () => el(), addEventListener() {}, head: el(), body: el() };
for (const c of ['HTMLElement', 'Image', 'ImageBitmap', 'WebGLRenderingContext', 'WebGL2RenderingContext']) ctx[c] = class {};
vm.createContext(ctx); vm.runInContext(fs.readFileSync(path.join(here, '../lib/spine-player.min.js'), 'utf8') + ';globalThis.__s=spine;', ctx); const S = ctx.__s;
const at = new S.TextureAtlas(atlas); class T extends S.Texture { setFilters() {} setWraps() {} dispose() {} } for (const p of at.pages) p.setTexture(new T({ width: p.width, height: p.height }));
const load = () => new S.SkeletonJson(new S.AtlasAttachmentLoader(at)).readSkeletonData(JSON.parse(JSON.stringify(d)));
let data = load();
// 大腿根（裙內看不到的部分）不畫，提膝時才不會從腰帶上方冒出來
{ const sk = new S.Skeleton(data); sk.setToSetupPose(); sk.updateWorldTransform(S.Physics.reset);
  for (const n of ['leg_f', 'leg_b']) { const sl = sk.findSlot(n), a = sl.getAttachment(), v = new Float32Array(a.worldVerticesLength), t = A[n][n].triangles, out = []; a.computeWorldVertices(sl, 0, v.length, v, 0, 2);
    for (let i = 0; i < t.length; i += 3) if (Math.min(v[t[i] * 2 + 1], v[t[i + 1] * 2 + 1], v[t[i + 2] * 2 + 1]) < 975) out.push(t[i], t[i + 1], t[i + 2]);
    console.log(n, 'triangles', t.length / 3, '->', out.length / 3); A[n][n].triangles = out; } }
const deg = b => Math.atan2(b.c, b.a) * 180 / Math.PI, nz = x => ((x + 540) % 360 + 360) % 360 - 180, FPS = 60;
for (const [n, sw] of Object.entries(off)) {
  const an = data.findAnimation(n), sk = new S.Skeleton(data), keys = []; let last = -1, lead = 'f', prev;
  const hidden = t => { let h = false; for (const [k, v] of sw) if (k <= t + 1e-4) h = v; return h; };
  const times = [...new Set([...Array(Math.round(an.duration * FPS) + 1).keys()].map(f => Math.min(an.duration, f / FPS)).concat(sw.map(k => k[0])).map(t => Math.round(t * 1e4) / 1e4))].sort((a, b) => a - b);
  for (const t of times) {
    let name = null;
    if (!hidden(t)) {
      sk.setToSetupPose(); an.apply(sk, t, t, false, [], 1, S.MixBlend.setup, S.MixDirection.mixIn); sk.updateWorldTransform(S.Physics.pose);
      const h = deg(sk.findBone('hip')), a = nz(deg(sk.findBone('thigh_f')) - h), b = nz(deg(sk.findBone('thigh_b')) - h);
      if (Math.abs(a - b) > 3) lead = a > b ? 'f' : 'b';
      const F = Math.max(a, b), B = Math.min(a, b); let bi = 0, bd = 1e9;
      PARTS.forEach((P, i) => { const e = Math.abs(F - P.f) + .8 * Math.abs(B - P.b) - (i === last ? 6 : 0) - (i === 2 ? 14 : 0); if (e < bd) { bd = e; bi = i; } });
      last = bi; name = `skirt_${bi}_${lead}`;
    }
    if (name !== prev) { keys.push({ time: t, name }); prev = name; }
  }
  d.animations[n].slots.skirt = { attachment: keys }; console.log(n, keys.map(k => `${k.time}:${k.name ? k.name.slice(6) : '-'}`).join(' '));
}
data = load(); fs.writeFileSync(jf, JSON.stringify(d)); console.log('OK', d.slots.length, 'slots', (fs.statSync(jf).size / 1024 | 0) + 'KB');
