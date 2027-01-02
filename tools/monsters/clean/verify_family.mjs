// 驗證家族骨架：node verify_family.mjs <骨架資料夾> <骨架名> <family.json> <錄影 png 資料夾> <spine-player.min.js> <輸出>
import { createRequire } from 'module'; const require = createRequire(import.meta.url);
import { createCanvas, loadImage } from '/opt/node-tools/node_modules/@napi-rs/canvas/index.js'; import fs from 'fs';
const [,, DIR, NAME, FJ, PNG, LIB, OUTD] = process.argv; fs.mkdirSync(OUTD, { recursive: true }); const spine = require('./spine_node.cjs').loadSpine(LIB);
const atlas = new spine.TextureAtlas(fs.readFileSync(`${DIR}/${NAME}.atlas`, 'utf8')); class Tex extends spine.Texture { setFilters() {} setWraps() {} dispose() {} } for (const p of atlas.pages) p.setTexture(new Tex(await loadImage(`${DIR}/${p.name}`)));
const data = new spine.SkeletonJson(new spine.AtlasAttachmentLoader(atlas)).readSkeletonData(JSON.parse(fs.readFileSync(`${DIR}/${NAME}.json`, 'utf8')));
const FAM = JSON.parse(fs.readFileSync(FJ, 'utf8')), W = 900, H = 760;
function tri(x, img, P, U, I) { for (let k = 0; k < I.length; k += 3) { const [a, b, c] = [I[k], I[k+1], I[k+2]]; const x0 = P[a*2], y0 = P[a*2+1], x1 = P[b*2], y1 = P[b*2+1], x2 = P[c*2], y2 = P[c*2+1];
  const u0 = U[a*2]*img.width, v0 = U[a*2+1]*img.height, u1 = U[b*2]*img.width, v1 = U[b*2+1]*img.height, u2 = U[c*2]*img.width, v2 = U[c*2+1]*img.height;
  const d = (u1-u0)*(v2-v0)-(u2-u0)*(v1-v0); if (Math.abs(d) < 1e-9) continue; const A = ((x1-x0)*(v2-v0)-(x2-x0)*(v1-v0))/d, C = ((x2-x0)*(u1-u0)-(x1-x0)*(u2-u0))/d, B = ((y1-y0)*(v2-v0)-(y2-y0)*(v1-v0))/d, D2 = ((y2-y0)*(u1-u0)-(y1-y0)*(u2-u0))/d;
  x.save(); const cx = (x0+x1+x2)/3, cy = (y0+y1+y2)/3, gr = (px, py) => [px+(px-cx)*.02+Math.sign(px-cx)*.35, py+(py-cy)*.02+Math.sign(py-cy)*.35]; x.beginPath(); x.moveTo(...gr(x0,y0)); x.lineTo(...gr(x1,y1)); x.lineTo(...gr(x2,y2)); x.closePath(); x.clip(); x.transform(A, B, C, D2, x0-A*u0-C*v0, y0-B*u0-D2*v0); x.drawImage(img, 0, 0); x.restore(); } }
function render(sk, base) { const cv = createCanvas(W, H), x = cv.getContext('2d'), v = [];
  for (const slot of sk.drawOrder) { const at = slot.getAttachment(); if (!at) continue; let n, ix; if (at instanceof spine.RegionAttachment) { at.computeWorldVertices(slot, v, 0, 2); n = 8; ix = [0, 1, 2, 2, 3, 0]; } else { n = at.worldVerticesLength; at.computeWorldVertices(slot, 0, n, v, 0, 2); ix = at.triangles; }
    const P = []; for (let i = 0; i < n; i += 2) P.push(base[0]*v[i] + base[2]*v[i+1] + base[4], base[1]*v[i] + base[3]*v[i+1] + base[5]); tri(x, at.region.texture._image, P, at.uvs, ix); } return cv; }
async function diff(a, cb) { const A = await loadImage(a), ca = createCanvas(W, H), xa = ca.getContext('2d'); xa.drawImage(A, 0, 0); const da = xa.getImageData(0, 0, W, H).data, db = cb.getContext('2d').getImageData(0, 0, W, H).data; let on = 0, bad = 0;
  const px = (d, i) => [d[i]*d[i+3], d[i+1]*d[i+3], d[i+2]*d[i+3], d[i+3]*255];
  for (let i = 0; i < da.length; i += 4) { if (da[i+3] < 8 && db[i+3] < 8) continue; on++; const p = px(da, i); let ok = 0; const q = i / 4, X = q % W, Y = (q / W) | 0;
    for (let dy = -1; dy <= 1 && !ok; dy++) for (let dx = -1; dx <= 1 && !ok; dx++) { const j = ((Y + dy) * W + X + dx) * 4; if (j < 0 || j >= db.length) continue; const r = px(db, j); if (Math.max(...p.map((u, k) => Math.abs(u - r[k]))) / 255 <= 48) ok = 1; } if (!ok) bad++; }
  return bad / on * 100; }
const sk = new spine.Skeleton(data), res = {}; const BASE = { wolf: 110, whx: 110, wxb: 110, wtk: 70, wcl: 145, asn: 145 };
const anim = (k, st) => data.findAnimation(`${k}/${st}`) || data.findAnimation(st.replace(/^throw_/, '')) || (st === 'idle' ? null : null);
for (const [k, A] of Object.entries(FAM)) { sk.setSkin(data.findSkin(k)); sk.setSlotsToSetupPose(); res[k] = {};
  for (const [seq, F] of Object.entries(A)) { let worst = 0, sum = 0, m = 0; const a0 = F[0].s.a;
    for (let i = 0; i < F.length; i += 2) { const f = F[i], s = f.s; let name, t, loop = false;
      if (seq === 'idle') { t = s.a - a0; if (t < .6 || t > 4) continue; name = 'idle'; loop = true; }
      else if (seq === 'walk') { continue; }
      else if (s.st === 'rest') { const e = s.rest - s.t; if (e < 0) continue; if (e <= .25) { name = (seq === 'throw' ? 'throw_' : '') + 'recover'; t = e; } else if (Math.abs(s.vx) > 12) { name = 'walk'; t = (s.a * Math.min(1.7, Math.abs(s.vx) / BASE[k])) % 2.24; loop = true; if (t < .3) continue; } else { name = 'idle'; t = s.a % 4; loop = true; if (t < .6) continue; } }
      else if (s.st === 'idle') continue;
      else { name = (seq === 'throw' ? 'throw_' : '') + s.st; const T = s.st === 'wind' ? s.T0 : s.st === 'act' ? (s.a0 || .2) : s.st === 'rest' ? s.rest : s.st === 'stun' ? .34 : 0; if (!T || s.t < 0 || s.t > T) continue; t = 1 - s.t / T; }
      const an = anim(k, name); if (!an) continue; sk.setToSetupPose(); an.apply(sk, 0, t, loop, null, 1, spine.MixBlend.setup, spine.MixDirection.mixIn); sk.updateWorldTransform(spine.Physics.update);
      const rig = f.items.find(o => o.rig); const cv = render(sk, rig.base); const p = `${PNG}/${k}_${seq}_${String(i / 2).padStart(3, '0')}.png`; if (!fs.existsSync(p)) continue; const d = await diff(p, cv); if (!isFinite(d)) continue; worst = Math.max(worst, d); sum += d; m++;
      if (d > 3) console.log("  ", k, seq, i, s.st, (1 - s.t / (s.st === "wind" ? s.T0 : s.st === "act" ? (s.a0 || .2) : s.st === "rest" ? s.rest : .34)).toFixed(2), d.toFixed(1)); if (d === worst) fs.writeFileSync(`${OUTD}/${k}_${seq}_worst.png`, cv.toBuffer('image/png')); }
    if (m) res[k][seq] = [m, +worst.toFixed(2), +(sum / m).toFixed(2)]; }
  console.log(k, JSON.stringify(res[k])); }
fs.writeFileSync(OUTD + '/result.json', JSON.stringify(res));
