import bpy, numpy as np, math
from mathutils import Vector
def lin(h): return [((c/12.92) if c<=.04045 else ((c+.055)/1.055)**2.4) for c in (int(h[i:i+2],16)/255 for i in (1,3,5))]
def reset(res=700,samples=48,bg=None):
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=samples; s.cycles.use_denoising=True; s.cycles.max_bounces=5
    s.render.resolution_x=s.render.resolution_y=res; s.render.film_transparent=True; s.view_settings.view_transform='Standard'; s.render.image_settings.color_mode='RGBA'
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.80,.86,.92,1); w.node_tree.nodes['Background'].inputs[1].default_value=.45; return s
def mat(n,c,rough=.5,sss=.0,sc=(1,.35,.2)):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*lin(c),1); b.inputs['Roughness'].default_value=rough; b.inputs['Specular IOR Level'].default_value=.35
    if sss: b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Radius'].default_value=sc; b.inputs['Subsurface Scale'].default_value=.006
    return m
def mesh(n,V,F,m,sub=2):
    me=bpy.data.meshes.new(n); me.from_pydata([tuple(v) for v in V],[],F); me.update(); o=bpy.data.objects.new(n,me); bpy.context.collection.objects.link(o); me.materials.append(m)
    for p in me.polygons: p.use_smooth=True
    if sub: d=o.modifiers.new('s','SUBSURF'); d.levels=d.render_levels=sub
    return o
def upd(o,V): o.data.vertices.foreach_set('co',np.asarray(V,'f').ravel()); o.data.update()
def cam(tgt,az,el,d,lens=70,roll=0):
    a,e=math.radians(az),math.radians(el); t=Vector(tgt); p=t+Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))*d
    c=bpy.data.cameras.new('c'); c.lens=lens; c.clip_start=.01; o=bpy.data.objects.new('c',c); o.location=p; q=(t-p).to_track_quat('-Z','Y'); o.rotation_mode='QUATERNION'; from mathutils import Quaternion as Q; o.rotation_quaternion=q@Q((0,0,1),math.radians(roll)); bpy.context.collection.objects.link(o); bpy.context.scene.camera=o; return o
def lights(tgt,k=1.):
    c=bpy.context.scene.camera; M=c.matrix_basis; bpy.context.view_layer.update(); M=c.matrix_world; t=Vector(tgt)
    for n,off,e,sz,col in (('key',(-.7,.75,.35),11,.35,(1,.95,.88)),('fill',(.9,.1,.5),3.2,.9,(.85,.92,1)),('rim',(.5,.7,-.9),5.2,.45,(1,.98,.94))):
        l=bpy.data.lights.new(n,'AREA'); l.energy=e*k; l.size=sz; l.color=col; o=bpy.data.objects.new(n,l); p=t+M.to_3x3()@Vector(off)*.9; o.location=p; o.rotation_euler=(t-p).to_track_quat('-Z','Y').to_euler(); bpy.context.collection.objects.link(o)
def shot(path): s=bpy.context.scene; s.render.filepath=path; bpy.ops.render.render(write_still=True)
