"""The hands-on foot loops with the skin faded away. python3 inside.py <heel|midfoot|cuboid> "a:b,..." RES SMP M|B    -> $OUT/<kind>-M/NN.png
M: skin gone, muscles and tendons show.  B: down to the bones, with the tendons that matter."""
import sys, os, numpy as np, body as B, sit, rig as A, grips as g, anim2 as N, legrig as R, tissue as T, holds
W=g.W; kind=sys.argv[1]; us=[tuple(map(float,x.split(':'))) for x in sys.argv[2].split(',')]; RES,SMP,MODE=int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]; IDX=list(map(int,sys.argv[6].split(','))) if len(sys.argv)>6 else list(range(len(us)))
TGT=dict(heel=('calcaneus',),midfoot=('navicular','cuboid','cun1','cun2','cun3'),cuboid=('cuboid',),pfpa=('calcaneus',))[kind]; HOLD=dict(heel=('tibia','fibula','talus'),midfoot=('calcaneus',),cuboid=('tibia','fibula'),pfpa=('tibia','fibula'))[kind]
KEEP=dict(heel=('achilles','tibpost','fhl','fdl','perlong','perbrev'),midfoot=('achilles','tibpost','perlong','perbrev','tibant'),cuboid=('achilles','perlong','perbrev','tibpost'),pfpa=('achilles','tibpost','fhl','fdl','perlong','perbrev','tibant'))[kind]
LOW=('achilles','soleus','gasmed','gaslat','plantaris','tibpost','fhl','fdl','perlong','perbrev','pertert','tibant','ehl','edl','abdhal','fdb','abddm','quadpl','fdmb','lum1','lum2','lum3','lum4','pint1','pint2','pint3','dint','fhbm','fhbl','addho','addht','edb','ehb','longpl')
CUT=.198
def X_(a,b=0.):
    X=N.frames(kind,a,b); X=dict(shank=X['shin'],talus=X['talus'],heel=X['heel'],fore=X['fore'],thigh=np.eye(4),pelvis=np.eye(4),pat=np.eye(4)); [X.__setitem__(f't{i}',X['fore']) for i in range(1,6)]; return X
def lift(X,a): return X['fore']@A.T4(np.eye(3),(0,0,0),(0,0,.0016*a))
if __name__=='__main__':
    import bpy, scene as S, skinlook as K2
    S.reset(RES,SMP); c_=bpy.context.scene.cycles; c_.transparent_max_bounces=16; c_.max_bounces=3; c_.diffuse_bounces=2; c_.glossy_bounces=1; c_.use_adaptive_sampling=False; bpy.context.scene.render.use_persistent_data=True; k=N.K[kind]; N.pose(kind,0); V,Hh,Hw,sp=N.pose(kind,0); sL,sR=N.D[k['hold']][0],N.D[k['work']][0]; X=X_(0)
    noshadow=lambda o:(setattr(o,'visible_shadow',False),o)[1]
    of=noshadow(S.mesh('f',V,A.F0,T.glass('sk','#e2c0a4',.07,.55,2.0))); K2.trim(of,A.V0[:,2]>.195)
    kn=W(B.HEAD['lowerleg01.L']-B.HEAD['foot.L']); PV,PF_=K2.pantleg(W(A.V0),A.F0,np.zeros(3),kn,np.array([.30,.40,-.05])); S.mesh('p',PV,PF_,K2.cloth('cl2','#566159'),0); S.mesh('t',g.TH,g.O.F,K2.cloth('cl','#566159'))
    oh=noshadow(S.mesh('h',Hh,N.FA[sL],T.glass('hL','#dcb193',.34,.80,1.6))); ow=noshadow(S.mesh('w',Hw,N.FA[sR],T.glass('hR','#dcb193',.34,.80,1.6)))
    sc,wc='#a9c2b6','#2f7a69'; sp_=holds.SPEC[k['hold']]; hh=N.HP[sL]; hh.frame_(sp_['at'],sp_['fwd'],sp_['n']); hh.fk(N.D[k['hold']][2]); P,Fq,_=K2.sleeve(Hh,N.FA[sL],hh.pt('lowerarm01.'+sL,B.HEAD['lowerarm01.'+sL]),hh.pt('wrist.'+sL,hh.wr),3); S.mesh('s1',P,Fq,K2.cloth('s1',sc),0); el=lambda Q,E,Wr:((Q-E)@(Wr-E))/((Wr-E)@(Wr-E)); K2.trim(oh,el(Hh,hh.pt('lowerarm01.'+sL,B.HEAD['lowerarm01.'+sL]),hh.pt('wrist.'+sL,hh.wr))<.86)
    N.pose(kind,0); Hb,Eb,Wb=N.pose.arm; PW,FW_,_=K2.sleeve(Hb,N.FA[sR],Eb,Wb,5); os_=S.mesh('s2',PW,FW_,K2.cloth('s2',wc),0); K2.trim(ow,el(Hb,Eb,Wb)<.86)
    mb=T.bone('bone'); ma=T.bone('amber',T.AMB,.10); ms=T.bone('still',T.STILL); mt=T.soft('soft',only=MODE=='B'); objs=[]
    def cut(v,f): return f[(v[f][:,:,2]<CUT).all(1)]
    for b in R.BONES:
        d=R.AN[b]
        if b in('hip','femur','patella'): continue
        o=T.tri(b,W(R.bone(b,X)),cut(d['v'],d['f']),ma if b in TGT else ms if b in HOLD else mb); T.attr(o,'rest',d['v'],'FLOAT_VECTOR'); objs.append((o,'b',b))
    for m in (LOW if MODE=='M' else KEEP):
        d=R.AN[m]; f=cut(d['v'],d['f']); 
        o=T.tri(m,W(R.soft(m,X)),f,mt); T.attr(o,'ten',d['ten']); T.attr(o,'fib',d['fib'],'FLOAT_VECTOR'); T.attr(o,'end',np.zeros(len(d['v']))); objs.append((o,'s',m))
    az,el_,d,t,sh=N.CAM[kind]; tg=W(np.array(t)); c=S.cam(tg,az,el_,d); c.data.shift_x,c.data.shift_y=sh; S.lights(tg,.75); out=os.environ.get('OUT','/tmp/in'); os.makedirs(f'{out}/{kind}-{MODE}',exist_ok=True)
    import time
    for i,(a,b) in enumerate(us):
        t0=time.time(); V,_,Hw,sp=N.pose(kind,a,b); S.upd(of,V); S.upd(ow,Hw); S.upd(os_,N.pose.fx(PW)); X=X_(a,b)
        for o,q,n in objs: S.upd(o,W(R.ap(lift(X,a),R.AN[n]['v']) if (kind=='cuboid' and n=='cuboid') else R.bone(n,X) if q=='b' else R.soft(n,X)))
        if kind=='cuboid': ma.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.02+.45*a
        t1=time.time(); T.shot(f'{out}/{kind}-{MODE}/{IDX[i]:02d}.png'); print('FR',i,'pose %.1f render %.1f'%(t1-t0,time.time()-t1),flush=True)
