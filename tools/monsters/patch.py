# 從 v66 複製程式到 rec，再接上錄影點
import shutil,re,sys
from pathlib import Path
S=Path(sys.argv[1]); V=S/'v66'; R=S/'rec'
for f in [*V.glob('*.js'),*V.glob('*.html')]: shutil.copy(f,R/f.name)
for d in ('pose','drake','bone','mon','gear','stage','front','walk'):
    if (V/'art'/d).exists(): shutil.copytree(V/'art'/d,R/'art'/d,dirs_exist_ok=True)
def sub(n,pairs):
    p=R/n; t=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert t.count(a)==1,(n,a[:50],t.count(a)); t=t.replace(a,b)
    p.write_text(t,encoding='utf-8')
sub('foes.js',[('draw(ctx, x, y, dir, k = 1) {','draw(ctx, x, y, dir, k = 1) { if (globalThis.REC?.on) return REC.rig(this, ctx, x, y, dir, k);'),('render(tint, bare) {','render(tint, bare) { this.bare = bare; if (globalThis.REC?.on) return;')])
sub('cloth.js',[('NX = 26, NY = 30','NX = 8, NY = 10'),('  const W = Math.ceil(w + PAD * 2)','  if (globalThis.REC?.on) return REC.cloth(c, img, x, y, w, h, pos, PAD, SZ, NX, NY);\n  const W = Math.ceil(w + PAD * 2)')])
sub('dragon.js',[('    if (!img) return; const n = o.length - 1, W = img.width','    if (!img) return; if (globalThis.REC?.on) return REC.strip(ctx, o, H, len, flip, img); const n = o.length - 1, W = img.width')])
sub('siege.js',[('  return { mk, laneOf,','  return { snap, ladder, foe, field, drawFoe, drawBoss, drawLadder, drawCarry, E, mk, laneOf,')])
p=R/'game.js'; t=p.read_text(encoding='utf-8'); t+='\nwindow.API = () => ({ IMG, META, ctx, beasts, spawn, updFoe, updBoss, drawFoe, drawBoss, makeBoss, fallen, G, foeBox });\n'; p.write_text(t,encoding='utf-8')
print('ok')
