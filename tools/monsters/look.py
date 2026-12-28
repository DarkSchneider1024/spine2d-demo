# 用法 look.py out.jpg [--thumb] id/動作... ：每個動作抽 6 格；--thumb 另存縮圖
import sys,io,base64
from playwright.sync_api import sync_playwright
from PIL import Image,ImageDraw,ImageFont
D='C:/GitRoot/CarrotStudio/spine2d-demo/assets/monsters/'; o=sys.argv[1]; th='--thumb' in sys.argv; L=[a for a in sys.argv[2:] if a[0]!='-']; F=ImageFont.truetype('C:/Windows/Fonts/msjh.ttc',15)
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome',headless=True); g=b.new_page(viewport={'width':1100,'height':620}); g.add_init_script("localStorage.setItem('spine-demo-mode','bone')"); er=[]; g.on('pageerror',lambda e:er.append(str(e)[:300])); g.on('console',lambda m:er.append(m.text[:200]) if m.type=='error' else None)
    g.goto('http://127.0.0.1:8769/index.html'); g.wait_for_function('window.VIEW&&VIEW.all',timeout=20000); g.wait_for_timeout(500); g.evaluate("document.querySelector('#app').style.gridTemplate='0px 1fr / 0px 1fr 0px';document.querySelectorAll('#cats,#list,#dock').forEach(e=>e.style.display='none');document.querySelector('#stage').style.gridArea='2/2'"); 
    ids=g.evaluate('VIEW.all.filter(m=>!m.off).map(m=>[m.id,m.a.map(a=>a.id)])'); A=dict(ids); jobs=[]
    for a in (L or [i for i,_ in ids]):
        i,_,x=a.partition('/'); jobs+=[(i,y) for y in ([x] if x else A[i])]
    rows=[]; last=None
    snap="([a,u])=>{VIEW.set(a,u);return VIEW.cv.toDataURL('image/png')}"
    for i,x in jobs:
        if i!=last: g.evaluate('([i])=>VIEW.pick(i)',[i]); last=i
        if th and x=='idle' or th and x=='walk' and 'idle' not in A[i] or th and i=='q_ladder' and x=='carry':
            im=Image.open(io.BytesIO(base64.b64decode(g.evaluate(snap,[x,0]).split(',')[1]))).convert('RGBA'); H=im.height; bg=Image.new('RGBA',im.size,(239,227,218,255)); a=im.copy(); c=im.crop((0,0,im.width,H-24)); bb=c.getbbox(); s=max(bb[2]-bb[0],(bb[3]-bb[1])*1.35)/2+10; cx=(bb[0]+bb[2])/2; cy=(bb[1]+bb[3])/2; q=Image.new('RGBA',(int(2*s),int(2*s/1.35)),(239,227,218,255)); q.alpha_composite(c.crop((max(0,bb[0]),bb[1],bb[2],bb[3])),(int(s-(bb[2]-bb[0])/2),int(s/1.35-(bb[3]-bb[1])/2))); q.resize((216,160),Image.LANCZOS).convert('RGB').save(D+i+'/thumb.webp',quality=86)
            if o=='-': continue
        if o=='-': continue
        r=[Image.open(io.BytesIO(base64.b64decode(g.evaluate(snap,[x,u]).split(',')[1]))).convert('RGBA') for u in (.02,.2,.38,.56,.74,.97)]; w=Image.new('RGB',(6*270+70,154),(247,239,232))
        for k,m in enumerate(r): m=m.resize((270,int(270*m.height/m.width)),Image.LANCZOS); w.paste(m,(70+k*270,0),m)
        d=ImageDraw.Draw(w); d.text((3,30),i,fill=0,font=F); d.text((3,52),x,fill=(140,28,36),font=F); d.line((0,153,1700,153),fill=(200,180,170)); rows.append(w)
    if rows: O=Image.new('RGB',(rows[0].width,154*len(rows))); [O.paste(w,(0,154*k)) for k,w in enumerate(rows)]; O.save(o,quality=85)
    print(len(rows),'ERR',er[:5]); b.close()
