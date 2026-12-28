# 複製到示範站、產生目錄 monsters.json。用法 python site.py <示範站>
import sys,json,shutil
from pathlib import Path
S=Path(__file__).resolve().parents[1]; D=Path(sys.argv[1]); O=D/'assets/monsters'; O.mkdir(parents=True,exist_ok=True)
C=[('boss1','一周目 BOSS',[('knight','惡魔騎士','序章'),('werewolf','獵人首領','第一章　第一型態'),('dire','血月巨狼','第一章　第二型態'),('king','骷髏王','第二章　第一型態'),('king2','骨刺骷髏王','第二章　第二型態'),('elder','長老哥布林','第三章'),('troll','守橋巨魔王','第四章　第一型態'),('colossus','熔岩石橋巨魔','第四章　第二型態'),('demon1','血月伯爵','終章　第一型態'),('demon2','血翼魔','終章　第二型態'),('demon3','赤月真身','終章　最終型態')]),
('boss2','二周目 BOSS',[('drake','金月龍','第一個王'),('dtail','血月魔龍的龍尾','龍尾關'),('q_front','血月魔龍　正面','正面對決'),('demon4','血月魔龍','最終 BOSS')]),
('siege','圍城',[('q_ladder','梯子','扛、架、爬、斷'),('q_gob','哥布林','扛梯、爬梯'),('q_bone','骷髏','爬梯、丟骨頭'),('q_wolf','狼人','爬梯'),('q_mage','哥布林法師','彈幕'),('q_troll','攻城巨魔','丟石頭'),('q_bat','血蝠','飛行'),('q_beast','血月攻城獸','圍城 BOSS')]),
('forest','森林',[('wolf','狼人','近戰'),('whx','飛斧狼人','丟斧頭'),('wxb','弩手狼人','遠距離'),('wtk','盾衛狼人','肉盾'),('wcl','鉤爪狼人','快速連擊')]),
('crypt','墓園',[('bone','骷髏','近戰、丟骨頭'),('arch','骸骨弓手','遠距離'),('axe','骸骨斧兵','重攻擊'),('bsw','骸骨劍客','快速連擊'),('bird','骨頭鳥','飛行'),('horse','骨頭馬','衝撞')]),
('mine','礦坑',[('gob','哥布林','近戰'),('gobb','炸彈哥布林','丟炸彈'),('gred','紅帽哥布林','快速連擊'),('gmage','哥布林法師','遠距離'),('gxb','弩手哥布林','遠距離'),('grider','哥布林狼騎','衝撞'),('giant','巨大哥布林','重攻擊')]),
('fort','要塞與其他',[('soldier','長槍兵','近戰'),('brute','巨魔','重攻擊'),('tank','鐵甲巨魔','肉盾'),('asn','刺客狼人','快速連擊'),('bat','血蝠','飛行'),('wraith','幽靈','飛行')])]
out=[];miss=[]
for i,n,L in C:
    q=[]
    for k,a,b in L:
        m=S/'spn/man'/f'{k}.json'; ok=(S/'spn/out'/k/f'{k}.json').exists() and m.exists()
        if not ok: miss.append(k); q.append(dict(id=k,n=a,s='圖還在製作',off=1)); continue
        shutil.copytree(S/'spn/out'/k,O/k,dirs_exist_ok=True); q.append(dict(id=k,n=a,s=b,**({'cut':1} if k=='dtail' else {'air':1} if k in('q_ladder','bird','bat','wraith','q_bat') else {}),a=[dict(id=x,**y) for x,y in json.loads(m.read_text(encoding='utf-8'))['anims'].items()]))
    out.append(dict(id=i,n=n,l=q))
(O/'monsters.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')),encoding='utf-8'); print(sum(len(c['l']) for c in out),'隻',sum(len(x.get('a',[])) for c in out for x in c['l']),'個動作；缺',miss)
