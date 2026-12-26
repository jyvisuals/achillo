"""The whole-leg moves, each written from the app's own cue text. Units metres and degrees. t is 0..1, start of the rep to its far end, unless the move is a cycle."""
import os, numpy as np, math
from legs import *
Rx=lambda d:rot([1,0,0],d); LIE=np.array([[1,0,0],[0,0,1],[0,-1,0.]])      # on his back: head towards y+, front of the body up
UP2=lambda t:sm(t)
CALFS=dict(gasmed=1.,gaslat=1.,soleus=1.,plantaris=.8,tibpost=.35,perlong=.35,perbrev=.25,fhl=.4,fdl=.25)
CALF=('gasmed','gaslat','soleus')
def scaled(d,e): return {k:v*e for k,v in d.items()}
E={}
def move(k): return lambda f:(E.__setitem__(k,f()),f)[1]
def standing(xL,yL,FL,FR,h0=0.,dy=0.,M=np.eye(3),lean=0.): pass
def over(F,mid=0.,back=0.,drop=0.,M=np.eye(3)):
    """pelvis straight above the ankles, legs long"""
    a=ap(F,R.TCc[None])[0]; return a
REACH=np.linalg.norm(R.HPc-R.TCc); HX=abs(R.HPc[0]-R.MID)
def tall(aL,aR,shift=0.,back=.030,short=0.):
    """pelvis over two ankles with straight legs"""
    c=(aL+aR*[-1,1,1])/2; dx=abs(aL[0]-HX); z=c[2]+math.sqrt((REACH-short)**2-back**2-dx**2); return pelvis([c[0]+shift,c[1]-back,z])
ank=lambda F:ap(F,R.TCc[None])[0]
def bent(F,x,y,M,knee):
    """pelvis at (x,y) turned by M, just high enough that the left knee is bent by `knee` degrees"""
    a=np.linalg.norm(R.HPc-R.KNc); b=np.linalg.norm(R.TCc-R.KNc); v0,v1=u(R.HPc-R.KNc),u(R.KNc-R.TCc); s0=np.degrees(np.arctan2(v0[1],v0[2])-np.arctan2(v1[1],v1[2])); g=np.radians(knee+s0); D=math.sqrt(a*a+b*b+2*a*b*math.cos(g)); A_=ank(F); h=pelvis([x,y,0],M); H0=ap(h,R.HPc[None])[0]; z=A_[2]+math.sqrt(max(.01,D*D-(H0[0]-A_[0])**2-(H0[1]-A_[1])**2))-H0[2]; return pelvis([x,y,z],M)
# ---------------------------------------------------------------- strength
@move('standcalf')
def _():
    """Sneakers on, feet hip-width, heels straight up and straight down, even on both feet."""
    def pose(t): th=30*sm(t); FL=foot(.132,0,2,th,SHOD); FR=foot(.132,0,2,th,SHOD); return dict(P=tall(ank(FL),ank(FR)),FL=FL,FR=FR,toeL=th,toeR=th,sL=True,sR=True)
    return dict(n=15,pose=pose,shod=True,target=CALF,cam=(148,9,1.27,(.055,.015,.262)),eff=lambda t:scaled(CALFS,.12+.88*sm(t)),ten=lambda t:.10+.9*sm(t))
@move('stepheel')
def _():
    """Balls of both feet on the edge of a step, heels hanging off. Rise only until the feet are level, hold ten seconds."""
    H=.17
    def pose(t): th=-11*(1-sm(t)); FL=foot(.125,0,2,th,SHOD,H); FR=foot(.125,0,2,th,SHOD,H); return dict(P=tall(ank(FL),ank(FR)),FL=FL,FR=FR,toeL=th,toeR=th,sL=True,sR=True)
    return dict(n=11,pose=pose,shod=True,target=CALF,cam=(122,8,1.27,(.05,-.02,.385)),step=dict(x=(-.36,.36),y=(-.52,-.095),z=(0,H)),eff=lambda t:scaled(CALFS,.35+.55*sm(t)),ten=lambda t:.3+.6*sm(t))
@move('tiptoe')
def _():
    """On the toes, march in place, slow, fight for height."""
    def pose(t):
        a=2*math.pi*t; l=max(0,math.sin(a))**.8; r=max(0,-math.sin(a))**.8; th=28.; FL0=foot(.110,0,2,th,SHOD); FR0=foot(.110,0,2,th,SHOD); aL=ank(FL0); sh=-.030*math.sin(a); dx=(HX-sh if math.sin(a)>=0 else HX+sh)-aL[0]; P=pelvis([sh,aL[1]-.030,aL[2]+math.sqrt(REACH**2-.030**2-dx*dx)])
        up=lambda F,k:Tr(np.eye(3),[0,-.050*k,.125*k])@F@T4(Rx(16*k),R.TCc)
        return dict(P=P,FL=up(FL0,l),FR=up(FR0,r),toeL=th*(1-.6*l),toeR=th*(1-.6*r),sL=l<.02,sR=r<.02)
    return dict(n=20,cycle=True,pose=pose,shod=True,target=CALF,cam=(140,9,1.32,(.045,.0,.285)),eff=lambda t:scaled(CALFS,.95-.80*max(0,math.sin(2*math.pi*t))**.8),ten=lambda t:.95-.85*max(0,math.sin(2*math.pi*t))**.8)
@move('wcalf')
def _():
    """Seated, knee bent. Press up onto the ball of the foot, hold three seconds, lower slowly."""
    def pose(t): th=30*sm(t); FL=foot(.105,0,2,th,BARE); FR=foot(.125,.02,4,0,BARE); return dict(P=pelvis([0,.415,.515]),FL=FL,FR=FR,toeL=th,toeR=0,poleL=(0,-1,.55),poleR=(0,-1,.55))
    return dict(n=14,pose=pose,shod=False,target=('soleus',),cam=(118,8,1.30,(.07,.05,.255)),seat=dict(y=(.215,.70),z=.425),eff=lambda t:{**scaled(CALFS,.10+.55*sm(t)),'soleus':.12+.88*sm(t),'gasmed':.08+.30*sm(t),'gaslat':.08+.30*sm(t)},ten=lambda t:.1+.8*sm(t))
@move('wallcalf')
def _():
    """On the back, hips near the wall, both feet flat on it, knees soft. Push through the balls of both feet so the heels come off the wall."""
    W_=Tr(LIE,[0,0,.50])
    def pose(t): th=26*sm(t); FL=W_@foot(.115,0,2,th,BARE); FR=W_@foot(.115,0,2,th,BARE); return dict(P=pelvis([0,.475,.105],LIE),FL=FL,FR=FR,toeL=th,toeR=th,poleL=(0,.6,1),poleR=(0,.6,1))
    return dict(n=14,pose=pose,shod=False,target=CALF,cam=(98,6,1.36,(.05,.215,.43)),wall=dict(y=0.,x=(-.42,.42),z=(0,.80)),eff=lambda t:scaled(CALFS,.10+.80*sm(t)),ten=lambda t:.1+.8*sm(t))
# ---------------------------------------------------------------- stretch and balance
@move('kneewall')
def _():
    """Facing a wall, left foot forward, a few inches from it, heel flat. Knee eases towards the wall over the middle of the foot, hold, ease back."""
    FL=foot(.105,0,2,0,SHOD); FR=foot(.115,.60,10,26,SHOD)
    def pose(t): q=sm(t); return dict(P=pelvis([0,.245-.142*q,.905-.045*q],rot([1,0,0],4.)),FL=FL,FR=FR,toeR=26,poleL=(.02,-1,.1),poleR=(0,-1,0))
    wall_y=-.197-.012-.085
    return dict(n=13,pose=pose,shod=True,target=('soleus',),cam=(84,6,1.42,(.03,.03,.285)),wall=dict(y=wall_y,x=(-.40,.40),z=(0,.80)),eff=lambda t:dict(soleus=0.),stretch=lambda t:sm((t-.15)/.85),ten=lambda t:0.)
@move('balance')
def _():
    """Standing on the left, tall. Right foot reaches to points on a clock, taps, comes back to the middle."""
    FL=foot(.075,0,2,0,SHOD); C=np.array([.055,-.085]); RD=.37; pts=(0,90,180)     # 12, 3 and 6 o'clock seen from above: the ball of the right foot goes there
    hr=lambda a,r:(C[0]-r*math.sin(math.radians(a)),C[1]-r*math.cos(math.radians(a)))
    def pose(t):
        k=min(int(t*3),2); f=t*3-k; e=math.sin(math.pi*f)**2; x1,y1=hr(pts[k],RD); y1+=.185; x0,y0=-.085,.0; x,y=x0+(x1-x0)*e,y0+(y1-y0)*e; lift=.050*math.sin(math.pi*min(1,2*min(f,1-f)))**1.2 if 0<f<1 else 0; lift+=.010*(1-e); pitch={0:14,1:12,2:26}[k]*e
        FR=Tr(np.eye(3),[0,0,lift])@foot(-x,y,6,pitch,SHOD); return dict(P=bent(FL,.030-.008*(k==1)*e,-.010+.030*(k==0)*e-.030*(k==2)*e,rot([1,0,0],{0:-2,1:0,2:9}[k]*e),14+13*e),FL=FL,FR=FR,toeR=pitch,poleL=(-.16,-1,0),poleR=(-.05,-1,0),tap=(k,e))
    def props(m):
        import bpy; S=m.S; ob=[]
        for i in range(12):
            x,y=hr(i*30,RD); mt=S.mat(f'dot{i}','#8fa79b',.8); b=mt.node_tree.nodes['Principled BSDF']; big=i in(0,3,6); bpy.ops.mesh.primitive_cylinder_add(radius=.040 if big else .010,depth=.003,location=(x,y,.0015),vertices=48); bpy.context.object.data.materials.append(mt); ob.append((i,b))
        def f(p,XL,XR,t):
            for i,b in ob: q=p['tap'][1]**2 if i==p['tap'][0]*3 else 0; b.inputs['Base Color'].default_value=(*[A_+(B_-A_)*q for A_,B_ in zip(S.lin('#8fa79b'),S.lin('#ee8a1e'))],1)
        return [f]
    def eff(t): k=min(int(t*3),2); f=t*3-k; e=math.sin(math.pi*f)**2; return dict(perlong=.35+.45*e*(k!=2),perbrev=.35+.40*e*(k!=2),tibpost=.35+.45*e*(k!=0),soleus=.30+.45*e,tibant=.25+.35*e*(k==2),gasmed=.20+.2*e,gaslat=.20+.2*e,fhl=.35+.3*e,fdl=.3+.3*e)
    return dict(n=24,cycle=True,pose=pose,shod=True,target=('perlong','perbrev','tibpost','soleus'),cam=(33,27,1.96,(-.02,-.075,.205)),props=props,eff=eff,ten=lambda t:.3)
@move('stepdown')
def _():
    """On a step on the left foot, right foot off the side. Sit back into the hip and lower until the right heel taps, knee over the second toe, press back up."""
    H=.155; FL=foot(.075,0,3,0,SHOD,H)
    def pose(t):
        q=sm(t); drop=.0+.160*q; FR=Tr(np.eye(3),[0,0,H+.03-(H+.03)*q+.0])@foot(.175,-.03-.055*q,8,0,SHOD)@T4(Rx(-10*q),np.array([0,.055,-SHOD])); return dict(P=bent(FL,.040,.0+.150*q,rot([1,0,0],27*q),14+56*q),FL=FL,FR=FR,poleL=(-.185*q+.02,-1,.0),poleR=(-.05,-1,0))
    return dict(n=13,pose=pose,shod=True,thigh=True,barethigh=True,target=('vaslat','vasmed','recfem','vasint','glumed','glumax'),cam=eval(os.environ.get('CM2','(16,10,2.45,(-.030,.05,.492))')),step=dict(x=(-.012,.46),y=(-.30,.22),z=(0,H)),eff=lambda t:(lambda e:dict(vaslat=e,vasmed=e,recfem=.8*e,vasint=e,glumax=.8*e,glumed=.35+.55*sm(t),soleus=.25+.4*sm(t),gasmed=.2,gaslat=.2,tibpost=.3,perlong=.3))(.18+.82*sm(t)),ten=lambda t:.2+.4*sm(t),lk=2.4)
# ---------------------------------------------------------------- floor and wall work, barefoot
def sat(F,z,tilt=-8,x=0.):
    """sitting tall with the left leg out dead straight: slide back until the leg is exactly long enough"""
    A_=ank(F); H0=ap(pelvis([x,0,z],rot([1,0,0],tilt)),R.HPc[None])[0]; return pelvis([x,A_[1]+math.sqrt(REACH**2-(H0[0]-A_[0])**2-(H0[2]-A_[2])**2)-H0[1],z],rot([1,0,0],tilt))
SIT=lambda y,z=.105,tilt=-8:pelvis([0,y,z],rot([1,0,0],tilt))
@move('pfwall')
def _():
    """Sitting tall, left leg out straight, a ball between the ball of the foot and the wall, foot pointed. Ease in, hold, ease off."""
    Rb=.085; W_=Tr(LIE,[0,0,.0]); zc=.083
    def pose(t): q=sm(t); pf=33+4*q; FL=Tr(LIE,[.115,0,zc])@T4(rot(R.TCa,A.PF*pf),R.TCc); FR=foot(.125,.30,4,0,BARE); return dict(P=sat(FL,.141),FL=FL,FR=FR,sL=LIE,poleL=(0,.0,1),poleR=(0,-.4,1),q=q,F=FL)
    def props(m):
        import bpy; S=m.S; mt=S.mat('ball','#6fa595',.5); bpy.ops.mesh.primitive_uv_sphere_add(radius=Rb,segments=64,ring_count=32); o=bpy.context.object; [setattr(p_,'use_smooth',True) for p_ in o.data.polygons]; o.data.materials.append(mt); P1=ap(pose(1)['FL'],np.array([[.004,-.140,R.SOLEZ]]))[0]
        def f(p,XL,XR,t): b=ap(p['F'],np.array([[.004,-.138,R.SOLEZ]]))[0]; g=b[1]-WALL; o.location=(b[0],WALL+g/2,b[2]-.004); s_=g/(2*Rb); o.scale=(1/np.sqrt(s_),s_,1/np.sqrt(s_))
        return [f]
    b0=ap(pose(0)['FL'],np.array([[.004,-.138,R.SOLEZ]]))[0]; WALL=b0[1]-2*Rb*.985
    return dict(n=9,pose=pose,shod=False,target=CALF,cam=(112,10,1.40,(.07,.085,.150)),wall=dict(y=WALL,x=(-.40,.40),z=(0,.62)),props=props,eff=lambda t:scaled(CALFS,.06+.80*sm(t)),ten=lambda t:.1+.8*sm(t))

@move('invwall')
def _():
    """Sitting tall beside a wall, left leg straight, other knee bent. A ball between the inside edge of the left foot and the wall. Ease the inside of the foot into it, hold, ease off."""
    Rb=.056; zc=.083; HW=float(os.environ.get('HW','.215')); CM=eval(os.environ.get('CM','(-112,49,1.02,(.035,.030,.105))'))
    def pose(t): q=sm(t); FL=Tr(LIE@rot([0,0,1],0),[.075,0,zc])@T4(rot(R.TCa,A.PF*24),R.TCc)@T4(rot(R.STa,A.INV*(1.5+7*q)),R.STc); FR=foot(.110,.40,2,0,BARE); return dict(P=sat(FL,.141),FL=FL,FR=FR,sL=LIE,poleL=(0,.0,1),poleR=(.0,-.3,1),F=FL,q=q)
    pt=lambda F:ap(F,np.array([[-.040,-.118,-.050]]))[0]; b0=pt(pose(0)['FL']); WALL=b0[0]-2*Rb*.985
    def props(m):
        import bpy; S=m.S; mt=S.mat('ball','#6fa595',.5); bpy.ops.mesh.primitive_uv_sphere_add(radius=Rb,segments=64,ring_count=32); o=bpy.context.object; [setattr(p_,'use_smooth',True) for p_ in o.data.polygons]; o.data.materials.append(mt); m.box('swall',(WALL-.03,WALL),(-.42,.075),(0,HW),m.grey,.004)
        def f(p,XL,XR,t): b=pt(p['F']); g=b[0]-WALL; o.location=(WALL+g/2,b[1],b[2]); s_=g/(2*Rb); o.scale=(s_,1/np.sqrt(s_),1/np.sqrt(s_))
        return [f]
    return dict(n=9,pose=pose,shod=False,target=('tibpost',),keep=('achilles','tibpost','tibant','fhl','fdl'),cords=('tibpost',),cam=CM,props=props,cord=('tibpost',lambda t:.25+.7*sm(t)),eff=lambda t:dict(tibpost=.10+.90*sm(t),fhl=.1+.35*sm(t),fdl=.1+.35*sm(t),tibant=.05+.30*sm(t),soleus=.1+.2*sm(t),gasmed=.05,gaslat=.05),ten=lambda t:.1)
@move('tib')
def _():
    """Sitting, legs out, a roller under the knees, a light dumbbell held between the feet. Pull the toes up towards you, lower slowly."""
    zc=.110
    def pose(t): q=sm(t); pf=34*(1-q)+9.5*q; f=lambda:Tr(LIE@rot([0,0,1],0),[.066,0,zc])@T4(rot(R.TCa,A.PF*pf),R.TCc); return dict(P=SIT(.862,.112),FL=f(),FR=f(),poleL=(0,.0,1),poleR=(0,.0,1))
    def props(m):
        import bpy; S=m.S; dk=S.mat('iron','#4d5a55',.45); hn=S.mat('hand','#aab5ae',.35)
        def cyl(r,h,x,mt): bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=h,location=(0,0,x),vertices=64 if r<.03 else 6); o=bpy.context.object; o.data.materials.append(mt); b=o.modifiers.new('b','BEVEL'); b.width=.004; b.segments=3; return o
        parts=[cyl(.0145,.125,0,hn),cyl(.043,.040,.080,dk),cyl(.043,.040,-.080,dk)]; e=bpy.data.objects.new('db',None); bpy.context.collection.objects.link(e); [setattr(o,'parent',e) for o in parts]
        bpy.ops.mesh.primitive_cylinder_add(radius=.062,depth=.44,location=(0,.40,.062),rotation=(0,math.pi/2,0),vertices=96); r=bpy.context.object; r.data.materials.append(S.mat('foam','#8fa79b',.9)); [setattr(p_,'use_smooth',len(p_.vertices)==4) for p_ in r.data.polygons]; bv=r.modifiers.new('b','BEVEL'); bv.width=.006; bv.segments=3
        from mathutils import Matrix
        def f(p,XL,XR,t): F=XL['fore']; c=ap(F,np.array([[-.040,-.105,-.030]]))[0]; M=np.eye(4); M[:3,:3]=F[:3,:3]; ax=M[:3,2].copy(); ax[0]=0; ax=u(ax); M[:3,2]=ax; M[:3,0]=[1,0,0]; M[:3,1]=np.cross(ax,[1,0,0]); M[:3,3]=[0,c[1],c[2]]; e.matrix_world=Matrix(M.tolist())
        return [f]
    return dict(n=13,pose=pose,shod=True,target=('tibant',),keep=('achilles','tibant','ehl','edl'),cam=(58,24,1.62,(.03,.135,.13)),props=props,eff=lambda t:dict(tibant=.12+.88*sm(t),ehl=.08+.55*sm(t),edl=.08+.55*sm(t),pertert=.05+.4*sm(t)),ten=lambda t:0.)
@move('pump')
def _():
    """On the back, left leg up, knee straight, strap behind the lower calf. Point the foot slowly, bring it back to flat, never past."""
    LG=rot([1,0,0],192); hz=.10
    def pose(t): q=sm(t); pf=2+36*q; A0=np.array([0,0,0.]); a=np.array([.105,0,hz])+LG@((R.TCc-R.HPc))*1.0; F=Tr(LG,a-LG@R.TCc)@T4(rot(R.TCa,A.PF*pf),R.TCc); FR=Tr(LIE,[0,0,.0])@foot(.125,-.0,0,0,BARE); FR=foot(.125,-.42,4,0,BARE); return dict(P=pelvis([0,.0,hz],LIE),FL=F,FR=FR,sL=LG,poleL=(0,1,.2),poleR=(0,-.2,1),lg=LG,a=a)
    p0=pose(0); AN_=p0['a']
    def props(m):
        import bpy; S=m.S; V=L.VL; zc=.135; k=np.abs(V[:,2]-zc)<.02; c=np.array([V[k][:,0].mean(),V[k][:,1].mean()]); th=np.linspace(-.05*math.pi,1.05*math.pi,40); r=np.array([ (lambda d:max((V[k][:,:2]-c)@np.array([math.cos(d),math.sin(d)])))(d) for d in th])+.0022; pts=[np.array([c[0]+r[i]*math.cos(d),c[1]+r[i]*math.sin(d),zc]) for i,d in enumerate(th)]; P=[ap(XL0['shank'],q[None])[0] for q in pts] if (XL0:=G_solve(p0)[0]) else 0
        end=np.array([0,.75,-.42]); e0,e1=P[0],P[-1]; P=[e0+end*t_*1.0 for t_ in np.linspace(1,.02,16)]+P+[e1+end*t_ for t_ in np.linspace(.02,1,16)]; P=np.array(P); w=.019; ax=XL0['shank'][:3,2]; T_=np.gradient(P,axis=0); T_/=np.linalg.norm(T_,axis=1,keepdims=True); n=np.cross(T_,ax); n/=np.linalg.norm(n,axis=1,keepdims=True); b=np.cross(n,T_); Vv=[];F_=[]
        for p_,b_,n_ in zip(P,b,n): Vv+=[p_-b_*w,p_+b_*w]
        F_=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(P)-1)]; o=S.mesh('strap',np.array(Vv),F_,m.K2.cloth('strapc','#2f7a69'),0); q=o.modifiers.new('t','SOLIDIFY'); q.thickness=.0026; q.offset=0; return []
    tg=tuple(AN_+np.array([0,.02,-.135])); return dict(n=13,pose=pose,shod=False,target=('gasmed','gaslat','soleus','tibant'),keep=('achilles','tibant','fhl','perlong','perbrev'),cam=(100,4,1.36,tg),props=props,floor=False,eff=lambda t:(lambda q:dict(gasmed=.08+.75*q,gaslat=.08+.75*q,soleus=.08+.75*q,fhl=.05+.3*q,tibpost=.05+.3*q,tibant=.60*(1-q)**2,ehl=.4*(1-q)**2,edl=.4*(1-q)**2))(sm(t)),ten=lambda t:.1+.6*sm(t))
@move('dance')
def _():
    """Seated, foot flat on the floor. Roll slowly round it: heel lifts, outside edge, toes lift, inside edge."""
    def pose(t):
        a=2*math.pi*t; pit=(13*max(0,math.cos(a))**1.2-9*max(0,-math.cos(a))**1.2); ro=(12*max(0,math.sin(a))**1.2-9*max(0,-math.sin(a))**1.2); F=Tr(rot([0,0,1],4),[.105,0,BARE])@T4(rot([1,0,0],pit)@rot([0,1,0],ro),np.array([.004,-.06,-BARE])); toe=max(0,pit)*.9; X=R.frames(toe=toe); V=np.einsum('vg,gij,vj->vi',R.SK.W[SOLE_],np.stack([F@np.linalg.inv(X['heel'])@X[g] for g in R.GN])[:,:3,:],np.c_[L.VL[SOLE_],np.ones(len(SOLE_))]); F=Tr(np.eye(3),[0,0,-V[:,2].min()-.0015])@F
        return dict(P=pelvis([0,.430,.515]),FL=F,FR=foot(.140,.05,8,0,BARE),toeL=toe,poleL=(.10*math.sin(a),-1,.55),poleR=(0,-1,.55))
    return dict(n=24,cycle=True,pose=pose,shod=False,target=('tibant','tibpost','perlong','perbrev','soleus'),keep=('achilles','tibant','tibpost','perlong','perbrev'),cam=(42,17,1.22,(.06,-.035,.190)),seat=dict(y=(.215,.70),z=.425),eff=lambda t:(lambda c,s:dict(soleus=.1+.7*max(0,c),gasmed=.1+.35*max(0,c),gaslat=.1+.35*max(0,c),tibant=.1+.75*max(0,-c)+.25*max(0,s),ehl=.1+.4*max(0,-c),edl=.1+.5*max(0,-c),tibpost=.1+.75*max(0,s),perlong=.1+.75*max(0,-s),perbrev=.1+.75*max(0,-s)))(math.cos(2*math.pi*t),math.sin(2*math.pi*t)),ten=lambda t:.1+.5*max(0,math.cos(2*math.pi*t)))
SOLE_=np.where(L.VL[:,2]<-.045)[0]
def G_solve(p): return solve(p['P'],p['FL'],p['FR'],p.get('poleL',(0,-1,0)),p.get('poleR',(0,-1,0)),p.get('toeL',0),p.get('toeR',0),p.get('twL',0),sL=p.get('sL'),sR=p.get('sR'))

# which moments get drawn; the ones between are made from these (tween.py)
lin_=lambda n:[i/(n-1) for i in range(n)]; cyc_=lambda n:[i/n for i in range(n)]
for k_,v_ in dict(standcalf=lin_(8),stepheel=lin_(5),wcalf=lin_(8),wallcalf=lin_(7),kneewall=lin_(10),stepdown=lin_(9),pfwall=lin_(4),invwall=lin_(4),tib=lin_(7),pump=lin_(10),tiptoe=cyc_(24),dance=cyc_(20),balance=[0.]+[(k+math.asin(math.sqrt(e/10))/math.pi)/3 for k in range(3) for e in range(1,11)]).items(): E[k_]['keys']=v_
for k_ in ('tiptoe','dance','balance'): E[k_]['whole']=True      # big movements: every frame is drawn
