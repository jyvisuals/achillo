"""Solve a hand onto a surface: chosen pads touch, nothing sinks in, joints stay in human range."""
import numpy as np, body as B
from scipy.spatial import cKDTree
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation as R
rv=lambda a,t:R.from_rotvec(np.asarray(a)*t).as_matrix()
class Surf:
    def __init__(s,V,F,n=2):
        T=[]; 
        for f in F: T+=[(f[0],f[i],f[i+1]) for i in range(1,len(f)-1)]
        T=np.array(T); a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]]; N=np.cross(b-a,c-a); vn=np.zeros_like(V)
        for i in range(3): np.add.at(vn,T[:,i],N)
        vn/=np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-12); pts=[V];nn=[vn]
        for w in ((1/3,1/3,1/3),(.6,.2,.2),(.2,.6,.2),(.2,.2,.6),(.5,.5,0),(0,.5,.5),(.5,0,.5)):
            pts.append(w[0]*a+w[1]*b+w[2]*c); nn.append(w[0]*vn[T[:,0]]+w[1]*vn[T[:,1]]+w[2]*vn[T[:,2]])
        s.p=np.concatenate(pts); s.n=np.concatenate(nn); s.n/=np.maximum(np.linalg.norm(s.n,axis=1,keepdims=True),1e-9); s.t=cKDTree(s.p)
    def sd(s,q):
        d,i=s.t.query(q,workers=1); v=q-s.p[i]; x=np.einsum('ij,ij->i',v,s.n[i]); return np.where(np.abs(x)>.35*d,np.sign(x)*d,x)
class Hand(B.Part):
    def __init__(s,S):
        h=B.hand(S); s.__dict__.update(h.__dict__); s.S=S; s.ax,s.n,s.fwd,s.row=B.axes(S)
        s.wr=B.HEAD['wrist.'+S]; dom=np.array(s.bones)[s.w.argmax(1)]; s.dom=dom
        # palmar vertices of each bone
        s.pads={}
        for i in range(1,6):
            b=f'finger{i}-3.{S}'; h0,t0=B.HEAD[b],B.TAIL[b]; m=dom==b; d=B.unit(t0-h0)
            pn=s.n if i>1 else s.thumbpad(); u=(s.V-h0)@d/np.linalg.norm(t0-h0); off=s.V-h0-((s.V-h0)@d)[:,None]*d; s.pads[i]=np.where(m&(u>.15)&(u<.95)&(off@pn>.55*np.max(np.where(m,off@pn,-1))))[0]
            if i>1:
                for j in (1,2):
                    b=f'finger{i}-{j}.{S}'; m=dom==b; h0=B.HEAD[b]; d=B.unit(B.TAIL[b]-h0); off=s.V-h0-((s.V-h0)@d)[:,None]*d; s.pads[(i,j)]=np.where(m&(off@s.n>.6*np.max(np.where(m,off@s.n,-1))))[0]
        kn=np.mean([B.HEAD[f'finger{i}-1.{S}'] for i in (2,3,4,5)],0); c=.45*s.wr+.55*kn; m=np.char.startswith(dom.astype(str),'metacarpal')|(dom=='wrist.'+S); off=(s.V-c)@s.n; rad=np.linalg.norm((s.V-c)-off[:,None]*s.n,axis=1)
        s.pads['palm']=np.where(m&(off>.004)&(rad<.032))[0]
        s.use=np.where(~np.char.startswith(dom.astype(str),'lowerarm'))[0]; s.th=s.thumbax()
    def thumbax(s):
        S=s.S; d=B.unit(B.TAIL[f'finger1-3.{S}']-B.HEAD[f'finger1-2.{S}']); p=s.thumbpad(); return B.unit(np.cross(d,p)),p,d
    def thumbpad(s):
        # the nail side is flatter and wider: hinge axis = widest direction across the thumb tip; pad faces the fingers' palm side
        S=s.S; b=f'finger1-3.{S}'; d=B.unit(B.TAIL[b]-B.HEAD[b]); q=s.V[s.dom==b]-B.HEAD[b]; q=q-(q@d)[:,None]*d; q=q-q.mean(0); u,sv,vt=np.linalg.svd(q); w=vt[0]; p=B.unit(np.cross(d,w)); 
        t=s.n*.8+B.unit(np.mean([B.HEAD[f'finger{i}-1.{S}'] for i in (3,4)],0)-B.HEAD[b])*.6; return p if p@t>0 else -p
    LO=np.array([-.5,-.35]+[-.25,0,-.28]*4+[-.5,-.6,-.5,-.15,-.1]); HI=np.array([.7,.35]+[1.5,1.7,.28]*4+[.8,.8,.5,.9,1.2])
    REST=np.array([.0,0]+[.35,.45,0]*4+[0,0,0,.2,.25])
    def rots(s,q):
        S=s.S; r={'wrist.'+S:rv(np.cross(s.fwd,s.n),q[0])@rv(s.n,q[1])}
        for k,i in enumerate((2,3,4,5)):
            f,p,a=q[2+3*k:5+3*k]
            r[f'finger{i}-1.{S}']=rv(s.n,a)@rv(s.ax[f'finger{i}-1.{S}'],f); r[f'finger{i}-2.{S}']=rv(s.ax[f'finger{i}-2.{S}'],p); r[f'finger{i}-3.{S}']=rv(s.ax[f'finger{i}-3.{S}'],.62*p)
        a,p,d=s.th; t=q[14:19]; r[f'finger1-1.{S}']=rv(a,t[0])@rv(p,t[1])@rv(d,t[2]); r[f'finger1-2.{S}']=rv(a,t[3]); r[f'finger1-3.{S}']=rv(a,t[4]); return r
    def M(s,g):
        A=np.eye(4); A[:3,:3]=R.from_rotvec(g[3:6]).as_matrix()@s.F0; A[:3,3]=g[:3]*.1+s.at-A[:3,:3]@s.anchor; return A
    def frame(s,fwd,n):
        """rotation taking the rest hand to fingers-forward `fwd`, palm facing `n`"""
        f=B.unit(np.asarray(fwd,float)); n=np.asarray(n,float); n=B.unit(n-(n@f)*f); a=np.stack([s.fwd,s.n,np.cross(s.fwd,s.n)],1); b=np.stack([f,n,np.cross(f,n)],1); return b@np.linalg.inv(a)
    def solve(s,surf,at,fwd,n,touch,elbow=None,iters=160,fix=None,q0=None,near=(),wrap=.7,ew=12,log=True):
        """at: where the palm centre goes. touch: {pad: weight}. near: [(pad, point, weight)] pulls a pad to a spot"""
        s.at=np.asarray(at,float); s.anchor=s.V[s.pads['palm']].mean(0); s.F0=s.frame(fwd,n); nn=B.unit(np.asarray(n,float)); g0=np.r_[-nn*.35,0,0,0]
        q=s.REST.copy() if q0 is None else np.array(q0,float); fix=fix or {}; x0=np.r_[g0,q]
        lo=np.r_[[-.7]*3,[-.8]*3,s.LO]; hi=np.r_[[.7]*3,[.8]*3,s.HI]
        for k,v in fix.items(): lo[6+k]=hi[6+k]=x0[6+k]=v
        pads=dict(touch)
        for i in (2,3,4,5):
            if i in pads and wrap: pads[(i,1)]=pads[i]*wrap; pads[(i,2)]=pads[i]*wrap
        wr_=8.
        def E(x,full=False):
            V=s.pose(s.rots(x[6:]),s.M(x[:6])); d=surf.sd(V[s.use]); D=np.full(len(V),9.); D[s.use]=d*100   # cm
            pen=np.sum(np.minimum(0,d*100+.04)**2)*3.0; c=0
            for k,w in pads.items(): c+=w*np.mean(np.sort(np.maximum(0,D[s.pads[k]]))[:max(3,len(s.pads[k])//2)]**2)
            for k,p,w in near: c+=w*np.sum((V[s.pads[k]].mean(0)-p)**2)*1e4
            reg=.10*np.sum((x[6:]-s.REST)**2)+.5*wr_*np.sum(x[3:6]**2)+.6*np.sum(x[:3]**2)+.25*np.sum(np.diff(x[6:].copy()[[2,5,8,11]])**2)+.25*np.sum(np.diff(x[6:].copy()[[3,6,9,12]])**2)
            if elbow is not None:
                e=s.pt('lowerarm01.'+s.S,B.HEAD['lowerarm01.'+s.S]); w_=s.pt('wrist.'+s.S,s.wr); reg+=ew*(1-B.unit(e-w_)@B.unit(np.asarray(elbow)-w_))
            return (V,d,c,pen) if full else pen+c+reg
        x=np.clip(x0,lo,hi)
        for wr_,it in ((40.,iters//3),(8.,iters)): r=minimize(E,x,method='L-BFGS-B',bounds=list(zip(lo,hi)),options=dict(maxiter=it,maxfun=it*40,eps=1e-3)); x=r.x
        V,d,c,pen=E(r.x,True); 
        if log: print(s.S,'E %.3f contact %.3f pen %.3f deepest %.1f mm, inside>1mm %d'%(r.fun,c,pen,d.min()*1000,(d<-.001).sum()),{k:round(float(np.sort(surf.sd(V[s.pads[k]]))[:5].mean()*1000),1) for k in s.pads if not isinstance(k,tuple)})
        s.x=r.x; return V
