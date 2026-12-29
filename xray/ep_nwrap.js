import {episode,EAT,Gp,C,look,heart,red,text,seg,ease,lerp,clamp,rnd,W,H,Y,R,G,B,O,P,curve} from '/kit.js';
import {brows} from '/trend.js';import {setup,N,X,cells,blink,stream} from '/ny.js';
export {setup};
const mil=(n,a,b,suf='M')=>t=>{const k=1-Math.pow(1-clamp((t-a)/b),3);return Math.round(n*k)+(k>.999?' '+suf:' '+suf)};
const BB='skin bone:v jaw:v eyes brain artery:v vein:v ventricle atria coronary airway:v';
const e=episode([
 {bg:'violet',lights:1,show:BB,cutY:.9,cam:[[0,1.42,0,1.55,.35,.03],[0,1.45,0,1.3,.05,.02]],head:[['YOUR BODY',120],['2026',250,Y,.35],['WRAPPED',170,P,.7]],f:(t,d,p,T)=>heart(T,96)},
 {bg:'hot',show:'skin ventricle atria coronary artery vein:v',cam:[[.03,1.30,.02,.52,.3],[.03,1.30,.02,.40,-.15]],head:[['HEARTBEATS',120],[mil(37,.5,1.7,'MILLION'),165,Y,.4],['0 DAYS OFF',120,R,3.2]],f:(t,d,p,T)=>{heart(T,110,1.5);red(.12)}},
 {bg:'hot',show:'skin ventricle atria artery vein',cutY:.9,cam:[[.02,1.34,0,.95,-.35],[.02,1.31,0,.72,.1]],head:[[mil(3,.3,1.2,'MILLION'),165,Y,.2],['LITERS OF BLOOD',112],['MORE THAN AN',84,'#fff',2.6],['OLYMPIC POOL',140,B,2.8]],f:(t,d,p,T)=>{heart(T,110,1.5);look('artery',{op:.9+.4*Math.abs(Math.sin(T*5.7))})}},
 {bg:'aqua',show:'skin airway eyes',cutY:.95,cam:[[0,1.36,0,.95,.3],[0,1.34,0,.80,-.1]],head:[['OVER',90],['7 MILLION',180,Y,.2],['BREATHS',150,'#fff',.6]],f:t=>{const b=.5+.5*Math.sin(t*3.6-1.5);Gp.airway.scale.set(1+.10*b,1+.05*b,1+.12*b);stream(N.co,70,curve([[.03,1.50,.34],[.01,1.53,.2],[0,1.55,.1],[0,1.52,.02],[0,1.46,.005],[0,1.36,-.01]]),(b),{sp:.5,r:.012,s:.7})}},
 {bg:'violet',show:'skin bone:v jaw:v lip eyes',cam:[[0,1.60,.02,.62,.2,.02],[0,1.60,.02,.42,0,.02]],head:[['5 MILLION',180,Y,.3],['BLINKS',170,'#fff',.6],['DID YOU BLINK?',112,P,2.4]],f:t=>{const u=(t%.95)/.95;look('eyes',{op:1.2});brows();blink(u<.12?u/.12:u<.3?1-(u-.12)/.18:0)}},
 {bg:'hot',show:'',lin:1,cam:[[0,3,0,.9,.05],[0,3,0,.75,-.05]],head:[['NUMBER 1',130,Y],['RED BLOOD CELLS',112,'#fff',.7],['2 MILLION',170,Y,2.0],['EVERY SECOND',130,R,3.4]],f:t=>cells(Math.round(lerp(24,170,seg(t,.8,3.5))),t,.30,.055)},
 {bg:'hot',lin:1,show:'',cam:[[0,3,0,.8,-.05],[0,3,0,.7,.1]],head:[[mil(75,.2,1.2,'TRILLION'),160,Y,.1],['IN ONE YEAR',130,'#fff',1.5]],f:t=>cells(260,t+3,.55,.05)},
 {bg:'violet',show:BB,cutY:.9,cam:[[0,1.47,0,1.35,-.35,.03],[0,1.50,0,1.05,.1,.02]],head:[[t=>t<2.1?'ASLEEP':t<2.95?'STRESSED':'ON YOUR PHONE',150,Y,1.35]],f:(t,d,p,T)=>{heart(T,t>2.1?130:62,1.3);look('brain',{op:t<2.1?.55:1.2})}},
 {bg:'sun',lights:1,show:'skin ventricle atria coronary artery vein:v',cam:[[.02,1.32,0,.72,.25],[.02,1.31,0,.55,0]],head:[['KEEP BEATING IN',100],['2027',270,Y,.8]],f:(t,d,p,T)=>heart(T,100,1.6)},
]);export const draw=e.draw,bg=e.bg,back=e.back;
