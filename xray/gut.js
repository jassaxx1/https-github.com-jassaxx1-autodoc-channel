// Shared digestion props for the dinner / leftovers videos
import {EAT,GUT,COLON,Gp,C,look,many,prop,deep,seg,ease,lerp,clamp,rnd,THREE,V3,solid,curve} from '/kit.js';
import {fillFor,pie,sprout,potato,meat,sandwich} from '/food.js';
import {turkey} from '/kit.js';
export const S0=.72,vol=v=>S0*Math.cbrt(Math.max(.5,v)/.5);
export const X={};
export function setup(){X.stom=fillFor(0xc98a4a);X.turkey=prop('turkey',turkey());X.items=[meat(),potato(),sprout(),potato(),meat(),sprout()].map((o,i)=>prop('it'+i,o));X.sand=prop('sand',sandwich());
 X.food=prop('food',many(120,new THREE.IcosahedronGeometry(.0055,1),0xe0a050,{rim:0xffe0a0}));X.grn=prop('grn',many(80,new THREE.IcosahedronGeometry(.004,1),0x8fe04a,{rim:0xe8ffb0}));X.wat=prop('wat',many(110,new THREE.IcosahedronGeometry(.0042,2),0x4ab8ff,{rim:0xd0f4ff}));X.yel=prop('yel',many(80,new THREE.IcosahedronGeometry(.0042,1),0xffd62e,{rim:0xfff6b0}));X.red=prop('red',many(80,new THREE.IcosahedronGeometry(.004,1),0xff4a5a,{rim:0xffc0c0}));
 const rod=new THREE.CapsuleGeometry(.0028,.0085,4,10);X.bac=prop('bac',many(220,rod,0xb65cff,{rim:0xf0d0ff}));X.spo=prop('spo',many(40,new THREE.IcosahedronGeometry(.0045,2),0xffe9b0,{rim:0xffffff}));X.gas=prop('gas',many(40,new THREE.IcosahedronGeometry(.007,2),0xc8ff7a,{rim:0xffffff,op:.7}))}
export const along=(m,n,c,t,o={})=>{m.visible=true;const a=o.a??0,b=o.b??1,r=o.r??.006;for(let i=0;i<m.count;i++){if(i>=n){m.put(i,0,-9,0,0);continue}const u=(t*(o.sp??.1)+i/n)%1,p=c.getPointAt(lerp(a,b,u));m.put(i,p.x+(rnd(i)-.5)*r*2,p.y+(rnd(i+3)-.5)*r*2,p.z+(rnd(i+6)-.5)*r*2,(o.s??1)*(.7+.6*rnd(i+9)),t+i,i)}};
export const inOrg=(m,n,k,t,o={})=>{m.visible=true;for(let i=0;i<m.count;i++){if(i>=n){m.put(i,0,-9,0,0);continue}const p=deep(k,i+(o.seed??0),o.f??.7),w=o.w??.004;m.put(i,p[0]+w*Math.sin(t*1.3+i),p[1]+w*Math.sin(t*1.7+i*2),p[2]+w*Math.cos(t*1.1+i*3),(o.s??1)*(.7+.6*rnd(i+9)),i+t*.7,i*2,t*.5)}};
export const feed=(t,n=6,sp=.5,h=0)=>X.items.slice(0,n).forEach((o,i)=>{const u=(t*sp+i/n)%1;o.visible=true;o.position.set(lerp((i%2?-.27:.27),0,u),lerp(1.46+h,1.54+h,u)+.05*Math.sin(Math.PI*u),lerp(.28,.12,u));o.rotation.set(.6,t*2+i,.2);o.scale.setScalar(lerp(1.35,.4,u))});
export const bite=(u,s=1)=>{const o=X.items[0];o.visible=true;const p=EAT.getPointAt(clamp(u)),q=EAT.getTangentAt(clamp(u));o.position.copy(p);o.quaternion.setFromUnitVectors(V3(0,1,0),q);o.scale.setScalar(.36*s)};
export const plate=(x,y,z,s,t)=>{X.turkey.visible=true;X.turkey.position.set(x,y,z);X.turkey.scale.setScalar(s);X.turkey.rotation.set(.25,t*.35,0)};
export const churn=(sc,lv,t,a=.03)=>{X.stom(sc,lv,t);Gp.stomach.scale.set(sc*(1+a*Math.sin(t*3)),sc*(1-a*Math.sin(t*3)),sc)};
export const swell=(k,t,a=.02,sp=2.5)=>Gp[k].scale.set(1+a*Math.sin(t*sp),1+a*Math.sin(t*sp+1.5),1);
