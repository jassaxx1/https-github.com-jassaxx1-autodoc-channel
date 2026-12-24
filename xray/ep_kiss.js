import {makeBody,scene,camTo,callout,text,seg,ease,clamp,lerp,THREE,solid,c2,W,V3,rnd} from '/engine.js';
let A,B,germs,mt;const N=520,LIP=.0935,Y0=1.533;
const show=(b,...k)=>b.show('bone','jaw','skin','eyes','tongue',...k);
export function setup(){A=makeBody('blue');B=makeBody('rose');scene.add(A.root,B.root);
 const cap=new THREE.CapsuleGeometry(.0016,.0036,6,12);germs=[];for(let i=0;i<N;i++){const m=solid(cap,[0x9dff4a,0xffd62e,0x4affd0][i%3],{rim:0xffffff,base:1.2,layer:4});m.visible=false;scene.add(m);germs.push(m)}}
// A looks along +z, B faces A. gap = distance between lips
function pose(gap,tilt=.16){A.root.position.set(0,0,-LIP-gap/2);B.root.position.set(0,0,LIP+gap/2);B.root.rotation.y=Math.PI;
 for(const[b,s]of[[A,1],[B,1]]){b.root.rotation.z=0;const g=b.root;g.rotation.order='YXZ';g.rotation.z=s*tilt;const off=Math.sin(tilt)*Y0*s;g.position.x=(b===A?1:-1)*off;g.position.y=Y0*(1-Math.cos(tilt))}}
function flow(T,rate,x0,x1,spread=.012,n=N){for(let i=0;i<N;i++){const m=germs[i];m.visible=i<n;if(!m.visible)continue;const u=(T*rate*(.7+.6*rnd(i))+rnd(i+9))%1;const z=lerp(x0,x1,u),s=spread*(1.1-Math.sin(Math.PI*u)*.45);const a=rnd(i+50)*6.28,r=Math.sqrt(rnd(i+70));
  m.position.set(Math.cos(a)*r*s,Y0+.006+Math.sin(a)*r*s+.004*Math.sin(T*5+i),z);m.rotation.set(T*2+i,i,T*3*rnd(i));const k=Math.sin(Math.PI*clamp(u))**.4;m.scale.setScalar(k*(.7+.7*rnd(i+3)))}}
const fade=(b,k)=>{b.m.skin.material.uniforms.op.value=.7*k;for(const q of['bone','jaw'])b.m[q].material.uniforms.op.value=.62*k;b.m.tongue.material.uniforms.op.value=k;b.m.eyes.material.uniforms.op.value=.8*k};
const S=Math.PI/2;
function swarm(T,b,n,cx,R,pal){for(let i=0;i<N;i++){const m=germs[i];m.visible=i<n;if(!m.visible)continue;const a=rnd(i+5)*6.283,e=Math.acos(2*rnd(i+15)-1),r=R*Math.cbrt(rnd(i+25));m.position.set(r*Math.sin(e)*Math.cos(a)+.004*Math.sin(T*1.3+i),Y0+.01+r*.55*Math.cos(e)+.003*Math.sin(T*1.7+i*2),cx+r*Math.sin(e)*Math.sin(a));m.rotation.set(T+i,i,T*.7+i);m.scale.setScalar(.8+.7*rnd(i+3))}}
const colr=(pal,mixk=1)=>germs.forEach((m,i)=>m.material.uniforms.col.value.set(pal(i)));
const BASE=i=>[0x9dff4a,0xffd62e,0x4affd0][i%3];
export function draw(i,t,d,T){const p=t/d;germs.forEach(m=>m.visible=false);fade(A,1);fade(B,1);B.root.visible=A.root.visible=true;show(A);show(B);A.root.rotation.set(0,0,0);colr(BASE);for(const b of[A,B])b.g.jaw.rotation.x=0;
 if(i==0){const c=ease(t/.7);pose(lerp(.06,-.004,c));camTo([0,1.55,0],lerp(.98,.66,ease(p)),S-.12+.16*p);if(t>.6)flow(T,.55,-.055,.06,.013,Math.floor(lerp(60,420,seg(t,.7,3.5))));
  const n=Math.round(80e6*ease((t-.7)/2.6)/1e5)*1e5;return()=>{text(n.toLocaleString('en-US'),W/2,255,n>=1e7?150:150,{col:'#b6ff5a'});text('BACTERIA',W/2,385,92)}}
 if(i==1){pose(-.004);camTo([0,1.54,0],lerp(.62,.50,p),S+.25-.3*p);flow(T,.7,-.055,.055,.013,420);return()=>{text('IT GETS WEIRDER',W/2,300,112,{col:'#ffd62e',a:seg(t,.2,.4)})}}
 if(i==2){pose(.30,0);camTo([0,1.54,lerp(-.24,-.20,p)],lerp(.80,.62,ease(p)),S-.35+.2*p);fade(B,.25);const n=Math.floor(420*seg(t,2.2,4));colr(()=>0xffe04a);
  for(let k=0;k<n;k++){const m=germs[k];m.visible=true;const u=clamp(((t-2.2)*.75-rnd(k)*.55)/.5);const q=[[0,1.60,-.05],[0,1.56,-.12],[0,1.552,-.19],[0,1.545,-.225]];const A1=rnd(k+5)*6.283,R1=Math.sqrt(rnd(k+6)),f=Math.min(2.999,ease(u)*3),j=Math.floor(f),v=f-j;m.position.set((rnd(k+5)-.5)*.026,lerp(q[j][1],q[j+1][1],v)+Math.sin(A1)*R1*.011,lerp(q[j][2],q[j+1][2],v)+Math.cos(A1)*R1*.023);m.rotation.set(T*2+k,k,T);m.scale.setScalar(u>0?.9:0)}A.g.jaw.rotation.x=0;
  return()=>{const q=seg(t,1.9,2.1);if(q)text('YOGURT DRINK',W/2,280,120,{a:q}),text('TRACKABLE BACTERIA',W/2,395,74,{a:seg(t,3.6,3.8),col:'#ffe04a'});else text('THE EXPERIMENT',W/2,300,110,{a:seg(t,.1,.3)})}}
 if(i==3){pose(lerp(.08,-.004,ease(t/.35)));camTo([0,1.54,0],lerp(.75,.55,ease(p)),S-.15);colr(()=>0xffe04a);if(t>.3)flow(T,.6,-.06,.075,.012,Math.floor(400*seg(t,.3,2.2)));const s=Math.min(10,Math.floor(t/2.4*10.99));return()=>{text(s+'s',W/2,270,190,{col:'#ffe04a'})}}
 if(i==4){fade(B,0);B.root.visible=false;A.root.position.set(0,0,-.05);camTo([0,1.545,0],lerp(.62,.36,ease(p)),S-.35+.3*p);swarm(T,A,520,-.017,.047);colr(k=>[0x9dff4a,0xffd62e,0x4affd0,0xff7ab8,0x7aa8ff,0xff9a4a,0xc88aff][k%7]);return()=>{const q=seg(t,2.2,2.5);text('700+',W/2,250,190,{a:q,col:'#ffd62e'});text('KINDS LIVE IN YOUR MOUTH',W/2,385,66,{a:q})}}
 if(i==5){B.root.visible=false;A.root.position.set(0,0,-.05);camTo([0,1.545,0],lerp(.36,.42,p),S-.05);swarm(T,A,520,-.017,.047);colr(k=>k%26==0?0xffffff:[0x9dff4a,0xffd62e,0x4affd0,0xff7ab8,0x7aa8ff,0xff9a4a,0xc88aff][k%7]);return()=>{text('1 KISS',W/2,250,150);text('ALMOST NO CHANGE',W/2,385,84,{col:'#9ad0ff'})}}
 if(i==6||i==7){pose(i==6?.05:.03,0);const mt=i==6?seg(t,2.2,3.4):1;camTo([0,i==6?1.55:1.535,0],i==6?lerp(1.0,.88,p):lerp(.80,.68,ease(p)),S-.1+.2*p);
  if(i==6){for(let k=0;k<N;k++){const m=germs[k],sd=k%2?1:-1;m.visible=k<440;const a=rnd(k+5)*6.283,r=.030*Math.sqrt(rnd(k+25));m.position.set((rnd(k+7)-.5)*.03,Y0+.012+r*.6*Math.sin(a)+.002*Math.sin(T*2+k),sd*(.035+LIP-.035)+r*Math.cos(a));m.rotation.set(T+k,k,T);m.scale.setScalar(.9);const own=sd<0?0x4ab4ff:0xff5a9a,mix=[0x9dff4a,0xffd62e][Math.floor(k/2)%2];m.material.uniforms.col.value.set(own).lerp(new THREE.Color(mix),mt)}
   const n=Math.min(9,1+Math.floor(t/2.1*9));return()=>{text('×'+n,W/2,255,200,{col:'#ffd62e'});text('KISSES A DAY',W/2,395,84);if(mt>.4)text('SPIT: MATCHED',W/2,1160,84,{a:seg(mt,.4,.9),col:'#b6ff5a'})}}
  for(const b of[A,B]){b.m.tongue.material.uniforms.op.value=1.25;b.m.bone.material.uniforms.op.value=.4}
  return()=>{callout([0,1.535,-.062],'YOU',790,1130,seg(t,.3,.6),'#8fd0ff');callout([0,1.535,.062],'THEM',290,1130,seg(t,.3,.6),'#ff9ac0');text('MORE ALIKE THAN',W/2,270,96,{a:seg(t,.8,1)});text('2 STRANGERS',W/2,390,120,{a:seg(t,1.4,1.6),col:'#ffd62e'})}}
 if(i==8){pose(lerp(.03,.13,ease(t/1.2)),0);camTo([0,1.545,0],lerp(.72,.9,p),S+.1-.2*p);const r=seg(t,1.2,1.6);if(r)flow(T,.35,-.09,.09,.02,Math.floor(150*r));colr(()=>0xff3040);return()=>{const a=seg(t,1.3,1.5),m2=seg(t,2.4,2.6),s=seg(t,4,4.2);if(s){text('SICK?',W/2,260,160,{a:s});text('SAVE IT',W/2,410,150,{a:s,col:'#ff6a72'})}else{text('COLD SORES',W/2,260,120,{a,col:'#ff6a72'});text('MONO',W/2,395,140,{a:m2,col:'#ff6a72'})}}}
 if(i==9){pose(lerp(.13,.10,ease(p)));camTo([0,1.55,0],lerp(.9,.98,p),S+.0-.12*p);return()=>{text('SEND THIS TO YOUR',W/2,280,84);text('MIDNIGHT KISS',W/2,400,126,{col:'#ff8ab8'})}}
}
