"""兩套新服裝 Spine 4.2：kf 功夫紅（拳腳）、fd 羽毛禮服紅（法師）。用法 build_outfit.py kf|fd <輸出資料夾>"""
import sys, json, math, os
import numpy as np
from PIL import Image
c, OUT = sys.argv[1], sys.argv[2]; P=os.path.dirname(os.path.abspath(__file__))+'/'; LAY=P+'lay_%s/'%c; NAME={'kf':'hong_kungfu','fd':'hong_feather'}[c]
os.makedirs(OUT,exist_ok=True); WD,FOOT=1728,2186
CX=WD-(815 if c=='kf' else 590)
def W(x,y): return x-CX, FOOT-y
ss=lambda t:float(np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))); r=lambda v,n=2:round(float(v),n)
F=lambda x,y:(WD-x,y)
FP=dict(kn=1560,y0=1160,tp=20,lo=.08,ks=110,ls=.3,dp=0,db=40,out=16,kb=45,cr=90,eu=80,ef=130); FP['in']=65; FP.update(json.loads(os.environ.get('PP','{}')))   # 前片：轉軸、彎折高度、膝下垂角度
if c=='kf':
    J=dict(hip=F(805,1000),chest=F(795,850),head=F(830,440),thigh=F(815,1035),shin=F(832,1552),foot=F(866,1975),upper=F(866,565),fore=F(880,842),hand=F(836,1085),
           hair=[F(890,200),F(960,470),F(1000,620),F(1040,770),F(1060,920)],
           skf=[(float(np.interp(y,[1000,1100,1250,1450,1600,1800],[1014,1016,1022,1032,1037,1041])),y) for y in range(1000,1800,100)],skb=[F(850,1035),F(950,1330),F(985,1580)]); OFF=(27,36)
else:
    J=dict(hip=F(550,1000),chest=F(530,850),head=F(600,500),thigh=F(575,1060),shin=F(566,1560),foot=F(622,1975),upper=F(640,585),fore=F(652,880),hand=F(658,1115),
           hair=[F(720,170),F(780,400),F(820,600),F(860,780),F(880,980)],
           skf=[F(560,900),F(520,1150),F(500,1380)],skb=[F(690,950),F(780,1350),F(900,1750),F(1150,2020)]); OFF=(45,22)
bones=[];BW={}
def bone(n,p,x,y):
    w=W(x,y);BW[n]=w;b=dict(name=n)
    if p:b.update(parent=p,x=r(w[0]-BW[p][0]),y=r(w[1]-BW[p][1]))
    bones.append(b)
bone('root',None,CX,FOOT);bone('hip','root',*J['hip']);bone('chest','hip',*J['chest']);bone('head','chest',*J['head'])
for s in 'fb':
    ox,oy=(0,0) if s=='f' else OFF
    for n,p in (('thigh','hip'),('knee','thigh'),('shin','thigh'),('foot','shin')):
        x,y=J['shin' if n=='knee' else n]; bone(f'{n}_{s}',p if p=='hip' else f'{p}_{s}',x+ox,y-oy)
    ox=0 if s=='f' else 20
    for n,p in (('upper','chest'),('elbow','upper'),('fore','upper'),('hand','fore')):
        x,y=J['fore' if n=='elbow' else n]; bone(f'{n}_{s}',p if p=='chest' else f'{p}_{s}',x+ox,y)
for k,par,pre in ((J['hair'][:4],'head','hair'),(J['skf'],'hip','skf'),(J['skb'],'hip','skb')):
    for i,(x,y) in enumerate(k): bone(f'{pre}_{i}',par if i==0 else f'{pre}_{i-1}',x,y)
bone('fx','root',CX+420,1100)
if c=='fd':
    bone('ring','hip',J['hip'][0],J['hip'][1]-100)
    for i in range(8): a=i*math.pi/4; bone(f'fe_{i}','ring',J['hip'][0]+520*math.cos(a),J['hip'][1]-100-520*math.sin(a))
if c=='kf':   # 旗袍前後片的垂墜骨：抬腿時布往髖側垂下遮住
    for k in 'fb':
        for i in (0,1): bone(f'dp{k}_{i}',f'sk{k}_{i}',*J['sk'+k][i])
BI={b['name']:i for i,b in enumerate(bones)}
crops={};slots=[];skin={}
def grid(x0,y0,w,h,cell):
    C,R=max(2,round(w/cell)),max(2,round(h/cell)); pts=[(x0+i/C*w,y0+j/R*h) for j in range(R+1) for i in range(C+1)]; id_=lambda i,j:j*(C+1)+i
    hull=[(i,0) for i in range(C+1)]+[(C,j) for j in range(1,R+1)]+[(i,R) for i in range(C-1,-1,-1)]+[(0,j) for j in range(R-1,0,-1)]
    order=[id_(*k) for k in hull]+[id_(i,j) for j in range(1,R) for i in range(1,C)]; inv={k:n for n,k in enumerate(order)}
    tr=[]
    for j in range(R):
        for i in range(C):
            a,b,d,e=(inv[id_(i,j)],inv[id_(i+1,j)],inv[id_(i,j+1)],inv[id_(i+1,j+1)]); tr+=[a,b,d,b,e,d]
    return [pts[k] for k in order],tr,len(hull)
def attach(slot,img,wf,cell,off=(0,0),show=True,bone_='root'):
    im=Image.open(LAY+img+'.png'); bb=im.getchannel('A').point(lambda v:255 if v>8 else 0).getbbox(); bb=(bb[0]-3,bb[1]-3,bb[2]+3,bb[3]+3)
    crops[img]=im.crop(bb); x0,y0,w,h=bb[0],bb[1],bb[2]-bb[0],bb[3]-bb[1]; px,tr,hull=grid(x0,y0,w,h,cell); v=[]
    for x,y in px:
        inf=[(b,k) for b,k in wf(x,y) if k>1e-3]; t=sum(k for _,k in inf); v.append(len(inf)); wx,wy=W(x+off[0],y-off[1])
        for b,k in inf: v+=[BI[b],r(wx-BW[b][0]),r(wy-BW[b][1]),r(k/t,4)]
    if not any(s['name']==slot for s in slots): slots.append(dict(name=slot,bone=bone_,**({'attachment':img} if show else {})))
    skin.setdefault(slot,{})[img]=dict(type='mesh',path=img,uvs=[r(q,5) for x,y in px for q in((x-x0)/w,(y-y0)/h)],triangles=tr,vertices=v,hull=hull,width=w,height=h)
def limb(n0,mid,n1,n2,s,p0,p1,p2,bw,bw2,root=None):
    p0,p1,p2=map(np.array,(p0,p1,p2)); d1=(p1-p0)/np.linalg.norm(p1-p0); d2=(p2-p1)/np.linalg.norm(p2-p1); u=(d1+d2)/np.linalg.norm(d1+d2)
    def f(x,y):
        q=np.array((x,y)); a=float((q-p1)@u); e=ss((float((q-p2)@d2)+bw2)/(2*bw2)); k1=ss((a+bw)/bw); k2=ss(a/bw)
        o=[(n0+s,1-k1),(mid+s,k1*(1-k2)),(n1+s,k2*(1-e)),(n2+s,k2*e)]
        if root: k=1-ss((float((q-p0)@d1)+70)/130); o=[(b,w*(1-k)) for b,w in o]+[(root,k)]
        return o
    return f
def chain(names,pts):
    pts=[np.array(p,float) for p in pts]; acc=[0]
    def f(x,y):
        # position along the chain measured by height (strands hang down)
        ys=[p[1] for p in pts[:len(names)]]
        if y<=ys[0]: return [(names[0],1)]
        for i in range(len(names)-1):
            if y<=ys[i+1]: t=ss((y-ys[i])/(ys[i+1]-ys[i])); return [(names[i],1-t),(names[i+1],t)]
        return [(names[-1],1)]
    return f
arm=lambda s:limb('upper_','elbow_','fore_','hand_',s,J['upper'],J['fore'],J['hand'],26,28)
leg=lambda s:limb('thigh_','knee_','shin_','foot_',s,J['thigh'],J['shin'],J['foot'],34,40,'hip')
def torso(x,y):
    a=ss((y-(J['chest'][1]-110))/260); return [('chest',1-a),('hip',a)]
def headw(x,y):
    n=J['head'][1]; a=ss((y-(n-25))/70); return [('head',1-a),('chest',a)]
def torso_kf(x,y):   # the panels under the waist ride with the skirt layers they continue into
    if y<=880: return torso(x,y)
    k=ss((y-880)/70); fr=ss((x-918)/40); bk=1-ss((x-800)/40); sf=[(b,w*fr) for b,w in skf(x,y)]; sb=[(b,w*bk) for b,w in skb(x,y)]
    return [(b,w*(1-k)) for b,w in torso(x,y)]+[(b,w*k) for b,w in sf+sb+[('hip',1-fr-bk)]]
def skf_t(x,y):      # 胸腹段跟軀幹同權重，兩層才不會錯開
    if y<=880: return torso(x,y)
    k=ss((y-880)/70); return [(b,w*(1-k)) for b,w in torso(x,y)]+[(b,w*k) for b,w in skf(x,y)]
arms=['arm']+(['arm_fist','arm_palm'] if c=='kf' else ['arm_cast'])
hb=[f'hair_{i}' for i in range(4)]
if c=='kf':
    hairw=chain(['head']+hb[1:],J['hair'][:4])
    # 前後片和大腿同一個轉軸、同一段髖部漸變，布才會貼著腿（2026-12-26 依 NB3 答案圖修正）
    SY=[q[1] for q in J['skf']]
    def skf(x,y):      # 八節布鏈：相鄰兩節平均分配，彎折才圓順
        u=(y-SY[0])/100-.5
        if u<=-1: return [('hip',1)]
        n=len(SY)-1; i=math.floor(u); f=u-i
        if i<0: return [('hip',1-f),('skf_0',f)]
        return [(f'skf_{min(i,n)}',1-f),(f'skf_{min(i+1,n)}',f)] if i<n else [(f'skf_{n}',1)]
    def skb(x,y):
        k=ss((y-965)/200); a=ss((y-1200)/200); b=ss((y-1450)/220); return [('hip',1-k),('skb_0',k*(1-a)),('skb_1',k*a*(1-b)),('skb_2',k*a*b)]
else:
    hx=J['hair'][0][0]
    def hairw(x,y): 
        k=ss((x-(hx-10))/60) if y<470 else 0; return [('head',k)]+[(b,w*(1-k)) for b,w in chain(['head']+hb[1:],J['hair'][:4])(x,y)]
    skb=chain(['skb_0','skb_1','skb_2','skb_3'],J['skb'])
    def skf(x,y):
        k=ss((y-930)/260); fr=ss((x-(J['hip'][0]-60))/200); return [('hip',1-k),('skf_1',k*fr),('skb_1',k*(1-fr)*.6),('hip',k*(1-fr)*.4)]
def drape(base,k,inn,out):
    ys=[1000,1100,1250,1450,1600,1800]
    def g(x,y):
        a,b=np.interp(y,ys,inn),np.interp(y,ys,out); w=ss(((x-b)/(a-b)-.12)/.5)*ss((y-930)/90)*(1-ss((y-1420)/330)); o=[]
        for n,v in base(x,y):
            if n in(f'sk{k}_0',f'sk{k}_1'): o+=[(n,v*(1-w)),(f'dp{k}_{n[-1]}',v*w)]
            else: o.append((n,v))
        return o
    return g
if c=='kf': skf0,skb0=skf,skb; skb=drape(skb0,'b',[846,832,806,784,772,760],[772,760,760,756,740,715])
def merge(f):
    def g(x,y):
        d={}
        for b,w in f(x,y): d[b]=d.get(b,0)+w
        return list(d.items())
    return g
def put_arm(s):
    for a in arms: attach('arm_'+s,a+('_b' if s=='b' else ''),arm('f' if s=='f' else 'b'),24,(20,0) if s=='b' else (0,0),a=='arm')
attach('hair_back','hair',merge(hairw),32); put_arm('b'); attach('skirt_b','skirt_b',merge(skb0 if c=='kf' else skb),36)
attach('leg_b','leg_b',merge(leg('b')),26,OFF); 
if c=='kf': attach('hipfill','hipfill',merge(torso),40)
attach('leg_f','leg',merge(leg('f')),26)
if c=='kf': attach('head','head',merge(headw),34); attach('torso','torso',merge(torso_kf),20); attach('skirt_n','skirt_n',merge(skb),17)
else: attach('torso','torso',torso,34)
attach('skirt_f','skirt_f',merge(skf_t if c=='kf' else skf),17 if c=='kf' else 30)
if c=='fd': attach('head','head',merge(headw),34)
put_arm('f')
def region(slot,b,img,im,sc=1,**kw):
    crops[img]=im; slots.append(dict(name=slot,bone=b,color='ffffff00',attachment=img)); skin[slot]={img:dict(path=img,width=im.width,height=im.height,scaleX=sc,scaleY=sc,**kw)}
if c=='fd':
    a=np.asarray(Image.open(P+'fd_vfx_raw.jpeg').convert('RGB')).astype(np.float32); al=np.clip((a.max(-1)-14)/200,0,1)**.8
    rgb=np.clip(a/np.maximum(al,.05)[...,None],0,255); V=Image.fromarray(np.dstack([rgb,al*255]).astype(np.uint8),'RGBA'); w,h=V.size
    bolt=V.crop(V.getchannel('A').point(lambda v:255 if v>30 else 0).getbbox()); bolt=bolt.resize((900,round(900*bolt.height/bolt.width)),Image.LANCZOS)
    f=V.crop((round(w*.245),round(h*.27),round(w*.335),round(h*.405))); 
    from scipy import ndimage as nd
    A=np.asarray(f).copy(); lab,n=nd.label(A[...,3]>40); k=1+int(np.argmax(nd.sum(np.ones_like(lab),lab,range(1,n+1)))); m=nd.binary_dilation(lab==k,iterations=3); A[...,3]=np.where(m,A[...,3],0); f=Image.fromarray(A)
    f=f.crop(f.getbbox()); f.save(P+'feather.png'); f=f.resize((150,round(150*f.height/f.width)),Image.LANCZOS)
    region('fx','fx','bolt',bolt)
    crops['feather']=f
    for i in range(8): slots.append(dict(name=f'fe_{i}',bone=f'fe_{i}',color='ffffff00',attachment='feather')); skin[f'fe_{i}']={'feather':dict(path='feather',width=f.width,height=f.height,scaleX=1.3,scaleY=1.3,rotation=i*45-60)}
else:
    q=np.asarray(Image.open(P+'slash.png').convert('RGBA')).astype(np.float32); mx=q[...,:3].max(-1); al=q[...,3]/255*np.clip((mx-60)/150,0,1)   # drop the dark halo
    region('fx','fx','slash',Image.fromarray(np.dstack([np.clip(q[...,:3]*(255/np.maximum(mx,1))[...,None]**.6,0,255),al*255]).astype(np.uint8),'RGBA'),1.0)
if c=='fd': slots[:]=[q for q in slots if q['name'].startswith('fe_')]+[q for q in slots if not q['name'].startswith('fe_')]   # feathers circle behind her
# ---------- animation ----------
EZ={'lin':lambda u:u,'io':ss,'out':lambda u:1-(1-u)**3,'in':lambda u:u**2.2}
def K(keys):
    def f(t):
        if t<=keys[0][0]: return keys[0][1]
        for a,b in zip(keys,keys[1:]):
            if t<=b[0]: return a[1]+(b[1]-a[1])*EZ[b[2]]((t-a[0])/(b[0]-a[0]))
        return keys[-1][1]
    return f
LEG=['thigh_f','shin_f','foot_f','thigh_b','shin_b','foot_b']; ROT=['hip','chest','head']+LEG+[a+s for a in('upper_','fore_','hand_') for s in 'fb']
def sole(R,s):
    def rot(a,v): a=math.radians(a);return np.array((v[0]*math.cos(a)-v[1]*math.sin(a),v[0]*math.sin(a)+v[1]*math.cos(a)))
    ps=[np.array(BW[n]) for n in('hip','thigh_'+s,'shin_'+s,'foot_'+s)]; a=R['hip'];p=ps[0].copy()
    for i,n in enumerate(('thigh_','shin_','foot_')): p=p+rot(a,ps[i+1]-ps[i]); a+=R[n+s]
    y0=OFF[1] if s=='b' else 0; return min((p+rot(a,(dx,-(ps[3][1])+y0)))[1] for dx in((-60,110)))-y0
anims={}; BREATH=dict(idle=1.,ready_stance=1.15,crouch=1.); DP=FP['dp']
def plant(p,name,i):
    """both feet flat on the floor: bend the lower leg until the two soles are level"""
    p=dict(p); R={n:p.get(n,0) for n in ROT}
    if R['thigh_f']>62 or R['foot_f']<-8 or R['foot_b']<-8: 
        if R['foot_b']>-8 and R['foot_f']>-40 and R['thigh_f']>62: p['foot_b']=-(R['hip']+R['thigh_b']+R['shin_b'])
        return p
    def flat():
        for s in 'fb': R['foot_'+s]=-(R['hip']+R['thigh_'+s]+R['shin_'+s])
    flat(); lo='f' if sole(R,'f')<sole(R,'b') else 'b'; hi='b' if lo=='f' else 'f'
    t0,s0=R['thigh_'+lo],R['shin_'+lo]; a,z=0,60
    for _ in range(24):
        m=(a+z)/2; R['thigh_'+lo]=t0+m*.55; R['shin_'+lo]=s0-m*1.1; flat()
        if sole(R,lo)<sole(R,hi): a=m
        else: z=m
    p.update({n:R[n] for n in LEG}); return p
def hem():      # 長裙襬下緣取樣點與權重
    if not hasattr(hem,'v'):
        A_=np.asarray(Image.open(LAY+'skirt_b.png'))[...,3]>60; P_,w_=[],[]
        for x in range(0,A_.shape[1],24):
            ys=np.where(A_[:,x])[0]
            if len(ys):
                for y in{int(ys.max()),int(np.percentile(ys,85))}: d=dict(skb(x,y)); P_.append(W(x,y)); w_.append([d.get(f'skb_{i}',0) for i in range(4)])
        hem.v=(np.array(P_,float),np.array(w_))
    return hem.v
def make(name,seq,loop=False,fx=None,arm_f=None,arm_b=None,ring=None,lag=True,hipx=1,hy=None):
    """seq: (t, pose, dx, dy or None=on ground, ease)"""
    if hy: pass
    elif name!='run': seq=[(t,plant(p,name,i),dx,dy,e) for i,(t,p,dx,dy,e) in enumerate(seq)] if name!='walk' else [(t,plant(p,name,i) if i in(2,6) else p,dx,dy,e) for i,(t,p,dx,dy,e) in enumerate(seq)]
    seq=[(t,p,dx,dy,e) for t,p,dx,dy,e in seq]; dur=seq[-1][0]; T=[dur*i/max(2,round(dur*30)) for i in range(max(2,round(dur*30))+1)]
    f={n:K([(t,p.get(n,0),e) for t,p,_,_,e in seq]) for n in ROT}; L={'head':.03,'fore_f':.02,'fore_b':.02,'hand_f':.035,'hand_b':.035} if lag and not loop else {}
    fx_=K([(t,d,e) for t,_,d,_,e in seq]); air=K([(t,(y or 0),e) for t,_,_,y,e in seq]); 
    V={n:[f[n](max(0,t-L.get(n,0))) for t in T] for n in ROT}
    for s,aa in(('f',arm_f),('b',arm_b)):      # 立掌：手指朝上為限，前臂舉高時手腕不往後折
        if aa and aa[0][1]=='arm_palm' and len(aa)==1: V['hand_'+s]=[v+max(-75,min(0,98-V['chest'][i]-V['upper_'+s][i]-V['fore_'+s][i])) for i,v in enumerate(V['hand_'+s])]
    B={n:dict(rotate=[dict(time=r(t,4),value=r(v)) for t,v in zip(T,V[n])]) for n in ROT}
    for s in 'fb':
        for h,g in(('elbow_','fore_'),('knee_','shin_')): B[h+s]=dict(rotate=[dict(time=r(t,4),value=r(v/2)) for t,v in zip(T,V[g+s])])
    ty=[]
    for i,t in enumerate(T):
        R={n:V[n][i] for n in ROT}; ty.append(K(hy)(t) if hy else -min(sole(R,s) for s in'fb')+air(t))
    B['hip']['translate']=[dict(time=r(t,4),x=r(fx_(t)),y=r(y)) for t,y in zip(T,ty)]
    # cloth follows the legs so it always lies over them; the lower part hangs back towards vertical
    fr=[];
    mx=[max(V['thigh_f'][i],V['thigh_b'][i]) for i in range(len(T))]; mn=[min(V['thigh_f'][i],V['thigh_b'][i]) for i in range(len(T))]
    def key(b,vals): B[b]=dict(rotate=[dict(time=r(t,4),value=r(v)) for t,v in zip(T,vals)])
    kn=[min(0,V['shin_f'][i] if V['thigh_f'][i]>=V['thigh_b'][i] else V['shin_b'][i]) for i in range(len(T))]
    if c=='kf':
        if 'EDG' not in globals():
            global EDG; ed=lambda n:[int(np.where(r)[0].max()) if r.any() else 0 for r in np.asarray(Image.open('lay_kf/'+n+'.png'))[...,3]>128]
            e1,e2=ed('skirt_f'),ed('leg'); yy=list(range(1120,1640,20)); EDG=(yy,np.convolve(np.pad([e1[y]-e2[y] for y in yy],3,'edge'),np.ones(7)/7,'valid'))
        IN=lambda y:float(np.interp(y,*EDG))
        C0=np.array([W(*q) for q in J['skf']]+[W(1041,1800)]); hp=np.array(W(*J['thigh'])); r0=np.degrees(np.arctan2(*np.diff(C0,axis=0).T[::-1])); out=[]
        for i in range(len(T)):
            m=max(0,mx[i]); h=V['hip'][i]; a=math.radians(m); R=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]]); w=ss(m/28)
            sh=V['shin_f'][i] if V['thigh_f'][i]>=V['thigh_b'][i] else V['shin_b'][i]; st_=1-ss((abs(sh)-15)/55); kn=FP['kn']+(FP['ks']*st_+FP['kb']*(1-st_))*w; cr=20+FP['cr']*ss((m-20)/50)
            Y=np.linspace(FP['y0'],kn,14); L=[hp+R@(np.array(W(float(np.interp(y,[1000,1450,1800],[1014,1032,1041]))-(IN(y)-FP['out'])*w,y))-hp) for y in Y]
            if m<=0: out.append([0]*len(r0)); continue
            A=C0[0]; L=[q for q in L if np.dot(q-A,R@np.array((0,-1)))>cr] or L[-3:]          # 腰前固定點之後的大腿上緣
            g=math.radians(-90-h+(FP['lo']+FP['ls']*st_)*max(0,m+h)) if abs(h)<60 else math.radians(-90+.75*m); rest=math.radians(r0[-1]); g=rest+(g-rest)*w
            path=np.array([A]+L+[L[-1]+900*np.array((math.cos(g),math.sin(g)))]); d=np.r_[0,np.cumsum(np.hypot(*np.diff(path,axis=0).T))]
            seg=np.r_[0,np.cumsum(np.hypot(*np.diff(C0,axis=0).T))]; dd=np.linspace(0,seg[-1],80); Q=np.stack([np.interp(dd,d,path[:,k]) for k in (0,1)],1)
            t=np.unwrap(np.arctan2(*np.diff(Q,axis=0).T[::-1])); t=np.convolve(np.pad(t,(9,9),'edge'),np.hanning(21)[1:-1]/np.hanning(21).sum(),'valid')
            D=[math.degrees(np.interp((seg[k]+seg[k+1])/2,(dd[:-1]+dd[1:])/2,t))-r0[k] for k in range(len(r0))]
            out.append([((v+180)%360)-180 for v in D])
        for k in range(len(r0)): key(f'skf_{k}',[o[k]-(o[k-1] if k else 0) for o in out])
        key('skb_0',[min(0,.85*m) for m in mn]); key('skb_1',[-.12*min(0,m) for m in mn])
        up=[ss((max(m,-1.1*n)-6)/62) for m,n in zip(mx,mn)]
        for b_,a_ in(('dpf_0',-DP),('dpf_1',-DP*.6),('dpb_0',FP['db']),('dpb_1',FP['db']*.6)): B[b_]=dict(translate=[dict(time=r(t,4),x=r(a_*u),y=0) for t,u in zip(T,up)])
    else:
        key('skf_0',[0 for _ in mx]); key('skf_1',[.62*max(0,m) for m in mx]); key('skb_0',[min(0,.3*m)-.06*max(0,h) for m,h in zip(mn,V['hip'])]); key('skb_1',[min(0,.12*m) for m in mn])
    # baked follow-through for hair and cloth (damped spring, no runtime physics)
    dt=T[1]-T[0]; n_=len(T); hw=[V['hip'][i]+V['chest'][i]+V['head'][i] for i in range(n_)]; X=[fx_(t) for t in T]
    tr={'run':-26,'walk':-7}.get(name,0)
    def spring(tar,w,z):
        x=tar[0];v=0;o=[]
        for rep in range(3 if loop else 1):
            o=[]
            for i in range(n_):
                o.append(x)
                for _ in range(4): v+=(w*w*(tar[i]-x)-2*z*w*v)*dt/4; x+=v*dt/4
        if loop: o=[q+(o[0]-o[-1])*i/(n_-1) for i,q in enumerate(o)]
        else: o=[q*(1-ss((t-(dur-.22))/.22))+tar[-1]*ss((t-(dur-.22))/.22) for q,t in zip(o,T)]
        return o
    def tgt(k,lim):
        o=[]
        for i,t in enumerate(T):
            j0,j1=max(0,i-1),min(n_-1,i+1); vx=(X[j1]-X[j0])/((j1-j0)*dt); vy=(ty[j1]-ty[j0])/((j1-j0)*dt)
            o.append(max(-lim,min(lim,-k*hw[i]-.022*vx+tr+.006*vy*(-1 if vy<0 else -.6)+(3*math.sin(2*math.pi*t/dur) if loop else 0))))
        return o
    ht=tgt(.85,42)
    for i,(k,w) in enumerate(((.34,11),(.36,9),(.34,7.5))): key(f'hair_{i+1}',spring([q*k for q in ht],w,.55))
    st=tgt(.2,24)
    if c=='kf': key('skb_2',spring([q*.35 for q in st],9,.6))
    else: key('skb_2',spring([q*.22 for q in st],8,.65)); key('skb_3',spring([max(-9,min(4,q*.2)) for q in st],7,.65))
    S={}
    for sl,k,suf in(('arm_f',arm_f,''),('arm_b',arm_b,'_b')):
        S[sl]=dict(attachment=[dict(time=0,name='arm'+suf)]+[dict(time=t,name=n+suf) for t,n in(k or[]) if t>0]) if not(k and k[0][0]==0) else dict(attachment=[dict(time=t,name=n+suf) for t,n in k])
    S['fx']=dict(rgba=[dict(time=0,color='ffffff00')])
    B['fx']=dict(translate=[dict(time=0,x=0,y=0)],scale=[dict(time=0,x=1,y=1)],rotate=[dict(time=0,value=0)])
    if fx:   # [(t,x,y,scale,rot,alpha)]
        S['fx']=dict(rgba=([dict(time=0,color='ffffff00')] if fx[0][0]>0 else [])+[dict(time=t,color='ffffff%02x'%round(a*255)) for t,_,_,_,_,a in fx])
        B['fx']=dict(translate=[dict(time=t,x=x,y=y) for t,x,y,*_ in fx],scale=[dict(time=q[0],x=q[3],y=q[3]) for q in fx],rotate=[dict(time=q[0],value=q[4]) for q in fx])
    if name in BREATH:      # 呼吸：胸口起伏帶動肩膀，頭反向抵銷，不會跟著變大
        br=[.5-.5*math.cos(2*math.pi*t/dur-.35) for t in T]; k=BREATH[name]
        B['chest']['scale']=[dict(time=r(t,4),x=r(1+.016*k*q,4),y=r(1+.020*k*q,4)) for t,q in zip(T,br)]; B['chest']['translate']=[dict(time=r(t,4),x=0,y=r(5*k*q)) for t,q in zip(T,br)]
        for n in('head','upper_f','upper_b'): B[n]['scale']=[dict(time=r(t,4),x=r(1/(1+.016*k*q),4),y=r(1/(1+.020*k*q),4)) for t,q in zip(T,br)]
    if c=='fd':
        q=ring or [(0,0,1,0)]
        B['ring']=dict(rotate=[dict(time=t,value=a) for t,a,_,_ in q],scale=[dict(time=t,x=k,y=k) for t,_,k,_ in q])
        for i in range(8): S[f'fe_{i}']=dict(rgba=[dict(time=t,color='ffffff%02x'%round(al*255)) for t,_,_,al in q])
    if c=='fd':      # 空中拖尾與馬尾往後飄；著地時長裙襬攤在地上，不沉到地面下
        AT=dict(rise=-16,fall=-40,air_cast=-34,dive_cast=-34); hk_=K(hy) if hy else None
        af=[AT[name] if name in AT else -24*min(1,max(0,(hk_(t) if hy else air(t)))/300) for t in T]
        for b,k in(('skb_1',.3),('skb_2',.4),('skb_3',.4),('hair_1',.45),('hair_2',.2)):
            for q,a in zip(B[b]['rotate'],af): q['value']=r(q['value']+a*k)
        if not hy:
            nb=[f'skb_{i}' for i in range(4)]; R0=np.array([BW[n] for n in nb]); hp0=np.array(BW['hip']); PT,WT=hem(); up_n=[]
            for i in range(n_):
                rot=lambda d:np.array([[math.cos(math.radians(d)),-math.sin(math.radians(d))],[math.sin(math.radians(d)),math.cos(math.radians(d))]])
                a=V['hip'][i]; o=hp0+np.array((0,ty[i])); prev=hp0; Y=[]
                for j,n in enumerate(nb):
                    o=o+rot(a)@(R0[j]-prev); prev=R0[j]; a+=B[n]['rotate'][i]['value']; Y.append((o+(PT-R0[j])@rot(a).T)[:,1])
                Y=np.stack(Y,1); y=(Y*WT).sum(1); sh=WT@np.array((0,.35,.75,1.)); ok=sh>.15; up_n.append(max(0,float(((-6-y[ok])/sh[ok]).max())))
            up_n=np.convolve(np.pad(up_n,2,'edge'),[.1,.2,.4,.2,.1],'valid')
            for j,k in((1,.35),(2,.4),(3,.25)): B[f'skb_{j}']['translate']=[dict(time=r(t,4),x=0,y=r(float(u)*k)) for t,u in zip(T,up_n)]
    anims[name]=dict(slots=S,bones=B)
def mk(base):
    return lambda **k:{**base,**k}
Z=0
if c=='kf':
    REST=dict(thigh_f=4,shin_f=-5,foot_f=1,thigh_b=-6,shin_b=-3,foot_b=9,upper_f=3,fore_f=14,upper_b=-2,fore_b=12)
    G=mk(dict(hip=0,chest=-5,head=3,thigh_f=24,shin_f=-30,foot_f=6,thigh_b=-20,shin_b=-14,foot_b=34,upper_f=38,fore_f=92,hand_f=0,upper_b=58,fore_b=62,hand_b=0)); g=G()
    FI=[(0,'arm_fist')]; PA=[(0,'arm_palm')]; OP=[(0,'arm')]
    I=lambda b,**k:{**b,**{n:b.get(n,0)+v for n,v in k.items()}}
    make('idle',[(0,REST,0,0,'io'),(1.2,I(REST,chest=-1.5,head=1,upper_f=2,upper_b=-2,fore_f=3),0,0,'io'),(2.4,REST,0,0,'io')],True)
    make('ready_stance',[(0,g,0,0,'io'),(.6,I(g,chest=-2,thigh_f=3,shin_f=-6,foot_f=3,shin_b=-5,foot_b=5,upper_f=4,upper_b=3),0,0,'io'),(1.2,g,0,0,'io')],True,arm_f=OP,arm_b=OP)
    def cyc(name,dur,lean,st,kn,ar,fl,h):
        ks=[]
        for i in range(9):
            u=i/8;a=2*math.pi*u;p=dict(chest=lean,head=-lean*.7)
            for s,q in(('f',0),('b',math.pi)):
                sw=math.sin(a+q); lift=max(0,math.cos(a+q)); p['thigh_'+s]=st*sw+kn*.18*lift; p['shin_'+s]=-8-kn*lift-(6 if sw<0 else 0); p['foot_'+s]=-(p['thigh_'+s]+p['shin_'+s])*.75*(1-lift*.6)
                p['upper_'+s]=-ar*sw+4; p['fore_'+s]=h+ar*.3*max(0,-sw)
            ks.append((dur*u,p,0,fl*abs(math.sin(a)),'io'))
        make(name,ks,True,arm_f=FI if name!='walk' else None,arm_b=FI if name!='walk' else None)
    cyc('walk',1.0,-2,22,34,20,0,14); cyc('run',.62,-14,46,82,46,34,88)
    make('jump',[(0,g,0,0,'io'),(.14,G(chest=-18,thigh_f=52,shin_f=-88,foot_f=36,thigh_b=22,shin_b=-84,foot_b=60,upper_f=-20,upper_b=-14),0,0,'io'),(.36,G(chest=2,thigh_f=52,shin_f=-76,foot_f=-10,thigh_b=-8,shin_b=-46,foot_b=-10,upper_f=70,upper_b=88),0,400,'out'),(.6,G(chest=-8,thigh_f=60,shin_f=-90,foot_f=0,thigh_b=20,shin_b=-70,foot_b=0),0,340,'io'),(.78,G(chest=-16,thigh_f=46,shin_f=-78,foot_f=32,thigh_b=14,shin_b=-70,foot_b=56),0,0,'in'),(1,g,0,0,'out')],arm_f=FI,arm_b=FI)
    make('dodge',[(0,g,0,0,'io'),(.12,G(chest=20,head=-10,thigh_f=34,shin_f=-46,foot_f=12,thigh_b=-26,shin_b=-20,foot_b=46),-150,30,'out'),(.32,G(chest=12),-280,0,'out'),(.55,g,-280,0,'io')],arm_f=PA,arm_b=PA)
    make('hurt',[(0,g,0,0,'io'),(.08,G(chest=22,head=18,thigh_f=8,shin_f=-24,foot_f=16,thigh_b=-26,shin_b=-22,foot_b=48,upper_f=-14,fore_f=48,upper_b=20,fore_b=40),-60,0,'out'),(.26,G(chest=15,head=10,upper_f=10,upper_b=26),-90,0,'io'),(.5,g,-90,0,'io')])
    make('guard',[(0,g,0,0,'io'),(.1,G(chest=6,head=-6,thigh_f=20,upper_f=74,fore_f=74,upper_b=82,fore_b=62),-20,0,'out'),(.5,G(chest=8,head=-7,upper_f=72,fore_f=76,upper_b=80,fore_b=64),-26,0,'io'),(.65,g,0,0,'io')],arm_f=FI,arm_b=FI)
    LN=dict(chest=-16,head=11,thigh_f=44,shin_f=-46,foot_f=2,thigh_b=-34,shin_b=-6,foot_b=40)
    pun=G(**LN,upper_f=104,fore_f=2,upper_b=-16,fore_b=98); pun2=G(**{**LN,'chest':-6},upper_b=95,fore_b=2,upper_f=-20,fore_f=102)
    H=lambda t,x,y,s,a=0:[(t,x,y,s*.5,a,0),(t+.03,x,y,s,a,1),(t+.16,x+30,y,s*1.15,a,0)]
    make('punch',[(0,g,0,0,'io'),(.09,G(chest=10,upper_f=-26,fore_f=118),-10,0,'io'),(.16,pun,70,0,'out'),(.28,pun,76,0,'io'),(.48,g,0,0,'io')],arm_f=FI,arm_b=FI,fx=H(.13,330,470,.5))
    ks=[(0,g,0,0,'io')]
    for i in range(6): ks.append((.12+i*.1,pun if i%2 else pun2,40+i*10,0,'out'))
    ks+=[(.74,G(chest=12,upper_f=-30,fore_f=120),60,0,'io'),(.84,pun,130,0,'out'),(1.0,pun,134,0,'io'),(1.25,g,0,0,'io')]
    fxs=[]
    for i in range(6): fxs+=[(.09+i*.1,300+i*10,470+(40 if i%2 else -30),.35,20*(i%3-1),1),(.17+i*.1,340+i*10,470+(40 if i%2 else -30),.45,20*(i%3-1),0)]
    make('rapid_punch',ks,arm_f=FI,arm_b=FI,fx=fxs+H(.81,390,470,.65))
    up=G(chest=10,head=8,thigh_f=22,shin_f=-10,foot_f=-4,thigh_b=-16,shin_b=-4,foot_b=20,upper_f=138,fore_f=30,upper_b=10,fore_b=100)
    make('uppercut',[(0,g,0,0,'io'),(.14,G(chest=-26,head=14,thigh_f=52,shin_f=-86,foot_f=34,thigh_b=6,shin_b=-70,foot_b=64,upper_f=-14,fore_f=96),20,0,'io'),(.24,up,80,60,'out'),(.42,up,86,90,'io'),(.56,G(chest=-12,thigh_f=38,shin_f=-60,foot_f=22),86,0,'in'),(.75,g,0,0,'io')],arm_f=FI,arm_b=FI,fx=H(.2,40,860,.8,70))
    pal=G(**LN,upper_f=104,fore_f=2,hand_f=-6,upper_b=30,fore_b=96)
    make('palm_strike',[(0,g,0,0,'io'),(.18,G(chest=14,head=-6,thigh_f=30,shin_f=-44,foot_f=14,upper_f=-10,fore_f=112),-30,0,'io'),(.27,pal,110,0,'out'),(.5,pal,118,0,'io'),(.74,g,0,0,'io')],arm_f=PA,arm_b=PA,fx=H(.24,440,480,.9))
    elb=G(**{**LN,'chest':-20},upper_f=FP['eu'],fore_f=FP['ef'],upper_b=20,fore_b=110)
    make('elbow',[(0,g,0,0,'io'),(.1,G(chest=8,upper_f=10,fore_f=130),0,0,'io'),(.18,elb,130,0,'out'),(.32,elb,136,0,'io'),(.52,g,0,0,'io')],arm_f=FI,arm_b=FI,fx=H(.15,210,480,.55))
    ST=dict(thigh_b=-10,shin_b=-6,foot_b=16)
    hk=G(chest=22,head=-14,thigh_f=112,shin_f=-6,foot_f=-22,**ST,upper_f=22,fore_f=88,upper_b=50,fore_b=80); ch=G(chest=8,thigh_f=94,shin_f=-112,foot_f=-6,**ST)
    make('high_kick',[(0,g,0,0,'io'),(.13,ch,20,0,'io'),(.21,hk,40,0,'out'),(.38,hk,42,0,'io'),(.5,ch,20,0,'io'),(.7,g,0,0,'io')],arm_f=PA,arm_b=PA,fx=H(.17,480,330,.85,30))
    sd=G(chest=26,head=-16,thigh_f=84,shin_f=-4,foot_f=-8,**ST,upper_f=6,fore_f=70,upper_b=44,fore_b=84)
    make('side_kick',[(0,g,0,0,'io'),(.12,ch,10,0,'io'),(.19,sd,60,0,'out'),(.36,sd,64,0,'io'),(.46,ch,20,0,'io'),(.65,g,0,0,'io')],arm_f=FI,arm_b=FI,fx=H(.16,560,-60,.7))
    lc=G(chest=4,thigh_f=104,shin_f=-104,foot_f=-6,**ST,upper_f=56,fore_f=84,upper_b=70,fore_b=66)
    make('leg_check',[(0,g,0,0,'io'),(.1,lc,0,0,'out'),(.42,lc,-6,0,'io'),(.6,g,0,0,'io')],arm_f=FI,arm_b=FI)
    make('victory',[(0,g,0,0,'io'),(.4,{**REST,'chest':3,'upper_f':62,'fore_f':84,'upper_b':66,'fore_b':78},0,0,'io'),(.75,{**REST,'chest':-16,'head':-6,'upper_f':62,'fore_f':82,'upper_b':66,'fore_b':76},0,0,'io'),(1.3,{**REST,'chest':0,'upper_f':62,'fore_f':84,'upper_b':66,'fore_b':78},0,0,'io'),(2.0,REST,0,0,'io')],arm_f=[(0,'arm_fist'),(1.6,'arm')],arm_b=[(0,'arm')])
    make('ultimate',[(0,g,0,0,'io'),(.22,G(chest=12,thigh_f=40,shin_f=-66,foot_f=26,thigh_b=-10,shin_b=-46,foot_b=56,upper_f=-24,fore_f=118),-40,0,'io'),(.32,pun,60,0,'out'),(.42,pun2,90,0,'out'),(.52,pun,120,0,'out'),(.64,elb,170,0,'out'),(.78,ch,170,0,'io'),(.87,hk,190,0,'out'),(1.0,hk,190,0,'io'),(1.14,G(chest=14,thigh_f=34,shin_f=-60,foot_f=26,upper_f=-14,fore_f=114),170,0,'io'),(1.26,pal,320,0,'out'),(1.6,pal,330,0,'io'),(1.9,g,0,0,'io')],
         arm_f=[(0,'arm_fist'),(1.1,'arm_palm')],arm_b=[(0,'arm_fist'),(1.1,'arm_palm')],fx=H(.29,320,470,.5)+H(.49,390,470,.5)+H(.84,640,330,.85,30)+[(1.22,650,470,.6,0,0),(1.27,660,470,1.2,0,1),(1.5,720,470,1.45,0,.7),(1.66,760,470,1.55,0,0)])
else:
    REST=dict(thigh_f=3,shin_f=-4,foot_f=1,thigh_b=-3,shin_b=-2,foot_b=5,upper_f=2,fore_f=12,upper_b=2,fore_b=14)
    G=mk(dict(hip=0,chest=-2,head=1,thigh_f=8,shin_f=-10,foot_f=2,thigh_b=-8,shin_b=-6,foot_b=14,upper_f=20,fore_f=58,hand_f=8,upper_b=62,fore_b=34,hand_b=6)); g=G()
    CA=[(0,'arm_cast')]; I=lambda b,**k:{**b,**{n:b.get(n,0)+v for n,v in k.items()}}
    make('idle',[(0,REST,0,0,'io'),(1.3,I(REST,chest=-1.5,head=1,upper_f=2,fore_f=4,upper_b=2),0,0,'io'),(2.6,REST,0,0,'io')],True)
    make('ready_stance',[(0,g,0,0,'io'),(.8,I(g,chest=-2,upper_f=5,fore_f=6,upper_b=5,hand_b=6),0,0,'io'),(1.6,g,0,0,'io')],True,arm_f=CA,arm_b=CA)
    def cyc(name,dur,lean,st,kn,ar,fl,h):
        ks=[]
        for i in range(9):
            u=i/8;a=2*math.pi*u;p=dict(chest=lean,head=-lean*.7)
            for s,q in(('f',0),('b',math.pi)):
                sw=math.sin(a+q);lift=max(0,math.cos(a+q));p['thigh_'+s]=st*sw+kn*.18*lift;p['shin_'+s]=-6-kn*lift;p['foot_'+s]=-(p['thigh_'+s]+p['shin_'+s])*.7*(1-lift*.6);p['upper_'+s]=-ar*sw+4;p['fore_'+s]=h
            ks.append((dur*u,p,0,fl*abs(math.sin(a)),'io'))
        make(name,ks,True)
    cyc('walk',1.1,-1,18,28,14,0,14); cyc('run',.7,-9,34,62,30,22,60)
    make('float_dash',[(0,g,0,0,'io'),(.15,G(chest=-20,head=12,thigh_f=22,shin_f=-40,foot_f=-20,thigh_b=-22,shin_b=-30,foot_b=-20,upper_f=-40,fore_f=16,upper_b=-34,fore_b=14),60,110,'out'),(.5,G(chest=-22,head=14,thigh_f=18,shin_f=-44,foot_f=-22,thigh_b=-26,shin_b=-30,foot_b=-20,upper_f=-46,fore_f=16,upper_b=-40,fore_b=14),330,120,'io'),(.75,g,380,0,'io')])
    make('jump',[(0,g,0,0,'io'),(.14,G(chest=-12,thigh_f=38,shin_f=-66,foot_f=28,thigh_b=14,shin_b=-60,foot_b=46),0,0,'io'),(.4,G(chest=4,thigh_f=30,shin_f=-54,foot_f=-14,thigh_b=-8,shin_b=-34,foot_b=-18,upper_f=70,fore_f=20,upper_b=94,fore_b=14),0,420,'out'),(.7,G(chest=0,thigh_f=24,shin_f=-46,foot_f=-10,thigh_b=-4,shin_b=-36,foot_b=-10,upper_f=60,upper_b=84),0,340,'io'),(.9,G(chest=-10,thigh_f=34,shin_f=-58,foot_f=24,thigh_b=10,shin_b=-52,foot_b=42),0,0,'in'),(1.15,g,0,0,'out')],arm_f=CA,arm_b=CA)
    cs=G(chest=-9,head=6,thigh_f=24,shin_f=-22,foot_f=-2,thigh_b=-22,shin_b=-4,foot_b=26,upper_f=99,fore_f=2,hand_f=4,upper_b=20,fore_b=70)
    wd=G(chest=9,head=-4,upper_f=-18,fore_f=88,upper_b=78,fore_b=26)
    make('cast_bolt',[(0,g,0,0,'io'),(.2,wd,-20,0,'io'),(.3,cs,30,0,'out'),(.6,cs,34,0,'io'),(.85,g,0,0,'io')],arm_f=CA,arm_b=CA,fx=[(.22,330,530,.12,0,0),(.32,430,530,.42,0,1),(.6,1300,530,.6,0,1),(.72,1700,530,.64,0,0)])
    ks=[(0,g,0,0,'io')]; fxs=[]
    cs2=G(chest=-4,head=4,thigh_f=22,shin_f=-20,foot_f=-2,thigh_b=-20,shin_b=-4,foot_b=24,upper_b=96,fore_b=2,upper_f=0,fore_f=80)
    for i in range(3):
        t=.16+i*.28; ks+=[(t,cs if i%2==0 else cs2,20+i*8,0,'out')]; fxs+=[(t-.03,330,530+(i-1)*70,.2,0,0),(t+.02,400,530+(i-1)*70,.36,0,1),(t+.2,1200,530+(i-1)*90,.42,0,1),(t+.22,1300,530+(i-1)*90,.42,0,0)]
    make('triple_cast',ks+[(.95,cs,40,0,'io'),(1.2,g,0,0,'io')],arm_f=CA,arm_b=CA,fx=fxs)
    chg=G(chest=6,head=10,thigh_f=4,shin_f=-6,foot_f=2,upper_f=128,fore_f=32,hand_f=6,upper_b=140,fore_b=26,hand_b=6)
    make('charge',[(0,g,0,0,'io'),(.35,chg,0,0,'io'),(1.1,I(chg,chest=2,upper_f=3,upper_b=3),0,0,'io'),(1.4,g,0,0,'io')],arm_f=CA,arm_b=CA,ring=[(0,0,1.5,0),(.3,60,1.15,1),(1.0,230,.45,1),(1.2,280,.2,0),(1.4,300,.2,0)])
    sh=G(chest=5,head=-3,thigh_f=14,shin_f=-20,foot_f=6,upper_f=88,fore_f=20,hand_f=30,upper_b=96,fore_b=14,hand_b=30)
    make('feather_shield',[(0,g,0,0,'io'),(.12,sh,-16,0,'out'),(.8,I(sh,chest=1),-20,0,'io'),(1.05,g,0,0,'io')],arm_f=CA,arm_b=CA,ring=[(0,0,.3,0),(.12,40,1.05,1),(.8,220,1.1,1),(1.0,280,1.4,0)])
    make('dodge',[(0,g,0,0,'io'),(.14,G(chest=14,head=-6,thigh_f=22,shin_f=-34,foot_f=-6,thigh_b=-16,shin_b=-24,foot_b=-4,upper_f=50,upper_b=64),-140,70,'out'),(.36,G(chest=8),-280,20,'io'),(.6,g,-280,0,'io')],arm_f=CA,arm_b=CA)
    make('hurt',[(0,g,0,0,'io'),(.08,G(chest=18,head=16,thigh_f=2,shin_f=-14,foot_f=12,thigh_b=-18,shin_b=-16,foot_b=34,upper_f=-10,fore_f=40,upper_b=10,fore_b=40),-50,0,'out'),(.28,G(chest=12,head=9),-80,0,'io'),(.55,g,-80,0,'io')])
    make('victory',[(0,g,0,0,'io'),(.5,{**REST,'chest':4,'head':4,'upper_f':8,'fore_f':20,'upper_b':146,'fore_b':18},0,0,'io'),(1.6,{**REST,'chest':5,'head':5,'upper_f':8,'fore_f':22,'upper_b':150,'fore_b':16},0,0,'io'),(2.1,REST,0,0,'io')],arm_b=[(0,'arm_cast'),(1.9,'arm')],ring=[(0,0,.4,0),(.5,60,1.1,1),(1.6,190,1.35,.9),(1.9,230,1.5,0)])
    fl=G(chest=8,head=8,thigh_f=16,shin_f=-34,foot_f=-24,thigh_b=-12,shin_b=-24,foot_b=-24,upper_f=132,fore_f=22,upper_b=146,fore_b=16)
    make('ultimate',[(0,g,0,0,'io'),(.4,fl,0,260,'io'),(1.05,I(fl,chest=3,upper_f=5,upper_b=5),0,300,'io'),(1.2,{**cs,'foot_f':-24,'foot_b':-20,'upper_b':84,'fore_b':10},30,290,'out'),(1.75,{**cs,'foot_f':-24,'foot_b':-20,'upper_b':84,'fore_b':10},20,270,'io'),(2.1,g,0,0,'io')],arm_f=CA,arm_b=CA,
         ring=[(0,0,.4,0),(.3,60,1.0,1),(.7,220,1.25,1),(1.05,420,.4,1),(1.15,450,.25,0),(2.1,450,.25,0)],fx=[(.75,-250,1330,.1,0,0),(1.05,-250,1330,.55,0,1),(1.2,560,820,.8,0,1),(1.7,1300,820,1.3,0,1),(1.9,1800,820,1.4,0,0)])
if os.environ.get('GAME'):   # 遊戲專用動作（示範頁不含）：蹲、掃腿、空中、俯衝、旋身
    A=lambda v:[(0,v,'io'),(9,v,'io')]
    if c=='kf':
        CR=G(chest=-18,head=8,thigh_f=56,shin_f=-94,foot_f=38,thigh_b=20,shin_b=-88,foot_b=68)
        make('crouch',[(0,CR,0,0,'io'),(.5,I(CR,chest=-2),0,0,'io'),(1.0,CR,0,0,'io')],True,arm_f=PA,arm_b=PA)
        sw=G(chest=20,head=-12,thigh_f=76,shin_f=-3,foot_f=0,thigh_b=32,shin_b=-104,foot_b=72,upper_f=-20,fore_f=40,upper_b=60,fore_b=60)
        make('sweep',[(0,CR,0,0,'io'),(.12,sw,30,0,'out'),(.27,sw,34,0,'io'),(.46,CR,0,0,'io')],arm_f=PA,arm_b=PA,fx=H(.1,560,-760,.62,-10))
        up_=G(chest=-6,thigh_f=52,shin_f=-76,foot_f=-12,thigh_b=-8,shin_b=-46,foot_b=-12,upper_f=30,fore_f=70,upper_b=70,fore_b=50); dn=G(chest=-10,thigh_f=34,shin_f=-54,foot_f=-6,thigh_b=-14,shin_b=-36,foot_b=-8,upper_f=66,fore_f=40,upper_b=96,fore_b=30)
        for n,p in(('rise',up_),('fall',dn)): make(n,[(0,p,0,0,'io'),(.4,I(p,chest=-2),0,0,'io'),(.8,p,0,0,'io')],True,arm_f=FI,arm_b=FI,hy=A(0))
        ak=G(chest=20,head=-12,thigh_f=88,shin_f=-4,foot_f=-10,thigh_b=26,shin_b=-104,foot_b=-22,upper_f=-14,fore_f=50,upper_b=56,fore_b=80)
        make('air_kick',[(0,up_,0,0,'io'),(.09,ak,20,0,'out'),(.28,ak,24,0,'io'),(.4,dn,0,0,'io')],arm_f=FI,arm_b=FI,fx=H(.07,560,-60,.7),hy=A(0))
        dk=G(hip=8,chest=6,head=-10,thigh_f=30,shin_f=-4,foot_f=-16,thigh_b=62,shin_b=-122,foot_b=-20,upper_f=-46,fore_f=20,upper_b=-30,fore_b=30)
        make('dive_kick',[(0,up_,0,0,'io'),(.1,dk,0,0,'out'),(.6,dk,0,0,'io')],arm_f=FI,arm_b=FI,hy=[(0,0,'io'),(.1,-250,'io'),(9,-250,'io')])
        fk=dict(chest=4,head=6,thigh_f=74,shin_f=-4,foot_f=-14,thigh_b=-34,shin_b=-30,foot_b=-16,upper_f=40,fore_f=60,upper_b=66,fore_b=50)
        FT=[(0,g,0,0,'io'),(.12,{**CR,'hip':-10},0,0,'io'),(.3,{**G(**fk),'hip':90},0,0,'in')]+[(.3+i*.1,{**G(**fk),'hip':90+i*90},0,0,'lin') for i in range(1,8)]+[(1.12,{**CR,'hip':720},0,0,'out'),(1.3,{**g,'hip':720},0,0,'io')]
        make('flip_kick',FT,arm_f=OP,arm_b=OP,hy=[(0,-60,'io'),(.12,-420,'io'),(.32,300,'out'),(.9,300,'io'),(1.12,-420,'in'),(1.3,-70,'io')])
        da=G(chest=-34,head=20,thigh_f=58,shin_f=-60,foot_f=2,thigh_b=-44,shin_b=-34,foot_b=-10,upper_f=-40,fore_f=40,upper_b=-24,fore_b=40)
        make('dash',[(0,da,0,0,'io'),(.4,I(da,chest=-2),0,0,'io')],arm_f=FI,arm_b=FI)
    else:
        CR=G(chest=-12,head=6,thigh_f=46,shin_f=-80,foot_f=34,thigh_b=14,shin_b=-72,foot_b=58)
        make('crouch',[(0,CR,0,0,'io'),(.6,I(CR,chest=-2),0,0,'io'),(1.2,CR,0,0,'io')],True)
        lc=I(CR,upper_f=62,fore_f=-54,chest=-4)
        make('low_cast',[(0,CR,0,0,'io'),(.1,I(CR,upper_f=-30,fore_f=30),-10,0,'io'),(.17,lc,20,0,'out'),(.32,lc,22,0,'io'),(.48,CR,0,0,'io')],arm_f=CA,arm_b=CA)
        up_=G(chest=2,thigh_f=48,shin_f=-78,foot_f=-14,thigh_b=-14,shin_b=-24,foot_b=-22,upper_f=80,fore_f=20,upper_b=104,fore_b=20); dn=G(chest=0,thigh_f=22,shin_f=-42,foot_f=-14,thigh_b=-6,shin_b=-34,foot_b=-16,upper_f=-42,fore_f=14,upper_b=46,fore_b=22)
        for n,p in(('rise',up_),('fall',dn)): make(n,[(0,p,0,0,'io'),(.5,I(p,chest=-2),0,0,'io'),(1.0,p,0,0,'io')],True,arm_f=CA,arm_b=CA,hy=A(0))
        ac=I(up_,chest=-8,upper_f=22,fore_f=-18,upper_b=-140,fore_b=40)
        make('air_cast',[(0,up_,0,0,'io'),(.08,I(up_,upper_f=-50,fore_f=50),0,0,'io'),(.15,ac,16,0,'out'),(.32,ac,18,0,'io'),(.42,dn,0,0,'io')],arm_f=CA,arm_b=CA,hy=A(0))
        dv=G(chest=-16,head=8,thigh_f=-14,shin_f=-26,foot_f=-30,thigh_b=-24,shin_b=-24,foot_b=-30,upper_f=66,fore_f=12,upper_b=78,fore_b=10)
        make('dive_cast',[(0,up_,0,0,'io'),(.1,dv,0,0,'out'),(.6,dv,0,0,'io')],arm_f=CA,arm_b=CA,ring=[(0,0,.5,0),(.1,60,.95,1),(.6,360,.95,1)],hy=A(0))
        st=G(chest=6,head=6,thigh_f=16,shin_f=-34,foot_f=-24,thigh_b=-12,shin_b=-24,foot_b=-24,upper_f=96,fore_f=14,upper_b=112,fore_b=12)
        make('feather_storm',[(0,g,0,0,'io'),(.16,st,0,0,'out'),(1.05,I(st,chest=3,upper_f=6,upper_b=6),0,0,'io'),(1.3,g,0,0,'io')],arm_f=CA,arm_b=CA,ring=[(0,0,.4,0),(.14,90,1.15,1),(1.08,900,1.2,1),(1.3,980,1.6,0)],hy=[(0,-10,'io'),(.16,220,'out'),(1.05,240,'io'),(1.3,-10,'io')])
phys=[]
SC=.75; PG=2048; pages=[];reg=[]
for n,im in sorted(crops.items(),key=lambda q:-q[1].height):
    im=im.convert('RGBA'); A=np.asarray(im).astype(np.float32); al=A[...,3:]/255; w2,h2=max(1,round(im.width*SC)),max(1,round(im.height*SC))
    pm=np.dstack([A[...,:3]*al,A[...,3]]); q=np.dstack([np.asarray(Image.fromarray(pm[...,i]).resize((w2,h2),Image.LANCZOS)) for i in range(4)]); a2=np.clip(q[...,3:],0,255)
    im=Image.fromarray(np.dstack([np.clip(q[...,:3]*255/np.maximum(a2,1),0,255),a2]).astype(np.uint8),'RGBA')
    for p in pages+[None]:
        if p is None: p=dict(im=Image.new('RGBA',(PG,PG)),x=0,y=0,row=0); pages.append(p)
        if p['x']+w2+8>PG and p['y']+p['row']+h2+16<=PG: p['y']+=p['row']+8;p['x']=0;p['row']=0
        if p['x']+w2+8<=PG and p['y']+h2+8<=PG:
            p['im'].paste(im,(p['x'],p['y'])); reg.append((pages.index(p),n,p['x'],p['y'],w2,h2)); p['x']+=w2+8;p['row']=max(p['row'],h2);break
o=[]
for i,p in enumerate(pages):
    fn=NAME+('' if i==0 else f'_{i+1}')+'.png'; p['im'].save(f'{OUT}/{fn}',compress_level=6); o+=([''] if o else [])+[fn,f'size:{PG},{PG}','filter:Linear,Linear']
    for q in reg:
        if q[0]==i:o+=[q[1],'bounds:%d,%d,%d,%d'%q[2:]]
open(f'{OUT}/{NAME}.atlas','w').write('\n'.join(o)+'\n')
json.dump(dict(skeleton=dict(hash=NAME+'-v1',spine='4.2.43',x=-600,y=0,width=1200,height=2150),bones=bones,slots=slots,skins=[dict(name='default',attachments=skin)],physics=phys,animations=anims),open(f'{OUT}/{NAME}.json','w'),separators=(',',':'))
print(NAME,'bones',len(bones),'pages',len(pages),'anims',len(anims),os.path.getsize(f'{OUT}/{NAME}.json')//1024,'KB')
