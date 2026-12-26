"""One bare left leg and two jointed hands, cut from the CC0 MakeHuman body, posed with plain linear skinning. Units metres; x = his left, -y = front, z = up."""
import os; os.environ.setdefault('MPFB_DATA','/home/claude/mpfb2/src/mpfb/data')
import json, numpy as np, mh
from scipy.spatial.transform import Rotation as R
_V,_F,_G=mh.load_obj(); mh.athlete(_V,muscle=.72); P=mh.to_blender(_V)
RIG=json.load(open(mh.D+'/rigs/standard/rig.default.json')); RIG=RIG.get('bones',RIG)
W=json.load(open(mh.D+'/rigs/standard/weights.default.json'))['weights']
VG=json.load(open(mh.D+'/mesh_metadata/basemesh_vertex_groups.json'))
def _pt(s):
    if s['strategy']=='CUBE': return P[[i for a,b in VG[s['cube_name']] for i in range(a,b+1)]].mean(0)
    if s['strategy']=='VERTEX': return P[s['vertex_index']]
    return P[s['vertex_indices']].mean(0)
HEAD={k:_pt(v['head']) for k,v in RIG.items()}; TAIL={k:_pt(v['tail']) for k,v in RIG.items()}
unit=lambda v:v/np.linalg.norm(v)
# hands about 6% smaller, so hand length is the usual ~73% of foot length
HANDK=.94
for _S in 'LR':
    _w=HEAD['wrist.'+_S].copy(); _bn=[k for k in RIG if k.endswith('.'+_S) and k.split('.')[0].rstrip('0123456789-') in('lowerarm','wrist','metacarpal','finger')]
    _id=sorted({i for k in _bn for i,x in W.get(k,[]) if x>.02}); P[_id]=_w+(P[_id]-_w)*HANDK
    for k in _bn: HEAD[k]=_w+(HEAD[k]-_w)*HANDK; TAIL[k]=_w+(TAIL[k]-_w)*HANDK
class Part:
    def __init__(s,bones,root,margin=0):
        s.bones=[b for b in RIG if b in bones]; s.ix={b:i for i,b in enumerate(s.bones)}; s.root=root
        s.par={b:(RIG[b]['parent'] if RIG[b]['parent'] in s.ix else None) for b in s.bones}
        w=np.zeros((len(P),len(s.bones)))
        for b in s.bones:
            for i,x in W.get(b,[]): w[i,s.ix[b]]=x
        body=np.zeros(len(P),bool)
        for a,b in VG['body']: body[a:b+1]=True
        tot=np.zeros(len(P))
        for b in W:
            for i,x in W[b]: tot[i]+=x
        keep=body&(w.sum(1)>.5*np.maximum(tot,1e-6))&(w.sum(1)>.3)
        s.vid=np.where(keep)[0]; m=-np.ones(len(P),int); m[s.vid]=np.arange(len(s.vid)); s.old=m
        s.F=[[m[i] for i in f] for f,g in zip(_F,_G) if g=='body' and all(m[i]>=0 for i in f)]
        s.V=P[s.vid].copy(); s.w=w[s.vid]/w[s.vid].sum(1,keepdims=True)
        s.order=[]; 
        def go(b):
            s.order.append(b); [go(c) for c in s.bones if s.par[c]==b]
        [go(b) for b in s.bones if s.par[b] is None]
    def pose(s,rot=None,M=None,V=None):
        """rot: bone -> 3x3 rotation about its head, in rest axes, applied inside its parent's motion. M: 4x4 applied to the lot"""
        rot=rot or {}; X={}
        for b in s.order:
            T=np.eye(4); 
            if b in rot: h=HEAD[b]; T[:3,:3]=rot[b]; T[:3,3]=h-rot[b]@h
            p=s.par[b]; X[b]=(X[p] if p else np.eye(4))@T
        A=np.stack([X[b] for b in s.bones]); 
        if M is not None: A=M@A
        s.A=A; Vh=np.c_[s.V if V is None else V,np.ones(len(s.V))]
        return np.einsum('vb,bij,vj->vi',s.w,A[:,:3,:],Vh)
    def pt(s,b,p): return s.A[s.ix[b]][:3,:3]@p+s.A[s.ix[b]][:3,3]
def side(names,S): return [f'{n}.{S}' for n in names]
FING=[f'finger{i}-{j}' for i in range(1,6) for j in (1,2,3)]
def hand(S): return Part(side(['lowerarm01','lowerarm02','wrist','metacarpal1','metacarpal2','metacarpal3','metacarpal4']+FING,S),'lowerarm01.'+S)
def leg(S='L'): return Part(side(['upperleg02','lowerleg01','lowerleg02','foot']+[f'toe{i}-{j}' for i in range(1,6) for j in (1,2,3) if not(i==1 and j==3)],S),'upperleg02.'+S)
def axes(S):
    """hinge axis of every finger joint, positive = curl; plus the palm normal (pointing out of the palm)"""
    kn=[HEAD[f'finger{i}-1.{S}'] for i in (2,3,4,5)]; wr=HEAD['wrist.'+S]; row=unit(kn[3]-kn[0]); fwd=unit(np.mean(kn,0)-wr); n=unit(np.cross(fwd,row))
    th=TAIL[f'finger1-3.{S}']; n=n if np.dot(th-np.mean(kn,0),n)>0 else -n
    ax={}
    for i in range(2,6):
        for j in (1,2,3): b=f'finger{i}-{j}.{S}'; d=unit(TAIL[b]-HEAD[b]); a=unit(np.cross(d,n)); ax[b]=a
    return ax,n,fwd,row
