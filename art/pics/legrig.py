"""One left leg, hip to toes, moving round its real joints: skin, bones, muscles and tendons together. Rest frame as in rig.py (origin at the ankle, x+ outer, y- toes, z up)."""
import numpy as np, pickle, os, body as B, sit, rig as A, legfit as L, grasp as G
from scipy.spatial import cKDTree
u=B.unit; T4=A.T4; rot=A.rot; ap=A.ap
AN=pickle.load(open('/home/claude/foot/anat.pk','rb')); BONES=[k for k in L.__dict__.get('_x',[])] or [k for k in AN if 'ten' not in AN[k]]; SOFT=[k for k in AN if 'ten' in AN[k]]
PTS={}
def dens(k):
    v,f=AN[k]['v'],AN[k]['f']; return np.concatenate([v,v[f].mean(1)])
for k in BONES: PTS[k]=dens(k)
TREE={k:cKDTree(p) for k,p in PTS.items()}
GRP=dict(pelvis=('hip',),thigh=('femur',),shank=('tibia','fibula'),talus=('talus',),heel=('calcaneus',),fore=('navicular','cuboid','cun1','cun2','cun3','mt1','mt2','mt3','mt4','mt5','sesamoid'),**{f't{i}':tuple(k for k in (f'pp{i}',f'mp{i}',f'dp{i}') if k in AN) for i in range(1,6)})
GN=list(GRP); GOF={b:g for g,bs in GRP.items() for b in bs}; GTREE={g:cKDTree(np.concatenate([PTS[b] for b in bs])) for g,bs in GRP.items()}
# ---- joints
def joint(a,b,p=6): d,_=TREE[b].query(PTS[a]); return PTS[a][d<np.percentile(d,p)].mean(0)
fe=PTS['femur']; lo=fe[fe[:,2]<fe[:,2].min()+.055]; me,le=lo[lo[:,0].argmin()],lo[lo[:,0].argmax()]; post=lo[(lo[:,1]>np.percentile(lo[:,1],60))&(lo[:,2]<fe[:,2].min()+.045)]
KNa=u(np.array([le[0]-me[0],0.,(le[2]-me[2])*.3])); KNc=np.array([(me[0]+le[0])/2,post[:,1].mean()-.010,fe[:,2].min()+.024])
hd=fe[(fe[:,2]>fe[:,2].max()-.055)&(fe[:,0]<np.percentile(fe[fe[:,2]>fe[:,2].max()-.055][:,0],38))]; s_=np.linalg.lstsq(np.c_[2*hd,np.ones(len(hd))],(hd**2).sum(1),rcond=None)[0]; HPc=s_[:3]
TCa,TCc,STa,STc,MTa,MTc=A.TCa,A.TCc,A.STa,A.STc,A.MTa,A.MTc; MTP={i:joint(f'pp{i}',f'mt{i}') for i in range(1,6)}; TOa=np.array([1.,0,0])
TBc=np.array([.005,np.mean([MTP[i][1] for i in (1,2,3,4)])-.004,-.050])                     # where a shoe bends
KF=1. if (rot(KNa,20)@(HPc-KNc))[1]>0 else -1.        # + bends the knee: thigh leans back over a fixed shank ... (hip moves to y+)
TE=1. if (rot(TOa,20)@np.array([0,-.05,0]))[2]>0 else -1.   # + toes up
MID=-sit.ANK[0]                                          # the body's middle, in the rest frame
SOLEZ=A.V0[:,2].min()
def frames(pf=0,st=0,tw=0,gl=0,toe=0,kf=0,hip=None,patella=.62):
    """every segment relative to a still shank. pf point the foot, st heel in, tw midfoot in, gl forefoot up (m), toe toes up, kf knee bend (deg); hip: 3x3 pelvis on thigh"""
    X=A.frames(pf=pf,st=st,tw=tw,gl=gl); o=dict(shank=np.eye(4),talus=X['talus'],heel=X['heel'],fore=X['fore'])
    for i in range(1,6): o[f't{i}']=o['fore']@T4(rot(TOa,TE*(toe if np.isscalar(toe) else toe[i-1])),MTP[i])
    o['tb']=o['fore']@T4(rot(TOa,TE*(toe if np.isscalar(toe) else np.mean(toe))),TBc); o['thigh']=T4(rot(KNa,KF*kf),KNc); o['pelvis']=o['thigh']@T4(np.eye(3) if hip is None else hip,HPc); o['pat']=T4(rot(KNa,KF*kf*(1-patella)),KNc); return o
def move(X,base,to):
    """the whole leg placed so that segment `base` sits at transform `to`"""
    M=to@np.linalg.inv(X[base]); return {k:M@v for k,v in X.items()}
# ---- weights
def nbr(F,n):
    e=set()
    for f in F:
        for i in range(len(f)): e.add((f[i-1],f[i])); e.add((f[i],f[i-1]))
    return np.array(sorted(e))
def relaxw(W,e,it):
    dg=np.maximum(np.bincount(e[:,0],minlength=len(W)),1)[:,None]
    for _ in range(it): S=np.zeros_like(W); np.add.at(S,e[:,0],W[e[:,1]]); W=.45*W+.55*S/dg
    return W
class Skin:
    """bare left leg, foot to groin"""
    def __init__(s):
        P=L.LEG; s.V=L.VL; s.F=L.FL; s.part=P; ix=P.ix; w=P.w; mh=lambda *n:sum(w[:,ix[k+'.L']] for k in n if k+'.L' in ix); th=mh('upperleg01','upperleg02'); toes=np.stack([mh(*[f'toe{i}-{j}' for j in (1,2,3)]) for i in range(1,6)],1)
        low=['shank','talus','heel','fore']; D=np.stack([GTREE[g].query(s.V)[0] for g in low],1); W=1/(D+.003)**3.2; W/=W.sum(1,keepdims=True); e=nbr(s.F,len(s.V)); W=relaxw(W,e,7); k=L.sm((s.V[:,2]-.11)/.07)[:,None]; W=W*(1-k)+np.array([1,0,0,0.])*k
        rest=np.clip(1-toes.sum(1)-th,0,1)[:,None]; s.W=np.zeros((len(s.V),len(GN))); 
        for i,g in enumerate(low): s.W[:,GN.index(g)]=(W*rest)[:,i]
        for i in range(5): s.W[:,GN.index(f't{i+1}')]=toes[:,i]
        s.W[:,GN.index('thigh')]=th; s.W/=s.W.sum(1,keepdims=True); s.S=G.Surf(s.V,s.F)
    def __call__(s,X,calf=0.):
        V=s.V if not calf else s.V+s.S_n*(calf*s.cb)[:,None]; return lbs(V,s.W,X)
def lbs(V,W,X,names=GN): M=np.stack([X[g] for g in names]); return np.einsum('vg,gij,vj->vi',W,M[:,:3,:],np.c_[V,np.ones(len(V))])
SK=Skin()
_n=np.zeros_like(SK.V); 
for f in SK.F: c=np.cross(SK.V[f[1]]-SK.V[f[0]],SK.V[f[2]]-SK.V[f[0]]); _n[f]+=c
SK.S_n=_n/np.linalg.norm(_n,axis=1,keepdims=True); 
if (SK.S_n*(SK.V-np.array([-.02,0,0])*0-np.c_[np.interp(SK.V[:,2],[0,.44],[0,-.05]),np.zeros(len(SK.V)),SK.V[:,2]])).sum()<0: SK.S_n*=-1
SK.cb=.0030*np.exp(-((SK.V[:,2]-.31)/.070)**2)*np.clip(SK.S_n[:,1]*1.6,0,1)                 # how far the calf swells when it works
# ---- soft tissue
ALLOW=dict(achilles=('shank','heel'),soleus=('shank',),gasmed=('thigh','shank'),gaslat=('thigh','shank'),plantaris=('thigh','shank','heel'),tibpost=('shank','talus','heel','fore'),fhl=('shank','talus','heel','fore','t1'),fdl=('shank','talus','heel','fore','t2','t3','t4','t5'),perlong=('shank','heel','fore'),perbrev=('shank','heel','fore'),pertert=('shank','talus','fore'),tibant=('shank','talus','fore'),ehl=('shank','talus','fore','t1'),edl=('shank','talus','fore','t2','t3','t4','t5'),popliteus=('thigh','shank'),iom=('shank',),longpl=('heel','fore'),
 abdhal=('heel','fore','t1'),fdb=('heel','fore','t2','t3','t4','t5'),abddm=('heel','fore','t5'),quadpl=('heel','fore'),fdmb=('fore','t5'),lum1=('fore','t2'),lum2=('fore','t3'),lum3=('fore','t4'),lum4=('fore','t5'),pint1=('fore','t3'),pint2=('fore','t4'),pint3=('fore','t5'),dint=('fore',),fhbm=('heel','fore','t1'),fhbl=('heel','fore','t1'),addho=('fore','t1'),addht=('fore','t1'),edb=('heel','fore','t2','t3','t4'),ehb=('heel','fore','t1'),
 glumax=('pelvis','thigh'),glumed=('pelvis','thigh'),glumin=('pelvis','thigh'),pirif=('pelvis','thigh'),itb=('pelvis','thigh','shank'),tfl=('pelvis','thigh'),recfem=('pelvis','thigh','pat','shank'),vaslat=('thigh','pat','shank'),vasmed=('thigh','pat','shank'),vasint=('thigh','pat','shank'),sartor=('pelvis','thigh','shank'),gracil=('pelvis','thigh','shank'),semiten=('pelvis','thigh','shank'),semimem=('pelvis','thigh','shank'),bicfl=('pelvis','thigh','shank'),bicfs=('thigh','shank'),addlong=('pelvis','thigh'),addbrev=('pelvis','thigh'),addmag=('pelvis','thigh'),addmin=('pelvis','thigh'),pectin=('pelvis','thigh'))
GX=GN+['pat']; GTREE['pat']=TREE['patella']
P0=AN['achilles']['v'][AN['achilles']['v'][:,2]<-.020].mean(0); _j=AN['achilles']['v']; PJ=_j[(_j[:,2]>.150)&(_j[:,2]<.185)].mean(0); TD=u(PJ-P0); SJ=(PJ-P0)@TD      # Achilles: where it meets the heel, the line it pulls along
CALF=('achilles','soleus','gasmed','gaslat','plantaris')
def softw(k):
    d=AN[k]; al=ALLOW[k]; D=np.stack([GTREE[g].query(d['v'])[0] for g in al],1); W=1/(D+.0025)**3; W/=W.sum(1,keepdims=True); e=np.unique(np.concatenate([d['f'][:,[0,1]],d['f'][:,[1,2]],d['f'][:,[2,0]],d['f'][:,[1,0]],d['f'][:,[2,1]],d['f'][:,[0,2]]]),axis=0); W=relaxw(W,e,30)
    if k in('recfem','vaslat','vasmed','vasint'): i=al.index('pat'); z=1-L.sm((d['v'][:,2]-(KNc[2]+.012))/.055); lo_=1-L.sm((d['v'][:,2]-.372)/.040); W=np.c_[W[:,:i]*(1-z)[:,None]/np.maximum(W[:,:i].sum(1,keepdims=True),1e-6),z*(1-lo_),z*lo_]      # below the kneecap it hands over to the shin
    if k in('gasmed','gaslat','plantaris'): z=L.sm((d['v'][:,2]-(KNc[2]-.040))/.060); W=np.zeros_like(W); W[:,0]=z; W[:,1]=1-z
    if k=='achilles': W=np.zeros_like(W); W[:,0]=1
    out=np.zeros((len(d['v']),len(GX))); 
    for i,g in enumerate(al): out[:,GX.index(g)]=W[:,i]
    return out
_wf='/home/claude/foot/softw.pk'
if os.path.exists(_wf) and os.path.getmtime(_wf)>os.path.getmtime('/home/claude/foot/anat.pk'): SW=pickle.load(open(_wf,'rb'))
else: SW={k:softw(k) for k in SOFT}; pickle.dump(SW,open(_wf,'wb'))
_S=SK.S
DEEP=dict(fdl=.0046,quadpl=.0050,fhl=.0046,lum1=.0040,lum2=.0040,lum3=.0040,lum4=.0040,fhbm=.0060,fhbl=.0060,fdmb=.0050,addho=.0070,addht=.0060,dint=.0085,pint1=.0085,pint2=.0085,pint3=.0085,longpl=.0085)      # layers of the sole, so they never lie in the same place
for k in SOFT:                                                                                   # nothing pokes through the skin
    if k in('glumax','glumed','glumin','pirif'): continue
    d=AN[k]; dp=np.where(d['v'][:,2]<-.030,DEEP.get(k,.0016),.0016); sd=_S.sd(d['v']); m=sd>-dp
    if m.any():
        _,i=_S.t.query(d['v'][m]); d['v'][m]-=_S.n[i]*(sd[m]+dp[m])[:,None]
        if m.mean()>.03:                                                                         # iron out the dents this leaves
            f=d['f']; e=np.unique(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]],f[:,[1,0]],f[:,[2,1]],f[:,[0,2]]]),axis=0); w=np.zeros(len(d['v'])); w[m]=1; w=relaxw(w[:,None],e,3); w=np.clip(w*1.6,0,1); dg=np.maximum(np.bincount(e[:,0],minlength=len(w)),1)[:,None]; v=d['v']
            for _ in range(6): a=np.zeros_like(v); np.add.at(a,e[:,0],v[e[:,1]]); v=v+w*.5*(a/dg-v)
            d['v']=v
_mid={}
for k in ('soleus','gasmed','gaslat'):
    v=AN[k]['v']; s=(v-P0)@TD; b=np.linspace(s.min(),s.max(),26); i=np.digitize(s,b)-1; c=np.array([v[i==j].mean(0) if (i==j).any() else [np.nan]*3 for j in range(26)]); ok=np.isfinite(c[:,0]); _mid[k]=np.stack([np.interp(s,b[ok],c[ok][:,q]) for q in range(3)],1); _mid[k]=(_mid[k],s,(s-s.min())/(s.max()-s.min()))
def calf_in_shank(k,X,work=0.):
    """the calf and its tendon with the shank held still: the tendon slides as one piece with the heel, the bellies above take up the change and thicken"""
    v=AN[k]['v']; T=np.linalg.inv(X['shank'])@X['heel']; P1=ap(T,P0[None])[0]; d=P1-P0; al=d@TD; pe=d-al*TD; s=(v-P0)@TD; top=dict(achilles=9.,soleus=.385,gasmed=.46,gaslat=.46,plantaris=.50)[k]; f=1-np.clip((s-SJ-.02)/(top-SJ-.02),0,1) if k!='achilles' else np.ones(len(v)); g=np.clip(1-s/.17,0,1)
    if k=='soleus': bd=np.minimum(TREE['tibia'].query(v)[0],TREE['fibula'].query(v)[0]); f=f*(.25+.75*L.sm(bd/.016))
    if k=='plantaris': f=np.clip(f*1.2,0,1)
    q=v+TD*(al*f)[:,None]+pe*(g*g*(3-2*g))[:,None]
    if k in _mid: m,_,t=_mid[k]; b=np.sin(np.pi*np.clip(t,0,1))**1.2; q=q+(v-m)*((max(al,0)/.30*1.6+.055*work)*b)[:,None]
    h=1-L.sm((s-.004)/.030); return q*(1-h)[:,None]+ap(T,v)*h[:,None]
def soft(k,X,work=0.):
    M=np.stack([X[g] for g in GX]); v=AN[k]['v']
    if k in CALF: v=calf_in_shank(k,X,work)
    return np.einsum('vg,gij,vj->vi',SW[k],M[:,:3,:],np.c_[v,np.ones(len(v))])
def bone(k,X): return ap(X['pat'] if k=='patella' else X[GOF[k]],AN[k]['v'])
# ---- solving a pose
KNb=u(np.cross(KNa,[1,0,0.3])); KNb=u(np.array([0,0,1.])-(np.array([0,0,1.])@KNa)*KNa)
def T(R_,t): M=np.eye(4); M[:3,:3]=R_; M[:3,3]=t; return M
def fr3(d,h): z=u(d); x=u(np.asarray(h)-(np.asarray(h)@z)*z); return np.stack([x,np.cross(z,x),z],1)
def ik(H,F,pole,tw=0,gl=0,toe=0,pel=None,body=None):
    """hip centre H, foot placed at F (4x4 for the heel bone), knee towards `pole`. The ankle and heel joints take up what is left. All in one world"""
    An=ap(F,TCc[None])[0]; a,b=np.linalg.norm(HPc-KNc),np.linalg.norm(TCc-KNc); d=An-H; D=np.clip(np.linalg.norm(d),abs(a-b)+.01,(a+b)*.99995); n=u(d); po=np.asarray(pole,float); po=u(po-(po@n)*n); c=(a*a+D*D-b*b)/(2*a*D); K=H+a*(c*n+np.sqrt(max(0,1-c*c))*po); An=H+n*D
    hx=u(np.cross(n,po)); hx=hx if hx@(F[:3,:3]@KNa)>0 else -hx
    if body is not None: r0=body@(HPc-TCc); Rs=Rt=sit.R.align_vectors([u(H-An)],[u(r0)])[0].as_matrix()@body; An=H+Rs@(TCc-HPc); K=H+Rs@(KNc-HPc)      # a straight leg moves as one piece
    else: Rt=fr3(H-K,hx)@fr3(HPc-KNc,KNa).T; Rs=fr3(K-An,hx)@fr3(KNc-TCc,KNa).T
    Sh=T(Rs,An-Rs@TCc); Th=T(Rt,K-Rt@KNc)
    from scipy.optimize import least_squares
    Rr=Rs.T@F[:3,:3]; f=lambda q:((rot(TCa,A.PF*q[0]*30)@rot(STa,A.INV*q[1]*30)@rot([0,0,1],q[2]*30)).ravel()-Rr.ravel()); f2=lambda q:np.r_[f(q),.02*q[1],.25*q[2]]; q=least_squares(f2,[0,0,0]).x*30
    X=frames(pf=q[0],st=q[1],tw=tw,gl=gl,toe=toe); Sh=T(Rs@rot([0,0,1],0),Sh[:3,3]); talus=Sh@X['talus']; inv=np.linalg.inv(X['heel']); o=dict(shank=Sh,talus=talus,heel=F,fore=F@inv@X['fore'],**{f't{i}':F@inv@X[f't{i}'] for i in range(1,6)},tb=F@inv@X['tb'],thigh=Th)
    kf=np.degrees(np.arccos(np.clip(((Rs@KNb)@(Rt@KNb)),-1,1))); o['pat']=Sh@T4(rot(KNa,KF*kf*.38),KNc); o['pelvis']=T(pel if pel is not None else np.eye(3),H-(pel if pel is not None else np.eye(3))@HPc); o['info']=dict(pf=q[0],st=q[1],twist=q[2],knee=kf,K=K,A=An); return o
if __name__=='__main__':
    print('knee',(KNc*1e3).round(),'axis',KNa.round(2),'hip',(HPc*1e3).round(),'KF',KF,'TE',TE,'MTP1',(MTP[1]*1e3).round(),'MTP5',(MTP[5]*1e3).round(),'sole',SOLEZ.round(4)); print('Achilles foot',(P0*1e3).round(),'junction',(PJ*1e3).round(),'length %.0f mm'%(SJ*1e3))
    for pf in (0,15,35): X=frames(pf=pf); d=ap(X['heel'],P0[None])[0]-P0; print('pointed',pf,'tendon pulled up by %.1f mm'%((d@TD)*1e3))
