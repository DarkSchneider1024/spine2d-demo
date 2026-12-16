"""Pull the eye/brow deforms of the Inochi2D 紅 into a small JSON for the Spine build.  Read-only on the .inp.
Params: Eye:: Blink (閉眼), Expr:: 上吊眼 (眼睛變大), Eye:: Jelly (果凍眼, value at +1), Eye:: Look (iris shift).
Vertices are in Inochi head space (y down); deforms are offsets at param = +1.
  python3 ino_eye_fields.py <hong.inp> <ino_eye_layers.json> <out.json>"""
import json, struct, sys, numpy as np
b = open(sys.argv[1], 'rb').read(); n = struct.unpack('>I', b[8:12])[0]; j = json.loads(b[12:12 + n])
place = json.load(open(sys.argv[2]))
nodes = {}
def walk(nd, off=np.zeros(2)):
    t = np.array(nd.get('transform', {}).get('trans', [0, 0, 0])[:2], float); w = off + t
    nodes[nd['uuid']] = (nd, w)
    for c in nd.get('children', []): walk(c, w)
walk(j['nodes'])
PART = {'眼白': 'sclera', '虹膜': 'iris', '眼高光': 'hi', '下睫毛': 'lower_lash', '上眼影紅尾': 'wing', '上睫毛': 'upper_lash', '右眉': 'brow', '左眉': 'brow'}
def side(nm): return 'R' if nm.endswith('_R') or '右' in nm else 'L'
KEY = {'Eye:: Blink': 'blink', 'Expr:: 上吊眼': 'big', 'Eye:: Jelly': 'jelly', 'Eye:: Look': 'look'}
out = {'S': place['S'], 'off': place['off'], 'parts': {}, 'opacity': {}}
for p in j['param']:
    key = KEY.get(p['name'])
    if not key: continue
    for bd in p['bindings']:
        nd, w = nodes[bd['node']]; nm = nd['name']
        part = next((v for k, v in PART.items() if k in nm), None)
        if not part: continue
        name = f'{part}_{side(nm)}'
        e = out['parts'].setdefault(name, {'verts': (np.array(nd['mesh']['verts']).reshape(-1, 2) + w).round(3).ravel().tolist()})
        if key == 'look':          # 3x3 grid; corner [2][1] = x+1, [1][2] = y+1 (pure shifts)
            e['look_x'] = np.array(bd['values'][2][1]).reshape(-1, 2).mean(0).round(3).tolist()
            e['look_y'] = np.array(bd['values'][1][2]).reshape(-1, 2).mean(0).round(3).tolist()
        elif bd['param_name'] == 'deform':
            e[key] = bd['values'][-1][0]
        elif bd['param_name'] == 'opacity':
            out['opacity'].setdefault(key, {})[name] = [bd['values'][0][0], bd['values'][-1][0]]
json.dump(out, open(sys.argv[3], 'w'), separators=(',', ':'))
print({k: [x for x in v if x != 'verts'] for k, v in out['parts'].items()}, out['opacity'])
