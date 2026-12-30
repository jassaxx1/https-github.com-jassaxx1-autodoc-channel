"""Sets for the realistic Shorts. Each set function builds a scene and returns f(t) that poses it; t = seconds into the shot."""
from lib import *
import bmesh
R=random.Random(7); SELF=True
def rnd(i,s=0): return random.Random(i*7919+s*104729+13).random()
def lerp(a,b,u): return a+(b-a)*u
def seg(t,a,b): return ease((t-a)/(b-a))
def L3(a,b,u): return tuple(lerp(x,y,u) for x,y in zip(a,b))
def clear(name,tint,ior=1.33,rough=0,sh=.85):
    """glass or liquid that lets the light through to what is behind it"""
    m=NT(name); p=m.p.inputs; p['Transmission Weight'].default_value=1; p['Roughness'].default_value=rough; p['IOR'].default_value=ior; p['Base Color'].default_value=tint
    lp=m.n('ShaderNodeLightPath'); tr=m.n('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=tuple(1-(1-x)*(1-sh)*1.2 for x in tint[:3])+(1,)
    mx=m.n('ShaderNodeMixShader'); m.l(lp.outputs['Is Shadow Ray'],mx.inputs[0]); m.l(m.p.outputs[0],mx.inputs[1]); m.l(tr.outputs[0],mx.inputs[2]); m.l(mx.outputs[0],next(n for n in m.t.nodes if n.type=='OUTPUT_MATERIAL').inputs[0]); return m.m
def tinted(name,tint,gl=.5):
    """see-through coloured liquid without lens effects: colour once, on the way in"""
    m=NT(name); t=m.n('ShaderNodeBsdfTransparent'); g=m.n('ShaderNodeNewGeometry'); m.l(m.mix(g.outputs['Backfacing'],tint,(1,1,1,1)),t.inputs[0]); gs=m.n('ShaderNodeBsdfGlossy',Roughness=.06); fr_=m.n('ShaderNodeFresnel',IOR=1.33); mx=m.n('ShaderNodeMixShader')
    m.l(m.math('MULTIPLY',fr_.outputs[0],m.math('SUBTRACT',1,g.outputs['Backfacing'])),mx.inputs[0]); m.l(t.outputs[0],mx.inputs[1]); m.l(gs.outputs[0],mx.inputs[2]); m.l(mx.outputs[0],next(n for n in m.t.nodes if n.type=='OUTPUT_MATERIAL').inputs[0]); return m.m
def froth():
    m=NT('froth'); p=m.p.inputs; p['Base Color'].default_value=(1,.80,.60,1); p['Roughness'].default_value=.12; p['Transmission Weight'].default_value=.0;  p['Coat Weight'].default_value=1; p['Alpha'].default_value=.38; return m.m
def plain(name,c,rough=.5,metal=0,sss=0,coat=0,emit=0):
    m=NT(name); p=m.p.inputs; p['Base Color'].default_value=col(c); p['Roughness'].default_value=rough; p['Metallic'].default_value=metal; p['Subsurface Weight'].default_value=sss; p['Subsurface Scale'].default_value=.1; p['Coat Weight'].default_value=coat
    if emit: p['Emission Color'].default_value=col(c); p['Emission Strength'].default_value=emit
    return m.m
def lathe(name,prof,mat,n=96,cap=True):
    v=[(r*math.cos(2*math.pi*j/n),r*math.sin(2*math.pi*j/n),z) for r,z in prof for j in range(n)]; f=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(prof)-1) for j in range(n)]
    return mesh(name,v,f,mat)
def ball(name,mat,r=1,seg_=24):
    me=bpy.data.meshes.new(name); b=bmesh.new(); bmesh.ops.create_uvsphere(b,u_segments=seg_,v_segments=seg_//2,radius=r); b.to_mesh(me); b.free(); me.shade_smooth(); me.materials.append(mat); return me
class Many:
    """many copies of one mesh, placed every frame"""
    def __init__(s,me,n):
        s.o=[]
        for i in range(n):
            o=bpy.data.objects.new(me.name+str(i),me); bpy.context.scene.collection.objects.link(o); s.o.append(o)
    def put(s,i,p,k,rot=None):
        o=s.o[i]; o.location=p; o.scale=(k,k,k) if isinstance(k,(int,float)) else k
        if rot: o.rotation_euler=rot
        h=(k if isinstance(k,(int,float)) else k[0])<=1e-5
        if o.hide_render!=h: o.hide_render=h
SKIN=dict(c1='c98274',c2='b05a50')
def studio(top='2c7486',bot='04121a',k=1,c=(0,0,11)):
    x,y,z=c; light((x-4,y-6,z+5),c,3,900*k,(1,.95,.9)); light((x+5,y-4,z+1),c,2,350*k,(.75,.85,1)); light((x+2,y+5,z+3),c,3,700*k,(1,.7,.55)); light((x,y-7,z-4),c,4,120*k); world(top,bot,.6)
# ---------------------------------------------------------------- champagne glasses
def fr(z): return .13+.20*math.sin(math.pi*min(1,.10+z*.36))   # inside radius of the flute at height z (0..1.9)
def flute(x=0,level=1.45,fizz=1,y=0,nb=170,seed=0,foam=240):
    gl=clear('glass',(1,1,1,1),1.45,0,.95); lq=clear('champagne',(1,.66,.20,1),1.34,0,.9)
    H=1.95; zs=[i/40*H for i in range(41)]
    out=[(.004,-1.02),(.40,-1.02),(.42,-1.005),(.40,-.99),(.10,-.965),(.035,-.90),(.028,-.5),(.032,-.12),(.09,-.06)]+[(fr(z)+.022,z) for z in zs]+[(fr(H)+.011,H+.012)]+[(fr(z),z) for z in zs[::-1]]+[(.004,-.002)]
    g=lathe('flute',out,gl); lp=[(.004,.012)]+[(fr(z)-.004,z) for z in np.linspace(.02,level,36)]+[(fr(level)-.03,level-.006),(.004,level-.008)]
    w=lathe('wine',lp,lq); air=ball('air',clear('air',(1,1,1,1),1/1.34*1.0,0,.98),1,16); fm=ball('foam',froth(),1,14)
    A=Many(air,nb if fizz else 0); F=Many(fm,foam if fizz else 0)
    for o in [g,w]+A.o+F.o: o.location.x+=x
    def f(t):
        for i in range(len(A.o)):
            s=i+seed*999; lane=i%9; T=1.1+.9*rnd(s,1); u=((t+8)/T+rnd(s,2))%1; z=.03+u**1.25*(level-.04); a=2*math.pi*(rnd(lane,3) if i%3 else rnd(s,4)); q=(rnd(lane,5)*.8 if i%3 else rnd(s,6)*.92)
            r=q*(fr(z)-.03); A.put(i,(x+r*math.cos(a)+.006*math.sin(t*9+i),y+r*math.sin(a),z),.006+.013*u+.004*rnd(s,7))
        for i in range(len(F.o)):
            s=i+seed*999; a=2*math.pi*rnd(s,8); e=i%2; r=(1-.13*rnd(s,9)**2 if e else math.sqrt(rnd(s,9)))*(fr(level)-.022); life=((t+5)/(.5+rnd(s,10))+rnd(s,11))%1
            F.put(i,(x+r*math.cos(a),y+r*math.sin(a),level+.004),(.010+.018*rnd(s,12))*min(1,life*6)*(1 if life<.93 else .001))
    return f
def bokeh(n=46,y=9,z0=0,spread=5,cs=('ffb45a','ffd9a0','ff7a4a','ffe9c8'),e=9):
    ms=[ball('bk'+c,plain('bk'+c,c,emit=e),1,16) for c in cs]
    for i in range(n):
        o=bpy.data.objects.new('b',ms[i%len(ms)]); bpy.context.scene.collection.objects.link(o); o.location=((rnd(i,20)-.5)*spread*1.5,y+rnd(i,21)*5,z0+(rnd(i,22)-.5)*spread*2.2); o.scale=(.05+.05*rnd(i,23),)*3
def table(c='2a120c',z=-1.03):
    m=NT('wood'); w=m.n('ShaderNodeTexWave',Scale=.8,Distortion=6,Detail=4); w.inputs['Detail Scale'].default_value=1.5; mp=m.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(4,.35,1); m.l(m.co.outputs['Object'],mp.inputs[0]); m.l(mp.outputs[0],w.inputs['Vector']); m.l(m.ramp(w.outputs['Color'],[(0,col(c)),(1,col('6a3a20'))]),m.p.inputs['Base Color']); m.p.inputs['Roughness'].default_value=.28; m.p.inputs['Coat Weight'].default_value=.4
    return mesh('table',[(-20,-9,z),(20,-9,z),(20,14,z),(-20,14,z)],[(0,1,2,3)],m.m,False)
def card(k=1):
    m=NT('glow'); g=m.n('ShaderNodeTexGradient',gradient_type='SPHERICAL'); mp=m.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.42,1,.36); m.l(m.co.outputs['Object'],mp.inputs[0]); m.l(mp.outputs[0],g.inputs[0]); c=m.ramp(g.outputs[1],[(0,(.004,.0015,.001,1)),(.45,(.10,.035,.012,1)),(1,(.85,.42,.13,1))]); e=m.n('ShaderNodeEmission',Strength=2.6*k); m.l(c,e.inputs[0]); m.l(e.outputs[0],next(n for n in m.t.nodes if n.type=='OUTPUT_MATERIAL').inputs[0])
    o=mesh('card',[(-9,0,-6),(9,0,-6),(9,0,8),(-9,0,8)],[(0,1,2,3)],m.m,False); o.location=(0,6.5,1.1)
def bar(k=1):
    world('3a1c14','0a0403',.8); light((-3,-2.5,4),(0,0,.6),1.6,190*k,(1,.93,.85)); light((3,1.5,2.5),(0,0,.6),1.2,90*k,(1,.75,.5)); card(k); light((-2.2,.5,1),(0,0,.7),.35,45*k,(.8,.9,1),sy=2.5)
def s_flute(mode):
    bar(); table(); bokeh(y=4.5,spread=4); c=cam(70,2.2 if mode!='two' else 3.2)
    if mode=='hero':
        f=flute(nb=210)
        def g(t): f(t); u=t/1.75; aim(c,L3((.5,-5.4,1.6),(.12,-3.3,1.55),ease(.15+.85*u)),L3((0,0,.75),(0,0,1.12),u),.03*(1-u))
    elif mode=='two':
        a=flute(-.52,seed=1); b=flute(.52,fizz=0)
        def g(t):
            a(t); k=seg(t,3.3,4.2); aim(c,L3((-.35,-7.6,1.6),(.3,-6.8,1.45),ease(t/5.7)),L3((-.04,0,.55),(.05,0,.58),ease(t/5.7)))
    elif mode=='macro':
        f=flute(nb=330)
        def g(t): f(t+3); aim(c,(.05,-1.55,lerp(.55,.95,t/1.3)),(0,0,lerp(.62,1.08,t/1.3)))
    return g
# ---------------------------------------------------------------- tubes seen from inside
def tube(mat,rad,length=16,nz=520,na=128,name='tube'):
    return mesh(name,rad(nz,na,length),[(i*na+j,i*na+(j+1)%na,(i+1)*na+(j+1)%na,(i+1)*na+j) for i in range(nz-1) for j in range(na)],mat)
def mid(y): return .55*math.sin(y*.42)-.55*math.sin(0),.40*math.sin(y*.31+1)-.40*math.sin(1)
def rings(kind):
    def f(nz,na,L):
        V=[]
        for i in range(nz):
            y=i/(nz-1)*L; mx,mz=mid(y)
            for j in range(na):
                a=2*math.pi*j/na
                if kind=='gut':
                    w=y*4.6+.7*math.sin(a+y*.8)+.45*math.sin(2*a-y*1.3); d=.30*max(0,math.cos(w))**5*(.65+.35*math.sin(a*1+y*2.1)); r=1.0+.05*math.sin(3*a+y)-d
                elif kind=='throat': r=.95-.16*max(0,math.cos(6*a+.8*math.sin(y*.7)))**2-.06*math.sin(y*3)-.05*math.sin(3*a+y*1.7)
                else: r=1.0+.035*math.sin(3*a+y*1.1)+.03*math.sin(y*2.3)
                V.append((mx+r*math.cos(a),y,mz+r*math.sin(a)))
        return V
    return f
def s_tunnel(kind,speed=2.2,bubbles=0,cells=0,gold=0,dur=2):
    m={'gut':lambda:tissue('g','d58a72','b8564a',vein='8a1a20',vs=2.6,vw=.03,bs=26,bst=.55,fine=70,coat=1,sss=.3),'throat':lambda:tissue('t','d98a80','b85a56',vein='8a1a20',vs=2.4,vw=.04,bs=12,bst=.35,coat=1),'blood':lambda:tissue('b','a8322c','7a1614',bs=7,bst=.25,coat=1,vein='5a0a0c',vs=2,vw=.03)}[kind]()
    tube(m,rings(kind)); world('1a0406','000000',.2); c=cam(24,None if kind!='blood' else 2.8)
    key=light((0,0,0),(0,1,0),.35,38 if kind!='blood' else 26,(1,.93,.86)); far=light((0,0,0),(0,1,0),.5,70,(1,.62,.42))
    B=Many(ball('air',clear('air',(1,1,1,1),1.18,0,.98),1,24),bubbles); G=Many(ball('gold',clear('gold',(1,.55,.06,1),1.25,0,.9),1,24),gold)
    pr=[(x,.5*math.sqrt(max(0,1-x*x))*(.207+2.0*x*x-1.12*x**4)) for x in np.linspace(0,1,20)]
    rb=lathe('rbc',[(max(x,.001),-z) for x,z in pr]+[(max(x,.001),z) for x,z in pr[::-1]],tissue('rbc','c41e1e','8e0c10',sss=.25,rough=.35,coat=.5,bs=6,bst=.1),40); rm=rb.data; bpy.data.objects.remove(rb); C=Many(rm,cells)
    def g(t):
        y0=1.2+t*speed; mx,mz=mid(y0); a=mid(y0+1.6); aim(c,(mx,y0,mz-.05),(a[0],y0+1.6,a[1]),.12*math.sin(t*1.1),focus=1.7)
        k=mid(y0+.15); key.location=(k[0]+.25,y0+.1,k[1]+.45); key.rotation_euler=c.rotation_euler; q=mid(y0+4.6); far.location=(q[0],y0+4.6,q[1]+.5); far.rotation_euler=(-1.4,0,0)
        def flow(M,s0,s1,v,R,seed,fl=None):
            for i in range(len(M.o)):
                u=((t*v*(.7+.6*rnd(i,seed)))/7+rnd(i,seed+1))%1; y=y0+.35+u*6.5; m_=mid(y); a=2*math.pi*rnd(i,seed+2); r=R*math.sqrt(.02+.98*rnd(i,seed+3)); r=max(r,.30 if u<.10 else 0)
                M.put(i,(m_[0]+r*math.cos(a),y,m_[1]+r*math.sin(a)),lerp(s0,s1,rnd(i,seed+4)**2),(i+t*.9*(rnd(i,3)+.3),i*2+t*.7,i*3) if fl else None)
        flow(B,.03,.13,2.4,.62,30); flow(C,.13,.19,3.0,.80,40,1); flow(G,.022,.07,2.7,.72,50)
    return g
# ---------------------------------------------------------------- organs
def torso(liver=True,gut=True):
    sto=tissue('sto','c98274','b05a50',vein='7a1420',vs=1.6,vw=.05,vein2='8e2a30',bs=10,bst=.3); bow=tissue('bow','d99a88','c4705f',vein='8a1a26',vs=3.2,vw=.045,vein2='a83a3a',bs=16,bst=.3); co=tissue('col','cf9a86','b87560',vein='7a1a22',vs=2.4,vw=.04,bs=9,bst=.35)
    fat=tissue('fat','dcae5a','c48a3c',sss=.5,rad=(1,.6,.25),bs=14,bst=.8,vein='a03a2a',vs=5,vw=.03)
    displace(organ('stomach',sto,voxel=.03,smooth=25),.05,.35); organ('esophagus',sto,sub=3); organ('duod',bow,sub=2)
    if gut: displace(organ('sbowel',bow,smooth=3,sub=2),.02,.18); organ('colon',co,voxel=.03,smooth=4)
    organ('pancreas',fat,sub=2)
    if liver: organ('liver',tissue('liv','6e2018','4e120e',spots='8a3426',sss=.2,bs=30,bst=.12,rough=.3),voxel=.035,smooth=6); organ('gall',tissue('gal','3f5a2a','2c4420',vein='5a2a1a'),sub=2)
def s_organs(path):
    torso(); studio(); c=cam(60)
    P={'stomach':(((1.5,-6.6,12.3),(.35,-.3,11.45)),((.9,-4.4,11.9),(.42,-.3,11.5))),'gut':(((.8,-5.6,11.2),(.2,-.3,10.8)),((-.1,-3.7,10.1),(.05,-.4,10.05))),'side':(((-3.2,-6.4,12.0),(.1,-.3,11.0)),((-1.2,-6.0,11.6),(.15,-.3,11.1)))}[path[0]]
    def g(t): u=ease(.1+.9*t/path[1]); aim(c,L3(P[0][0],P[1][0],u),L3(P[0][1],P[1][1],u))
    return g
_cut=None
def s_cut(mode,dur):
    """stomach cut open: folds inside, champagne, bubbles"""
    out=organ('stomach',None,voxel=.03,smooth=25); me=out.data; n=len(me.vertices); co=np.empty(n*3,'f4'); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); no=np.empty(n*3,'f4'); me.vertices.foreach_get('normal',no); no=no.reshape(-1,3); F=[tuple(p.vertices) for p in me.polygons]
    ctr=(co.min(0)+co.max(0))/2; lo,hi=co.min(0),co.max(0)
    from mathutils import noise
    def ruga(p):
        q=Vector((p[0]*1.5+p[2]*.9,p[1]*3.4,p[2]*2.2-p[0]*1.3)); w=noise.noise(Vector(p)*1.3); a=abs(noise.noise(Vector((q.x*.8+w,q.y*1.0,q.z*2.0)))); return .10*max(0,1-a*4.2)**1.5
    from mathutils.bvhtree import BVHTree
    bt=BVHTree.FromPolygons([tuple(p) for p in co],F); th=[]
    for p,q in zip(co,no):
        h=bt.ray_cast(Vector(p)-Vector(q)*.01,-Vector(q)); th.append(min(h[3] or .3,1.2) if h[0] is not None else .3)
    th=np.array(th); wall=np.minimum(.05,.14*th); inn=co-no*np.minimum(wall+np.array([ruga(p) for p in co]),.24*th)[:,None]
    fl=tissue('serosa','c98274','b05a50',vein='7a1420',vs=1.6,vw=.05,bs=10,bst=.3); lin=tissue('lining','d8806a','b84a40',vein='8a1a1e',vs=3.5,vw=.03,bs=24,bst=.5,coat=1,sss=.35); rim=tissue('rim','e0a090','a8483e',bs=30,bst=.3,coat=.8)
    fc=[tuple(reversed(f)) for f in F]; o=mesh('shell',np.concatenate([co,inn]),F+[tuple(i+n for i in f) for f in fc]); bpy.data.objects.remove(out)
    for m in(fl,lin,rim): o.data.materials.append(m)
    o.data.polygons.foreach_set('material_index',[0]*len(F)+[1]*len(F))
    yc=float(lo[1])
    from mathutils.bvhtree import BVHTree
    bo=BVHTree.FromPolygons([tuple(p) for p in co],F); gx=np.linspace(lo[0]-.4,hi[0]+.4,70); gz=np.linspace(lo[2]-.4,hi[2]+.4,80); Y=np.full((70,80),np.nan)
    for i,x in enumerate(gx):
        for j,z in enumerate(gz):
            a=bo.ray_cast(Vector((x,lo[1]-2,z)),Vector((0,1,0)))[0]; b=bo.ray_cast(Vector((x,hi[1]+2,z)),Vector((0,-1,0)))[0]
            if a is not None and b is not None and b.y-a.y>.25: Y[i,j]=lerp(a.y,b.y,.42)
    from scipy.ndimage import distance_transform_edt,gaussian_filter
    ix=distance_transform_edt(np.isnan(Y),return_distances=False,return_indices=True); Y=gaussian_filter(Y[tuple(ix)],3.0,mode='nearest')
    from scipy.ndimage import map_coordinates
    def YM(x,z): return map_coordinates(Y,[(np.asarray(x)-gx[0])/(gx[1]-gx[0]),(np.asarray(z)-gz[0])/(gz[1]-gz[0])],order=1,mode='nearest')
    def ym(x,z): return float(YM([x],[z])[0])
    def shear(o,sg):
        n_=len(o.data.vertices); q=np.empty(n_*3,'f4'); o.data.vertices.foreach_get('co',q); q=q.reshape(-1,3); q[:,1]+=sg*YM(q[:,0],q[:,2]); o.data.vertices.foreach_set('co',q.ravel()); o.data.update()
    def box(a,b,mat=None,n=64):
        # the cutting side is a fine grid, so the cut face can follow the curved surface
        V=[];f=[]; q=lambda k,i,j:k*(n+1)**2+i*(n+1)+j
        for y in(a[1],b[1]): V+=[(lerp(a[0],b[0],i/n),y,lerp(a[2],b[2],j/n)) for i in range(n+1) for j in range(n+1)]
        for i in range(n):
            for j in range(n): f+=[(q(0,i,j),q(0,i+1,j),q(0,i+1,j+1),q(0,i,j+1)),(q(1,i,j+1),q(1,i+1,j+1),q(1,i+1,j),q(1,i,j))]
            f+=[(q(0,i+1,0),q(0,i,0),q(1,i,0),q(1,i+1,0)),(q(0,i,n),q(0,i+1,n),q(1,i+1,n),q(1,i,n)),(q(0,0,i),q(0,0,i+1),q(1,0,i+1),q(1,0,i)),(q(0,n,i+1),q(0,n,i),q(1,n,i),q(1,n,i+1))]
        o=mesh('box',V,f,mat,False); b_=bmesh.new(); b_.from_mesh(o.data); bmesh.ops.recalc_face_normals(b_,faces=b_.faces); b_.to_mesh(o.data); b_.free(); return o
    def boo(o,b,op):
        m=o.modifiers.new('b','BOOLEAN'); m.object=b; m.operation=op; m.solver='EXACT'; m.use_self=SELF; m.use_hole_tolerant=SELF; m.material_mode='TRANSFER'; dg=bpy.context.evaluated_depsgraph_get(); nm=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data=nm; bpy.data.objects.remove(b)
    shear(o,-1); boo(o,box((lo[0]-.1,-9,lo[2]-.1),(hi[0]+.1,0,hi[2]+.1),rim),'DIFFERENCE'); shear(o,1)
    lev=float(lerp(lo[2],hi[2],.52)); lq=tinted('champ',(1,.74,.24,1))
    li=mesh('liq',co-no*(wall*1.15)[:,None],F,lq); shear(li,-1); boo(li,box((lo[0]-.1,-9,lo[2]-.1),(hi[0]+.1,.03,hi[2]+.1),lq),'DIFFERENCE'); shear(li,1); boo(li,box((lo[0]-1,lo[1]-1,lo[2]-1),(hi[0]+1,hi[1]+1,lev),lq),'INTERSECT')
    organ('esophagus',fl,sub=3); organ('duod',tissue('bow','d99a88','c4705f',vein='8a1a26',vs=3.2,vw=.045),sub=2); organ('sbowel',tissue('bw','d99a88','c4705f',vein='8a1a26',vs=3.2,vw=.045,bs=16,bst=.3),smooth=3,sub=1); organ('colon',tissue('cl','cf9a86','b87560',vein='7a1a22',vs=2.4,vw=.04,bs=9,bst=.35),voxel=.035,smooth=4)
    studio(c=(.5,0,11.4),k=.9); light((.4,-3,12.6),(.5,.2,11.2),1,90,(1,.95,.9)); c=cam(60)
    # points inside the cavity, for bubbles
    bv=BVHTree.FromPolygons([tuple(p) for p in inn],F); pts=[]; tops=[]; i=0
    while len(pts)<260 and i<60000:
        i+=1; ok=True; px,pz=lerp(lo[0],hi[0],rnd(i,60)),lerp(lo[2],lev,rnd(i,62)); p=Vector((px,ym(px,pz)+.06+.28*rnd(i,61)**1.5,pz)); zt=lev
        for d in((1,0,0),(-1,0,0),(0,1,0),(0,0,1),(0,0,-1)):
            h=bv.ray_cast(p,Vector(d))
            if h[0] is None or h[1].dot(Vector(d))<0 or h[3]<.05: ok=False; break
            if d==(0,0,1): zt=min(lev,h[0].z-.04)
        if ok: tops.append(zt); pts.append(p)
    surf=[p for p,z_ in zip(pts,tops) if z_>=lev-.001 and bv.ray_cast(Vector((p.x,p.y,lev)),Vector((0,1,0)))[0] is not None and bv.ray_cast(Vector((p.x,p.y,lev)),Vector((1,0,0)))[0] is not None and bv.ray_cast(Vector((p.x,p.y,lev)),Vector((-1,0,0)))[0] is not None]; B=Many(ball('air',clear('air',(1,.93,.75,1),1.12,0,.98),1,20),170); T=Many(ball('fo',froth(),1,18),420)
    def g(t):
        k={'fill':lambda:.35+.65*seg(t,0,1.2),'push':lambda:1,'fade':lambda:1-.93*seg(t,.3,2.6)}[mode]()
        for i in range(170):
            p=pts[i%len(pts)]; T_=.9+.8*rnd(i,70); u=(t/T_+rnd(i,71))%1; z=p.z+u*(tops[i%len(pts)]-p.z); B.put(i,(p.x+.012*math.sin(t*8+i),p.y,z),(.010+.024*rnd(i,72)*(.5+.5*u)) if i<170*k else 0)
        for i in range(420):
            p=surf[(i*7)%len(surf)]; l=(t/(.8+rnd(i,73))+rnd(i,74))%1; T.put(i,(p.x+(rnd(i,75)-.5)*.03,p.y+(rnd(i,78)-.3)*.12,lev+.005+.045*rnd(i,76)*k),(.009+.02*rnd(i,77)**2)*min(1,l*5) if i<420*k and l<.95 else 0)
        s=1+(.035*seg(t,.2,2) if mode=='fill' else .012*math.sin(t*3)); 
        for q in(o,li): q.scale=(s,s,s); q.location=tuple(float(x)*(1-s) for x in ctr)
        u=ease(.1+.9*t/dur); a,b={'fill':((.95,-5.3,12.4),(.68,-4.1,11.9)),'push':((.2,-4.4,12.0),(.8,-4.0,11.7)),'fade':((.7,-3.5,11.8),(.2,-4.7,12.0))}[mode]; aim(c,L3(a,b,u),(float(ctr[0])+.07,0,float(ctr[2])+.05))
    return g
# ---------------------------------------------------------------- villi (intestine lining, close up)
def s_villi(dur):
    v=[];f=[];n=20;m_=40
    for i in range(m_):
        u=i/(m_-1); u=u*1.12 if u<.7 else .784+.216*math.sin((u-.7)/.3*math.pi/2); r=(.115+.012*math.sin(u*9))*(1 if u<.8 else math.sqrt(max(0,1-((u-.8)/.2)**2)) if u<1 else 0) + (.05*(1-u*5) if u<.2 else 0); r=max(r,.002)
        for j in range(n): a=2*math.pi*j/n; v.append((r*math.cos(a)*1.2+.05*math.sin(u*3),r*math.sin(a)*.85,u*1.15))
    f=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(m_-1) for j in range(n)]
    vm=tissue('villi','e08a78','c4564c',vein='a01420',vs=7,vw=.05,sss=.55,scl=.15,bs=22,bst=.5,coat=1,rough=.35); o=mesh('v',v,f,vm); me=o.data; bpy.data.objects.remove(o); P=[]
    for y in range(38):
        for x in range(-17,18): P.append(((x+(y%2)*.5+(rnd(x+99*y,80)-.5)*.35)*.31,(y+(rnd(x+99*y,81)-.5)*.35)*.29,0))
    M=Many(me,len(P)); mesh('fl',[(-9,-3,.02),(9,-3,.02),(9,13,.02),(-9,13,.02)],[(0,1,2,3)],vm)
    G=Many(ball('gold',clear('gd',(1,.72,.18,1),1.25,0,.9),1,24),90); world('5a1c1c','180405',.6); light((-3,-1,5),(0,3,0),2,260,(1,.94,.88)); light((3,7,3),(0,3,.5),2.5,380,(1,.6,.42)); light((0,-2.5,2.2),(0,2,.5),1.2,50); c=cam(45,1.6)
    def g(t):
        for i,p in enumerate(P):
            s=.85+.4*rnd(i,82); w=.16*math.sin(t*2.2+p[0]*1.3+p[1]*.9)+.08*(rnd(i,83)-.5); M.put(i,p,(s,s,s*(.9+.3*rnd(i,84))),(w,.12*math.sin(t*1.7+p[1]),rnd(i,85)*6))
        for i in range(90):
            u=(t*.22*(.7+.6*rnd(i,86))+rnd(i,87))%1; G.put(i,(lerp(-3,3,u)+.2*math.sin(i+t),.3+6*rnd(i,88),lerp(1.75,1.0,((u*1.6+rnd(i,90))%1))+.1*math.sin(t*2+i)),.04+.09*rnd(i,89)**2)
        aim(c,L3((.3,-1.9,2.7),(-.1,-1.0,2.3),t/dur),L3((0,1.7,.95),(0,2.3,.9),t/dur),focus=3.4)
    return g
# ---------------------------------------------------------------- brain
def s_brain(dur,flip=0):
    br=tissue('brain','eaa793','d17a6c',vein='941420',vs=2.6,vw=.05,vein2='b02c34',bs=30,bst=.18,coat=.6,rough=.4,cav='7a1e22',sss=.3)
    v,_=raw('brain'); ct=(v.min(0)+v.max(0))/2; a=organ('brain',br,smooth=2); b=organ('stem',br,smooth=1); studio('2f4f86','050a18',.62,c=tuple(map(float,ct))); c=cam(60)
    def g(t): u=t/dur; th=lerp(-.95,-.35,u) if not flip else lerp(.5,1.05,u); d=lerp(5.2,4.6,ease(u)); aim(c,(ct[0]+d*math.sin(th),ct[1]-d*math.cos(th),ct[2]+lerp(.9,.6,u)),tuple(map(float,ct)))
    return g
# ---------------------------------------------------------------- food before drinks, and car keys
def rbox(a,b,mat,bev=.03,name='rb',seg_=4):
    x=[(p,q,r) for p in(a[0],b[0]) for q in(a[1],b[1]) for r in(a[2],b[2])]; o=mesh(name,x,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],mat); m=o.modifiers.new('b','BEVEL'); m.width=bev; m.segments=seg_; return apply(o)
def s_food(dur):
    bar(1.1); table(); bokeh(y=4.5,spread=4); f=flute(.16,y=.95); wd=table('8a5a30',-1.02); bpy.data.objects.remove(wd)
    bd=rbox((-1.35,-.75,-1.03),(.75,.75,-.93),None,.04); m=NT('board'); w=m.n('ShaderNodeTexWave',Scale=1.6,Distortion=5,Detail=4); mp=m.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.4,4,1); m.l(m.co.outputs['Object'],mp.inputs[0]); m.l(mp.outputs[0],w.inputs['Vector']); m.l(m.ramp(w.outputs['Color'],[(0,col('b07a42')),(1,col('dcab70'))]),m.p.inputs['Base Color']); m.p.inputs['Roughness'].default_value=.45; bd.data.materials.append(m.m)
    ch=tissue('cheese','f8c866','f0b044',sss=.35,rad=(1,.6,.3),scl=.15,bs=8,bst=.1,coat=.15,rough=.45,fine=40); z=-.93
    o=mesh('ch',[(-1.15,-.35,z),(.05,-.55,z),(-.05,.28,z),(-1.15,-.35,z+.02),(.05,-.55,z+.62),(-.05,.28,z+.62)],[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)],ch); rm=o.modifiers.new('r','REMESH'); rm.mode='VOXEL'; rm.voxel_size=.018; apply(o)
    for i,(x,y,zz,r) in enumerate([(-.35,-.52,.22,.10),(-.62,-.47,.12,.06),(.02,-.2,.35,.11),(-.12,-.56,.42,.07),(0,.08,.2,.07),(-.2,-.5,.1,.05),(-.5,-.2,.36,.08),(.03,-.38,.12,.05)]):
        b=bpy.data.objects.new('h',ball('h',ch,r,32)); bpy.context.scene.collection.objects.link(b); b.location=(x,y,z+zz); bpy.context.view_layer.update(); q=o.modifiers.new('b','BOOLEAN'); q.object=b; q.solver='EXACT'; apply(o); bpy.data.objects.remove(b)
    o.data.materials.clear(); o.data.materials.append(ch); gm=tissue('grape','5a1838','2e0a22',sss=.5,rad=(.8,.2,.3),bs=5,bst=.05,coat=.6,rough=.35,spots='8a5a78'); G=Many(ball('g',gm,1,32),22)
    for i in range(22):
        k=0 if i<11 else (1 if i<18 else 2); a=i*2.4; r=(.30,.19,.07)[k]*math.sqrt(.25+.75*rnd(i,91)); G.put(i,(.42+r*math.cos(a)*1.1,-.28+r*math.sin(a),z+.12+k*.17),(.125,.125,.14),(rnd(i,92),rnd(i,93),0))
    c=cam(60,2.8)
    def g(t): f(t); u=ease(.1+.9*t/dur); aim(c,L3((-.9,-7.3,1.8),(-.4,-6.5,1.3),u),L3((-.18,0,.05),(-.17,0,-.08),u),focus=lerp(7.2,6.4,u))
    return g
def s_keys(dur):
    bar(1.0); table(); bokeh(y=4.5,spread=4); f=flute(.30,level=.55,y=.9,nb=30,foam=0); bk=plain('fob','0c0d10',.35,0,0,.3); mt=plain('steel','c8ccd2',.18,1); gy=plain('btn','3a3d44',.5); z=-1.0
    parts=[rbox((-.33,-.20,z),(.33,.20,z+.13),bk,.06,'fob',8),rbox((.33,-.05,z+.045),(1.0,.05,z+.08),mt,.008),rbox((.30,-.11,z+.03),(.40,.11,z+.10),mt,.02)]
    for i in range(3): parts.append(rbox((-.20+i*.17,-.09,z+.125),(-.08+i*.17,.09,z+.142),gy,.015))
    for i in range(5): parts.append(rbox((.5+i*.1,-.075-.02*(i%2),z+.046),(.56+i*.1,-.03,z+.079),mt,.005))
    def ring(R_,r,mat,loc,rot):
        bpy.ops.mesh.primitive_torus_add(major_radius=R_,minor_radius=r,major_segments=64,minor_segments=14); o=bpy.context.object; o.data.shade_smooth(); o.data.materials.append(mat); o.location=loc; o.rotation_euler=rot; return o
    ring(.19,.014,mt,(-.47,.02,z+.04),(.12,.1,0)); ring(.06,.012,mt,(-.70,.05,z+.05),(1.2,0,.5)); parts2=rbox((-1.12,-.10,z),(-.72,.16,z+.05),plain('leather','7a1e1e',.5),.02)
    r=bpy.data.objects.new('grp',None); bpy.context.scene.collection.objects.link(r)
    for o in bpy.data.objects:
        if o.type=='MESH' and (o in parts or o.name.startswith('Torus') or o is parts2): o.parent=r
    r.location=(.02,-.35,0); r.rotation_euler=(0,0,-.35); c=cam(62,2.2)
    def g(t): f(t); u=ease(.1+.9*t/dur); aim(c,L3((-.25,-5.9,1.3),(.0,-4.9,.85),u),L3((.06,0,-.30),(.06,0,-.45),u),focus=lerp(5.9,4.9,u)-.25)
    return g
