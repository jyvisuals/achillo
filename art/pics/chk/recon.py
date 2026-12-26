"""put the small sheets back together the way the app does and compare with the drawn frames. python3 chk/recon.py <move> [out.png]"""
import sys, os, json, numpy as np, cv2; sys.path.insert(0,'/home/claude/foot'); os.chdir('/home/claude/foot')
from PIL import Image; import pack3 as Q, pack2 as P
def load(key):
    m=json.load(open('app/loops.json'))[key]; S={k:np.asarray(Image.open(f'app/{key}-{k}.avif').convert('RGBA')).astype('f')/255 for k in 'smbrf' if os.path.exists(f'app/{key}-{k}.avif')}; return m,S
def cell(W,b,i,H,Wd,k=1):
    x,y,w,h,c=b[:5]; w//=k; h//=k
    if len(b)>5: w,h=b[5:7]
    a=W[(i//c)*h:(i//c)*h+h,(i%c)*w:(i%c)*w+w]; a=np.dstack([a[...,:3]*a[...,3:],a[...,3]])
    if k>1 or len(b)>5: a=cv2.resize(a,(b[2],b[3]),interpolation=cv2.INTER_LINEAR); 
    o=np.zeros((H,Wd,4),'f'); o[y:y+b[3],x:x+b[2]]=a[:H-y,:Wd-x]; return o
def app(m,S,i,see):
    H,W=m['h'],m['w']; o=cell(S['s'],m['s'],i,H,W)
    if see>0:
        a=min(1,see); mm=1 if see<=1 else 2-see; r=cell(S['r'],m['m'],i,H,W,2)[...,3:]; o=o*(1-r*a); 
        if mm>0: o=o+cell(S['m'],m['m'],i,H,W)*a*mm*r
        if mm<1: o=o+cell(S['b'],m['m'],i,H,W)*a*(1-mm)*r
        o=np.minimum(o,1)
    if 'f' in S:
        x,y,w,h,c,_,_,g=m['f']; X,Y=W/m['fs'][0],H/m['fs'][1]; j,k=(i//c)*(h+2*g)+g,(i%c)*(w+2*g)+g; q=S['f'][j:j+h,k:k+w]; q=np.dstack([q[...,:3]*q[...,3:],q[...,3]]); f=cv2.warpAffine(q,np.float32([[X,0,x*X+(X-1)/2],[0,Y,y*Y+(Y-1)/2]]),(W,H),flags=cv2.INTER_LINEAR); o=o+f*(1-o[...,3:])
    return o
def on(o,bg): return (o[...,:3]+np.array(bg,'f')/255*(1-o[...,3:]))*255
def drawn(out,i,l,bg):
    h,w=out['S'][0].shape[:2]; f=out[l][i][...,[2,1,0,3]].astype('f')/255; o=np.dstack([f[...,:3]*f[...,3:],f[...,3]])
    if 'F' in out: g=cv2.resize(out['F'][i],(w,h),interpolation=cv2.INTER_LINEAR)[...,[2,1,0,3]].astype('f')/255; g=np.dstack([g[...,:3]*g[...,3:],g[...,3]]); o=o+g*(1-o[...,3:])
    return on(o,bg)
def ssim(a,b,m):
    a=cv2.cvtColor(a.astype('f'),cv2.COLOR_RGB2GRAY); b=cv2.cvtColor(b.astype('f'),cv2.COLOR_RGB2GRAY); g=lambda x:cv2.GaussianBlur(x,(0,0),1.5); A,B=g(a),g(b); va,vb,cv=g(a*a)-A*A,g(b*b)-B*B,g(a*b)-A*B; return (((2*A*B+6.5)*(2*cv+58.5))/((A*A+B*B+6.5)*(va+vb+58.5)))[m].mean()
if __name__=='__main__':
    key=sys.argv[1]; m,S=load(key); out=Q.frames(key); n=m['n']; L=(231,235,229); D=(13,21,18); ims=[]
    for see,l in ((0,'S'),(1,'M'),(2,'B')):
        r=[]
        for i in (0,n//3,n-1):
            for bg in (L,D):
                a=on(app(m,S,i,see),bg); b=drawn(out,i,l,bg); mk=out['S'][i][...,3]>8; r.append((10*np.log10(65025/np.mean((a-b)[mk]**2)),ssim(a,b,mk),np.percentile(np.abs(a-b).max(-1),99.9)))
        r=np.array(r); print(key,l,'psnr %.1f  ssim %.4f (worst frame %.4f)  99.9%% of pixels within %.0f'%(r[:,0].mean(),r[:,1].mean(),r[:,1].min(),r[:,2].max()))
        ims.append(np.vstack([drawn(out,n-1,l,L),on(app(m,S,n-1,see),L)]))
    if len(sys.argv)>2: cv2.imwrite(sys.argv[2],np.hstack(ims)[...,::-1].clip(0,255).astype('u1'))
