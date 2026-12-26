"""Whole-leg loops. Both legs posed from hips and feet; the left one can lose its skin. World: x+ his left, y- in front of him, z up, floor at 0.
python3 legs.py <exercise> RES SPP [layers SMB] [frames i,j,k]   -> $OUT/<exercise>-<layer>/NN.png"""
import sys, os, pickle, numpy as np, body as B, sit, legfit as L, legrig as R, rig as A
u=B.unit; T4=A.T4; rot=A.rot; ap=A.ap; sm=lambda t:float(L.sm(t)); Mx=np.diag([-1.,1,1,1]); Mm=np.diag([-1.,1,1,1]); Mm[0,3]=2*R.MID
WR=pickle.load(open('/home/claude/foot/wear.pk','rb')); BARE=-R.SOLEZ; SHOD=-WR['shoes']['sole']['v'][:,2].min(); M0=np.array([R.MID,R.HPc[1],R.HPc[2]]); HR=R.HPc*np.array([-1,1,1])+np.array([2*R.MID,0,0])
BALL=np.array([.004,np.mean([R.MTP[i][1] for i in (1,2,3)])-.006,0.])
def Tr(M,t): X=np.eye(4); X[:3,:3]=M; X[:3,3]=t; return X
def pelvis(p,M=np.eye(3)): return Tr(M,np.asarray(p,float)-M@M0)
def foot(x,y,yaw=0.,heel=0.,h=BARE,z=0.,roll=0.,W_=np.eye(4)):
    """left foot on a surface: ankle over (x,y) when flat; heel>0 lifts it round the ball; roll>0 onto the outer edge"""
    P=BALL+np.array([0,0,-h]); F=Tr(rot([0,0,1],yaw),[x,y,h+z]); M=T4(rot([1,0,0],heel),P)
    if roll: M=M@T4(rot([0,1,0],roll),np.array([.030 if roll>0 else -.030,-.06,-h]))
    return W_@F@M
def solve(Pv,FL,FR,poleL=(0,-1,0),poleR=(0,-1,0),toeL=0.,toeR=0.,twL=0.,sL=None,sR=None):
    """pelvis placed, both feet placed (the right one described as if it were a left foot, mirrored) -> every segment"""
    HL=ap(Pv,R.HPc[None])[0]; HRm=(Mx@Pv@Mm)[:3,:3]@R.HPc+(Mx@Pv@Mm)[:3,3]; XL=R.ik(HL,FL,poleL,toe=toeL,tw=twL,body=(Pv[:3,:3] if sL is True else sL) if sL is not None and sL is not False else None); pr=np.asarray(poleR,float)*[-1,1,1]; XR=R.ik(HRm,FR,pr,toe=toeR,body=((Mx@Pv@Mm)[:3,:3] if sR is True else sR) if sR is not None and sR is not False else None); XL['pelvis']=Pv; XR['pelvis']=Mx@Pv@Mm; return XL,XR
def sway(sv,k): return sv*k
class Rigid:
    def __init__(s,v,ws): s.v=np.c_[v,np.ones(len(v))]; s.ws=ws
    def __call__(s,X): return sum((w[:,None]*(s.v@X[g].T)[:,:3] for g,w in s.ws.items()))
def shoe_parts():
    o={}
    for n,d in WR['shoes'].items(): t=d['toe']; o[n]=(Rigid(d['v'],dict(heel=1-t,tb=t)),d)
    return o
class Joggers:
    def __init__(s): j=WR['jog']; s.v=np.c_[j['v'],np.ones(len(j['v']))]; s.W=j['W']; s.n=j['names']; s.f=j['f']; s.j=j
    def __call__(s,XL,XR):
        G=[]
        for n in s.n: 
            if n=='pelvis': G.append(XL['pelvis'])
            else: g={'thigh':'thigh','shank':'shank','foot':'heel'}[n[:-1]]; G.append(XL[g] if n[-1]=='L' else Mx@XR[g]@Mm)
        G=np.stack(G); return np.einsum('vg,gij,vj->vi',s.W,G[:,:3,:],s.v)
LEGM=['achilles','soleus','gasmed','gaslat','plantaris','tibpost','fhl','fdl','perlong','perbrev','pertert','tibant','ehl','edl','popliteus']; FOOTM=['abdhal','fdb','abddm','quadpl','fdmb','lum1','lum2','lum3','lum4','pint1','pint2','pint3','dint','fhbm','fhbl','addho','addht','edb','ehb','longpl']
THIGHM=['recfem','vaslat','vasmed','vasint','sartor','gracil','semiten','semimem','bicfl','bicfs','addlong','addbrev','addmag','addmin','pectin','tfl','itb','glumax','glumed','glumin']
