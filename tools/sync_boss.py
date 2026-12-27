"""把遊戲的大王、血月惡魔、小怪（程式與部件圖）同步到展示頁。用法：sync_boss.py <hong-plaza 遊戲夾>"""
import json, shutil, sys
from pathlib import Path
G = Path(sys.argv[1]); R = Path(__file__).resolve().parent.parent; L = R/'lib/boss'; A = R/'assets/boss'
for d in (L, A/'mon', A/'gear', A/'mob'): d.mkdir(parents=True, exist_ok=True)
for f in ('kin.js', 'cloth.js', 'walk.js', 'foes.js', 'beasts.js'):
    s = (G/f).read_text('utf8').replace("fetch('art/bone/bone.json'", "fetch('assets/boss/bone.json'").replace("fetch('art/mon/mon.json'", "fetch('assets/boss/mon/mon.json'")
    (L/f).write_text(s, 'utf8', newline='\n')
B = json.loads((G/'art/bone/bone.json').read_text('utf8')); M = json.loads((G/'art/meta.json').read_text('utf8')); S = json.loads((G/'art/stage/stage.json').read_text('utf8'))
dump = lambda p, o: p.write_text(json.dumps(o, separators=(',', ':')), 'utf8')
dump(A/'bone.json', B); dump(A/'knight.json', {'m': M['knight'], 'w': M['walk']['knight']}); dump(A/'mob/mob.json', {'soldier': M['walk']['soldier'], 'dm': S['dm']})
n = 0
def cp(a, b):
    global n
    shutil.copy(a, b); n += 1
for k in [*B, *(x + '_d' for x in ('h_fu', 'h_fl', 'h_bu', 'h_bl', 'b_wing', 'w_fl', 'w_hl', 'd_fl', 'd_hl'))]:
    if (p := G/f'art/bone/{k}.webp').exists(): cp(p, A/f'{k}.webp')
for k in ('k_cape', 'k_top', 'k_leg_f', 'k_leg_b'): cp(G/f'art/{k}.webp', A/f'kt_{k}.webp')
for d in ('mon', 'gear'):
    for p in (G/'art'/d).iterdir(): cp(p, A/d/p.name)
for k in ('s_top', 's_leg_far', 's_leg_near', 's_wind', 's_thrust', 'bat_fly', 'wraith'): cp(G/f'art/{k}.webp', A/f'mob/{k}.webp')
for p in (G/'art/stage').glob('dm_*.webp'): cp(p, A/'mob'/p.name)
cp(G/'art/stage/atk_gash.webp', A/'atk_gash.webp'); cp(G/'art/stage/it_bomb.webp', A/'mob/it_bomb.webp'); print(n, '張')
