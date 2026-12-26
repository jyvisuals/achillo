"""Natural skin (nails, warmer knuckles and fingertips) and a sweatshirt sleeve with a ribbed cuff."""
import bpy, numpy as np, scene as S, body as B, mh
_fu=[]; _uv=[]
for l in open(f'{mh.D}/3dobjs/base.obj'):
    if l.startswith('vt '): _uv.append([float(x) for x in l.split()[1:3]])
    elif l.startswith('f '): _fu.append([int(t.split('/')[1])-1 for t in l.split()[1:]])
_uv=np.array(_uv); lin=S.lin
def uv_of(part): m=part.old; return [fu for f,fu,g in zip(B._F,_fu,B._G) if g=='body' and all(m[i]>=0 for i in f)]
def attrs(o,part,rest,flush,guide):
    me=o.data; u=me.uv_layers.new(name='uv'); u.data.foreach_set('uv',_uv[np.concatenate(uv_of(part))].ravel().astype('f'))
    a=me.attributes.new('rest','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',np.asarray(rest,'f').ravel()); a=me.attributes.new('flush','FLOAT','POINT'); a.data.foreach_set('value',np.asarray(flush,'f'))
    for n_,v_ in zip(('jal','jbk','jpm'),guide): a=me.attributes.new(n_,'FLOAT','POINT'); a.data.foreach_set('value',np.asarray(v_,'f'))
def near(V,pts,r,w): 
    f=np.zeros(len(V)); 
    for p in pts: f=np.maximum(f,w*np.exp(-(np.linalg.norm(V-p,axis=1)/r)**2))
    return f
def flush_hand(h):
    S_=h.S; J=[B.HEAD[f'finger{i}-{j}.{S_}'] for i in (2,3,4,5) for j in (1,2,3)]+[B.HEAD[f'finger1-{j}.{S_}'] for j in (2,3)]; T=[B.TAIL[f'finger{i}-3.{S_}'] for i in range(1,6)]; return np.maximum(near(h.V,J,.0115,.75),near(h.V,T,.013,1.))
def flush_foot(V): return np.maximum.reduce([near(V,[np.array([0,48,-62])/1e3,np.array([0,58,-48])/1e3],.026,.8),near(V,[np.array(p)/1e3 for p in ((-20,-137,-64),(8,-138,-66),(38,-122,-64))],.020,.55),near(V,[B.TAIL[f'toe{i}-{3 if i>1 else 2}.L']-B.HEAD['foot.L'] for i in range(1,6)],.013,.9)])
def joints_of(h=None,V=None):
    """for each vertex: signed distance along the finger from its nearest joint (cm), back-side crease strength, palm-side crease strength"""
    if h is not None:
        P=h.V; S_=h.S; J=[(f'finger{i}-{j}.{S_}',h.n if i>1 else h.th[1],1. if j>1 else .45) for i in range(1,6) for j in ((1,2,3) if i>1 else (2,3))]; hd=lambda b:B.HEAD[b]; tl=lambda b:B.TAIL[b]; R_=(.0048,.0060)
    else:
        o=B.HEAD['foot.L']; P=V; J=[(f'toe{i}-{j}.L',np.array([0,0,-1.]),.7) for i in range(1,6) for j in ((2,3) if i>1 else (2,))]; hd=lambda b:B.HEAD[b]-o; tl=lambda b:B.TAIL[b]-o; R_=(.0040,.0050)
    al=np.zeros(len(P)); bk=np.zeros(len(P)); pm=np.zeros(len(P)); best=np.full(len(P),9.)
    for b,pn,w in J:
        c=hd(b); d=B.unit(tl(b)-c); q=P-c; u=q@d; r=q-u[:,None]*d; rn=np.linalg.norm(r,axis=1); n_=B.unit(pn-(pn@d)*d); side=(r@n_)/np.maximum(rn,1e-6); m=(rn<.0165)&(np.abs(u)<.022); k=np.where(m,np.abs(u)+.3*rn,9.); t=k<best; best=np.where(t,k,best); al=np.where(t,u*100,al); e=np.exp(-(u/R_[0])**2); bk=np.where(t,w*e*np.clip(-side*1.6,0,1),bk); pm=np.where(t,w*np.exp(-(u/R_[1])**2)*np.clip(side*1.6,0,1),pm)
    return al,bk,pm
def skin(name,base,glow=False,hand=None):
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; N=t.nodes; L=t.links.new; b=N['Principled BSDF']; b.inputs['Subsurface Weight'].default_value=.22; b.inputs['Subsurface Radius'].default_value=(1,.32,.16); b.inputs['Subsurface Scale'].default_value=.0055; b.inputs['Specular IOR Level'].default_value=.36
    def mix(fac,a,c,blend='MIX'):
        x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type=blend; L(fac,x.inputs['Factor']); 
        if hasattr(a,'links'): L(a,x.inputs['A'])
        else: x.inputs['A'].default_value=a
        x.inputs['B'].default_value=c; return x.outputs['Result']
    def mth(op,a,v=None,link=None): x=N.new('ShaderNodeMath'); x.operation=op; L(a,x.inputs[0]); (L(link,x.inputs[1]) if link is not None else (setattr(x.inputs[1],'default_value',v) if v is not None else None)); return x.outputs[0]
    at=lambda n: (lambda x:(setattr(x,'attribute_name',n),x)[1])(N.new('ShaderNodeAttribute'))
    rest=at('rest').outputs['Vector']; fl=at('flush').outputs['Fac']; c4=lambda h:(*lin(h),1)
    def noise(sc,det=3,vec=None,rough=.55): x=N.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value=sc; x.inputs['Detail'].default_value=det; x.inputs['Roughness'].default_value=rough; L(vec or rest,x.inputs['Vector']); return x.outputs[0]
    def ramp(v,a,b_,c=0.,d_=1.,smooth=True): x=N.new('ShaderNodeMapRange'); x.interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR'; x.inputs['From Min'].default_value=a; x.inputs['From Max'].default_value=b_; x.inputs['To Min'].default_value=c; x.inputs['To Max'].default_value=d_; L(v,x.inputs['Value']); return x.outputs['Result']
    def vop(op,a,b_): x=N.new('ShaderNodeVectorMath'); x.operation=op; L(a,x.inputs[0]); (setattr(x.inputs[1],'default_value',b_) if not hasattr(b_,'links') else L(b_,x.inputs[1])); return x
    # uneven colour: broad warm and cool patches, then small blotches, then a few faint spots
    col=mix(ramp(noise(48),.42,.72,0,.19),c4(base),c4('#c67f66')); col=mix(ramp(noise(37,2),.46,.72,0,.15),col,c4('#e8cf9f')); col=mix(ramp(noise(210,3),.48,.76,0,.15),col,c4('#b9705a')); col=mix(ramp(noise(330,1),.71,.80,0,.10),col,c4('#8f5a43')); col=mix(mth('MULTIPLY',fl,.34),col,c4('#d5765f'))
    al_=at('jal').outputs['Fac']; bk=at('jbk').outputs['Fac']; pm_=at('jpm').outputs['Fac']
    # creases across the finger joints, slightly wavy
    wob=mth('ADD',al_,link=mth('MULTIPLY',noise(170,2),.16)); w1=mth('SINE',mth('MULTIPLY',wob,23.)); lines=ramp(w1,-.35,-1.); dk=mth('MULTIPLY',lines,link=bk); one=mth('MULTIPLY',ramp(mth('ABSOLUTE',mth('ADD',wob,-.08),0),.075,.0),link=pm_); cre=mth('MAXIMUM',dk,link=one); col=mix(mth('MULTIPLY',cre,.20),col,c4('#a65c48'))
    uv=N.new('ShaderNodeUVMap'); uv.uv_map='uv'; msk=[]
    for f in ('fingernails','toenails'): im=N.new('ShaderNodeTexImage'); im.image=bpy.data.images.load(f'{mh.D}/textures/mpfb_{f}.jpg',check_existing=True); im.image.colorspace_settings.name='Non-Color'; L(uv.outputs[0],im.inputs[0]); msk.append(im.outputs[0])
    nail=mth('MAXIMUM',msk[0],link=msk[1]); col=mix(mth('MULTIPLY',nail,.72),col,c4('#f3d2c4'))
    ro=N.new('ShaderNodeMapRange'); ro.inputs['To Min'].default_value=.50; ro.inputs['To Max'].default_value=.27; L(nail,ro.inputs['Value']); L(ro.outputs['Result'],b.inputs['Roughness'])
    # relief: fine skin grain, a net of tiny lines, joint creases, plus tendons and veins on the back of the hand or lines on the sole
    vo=N.new('ShaderNodeTexVoronoi'); vo.feature='DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value=430 if hand is not None else 380; L(rest,vo.inputs['Vector']); net=ramp(vo.outputs[0],0.,.16)
    hg=mth('ADD',mth('MULTIPLY',noise(720,3),.60),link=mth('MULTIPLY',net,.26)); hg=mth('ADD',hg,link=mth('MULTIPLY',noise(150,3),.75)); hg=mth('ADD',hg,link=mth('MULTIPLY',cre,-1.5))
    if hand is not None:
        S_=hand.S; back=ramp(vop('DOT_PRODUCT',vop('SUBTRACT',rest,tuple(hand.V[hand.pads['palm']].mean(0))).outputs['Vector'],tuple(-hand.n)).outputs['Value'],.004,.012); wr=B.HEAD['wrist.'+S_]; tot=None
        for i in (2,3,4,5):
            a=B.HEAD[f'finger{i}-1.{S_}']; b2=wr+(a-wr)*.25+0; d=b2-a; Ln=float(np.linalg.norm(d)); d=d/Ln; q=vop('SUBTRACT',rest,tuple(a)).outputs['Vector']; t_=vop('DOT_PRODUCT',q,tuple(d)).outputs['Value']; side=np.cross(d,hand.n); x=mth('ABSOLUTE',vop('DOT_PRODUCT',q,tuple(side)).outputs['Value'],0); e=mth('MULTIPLY',ramp(x,.0034,0.),link=mth('MULTIPLY',ramp(t_,.004,.016),link=ramp(t_,Ln*.98,Ln*.45))); tot=e if tot is None else mth('MAXIMUM',tot,link=e)
        ten=mth('MULTIPLY',tot,link=back); ve=ramp(mth('ABSOLUTE',mth('ADD',noise(30,2,rough=.35),-.5),0),.030,.004); far=vop('LENGTH',vop('SUBTRACT',rest,tuple(.55*wr+.45*np.mean([B.HEAD[f'finger{i}-1.{S_}'] for i in (2,3,4,5)],0))).outputs['Vector'],(0,0,0)).outputs['Value']; ve=mth('MULTIPLY',mth('MULTIPLY',ve,link=back),link=ramp(far,.075,.045)); hg=mth('ADD',hg,link=mth('MULTIPLY',ten,1.5)); col=mix(mth('MULTIPLY',ten,.07),col,c4('#f0d3bb'))
    else:
        sx=N.new('ShaderNodeSeparateXYZ'); L(rest,sx.inputs[0]); sole=ramp(sx.outputs[2],-.040,-.058); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(15,62,15); mp.inputs['Rotation'].default_value=(0,0,.22); L(rest,mp.inputs['Vector']); st=noise(1.,3,mp.outputs[0],.6); arch=mth('MULTIPLY',ramp(sx.outputs[1],-.128,-.095),link=ramp(sx.outputs[1],.030,-.005)); ln=mth('MULTIPLY',mth('MULTIPLY',ramp(st,.44,.36),link=sole),link=arch); hg=mth('ADD',hg,link=mth('MULTIPLY',ln,-.75)); col=mix(mth('MULTIPLY',ln,.06),col,c4('#b36a55')); hg=mth('ADD',hg,link=mth('MULTIPLY',mth('MULTIPLY',noise(260,4,rough=.7),link=sole),.9))
        dors=ramp(sx.outputs[2],-.045,-.028); ve=mth('MULTIPLY',ramp(mth('ABSOLUTE',mth('ADD',noise(24,2,rough=.35),-.5),0),.028,.004),link=dors); ve=mth('MULTIPLY',ve,link=ramp(sx.outputs[2],.075,.035)); pass
    ro2=mth('ADD',ro.outputs['Result'],link=ramp(noise(190,2),.35,.65,-.07,.07)); L(ro2,b.inputs['Roughness']); hg=mth('MULTIPLY',hg,link=ramp(nail,.5,0.)); hg=mth('ADD',hg,link=mth('MULTIPLY',nail,1.6)); bu=N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.46; bu.inputs['Distance'].default_value=.00042; L(hg,bu.inputs['Height']); L(bu.outputs[0],b.inputs['Normal'])
    if glow:
        g=N.new('ShaderNodeNewGeometry'); d=N.new('ShaderNodeVectorMath'); d.operation='DISTANCE'; d.name='pt'; L(g.outputs['Position'],d.inputs[0]); r=N.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHERSTEP'; r.inputs['From Min'].default_value=.008; r.inputs['From Max'].default_value=.036; r.inputs['To Min'].default_value=1; r.inputs['To Max'].default_value=0; L(d.outputs['Value'],r.inputs['Value'])
        k=mth('MULTIPLY',r.outputs['Result'],0.); k.node.name='amt'; col=mix(k,col,c4('#f08a1c')); b.inputs['Emission Color'].default_value=c4('#ff8a1a'); L(mth('MULTIPLY',k,.30),b.inputs['Emission Strength'])
    L(col,b.inputs['Base Color']); return m
def cloth(name,c):
    m=S.mat(name,c,.95); t=m.node_tree; N=t.nodes; b=N['Principled BSDF']; b.inputs['Sheen Weight'].default_value=.30; b.inputs['Sheen Roughness'].default_value=.5; b.inputs['Specular IOR Level'].default_value=.15; tc=N.new('ShaderNodeTexCoord'); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=900; n.inputs['Detail'].default_value=2; t.links.new(tc.outputs['Object'],n.inputs['Vector']); bu=N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.22; bu.inputs['Distance'].default_value=.0006; t.links.new(n.outputs[0],bu.inputs['Height']); t.links.new(bu.outputs[0],b.inputs['Normal']); return m
def sleeve(H,F,E,W0,seed=0,NT=192,cuff=(.755,.905)):
    """a sleeve around the forearm of hand mesh H (world), elbow E -> wrist W0. returns verts, faces, t along the arm"""
    ax=W0-E; Ln=np.linalg.norm(ax); u=ax/Ln; a=B.unit(np.cross(u,[0.3,0.2,1.])); b=np.cross(u,a); tv=((H-E)@u)/Ln; T=[]
    for f in F:
        if all(-.3<tv[i]<1.12 for i in f): T+=[(f[0],f[i],f[i+1]) for i in range(1,len(f)-1)]
    T=np.array(T); p0=H[T[:,0]]; e1=H[T[:,1]]-p0; e2=H[T[:,2]]-p0; lo=max(.05,tv.min()+.04); ts=np.linspace(lo,.94,26); th=np.linspace(0,2*np.pi,72,endpoint=False); R_=np.zeros((len(ts),72))
    for i,t in enumerate(ts):
        o=E+ax*t; s=o-p0; q=np.cross(s,e1)
        for j,h in enumerate(th): d=np.cos(h)*a+np.sin(h)*b; pv=np.cross(d,e2); det=(e1*pv).sum(1); det=np.where(np.abs(det)<1e-14,1e-14,det); uu=(s*pv).sum(1)/det; vv=(q@d)/det; tt=(e2*q).sum(1)/det; m=(uu>=-1e-6)&(vv>=-1e-6)&(uu+vv<=1+1e-6)&(tt>1e-4)&(tt<.09); R_[i,j]=tt[m].max() if m.any() else np.nan
    for i in range(len(ts)): r=R_[i]; k=np.isnan(r); r[k]=np.interp(th[k],th[~k],r[~k],period=2*np.pi) if (~k).any() else .03
    from scipy.ndimage import gaussian_filter1d as gf
    Rs=gf(gf(R_,2.2,axis=1,mode='wrap'),1.2,axis=0,mode='nearest'); Rs=np.maximum(Rs,R_-.001)
    rings=np.r_[np.linspace(-.55,cuff[0]-.012,46),np.linspace(cuff[0],cuff[1],18),cuff[1]+.004,cuff[1]+.001]; TH=np.linspace(0,2*np.pi,NT,endpoint=False); rng=np.random.default_rng(seed); P=[]; tp=[]; am=rng.normal(0,1,(4,4)); ph=rng.uniform(0,6.28,(4,4))
    for k,t in enumerate(rings):
        row=np.array([np.interp(np.clip(t,ts[0],ts[-1]),ts,Rs[:,j]) for j in range(72)]); r=np.interp(TH,np.r_[th,2*np.pi],np.r_[row,row[0]])
        if t<cuff[0]:
            r=r+.0060+.0030*np.exp(-((t-cuff[0]+.045)/.040)**2); z=np.zeros(NT)
            for i in range(4):
                for j in range(4): z+=am[i,j]*np.cos((i+1)*TH+2*np.pi*(j-1.5)*2.3*t+ph[i,j])
            r=r+.00062*z*(.6+.6*np.exp(-((t-cuff[0]+.08)/.10)**2))+(.0009*np.cos(17*TH+1.3*np.sin(3*TH))+.0005*np.cos(29*TH+.8))*np.exp(-((cuff[0]-t)/.11)**2)
        else: r=r+.0030+.00055*np.cos(48*TH)+(-.0012 if k==len(rings)-2 else -.0036 if k==len(rings)-1 else 0)
        rw=np.array([np.interp(np.clip(t,ts[0],ts[-1]),ts,R_[:,j]) for j in range(72)]); r=np.maximum(r,np.interp(TH,np.r_[th,2*np.pi],np.r_[rw,rw[0]])+(.0022 if k<len(rings)-1 else -1))
        P.append(E+ax*t+(r*np.cos(TH))[:,None]*a+(r*np.sin(TH))[:,None]*b); tp+=[t]*NT
    n=len(rings); Fq=[(i*NT+j,i*NT+(j+1)%NT,(i+1)*NT+(j+1)%NT,(i+1)*NT+j) for i in range(n-1) for j in range(NT)]; return np.concatenate(P),Fq,np.array(tp)

def rays(H,F,o,a,b,th,keep):
    T=[]
    for f in F:
        if all(keep[i] for i in f): T+=[(f[0],f[i],f[i+1]) for i in range(1,len(f)-1)]
    T=np.array(T); p0=H[T[:,0]]; e1=H[T[:,1]]-p0; e2=H[T[:,2]]-p0; s=o-p0; q=np.cross(s,e1); r=np.full(len(th),np.nan)
    for j,h in enumerate(th): d=np.cos(h)*a+np.sin(h)*b; pv=np.cross(d,e2); det=(e1*pv).sum(1); det=np.where(np.abs(det)<1e-14,1e-14,det); u=(s*pv).sum(1)/det; v=(q@d)/det; tt=(e2*q).sum(1)/det; m=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6)&(tt>1e-4)&(tt<.12); r[j]=tt[m].max() if m.any() else np.nan
    k=np.isnan(r); r[k]=np.interp(th[k],th[~k],r[~k],period=2*np.pi); return r
def pantleg(Vw,F,A_,K_,H_,hem=.355,cuff=.085,NT=240,seed=2):
    """joggers pushed up the calf: ribbed cuff on the shin, round the bent knee, back to the hip. Vw: leg mesh in the world"""
    from scipy.ndimage import gaussian_filter1d as gf
    ax=K_-A_; Ls=np.linalg.norm(ax); u=ax/Ls; tc=np.linspace(hem,hem+cuff,16); tb=np.linspace(hem+cuff+.012,.80,24); P=[A_+ax*t for t in np.r_[tc,tb]]; ns=len(P); c0=P[-1]; c2=K_+(H_-K_)*.22
    P+=[(1-t)**2*c0+2*t*(1-t)*K_+t*t*c2 for t in np.linspace(.04,1,28)]; P+=[c2+(H_-c2)*t for t in np.linspace(.03,1,34)]; P=np.array(P); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; T=np.gradient(P,axis=0); T[:ns]=u; T/=np.linalg.norm(T,axis=1,keepdims=True)
    a=B.unit(np.cross(u,[.2,.1,1.])); th=np.linspace(0,2*np.pi,72,endpoint=False); TH=np.linspace(0,2*np.pi,NT,endpoint=False); al=((Vw-A_)@u)/Ls; keep=(al>.1)&(al<.95); b=np.cross(u,a); tt=np.linspace(hem-.01,.80,14); RR=np.array([rays(Vw,F,A_+ax*t,a,b,th,keep) for t in tt]); RR=gf(gf(RR,2,axis=1,mode='wrap'),1,axis=0,mode='nearest')
    rng=np.random.default_rng(seed); am=rng.normal(0,1,(4,5)); ph=rng.uniform(0,6.28,(4,5)); V=[]; tl=np.r_[tc,tb]; sk=s[ns]+.05
    for i in range(len(P)):
        a=a-(a@T[i])*T[i]; a=B.unit(a); b=np.cross(T[i],a); t=tl[i] if i<ns else .80; row=np.array([np.interp(t,tt,RR[:,j]) for j in range(72)]); r=np.interp(TH,np.r_[th,2*np.pi],np.r_[row,row[0]])
        z=sum(am[m,n]*np.cos((m+1)*TH+2*np.pi*(n-2)*s[i]*3.2+ph[m,n]) for m in range(4) for n in range(5)); d=s[i]-s[15]
        if i<16: r=r+.0034+.0006*np.cos(64*TH)
        else: r=r+.0085+.0045*np.exp(-(d/.022)**2*0-((d-.022)/.022)**2)+.0009*z+(.0011*np.cos(19*TH+1.2*np.sin(2*TH)))*np.exp(-(d/.05)**2); 
        if i>=ns: w=np.clip((s[i]-s[ns])/.10,0,1); w=w*w*(3-2*w); r=r*(1-w)+w*(np.interp(s[i],[s[ns],sk,sk+.12,s[-1]],[.066,.070,.080,.094])+.0011*z)
        if i==0: V.append(P[0]+((r-.0050)*np.cos(TH))[:,None]*a+((r-.0050)*np.sin(TH))[:,None]*b); V.append(P[0]-u*.0022+((r-.0014)*np.cos(TH))[:,None]*a+((r-.0014)*np.sin(TH))[:,None]*b)
        V.append(P[i]+(r*np.cos(TH))[:,None]*a+(r*np.sin(TH))[:,None]*b)
    n=len(V); return np.concatenate(V),[(i*NT+j,i*NT+(j+1)%NT,(i+1)*NT+(j+1)%NT,(i+1)*NT+j) for i in range(n-1) for j in range(NT)]
def trim(o,hide):
    """drop faces that are fully hidden under clothing; vertices stay, so animation updates still line up"""
    import bmesh; bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[f for f in bm.faces if all(hide[v.index] for v in f.verts)],context='FACES_ONLY'); bm.to_mesh(o.data); bm.free()
