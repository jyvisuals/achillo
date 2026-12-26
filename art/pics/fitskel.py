import numpy as np, skel, body as B, sit, grasp as G, pickle
from scipy.spatial import cKDTree
from scipy import ndimage as nd
rng=np.random.default_rng(1)
# outer shell of the real foot: flood the outside with 1.5 mm voxels, keep skin that touches it
s=np.load('/tmp/skinfoot.npy'); c=s.mean(1); n=np.cross(s[:,1]-s[:,0],s[:,2]-s[:,0]); ar=np.linalg.norm(n,axis=1); n/=ar[:,None]+1e-12
h=.0015; lo=s.reshape(-1,3).min(0)-.01; hi=s.reshape(-1,3).max(0)+.01; sh=np.ceil((hi-lo)/h).astype(int); occ=np.zeros(sh,bool)
for w in rng.dirichlet((1,1,1),12): q=np.einsum('i,kij->kj',w,s); i=((q-lo)/h).astype(int); occ[tuple(i.T)]=True
keep=(c[:,2]<.135)&(ar>0); clear=keep.copy()
for st in np.arange(.0045,.30,.0014):          # walk straight out from each bit of skin; anything in the way means it is an inner surface
    q=c+n*st; i=np.floor((q-lo)/h).astype(int); ins=((i>=0)&(i<sh)).all(1); hit=np.zeros(len(c),bool); hit[ins]=occ[tuple(i[ins].T)]; clear&=~hit
keep=clear
P0,N0=c[keep],n[keep]; j=rng.choice(len(P0),min(9000,len(P0)),False); P0,N0=P0[j],N0[j]; print('outer pts',keep.sum(),'of',(c[:,2]<.135).sum())
V=B.P[sit.L.vid]-sit.ANK; S=G.Surf(V,sit.L.F); m=S.p[:,2]<.078; Tp,Tn=S.p[m],S.n[m]; T=cKDTree(Tp)
# affine first
X=P0-np.array([.078,-.056,.062]); a=np.radians(-9); A=1.045*np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]]); t=np.zeros(3)
def apply(A,t,X): return X@A.T+t
for it in range(80):
    Y=apply(A,t,X); d,i=T.query(Y); nn=N0@np.linalg.inv(A); nn/=np.linalg.norm(nn,axis=1,keepdims=True); ok=(d<max(.006,.035*.93**it))&((nn*Tn[i]).sum(1)>.45)&(Y[:,2]<.070)
    H=np.c_[X[ok],np.ones(ok.sum())]; tgt=Tp[i][ok]; lam=1e-3*ok.sum()*1e-3; 
    if it<25:   # similarity
        mx,my=X[ok].mean(0),tgt.mean(0); U,sv,Vt=np.linalg.svd((X[ok]-mx).T@(tgt-my)); R=(Vt.T@np.diag([1,1,np.sign(np.linalg.det(Vt.T@U.T))])@U.T); sc=sv.sum()/((X[ok]-mx)**2).sum(); A=sc*R; t=my-A@mx
    else: M=np.linalg.lstsq(H,tgt,rcond=None)[0]; A=M[:3].T; t=M[3]
Y=apply(A,t,X); d,i=T.query(Y); np.save('/tmp/Y.npy',Y); print('affine: used',ok.sum(),'median mm',np.median(d[Y[:,2]<.07])*1000,'scales',np.linalg.svd(A)[1].round(3))
# smooth warp on top (Gaussian process), so bones follow the skin
W=[]; 
def K(a,b,s): return np.exp(-((a[:,None]-b[None])**2).sum(-1)/(2*s*s))
def warp(Q): 
    for C,w,s in W: Q=Q+K(Q,C,s)@w
    return Q
for it,(sg,nz) in enumerate([(.07,.004)]*4+[(.045,.003)]*6+[(.032,.0025)]*6):
    Y=warp(apply(A,t,X)); d,i=T.query(Y); nn=N0@np.linalg.inv(A); nn/=np.linalg.norm(nn,axis=1,keepdims=True); ok=(d<.012)&((nn*Tn[i]).sum(1)>.4)&(Y[:,2]<.072); k=rng.choice(np.where(ok)[0],min(900,ok.sum()),False)
    C=Y[k]; r=Tp[i][k]-C; w=np.linalg.solve(K(C,C,sg)*(.004**2)+np.eye(len(C))*nz**2*1.0,r*(.004**2)) ; W.append((C,w,sg))
Y=warp(apply(A,t,X)); d,i=T.query(Y); q=Y[:,2]<.07; np.save('/tmp/Y2.npy',Y); print('after warp median %.1f mm, 90%% %.1f mm'%(np.median(d[q])*1000,np.percentile(d[q],90)*1000))
off=np.array([.078,-.056,.062]); out={}
for k in skel.ID:
    v=skel.load(k); u,inv=np.unique(v.reshape(-1,3).round(6),axis=0,return_inverse=True); z=u[:,2]<.24; q=apply(A,t,u-off); q2=q.copy(); near=u[:,2]<.15; 
    for a0 in range(0,len(q),4000): q2[a0:a0+4000]=warp(q[a0:a0+4000])
    f=inv.reshape(-1,3); f=f[(z[f]).all(1)]; out[k]=(q2,f)
pickle.dump(out,open('bones.pk','wb'))
heel,toe=V[V[:,2]<-.01][:,1].max(),V[V[:,2]<-.01][:,1].min(); fr=lambda y:100*(heel-y)/(heel-toe)
for k in ('calcaneus','talus','navicular','cuboid','cun1','cun3','mt5','mt1'):
    v=out[k][0]; dd=S.sd(v); print('%-10s along foot %2.0f–%2.0f%%  x %4.0f..%4.0f  z %4.0f..%4.0f mm   nearest skin %.1f mm'%(k,fr(v[:,1].max()),fr(v[:,1].min()),*(v[:,0].min()*1e3,v[:,0].max()*1e3,v[:,2].min()*1e3,v[:,2].max()*1e3),-dd.max()*1000))

import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig,ax=plt.subplots(2,2,figsize=(15,11)); Y1,Y2=np.load('/tmp/Y.npy'),np.load('/tmp/Y2.npy')
for r,Q in enumerate((Y1,Y2)):
    for q,(a,b) in enumerate(((1,2),(0,1))):
        ax[r,q].scatter(Tp[::5,a],Tp[::5,b],s=1.5,c='salmon'); ax[r,q].scatter(Q[::3,a],Q[::3,b],s=1,c='grey')
        if r:
            for k,col in (('calcaneus','k'),('talus','b'),('cuboid','r'),('navicular','g'),('tibia','c'),('fibula','m'),('achilles','orange'),('mt5','y'),('mt1','y'),('tibpost','purple')): v=out[k][0]; v=v[v[:,2]<.09]; ax[r,q].scatter(v[::5,a],v[::5,b],s=.5,c=col)
        ax[r,q].set_aspect('equal'); ax[r,q].set_ylim((-.08,.09) if b==2 else (-.21,.09))
plt.tight_layout(); plt.savefig('/tmp/a.png',dpi=70)
