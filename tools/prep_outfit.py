import sys, numpy as np, os
from PIL import Image, ImageDraw
from scipy import ndimage as nd
P=os.path.dirname(os.path.abspath(__file__))+'/'; W,H=1728,2304; c=sys.argv[1]; os.makedirs(P+'lay_'+c,exist_ok=True)
L=lambda k:np.asarray(Image.open(P+'cut/%s_%s.png'%(c,k))).astype(np.float32).copy()
org=np.asarray(Image.open(P+c+'_side.png').convert('RGB').resize((W,H),Image.LANCZOS)).astype(np.float32)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); ss=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
def poly(pts,s=1.125,soft=0):
    im=Image.new('L',(W,H),0);ImageDraw.Draw(im).polygon([(x*s,y*s) for x,y in pts],fill=255);a=np.asarray(im).astype(np.float32)/255
    return nd.gaussian_filter(a,soft) if soft else a
O={}
dark=lambda a,k:np.dstack([a[...,:3]*np.array(k),a[...,3]])
if c=='kf':
    t=L('torso'); red=(t[...,0]>t[...,2]+45)|((t[...,0]>120)&(t[...,1]>90)); 
    t[...,3]*=np.where((xx<790)|(xx>905),1-ss((yy-1150)/60),1)
    blk=(t[...,:3].max(-1)<95)&(xx>740)&(xx<925)&(yy>1060); blk=nd.binary_dilation(blk,iterations=2); el=1-ss((((xx-830)/105)**2+((yy-1040)/95)**2-0.85)/.3); t[...,3]*=np.where(blk&(yy>1060),el,1)
    dk=nd.binary_dilation((t[...,0]-t[...,1]<75)&(yy>940),iterations=3); t[...,3]*=np.where(dk&(xx<850),1-ss((yy-945)/25)*(1-ss((xx-812)/36)),1)
    # 拿掉短褲：髖側補成大腿的膚色，骨盆前側那塊拿掉（由旗袍前後片遮住）
    def bare(g):
        g=g.copy(); prof=g[1290:1312]; X0=[];X1=[]
        for q in prof: r=np.nonzero(q[:,3]>128)[0]; X0.append(r[0]);X1.append(r[-1])
        px0,px1=int(np.median(X0)),int(np.median(X1)); pr=prof.mean(0); ys=np.arange(925,1300); xl=[];xr=[]
        for y in ys:
            r=np.nonzero(g[y,:,3]>128)[0]
            if not len(r): xl.append(np.nan);xr.append(np.nan);continue
            xl.append(max(r[0],722+max(0,1130-y)*.10));xr.append(r[-1])
        ok=~np.isnan(xl); ys=ys[ok];xl=nd.gaussian_filter1d(np.array(xl)[ok],10,mode='nearest');xr=nd.gaussian_filter1d(np.array(xr)[ok],14,mode='nearest'); out=g.copy(); xs=np.arange(W,dtype=np.float32); mid=(px0+px1)/2
        for y,l,q in zip(ys,xl,xr):
            u=np.where(xs<(l+q)/2,np.minimum(px0+(xs-l),mid),np.maximum(px1-(q-xs),mid)); wv=min(1,max(0,(1300-y)/30)); row=np.stack([np.interp(u,xs,pr[:,k]) for k in range(4)],1); out[y]=g[y]*(1-wv)+row*wv
        top=ys[0]; out[:top]=0; hw=np.clip((yy-(top+0))/1.0,0,1); cy=top+95; rr=((xx-(xl[95]+xr[95])/2)/((xr[95]-xl[95])/2+1))**2+(np.minimum(0,yy-cy)/95)**2; out[...,3]*=np.where(yy<cy,1-ss((rr-.95)/.07),1); return out
    X=lambda p:[((x+120)/1.125,(y+750)/1.125) for x,y in p]
    hole=poly([((x+620)/1.125,(y+750)/1.125) for x,y in [(134,228),(238,216),(250,262),(262,300),(276,350),(286,410),(296,520),(104,520),(110,470),(124,330)]],soft=1.2); t[...,3]*=1-hole
    I2=poly([((x+620)/1.125,(y+750)/1.125) for x,y in [(131,170),(243,170),(251,262),(262,300),(110,300),(124,250)]],soft=.6); t[...,3]*=1-I2*np.clip((yy-950)/2,0,1)
    st=Image.new('RGBA',(W*2,H*2),(0,0,0,0)); dr=ImageDraw.Draw(st)
    for p,q in (((128,255),(250,199)),((129,212),(252,248))):
        a0,b0=[(2*(x+620),2*(y+750)) for x,y in(p,q)]; dr.line([a0,b0],fill=(22,16,18,255),width=24); dr.line([a0,b0],fill=(58,52,54,255),width=16)
    st=np.asarray(st.resize((W,H),Image.LANCZOS)).astype(np.float32); trim=(L('torso')[...,3]>200)&(hole<.5)&(yy>940)&(I2<.5); ka=st[...,3:]/255*(~trim)[...,None]; na=ka+t[...,3:]/255*(1-ka); t=np.dstack([(st[...,:3]*ka+t[...,:3]*t[...,3:]/255*(1-ka))/np.maximum(na,1e-3),na*255])
    LG=bare(L('leg')); sb=L('skirt_b')
    sk_=np.median(LG[1150:1250,780:840,:3].reshape(-1,3),0); band=poly([((x+620)/1.125,(y+750)/1.125) for x,y in [(118,184),(252,184),(250,247),(190,231),(128,253)]],soft=.8)*(~((L('torso')[...,3]>200)&(I2<.02)&(yy>940)))   # 綁帶後面整塊補成不透明膚色，下緣藏在最後一條綁帶底下
    ta=t[...,3:]/255; ba=band[...,None]; na=ta+ba*(1-ta); t=np.dstack([(t[...,:3]*ta+sk_*ba*(1-ta))/np.maximum(na,1e-3),na*255])
    f=L('skirt_f'); f[...,3]*=np.where(yy<830,ss((yy-745)/70),1)
    lining=(f[...,0]<150)&(f[...,0]-f[...,1]>25)&(xx>722)&(yy>1330); lining=nd.binary_opening(lining,iterations=2)
    O=dict(hair=L('hair'),skirt_b=L('skirt_b'),leg=LG,torso=t,skirt_f=f,head=L('head'),arm=L('arm'),arm_fist=L('arm_fist'),arm_palm=L('arm_palm'))
    ns=sb.copy(); py=[930,1050,1210,1450,1800,2200]; px=[1728-600-2*(v-960) for v in(1090,1078,1056,1046,1040,1038)]; ed=[]; ys=np.arange(930,1900)
    for y in ys:
        c0=int(np.interp(y,py,px)); q=sb[y,c0-45:c0+45]; r=np.nonzero((q[:,3]>128)&(q[:,:3].max(-1)<88)&(q[:,0]-q[:,1]<26))[0]; ed.append(c0-45+r[0] if len(r) else np.nan)
    ed=np.array(ed,float); k_=~np.isnan(ed); ed=np.interp(ys,ys[k_],ed[k_]); ed=nd.gaussian_filter1d(nd.median_filter(ed,61,mode='nearest'),12,mode='nearest'); print('滾邊',ed[::160].round())
    lim=np.interp(yy[:,0],ys,ed)[:,None]; ns[...,3]*=np.clip(xx-lim+1.5,0,1)
    ns[...,3]*=ss((yy-950)/40); O['skirt_n']=ns
    ref_=LG[1150:1250,780:840,:3].reshape(-1,3); fa=poly([((x+620)/1.125,(y+750)/1.125) for x,y in [(118,196),(252,196),(268,300),(262,345),(112,345)]],soft=3)   # 綁帶後面的膚色底
    O['hipfill']=np.dstack([np.broadcast_to(np.median(ref_,0),(H,W,3)),fa*255]).astype(np.float32)
    order=['hair','skirt_b','leg_b','hipfill','leg','head','torso','skirt_n','skirt_f','arm']; off=(-27,-36)
else:
    t=L('torso'); t[...,3]*=ss((yy-470)/40)                                        # no second neck behind the head
    h=L('head'); h[...,3]*=np.where((yy>500)&(xx>520),1-ss((yy-515)/45),1)
    white=(org.max(-1)-org.min(-1)<34)&(org.min(-1)>150)|((org.max(-1)-org.min(-1)<30)&(np.abs(org-131).max(-1)>14))
    gen=L('skirt_f'); back=L('skirt_b')
    front=poly([(270,820),(640,820),(760,960),(850,1190),(880,1325),(860,1360),(800,1390),(690,1392),(640,1350),(560,1300),(500,1262),(462,1190),(448,1100),(436,1075),(424,1135),(400,1170),(380,1215),(300,1215),(280,1100)],soft=1.2)
    arm=nd.binary_dilation(L('arm')[...,3]>8,iterations=5)
    skin=(org[...,0]-org[...,2]>30); skin=nd.binary_dilation(nd.binary_opening(skin,iterations=2),iterations=3)
    bg=(np.abs(org-131).max(-1)<10); lab,n=nd.label(bg); bg=lab==lab[5,5]
    ok=~arm&~skin&~nd.binary_dilation(bg,iterations=1)
    a=gen.copy(); m=ok&(front>0.02); a[m,:3]=org[m]; a[...,3]=np.where(m,255*front,np.where(arm&(front>.02),gen[...,3]*(yy<1445),0))
    a[...,3]=np.where((gen[...,3]>8)&(yy<1200)&(front>.02),np.maximum(a[...,3],gen[...,3]*front),a[...,3]); a[...,3]*=ss((yy-905)/70)
    a[bg&~nd.binary_dilation(~bg,iterations=2),3]=0
    t[...,3]*=1-ss((yy-985)/12)
    dk=(a[...,:3].max(-1)<120)&(xx>690)&(yy<1080); dk=nd.binary_dilation(dk,iterations=3); a[dk,3]=0
    lb2,n2=nd.label(a[...,3]>40); sz=nd.sum(np.ones_like(lb2),lb2,range(1,n2+1)); a[...,3]=np.where(lb2==1+np.argmax(sz),a[...,3],0)
    farp=poly([(270,1090),(436,1075),(424,1135),(400,1160),(470,1600),(500,1640),(380,1560),(290,1230)],soft=.8)
    m=~skin&~nd.binary_dilation(bg,iterations=1)&(farp>0.02); lab,n=nd.label(m); big=1+np.argmax(nd.sum(m,lab,range(1,n+1))); m=lab==big
    b=back.copy(); L0=[];R0=[];Y=[]; last=None
    for y in range(1200,1900):
        r=np.nonzero(m[y])[0]; q=np.nonzero(back[y,:,3]>200)[0]
        if not len(q): continue
        if len(r): last=(r[-1]-16,y); x0=last[0]
        elif last is None: continue
        else: u=(y-last[1])/110; x0=last[0]+(q[0]+6-last[0])*min(1,u)**.6
        Y.append(y);L0.append(x0);R0.append(q[0]+8)
    Y=np.array(Y);L0=nd.gaussian_filter1d(np.array(L0,float),5);R0=np.array(R0,float)
    fill=np.zeros((H,W),np.float32)
    for y,x0,x1 in zip(Y,L0,R0):
        if x1>x0: fill[y,int(x0):int(x1)]=1
    fill=nd.binary_closing(fill>0,iterations=6); sm=nd.gaussian_filter(fill.astype(np.float32),1.2)
    base=np.array([196,190,199],np.float32); fold=1+.045*np.sin((xx-.18*yy)/17)+.03*np.sin((xx-.1*yy)/7.5)-.10*ss((1500-yy)/300)
    lin=base*fold[...,None]; edge=fill&~nd.binary_erosion(fill,iterations=3)&(yy>last[1]); lin=np.where(nd.gaussian_filter(edge.astype(np.float32),.8)[...,None]>.5,np.array([110,102,112],np.float32),lin)
    under=(sm>0)&(b[...,3]<250); ba=b[...,3:]/255; mix=b[...,:3]*ba+lin*(1-ba); b=np.where(under[...,None],np.dstack([mix,np.maximum(b[...,3],255*sm)]),b)
    mm=(np.clip(nd.gaussian_filter(nd.binary_erosion(m,iterations=2).astype(np.float32),1.2)*1.6,0,1)*np.clip(farp*1.5,0,1))[...,None]; ba=b[...,3:]/255; na=mm+ba*(1-mm); b=np.dstack([(org*mm+b[...,:3]*ba*(1-mm))/np.maximum(na,1e-3),na*255])
    t[...,3]*=np.where(yy>930,np.minimum(1,nd.gaussian_filter(a[...,3],1)/200),1)
    def cap(v):
        d=nd.distance_transform_edt(v[...,3]>128); k=1-ss((yy-590)/70); v[...,3]*=1-k*(1-ss((d-3)/20)); return v
    # smooth the cut hem of the front skirt and close it with a thin ink line
    sm=np.clip((nd.gaussian_filter((a[...,3]>128).astype(np.float32),2.2)-.42)/.16,0,1); inner=nd.binary_erosion(~bg,iterations=6); low=yy>1080
    a[...,3]=np.where(low,np.minimum(a[...,3],255*sm),a[...,3]); d=nd.distance_transform_edt(a[...,3]>100); ink=(np.clip(1-np.abs(d-1.6)/1.8,0,1)*(low&inner)*.75)[...,None]
    a[...,:3]=a[...,:3]*(1-ink)+np.array([112,102,108],np.float32)*ink
    O=dict(hair=L('hair'),skirt_b=b,leg=L('leg'),torso=t,skirt_f=a,head=h,arm=cap(L('arm')),arm_cast=cap(L('arm_cast')))
    order=['hair','skirt_b','leg_b','leg','torso','skirt_f','head','arm']; off=(-45,-22)
lb=dark(O['leg'],(.90,.83,.84)); 
lb[...,3]*=ss((yy-1090)/50) if c=='kf' else ss((yy-1140)/60)
O['leg_b']=lb
for k in list(O):
    if k.startswith('arm'): O[k+'_b']=dark(O[k],(.90,.83,.84))
for k,v in O.items():
    v[v[...,3]<8]=0; Image.fromarray(v.clip(0,255).astype(np.uint8),'RGBA').transpose(Image.FLIP_LEFT_RIGHT).save(P+'lay_%s/%s.png'%(c,k),compress_level=1)
cv=Image.new('RGBA',(W,H),(131,131,131,255))
for k in order:
    im=Image.open(P+'lay_%s/%s.png'%(c,k)); 
    cv.alpha_composite(im) if k!='leg_b' else cv.paste(im,(-off[0],off[1]),im)
B=Image.fromarray(org.astype(np.uint8)).transpose(Image.FLIP_LEFT_RIGHT); C=cv.convert('RGB'); d=np.abs(np.asarray(B).astype(int)-np.asarray(C)).max(-1)
fg=np.abs(np.asarray(B).astype(int)-131).max(-1)>12; print(c,'前景差異>40 的比例 %.2f%%'%(100*((d>40)&fg).sum()/fg.sum()))
s=Image.new('RGB',(W*3,H));s.paste(B,(0,0));s.paste(C,(W,0));s.paste(Image.fromarray(np.clip(d*2,0,255).astype(np.uint8)),(W*2,0));s.crop((0,80,W*3,H)).resize((1944,834)).save(P+c+'_cmp.png')
