// 檢查不合理：每段動作裡，武器／裝備的最低點不可以低過腳底（y=0），腳也不該陷進地面太多
import { createRequire } from 'module'; const require = createRequire(import.meta.url); import fs from 'fs';
import { loadImage, createCanvas } from '/opt/node-tools/node_modules/@napi-rs/canvas/index.js';
const [,, DIR, NAME, LIB] = process.argv; const spine = require('./spine_node.cjs').loadSpine(LIB);
const atlas = new spine.TextureAtlas(fs.readFileSync(`${DIR}/${NAME}.atlas`, 'utf8')); class T extends spine.Texture { setFilters() {} setWraps() {} dispose() {} }
for (const p of atlas.pages) { const im = await loadImage(`${DIR}/${p.name}`), c = createCanvas(im.width, im.height), x = c.getContext('2d'); x.drawImage(im, 0, 0); p.setTexture(new T(im)); p._px = x.getImageData(0, 0, im.width, im.height); }
const data = new spine.SkeletonJson(new spine.AtlasAttachmentLoader(atlas)).readSkeletonData(JSON.parse(fs.readFileSync(`${DIR}/${NAME}.json`, 'utf8'))), sk = new spine.Skeleton(data);
// 每個附件：取不透明像素的取樣點（uv），算世界座標最低點
const pts = new Map(); function samples(at) { if (pts.has(at)) return pts.get(at); const r = at.region, pg = r.page || r.texture && atlas.pages.find(p => p.texture === r.texture); const P = pg._px, out = [];
  const W = r.width, H = r.height; for (let j = 0; j < H; j += 3) for (let i = 0; i < W; i += 3) { const x = r.x + (r.degrees ? j : i), y = r.y + (r.degrees ? i : j); if (P.data[(y * P.width + x) * 4 + 3] > 60) out.push([i / W, j / H]); } pts.set(at, out); return out; }
const v = [], res = [];
for (const skin of data.skins) { if (skin.name === 'default') continue; sk.setSkin(skin); sk.setSlotsToSetupPose();
  for (const an of data.animations) { if (an.name.includes('/') && !an.name.startsWith(skin.name + '/')) continue; let low = { y: 1e9 };
    for (let t = 0; t <= an.duration + 1e-6; t += 1 / 30) { sk.setToSetupPose(); an.apply(sk, 0, t, false, null, 1, spine.MixBlend.setup, spine.MixDirection.mixIn); sk.updateWorldTransform(spine.Physics.update);
      for (const slot of sk.drawOrder) { const at = slot.getAttachment(); if (!(at instanceof spine.RegionAttachment) || !slot.data.name.startsWith('g_')) continue; at.computeWorldVertices(slot, v, 0, 2);
        for (const [u, w] of samples(at)) { const y = v[7] + (v[1] - v[7]) * 0 + 0; const X0 = v[6] + (v[0] - v[6]) * (1 - w) , X1 = 0; // 角點：0 左下? 用雙線性
          const bl = [v[0], v[1]], tl = [v[2], v[3]], tr = [v[4], v[5]], br = [v[6], v[7]], top = [tl[0] + (tr[0] - tl[0]) * u, tl[1] + (tr[1] - tl[1]) * u], bot = [bl[0] + (br[0] - bl[0]) * u, bl[1] + (br[1] - bl[1]) * u], p = [top[0] + (bot[0] - top[0]) * w, top[1] + (bot[1] - top[1]) * w];
          if (p[1] < low.y) low = { y: p[1], t, slot: slot.data.name }; } } }
    if (low.y < 1e9) res.push([skin.name, an.name, +low.y.toFixed(1), low.slot, +low.t.toFixed(2)]); } }
for (const r of res.filter(r => r[2] < 0)) console.log('低過腳底', r.join(' ')); console.log('檢查', res.length, '段，低於腳底', res.filter(r => r[2] < 0).length);
