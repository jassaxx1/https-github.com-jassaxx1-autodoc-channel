import {episode,EAT,GUT,Gp,C,look,heart,red,text,seg,ease,lerp,clamp,rnd,W,H,Y,R,G,B,O,P,curve} from '/kit.js';
import {setup,N,X,belly,allover,visceral,stream} from '/ny.js';import {NOSE} from '/trend.js';
export {setup};
const TR='skin bone:v muscle';
const flex=t=>look('muscle',{op:.8+.55*Math.max(0,Math.sin(t*5)),jit:.0006*Math.max(0,Math.sin(t*5))});
const VN=curve([[.02,1.0,.07],[.03,1.03,.04],[.02,1.10,.0],[.01,1.2,-.01],[.02,1.28,.01],[.03,1.36,.02],[.08,1.40,.02],[.17,1.36,.0],[.22,1.2,.0]]);
const OUT=curve([[.05,1.32,-.01],[.02,1.35,-.02],[0,1.42,0],[0,1.50,.012],[0,1.535,.02],[0,1.538,.09],[.02,1.53,.20],[.06,1.56,.34]]);
const e=episode([
 {bg:'sun',show:TR,cutY:.6,cam:[[0,1.04,.03,.95,.45],[0,1.02,.04,.70,.2]],head:[['100 CRUNCHES',130],['EVERY DAY',130,Y,.7],['STILL THERE?',130,R,1.9]],f:t=>{flex(t);belly(1,t)}},
 {bg:'sun',show:TR,cutY:.6,cam:[[0,1.02,.04,.72,.75],[0,1.02,.05,.55,1.0]],head:[['MUSCLE BELOW',116,R,.9],['FAT ON TOP',130,Y,1.9]],f:t=>{flex(t);belly(seg(t,1.3,2.0),t)}},
 {bg:'aqua',show:TR,cutY:.6,cam:[[0,1.02,.04,.75,-.4],[0,1.02,.04,.62,.05]],head:[['6 WEEKS',170,Y,.9],['OF AB WORKOUTS',100,'#fff',1.2],['NO CHANGE',165,R,3.2]],f:t=>{flex(t*1.4);belly(1,t)}},
 {bg:'hot',show:'skin bone:v vein artery:v ventricle atria muscle:v',cutY:.7,cam:[[.02,1.03,.04,.50,.35],[.04,1.20,.02,1.0,.1]],head:[['BROKEN DOWN',130,Y,2.1],['INTO YOUR BLOOD',116,R,3.4]],f:(t,d,p,T)=>{heart(T,90,1.3);belly(1,t);if(t>1.8)stream(X.yel,80,VN,t,{sp:.28,r:.006,s:1.3})}},
 {bg:'sun',show:'skin bone:v muscle:v',cutY:.3,cam:[[0,1.12,0,1.9,.3],[0,1.10,0,1.75,-.1]],head:[['EVERYWHERE',160,Y,.8],["YOU DON'T CHOOSE",112,'#fff',2.2]],f:t=>allover(lerp(1.15,.70,seg(t,.8,3.4)),t)},
 {bg:'violet',lights:1,show:'',cam:[[0,3,0,.60,.1,.05],[0,3,0,.46,.1,.05]],head:[['YOUR GENES',150,P],['WHERE YOU STORE IT',96,'#fff',1.8]],f:t=>{N.dna.visible=true;N.dna.position.set(0,2.98,0);N.dna.rotation.set(0,t*1.4,.28)}},
 {bg:'hot',show:'skin bone:v liver stomach sbowel colon kidney',cutY:.6,cam:[[0,1.06,.02,1.0,.4],[0,1.05,.03,.62,.05]],head:[['THE DEEP FAT',140,O,.8],['AROUND YOUR ORGANS',94,'#fff',2.0],['RISKIER',160,R,3.4]],f:t=>{visceral(seg(t,.5,1.6),t);if(t>3.3)red(.25*Math.abs(Math.sin(t*5)))}},
 {bg:'lime',show:'skin bone:v muscle:v liver sbowel colon ventricle atria artery:v',cutY:.6,cam:[[0,1.14,.02,1.05,-.35],[0,1.09,.02,.80,.1]],head:[['MOVE YOUR BODY',118,G,.6],['IT CAN SHRINK',118,Y,1.9]],f:(t,d,p,T)=>{heart(T,130,1.4);visceral(lerp(1,.45,seg(t,1,3)),t)}},
 {bg:'aqua',show:'skin bone:v jaw:v eyes airway tongue',cutY:.9,cam:[[0,1.45,.02,1.05,.9],[.01,1.50,.06,.85,1.0]],head:[['FAT LEAVES IN',116],['YOUR BREATH',165,Y,2.0],['84% AS CO₂',120,G,2.8]],f:t=>{const b=.5+.5*Math.sin(t*3);Gp.airway.scale.set(1.05-.06*b,1,1.05-.07*b);stream(N.co,120,OUT,t,{sp:.4,r:.012,s:1.3})}},
 {bg:'sun',lights:1,show:TR+' ventricle atria',cutY:.4,cam:[[0,1.12,0,1.5,.3],[0,1.16,0,1.7,-.05]],head:[['CRUNCHES = MUSCLE',104,R],['BELLY = MOVE',140,G,1.6]],f:(t,d,p,T)=>{heart(T,120,1.3);flex(t);belly(lerp(1,.78,seg(t,1.5,3)),t)}},
]);export const draw=e.draw,bg=e.bg,back=e.back;
