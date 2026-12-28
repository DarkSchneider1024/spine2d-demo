// 四隻新對手（狼人、骷髏、巨魔、哥布林）：讀 Spine 骨架，WebGL 蒙皮後貼到主畫面。原圖一律面向左
export const MON = {}, PARTS = ['arm_b', 'arm_f', 'head', 'leg_b', 'leg_f', 'torso'], NAMES = ['werewolf', 'skeleton', 'troll', 'goblin'];
export async function loadFoes(load, V) { Object.assign(MON, await (await fetch('assets/boss/mon/mon.json' + V)).json()); await Promise.all(NAMES.flatMap(n => [...PARTS, 'arm_b0', 'arm_b1', ...Object.keys(MON[n].skin.head).filter(a => a.startsWith('hd_'))].filter(p => p !== 'arm_b0' || n !== 'troll').map(p => load(`m_${n}_${p}`, `art/mon/${n}_${p}.webp${V}`)))); }
const D = Math.PI / 180, mul = (m, n) => [m[0]*n[0]+m[2]*n[1], m[1]*n[0]+m[3]*n[1], m[0]*n[2]+m[2]*n[3], m[1]*n[2]+m[3]*n[3], m[0]*n[4]+m[2]*n[5]+m[4], m[1]*n[4]+m[3]*n[5]+m[5]];
function key(fr, t, f, d) {
  let p = fr[0], n = fr[0]; for (const k of fr) { n = k; if ((k.time || 0) > t) break; p = k; }
  const a = p.time || 0, b = n.time || 0; let u = b <= a || p.curve === 'stepped' ? 0 : Math.min(1, Math.max(0, (t-a)/(b-a))); u = u*u*(3-2*u);
  return f.map((q, i) => (p[q] ?? d[i])*(1-u)+(n[q] ?? d[i])*u);
}
export class FoeRig {
  constructor(id, imgs, h) {                                   // h＝畫面上的身高（px）
    this.d = MON[id]; this.H = this.d.skeleton.height; this.s = h/this.H; const q = Math.min(1.6, this.s*2.4), H = this.H;
    this.L = H*1.25; this.U = H*1.5; this.B = H*.35; const c = this.canvas = document.createElement('canvas'); c.width = this.L*2*q|0; c.height = (this.U+this.B)*q|0;
    const at = { premultipliedAlpha: true, antialias: true, preserveDrawingBuffer: true }, gl = this.gl = c.getContext('webgl2', at) || c.getContext('webgl', at), two = typeof WebGL2RenderingContext !== 'undefined' && gl instanceof WebGL2RenderingContext;
    const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); return o; }, p = gl.createProgram();
    gl.attachShader(p, sh(gl.VERTEX_SHADER, `attribute vec4 a;varying vec2 v;void main(){v=a.zw;gl_Position=vec4(a.x/${this.L.toFixed(1)},(a.y+${this.B.toFixed(1)})*2./${(this.U+this.B).toFixed(1)}-1.,0.,1.);}`));
    gl.attachShader(p, sh(gl.FRAGMENT_SHADER, 'precision mediump float;varying vec2 v;uniform sampler2D t;uniform vec4 k;void main(){vec4 c=texture2D(t,v);gl_FragColor=vec4(mix(c.rgb,k.rgb*c.a,k.a),c.a);}'));
    gl.bindAttribLocation(p, 0, 'a'); gl.linkProgram(p); gl.useProgram(p); this.k = gl.getUniformLocation(p, 'k'); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 0, 0);
    this.ix = {}; this.d.bones.forEach((b, i) => { this.ix[b.name] = i; }); this.tex = {}; this.dur = {};
    for (const s of this.d.slots) for (const a of [...Object.keys(this.d.skin[s.name]), ...(s.name === 'arm_b' ? ['arm_b0', 'arm_b1'] : [])]) { const im = imgs[`m_${id}_${a}`]; if (!im) continue; const x = this.tex[a] = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, x); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im);
      for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, two ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); if (two) gl.generateMipmap(gl.TEXTURE_2D); }
    for (const a in this.d.animations) { let m = .05; for (const g of Object.values(this.d.animations[a])) for (const b of Object.values(g)) for (const k of Object.values(b)) for (const f of k) m = Math.max(m, f.time || 0); this.dur[a] = m; }
    this.cur = ''; this.t = 0;
  }
  play(a, dt, loop = true, sp = 1) { if (a !== this.cur) { this.cur = a; this.t = 0; } else this.t += dt*sp; const d = this.dur[a]; this.pose(a, loop ? this.t%d : Math.min(this.t, d)); }
  pose(a, t, over) {
    const A = this.d.animations[a], tl = A.bones || {}, W = this.W = []; this.cur = a;
    this.d.bones.forEach((b, i) => { const k = tl[b.name] || {}; let x = b.x || 0, y = b.y || 0, r = b.rotation || 0, sx = 1, sy = 1;
      if (k.rotate) r += key(k.rotate, t, ['value'], [0])[0]; if (k.translate) { const v = key(k.translate, t, ['x', 'y'], [0, 0]); x += v[0]; y += v[1]; } if (k.scale) [sx, sy] = key(k.scale, t, ['x', 'y'], [1, 1]);
      const c = Math.cos(r*D), s = Math.sin(r*D), m = [c*sx, s*sx, -s*sy, c*sy, x, y]; W[i] = b.parent ? mul(W[this.ix[b.parent]], m) : m; if (over && b.name in over) { const q = over[b.name]*D, u = Math.cos(q), v = Math.sin(q); W[i] = [u, v, -v, u, W[i][4], W[i][5]]; } });
    this.att = {}; for (const s of this.d.slots) { this.att[s.name] = s.attachment; for (const f of A.slots?.[s.name]?.attachment || []) if ((f.time || 0) <= t+1e-4) this.att[s.name] = f.name; }
  }
  render(tint, bare, hd) {                                     // hd＝換成戴好帽子的整顆頭；bare：1＝空手握拳、2＝只留上臂（前臂連武器另外畫）、3＝兩隻手都不畫（雙手武器整張畫）
    if (hd) this.att.head = hd;
    const gl = this.gl; gl.viewport(0, 0, this.canvas.width, this.canvas.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.uniform4f(this.k, ...(tint || [0, 0, 0, 0]));
    for (const s of this.d.slots) { const an = this.att[s.name], a = an && this.d.skin[s.name][an]; if (!a || !this.tex[an] || bare === 3 && s.name.startsWith('arm_')) continue; const p = []; let uv, tri;
      if (a.type === 'mesh') { const v = a.vertices; for (let i = 0; i < v.length;) { const n = v[i++]; let x = 0, y = 0; for (let j = 0; j < n; j++, i += 4) { const m = this.W[v[i]], w = v[i+3]; x += (m[0]*v[i+1]+m[2]*v[i+2]+m[4])*w; y += (m[1]*v[i+1]+m[3]*v[i+2]+m[5])*w; } p.push(x, y); } uv = a.uvs; tri = a.triangles; }
      else { const m = this.W[this.ix[s.bone]], w = a.width/2, h = a.height/2; for (const [q, r] of [[-w, h], [w, h], [w, -h], [-w, -h]]) { const x = q+(a.x || 0), y = r+(a.y || 0); p.push(m[0]*x+m[2]*y+m[4], m[1]*x+m[3]*y+m[5]); } uv = [0, 0, 1, 0, 1, 1, 0, 1]; tri = [0, 1, 2, 0, 2, 3]; }
      const b = new Float32Array(tri.length*4); tri.forEach((i, o) => { b[o*4] = p[i*2]; b[o*4+1] = p[i*2+1]; b[o*4+2] = uv[i*2]; b[o*4+3] = uv[i*2+1]; }); gl.bindTexture(gl.TEXTURE_2D, bare && an === 'arm_b' && this.tex['arm_b' + (bare === 2 ? 1 : 0)] || this.tex[an]); gl.bufferData(gl.ARRAY_BUFFER, b, gl.DYNAMIC_DRAW); gl.drawArrays(gl.TRIANGLES, 0, tri.length); }
  }
  draw(ctx, x, y, dir, k = 1) { const s = this.s * k; ctx.save(); ctx.translate(x, y); ctx.scale(-dir, 1); ctx.drawImage(this.canvas, -this.L*s, -this.U*s, this.L*2*s, (this.U+this.B)*s); ctx.restore(); }
}
// 故事關卡共用：每種怪只開一個繪圖環境，大小用縮放調（k＝相對於 h 的倍率）
const pool = {}; export const foeRig = (id, slot, imgs, h) => pool[id] ||= new FoeRig(id, imgs, h);

// 蝙蝠：12 格拍翅，翅膀從肩膀動、身體跟著反向浮沉；俯衝時收在半舉的位置
export function drawBat(ctx, IMG, h, a, dive) {
  const i = IMG.bat_fly; if (!i) return false; const k = dive ? 2 : Math.floor(a * 28.8) % 12, w = i.width / 4, H = i.height / 3, s = h / 300, bob = dive ? 0 : Math.cos(a * 15.08) * h * .035;
  ctx.drawImage(i, k % 4 * w, (k / 4 | 0) * H, w, H, -234.5 * s, -214 * s + bob, 474 * s, 372 * s); return true;
}
