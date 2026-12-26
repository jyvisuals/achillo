"""Anatomy for the bare left foot: fitted bones -> joint axes and skin weights, and what lies under any spot on the skin.
Rest frame, origin at the ankle: x- inner side, x+ outer side, y- toes, y+ heel, z up the shin. Metres."""
import numpy as np, pickle, body as B, sit, grasp as G, os
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as R
BN=pickle.load(open('/home/claude/foot/bones.pk','rb')); V0=B.P[sit.L.vid]-sit.ANK; F0=sit.L.F; S0=G.Surf(V0,F0); u=B.unit
GR=dict(shin=('tibia','fibula'),talus=('talus',),heel=('calcaneus',),fore=('navicular','cuboid','cun1','cun2','cun3','mt1','mt2','mt3','mt4','mt5')+tuple(k for k in BN if k[:2] in('pp','mp','dp')))
def dens(k):
    v,f=BN[k]; a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]]; return np.concatenate([v,(a+b+c)/3])
PT={k:dens(k) for k in BN}; TR={k:cKDTree(p) for k,p in PT.items()}; GT={g:cKDTree(np.concatenate([PT[k] for k in ks])) for g,ks in GR.items()}
_s=V0[V0[:,2]<-.01]; HEEL,TOE=_s[:,1].max(),_s[:,1].min(); pct=lambda y:100*(HEEL-np.asarray(y))/(HEEL-TOE)
# joints
mm=PT['tibia'][PT['tibia'][:,2].argmin()]; lm=PT['fibula'][PT['fibula'][:,2].argmin()]
TC=(mm+[0,0,-.005],lm+[0,-.008,-.003]); TCa=u(TC[1]-TC[0]); TCc=(TC[0]+TC[1])/2                       # ankle hinge, malleolus to malleolus (Inman)
_d,_=TR['calcaneus'].query(PT['talus']); _i=PT['talus'][_d<.004].mean(0); STc=(.5*_i+.5*PT['talus'].mean(0)); _a,_b=np.radians(42),np.radians(20); STa=np.array([-np.sin(_b)*np.cos(_a),-np.cos(_b)*np.cos(_a),np.sin(_a)])   # heel joint, 42 deg up, 20 deg in
def joint(a,b): d,_=TR[b].query(PT[a]); return PT[a][d<np.percentile(d,6)].mean(0)
TN,CC=joint('navicular','talus'),joint('cuboid','calcaneus'); MTc=(TN+CC)/2; _a,_b=np.radians(15),np.radians(9); MTa=np.array([-np.sin(_b)*np.cos(_a),-np.cos(_b)*np.cos(_a),np.sin(_a)])                       # midfoot twist axis
# skin weights from distance to each bone group, smoothed over the mesh
D=np.stack([GT[g].query(V0)[0] for g in GR],1); W=1/(D+.003)**3.2; W/=W.sum(1,keepdims=True)
_nb=[set() for _ in V0]
for f in F0:
    for i in range(len(f)): _nb[f[i]].add(f[i-1]); _nb[f[i-1]].add(f[i])
_e=np.array([(i,j) for i,s in enumerate(_nb) for j in s]); _deg=np.bincount(_e[:,0],minlength=len(V0))[:,None]
for _ in range(7): A=np.zeros_like(W); np.add.at(A,_e[:,0],W[_e[:,1]]); W=.45*W+.55*A/np.maximum(_deg,1)
def T4(M,c,t=(0,0,0)): T=np.eye(4); T[:3,:3]=M; T[:3,3]=c-M@c+np.asarray(t,float); return T
rot=lambda a,deg:R.from_rotvec(np.asarray(a)*np.radians(deg)).as_matrix()
PF=1. if (rot(TCa,10)@(np.array([0,-.15,-.05])-TCc)+TCc)[2]<-.05 else -1.                              # sign: + points the foot
INV=1. if (rot(STa,10)@(np.array([0,.03,-.07])-STc)+STc)[0]<0 else -1.                                # sign: + tips the heel inward
SUP=1. if (rot(MTa,10)@(np.array([-.04,-.14,-.05])-MTc)+MTc)[2]>-.05 else -1.                         # sign: + lifts the inner edge (twist in)
def frames(pf=0,st=0,tw=0,gl=0,cub=0):
    """pf point the foot (deg), st heel tilt in+ (deg), tw midfoot twist in+ (deg), gl front of foot up+ (m). bone-group transforms"""
    a=T4(rot(TCa,PF*pf),TCc); s=T4(rot(STa,INV*st),STc); m=T4(rot(MTa,SUP*tw),MTc,(0,0,gl)); return dict(shin=np.eye(4),talus=a,heel=a@s,fore=a@s@m)
def skin(X,V=None):
    V=V0 if V is None else V; A=np.stack([X[g] for g in GR]); h=np.c_[V,np.ones(len(V))]; return np.einsum('vg,gij,vj->vi',W,A[:,:3,:],h)
ap=lambda T,p:np.asarray(p)@T[:3,:3].T+T[:3,3]
# what is under each bit of skin
_q=S0.p; BONES=[k for k in BN if k not in('achilles','tibpost','fhl','fdl','perlong','perbrev')]; _dd=np.stack([TR[k].query(_q)[0] for k in BONES],1); UB=np.array(BONES)[_dd.argmin(1)]; UBd=_dd.min(1); UA=TR['achilles'].query(_q)[0]; UT=np.minimum(TR['tibpost'].query(_q)[0],np.minimum(TR['fdl'].query(_q)[0],TR['fhl'].query(_q)[0]))
class Posed:
    """the foot in one position: skin surface plus the anatomy under it"""
    def __init__(s,**k): s.X=frames(**k); s.V=skin(s.X); s.S=G.Surf(s.V,F0)
    def world(s): return s.V@sit.RY.T
toR=lambda H:np.asarray(H)@sit.RY           # world -> rest frame
if __name__=='__main__':
    print('ankle hinge',(TC[0]*1e3).round(),(TC[1]*1e3).round(),'heel joint centre',(STc*1e3).round(),'midfoot joint: inner',(TN*1e3).round(),'%.0f%%'%pct(TN[1]),'outer',(CC*1e3).round(),'%.0f%%'%pct(CC[1]),PF,INV,SUP)
    c=PT['cuboid']; lo=[]
    for x in np.arange(-.016,.032,.004):
        for y in np.arange(c[:,1].min(),c[:,1].max(),.004):
            m=(np.abs(c[:,0]-x)<.0025)&(np.abs(c[:,1]-y)<.0025)
            if m.any(): lo.append((x,y,c[m][:,2].min()))
    lo=np.array(lo); 
    for x in np.unique(lo[:,0]): r=lo[lo[:,0]==x]; print('cuboid underside x %3.0f: lowest z %3.0f, y %3.0f..%3.0f'%(x*1e3,r[:,2].min()*1e3,r[:,1].min()*1e3,r[:,1].max()*1e3))
    t=PT['mt5']; k=t[t[:,1]>t[:,1].max()-.012]; print('bony bump (base of 5th) at',(k[k[:,0].argmax()]*1e3).round(),'%.0f%%'%pct(k[k[:,0].argmax()][1]),' heel bone front edge %.0f%%'%pct(PT['calcaneus'][:,1].min()))
    print('malleoli: inner tip z %.0f, outer tip z %.0f; widest inner y %.0f'%(mm[2]*1e3,lm[2]*1e3,mm[1]*1e3)); a=PT['achilles']; print('achilles attaches z %.0f; x %.0f..%.0f at heel'%(a[:,2].min()*1e3,a[a[:,2]<0][:,0].min()*1e3,a[a[:,2]<0][:,0].max()*1e3))
