"""Form check in numbers: floor contact, joint angles, knee over the second toe, limits from the app's cues"""
import sys; sys.path.insert(0,'/home/claude/foot')
import numpy as np, moves2 as M, legs as G, legrig as R, legfit as L
SH=G.shoe_parts()['sole'][0]; V=lambda X:R.lbs(L.VL,R.SK.W,X)
for k,ex in M.E.items():
    r=[]
    for t in ex['keys']:
        p=ex['pose'](t); XL,XR=M.G_solve(p); i=XL['info']; sole=SH(XL) if ex['shod'] else V(XL); soleR=(SH(XR) if ex['shod'] else V(XR)); toe2=R.ap(XL['fore'],R.MTP[2][None])[0]; r.append([t,i['pf'],i['st'],i['knee'],sole[:,2].min()*1e3,soleR[:,2].min()*1e3,i['K'][0]*1e3,toe2[0]*1e3,np.linalg.norm(R.ap(XL['heel'],R.TCc[None])[0]-i['A'])*1e3,i['K'][1]*1e3,toe2[1]*1e3])
    r=np.array(r); j=[0,len(r)//2,-1]
    print(f'{k:10s} foot pointed {r[:,1].min():5.1f}..{r[:,1].max():5.1f}  knee bend {r[:,3].min():4.0f}..{r[:,3].max():4.0f}  lowest point L {r[:,4].min():6.1f}..{r[:,4].max():6.1f} R {r[:,5].min():6.1f}..{r[:,5].max():6.1f} mm  joint gap {r[:,8].max():.1f} mm  knee x-2nd toe x at end {r[-1,6]-r[-1,7]:5.0f} mm, knee ahead of toe joint {-(r[-1,9]-r[-1,10]):5.0f} mm')
