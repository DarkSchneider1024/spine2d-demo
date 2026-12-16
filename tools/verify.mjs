import * as spine from '@esotericsoftware/spine-core';
import fs from 'fs';
const dir = process.argv[2], anim = process.argv[3], t = parseFloat(process.argv[4]), out = process.argv[5];
class FakeTex extends spine.Texture { constructor(img){super(img);} setFilters(){} setWraps(){} dispose(){} }
const atlas = new spine.TextureAtlas(fs.readFileSync(dir+'/hong.atlas','utf8'));
for (const p of atlas.pages) p.setTexture(new FakeTex({width:2048,height:2048}));
const json = new spine.SkeletonJson(new spine.AtlasAttachmentLoader(atlas));
const data = json.readSkeletonData(JSON.parse(fs.readFileSync(dir+'/hong.json','utf8')));
const sk = new spine.Skeleton(data); sk.setToSetupPose();
const st = new spine.AnimationState(new spine.AnimationStateData(data));
if (anim !== 'setup') st.setAnimation(0, anim, true);
// step in small increments so physics settles
const steps = Math.max(1, Math.round(t*60));
sk.updateWorldTransform(spine.Physics.reset);
for (let i=0;i<steps;i++){ st.update(t/steps); st.apply(sk); sk.update(t/steps); sk.updateWorldTransform(spine.Physics.update); }
if (anim==='setup') sk.updateWorldTransform(spine.Physics.pose);
const res = [];
for (const slot of sk.drawOrder) {
  const a = slot.getAttachment(); if (!a) continue;
  const n = a.worldVerticesLength; const v = new Float32Array(n);
  a.computeWorldVertices(slot, 0, n, v, 0, 2);
  res.push({name: slot.data.name, page: atlas.pages.indexOf(a.region.page), verts: Array.from(v), uvs: Array.from(a.uvs), tris: Array.from(a.triangles)});
}
fs.writeFileSync(out, JSON.stringify(res));
console.log('ok', anim, t, res.length, 'anims:', data.animations.map(a=>a.name+':'+a.duration.toFixed(2)).join(' '), 'physics', data.physicsConstraints.length);
