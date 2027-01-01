"""Sets for the gym Shorts: real muscles that move, muscle fibres, fat, kidneys, gym things."""
from sets2 import *
def flesh(name='flesh',d=(9,9,1.1),c1='a8382c',c2='7c1f1a',pale='d8a08a',amt=.35,coat=.7,k=1,rough=.40):
    """red muscle with fibres running along one direction"""
    m=NT(name); mp=m.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value=tuple(q*k for q in d); m.l(m.co.outputs['Object'],mp.inputs[0]); v=mp.outputs[0]
    a=m.noise(1.0,5,.25,vec=v); b=m.noise(3.2,4,.1,vec=v); c=m.ramp(a,[(.30,col(c2)),(.62,col(c1))]); c=m.mix(m.ramp(b,[(.56,0.),(.74,amt)]),c,col(pale)); m.l(c,m.p.inputs['Base Color'])
    m.bump([(a,.75,.05),(b,.55,.03),(m.noise(60,3),.08,.01)]); p=m.p.inputs; p['Subsurface Weight'].default_value=.22; p['Subsurface Radius'].default_value=(1,.22,.12); p['Subsurface Scale'].default_value=.10; p['Roughness'].default_value=rough; p['Coat Weight'].default_value=coat; p['Coat Roughness'].default_value=.16; return m.m
def bone(): return tissue('bone','e8d9bc','cdb48e',bs=18,bst=.18,coat=.25,rough=.5,sss=.3,rad=(1,.7,.45))
def sm(x,a,b): u=np.clip((x-a)/(b-a),0,1); return u*u*(3-2*u)
def bend(a,piv,ax,ang,w):
    """turns points around an axis by angle * weight"""
    d=a-piv; th=(ang*w)[:,None]; ax=np.asarray(ax,float); return piv+d*np.cos(th)+np.cross(ax,d)*np.sin(th)+ax*(d@ax)[:,None]*(1-np.cos(th))
SIDE=lambda s:1 if s=='l' else -1
def s_arm(dur,mode='lift',bg='blue',a=((-10.6,-4.6,12.9),(-9.0,-6.4,12.6)),weight=1,reps=1.5):
    """a real arm without skin curls a dumbbell"""
    fl=flesh(); ch=flesh('ch',(2.0,9,7)); bn=bone(); td=flesh('hand',(8,8,1.4),pale='eed9c0',amt=.75); P=[]
    for k,m,sub in(('o_upper_arm_muscles_r',fl,2),('o_deltoid_r',fl,2),('o_forearm_muscles_r',fl,1),('o_hand_muscles_r',td,1),('o_hand_r',bn,1),('o_forearm_r',bn,2),('o_humerus_r',bn,2)): P.append((k,organ(k,m,sub=sub)))
    for k,m in(('o_chest_muscles_r',ch),('o_chest_muscles_l',ch),('o_trapezius_r',fl),('o_shoulder_muscles_r',fl),('o_neck_muscles_r',fl),('o_abdominal_muscles',fl)): organ(k,m,sub=1)
    organ('o_ribs_r',bn,sub=1); organ('o_clavicle_r',bn,sub=2); organ('o_sternum',bn,sub=1)
    EL=np.array([-1.98,.27,11.2]); ax=np.array([-1.0,-.12,-.18]); ax/=np.linalg.norm(ax); L=np.array([-2.72,-.42,8.35])
    def pose(a_,k,ang):
        z=a_[:,2]; w=1-sm(z,10.75,11.55); out=a_.copy()
        if 'upper' in k: # the biceps thickens as it shortens
            c=np.array([-1.85,.12]); g_=np.exp(-((z-12.35)/.62)**2)*(a_[:,1]<.32)*np.clip(ang/2,0,1); out[:,:2]=c+(a_[:,:2]-c)*(1+.30*g_)[:,None]; out[:,1]-=.10*g_; w=w*(z<11.6)
        if 'hand' in k or k=='o_forearm_r' or 'forearm' in k: w=1-sm(z,10.9,11.5)
        return bend(out,EL,ax,ang,w)
    G=[(k,shape(o,lambda a_,ang,k=k:pose(a_,k,ang))) for k,o in P]; ir=plain('iron','23262b',.38,.85,coat=.2); cr=plain('chrome','d5d8dc',.22,1); D=[]
    if weight:
        e=bpy.data.objects.new('db',None); bpy.context.scene.collection.objects.link(e); b=lathe('bar',[(.001,-.62),(.055,-.62),(.055,.62),(.001,.62)],cr,32); D=[b]
        for s in(-1,1): D.append(lathe('hd',[(.001,s*.62-.16),(.36,s*.62-.16),(.42,s*.62-.10),(.42,s*.62+.10),(.36,s*.62+.16),(.001,s*.62+.16)],ir,6))
        for o in D: o.parent=e
    studio(*BG[bg],k=1.0,c=(-1.8,0,12.2)); light((-4.5,3,14),(-1.8,0,12),1.6,420,(.55,.75,1)); c=cam(50)
    def ang(t): return {'lift':lambda:.25+1.95*(.5-.5*math.cos(2*math.pi*reps*t/dur)),'lower':lambda:lerp(2.1,.25,ease(t/dur*1.05)),'hold':lambda:1.9+.03*math.sin(t*38)}[mode]()
    def g(t):
        A=ang(t)
        for k,f in G: f(A)
        if weight: p=bend(L[None],EL,ax,A,np.ones(1))[0]; d=bend((L+np.array([.35,-.55,.1]))[None],EL,ax,A,np.ones(1))[0]-p; e.location=p; e.rotation_euler=Vector(d).to_track_quat('Z','Y').to_euler()
        u=ease(.08+.92*t/dur); aim(c,L3(a[0],a[1],u),L3((-1.75,-.4,11.7),(-1.8,-.3,11.95),u))
    return g
LEG=['quadriceps','hamstrings','calf','shin_muscles','foot','foot_muscles','gluteal','adductors','patella','lower_leg']
def s_legs(dur,bg='teal',a=((-8.6,-10.4,5.6),(-6.6,-11.6,4.8)),to=((0,0,5.0),(0,0,4.9)),rate=1.0,glow=0,only=None):
    """real leg muscles walking"""
    fl=flesh(); bn=bone(); td=flesh('ft',(5,5,1.2),pale='eed9c0',amt=.75); P=[]
    for s in 'rl':
        for k in LEG: P.append((s,k,organ(f'o_{k}_{s}',bn if k in('foot','patella','lower_leg') else td if k=='foot_muscles' else fl,sub=1)))
    organ('o_pelvis',bn,sub=1); organ('o_abdominal_muscles',fl,sub=1)
    def pose(a_,s,k,h,kn,an):
        S=SIDE(s); z=a_[:,2]; o=a_.copy(); fz=1-sm(z,.55,1.05) if k in('foot','foot_muscles','calf','shin_muscles') else z*0
        o=bend(o,np.array([S*.78,.22,.75]),(1,0,0),an,fz); wk=1-sm(z,4.15,5.0) if k!='patella' else z*0+.5
        if k in('foot','foot_muscles','lower_leg'): wk=z*0+1
        if k=='calf': wk=1-sm(z,4.5,5.3)
        o=bend(o,np.array([S*.78,.20,4.6]),(1,0,0),kn,wk); wh=1-sm(z,8.3,9.9) if k in('gluteal','adductors') else 1-sm(z,9.0,9.8); return bend(o,np.array([S*.92,.18,9.0]),(1,0,0),h,wh)
    G=[(s,shape(o,lambda a_,h,kn,an,s=s,k=k:pose(a_,s,k,h,kn,an))) for s,k,o in P]
    fl_=NT('floor'); fl_.p.inputs['Base Color'].default_value=col('0d1c22'); fl_.p.inputs['Roughness'].default_value=.32; mesh('fl',[(-40,-30,0),(40,-30,0),(40,40,0),(-40,40,0)],[(0,1,2,3)],fl_.m); studio(*BG[bg],k=1.5,c=(0,0,5)); light((3,5,7),(0,0,5),2,700,(.6,.8,1)); c=cam(46)
    def g(t):
        ph=2*math.pi*t*rate
        for s,f in G:
            q=ph+(0 if s=='r' else math.pi); h=-.10-.36*math.sin(q); kn=.12+.85*max(0,math.cos(q-.35))**2*(1 if math.cos(q-.35)>0 else 0); an=.10-.22*math.sin(q+.5); f(h,kn,an)
        u=ease(.08+.92*t/dur); aim(c,L3(a[0],a[1],u),L3(to[0],to[1],u))
    return g
def s_abs(dur,bg='blue',a=((-2.6,-6.2,11.6),(1.4,-5.4,11.2)),crunch=1):
    """the front of the body without skin: abs, ribs, chest"""
    fl=flesh(); ch=flesh('ch',(2.0,9,7)); bn=bone(); P=[organ('o_abdominal_muscles',fl,sub=1)]
    for s in 'lr': P+=[organ('o_chest_muscles_'+s,ch,sub=1),organ('o_ribs_'+s,bn,sub=1),organ('o_upper_arm_muscles_'+s,fl,sub=1),organ('o_deltoid_'+s,fl,sub=1),organ('o_shoulder_muscles_'+s,fl),organ('o_quadriceps_'+s,fl,sub=1),organ('o_adductors_'+s,fl),organ('o_forearm_muscles_'+s,fl),organ('o_trapezius_'+s,fl),organ('o_neck_muscles_'+s,fl)]
    P+=[organ('o_pelvis',bn,sub=1),organ('o_sternum',bn,sub=1)]; G=[shape(o,lambda a_,k:bend(a_,np.array([0,.3,10.2]),(1,0,0),.42*k,sm(a_[:,2],9.4,12.6))) for o in P]; studio(*BG[bg],k=1.0,c=(0,0,11.2)); light((3.5,3,13),(0,0,11),1.6,420,(.55,.75,1)); c=cam(50)
    def g(t):
        k=crunch*(.5-.5*math.cos(2*math.pi*t*.75))
        for f in G: f(k)
        u=ease(.08+.92*t/dur); aim(c,L3(a[0],a[1],u),(0,-.2,11.0))
    return g
def s_fibres(dur,mode='calm',bg='wine',a=((-2.6,-4.6,1.6),(-.6,-3.6,.9))):
    """muscle fibres up close: striped, wet, bundled; pull = they slide and shorten, tear = tiny damage, swell = they fill"""
    m=NT('fib'); w=m.n('ShaderNodeTexWave',Scale=5.2,Distortion=.5,Detail=2); w.bands_direction='X'; m.l(m.co.outputs['Object'],w.inputs['Vector']); mp=m.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.7,9,9); m.l(m.co.outputs['Object'],mp.inputs[0]); st=m.noise(1.4,4,.2,vec=mp.outputs[0])
    c=m.ramp(st,[(.3,col('8c241e')),(.7,col('c8564a'))]); c=m.mix(m.ramp(w.outputs['Fac'],[(.35,0.),(.8,.42)]),c,col('e8a090')); m.l(c,m.p.inputs['Base Color']); m.bump([(st,.6,.05),(w.outputs['Fac'],.35,.025)]); p=m.p.inputs; p['Subsurface Weight'].default_value=.3; p['Subsurface Radius'].default_value=(1,.25,.15); p['Subsurface Scale'].default_value=.12; p['Roughness'].default_value=.36; p['Coat Weight'].default_value=.8
    F=[]; C=[]; n,na=150,30; R0=.36
    for j in range(-4,6):
        for i in range(-3,4): C.append((i*.70+(j%2)*.35,j*.61))
    for q,(y,z) in enumerate(C):
        y+=.10*(rnd(q,1)-.5); z+=.10*(rnd(q,2)-.5); r=R0*(.86+.22*rnd(q,3)); V=[(6.2*(i/(n-1)*2-1),y+r*math.cos(2*math.pi*k/na),z+r*math.sin(2*math.pi*k/na)) for i in range(n) for k in range(na)]
        o=mesh('f',V,[(i*na+k,i*na+(k+1)%na,(i+1)*na+(k+1)%na,(i+1)*na+k) for i in range(n-1) for k in range(na)],m.m); top=z>1.2 or y<-1.3; torn=mode=='tear' and top and rnd(q,5)<.6; cut=(rnd(q,6)-.5)*2.6
        def fn(a_,t,k,y=y,z=z,q=q,torn=torn,cut=cut):
            x=a_[:,0]; d=a_[:,1:]-np.array([y,z]); s=1+.05*np.sin(x*1.3+q)+.03*np.sin(x*3.1+q*2)
            if mode=='pull': s=s*(1+.22*k)
            if mode=='swell': s=s*(1+.17*k)
            X=x*(1-.16*k) if mode=='pull' else x.copy(); o_=np.empty_like(a_)
            if torn:
                an=np.arctan2(d[:,1],d[:,0]); jag=.10*np.sin(an*5+q)+.07*np.sin(an*9+q*3); e=x-cut-jag; g_=np.exp(-(e/.16)**2); s=s*(1-.80*k*g_*(.55+.45*np.sin(an*2+q))); X=X+np.sign(e)*.10*k*np.exp(-np.abs(e)/.5)
            o_[:,0]=X; o_[:,1:]=np.array([y,z])+.05*np.stack([np.sin(x*.8+q),np.cos(x*.7+q)],1)+d*s[:,None]; return o_
        F.append(shape(o,fn))
    cap=tissue('cap','a01c1c','6a0e10',coat=1,sss=.2,bs=20,bst=.1); ve=[]
    for q in range(5):
        cu=bpy.data.curves.new('c','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.035+.02*rnd(q,8); cu.bevel_resolution=4; s=cu.splines.new('NURBS'); s.points.add(23); s.use_endpoint_u=True
        for i in range(24): x=-6+i*.52; zz=(3.35 if q<2 else 1.2-.9*q+2); yy=(-.9+.9*q if q<2 else -2.42); s.points[i].co=(x,yy+.16*math.sin(x*1.1+q*2),zz+.18*math.sin(x*.9+q),1)
        o=bpy.data.objects.new('cap',cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(cap)
    W=Many(ball('w',clear('wt',(.75,.92,1,1),1.33,0,.95),1,24),46 if mode=='swell' else 0); studio(*BG[bg],k=.42,c=(0,-1,1)); light((-3,-1,5.5),(0,-.5,2),1.2,260,(1,.86,.76)); light((4,1.5,5),(0,-1,2),1.5,260,(.6,.78,1)); c=cam(46,2.4)
    def g(t):
        k={'calm':0,'pull':.5-.5*math.cos(2*math.pi*t*.9),'tear':seg(t,.35,1.3),'swell':seg(t,.3,dur*.85)}[mode]
        for f in F: f(t,k)
        for i in range(len(W.o)): u=(t*.45+rnd(i,20))%1; x=(rnd(i,21)-.5)*5; W.put(i,(x+.1*math.sin(t*2+i),lerp(-4.2,-2.2,u)+.6*rnd(i,23),lerp(3.6,1.2,u)+(rnd(i,22)-.5)*3),(.05+.09*rnd(i,24))*min(1,(1-u)*4,u*6)+1e-6)
        u=ease(.08+.92*t/dur); aim(c,L3(a[0],a[1],u),(0,-1.6,1.55),focus=lerp(3.6,2.9,u))
    return g
def lump(name,mat,seed=1,seg_=36):
    me=ball(name,mat,1,seg_)
    for v in me.vertices:
        d=v.co.normalized(); n_=noise.noise(d*1.3+Vector((seed*7.3,0,0)))*.30+noise.noise(d*2.9+Vector((0,seed*3.1,0)))*.10; q=max(abs(d.x),abs(d.y),abs(d.z)); v.co=d*(1+n_)*(1-.22*(1-q)+.02)
    me.shade_smooth(); return me
class Mix:
    """Many, but drawn from several shapes"""
    def __init__(s,ms,n):
        s.m=[Many(m,n//len(ms)+1) for m in ms]; s.k=len(ms)
        for m in s.m:
            for o in m.o: o.hide_render=True
    def put(s,i,*a): s.m[i%s.k].put(i//s.k,*a)
def s_fat(dur,bg='wine',shrink=0,a=((-1.6,-5.4,1.2),(.6,-4.2,.4)),leave=0):
    """fat tissue up close: soft yellow cells packed together, thin red vessels between them"""
    fm=tissue('fatc','ffbe58','f0963a',sss=.55,rad=(1,.5,.2),scl=.18,bs=7,bst=.35,coat=.45,rough=.38,vein='c04a30',vs=1.5,vw=.018); P=[]
    for i in range(9000):
        if len(P)>=230: break
        p=np.array([(rnd(i,1)-.5)*5.4,(rnd(i,2)-.35)*3.4,(rnd(i,3)-.5)*8.0]); r=.40+.26*rnd(i,4)
        if all(np.linalg.norm(p-q)>.70*(r+s) for q,s in P): P.append((p,r))
    M=Mix([lump('fc%d'%q,fm,q) for q in range(5)],len(P)); bk=tissue('bk','a8443a','7c241e',bs=5,bst=.5); mesh('back',[(-8,2.6,-9),(8,2.6,-9),(8,2.6,9),(-8,2.6,9)],[(0,1,2,3)],bk); cap=tissue('cap','b01e1e','780f12',coat=1,sss=.2,bs=20,bst=.1)
    for q in range(9):
        cu=bpy.data.curves.new('c','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.03+.045*rnd(q,8); cu.bevel_resolution=4; s=cu.splines.new('NURBS'); s.points.add(15); s.use_endpoint_u=True
        for i in range(16): z=-4.2+i*.56; s.points[i].co=((rnd(q,9)-.5)*4.6+.42*math.sin(z*1.5+q*2),-.75+.5*rnd(q,10)+.22*math.cos(z*1.9+q),z,1)
        o=bpy.data.objects.new('cap',cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(cap)
    D=Many(ball('dr',fm,1,20),60 if leave else 0); studio(*BG[bg],k=.42,c=(0,0,0)); c=cam(48,2.2)
    def g(t):
        k=seg(t,.2,dur*.95)*shrink
        for i,(p,r) in enumerate(P):
            w=.02*math.sin(t*1.6+i); s=r*(1-.45*k*(.7+.5*rnd(i,6))); M.put(i,tuple(p*(1-.10*k)+np.array([w,0,w])),(s*(1+.10*(rnd(i,7)-.5)),s,s*(1+.14*(rnd(i,8)-.5))),(i*1.3,i*2.1,i*.7))
        for i in range(len(D.o)): u=(t*.35*(.7+.6*rnd(i,40))+rnd(i,41))%1; D.put(i,((rnd(i,42)-.5)*4+.2*math.sin(t+i),-1.3-1.0*rnd(i,43),-4+8*u),.05+.07*rnd(i,44))
        u=ease(.08+.92*t/dur); aim(c,L3(a[0],a[1],u),(0,0,0),focus=lerp(4.6,3.5,u))
    return g
def s_layers(dur,bg='teal'):
    """a block of the belly wall: skin, thick fat, muscle"""
    sk=tissue('skin','e0b09a','c98c7a',bs=26,bst=.35,fine=80,coat=.3,rough=.45,sss=.45,rad=(1,.35,.22),scl=.1); fm=tissue('fatc','ffbe58','f0963a',sss=.55,rad=(1,.5,.2),scl=.18,bs=7,bst=.35,coat=.4,rough=.4,vein='c04a30',vs=1.6,vw=.018); fl=flesh('mus',(1.0,6,6)); X,Y0=2.1,1.5
    def slab(z0,z1,mat,lump=0,vx=.045):
        o=rbox((-X,-Y0,z0),(X,Y0,z1),mat,.10); r=o.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=vx; apply(o); o.data.materials.clear(); o.data.materials.append(mat)
        if lump: displace(o,lump,.35)
        return o
    slab(1.42,1.66,sk,.05); slab(-1.75,-.62,fl,.10); slab(-.60,1.40,tissue('sept','eea050','c87c3c',bs=8,bst=.4),.05); P=[]
    for i in range(6000):
        s=i%4; u,v=rnd(i,1),rnd(i,2); r=.17+.15*rnd(i,3); z=lerp(-.45,1.26,v); p=((lerp(-X,X,u),-Y0,z),(X,lerp(-Y0,Y0,u),z),(-X,lerp(-Y0,Y0,u),z),(lerp(-X,X,u),-Y0,z))[s]; p=np.array(p)
        if all(np.linalg.norm(p-q)>.66*(r+w) for q,w in P): P.append((p,r))
        if len(P)>420: break
    M=Mix([lump('fc%d'%q,fm,q,24) for q in range(5)],len(P)); cu=bpy.data.curves.new('h','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.006; ho=bpy.data.objects.new('hair',cu); bpy.context.scene.collection.objects.link(ho); cu.materials.append(plain('hr','5a3a22',.4))
    for i in range(60):
        s=cu.splines.new('POLY'); s.points.add(6); x,y=(rnd(i,11)-.5)*3.9,(rnd(i,12)-.5)*2.7
        for q in range(7): w=q/6; s.points[q].co=(x+.30*w*w,y-.1*w,1.64+.34*w-.08*w*w,1); s.points[q].radius=1-.8*w
    for i,(p,r) in enumerate(P): M.put(i,tuple(p),(r,r,r*(.85+.3*rnd(i,5))),(i,i*2,i*3))
    studio(*BG[bg],k=.55,c=(0,0,0)); c=cam(50)
    def g(t): u=ease(.08+.92*t/dur); aim(c,L3((-4.8,-7.6,3.6),(3.6,-7.4,2.8),u),(0,0,-.05))
    return g
def s_kidneys(dur,bg='green',a=((-1.7,-3.9,11.6),(.8,-3.4,11.1)),flow=0):
    """both kidneys with the big vessels and the tubes to the bladder"""
    k_=tissue('kid','8e3a30','5e1e1c',vein='5a1016',vs=2.4,vw=.03,bs=12,bst=.25,coat=.95,rough=.3,sss=.25); ar=tissue('ar','b82a22','861612',bs=18,bst=.15,coat=1,sss=.2); ve=tissue('ve','4e4a80','38305e',bs=14,bst=.2,coat=.9,sss=.25); ur=tissue('ur','e2b98a','c8925e',bs=14,bst=.25,coat=.9)
    for s in 'lr': organ('o_kidney_'+s,k_,voxel=.03,smooth=8); displace(bpy.data.objects['o_kidney_'+s],.03,.2); organ('o_ureter_'+s,ur,sub=1); organ('o_adrenal_'+s,tissue('ad'+s,'e0a850','c08030',bs=16,bst=.4),sub=1)
    organ('o_aorta',ar,sub=1,filt=lambda v:v[:,2]<13); organ('o_vena_cava_inferior',ve,sub=1); organ('o_arteries_abdomen',ar,filt=lambda v:(v[:,2]<11.5)&(v[:,1]>-.35)); studio(*BG[bg],k=.75,c=(0,0,11)); c=cam(52)
    def g(t): u=ease(.08+.92*t/dur); aim(c,L3(a[0],a[1],u),(0,.1,10.9))
    return g
def tumbler(level=.8,tint=(1,.50,.10,1),milk=None,x=0,h=1.25,r=.42):
    """a heavy glass with a drink in it, standing on the table"""
    z=-1.0; g_=clear('gl',(.98,.99,1,1),1.12,0,.95); lathe('glass',[(.001,z),(r*.94,z),(r,z+.05),(r*1.06,z+h),(r*1.06-.02,z+h+.012),(r*1.06-.045,z+h),(r-.05,z+.14),(.001,z+.12)],g_,96).location=(x,0,0)
    m=milk or tinted('dr',tint); o=lathe('drink',[(.001,z+.125),(r-.052,z+.145),(r-.046+.06*level*.9,z+.12+(h-.12)*level),(.001,z+.12+(h-.12)*level)],m,96); o.location=(x,0,0); return z+.12+(h-.12)*level
def s_drink(dur,kind='sugar'):
    """a glass of sugar drink with the sugar beside it, or a protein shake"""
    bar(1.1); table(); bokeh(y=4.5,spread=4); T=[]
    if kind=='sugar':
        top=tumbler(.80); wh=tissue('sug','fbfaf5','efece4',sss=.6,rad=(1,1,1),scl=.06,bs=60,bst=.6,coat=.2,rough=.4,fine=140); cb=rbox((-.11,-.11,-.11),(.11,.11,.11),wh,.018).data; bpy.data.objects.remove(bpy.data.objects['rb']); n=26; C=Many(cb,n)
        P=[(.62+.24*(i%4)-.02*(i//4),-.55+.25*(i//4),-.89) for i in range(12)]+[(.72+.24*(i%3),-.42+.25*(i//3),-.67) for i in range(8)]+[(.84+.24*(i%2),-.30+.25*(i//2),-.45) for i in range(4)]+[(-.75,-.5,-.89),(-.62,-.85,-.89)]
        for i,p in enumerate(P): C.put(i,p,1,(0,0,.5*(rnd(i,1)-.5)))
        ic=clear('ice',(1,1,1,1),1.12,.03,.95); I=Many(rbox((-.13,-.13,-.13),(.13,.13,.13),ic,.03).data,3); [I.put(i,(.14*math.cos(i*2.1),.14*math.sin(i*2.1)-.03,top-.07+.03*i),.95,(i,.4*i,i*.8)) for i in range(3)]; bpy.data.objects.remove(bpy.data.objects['rb'])
    else:
        yo=kind=='yogurt'; mk=tissue('shake','fbf3ec' if yo else 'd9b893','f3e2dc' if yo else 'caa27a',sss=.5,rad=(1,.8,.6),scl=.15,bs=4,bst=.05,coat=.3,rough=.3); top=tumbler(.86,milk=mk,r=.46,h=1.5); f=froth(); F=Many(ball('fo',tissue('fo','fffaf5' if yo else 'ecd6ba','f6ebe4' if yo else 'dcbf9c',sss=.4,bs=30,bst=.1,rough=.35),1,16),150)
        for i in range(150): a,q=6.28*rnd(i,1),.43*math.sqrt(rnd(i,2)); s=.012+.030*rnd(i,3)**2; F.put(i,(q*math.cos(a),q*math.sin(a),top+s*.05),(s,s,s*.45))
        if not yo: pw=tissue('pw','eadcc0','d8c4a0',bs=70,bst=.9,coat=0,rough=.85,sss=.3); heap(pw,(.95,-.30,-1.0),.55,.30); scoop((.98,-.62,-.80))
    c=cam(58,2.8)
    def g(t): u=ease(.08+.92*t/dur); aim(c,L3((-1.2,-6.6,1.3),(.5,-5.5,.9),u),L3((.18,0,-.30),(.15,0,-.38),u),focus=lerp(6.5,5.5,u))
    return g
def heap(mat,at,r,h):
    """a pile of powder with little clumps"""
    n=130; V=[]; 
    for i in range(n):
        for j in range(n):
            x,y=(i/(n-1)*2-1)*1.25,(j/(n-1)*2-1)*1.25; q=math.hypot(x,y)*(1+.10*noise.noise(Vector((x*2,y*2,1)))); z=max(0,1-q)**1.15*1.0; z=z*(1+.10*noise.noise(Vector((x*5,y*5,4))))+(.030*noise.noise(Vector((x*17,y*17,2)))+.018*noise.noise(Vector((x*40,y*40,2))))*min(1,z*9)-(.2 if q>=1 else 0); V.append((at[0]+x*r,at[1]+y*r,at[2]-.006+z*h))
    o=mesh('heap',V,[(i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1) for i in range(n-1) for j in range(n-1)],mat); me=ball('gr',mat,1,8); G=Many(me,160)
    for i in range(160): a,q=6.28*rnd(i,61),r*(.75+.75*rnd(i,62)**1.6); G.put(i,(at[0]+q*math.cos(a),at[1]+q*math.sin(a),at[2]+.006),.005+.014*rnd(i,63)**2)
    return o
def scoop(at,tilt=(.5,.25,.4)):
    m=plain('sc','15181c',.35,0,0,.4); b=lathe('cup',[(.001,-.16),(.15,-.16),(.19,.14),(.205,.14),(.165,-.175),(.001,-.175)],m,48); h=rbox((.18,-.045,.09),(.85,.045,.125),m,.012); h.parent=b; b.location=at; b.rotation_euler=tilt; return b
def s_powder(dur):
    """creatine: a white pile of powder with a scoop"""
    bar(1.15); table('241418'); bokeh(y=4.5,spread=4,cs=('5aa8ff','9fd0ff','7a7aff','e9f4ff')); pw=tissue('pw','fbfbfb','eceef2',bs=70,bst=.9,coat=0,rough=.85,sss=.4,rad=(1,1,1),scl=.05); heap(pw,(0,0,-1.0),1.15,.72); scoop((.30,-.55,-.52),(.75,.35,.5)); gr=ball('fall',pw,1,8); F=Many(gr,260); c=cam(58,2.8)
    def g(t):
        for i in range(260): u=(t*(.9+.3*rnd(i,70))+rnd(i,71))%1; z=1.9-3.4*u*u-.5*u; r=.05+.10*rnd(i,72); a=6.28*rnd(i,73); F.put(i,(r*math.cos(a)-.02,r*math.sin(a)+.05,z),(.008+.018*rnd(i,74)**2) if z>-.36 else 0)
        u=ease(.08+.92*t/dur); aim(c,L3((-1.6,-6.8,1.5),(.6,-5.4,.8),u),(0,0,-.42),focus=lerp(6.7,5.2,u))
    return g
