import sys; sys.path.insert(0,'/home/claude/foot')
import numpy as np, legfit as L
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
z=np.load('/tmp/legouter.npz'); P,N=z['P'],z['N']; Sb=L.body_side(); p=Sb.p
fig,ax=plt.subplots(1,3,figsize=(17,14)); ax[2].scatter(P[::4,0],P[::4,2],s=1,c='k'); 
for k,c in ((24475,'r'),(24478,'b'),(16587,'g')):
    v=np.unique(L.stl(k).reshape(-1,3).round(3),axis=0); ax[2].scatter(v[:,0],v[:,2],s=1,c=c); q=L.base(v); ax[0].scatter(q[:,0],q[:,2],s=1,c=c); ax[1].scatter(q[:,1],q[:,2],s=1,c=c)
X=L.base(P)
ax[0].scatter(p[::3,0],p[::3,2],s=1,c='salmon'); ax[1].scatter(p[::3,1],p[::3,2],s=1,c='salmon'); ax[0].scatter(X[::4,0],X[::4,2],s=1,c='grey'); ax[1].scatter(X[::4,1],X[::4,2],s=1,c='grey')
for a in ax: a.set_aspect('equal'); a.grid(alpha=.3)
plt.tight_layout(); plt.savefig('/tmp/base.png',dpi=55)
