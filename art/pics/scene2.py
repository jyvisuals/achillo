"""Builds a move in Blender and draws it. python3 scene2.py <move> RES SPP LAYERS [t,t,..]   layers: S skin, M muscles, B bones; P quick preview"""
import sys, os, time, math, numpy as np, bpy, scene as S, skinlook as K2, tissue as T, moves2 as M, legs as G, legrig as R, legfit as L, rig as A
from legs import ap, Mx, sm
key,RES,SPP,LAY=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; ex=M.E[key]; n=ex['n']; ts=[float(x) for x in sys.argv[5].split(',')] if len(sys.argv)>5 else ex['keys']; OUT=os.environ.get('OUT','/tmp/lg'); quick='P' in LAY
S.reset(RES,SPP); sc=bpy.context.scene; sc.render.resolution_y=int(round(RES*360/390/2))*2; c=sc.cycles; c.transparent_max_bounces=14; c.max_bounces=4 if not quick else 2; c.use_adaptive_sampling=False; sc.render.use_persistent_data=True; col=bpy.context.collection
if os.environ.get('THREADS'): sc.render.threads_mode='FIXED'; sc.render.threads=int(os.environ['THREADS'])
def box(nm,x,y,z,m,bev=.008):
    bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; o.name=nm; o.scale=(x[1]-x[0],y[1]-y[0],z[1]-z[0]); o.location=((x[0]+x[1])/2,(y[0]+y[1])/2,(z[0]+z[1])/2); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=3; o.data.materials.append(m); [setattr(p,'use_smooth',False) for p in o.data.polygons]; return o
P_=lambda t:(lambda p:(p,*G.solve(p['P'],p['FL'],p['FR'],p.get('poleL',(0,-1,0)),p.get('poleR',(0,-1,0)),p.get('toeL',0),p.get('toeR',0),p.get('twL',0),sL=p.get('sL'),sR=p.get('sR'))))(ex['pose'](t))
p,XL,XR=P_(ts[0]); shod=ex['shod']; skinobjs=[]; glassobjs=[]; upd=[]
# left leg skin, up to where the joggers start
hide=L.VL[:,2]>.548; foothide=(L.VL[:,2]<(-.004 if shod else -9)); os_=S.mesh('skin',R.SK(XL),L.FL,S.mat('q','#dcb193',.6) if quick else K2.skin('foot','#e0bc9e')); 
if not quick: K2.attrs(os_,L.LEG,L.VL,K2.flush_foot(L.VL),K2.joints_of(V=L.VL))
K2.trim(os_,hide|foothide); og=S.mesh('gskin',R.SK(XL),L.FL,T.glass('sk','#e2c0a4',.06,.55,2.1)); K2.trim(og,hide|(L.VL[:,2]<-9)); og.visible_shadow=False; skinobjs.append(os_); glassobjs.append(og); upd.append(lambda p,XL,XR,t:(lambda V:(S.upd(os_,V),S.upd(og,V)))(R.SK(XL,calf=max(ex['eff'](t).get('gasmed',0),ex['eff'](t).get('soleus',0)*.6))))
# clothes
J=G.Joggers(); oj=S.mesh('jog',J(XL,XR),J.f,K2.cloth('jogc','#566159'),0); so=oj.modifiers.new('t','SOLIDIFY'); so.thickness=.0022; so.offset=1; T.attr(oj,'keep',1-L.sm((G.WR['jog']['inner'][:,0]-R.MID-.004)/.030)*(1-L.sm((G.WR['jog']['inner'][:,2]-.93)/.05))); T.fade_cloth(bpy.data.materials['jogc'],None); upd.append(lambda p,XL,XR,t:S.upd(oj,J(XL,XR)))
tp=G.WR['top']; ot=S.mesh('top',ap(XL['pelvis'],tp['v']),tp['f'],K2.cloth('topc','#d5d9cd'),0); st_=ot.modifiers.new('t','SOLIDIFY'); st_.thickness=.0025; st_.offset=1; upd.append(lambda p,XL,XR,t:S.upd(ot,ap(XL['pelvis'],tp['v'])))
if shod:
    F2=[f[::-1] for f in L.FL]; ob=S.mesh('sock',R.SK(XR)*[-1,1,1],F2,K2.cloth('sockc','#e6e4da')); K2.trim(ob,(L.VL[:,2]>.09)|(L.VL[:,2]<-.03)); upd.append(lambda p,XL,XR,t:S.upd(ob,R.SK(XR)*[-1,1,1]))
    cols=dict(shoe='#dfe3da',sole='#f1efe6',lace='#1d5c4f')
    for nm,(rg,d) in G.shoe_parts().items():
        mt=S.mat('m_'+nm,cols[nm],.62 if nm!='sole' else .7); a=S.mesh(nm+'L',rg(XL),d['f'],mt,1 if quick else 2); b=S.mesh(nm+'R',rg(XR)*[-1,1,1],[f[::-1] for f in d['f']],mt,1 if quick else 2); g=S.mesh('g'+nm,rg(XL),d['f'],T.glass('g_'+nm,cols[nm],.05,.40,2.2),1); g.visible_shadow=False
        skinobjs.append(a); glassobjs.append(g); upd.append(lambda p,XL,XR,t,rg=rg,a=a,b=b,g=g:(S.upd(a,rg(XL)),S.upd(b,rg(XR)*[-1,1,1]),S.upd(g,rg(XL))))
else:
    F2=[f[::-1] for f in L.FL]; ob=S.mesh('skinR',R.SK(XR)*[-1,1,1],F2,S.mat('q2','#dcb193',.6) if quick else K2.skin('footR','#e0bc9e'))
    if not quick: K2.attrs(ob,L.LEG,L.VL,K2.flush_foot(L.VL),K2.joints_of(V=L.VL)) if False else None
    K2.trim(ob,L.VL[:,2]>.10); upd.append(lambda p,XL,XR,t:S.upd(ob,R.SK(XR)*[-1,1,1]))
# under the skin
anat=[]
if set(LAY)&set('MB'):
    mb=T.bone('bone'); 
    for b in R.BONES:
        o=T.tri(b,R.bone(b,XL),R.AN[b]['f'],mb); T.attr(o,'rest',R.AN[b]['v'],'FLOAT_VECTOR'); anat.append((o,'b',b)); upd.append(lambda p,XL,XR,t,o=o,b=b:S.upd(o,R.bone(b,XL)))
    KN=['recfem','vaslat','vasmed','vasint','sartor','gracil','semiten','semimem','bicfl','bicfs']; ms=G.LEGM+G.FOOTM+(G.THIGHM if ex.get('thigh') else KN)
    for m in ms:
        d=R.AN[m]; o=T.tri(m,R.soft(m,XL),d['f'],T.soft('s_'+m)); T.attr(o,'ten',d['ten']); T.attr(o,'fib',d['fib'],'FLOAT_VECTOR'); T.attr(o,'end',L.sm((d['v'][:,2]-.125)/.055) if m=='achilles' else np.zeros(len(d['v']))); anat.append((o,'s',m)); upd.append(lambda p,XL,XR,t,o=o,m=m:S.upd(o,R.soft(m,XL,ex['eff'](t).get(m,0))))
# things in the room
grey=S.mat('room','#c9d1c6',.85); wood=S.mat('wood','#b9c3b6',.75)
if ex.get('floor',True): bpy.ops.mesh.primitive_plane_add(size=12); fl=bpy.context.object; fl.is_shadow_catcher=True; fl.name='floor'
if 'step' in ex: q=ex['step']; box('step',q['x'],q['y'],q['z'],wood,.012)
if 'seat' in ex: q=ex['seat']; box('seat',(-.24,.24),q['y'],(q['z']-.045,q['z']),wood,.014); [box(f'leg{i}',(x-.014,x+.014),(y-.014,y+.014),(0,q['z']-.04),wood,.004) for i,(x,y) in enumerate(((-.19,q['y'][1]-.05),(.19,q['y'][1]-.05),(-.19,q['y'][0]+.16),(.19,q['y'][0]+.16)))]
if 'wall' in ex: q=ex['wall']; w_=box('wall',q['x'],(q['y']-.03,q['y']),q['z'],grey,.004); w_.visible_shadow=False
if ex.get('props'): upd+=ex['props'](sys.modules[__name__])
az,el,d_,tg=ex['cam']; co=S.cam(tg,az,el,d_); S.lights(tg,.75); k_=ex.get('lk',1.75)
for o in bpy.data.objects:
    if o.type=='LIGHT': v=o.location-__import__('mathutils').Vector(tg); o.location=__import__('mathutils').Vector(tg)+v*k_; o.data.size*=k_*(2.0 if o.name.startswith('key') else 1.); o.data.energy*=k_*k_*1.28
def show(l):
    for o in skinobjs: o.hide_render=l not in 'SP'
    for o in glassobjs: o.hide_render=l in 'SP'
    T.val('jogc','glass',1. if (ex.get('thigh') and l not in 'SP') else 0.); oj.modifiers['t'].show_render=not(ex.get('thigh') and l not in 'SP'); oj.visible_shadow=not(ex.get('thigh') and l not in 'SP')
    tg_=ex.get('target',()); kp=ex.get('keep',('achilles','tibpost','perlong','perbrev','fhl'))+('recfem',)
    for o,q,m in anat:
        o.hide_render=l in 'SP' or (l=='B' and q=='s' and m not in kp and m not in tg_)
        if q=='s': T.val('s_'+m,'belly',1. if l!='B' else (.62 if m in ex.get('cords',()) else .34) if m in tg_ else 0.); T.val('s_'+m,'cut',1. if l=='B' else 0.); T.val('s_'+m,'cord',0. if (l=='B' and m in tg_ and m!='achilles' and m not in ex.get('cords',())) else 1.)
info=[]
FLO=bpy.data.objects.get('floor')
def under(path):
    """soft floor shadow on its own, at half size, the same for every layer"""
    rx,ry=sc.render.resolution_x,sc.render.resolution_y; show('S'); vis=[(o,o.visible_camera) for o in bpy.data.objects if o.type in('MESH','CURVE') and o is not FLO]; [setattr(o,'visible_camera',False) for o,_ in vis]; FLO.hide_render=False; sc.render.resolution_x,sc.render.resolution_y=rx//2,ry//2; sp=c.samples; c.samples=14; T.shot(path); c.samples=sp; sc.render.resolution_x,sc.render.resolution_y=rx,ry; [setattr(o,'visible_camera',v) for o,v in vis]; FLO.hide_render=True
    import cv2; a=cv2.imread(path,cv2.IMREAD_UNCHANGED); sh_=a[...,3].astype('f')/255; sh_=.27*(1-np.exp(-sh_/.24)); return cv2.GaussianBlur(cv2.resize((sh_*255).astype('u1'),(rx,ry),interpolation=cv2.INTER_CUBIC),(0,0),2.2)
def lay(path,sh):
    import cv2; a=cv2.imread(path,cv2.IMREAD_UNCHANGED).astype('f'); al=a[...,3:]/255; s_=sh[...,None].astype('f')/255; o=al+(1-al)*s_; col=np.where(o>1e-4,(a[...,:3]*al+np.array([38,42,36],'f')*(1-al)*s_)/np.maximum(o,1e-4),0); cv2.imwrite(path,np.dstack([col,o*255]).round().clip(0,255).astype('u1'),[cv2.IMWRITE_PNG_COMPRESSION,1])
if FLO: FLO.hide_render=quick is False
for i,t in (list(enumerate(ts))[::-1] if os.environ.get('REV') else enumerate(ts)):
    if os.environ.get('SKIP') and all(os.path.exists(f'{OUT}/{key}-{l}/{i:02d}.png') for l in LAY): continue
    tu=time.time(); p,XL,XR=P_(t); [f(p,XL,XR,t) for f in upd]; tu=time.time()-tu; info.append((round(t,2),{k:(np.round(v,1).tolist() if np.ndim(v)==0 else 0) for k,v in XL['info'].items() if k in('pf','st','twist','knee')}))
    for m,e in ex['eff'](t).items(): T.eff('s_'+m,e)
    if ex.get('stretch'):
        q_=ex['stretch'](t); [(T.val('s_'+m,'amb',1.),T.eff('s_'+m,w*q_)) for m,w in (('soleus',.95),('gasmed',.45),('gaslat',.45))]; T.val('s_achilles','pull',.85*q_)
    if ex.get('cord'): T.val('s_'+ex['cord'][0],'pull',ex['cord'][1](t))
    os.makedirs(f'{OUT}/{key}-sh',exist_ok=True); t0=time.time(); shd=under(f'{OUT}/{key}-sh/{i:02d}.png') if (FLO and not quick and not (ex.get('whole') and i%2 and key=='tiptoe')) else None; ts_=time.time()-t0
    for l in LAY:
        if os.path.exists(f'{OUT}/{key}-{l}/{i:02d}.png') and os.environ.get('SKIP'): continue
        show(l); c.samples=SPP if l in 'SP' else max(5,int(SPP*.7)); os.makedirs(f'{OUT}/{key}-{l}',exist_ok=True); t0=time.time(); (S.shot if quick else T.shot)(f'{OUT}/{key}-{l}/{i:02d}.png'); (lay(f'{OUT}/{key}-{l}/{i:02d}.png',shd) if shd is not None else None); print('FR',key,l,i,'%.1f s (shadow %.1f, posing %.1f)'%(time.time()-t0,ts_,tu),info[-1][1] if l==LAY[0] else '',flush=True)
