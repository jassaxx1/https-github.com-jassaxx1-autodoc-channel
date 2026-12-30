"""Realistic organs in Blender Cycles. 1 unit = 10 cm. Real anatomy meshes: BodyParts3D (CC BY 4.0)."""
import bpy,json,math,os,random,numpy as np
from mathutils import Vector,Matrix
D=os.environ.get('RB_DATA','/tmp/x')
J=json.load(open(D+'/body.json')); BIN=open(D+'/body.bin','rb').read()
def col(h,a=1):
    c=[int(h[i:i+2],16)/255 for i in(0,2,4)]; return tuple(((x+.055)/1.055)**2.4 if x>.04045 else x/12.92 for x in c)+(a,)
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles
    c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.samples=24; c.use_adaptive_sampling=True; c.adaptive_threshold=.03
    c.max_bounces=8; c.diffuse_bounces=2; c.glossy_bounces=3; c.transmission_bounces=8; c.transparent_max_bounces=8; c.sample_clamp_indirect=4; c.caustics_reflective=False; c.caustics_refractive=False
    c.use_fast_gi=False; s.render.use_persistent_data=True
    s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'
    s.render.image_settings.file_format='JPEG'; s.render.image_settings.quality=94
    if os.environ.get('RGPU'):   # CUDA or OPTIX, on a machine with an Nvidia card
        q=bpy.context.preferences.addons['cycles'].preferences; q.compute_device_type=os.environ['RGPU']; q.get_devices(); [setattr(d,'use',d.type!='CPU') for d in q.devices]; c.device='GPU'
    s.render.fps=30; return s
J2=json.load(open(D+'/body2.json')) if os.path.exists(D+'/body2.json') else {}; BIN2=open(D+'/body2.bin','rb').read() if J2 else b''
def raw(k):
    e=J2[k] if k in J2 else J[k]; BIN_=BIN2 if k in J2 else BIN; v=np.frombuffer(BIN_,'<f4',e['v']*3,e['pos']).reshape(-1,3); i=np.frombuffer(BIN_,'<u4',e['i'],e['idx']).reshape(-1,3)
    return np.stack([v[:,0],-v[:,2],v[:,1]],1)*10,i
def mesh(name,v,f,mat=None,smooth=True):
    m=bpy.data.meshes.new(name); m.from_pydata(np.asarray(v).tolist(),[],[tuple(int(q) for q in x) for x in f]); m.validate(); m.update()
    if smooth: m.shade_smooth()
    o=bpy.data.objects.new(name,m); bpy.context.scene.collection.objects.link(o)
    if mat: m.materials.append(mat)
    return o
def apply(o):
    dg=bpy.context.evaluated_depsgraph_get(); m=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); old=o.data; o.modifiers.clear(); o.data=m; m.shade_smooth(); return o
def organ(k,mat=None,voxel=None,smooth=0,sub=0,filt=None):
    """voxel = remesh size (closes seams, evens the mesh), smooth = iterations, sub = subdivision."""
    v,f=raw(k)
    v2,inv=np.unique(v.round(4),axis=0,return_inverse=True); f=inv.reshape(-1)[f]; f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]
    if filt is not None: f=f[filt(v2)[f].all(1)]
    o=mesh(k,v2,f)
    if voxel: r=o.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=voxel
    if smooth: s=o.modifiers.new('s','SMOOTH'); s.iterations=smooth; s.factor=.5
    if sub: s=o.modifiers.new('u','SUBSURF'); s.levels=s.render_levels=sub
    apply(o); o.data.materials.clear()
    if mat: o.data.materials.append(mat)
    return o
def displace(o,strength,scale,kind='CLOUDS',depth=2,mid=.5):
    t=bpy.data.textures.new('t','CLOUDS' if kind=='CLOUDS' else kind); t.noise_scale=scale
    if kind=='CLOUDS': t.noise_depth=depth
    d=o.modifiers.new('d','DISPLACE'); d.texture=t; d.strength=strength; d.mid_level=mid; d.texture_coords='LOCAL'; return apply(o)
class NT:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.p=next(n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED'); s.co=s.n('ShaderNodeTexCoord')
    def n(s,typ,**kw):
        x=s.t.nodes.new(typ)
        for k,v in kw.items():
            if k in x.inputs: x.inputs[k].default_value=v
            else: setattr(x,k,v)
        return x
    def l(s,a,b): s.t.links.new(a,b)
    def noise(s,scale,detail=4,dist=0,rough=.55,vec=None):
        x=s.n('ShaderNodeTexNoise',Scale=scale,Detail=detail,Distortion=dist,Roughness=rough); s.l(vec or s.co.outputs['Object'],x.inputs['Vector']); return x.outputs['Fac']
    def ramp(s,fac,stops):
        r=s.n('ShaderNodeValToRGB'); e=r.color_ramp.elements
        while len(e)<len(stops): e.new(.5)
        for q,(p,c) in zip(e,stops): q.position=p; q.color=c if isinstance(c,tuple) else (c,c,c,1)
        s.l(fac,r.inputs[0]); return r.outputs[0]
    def mix(s,fac,a,b,mode='MIX'):
        m=s.n('ShaderNodeMix',data_type='RGBA',blend_type=mode); i=[x for x in m.inputs if x.type=='RGBA']; f=m.inputs[0]
        if isinstance(fac,(int,float)): f.default_value=fac
        else: s.l(fac,f)
        for q,x in zip(i,(a,b)):
            if isinstance(x,tuple): q.default_value=x
            else: s.l(x,q)
        return next(x for x in m.outputs if x.type=='RGBA')
    def math(s,op,a,b=None):
        m=s.n('ShaderNodeMath',operation=op)
        for i,x in enumerate((a,b)):
            if x is None: continue
            if isinstance(x,(int,float)): m.inputs[i].default_value=x
            else: s.l(x,m.inputs[i])
        return m.outputs[0]
    def veins(s,scale,width=.03,warp=.25,wscale=2.5):
        """branching vessel lines from warped voronoi edges, thinned out by noise"""
        w=s.n('ShaderNodeTexNoise',Scale=wscale*scale/3,Detail=3); s.l(s.co.outputs['Object'],w.inputs['Vector'])
        v=s.n('ShaderNodeVectorMath',operation='MULTIPLY_ADD'); s.l(w.outputs['Color'],v.inputs[0]); v.inputs[1].default_value=(warp*3/scale*2,)*3; s.l(s.co.outputs['Object'],v.inputs[2])
        x=s.n('ShaderNodeTexVoronoi',feature='DISTANCE_TO_EDGE',Scale=scale); s.l(v.outputs[0],x.inputs['Vector'])
        wd=s.math('MULTIPLY',s.ramp(s.noise(scale*.6,2),[(.38,0.),(.68,1.)]),width)
        return s.math('SUBTRACT',1,s.math('SMOOTH_MIN' if 0 else 'MINIMUM',s.math('DIVIDE',x.outputs['Distance'],s.math('ADD',wd,.0008)),1))
    def bump(s,hs):
        nrm=None
        for h,st,di in hs:
            b=s.n('ShaderNodeBump',Strength=st,Distance=di); s.l(h,b.inputs['Height'])
            if nrm: s.l(nrm,b.inputs['Normal'])
            nrm=b.outputs[0]
        s.l(nrm,s.p.inputs['Normal']); s.l(nrm,s.p.inputs['Coat Normal'])
def tissue(name,c1,c2,vein=None,vs=2.2,vw=.03,spots=None,sss=.35,rad=(1,.25,.12),scl=.12,rough=.42,coat=.7,bs=14,bst=.25,cav=None,fine=60,vein2=None):
    m=NT(name); c=m.ramp(m.noise(2.2,5,.3),[(.32,col(c1)),(.68,col(c2))])
    if spots: c=m.mix(m.ramp(m.noise(26,3),[(.55,0.),(.75,.55)]),c,col(spots))
    hs=[(m.noise(bs,5,.4),bst,.05),(m.noise(fine,3),bst*.5,.012)]
    if vein2: k=m.veins(vs*2.6,vw*1.5); c=m.mix(m.math('MULTIPLY',k,.55),c,col(vein2))
    if vein: k=m.veins(vs,vw); c=m.mix(m.math('MULTIPLY',k,.85),c,col(vein)); hs.append((k,.35,.03))
    if cav: g=m.n('ShaderNodeNewGeometry'); c=m.mix(m.ramp(g.outputs['Pointiness'],[(.40,1.),(.50,0.)]),c,col(cav))
    m.l(c,m.p.inputs['Base Color']); m.bump(hs)
    p=m.p.inputs; p['Subsurface Weight'].default_value=sss; p['Subsurface Radius'].default_value=rad; p['Subsurface Scale'].default_value=scl
    m.l(m.ramp(m.noise(9,3),[(.3,rough-.12),(.7,rough+.12)]),p['Roughness']); p['Coat Weight'].default_value=coat; p['Coat Roughness'].default_value=.12; p['Specular IOR Level'].default_value=.5
    return m.m
def glass(name='glass',rough=0,ior=1.45,tint=(1,1,1,1)):
    m=NT(name); p=m.p.inputs; p['Transmission Weight'].default_value=1; p['Roughness'].default_value=rough; p['IOR'].default_value=ior; p['Base Color'].default_value=tint; return m.m
def light(loc,to,size,power,c=(1,1,1),name='L',sy=None):
    d=bpy.data.lights.new(name,'AREA'); d.size=size; d.energy=power; d.color=c
    if sy: d.shape='RECTANGLE'; d.size_y=sy
    o=bpy.data.objects.new(name,d); bpy.context.scene.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def cam(lens=50,fstop=None):
    d=bpy.data.cameras.new('C'); o=bpy.data.objects.new('C',d); bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera=o; d.lens=lens; d.sensor_fit='VERTICAL'; d.sensor_height=36
    if fstop: d.dof.use_dof=True; d.dof.aperture_fstop=fstop
    d.clip_start=.01; return o
def aim(o,loc,to,roll=0,focus=None):
    loc,to=Vector(loc),Vector(to); q=(to-loc).to_track_quat('-Z','Y'); o.location=loc; o.rotation_euler=(q.to_matrix()@Matrix.Rotation(roll,3,'Z')).to_euler()
    o.data.dof.focus_distance=focus or (to-loc).length
def world(top,bot,k=1):
    """soft studio gradient seen by the camera, dim to the objects"""
    w=bpy.data.worlds.new('W'); bpy.context.scene.world=w; w.use_nodes=True; t=w.node_tree; bg=t.nodes['Background']
    co=t.nodes.new('ShaderNodeTexCoord'); g=t.nodes.new('ShaderNodeTexGradient'); g.gradient_type='SPHERICAL'; mp=t.nodes.new('ShaderNodeMapping'); mp.inputs['Location'].default_value=(-.5,-.55,0)
    t.links.new(co.outputs['Window'],mp.inputs[0]); t.links.new(mp.outputs[0],g.inputs[0]); r=t.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color=col(bot); r.color_ramp.elements[0].position=.25; r.color_ramp.elements[1].color=col(top); r.color_ramp.elements[1].position=1
    t.links.new(g.outputs[1],r.inputs[0]); t.links.new(r.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=k; return w
def shot(path,w=540,h=960,spp=24):
    s=bpy.context.scene; s.render.resolution_x=w; s.render.resolution_y=h; s.cycles.samples=spp; s.render.filepath=path; bpy.ops.render.render(write_still=True)
def ease(x): x=min(1,max(0,x)); return x*x*(3-2*x)
