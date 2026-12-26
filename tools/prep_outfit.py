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
    f=L('skirt_f'); f[...,3]*=np.where(yy<830,ss((yy-745)/70),1)
    lining=(f[...,0]<150)&(f[...,0]-f[...,1]>25)&(xx>722)&(yy>1330); lining=nd.binary_opening(lining,iterations=2)
    O=dict(hair=L('hair'),skirt_b=L('skirt_b'),leg=L('leg'),torso=t,skirt_f=f,head=L('head'),arm=L('arm'),arm_fist=L('arm_fist'),arm_palm=L('arm_palm'))
    order=['hair','skirt_b','leg_b','leg','head','torso','skirt_f','arm']; off=(-27,-36)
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
