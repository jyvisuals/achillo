"""The skin-to-skin fit of the real left foot (BodyParts3D) into the model's foot, kept as a function. Same steps and seed as fitskel.py, so the bones land exactly where the hands were checked."""
import numpy as np, body as B, sit, grasp as G, pickle, os
from scipy.spatial import cKDTree
OFF=np.array([.078,-.056,.062]); PK='/home/claude/foot/footmap.pk'
K=lambda a,b,s:np.exp(-((a[:,None]-b[None])**2).sum(-1)/(2*s*s))
def fit():
    rng=np.random.default_rng(1); s=np.load('/tmp/skinfoot.npy'); c=s.mean(1); n=np.cross(s[:,1]-s[:,0],s[:,2]-s[:,0]); ar=np.linalg.norm(n,axis=1); n/=ar[:,None]+1e-12
    h=.0015; lo=s.reshape(-1,3).min(0)-.01; hi=s.reshape(-1,3).max(0)+.01; sh=np.ceil((hi-lo)/h).astype(int); occ=np.zeros(sh,bool)
    for w in rng.dirichlet((1,1,1),12): q=np.einsum('i,kij->kj',w,s); i=((q-lo)/h).astype(int); occ[tuple(i.T)]=True
    keep=(c[:,2]<.135)&(ar>0); clear=keep.copy()
    for st in np.arange(.0045,.30,.0014):
        q=c+n*st; i=np.floor((q-lo)/h).astype(int); ins=((i>=0)&(i<sh)).all(1); hit=np.zeros(len(c),bool); hit[ins]=occ[tuple(i[ins].T)]; clear&=~hit
    keep=clear; P0,N0=c[keep],n[keep]; j=rng.choice(len(P0),min(9000,len(P0)),False); P0,N0=P0[j],N0[j]
    V=B.P[sit.L.vid]-sit.ANK; S=G.Surf(V,sit.L.F); m=S.p[:,2]<.078; Tp,Tn=S.p[m],S.n[m]; T=cKDTree(Tp)
    X=P0-OFF; a=np.radians(-9); A=1.045*np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]]); t=np.zeros(3); ap=lambda A,t,X:X@A.T+t
    for it in range(80):
        Y=ap(A,t,X); d,i=T.query(Y); nn=N0@np.linalg.inv(A); nn/=np.linalg.norm(nn,axis=1,keepdims=True); ok=(d<max(.006,.035*.93**it))&((nn*Tn[i]).sum(1)>.45)&(Y[:,2]<.070); H=np.c_[X[ok],np.ones(ok.sum())]; tgt=Tp[i][ok]
        if it<25: mx,my=X[ok].mean(0),tgt.mean(0); U,sv,Vt=np.linalg.svd((X[ok]-mx).T@(tgt-my)); R=(Vt.T@np.diag([1,1,np.sign(np.linalg.det(Vt.T@U.T))])@U.T); sc=sv.sum()/((X[ok]-mx)**2).sum(); A=sc*R; t=my-A@mx
        else: M=np.linalg.lstsq(H,tgt,rcond=None)[0]; A=M[:3].T; t=M[3]
    W=[]
    def warp(Q):
        for C,w,s_ in W: Q=Q+K(Q,C,s_)@w
        return Q
    for it,(sg,nz) in enumerate([(.07,.004)]*4+[(.045,.003)]*6+[(.032,.0025)]*6):
        Y=warp(ap(A,t,X)); d,i=T.query(Y); nn=N0@np.linalg.inv(A); nn/=np.linalg.norm(nn,axis=1,keepdims=True); ok=(d<.012)&((nn*Tn[i]).sum(1)>.4)&(Y[:,2]<.072); k=rng.choice(np.where(ok)[0],min(900,ok.sum()),False)
        C=Y[k]; r=Tp[i][k]-C; w=np.linalg.solve(K(C,C,sg)*(.004**2)+np.eye(len(C))*nz**2,r*(.004**2)); W.append((C,w,sg))
    pickle.dump(dict(A=A,t=t,W=W),open(PK,'wb'))
if not os.path.exists(PK): fit()
_M=pickle.load(open(PK,'rb'))
def foot(p):
    """BodyParts3D metres -> rest frame of the foot (origin at the ankle)"""
    q=(np.asarray(p)-OFF)@_M['A'].T+_M['t']; out=np.empty_like(q)
    for a in range(0,len(q),4000):
        z=q[a:a+4000]
        for C,w,s in _M['W']: z=z+K(z,C,s)@w
        out[a:a+4000]=z
    return out
if __name__=='__main__':
    import skel; BN=pickle.load(open('bones.pk','rb'))
    for k in ('calcaneus','cuboid','mt5','tibia','achilles'):
        v=skel.load(k); u=np.unique(v.reshape(-1,3).round(6),axis=0); d=np.abs(foot(u)-BN[k][0]).max(); print(k,'largest difference from the checked fit: %.4f mm'%(d*1e3))
