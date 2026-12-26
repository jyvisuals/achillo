"""python3 anim2.py <heel|midfoot|cuboid> "a:b,a:b" RES SAMPLES     frames -> $OUT/<kind>/NN.png
heel a = tilt in(+)/out(-);  midfoot a = twist in(+)/out(-), b = glide up(+)/down(-);  cuboid a = 0 relaxed .. 1 pointed with the thumb pressing"""
import sys, os, pickle, numpy as np, body as B, sit, grasp as G, rig as A, grips as g, hold
W=g.W; D=pickle.load(open('/home/claude/foot/grips2.pk','rb')); RX=g.RELAX
K=dict(heel=dict(hold='shin',work='heel',grp='heel'),midfoot=dict(hold='heelL',work='mid',grp='fore'),cuboid=dict(hold='shin',work='cub',grp='fore'),pfpa=dict(hold='shin',work='heel',grp='heel'))
CAM=dict(heel=(250,20,.765,(0,-.016,-.022),(0,0)),midfoot=(222,30,.70,(0,-.060,-.030),(0,0)),cuboid=(247,26,.64,(0,-.062,-.035),(0,0)),pfpa=(242,40,.85,(0,-.045,-.012),(-.05,.03)))
if os.environ.get('CAM'): c=list(map(float,os.environ['CAM'].split(','))); k=sys.argv[1]; CAM[k]=(c[0],c[1],c[2],tuple(c[3:6]) if len(c)>5 else CAM[k][3],tuple(c[6:8]) if len(c)>7 else (0,0))
HEELDEG,TWIST,GLIDE,PITCH,PT0,PT1=7.,8.5,.0045,2.5,10.,25.
PP0,PP1,PPS=14.,30.,.004
def frames(kind,a,b=0.):
    if kind=='heel': return A.frames(pf=RX,st=HEELDEG*a)
    if kind=='midfoot':
        X=A.frames(pf=RX,tw=TWIST*a,gl=GLIDE*b); 
        if b: X['fore']=X['heel']@A.T4(A.rot([1,0,0],-A.PF*PITCH*b),A.MTc)@np.linalg.inv(X['heel'])@X['fore']
        return X
    if kind=='pfpa':      # the foot points while the heel bone (and the talus above it) is eased toward the toes
        X=A.frames(pf=PP0+(PP1-PP0)*a); G_=np.eye(4); G_[:3,3]=(0,-PPS*a,0); return {k:(X[k] if k=='shin' else G_@X[k]) for k in X}
    return A.frames(pf=PT0+(PT1-PT0)*a)
X0=A.frames(pf=RX); HP={s:hold.Hand(s) for s in 'LR'}; FA={s:HP[s].F for s in 'LR'}
_ED={}
def relax(V,S,it=7):
    """ease skin that folded onto itself at a bent joint (thumb web, finger creases)"""
    if S not in _ED:
        nb=set(); [nb.update(((f[i-1],f[i]),(f[i],f[i-1]))) for f in FA[S] for i in range(len(f))]; e=np.array(sorted(nb)); r=HP[S].V; _ED[S]=(e,np.linalg.norm(r[e[:,0]]-r[e[:,1]],axis=1),np.maximum(np.bincount(e[:,0],minlength=len(r)),1))
    e,l0,dg=_ED[S]; avg=lambda q:(lambda o:(np.add.at(o,e[:,0],q[e[:,1]]),o)[1])(np.zeros_like(q))/(dg if q.ndim==1 else dg[:,None]); q=np.linalg.norm(V[e[:,0]]-V[e[:,1]],axis=1)/l0; m=np.full(len(V),9.); np.minimum.at(m,e[:,0],q); w=np.clip((.72-m)/.35,0,1); w=np.maximum(w,.8*avg(w)); w=np.maximum(w,.8*avg(w)); V=V.copy()
    for _ in range(it): V+=.55*w[:,None]*(avg(V)-V)
    return V
def dent(V,p,n,mm,r=.012): d=np.linalg.norm(V-p,axis=1); return V+n*(mm/1000*np.exp(-(d/r)**2))[:,None]
def pose(kind,a,b=0.):
    """world: skin, still hand, moving hand, thumb spot"""
    k=K[kind]; X=frames(kind,a,b); V=A.skin(X); S,H,x=D[k['work']]; h=HP[S]; spot=None
    if kind=='cuboid':       # the thumb bends into the sole as the foot points
        q=x.copy(); q[6+18]+=.13*a; q[6+17]+=.07*a; import holds; sp=holds.SPEC['cub']; h.frame_(sp['at'],sp['fwd'],sp['n']); H=h.fk(q)[:h.nv]
    T=X[k['grp']]@np.linalg.inv(X0[k['grp']]); car=lambda Q:W(A.ap(T,A.toR(Q))); wj=[i for i,nm in enumerate(h.bones) if nm.startswith('lowerarm')]; f=h.w[:,wj].sum(1)[:,None]
    x_=q if kind=='cuboid' else x; import holds; sp=holds.SPEC[k['work']]; h.frame_(sp['at'],sp['fwd'],sp['n']); h.fk(x_); E_=h.pt('lowerarm01.'+S,B.HEAD['lowerarm01.'+S]); W0=h.pt('wrist.'+S,h.wr); W1=car(W0[None])[0]; u0,u1=B.unit(W0-E_),B.unit(W1-E_); ax=np.cross(u0,u1); sn=np.linalg.norm(ax); Rm=A.R.from_rotvec(ax/max(sn,1e-9)*np.arctan2(sn,u0@u1)).as_matrix(); LF=np.linalg.norm(W0-E_); fx=lambda Q:E_+(Q-E_)@Rm.T+np.clip((Q-E_)@u0/LF,0,1)[:,None]*(W1-(E_+Rm@(W0-E_))); fore=fx(H); pose.fx=fx; pose.arm=(H,E_,W0); H2=car(H)*(1-f)+fore*f     # the elbow stays put
    if kind=='cuboid':
        pad=A.toR(H2[h.pads[1]].mean(0)[None])[0]; tip=A.toR(H2[h.pads[1]][np.argsort((H2[h.pads[1]]-H2[h.pads[1]].mean(0))@(H2[h.pads[1]].mean(0)-H2[h.pads['thenar']].mean(0)))[-5:]].mean(0)[None])[0]; up=X['fore'][:3,:3]@np.array([0,0,1.]); V=dent(V,pad,up,4.4*a); spot=W(.6*pad+.4*tip)
    return W(V),relax(D[k['hold']][1],D[k['hold']][0]),relax(H2,S),spot
def audit(kind,us):
    for a,b in us:
        V,Hh,Hw,_=pose(kind,a,b); SF=G.Surf(V,A.F0); r=[]
        for nm,S,H in (('still',D[K[kind]['hold']][0],Hh),('moving',D[K[kind]['work']][0],Hw)):
            h=HP[S]; m=~np.char.startswith(h.dom.astype(str),'lowerarm'); d=SF.sd(H[m]); r.append(f'{nm}: touching {int((d<.0025).sum()):3d}, deepest {d.min()*1e3:5.1f} mm')
        SH=G.Surf(Hh,FA[D[K[kind]["hold"]][0]]); d=SH.sd(Hw); d2,_=SH.t.query(Hw); print(f'  {kind} a={a:+.2f} b={b:+.2f}  '+'   '.join(r)+f'   hands apart {d2.min()*1e3:.0f} mm')
if __name__=='__main__':
    kind,us=sys.argv[1],[tuple(map(float,x.split(':'))) for x in sys.argv[2].split(',')]
    if sys.argv[3]=='audit': audit(kind,us); sys.exit()
    import scene as S, bpy, skinlook as K2, holds
    S.reset(int(sys.argv[3]),int(sys.argv[4])); fm=K2.skin('foot','#e2c0a4',glow=True); cl=S.mat('cl','#56635d',.9); k=K[kind]; pose(kind,0); V,Hh,Hw,sp=pose(kind,0); sL,sR=D[k['hold']][0],D[k['work']][0]
    cl=K2.cloth('cl','#566159'); cl2=K2.cloth('cl2','#566159'); of=S.mesh('f',V,A.F0,fm); K2.attrs(of,sit.L,A.V0,K2.flush_foot(A.V0),K2.joints_of(V=A.V0)); K2.trim(of,A.V0[:,2]>.195)
    kn=W(B.HEAD['lowerleg01.L']-B.HEAD['foot.L']); PV,PF_=K2.pantleg(W(A.V0),A.F0,np.zeros(3),kn,np.array([.30,.40,-.05])); S.mesh('p',PV,PF_,cl2,0)
    oh=S.mesh('h',Hh,FA[sL],K2.skin('hL','#dcb193',hand=HP[sL])); K2.attrs(oh,HP[sL],HP[sL].V,K2.flush_hand(HP[sL]),K2.joints_of(HP[sL])); ow=S.mesh('w',Hw,FA[sR],K2.skin('hR','#dcb193',hand=HP[sR])); K2.attrs(ow,HP[sR],HP[sR].V,K2.flush_hand(HP[sR]),K2.joints_of(HP[sR])); S.mesh('t',g.TH,g.O.F,cl)
    sc,wc=os.environ.get('SLEEVES','#a9c2b6,#2f7a69').split(','); sp_=holds.SPEC[k['hold']]; hh=HP[sL]; hh.frame_(sp_['at'],sp_['fwd'],sp_['n']); hh.fk(D[k['hold']][2]); P,Fq,_=K2.sleeve(Hh,FA[sL],hh.pt('lowerarm01.'+sL,B.HEAD['lowerarm01.'+sL]),hh.pt('wrist.'+sL,hh.wr),3); S.mesh('s1',P,Fq,K2.cloth('s1',sc),0); el=lambda Q,E,Wr:((Q-E)@(Wr-E))/((Wr-E)@(Wr-E)); K2.trim(oh,el(Hh,hh.pt('lowerarm01.'+sL,B.HEAD['lowerarm01.'+sL]),hh.pt('wrist.'+sL,hh.wr))<.84)
    pose(kind,0); Hb,Eb,Wb=pose.arm; PW,FW_,_=K2.sleeve(Hb,FA[sR],Eb,Wb,5); os_=S.mesh('s2',PW,FW_,K2.cloth('s2',wc),0); K2.trim(ow,el(Hb,Eb,Wb)<.84)
    az,el,d,t,sh=CAM[kind]; tg=W(np.array(t)); c=S.cam(tg,az,el,d); c.data.shift_x,c.data.shift_y=sh; S.lights(tg,.75); out=os.environ.get('OUT','/tmp/t2'); os.makedirs(f'{out}/{kind}',exist_ok=True); nt=fm.node_tree.nodes
    for i,(a,b) in enumerate(us):
        V,_,Hw,sp=pose(kind,a,b); S.upd(of,V); S.upd(ow,Hw); S.upd(os_,pose.fx(PW))
        if sp is not None: nt['pt'].inputs[1].default_value=tuple(sp); nt['amt'].inputs[1].default_value=.28+.72*a
        S.shot(f'{out}/{kind}/{i:02d}.png')
