import {episode,loadBeats,hbeats,ecg,head,tag,clockHud,look,Gp,C,red,seg,lerp,clamp,text,c2,W,H,Y,R,G,B,O} from '/kit.js';
const BODY='skin bone jaw eyes artery vein ventricle atria coronary',HRT='artery vein ventricle atria coronary';
const E=(c)=>(t,d,p,T)=>{hbeats(T);return()=>ecg(T,1540,160,c)};
const e=episode([
 {bg:'red',lights:1,show:BODY,cam:[[0,1.41,0,1.2,-.3],[.02,1.315,0,.55,.2]],head:[['TONIGHT',190,R],['HEART ATTACKS SPIKE',84]],f:E(R)},
 {show:BODY,cam:[[0,1.36,0,1.0,.35],[0,1.34,0,.85,.1]],head:[[(t,d)=>Math.round(283*Math.min(1,t/1.6+.05))+',000',200,Y],['HEART ATTACKS STUDIED',76],['16 YEARS · SWEDEN',62,B,2.6]],f:E(B)},
 {bg:'red',lights:1,show:HRT,cam:[[.02,1.31,.02,.5,-.2],[.022,1.312,.02,.38,.2]],head:[['CHRISTMAS EVE',110],[t=>'+'+Math.round(37*seg(t,.7,1.9))+'%',240,R,.7]],f:E(R)},
 {show:BODY,cam:[[.01,1.36,0,.95,.3],[.01,1.35,0,.75,-.1]],f:(t,d,p,T)=>{hbeats(T);const k=seg(t,d*.62,d*.80);const h=lerp(8,22,k);return()=>{const n=k>.5;clockHud(Math.floor(h)>12?Math.floor(h)-12:Math.floor(h),Math.floor((h%1)*60),W/2,300,150,n?R:G);text(n?'PM · CHRISTMAS EVE':'AM · A NORMAL DAY',W/2,475,76,{col:n?R:G});ecg(T,1540,160,n?R:G)}}},
 {bg:'purple',show:'skin bone:v jaw:v eyes brain artery',cam:[[0,1.58,0,.95,.5],[0,1.60,0,.62,.15]],head:[['WHY?',160,Y],['STRESS',100,R,3.4],['ANGER',100,R,4.1],['GRIEF',100,R,4.8]],f:(t,d,p,T)=>{const v=hbeats(T);look('brain',{op:.85+.35*Math.max(0,v)})}},
 {bg:'red',show:HRT+' airway',cam:[[.02,1.31,.02,.44,-.35],[.022,1.312,.02,.34,.1]],head:[['FASTER',150,O],['HARDER',150,R,1.2],['NEEDS MORE OXYGEN',72,B,2.6]],f:E(O)},
 {show:BODY,cam:[[0,1.40,0,1.25,-.2],[0,1.38,0,1.05,.1]],head:[['HIGHEST RISE',84],['OVER 75',130,Y,.8],['DIABETES',110,O,2.5],['HEART DISEASE',110,R,3.5]],f:E(O)},
 {lights:1,show:BODY,cam:[[0,1.42,0,1.15,.25],[0,1.40,0,.95,0]],head:[['CHECK ON THEM',110,Y],['CHEST DISCOMFORT',84,R,2.5],['SHORT OF BREATH',84,R,3.7],['COLD SWEAT',84,R,4.7]],f:E(G)},
 {bg:'red',show:BODY,cam:[[.01,1.36,0,.9,-.1],[.01,1.33,0,.7,.15]],head:[['CALL EMERGENCY',112,R],["DON'T WAIT",120,'#fff',1.6]],f:E(R)},
 {lights:1,show:BODY,cam:[[0,1.40,0,1.0,.1],[0,1.41,0,1.2,-.3]],head:[['SEND THIS TO',100],['YOUR FAMILY',130,Y]],f:E(R)},
],{setup:()=>loadBeats('xeve')});
export const setup=()=>loadBeats('xeve'),draw=e.draw,bg=e.bg,back=e.back;
