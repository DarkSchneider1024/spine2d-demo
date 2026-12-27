"""遠側手換成手心面：手腕以上沿用原本手臂，手腕以下換 NB3 手心圖，整隻略暗。far_hand.py <圖層夾上層> <手心圖夾>"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd
S,H=sys.argv[1:3]
def key(c):
    c=c.astype(float); e=np.clip((c[...,1]-np.maximum(c[...,0],c[...,2]))/160,0,1); al=np.clip((1-e-.12)/.76,0,1); a=np.maximum(al,1e-3)[...,None]
    rgb=np.clip((c-(1-a)*np.array([0,255,0]))/a,0,255); rgb[...,1]=np.minimum(rgb[...,1],np.maximum(rgb[...,0],rgb[...,2])); l,n=nd.label(al>.3)
    if n>1: al=al*nd.binary_dilation(l==np.argmax(np.bincount(l.ravel())[1:])+1,iterations=3)
    return np.dstack([rgb*al[...,None],al*255])
raw=np.asarray(Image.open(H+'/hands_raw.png').convert('RGB')); cast=np.asarray(Image.open(H+'/cast_raw.png').convert('RGB').resize((1536,2048),3))
# 款式：(圖, 手臂左上在圖中的位置, 放大倍率, 手臂圖從第幾列開始)
JOB=[('kf','arm',raw,90,200,2.475),('kf','arm_fist',raw,632,200,2.475),('kf','arm_palm',raw,1191,200,2.475),('fd','arm',raw,2043,200,2.475),('fd','arm_cast',cast,540,200,3.3)]
def main():
    for o,k,g,X,Y,z in JOB:
        src=Image.open(f'{S}/lay_{o}/{k}.png'); W,Ht=src.size; A=np.asarray(src).astype(float); bx=CROP[(o,k)]
        xl=max(0,X-70); w_=np.where(np.asarray(src)[...,3].any(0))[0]; q=key(g[:,xl:int(X+(w_.max()-w_.min())*z+70)]); X-=xl; y0,x0=bx[1]-3+387,bx[0]-3; M=Image.new; ch=[]
        for i in range(4):   # 仿射貼回原圖座標：圖層座標 → 生成圖座標
            im=Image.fromarray(nd.gaussian_filter(q[...,i],z*.32).astype(np.float32)); ch.append(np.asarray(im.transform((W,Ht),Image.AFFINE,(z,0,X-x0*z+z/2,0,z,Y-y0*z+z/2),Image.BICUBIC)))
        n=np.dstack(ch); n[...,:3]=np.clip(n[...,:3]/np.maximum(n[...,3:]/255,1e-3),0,255); n[:y0+4]=0
        yy=np.arange(Ht)[:,None]; wr=WRIST[(o,k)]; t=np.clip((yy-(wr-34))/34,0,1)[...,None]; t=t*t*(3-2*t)
        # 同一段前臂的膚色對齊
        b=slice(wr-90,wr-34); m=(A[b][...,3]>250)&(n[b][...,3]>250)&(A[b][...,0]>200)&(n[b][...,0]>200); n[...,:3]=np.clip(n[...,:3]+(np.median(A[b][m][:,:3],0)-np.median(n[b][m][:,:3],0)),0,255)
        pa,pn=A.copy(),n.copy(); pa[...,:3]*=pa[...,3:]/255; pn[...,:3]*=pn[...,3:]/255; r=pa*(1-t)+pn*t; r[...,:3]=r[...,:3]/np.maximum(r[...,3:]/255,1e-3)*np.array([.90,.83,.84])[None,None]**.8
        r[r[...,3]<8]=0; Image.fromarray(np.clip(r,0,255).astype('uint8'),'RGBA').save(f'{S}/lay_{o}/{k}_b.png',compress_level=1); print(o,k,'膚色差',np.round(np.median(A[b][m][:,:3],0)-np.median(n[b][m][:,:3],0),1),'重疊',int(m.sum()))
CROP={};WRIST={}
for o,k,*_ in JOB:
    a=np.asarray(Image.open(f'{S}/lay_{o}/{k}.png'))[...,3]; ys,xs=np.where(a>0); CROP[(o,k)]=(int(xs.min()),int(ys.min()))
    w=(a>128).sum(1); y0=ys.min()+470; seg=w[y0:y0+160]; WRIST[(o,k)]=int(y0+np.argmin(seg)); print(o,k,CROP[(o,k)],a.shape,'手腕',WRIST[(o,k)])
if __name__=='__main__': main()
