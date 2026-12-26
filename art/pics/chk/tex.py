import sys, os, numpy as np, cv2, time, io; sys.path.insert(0,'/home/claude/foot'); os.chdir('/home/claude/foot')
import pack3 as Q, pack2 as P; from PIL import Image
def hp(x): g=cv2.cvtColor(x.astype('f'),cv2.COLOR_RGB2GRAY); return cv2.GaussianBlur(g,(0,0),.8)-cv2.GaussianBlur(g,(0,0),5)
def run(key,l,tests):
    out=Q.frames(key); F=out[l]; H,W=F[0].shape[:2]; b=Q.box(np.max([f[...,3] for f in F],0)>3,2,W,H); c=Q.cols(len(F),b[2],b[3]); Z=Q.sheet([f[b[1]:b[1]+b[3],b[0]:b[0]+b[2]] for f in F],c); a=Z[...,3]>250; rgb=Z[...,:3].astype('f'); hsv=cv2.cvtColor(Z[...,:3],cv2.COLOR_RGB2HSV)
    skin=a&(hsv[...,0]<22)&(hsv[...,1]>45)&(hsv[...,2]>90); skin=cv2.erode(skin.astype('u1'),np.ones((13,13),'u1'))>0; h0=hp(rgb); e0=h0[skin].std()
    for nm,fmt,kw in tests:
        t=time.time(); f=io.BytesIO(); Image.fromarray(Z).save(f,fmt,**kw); o=np.asarray(Image.open(io.BytesIO(f.getvalue())).convert('RGBA'))[...,:3].astype('f'); h=hp(o); cc=np.corrcoef(h[skin],h0[skin])[0,1]
        print(f'{key} {l} {nm:22s} {len(f.getvalue())//1024:5d} KB  skin texture kept {100*h[skin].std()/e0:3.0f}%  match {cc:.2f}  psnr {10*np.log10(65025/np.mean((o-rgb)[a]**2)):.1f}  {time.time()-t:.0f}s',flush=True)
A=lambda q,sp=6,**adv:dict(quality=q,speed=sp,codec='aom',advanced={'a:end-usage':'q','a:cq-level':'28',**adv})
if __name__=='__main__':
    T=[('webp q80 (mockup)','WEBP',dict(quality=80,alpha_quality=82,method=5))]+[(f'avif q{q} {t}','AVIF',A(q,**{'c:tune':t})) for q,t in ((54,'ssim'),(62,'ssim'),(70,'ssim'),(56,'iq'),(64,'iq'),(70,'iq'))]
    for k in sys.argv[1].split(','): run(k,'S',T)
