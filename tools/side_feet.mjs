import * as spine from '@esotericsoftware/spine-core';
import fs from 'fs';
const [dir, anim] = process.argv.slice(2);
class FakeTex extends spine.Texture { constructor(img){super(img);} setFilters(){} setWraps(){} dispose(){} }
const atlas = new spine.TextureAtlas(fs.readFileSync(dir+'/hong_side.atlas','utf8'));
for (const p of atlas.pages) p.setTexture(new FakeTex({width:p.width,height:p.height}));
const data = new spine.SkeletonJson(new spine.AtlasAttachmentLoader(atlas)).readSkeletonData(JSON.parse(fs.readFileSync(dir+'/hong_side.json','utf8')));
const sk=new spine.Skeleton(data); const st=new spine.AnimationState(new spine.AnimationStateData(data)); st.setAnimation(0,anim,false);
const a=data.findAnimation(anim); const n=20;
for(let i=0;i<=n;i++){ if(i) st.update(a.duration/n); st.apply(sk); sk.updateWorldTransform(spine.Physics.update);
 let low=1e9; for (const slot of sk.drawOrder){const at=slot.getAttachment(); if(!at||!(at instanceof spine.MeshAttachment)) continue; const v=new Float32Array(at.worldVerticesLength); at.computeWorldVertices(slot,0,at.worldVerticesLength,v,0,2); for(let k=1;k<v.length;k+=2) low=Math.min(low,v[k]);}
 console.log((a.duration*i/n).toFixed(2), Math.round(low)); }
