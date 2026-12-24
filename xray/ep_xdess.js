import {episode,EAT,Gp,C,look,cookie,many,prop,head,seg,ease,lerp,clamp,rnd,THREE,V3,text,c2,W,H,Y,R,G,B,O,P,show,solid} from '/kit.js';
import {fillFor,pie,course} from '/food.js';
const HD='skin bone:v jaw:v eyes brain:v hypo',HY=[0,1.618,0];
let op,sug,stom,pi,cs;
function setup(){stom=fillFor(0xd98a4a);pi=prop('pie',pie());cs=course().map((c,i)=>prop('cs'+i,c));op=prop('op',many(90,new THREE.IcosahedronGeometry(.0032,1),0xffd62e,{rim:0xfff6b0}));sug=prop('sug',many(70,new THREE.BoxGeometry(.008,.008,.008),0xffffff,{rim:0xffc0e0}))}
const burst=(t,k=1)=>{op.visible=true;for(let i=0;i<90;i++){const u=(t*.45+rnd(i))%1,a=rnd(i+2)*6.283,b=Math.acos(2*rnd(i+5)-1);op.put(i,HY[0]+Math.sin(b)*Math.cos(a)*u*.075,HY[1]+Math.cos(b)*u*.06,HY[2]+Math.sin(b)*Math.sin(a)*u*.075,(1-u)*1.2*k)}};
const glow=(t,col=0xffd23a)=>{look('hypo',{col,rim:0xffffff,op:1.25+.35*Math.sin(t*9)});Gp.hypo.scale.setScalar(1.25+.12*Math.sin(t*9))};
const offer=(o,t,d,x0=.24)=>{const u=ease(t/d);o.visible=true;o.position.set(lerp(x0,0,u),lerp(1.44,1.49,u),lerp(.26,.20,u));o.rotation.set(.55,.5+t*.5,0)};
const sugars=(t)=>{sug.visible=true;for(let i=0;i<70;i++){const u=(t*.4+rnd(i))%1,p=EAT.getPointAt(lerp(.0,.985,u));sug.put(i,p.x+(rnd(i+3)-.5)*.007,p.y,p.z,.55,t*3+i,i)}};
const e=episode([
 {lights:1,bg:'gold',show:'skin bone:v jaw:v eyes esophagus:v stomach:v',cam:[[0,1.45,0,2.0,.35,.04],[0,1.46,0,1.75,.15,.04]],head:[["I'M STUFFED",130,R,0,2.0],[ (t)=>t>2.0?'...DESSERT?':'',150,P,2.0]],f:t=>{stom(1.17,.95,t);if(t>1.7)offer(pi,t-1.7,1.2)}},
 {bg:'purple',show:HD,cam:[[0,1.56,0,1.3,.4],[0,1.60,0,.8,.7]],head:[['NOT WILLPOWER',104],['YOUR BRAIN',150,Y,1.5]],f:t=>glow(t)},
 {bg:'purple',show:HD,dim:.4,cam:[[0,1.60,0,.75,1.1],[0,1.615,0,.36,1.35]],head:[['"STOP"',170,R,1.7],['"YOU ARE FULL"',100,'#fff',2.5]],f:t=>glow(t,0xff4050)},
 {bg:'blue',show:'skin bone:v jaw:v eyes esophagus:v stomach:v',cam:[[0,1.42,0,1.6,.1,.03],[0,1.44,0,1.8,-.2,.03]],head:[['2025 STUDY',130,Y],['FULL MICE + SUGAR',92,'#fff',2.0],['(SHOWN IN A HUMAN)',54,B,2.3]],f:t=>{stom(1.17,.95,t);if(t>2.6)sugars(t)}},
 {bg:'gold',show:HD,dim:.4,cam:[[0,1.615,0,.36,1.35],[0,1.615,0,.27,1.1]],head:[['SAME CELLS',110],['NATURAL OPIOID',110,Y,1.8],['REWARD',160,G,3.6]],f:t=>{glow(t);if(t>1.4)burst(t,seg(t,1.4,2.2))}},
 {bg:'gold',lights:1,show:HD,cam:[[0,1.53,.04,1.35,.9],[0,1.55,.04,1.15,.7]],head:[['BEFORE THE',100],['FIRST BITE',150,Y,.5]],f:t=>{glow(t);burst(t);pi.visible=true;pi.position.set(.05,1.49,.27);pi.rotation.set(.5,t*.6,0)}},
 {bg:'purple',show:HD,cam:[[0,1.57,0,1.25,.3],[0,1.60,0,.8,.0]],head:[['HUMAN BRAIN SCANS',96],['SAME AREA',150,Y,1.9]],f:(t,d)=>{glow(t);return()=>{const y=lerp(560,1220,(t*.55)%1);c2.save();const g=c2.createLinearGradient(0,y-60,0,y+8);g.addColorStop(0,'rgba(120,220,255,0)');g.addColorStop(1,'rgba(160,240,255,.75)');c2.fillStyle=g;c2.fillRect(120,y-60,W-240,68);c2.restore()}}},
 {lights:1,show:'skin bone:v jaw:v eyes brain:v tongue',cam:[[0,1.55,0,1.4,.5,.03],[0,1.56,0,1.2,.2,.03]],head:[['SAME TASTE',110,B],['BORED',150,B,1.6,3.4],[t=>t>3.4?'NEW TASTE!':'',150,Y,3.4]],f:t=>{const n=t>3.2;look('brain',{op:n?.95:.35});const c=cs[n?3:0];c.visible=true;const u=n?ease((t-3.2)/.6):(t*.7)%1;c.position.set(lerp(.26,.02,n?u:u),lerp(1.44,1.50,u),lerp(.27,.19,u));c.rotation.set(.4,t,0);c.scale.setScalar(n?1.2:lerp(1,.6,u))}},
 {lights:1,bg:'gold',show:'skin bone:v jaw:v eyes esophagus:v stomach:v',cam:[[0,1.45,0,1.9,.2,.03],[0,1.45,0,1.7,-.05,.03]],head:[[t=>'+'+Math.round(60*seg(t,1.0,2.4))+'%',260,Y,.8],['MORE FOOD EATEN',86,'#fff',2.0]],f:(t,d)=>{stom(lerp(.8,1.17,seg(t,.5,3.6)),lerp(.4,.95,seg(t,.5,3.6)),t);cs.forEach((c,i)=>{const u=(t*.55-i*.25);if(u<0||u>1)return;c.visible=true;c.position.set(lerp(i%2?-.28:.28,0,u),lerp(1.44,1.53,u),lerp(.28,.14,u));c.rotation.set(.5,t*2,0);c.scale.setScalar(lerp(1.1,.35,u))})}},
 {bg:'purple',lights:1,show:HD+' esophagus:v stomach:v',cam:[[0,1.40,0,1.75,.2,.03],[0,1.58,0,1.0,.55,.02]],head:[['DESSERT STOMACH',100],['REAL',150,G,1.0],["IT'S IN YOUR HEAD",96,Y,2.3]],f:t=>{glow(t);burst(t);stom(1,.8,t)}},
 {bg:'gold',lights:1,show:'skin bone:v jaw:v eyes esophagus:v stomach:v',cam:[[0,1.46,0,1.75,-.1,.04],[0,1.45,0,2.0,.3,.04]],head:[['SEND THIS TO',96],['THE PIE THIEF',140,Y]],f:t=>{stom(1.17,.95,t);offer(pi,t,2.6,-.26)}},
]);
export {setup};export const draw=e.draw,bg=e.bg,back=e.back;
