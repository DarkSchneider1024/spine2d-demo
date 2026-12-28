# 錄影 → Spine 4.2 骨架（json＋atlas＋webp）。用法 python build.py <輸出資料夾> [id...]
import sys,json,math,hashlib
from pathlib import Path
from PIL import Image
import numpy as np
S=Path(__file__).resolve().parents[1]; ART=S/'rec/art'; RAW=S/'spn/raw'; OUT=Path(sys.argv[1]); OUT.mkdir(parents=True,exist_ok=True)
MON=json.loads((ART/'mon/mon.json').read_text(encoding='utf-8')); SRC=json.loads((S/'spn/src.json').read_text(encoding='utf-8')); FPS=30
def dec(M):  # 畫布矩陣 → Spine（y 向上）旋轉、縮放、斜切
    a,b,c,d,e,f=M; A,C,B,D=a,-b,-c,d; X,Y=e,-f; sx=math.hypot(A,C); r=math.degrees(math.atan2(C,A)); det=A*D-B*C; sy=math.hypot(B,D)*(1 if det>=0 else -1); sh=math.degrees(math.atan2(D,B))-90-r if sy else 0
    if det<0: sh+=180
    sh=(sh+180)%360-180; return [X,Y,r,sx,sy,sh]
def lerpM(p,q,u): return [x*(1-u)+y*u for x,y in zip(p,q)]
def reduce(ts,vs,tol):  # Douglas-Peucker（每個通道的誤差都要小於 tol）
    keep={0,len(ts)-1}; st=[(0,len(ts)-1)]
    V=np.asarray(vs,float); T=np.asarray(ts,float)
    while st:
        i,j=st.pop()
        if j-i<2: continue
        u=((T[i+1:j]-T[i])/(T[j]-T[i]))[:,None]; e=np.abs(V[i+1:j]-(V[i]*(1-u)+V[j]*u)).max(1); k=int(e.argmax())
        if e[k]>tol: k+=i+1; keep.add(k); st+=[(i,k),(k,j)]
    return sorted(keep)
def ear(p):
    n=len(p); ix=list(range(n)); area=sum(p[i][0]*p[(i+1)%n][1]-p[(i+1)%n][0]*p[i][1] for i in range(n)); s=1 if area>0 else -1; out=[]; cr=lambda a,b,c:((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))*s
    g=0
    while len(ix)>3 and g<500:
        g+=1
        for k in range(len(ix)):
            a,b,c=ix[k-1],ix[k],ix[(k+1)%len(ix)]
            if cr(p[a],p[b],p[c])<=0: continue
            if any(cr(p[a],p[b],p[q])>=0 and cr(p[b],p[c],p[q])>=0 and cr(p[c],p[a],p[q])>=0 for q in ix if q not in(a,b,c)): continue
            out+=[a,b,c]; ix.pop(k); break
        else: break
    return out+ix[:3]
def cliprect(poly,w,h):
    def cut(P,f,g):
        o=[]
        for i in range(len(P)):
            a,b=P[i-1],P[i]
            if f(b):
                if not f(a): o.append(g(a,b))
                o.append(b)
            elif f(a): o.append(g(a,b))
        return o
    ix=lambda x:lambda a,b:[x,a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0])]; iy=lambda y:lambda a,b:[a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]),y]
    for f,g in((lambda p:p[0]>=0,ix(0)),(lambda p:p[0]<=w,ix(w)),(lambda p:p[1]>=0,iy(0)),(lambda p:p[1]<=h,iy(h))): poly=cut(poly,f,g) if poly else poly
    return poly
R=lambda v,n=2:round(float(v),n)
def build(i):
    raw=json.loads((RAW/f'{i}.json').read_text(encoding='utf-8')); order=[]; info={}; imgs={}; anims={}; man={}
    def att(it):  # 附件名稱＋第一次看到時建立
        if 'rig' in it: k='R|'+it['n']; 
        elif 'grid' in it: k='G|'+it['n']
        else: k=f"I|{it['n']}|{it.get('s') or ''}|{it.get('p') or ''}"
        if k not in imgs: imgs[k]=dict(it=it,name=it['n'].split('kn_')[-1]+('' if not(it.get('s') or it.get('p')) else '_'+hashlib.md5(k.encode()).hexdigest()[:4]))
        return k
    for A in raw.values():
        for f in A['F']:
            for it in f:
                if 'rig' in it: it['bones']=[[m[0],m[1],-m[2],-m[3],m[4],m[5]] for m in it['bones']]
    seqs={}
    for an,A in raw.items():
        F=[f for f in A['F']]; n=len(F); tr=[]  # 每格 {slot:item}
        if A.get('loop') and A['loop']>1 and n>A['loop']+10: bl=A['loop']; 
        else: bl=0
        for f in F:
            pos=-1; d={}; cnt={}
            for it in f:
                if it['a']<=.01: continue
                base=('R:'+it['sl']) if 'rig' in it else it['n']+('+' if it.get('add') else ''); 
                if 'rig' in it: base+=f"#{sum(1 for z in d if z.startswith(base))//1}" if any(z.split('~')[0]==base for z in d) else ''
                c=next((q for q in range(pos+1,len(order)) if order[q].split('~')[0]==base and order[q] not in d),None)
                if c is None:
                    c=pos+1; nm=base; z=1
                    while nm in order: z+=1; nm=f'{base}~{z}'
                    order.insert(c,nm); info[nm]=dict(add=it.get('add',0))
                pos=c; d[order[c]]=it
            tr.append(d)
        # 記下目前順序裡的 pos 會隨插入改變，名稱才是準的
        if bl:
            N=n-bl
            for q in range(bl):
                u=q/bl
                for s,it in tr[q].items():
                    o=tr[N+q].get(s)
                    if not o or att(o)!=att(it): continue
                    if 'rig' in it: it['bones']=[lerpM(a,b,u) for a,b in zip(o['bones'],it['bones'])]
                    else:
                        it['M']=lerpM(o['M'],it['M'],u)
                        if 'v' in it: it['v']=lerpM(o['v'],it['v'],u)
            tr=tr[:N]
        if A.get('loop'): tr=tr+[tr[0]]
        seqs[an]=tr; man[an]=dict(n=A['n'],loop=1 if A.get('loop') else 0,d=R((len(tr)-1)/FPS))
    bones=[{'name':'root'}]; bidx={}; slots=[]; skin={}; setup={}; first=next(iter(seqs)); f0={}
    for an,tr in seqs.items():
        for d in tr:
            for s,it in d.items(): f0.setdefault(s,(an,it))
    def bone(nm,M):
        if nm in bidx: return
        X=dec(M); bidx[nm]=len(bones); setup[nm]=X; bones.append(dict(name=nm,parent='root',x=R(X[0]),y=R(X[1]),rotation=R(X[2],3),scaleX=R(X[3],5),scaleY=R(X[4],5),shearY=R(X[5],3)))
    def rigb(s,it): return [f"{'' if '#' not in s else s.split('#')[1].split('~')[0]+'_'}{b['name']}" for b in MON[it['rig']]['bones']]
    rigbones={}
    for s in order:
        an,it=f0[s]; 
        if 'rig' in it:
            tag=('2_' if ('#' in s or '~' in s) else ''); nm=[tag+'r_'+b['name'] for b in MON[it['rig']]['bones']]; rigbones[s]=nm
            for n_,M in zip(nm,it['bones']): bone(n_,M)
            b=nm[next(k for k,b in enumerate(MON[it['rig']]['bones']) if b['name']==it['sl'])]
        else: b='b_'+s; bone(b,it['M'])
        sl=dict(name=s,bone=b)
        if an==first and s in seqs[first][0]: sl['attachment']=imgs[att(it)]['name']
        else: att(it)
        if info[s]['add']: sl['blend']='additive'
        slots.append(sl); skin[s]={}
    gridbase={}
    def mk(s,it):
        a=imgs[att(it)]['name']
        if a in skin[s]: return a
        if 'rig' in it:
            q=MON[it['rig']]['skin'][it['sl']][it['an']]; nm=rigbones[s]
            if q.get('type')=='mesh':
                v=[];k=0;src=q['vertices']
                while k<len(src):
                    c=int(src[k]);k+=1;v.append(c)
                    for _ in range(c): v+=[bidx[nm[int(src[k])]],R(src[k+1]),R(src[k+2]),R(src[k+3],4)];k+=4
                e=dict(type='mesh',uvs=[R(x,5) for x in q['uvs']],triangles=q['triangles'],vertices=v,hull=max(3,q.get('hull') or 0),width=100,height=100)
            else: e=dict(x=q.get('x',0),y=q.get('y',0),width=q['width'],height=q['height'])
        elif 'grid' in it:
            nx,ny=it['grid']; uv=[];tri=[]
            for j in range(ny+1):
                for x in range(nx+1): uv+=[R(x/nx,4),R(j/ny,4)]
            for j in range(ny):
                for x in range(nx): o=j*(nx+1)+x; tri+=[o,o+1,o+nx+1,o+1,o+nx+2,o+nx+1]
            v=[(-c if k%2 else c) for k,c in enumerate(it['v'])]; gridbase[(s,a)]=v; e=dict(type='mesh',uvs=uv,triangles=tri,vertices=[R(x,1) for x in v],hull=2*(nx+ny),width=R(it['w']),height=R(it['h']))
        elif 'p' in it:
            w,h=it['w'],it['h']; P=cliprect([list(p) for p in it['p']],w,h)
            if len(P)<3: P=[[0,0],[1,0],[0,1]]
            e=dict(type='mesh',uvs=[R(c,5) for x,y in P for c in(x/w,y/h)],triangles=ear(P),vertices=[R(c) for x,y in P for c in(x-w/2,h/2-y)],hull=len(P),width=R(w),height=R(h))
        else: e=dict(width=R(it['w']),height=R(it['h']))
        if a!=s: e['path']=a
        e.setdefault('path',a); skin[s][a]=e; return a
    kb=0
    for an,tr in seqs.items():
        ts=[k/FPS for k in range(len(tr))]; B={}; SL={}; DF={}; lo=[1e9,1e9]; hi=[-1e9,-1e9]; chans={}
        for s in order:
            ats=[]; al=[]; defs={}
            for k,d in enumerate(tr):
                it=d.get(s); a=mk(s,it) if it else None
                if not ats or ats[-1][1]!=a: ats.append((k,a))
                if it:
                    al.append((k,it['a']))
                    if 'rig' in it:
                        for n_,M in zip(rigbones[s],it['bones']): chans.setdefault(n_,{})[k]=M
                    else: chans.setdefault('b_'+s,{})[k]=it['M']
                    if 'grid' in it: defs.setdefault(a,[]).append((k,[-c if q%2 else c for q,c in enumerate(it['v'])]))
            st=next((z.get('attachment') for z in slots if z['name']==s),None); e={}
            if len(ats)>1 or ats[0][1]!=st: e['attachment']=[dict(time=R(k/FPS,4),name=a) for k,a in ats]
            if any(v<.99 for _,v in al):
                kk=reduce([k for k,_ in al],[[v] for _,v in al],.02); e['alpha']=[dict(time=R(al[q][0]/FPS,4),value=al[q][1]) for q in kk]
            if e: SL[s]=e
            for a,L in defs.items():
                b=np.asarray(gridbase[(s,a)]); L2=[(k,np.asarray(v)-b) for n_,(k,v) in enumerate(L) if n_%2==0 or n_==len(L)-1]
                if max(np.abs(v).max() for _,v in L2)<.3: continue
                kk=reduce([k for k,_ in L2],[v for _,v in L2],.8) if len(L2)>1 else [0]
                DF.setdefault(s,{})[a]={'deform':[dict(time=R(L2[q][0]/FPS,4),vertices=[R(x,1) for x in L2[q][1]]) for q in kk]}
        for n_,mm in chans.items():
            ks=sorted(mm); X=[dec(mm[k]) for k in ks]; s0=setup[n_]; step=set()
            for q in range(1,len(X)):
                if X[q][4]*X[q-1][4]<0 or abs((X[q][2]-X[q-1][2]+180)%360-180)>100: step.add(q-1)
                for c in(2,5): X[q][c]=X[q-1][c]+((X[q][c]-X[q-1][c]+180)%360-180)
            for c in(2,5):
                sh=round((X[0][c]-s0[c])/360)*360
                for x in X: x[c]-=sh
            size=max(1,100*max(abs(s0[3]),abs(s0[4])))
            def tl(name,idx,f,tol,dflt):
                V=[[f(x,c) for c in idx] for x in X]
                if all(abs(v-dflt)<1e-3 for r in V for v in r): return
                cuts=[-1,*sorted(step),len(X)-1]; kk=[]
                for a_,b_ in zip(cuts,cuts[1:]):
                    a_+=1; kk+=[a_+q for q in(reduce(ks[a_:b_+1],V[a_:b_+1],tol) if b_>a_ else [0])]
                o=[]
                nm=['value'] if name=='rotate' else ['x','y']
                for q in kk:
                    e=dict(time=R(ks[q]/FPS,4),**{m:R(v,4 if name=='scale' else 2) for m,v in zip(nm,V[q])})
                    if q in step: e['curve']='stepped'
                    o.append(e)
                B.setdefault(n_,{})[name]=o
            tl('rotate',[2],lambda x,c:x[c]-s0[c],.12,0); tl('translate',[0,1],lambda x,c:x[c]-s0[c],.35,0); tl('scale',[3,4],lambda x,c:x[c]/s0[c] if s0[c] else 1,.004,1); 
            V=[x[5]-s0[5] for x in X]
            if any(abs(v)>.05 for v in V): tl('shear',[1,5],lambda x,c:0 if c==1 else x[5]-s0[5],.15,0)
            ks2=ks
        A={}
        if SL: A['slots']=SL
        if B: A['bones']=B
        if DF: A['attachments']={'default':DF}
        # 最後一格一定要有影格，長度才對
        A.setdefault('bones',{}).setdefault('root',{})['rotate']=[{'time':0},{'time':R(ts[-1],4)}]; anims[an]=A
        # 範圍：量每格四角
        for d in tr[::3]:
            for s,it in d.items():
                if 'rig' in it:
                    q=MON[it['rig']]['skin'][it['sl']][it['an']]; P=[]
                    if q.get('type')=='mesh':
                        k=0; sv=q['vertices']
                        while k<len(sv):
                            c=int(sv[k]); k+=1; X=Y=0
                            for _ in range(c): m=it['bones'][int(sv[k])]; X+=(m[0]*sv[k+1]-m[2]*sv[k+2]+m[4])*sv[k+3]; Y+=(m[1]*sv[k+1]-m[3]*sv[k+2]+m[5])*sv[k+3]; k+=4
                            P.append((X,Y))
                    else:
                        m=it['bones'][next(k for k,b in enumerate(MON[it['rig']]['bones']) if b['name']==it['sl'])]; P=[(m[0]*x-m[2]*y+m[4],m[1]*x-m[3]*y+m[5]) for x in(-q['width']/2,q['width']/2) for y in(-q['height']/2,q['height']/2)]
                else:
                    m=it['M']; L=[(it['v'][0::2][q],it['v'][1::2][q]) for q in range(0,len(it['v'])//2,3)] if 'grid' in it else [(x*it['w']/2,y*it['h']/2) for x in(-1,1) for y in(-1,1)]; P=[[m[0]*x+m[2]*y+m[4],m[1]*x+m[3]*y+m[5]] for x,y in L]
                for x,y in P: lo=[min(lo[0],x),min(lo[1],-y)]; hi=[max(hi[0],x),max(hi[1],-y)]
        man[an]['b']=[round(v) for v in(*lo,*hi)]
    # 圖集
    parts={}
    for k,v in imgs.items():
        it=v['it']; 
        if not any(v['name'] in z for z in skin.values()): continue
        im=Image.open(ART/SRC[it['n']]).convert('RGBA')
        if it.get('s'): x,y,w,h=map(round,it['s']); im=im.crop((x,y,x+w,y+h))
        sc=min(1,1000/max(im.size)); 
        if sc<1: im=im.resize((max(1,round(im.width*sc)),max(1,round(im.height*sc))),Image.LANCZOS)
        parts[v['name']]=im
    L=sorted(parts,key=lambda n:-parts[n].height); area=sum((m.width+4)*(m.height+4) for m in parts.values()); W=min(2048,max(max(m.width for m in parts.values())+4,int(math.sqrt(area)*1.15))); W=(W+3)//4*4; pages=[]; x=y=rh=0; cur={}
    for n in L:
        m=parts[n]
        if x+m.width+4>W: x=0;y+=rh;rh=0
        if y+m.height+4>2048: pages.append((cur,y));cur={};x=y=rh=0
        cur[n]=(x+2,y+2); x+=m.width+4; rh=max(rh,m.height+4)
    pages.append((cur,y+rh)); D=OUT/i; D.mkdir(exist_ok=True); at=''
    for p,(c,h) in enumerate(pages):
        h=(h+3)//4*4; pg=Image.new('RGBA',(W,h)); f=f'{i}{"" if p==0 else "_"+str(p+1)}.webp'
        for n,(px,py) in c.items(): pg.paste(parts[n],(px,py))
        a=np.asarray(pg).astype(np.uint16); a=a.copy(); a[...,:3]=a[...,:3]*a[...,3:4]//255; Image.fromarray(a.astype(np.uint8)).save(D/f,quality=88,method=4,exact=True)
        at+=f'{f}\nsize:{W},{h}\nfilter:Linear,Linear\npma:true\n'+''.join(f'{n}\nbounds:{px},{py},{parts[n].width},{parts[n].height}\n' for n,(px,py) in c.items())+'\n'
    (D/f'{i}.atlas').write_text(at.rstrip()+'\n',encoding='utf-8')
    J=dict(skeleton=dict(hash=i,spine='4.2.43',x=0,y=0,width=100,height=100),bones=bones,slots=slots,skins=[dict(name='default',attachments=skin)],animations=anims)
    s=json.dumps(J,separators=(',',':'),ensure_ascii=False); (D/f'{i}.json').write_text(s,encoding='utf-8'); return dict(kb=len(s)//1024,bones=len(bones),slots=len(slots),anims=man)
if __name__=='__main__':
    ids=sys.argv[2:] or [p.stem for p in RAW.glob('*.json')]
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(6) as ex:
        for i,r in zip(ids,ex.map(build,ids)): (S/'spn/man').mkdir(exist_ok=True); (S/'spn/man'/f'{i}.json').write_text(json.dumps(r,ensure_ascii=False),encoding='utf-8'); print(i,r['kb'],'KB 骨',r['bones'],'槽',r['slots'],len(r['anims']),'動作',flush=True)
