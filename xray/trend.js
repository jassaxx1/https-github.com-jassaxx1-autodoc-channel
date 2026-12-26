// Props for the trending Shorts: virus, a single hair, hairball, eyebrows
import {EAT,GUT,COLON,Gp,C,look,many,prop,seg,ease,lerp,clamp,rnd,THREE,V3,solid,curve} from '/kit.js';
import {setup as gs,X} from '/gut.js';
export {X};
const merge=L=>{const p=[],n=[];for(const g of L){const q=g.index?g.toNonIndexed():g;p.push(...q.attributes.position.array);n.push(...q.attributes.normal.array)}const o=new THREE.BufferGeometry();o.setAttribute('position',new THREE.Float32BufferAttribute(p,3));o.setAttribute('normal',new THREE.Float32BufferAttribute(n,3));return o};
const spiky=(r,k,len,knob)=>{const L=[new THREE.IcosahedronGeometry(r,3)];for(let i=0;i<k;i++){const y=1-2*(i+.5)/k,a=i*2.39996,c=Math.sqrt(1-y*y),d=V3(c*Math.cos(a),y,c*Math.sin(a)),q=new THREE.Quaternion().setFromUnitVectors(V3(0,1,0),d);const s=new THREE.CylinderGeometry(r*.09,r*.09,len,6);s.translate(0,r+len/2,0);s.applyQuaternion(q);const h=new THREE.IcosahedronGeometry(knob,1);h.translate(0,r+len,0);h.applyQuaternion(q);L.push(s,h)}return merge(L)};
// thin strand made of many short segments along any curve, drawn from u0 to u1
const SN=420;let vir,strand,ball,brow,ridge;
export function setup(col=0x5dff9a){gs();vir=prop('vir',many(150,spiky(.0042,18,.0014,.0009),col,{rim:0xffffff}));strand=prop('strand',many(SN,new THREE.IcosahedronGeometry(.0017,1),0x7a4420,{rim:0xffc890}));
 const g=new THREE.Group();for(let i=0;i<150;i++){const r=.012+.016*rnd(i),t=new THREE.TorusGeometry(r,.0009,5,40,2.5+3.5*rnd(i+1));const m=solid(t,[0x5a3018,0x7a4420,0x3c2012][i%3],{rim:0xffc890,base:1,layer:4});m.rotation.set(rnd(i+2)*6.3,rnd(i+3)*6.3,rnd(i+4)*6.3);m.position.set((rnd(i+5)-.5)*.02,(rnd(i+6)-.5)*.022,(rnd(i+7)-.5)*.016);g.add(m)}ball=prop('ball',g);
 const h=new THREE.CylinderGeometry(.0002,.0008,.011,5);h.translate(0,.0045,0);brow=prop('brow',many(320,h,0x4a2a14,{rim:0xd09a60}));
 const rg=new THREE.Group();for(const s of[-1,1]){const c=new THREE.TubeGeometry(curve([[0,1.6255,.079],[s*.018,1.631,.077],[s*.034,1.632,.071],[s*.05,1.625,.058],[s*.056,1.617,.045]]),40,.0085,16);rg.add(solid(c,0xe9dcc0,{rim:0xffffff,base:1,layer:4}));const e=solid(new THREE.IcosahedronGeometry(.0085,2),0xe9dcc0,{rim:0xffffff,base:1,layer:4});e.position.set(s*.056,1.617,.045);rg.add(e)}ridge=prop('ridge',rg)}
export const virus=(n,at,s=1,t=0)=>{vir.visible=true;for(let i=0;i<150;i++){if(i>=n){vir.put(i,0,-9,0,0);continue}const p=at(i);vir.put(i,p[0],p[1],p[2],s*(p[3]??1)*(.8+.4*rnd(i+9)),i+t*.7,i*2+t*.5,i)}};
export const onCurve=(c,t,o={})=>i=>{const u=(t*(o.sp??.2)+(o.even?i/(o.n??100):rnd(i*1.7)))%1,p=c.getPointAt(lerp(o.a??0,o.b??1,u)),r=o.r??.006;return[p.x+(rnd(i)-.5)*2*r,p.y+(rnd(i+3)-.5)*2*r,p.z+(rnd(i+6)-.5)*2*r]};
export const hair=(c,u0,u1,t,o={})=>{strand.visible=true;const w=o.w??.004,k=o.k??26;for(let i=0;i<SN;i++){const f=i/(SN-1),u=clamp(lerp(u0,u1,f)),p=c.getPointAt(u);strand.put(i,p.x+w*Math.sin(f*k+t*2),p.y+w*.5*Math.cos(f*k*.8+t),p.z+w*Math.cos(f*k*1.1+t*1.6),o.s??1)}};
export const hairball=(s,t)=>{ball.visible=true;ball.position.set(C.stomach.x+.004,C.stomach.y-.004,C.stomach.z);ball.scale.set(s*1.15,s*1.25,s);ball.rotation.y=.15*Math.sin(t)};
// raise in m, angry -1..1 (inner end down / up)
const FZ=x=>.0835-.9*x*x*2.6-Math.max(0,x-.035)*.25;
export const brows=(up=0,tilt=0,k=1,o={})=>{brow.visible=k>0;const upL=o.l??up;for(let i=0;i<320;i++){const s=i%2?1:-1,f=(Math.floor(i/2)+rnd(i))/160,x=lerp(.0095,.050,f),y=1.6235+.0085*Math.sin(Math.min(1,f/.68)*Math.PI/2)-(f>.68?(f-.68)*.032:0)+(s>0?upL:up)*(.55+.45*Math.sin(Math.PI*Math.min(1,f*1.1)))+tilt*(f-.4)*.016+(rnd(i+2)-.5)*.0072*(1-.6*f);brow.put(i,s*x,y,FZ(x)+.0015,k,.35,0,-s*lerp(.35,1.5,Math.min(1,f*1.5))+(rnd(i+7)-.5)*.35)}};
export const NOSE=curve([[.02,1.50,.32],[.01,1.53,.20],[.008,1.555,.115],[.008,1.572,.080],[.006,1.578,.045],[.002,1.565,.015],[0,1.535,.004],[0,1.50,.012],[0,1.46,.004],[0,1.42,-.006],[0,1.38,-.02],[.02,1.35,-.02],[.05,1.32,-.015]]);
