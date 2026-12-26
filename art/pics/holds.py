"""python3 holds.py key,key   -> solves into grips2.pk and reports what each hand touches"""
import sys, pickle, numpy as np, grips as g, hold, rig as A
from scipy.spatial import cKDTree
W,mmw,S_=g.W,g.mmw,g.S_
SK=hold.Surf(W(g.foot.V),A.F0); TQ=hold.Surf(g.TH,[f for f in g.O.F if all((g.TH[i,2]>-.20)&(abs(g.TH[i,1])<.17) for i in f)])
z=lambda P,cl,w=2.5:(cKDTree(P),cl,w)
ACH,INN,OUT,KEEP=z(g.ZA,.0045),z(g.ZT,.0040),z(g.ZF,.0050),z(g.ZK,.0045)
_p=g.SKW; HB=z(_p[(A.UB=='calcaneus')&(A.S0.p[:,1]>-.030)],.0035,4.)          # the heel bone, which the midfoot hand must leave alone
full=lambda p=2,t=3,f=1.6,l=1.3,b=2.5:{'palm':p,'thenar':b,'hypo':b,'mcp':b,1:t,2:f,3:f,4:f,5:l}
SPEC={
 # still hand: hooked over the front of the shin just above the ankle bones, thumb on the inner shin, nothing behind on the tendon
 'shin':dict(S='L',at=W(mmw(-37,14,68)),fwd=(-.18,-1,-.08),n=(0,-.10,-1),pads=dict(full(1.5,2.0,1.8,1.5,0),mcp=3),near=[(2,S_(4,-38,46),1.2),(3,S_(5,-37,65),1.2),(4,S_(4,-36,84),1.2),(5,S_(0,-36,102),1.0),(1,S_(-32,-6,34),1.0)],elbow=(.34,.42,.28),obst=[(TQ,.001,1.5)],zones=[ACH,(INN[0],.0045,5.)],wrap=.7),
 # moving hand: heel bone sits in the palm, thumb on its inner wall, fingers on its outer wall, below the outer ankle bone
 'heel':dict(S='R',at=W(mmw(0,60,-58)),fwd=(.45,-.25,-.85),n=(.62,-.78,.05),pads={'palm':4,'mcp':3,1:3.5,2:2,3:2,4:2,5:2},near=[(1,S_(-26,15,-54),2.5),(2,S_(31,-8,-59),1.2),(3,S_(36,3,-49),1.2),(4,S_(35,14,-41),1.2),(5,S_(30,28,-38),1.2)],elbow=(-.27,.36,.03),ew=22.,zones=[(ACH[0],.006,6.),(INN[0],.0045,8.),(OUT[0],.005,5.)],starts=70,keep=6),
 # still hand: wraps the heel bone from the inner side, fingers under the heel, thumb behind it below where the tendon attaches
 'heelL':dict(S='L',at=W(mmw(-30,22,-26)),fwd=(-1,.15,-.25),n=(.1,-.25,-1),pads=full(3,1.4,1.6,1.3,2),near=[(1,S_(-4,58,-54),1.0),(2,S_(16,46,-62),.6),(3,S_(18,28,-68),.6),(4,S_(12,10,-70),.6),(5,S_(2,-6,-69),.6)],elbow=(.33,.32,.17),ew=18.,zones=[(ACH[0],.0045,5.),(INN[0],.0045,5.)]),
 # moving hand: wraps the midfoot just in front of that joint, palm under the outer edge, thumb on the sole, fingers over the top
 'mid':dict(S='R',at=W(mmw(38,-68,-40)),fwd=(.70,-.55,.05),n=(.25,.05,.95),pads=full(2,3,2,1.5,2),near=[(1,S_(2,-74,-62),1.6),(2,S_(8,-108,-27),1.),(3,S_(0,-92,-16),1.),(4,S_(0,-77,-5),1.),(5,S_(8,-62,1),1.)],elbow=(-.30,.40,-.02),zones=[ACH,INN,KEEP,HB]),
 # cuboid: thumb on the inner half of its underside, fingers cupping the top of the forefoot, clear of the ankle
 'cub':dict(S='R',at=W(mmw(42,-74,-44)),fwd=(.45,-.85,.05),n=(.30,.10,.95),pads=full(.8,6,1.8,1.4,0),near=[(1,S_(9,-45,-66),9.0),(2,S_(8,-122,-30),.9),(3,S_(0,-106,-22),.9),(4,S_(2,-90,-12),.9),(5,S_(12,-75,-7),.9)],elbow=(-.30,.42,.0),zones=[ACH,INN,KEEP,HB],wrap=.35),
}
def run(k):
    sp=dict(SPEC[k]); h=hold.Hand(sp.pop('S')); V=h.solve(SK,log=k,**sp); return k,(h.S,V,h.x)
if __name__=='__main__':
    from multiprocessing import Pool; import check
    ks=sys.argv[1].split(',')
    with Pool(2) as p: new=dict(p.map(run,ks,1))
    D=pickle.load(open('grips2.pk','rb')); D.update(new); pickle.dump(D,open('grips2.pk','wb'))
    for k in ks: check.report(k,D[k][0],D[k][1],g.foot,g.TS)
