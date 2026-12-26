"""Everything under the skin of the left leg, in the rest frame: bones, muscles, tendons. Built once -> anat.pk
Shapes: BodyParts3D, (c) The Database Center for Life Science, CC BY 4.0 (thinned and fitted to the model)."""
import numpy as np, pickle, os, sys, legfit as L, fast_simplification as fs
from scipy.spatial import cKDTree
BONE=dict(hip=16587,femur=24475,patella=24487,tibia=24478,fibula=24481,talus=24483,calcaneus=24498,navicular=24501,cuboid=24529,cun1=24522,cun2=24524,cun3=24526,mt1=24508,mt2=24510,mt3=24512,mt4=24514,mt5=24516,sesamoid=45098,
 pp1=43254,dp1=32651,pp2=32635,pp3=32637,pp4=32639,pp5=32641,mp2=32643,mp3=32645,mp4=32647,mp5=230988,dp2=32653,dp3=32655,dp4=32657,dp5=32659)
# name: (id, level where the muscle turns to tendon, m above the ankle; None = by thickness alone)
SOFT=dict(achilles=(264844,9),soleus=(22559,.095),gasmed=(45958,.19),gaslat=(45961,.205),plantaris=(22561,.36),tibpost=(65019,.075),fhl=(65015,.030),fdl=(65017,.070),perlong=(22553,.150),perbrev=(22555,.045),pertert=(22551,.045),tibant=(22545,.130),ehl=(22547,.075),edl=(22549,.080),popliteus=(22592,None),
 abdhal=(37460,None),fdb=(37462,None),abddm=(37464,None),quadpl=(37466,None),fdmb=(37472,None),lum1=(37718,None),lum2=(37720,None),lum3=(37486,None),lum4=(37484,None),pint1=(37746,None),pint2=(37744,None),pint3=(37742,None),dint=(74141,None),fhbm=(45972,None),fhbl=(45974,None),addho=(46019,None),addht=(46021,None),edb=(51143,None),ehb=(51145,None),longpl=(44250,9),iom=(35193,9),
 recfem=(38929,None),vaslat=(38931,None),vasmed=(38933,None),vasint=(38935,None),sartor=(22355,None),gracil=(43884,None),semiten=(22359,None),semimem=(22449,None),bicfl=(45889,None),bicfs=(45892,None),addlong=(22457,None),addbrev=(22454,None),addmag=(22460,None),addmin=(43887,None),pectin=(22451,None),tfl=(22426,None),itb=(58777,9),glumax=(22329,None),glumed=(22331,None),glumin=(22333,None),pirif=(22341,None))
def weld(t): u,i=np.unique(t.reshape(-1,3).round(6),axis=0,return_inverse=True); f=i.reshape(-1,3); return u,f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]
def normals(v,f): n=np.zeros_like(v); c=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); [np.add.at(n,f[:,k],c) for k in range(3)]; return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-15)
def smooth(x,f,it): 
    e=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0); dg=np.bincount(e.ravel(),minlength=len(x)).astype(float); x=x.astype(float).copy(); y=x if x.ndim==2 else x[:,None]
    for _ in range(it): a=np.zeros_like(y); np.add.at(a,e[:,0],y[e[:,1]]); np.add.at(a,e[:,1],y[e[:,0]]); y=.4*y+.6*a/np.maximum(dg,1)[:,None]
    return y if x.ndim==2 else y[:,0]
def build():
    out={}
    for k,(i,n) in {**{k:(i,9000) for k,i in BONE.items()},**{k:(i,11000) for k,(i,_) in SOFT.items()}}.items():
        v,f=weld(L.stl(i)); 
        if len(f)>n: v,f=fs.simplify(v.astype('f'),f.astype(np.int32),target_reduction=1-n/len(f)); v,f=np.asarray(v,float),np.asarray(f)
        q=L.leg(v); nn=normals(q,f)
        if ((q-q.mean(0))*nn).sum()<0: f=f[:,::-1]; nn=-nn
        d=dict(v=q,f=f)
        if k in SOFT:
            T=cKDTree(q); dd,ii=T.query(q,k=min(80,len(q)),distance_upper_bound=.011); ii=np.minimum(ii,len(q)-1); opp=np.einsum('ij,ikj->ik',nn,nn[ii])<-.35; dd=np.where(opp,dd,9); th=dd.min(1); thin=1-L.sm((th-(.0014 if SOFT[k][1] is None and q[:,2].max()<.02 else .0035))/(.0016 if SOFT[k][1] is None and q[:,2].max()<.02 else .0035)); lv=SOFT[k][1]
            pr=np.ones(len(q)) if lv==9 else np.zeros(len(q)) if lv is None else 1-L.sm((q[:,2]-lv)/.045)
            tn=np.maximum(pr,smooth(thin,f,10)*(.75 if lv is None else .55)); d['ten']=np.clip(smooth(tn,f,6),0,1)
            c=q.mean(0); U,s,Vt=np.linalg.svd(q-c,full_matrices=False); d['fib']=(q-c)@Vt.T[:,[1,2,0]]; d['ax']=Vt[0]*np.sign(Vt[0][2] or 1)
        out[k]=d
    pickle.dump(out,open('/home/claude/foot/anat.pk','wb')); return out
if __name__=='__main__':
    o=build(); print(len(o),'parts',sum(len(d['f']) for d in o.values()),'faces'); B0=pickle.load(open('bones.pk','rb'))
    for k in ('calcaneus','cuboid','talus','mt1'): d,_=cKDTree(B0[k][0]).query(o[k]['v']); print(k,'matches the checked bones within %.2f mm'%(d.max()*1e3))
    S=L.Sk
    for k,d in o.items():
        if k in SOFT and k not in('glumax','glumed','glumin','pirif','itb','tfl'): sd=S.sd(d['v']); print('%-9s z %4.0f..%4.0f  outside the skin %4.1f%%  furthest %.1f mm'%(k,d['v'][:,2].min()*1e3,d['v'][:,2].max()*1e3,100*(sd>0).mean(),sd.max()*1e3))
