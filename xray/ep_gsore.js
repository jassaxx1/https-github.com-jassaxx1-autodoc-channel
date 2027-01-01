import {episode,Gp,C,look,heart,red,text,c2,seg,ease,lerp,clamp,rnd,W,H,Y,R,G,B,O,P,curve} from '/kit.js';
import {setup,J,N,X,dumbbells,fibres,damage,flow,walking,cells} from '/gym.js';
export {setup};
const TR='skin bone:v muscle',BD=TR+' jaw:v eyes ventricle atria';
const flex=(t,a=.6)=>look('muscle',{op:.95+a*Math.max(0,Math.sin(t*5))});
const hurt=(t,k)=>{look('muscle',{op:1+.6*k*Math.abs(Math.sin(t*6)),col:0xff3a2a,rim:0xffc060})};
const DAY=['DAY 1','DAY 2','DAY 3'];
const e=episode([
 {bg:'hot',show:BD,cutY:.2,cam:[[0,1.1,0,2.0,.35,.03],[0,1.12,0,1.55,.1,.02]],head:[['FIRST WORKOUT',118],['2 DAYS LATER...',118,Y,1.1],['OUCH',210,R,2.0]],f:(t,d,p,T)=>{if(t>1.1)hurt(t,1);else flex(t);if(t>1.9)red(.28*Math.abs(Math.sin(t*6)))}},
 {bg:'sun',lights:1,show:BD,cutY:.4,cam:[[.13,1.12,0,1.95,-.35,.03],[.17,1.10,0,1.65,.1,.02]],head:[['YOU FEEL FINE',130,G,.8]],f:(t,d,p,T)=>{heart(T,130,1.4);flex(t,.4);dumbbells(0,t)}},
 {bg:'violet',show:'',cam:[[0,3,0,1.05,.2],[0,3,0,.66,-.05]],head:[['MUSCLE FIBERS',134,'#fff',.6],['TINY DAMAGE',150,Y,2.0]],f:t=>{fibres(t,.06*Math.sin(t*4));damage(Math.round(160*seg(t,1.4,3.2)),t)}},
 {bg:'hot',show:'',cam:[[0,3,0,.95,-.2],[0,3,0,.85,.1]],head:[['LOWERING',180,Y,.3],['STRETCH + PULL',120,'#fff',2.0]],f:t=>{const k=seg(t,.6,3.8);fibres(t,lerp(.22,-.16,k));damage(Math.round(140*k),t)}},
 {bg:'lime',show:TR,cutY:.3,cam:[[0,1.1,0,1.45,.4],[0,1.0,0,1.25,.1]],head:[['LACTIC ACID?',134,'#fff'],['NOPE',230,G,.7],['GONE IN ~1 HOUR',110,Y,2.6]],f:t=>{const n=Math.round(80*(1-seg(t,1.6,4)));flex(t,.2);for(const[m,s]of[[X.grn,1],[N.co,-1]]){flow(m,n,curve([[s*.09,.55,.05],[s*.09,.75,.06],[s*.07,.95,.04],[s*.03,1.15,.02],[s*.02,1.3,.01]]),t,{sp:.2,r:.03,s:1.5})}}},
 {bg:'violet',show:'',cam:[[0,3,0,.85,.15],[0,3,0,.68,-.1]],head:[['WHY THE DELAY?',124],['NOT FULLY KNOWN',110,Y,1.2],['INFLAMMATION?',130,R,3.2]],f:t=>{fibres(t,.22*seg(t,2.6,5));damage(150,t,1);const k=seg(t,2.4,4.6);X.red.visible=true;for(let i=0;i<80;i++){const a=rnd(i)*6.28,u=(t*.5+rnd(i+1))%1,r=lerp(.45,.17,u);X.red.put(i,(rnd(i+2)-.5)*.4,3+r*Math.cos(a)*1.2,r*Math.sin(a)+.05,2.8*k*Math.sin(Math.PI*u))}if(k>.3)red(.2*k)}},
 {bg:'hot',show:BD,cutY:-.5,cam:[[0,.96,0,3.4,.75,.03],[0,.90,0,2.9,.95,.03]],head:[[t=>DAY[Math.min(2,Math.floor(t/.85))],210,Y],['PEAK SORENESS',124,R,1.7]],f:(t,d,p,T)=>{heart(T,90,1.2);walking(T,.45,3.2);hurt(t,lerp(.3,1.2,seg(t,0,2)));red(.2*Math.abs(Math.sin(t*5))*seg(t,.8,2))}},
 {bg:'lime',show:'',cam:[[0,3,0,.80,-.15],[0,3,0,.95,.1]],head:[['THEY ADAPT',160,G,1.4],['HURTS LESS NEXT TIME',94,'#fff',3.2]],f:t=>{const k=seg(t,1.2,3.6);damage(0,t);fibres(t,.26*k+.05*Math.sin(t*4));damage(Math.round(130*(1-k)),t)}},
 {bg:'aqua',lights:1,show:BD,cutY:-.5,cam:[[0,1.0,0,3.6,.9,.03],[0,1.02,0,3.1,.7,.03]],head:[['EASY MOVEMENT',124,'#fff'],['LIGHT, NOT ZERO',124,G,1.4]],f:(t,d,p,T)=>{heart(T,95,1.3);walking(T,.9,5)}},
 {bg:'hot',show:'skin bone:v muscle:v kidney ventricle atria',cutY:.6,cam:[[0,1.15,0,1.2,.25],[0,1.12,0,.90,0]],head:[['SEVERE PAIN?',124,R],['DARK BROWN PEE?',116,O,1.2],['GET MEDICAL HELP',112,Y,3.4]],f:(t,d,p,T)=>{heart(T,110,1.3);look('kidney',{op:1.1+.4*Math.sin(t*6)});red(.25*Math.abs(Math.sin(t*4)))}},
]);export const draw=e.draw,bg=e.bg,back=e.back;
