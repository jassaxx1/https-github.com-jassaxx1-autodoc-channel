// Bright 3D scenes for the daily Shorts. Every frame is a pure function of (scene spec, time), so frames can be
// drawn in any order and a scene always looks the same. Body meshes: BodyParts3D (CC BY 4.0), see autodoc/body3d.py.
import * as THREE from 'three';
import {RoomEnvironment} from '/three/examples/jsm/environments/RoomEnvironment.js';
const Q=new URLSearchParams(location.search),W=+(Q.get('w')||1080),H=+(Q.get('h')||1920),U=Math.min(W,H)/1080,TALL=H>W;
const cv=document.getElementById('c');cv.width=W;cv.height=H;const c2=cv.getContext('2d');
const V3=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z),clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),lerp=(a,b,k)=>a+(b-a)*k;
const ease=x=>{x=clamp(x);return x*x*(3-2*x)},seg=(t,a,b)=>ease((t-a)/(b-a)),out=x=>1-Math.pow(1-clamp(x),3);
const rnd=i=>{const s=Math.sin(i*127.1+311.7)*43758.5453;return s-Math.floor(s)};
const pop=(t,a,d=.32)=>{const x=clamp((t-a)/d);return x<=0?0:1+2.2*Math.pow(x-1,3)+1.2*Math.pow(x-1,2)};

// ── stage ──
const gl=new THREE.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true});
gl.setSize(W,H,false);gl.setClearColor(0,0);gl.autoClear=false;gl.toneMapping=THREE.ACESFilmicToneMapping;gl.toneMappingExposure=1.0;
const scene=new THREE.Scene(),cam=new THREE.PerspectiveCamera(28,W/H,.005,60);
scene.environment=new THREE.PMREMGenerator(gl).fromScene(new RoomEnvironment(),.03).texture;scene.environmentIntensity=.38;
const key=new THREE.DirectionalLight(0xfff1e0,3.0);key.position.set(-2.4,3.2,3);const rimL=new THREE.DirectionalLight(0xbfe4ff,1.7);rimL.position.set(3,1.2,-2.2);
const fillL=new THREE.DirectionalLight(0xffffff,.5);fillL.position.set(2,-.5,3);scene.add(key,rimL,fillL);
for(const l of[key,rimL,fillL])l.layers.enableAll();
// layers: 1 = bones (behind), 2 = organs, 3 = see-through skin, 4 = things in front. Depth is cleared between them.
const std=(col,o={})=>new THREE.MeshPhysicalMaterial({color:col,roughness:o.r??.42,metalness:0,clearcoat:o.cc??.45,clearcoatRoughness:.35,side:o.side??THREE.FrontSide,
  transparent:o.op!=null,opacity:o.op??1,vertexColors:!!o.vc,emissive:o.em??0,emissiveIntensity:o.ei??1,flatShading:!!o.flat,depthWrite:o.dw??true});
const glass=(col,o={})=>new THREE.ShaderMaterial({transparent:true,depthWrite:false,side:o.side??THREE.FrontSide,uniforms:{col:{value:new THREE.Color(col)},rim:{value:new THREE.Color(o.rim??0xffffff)},base:{value:o.base??.10},op:{value:o.op??.85},pw:{value:o.pw??2.1}},
  vertexShader:'varying vec3 n,v;void main(){vec4 q=modelViewMatrix*vec4(position,1.);n=normalize(normalMatrix*normal.xyz);v=normalize(-q.xyz);gl_Position=projectionMatrix*q;}',
  fragmentShader:`uniform vec3 col,rim;uniform float base,op,pw;varying vec3 n,v;void main(){vec3 N=normalize(n);float f=pow(1.-abs(dot(N,normalize(v))),pw);
   float s=pow(max(0.,dot(reflect(-normalize(vec3(-.5,.7,.6)),N),normalize(v))),24.);gl_FragColor=vec4(mix(col,rim,f*.35)+s*.5,clamp(base+f*op+s*.35,0.,1.));
   #include <colorspace_fragment>
  }`});
const layer=(o,l)=>{o.traverse(m=>{m.layers.set(l);m.frustumCulled=false});return o};

// ── the body ──
const meta=await(await fetch('/body.json')).json(),blob=await(await fetch('/body.bin')).arrayBuffer(),geo={};
for(const[k,m]of Object.entries(meta)){const g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(blob,m.pos,m.v*3),3));g.setAttribute('normal',new THREE.BufferAttribute(new Int16Array(blob,m.nor,m.v*4),4,true));
  g.setIndex(new THREE.BufferAttribute(new Uint32Array(blob,m.idx,m.i),1));g.computeBoundingBox();geo[k]=g}
const LOOK={bone:[0xf3e6cd,1],jaw:[0xf3e6cd,1],eyes:[0xfdfdfd,1],brain:[0xf09aa6,2],stem:[0xe9b7a4,2],stomach:[0xee8279,2],esophagus:[0xe58a78,2],liver:[0xa33b32,2],gall:[0x5fae48,2],
  pancreas:[0xf2b45c,2],kidney:[0xb0413e,2],adrenal:[0xf2c14e,2],bladder:[0xf0b46a,2],ureter:[0xf0c27a,2],duod:[0xf0a08c,2],sbowel:[0xf2a597,2],colon:[0xd9805f,2],ventricle:[0xc62f36,2],atria:[0xd5525a,2],
  coronary:[0xf5b13d,2],artery:[0xdc2b35,2],vein:[0x3f63d6,2],handv:[0xdc2b35,2],airway:[0x9ad4e6,2],larynx:[0xbfe3ea,2],epiglottis:[0xf6c945,2],tongue:[0xe7657a,2],lip:[0xd9606f,2],muscle:[0xc2463f,2],calf:[0xc2463f,2],tendon:[0xf4ead8,2]};
const G={},M={},C={};
for(const k in geo){const l=LOOK[k];if(!l&&k!=='skin')continue;const big=['skin','bone','muscle','artery','vein','handv'].includes(k),c=big?V3():geo[k].boundingBox.getCenter(V3());C[k]=c;
  const m=new THREE.Mesh(geo[k],k==='skin'?glass(0x4aa3e8,{rim:0x1f6fd0,base:.035,op:.62,pw:2.3}):std(l[0],{side:['esophagus','ventricle'].includes(k)?THREE.DoubleSide:THREE.FrontSide}));m.position.copy(c).negate();
  const g=new THREE.Group();g.add(m);g.position.copy(c);layer(g,k==='skin'?3:l[1]);scene.add(g);G[k]=g;M[k]=m}
// Lungs are not in the model as one piece: two soft shells around the real airways.
{const g=new THREE.Group();for(const s of[-1,1]){const b=new THREE.SphereGeometry(1,64,48),p=b.attributes.position;for(let i=0;i<p.count;i++){let x=p.getX(i),y=p.getY(i),z=p.getZ(i);const top=clamp((y+1)/2);
   x*=lerp(1,.62,top*top);z*=lerp(1.05,.66,top*top);if(x*s<0)x*=.45;if(y<-.4)y=lerp(y,-.4-.2*(1-x*x),.6);if(s>0&&x<0&&y<.1&&y>-.7)x+=.22*Math.exp(-Math.pow((y+.3)/.25,2));p.setXYZ(i,x*.062+s*.066,y*.135+1.325,z*.075-.008)}b.computeVertexNormals();
   g.add(new THREE.Mesh(b,glass(0xf07f8c,{rim:0xc93a55,base:.34,op:.6,pw:1.5})))}layer(g,2);g.traverse(m=>m.renderOrder=3);scene.add(g);G.lungs=g;C.lungs=V3(0,1.32,0)}
const curve=p=>new THREE.CatmullRomCurve3(p.map(q=>V3(...q)));
const EAT=curve([[0,1.537,.135],[0,1.538,.095],[0,1.549,.062],[0,1.549,.035],[0,1.538,.012],[0,1.516,-.002],[0,1.490,-.007],[0,1.462,-.006],[0,1.424,-.0095],[0,1.40,-.0145],[0,1.363,-.0215],[0,1.34,-.0235],[0,1.311,-.0215],[.0015,1.283,-.017],[.004,1.248,-.007],[.011,1.217,.006],[.022,1.198,.022]]);
const GUT=curve([[.05,1.19,.03],[.055,1.15,.05],[.02,1.135,.055],[-.02,1.145,.045],[-.055,1.135,.03],[-.058,1.09,.025],[-.02,1.068,.025],[.025,1.08,.03],[.085,1.088,.045],[.07,1.06,.05],[.02,1.055,.06],[-.06,1.075,.05],[-.065,1.03,.055],[0,1.035,.065],[.085,1.03,.045],[.08,1.0,.05],[.02,1.005,.065],[-.05,1.0,.05],[-.05,.975,.055],[.01,.985,.065],[.085,.975,.045],[.06,.945,.05],[0,.955,.06],[-.05,.95,.05]]);
const AIR=curve([[0,1.56,.13],[0,1.565,.07],[0,1.55,.02],[0,1.50,.005],[0,1.44,.0],[0,1.39,-.012],[.03,1.35,-.015],[.07,1.31,-.01]]);

// ── props ──
const props=[],add=(o,l=4)=>{layer(o,l);o.visible=false;scene.add(o);props.push(o);return o};
const mesh=(g,m)=>new THREE.Mesh(g,m);
const many=(n,g,col,o={})=>{const m=new THREE.InstancedMesh(g,std(col,o),n),d=new THREE.Object3D();m.put=(i,x,y,z,s=1,a=0,b=0,c=0)=>{d.position.set(x,y,z);d.scale.setScalar(Math.max(1e-6,s));d.rotation.set(a,b,c);d.updateMatrix();m.setMatrixAt(i,d.matrix);m.instanceMatrix.needsUpdate=true};for(let i=0;i<n;i++)m.put(i,0,-99,0,0);return m};
const lathe=(p,n=48)=>new THREE.LatheGeometry(p.map(q=>new THREE.Vector2(...q)),n);
const cup=(col,liq)=>{const g=new THREE.Group();g.add(mesh(new THREE.CylinderGeometry(.034,.027,.085,48,1,true),std(col,{side:THREE.DoubleSide})),mesh(new THREE.TorusGeometry(.02,.005,12,32),std(col)));g.children[1].position.set(.037,0,0);const l=mesh(new THREE.CylinderGeometry(.0325,.0325,.002,48),std(liq,{r:.15}));l.position.y=.034;g.add(l);return g};
const tumbler=(liq,op=.75)=>{const g=new THREE.Group(),l=mesh(new THREE.CylinderGeometry(.029,.024,.07,48),std(liq,{r:.08,op}));l.position.y=-.008;g.add(l,mesh(new THREE.CylinderGeometry(.033,.027,.095,48,1,true),glass(0xbfe2f5,{rim:0x5aa9d8,base:.12,op:.8})));return g};
const ITEM={water:()=>tumbler(0x59b8f2),alcohol:()=>tumbler(0xd98a1f),milk:()=>tumbler(0xfffdf6,.98),coffee:()=>cup(0xffffff,0x3b1d0e),
  gum:()=>{const g=new THREE.Group(),b=new THREE.IcosahedronGeometry(.026,12),p=b.attributes.position;for(let i=0;i<p.count;i++){const v=V3().fromBufferAttribute(p,i),k=1+.12*Math.sin(v.x*190)*Math.sin(v.y*170+1)+.07*Math.sin(v.z*260);p.setXYZ(i,v.x*k*1.15,v.y*k*.9,v.z*k)}b.computeVertexNormals();g.add(mesh(b,std(0xff7fb4,{r:.35})));return g},
  pill:()=>{const g=new THREE.Group();for(const[s,c]of[[1,0xe33b3b],[-1,0xffffff]]){const m=mesh(new THREE.CapsuleGeometry(.011,.012,12,32),std(c,{r:.2}));m.position.y=s*.0085;g.add(m)}return g},
  food:()=>{const g=new THREE.Group(),b=(r,h,y,c,s=1)=>{const m=mesh(new THREE.CylinderGeometry(r,r*s,h,48),std(c,{r:.6}));m.position.y=y;g.add(m)};const top=mesh(new THREE.SphereGeometry(.036,48,24,0,7,0,1.55),std(0xd98b3a,{r:.5}));top.scale.y=.72;top.position.y=.012;g.add(top);b(.038,.005,.010,0x6dbb3c,1.03);b(.0365,.004,.005,0xf6b81f);b(.036,.010,-.003,0x6b3419);b(.036,.012,-.015,0xd98b3a,.92);for(let i=0;i<22;i++){const a=i*2.4,q=.006*Math.sqrt(i),s=mesh(new THREE.SphereGeometry(.0016,8,6),std(0xfff1cc));s.position.set(Math.cos(a)*q,.012+.0262*Math.sqrt(Math.max(.05,1-Math.pow(q/.036,2))),Math.sin(a)*q);g.add(s)}return g},
  salt:()=>{const g=new THREE.Group();for(let i=0;i<26;i++){const m=mesh(new THREE.BoxGeometry(.008,.008,.008),std(0xffffff,{r:.15}));m.position.set((rnd(i)-.5)*.05,(rnd(i+40)-.5)*.045,(rnd(i+80)-.5)*.04);m.rotation.set(i,i*2,i*3);g.add(m)}return g},
  pepper:()=>{const g=new THREE.Group(),c=curve([[0,.03,0],[.004,.012,0],[.002,-.012,0],[-.012,-.034,0]]),b=new THREE.TubeGeometry(c,40,.0115,24),p=b.attributes.position;for(let i=0;i<p.count;i++){const u=Math.floor(i/25)/40,q=c.getPointAt(u),k=u<.12?.75+2*u:Math.pow(1-(u-.12)/.9,.7);p.setXYZ(i,q.x+(p.getX(i)-q.x)*k,q.y+(p.getY(i)-q.y)*k,q.z+(p.getZ(i)-q.z)*k)}b.computeVertexNormals();g.add(mesh(b,std(0xe02418,{r:.15,cc:1})));const s=mesh(new THREE.CylinderGeometry(.0025,.006,.018,16),std(0x3f8f2c));s.position.y=.037;g.add(s);return g},
  phone:()=>{const g=new THREE.Group(),b=mesh(new THREE.BoxGeometry(.05,.1,.006),std(0x15181f,{r:.2})),s=mesh(new THREE.PlaneGeometry(.045,.093),std(0x8fd0ff,{em:0x6bb8ff,ei:.9}));s.position.z=.0035;g.add(b,s);return g},
  sun:()=>{const g=new THREE.Group();g.add(mesh(new THREE.SphereGeometry(.03,48,32),std(0xffc21f,{em:0xffa800,ei:.55})));for(let i=0;i<12;i++){const r=mesh(new THREE.ConeGeometry(.006,.02,16),std(0xffb300,{em:0xff9800,ei:.5})),a=i/12*6.283;r.position.set(Math.cos(a)*.046,Math.sin(a)*.046,0);r.rotation.z=a-Math.PI/2;g.add(r)}return g},
  ice:()=>{const g=new THREE.Group();for(let i=0;i<5;i++){const m=mesh(new THREE.BoxGeometry(.026,.026,.026),std(0xbfeaff,{r:.05,op:.78,cc:1}));m.position.set((rnd(i)-.5)*.05,(rnd(i+9)-.5)*.05,(rnd(i+5)-.5)*.04);m.rotation.set(i,i*1.7,i);g.add(m)}return g},
  smoke:()=>{const g=new THREE.Group(),m=mesh(new THREE.CylinderGeometry(.004,.004,.055,24),std(0xffffff,{r:.8})),f=mesh(new THREE.CylinderGeometry(.0041,.0041,.018,24),std(0xd98a3a,{r:.8})),e=mesh(new THREE.SphereGeometry(.0042,16,12),std(0xff5a1f,{em:0xff3a00,ei:1.2}));f.position.y=-.036;e.position.y=.028;g.add(m,f,e);return g},
  bolt:()=>{const s=new THREE.Shape([[0,.05],[-.024,-.004],[-.004,-.004],[-.012,-.05],[.024,.010],[.004,.010],[.014,.05]].map(p=>new THREE.Vector2(...p)));return new THREE.Group().add(mesh(new THREE.ExtrudeGeometry(s,{depth:.010,bevelSize:.002,bevelThickness:.002,bevelSegments:3}),std(0xffd21f,{em:0xffb300,ei:.5})))},
  mosquito:()=>{const g=new THREE.Group(),d=std(0x3a2f2a,{r:.5}),e=(r,s,x,y,z,m=d)=>{const o=mesh(new THREE.SphereGeometry(r,24,16),m);o.scale.set(...s);o.position.set(x,y,z);g.add(o);return o};e(.006,[1,1,1.3],0,0,0);e(.0045,[1,1,1],0,.001,.011);const ab=e(.006,[.9,.9,2.6],0,-.002,-.018,std(0xb3312c,{r:.3}));ab.rotation.x=.15;
    const tube=(a,m=.0006)=>g.add(mesh(new THREE.TubeGeometry(curve(a),16,m,6),d));tube([[0,0,.014],[0,-.006,.018],[0,-.016,.020]],.0007);for(const s of[-1,1]){for(let i=0;i<3;i++){const z=.005-.006*i;tube([[0,-.002,z],[s*.012,.008,z*1.8],[s*.02,-.015,z*3]])}const w=mesh(new THREE.CircleGeometry(.012,24),std(0xdff3ff,{op:.55,side:THREE.DoubleSide}));w.scale.set(.42,1.2,1);w.position.set(s*.007,.008,-.012);w.rotation.set(-1.35,0,s*.5);g.add(w)}g.scale.setScalar(1.5);return new THREE.Group().add(g)}};
const items={};for(const k in ITEM)items[k]=add(ITEM[k]());
const bits=add(many(140,new THREE.IcosahedronGeometry(.0042,2),0xf5a623,{r:.3})),drops=add(many(140,new THREE.IcosahedronGeometry(.0042,2),0x45aef0,{r:.1})),puffs=add(many(60,new THREE.IcosahedronGeometry(.008,2),0xdfe6ee,{r:.9,op:.7}));
const rbcG=lathe([[0,.0011],[.0022,.0013],[.0046,.0024],[.0062,.0018],[.0068,0],[.0062,-.0018],[.0046,-.0024],[.0022,-.0013],[0,-.0011]],28);rbcG.computeVertexNormals();
const itemTint={water:0x45aef0,alcohol:0xe39a2a,milk:0xffffff,coffee:0x5a3018,gum:0xff7fb4,pill:0xf0f0f0,food:0xd98b3a,salt:0xffffff,pepper:0xe02418,ice:0xbfeaff,smoke:0x8a9099};

// ── the skin block: solid layers between height maps, cut open at the front ──
const BX=1.0,BZ=.62,NX=110,NZ=44;
function slab(col,o={}){const nv=(NX+1)*(NZ+1),g=new THREE.BufferGeometry(),F=(NX+1)*2,S=(NZ+1)*2,N=nv+F+2*S,p=new Float32Array(N*3),c=new Float32Array(N*3),ix=[];
  for(let j=0;j<NZ;j++)for(let i=0;i<NX;i++){const a=j*(NX+1)+i,b=a+1,d=a+NX+1,e=d+1;ix.push(a,d,b,b,d,e)}
  for(let i=0;i<NX;i++){const a=nv+i*2;ix.push(a,a+1,a+2,a+2,a+1,a+3)}
  for(const s of[0,1])for(let j=0;j<NZ;j++){const a=nv+F+s*S+j*2;s?ix.push(a,a+2,a+1,a+2,a+3,a+1):ix.push(a,a+1,a+2,a+2,a+1,a+3)}
  g.setAttribute('position',new THREE.BufferAttribute(p,3));g.setAttribute('color',new THREE.BufferAttribute(c,3));g.setIndex(ix);
  const m=mesh(g,std(0xffffff,{vc:true,side:THREE.DoubleSide,...o})),base=new THREE.Color(col),q=new THREE.Color();
  m.set=(top,bot,tint)=>{const X=i=>(i/NX*2-1)*BX,Z=j=>-(1-j/NZ)*BZ*2;let k=0;const w=(x,y,z,dk=1)=>{p[k*3]=x;p[k*3+1]=y;p[k*3+2]=z;q.copy(base);if(tint)tint(q,x,z,y);c[k*3]=q.r*dk;c[k*3+1]=q.g*dk;c[k*3+2]=q.b*dk;k++};
   for(let j=0;j<=NZ;j++)for(let i=0;i<=NX;i++)w(X(i),top(X(i),Z(j)),Z(j));for(let i=0;i<=NX;i++){w(X(i),top(X(i),0),0);w(X(i),Math.min(bot(X(i),0),top(X(i),0)),0)}
   for(const s of[0,1])for(let j=0;j<=NZ;j++){const x=s?BX:-BX;w(x,top(x,Z(j)),Z(j),.92);w(x,Math.min(bot(x,Z(j)),top(x,Z(j))),Z(j),.92)}
   g.attributes.position.needsUpdate=g.attributes.color.needsUpdate=true;g.computeVertexNormals()};return m}
const block=new THREE.Group(),epi=slab(0xf0b18e,{r:.55}),derm=slab(0xf08d8a,{r:.5}),fat=slab(0xf8cf62,{r:.45}),pool=slab(0xffffff,{r:.06,op:.72,cc:1}),crust=slab(0x7a2a1c,{r:.85,cc:.05});
block.add(epi,derm,fat,pool,crust);
const fatB=many(110,new THREE.SphereGeometry(.075,20,14),0xfbd873,{r:.4});for(let i=0;i<110;i++)fatB.put(i,(rnd(i)*2-1)*.93,-.62-.2*rnd(i+7),-.02+.03*rnd(i+3),.65+.6*rnd(i+5));block.add(fatB);
const ves=(y,z,col,ph)=>{const c=curve([-1,-.6,-.2,.2,.6,1].map((x,i)=>[x,y+.035*Math.sin(i*2+ph),z])),m=mesh(new THREE.TubeGeometry(c,80,.03,20),std(col,{r:.25}));m.path=c;block.add(m);return m};
const vA=ves(-.40,.012,0xd9252f,0),vV=ves(-.51,.012,0x3a5fd0,1.4),nerve=ves(-.30,.006,0xffd84a,2.6);nerve.scale.set(1,1,.6);
const hairs=new THREE.Group();for(let i=0;i<14;i++){const h=mesh(new THREE.CylinderGeometry(.003,.011,.30,10),std(0x7a4a30,{r:.4}));h.geometry.translate(0,.12,0);h.position.set(-.9+1.8*rnd(i+2),0,-.1-1.0*rnd(i+30));h.userData.r=rnd(i+60);hairs.add(h)}block.add(hairs);
const wood=mesh(new THREE.CylinderGeometry(.034,.012,.72,7),std(0x9b6a36,{r:.9,cc:0,flat:true}));block.add(wood);
const whites=many(46,new THREE.IcosahedronGeometry(.034,3),0xf4f1ff,{r:.4}),reds=many(90,rbcG.clone().scale(5.2,5.2,5.2),0xd8232d,{r:.3}),germs=many(40,new THREE.CapsuleGeometry(.010,.032,6,14),0x55b64a,{r:.4});block.add(whites,reds,germs);add(block,2);
const T=c=>new THREE.Color(c),near=(x,z,r,cz=0)=>Math.exp(-(x*x+(z-cz)*(z-cz))/(r*r));
const BRU=[[0,0xc22a3a],[.28,0x5a2a78],[.55,0x2f3f86],[.75,0x5f8f3a],[1,0xd9b43a]];const bruise=k=>{let i=0;while(i<BRU.length-2&&k>BRU[i+1][0])i++;return T(BRU[i][1]).lerp(T(BRU[i+1][1]),clamp((k-BRU[i][0])/(BRU[i+1][0]-BRU[i][0])))};
function drawBlock(sub,t,d,act){block.visible=true;block.scale.setScalar(1);const u=clamp(t/d),g=act==='shrink'?1-.75*ease(u):act==='swell'?ease(clamp(t/(d*.8))):ease(clamp(t/1.1)),wob=.006*Math.sin(t*2.6);
  const wave=(x,z,a=.012)=>a*Math.sin(x*5+z*3)+a*.6*Math.sin(x*9-z*4+1);let h=(x,z)=>wave(x,z),dt=(x,z)=>-.17+.028*Math.sin(x*17)*Math.cos(z*9),tint=null,dTint=null,crustOn=false,poolOn=false;
  const dome=(x,z,r,a)=>{const q=(x*x+z*z)/(r*r);return q<1?a*Math.pow(1-q,.55):0};
  fatB.visible=nerve.visible=vA.visible=vV.visible=true;hairs.visible=wood.visible=whites.visible=reds.visible=germs.visible=pool.visible=crust.visible=false;
  const red=(k,r=.5)=>(q,x,z)=>q.lerp(T(0xe2453f),clamp(near(x,z,r)*k));
  if(sub==='blister'){const a=.40*g*(1+wob*3);const f=(x,z)=>dome(x,z,.60,a);h=(x,z)=>wave(x,z,.008)+f(x,z);tint=(q,x,z)=>q.lerp(T(0xffd3bd),clamp(f(x,z)*2.2)).lerp(T(0xe9655a),.55*Math.exp(-Math.pow((Math.hypot(x,z)-.68)/.12,2)));poolOn=true;
    const top=(x,z)=>f(x,z)>0?h(x,z)-.075:dt(x,z);epi.set(h,(x,z)=>f(x,z)>.0?Math.max(dt(x,z),h(x,z)-.075):dt(x,z),tint);pool.set(top,dt,(q)=>q.set(0xffe9a8));
    reds.visible=false;whites.visible=true;for(let i=0;i<46;i++){if(i>15){whites.put(i,0,-9,0,0);continue}const x=(rnd(i)-.5)*.8,y0=dt(x,0)+.05,y1=Math.max(y0,top(x,0)-.05);whites.put(i,x+.02*Math.sin(t+i),lerp(y0,y1,.5+.5*Math.sin(t*.8+i*2)),.03,.55*g)}}
  else if(sub==='pimple'){const a=.26*g;const f=(x,z)=>dome(x,z,.34,a);h=(x,z)=>wave(x,z,.008)+f(x,z)+.05*near(x,z,.5);tint=(q,x,z)=>{q.lerp(T(0xe2453f),clamp(near(x,z,.36)*.95));q.lerp(T(0xfff0b0),clamp(1.6*near(x,z,.11)))};poolOn=true;const top=(x,z)=>Math.abs(x)<.2&&f(x,z)>0?h(x,z)-.07:dt(x,z)-.001;pool.set(top,(x,z)=>dt(x,z)-.30*Math.exp(-Math.pow(x/.13,4)),q=>q.set(0xfff2b8));germs.visible=true;for(let i=0;i<40;i++){const y=lerp(-.42,.02+a*.6,rnd(i+4));germs.put(i,(rnd(i)-.5)*.2+.01*Math.sin(t*2+i),y,.02,g,i,t+i,i)}}
  else if(sub==='bruise'){const k=act==='change'||act==='heal'?ease(u):act==='swell'?.25*ease(u):lerp(.05,.45,ease(u)),c=bruise(k);h=(x,z)=>wave(x,z)+.05*near(x,z,.5);tint=(q,x,z)=>q.lerp(c,clamp(1.05*near(x,z+.35,.48)*g*(.85+.15*Math.sin(x*14+z*11))));dTint=(q,x,z,y)=>q.lerp(c,clamp(1.2*Math.exp(-(x*x/.24+Math.pow((y+.34)/.17,2)))*g));reds.visible=true;for(let i=0;i<90;i++){const v=g*(1-ease((k-.5)/.5)),a=rnd(i)*6.283,r=Math.sqrt(rnd(i+9))*.48*clamp(t*.7+.35);reds.put(i,Math.cos(a)*r,-.36+Math.sin(a)*r*.36,.018+.02*rnd(i+3),v*(.6+.5*rnd(i+5)),a+t*.5,i,t*.4)}}
  else if(sub==='scab'){h=(x,z)=>wave(x,z)-.15*near(x,z,.34)*g;tint=red(.7,.55);crustOn=true;const lift=act==='heal'||act==='shrink'?.10*ease(u):0;crust.set((x,z)=>{const q=near(x,z,.42);return q>.25?h(x,z)+(.16*Math.pow(q-.25,.5)+.022*Math.sin(x*31+z*17)*Math.sin(z*27+1))*g+lift:h(x,z)-.02},(x,z)=>near(x,z,.42)>.25?h(x,z)+lift:h(x,z)-.02,(q,x,z)=>q.offsetHSL(0,0,.05*Math.sin(x*40)*Math.sin(z*33)));whites.visible=reds.visible=true;for(let i=0;i<90;i++)i<34?reds.put(i,(rnd(i)-.5)*.7,-.26+.05*Math.sin(t+i)-.12*rnd(i+3),.02,.8*g,i,t*.5+i,i):reds.put(i,0,-9,0,0);for(let i=0;i<46;i++)i<16?whites.put(i,((rnd(i)+t*.05)%1-.5)*.9,-.30-.12*rnd(i+8)+.02*Math.sin(t*1.4+i),.03,g):whites.put(i,0,-9,0,0)}
  else if(sub==='splinter'){const s=ease(clamp(t/.45));h=(x,z)=>wave(x,z)+.07*near(x-.02,z,.34)*g;tint=red(.85,.42);wood.visible=true;wood.position.set(lerp(-.34,-.09,s),lerp(.55,.05,s),.03);wood.rotation.z=.62;whites.visible=germs.visible=true;for(let i=0;i<46;i++){const a=rnd(i)*6.283,k=ease(clamp((t-.5)/(d*.6)-rnd(i+3)*.3)),r=lerp(1.0,.10+.09*rnd(i+5),k);i<30?whites.put(i,.06+Math.cos(a)*r,clamp(-.24+Math.sin(a)*r*.6,-.5,-.14),.05+.02*rnd(i),k>0?1:0):whites.put(i,0,-9,0,0)}for(let i=0;i<40;i++)i<14?germs.put(i,.02+(rnd(i)-.5)*.3+.01*Math.sin(t*3+i),-.22+(rnd(i+6)-.5)*.18,.045,s*(1-.7*u),i,i+t,i):germs.put(i,0,-9,0,0)}
  else if(sub==='bite'){h=(x,z)=>wave(x,z,.008)+dome(x,z,.52,.17*ease(clamp((t-.4)/(d*.6))));tint=red(.9,.46);const m=items.mosquito;m.visible=true;const k=ease(t/.5)*(1-ease((t-d*.55)/.6));m.scale.setScalar(13);m.position.set(0,lerp(1.5,.30,k),.1);m.rotation.set(.1,.9+.2*Math.sin(t),0);whites.visible=true;for(let i=0;i<46;i++)whites.put(i,(rnd(i)-.5)*.9,-.28-.16*rnd(i+2)+.02*Math.sin(t*2+i),.03,i<22?seg(t,.8+rnd(i),1.4+rnd(i)):0)}
  else if(sub==='goosebumps'||sub==='wrinkle'){if(sub==='wrinkle')h=(x,z)=>.055*g*Math.sin(x*15+Math.sin(z*3)*1.2)+wave(x,z,.008);else{h=(x,z)=>{let y=wave(x,z,.008);for(const q of hairs.children){const r=((x-q.position.x)**2+(z-q.position.z)**2)/.0065;if(r<9)y+=.085*g*Math.exp(-r)}return y};hairs.visible=true}}
  else if(sub==='sunburn'){tint=(q,x,z)=>q.lerp(T(0xe53a30),.8*g*(.8+.2*Math.sin(x*6+z*5)));const s=items.sun;s.visible=true;s.scale.setScalar(5.5);s.position.set(.45,.86,-.5);s.rotation.z=t*.4;h=(x,z)=>wave(x,z)+(act==='heal'?.03*Math.sin(x*30)*Math.sin(z*26):0)}
  else{hairs.visible=true;if(act==='pain')tint=red(.9,.5)}
  if(sub==='skin'||sub==='sunburn')hairs.visible=true;
  for(const q of hairs.children){q.position.y=h(q.position.x,q.position.z)-.02;const up=sub==='goosebumps'?g:.15;q.rotation.set(0,0,lerp(.95,.05,up)+.05*Math.sin(t*2+q.userData.r*9))}
  if(sub!=='blister')epi.set(h,dt,tint);derm.set(dt,()=>-.62,dTint);fat.set(()=>-.62,()=>-.88);pool.visible=poolOn;crust.visible=crustOn;
  const col=['pain','shake'].includes(act)?1:0;nerve.material.emissive.set(0xff6a00);nerve.material.emissiveIntensity=(col||['splinter','bite'].includes(sub))?.55+.55*Math.sin(t*9):0}

// ── a toe, an inner ear, the inside of a vessel, a nerve, a muscle ──
const toe=new THREE.Group();{const sk=std(0xefb08c,{r:.55}),b=new THREE.SphereGeometry(1,72,54),p=b.attributes.position;for(let i=0;i<p.count;i++){let x=p.getX(i),y=p.getY(i),z=p.getZ(i);if(z<0)z*=2.2;p.setXYZ(i,x*(z>0?.60:.60-.09*Math.sin(Math.min(1.2,-z)*2.6)),y*(z>0?.44:.44+.05*Math.min(1.5,-z)),z*.82)}b.computeVertexNormals();toe.add(mesh(b,sk));
  const nail=(col,o,lift)=>{const g=new THREE.PlaneGeometry(1,1,40,40),q=g.attributes.position;for(let i=0;i<q.count;i++){const u=q.getX(i)*2,v=q.getY(i)*2,x=.44*u*(v<0?Math.sqrt(1-.80*Math.pow(v,4)):Math.sqrt(1-.38*Math.pow(v,6))),z=.10+v*.50+(v>0?-.10*u*u*v:0);q.setXYZ(i,x,.455*Math.sqrt(Math.max(0,1-(x/.62)**2-Math.max(0,z/.86)**2*.55))+lift,z)}g.computeVertexNormals();return mesh(g,std(col,{side:THREE.DoubleSide,...o}))};
  toe.bed=nail(0xf29a94,{r:.6},.012);toe.bl=nail(0x3a0d1c,{r:.4,op:0},.022);toe.nail=nail(0xffe9dc,{r:.12,cc:1,op:.62},.042);toe.add(toe.bed,toe.bl,toe.nail);
  toe.sw=mesh(new THREE.SphereGeometry(.17,40,30),std(0xe0453f,{r:.35}));toe.sw.scale.set(.75,.62,1.7);toe.add(toe.sw);
  toe.g=many(40,new THREE.CapsuleGeometry(.012,.035,6,12),0x55b64a);toe.add(toe.g)}add(toe,2);
const ball=new THREE.Group();{const cut=(r,m,a=0,l=6.2832)=>{const q=mesh(new THREE.SphereGeometry(r,72,48,a,l),m);return q};
  ball.add(cut(.72,std(0xfffaf4,{r:.18,cc:1})));const iris=mesh(new THREE.SphereGeometry(.735,72,40,0,6.2832,0,.52),new THREE.ShaderMaterial({uniforms:{p:{value:.18},c:{value:new THREE.Color(0x2f86c9)}},vertexShader:'varying vec3 q;void main(){q=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
   fragmentShader:'uniform float p;uniform vec3 c;varying vec3 q;void main(){float r=length(q.xz)/.735,a=atan(q.z,q.x);float s=.5+.5*sin(a*46.+sin(a*13.)*3.);vec3 k=mix(c*1.5,c*.45,smoothstep(p,.49,r)+.25*s);k=mix(k,vec3(.95,.72,.30),.5*(1.-smoothstep(p,p+.09,r)));k=mix(vec3(.01),k,smoothstep(p-.012,p+.012,r));k*=1.-.75*smoothstep(.43,.495,r);gl_FragColor=vec4(k,1.);\n#include <colorspace_fragment>\n}'}));iris.rotation.x=Math.PI/2;ball.add(iris);ball.iris=iris.material;
  const co=mesh(new THREE.SphereGeometry(.47,64,32,0,6.2832,0,1.0),glass(0xe8f6ff,{rim:0xffffff,base:.05,op:.35,pw:2.5}));co.rotation.x=Math.PI/2;co.position.z=.40;ball.add(co);
  const nv=mesh(new THREE.TubeGeometry(curve([[0,0,-.62],[.05,-.02,-1.0],[.2,-.08,-1.5]]),40,.17,28),std(0xf7c66a));ball.add(nv);
  for(let i=0;i<18;i++){const a=i/18*6.283+rnd(i)*.2,P=[];for(let k=0;k<26;k++){const th=2.75-k*.068,w=a+.16*Math.sin(k*.5+i)*(k/25),R=.7215;P.push([Math.sin(th)*Math.cos(w)*R,Math.sin(th)*Math.sin(w)*R,Math.cos(th)*R])}const v=mesh(new THREE.TubeGeometry(curve(P),40,.006,6),std(0xd8323a));ball.add(v);(ball.v??=[]).push(v)}
  for(let i=0;i<4;i++){const a=i*Math.PI/2+.5,x=Math.cos(a),y=Math.sin(a),m=mesh(new THREE.TubeGeometry(curve([[x*.68,y*.68,.18],[x*.80,y*.80,-.25],[x*.62,y*.62,-.85],[x*.30,y*.30,-1.4]]),40,.10,16),std(0xc9474a));ball.add(m)}}add(ball,2);
const maw=new THREE.Group();{const fl=std(0xb3303c,{side:THREE.BackSide,r:.4}),cav=mesh(new THREE.SphereGeometry(1,64,48),fl);cav.scale.set(.98,.86,1.5);cav.position.z=-1.0;maw.add(cav);
  const lip=mesh(new THREE.TorusGeometry(.92,.17,28,90),std(0xdf6a78,{r:.3,cc:.8}));lip.scale.set(1.02,.86,.8);maw.add(lip);const face=mesh(new THREE.RingGeometry(.98,3.4,90),std(0xf0b08c,{r:.6}));face.scale.set(1.02,.86,1);face.position.z=-.05;maw.add(face);
  const tg=mesh(new THREE.SphereGeometry(1,64,40),std(0xe8697c,{r:.45})),p=tg.geometry.attributes.position;for(let i=0;i<p.count;i++){const x=p.getX(i),y=p.getY(i),z=p.getZ(i);p.setXYZ(i,x*.60,y*.24-.09*Math.max(0,y)*Math.exp(-x*x*60),z*.95)}tg.geometry.computeVertexNormals();tg.position.set(0,-.55,-.62);tg.rotation.x=.16;maw.add(tg);maw.tg=tg;
  for(const up of[1,-1])for(let i=0;i<12;i++){const a=(i-5.5)*.225,w=Math.abs(i-5.5)<1?.115:.092,b=mesh(new THREE.CapsuleGeometry(w,.10,10,20),std(0xfffdf4,{r:.12,cc:1}));b.scale.z=.62;b.position.set(Math.sin(a)*.80,up*(Math.cos(a)*.17+.50),-.30-.42*(1-Math.cos(a))-.05);b.rotation.y=a*.8;maw.add(b)}
  const uv=mesh(new THREE.CapsuleGeometry(.075,.26,12,24),std(0xe25a68,{r:.25}));uv.position.set(0,.28,-1.75);maw.add(uv);maw.uv=uv;for(const s of[-1,1]){const ar=mesh(new THREE.TorusGeometry(.62,.10,20,50,1.58),std(0xd44a58));ar.position.set(0,-.18,-1.7);ar.rotation.z=s>0?0:Math.PI-1.58;maw.add(ar);const to=mesh(new THREE.IcosahedronGeometry(.23,10),std(0xe0505f,{r:.3}));to.scale.set(.75,1.15,.8);to.position.set(s*.52,-.03,-1.42);maw.add(to);(maw.to??=[]).push(to)}
  maw.st=many(16,new THREE.IcosahedronGeometry(.05,3),0xfff3bf,{r:.7});maw.add(maw.st);maw.ul=mesh(new THREE.SphereGeometry(.10,32,20),std(0xfff6dc,{r:.5}));maw.ul.scale.set(1.25,.75,.35);maw.ul.position.set(.30,-.80,.135);maw.ur=mesh(new THREE.SphereGeometry(.15,32,20),std(0xe02a2a,{r:.4}));maw.ur.scale.set(1.25,.75,.30);maw.ur.position.set(.30,-.80,.122);maw.add(maw.ul,maw.ur)}add(maw,2);
const ear=new THREE.Group();{const P=[];for(let i=0;i<=120;i++){const u=i/120,a=u*2.6*6.283,r=lerp(.30,.045,u);P.push(V3(-.36+Math.cos(a)*r,-.16+Math.sin(a)*r,.18*u))}ear.coch=mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(P),260,.066,24),std(0xb58be8,{r:.25}));ear.add(ear.coch);
  for(let i=0;i<3;i++){const m=mesh(new THREE.TorusGeometry(.2,.036,20,60),std(0x8f6fe0,{r:.25}));m.position.set(-.16+.05*i,.30,-.02*i);m.rotation.set(i===1?1.3:0,i===2?1.2:.2,i*.7);ear.add(m)}
  ear.drum=mesh(new THREE.SphereGeometry(.25,48,24,0,6.3,0,.95),std(0xffd9c2,{op:.85,side:THREE.DoubleSide}));ear.drum.rotation.z=Math.PI/2-.25;ear.drum.position.set(.50,-.12,0);ear.add(ear.drum);
  const cn=mesh(new THREE.CylinderGeometry(.27,.36,.62,48,1,true),std(0xf0b18e,{side:THREE.DoubleSide,r:.6}));cn.rotation.z=Math.PI/2;cn.position.set(.72,-.12,-.0);cn.material.clippingPlanes=null;ear.add(cn);cn.scale.set(1,1,1);cn.visible=false;
  const bn=(p,r)=>{const m=mesh(new THREE.TubeGeometry(curve(p),30,r,14),std(0xfff3dc,{r:.4}));ear.add(m)};bn([[.32,-.14,0],[.27,.04,.02],[.24,.14,.02]],.03);bn([[.24,.13,.02],[.14,.10,.03],[.08,.0,.03]],.03);bn([[.08,.0,.03],[-.02,-.04,.04],[-.10,-.06,.05]],.026);
  ear.tube=mesh(new THREE.TubeGeometry(curve([[.22,-.26,0],[.10,-.50,.03],[-.10,-.78,.06],[-.30,-1.05,.08]]),40,.055,20),std(0xf08d8a,{r:.4}));ear.add(ear.tube)}add(ear,2);
const vessel=new THREE.Group();{const g=new THREE.CylinderGeometry(1,1,9,80,60,true),p=g.attributes.position;for(let i=0;i<p.count;i++){const y=p.getY(i),a=Math.atan2(p.getZ(i),p.getX(i)),k=1+.035*Math.sin(y*3+a*2)+.02*Math.sin(a*7+y*5);p.setX(i,p.getX(i)*k);p.setZ(i,p.getZ(i)*k)}g.computeVertexNormals();vessel.wall=mesh(g,std(0xe8636b,{side:THREE.BackSide,r:.5}));vessel.wall.rotation.x=Math.PI/2;vessel.add(vessel.wall);
  vessel.r=many(150,rbcG.clone().scale(28,28,28),0xdb2630,{r:.28});vessel.w=many(16,new THREE.IcosahedronGeometry(.17,5),0xf3efff,{r:.45});vessel.i=many(60,new THREE.IcosahedronGeometry(.06,3),0xffc93a,{r:.2});vessel.b=many(30,new THREE.CapsuleGeometry(.045,.14,8,16),0x55b64a);vessel.add(vessel.r,vessel.w,vessel.i,vessel.b)}add(vessel,2);
const neuron=new THREE.Group();{const m=std(0xf7b955,{r:.35}),tb=(p,r)=>{const o=mesh(new THREE.TubeGeometry(curve(p),60,r,16),m);neuron.add(o);return o};const s=new THREE.IcosahedronGeometry(.24,10);neuron.add(mesh(s,m));neuron.nu=mesh(new THREE.IcosahedronGeometry(.10,5),std(0xe2703a));neuron.nu.position.set(0,.02,.19);neuron.add(neuron.nu);
  for(let i=0;i<8;i++){const a=.9+i*.63,x=Math.cos(a),y=Math.sin(a),z=(rnd(i)-.5)*.6;tb([[x*.15,y*.15,z*.1],[x*.42,y*.40,z*.4],[x*.62+.1*Math.sin(i*3),y*.66,z*.7]],.034);tb([[x*.42,y*.40,z*.4],[x*.55-y*.16,y*.55+x*.16,z*.4],[x*.68-y*.30,y*.74+x*.22,z*.3]],.02)}
  neuron.ax=curve([[.1,-.15,0],[.2,-.5,.05],[-.05,-.95,.0],[.12,-1.4,.05],[0,-1.9,0]]);neuron.add(mesh(new THREE.TubeGeometry(neuron.ax,90,.045,16),m));for(let i=0;i<6;i++){const u=.16+i*.14,q=neuron.ax.getPointAt(u),b=mesh(new THREE.CapsuleGeometry(.085,.12,12,24),std(0xfff0d2,{r:.35}));b.position.copy(q);b.quaternion.setFromUnitVectors(V3(0,1,0),neuron.ax.getTangentAt(u));neuron.add(b)}
  neuron.sp=many(26,new THREE.IcosahedronGeometry(.055,3),0x38b6ff,{em:0x1590ff,ei:1});neuron.add(neuron.sp)}add(neuron,2);
const fibre=new THREE.Group();{fibre.f=[];for(let i=0;i<19;i++){const ring=i===0?0:i<7?1:2,a=(i<7?i:(i-7)/12*6)*Math.PI/3,r=ring*.225,g=new THREE.CylinderGeometry(.115,.115,2.6,28,70),p=g.attributes.position;for(let k=0;k<p.count;k++){const y=p.getY(k),q=1+.055*Math.sin(y*34);p.setX(k,p.getX(k)*q);p.setZ(k,p.getZ(k)*q)}g.computeVertexNormals();const m=mesh(g,std(i%3?0xd4544c:0xc23f3b,{r:.35}));m.position.set(Math.cos(a)*r,0,Math.sin(a)*r);fibre.f.push(m);fibre.add(m)}fibre.rotation.set(0,0,.5)}add(fibre,2);
// liquid inside a hollow organ: the organ's own mesh, a little smaller, cut at a level
const liquid=k=>{const m=mesh(geo[k],new THREE.ShaderMaterial({side:THREE.DoubleSide,uniforms:{y:{value:0},t:{value:0},col:{value:new THREE.Color(0xf6c62e)}},vertexShader:'varying vec3 q,n;void main(){q=position;n=normalize(normalMatrix*normal);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
   fragmentShader:'uniform float y,t;uniform vec3 col;varying vec3 q,n;void main(){if(q.y>y+.0012*sin(q.x*190.+t*5.))discard;float l=.62+.4*max(0.,dot(normalize(n),normalize(vec3(-.5,.7,.6))));gl_FragColor=vec4(gl_FrontFacing?col*l:min(col*1.25,vec3(1.)),1.);\n#include <colorspace_fragment>\n}'}));
  m.position.copy(C[k]).negate();const g=new THREE.Group();g.add(m);g.mat=m.material;add(g,2);g.k=k;const b=geo[k].boundingBox;g.level=(f,t,s,col)=>{g.visible=true;g.position.copy(C[k]);g.scale.setScalar(s*.95);g.mat.uniforms.y.value=lerp(b.min.y,b.max.y,f);g.mat.uniforms.t.value=t;if(col!=null)g.mat.uniforms.col.value.set(col)};return g};
const LQ={stomach:liquid('stomach'),bladder:liquid('bladder')},veil={};for(const k of['stomach','bladder']){const m=mesh(geo[k],glass(LOOK[k][0],{rim:0xb8433a,base:.26,op:.7,pw:1.6}));m.position.copy(C[k]).negate();const g=new THREE.Group();g.add(m);g.position.copy(C[k]);add(g,3);veil[k]=g}

// ── views: what is shown, where the camera looks, how close ──
const TR='skin bone jaw eyes';
const VIEW={body:[TR+' brain ventricle atria lungs airway liver stomach sbowel colon kidney bladder',[0,.98,0],3.9],
 head:['skin bone jaw eyes brain',[0,1.60,0],.95],brain:['skin brain stem eyes',[0,1.62,0],.66],eye:['skin eyes brain',[.031,1.596,.055],.24],mouth:['skin jaw tongue lip bone',[0,1.535,.05],.44],tonsils:['skin jaw tongue epiglottis larynx',[0,1.530,.03],.40],
 throat:['skin bone jaw tongue esophagus airway larynx epiglottis',[0,1.49,.01],.66],nose:['skin bone jaw eyes brain airway larynx',[0,1.57,.05],.62],
 heart:['skin bone ventricle atria coronary artery vein',[.025,1.30,.02],.62],lungs:['skin bone airway lungs larynx',[0,1.33,0],.86],stomach:['skin bone esophagus stomach duod liver',[.02,1.20,.03],.72],
 liver:['skin bone liver gall stomach pancreas',[-.02,1.18,.02],.66],kidneys:['skin bone kidney adrenal ureter bladder',[0,1.05,0],.80],bladder:['skin bone kidney ureter bladder',[0,.925,0],.50],
 pancreas:['skin bone pancreas duod kidney',[.01,1.13,.02],.52],intestines:['skin bone stomach duod sbowel colon',[0,1.03,.04],.80],muscles:['skin bone jaw eyes muscle calf tendon',[0,1.15,0],2.4],calf:['skin bone calf tendon',[.07,.33,-.03],.95],
 foot:['skin bone',[.10,.06,.03],.62],hand:['skin bone handv',[.27,.82,.02],.62],bones:['skin bone jaw eyes',[0,1.25,0],1.7],spine:['skin bone',[0,1.30,-.03],1.15],vessels:[TR+' ventricle atria artery vein',[0,1.36,0],1.0],arm:['skin bone muscle handv',[.21,1.18,0],.95]};
const BACK=['spine','calf'],SKIN=['skin','blister','bruise','scab','splinter','pimple','goosebumps','wrinkle','bite','sunburn'],OWN={toenail:toe,ear,eye:ball,tonsils:maw,mouth:maw,blood:vessel,nerve:neuron,fibres:fibre,...Object.fromEntries(SKIN.map(k=>[k,block]))};
const FOCUS={brain:'brain stem',eye:'eyes',mouth:'lip tongue',tonsils:'tongue',throat:'esophagus',heart:'ventricle atria',lungs:'lungs airway',stomach:'stomach',liver:'liver',kidneys:'kidney',bladder:'bladder',pancreas:'pancreas',intestines:'sbowel colon',calf:'calf',muscles:'muscle',head:'brain',hand:'handv',bones:'bone',spine:'bone',vessels:'artery',nose:'airway',arm:'muscle',foot:'bone',body:''};
window.VIEWS=[...new Set([...Object.keys(VIEW),...Object.keys(OWN)])];window.ITEMS=Object.keys(ITEM);
const BG=[['#dff3ff','#8fcdf5','#4d9fe0'],['#fff3da','#ffd98a','#f3ab4a'],['#e2fbf0','#9fe6c8','#4fbf9a'],['#efe8ff','#c8b5f7','#9379df'],['#ffe9e6','#ffb9ac','#ee7f73'],['#e3fbfb','#92e2e2','#43b1ba']];
function backdrop(i,t){const q=BG[i%BG.length],cy=TALL?H*.44:H*.5,g=c2.createRadialGradient(W/2,cy,30*U,W/2,cy,(TALL?1150:1150)*U);g.addColorStop(0,q[0]);g.addColorStop(.5,q[1]);g.addColorStop(1,q[2]);c2.fillStyle=g;c2.fillRect(0,0,W,H);
  c2.save();for(let k=0;k<14;k++){const x=((rnd(k+i*9)+t*.008*(k%2?1:-1))%1+1)%1*W,y=((rnd(k+50+i*7)-t*.012*(1+rnd(k)))%1+1)%1*H,r=(18+70*rnd(k+90))*U;c2.fillStyle=`rgba(255,255,255,${.10+.12*rnd(k+20)})`;c2.beginPath();c2.arc(x,y,r,0,7);c2.fill()}c2.restore()}
const project=p=>{const v=p.clone().project(cam);return[(v.x+1)/2*W,(1-v.y)/2*H]};
const beatAt=(t,bpm)=>{const u=(t*bpm/60)%1;return Math.exp(-u*7)*Math.sin(Math.min(1,u*8)*Math.PI/2)*1.3};
const flow=(m,c,t,n,o={})=>{m.visible=true;for(let i=0;i<m.count;i++){if(i>=n){m.put(i,0,-99,0,0);continue}const u=(t*(o.sp??.35)+i/n)%1,p=c.getPointAt(lerp(o.a??0,o.b??1,u)),r=o.r??.006;m.put(i,p.x+(rnd(i)-.5)*r*2,p.y+(rnd(i+3)-.5)*r*2,p.z+(rnd(i+6)-.5)*r*2,(o.s??1)*(.7+.6*rnd(i+9)),t*2+i,i)}};
const inBox=(m,k,t,n,o={})=>{m.visible=true;const a=geo[k].attributes.position,c=C[k];for(let i=0;i<m.count;i++){if(i>=n){m.put(i,0,-99,0,0);continue}const j=Math.floor(rnd(i*3.7+(o.seed??0))*a.count),f=o.f??.7;m.put(i,lerp(c.x,a.getX(j),f)+.003*Math.sin(t*1.7+i),lerp(c.y,a.getY(j),f)+.003*Math.sin(t*2+i*2),lerp(c.z,a.getZ(j),f)+.003*Math.cos(t+i*3),(o.s??1)*(.6+.7*rnd(i+9))*seg(t,rnd(i)*.8,rnd(i)*.8+.4))}};

function build(S,t,d){const sub=S.subject,act=S.action||'still',own=OWN[sub];for(const k in G){G[k].visible=false;G[k].scale.setScalar(1);G[k].position.copy(k==='lungs'?V3():C[k]);const m=M[k]?.material;if(m?.emissive){m.emissive.set(0xff2a1a);m.emissiveIntensity=0}}for(const p of props)p.visible=false;bits.material.color.set(itemTint[S.item]??0xf5a623);bits.material.emissiveIntensity=0;
  let tgt,dist,yaw=0,pitch=.05;const u=clamp(t/d),dir=S.seed%2?1:-1,bpm=S.rate==='fast'?150:S.rate==='slow'?48:80;
  if(own){const z={toenail:[[.06,.05,.0],4.4],ear:[[.02,-.20,0],5.0],blood:[[0,0,-1],3.4],nerve:[[0,-.42,0],5.8],fibres:[[0,0,0],5.0],eye:[[0,0,-.1],5.0],tonsils:[[0,-.10,-.9],4.9],mouth:[[0,-.08,-.3],5.4]}[sub]??[[0,-.22,-.30],5.3];tgt=V3(...z[0]);dist=z[1];pitch={blood:0,toenail:.80,nerve:.05,ear:.08,fibres:.1,eye:.06,tonsils:.02,mouth:.02}[sub]??.36;yaw=sub==='blood'?0:sub==='toenail'?.42:sub==='tonsils'?.06*dir:sub==='mouth'?.2*dir:sub==='eye'?.30*dir:.30*dir;own.visible=true}
  if(SKIN.includes(sub))drawBlock(sub,t,d,act);
  if(sub==='toenail'){const blk=act==='bleed'||S.black;toe.bl.material.opacity=blk?.92*ease(clamp(t/(d*.6))):0;toe.nail.material.opacity=blk?.28:.62;const k=blk?.0:act==='heal'?1-.7*ease(u):.6+.4*ease(u)+.06*Math.sin(t*7);toe.sw.visible=!blk;toe.sw.position.set(.47,.31,.42);toe.sw.scale.set(.75*k,.62*k,1.7*k);toe.sw.material.emissive.set(0xff2a1a);toe.sw.material.emissiveIntensity=.25+.25*Math.sin(t*7);toe.g.visible=!blk;for(let i=0;i<40;i++)i<16?toe.g.put(i,.36+.12*(rnd(i)-.5),.40+.04*rnd(i+4),.50+.30*(rnd(i+7)-.5),seg(t,rnd(i),rnd(i)+.4),i,t+i,i):toe.g.put(i,0,-99,0,0)}
  if(sub==='eye'){ball.iris.uniforms.p.value=.15+(act==='swell'?.12*ease(u):act==='shrink'?-.07*ease(u):.02*Math.sin(t*1.6));const k=['pain','swell','fight'].includes(act)||S.item==='phone';for(const v of ball.v)v.scale.setScalar(1.003);ball.children[0].material.color.set(0xfffaf4).lerp(T(0xff9a90),act==='pain'?.45*ease(u):0);ball.rotation.set(.05*Math.sin(t*1.3),.10*Math.sin(t*.9),0)}
  if(sub==='tonsils'||sub==='mouth'){const st=sub==='tonsils',o=1+.03*Math.sin(t*1.8);maw.uv.rotation.z=.12*Math.sin(t*2.4);maw.uv.visible=true;maw.tg.position.y=-.55-.03*Math.sin(t*1.8);maw.to.forEach(m=>{m.scale.set(.75,1.15,.8).multiplyScalar(['swell','pain'].includes(act)&&st?1.12+.05*Math.sin(t*5):o)});maw.st.visible=st;for(let i=0;i<16;i++){const s=i%2?1:-1;maw.st.put(i,s*(.45+.10*(rnd(i)-.5)),-.03+.34*(rnd(i+4)-.5),-1.24+.03*rnd(i+8),(.6+.7*rnd(i+3))*pop(t,.2+i*.05))}
    const ul=sub==='mouth'&&['pain','swell','heal','fight'].includes(act)&&!S.item;maw.ul.visible=maw.ur.visible=ul;if(act==='heal'){const k=1-.8*ease(u);maw.ul.scale.set(1.25*k,.75*k,.35*k)}else maw.ul.scale.set(1.25,.75,.35)}
  if(sub==='ear'){const v=act==='still'?0.004:.02;ear.drum.position.x=.50+v*Math.sin(t*38);ear.coch.scale.setScalar(1+v*.6*Math.sin(t*38));ear.coch.material.emissive.set(0x7a3cff);ear.coch.material.emissiveIntensity=act==='still'?0:.25+.2*Math.sin(t*9)}
  if(sub==='blood'){const sp=S.rate==='fast'?1.5:S.rate==='slow'?.35:.8;const put=(m,n,o,s,rs=1)=>{m.visible=n>0;for(let i=0;i<m.count;i++){if(i>=n){m.put(i,0,-99,0,0);continue}const z=-9+((rnd(i+o)*8.4+t*sp*(.8+.5*rnd(i+o+3)))%8.4),a=rnd(i+o+11)*6.283,r=(.22+.62*Math.sqrt(rnd(i+o+17)))*rs;m.put(i,Math.cos(a)*r,Math.sin(a)*r,z,z>-.6?0:s*(.8+.35*rnd(i+5)),t*.7+i,i*2+t*.4,i)}};put(vessel.r,act==='shrink'?70:150,0,1);put(vessel.w,['heal','fight'].includes(act)?14:3,300,1);put(vessel.b,act==='fight'?22:0,500,1);put(vessel.i,S.item||act==='flow'?46:0,700,1);vessel.i.material.color.set(itemTint[S.item]??0xffc93a);const k=act==='shrink'?lerp(1,.68,ease(u)):act==='swell'?lerp(.8,1.12,ease(u)):1;vessel.scale.set(k,k,1)}
  if(sub==='nerve'){const n=act==='pain'?26:12;for(let i=0;i<26;i++){if(i>=n){neuron.sp.put(i,0,-99,0,0);continue}const q=((t*(act==='pain'?.9:.45)+i/n)%1),p=neuron.ax.getPointAt(act==='pain'?1-q:q);neuron.sp.put(i,p.x+(rnd(i)-.5)*.16,p.y,p.z+.10+.05*rnd(i+2),1)}neuron.sp.material.color.set(act==='pain'?0xff4a3a:0x38b6ff);neuron.sp.material.emissive.set(act==='pain'?0xff2a10:0x1590ff)}
  if(sub==='fibres'){const k=act==='swell'?lerp(.8,1.25,ease(u)):act==='shrink'?lerp(1.15,.7,ease(u)):act==='pain'||act==='shake'?1+.10*Math.sin(t*14):1+.12*Math.sin(t*2.4);fibre.scale.set(k,1/Math.sqrt(k),k);fibre.f.forEach((m,i)=>{m.material.emissive.set(0xff2a1a);m.material.emissiveIntensity=act==='pain'?.25*rnd(i)+.25*Math.max(0,Math.sin(t*9+i)):0})}
  let pain=null;
  if(!own){const v=VIEW[sub]??VIEW.body;for(const k of v[0].split(' '))if(G[k])G[k].visible=true;tgt=V3(...v[1]);dist=v[2];const f=(FOCUS[sub]??'').split(' ').filter(k=>G[k]);
   yaw=(BACK.includes(sub)?Math.PI:0)+.42*dir;if(['throat','nose','tonsils'].includes(sub))yaw=(sub==='tonsils'?.55:1.05)*dir;if(sub==='brain')yaw=.95*dir;if(sub==='foot')pitch=.45;if(sub==='hand')yaw=.35;if(sub==='eye')yaw=.25;
   const bt=beatAt(t,bpm),br=Math.sin(t*(S.rate==='fast'?5:S.rate==='slow'?1:2));
   if(G.ventricle.visible){G.ventricle.scale.setScalar(1-.09*bt);G.coronary.scale.setScalar(1-.09*bt);G.atria.scale.setScalar(1-.07*beatAt(t+.13,bpm))}
   if(G.lungs.visible){const k=act==='shrink'?lerp(1,.72,ease(u)):1+.045*br;G.lungs.scale.set(k,1+(k-1)*.6,k);G.lungs.position.set(0,1.32*(1-G.lungs.scale.y),0)}
   if(sub==='stomach'||sub==='intestines')for(const k of f)G[k].scale.set(1+.018*Math.sin(t*2.6),1-.018*Math.sin(t*2.6),1);
   const each=fn=>f.forEach(fn),hot=k=>each(q=>{const m=M[q]?.material;if(m?.emissive)m.emissiveIntensity=k});
   if(act==='swell')each(k=>{if(k!=='bone')G[k].scale.multiplyScalar(lerp(.95,1.28,ease(clamp(t/(d*.75)))))});
   if(act==='shrink'&&sub!=='lungs')each(k=>{if(k!=='bone')G[k].scale.multiplyScalar(lerp(1.08,.74,ease(u)))});
   if(act==='shake')each(k=>{G[k].position.x+=.0025*Math.sin(t*46);G[k].position.y+=.0018*Math.sin(t*39)});
   if(act==='pain'){hot(.28+.30*Math.max(0,Math.sin(t*7)));pain=1}
   if(act==='glow'){each(q=>M[q]?.material.emissive?.set(0xffa21a));hot(.22+.22*Math.sin(t*4))}
   if(act==='fill'&&LQ[sub]){const lv=lerp(.12,.93,ease(clamp(t/(d*.85)))),s=lerp(.92,sub==='bladder'?1.45:1.22,lv);G[sub].visible=false;veil[sub].visible=true;veil[sub].scale.setScalar(s);LQ[sub].level(lv,t,s,sub==='bladder'?0xf6c62e:itemTint[S.item]??0xe8a24a)}
   const it=items[S.item];
   if(act==='flow'||act==='fill'||(S.item&&['throat','stomach','mouth','intestines'].includes(sub))){const m=['water','ice'].includes(S.item)?drops:bits;if(['lungs','nose'].includes(sub))flow(S.item==='smoke'?puffs:drops,AIR,t,S.item==='smoke'?36:30,{sp:.4,r:.008,s:.8});else if(sub==='intestines')flow(m,GUT,t,60,{sp:.10,r:.006});else if(['brain','head','heart','liver','kidneys','pancreas','muscles','bladder'].includes(sub)&&act==='flow')inBox(m,f[0],t,90,{f:.85,s:sub==='muscles'?2:.9});else if(['throat','stomach','mouth'].includes(sub))flow(m,EAT,t,sub==='mouth'?16:46,{sp:.45,b:sub==='mouth'?.25:1,r:.006,s:.9});else if(sub==='vessels'||sub==='body')flow(m,EAT,t,40)}
   if(it){it.visible=true;const s=dist*.80,dx=.082*dist*-dir,k=out(clamp(t/.55));const right=V3(Math.cos(yaw),0,-Math.sin(yaw)),fw=V3(Math.sin(yaw),0,Math.cos(yaw));
     if(S.item==='smoke'&&['lungs','nose','throat','mouth'].includes(sub)){puffs.visible=true}
     if(['throat','head','nose'].includes(sub)&&!['phone','sun','bolt','smoke','mosquito'].includes(S.item)&&sub!=='stomach'){const q=(t%1.7)/1.7,a=V3(0,1.50,.26),b=V3(0,1.538,.115);it.position.lerpVectors(a,b,ease(q*1.25));it.scale.setScalar(lerp(.9,.35,ease(q*1.25))*(q>.85?0.0001:1));it.rotation.set(.3,t,.2)}
     else{it.position.copy(tgt).addScaledVector(right,lerp(dx*2.6,dx,k)).addScaledVector(fw,dist*.18);it.position.y+=dist*(TALL?-.115:-.02)+.01*dist*Math.sin(t*2.2);it.scale.setScalar(s*.92);it.rotation.set(.22,yaw+(['phone','sun','bolt'].includes(S.item)?.3*Math.sin(t):t*.8),0)}}
   if(sub==='tonsils'){bits.visible=true;bits.material.color.set(0xfff6cf);for(let i=0;i<140;i++){const s=i%2?1:-1;i<18?bits.put(i,s*(.016+.004*rnd(i)),1.520+.018*(rnd(i+4)-.5),.012+.010*(rnd(i+8)-.5),.55+.5*rnd(i+3)):bits.put(i,0,-99,0,0)}}
   if(sub==='mouth'&&act==='pain'){bits.visible=true;bits.material.color.set(0xfffbe8);for(let i=0;i<140;i++)bits.put(i,i?0:.010,i?-99:1.527,.0885,i?0:1.25)}
   if(pain){const c=sub==='mouth'?V3(.010,1.527,.089):sub==='tonsils'?V3(.016,1.52,.012):sub==='foot'?V3(.115,.03,.12):f[0]&&f[0]!=='bone'&&!['muscle','artery','handv'].includes(f[0])?C[f[0]]:tgt;pain=c.clone();if(sub==='calf')pain.x=.07}}
  else if((act==='pain'||S.pain)&&!['blood','nerve'].includes(sub))pain=sub==='toenail'?V3(.47,.36,.45):sub==='ear'?V3(.45,-.12,.05):sub==='mouth'?V3(.30,-.80,.16):sub==='tonsils'?V3(.52,-.03,-1.2):sub==='eye'?V3(0,0,.72):V3(0,.10,.0);
  if(sub==='mouth'&&items[S.item]){const it=items[S.item];it.visible=true;const q=clamp((t%2.4)/1.5);it.position.set(0,lerp(-1.5,-.18,ease(q)),lerp(1.4,-.55,ease(q)));it.scale.setScalar(lerp(11,6.5,q));it.rotation.set(.3,t*1.2,0)}
  else if(own&&S.item&&items[S.item]&&!['blood'].includes(sub)&&S.item!=='mosquito'&&sub!=='sunburn'){const it=items[S.item];it.visible=true;it.position.set(-.62*dir,.62+.03*Math.sin(t*2),.35);it.scale.setScalar(5);it.rotation.set(.2,t*.8,0)}
  // camera: a slow orbit, a push-in, and on the opening shot a fast dive from far away
  const mv=S.seed%3,orbit=(mv===0?.34:.18)*dir*(u-.5),push=mv===1?lerp(1.12,.92,ease(u)):mv===2?lerp(.94,1.06,ease(u)):lerp(1.06,.96,u),dive=S.role==='question'?lerp(own?1.6:3.2,1,out(t/.75)):lerp(1.10,1,out(t/.35));
  const D=dist*push*dive*(TALL?1:.86),Y=yaw+orbit+(S.role==='question'?.7*dir*(1-out(t/.8)):0),aim=tgt.clone();if(S.role==='question'&&!own)aim.y=lerp(1.05,tgt.y,out(t/.7));
  cam.position.set(aim.x+D*Math.cos(pitch)*Math.sin(Y),aim.y+D*Math.sin(pitch),aim.z+D*Math.cos(pitch)*Math.cos(Y));if(sub==='blood'){cam.position.set(.10*Math.sin(t*.7),.08*Math.cos(t*.6),1.2);aim.set(0,0,-4)}cam.lookAt(aim);
  if(sub==='blood')cam.setViewOffset(W,H,0,0,W,H);else cam.setViewOffset(W,H,S.plain&&!TALL?-W*.19:0,H*(!TALL?.02:S.role==='question'?-.07:S.role==='answer'?-.02:.035),W,H);cam.updateProjectionMatrix();cam.updateMatrixWorld();return pain}

// ── words on screen ──
const F='"Inter Display","Inter","DejaVu Sans"';
const font=s=>{c2.font=`900 ${s}px ${F}`};
function lines(txt,max,size,rows){let s=size;for(;;){font(s);const o=[];let c='';for(const w of txt.split(' ')){const n=c?c+' '+w:w;if(c&&c2.measureText(n).width>max){o.push(c);c=w}else c=n}o.push(c);if((o.length<=rows&&o.every(l=>c2.measureText(l).width<=max))||s<30*U)return[o,s];s*=.93}}
function card(txt,y,o){const k=o.k;if(k<=0||!txt)return y;const[L,s]=lines(txt,W*(TALL?.80:.5),o.size*U,o.rows??2),lh=s*1.12,pad=s*.52,w=Math.max(...L.map(l=>c2.measureText(l).width))+pad*2.0,h=lh*L.length+pad*1.25;c2.save();c2.translate(W/2,y+h/2);c2.scale(k,k);
  c2.shadowColor='rgba(16,32,64,.30)';c2.shadowBlur=36*U;c2.shadowOffsetY=12*U;c2.fillStyle=o.bg??'#fff';c2.beginPath();c2.roundRect(-w/2,-h/2,w,h,Math.min(h*.32,46*U));c2.fill();c2.shadowColor='transparent';c2.fillStyle=o.fg??'#14213d';c2.textAlign='center';c2.textBaseline='middle';font(s);L.forEach((l,i)=>c2.fillText(l,0,(i-(L.length-1)/2)*lh+s*.04));c2.restore();return y+h}
function overlay(S,t,pain){if(pain){const[x,y]=project(pain);c2.save();for(let i=0;i<3;i++){const q=(t*.9+i/3)%1;c2.strokeStyle=`rgba(255,45,40,${.85*(1-q)})`;c2.lineWidth=(12-7*q)*U;c2.beginPath();c2.arc(x,y,(26+150*q)*U,0,7);c2.stroke()}c2.restore()}
  let y=(TALL?.085:.05)*H;if(S.day){card(S.day,y-74*U,{size:34,k:1,bg:'rgba(20,33,61,.88)',fg:'#fff',rows:1})}
  if(S.role==='question'){y=card('?  THE QUESTION',y,{size:40,k:pop(t+.2,0),bg:'#ffd23a',rows:1});card(S.question||S.sign,y+20*U,{size:92,k:pop(t+.2,.05),rows:4})}
  else if(S.role==='answer'){y=card('✓  THE ANSWER',y,{size:44,k:pop(t,0),bg:'#23b26d',fg:'#fff',rows:1});card(S.sign,y+20*U,{size:80,k:pop(t,.12),rows:3})}
  else card(S.sign,y,{size:72,k:pop(t,.06)})}
const small=document.createElement('canvas');small.width=W/4;small.height=H/4;const sx=small.getContext('2d');
window.frame=(S,t,d,q=.93)=>{const pain=build(S,t,d);backdrop(S.bg??S.seed,t);
  gl.clear();for(const l of[1,2,3,4]){gl.clearDepth();cam.layers.set(l);gl.render(scene,cam)}
  // soft shadow of the subject on the backdrop, so it stands off the page
  sx.globalCompositeOperation='copy';sx.filter='blur(10px)';sx.drawImage(gl.domElement,0,0,W/4,H/4);sx.filter='none';sx.globalCompositeOperation='source-in';sx.fillStyle='#16305c';sx.fillRect(0,0,W/4,H/4);
  if(S.subject!=='blood'){c2.globalAlpha=.30;c2.drawImage(small,14*U,34*U,W,H);c2.globalAlpha=1}c2.drawImage(gl.domElement,0,0);
  const g=c2.createLinearGradient(0,H*.70,0,H);g.addColorStop(0,'rgba(10,22,48,0)');g.addColorStop(1,'rgba(10,22,48,.42)');c2.fillStyle=g;c2.fillRect(0,H*.70,W,H*.3);
  if(!S.plain)overlay(S,t,pain);else if(pain)overlay({},t,pain);return cv.toDataURL('image/jpeg',q)};
await document.fonts.load(`900 90px "Inter Display"`).catch(()=>{});window.ready=true;
