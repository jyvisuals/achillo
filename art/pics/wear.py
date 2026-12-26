"""Clothes for the whole-leg loops, in the rest frame: sneakers (RepSet's, eased onto this foot) and joggers, left leg pushed up under the knee. -> wear.pk"""
import numpy as np, pickle, bpy, body as B, sit, legfit as L, legrig as R, footmap as FM
from scipy.ndimage import gaussian_filter, map_coordinates
ANK=sit.ANK; sm=L.sm
def subdiv(V,F,extra,lv):
    """Catmull-Clark on positions and on any per-vertex numbers alongside"""
    cols=[V]+[np.c_[extra,np.zeros((len(V),(-extra.shape[1])%3))][:,i:i+3] for i in range(0,extra.shape[1],3)]; out=[]
    for c in cols:
        me=bpy.data.meshes.new('t'); me.from_pydata([tuple(p) for p in c],[],F); 
        if c is V: pass
        o=bpy.data.objects.new('t',me); bpy.context.collection.objects.link(o); m=o.modifiers.new('s','SUBSURF'); m.levels=lv; m.boundary_smooth='PRESERVE_CORNERS'; dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg).to_mesh(); v=np.empty(len(e.vertices)*3,'f'); e.vertices.foreach_get('co',v); out.append(v.reshape(-1,3).astype(float)); 
        if c is V: Fo=[tuple(p.vertices) for p in e.polygons]
        bpy.data.objects.remove(o)
    return out[0],Fo,np.concatenate(out[1:],1)[:,:extra.shape[1]]
def vnormals(V,F):
    n=np.zeros_like(V); 
    for f in F: c=np.cross(V[f[2]]-V[f[0]],V[f[3 if len(f)>3 else 1]]-V[f[1 if len(f)>3 else 0]]); n[list(f)]+=c
    return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
_g=np.random.default_rng(11); _G=[gaussian_filter(_g.normal(size=(48,48,48)),1.0,mode='wrap') for _ in range(3)]; _G=[g/g.std() for g in _G]
def noise(p,fr,k=0): q=(p*np.asarray(fr)).T%48; return map_coordinates(_G[k],q,order=1,mode='wrap')
def shoes():
    d=pickle.load(open('/home/claude/foot/rs/shoes.pk','rb')); Pr=d['P']; idx=L.LEG.vid; z=L.VL[:,2]<.045; src=Pr[idx[z]]; dst=L.VL[z]; c0,c1=src.mean(0),dst.mean(0); A=np.linalg.lstsq(np.c_[src-c0,np.ones(z.sum())],dst-c1,rcond=None)[0]; q=np.c_[src-c0,np.ones(z.sum())]@A+c1; print('foot to foot: scale',np.linalg.svd(A[:3])[1].round(3),'leftover %.1f mm'%(np.linalg.norm(q-dst,axis=1).max()*1e3)); out={}
    k=np.random.default_rng(0).choice(z.sum(),min(700,z.sum()),False); w=np.linalg.solve(FM.K(q[k],q[k],.03)+np.eye(len(k))*.05,dst[k]-q[k])
    for n,s in d['shoes'].items():
        v=np.c_[s['v']-c0,np.ones(len(s['v']))]@A+c1; v=v+FM.K(v,q[k],.03)@w; toe=np.array([x.get('toe.L',0) for x in s['w']]); ft=np.array([x.get('foot.L',0) for x in s['w']]); shk=np.clip(1-toe-ft,0,1)
        out[n.split('.')[0]]=dict(v=v,f=s['f'],toe=toe/np.maximum(toe+ft+shk,1e-6),shank=shk/np.maximum(toe+ft+shk,1e-6),rest=s['rest']); print(n,'z %.1f..%.1f mm'%(v[:,2].min()*1e3,v[:,2].max()*1e3),'moves with the shin up to %.2f'%shk.max())
    return out
def top():
    """sweatshirt body, so the waist is never an open tube"""
    P=B.P-ANK; ok=lambda i:P[i,2]>.86 and P[i,2]<1.32 and abs(P[i,0]-R.MID)<.24; tf=[f for f,g in zip(B._F,B._G) if g=='helper-tights' and all(ok(i) for i in f)]; u=sorted({i for f in tf for i in f}); m={o:k for k,o in enumerate(u)}; V=P[u]; F=[[m[i] for i in f] for f in tf]; V,F,_=subdiv(V,F,np.zeros((len(u),3)),2); N=vnormals(V,F); c=np.array([R.MID,0,0]); 
    if (N*((V-c)*[1,1,0])).sum()<0: N=-N
    d=V[:,2]-.90; k=1-sm((d-.055)/.012); th=np.arctan2(V[:,1],V[:,0]-R.MID); off=(1-k)*(.019+.0035*noise(V,(14,14,26),0)+.0022*noise(V,(28,28,60),1)+.006*np.exp(-((d-.09)/.03)**2))+k*(.0125+.0006*np.sin(90*th)); keep=[f for f in F if all(d[i]>0 for i in f)]; u=sorted({i for f in keep for i in f}); m={o:q for q,o in enumerate(u)}; V2=V+N*off[:,None]
    from collections import Counter
    ec=Counter(tuple(sorted((f[i-1],f[i]))) for f in keep for i in range(len(f))); ed=np.array(sorted({i for e,n in ec.items() if n==1 for i in e if d[i]<.04})); V2[ed,2]=.90; return dict(v=V2[u],f=[tuple(m[i] for i in f) for f in keep])
def joggers(hemL=.515,hemR=.014):
    P=B.P-ANK; tf=[f for f,g in zip(B._F,B._G) if g=='helper-tights']; keep=lambda i:P[i,2]<.99 and P[i,2]>-.035 and abs(P[i,0]-R.MID)<.42; tf=[f for f in tf if all(keep(i) for i in f)]; u=sorted({i for f in tf for i in f}); m={o:k for k,o in enumerate(u)}; V=P[u]; F=[[m[i] for i in f] for f in tf]
    names=['pelvis','thighL','shankL','footL','thighR','shankR','footR']; W=np.zeros((len(u),7)); own=lambda b:(None if '.' not in b and not b.startswith(('root','spine','pelvis')) else 'pelvis' if b.split('.')[0].startswith(('root','spine','pelvis')) else {'upperleg':'thigh','lowerleg':'shank','foot':'foot','toe':'foot'}.get(b.split('.')[0].rstrip('0123456789-'),None))
    for b,L_ in B.W.items():
        g=own(b); 
        if g is None: continue
        j=0 if g=='pelvis' else names.index(g+b[-1])
        for i,x in L_:
            if i in m: W[m[i],j]+=x
    W[:,2]+=W[:,3]; W[:,5]+=W[:,6]; W[:,3]=W[:,6]=0      # the cuff rides on the shin, not the foot
    W/=np.maximum(W.sum(1,keepdims=True),1e-6); V,F,W=subdiv(V,F,W,3); W=np.clip(W,0,1); W/=W.sum(1,keepdims=True); side=V[:,0]>R.MID; N=vnormals(V,F); c=np.array([V[:,0].mean(),V[:,1].mean(),0]); axL=L.axis_at(V[:,2]); 
    if (N[side]*(V[side]-np.c_[axL[side][:,:2],V[side][:,2]])).sum()<0: N=-N
    hem=np.where(side,hemL,hemR); d=V[:,2]-hem; cl=.052
    # loose cloth: ease, long soft folds, rings of cloth above a pushed-up cuff
    ease=.0075+.0050*sm((V[:,2]-.02)/.20)*(1-sm((V[:,2]-.55)/.25)); fold=.0022*noise(V,(16,16,30),0)+.0016*noise(V,(30,30,62),1); knee=np.exp(-((V[:,2]-.44)/.09)**2); fold+=.0022*knee*noise(V,(22,22,85),2); bunch=np.where(side,np.exp(-((d-.085)/.045)**2),.6*np.exp(-((d-.08)/.045)**2)); ring=bunch*(.0050+.0038*np.sin(2*np.pi*d/.021+1.4*noise(V,(14,14,10),1))+.0016*noise(V,(30,30,90),2))
    th=np.arctan2(V[:,1]-np.where(side,axL[:,1],axL[:,1]),V[:,0]-np.where(side,axL[:,0],2*R.MID-axL[:,0])); cuff=1-sm((d-cl)/.010); off=(ease+fold+ring)*(1-cuff)+cuff*(.0030+.0005*np.sin(58*th))
    V2=V+N*off[:,None]
    for sd in (True,False):                                                  # a cuff is a straight ribbed tube
        ax=np.where(sd,1,0)*axL[:,:2]+np.where(sd,0,1)*np.c_[2*R.MID-axL[:,0],axL[:,1]]; m=side==sd; q=V2[:,:2]-ax; r=np.hypot(*q.T); t=np.arctan2(q[:,1],q[:,0]); nr=m&(np.abs(d-cl)<.007); b=np.linspace(-np.pi,np.pi,49); i=np.digitize(t[nr],b)-1; rr=np.array([r[nr][i==k].mean() if (i==k).any() else np.nan for k in range(48)]); g=np.isfinite(rr); c_=(b[:-1]+b[1:])/2; cu=m&(d<cl)&(d>-.01); R0=np.interp(t[cu],c_[g],rr[g],period=2*np.pi)-.0018+.0006*np.sin(58*t[cu]); V2[cu,:2]=ax[cu]+np.c_[np.cos(t[cu]),np.sin(t[cu])]*R0[:,None]
    keepf=[f for f in F if all(d[i]>0 for i in f)]
    from collections import Counter
    ec=Counter(tuple(sorted((f[i-1],f[i]))) for f in keepf for i in range(len(f))); edge={i for e,n in ec.items() if n==1 for i in e if d[i]<.03}; ei=np.array(sorted(edge)); V2[ei,2]=hem[ei]+(V2[ei,2]-V[ei,2])*0        # a clean straight hem
    u=sorted({i for f in keepf for i in f}); m={o:k for k,o in enumerate(u)}; 
    return dict(v=V2[u],f=[tuple(m[i] for i in f) for f in keepf],W=W[u],names=names,side=side[u],inner=V[u],d=d[u],cuff=cuff[u])
if __name__=='__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); o=dict(shoes=shoes(),jog=joggers(),top=top()); j=o['jog']; print('joggers',len(j['v']),'points, z %.0f..%.0f mm'%(j['v'][:,2].min()*1e3,j['v'][:,2].max()*1e3)); pickle.dump(o,open('/home/claude/foot/wear.pk','wb'))
