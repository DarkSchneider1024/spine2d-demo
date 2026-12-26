"""綠幕去背：像素 = a*前景 + (1-a)*綠；墨線、羽毛尖保留半透明邊，不留綠邊也不切線"""
import sys,os,glob,numpy as np
from PIL import Image
from scipy import ndimage as nd
P=os.path.dirname(os.path.abspath(__file__))+'/'
for raw in sorted(glob.glob(P+sys.argv[1]+'_*_raw.*')):
    k=os.path.basename(raw).split('_raw')[0]
    if 'vfx' in k: continue
    im=Image.open(raw).convert('RGB'); im=im if im.size==(1728,2304) else im.resize((1728,2304),Image.LANCZOS); p=np.asarray(im).astype(np.float32)
    old=np.asarray(Image.open(P+'cut_old/%s.png'%k))[...,3]>8
    e=np.clip(p[...,1]-p[...,::2].max(-1),0,None)/254; a=np.clip((1-e-.07)/.9,0,1)
    G=np.array([0,254,0],np.float32); F=np.clip((p-(1-a)[...,None]*G)/np.maximum(a,.08)[...,None],0,255); F[...,1]=np.minimum(F[...,1],F[...,::2].max(-1))
    # colour of nearly transparent pixels comes from the nearest solid one
    solid=a>.45; i=nd.distance_transform_edt(~solid,return_distances=False,return_indices=True); F=np.where(solid[...,None],F,F[i[0],i[1]])
    a*=nd.binary_dilation(old,iterations=5)
    Image.fromarray(np.dstack([F,a*255]).round().astype(np.uint8),'RGBA').save(P+'cut/%s.png'%k,compress_level=1); print(k,end=' ')
