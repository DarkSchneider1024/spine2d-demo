# python cap.py <埠> 種類:名稱 ...  → spn/raw/<id>.json
import sys,json,time
from playwright.sync_api import sync_playwright
from pathlib import Path
S=Path(__file__).resolve().parents[1]; O=S/'spn/raw'; O.mkdir(exist_ok=True); L=sys.argv[1:]
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome',headless=True); g=b.new_page(viewport={'width':1280,'height':720}); er=[]
    g.on('pageerror',lambda e:er.append(str(e)[:300]))
    g.goto('http://127.0.0.1:8768/index.html'); [g.wait_for_timeout(500) for _ in range(80) if not g.evaluate('!!(window.GAME&&GAME.mode==="title")')]
    n=-1
    for _ in range(60):   # 等所有圖都載完（數量連續不變）才開始錄
        m=g.evaluate("Object.keys(API().IMG).length"); k=k+1 if m==n else 0; n=m
        if k>=6: break
        g.wait_for_timeout(300)
    print('圖',n)
    g.evaluate("""()=>{ GAME.test=1; window.requestAnimationFrame=()=>0; }"""); g.wait_for_timeout(100)
    for f in ('rec.js','sim.js'): g.evaluate((S/'spn'/f).read_text(encoding='utf-8')+';0')
    g.evaluate('REC.init()'); kinds={x.split(':')[0] for x in L}
    if 'siege' in kinds: g.evaluate("""()=>{ const G=GAME; G.chapter(G.CHAPTERS.findIndex(c=>/圍城/.test(c.n))); (G.heard||={}).q=1; if(!G.siege.S) G.siege.begin(100); }""")
    else: g.evaluate("""()=>{ GAME.loadGame({room:'w4',x:300,y:600,flags:{},max:100,heard:{w4:1}}); GAME.mode='play'; }""")
    for x in L:
        t=time.time(); k,n=x.split(':'); i=n if k!='siege' else 'q_'+n
        try:
            js=f"SIM.foe('{n}')" if k=='foe' else f"SIM.siege('{n}')" if k=='siege' else (f"SIM.boss('demon',{n[-1]})" if n.startswith('demon') else f"SIM.boss('{n}')")
            s=g.evaluate('()=>JSON.stringify('+js+')'); (O/f'{i}.json').write_text(s,encoding='utf-8'); d=json.loads(s); print(i,len(s)//1024,'KB',round(time.time()-t,1),'s',{a:len(v['F']) for a,v in d.items()},flush=True)
        except Exception as e: print(i,'失敗',str(e)[:500],flush=True)
    print('沒收的圖',g.evaluate('Object.keys(REC.miss)'),'ERR',er[:5]); b.close()
