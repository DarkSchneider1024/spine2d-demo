from playwright.sync_api import sync_playwright
from PIL import Image
D='C:/GitRoot/CarrotStudio/spine2d-demo/assets/monsters/'
import os
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome',headless=True); g=b.new_page(viewport={'width':900,'height':900})
    for k in('hong','kf','fd'):
        g.goto(f'http://127.0.0.1:8769/hong.html?who={k}'); g.wait_for_timeout(3500); r=g.evaluate("(()=>{const r=document.getElementById('stage').getBoundingClientRect();return [r.x,r.y,r.width,r.height]})()"); g.evaluate("document.querySelectorAll('#home,#name,#dock').forEach(e=>e.style.visibility='hidden')"); g.screenshot(path='spn/h.png')
        im=Image.open('spn/h.png').convert('RGB').crop([int(r[0]),int(r[1]),int(r[0]+r[2]),int(r[1]+r[3])]); bg=Image.new('RGB',im.size,im.getpixel((5,5)))
        from PIL import ImageChops
        bb=ImageChops.difference(im,bg).convert('L').point(lambda v:255*(v>16)).getbbox(); h=bb[3]-bb[1]; cx=(bb[0]+bb[2])//2; ch=int(h*.5); cw=int(ch*1.35); os.makedirs(D+k,exist_ok=True); (lambda q:(q.paste(im,(300,0)),q)[1])(Image.new('RGB',(im.width+600,im.height),im.getpixel((5,5)))).crop((300+cx-cw//2,bb[1]-6,300+cx+cw//2,bb[1]-6+ch)).resize((216,160),Image.LANCZOS).save(D+k+'/thumb.webp',quality=86); print(k,bb)
    b.close()
w=[Image.open(D+k+'/thumb.webp') for k in('hong','kf','fd','king','q_ladder','dtail','wolf')]; o=Image.new('RGB',(216*7,160)); [o.paste(x,(216*i,0)) for i,x in enumerate(w)]; o.save('spn/th.png')
