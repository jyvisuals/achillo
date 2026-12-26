"""Looks for what is under the skin, and the glass version of skin, hands and shoes."""
import bpy, numpy as np, scene as S
lin=lambda h:(*S.lin(h),1)
BONEC,AMB,STILL,MUS,MUSD,HOT,TEN='#efe5d0','#f2a03a','#a9c2b6','#c07a6c','#9c5248','#f2683c','#efeae0'
class N_:
    """tiny node helper"""
    def __init__(s,name): s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.N=s.t.nodes; s.L=s.t.links.new; s.b=s.N['Principled BSDF']; s.out=s.N['Material Output']
    def at(s,n,k='Fac'): x=s.N.new('ShaderNodeAttribute'); x.attribute_name=n; return x.outputs[k]
    def put(s,sock,v): (s.L(v,sock) if hasattr(v,'links') else setattr(sock,'default_value',v))
    def m2(s,op,a,b=None): x=s.N.new('ShaderNodeMath'); x.operation=op; s.put(x.inputs[0],a); (s.put(x.inputs[1],b) if b is not None else None); return x.outputs[0]
    def mix(s,f,a,b): x=s.N.new('ShaderNodeMix'); x.data_type='RGBA'; s.put(x.inputs['Factor'],f); s.put(x.inputs['A'],a); s.put(x.inputs['B'],b); return x.outputs['Result']
    def ramp(s,v,a,b,c=0.,d=1.): x=s.N.new('ShaderNodeMapRange'); x.interpolation_type='SMOOTHSTEP'; [setattr(x.inputs[k],'default_value',q) for k,q in (('From Min',a),('From Max',b),('To Min',c),('To Max',d))]; s.put(x.inputs['Value'],v); return x.outputs['Result']
    def noise(s,sc,vec,det=3,scale=None):
        if scale is not None: mp=s.N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=scale; s.L(vec,mp.inputs['Vector']); vec=mp.outputs[0]
        x=s.N.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value=sc; x.inputs['Detail'].default_value=det; s.L(vec,x.inputs['Vector']); return x.outputs[0]
    def bump(s,h,st,dist): x=s.N.new('ShaderNodeBump'); x.inputs['Strength'].default_value=st; x.inputs['Distance'].default_value=dist; s.L(h,x.inputs['Height']); s.L(x.outputs[0],s.b.inputs['Normal'])
def bone(name,col=BONEC,glow=0.):
    n=N_(name); r=n.at('rest','Vector'); nz=n.noise(95,r,4); c=n.mix(n.ramp(nz,.35,.75,0,.35),lin(col),lin('#d9c8a6' if col==BONEC else col)); n.put(n.b.inputs['Base Color'],c); n.b.inputs['Roughness'].default_value=.52; n.b.inputs['Specular IOR Level'].default_value=.30; n.bump(n.noise(260,r,3),.16,.0006)
    if glow: n.b.inputs['Emission Color'].default_value=lin('#ff8a1a'); n.b.inputs['Emission Strength'].default_value=glow
    return n.m
def soft(name,base=MUS,dark=MUSD,only=False):
    """muscle that runs into tendon; `eff` 0..1 lights it up. only: just the tendon, the fleshy part melts away"""
    n=N_(name); t=n.at('ten'); f=n.at('fib','Vector'); st=n.noise(1.,f,3,(330,330,16)); st2=n.noise(1.,f,2,(900,900,26)); e=n.N.new('ShaderNodeValue'); e.name='eff'; e.outputs[0].default_value=0.
    mu=n.mix(n.ramp(st,.34,.66),lin(dark),lin(base)); hot=n.mix(n.ramp(st,.28,.66),lin('#b23a1c'),lin(HOT)); am=n.N.new('ShaderNodeValue'); am.name='amb'; am.outputs[0].default_value=0.; hot=n.mix(am.outputs[0],hot,n.mix(n.ramp(st,.28,.66),lin('#c87418'),lin('#f6ae48'))); mu=n.mix(e.outputs[0],mu,hot); te=n.mix(n.ramp(st2,.3,.7),lin('#d9d0c0'),lin(TEN)); cg=n.N.new('ShaderNodeValue'); cg.name='pull'; cg.outputs[0].default_value=0.; te=n.mix(cg.outputs[0],te,n.mix(n.ramp(st2,.3,.7),lin('#dd8f2c'),lin('#f8b655'))); n.put(n.b.inputs['Base Color'],n.mix(t,mu,te)); n.put(n.b.inputs['Roughness'],n.ramp(t,0,1,.50,.36)); n.b.inputs['Specular IOR Level'].default_value=.42; n.bump(n.m2('ADD',st,n.m2('MULTIPLY',st2,.6)),.34,.0009)
    n.b.inputs['Emission Color'].default_value=lin('#ff4a1c'); n.put(n.b.inputs['Emission Strength'],n.m2('MULTIPLY',n.m2('MULTIPLY',e.outputs[0],n.m2('SUBTRACT',1.,t)),.13))
    # how much of the fleshy part to draw: 1 all, 0 only its tendon, between is glass. Also fades a cut end (`end` 1..0)
    v=n.N.new('ShaderNodeValue'); v.name='belly'; v.outputs[0].default_value=0. if only else 1.; ts_=n.N.new('ShaderNodeValue'); ts_.name='cord'; ts_.outputs[0].default_value=1.; al=n.m2('MAXIMUM',v.outputs[0],n.m2('MULTIPLY',n.ramp(t,.58,.92),ts_.outputs[0])); cut=n.N.new('ShaderNodeValue'); cut.name='cut'; cut.outputs[0].default_value=1. if only else 0.; al=n.m2('MULTIPLY',al,n.m2('SUBTRACT',1.,n.m2('MULTIPLY',cut.outputs[0],n.at('end')))); g=n.N.new('ShaderNodeNewGeometry'); bf=n.m2('MULTIPLY',g.outputs['Backfacing'],n.m2('LESS_THAN',al,.97)); al=n.m2('MULTIPLY',al,n.m2('SUBTRACT',1.,bf))
    tr=n.N.new('ShaderNodeBsdfTransparent'); mx=n.N.new('ShaderNodeMixShader'); n.L(al,mx.inputs['Fac']); n.L(tr.outputs[0],mx.inputs[1]); n.L(n.b.outputs[0],mx.inputs[2]); n.L(mx.outputs[0],n.out.inputs['Surface']); return n.m
def val(name,node,v):
    m=bpy.data.materials.get(name)
    if m and node in m.node_tree.nodes: m.node_tree.nodes[node].outputs[0].default_value=float(v)
def tendon(name,col=TEN,glow=0.):
    n=N_(name); f=n.at('fib','Vector'); st=n.noise(1.,f,2,(800,800,22)); n.put(n.b.inputs['Base Color'],n.mix(n.ramp(st,.3,.7),lin('#d6cdbd') if col==TEN else lin(col),lin(col))); n.b.inputs['Roughness'].default_value=.36; n.b.inputs['Specular IOR Level'].default_value=.45; n.bump(st,.30,.0007); e=n.N.new('ShaderNodeValue'); e.name='eff'; e.outputs[0].default_value=0.; n.b.inputs['Emission Color'].default_value=lin('#ffb45a'); n.put(n.b.inputs['Emission Strength'],n.m2('MULTIPLY',e.outputs[0],.35)); return n.m
def glass(name,col,a0=.07,a1=.45,pw=2.2,rough=.45):
    """front faces only: faint in the middle, clearer towards the outline"""
    n=N_(name); n.b.inputs['Base Color'].default_value=lin(col); n.b.inputs['Roughness'].default_value=rough; n.b.inputs['Specular IOR Level'].default_value=.3; g=n.N.new('ShaderNodeNewGeometry'); lw=n.N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value=.5; a=n.m2('ADD',a0,n.m2('MULTIPLY',n.m2('POWER',lw.outputs['Facing'],pw),a1-a0)); a=n.m2('MULTIPLY',a,n.m2('SUBTRACT',1.,g.outputs['Backfacing'])); v=n.N.new('ShaderNodeValue'); v.name='amt'; v.outputs[0].default_value=1.; a=n.m2('MULTIPLY',a,v.outputs[0]); a=n.m2('MULTIPLY',a,n.at('keep')) if name.startswith('k_') else a
    tr=n.N.new('ShaderNodeBsdfTransparent'); mx=n.N.new('ShaderNodeMixShader'); n.L(a,mx.inputs['Fac']); n.L(tr.outputs[0],mx.inputs[1]); n.L(n.b.outputs[0],mx.inputs[2]); n.L(mx.outputs[0],n.out.inputs['Surface']); return n.m
def attr(o,name,vals,kind='FLOAT'):
    me=o.data; a=me.attributes.get(name) or me.attributes.new(name,kind,'POINT'); a.data.foreach_set('vector' if kind=='FLOAT_VECTOR' else 'value',np.asarray(vals,'f').ravel())
def tri(n,V,F,m):
    """fast triangle mesh"""
    me=bpy.data.meshes.new(n); F=np.asarray(F,np.int32); me.vertices.add(len(V)); me.vertices.foreach_set('co',np.asarray(V,'f').ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,3)); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth',np.ones(len(F),bool)); me.materials.append(m); o=bpy.data.objects.new(n,me); bpy.context.collection.objects.link(o); return o
def eff(name,v):
    m=bpy.data.materials.get(name); 
    if m: m.node_tree.nodes['eff'].outputs[0].default_value=float(v)

def shot(path):
    """render, then smooth the glass edges: colour is denoised by the renderer, the see-through amount is cleaned here against that colour"""
    import os, cv2
    s=bpy.context.scene; r=s.render; r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_depth='16'; r.image_settings.color_mode='RGBA'; p=path[:-4]+'.exr'; r.filepath=p; bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(p); w,h=im.size; a=np.empty(w*h*4,'f'); im.pixels.foreach_get(a); bpy.data.images.remove(im); os.remove(p); a=a.reshape(h,w,4)[::-1]; rgb,al=np.ascontiguousarray(a[...,2::-1]),np.clip(np.ascontiguousarray(a[...,3]),0,1); import oidn; f=oidn.clean(np.repeat(al[...,None],3,2),np.sqrt(np.clip(rgb,0,1)))[...,0]; solid=(cv2.erode(al,np.ones((3,3)))>.999)|(cv2.dilate(al,np.ones((3,3)))<.001); med=cv2.medianBlur(al,5); op=cv2.dilate((med>.97).astype('u1'),np.ones((3,3),'u1'))>0; glassy=cv2.dilate(cv2.morphologyEx(((med>.015)&(med<.94)).astype('u1'),cv2.MORPH_OPEN,np.ones((5,5),'u1')),np.ones((7,7),'u1'))>0; al2=np.where(solid,al,f); al2=np.clip(al2,0,1); br=rgb.max(-1)/np.maximum(al2,1e-3); sh_=1-np.clip(br/.05,0,1); al2=al2*(1-.42*sh_*(al2<.985)); q_=np.clip((al2-.012)/.045,0,1); al2=np.where(sh_>.5,al2*q_*q_*(3-2*q_),al2); al2[al2<.006]=0
    c=np.clip(rgb/np.maximum(al2,1e-3)[...,None],0,1); c=np.where(c<=.0031308,c*12.92,1.055*np.power(np.maximum(c,1e-6),1/2.4)-.055); cv2.imwrite(path,np.dstack([c*255,al2*255]).round().clip(0,255).astype('u1'),[cv2.IMWRITE_PNG_COMPRESSION,1])

def fade_cloth(m,col):
    """give a cloth material a switch: node `glass` 0 solid, 1 clear wherever the mesh says keep=0"""
    t=m.node_tree; N=t.nodes; b=N['Principled BSDF']; o=N['Material Output']; v=N.new('ShaderNodeValue'); v.name='glass'; v.outputs[0].default_value=0.; at=N.new('ShaderNodeAttribute'); at.attribute_name='keep'; g=N.new('ShaderNodeNewGeometry'); lw=N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value=.5
    def mt(op,a,b_): x=N.new('ShaderNodeMath'); x.operation=op; [t.links.new(q,x.inputs[i]) if hasattr(q,'links') else setattr(x.inputs[i],'default_value',q) for i,q in enumerate((a,b_))]; return x.outputs[0]
    thin=mt('MULTIPLY',mt('ADD',.10,mt('MULTIPLY',mt('POWER',lw.outputs['Facing'],2.),.26)),mt('SUBTRACT',1.,g.outputs['Backfacing'])); al=mt('ADD',mt('MULTIPLY',at.outputs['Fac'],mt('SUBTRACT',1.,thin)),thin); al=mt('ADD',mt('MULTIPLY',v.outputs[0],al),mt('SUBTRACT',1.,v.outputs[0])); tr=N.new('ShaderNodeBsdfTransparent'); mx=N.new('ShaderNodeMixShader'); t.links.new(al,mx.inputs['Fac']); t.links.new(tr.outputs[0],mx.inputs[1]); t.links.new(b.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],o.inputs['Surface']); return m
