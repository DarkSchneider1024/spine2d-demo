"""動作修正：拿斧頭、匕首的狼人出手時武器要朝前砍／刺，不要一直豎著。
在 wind 後半把前臂連武器轉向前方，act 維持，recover 轉回來。用法：python3 fix_swing.py <werewolf.json> 種類:角度 ...（例：whx:75 asn:90）"""
import json, sys, copy
P = sys.argv[1]; J = json.load(open(P)); A = J['animations']
def val(keys, t):
    if not keys: return 0.0
    ts = [k.get('time', 0) for k in keys]; vs = [k.get('value', 0) for k in keys]
    if t <= ts[0]: return vs[0]
    for i in range(1, len(ts)):
        if t <= ts[i]: u = (t - ts[i - 1]) / (ts[i] - ts[i - 1]); return vs[i - 1] + (vs[i] - vs[i - 1]) * u
    return vs[-1]
def dur(an):
    m = 0
    for tl in an.get('bones', {}).values():
        for ks in tl.values():
            for k in ks: m = max(m, k.get('time', 0))
    return m
def apply(name, src, off):
    an = copy.deepcopy(A.get(src) or A[src.split('/')[-1]]); B = an.setdefault('bones', {}).setdefault('arm_b2', {}); old = B.get('rotate', []); D = dur(an) or 1
    ts = sorted(set([k.get('time', 0) for k in old] + [round(D * i / 20, 4) for i in range(21)]))
    B['rotate'] = [{**({'time': t} if t else {}), 'value': round(val(old, t) + off(t / D), 3)} for t in ts]; A[name] = an
ease = lambda u: u * u * (3 - 2 * u)
for arg in sys.argv[2:]:
    k, deg = arg.split(':'); deg = float(deg)
    for pre in ('', 'throw_'):
        if pre and f'{k}/throw_wind' not in A: continue
        apply(f'{k}/{pre}wind', f'{k}/{pre}wind' if f'{k}/{pre}wind' in A else 'wind', lambda u: deg * ease(max(0, (u - .5) / .5)))
        apply(f'{k}/{pre}act', f'{k}/{pre}act' if f'{k}/{pre}act' in A else 'act', lambda u: deg)
        apply(f'{k}/{pre}recover', f'{k}/{pre}recover' if f'{k}/{pre}recover' in A else 'recover', lambda u: deg * (1 - ease(u)))
json.dump(J, open(P, 'w'), ensure_ascii=False, separators=(',', ':')); print('ok', sorted(a for a in A if '/' in a))
