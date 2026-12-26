import sys; sys.path.insert(0,'/home/claude/foot')
import numpy as np, legfit as L
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
p=L.Sk.p
for z in (.05,.1,.2,.3,.4,.44,.5,.6,.7,.8):
    m=np.abs(p[:,2]-z)<.006; q=p[m]; print('z %.2f skin x %4.0f..%4.0f y %4.0f..%4.0f'%(z,*(np.r_[q[:,0].min(),q[:,0].max(),q[:,1].min(),q[:,1].max()]*1e3)))
fig,ax=plt.subplots(1,2,figsize=(13,15))
ax[0].scatter(p[::3,0],p[::3,2],s=1,c='salmon'); ax[1].scatter(p[::3,1],p[::3,2],s=1,c='salmon')
for k,c in ((24475,'k'),(24487,'purple'),(24478,'b'),(24481,'g'),(22559,'r'),(45958,'orange'),(45961,'m'),(264844,'c'),(22545,'olive'),(16587,'grey')):
    v=np.unique(L.stl(k).reshape(-1,3).round(4),axis=0); v=v[::max(1,len(v)//2500)]; q=L.leg(v); ax[0].scatter(q[:,0],q[:,2],s=1,c=c); ax[1].scatter(q[:,1],q[:,2],s=1,c=c); print(k,'x %4.0f..%4.0f y %4.0f..%4.0f z %4.0f..%4.0f'%tuple(np.c_[q.min(0),q.max(0)].ravel()*1e3))
for a in ax: a.set_aspect('equal'); a.grid(alpha=.3)
plt.tight_layout(); plt.savefig('/tmp/leg.png',dpi=60)
