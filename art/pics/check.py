"""Where does a hand actually land?  python3 check.py  -> report for every saved grip"""
import numpy as np, pickle, sys, grasp as G, rig as A
def report(name,S,H,foot=None,thigh=None,say=True):
    """H: hand vertices, world. foot: rig.Posed (default: neutral)"""
    foot=foot or A.Posed(); import hold; h=hold.Hand(S); q=A.toR(H); d,i=foot.S.t.query(q); sd=foot.S.sd(q); arm=np.char.startswith(h.dom.astype(str),'lowerarm'); on=(sd<.0025)&~arm; r={}
    print(f'== {name}: {"left" if S=="L" else "right"} hand, touching with {on.sum()} points, deepest {sd[~arm].min()*1000:.1f} mm')
    lab,cnt=np.unique(A.UB[i[on]],return_counts=True); print('   over: '+', '.join(f'{l} {100*c/on.sum():.0f}%' for c,l in sorted(zip(cnt,lab),reverse=True)[:7]))
    for k,nm in ((1,'thumb'),(2,'index'),(3,'middle'),(4,'ring'),(5,'little'),('palm','palm'),('thenar','thenar'),('hypo','hypo'),('mcp','knuckl')):
        p=h.pads[k]; j=i[p]; c=A.S0.p[j].mean(0)*1e3; l,n=np.unique(A.UB[j],return_counts=True); print(f'   {nm:6s} gap {np.sort(sd[p])[:max(3,len(p)//2)].mean()*1e3:4.1f} mm  on {l[n.argmax()]:10s} {A.pct(c[1]/1e3):3.0f}% along  (x {c[0]:4.0f} y {c[1]:4.0f} z {c[2]:4.0f})  bone {A.UBd[j].mean()*1e3:3.0f} mm deep')
    a=A.UA[i[on]]; r=A.S0.p[i[on]]; zt=(r[:,1]>-.030)&(r[:,2]>-.034)&(r[:,0]<0); t=np.where(zt,A.UT[i[on]],.099); print(f'   Achilles: closest skin pressed is {a.min()*1e3:.0f} mm from it, {100*(a<.007).mean():.0f}% of the contact is on it.  Inner-ankle tendons: {t.min()*1e3:.0f} mm, {100*(t<.007).mean():.0f}%')
    z=A.S0.p[i[on]][:,2]; print(f'   contact runs {A.pct(A.S0.p[i[on]][:,1]).min():.0f}–{A.pct(A.S0.p[i[on]][:,1]).max():.0f}% along, height {z.min()*1e3:.0f} to {z.max()*1e3:.0f} mm from ankle')
    if thigh is not None: dt=thigh.sd(H[~arm]); print(f'   thigh: {"clear by" if dt.min()>0 else "SINKS"} {abs(dt.min())*1e3:.0f} mm')
    return on,i
if __name__=='__main__':
    D=pickle.load(open('grips.pk','rb'))
    for k in D: report(k,D[k][0],D[k][1])
