// 共用的 Spine 繪圖器：改成 Spine 骨架的怪都用這一個。長相、動作全在 art/spine/<編號>/ 的 Spine 檔裡（在 Spine 編輯器改、匯出覆蓋就好），
// 遊戲只決定「現在播哪個動作、畫在哪」。所有怪共用一個 WebGL 環境：一隻畫好就貼到主畫面，再換下一隻
let S = null, GLC = null, gl, cv, rend, shader, batcher, mvp, dead = false; const DATA = {};
const lib = V => S ||= new Promise((ok, no) => { if (window.spine) return ok(window.spine); const s = document.createElement('script'); s.src = (window.SPINE_LIB || 'lib/spine-player.min.js') + V; s.onload = () => window.spine ? ok(window.spine) : no(Error('spine')); s.onerror = no; document.head.append(s); });
function gfx(sp) {
  if (GLC) return; cv = document.createElement('canvas'); cv.width = cv.height = 64;
  GLC = new sp.ManagedWebGLRenderingContext(cv, { alpha: true, premultipliedAlpha: true, preserveDrawingBuffer: true, antialias: true }); gl = GLC.gl; if (!gl) { dead = true; return; }
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); shader = sp.Shader.newTwoColoredTextured(GLC); batcher = new sp.PolygonBatcher(GLC); rend = new sp.SkeletonRenderer(GLC); rend.premultipliedAlpha = true; mvp = new sp.Matrix4();
  cv.addEventListener('webglcontextlost', e => { e.preventDefault(); dead = true; }); cv.addEventListener('webglcontextrestored', () => { gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); dead = false; });
}
// 讀一隻怪的 Spine 檔（.json、.atlas、圖集）
export async function loadSpine(id, V = '', dir = `art/spine/${id}/`) {
  const sp = await lib(V); gfx(sp); if (!gl) throw Error('no webgl');
  const [txt, json] = await Promise.all([fetch(dir + id + '.atlas' + V).then(r => r.text()), fetch(dir + id + '.json' + V).then(r => r.json())]);
  const atlas = new sp.TextureAtlas(txt);
  await Promise.all(atlas.pages.map(p => new Promise((ok, no) => { const i = new Image(); i.onload = () => { p.setTexture(new sp.GLTexture(GLC, i)); ok(); }; i.onerror = no; i.src = dir + p.name + V; })));
  DATA[id] = new sp.SkeletonJson(new sp.AtlasAttachmentLoader(atlas)).readSkeletonData(json);
}
export const hasSpine = id => !!DATA[id] && !dead;
// 一隻怪一個 Actor。mix＝動作之間的過渡秒數：{ def, pairs: [[從, 到, 秒]] }
export function spineActor(id, mix = {}) {
  const sp = window.spine, d = DATA[id]; if (!d) return null; const sk = new sp.Skeleton(d), sd = new sp.AnimationStateData(d); sd.defaultMix = mix.def ?? .15; for (const [a, b, t] of mix.pairs || []) if (d.findAnimation(a) && d.findAnimation(b)) sd.setMix(a, b, t);
  const st = new sp.AnimationState(sd), box = { x: d.x, y: d.y, w: d.width, h: d.height }; let cur = '';
  return {
    sk, st, get anim() { return cur; },
    // 換動作：同一個動作不會重播；speed＝播放速度
    set(name, loop = true, speed = 1) { if (name !== cur && d.findAnimation(name)) { cur = name; st.setAnimation(0, name, loop); } const e = st.getCurrent(0); if (e) e.timeScale = speed; },
    update(dt) { st.update(dt); st.apply(sk); },
    // (x,y)＝腳底；dir＝面向（原圖面向左，dir −1）；scale＝骨架 1 單位畫成幾 px
    draw(ctx, x, y, dir, scale) {
      if (dead || !cur) return false; sk.updateWorldTransform(sp.Physics.update);
      const q = Math.min(1.25, scale * 2), W = Math.ceil(box.w * q), H = Math.ceil(box.h * q);
      if (cv.width < W || cv.height < H) { cv.width = Math.max(cv.width, W); cv.height = Math.max(cv.height, H); }
      gl.viewport(0, 0, W, H); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); mvp.ortho2d(box.x, box.y, box.w, box.h);
      shader.bind(); shader.setUniformi(sp.Shader.SAMPLER, 0); shader.setUniform4x4f(sp.Shader.MVP_MATRIX, mvp.values); batcher.begin(shader); rend.draw(batcher, sk); batcher.end(); shader.unbind();
      ctx.save(); ctx.translate(x, y); ctx.scale(-dir * scale, scale); ctx.drawImage(cv, 0, cv.height - H, W, H, box.x, -(box.y + box.h), box.w, box.h); ctx.restore(); return true;
    },
  };
}
