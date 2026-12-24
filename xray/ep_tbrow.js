import {episode,Gp,C,look,prop,solid,many,seg,ease,lerp,clamp,rnd,THREE,W,H,Y,R,G,B,O,P,curve} from '/kit.js';
import {setup as ts,X,brows} from '/trend.js';
let dr;export const setup=()=>{ts();dr=prop('drop',many(90,new THREE.IcosahedronGeometry(.0034,2),0x4ab8ff,{rim:0xffffff}))};
const HD='skin bone:v jaw:v lip';const hop=(t,a)=>.0085*Math.max(0,Math.sin(clamp((t-a)/.38)*Math.PI));
const rain=(t,block)=>{dr.visible=true;for(let i=0;i<90;i++){const s=i%2?1:-1,x0=.006+.044*rnd(i),u=(t*.55+rnd(i+3))%1;let x=x0,y=lerp(1.695,1.55,u);const z0=y>1.66?.075-(y-1.66)*.45:.083;if(block&&y<1.636){const k=(1.636-y)/.086;x=x0+(.066-x0)*Math.min(1,k*2.2);y=1.636-.012*Math.min(1,k*2.2)-Math.max(0,k-.45)*.12}const z=z0-.9*x*x*2.6-Math.max(0,x-.035)*.45;dr.put(i,s*x,y,z+.004,1.1*Math.min(1,Math.max(0,(y-1.592)/.02)))}};
const e=episode([
 {bg:'purple',lights:1,show:HD+' eyes',cam:[[0,1.60,0,.95,.25,.02],[0,1.605,0,.72,0,.02]],head:[['NO EYES',130,B,.5,3.1],['NO EYEBROWS',130,O,3.1],['WHICH IS HARDER?',100,'#fff',4.6]],f:t=>{const e1=t<1.0?1:t<3.0?0:1;Gp.eyes.visible=e1>0;look('eyes',{op:1.2});brows(0,0,t<3.2?1:Math.max(0,1-seg(t,3.2,3.5)))}},
 {bg:'red',show:HD+' eyes',cam:[[0,1.605,0,.72,0,.02],[0,1.61,0,.55,.15,.02]],head:[['THE ANSWER',110],['NO EYEBROWS',136,R,2.3]],f:t=>{look('eyes',{op:1.2});brows(0,0,t<1.9?1:t<2.3?(Math.sin(t*40)>0?1:0):0)}},
 {bg:'blue',show:HD+' eyes',cam:[[0,1.612,.02,.55,.15],[0,1.615,.02,.42,0]],head:[['WHAT ARE',110],['THEY FOR?',150,Y]],f:t=>{look('eyes',{op:1.2});brows(.003*ease(t))}},
 {bg:'blue',show:HD+' eyes',cam:[[0,1.625,.02,.75,-.35,.05],[0,1.625,.02,.55,-.1,.05]],head:[['JOB 1',150,Y],['TINY GUTTERS',116,B,.8]],f:t=>{look('eyes',{op:1.2});brows();rain(t,1)}},
 {bg:'blue',show:HD+' eyes',cam:[[.02,1.615,.03,.45,-.1,.05],[.028,1.615,.04,.32,.2,.05]],head:[['SWEAT STAYS',116,B],['OUT OF YOUR EYES',100,'#fff',.9]],f:t=>{look('eyes',{op:1.2});brows();rain(t+4,1)}},
 {bg:'gold',lights:1,show:HD+' eyes',cam:[[0,1.605,0,.8,.2,.02],[0,1.61,0,.6,0,.02]],head:[['JOB 2: THEY TALK',108,Y],[t=>t<1.7?'ANGRY':t<2.35?'SURPRISED':'WORRIED',150,R,.95]],f:t=>{look('eyes',{op:1.2});const a=seg(t,.9,1.05)*(1-seg(t,1.6,1.75)),s=seg(t,1.65,1.8)*(1-seg(t,2.3,2.45)),w=seg(t,2.3,2.45);brows(.009*s-.002*a+.002*w,1.0*a-.9*w)}},
 {bg:'green',lights:1,show:HD+' eyes',cam:[[0,1.605,0,.8,-.3,.02],[0,1.61,0,.55,.05,.02]],head:[['SPOT A FRIEND',110],['EYEBROW FLASH',124,G,3.0]],f:t=>{look('eyes',{op:1.2});brows(hop(t,1.2)+hop(t,1.75)+hop(t,3.3)+hop(t,3.85)+hop(t,4.4))}},
 {bg:'red',show:'skin:v bone jaw eyes ridge',dim:.9,cam:[[0,1.605,0,.85,.9,.02],[0,1.615,0,.6,.55,.04]],head:[['OUR ANCIENT',104],['RELATIVES',104],['A RIDGE OF BONE',108,O,1.2]],f:t=>{look('skin',{op:.35})}},
 {bg:'purple',show:HD+' eyes',cam:[[0,1.61,0,.75,.6,.02],[0,1.61,0,.6,0,.02]],head:[['ONE IDEA',110],['FLATTER FOREHEAD',96,B,.8],['= MORE MOVES',120,Y,2.4]],f:t=>{look('eyes',{op:1.2});const k=seg(t,2,2.3);brows(k*.006*Math.sin(t*6),k*.6*Math.sin(t*3.2),1,{l:k*.006*Math.sin(t*6+1.6)})}},
 {bg:'gold',lights:1,show:HD+' eyes',cam:[[0,1.605,0,.65,0,.02],[0,1.60,0,.85,.2,.02]],head:[['SAY HELLO',130,G,1.0],["DON'T MOVE THEM",112,R,2.4]],f:t=>{look('eyes',{op:1.2});brows(t>1.2&&t<2.3?hop(t,1.4):0)}},
]);export const draw=e.draw,bg=e.bg,back=e.back;
