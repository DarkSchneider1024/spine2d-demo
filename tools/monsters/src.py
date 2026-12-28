import json
from pathlib import Path
from playwright.sync_api import sync_playwright
S=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome',headless=True); g=b.new_page(); g.goto('http://127.0.0.1:8768/index.html'); [g.wait_for_timeout(500) for _ in range(80) if not g.evaluate('!!(window.GAME&&GAME.mode==="title")')]
    d=g.evaluate("()=>{const I=API().IMG,o={};for(const k in I)if(I[k] instanceof HTMLImageElement)o[k]=decodeURIComponent(I[k].src.split('/art/')[1]?.split('?')[0]||'');return o}"); (S/'spn/src.json').write_text(json.dumps(d)); print(len(d),[k for k in d if not (S/'rec/art'/d[k]).exists()][:20], [k for k in d if k.startswith(('climb','siege','m_'))]); b.close()
