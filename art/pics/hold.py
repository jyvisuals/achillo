"""Fast grip solver: hand onto a surface with exact gradients, many starting poses.
A grip is good when the pads you name touch, nothing sinks in, no-press zones stay clear, and joints stay in human range."""
import numpy as np, body as B, grasp as G
from scipy.spatial import cKDTree
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation as R
rv=G.rv; u_=B.unit
def crossm(a,V): return np.stack([a[1]*V[:,2]-a[2]*V[:,1],a[2]*V[:,0]-a[0]*V[:,2],a[0]*V[:,1]-a[1]*V[:,0]],1)
class Surf(G.Surf):
    """surface with a coarse sampling for the solver"""
    def __init__(s,V,F,fine=False):
        super().__init__(V,F); 
        if not fine: n=len(V); t=(len(s.p)-n)//7; k=np.r_[0:n+t]; k=k[(s.n[k]**2).sum(1)>.5]; s.p,s.n=s.p[k],s.n[k]; s.t=cKDTree(s.p)
    def sdg(s,q,far=np.inf):
        d,i=s.t.query(q,distance_upper_bound=far); ok=np.isfinite(d); D=np.full(len(q),9.); g=np.zeros_like(q); i=i[ok]; v=q[ok]-s.p[i]; x=(v*s.n[i]).sum(1); dd=d[ok]; a=np.abs(x)>.35*dd
        D[ok]=np.where(a,np.sign(x)*dd,x); g[ok]=np.where(a[:,None],np.sign(x)[:,None]*v/np.maximum(dd,1e-9)[:,None],s.n[i]); return D,g
class Hand(G.Hand):
    ND=26
    def __init__(s,S):
        super().__init__(S); k=1 if S=='R' else -1; s.LO=s.LO.copy(); s.HI=s.HI.copy(); s.LO[0]=-.95; s.HI[0]=.95; s.LO[1]=-.42; s.HI[1]=.42; s.REST=np.r_[s.REST,.08]; s.LO=np.r_[s.LO,0.]; s.HI=np.r_[s.HI,.34]
        for f,a in zip((0,1,2,3),(.13,-.02,-.13,-.16)): i=4+3*f; s.REST[i]=k*a; s.LO[i]=k*a-.13; s.HI[i]=k*a+.13      # fingers together
        side=np.cross(s.fwd,s.n); wr=s.wr; kn=np.mean([B.HEAD[f'finger{i}-1.{S}'] for i in (2,3,4,5)],0); L=np.linalg.norm(kn-wr); q=s.V-wr; a=q@s.fwd/L; o=q@s.n; idx=(B.HEAD[f'finger2-1.{S}']-kn)@side; b=q@side/abs(idx)*np.sign(idx)
        m0=~np.char.startswith(s.dom.astype(str),'lowerarm'); patch=lambda m,n=14:(lambda j:j[np.argsort(-o[j])[:n]])(np.where(m&m0)[0])
        s.pads['thenar']=patch((a>.12)&(a<.55)&(b>.35)&(b<1.5)); s.pads['hypo']=patch((a>.12)&(a<.60)&(b<-.35)); s.pads['mcp']=patch((a>.82)&(a<1.08)&(abs(b)<1.0),18)
        s.anchor=s.V[s.pads['palm']].mean(0); s.sub={b:[s.ix[c] for c in s._kids(b)] for b in s.bones}; s.par_i=[s.ix[s.par[b]] if s.par[b] else -1 for b in s.bones]; s.cf=np.cross(s.fwd,s.n)
        # columns: (bone, axes in order applied outermost first)
        s.ex=np.stack([B.HEAD['lowerarm01.'+S],s.wr]); s.exw=np.zeros((2,len(s.bones))); s.exw[0,s.ix['lowerarm01.'+S]]=1; s.exw[1,s.ix['wrist.'+S]]=1
        s.Vx=np.concatenate([s.V,s.ex]); s.Wx=np.concatenate([s.w,s.exw]); s.nv=len(s.V)
    def _kids(s,b): return [b]+[c for k in s.bones if s.par[k]==b for c in s._kids(k)]
    def dofs(s,q):
        """bone -> list of (dof index, rest axis, factor); outermost rotation first"""
        S=s.S; a,p,d=s.th; o={'wrist.'+S:[(0,s.cf,1),(1,s.n,1)]}
        for j,f in ((2,.15),(3,.55),(4,1.)): o[f'metacarpal{j}.{S}']=[(19,s.cf,f)]
        for k,i in enumerate((2,3,4,5)): o[f'finger{i}-1.{S}']=[(4+3*k,s.n,1),(2+3*k,s.ax[f'finger{i}-1.{S}'],1)]; o[f'finger{i}-2.{S}']=[(3+3*k,s.ax[f'finger{i}-2.{S}'],1)]; o[f'finger{i}-3.{S}']=[(3+3*k,s.ax[f'finger{i}-3.{S}'],.62)]
        o[f'finger1-1.{S}']=[(14,a,1),(15,p,1),(16,d,1)]; o[f'finger1-2.{S}']=[(17,a,1)]; o[f'finger1-3.{S}']=[(18,a,1)]; return o
    def fk(s,x,jac=False):
        """x = [offset(3, dm), rotvec(3), joints(20)] -> vertices (+elbow, wrist); jac: function dE/dV -> dE/dx"""
        q=x[6:]; O=s.dofs(q); Rg=R.from_rotvec(x[3:6]).as_matrix(); M=np.eye(4); M[:3,:3]=Rg@s.F0; M[:3,3]=x[:3]*.1+s.at-M[:3,:3]@s.anchor; nb=len(s.bones); X=np.zeros((nb,4,4)); ax=[]
        for b in s.order:
            i=s.ix[b]; P=X[s.par_i[i]] if s.par_i[i]>=0 else M; T=np.eye(4)
            if b in O:
                h=B.HEAD[b]; Rb=np.eye(3); c=P[:3,:3]@h+P[:3,3]
                for k,a,f in O[b]: ax.append((6+k,f*(P[:3,:3]@Rb@a),c,s.sub[b])); Rb=Rb@rv(a,q[k]*f)
                T[:3,:3]=Rb; T[:3,3]=h-Rb@h
            X[i]=P@T
        s.A=X; Vb=np.einsum('bij,vj->vbi',X[:,:3,:3],s.Vx)+X[:,:3,3]; Wv=s.Wx[:,:,None]*Vb; V=Wv.sum(1)
        if not jac: return V
        def back(g):
            G_=np.zeros(len(x)); G_[:3]=.1*g.sum(0); c=x[:3]*.1+s.at; th=np.linalg.norm(x[3:6]); K=np.array([[0,-x[5],x[4]],[x[5],0,-x[3]],[-x[4],x[3],0]]); Jl=np.eye(3)+((1-np.cos(th))/th**2*K+(th-np.sin(th))/th**3*K@K if th>1e-6 else .5*K)
            G_[3:6]=Jl.T@crossm_sum(V-c,g)
            # per bone: sum of w*g and of (w*x) x g
            wg=np.einsum('vb,vj->bj',s.Wx,g); xg=np.cross(Wv,g[:,None,:]).sum(0)
            for k,a,c,sub in ax: G_[k]+=a@(xg[sub].sum(0)-np.cross(c,wg[sub].sum(0)))
            return G_
        return V,back
    def frame_(s,at,fwd,n): s.at=np.asarray(at,float); s.F0=s.frame(fwd,n)
    def energy(s,x,p,full=False):
        Va,back=s.fk(x,True); V=Va[:s.nv]; g=np.zeros_like(Va); us=s.use; U=V[us]; d,gd=p['surf'].sdg(U); D=np.full(s.nv,9.); D[us]=d*100; GD=np.zeros((s.nv,3)); GD[us]=gd
        t=np.minimum(0,d*100+.03); pen=3.2*(t**2).sum(); np.add.at(g,us,(640*t)[:,None]*gd)
        for sf,mg,w in p['obst']: do,go=sf.sdg(V,.03); t=np.minimum(0,(do-mg)*100); pen+=w*(t**2).sum(); g[:s.nv]+=(200*w*t)[:,None]*go
        zz=0
        for tr,cl,w in p['zones']:
            q,i=tr.query(U,distance_upper_bound=cl); m=np.isfinite(q)
            if m.any(): e=(cl-q[m]); zz+=w*1e4*(e**2).sum(); np.add.at(g,us[m],(-2e4*w*e/np.maximum(q[m],1e-6))[:,None]*(U[m]-tr.data[i[m]]))
        c=0
        for k,w in p['pads'].items():
            j=s.pads[k]; o=np.maximum(0,D[j]); m=max(3,int(round(len(j)*(.7 if k in (1,2,3,4,5) else .5)))); r=np.argsort(o)[:m]; c+=w*(o[r]**2).mean(); np.add.at(g,j[r],(200*w*o[r]/m)[:,None]*GD[j[r]])
        ne=0
        for k,pt,w in p['near']: j=s.pads[k]; e=V[j].mean(0)-pt; ne+=w*1e4*(e@e); g[j]+=2e4*w*e/len(j)
        e,w_=Va[-2],Va[-1]; a=e-w_; la=np.linalg.norm(a); a=a/la; b=p['elbow']-w_; lb=np.linalg.norm(b); b=b/lb; ew=p['ew']; el=ew*(1-a@b); da=-ew*(b-(a@b)*a)/la; g[-2]+=da; g[-1]+=-da+ew*(a-(a@b)*b)/lb
        G_=back(g); q=x[6:]; rs=p['rest']; dq=q-rs; wq=p['wq']; reg=(wq*dq**2).sum()+.5*p['wr']*(x[3:6]**2).sum()+.4*(x[:3]**2).sum(); G_[6:]+=2*wq*dq; G_[3:6]+=p['wr']*x[3:6]; G_[:3]+=.8*x[:3]
        for ii in ([2,5,8,11],[3,6,9,12]): df=np.diff(q[ii]); reg+=.3*(df**2).sum(); G_[6+np.array(ii[1:])]+=.6*df; G_[6+np.array(ii[:-1])]-=.6*df
        E=pen+zz+c+ne+el+reg; return (E,dict(contact=c,sink=pen,zone=zz,aim=ne,elbow=el,posture=reg,deepest=d.min()*1e3),V) if full else (E,G_)
    def solve(s,surf,at,fwd,n,pads,near=(),elbow=(0,0,0),zones=(),obst=(),starts=40,keep=4,wrap=.5,ew=14.,wr=3.,spread=.35,shift=.12,seed=0,rest=None,log='',x0=None):
        s.frame_(at,fwd,n); nn=u_(np.asarray(n,float)); rest=s.REST if rest is None else rest; P=dict(pads)
        for i in (2,3,4,5):
            if i in P and wrap: P[(i,1)]=P[i]*wrap; P[(i,2)]=P[i]*wrap
        wq=np.full(20,.12); wq[19]=.5; wq[0]=.9; wq[1]=2.; p=dict(surf=surf,zones=list(zones),obst=list(obst),pads=P,near=list(near),elbow=np.asarray(elbow,float),ew=ew,rest=rest,wq=wq,wr=wr); lo=np.r_[[-.8]*3,[-1.2]*3,s.LO]; hi=np.r_[[.8]*3,[1.2]*3,s.HI]; bd=list(zip(lo,hi)); rng=np.random.default_rng(seed); C=[]
        for k in range(starts):
            x=np.r_[-nn*.35+rng.normal(0,shift,3)*(k>0),rng.normal(0,spread,3)*(k>0),rest+rng.normal(0,.15,20)*(k>0)] if (x0 is None or k) else x0; x=np.clip(x,lo,hi); r=minimize(s.energy,x,args=(p,),jac=True,method='L-BFGS-B',bounds=bd,options=dict(maxiter=70)); C.append((r.fun,k,r.x))
        C.sort(key=lambda c:c[0]); B_=None
        for f,k,x in C[:keep]:
            r=minimize(s.energy,x,args=(p,),jac=True,method='L-BFGS-B',bounds=bd,options=dict(maxiter=600,ftol=1e-10)); 
            if B_ is None or r.fun<B_[0]: B_=(r.fun,k,r.x)
        E,parts,V=s.energy(B_[2],p,True); s.x=B_[2]; s.p=p; print(log,'E %.2f'%E,{k:round(float(v),2) for k,v in parts.items()},'start',B_[1],'spread of best',[round(c[0],1) for c in C[:6]]); return V
def crossm_sum(X,g): return np.cross(X,g).sum(0)
if __name__=='__main__':          # gradient check
    import grips as g, time
    h=Hand('R'); sf=Surf(g.W(g.foot.V),g.A.F0); h.frame_(g.W(g.mmw(2,54,-64)),(.3,-.62,-.72),(.86,-.4,.2)); rng=np.random.default_rng(0)
    p=dict(surf=sf,zones=[(cKDTree(g.ZA),.0045,2.5)],obst=[],pads={1:3,2:1.6,(2,1):1,'palm':2},near=[(1,g.S_(-27,22,-47),1.6)],elbow=np.array([-.3,.4,.1]),ew=14.,rest=h.REST,wq=np.full(20,.12),wr=3.)
    x=np.r_[rng.normal(0,.1,3),rng.normal(0,.3,3),np.clip(h.REST+rng.normal(0,.2,20),h.LO,h.HI)]; t=time.time(); E,Gr=h.energy(x,p); print('one energy+gradient %.1f ms'%((time.time()-t)*1e3)); num=np.array([(h.energy(x+1e-6*e,p)[0]-h.energy(x-1e-6*e,p)[0])/2e-6 for e in np.eye(26)]); print('worst gradient error',np.abs(num-Gr).max(),'of',np.abs(Gr).max())
