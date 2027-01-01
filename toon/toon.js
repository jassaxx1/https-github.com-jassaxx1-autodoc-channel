// Clay-cartoon renderer: organ characters with faces, arms and voices. Every frame is a pure function of time.
import * as THREE from 'three';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
export {THREE};
export const W=1080,H=1920,V=(x,y,z)=>new THREE.Vector3(x,y,z),clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),lerp=(a,b,k)=>a+(b-a)*k,ease=x=>{x=clamp(x);return x*x*(3-2*x)},seg=(t,a,b)=>ease((t-a)/(b-a)),rnd=i=>{const s=Math.sin(i*127.1+311.7)*43758.5453;return s-Math.floor(s)};
export const pop=(t,a=0,d=.45)=>{const x=clamp((t-a)/d);return x<=0?0:1+Math.pow(2,-9*x)*Math.sin((x*9-.75)*2.1)*-1*(x<1?1:0)};
export const c2=document.getElementById('c').getContext('2d');
const gl=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});gl.setSize(W,H,false);gl.shadowMap.enabled=true;gl.shadowMap.type=THREE.PCFShadowMap;gl.toneMapping=THREE.NeutralToneMapping;gl.toneMappingExposure=1.0;
export const scene=new THREE.Scene(),cam=new THREE.PerspectiveCamera(30,W/H,.05,60);
const pm=new THREE.PMREMGenerator(gl);scene.environment=pm.fromScene(new RoomEnvironment(),.05).texture;scene.environmentIntensity=.55;
const key=new THREE.DirectionalLight(0xfff1dc,2.6);key.position.set(-3.5,7,6);key.castShadow=true;key.shadow.mapSize.set(1024,1024);Object.assign(key.shadow.camera,{left:-5,right:5,top:6,bottom:-3,near:1,far:20});key.shadow.radius=5;key.shadow.bias=-.0006;key.shadow.normalBias=.03;scene.add(key,key.target);
export const rim=new THREE.DirectionalLight(0xff9adf,2.2);rim.position.set(5,3,-4);scene.add(rim);
export const hemi=new THREE.HemisphereLight(0xffffff,0xff9a9a,.5);scene.add(hemi);
export const M=(col,o={})=>new THREE.MeshStandardMaterial({color:col,roughness:o.r??.38,metalness:o.m??0,emissive:o.e??0,emissiveIntensity:o.ei??1,transparent:o.op!=null,opacity:o.op??1,side:o.side??THREE.FrontSide,depthWrite:o.op==null});
export const mesh=(g,m,p,s)=>{const o=new THREE.Mesh(g,m);if(p)o.position.set(...p);if(s)Array.isArray(s)?o.scale.set(...s):o.scale.setScalar(s);o.castShadow=!m.transparent;o.receiveShadow=true;return o};
export const SPH=new THREE.SphereGeometry(1,28,20),SPL=new THREE.SphereGeometry(1,12,9);
// ---------- bodies: a smooth blend of spheres, wrapped by a sphere of points marched inwards
const smin=(a,b,k)=>{const h=clamp(.5+.5*(b-a)/k);return lerp(b,a,h)-k*h*(1-h)};
const field=S=>(x,y,z)=>{let d=9;for(const[a,b,c,r,sx=1,sy=1,sz=1]of S.balls){const q=Math.min(sx,sy,sz)*r,e=(Math.hypot((x-a)/(r*sx),(y-b)/(r*sy),(z-c)/(r*sz))-1)*q;d=d===9?e:smin(d,e,S.k??.18)}return d};
function blob(S){const f=field(S),g=new THREE.IcosahedronGeometry(1,S.det??34),p=g.attributes.position;const v=V();
  for(let i=0;i<p.count;i++){v.fromBufferAttribute(p,i).normalize();let r=3.2;for(let k=0;k<70;k++){const d=f(v.x*r,v.y*r,v.z*r);if(d<.002)break;r-=d*.85;if(r<.02)break}
    if(S.disp)r+=S.disp(v.x*r,v.y*r,v.z*r);p.setXYZ(i,v.x*r,v.y*r,v.z*r)}
  // shared normals, so the surface is smooth
  g.computeVertexNormals();const key=i=>[p.getX(i),p.getY(i),p.getZ(i)].map(q=>Math.round(q*2e3)).join(),map=new Map(),n=g.attributes.normal;
  for(let i=0;i<p.count;i++){const k=key(i),a=map.get(k)||V();a.x+=n.getX(i);a.y+=n.getY(i);a.z+=n.getZ(i);map.set(k,a)}
  for(let i=0;i<p.count;i++){const a=map.get(key(i));const l=a.length()||1;n.setXYZ(i,a.x/l,a.y/l,a.z/l)}return g}
const front=S=>{const f=field(S);return(x,y)=>{let z=2.5;for(let k=0;k<60;k++){const d=f(x,y,z);if(d<.003)break;z-=d*.8;if(z<-.5)return .3}return z}};
const fold=(x,y,z)=>{const a=Math.sin(8.5*x+2.0*Math.sin(4.1*y+1.7*z)+1.3*Math.sin(5*z))+Math.sin(8.2*y+2.0*Math.sin(3.9*z+2*x)+1.1*Math.cos(4.4*x));return Math.min(1,Math.abs(a)*1.5)};
export const KINDS={
 stomach:{col:0xff7d6b,balls:[[0,0,0,.82,1,1,.85],[-.22,.32,0,.6],[.38,-.5,0,.45],[.80,-.44,0,.2],[.16,.86,0,.24],[.2,1.16,0,.2]],k:.3,face:[-.06,.12],arm:.74,leg:.3,bot:-.86},
 brain:{col:0xff9fc0,balls:[[-.34,.12,0,.74],[.34,.12,0,.74],[0,-.25,-.1,.55]],k:.12,disp:(x,y,z)=>{const e=Math.exp(-((x*x)/.006))*(y>.1?.10:0);const fz=z>.3&&Math.abs(x)<.62&&y<.42&&y>-.6?.25:1;return .11*fz*(fold(x,y,z)-1)-e},face:[0,-.04],arm:.86,leg:.26,bot:-.62,det:44},
 gut:{col:0xffa36e,balls:[[0,0,0,.95,1,.92,.66]],k:.2,disp:(x,y,z)=>.10*Math.pow(Math.abs(Math.sin(y*6.4+.35*Math.sin(x*1.6))),.6)-.06,face:[0,.1],arm:.86,leg:.34,bot:-.84,det:44},
 heart:{col:0xf2354b,balls:[[-.36,.34,0,.52],[.36,.34,0,.52],[0,-.08,0,.62],[0,-.52,0,.36],[0,-.86,0,.14]],k:.22,face:[0,.12],arm:.74,leg:.2,bot:-.86},
 liver:{col:0xb5473c,balls:[[-.38,.05,0,.72,1,.9,.8],[.3,.18,0,.52],[.85,.24,0,.3]],k:.35,face:[-.18,.1],arm:.9,leg:.3,bot:-.62},
 kidney:{col:0xc8506a,balls:[[0,.42,0,.56],[-.2,0,0,.58],[0,-.42,0,.56]],k:.3,face:[-.08,.18],arm:.66,leg:.22,bot:-.92},
 lung:{col:0xff9db0,balls:[[0,.7,0,.36],[-.04,.2,0,.56],[-.08,-.38,0,.7]],k:.4,face:[-.02,-.1],arm:.7,leg:.3,bot:-1.02},
 muscle:{col:0xe8483f,balls:[[0,.02,0,.74,1.05,1,.9],[0,.72,0,.28],[0,-.72,0,.28],[.32,.1,0,.6]],k:.32,disp:(x,y,z)=>-.035*Math.pow(Math.abs(Math.cos(x*9)),6)*(z>.3&&Math.abs(x)<.5&&Math.abs(y)<.45?.15:1),face:[.06,.08],arm:.84,leg:.24,bot:-.9},
 fat:{col:0xffd65a,balls:[[0,0,0,.86,1.06,.94,.95],[-.5,-.35,0,.5],[.5,-.35,0,.5],[0,.5,0,.45]],k:.25,face:[0,.08],arm:.92,leg:.4,bot:-.76},
 cell:{col:0xf03a44,balls:[[0,0,0,.8,1,1,.5]],k:.1,disp:(x,y,z)=>-.12*Math.exp(-(x*x+y*y)/.16),face:[0,.06],arm:.74,leg:.24,bot:-.74},
 bubble:{col:0xfff0b8,balls:[[0,0,0,.8]],k:.1,face:[0,.05],arm:.74,leg:.24,bot:-.76,det:16},
 creatine:{col:0x6fd3ff,balls:[[-.36,.36,0,.46],[.36,.36,0,.46],[-.36,-.36,0,.46],[.36,-.36,0,.46],[0,0,.05,.62]],k:.35,face:[0,.06],arm:.8,leg:.32,bot:-.78},
 protein:{col:0xfff1dc,balls:[[0,.5,0,.56],[0,.1,0,.58],[0,-.3,0,.56],[0,-.6,0,.5]],k:.2,face:[0,.06],arm:.6,leg:.24,bot:-1.06,det:26},
 drop:{col:0x5ac8ff,balls:[[0,-.15,0,.7],[0,.38,0,.4],[0,.82,0,.16]],k:.4,face:[0,-.05],arm:.66,leg:.24,bot:-.8,det:22},
};
const tubeM=(a,b,c,r,m)=>{const o=new THREE.Mesh(new THREE.BufferGeometry(),m);o.castShadow=true;return o};
const lid=new THREE.SphereGeometry(1,24,12,0,Math.PI*2,0,Math.PI/2);
export function make(kind,o={}){const S=KINDS[kind],col=new THREE.Color(o.col??S.col),dark=col.clone().multiplyScalar(.62),g=new THREE.Group(),bodyG=new THREE.Group();g.add(bodyG);
  const skin=M(col,{r:.33}),dk=M(dark,{r:.45}),body=mesh(blob(S),skin);bodyG.add(body);const fr=front(S),[fx,fy]=S.face,face=new THREE.Group();bodyG.add(face);
  const E=o.eye??.235,eyes=[-1,1].map(s=>{const x=fx+s*E*1.06,y=fy+.16,G=new THREE.Group();G.position.set(x,y,fr(x,y)-.02);G.rotation.y=s*.12;
    const w=mesh(SPH,M(0xffffff,{r:.12}),null,[E,E*1.12,E*.62]),iris=mesh(SPH,M(o.iris??0x2b1a22,{r:.08}),null,[E*.56,E*.6,E*.22]),h1=mesh(SPL,new THREE.MeshBasicMaterial({color:0xffffff}),null,E*.17),h2=mesh(SPL,new THREE.MeshBasicMaterial({color:0xffffff}),null,E*.08),L=mesh(lid,dk.clone());L.material.color.copy(col).multiplyScalar(.9);
    L.material.side=THREE.DoubleSide;const P=new THREE.Group();P.add(iris,h1,h2);h1.castShadow=h2.castShadow=false;const piv=new THREE.Group(),piv2=new THREE.Group();piv.add(L);const lg=new THREE.Group();lg.scale.set(E*1.07,E*1.18,E*.72);lg.add(piv);G.add(w,P,lg,piv2);face.add(G);
    const br=mesh(new THREE.CapsuleGeometry(.036,E*1.05,5,10),M(0x4a1f2a,{r:.5}));br.rotation.z=Math.PI/2;const B=new THREE.Group();B.add(br);B.position.set(x,y+E*1.5,fr(x,y+E*1.4)+.05);face.add(B);return{G,P,iris,h1,h2,piv,piv2,B,s,by:y+E*1.5,E}});
  const mx=fx,my=fy-.27,mz=fr(mx,my),mouth=new THREE.Group();mouth.position.set(mx,my,mz);face.add(mouth);
  const hole=mesh(SPH,M(0x5a0f1e,{r:.6}),null,[.2,.2,.05]),tong=mesh(SPH,M(0xff6f86,{r:.3}),[0,-.08,.028],[.11,.08,.04]),teeth=mesh(new THREE.CapsuleGeometry(.03,.17,4,8),M(0xffffff,{r:.2}),[0,.13,.045]);teeth.rotation.z=Math.PI/2;const op=new THREE.Group();op.add(hole,tong,teeth);op.children.forEach(q=>q.castShadow=false);mouth.add(op);
  const line=new THREE.Mesh(new THREE.BufferGeometry(),M(0x5a0f1e,{r:.5}));mouth.add(line);
  const ch=[-1,1].map(s=>{const x=fx+s*.46,y=fy-.17,q=mesh(SPH,M(0xff4f7a,{r:.6,op:.42}),[x,y,fr(x,y)-.0],[.1,.07,.03]);q.rotation.y=s*.5;face.add(q);return q});
  const limb=M(o.limb??dark,{r:.4}),glove=M(o.glove??0xffffff,{r:.35}),shoe=M(o.shoe??0x3a2b6b,{r:.25}),arms=[],legs=[];
  for(const s of[-1,1]){const t=new THREE.Mesh(new THREE.BufferGeometry(),limb),h=new THREE.Group();h.add(mesh(SPH,glove,null,.155),mesh(SPL,glove,[-s*.12,.09,.05],[.06,.09,.06]));for(let i=-1;i<2;i++)h.add(mesh(SPL,glove,[i*.075,.14,.02],[.052,.09,.055]));t.castShadow=true;g.add(t,h);arms.push({t,h,s});
    const l=new THREE.Mesh(new THREE.BufferGeometry(),limb),f=mesh(SPH,shoe,null,[.17,.11,.25]);l.castShadow=true;g.add(l,f);legs.push({l,f,s})}
  const tube=(m,a,b,c,r)=>{m.geometry.dispose();m.geometry=new THREE.TubeGeometry(new THREE.QuadraticBezierCurve3(a,b,c),14,r,9)};
  const SF=field(S),SX=[-1,1].map(q=>{let x=2.4;for(let k=0;k<70;k++){const d=SF(q*x,S.face[1]-.12,.08);if(d<.004)break;x-=d*.8;if(x<.2)break}return q*(x-.05)});const LEG=o.legs??.42,ch3={g,bodyG,skin,face,arms,S,at:{x:0,z:0,s:1}};scene.add(g);g.visible=false;
  /* p: x,y,z,s,ry | talk 0..1 | mood | look[x,y] | L,R hand targets (local) | sq squash | lean | step walk phase | hop */
  ch3.pose=(t,p={})=>{g.visible=true;const s=p.s??1,id=p.id??kind.length*1.7,talk=p.talk??0,mood=p.mood??'happy',br=Math.sin(t*3.1+id)*.012,sq=(p.sq??0)+br+talk*.035;
    const hop=p.hop??0,by=-S.bot+LEG+hop;g.position.set(p.x??0,(p.y??0),p.z??0);g.scale.setScalar(s);g.rotation.y=p.ry??0;
    bodyG.position.y=by;bodyG.scale.set(1-sq*.6,1+sq,1-sq*.6);if(p.fat){bodyG.scale.x*=1+p.fat;bodyG.scale.z*=1+p.fat*.9;bodyG.scale.y*=1+p.fat*.35}bodyG.rotation.z=(p.lean??0)+Math.sin(t*2.3+id)*.02;bodyG.rotation.x=p.nod??talk*.05;
    const lk=p.look??[Math.sin(t*.9+id)*.25,0],bl=p.blink??(()=>{const c=(t+id*.77)%2.7;return c<.14?Math.sin(c/.14*Math.PI):0})();
    const MO={happy:[.0,0,0,.09],angry:[.42,-.42,-.05,-.07],sad:[.3,.38,.03,-.08],wow:[-.35,.05,.13,0],tipsy:[.62,.18,.05,.08],worry:[.08,.34,.07,-.05],smug:[.48,-.12,.02,.07],sleep:[1.5,.1,0,.05]}[mood];
    for(const e of eyes){const up=clamp(MO[0]*(1)+(mood==='tipsy'?e.s*.2:0),-.4,1.5),a=lerp(-.95+up*.85,1.35,clamp(bl));e.piv.rotation.x=a;e.piv2.rotation.x=Math.PI-lerp(-1.0+(mood==='happy'?.12:0),-.2,clamp(bl))*-1;e.piv2.visible=true;
      let lx=lk[0],ly=lk[1];if(mood==='tipsy'){lx+=.5*Math.cos(t*4+e.s);ly+=.4*Math.sin(t*4+e.s)}const E=e.E,px=clamp(lx,-1,1)*E*.42,py=clamp(ly,-1,1)*E*.45,pz=E*.62*Math.sqrt(Math.max(.1,1-(px/E)**2-(py/E/1.12)**2));const k=mood==='wow'?.72:1;
      e.P.position.set(px,py,pz-E*.07);e.P.scale.setScalar(k);e.h1.position.set(-E*.2,E*.24,E*.2);e.h2.position.set(E*.2,-E*.2,E*.2);e.G.scale.setScalar(mood==='wow'?1.14:1);e.B.rotation.z=e.s*-MO[1];e.B.position.y=e.by+MO[2]+talk*.03+(mood==='angry'?-.09:0)}
    const o1=clamp(talk*1.25),big=mood==='wow'?Math.max(o1,.75):o1;op.visible=big>.13;line.visible=!op.visible;op.scale.set(lerp(.75,1.0,big)*(mood==='wow'?.7:1.12),lerp(.22,1.0,big),1);teeth.visible=big>.4&&mood!=='wow';const c=MO[3];if(line.visible){line.geometry.dispose();line.geometry=new THREE.TubeGeometry(new THREE.QuadraticBezierCurve3(V(-.17,c*.6,-.01),V(0,-c*1.5,.05),V(.17,c*.6,-.01)),14,.024,8)}
    ch.forEach(q=>q.material.opacity=p.blush??(mood==='tipsy'?.85:.42));
    const step=p.step??null;arms.forEach((a,i)=>{const sg=a.s,sh=V(SX[i]*bodyG.scale.x,by+(S.face[1]-.12)*bodyG.scale.y,.08),def=[sg*(S.arm+.32),by-.42+Math.sin(t*3+i*2+id)*.04,.35],q=(sg<0?p.L:p.R)??def,h=V(q[0],q[1],q[2]??.4);a.h.position.copy(h);const mid=sh.clone().lerp(h,.5);mid.x+=sg*.18;mid.y-=.16;tube(a.t,sh,mid,h,.062);a.h.rotation.z=Math.atan2(h.x-mid.x,h.y-mid.y)*-1;a.h.visible=a.t.visible=!p.noarm});
    legs.forEach((l,i)=>{const sg=l.s,hx=sg*S.leg,ph=step==null?0:step+(i?Math.PI:0),fz=step==null?.06:Math.sin(ph)*.32,fy=.1+(step==null?0:Math.max(0,Math.cos(ph))*.2)+(hop>0?hop*.8:0);const f=V(hx+sg*.05,fy,fz);l.f.position.copy(f).add(V(0,0,.07));l.f.rotation.x=step==null?0:-Math.max(0,Math.cos(ph))*.4;const top=V(hx*.9,by+S.bot*.72,0),mid=top.clone().lerp(f,.5).add(V(sg*.05,0,.08));tube(l.l,top,mid,f.clone().add(V(0,.03,-.02)),.075);l.l.visible=l.f.visible=!p.noleg})};
  ch3.head=(obj)=>{bodyG.add(obj);return obj};ch3.fr=fr;all.push(g);return ch3}
export const all=[];export const prop=o=>{scene.add(o);o.visible=false;all.push(o);return o};
export function crowd(n,g,m){const o=new THREE.InstancedMesh(g,m,n);o.frustumCulled=false;o.castShadow=!m.transparent;o.receiveShadow=true;const d=new THREE.Object3D();prop(o);o.count=0;o.put=(i,x,y,z,s,r=0,rx=0)=>{o.visible=true;o.count=Math.max(o.count,i+1);d.position.set(x,y,z);Array.isArray(s)?d.scale.set(...s):d.scale.setScalar(Math.max(1e-4,s));d.rotation.set(rx,0,r);d.updateMatrix();o.setMatrixAt(i,d.matrix);o.instanceMatrix.needsUpdate=true};o.clear=()=>{for(let i=0;i<n;i++)o.put(i,0,-50,0,0);o.visible=false};return o}
// ---------- sets: a smooth seamless backdrop in two colours
const bgm=new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,uniforms:{a:{value:new THREE.Color()},b:{value:new THREE.Color()},r:{value:0}},vertexShader:'varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'uniform vec3 a,b;uniform float r;varying vec3 p;void main(){vec3 d=normalize(p);float k=smoothstep(-.12,.62,d.y);vec3 c=mix(b,a,k);float an=atan(d.x,-d.z);c*=1.+r*.10*step(0.,sin(an*22.));gl_FragColor=vec4(c,1.);}'});
const dome=new THREE.Mesh(new THREE.SphereGeometry(30,32,20),bgm);dome.renderOrder=-5;scene.add(dome);const floorM=new THREE.MeshStandardMaterial({color:0xffffff,roughness:.75});
floorM.onBeforeCompile=s=>{s.uniforms.fb=bgm.uniforms.b;s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 wq;').replace('#include <begin_vertex>','#include <begin_vertex>\nwq=(modelMatrix*vec4(position,1.)).xyz;');s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 wq;uniform vec3 fb;').replace('#include <opaque_fragment>','outgoingLight=mix(outgoingLight,fb,smoothstep(2.5,7.5,length(wq.xz)));\n#include <opaque_fragment>')};
const floor=new THREE.Mesh(new THREE.CircleGeometry(28,48),floorM);floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;scene.add(floor);export {floor};
export const SETS={party:['#3a1c8c','#ff5fa8','#ff7dbb'],tummy:['#ff5f6d','#ffb08a','#ff9c86'],teal:['#0fa3b1','#a8f0e0','#7fe3d4'],sun:['#ff8a1f','#ffe08a','#ffd36b'],sky:['#2f8fff','#bfeaff','#a6defc'],mint:['#18b57a','#c9ffd9','#a4f3c0'],lilac:['#7b4dff','#e6d0ff','#d2b5ff'],night:['#141a52','#5a4fd0','#5146b8'],ice:['#1f7fe0','#e8fbff','#dff6ff'],lemon:['#ffc400','#fff6c0','#ffe98a'],coral:['#ff3f5e','#ffc0b0','#ffa79a']};
export function camTo(x,y,z,d,yaw=0,pitch=.05,roll=0){cam.position.set(x+d*Math.cos(pitch)*Math.sin(yaw),y+d*Math.sin(pitch),z+d*Math.cos(pitch)*Math.cos(yaw));cam.lookAt(x,y,z);cam.rotateZ(roll);cam.updateMatrixWorld()}
const F='Lilita';
export function text(s,x,y,size,o={}){c2.save();c2.globalAlpha=o.a??1;c2.translate(x,y);c2.rotate(o.rot??0);const k=o.k??1;c2.scale(k,k);c2.font=`${size}px ${F}`;c2.textAlign='center';c2.textBaseline='middle';c2.lineJoin='round';const w=c2.measureText(s).width;if(w>W-130)c2.scale((W-130)/w,(W-130)/w);
  c2.strokeStyle=o.edge??'#2a0f3d';c2.lineWidth=size*.24;c2.strokeText(s,0,size*.05);c2.strokeText(s,0,0);c2.fillStyle=o.col??'#fff';c2.fillText(s,0,0);c2.restore()}
export const talkAt=T=>{const e=TT.env;if(!e)return 0;const x=T*30,i=Math.floor(x);return lerp(e[i]??0,e[i+1]??0,x-i)};
const VC={};export const voiceCol=o=>Object.assign(VC,o);
function caption(S,t){let c=null;for(const x of S.words)if(t>=x.a&&t<x.b)c=x;if(!c)return;const k=.8+.2*pop(t,c.a,.22),L=c.words.join(' ').length,size=L>14?96:116;c2.save();c2.font=`${size}px ${F}`;const sp=size*.26,ws=c.words.map(x=>c2.measureText(x).width),tot=ws.reduce((a,b)=>a+b,0)+sp*(ws.length-1),fit=Math.min(1,(W-110)/tot);c2.translate(W/2,1490);c2.scale(k*fit,k*fit);let x=-tot/2;const vc=VC[S.who]??'#ffd62e';c.words.forEach((q,i)=>{const now=t>=c.t[i];text(q,x+ws[i]/2,0,size,{col:c.key[i]&&now?vc:now?'#fff':'#e4d8f2'});x+=ws[i]+sp});c2.restore()}
let EP,TT;window.load=async(name,timing)=>{await document.fonts.load('90px Lilita');TT=timing;window.TIMING=timing;EP=await import(`/ep_${name}.js`);return true};
window.frame=(t,q=.94)=>{let i=TT.scenes.findIndex(s=>t<s.end);if(i<0)i=TT.scenes.length-1;const S=TT.scenes[i],d=S.end-S.start,u=t-S.start,sh=EP.shots[i],p=u/d;
  for(const o of all){o.visible=false;if(o.put)o.count=0}const st=SETS[sh.set];bgm.uniforms.a.value.set(st[0]);bgm.uniforms.b.value.set(st[1]);bgm.uniforms.r.value=sh.rays??1;floorM.color.set(st[2]);floor.visible=!sh.air;hemi.groundColor.set(st[1]);
  const k=ease(p),a=sh.cam[0],b=sh.cam[1]??a;camTo(...a.map((v,j)=>lerp(v,b[j]??v,k)*(j===3?1.5:1)));
  const over=sh.f?.(u,d,p,t,talkAt(t));const punch=1+.05*(1-seg(u,0,.22));if(i)cam.fov=30/punch;else cam.fov=30;cam.updateProjectionMatrix();gl.render(scene,cam);c2.drawImage(gl.domElement,0,0);
  over?.();
  let y=250;for(const h of sh.head??[]){const[s,size,col='#fff',at=0]=h;if(u>=at)text(s,W/2,y+size/2,size,{col,k:pop(u,at,.4),rot:-.025});y+=size*1.12}
  caption(S,t);return document.getElementById('c').toDataURL('image/jpeg',q)};
export const proj=(x,y,z)=>{const v=V(x,y,z).project(cam);return[(v.x+1)/2*W,(1-v.y)/2*H]};
window.ready=true;
