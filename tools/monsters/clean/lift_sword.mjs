// 劍尖不要低過腳底：算每個零件動作裡劍尖的最低點，不夠高就把上臂整段抬高，直接改 Spine 檔
// 用法：node lift_sword.mjs <knight 資料夾> <spine-player.min.js> [留幾單位，預設 25]
import { createRequire } from 'module'; const require = createRequire(import.meta.url); import fs from 'fs';
const [,, DIR, LIB, MG = '25'] = process.argv; const spine = require('./spine_node.cjs').loadSpine(LIB), margin = +MG;
const J = JSON.parse(fs.readFileSync(`${DIR}/knight.json`, 'utf8')); const TIP = [-379.6, -201.4];   // 劍尖在 arm_h 骨頭上的位置
function load() { const at = new spine.TextureAtlas(fs.readFileSync(`${DIR}/knight.atlas`, 'utf8')); class T extends spine.Texture { setFilters() {} setWraps() {} dispose() {} } for (const p of at.pages) p.setTexture(new T({ width: 1, height: 1 })); return new spine.SkeletonJson(new spine.AtlasAttachmentLoader(at)).readSkeletonData(J); }
const data = load(), sk = new spine.Skeleton(data), au = sk.findBone('arm_u'), ah = sk.findBone('arm_h'), v = new spine.Vector2();
function low(an, d) { let m = 1e9; for (let t = 0; t <= an.duration + 1e-6; t += 1 / 30) { sk.setToSetupPose(); an.apply(sk, 0, t, true, null, 1, spine.MixBlend.setup, spine.MixDirection.mixIn); au.rotation += d; sk.updateWorldTransform(spine.Physics.update); v.set(...TIP); ah.localToWorld(v); m = Math.min(m, v.y); } return m; }
for (const name of ['idle', 'walk', 'rest', 'stagger']) { const an = data.findAnimation(name), m0 = low(an, 0); let d = 0;
  if (m0 < margin) { for (const s of [1, -1]) { let q = 0; while (q < 40 && low(an, s * q) < margin) q += .5; if (q < 40 && (!d || q < Math.abs(d))) d = s * q; } }
  console.log(name, '劍尖最低', m0.toFixed(1), '→ 上臂', d, '度，之後最低', low(an, d).toFixed(1));
  if (d) { const B = J.animations[name].bones.arm_u ||= {}; if (!B.rotate) B.rotate = [{ value: d }]; else for (const k of B.rotate) k.value = Math.round(((k.value || 0) + d) * 1000) / 1000; } }
fs.writeFileSync(`${DIR}/knight.json`, JSON.stringify(J));
