// 驗證：用官方 Spine 執行檔播新骨架，和遊戲原本畫的每格比對
import { createRequire } from 'module'; const require = createRequire(import.meta.url);
import { createCanvas, loadImage } from '/opt/node-tools/node_modules/@napi-rs/canvas/index.js'; import fs from 'fs';
const [,, DIR, REC, LIB, OUTD] = process.argv; fs.mkdirSync(OUTD, { recursive: true });
const spine = require('./spine_node.cjs').loadSpine(LIB);
const atlasTxt = fs.readFileSync(DIR + '/knight.atlas', 'utf8'); const atlas = new spine.TextureAtlas(atlasTxt);
class Tex extends spine.Texture { setFilters() {} setWraps() {} dispose() {} }
for (const p of atlas.pages) p.setTexture(new Tex(await loadImage(DIR + '/' + p.name)));
const json = new spine.SkeletonJson(new spine.AtlasAttachmentLoader(atlas)); const data = json.readSkeletonData(JSON.parse(fs.readFileSync(DIR + '/knight.json', 'utf8')));
const SG = 330 / 560, W = 1100, H = 760;
function tri(x, img, P, U, I) { for (let k = 0; k < I.length; k += 3) { const [a, b, c] = [I[k], I[k+1], I[k+2]]; const x0 = P[a*2], y0 = P[a*2+1], x1 = P[b*2], y1 = P[b*2+1], x2 = P[c*2], y2 = P[c*2+1];
  const u0 = U[a*2]*img.width, v0 = U[a*2+1]*img.height, u1 = U[b*2]*img.width, v1 = U[b*2+1]*img.height, u2 = U[c*2]*img.width, v2 = U[c*2+1]*img.height;
  const d = (u1-u0)*(v2-v0)-(u2-u0)*(v1-v0); if (Math.abs(d) < 1e-9) continue; const A = ((x1-x0)*(v2-v0)-(x2-x0)*(v1-v0))/d, C = ((x2-x0)*(u1-u0)-(x1-x0)*(u2-u0))/d, B = ((y1-y0)*(v2-v0)-(y2-y0)*(v1-v0))/d, D2 = ((y2-y0)*(u1-u0)-(y1-y0)*(u2-u0))/d;
  x.save(); const cx = (x0+x1+x2)/3, cy = (y0+y1+y2)/3, gr = (px, py) => [px+(px-cx)*.02+Math.sign(px-cx)*.35, py+(py-cy)*.02+Math.sign(py-cy)*.35]; x.beginPath(); x.moveTo(...gr(x0,y0)); x.lineTo(...gr(x1,y1)); x.lineTo(...gr(x2,y2)); x.closePath(); x.clip(); x.transform(A, B, C, D2, x0-A*u0-C*v0, y0-B*u0-D2*v0); x.drawImage(img, 0, 0); x.restore(); } }
const QUAD = [0, 1, 2, 2, 3, 0];
function render(sk, bx, by) { const cv = createCanvas(W, H), x = cv.getContext('2d'); const v = [];
  for (const slot of sk.drawOrder) { const at = slot.getAttachment(); if (!at) continue; let n, uv, ix, img = at.region.texture.img || at.region.page?.texture?._image;
    img = at.region.texture._image;
    if (at instanceof spine.RegionAttachment) { at.computeWorldVertices(slot, v, 0, 2); n = 8; uv = at.uvs; ix = QUAD; } else { n = at.worldVerticesLength; at.computeWorldVertices(slot, 0, n, v, 0, 2); uv = at.uvs; ix = at.triangles; }
    const P = []; for (let i = 0; i < n; i += 2) P.push(bx + v[i] * SG, by - v[i+1] * SG); x.globalAlpha = slot.color.a; tri(x, img, P, uv, ix); }
  return cv; }
async function diff(a, b) { const A = await loadImage(a), ca = createCanvas(W, H), xa = ca.getContext('2d'); xa.drawImage(A, 0, 0); const da = xa.getImageData(0, 0, W, H).data, db = b.getContext('2d').getImageData(0, 0, W, H).data; let on = 0, bad = 0, sum = 0;
  for (let i = 0; i < da.length; i += 4) { const aa = da[i+3], ab = db[i+3]; if (aa < 8 && ab < 8) continue; on++; const d = Math.max(Math.abs(da[i]*aa - db[i]*ab), Math.abs(da[i+1]*aa - db[i+1]*ab), Math.abs(da[i+2]*aa - db[i+2]*ab)) / 255, e = Math.max(d, Math.abs(aa - ab)); sum += e; if (e > 48) { let ok = 0; const p = i / 4, px = p % W, py = (p / W) | 0; for (let dy = -1; dy <= 1 && !ok; dy++) for (let dx = -1; dx <= 1 && !ok; dx++) { const j = ((py + dy) * W + px + dx) * 4; if (j < 0 || j >= db.length) continue; const bb = db[j+3], dd = Math.max(Math.abs(da[i]*aa - db[j]*bb), Math.abs(da[i+1]*aa - db[j+1]*bb), Math.abs(da[i+2]*aa - db[j+2]*bb)) / 255; if (Math.max(dd, Math.abs(aa - bb)) <= 48) ok = 1; } if (!ok) bad++; } }
  return { pct: bad / on * 100, mean: sum / on }; }
const sk = new spine.Skeleton(data); const res = {}; const LOOPS = { idle: [4, .6], rest: [4, .6], stagger: [4, .6], walk: [JSON.parse(fs.readFileSync(REC + '/walk_meta.json')).T, .6] };
for (const id of ['idle', 'rest', 'stagger', 'walk', 'wind', 'cut1', 'cut2', 'cut3']) {
  const F = JSON.parse(fs.readFileSync(`${REC}/${id}.json`)); const an = data.findAnimation(id); let worst = 0, avg = 0, m = 0;
  F.forEach(async () => {});
  for (let i = 0; i < F.length; i++) { const f = F[i]; let t;
    if (LOOPS[id]) { const [T, XF] = LOOPS[id]; if (f.t < XF - 1e-6 || f.t > T + 1e-6) continue; t = f.t; } else { if (!f.b.pk) continue; t = f.b.a - f.b.pa; }
    sk.setToSetupPose(); an.apply(sk, 0, t, !!LOOPS[id], null, 1, spine.MixBlend.setup, spine.MixDirection.mixIn); sk.updateWorldTransform(spine.Physics.update);
    const cv = render(sk, f.b.x, f.b.y); const d = await diff(`${REC}/png/${id}_${String(i).padStart(3, '0')}.png`, cv); worst = Math.max(worst, d.pct); avg += d.pct; m++;
    if (i % 6 === 0 || d.pct === worst) fs.writeFileSync(`${OUTD}/${id}_${String(i).padStart(3, '0')}.png`, cv.toBuffer('image/png')); }
  res[id] = { frames: m, worstPct: +worst.toFixed(2), avgPct: +(avg / m).toFixed(2) }; console.log(id, res[id]); }
fs.writeFileSync(OUTD + '/result.json', JSON.stringify(res, null, 1));
