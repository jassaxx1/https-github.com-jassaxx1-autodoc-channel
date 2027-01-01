// Props for the gym and diet Shorts: dumbbells, muscle fibres, ATP, battery, protein chain, sugar, walking
import {Gp,C,M,many,prop,seg,ease,lerp,clamp,rnd,THREE,V3,solid,mat,look,milk,curve} from '/kit.js';
import {setup as ns,X,N} from '/ny.js';
export {X,N};export * from '/ny.js';
const S=(g,c,o={})=>solid(g,c,{base:1,layer:4,...o});
export const J={};
export function setup(){ns();
 J.db=[0,1].map(j=>{const g=new THREE.Group();const b=S(new THREE.CylinderGeometry(.009,.009,.15,20),0xb8c6d6,{rim:0xffffff});b.rotation.x=Math.PI/2;g.add(b);for(const s of[-1,1])for(const[r,z,w]of[[.042,.075,.022],[.034,.095,.018]]){const p=S(new THREE.CylinderGeometry(r,r,w,8),j?0xff5a3a:0xff5a3a,{rim:0xffd0a0});p.rotation.x=Math.PI/2;p.position.z=s*z;g.add(p)}return prop('db'+j,g)});
 const fb=new THREE.Group();J.f=[];const R=.030;const pos=[[0,0]];for(let q=0;q<6;q++)pos.push([Math.cos(q*Math.PI/3)*R*2,Math.sin(q*Math.PI/3)*R*2]);for(let q=0;q<12;q++){const a=q*Math.PI/6,r=q%2?R*2*1.732:R*4;pos.push([Math.cos(a)*r,Math.sin(a)*r])}
 for(const[y,z]of pos){const g=new THREE.Group();const c=S(new THREE.CylinderGeometry(R*.93,R*.93,.9,28),0xc93a44,{rim:0xffa090});c.rotation.z=Math.PI/2;g.add(c);for(let i=0;i<30;i++){const t=S(new THREE.TorusGeometry(R*.935,.0022,6,28),i%2?0xff9a8a:0x8a1c2c,{rim:0xffc0b0});t.rotation.y=Math.PI/2;t.position.x=-.435+i*.03;g.add(t)}g.position.set(0,y,z);fb.add(g);J.f.push(g)}J.fib=prop('fib',fb);
 J.dmg=prop('dmg',many(160,new THREE.IcosahedronGeometry(.006,1),0xffe24a,{rim:0xffffff}));
 const at=new THREE.Group();const ad=S(new THREE.CylinderGeometry(.05,.05,.035,6),0x3aa0ff,{rim:0xd0f0ff});ad.rotation.x=Math.PI/2;ad.position.x=-.12;at.add(ad);J.ph=[0,1,2].map(i=>{const p=S(new THREE.SphereGeometry(.032,36,24),0xff9a2e,{rim:0xffe8a0});p.position.x=-.045+i*.066;at.add(p);return p});J.atp=prop('atp',at);
 const bt=new THREE.Group();const sh=new THREE.Mesh(new THREE.CylinderGeometry(.062,.062,.20,48,1),mat('veil',0xbfe4ff,{rim:0xffffff,base:.12,power:1.4,op:.9}));const cp=S(new THREE.CylinderGeometry(.026,.026,.02,32),0xdfe9f5,{rim:0xffffff});cp.position.y=.112;bt.add(sh,cp);J.cell=[0,1,2,3].map(i=>{const c=S(new THREE.CylinderGeometry(.053,.053,.040,48),0x3ae07a,{rim:0xd8ffd8});c.position.y=-.072+i*.048;bt.add(c);return c});J.bat=prop('bat',bt);
 J.sug=prop('sug',many(160,new THREE.BoxGeometry(.009,.009,.009),0xffffff,{rim:0xffd0f0}));
 const cs=[0xff5a7a,0x4ac8ff,0xffd23a,0x5de08a,0xb07aff];J.aa=cs.map((c,i)=>prop('aa'+i,many(44,new THREE.IcosahedronGeometry(.0065,2),c,{rim:0xffffff})));
 J.shake=prop('shake',milk())}
export const dumbbells=(y=0,t=0)=>{J.db.forEach((g,j)=>{g.visible=true;g.position.set((j?1:-1)*.272,.815+y,.03);g.rotation.set(0,0,0);g.scale.setScalar(.85)})};
export const fibres=(t,squeeze=0,tilt=.25)=>{J.fib.visible=true;J.fib.position.set(0,3,0);J.fib.rotation.set(.3,.35,tilt);J.f.forEach((g,i)=>{const k=1+squeeze*(.9+.2*rnd(i));g.scale.set(1/k,Math.sqrt(k),Math.sqrt(k))})};
export const damage=(n,t,k=1)=>{J.dmg.visible=true;J.dmg.position.set(0,3,0);J.dmg.rotation.copy(J.fib.rotation);for(let i=0;i<160;i++){if(i>=n){J.dmg.put(i,0,-9,0,0);continue}const h=i%5,a=.25+(h-2)*.45+rnd(i+1)*.5,r=.150+.012*rnd(i+3);J.dmg.put(i,-.16+h*.085+(rnd(i)-.5)*.05,Math.sin(a)*r,Math.cos(a)*r,k*(.7+.9*rnd(i+2))*(1+.25*Math.sin(t*6+i)))}};
export const atp=(u)=>{J.atp.visible=true;J.atp.position.set(0,3,0);J.ph[2].position.set(.087+.24*u,.0+.16*u,.05*u);J.ph[2].scale.setScalar(1)};
export const battery=(lv,t,y=3)=>{J.bat.visible=true;J.bat.position.set(0,y,0);J.bat.rotation.set(.15,t*.5,.08);J.cell.forEach((c,i)=>{const k=clamp(lv*4-i);c.visible=k>.02;c.scale.set(1,Math.max(.02,k),1)})};
export const flow=(m,n,c,t,o={})=>{m.visible=true;const a=o.a??0,b=o.b??1,r=o.r??.006;for(let i=0;i<m.count;i++){if(i>=n){m.put(i,0,-9,0,0);continue}const u=(t*(o.sp??.15)+(i+(o.ph??0))/n)%1,p=c.getPointAt(clamp(lerp(a,b,u))),s=o.seed??0;m.put(i,p.x+(rnd(i+s)-.5)*2*r,p.y+(rnd(i+3+s)-.5)*2*r,p.z+(rnd(i+6+s)-.5)*2*r,(o.s??1)*(.7+.6*rnd(i+9)),t+i,i+t,i)}};
export const aminos=(n,c,t,o={})=>J.aa.forEach((m,j)=>flow(m,Math.min(44,Math.round(n/5)),c,t,{...o,seed:j*13,ph:j*.2}));
// protein chain; k = 0 whole, 1 in pieces
export const chain=(t,k,at=[0,3,0],s=1)=>{const n=150;J.aa.forEach((m,j)=>{m.visible=true;for(let i=0;i<44;i++){const id=i*5+j;if(id>=n){m.put(i,0,-9,0,0);continue}const f=id/n,a=f*26;const x=(f-.5)*.34+.035*Math.cos(a),y=.055*Math.sin(a)+.05*Math.sin(f*9+t),z=.05*Math.cos(a*.7);const g=Math.floor(id/6),dx=(rnd(g)-.5)*.30*k,dy=(rnd(g+2)-.5)*.42*k,dz=(rnd(g+4)-.5)*.2*k;m.put(i,at[0]+s*(x+dx),at[1]+s*(y+dy+.01*Math.sin(t*2+g)*k),at[2]+s*(z+dz),s*1.25)}})};
export const sugarRush=(n,t,sp=.45)=>{J.sug.visible=true;for(let i=0;i<160;i++){if(i>=n){J.sug.put(i,0,-9,0,0);continue}const u=(t*sp*(.8+.5*rnd(i+4))+rnd(i))%1,a=rnd(i+1)*6.28,r=.36*Math.sqrt(.05+.95*rnd(i+2));J.sug.put(i,r*Math.cos(a),3+r*Math.sin(a)*1.5,lerp(-2.0,.5,u),3.4*(.8+.5*rnd(i+7)),i+t*1.6,i*2+t,i)}};
export const walking=(t,amp=1,sp=6.2)=>{const w=amp*Math.sin(t*sp);for(const k of['skin','bone','muscle','artery','vein','handv'])look(k,{walk:w})};
