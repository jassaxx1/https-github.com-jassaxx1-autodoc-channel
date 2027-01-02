"""Sets for the cinnamon Short: Ceylon and cassia sticks, powder, oil capsules, liver."""
from sets3 import *
def bark(name,c1,c2,pale,k=1,rough=.62):
    """dry bark with streaks along the stick"""
    m=NT(name); mp=m.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(14*k,14*k,1.3); m.l(m.co.outputs['Object'],mp.inputs[0]); v=mp.outputs[0]
    a=m.noise(1.0,6,.4,vec=v); b=m.noise(3.5,5,.2,vec=v); c=m.ramp(a,[(.30,col(c2)),(.66,col(c1))]); c=m.mix(m.ramp(b,[(.55,0.),(.75,.55)]),c,col(pale)); g=m.n('ShaderNodeNewGeometry'); c=m.mix(m.ramp(g.outputs['Pointiness'],[(.44,.7),(.50,0.)]),c,col('1c0a04')); m.l(c,m.p.inputs['Base Color'])
    m.bump([(a,.6,.03),(b,.5,.015),(m.noise(90,3),.25,.004)]); p=m.p.inputs; p['Roughness'].default_value=rough; p['Subsurface Weight'].default_value=.08; p['Subsurface Scale'].default_value=.03; p['Coat Weight'].default_value=.06; return m.m
def scroll(name,curve,th,L,mat,seed=0,nl=60,rag=.05,wob=.012):
    """extrudes a rolled-up sheet. curve = (n,2) middle line of the cross-section, th = thickness; long axis = z, centred"""
    c=np.asarray(curve,float); n=len(c); d=np.gradient(c,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]+1e-9; no=np.stack([-d[:,1],d[:,0]],1); s=np.linspace(0,1,n); V=[]
    tp=th*np.clip(np.minimum(s,1-s)/.012,.25,1)[:,None]
    for sd in(1,-1):
        for i in range(nl):
            u=i/(nl-1); e=np.array([noise.noise(Vector((q*9+seed,(0 if u<.5 else 7),seed*3.1))) for q in s])*rag*(abs(u-.5)*2)**8; z=(u-.5)*L+e*(1 if u>.5 else -1)
            w=np.array([noise.noise(Vector((p[0]*5,p[1]*5+seed,u*L*1.4))) for p in c])*wob; q=c*(1+.05*math.sin(u*5+seed))+no*(tp*.5*sd+w[:,None]); V.append(np.column_stack([q,z]))
    V=np.concatenate(V); G=lambda k,i,j:(k*nl+i)*n+j; F=[]
    for i in range(nl-1):
        for j in range(n-1): F+=[(G(0,i,j),G(0,i,j+1),G(0,i+1,j+1),G(0,i+1,j)),(G(1,i+1,j),G(1,i+1,j+1),G(1,i,j+1),G(1,i,j))]
        F+=[(G(0,i+1,0),G(1,i+1,0),G(1,i,0),G(0,i,0)),(G(0,i,n-1),G(1,i,n-1),G(1,i+1,n-1),G(0,i+1,n-1))]
    for j in range(n-1): F+=[(G(0,0,j+1),G(0,0,j),G(1,0,j),G(1,0,j+1)),(G(0,nl-1,j),G(0,nl-1,j+1),G(1,nl-1,j+1),G(1,nl-1,j))]
    o=mesh(name,V,F,mat); m=o.modifiers.new('e','EDGE_SPLIT'); m.split_angle=.9; return apply(o)
def join(objs,name='grp'):
    r=bpy.data.objects.new(name,None); bpy.context.scene.collection.objects.link(r)
    for o in objs: o.parent=r
    return r
def spiral(r0,r1,turns,a0=0,n=260,j=.0,seed=0):
    a=np.linspace(0,turns*2*math.pi,n); r=np.linspace(r0,r1,n)*(1+j*np.sin(a*2.3+seed)+j*.6*np.sin(a*5.1+seed*2)); return np.stack([r*np.cos(a+a0),r*np.sin(a+a0)],1)
def ceylon(L=2.3,seed=1,R_=.215):
    """many paper-thin sheets rolled inside each other, packed like a cigar"""
    m=bark('ceylon','c98a52','9a5a2c','e2b27c',rough=.7); P=[scroll('c_out',spiral(R_*.76,R_,3.2,seed,j=.018,seed=seed),.0095,L,m,seed)]
    for i,(x,y,r) in enumerate([(.080,.030,.078),(-.075,.048,.074),(.012,-.088,.074),(-.082,-.055,.045),(.088,-.058,.040),(.004,.112,.042),(-.004,.012,.030)]):
        k=R_/.215; P.append(scroll(f'c{i}',spiral(.012*k,r*k,3.3 if r>.05 else 2.2,i*1.7+seed,230,.02,i)+np.array([x*k,y*k]),.0085,L*(1-.012*(i%3)),m,seed+i+3,50,.03,.0025))
    return join(P,'ceylon')
def cassia(L=2.2,seed=2,R_=.24):
    """one thick, hard sheet whose two edges curl inward"""
    m=bark('cassia','8a4526','552412','b0713f',.7,.55); a=spiral(.05,.108,1.15,math.pi*.5,150,.02,seed); a=a*np.array([-1,1])
    # left scroll + bridge + right scroll, seen from the end
    t=np.linspace(0,1,120); T=[]
    for q in np.linspace(0,1,340):
        s=(q-.5)*2; u=abs(s); sg=1 if s>=0 else -1
        if u<.36: ang=math.pi/2-sg*(u/.36)*math.pi*.50; x,y=R_*math.cos(ang)*1.0,R_*math.sin(ang)*.80-.05
        else:
            w=(u-.36)/.64; ang=-w*math.pi*2.05; r=lerp(R_*.50,R_*.17,w**.9); cx=sg*(R_*.50); x,y=cx+sg*r*math.cos(ang),-.05+r*math.sin(ang)*1.05
        T.append((x,y))
    from scipy.ndimage import gaussian_filter1d
    T=gaussian_filter1d(np.array(T),3,axis=0,mode='nearest'); return join([scroll('cas',T,.040,L,m,seed,70,.05,.016)],'cassia')
def board(z=-1.03,w=1.9,h=1.25,y=0):
    b=rbox((-w,y-h,z),(w,y+h,z+.10),None,.04); m=NT('board'); q=m.n('ShaderNodeTexWave',Scale=.8,Distortion=5,Detail=6,bands_direction='Y'); q.inputs['Detail Scale'].default_value=1.6; mp=m.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.35,4.2,1); m.l(m.co.outputs['Object'],mp.inputs[0]); m.l(mp.outputs[0],q.inputs['Vector']); m.l(m.ramp(q.outputs['Color'],[(0,col('8a6038')),(.6,col('a87c50')),(1,col('b48a5c'))]),m.p.inputs['Base Color']); m.p.inputs['Roughness'].default_value=.5; b.data.materials.append(m.m); return z+.10
def powder(): return tissue('powder','a4592a','7c3c18',bs=40,bst=.6,fine=120,coat=0,rough=.95,sss=.12,scl=.03)
def heap(r,h,z,x=0,y=0,n=110):
    """a soft pile of powder"""
    g=np.linspace(-1,1,n); X,Q=np.meshgrid(g,g,indexing='ij'); d=np.sqrt(X*X+Q*Q); w=np.array([[noise.noise(Vector((a*2.6+x,b*2.6,1)))*.30+noise.noise(Vector((a*9,b*9,4)))*.09+noise.noise(Vector((a*24,b*24,9)))*.035 for b in g] for a in g]); dd=d*(1+.35*w); H=np.clip(1-dd/.93,0,1)**.92*(1+.25*w); H=np.where(dd>.93,-.02,H); f=[(i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1) for i in range(n-1) for j in range(n-1) if dd[i:i+2,j:j+2].min()<.95]
    o=mesh('heap',np.stack([X*r,Q*r,H*h],-1).reshape(-1,3),f,powder()); o.location=(x,y,z); return o
def grains(n): return Many(ball('gr',powder(),1,10),n)
def kitchen(k=1):
    """dark slate worktop, deep teal wall, warm key light: the warm spice stands out"""
    world('2f6a72','05141a',.75); light((-3,-2.5,4),(0,0,-.5),1.6,230*k,(1,.93,.85)); light((3,1.8,2.6),(0,0,-.5),1.2,170*k,(1,.72,.45)); light((-2.6,1.2,.8),(0,0,-.6),.5,60*k,(.65,.88,1),sy=2.5); light((-.8,-5.2,.1),(0,0,-.75),1.3,120*k,(1,.93,.84)); bokeh(y=5,spread=4,z0=3.2,n=26,e=5)
    m=NT('slate'); m.l(m.ramp(m.noise(1.4,6,.4),[(.35,col('10181b')),(.7,col('253236'))]),m.p.inputs['Base Color']); m.p.inputs['Roughness'].default_value=.38; m.bump([(m.noise(9,6,.3),.25,.02)]); mesh('table',[(-20,-9,-1.03),(20,-9,-1.03),(20,14,-1.03),(-20,14,-1.03)],[(0,1,2,3)],m.m,False); return cam(60,3.2)
def fall(t,t0,h):
    """height above rest of something dropped at t0, with two small bounces"""
    q=t-t0; T=math.sqrt(2*h/22)
    if q<0: return h
    if q<T: return h-11*q*q
    q-=T
    for v in(1.7,.8):
        D=2*v/22
        if q<D: return v*q-11*q*q
        q-=D
    return 0
def s_sticks(dur,mode='drop'):
    """drop = two sticks land in powder; pair = both, end-on; ceylon / cassia = one, close up"""
    c=kitchen(); z=board(); X90=math.pi/2
    if mode=='drop':
        a,b=ceylon(2.0),cassia(2.0); hp=heap(.95,.13,z,.0,-.15); G=grains(420)
        def g(t):
            ha,hb=fall(t,-.16,1.1),fall(t,.02,1.5)
            a.location=(-.10,-.02,z+.30+ha); a.rotation_euler=(X90,.5+ha*1.3,1.05+ha*.5); b.location=(.12,-.32,z+.44+hb); b.rotation_euler=(X90+hb*.35,-.3-hb*1.1,-.88-hb*.6)
            for i in range(420):
                q=t-(.12 if i%2 else .36); an=2*math.pi*rnd(i,1); sp=.5+1.9*rnd(i,2); vz=1.2+2.2*rnd(i,3); r=.15+.7*rnd(i,4)
                if q<0: G.put(i,(0,0,0),0); continue
                T=2*vz/6.5; q=min(q,T); G.put(i,((r*.6+sp*q*.75)*math.cos(an),-.15+(r*.5+sp*q*.65)*math.sin(an),z+.02+vz*q-3.25*q*q),.007+.013*rnd(i,5)**2)
            u=ease(.05+.95*t/dur); aim(c,L3((-.5,-6.2,1.5),(.25,-5.0,.95),u),L3((0,-.1,-.60),(.02,-.2,-.72),u),.05*(1-u),focus=lerp(6.2,4.9,u))
    elif mode=='pair':
        a,b=ceylon(1.9),cassia(1.9)
        def g(t):
            u=ease(.05+.95*t/dur); a.location=(-.40,.45,z+.215); a.rotation_euler=(X90,.25*u,-.05); b.location=(.40,.45,z+.215); b.rotation_euler=(X90,0,.05); a.scale=b.scale=(1.35,1.35,1); a.location.z=b.location.z=z+.295; aim(c,L3((-.7,-5.7,.85),(.45,-5.0,.55),u),L3((.02,-.3,-.80),(.03,-.4,-.82),u),focus=lerp(5.25,4.55,u))
    elif mode in('ceylon','cassia'):
        s=(ceylon if mode=='ceylon' else cassia)(2.4); e=(ceylon if mode=='ceylon' else cassia)(2.1,6); sg=1 if mode=='ceylon' else -1
        def g(t):
            u=ease(.05+.95*t/dur); s.location=(0,.55,z+.22); s.rotation_euler=(X90,.35*u*sg if sg>0 else 0,.30*sg); e.location=(.62*sg,1.0,z+.22); e.rotation_euler=(X90,1.0 if sg>0 else 0,.55*sg); aim(c,L3((-.5*sg,-3.4,.10),(.25*sg,-2.35,-.35),u),L3((.27*sg,-.3,-.76),(.33*sg,-.6,-.75),u),focus=lerp(2.85,1.80,u))
    return g
def s_powder(dur,mode='pile'):
    """powder pouring onto a pile (pile), or off a heaped spoon (spoon)"""
    c=kitchen(); z=board(); G=grains(700)
    if mode=='pile':
        hp=heap(1.05,.55,z); tumbler(.78,.85,z); e=ceylon(1.7,3); e.location=(-1.15,.7,z+.2); e.rotation_euler=(math.pi/2,0,.75); top=z+.53; src=(0,0,2.6)
    else:
        st=plain('steel','c8ccd2',.16,1); n=48; V=[];F=[]
        for k,dz in((1,0),(-1,-.018)):
            for i in range(20):
                r=i/19
                for j in range(n): a=2*math.pi*j/n; V.append((r*.44*math.cos(a),r*.31*math.sin(a),.16*(r*r-1)+dz))
        for k in(0,1):
            for i in range(19):
                for j in range(n): q=(k*20*n+i*n+j,k*20*n+i*n+(j+1)%n,k*20*n+(i+1)*n+(j+1)%n,k*20*n+(i+1)*n+j); F.append(q if k==0 else q[::-1])
        for j in range(n): F.append((19*n+j,19*n+(j+1)%n,39*n+(j+1)%n,39*n+j))
        sp=mesh('spoon',V,F,st); hd=rbox((.40,-.045,-.012),(2.6,.045,.012),st,.01); hp=heap(.43,.30,-.06); hp.scale=(1,.72,1); hp.location=(0,0,-.05); grp=join([sp,hd,hp],'spoon'); h2=heap(.95,.30,z,-.35,0); src=None; top=z+.28
    def g(t):
        u=ease(.05+.95*t/dur)
        if mode!='pile': tl=-.10-.22*ease(t/dur); grp.location=(-.05,-.1,lerp(.40,.22,u)); grp.rotation_euler=(.05*math.sin(t*2),tl,0)
        for i in range(700):
            T=.55+.2*rnd(i,1); q=((t+3)/T+rnd(i,2))%1; h0=(1.9 if mode=='pile' else grp.location.z-.12); w=.10*(1+q) if mode=='pile' else .07; x0=0 if mode=='pile' else -.46; a=2*math.pi*rnd(i,3); r=w*math.sqrt(rnd(i,4)); G.put(i,(x0+r*math.cos(a),(-.1 if mode!='pile' else 0)+r*math.sin(a),h0-(h0-top)*q*q),(.006+.012*rnd(i,5)**2)*(1 if mode=='pile' or i<430 else 0))
        if mode=='pile': aim(c,L3((.7,-6.0,1.3),(-.35,-5.0,.85),u),L3((0,0,-.55),(0,0,-.65),u),focus=lerp(5.9,4.9,u))
        else: aim(c,L3((-.8,-5.4,1.0),(-.2,-4.6,.8),u),L3((0,0,-.25),(-.1,0,-.30),u),focus=lerp(5.4,4.4,u))
    return g
def tumbler(x,y,z):
    """a glass of water"""
    ro=lambda h:.30+.05*h; H=1.05; hs=np.linspace(.07,H,24); g=lathe('glass',[(.004,0),(ro(0),0)]+[(ro(h)+.018,h) for h in hs]+[(ro(H)+.009,H+.01)]+[(ro(h),h) for h in hs[::-1]]+[(.004,.07)],clear('gls',(1,1,1,1),1.45,0,.95)); w=lathe('wat',[(.004,.075)]+[(ro(h)-.003,h) for h in np.linspace(.076,.74,16)]+[(.004,.738)],clear('wtr',(.92,.98,1,1),1.33,0,.95)); g.location=w.location=(x,y,z)
def s_honey(dur):
    """honey pours over cinnamon powder in a small bowl"""
    c=kitchen(); z=board(); bw=plain('bowl','e9e3d6',.25,0,.2,.6); R0=.72; pr=[(.004,.02),(.30,.02),(.32,0),(.36,0),(.38,.03)]+[(.38+(R0-.38)*math.sin(q*math.pi/2),.03+.42*(1-math.cos(q*math.pi/2))) for q in np.linspace(.05,1,18)]+[(R0-.02,.465)]+[(.34+(R0-.38)*math.sin(q*math.pi/2),.09+.36*(1-math.cos(q*math.pi/2))) for q in np.linspace(1,.0,18)]+[(.004,.08)]; b=lathe('bowl',pr,bw); b.location=(0,0,z)
    hp=heap(.62,.34,z+.20); hn=clear('honey',(1,.50,.06,1),1.48,.02,.75); n=40; m_=70; F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(m_-1) for j in range(n)]; o=mesh('stream',[(math.cos(2*math.pi*j/n),math.sin(2*math.pi*j/n),i/(m_-1)) for i in range(m_) for j in range(n)],F,hn); top=z+.50
    def st(a,t):
        u=a[:,2]; k=ease(t/.35); lo=lerp(3.2,top,k); h=lo+(3.4-lo)*u; r=.055+.030*np.clip((h-top)/2.6,0,1)+.05*np.exp(-(h-top)/.05)*k; w=.05*np.exp(-(h-top)/.35); return np.stack([a[:,0]*r+w*np.cos(t*9+h*7),a[:,1]*r+w*np.sin(t*9+h*7),h],1)
    S=shape(o,st); q=ball('pud',hn,1,64); pd=bpy.data.objects.new('pud',q); bpy.context.scene.collection.objects.link(pd); D=[]
    for i in range(9): e=bpy.data.objects.new('dr',q); bpy.context.scene.collection.objects.link(e); D.append(e)
    def g(t):
        S(t); k=ease((t-.25)/max(.8,dur-.4)); pd.location=(0,0,top-.05); pd.scale=(.10+.27*k,.10+.27*k,.05+.045*k)
        for i,e in enumerate(D): a=i*2.4; r=.12+.36*max(0,k-.1*rnd(i,1)); e.location=(r*math.cos(a),r*math.sin(a),top-.06-.27*r); s_=(.05+.05*rnd(i,2))*min(1,k*4)+1e-4; e.scale=(s_*1.3,s_,s_*.6); e.rotation_euler=(0,.5,a)
        u=ease(.05+.95*t/dur); aim(c,L3((-.6,-5.2,1.75),(.35,-4.2,1.35),u),L3((0,0,-.62),(0,0,-.70),u),focus=lerp(5.5,4.5,u))
    return g
def s_paste(dur):
    """cinnamon paste on skin; the skin around it slowly turns red"""
    n=240; gx=np.linspace(-2.6,2.6,n); X,Q=np.meshgrid(gx,gx*1.25,indexing='ij'); f=[(i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1) for i in range(n-1) for j in range(n-1)]; hz=lambda x,y:-.10*x*x-.045*y*y; Z=hz(X,Q)+np.array([[.010*noise.noise(Vector((x*3,y*3,0)))+.006*noise.noise(Vector((x*13,y*13,2))) for y in gx*1.25] for x in gx])
    sk=tissue('skin','c98d6c','b67654',vein=None,bs=26,bst=.35,fine=95,coat=.22,rough=.45,sss=.45,rad=(1,.35,.2),scl=.10,spots='a5664a'); mesh('sk',np.stack([X,Q,Z],-1).reshape(-1,3),f,sk)
    T=sk.node_tree; P_=next(x for x in T.nodes if x.type=='BSDF_PRINCIPLED'); old=P_.inputs['Base Color'].links[0].from_socket; m=NT.__new__(NT); m.m=sk; m.t=T; m.p=P_; m.co=m.n('ShaderNodeTexCoord'); sp=m.n('ShaderNodeSeparateXYZ'); m.l(m.co.outputs['Object'],sp.inputs[0]); x,y=sp.outputs[0],sp.outputs[1]; d=m.math('SQRT',m.math('ADD',m.math('MULTIPLY',m.math('MULTIPLY',x,x),.75),m.math('MULTIPLY',m.math('MULTIPLY',y,y),1.5))); d=m.math('MULTIPLY',m.math('ADD',d,m.math('MULTIPLY',m.noise(3.2,5,.4),.45)),.66); fac=m.ramp(d,[(.62,1.),(.97,0.)]); ml=m.n('ShaderNodeMath',operation='MULTIPLY'); m.l(fac,ml.inputs[0]); m.l(m.mix(ml.outputs[0],old,col('c02a20')),P_.inputs['Base Color'])
    k=150; g1=np.linspace(-1,1,k); A,B=np.meshgrid(g1,g1,indexing='ij'); W=np.array([[noise.noise(Vector((a*2.2,b*2.2,5)))*.22+noise.noise(Vector((a*7,b*7,1)))*.10 for b in g1] for a in g1]); st=np.array([[noise.noise(Vector((a*1.6,b*13,3))) for b in g1] for a in g1]); D=np.sqrt(A*A+B*B)*(1+W); H=np.clip((.86-D)/.34,0,1); H=H*H*(3-2*H); xs,ys=A*.80,B*.52; zs=hz(xs,ys)-.03+H*(.075+.004*st+.012*W); ps=tissue('paste','8a3a10','5c240a',bs=16,bst=.22,fine=70,coat=.35,rough=.62,sss=.06,scl=.03); next(x for x in ps.node_tree.nodes if x.type=='BSDF_PRINCIPLED').inputs['Specular IOR Level'].default_value=.2; mesh('paste',np.stack([xs,ys,zs],-1).reshape(-1,3),[(i*k+j,(i+1)*k+j,(i+1)*k+j+1,i*k+j+1) for i in range(k-1) for j in range(k-1)],ps)
    studio(*BG['wine'],k=.5,c=(0,0,0)); light((-3,2.5,1.8),(0,0,0),1.2,120,(1,.9,.8)); light((2.5,-3,2.6),(0,0,0),1.6,70,(.9,.95,1)); c=cam(55,2.8)
    def g(t): ml.inputs[1].default_value=.75*seg(t,dur*.40,dur*.85); u=ease(.05+.95*t/dur); aim(c,L3((-.7,-4.1,3.8),(.35,-3.3,3.3),u),L3((0,-.35,-.05),(0,-.30,-.05),u),focus=lerp(5.3,4.5,u))
    return g
def s_caps(dur,mode='row'):
    """soft oil capsules: two groups that look the same"""
    c=kitchen(.9); z=board(w=2.3); n=48; me=ball('cap',clear('gel',(1,.56,.10,1),1.42,0,.9),1,48); gold=ball('cap2',clear('gel2',(1,.80,.40,1),1.42,0,.9),1,48); P=[]
    for sd,mm in((-1,me),(1,gold)):
        for i in range(13):
            o=bpy.data.objects.new('cp',mm); bpy.context.scene.collection.objects.link(o); a=i*2.4; r=.40*math.sqrt((i+.4)/11); lay=0 if i<11 else 1
            if lay: r=.13*(1 if i==11 else -1); a=.4
            P.append((o,sd*.62+r*math.cos(a)*1.05,r*math.sin(a)*1.15,z+.105+.17*lay,rnd(i+sd*50,3)*6.28,i)); o.scale=(.165,.105,.105)
    def g(t):
        for k,(o,x,y,zz,a,i) in enumerate(P):
            f=fall(t,-.25+.045*i+(.10 if k>12 else 0),1.3) if mode=='row' else 0; o.location=(x,y,zz+f); o.rotation_euler=(f*3,f*2+(.12 if i>10 else 0),a+f)
        u=ease(.05+.95*t/dur)
        if mode=='row': aim(c,L3((-.5,-6.2,2.2),(.2,-5.3,1.9),u),L3((0,0,-.90),(0,0,-.98),u),focus=lerp(6.5,5.6,u))
        else: aim(c,L3((-1.2,-4.3,1.0),(1.0,-4.1,.9),u),L3((-.28,0,-.98),(.28,0,-.98),u),focus=4.5)
    return g
def s_liver(dur):
    """the liver up close, with small amber drops drifting toward it"""
    torso(liver=True); studio(*BG['wine'],k=.95,c=(-.2,0,11.8)); v,_=raw('liver'); ct=(v.min(0)+v.max(0))/2; c=cam(60); G=Many(ball('am',clear('amb',(1,.50,.08,1),1.25,0,.9),1,24),70); x,y,z=map(float,ct); fy=float(v[:,1].min())
    def g(t):
        for i in range(70):
            u=(t*.20*(.7+.6*rnd(i,1))+rnd(i,2))%1; G.put(i,(x+(rnd(i,3)-.5)*2.4*(1.3-.6*u)+.1*math.sin(t+i),lerp(fy-1.6,fy+.15,u),z+(rnd(i,4)-.5)*2.0*(1.2-.5*u)+.08*math.cos(t*1.3+i)),(.018+.045*rnd(i,5)**2)*min(1,u*6,(1-u)*6))
        u=ease(.05+.95*t/dur); aim(c,L3((x-1.6,y-6.0,z+.7),(x+.5,y-4.7,z+.25),u),(x+.1,y,z-.05))
    return g
def recut(f,d,at=.5,zoom=.26,side=.10,up=0):
    """a second camera angle for long lines: from at*d on, closer and from the side"""
    def g(t):
        f(t)
        if t<at*d: return
        c=bpy.context.scene.camera; q=c.rotation_euler.to_matrix(); D=c.data.dof.focus_distance; tgt=c.location+q@Vector((0,0,-D)); loc=c.location+q@Vector((side*D,up*D,-zoom*D)); aim(c,loc,tgt,focus=(tgt-loc).length)
    return g
