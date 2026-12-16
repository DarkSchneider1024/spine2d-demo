import * as spine from '@esotericsoftware/spine-core';
import fs from 'fs';
const dir = process.argv[2], out = process.argv[3], shots = JSON.parse(process.argv[4]); // [[anim,t],...]
class FakeTex extends spine.Texture { constructor(img){super(img);} setFilters(){} setWraps(){} dispose(){} }
const atlas = new spine.TextureAtlas(fs.readFileSync(dir+'/hong_side.atlas','utf8'));
for (const p of atlas.pages) p.setTexture(new FakeTex({width:2048,height:2048}));
const json = new spine.SkeletonJson(new spine.AtlasAttachmentLoader(atlas));
const data = json.readSkeletonData(JSON.parse(fs.readFileSync(dir+'/hong_side.json','utf8')));
const all = [];
for (const [anim, t] of shots) {
  const sk = new spine.Skeleton(data); sk.setToSetupPose();
  const st = new spine.AnimationState(new spine.AnimationStateData(data));
  if (anim !== 'setup') st.setAnimation(0, anim, true);
  const steps = Math.max(1, Math.round(t*60));
  sk.updateWorldTransform(spine.Physics.reset);
  for (let i=0;i<steps;i++){ st.update(t/steps); st.apply(sk); sk.update(t/steps); sk.updateWorldTransform(spine.Physics.update); }
  if (anim==='setup') sk.updateWorldTransform(spine.Physics.pose);
  const res = [];
  for (const slot of sk.drawOrder) {
    const a = slot.getAttachment(); if (!a) continue; if (a instanceof spine.RegionAttachment) { const v=new Float32Array(8); a.computeWorldVertices(slot, v, 0, 2); res.push({name: slot.data.name, region:true, alpha: slot.color.a, page: atlas.pages.indexOf(a.region.page), verts: Array.from(v), uvs: Array.from(a.uvs), tris:[0,1,2,2,3,0]}); continue; }
    const n = a.worldVerticesLength; const v = new Float32Array(n);
    a.computeWorldVertices(slot, 0, n, v, 0, 2);
    if (a instanceof spine.ClippingAttachment) { res.push({name: slot.data.name, clip: true, end: a.endSlot.name, verts: Array.from(v)}); continue; }
    res.push({name: slot.data.name, alpha: slot.color.a, page: atlas.pages.indexOf(a.region.page), verts: Array.from(v), uvs: Array.from(a.uvs), tris: Array.from(a.triangles)});
  }
  all.push({anim, t, slots: res});
}
fs.writeFileSync(out, JSON.stringify(all));
console.log('ok', all.length);
