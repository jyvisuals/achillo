"""Small sheets for the app. python3 pack3.py <move,..|all>  -> app/<move>-{s,m,b,r,f}.avif + app/loops.json
s = the whole picture with skin on. m and b hold only the part that changes under the skin (muscles, bones); r is that part's soft outline;
f = the floor shadow, which never fades. The app draws  s*(1-r*see) + (m or b)*r*see  on f, so nothing doubles up while it fades and no seam shows."""
import sys, os, json, io, time, pickle, cv2, numpy as np
from PIL import Image
import pack2 as P, moves2 as MV
OUT='app'; os.makedirs(OUT,exist_ok=True)
QS=dict(s=58,m=48,b=48); ALL=['pump','dance','subtalar','midfoot','cuboid','kneewall','pfpa','balance','tib','wallcalf','standcalf','tiptoe','wcalf','pfwall','invwall','stepdown','stepheel']
BG=(229,235,231)
def frames(key):
    f=f'/tmp/cx/{key}.pkl'
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    out=P.foot(key) if key in P.FOOT else P.leg(key)
    if MV.E.get(key,{}).get('whole'): out={l:[P.fit(x,560,516) for x in F] if l!='F' else F for l,F in out.items()}
    os.makedirs('/tmp/cx',exist_ok=True); pickle.dump(out,open(f,'wb')); return out
def comp(f,bg=BG): a=f[...,3:].astype('f')/255; return f[...,:3].astype('f')*a+np.array(bg,'f')*(1-a)
def region(out):
    """soft outline (0..1) of everything that differs between skin and muscles or bones, per frame"""
    R=[]
    for i in range(len(out['S'])):
        s=comp(out['S'][i]); d=np.zeros(s.shape[:2],'f')
        for l in 'MB': d=np.maximum(d,np.maximum(np.abs(comp(out[l][i])-s).max(-1),np.abs(out[l][i][...,3].astype('f')-out['S'][i][...,3])))
        core=(cv2.GaussianBlur(d,(0,0),1.3)>14).astype('u1'); core=cv2.morphologyEx(core,cv2.MORPH_OPEN,cv2.getStructuringElement(2,(5,5)))
        k,lab,st,_=cv2.connectedComponentsWithStats(core); big=max([st[j][4] for j in range(1,k)] or [1]); core=np.isin(lab,[j for j in range(1,k) if st[j][4]>max(300,.004*big)]).astype('u1')
        core=cv2.morphologyEx(core,cv2.MORPH_CLOSE,cv2.getStructuringElement(2,(21,21))); m=cv2.dilate(core,cv2.getStructuringElement(2,(17,17))).astype('f'); R.append(np.clip(cv2.GaussianBlur(m,(0,0),2.6)*1.25-.12,0,1))
    return R
def box(U,pad,W,H,even=4):
    ys,xs=np.where(U); x0,y0,x1,y1=max(0,xs.min()-pad),max(0,ys.min()-pad),min(W,xs.max()+1+pad),min(H,ys.max()+1+pad); x0-=x0%even; y0-=y0%even; w=-(-(x1-x0)//even)*even; h=-(-(y1-y0)//even)*even; return int(x0),int(y0),int(min(w,W-x0)),int(min(h,H-y0))
def cols(n,w,h):
    """columns that give the squarest sheet with neither side over 4096"""
    b=[(max(c*w,-(-n//c)*h),c) for c in range(1,n+1) if c*w<=4096 and -(-n//c)*h<=4096]; return min(b)[1]
def sheet(F,c,g=0):
    n=len(F); r=-(-n//c); G=[cv2.copyMakeBorder(P.bleed(f),g,g,g,g,cv2.BORDER_REPLICATE) for f in F]; h,w=G[0].shape[:2]; G+= [G[-1]]*(c*r-n); W=np.zeros((r*h,c*w,4),'u1')
    for k,f in enumerate(G): W[(k//c)*h:(k//c)*h+h,(k%c)*w:(k%c)*w+w]=f
    return W[...,[2,1,0,3]]
def save(W,path,q,qa,speed=4,**adv):
    W=np.pad(W,((0,W.shape[0]%2),(0,W.shape[1]%2),(0,0)),'edge')  # even sizes open everywhere
    Image.fromarray(W).save(path,'AVIF',quality=q,speed=speed,codec='aom',subsampling='4:2:0',advanced={'c:tune':'ssim','a:end-usage':'q','a:cq-level':str(qa),**adv}); return os.path.getsize(path)
def keep_skin(Z,k=.8):
    """compression eats the faint skin mottling first, so lift it a little before packing (it comes back out at about its drawn strength)"""
    a=Z[...,3]>250; hsv=cv2.cvtColor(Z[...,:3],cv2.COLOR_RGB2HSV); sk=cv2.erode((a&(hsv[...,0]<22)&(hsv[...,1]>45)&(hsv[...,2]>90)).astype('u1'),np.ones((9,9),'u1')); m=cv2.GaussianBlur(cv2.dilate(sk,np.ones((5,5),'u1')).astype('f'),(0,0),3)[...,None]
    x=Z[...,:3].astype('f'); b=cv2.GaussianBlur(x,(0,0),.7)-cv2.GaussianBlur(x,(0,0),3.5); w=np.exp(-(cv2.GaussianBlur(np.abs(b).mean(-1),(0,0),2.5)/2.2)**2)[...,None]; return np.dstack([(x+k*b*m*w).clip(0,255).round().astype('u1'),Z[...,3]])
def shrink(f,w,h):
    """smaller, with the colours weighted by how solid they are"""
    a=f[...,3:].astype('f')/255; c=cv2.resize(f[...,:3].astype('f')*a,(w,h),interpolation=cv2.INTER_AREA); a=cv2.resize(a,(w,h),interpolation=cv2.INTER_AREA)[...,None]; return np.dstack([(c/np.maximum(a,1e-3)).clip(0,255),a*255]).round().astype('u1')
GUT=4 # a faint shadow shows its neighbour's edge first, so its cells keep this much room between them
def floor(key,out,m,speed=4):
    n=len(out['F']); fh,fw=out['F'][0].shape[:2]; bf=box(np.max([f[...,3] for f in out['F']],0)>0,1,fw,fh,2); c=cols(n,bf[2]+2*GUT,bf[3]+2*GUT); m['f']=[*bf,c,bf[2],bf[3],GUT]; m['fs']=[fw,fh]
    return save(sheet([f[bf[1]:bf[1]+bf[3],bf[0]:bf[0]+bf[2]] for f in out['F']],c,GUT),f'{OUT}/{key}-f.avif',30,18,speed)
def pack(key,speed=4):
    t=time.time(); out=frames(key); n=len(out['S']); H,W=out['S'][0].shape[:2]; R=region(out); m=dict(n=n,w=W,h=H); size={}
    bs=box(np.max([f[...,3] for f in out['S']],0)>3,2,W,H); br=box(np.max(R,0)>.004,0,W,H)
    cut=lambda f,b:f[b[1]:b[1]+b[3],b[0]:b[0]+b[2]]
    c=cols(n,bs[2],bs[3]); m['s']=[*bs,c]; k=min(1,(8.8e6/(c*bs[2]*-(-n//c)*bs[3]))**.5)  # some decoders stop at 8.9 megapixels: draw a bigger sheet's cells a little smaller
    if k<1: cw,ch=int(bs[2]*k)//4*4,int(bs[3]*k)//4*4; m['s']+=[cw,ch]
    fit=(lambda f:f) if k==1 else (lambda f:shrink(P.bleed(f),cw,ch))
    size['s']=save(keep_skin(sheet([fit(cut(f,bs)) for f in out['S']],c)),f'{OUT}/{key}-s.avif',QS['s'],26,speed)
    c=cols(n,br[2],br[3]); m['m']=[*br,c]
    for l in 'MB': size[l.lower()]=save(sheet([cut(np.dstack([f[...,:3],f[...,3]*(cv2.dilate(r,np.ones((5,5),'u1'))>.002)]),br) for f,r in zip(out[l],R)],c),f'{OUT}/{key}-{l.lower()}.avif',QS[l.lower()],34,speed)
    half=lambda a,b:cv2.resize(cut(a,b),(b[2]//2,b[3]//2),interpolation=cv2.INTER_AREA)
    size['r']=save(sheet([np.dstack([np.zeros((br[3]//2,br[2]//2,3),'u1'),(half(r,br)*255).round().astype('u1')]) for r in R],c),f'{OUT}/{key}-r.avif',30,16,speed)
    if 'F' in out:
        size['f']=floor(key,out,m,speed)
    J=json.load(open(f'{OUT}/loops.json')) if os.path.exists(f'{OUT}/loops.json') else {}; J[key]=m; json.dump(J,open(f'{OUT}/loops.json','w'))
    print(key,n,'frames',{k:v//1024 for k,v in size.items()},'KB, total',sum(size.values())//1024,'KB; s',m['s'],'m',m['m'],'%.0f s'%(time.time()-t),flush=True); return m
if __name__=='__main__':
    sp=int(os.environ.get('SPEED','4')); [pack(k,sp) for k in (ALL if sys.argv[1]=='all' else sys.argv[1].split(','))]
