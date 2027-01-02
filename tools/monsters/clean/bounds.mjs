// 算每個動作的外框，寫回骨架的 skeleton 區（遊戲用它決定繪圖範圍）
import { createRequire } from 'module'; const require = createRequire(import.meta.url); import fs from 'fs';
const [,, DIR, NAME, LIB] = process.argv; const spine = require('./spine_node.cjs').loadSpine(LIB);
const atlas = new spine.TextureAtlas(fs.readFileSync(`${DIR}/${NAME}.atlas`, 'utf8')); class Tex extends spine.Texture { setFilters() {} setWraps() {} dispose() {} } for (const p of atlas.pages) p.setTexture(new Tex({ width: 1, height: 1 }));
const J = JSON.parse(fs.readFileSync(`${DIR}/${NAME}.json`, 'utf8')); const data = new spine.SkeletonJson(new spine.AtlasAttachmentLoader(atlas)).readSkeletonData(J); const sk = new spine.Skeleton(data);
let X0 = 1e9, Y0 = 1e9, X1 = -1e9, Y1 = -1e9; const per = {};
const SK = data.skins.length > 1 ? data.skins.filter(x => x.name !== 'default') : [data.skins[0]];
for (const an of data.animations) for (const skin of SK) { if (an.name.includes('/') && !an.name.startsWith('base/') && !an.name.startsWith(skin.name + '/')) continue; sk.setSkin(skin); sk.setSlotsToSetupPose(); let a = [1e9, 1e9, -1e9, -1e9]; for (let t = 0; t <= an.duration + 1e-6; t += 1 / 30) { sk.setToSetupPose(); an.apply(sk, 0, t, false, null, 1, spine.MixBlend.setup, spine.MixDirection.mixIn); sk.updateWorldTransform(spine.Physics.update); const o = new spine.Vector2(), s = new spine.Vector2(); sk.getBounds(o, s, []); a = [Math.min(a[0], o.x), Math.min(a[1], o.y), Math.max(a[2], o.x + s.x), Math.max(a[3], o.y + s.y)]; }
  if (a[0] > 1e8) continue; per[an.name] = a.map(Math.round); X0 = Math.min(X0, a[0]); Y0 = Math.min(Y0, a[1]); X1 = Math.max(X1, a[2]); Y1 = Math.max(Y1, a[3]); }
Object.assign(J.skeleton, { x: Math.floor(X0) - 4, y: Math.floor(Y0) - 4, width: Math.ceil(X1 - X0) + 8, height: Math.ceil(Y1 - Y0) + 8 }); fs.writeFileSync(`${DIR}/${NAME}.json`, JSON.stringify(J));
console.log(J.skeleton, JSON.stringify(per)); fs.writeFileSync(`${DIR}/bounds.json`, JSON.stringify(per));
