"""把遊戲的大王骨架（kin.js、cloth.js、walk.js 與部件圖）同步到展示頁。用法：sync_boss.py <hong-plaza 遊戲夾>"""
import json, re, shutil, sys
from pathlib import Path
G = Path(sys.argv[1]); R = Path(__file__).resolve().parent.parent; L = R/'lib/boss'; A = R/'assets/boss'
L.mkdir(parents=True, exist_ok=True); A.mkdir(parents=True, exist_ok=True)
for f in ('kin.js', 'cloth.js', 'walk.js'):
    s = (G/f).read_text('utf8').replace("fetch('art/bone/bone.json'", "fetch('assets/boss/bone.json'"); (L/f).write_text(s, 'utf8', newline='\n')
B = json.loads((G/'art/bone/bone.json').read_text('utf8')); B = {k: v for k, v in B.items() if not re.match(r'(b|w|g)_', k)}
B = {k: v for k, v in B.items() if k in B and (G/f'art/bone/{k}.webp').exists() or k.endswith(('_al', '_ar', '_arm'))}
M = json.loads((G/'art/meta.json').read_text('utf8')); (A/'bone.json').write_text(json.dumps(B, separators=(',', ':')), 'utf8'); (A/'knight.json').write_text(json.dumps({'m': M['knight'], 'w': M['walk']['knight']}, separators=(',', ':')), 'utf8')
n = 0
for k in [*B, 'h_fu_d', 'h_fl_d', 'h_bu_d', 'h_bl_d', 'd_fl_d', 'd_hl_d']:
    p = G/f'art/bone/{k}.webp'
    if p.exists(): shutil.copy(p, A/f'{k}.webp'); n += 1
for k in ('k_cape', 'k_top', 'k_leg_f', 'k_leg_b'): shutil.copy(G/f'art/{k}.webp', A/f'kt_{k}.webp')
shutil.copy(G/'art/stage/atk_gash.webp', A/'atk_gash.webp'); print(n, '張')
