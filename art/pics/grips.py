"""Solve the hands onto the relaxed (slightly pointed) foot, aimed at bones, kept off the tendons and out of the thigh.
python3 grips.py shin,heel,...   -> grips2.pk"""
import numpy as np, pickle, sys, grasp as G, rig as A, body as B, sit
from scipy.spatial import cKDTree
from scipy.optimize import minimize
RELAX=12.                                                         # a relaxed foot hangs a little pointed
W=lambda p:np.asarray(p,float)@sit.RY.T                           # rest frame -> world
mmw=lambda x,y,z:np.array([x,y,z],float)/1000
foot=A.Posed(pf=RELAX); FW=G.Surf(W(foot.V),A.F0)
class Quick(G.Surf):                                              # same surface, fewer samples
    def __init__(s,V,F): super().__init__(V,F); n=len(V); t=(len(s.p)-n)//7; k=np.r_[0:n+t]; k=k[(s.n[k]**2).sum(1)>.5]; s.p,s.n=s.p[k],s.n[k]; s.t=cKDTree(s.p)
FQ=Quick(W(foot.V),A.F0)
O=B.Part(B.side(['upperleg01','upperleg02','lowerleg01','lowerleg02','foot']+[f'toe{i}-{j}' for i in range(1,6) for j in (1,2,3) if not(i==1 and j==3)],'R'),'upperleg01.R')
def thigh():
    r=lambda ax,d:A.rot(B.unit(np.array(ax,float)),d); hip=B.HEAD['upperleg01.R']; V=O.pose({'upperleg01.R':r((1,0,0),-90),'lowerleg01.R':r((1,0,0),88)}); kn=hip+r((1,0,0),-90)@(B.HEAD['lowerleg01.R']-hip)
    V=V+np.array([.088-kn[0],-.02-(kn[1]+.10),0]); leg=W(foot.V); leg=leg[leg[:,0]>.02]; t=cKDTree(V[:,:2]); d,i=t.query(leg[:,:2]); m=(d<.012); gap=(leg[m][:,2]-V[i[m]][:,2]); up=V[i[m]][:,2]>np.median(V[:,2]); V=V+np.array([0,0,np.percentile(gap[up],3)+.002]); return V
TH=thigh(); TS=G.Surf(TH,O.F); _k=(TH[:,2]>-.20)&(TH[:,1]<.16)&(TH[:,1]>-.16); TQ=Quick(TH,[f for f in O.F if all(_k[i] for i in f)])
# skin on the posed foot under which a spot on a bone lies
def spot(x,y,z,grp):
    """a rest-frame point near the skin (mm) -> the same skin spot on the relaxed foot, in world"""
    d,i=A.S0.t.query(mmw(x,y,z)); return W(foot.S.p[i])
SKW=W(foot.S.p); r0=A.S0.p; ZA=SKW[(A.UA<.0075)&(r0[:,2]>-.046)]; ZT=SKW[(A.UT<.0070)&(r0[:,1]>-.030)&(r0[:,2]>-.034)&(r0[:,0]<.0)]   # the Achilles, and the tendons behind / under the inner ankle bone
ZF=SKW[(A.UB=='fibula')&(r0[:,2]<.030)&(A.UBd<.016)]                # outer ankle bone: part of the still side, so the moving hand stays off it
ZK=SKW[np.isin(A.UB,('talus','fibula','tibia'))&(r0[:,2]>-.012)&(r0[:,1]>-.044)]        # everything behind the midfoot joint, on top
ZONE=[(cKDTree(ZA[::2]),.0045),(cKDTree(ZT[::2]),.0040)]; ZH=ZONE+[(cKDTree(ZF[::2]),.0050)]; ZM=ZONE+[(cKDTree(ZK[::2]),.0045)]
class H2(G.Hand):
    def __init__(s,S):                                            # fingers held together, as in a real grip, not splayed
        super().__init__(S); k=1 if S=='R' else -1; s.REST=s.REST.copy(); s.LO=s.LO.copy(); s.HI=s.HI.copy()
        for f,a in zip((0,1,2,3),(.13,-.02,-.13,-.16)): i=4+3*f; s.REST[i]=k*a; s.LO[i]=k*a-.13; s.HI[i]=k*a+.13
        s.REST=np.r_[s.REST,.08]; s.LO=np.r_[s.LO,0.]; s.HI=np.r_[s.HI,.34]                      # last one: how much the palm cups
        side=np.cross(s.fwd,s.n); wr=s.wr; kn=np.mean([B.HEAD[f'finger{i}-1.{S}'] for i in (2,3,4,5)],0); L=np.linalg.norm(kn-wr); q=(s.V-wr); a=q@s.fwd/L; o=q@s.n; idx=(B.HEAD[f'finger2-1.{S}']-kn)@side; b=q@side/abs(idx)*np.sign(idx)     # b: + thumb side, - little-finger side
        front=np.zeros(len(s.V),bool); m0=~np.char.startswith(s.dom.astype(str),'lowerarm')
        def patch(m,n=14): j=np.where(m&m0)[0]; return j[np.argsort(-o[j])[:n]]
        s.pads['thenar']=patch((a>.12)&(a<.55)&(b>.35)&(b<1.5)); s.pads['hypo']=patch((a>.12)&(a<.60)&(b<-.35)); s.pads['mcp']=patch((a>.82)&(a<1.08)&(abs(b)<1.0),18)
    def rots(s,q):
        r=super().rots(q[:19]); c=q[19]; ax=np.cross(s.fwd,s.n); 
        for j,f in ((2,.15),(3,.55),(4,1.)): r[f'metacarpal{j}.{s.S}']=G.rv(ax,c*f)
        return r
    def fit(s,at,fwd,n,touch,near,elbow,obst=(),zones=ZONE,wrap=.5,ew=14,iters=170,starts=1,log=None,seed=0,rest=None,x0=None):
        s.at=np.asarray(at,float); s.anchor=s.V[s.pads['palm']].mean(0); s.F0=s.frame(fwd,n); nn=B.unit(np.asarray(n,float)); rest=s.REST if rest is None else np.asarray(rest,float)
        lo=np.r_[[-.6]*3,[-.9]*3,s.LO]; hi=np.r_[[.6]*3,[.9]*3,s.HI]; pads=dict(touch)
        for i in (2,3,4,5):
            if i in pads and wrap: pads[(i,1)]=pads[i]*wrap; pads[(i,2)]=pads[i]*wrap
        P=dict(wr=8.); use=s.use
        def E(x,full=False):
            V=s.pose(s.rots(x[6:]),s.M(x[:6])); U=V[use]; d=FQ.sd(U); D=np.full(len(V),9.); D[use]=d*100
            pen=np.sum(np.minimum(0,d*100+.03)**2)*3.2; c=0
            for sf,mg in obst: pen+=np.sum(np.minimum(0,(sf.sd(V)-mg)*100)**2)*1.2
            z=0
            for t,cl in zones: q,_=t.query(U,distance_upper_bound=cl); q=np.minimum(q,cl); z+=np.sum(((cl-q)*100)**2)*2.5
            for k,w in pads.items(): c+=w*np.mean(np.sort(np.maximum(0,D[s.pads[k]]))[:max(3,len(s.pads[k])//2)]**2)
            ne=0
            for k,p,w in near: ne+=w*np.sum((V[s.pads[k]].mean(0)-p)**2)*1e4
            reg=.12*np.sum((x[6:25]-rest[:19])**2)+.5*x[25]**2+.5*P['wr']*np.sum(x[3:6]**2)+.5*np.sum(x[:3]**2)+.3*np.sum(np.diff(x[6:][[2,5,8,11]])**2)+.3*np.sum(np.diff(x[6:][[3,6,9,12]])**2)
            e=s.pt('lowerarm01.'+s.S,B.HEAD['lowerarm01.'+s.S]); w_=s.pt('wrist.'+s.S,s.wr); reg+=ew*(1-B.unit(e-w_)@B.unit(np.asarray(elbow)-w_))
            return (V,d,c,pen,z,ne,reg) if full else pen+c+reg+z+ne
        best=None; rng=np.random.default_rng(seed)
        for k in range(starts):
            x=np.clip(np.r_[-nn*.35,np.zeros(3) if k==0 else rng.normal(0,.32,3),rest] if (x0 is None or k) else np.asarray(x0,float),lo,hi)
            for P['wr'],it in ((30.,iters//3),(4.,iters)): r=minimize(E,x,method='L-BFGS-B',bounds=list(zip(lo,hi)),options=dict(maxiter=it,maxfun=it*40,eps=1e-3)); x=r.x
            if best is None or r.fun<best.fun: best=r
        V,d,c,pen,z,ne,reg=E(best.x,True); s.x=best.x; print(f'{log}: E {best.fun:.2f} contact {c:.2f} sink {pen:.2f} tendon {z:.2f} aim {ne:.2f} posture {reg:.2f} deepest {d.min()*1e3:.1f} mm'); return V
S_=lambda *a:spot(*a,None); OLD=pickle.load(open('grips.pk','rb'))
SPEC={
 # still hand on the shin, first finger just above the ankle bones, pressing the leg down onto the thigh; thumb on the inner shin, never behind on the tendon
 'shin':dict(S='L',at=W(mmw(-37,20,68)),fwd=(-.18,-1,-.08),n=(0,-.10,-1),touch={'palm':2,1:1.5,2:1.8,3:1.8,4:1.8,5:1.5},near=[(2,S_(3,-38,46),.8),(3,S_(3,-38,66),.8),(4,S_(2,-37,86),.8),(5,S_(-2,-37,104),.7),(1,S_(-30,-8,34),.8)],elbow=(.34,.42,.28),obst=[(TQ,.001)],wrap=.7,starts=2),
 # moving hand cups the heel bone: palm on the heel pad, thumb low on its inner wall, fingers on its outer wall, below the outer ankle bone
 'heel':dict(S='R',at=W(mmw(2,54,-64)),fwd=(.30,-.62,-.72),n=(.86,-.40,.20),touch={'palm':2,'thenar':3,'hypo':3,'mcp':3,1:3,2:1.6,3:1.6,4:1.6,5:1.3},near=[(1,S_(-27,22,-47),1.6),(2,S_(35,-8,-50),.8),(3,S_(35,8,-46),.8),(4,S_(34,22,-42),.8),(5,S_(29,34,-42),.6)],elbow=(-.30,.40,.10),obst=(),zones=ZH,starts=5),
 # still hand wraps the heel bone from the inner side, fingers under the heel, thumb behind it below where the tendon attaches
 'heelL':dict(S='L',at=W(mmw(-30,22,-26)),fwd=(-1,.15,-.25),n=(.1,-.25,-1),touch={'palm':6,1:1.2,2:1.5,3:1.5,4:1.5,5:1.2},near=[(1,S_(-4,58,-54),.8),(2,S_(16,46,-62),.5),(3,S_(18,28,-68),.5),(4,S_(12,8,-70),.5),(5,S_(2,-8,-69),.5)],elbow=(.40,.38,.20),obst=()),
 # moving hand wraps the midfoot just in front of that joint: palm under the outer edge, thumb on the sole, fingers over the top
 'mid':dict(S='R',zones=ZM,at=W(mmw(38,-68,-40)),fwd=(.70,-.55,.05),n=(.25,.05,.95),touch={'palm':3,1:3,2:2,3:2,4:2,5:1.4},near=[(1,S_(4,-72,-62),1.6),(2,S_(8,-112,-28),.8),(3,S_(0,-95,-17),.8),(4,S_(0,-79,-6),.8),(5,S_(8,-64,1),.8)],elbow=(-.30,.40,-.02),obst=()),
 # cuboid: thumb on the inner half of its underside, fingers cupping the top of the forefoot, clear of the cuboid itself
 'cub':dict(S='R',zones=ZM,at=W(mmw(42,-72,-44)),fwd=(.45,-.85,.05),n=(.30,.10,.95),touch={1:6,2:1.6,3:1.6,4:1.4,5:1.1,'palm':.8},near=[(1,S_(10,-49,-66),7.0),(2,S_(8,-126,-31),.8),(3,S_(0,-109,-23),.8),(4,S_(2,-92,-13),.8),(5,S_(12,-76,-8),.8)],elbow=(-.30,.42,.0),obst=(),wrap=.35),
}
def run(k):
    sp=dict(SPEC[k]); h=H2(sp.pop('S')); V=h.fit(log=k,**sp); return k,(h.S,V,h.x)
if __name__=='__main__':
    from multiprocessing import Pool
    try: D=pickle.load(open('grips2.pk','rb'))
    except Exception: D={}
    with Pool(2) as p: D.update(dict(p.map(run,sys.argv[1].split(','),1)))
    pickle.dump(D,open('grips2.pk','wb')); import check
    for k in sys.argv[1].split(','): check.report(k,D[k][0],D[k][1],foot,TS)
