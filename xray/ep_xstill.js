import {episode,EAT,GUT,COLON,Gp,C,look,seg,ease,lerp,clamp,rnd,THREE,text,c2,W,Y,R,G,B,O,P} from '/kit.js';
import {setup as gs,X,S0,vol,along,inOrg,feed,bite,plate,churn,swell} from '/gut.js';
export const setup=gs;const GT='skin bone:v stomach:v duod:v sbowel:v colon:v esophagus:v';
const inC=(t,n=80,o={})=>along(X.food,n,COLON,t,{sp:.012,r:.012,s:1.6,a:0,b:.8,...o});
const e=episode([
 {lights:1,bg:'red',show:GT+' jaw:v eyes hat',cutY:.72,cam:[[0,1.40,0,2.5,.25,.03],[0,1.30,0,2.1,0,.02]],head:[['CHRISTMAS IS OVER',100,'#fff'],['STILL INSIDE YOU',112,R,1.7]],f:t=>{X.stom(S0,0,t);inC(t);look('colon',{op:.9+.3*Math.sin(t*5)})}},
 {bg:'blue',show:GT,cutY:.72,cam:[[0,1.25,0,1.8,-.5],[0,1.18,0,1.3,-.1]],head:[['RIGHT NOW',160,Y]],f:t=>X.stom(S0,0,t)},
 {bg:'blue',show:'skin bone:v stomach:v esophagus:v duod:v',cam:[[.03,1.2,.02,.75,-.1],[.03,1.18,.03,.55,.2]],head:[['STOMACH?',130,'#fff'],['EMPTY',170,B,1.6]],f:t=>X.stom(S0,.25*(1-seg(t,.3,1.8)),t)},
 {bg:'gold',show:'skin bone:v stomach:v duod:v sbowel:v',cutY:.8,cam:[[0,1.08,.02,.9,.3],[0,1.03,.02,.78,-.1]],head:[['22 FEET',180,Y,.8],['SMALL INTESTINE',92,'#fff',1.4]],f:t=>{X.stom(S0,0,t);along(X.food,110,GUT,t,{sp:.08,r:.005,s:1.1});swell('sbowel',t)}},
 {bg:'gold',show:'skin bone:v stomach:v duod:v sbowel:v',cutY:.8,cam:[[0,1.03,.02,.78,-.1],[0,1.03,.02,.85,.15]],head:[['ALL DONE IN',96],['~6 HOURS',170,Y,.5]],f:t=>{X.stom(S0,0,t);along(X.food,60,GUT,t,{sp:.10,a:.5,r:.005})}},
 {bg:'red',show:'skin bone:v sbowel:v colon:v',cutY:.7,cam:[[0,1.06,.02,1.25,.2],[0,1.02,.02,.95,-.05]],head:[['LARGE INTESTINE',104,O,.8],['DINNER IS HERE',112,R,3.0]],f:t=>{look('sbowel',{op:.3});look('colon',{op:1+.25*Math.sin(t*6)});inC(t,90)}},
 {bg:'blue',show:'skin bone:v colon:v',cutY:.7,cam:[[0,1.03,.02,1.0,.35],[0,1.03,.02,.9,.05]],head:[['36 TO 48',170,Y],['HOURS',150]],f:t=>inC(t,90)},
 {bg:'blue',show:'skin bone:v colon:v',cutY:.7,cam:[[-.05,1.04,.02,.7,-.4],[-.03,1.04,.02,.6,-.1]],head:[['WATER OUT',140,B]],f:t=>{inC(t,70);X.wat.visible=true;for(let i=0;i<110;i++){const p=COLON.getPointAt(rnd(i)*.8),u=(t*.5+rnd(i+1))%1,a=rnd(i+3)*6.28,r=.012+.05*u;X.wat.put(i,p.x+Math.cos(a)*r,p.y+Math.sin(a)*r,p.z+.02*u,(1-u)*1.1)}}},
 {bg:'green',show:'skin bone:v colon:v',cutY:.7,cam:[[0,1.04,.02,.85,.3],[0,1.03,.02,.75,-.05]],head:[['BACTERIA EAT',120,P],['= GAS',160,G,2.0],['BLAME THE SPROUTS',88,Y,3.6]],f:t=>{along(X.bac,190,COLON,t,{sp:.012,r:.012,s:.9});[2,5].forEach((k,j)=>{const o=X.items[k];o.visible=true;const p=COLON.getPointAt(j?.62:.28);o.position.set(p.x,p.y,p.z+.015);o.scale.setScalar(1+.1*Math.sin(t*4));o.rotation.y=t});if(t>1.6){X.gas.visible=true;for(let i=0;i<40;i++){const u=(t*.3+rnd(i))%1,p=COLON.getPointAt(rnd(i+1)*.9);X.gas.put(i,p.x+.01*Math.sin(t*3+i),p.y+.07*u,p.z+.03,u*(1-u)*4*.9)}}}},
 {bg:'gold',show:GT,cutY:.65,cam:[[0,1.10,0,1.5,-.2],[0,1.06,0,1.35,.1]],head:[['ABOUT',100],['2 DAYS',220,Y,1.6]],f:t=>{X.stom(S0,0,t);along(X.food,60,COLON,t,{sp:.05,r:.011,s:1.5,a:.3})}},
 {lights:1,bg:'red',show:GT+' jaw:v eyes hat',cutY:.72,cam:[[0,1.34,0,2.3,.1,.02],[0,1.42,0,2.6,.3,.03]],head:[['SEND THIS TO',96],['THE THIRDS EATER',130,Y,.5]],f:t=>{X.stom(S0,0,t);inC(t)}},
]);export const draw=e.draw,bg=e.bg,back=e.back;
