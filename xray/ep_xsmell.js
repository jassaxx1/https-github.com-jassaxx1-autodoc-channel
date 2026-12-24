import {episode,Gp,C,look,many,prop,curve,seg,ease,lerp,clamp,rnd,THREE,V3,text,solid,W,H,Y,R,G,B,O,P,heart} from '/kit.js';
const HD='skin bone:v jaw:v eyes brain:v';let mol,sig,sig2,tree,or;
const NOSE=curve([[.02,1.50,.30],[.01,1.53,.20],[.008,1.555,.115],[.008,1.572,.085],[.006,1.592,.062],[.004,1.603,.052]]);
const BULB=[.006,1.606,.045],SH=curve([[.006,1.604,.05],[.012,1.606,.028],[.022,1.612,.008],[.025,1.616,-.002],[.027,1.617,-.018],[.028,1.618,-.03]]);
const EYE=curve([[.025,1.597,.055],[.018,1.60,.03],[.008,1.608,.012],[.012,1.622,-.01],[.012,1.632,-.02]]),EAR=curve([[.078,1.585,-.01],[.05,1.588,-.015],[.02,1.60,-.02],[.013,1.62,-.02],[.012,1.632,-.02]]);
function mkTree(){const g=new THREE.Group();for(let i=0;i<5;i++){const c=solid(new THREE.ConeGeometry(.075-.012*i,.07,40),0x1f9a4a,{rim:0x90ffb0,base:1,layer:4});c.position.y=.036*i;g.add(c)}const tr=solid(new THREE.CylinderGeometry(.01,.012,.04,20),0x7a4a22,{rim:0xffc080,layer:4});tr.position.y=-.05;g.add(tr);for(let i=0;i<34;i++){const y=rnd(i)*.16-.03,r=(.074-.36*(y+.03))*.92+.003,a=i*2.4;const b=solid(new THREE.IcosahedronGeometry(.0052,2),[0xff3a3a,0xffd62e,0x4aa8ff,0xff7ab8][i%4],{rim:0xffffff,op:1.3,base:1,layer:4});b.position.set(Math.cos(a)*r,y,Math.sin(a)*r);g.add(b)}const s=solid(new THREE.OctahedronGeometry(.015),0xffe25a,{rim:0xffffff,op:1.3,layer:4});s.position.y=.195;g.add(s);return g}
function setup(){tree=prop('tree',mkTree());or=[0,1].map(i=>{const g=new THREE.Group();const o=solid(new THREE.IcosahedronGeometry(.032,4),0xff8a1f,{rim:0xffd090,base:1,layer:4});const l=solid(new THREE.SphereGeometry(.007,12,8),0x2f9a3a,{layer:4});l.position.y=.032;l.scale.y=.4;g.add(o,l);return prop('or'+i,g)});
 mol=prop('mol',many(70,new THREE.IcosahedronGeometry(.0042,2),0x5dff9a,{rim:0xe0ffe8}));sig=prop('sig',many(60,new THREE.IcosahedronGeometry(.0034,1),0xffd62e,{rim:0xfff6b0,op:1.4}));sig2=prop('sig2',many(60,new THREE.IcosahedronGeometry(.0034,1),0x7ec8ff,{rim:0xffffff,op:1.4}))}
const smell=(t,k=1)=>{mol.visible=true;for(let i=0;i<70;i++){const u=(t*.33+rnd(i))%1,p=NOSE.getPointAt(u),r=.035*(1-u)*(1-u)+.004;mol.put(i,p.x+(rnd(i+1)-.5)*r*2+.004*Math.sin(t*3+i),p.y+(rnd(i+4)-.5)*r*2,p.z+(rnd(i+6)-.5)*r,k*(1-.35*u))}};
const run=(m,c,t,sp=.6,k=1,to=1)=>{m.visible=true;for(let i=0;i<60;i++){const u=(t*sp+i/60)%1,p=c.getPointAt(u*to);m.put(i,p.x+(rnd(i)-.5)*.004,p.y+(rnd(i+2)-.5)*.004,p.z,k*(.6+.5*rnd(i+5)))}};
const TR=(x,y,z,s,t)=>{tree.visible=true;tree.position.set(x,y,z);tree.scale.setScalar(s);tree.rotation.y=t*.5};
const pul=(k,t,c)=>{Gp[k].scale.setScalar(1.15+.12*Math.sin(t*7));look(k,{op:1.3+.4*Math.sin(t*7)})};
const S=1.25;
const e=episode([
 {bg:'green',lights:1,show:HD+' hippo amyg',cam:[[.0,1.50,.10,1.75,.95,.03],[0,1.52,.09,1.55,.8,.03]],head:[['ONE SNIFF',150,G],["AND YOU'RE A KID",100,Y,1.5]],f:t=>{TR(.02,1.45,.30,1.0,t);smell(t);pul('hippo',t);pul('amyg',t)}},
 {bg:'green',show:'skin bone:v jaw:v eyes brain:v',dim:.45,cam:[[0,1.55,.10,.85,1.3],[0,1.58,.06,.42,1.45]],head:[['MOLECULES',130,G,.7],['100s OF SENSOR TYPES',88,Y,3.2]],f:t=>smell(t)},
 {bg:'blue',show:HD+' thal',dim:.45,cam:[[0,1.59,0,.95,.8],[0,1.605,0,.55,1.1]],head:[['SIGHT + SOUND',104,B],['STOP HERE FIRST',104,'#fff',2.6]],tag:[['thal','RELAY STATION',-190,300,3.0,B]],f:t=>{run(sig2,EYE,t,.5);run(sig,EAR,t,.5);look('thal',{op:1.2+.3*Math.sin(t*6)})}},
 {bg:'gold',show:HD+' thal:v amyg hippo',dim:.45,cam:[[0,1.605,0,.55,1.1],[0,1.608,.01,.42,1.3]],head:[['SMELL',150,Y],['TAKES A SHORTCUT',100,'#fff',.6]],f:t=>{smell(t);run(sig,SH,t,1.0)}},
 {bg:'purple',show:HD+' amyg hippo',dim:.45,cam:[[0,1.608,.01,.42,1.3],[.01,1.612,-.005,.30,1.1]],head:[['EMOTIONS',130,O,1.0],['MEMORIES',130,G,3.0]],tag:[[[.025,1.616,-.002],'AMYGDALA',210,-190,1.0,O],[[.027,1.617,-.03],'HIPPOCAMPUS',-150,250,3.0,G]],f:t=>{run(sig,SH,t,.8);if(t>.9)pul('amyg',t);if(t>2.9)pul('hippo',t)}},
 {bg:'purple',lights:1,show:HD+' amyg hippo ventricle atria',cam:[[0,1.52,0,1.3,.5],[0,1.48,0,1.5,.2]],head:[['FEELING',130,O,.5],['+ MEMORY',130,G,1.4]],f:(t,d,p,T)=>{pul('amyg',t);pul('hippo',t);heart(T,78)}},
 {bg:'gold',lights:1,show:HD+' hippo',dim:.45,cam:[[0,1.58,0,1.0,.3],[0,1.60,0,.7,.7]],head:[['YOUR FIRST',110,'#fff',1.4],['10 YEARS',200,Y,2.4]],f:t=>pul('hippo',t)},
 {bg:'red',show:HD+' amyg',dim:.45,cam:[[0,1.60,0,.7,.7],[0,1.605,0,.5,1.0]],head:[['MORE EMOTIONAL',112,O],['THAN ANY OTHER CUE',84,'#fff',1.8]],f:t=>pul('amyg',t)},
 {bg:'green',lights:1,show:HD+' airway artery vein ventricle atria coronary',cam:[[0,1.44,0,1.4,.2],[0,1.42,0,1.2,-.1]],head:[['BETTER MOOD',120,G],['SLOWER BREATHING',100,B,2.0]],f:(t,d,p,T)=>{heart(T,58);const b=1+.03*Math.sin(t*1.8);Gp.airway.scale.setScalar(b)}},
 {bg:'green',lights:1,snow:.1,show:HD+' hippo amyg',cam:[[0,1.49,.10,1.8,.7,.03],[0,1.49,.11,1.7,.9,.03]],head:[['THE TREE',110,G,1.1],['THE ORANGES',110,O,1.9],['THE KITCHEN',110,Y,2.8]],f:t=>{TR(.0,1.46,.31,1.0,t);smell(t);or.forEach((o,i)=>{o.visible=t>1.8;o.position.set(i?.075:-.06,1.405,.33);o.rotation.y=t})}},
 {bg:'green',lights:1,snow:.1,show:HD+' hippo amyg',cam:[[0,1.51,.10,1.6,.9,.03],[0,1.51,.10,1.8,.7,.03]],head:[['CHRISTMAS',130,G],['SMELLS LIKE...?',110,Y,.8]],f:t=>{TR(.02,1.45,.30,1.0,t);smell(t)}},
]);
export {setup};export const draw=e.draw,bg=e.bg,back=e.back;
