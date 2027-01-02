"""把 FoeRig 原本的動作（idle walk attack hit launch ko taunt）原樣放進骨架，叫 base/<名稱>。
FoeRig 兩個關鍵影格之間用 smoothstep 補間，剛好等於 Spine 的貝茲曲線 [t0+dt/3, v0, t0+2dt/3, v1]。另外每個插槽加上 dark 顏色，遊戲才能做原本的染色。
用法：python3 add_base.py <骨架.json> <mon.json> <名稱>"""
import json, sys
P, MJ, RIG = sys.argv[1:4]; J = json.load(open(P)); M = json.load(open(MJ))[RIG]
def conv(keys, fields, dflt):
    out = []
    for i, k in enumerate(keys):
        o = {'time': round(k.get('time', 0), 4)}
        for f, d in zip(fields, dflt): o[f] = k.get(f, d)
        if k.get('curve') == 'stepped': o['curve'] = 'stepped'
        elif i + 1 < len(keys):
            n = keys[i + 1]; t0, t1 = k.get('time', 0), n.get('time', 0); c = []
            for f, d in zip(fields, dflt): c += [round(t0 + (t1 - t0) / 3, 4), k.get(f, d), round(t0 + 2 * (t1 - t0) / 3, 4), n.get(f, d)]
            o['curve'] = c
        if not o['time']: del o['time']
        out.append(o)
    return out
for name, an in M['animations'].items():
    bones = {}
    for b, tl in an.get('bones', {}).items():
        o = {}
        if 'rotate' in tl: o['rotate'] = conv(tl['rotate'], ['value'], [0])
        if 'translate' in tl: o['translate'] = conv(tl['translate'], ['x', 'y'], [0, 0])
        if 'scale' in tl: o['scale'] = conv(tl['scale'], ['x', 'y'], [1, 1])
        bones[b] = o
    J['animations']['base/' + name] = {'bones': bones}
for s in J['slots']: s['dark'] = '000000'
json.dump(J, open(P, 'w'), ensure_ascii=False, separators=(',', ':')); print('base anims', [a for a in J['animations'] if a.startswith('base/')])
