// 布料網格：把一張圖切成細網格，固定端不動，風的波浪往末端傳，移動時末端慢半拍跟上。整張圖不縮放、不壓扁
// 區塊 R＝[固定點x,固定點y, 末端x,末端y, 半寬, 擺幅, 速度]（圖上座標）；半寬以外慢慢歸零
const NX = 26, NY = 30, PAD = 70, SZ = 1024; let gl, cv, loc, vb, ub, tex = new WeakMap(), bad = false; const pos = new Float32Array((NX + 1) * (NY + 1) * 2), sin = Math.sin, clamp = (v, a, b) => Math.min(b, Math.max(a, v));
function init() {
  cv = document.createElement('canvas'); cv.width = cv.height = SZ; gl = cv.getContext('webgl', { alpha: true, premultipliedAlpha: true, antialias: false, preserveDrawingBuffer: true }); if (!gl) return void (bad = true); cv.addEventListener('webglcontextlost', () => { bad = true; });
  const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); return o; }, p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, 'attribute vec2 p,u;varying vec2 v;void main(){v=u;gl_Position=vec4(p.x*2.-1.,1.-p.y*2.,0.,1.);}')); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, 'precision mediump float;varying vec2 v;uniform sampler2D t;void main(){gl_FragColor=texture2D(t,v);}')); gl.linkProgram(p); gl.useProgram(p);
  const u = new Float32Array(pos.length), ix = new Uint16Array(NX * NY * 6); let n = 0; for (let j = 0; j <= NY; j++) for (let i = 0; i <= NX; i++) { u[n++] = i / NX; u[n++] = j / NY; } n = 0; for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) { const a = j * (NX + 1) + i, b = a + NX + 1; ix.set([a, a + 1, b, a + 1, b + 1, b], n); n += 6; }
  loc = [gl.getAttribLocation(p, 'p'), gl.getAttribLocation(p, 'u')]; ub = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, ub); gl.bufferData(gl.ARRAY_BUFFER, u, gl.STATIC_DRAW); gl.enableVertexAttribArray(loc[1]); gl.vertexAttribPointer(loc[1], 2, gl.FLOAT, false, 0, 0); vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, pos.byteLength, gl.DYNAMIC_DRAW); gl.enableVertexAttribArray(loc[0]); gl.vertexAttribPointer(loc[0], 2, gl.FLOAT, false, 0, 0); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, ix, gl.STATIC_DRAW); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
}
function bind(img) { let t = tex.get(img); if (!t) { t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); tex.set(img, t); } else gl.bindTexture(gl.TEXTURE_2D, t); }
// 慣性鏈：走路、衝刺、落地時，越末端的節越慢跟上（圖面朝左，往前走布就往右後方拖）
function chain(b) {
  const S = b.cloth ||= { a: b.a, v: Array.from({ length: 6 }, () => [0, 0]) }, dt = clamp(b.a - S.a, 0, .05); if (b.a === S.a) return S.v; S.a = b.a;
  const tx = clamp((b.vx || 0) * (b.dir || 1), -700, 700) * .085, ty = clamp(-(b.vy || 0), -700, 700) * .05; let p = [tx, ty]; for (const v of S.v) { const k = 1 - Math.exp(-dt * 13); v[0] += (p[0] - v[0]) * k; v[1] += (p[1] - v[1]) * k; p = v; } return S.v;
}
export function cloth(c, img, x, y, w, h, R, b, gain = 1) {
  if (!img) return; if (!gl && !bad) init(); if (bad || w + PAD * 2 > SZ || h + PAD * 2 > SZ) return void c.drawImage(img, x, y, w, h);
  const V = chain(b), a = b.a || 0, wd = globalThis.WIND ?? 1; let n = 0;
  for (let j = 0; j <= NY; j++) for (let i = 0; i <= NX; i++) {
    const px = i / NX * w, py = j / NY * h; let dx = 0, dy = 0;
    for (const r of R) { const ex = r[2] - r[0], ey = r[3] - r[1], L = Math.hypot(ex, ey), ux = ex / L, uy = ey / L, qx = px - r[0], qy = py - r[1], t = clamp((qx * ux + qy * uy) / L, 0, 1.2); if (!t) continue; const s = (qy * ux - qx * uy) / r[4], e = clamp((Math.abs(s) - 1) / .6, 0, 1), k = (1 - e * e * (3 - 2 * e)) * Math.pow(t, 1.45); if (k < .001) continue;
      const f = r[6] || 1, T = a * 2.3 * f, wv = wd * r[5] * k * (sin(T - t * 3.1 - s * .9) + .38 * sin(T * 1.9 - t * 5.2 + s * 1.7) + .2 * sin(T * .43)), rp = wd * r[5] * k * .32 * sin(T * 1.25 - t * 4.2 - s * 2.4), z = Math.min(4.99, t * 4.2), m = z | 0, q = z - m, g = k * (r[7] ?? 1), vx = V[m][0] * (1 - q) + V[m + 1][0] * q, vy = V[m][1] * (1 - q) + V[m + 1][1] * q;
      dx += -uy * wv + ux * rp + vx * g; dy += ux * wv + uy * rp + vy * g; }
    pos[n++] = (px + dx * gain + PAD) / SZ; pos[n++] = (py + dy * gain + PAD) / SZ;
  }
  const W = Math.ceil(w + PAD * 2), H = Math.ceil(h + PAD * 2); gl.viewport(0, 0, SZ, SZ); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); bind(img); gl.bufferSubData(gl.ARRAY_BUFFER, 0, pos); gl.drawElements(gl.TRIANGLES, NX * NY * 6, gl.UNSIGNED_SHORT, 0); c.drawImage(cv, 0, 0, W, H, x - PAD, y - PAD, W, H);
}
