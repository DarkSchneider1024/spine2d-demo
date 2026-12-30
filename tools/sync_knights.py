# python tools/sync_knights.py <製作工作區>：把《圓桌騎士》遊戲與說故事的骨架轉成官方播放器格式，放進 assets/<角色>/
import sys,json,shutil,numpy as np
from pathlib import Path
from PIL import Image
S=Path(sys.argv[1]); A=Path(__file__).resolve().parent.parent/'assets'
def atlas(name,size,r): return f'{name}.webp\nsize:{size[0]},{size[1]}\nfilter:Linear,Linear\npma:true\n'+''.join(f'{k}\nbounds:{x},{y},{w},{h}\n' for k,(x,y,w,h) in r.items())
def put(n,j,at): (A/n/f'{n}.json').write_text(json.dumps(j,ensure_ascii=False,separators=(',',':')),encoding='utf8',newline='\n'); (A/n/f'{n}.atlas').write_text(at,encoding='utf8',newline='\n')
for c,n in dict(ar='arthur',gw='guinevere',ka='kay',ly='lynette',pe='pellinore',tr='tristan',me='merlin',ni='nimue',yo='boy').items():
    d=S/'c/gout'/c; (A/n).mkdir(exist_ok=True); j=json.loads((d/f'{n}.json').read_text(encoding='utf8')); at=(d/f'{n}.atlas').read_text(encoding='utf8'); shutil.copyfile(d/f'{n}.webp',A/n/f'{n}.webp')
    j['animations'].pop('pull',None)      # 拔劍要靠遊戲裡的石頭與劍對位，單獨播沒有意義
    if n=='boy':      # 頭身比和遊戲一致
        for b in j['bones']:
            if b['name']=='head': b['scaleX']=b['scaleY']=.56
    if n=='kay':      # 平常空手，不拿便當；脖子圖清掉側臉舊下巴
        for s in j['slots']:
            if s['name']=='lunch': s.pop('attachment',None)
        for a in('idle','walk','look'):
            for s in('grip-B','hand-B'): j['animations'][a]['slots'].pop(s,None)
        L=at.split('\n'); x,y,w,h=map(int,L[L.index('neck_royal')+1][7:].split(',')); m=np.array(Image.open(d/'kay.webp').convert('RGBA')); m[y:y+50,x:x+w]=m[y+50,x:x+w][None]; Image.fromarray(m).save(A/n/'kay.webp','WEBP',quality=92,method=4,exact=True)
    put(n,j,at)
for n,p in dict(dragon='g/game/chars',horse='g/game/chars',ector='film/game/chars').items():
    (A/n).mkdir(exist_ok=True); j=json.loads((S/p/f'{n}.json').read_text(encoding='utf8')); t=j.pop('atlas'); j={'skeleton':{'hash':n,'spine':'4.2.43','x':0,'y':0,'width':2000,'height':2000},**{k:v for k,v in j.items() if k!='skeleton'}}
    im=Image.open(S/p/f'{n}.webp').convert('RGBA'); assert list(im.size)==list(t['size']),(n,im.size,t['size']); a=np.array(im).astype(int); print(n,'預乘' if (a[...,:3].max(2)<=a[...,3]+12).mean()>.999 else '非預乘',(a[...,:3].max(2)<=a[...,3]+12).mean())
    shutil.copyfile(S/p/f'{n}.webp',A/n/f'{n}.webp'); put(n,j,atlas(n,t['size'],t['r']))
(A/'knights').mkdir(exist_ok=True)
for n in 'lady lady_empty npc_farmer npc_girl npc_elder npc_guard npc_lady'.split(): shutil.copyfile(S/'g/game/art'/f'{n}.webp',A/'knights'/f'{n}.webp')
