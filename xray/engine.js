// X-ray body renderer. Everything is a pure function of time, so frames can be rendered in any order.
import * as THREE from 'three';
const Q=new URLSearchParams(location.search),W=+(Q.get('w')||1080),H=+(Q.get('h')||1920),WIDE=W>H, V3=(x,y,z)=>new THREE.Vector3(x,y,z);
export const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)), lerp=(a,b,k)=>a+(b-a)*k;
export const ease=x=>{x=clamp(x);return x*x*(3-2*x)}, seg=(t,a,b)=>ease((t-a)/(b-a));
const rnd=i=>{const s=Math.sin(i*127.1+311.7)*43758.5453;return s-Math.floor(s)};
const meta=await (await fetch('/body.json')).json(), blob=await (await fetch('/body.bin')).arrayBuffer();
const geos={};
for(const [k,m] of Object.entries(meta)){const g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(blob,m.pos,m.v*3),3));
  g.setAttribute('normal',new THREE.BufferAttribute(new Int16Array(blob,m.nor,m.v*4),4,true));
  g.setIndex(new THREE.BufferAttribute(new Uint32Array(blob,m.idx,m.i),1));geos[k]=g}
const VS=`uniform float jit,time,walk;uniform vec4 bulge[6];varying vec3 n,v,lp;varying vec3 wp;
void main(){vec3 p=position;lp=position;
 if(jit>0.){p+=normal.xyz*jit*(sin(p.y*420.+time*47.)*.5+sin(p.x*510.-time*61.)*.5+sin(p.z*380.+time*39.)*.4);}
 for(int i=0;i<6;i++){vec4 b=bulge[i];if(b.w>0.){float d=(p.y-b.y)/.012;p+=normalize(vec3(normal.x,0.,normal.z)+1e-5)*b.w*exp(-d*d);}}
 
#ifdef USE_INSTANCING
 p=(instanceMatrix*vec4(p,1.)).xyz;
#endif
 vec4 w=modelMatrix*vec4(p,1.);
 if(walk!=0.){float sg=w.x>0.?1.:-1.;float ed=mix(.192,.156,smoothstep(.92,1.12,w.y));float arm=smoothstep(ed-.008,ed+.008,abs(w.x))*smoothstep(1.40,1.28,w.y);
  float leg=(1.-arm)*smoothstep(.96,.80,w.y)*smoothstep(0.,.03,abs(w.x));float a=walk*sg;float h=max(0.,.93-w.y);
  w.z+=leg*h*a*.42;w.y+=leg*h*(1.-cos(a*.5));float kn=smoothstep(.55,.40,w.y);float bk=max(0.,-a);w.z-=leg*kn*(.50-min(.5,w.y))*bk*.6;w.y+=leg*kn*bk*.05;
  w.z-=arm*max(0.,1.36-w.y)*a*.45;}
 wp=w.xyz;vec4 q=viewMatrix*w;vec3 nn=normal.xyz;
#ifdef USE_INSTANCING
 nn=mat3(instanceMatrix)*nn;
#endif
 n=normalize(normalMatrix*nn);v=normalize(-q.xyz);gl_Position=projectionMatrix*q;}`;
const FS=`uniform vec3 col,rim;uniform float base,power,op,cutY,cutX;varying vec3 n,v,lp;varying vec3 wp;
void main(){if(lp.x>cutX)discard;float f=pow(1.-abs(dot(normalize(n),normalize(v))),power);
 vec3 N=normalize(n);if(dot(N,v)<0.)N=-N;
 float l=max(0.,dot(N,normalize(vec3(-.5,.7,.6))));float l2=max(0.,dot(N,normalize(vec3(.8,-.1,.3))));
 float s=pow(max(0.,dot(reflect(-normalize(vec3(-.5,.7,.6)),N),v)),28.);
 float fade=smoothstep(cutY,cutY+.16,wp.y);
 MODE }`;
const mats=[];
export function mat(kind,col,o={}){const veil=kind==='veil',add=kind==='glass'||veil;
  const m=new THREE.ShaderMaterial({uniforms:{col:{value:new THREE.Color(col)},rim:{value:new THREE.Color(o.rim??col)},base:{value:o.base??.05},power:{value:o.power??2.2},op:{value:o.op??1},jit:{value:0},time:{value:0},walk:{value:0},cutY:{value:o.cutY??-9},cutX:{value:9},bulge:{value:Array.from({length:6},()=>new THREE.Vector4(0,0,0,0))}},
   vertexShader:VS,fragmentShader:FS.replace('MODE',veil?'float al=clamp((base+(1.-base)*f)*op,0.,1.)*fade;gl_FragColor=vec4((col*(.35+.6*l)+rim*f*.5+vec3(s*.3))*al,al);':add?'vec3 gq=(lp-vec3(0.,.808,.08))/vec3(.056,.075,.062);float gm=smoothstep(.8,1.15,length(gq));gl_FragColor=vec4((col*base+rim*f)*op*fade*gm,1.);':
     'vec3 c=col*(.16+.75*l+.18*l2)+rim*f*.75+vec3(1.)*s*.35*base;gl_FragColor=vec4(c*op*fade,fade);'),
   side:THREE.DoubleSide,transparent:add,depthWrite:!add,blending:add?THREE.CustomBlending:THREE.NoBlending,blendSrc:THREE.OneFactor,blendDst:veil?THREE.OneMinusSrcAlphaFactor:THREE.OneFactor,blendSrcAlpha:veil?THREE.OneFactor:THREE.ZeroFactor,blendDstAlpha:veil?THREE.OneMinusSrcAlphaFactor:THREE.OneFactor});mats.push(m);return m}
const PAL={blue:{skin:0x2f8cff,bone:0x9fc6ea,boner:0x5fb4ff},rose:{skin:0xff4f8e,bone:0xf0b9c6,boner:0xff7aa8}};
export function makeBody(pal='blue'){const P=PAL[pal],b={root:new THREE.Group(),m:{},g:{}};
  const add=(k,layer,mt)=>{const o=new THREE.Mesh(geos[k],mt);o.frustumCulled=false;o.layers.set(layer);o.renderOrder=mt.transparent&&k!=='skin'?2:0;const g=new THREE.Group();g.add(o);b.root.add(g);b.m[k]=o;b.g[k]=g};
  add('bone',1,mat('solid',P.bone,{rim:P.boner,op:.62,base:.4,power:2,cutY:1.1}));add('jaw',1,mat('solid',P.bone,{rim:P.boner,op:.62,base:.4,power:2,cutY:1.1}));
  add('skin',3,mat('glass',P.skin,{base:.05,power:2.4,op:.7,cutY:1.1}));add('eyes',1,mat('solid',0xe8f4ff,{op:.8}));
  add('brain',2,mat('solid',0xff8fb0,{rim:0xff5f9a}));
  add('artery',2,mat('solid',0xff2f3a,{rim:0xff6a50,op:.9}));add('vein',2,mat('solid',0x3a62ff,{rim:0x6a90ff,op:.8}));
  add('ventricle',2,mat('solid',0xd9283a,{rim:0xff7a66,base:1.3}));add('atria',2,mat('solid',0xe8506a,{rim:0xff9a9a,base:1.3}));
  add('coronary',2,mat('solid',0xffb03a,{rim:0xffd080,base:1}));
  add('airway',2,mat('solid',0x1fa8dc,{rim:0x60d8ff,base:1}));add('larynx',3,mat('veil',0x4fc0f0,{rim:0xa8ecff,base:.16,power:1.5,op:.75}));
  add('epiglottis',2,mat('solid',0xffd23a,{rim:0xfff0a0,base:1}));
  add('esophagus',3,mat('veil',0xff8a35,{rim:0xffc080,base:.38,power:1.2,op:.9}));add('stomach',2,mat('solid',0xff9a6a,{rim:0xffc090,base:.8}));
  add('tongue',2,mat('solid',0xff6a86,{rim:0xff9ab0,base:.8}));add('liver',2,mat('solid',0xa8432f,{rim:0xe07a50,base:.8}));add('lip',2,mat('solid',0xff5a7a,{rim:0xff9ab0,base:.8}));
  b.show=(...ks)=>{for(const k in b.g)b.g[k].visible=ks.includes(k)};return b}
const c2=document.getElementById('c').getContext('2d');
const gl=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true,alpha:true});gl.setSize(W,H,false);gl.setClearColor(0,0);gl.autoClear=false;gl.outputColorSpace=THREE.LinearSRGBColorSpace;THREE.ColorManagement.enabled=false;
export const scene=new THREE.Scene(),cam=new THREE.PerspectiveCamera(28,W/H,.01,20);
const BG={blue:['#0d2647','#061226','#01040b'],red:['#4a0f1c','#220812','#080106'],green:['#0c3b30','#061f1c','#010807'],gold:['#4a3210','#22160a','#080401'],purple:['#33164f','#160a28','#05020c'],ice:['#1d4a66','#0a2338','#020912'],aqua:['#2f9cc4','#125a86','#07304c'],hot:['#b8384f','#6a1830','#26080f'],sun:['#c98230','#7a4516','#2c1606'],violet:['#7a42c0','#40207a','#160a30'],sky:['#5fb4dc','#2b78a8','#123f66'],lime:['#2f9a68','#165a40','#062418']},bgs={};
function bgc(k='blue'){if(bgs[k])return bgs[k];const c=document.createElement('canvas');c.width=W;c.height=H;const x=c.getContext('2d'),cx=WIDE?W*.64:W/2,cy=WIDE?H/2:860;let g=x.createRadialGradient(cx,cy,60,cx,cy,WIDE?1150:1250);const q=BG[k];g.addColorStop(0,q[0]);g.addColorStop(.55,q[1]);g.addColorStop(1,q[2]);x.fillStyle=g;x.fillRect(0,0,W,H);return bgs[k]=c}
const small=document.createElement('canvas');small.width=W/4;small.height=H/4;const sx=small.getContext('2d');
export function solid(geo,col,o){const m=new THREE.Mesh(geo,mat('solid',col,o));m.layers.set(o?.layer??2);m.frustumCulled=false;return m}
export function camTo(target,dist,yaw,pitch=0){const t=V3(...target);cam.position.set(t.x+dist*Math.cos(pitch)*Math.sin(yaw),t.y+dist*Math.sin(pitch),t.z+dist*Math.cos(pitch)*Math.cos(yaw));cam.lookAt(t);cam.updateMatrixWorld()}
export function project(p){const v=V3(...p).project(cam);return[(v.x+1)/2*W,(1-v.y)/2*H]}
function draw3d(t){for(const m of mats)m.uniforms.time.value=t;gl.clear();
  for(const l of[1,2,3,4]){gl.clearDepth();cam.layers.set(l);gl.render(scene,cam)}}
const F='"Inter Display","Inter"';
export function text(s,x,y,size,o={}){c2.save();c2.globalAlpha=o.a??1;c2.font=`${o.w??900} ${size}px ${F}`;c2.textAlign=o.align??'center';c2.textBaseline='middle';c2.lineJoin='round';
  if(o.stroke!==0){c2.strokeStyle='rgba(0,4,14,.92)';c2.lineWidth=o.stroke??size*.2;c2.strokeText(s,x,y)}c2.shadowBlur=0;c2.fillStyle=o.col??'#fff';c2.fillText(s,x,y);c2.restore()}
export function callout(p,label,x,y,k,col='#fff'){if(k<=0)return;const[a,b]=project(p);c2.save();c2.globalAlpha=k;c2.beginPath();c2.moveTo(a,b);c2.lineTo(lerp(a,x,ease(k)),lerp(b,y,ease(k)));c2.strokeStyle='rgba(0,6,18,.85)';c2.lineWidth=18;c2.stroke();c2.beginPath();c2.arc(a,b,20,0,7);c2.fillStyle='rgba(0,6,18,.85)';c2.fill();c2.beginPath();c2.moveTo(a,b);c2.lineTo(lerp(a,x,ease(k)),lerp(b,y,ease(k)));c2.strokeStyle=col;c2.lineWidth=8;c2.stroke();c2.fillStyle=col;c2.beginPath();c2.arc(a,b,13,0,7);c2.fill();
  c2.font=`800 50px ${F}`;const w=c2.measureText(label).width+52;c2.fillStyle='rgba(2,10,26,.92)';c2.strokeStyle=col;c2.lineWidth=5;c2.beginPath();c2.roundRect(x-w/2,y-44,w,88,44);c2.fill();c2.stroke();c2.fillStyle=col;c2.textAlign='center';c2.textBaseline='middle';c2.fillText(label,x,y+2);c2.restore()}
export {c2,THREE,geos,rnd,W,H,V3,WIDE,gl};
function caption(S,t){const w=S.words;let c=null;for(const x of w)if(t>=x.a&&t<x.b)c=x;if(!c)return;
  const k=ease((t-c.a)/.09),size=c.words.join(' ').length>15?84:100;c2.save();c2.translate(W/2,1312);c2.scale(.86+.14*k,.86+.14*k);
  c2.font=`900 ${size}px ${F}`;const sp=size*.27,ws=c.words.map(x=>c2.measureText(x).width),tot=ws.reduce((a,b)=>a+b,0)+sp*(ws.length-1);let x=-tot/2;
  c.words.forEach((q,i)=>{const now=t>=c.t[i];text(q,x+ws[i]/2,0,size,{col:c.key[i]?'#ffd62e':now?'#fff':'#c9d8ea'});x+=ws[i]+sp});c2.restore()}
let EP,T;window.load=async(name,timing)=>{await document.fonts.load(`900 90px "Inter Display"`);T=timing;window.TIMING=timing;EP=await import(`/ep_${name}.js`);T=timing;await EP.setup();return true};
window.frame=(t,q=.94)=>{let i=T.scenes.findIndex(s=>t<s.end);if(i<0)i=T.scenes.length-1;const S=T.scenes[i];
  const over=EP.draw(i,t-S.start,S.end-S.start,t);c2.drawImage(bgc(EP.bg?.(i)),0,0);EP.back?.(i,t);draw3d(t);
  sx.globalCompositeOperation='copy';sx.filter='blur(7px)';sx.drawImage(gl.domElement,0,0,W/4,H/4);sx.filter='none';
  c2.drawImage(gl.domElement,0,0);c2.globalCompositeOperation='lighter';c2.globalAlpha=.55;c2.drawImage(small,0,0,W,H);c2.globalAlpha=1;c2.globalCompositeOperation='source-over';
  if(over)over();
  const since=t-S.start;if(i&&since<.1&&!T.long){c2.fillStyle=`rgba(190,225,255,${.28*(1-since/.1)})`;c2.fillRect(0,0,W,H)}
  if(!T.long)caption(S,t);return document.getElementById('c').toDataURL('image/jpeg',q)};
window.ready=true;
