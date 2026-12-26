"""Real left leg (BodyParts3D: skeleton, muscles, tendons) fitted inside the model's leg, hip to toes. The foot keeps the fit the hands were checked against.
Rest frame: origin at the ankle, x+ outer side, y- toes, z up. Metres. -> anat.pk"""
import numpy as np, struct, pickle, os, sys, body as B, sit, grasp as G, footmap as FM
from scipy.spatial import cKDTree
D='/home/claude/bones/bp/assets/BodyParts3D_data/stl/'
def stl(i):
    b=open(D+f'FMA{i}.stl','rb').read(); n=struct.unpack('<I',b[80:84])[0]; a=np.frombuffer(b[84:84+50*n],np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')])); return a['v'].astype(float)/1000
ANK=sit.ANK; LEG=B.Part(B.side(['upperleg01','upperleg02','lowerleg01','lowerleg02','foot']+[f'toe{i}-{j}' for i in range(1,6) for j in (1,2,3) if not(i==1 and j==3)],'L'),'upperleg01.L')
VL=LEG.V-ANK; FL=LEG.F; Sk=G.Surf(VL,FL)
def body_side():
    """the model's whole left side as a target, so the top of the thigh has skin all the way up"""
    P=B.P-ANK; mid=-ANK[0]; F=[f for f,g in zip(B._F,B._G) if g=='body' and all(P[i,0]>mid-.004 and P[i,2]<1.02 and P[i,0]<.10+max(0,.0) for i in f)]; u=sorted({i for f in F for i in f}); m={o:k for k,o in enumerate(u)}; return G.Surf(P[u],[[m[i] for i in f] for f in F])
HIP,KNE=B.HEAD['upperleg01.L']-ANK,B.HEAD['lowerleg01.L']-ANK
# joints of the real leg
_f=stl(24475).reshape(-1,3); _h=_f[(_f[:,2]>_f[:,2].max()-.075)&(_f[:,0]<np.percentile(_f[_f[:,2]>_f[:,2].max()-.06][:,0],35))]; _s=np.linalg.lstsq(np.c_[2*_h,np.ones(len(_h))],(_h**2).sum(1),rcond=None)[0]; bH=_s[:3]
_c=_f[_f[:,2]<_f[:,2].min()+.045]; bK=np.array([(_c[:,0].min()+_c[:,0].max())/2,_c[_c[:,2]<_f[:,2].min()+.03][:,1].mean(),_f[:,2].min()+.022]); bA=FM.OFF.copy()
sm=lambda t:(lambda t:t*t*(3-2*t))(np.clip(t,0,1))
def swing(a,b): a,b=B.unit(a),B.unit(b); return sit.R.align_vectors([b],[a])[0].as_matrix()
def seg(p,b0,b1,a0,a1,wx):
    """segment b0-b1 onto a0-a1: stretched along the bone, widened by wx across it"""
    u=B.unit(b1-b0); q=p-b0; l=q@u; r=q-l[:,None]*u; k=np.linalg.norm(a1-a0)/np.linalg.norm(b1-b0); Rm=swing(b1-b0,a1-a0); return a0+(l*k)[:,None]*B.unit(a1-a0)+(r*wx)@Rm.T
def base(p,wt=1.,ws=1.):
    p=np.asarray(p,float); th=seg(p,bK,bH,KNE,HIP,wt); sh=seg(p,bK,bA,KNE,np.zeros(3),ws); w=sm((p[:,2]-(bK[2]-.05))/.10)[:,None]; return th*w+sh*(1-w)
PROF=None
def axis_at(z): z=np.asarray(z)[:,None]; return np.where(z>KNE[2],KNE+(HIP-KNE)*((z-KNE[2])/(HIP[2]-KNE[2])),KNE*(z/KNE[2]))
def prof(q):
    zs,k,c=PROF; z=q[:,2]; a=axis_at(z); K_=np.interp(z,zs,k)[:,None]; C_=np.stack([np.interp(z,zs,c[:,i]) for i in (0,1)]+[np.zeros(len(z))],1); o=(q-a)*np.array([1,1,0.]); return q*np.array([0,0,1.])+a*np.array([1,1,0.])+C_+o*K_
def rings(X):
    """outline of each slice: centre and mean radius over 24 directions"""
    a=axis_at(X[:,2]); q=X-a; zs=np.arange(.08,.86,.01); C=np.full((len(zs),2),np.nan); R_=np.full(len(zs),np.nan)
    for n,z in enumerate(zs):
        m=np.abs(X[:,2]-z)<.007; p=q[m][:,:2]; c=np.zeros(2)
        if m.sum()<40: continue
        for _ in range(6):
            d=p-c; th=((np.degrees(np.arctan2(d[:,1],d[:,0]))+180)/15).astype(int)%24; r=np.hypot(*d.T); mx=np.zeros(24); np.maximum.at(mx,th,r); ok=mx>0; an=np.radians(np.arange(24)*15+7.5-180); mx=np.interp(np.arange(24),np.where(ok)[0],mx[ok],period=24); e=np.stack([np.cos(an),np.sin(an)],1)*mx[:,None]+c; c=e.mean(0)
        C[n]=c; R_[n]=np.hypot(*(e-c).T).mean()
    return zs,C,R_
W=[]
def warp(q):
    out=np.array(q)
    for a in range(0,len(q),4000):
        z=out[a:a+4000]
        for C,w,s in W: z=z+FM.K(z,C,s)@w
        out[a:a+4000]=z
    return out
def leg(p):
    """real-body metres -> rest frame"""
    p=np.asarray(p,float); up=warp(prof(base(p))); w=sm((p[:,2]-.115)/.085)[:,None]; lo=w[:,0]<1; f=np.zeros_like(up); 
    if lo.any(): f[lo]=FM.foot(p[lo])
    return up*w+f*(1-w)
def outer():
    s=stl(7163); c=s.mean(1); s=s[(c[:,0]>.0)&(c[:,2]<1.03)]; c=s.mean(1); n=np.cross(s[:,1]-s[:,0],s[:,2]-s[:,0]); ar=np.linalg.norm(n,axis=1); n/=ar[:,None]+1e-15; h=.0022; lo=s.reshape(-1,3).min(0)-.01; hi=s.reshape(-1,3).max(0)+.01; sh=np.ceil((hi-lo)/h).astype(int); occ=np.zeros(sh,bool); rng=np.random.default_rng(3)
    for w in rng.dirichlet((1,1,1),6): q=np.einsum('i,kij->kj',w,s); i=((q-lo)/h).astype(int); occ[tuple(i.T)]=True
    pick=rng.choice(len(s),min(160000,len(s)),False,p=ar/ar.sum()); c,n=c[pick],n[pick]; clear=np.ones(len(c),bool)
    for st in np.arange(.006,.24,.002):
        q=c+n*st; i=np.floor((q-lo)/h).astype(int); ins=((i>=0)&(i<sh)).all(1); hit=np.zeros(len(c),bool); hit[ins]=occ[tuple(i[ins].T)]; clear&=~hit
    return c[clear],n[clear]
def fit():
    rng=np.random.default_rng(5); f='/tmp/legouter.npz'; Sb=body_side()
    if os.path.exists(f): z=np.load(f); P,N=z['P'],z['N']
    else: P,N=outer(); np.savez(f,P=P,N=N)
    ok0=(P[:,2]>.13)&(P[:,2]<.90)&~((P[:,0]>.186)&(P[:,2]>.60))&~((P[:,0]<.030)&(P[:,2]>.70)); P,N=P[ok0],N[ok0]
    # outermost layer only: in every slice and direction round the leg's axis, the furthest skin
    X=base(P); ax=np.where((X[:,2]>KNE[2])[:,None],KNE+(HIP-KNE)*((X[:,2:]-KNE[2])/(HIP[2]-KNE[2])),KNE*(X[:,2:]/KNE[2])); q=X-ax+np.array([0,-.004,0]); r=np.hypot(q[:,0],q[:,1]); b=(X[:,2]/.010).astype(int)*100+((np.degrees(np.arctan2(q[:,1],q[:,0]))+180)/12).astype(int); mx=np.zeros(b.max()+1); np.maximum.at(mx,b,r); far=(r>mx[b]-.006)&((q[:,0]*N[:,0]+q[:,1]*N[:,1])>0); print('outer layer',far.sum(),'of',len(far)); P,N=P[far],N[far]; global PROF; from scipy.ndimage import gaussian_filter1d as gf; Xb=base(P); zs,C1,R1=rings(Xb); u_=Sb.p[(Sb.p[:,2]>.05)&(Sb.p[:,2]<.88)]; _,C2,R2=rings(u_); k=R2/R1; c=C2-C1*k[:,None]; ok_=np.isfinite(k)&np.isfinite(c).all(1)&(zs<.70); k=np.interp(zs,zs[ok_],k[ok_]); c=np.stack([np.interp(zs,zs[ok_],c[ok_][:,i]) for i in (0,1)],1); k=gf(k,2.2,mode='nearest'); c=gf(c,2.2,axis=0,mode='nearest'); PROF=(zs,k,c); print('thickness ratio',k[::10].round(2),'centre shift mm',(c[::10]*1e3).round().tolist()); j=rng.choice(len(P),min(9000,len(P)),False); P,N=P[j],N[j]; full=lambda p:prof(base(p)); X=full(P); e=1e-3
    t1=np.cross(N,[0,0,1.]); t1/=np.linalg.norm(t1,axis=1,keepdims=True)+1e-9; t2=np.cross(N,t1); Nb=np.cross(full(P+e*t1)-X,full(P+e*t2)-X); Nb/=np.linalg.norm(Nb,axis=1,keepdims=True); Nb*=np.sign((Nb*(X-full(P-e*N))).sum(1,keepdims=True))
    T=cKDTree(Sb.p); d,i=T.query(X); print('before: median %.1f mm, 90%% %.1f mm'%(np.median(d)*1e3,np.percentile(d,90)*1e3)); Y=X.copy()
    for sg,nz,dm in [(.16,.012,.04)]*5+[(.12,.010,.030)]*5+[(.09,.008,.022)]*5+[(.07,.007,.016)]*4:
        d,i=T.query(Y); ok=(d<dm)&((Nb*Sb.n[i]).sum(1)>.5); k=rng.choice(np.where(ok)[0],min(900,ok.sum()),False); C=Y[k]; df=Sb.p[i][k]-C; n_=Sb.n[i][k]; r=(df*n_).sum(1,keepdims=True)*n_*.9+df*.10; am=.008; w=np.linalg.solve(FM.K(C,C,sg)*am**2+np.eye(len(C))*nz**2,r*am**2); W.append((C,w,sg))
        for a in range(0,len(Y),3000): Y[a:a+3000]=Y[a:a+3000]+FM.K(Y[a:a+3000],C,sg)@w
    d,i=T.query(Y); print('after: median %.1f mm, 90%% %.1f mm'%(np.median(d)*1e3,np.percentile(d,90)*1e3)); 
    for z0 in np.arange(.1,.9,.1): m=(Y[:,2]>z0)&(Y[:,2]<z0+.1); print('   z %.1f: median %.1f, 90%% %.1f'%(z0,np.median(d[m])*1e3,np.percentile(d[m],90)*1e3))
    pickle.dump((W,PROF),open('/home/claude/foot/legmap.pk','wb'))
if os.path.exists('/home/claude/foot/legmap.pk') and 'refit' not in sys.argv: W,PROF=pickle.load(open('/home/claude/foot/legmap.pk','rb'))
elif __name__=='__main__': fit()
if __name__=='__main__':
    print('real joints: hip',bH.round(3),'knee',bK.round(3),'ankle',bA.round(3)); print('model joints: hip',HIP.round(3),'knee',KNE.round(3))
    tb=leg(np.unique(stl(24478).reshape(-1,3).round(5),axis=0)); fe=leg(np.unique(_f.round(5),axis=0)); print('fitted: tibia top %.3f, femur bottom %.3f, head centre'%(tb[:,2].max(),fe[:,2].min()),leg(bH[None])[0].round(3),'knee centre',leg(bK[None])[0].round(3))
