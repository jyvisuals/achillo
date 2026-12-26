"""Drawn frames -> one sheet per layer (skin, muscles, bones, floor shadow) with the in-betweens made here. python3 pack2.py <move,..>  -> sheets/<move>-{S,M,B,F}.webp + sheets/<move>.json"""
import sys, os, json, math, cv2, numpy as np, tween as TW, loops as LP, moves2 as MV
CW,CH=640,590; Q=dict(S=80,M=76,B=78)
FOOT=dict(pfpa=('pfpa',17,0.),subtalar=('heel',17,.50),midfoot=('midfoot',28,.62),cuboid=('cuboid',15,.55))
def rgba(p): im=cv2.imread(p,cv2.IMREAD_UNCHANGED); assert im is not None,p; return im
def pm(im): a=im[...,3:].astype('f')/255; return np.dstack([im[...,:3].astype('f')*a,im[...,3].astype('f')])
def un(p): a=np.clip(p[...,3:],0,255); c=np.where(a>.4,p[...,:3]*255/np.maximum(a,1e-3),0); o=np.dstack([c,a]).round().clip(0,255).astype('u1'); o[a[...,0]<2.5]=0; return o
def fit(im,w,h): return un(cv2.resize(pm(im),(w,h),interpolation=cv2.INTER_AREA if im.shape[1]>w else cv2.INTER_CUBIC))
def over(im,ov): a=ov[...,3:].astype('f')/255; b=pm(im); return un(np.dstack([b[...,:3]*(1-a)+ov[...,:3].astype('f')*a,(b[...,3:]*(1-a)+ov[...,3:].astype('f'))]))
def grid(n): return min((c*r-n+.35*abs(c-r),c,r) for c in range(3,8) for r in (-(-n//c),))[1:]
def bleed(f):
    """run the colours on under the see-through part, so the compression has no dark edge to smear in"""
    a=f[...,3:].astype('f')/255; c=f[...,:3].astype('f')*a; o=f.copy(); left=a[...,0]<.03
    for k in (9,41,161):
        cb,ab=cv2.blur(c,(k,k),borderType=cv2.BORDER_REPLICATE),cv2.blur(a,(k,k),borderType=cv2.BORDER_REPLICATE); m=left&(ab>.002); o[m,:3]=(cb[m]/ab[m][:,None]).clip(0,255).round(); left&=~m
    o[left,:3]=(118,128,122); return o
def sheet(F,path,q,aq=82):
    from PIL import Image
    h,w=F[0].shape[:2]; c,r=grid(len(F)); W=np.zeros((r*h,c*w,4),'u1'); F=[bleed(f) for f in F]; F=F+[F[-1]]*(c*r-len(F))
    for k,f in enumerate(F): W[(k//c)*h:(k//c)*h+h,(k%c)*w:(k%c)*w+w]=f
    Image.fromarray(W[...,[2,1,0,3]]).save(path,'WEBP',quality=q,alpha_quality=aq,method=5); return c,r,os.path.getsize(path)
def fill(F,n):
    """n-1 made frames between each two drawn ones"""
    o=[F[0]]
    for a,b in zip(F,F[1:]): o+=TW.mid(a,b,[i/n for i in range(1,n)])+[b]
    return o
def arrowpng(path,w,h,**k): im=LP.arrows(640,path,**k); a=np.array(im)[...,[2,1,0,3]]; return a
def foot(key):
    src,n,pos=FOOT[key]; o=round((720-665)*pos); out={}
    for l in 'SMB':
        F=[]; 
        for i in range(n):
            p=(lambda j:f'fin3/{src}/{j:02d}.png' if l=='S' else f'in1/{src}-{l}/{j:02d}.png')
            if key=='pfpa': im=rgba(p(i//2)) if i%2==0 else TW.mid(rgba(p(i//2)),rgba(p(i//2+1)))[0]
            elif os.path.exists(p(i)): im=rgba(p(i))
            else: im=TW.mid(rgba(p(i-1)),rgba(p(i+1)))[0]
            F.append(im)
        AR=lambda A,**k:np.array(LP.arrows(640,A,scale=720/640,**k))[...,[2,1,0,3]]
        if key=='pfpa': ov=[AR(LP.PUSH,wid=11,halo=True,one=True),AR(LP.POINT,wid=10,one=True)]; F=[over(over(f,ov[0]),ov[1]) for f in F]
        elif key!='cuboid':
            for i in range(n): A=LP.ROCK if key=='subtalar' else LP.TWIST if i<17 else LP.GLIDE; F[i]=over(F[i],AR(A,wid=11 if key=='subtalar' else 10,halo=key=='subtalar'))
        out[l]=[fit(f[o:o+665],CW,CH) for f in F]
    return out
def leg(key,D='legs1',mul=None):
    ex=MV.E[key]; K=len(ex['keys']); out={}; sh=[]
    for i in range(K):
        a=rgba(f'{D}/{key}-sh/{i:02d}.png')[...,3].astype('f')/255 if os.path.exists(f'{D}/{key}-sh/{i:02d}.png') else None; sh.append(a)
    for l in 'SMB':
        F=[]
        for i in range(K):
            im=rgba(f'{D}/{key}-{l}/{i:02d}.png')
            if sh[i] is not None:      # take the floor shadow back out, it gets a layer of its own
                h,w=im.shape[:2]; s=cv2.GaussianBlur(cv2.resize((.27*(1-np.exp(-sh[i]/.24))*255).astype('u1'),(w,h),interpolation=cv2.INTER_CUBIC),(0,0),2.2).astype('f')/255; o=im[...,3].astype('f')/255; al=np.clip((o-s)/np.maximum(1-s,1e-3),0,1); al[al<.012]=0; c=(im[...,:3].astype('f')*o[...,None]-np.array([38,42,36],'f')*((1-al)*s)[...,None])/np.maximum(al,1e-3)[...,None]; im=np.dstack([np.where(al[...,None]>.01,c,0),al*255]).round().clip(0,255).astype('u1')
            F.append(im)
        out[l]=F
    sh=[a if a is not None or sh[0] is None else (sh[i-1]+sh[(i+1)%K])/2 for i,a in enumerate(sh)]      # every other floor shadow of the march is the mean of its neighbours
    if sh[0] is not None: h,w=out['S'][0].shape[:2]; out['F']=[np.dstack([np.full((h//2,w//2,3),(38,42,36),'u1'),(cv2.GaussianBlur(cv2.resize((.27*(1-np.exp(-a/.24))*255).astype('f'),(w//2,h//2),interpolation=cv2.INTER_CUBIC),(0,0),1.6)-2.6).clip(0,255).round().astype('u1')]) for a in sh]
    m=mul or (1 if ex.get('whole') else 3 if K<=4 else 2)
    if m>1: out={l:fill(F,m) for l,F in out.items()}
    if key in ARR: out={l:([over(f,ARR[key](i/(len(F)-1),f.shape[1],f.shape[0])) for i,f in enumerate(F)] if l!='F' else F) for l,F in out.items()}
    return out
ARR={}
def pack(key):
    out=foot(key) if key in FOOT else leg(key)
    if MV.E.get(key,{}).get('whole'): out={l:[fit(f,560,516) for f in F] if l!='F' else F for l,F in out.items()}      # many frames: smaller cells keep the sheet light
    m=dict(frames=len(out['S']))
    for l,F in out.items(): c,r,b=sheet(F,f'sheets/{key}-{l}.webp',Q.get(l,60),82 if l!='F' else 100); m['grid']=[c,r]; m[l]=b
    m['cell']=[out['S'][0].shape[1],out['S'][0].shape[0]]; json.dump(m,open(f'sheets/{key}.json','w')); print(key,m,'total %.0f KB'%(sum(m[l] for l in out)/1024),flush=True); return m
if __name__=='__main__': [pack(k) for k in sys.argv[1].split(',')]
