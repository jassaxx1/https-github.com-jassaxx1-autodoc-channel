"""More sets: beating heart, breathing lungs, blinking eye, blood cells, cold water, skin."""
from sets import *
from mathutils import noise
BG=dict(teal=('2c7486','04121a'),blue=('2f4f86','050a18'),wine=('7a2440','14040a'),violet=('5a3a86','0c0618'),ice=('7fb4cc','0c2c40'),green=('2f7a5a','04140e'))
HEART=(.24,-.22,13.05)
def shape(o,fn):
    """keeps the rest pose and returns a function that moves every vertex"""
    n=len(o.data.vertices); a=np.empty(n*3,'f4'); o.data.vertices.foreach_get('co',a); a=a.reshape(-1,3).copy()
    def g(*k): o.data.vertices.foreach_set('co',fn(a,*k).astype('f4').ravel()); o.data.update()
    return g
def beat(t,bpm):
    u=(t*bpm/60)%1; return max(0,math.sin(math.pi*min(1,u/.16)))*.55+max(0,math.sin(math.pi*min(1,max(0,u-.16)/.30)))*1.0
def heart_parts(cold=0):
    mus=tissue('hm','a8382c','7e1f1a',vein='5a0c12',vs=2.2,vw=.035,bs=12,bst=.35,coat=.9,rough=.36,sss=.25); 
    # yellow fat along the grooves, like a real heart
    m=NT('hm2'); H=[]
    fat=tissue('hf','e6bc86','d49a62',vein='a83a2a',vs=5,vw=.04,sss=.45,rad=(1,.5,.25),bs=20,bst=.5,coat=.9); art=tissue('art','b0261c','8a1612',sss=.2,bs=20,bst=.1,coat=1); ao=tissue('ao','d98a78','c06656',vein='8a1a1e',vs=3,vw=.03,bs=14,bst=.2,coat=.8); ve=tissue('ve','5a4a78','46305a',bs=14,bst=.2,coat=.9,sss=.25)
    h=organ('ventricle',mus,voxel=.022,smooth=8); displace(h,.02,.12); at_=organ('atria',tissue('atr','b8503e','8e2c24',vein='6a1016',vs=4,vw=.04,bs=16,bst=.6,coat=.9),voxel=.022,smooth=5); co=organ('coronary',art,smooth=1)
    top=lambda v:v[:,2]>12.6; P=[h,at_,co]
    P.append(organ('o_aorta',ao,sub=2,filt=lambda v:(v[:,2]>13.0))); P.append(organ('o_pulmonary_vessels',ve,sub=2,filt=lambda v:(v[:,2]>12.8)&(v[:,2]<13.9)&(np.abs(v[:,0]-.2)<.75))); P.append(organ('o_vena_cava_superior',ve,sub=2))
    ap=np.array([.62,-.55,12.6]); hc=np.array([.2,-.15,13.2]); ax=(ap-hc)/np.linalg.norm(ap-hc)
    def sq(a,k):
        d=a-hc; h_=np.clip(d@ax,-.2,1.2); w=np.clip((h_+.12)/.35,0,1)[:,None]; w=w*w*(3-2*w); al=(d@ax)[:,None]*ax; rad=d-al; th=.10*k*np.clip(h_,0,1); c_,s_=np.cos(th)[:,None],np.sin(th)[:,None]
        rad2=rad*c_+np.cross(ax,rad)*s_; return hc+al*(1-.055*k*w)+rad2*(1-.075*k*w)+a*0
    G=[shape(o,sq) for o in P]
    return lambda k:[g(k) for g in G]
def s_heart(dur,bpm=66,bg='wine',a=((-1.0,-4.1,13.4),(.6,-3.3,13.2)),cold=0,rise=0):
    f=heart_parts(); studio(*BG[bg],k=.8 if not cold else .55,c=(.2,0,13)); 
    if cold: light((2.5,-3,14.5),(.2,0,13),2.5,260,(.45,.75,1)); light((-2.5,-3,12),(.2,0,13),2.5,160,(.45,.75,1))
    c=cam(60)
    def g(t):
        b=bpm+(rise*seg(t,0,dur*.6)); ph=t*bpm/60+(rise/60)*(t*seg(t,0,dur*.6)*.75); f(beat(ph,60)); u=ease(.08+.92*t/dur); aim(c,L3(a[0],a[1],u),L3((.24,0,13.05),(.32,0,13.0),u))
    return g
def lung(side,mat):
    """the model only has the airways of the lung, so its surface is wrapped around them, with the real fissures and room for the heart"""
    from scipy.spatial import ConvexHull
    v,_=raw('o_lung_'+side); v=v[v[:,2]>11.75]; sg=1 if side=='l' else -1; h=ConvexHull(v); o=mesh('lung_'+side,v,h.simplices); c=v.mean(0)
    m=o.modifiers.new('r','REMESH'); m.mode='VOXEL'; m.voxel_size=.035; s=o.modifiers.new('s','SMOOTH'); s.iterations=45; s.factor=.6; apply(o); n=len(o.data.vertices); a=np.empty(n*3,'f4'); no=a.copy(); o.data.vertices.foreach_get('co',a); o.data.vertices.foreach_get('normal',no); a=a.reshape(-1,3); a=a+no.reshape(-1,3)*.13
    d=a-np.array([.28,-.30,12.98]); q=np.sqrt((d[:,0]/.62)**2+(d[:,1]/.60)**2+(d[:,2]/.66)**2); k=np.clip(1-q,0,None)[:,None]; a=a+np.stack([np.full(n,sg*.75),np.full(n,.35),np.zeros(n)],1)*k*1.0
    a[:,0]=np.where(sg*a[:,0]<.10,sg*.10+(a[:,0]-sg*.10)*.15,a[:,0])
    def groove(nrm,p0,w=.030,dp=.075):
        nonlocal a; nrm=np.array(nrm)/np.linalg.norm(nrm); wob=.03*np.sin(a[:,0]*5+a[:,1]*3); e=np.exp(-(((a-np.array(p0))@nrm+wob)/w)**2)[:,None]; a=a-(no.reshape(-1,3))*e*dp
    groove((0,-.62,.78) if 0 else (0,.62,.78),(0,-.35,12.75)); 
    if side=='r': groove((0,-.05,1),(0,0,13.12))
    o.data.vertices.foreach_set('co',a.astype('f4').ravel()); o.data.update(); u=o.modifiers.new('u','SUBSURF'); u.levels=u.render_levels=1; apply(o); o.data.materials.clear(); o.data.materials.append(mat); return o
def s_lungs(dur,rate=16,bg='teal',gasp=None,heart=True,a=((-1.6,-7.4,13.4),(.9,-6.2,13.0))):
    lu=tissue('lung','e09a92','c8766e',vein='8e3a44',vs=5.5,vw=.035,vein2='b05a5e',spots='7a4a50',bs=22,bst=.30,coat=.75,rough=.42,sss=.4); P=[lung('l',lu),lung('r',lu)]
    tr=tissue('trach','e6c8b4','d09a88',vein='a03a3a',vs=4,vw=.03,bs=8,bst=.2,coat=.8); organ('o_trachea',tr,sub=2); organ('airway',tr,sub=1,filt=lambda v:np.abs(v[:,0])<.35)
    v,_=raw('o_trachea'); cx=float(v[:,0].mean()); 
    if heart: H=heart_parts()
    studio(*BG[bg],k=.95,c=(0,0,13)); c=cam(60); ctr=[np.array([.75,.1,13.2]),np.array([-.65,.1,13.0])]
    def mk(ct):
        def fn(a,k): s=np.array([1+.075*k,1+.11*k,1+.075*k]); q=ct+(a-ct)*s; q[:,2]-=.10*k*np.clip((14.2-a[:,2])/2.4,0,1); return q
        return fn
    G=[shape(o,mk(q)) for o,q in zip(P,ctr)]
    def g(t):
        k=gasp(t) if gasp else .5-.5*math.cos(t*2*math.pi*rate/60); [q(k) for q in G]
        if heart: H(beat(t,75))
        u=ease(.08+.92*t/dur); aim(c,L3(a[0],a[1],u),L3((0,0,13.15),(.02,0,13.05),u))
    return g
def s_eye(dur,blinks=(.5,)):
    """one eye, close up: iris, wet cornea, lids that close"""
    m=NT('sclera'); sp=m.n('ShaderNodeSeparateXYZ'); m.l(m.co.outputs['Object'],sp.inputs[0]); x,z=sp.outputs[0],sp.outputs[2]
    r=m.math('SQRT',m.math('ADD',m.math('MULTIPLY',x,x),m.math('MULTIPLY',z,z))); an=m.math('ARCTAN2',z,x)
    cb=m.n('ShaderNodeCombineXYZ'); m.l(m.math('MULTIPLY',an,9),cb.inputs[0]); m.l(m.math('MULTIPLY',r,2.2),cb.inputs[1]); fib=m.noise(3.2,5,.6,.65,cb.outputs[0])
    iris=m.mix(m.ramp(fib,[(.33,0.),(.66,1.)]),col('1d3f4e'),col('8fb8a8')); gold=m.mix(m.ramp(r,[(.17,1.),(.30,0.)]),iris,m.mix(m.ramp(fib,[(.35,0.),(.6,1.)]),col('5a3a16'),col('c08a3e'))); iris=m.mix(m.ramp(r,[(.36,0.),(.435,1.)]),gold,col('0c1a20'))
    scl=m.mix(m.ramp(r,[(.55,.05),(1.,.9)]),col('efe6de'),col('e6b8a8')); v=m.veins(3.4,.022,.5); scl=m.mix(m.math('MULTIPLY',v,m.ramp(r,[(.5,.0),(.85,.8)])),scl,col('b8322c')); c=m.mix(m.ramp(r,[(.425,0.),(.455,1.)]),iris,scl); c=m.mix(m.ramp(r,[(.158,0.),(.172,1.)]),col('020203'),c); m.l(c,m.p.inputs['Base Color'])
    m.p.inputs['Roughness'].default_value=.25; m.p.inputs['Subsurface Weight'].default_value=.12; m.p.inputs['Subsurface Scale'].default_value=.05; m.p.inputs['Coat Weight'].default_value=1; m.p.inputs['Coat Roughness'].default_value=.02
    eb=bpy.data.objects.new('eye',ball('eye',m.m,1,128)); bpy.context.scene.collection.objects.link(eb); cor=ball('cor',clear('cornea',(1,1,1,1),1.12,0,1),.50,64); co=bpy.data.objects.new('cor',cor); bpy.context.scene.collection.objects.link(co); co.location=(0,-.66,0); co.scale=(1,.86,1); co.parent=eb
    # lids + surrounding skin: a sheet with an almond opening, wrapped on the ball
    sk=tissue('skin','e2ab90','cf8e74',vein=None,bs=22,bst=.35,fine=95,coat=.18,rough=.48,sss=.45,rad=(1,.35,.2),scl=.10,spots='b87058'); NU,NV=150,60; F=[];V0=[]
    def lid(sg,k):
        # u along the eye (-1..1 = corners), v from the lid edge outward
        V=np.zeros(((NU+1)*(NV+1),3)); U=np.linspace(-2.6,2.6,NU+1); VV=np.linspace(0,1,NV+1)**1.5
        X,Q=np.meshgrid(U,VV,indexing='ij'); inn=np.clip(1-(X/1.02)**2,0,1); 
        e=(.60*inn**.75 if sg>0 else -.40*inn**.85); e=e*(1-k)+(-.30*inn**.85)*k+(.012*sg); z=e+sg*Q*2.6; x=X
        rr=np.sqrt(x*x+np.minimum(np.abs(z),1.05)**2); base=-np.sqrt(np.clip(1.05**2-np.minimum(rr,1.03)**2,0,None)); far=.20-.10*np.cos(np.clip(x,-3,3)*.8)+.10*np.abs(x)-.22*np.clip((z*sg-.9),0,2)*(1 if sg>0 else .25); w=np.clip((rr-.72)/.45,0,1); w=w*w*(3-2*w); y=base*(1-w)+(far-.25)*w
        th=.085*np.exp(-(Q*2.6/.10)**2); y=y-.055-.0*th; y=y+.075*(Q<1e-9)
        cr=(.34 if sg>0 else .25)*(1-.75*k*(sg>0)); y=y+(.075 if sg>0 else .035)*np.exp(-((Q*2.6-cr)/.035)**2)*np.clip(inn*1.6,0,1)*(1-.8*k*(sg>0)); return np.stack([x,y,z],-1).reshape(-1,3)
    fc=[(i*(NV+1)+j,(i+1)*(NV+1)+j,(i+1)*(NV+1)+j+1,i*(NV+1)+j+1) for i in range(NU) for j in range(NV)]; up=mesh('up',lid(1,0),fc,sk); lo=mesh('lo',lid(-1,0),[f[::-1] for f in fc],sk); [q.modifiers.new('s','SOLIDIFY') for q in()]
    # lashes
    hair=plain('lash','120a08',.4); R_=random.Random(5); rows=[]
    for sg,n in((1,120),(-1,70)):
        cu=bpy.data.curves.new('l','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.0085; cu.bevel_resolution=1; cu.use_fill_caps=True; o=bpy.data.objects.new('lash',cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(hair); X=[]
        for i in range(n):
            u=lerp(-.97,.97,(i+R_.random())/n); X.append((u,R_.uniform(.8,1.15)*(.42 if sg>0 else .20)*(.65+.5*max(0,.5+u*.5)),R_.uniform(-.10,.10))); s=cu.splines.new('POLY'); s.points.add(6)
            for q in range(7): s.points[q].radius=1-.85*q/6
        rows.append((sg,cu,X))
    def lashes(k):
        for sg,cu,X in rows:
            kk=k if sg>0 else k*0
            for (u,L,tw),s in zip(X,cu.splines):
                inn=max(0,1-(u/1.02)**2); z=(.60*inn**.75 if sg>0 else -.40*inn**.85)*(1-kk)+(-.30*inn**.85)*kk+.012*sg; r=min(1.03,math.hypot(u,z)); y=-math.sqrt(max(0,1.05**2-r*r))-.05
                w=max(0,min(1,(r-.72)/.45)); w=w*w*(3-2*w); y=y*(1-w)+(.10*abs(u)-.1)*w-.02
                for q in range(7):
                    a=q/6; s.points[q].co=(u+(u*.32+tw)*L*a,y-L*(a*.95-.25*a*a),z+sg*L*(-.12*a*(1-3*kk*(sg>0)) +(.85-1.5*kk*(sg>0))*a*a),1)
    U_,Lw=shape(up,lambda a,k:lid(1,k)),shape(lo,lambda a,k:lid(-1,k*.0)); world('c89a86','4a2a24',.5); light((-2.2,-4.5,2.8),(0,-1,0),1.3,150,(1,.96,.9)); light((3,-4,.5),(0,-1,0),2,60,(.8,.9,1)); light((0,-5,-2.5),(0,-1,0),2,28,(1,.85,.75)); c=cam(70,3.5)
    def g(t):
        k=0
        for b in blinks: d=t-b; k=max(k,ease(d/.09) if 0<=d<.10 else (1-ease((d-.13)/.17) if .10<=d<.32 else 0))
        U_(k); Lw(k); lashes(k); eb.rotation_euler=(.03*math.sin(t*1.7)-.12*k,0,.07*math.sin(math.floor(t*1.6)*2.1)); u=t/dur; aim(c,L3((.35,-7.2,.25),(.1,-5.9,.12),ease(u)),(0,-.9,.06),focus=lerp(6.35,5.05,ease(u)))
    return g

def s_cells(dur,n=170,cam_=((0,-6.5,.2),(.5,-4.6,.1)),bg='wine',fall=0):
    """red blood cells tumbling in the light"""
    pr=[(x,.5*math.sqrt(max(0,1-x*x))*(.207+2.0*x*x-1.12*x**4)) for x in np.linspace(0,1,24)]; rb=lathe('rbc',[(max(x,.001),-z) for x,z in pr]+[(max(x,.001),z) for x,z in pr[::-1]],tissue('rbc','c4201e','8e0c10',sss=.35,rough=.48,coat=.28,bs=9,bst=.3),56); me=rb.data; bpy.data.objects.remove(rb); C=Many(me,n); studio(*BG[bg],k=.9,c=(0,0,0)); c=cam(50,2.0)
    def g(t):
        for i in range(n):
            y=lerp(-3.4,9,rnd(i,1)**1.0); w=1.0+.30*(y+4.5); s=.34*(.85+.3*rnd(i,4)); z=((rnd(i,3)+t*(.05+.05*rnd(i,5))*(1+fall))%1-.5)*3.9*w; x=(rnd(i,2)-.5)*2.3*w+.15*math.sin(t*.8+i)
            if i==0: x,y,z,s=.02,-.2,.05+.05*math.sin(t*1.5),.62
            elif abs(y+.2)<1.6 and math.hypot(x,z)<1.15: x+=1.3*(1 if x>0 else -1)
            C.put(i,(x,y,z),s,(.62+.22*math.sin(t*.9),.45+.15*t,t*.3) if i==0 else (1.15+t*.35+i*1.7,.35+t*(.2+.3*rnd(i,6)),i*2.1+t*.3))
        u=ease(.08+.92*t/dur); aim(c,L3(cam_[0],cam_[1],u),(0,-.2,0),focus=lerp(6.1,4.3,u))
    return g
def s_water(dur,mode='above'):
    """a hole in the ice: dark cold water, broken ice, winter light"""
    m=NT('ice'); c=m.ramp(m.noise(1.3,6,.8),[(.35,col('7fb2c8')),(.65,col('eaf6fb'))]); m.l(c,m.p.inputs['Base Color']); m.p.inputs['Subsurface Weight'].default_value=.6; m.p.inputs['Subsurface Radius'].default_value=(.3,.6,1); m.p.inputs['Subsurface Scale'].default_value=.35; m.p.inputs['Roughness'].default_value=.22; m.p.inputs['Coat Weight'].default_value=.8; m.bump([(m.noise(5,6,.5),.5,.06),(m.noise(26,4),.25,.02)])
    w=NT('water'); p=w.p.inputs; p['Base Color'].default_value=col('062a38'); p['Roughness'].default_value=.04; p['IOR'].default_value=1.33; p['Specular IOR Level'].default_value=.8; n=150; gx=np.linspace(-7,7,n); gy=np.linspace(-6,16,n); X,Y_=np.meshgrid(gx,gy,indexing='ij'); f=[(i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1) for i in range(n-1) for j in range(n-1)]
    sea=mesh('sea',np.stack([X,Y_,X*0],-1).reshape(-1,3),f,w.m); w.bump([(w.noise(3.5,4,.6),.25,.05)])
    def wave(x,y,t): return .055*np.sin(1.7*x+.8*y+2.1*t)+.04*np.sin(-1.1*x+2.3*y+2.9*t)+.022*np.sin(4.1*x-2.7*y+4.2*t)+.015*np.sin(6.3*x+5.1*y-5*t)
    S=shape(sea,lambda a,t:np.stack([a[:,0],a[:,1],wave(a[:,0],a[:,1],t)],1)); P=[]
    for i in range(46):
        q=2*math.pi*rnd(i,1); R0=(1.7+4.5*rnd(i,2)) if i<40 else .8+.6*rnd(i,2); x,y=R0*math.cos(q)*.95,1.3+R0*math.sin(q)*1.5; k=rnd(i,3); sz=.28+.75*k*(R0/4); nn=6+int(4*rnd(i,4)); V=[]
        for lv,(h,sc) in enumerate(((-.22,.86),(.16,1.0),(.22,.93))):
            for a in range(nn): b=2*math.pi*a/nn; rr=sz*(.72+.5*rnd(i*31+a,5))*sc; V.append((rr*math.cos(b),rr*math.sin(b),h*(1+.35*rnd(i*31+a,6))))
        F_=[tuple(range(nn))[::-1]]+[(l*nn+a,l*nn+(a+1)%nn,(l+1)*nn+(a+1)%nn,(l+1)*nn+a) for l in(0,1) for a in range(nn)]+[tuple(range(2*nn,3*nn))]; o=mesh('fl',V,F_,m.m); u=o.modifiers.new('r','REMESH'); u.mode='VOXEL'; u.voxel_size=.035; z=o.modifiers.new('s','SMOOTH'); z.iterations=3; displace(apply(o),.05,.25); P.append((o,x,y,i))
    # snowy shore with a tree line far behind
    sn=tissue('snow','f2f8fc','d6e6f0',sss=.7,rad=(.6,.8,1),scl=.2,bs=3,bst=.5,coat=.1,rough=.6); sh=mesh('shore',[(x,14+.8*math.sin(x*.7),.0) for x in np.linspace(-14,14,40)]+[(x,18,1.2+.5*math.sin(x*.5+1)) for x in np.linspace(-14,14,40)]+[(x,30,1.6) for x in np.linspace(-14,14,40)],[(l*40+i,l*40+i+1,(l+1)*40+i+1,(l+1)*40+i) for l in(0,1) for i in range(39)],sn); tr=tissue('pine','1c3a34','2f5a4c',bs=20,bst=1,coat=0,rough=.8,sss=0)
    for i in range(150):
        h=1.0+1.5*rnd(i,30)**1.5; x=(rnd(i,31)-.5)*30; n_=13; pr=[(.01,h)]
        for q in range(n_): a=(q+1)/n_; w_=.21*h*a**.85*(.8+.4*rnd(i*20+q,33)); pr+=[(w_,h*(1-.93*a)),(w_*.55,h*(1-.93*a)+.01)]
        o=lathe('t',pr+[(.01,.03*h)],tr,14); o.location=(x,20+7*rnd(i,32),1.0+.3*rnd(i,34)); o.rotation_euler=(0,0,i); displace(apply(o),.07*h,.12)
    wo=bpy.data.worlds.new('W'); bpy.context.scene.world=wo; wo.use_nodes=True; t_=wo.node_tree; g_=t_.nodes.new('ShaderNodeTexGradient'); mp=t_.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(0,math.pi/2,0); tc=t_.nodes.new('ShaderNodeTexCoord'); r_=t_.nodes.new('ShaderNodeValToRGB'); e=r_.color_ramp.elements; e[0].position=0; e[0].color=col('ffd9b8'); e[1].position=.55; e[1].color=col('5a9cc8'); t_.links.new(tc.outputs['Generated'],mp.inputs[0]); t_.links.new(mp.outputs[0],g_.inputs[0]); t_.links.new(g_.outputs[0],r_.inputs[0]); t_.links.new(r_.outputs[0],t_.nodes['Background'].inputs[0]); t_.nodes['Background'].inputs[1].default_value=.9
    sun=bpy.data.lights.new('sun','SUN'); sun.energy=2.6; sun.angle=.05; sun.color=(1,.86,.70); so=bpy.data.objects.new('sun',sun); bpy.context.scene.collection.objects.link(so); so.rotation_euler=(1.15,0,-.7); c=cam(38,1.4)
    def g(t):
        S(t)
        for o,x,y,i in P: z=float(wave(x,y,t)); o.location=(x+.04*math.sin(t*.6+i),y,z+.03); o.rotation_euler=(.05*math.sin(t*1.3+i),.05*math.cos(t*1.1+i*2),i*1.7)
        u=t/dur
        if mode=='above': aim(c,L3((0,-5.6,3.0),(0,-3.6,2.3),ease(u)),L3((0,2.6,.35),(0,2.2,.05),ease(u)))
        elif mode=='dive': k=ease(u)**1.6; aim(c,(0,lerp(-3.6,.4,k),lerp(2.9,.42,k)),(0,lerp(1.6,2.6,k),lerp(-.1,-.35,k)))
        else: aim(c,L3((1.6,-3.8,1.15),(-1.0,-3.4,.95),ease(u)),(0,3,.45))
    return g
def s_skin(dur,shiver=1):
    """skin in the cold: goosebumps rise and the fine hairs stand up"""
    n=260; gx=np.linspace(-2.2,2.2,n); gy=np.linspace(-1.6,5.2,int(n*1.5)); X,Y_=np.meshgrid(gx,gy,indexing='ij'); ny=len(gy); f=[(i*ny+j,(i+1)*ny+j,(i+1)*ny+j+1,i*ny+j+1) for i in range(n-1) for j in range(ny-1)]; B=[]
    for j in range(26):
        for i in range(17): B.append(((i+(j%2)*.5-8.3+(rnd(i+j*40,1)-.5)*.5)*.27,-1.5+(j+(rnd(i+j*40,2)-.5)*.5)*.255,.6+.7*rnd(i+j*40,3)))
    base=.10*np.sin(X*.9+.4)+.05*np.sin(Y_*1.1)-.05*X**2; bump=np.zeros_like(X)
    for x,y,a in B: bump+=a*np.exp(-(((X-x)**2+(Y_-y)**2)/.0052))
    fine=np.array([[noise.noise(Vector((x*7,y*7,0)))*.5+noise.noise(Vector((x*16,y*16,3)))*.3 for y in gy] for x in gx])*.018
    sk=tissue('skin','dfae98','c98c7a',vein='8a6a86',vs=1.1,vw=.05,bs=22,bst=.35,fine=80,coat=.35,rough=.42,sss=.45,rad=(1,.35,.22),scl=.10,spots='c07868'); o=mesh('sk',np.stack([X,Y_,base],-1).reshape(-1,3),f,sk); flat=(base+fine).ravel(); bu=bump.ravel(); S=shape(o,lambda a,k:np.stack([a[:,0],a[:,1],flat+bu*(.012+.085*k)],1))
    cu=bpy.data.curves.new('h','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.0036; cu.bevel_resolution=1; ho=bpy.data.objects.new('hair',cu); bpy.context.scene.collection.objects.link(ho); cu.materials.append(plain('hr','6a4226',.4)); SP=[]
    for x,y,a in B[::2]: s=cu.splines.new('POLY'); s.points.add(7); [setattr(s.points[q],'radius',1-.8*q/7) for q in range(8)]; SP.append((s,x,y,a))
    studio(*BG['ice'],k=.42,c=(0,1.5,0)); light((-3,3.5,1.6),(0,1.2,0),1.2,150,(.75,.88,1)); light((3,-1,2.5),(0,1.2,0),1.5,60,(1,.85,.72)); c=cam(50,2.2); hz=lambda x,y:.10*math.sin(x*.9+.4)+.05*math.sin(y*1.1)-.05*x*x
    def g(t):
        k=seg(t,.25,1.3); S(k); q_=.012*math.sin(t*46)*k*shiver
        for s,x,y,a in SP:
            L=.42*(.45+.85*a); z=hz(x,y)+a*(.012+.085*k)*.95; lean=lerp(1.25,.18,k)+.12*math.sin(x*3+y); dx=.5*math.sin(y*2+x)
            for q in range(8): u=q/7; A=lean*(.3+.7*u)+.55*u*u*math.sin(x*9+y*5); s.points[q].co=(x+L*u*math.sin(A)*(.5+dx)+q_*u,y+L*u*math.sin(A)*.7,z+L*u*math.cos(A),1)
        u=ease(.08+.92*t/dur); aim(c,L3((.5,-2.5,1.9),(-.2,-2.1,1.25),u),(0,1.1,.10),focus=lerp(3.4,2.9,u))
    return g
