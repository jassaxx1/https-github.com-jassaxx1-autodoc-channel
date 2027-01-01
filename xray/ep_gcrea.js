import {episode,EAT,GUT,Gp,C,look,heart,red,text,seg,ease,lerp,clamp,rnd,W,H,Y,R,G,B,O,P,curve} from '/kit.js';
import {setup,J,N,X,dumbbells,fibres,atp,battery,flow} from '/gym.js';
export {setup};
const TR='skin bone:v muscle',AR=s=>curve([[0,1.30,.02],[s*.06,1.40,.02],[s*.16,1.38,0],[s*.21,1.22,0],[s*.24,1.08,.0]]),LG=s=>curve([[0,1.30,.0],[s*.01,1.10,-.01],[s*.07,.92,.03],[s*.09,.72,.05],[s*.09,.52,.04]]);
const flex=(t,a=.5)=>look('muscle',{op:.95+a*Math.max(0,Math.sin(t*5))});
const e=episode([
 {bg:'violet',lights:1,show:TR,cutY:.4,cam:[[.17,1.12,0,1.9,.35,.03],[.20,1.10,0,1.6,.15,.02]],head:[['CREATINE',190,Y],['WHAT DOES IT DO?',112,'#fff',.8]],f:t=>{flex(t);dumbbells(0,t)}},
 {bg:'lime',show:'skin bone:v liver kidney pancreas',cutY:.8,cam:[[0,1.17,.02,.95,.3],[0,1.15,.02,.68,-.05]],head:[['YOU MAKE HALF',134,G,.5],['MEAT + FISH: THE REST',88,'#fff',2.4]],f:t=>{const k=.4+.4*Math.sin(t*5);for(const q of['liver','kidney','pancreas'])look(q,{op:1+k*.5});flow(X.wat,60,curve([[-.05,1.17,.06],[0,1.2,.05],[.02,1.26,.03],[.02,1.34,.02]]),t,{sp:.35,r:.02,s:1.1})}},
 {bg:'hot',show:TR+' ventricle atria',cutY:.4,cam:[[0,1.16,0,1.5,-.3],[0,1.2,0,1.3,.05]],head:[['95%',260,Y,.5],['IN YOUR MUSCLES',118,'#fff',1.7]],f:(t,d,p,T)=>{heart(T,90,1.2);flex(t,.8);flow(X.wat,55,AR(1),t,{sp:.35,r:.008,s:1.4});flow(X.wat.visible?N.co:X.wat,55,AR(-1),t,{sp:.35,r:.008,s:1.4});flow(N.bub,90,LG(1),t,{sp:.3,r:.01,s:1.5});flow(X.gas,40,LG(-1),t,{sp:.3,r:.01,s:.8})}},
 {bg:'violet',show:'',cam:[[.07,3.02,0,1.95,.15,.05],[.09,3.03,0,1.85,-.05,.05]],head:[['ATP = FUEL',160,O,1.4],['LOW IN SECONDS',116,R,3.4]],f:t=>{const u=t<1.8?0:ease(((t-1.8)%1.3)/1.0);atp(u)}},
 {bg:'lime',show:'',cam:[[0,3.05,0,1.05,-.1,.06],[0,3.045,0,.90,.15,.06]],head:[['REFILL',200,G,.4],['+1 REP',180,Y,2.0]],f:t=>battery(lerp(.12,1,seg(t,.4,2.0)),t,2.99)},
 {bg:'hot',show:'',cam:[[0,3,0,.95,.1],[0,3,0,.75,-.1]],head:[['MORE WORK',150,'#fff'],['= MUSCLE',170,Y,.7],['NOT A STEROID',130,G,2.4]],f:t=>fibres(t,.10*Math.max(0,Math.sin(t*5))+.25*seg(t,.3,2))},
 {bg:'aqua',show:'',cam:[[0,3,0,.95,-.2],[0,3,0,.72,.05]],head:[['THE SCALE GOES UP?',100],['WATER',210,B,1.8],['INSIDE YOUR MUSCLES',90,'#fff',3.0]],f:t=>{const k=seg(t,1.5,4);fibres(t,.32*k);X.wat.visible=true;for(let i=0;i<110;i++){const u=(t*.5+rnd(i))%1,a=rnd(i+1)*6.28,r=lerp(.42,.10,u);X.wat.put(i,(rnd(i+2)-.5)*.42,3+r*Math.cos(a)*1.3,r*Math.sin(a)+.05,2.4*Math.sin(Math.PI*u))}}},
 {bg:'violet',show:'skin bone:v jaw:v eyes brain',cam:[[0,1.60,0,.85,.5],[0,1.62,0,.62,.2,.05]],head:[['HAIR LOSS?',160,Y],['MOST EVIDENCE:',90,'#fff',1.0],['NO LINK',170,G,1.5]],f:t=>{}},
 {bg:'hot',show:'skin bone:v kidney artery:v vein:v',cutY:.8,cam:[[0,1.13,0,.80,.35],[0,1.11,-.01,.48,-.05]],head:[['KIDNEYS',160,Y],['HEALTHY: NO DAMAGE',96,G,1.6],['PROBLEM? ASK A DOCTOR',86,R,3.9]],f:t=>{look('kidney',{op:1.1+.25*Math.sin(t*5)});flow(X.red,70,curve([[0,1.22,-.01],[.01,1.13,-.01],[.055,1.11,-.01],[.01,1.10,.0],[0,1.03,.0]]),t,{sp:.4,r:.006,s:.8})}},
 {bg:'sun',lights:1,show:TR,cutY:.4,cam:[[.20,1.08,0,1.6,.35,.02],[.15,1.12,0,1.9,.1,.03]],head:[['A SPARE BATTERY',116,G],['YOU STILL LIFT',134,Y,2.0]],f:t=>{flex(t,.9);dumbbells(0,t)}},
]);export const draw=e.draw,bg=e.bg,back=e.back;
