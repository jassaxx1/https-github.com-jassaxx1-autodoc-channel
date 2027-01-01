// Props for the New Year Shorts: champagne flute, bubbles, red blood cells, belly fat, ice water, eyelids, DNA
import {Gp,C,many,prop,seg,ease,lerp,clamp,rnd,THREE,V3,solid,mat,project,c2,W,H,EAT,GUT} from '/kit.js';
import {geos} from '/engine.js';
import {X} from '/gut.js';import {setup as gs} from '/trend.js';import {fillFor} from '/food.js';
export {X};
const S=(g,c,o={})=>solid(g,c,{base:1,layer:4,...o});
export const N={};
const face=(k,f)=>{const a=geos[k].attributes.position,o=[];for(let i=0;i<a.count;i++){const p=[a.getX(i),a.getY(i),a.getZ(i)];if(f(p))o.push(p)}return o};
export function setup(){gs();N.champ=fillFor(0xffc83a);
 N.fl=[0,1].map(j=>{const g=new THREE.Group(),r=y=>.012+.016*Math.sin(Math.PI*Math.min(1,.12+y*.62));const pr=(k,a,b)=>[...Array(25)].map((_,i)=>{const u=lerp(a,b,i/24);return new THREE.Vector2(r(u)*k,u*.12)});
  const gl=new THREE.Mesh(new THREE.LatheGeometry(pr(1,0,1),48),mat('veil',0xbfe4ff,{rim:0xffffff,base:.10,power:1.5,op:.9}));const p=pr(.93,.02,.80);p.unshift(new THREE.Vector2(0,.0024));p.push(new THREE.Vector2(0,.096));
  const w=new THREE.Mesh(new THREE.LatheGeometry(p,48),mat('veil',0xffc02e,{rim:0xffee9a,base:.62,power:1.2,op:1}));w.renderOrder=1;const st=S(new THREE.CylinderGeometry(.0024,.0024,.06,16),0xd6eeff,{rim:0xffffff,op:.8});st.position.y=-.03;const ft=S(new THREE.CylinderGeometry(.027,.029,.003,48),0xd6eeff,{rim:0xffffff,op:.7});ft.position.y=-.061;
  g.add(w,gl,st,ft);const b=many(70,new THREE.IcosahedronGeometry(.0016,2),0xfffbe0,{rim:0xffffff});g.add(b);b.layers.set(4);g.userData.b=b;g.userData.r=r;return prop('flute'+j,g)});
 N.bub=prop('bub',many(200,new THREE.IcosahedronGeometry(.004,3),0xfff2b8,{rim:0xffffff,op:.95}));N.bub.material=mat('veil',0xfff0b0,{rim:0xffffff,base:.22,power:1.3,op:.95});N.bub.layers.set(4);
 const pts=[];for(let i=0;i<=16;i++){const x=i/16;pts.push([x,.5*Math.sqrt(Math.max(0,1-x*x))*(.207+2.0*x*x-1.12*x**4)])}const pf=[...pts.map(p=>new THREE.Vector2(p[0],-p[1])),...pts.reverse().map(p=>new THREE.Vector2(p[0],p[1]))];
 N.rbc=prop('rbc',many(260,new THREE.LatheGeometry(pf,28),0xe8202e,{rim:0xff9a80}));
 N.co=prop('co',many(120,new THREE.IcosahedronGeometry(.004,1),0xdfe9f5,{rim:0xffffff,op:.9}));
 const m=face('muscle',p=>p[1]>.945&&p[1]<1.13&&p[2]>.035&&Math.abs(p[0])<.13);N.F=[];for(let i=0;i<800;i++)N.F.push(m[Math.floor(rnd(i*2.3+1)*m.length)]);
 const b2=face('skin',p=>p[1]>.45&&p[1]<1.48&&(Math.abs(p[0])<.2||p[1]>1.15)&&p[2]>-.02&&!(Math.abs(p[0])<.085&&p[1]>.72&&p[1]<.985));N.A=[];for(let i=0;i<420;i++)N.A.push(b2[Math.floor(rnd(i*3.1+4)*b2.length)]);
 N.fat=prop('fat',many(800,new THREE.IcosahedronGeometry(.0082,2),0xffc93a,{rim:0xfff2a8}));N.vis=prop('vis',many(170,new THREE.IcosahedronGeometry(.010,2),0xff8a2e,{rim:0xffe0a0}));
 N.ice=prop('ice',many(26,new THREE.BoxGeometry(.055,.04,.05),0xd4f1ff,{rim:0xffffff,op:.95}));
 const ld=new THREE.Group();N.lid=[-1,1].map(s=>{const o=S(new THREE.SphereGeometry(.0142,36,18,0,Math.PI*2,0,Math.PI/2),0x3f9cf0,{rim:0xd0ecff});o.position.set(s*.0305-.001,1.596,.0525);ld.add(o);const x=s*.0305-.001,E=(r,c,z,q)=>{const e=S(new THREE.SphereGeometry(r,32,24),c,q);e.position.set(x,1.596,.0525+z);if(z)e.scale.z=.35;ld.add(e)};E(.0131,0xf4f8ff,0,{rim:0xffffff,op:.95});E(.0068,0x2f7fd8,.0112,{rim:0x9fe0ff});E(.0034,0x05070c,.0136,{rim:0x05070c});return o});prop('lids',ld);
 const dna=new THREE.Group();for(let i=0;i<44;i++){const a=i*.42,y=(i-22)*.0085,r=.032;for(const s of[0,Math.PI]){const o=S(new THREE.IcosahedronGeometry(.0068,2),s?0xff5fa8:0x4ac8ff,{rim:0xffffff});o.position.set(Math.cos(a+s)*r,y,Math.sin(a+s)*r);dna.add(o)}if(i%2){const c=S(new THREE.CylinderGeometry(.0022,.0022,r*2,8),0xffe27a,{rim:0xffffff});c.rotation.z=Math.PI/2;c.position.y=y;const q=new THREE.Group();q.add(c);c.position.y=0;q.position.y=y;q.rotation.y=-a;dna.add(q)}}N.dna=prop('dna',dna)}
export const flute=(j,x,y,z,s,t,fizz=1,tilt=0)=>{const g=N.fl[j];g.visible=true;g.position.set(x,y,z);g.rotation.set(0,0,tilt);g.scale.setScalar(s);const b=g.userData.b;for(let i=0;i<70;i++){if(!fizz){b.put(i,0,-9,0,0);continue}const u=(t*(.35+.35*rnd(i))+rnd(i+5))%1,R=g.userData.r(u*.8)*.8*Math.sqrt(rnd(i+8)),a=rnd(i+2)*6.28;b.put(i,R*Math.cos(a)+.0006*Math.sin(t*9+i),.004+u*.092,R*Math.sin(a),.5+u*.9)}};
// bubbles rising inside the stomach and collecting at the top
export const gas=(n,t,sc=1,s=1)=>{N.bub.visible=true;const c=C.stomach;for(let i=0;i<200;i++){if(i>=n){N.bub.put(i,0,-9,0,0);continue}const u=(t*(.35+.3*rnd(i))+rnd(i+3))%1,a=rnd(i+1)*6.28,r=.030*Math.sqrt(rnd(i+6))*(1-.35*u);N.bub.put(i,c.x+sc*(r*Math.cos(a)+.012*u-.004),c.y+sc*(-.042+.088*u),c.z+sc*(r*Math.sin(a)*.8),s*(.45+.7*u))}};
export const stream=(m,n,c,t,o={})=>{m.visible=true;const a=o.a??0,b=o.b??1,r=o.r??.006;for(let i=0;i<m.count;i++){if(i>=n){m.put(i,0,-9,0,0);continue}const u=(t*(o.sp??.15)+i/n)%1,p=c.getPointAt(clamp(lerp(a,b,u)));m.put(i,p.x+(rnd(i)-.5)*2*r,p.y+(rnd(i+3)-.5)*2*r,p.z+(rnd(i+6)-.5)*2*r,(o.s??1)*(.7+.6*rnd(i+9)),t+i,i)}};
// blood cells rushing past the camera around [0,3,0]
export const cells=(n,t,sp=.35,s=.05,R=.42)=>{N.rbc.visible=true;for(let i=0;i<260;i++){if(i>=n){N.rbc.put(i,0,-9,0,0);continue}const u=(t*sp*(.7+.6*rnd(i+4))+rnd(i))%1,a=rnd(i+1)*6.28,r=R*Math.sqrt(.03+.97*rnd(i+2));N.rbc.put(i,r*Math.cos(a),3+r*Math.sin(a)*1.5,lerp(-2.2,.55,u),s*(.8+.4*rnd(i+7)),i+t*1.1,i*2+t*.8,i*3)}};
export const belly=(k=1,t=0)=>{N.fat.visible=true;for(let i=0;i<800;i++){const p=N.F[i],q=Math.max(0,1-(p[0]/.125)**2)*Math.max(0,1-((p[1]-1.0)/.14)**2);N.fat.put(i,p[0]*1.02,p[1]+.0012*Math.sin(t*2+i),p[2]+.004+k*(.006+.040*q*(.45+.55*rnd(i+3))),k*(.55+.75*rnd(i+5))*(.6+.6*q))}};
export const allover=(k,t=0)=>{N.fat.visible=true;for(let i=0;i<800;i++){if(i>=420){N.fat.put(i,0,-9,0,0);continue}const p=N.A[i];N.fat.put(i,p[0]*.97,p[1],p[2]*.95,k*(.75+.7*rnd(i+5)))}};
export const visceral=(k,t=0)=>{N.vis.visible=true;for(let i=0;i<170;i++){const y=lerp(.91,1.16,rnd(i)),a=rnd(i+1)*6.28,w=.072+.018*rnd(i+4);N.vis.put(i,w*Math.cos(a),y+.0015*Math.sin(t*2+i),.03+.042*Math.sin(a),k*(.7+.7*rnd(i+6)))}};
const wv=(x,t)=>Math.sin(x*.009+t*2.1)*13+Math.sin(x*.021-t*2.9)*7+Math.sin(x*.004+t*1.1)*12;
export const water=(t,y,o={})=>{const Y0=project([0,y,.1])[1],a=o.a??.5;c2.save();const g=c2.createLinearGradient(0,Y0,0,H);g.addColorStop(0,`rgba(120,220,255,${a})`);g.addColorStop(.25,`rgba(30,140,205,${a})`);g.addColorStop(1,`rgba(4,50,100,${Math.min(1,a+.25)})`);c2.fillStyle=g;c2.beginPath();c2.moveTo(0,H);for(let x=0;x<=W;x+=12)c2.lineTo(x,Y0+wv(x,t));c2.lineTo(W,H);c2.fill();
 c2.strokeStyle='rgba(235,252,255,.95)';c2.lineWidth=9;c2.beginPath();for(let x=0;x<=W;x+=12)x?c2.lineTo(x,Y0+wv(x,t)):c2.moveTo(x,Y0+wv(x,t));c2.stroke();
 c2.globalAlpha=.35;c2.lineWidth=4;for(let k=1;k<5;k++){c2.beginPath();for(let x=0;x<=W;x+=16){const yy=Y0+k*70+wv(x+k*170,t*.8);x?c2.lineTo(x,yy):c2.moveTo(x,yy)}c2.stroke()}c2.restore()};
export const floes=(y,t,n=14)=>{N.ice.visible=true;for(let i=0;i<26;i++){if(i>=n){N.ice.put(i,0,-9,0,0);continue}const s=i%2?1:-1,x=s*(.13+.30*rnd(i)),z=lerp(-.25,.22,rnd(i+3));N.ice.put(i,x,y+.006*Math.sin(t*2+i),z,.7+.9*rnd(i+5),.12*Math.sin(t*1.3+i),i*1.3,.12*Math.cos(t*1.1+i))}};
export const splash=(t,y)=>{N.co.visible=true;for(let i=0;i<120;i++){const a=rnd(i)*6.28,v=.5+.8*rnd(i+2),h=1.0+1.1*rnd(i+4),yy=y+h*t-2.2*t*t;if(yy<y||t<0){N.co.put(i,0,-9,0,0);continue}N.co.put(i,Math.cos(a)*(.10+v*t*.45),yy,Math.sin(a)*(.10+v*t*.45),1.2+1.4*rnd(i+6))}};
export const blink=k=>{for(const l of N.lid){l.parent.visible=true;l.rotation.x=lerp(-.45,1.45,k)}};
