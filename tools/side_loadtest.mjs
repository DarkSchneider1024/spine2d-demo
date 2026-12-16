import * as spine from '@esotericsoftware/spine-core';
import fs from 'fs';
const dir=process.argv[2];
class FakeTex extends spine.Texture { constructor(img){super(img);} setFilters(){} setWraps(){} dispose(){} }
const atlas = new spine.TextureAtlas(fs.readFileSync(dir+'/hong_side.atlas','utf8'));
for (const p of atlas.pages) p.setTexture(new FakeTex({width:p.width,height:p.height}));
const json = new spine.SkeletonJson(new spine.AtlasAttachmentLoader(atlas));
const data = json.readSkeletonData(JSON.parse(fs.readFileSync(dir+'/hong_side.json','utf8')));
console.log('version', data.version, 'bones', data.bones.length);
const sk=new spine.Skeleton(data); sk.setToSetupPose();
for (const a of data.animations){ const st=new spine.AnimationState(new spine.AnimationStateData(data)); st.setAnimation(0,a.name,false);
 let ok=true; try{ for(let i=0;i<10;i++){st.update(a.duration/10); st.apply(sk); sk.updateWorldTransform(spine.Physics.update);} }catch(e){ok=e.message}
 console.log(a.name, a.duration.toFixed(2), a.timelines.length, ok); }
