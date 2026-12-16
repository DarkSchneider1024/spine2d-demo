import * as spine from '@esotericsoftware/spine-core';
import fs from 'fs';
const dir=process.argv[2];
class FakeTex extends spine.Texture { constructor(img){super(img);} setFilters(){} setWraps(){} dispose(){} }
const atlas = new spine.TextureAtlas(fs.readFileSync(dir+'/hong_side.atlas','utf8'));
for (const p of atlas.pages) p.setTexture(new FakeTex({width:p.width,height:p.height}));
const data = new spine.SkeletonJson(new spine.AtlasAttachmentLoader(atlas)).readSkeletonData(JSON.parse(fs.readFileSync(dir+'/hong_side.json','utf8')));
let all=[1e9,1e9,-1e9,-1e9];
for (const a of data.animations){ const sk=new spine.Skeleton(data); sk.setToSetupPose(); const st=new spine.AnimationState(new spine.AnimationStateData(data)); st.setAnimation(0,a.name,false);
 let b=[1e9,1e9,-1e9,-1e9]; for(let i=0;i<60;i++){st.update(a.duration/60); st.apply(sk); sk.update(a.duration/60); sk.updateWorldTransform(spine.Physics.update);
 const off=new spine.Vector2(), size=new spine.Vector2(); sk.getBounds(off,size,[]);
 b=[Math.min(b[0],off.x),Math.min(b[1],off.y),Math.max(b[2],off.x+size.x),Math.max(b[3],off.y+size.y)];}
 console.log(a.name, b.map(v=>Math.round(v)).join(' ')); all=[Math.min(all[0],b[0]),Math.min(all[1],b[1]),Math.max(all[2],b[2]),Math.max(all[3],b[3])];}
console.log('ALL', all.map(v=>Math.round(v)).join(' '));
