import {episode,EAT,GUT,Gp,C,look,milk,cookie,many,prop,deep,heart,beat,clockHud,red,show,tag,seg,ease,lerp,clamp,rnd,THREE,V3,curve,text,c2,W,H,CX,Y,R,G,B,O,P} from '/kit.js';
const SANTA='skin bone:v jaw:v eyes hat beard',BODY='skin bone jaw eyes artery vein ventricle atria coronary hat beard',HRT='artery vein ventricle atria coronary';
let fill,dr,ck=[],gls,adr,sug,HV;
function setup(){gls=[0,1].map(i=>prop('m'+i,milk()));ck=[...Array(7)].map((_,i)=>prop('c'+i,cookie()));
 const g=Gp.stomach.children[0].geometry,m=new THREE.Mesh(g,new THREE.ShaderMaterial({uniforms:{lv:{value:0},t:{value:0}},side:THREE.DoubleSide,vertexShader:'varying vec3 q,n;void main(){q=position;n=normalize(normalMatrix*normal);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'uniform float lv,t;varying vec3 q,n;void main(){float y=1.118+lv*.118+.0016*sin(q.x*160.+t*5.);if(q.y>y)discard;float e=smoothstep(.006,0.,y-q.y);float l=.62+.3*max(0.,dot(normalize(n),normalize(vec3(-.5,.7,.6))));gl_FragColor=vec4(gl_FrontFacing?vec3(.93,.96,1.)*l+e*.25:vec3(1.),1.);}'}));
 fill=new THREE.Group();m.position.copy(C.stomach).negate();fill.add(m);fill.userData.layer=2;prop('fill',fill);fill.mat=m.material;
 dr=prop('dr',many(60,new THREE.IcosahedronGeometry(.0055,2),0xf4f8ff,{rim:0xffffff,op:.95}));adr=prop('adr',many(90,new THREE.IcosahedronGeometry(.0042,1),0xffd62e,{rim:0xfff6b0}));sug=prop('sug',many(90,new THREE.BoxGeometry(.006,.006,.006),0xffffff,{rim:0xffd0e0}))}
const stom=(sc,lv,t)=>{Gp.stomach.scale.setScalar(sc);fill.visible=lv>0;fill.position.copy(C.stomach);fill.scale.setScalar(sc*.955);fill.mat.uniforms.lv.value=lv;fill.mat.uniforms.t.value=t};
const S0=.72,vol=v=>S0*Math.cbrt(Math.max(.5,v)/.5);
const pour=t=>{dr.visible=true;for(let i=0;i<60;i++){const p=EAT.getPointAt(lerp(.05,.99,(t*.55+i/60)%1));dr.put(i,p.x+(rnd(i)-.5)*.004,p.y,p.z,.75+.5*rnd(i+9))}};
const sip=t=>{const q=seg(t,.1,.7),g=gls[0];g.visible=true;g.position.set(0,lerp(1.50,1.56,q),lerp(.24,.15,q));g.rotation.set(lerp(0,-1.25,q),0,0);g.scale.setScalar(.85)};
const V1=curve([[.05,1.165,-.02],[.02,1.18,-.03],[.012,1.24,-.02],[.018,1.30,.01],[.01,1.37,.02],[.02,1.42,.01],[.03,1.5,.005]]),V2=curve([[-.045,1.15,-.012],[-.012,1.17,-.02],[-.015,1.24,0],[-.02,1.31,.01],[-.02,1.38,.01],[-.06,1.40,.0],[-.13,1.38,-.01]]);
const flow=(m,t,k=1)=>{m.visible=true;for(let i=0;i<90;i++){const c=i%2?V1:V2,u=(t*.35+rnd(i))%1,p=c.getPointAt(u),r=.012*(.4+u);m.put(i,p.x+(rnd(i+3)-.5)*r*2,p.y+(rnd(i+5)-.5)*r,p.z+.02+(rnd(i+7)-.5)*r,k*(.7+.6*rnd(i)),t*2+i,i)}};
const cookies=(t,n=7,sp=.5)=>ck.slice(0,n).forEach((c,i)=>{const u=(t*sp+i/n)%1;c.visible=true;c.position.set(lerp((i%2?-.26:.26),0,u),lerp(1.50,1.54,u)+.07*Math.sin(Math.PI*u),lerp(.28,.12,u));c.rotation.set(1.2+t*2,i,t*3);c.scale.setScalar(lerp(1.35,.5,u))});
const shiver=(t,a=1)=>{look('muscle',{jit:.0035*a});for(const k of['muscle','bone','skin'])Gp[k].position.x+=.0016*a*Math.sin(t*61)};
const bac=(v,col)=>text(v,CX,H*.5,190,{col});
const e=episode([
 // The job
 {lights:1,snow:.2,show:SANTA+' stomach:v ventricle atria',cam:[[0,1.50,0,1.75,.6,.05],[0,1.49,0,1.45,.25,.05]],head:[["SANTA'S JOB",150,R,.7],['FOR ONE NIGHT',84,'#fff',2.0]],f:(t,d,p,T)=>heart(T,70)},
 {lights:1,snow:.2,show:BODY,cam:[[0,1.50,0,1.45,-.3,.04],[0,1.48,0,1.3,.1,.04]],head:[['STILL A',90,'#fff',2.2],['HUMAN BODY',130,Y,2.4]],f:(t,d,p,T)=>heart(T,72)},
 {lights:1,snow:.3,show:BODY+' stomach brain',cam:[[0,1.48,0,1.5,.5,.04],[0,1.47,0,1.35,-.2,.04]],head:[['THE COLD?',110,B,4.6],['THE COOKIES?',110,O,5.9]],f:(t,d,p,T)=>heart(T,72)},
 {snow:.4,show:SANTA,cam:[[0,1.55,0,1.4,-.4,.05],[0,1.52,0,1.6,.1,.05]],head:[[t=>Math.round(132e6*ease((t-3.2)/2.2)).toLocaleString('en-US'),150,Y,3.1],['HOMES',100,'#fff',3.4],['31 HOURS',130,R,7.2]]},
 // Takeoff
 {bg:'red',snow:1.2,show:'skin bone:v kidney adrenal',cutY:.9,cam:[[0,1.25,0,1.3,.4],[0,1.15,-.01,.45,.15]],head:[['YOUR ALARM',120,Y,2.2]],tag:[[[.05,1.165,-.025],'ADRENAL GLANDS',120,-210,2.6,Y]],f:(t)=>{const k=1+.12*Math.sin(t*9);Gp.adrenal.scale.setScalar(seg(t,2,2.4)>0?k:1)}},
 {bg:'red',snow:1.5,show:BODY+' adrenal kidney',cutY:.95,cam:[[0,1.30,0,1.0,.3],[.01,1.32,0,.75,-.05]],head:[['ADRENALINE',130,Y],['HEART: FASTER',84,R,2.0],['BREATHING: FASTER',84,B,3.6],['SUGAR + FAT: UP',84,O,5.4]],f:(t,d,p,T)=>{heart(T,lerp(80,130,1));flow(adr,t)}},
 {bg:'red',snow:1,show:BODY,cam:[[.01,1.35,0,.8,.1],[0,1.48,0,1.35,-.2,.04]],head:[['ANCIENT ALARM',110,Y],['USED FOR PARKING',90,'#fff',3.6]],f:(t,d,p,T)=>heart(T,120)},
 // The cold
 {bg:'ice',snow:4,show:'skin bone:v jaw:v eyes hat beard',cam:[[0,1.60,0,1.0,.7,.02],[0,1.59,0,.85,.35,.02]],head:[['COLD',150,B],['+ WIND',150,'#fff',2.6]]},
 {bg:'ice',snow:4,show:'skin bone:v jaw:v eyes hat beard',cam:[[0,1.59,0,.85,.35,.02],[0,1.59,0,.7,.15,.02]],head:[['WIND CHILL',84],['−28°',220,B,2.4],['10 TO 30 MINUTES',96,Y,5.6]]},
 {bg:'ice',snow:6,show:'skin bone:v jaw:v eyes hat beard',cam:[[0,1.59,0,.7,.15,.02],[0,1.59,0,.6,-.1,.02]],head:[['WIND CHILL',84],['−55°',220,B,.5],['UNDER 2 MINUTES',96,R,2.6]],f:t=>{const k=seg(t,1,3);look('skin',{col:new THREE.Color(0x2f8cff).lerp(new THREE.Color(0xe8f6ff),k)})}},
 {bg:'ice',snow:2,show:'skin bone:v '+HRT+' handv brain:v jaw:v',cutY:.6,cam:[[0,1.15,0,2.1,.25],[0,1.25,0,1.85,0]],head:[['HANDS + FEET',96,B,1.8],['LESS BLOOD',96,B,2.4],['HEART + BRAIN',96,R,5.0],['STAY WARM',96,R,5.6]],f:(t,d,p,T)=>{heart(T,85);const k=seg(t,1.8,4);look('handv',{col:new THREE.Color(0xff3a44).lerp(new THREE.Color(0x3a70c0),k),op:lerp(1.2,.45,k)})}},
 {bg:'ice',snow:1,show:'skin bone handv',cutY:.3,cam:[[.26,.80,.05,.62,.5],[.265,.79,.05,.45,.15]],head:[['STIFF FINGERS',120,B,1.2],['GOOD LUCK',84,'#fff',4.0],['WITH THE RIBBONS',84,'#fff',4.3]],f:t=>look('handv',{col:0x4f86d8,op:.6})},
 {bg:'ice',snow:3,show:'skin bone muscle jaw eyes hat beard',cutY:.8,cam:[[0,1.40,0,1.7,.4,.03],[0,1.40,0,1.45,.05,.03]],head:[['SHIVERING',140,B],['2 TO 5× THE HEAT',100,O,3.2]],f:t=>{shiver(t);look('muscle',{col:new THREE.Color(0xb8383f).lerp(new THREE.Color(0xff6a20),seg(t,3,5))})}},
 {bg:'ice',snow:2,show:SANTA,cutY:.7,cam:[[0,1.42,0,1.9,-.3,.03],[0,1.45,0,1.6,.2,.03]],head:[['COVER UP',150,R]],f:t=>{const k=seg(t,.6,1.6);look('skin',{col:new THREE.Color(0x2f8cff).lerp(new THREE.Color(0xff3038),k),op:lerp(.7,1.0,k)})}},
 // Milk and cookies
 {lights:1,show:SANTA+' esophagus:v stomach:v',cam:[[0,1.50,0,1.5,.35,.05],[0,1.46,0,1.35,.15,.05]],head:[['HOUSE NO. 1',140,Y]],f:t=>{stom(S0,.1+.08*t,t);sip(t);pour(t);cookies(t,4,.4)}},
 {show:'skin bone:v stomach:v esophagus:v',cam:[[.02,1.22,.02,.8,.35],[.03,1.18,.03,.52,.15]],head:[['EMPTY',130,Y],['½ LITER',130,'#fff',1.4],['ABOUT A SODA CAN',76,O,4.4]],f:t=>stom(S0,0,t)},
 {lights:1,show:'skin bone:v stomach:v esophagus:v',cam:[[.03,1.18,.03,.55,.1],[.03,1.18,.03,.62,-.25]],head:[['BIG MEAL',130,O],['2 LITERS',160,R,4.4]],f:(t,d)=>{const k=ease((t-1)/(d-2.2));stom(vol(lerp(.5,2,k)),.25+.68*k,t);pour(t)}},
 {lights:1,show:SANTA+' esophagus:v stomach:v',cam:[[0,1.46,0,1.45,.3,.05],[0,1.40,0,1.25,.1,.05]],head:[[t=>'HOUSE '+Math.max(1,Math.min(8,Math.ceil((t-2.4)*2))),150,Y],[t=>(Math.max(1,Math.min(8,Math.ceil((t-2.4)*2)))*.25).toFixed(2)+' L OF MILK',100]],f:t=>{const n=clamp((t-2.4)*2,0,8);stom(vol(Math.max(.5,n*.25)),.25+n*.085,t);if(t>2)pour(t);sip(t%.5+.4)}},
 {bg:'purple',show:'skin bone:v stomach:v pancreas duod:v liver:v',cam:[[0,1.16,.02,.75,.3],[.01,1.13,.03,.5,.05]],head:[['SUGAR IN',110,P],['INSULIN OUT',110,Y,3.0]],tag:[[[.03,1.125,.03],'PANCREAS',190,190,2.6,Y]],f:t=>{stom(vol(2),.93,t);sug.visible=true;for(let i=0;i<90;i++){const a=rnd(i)*6.28,r=.05+.13*((rnd(i+4)+t*.12)%1);sug.put(i,Math.cos(a)*r+.01,1.13+Math.sin(a)*r*.8,.06+.05*rnd(i+8),.8,t+i,i)}if(t>2.8){adr.visible=true;for(let i=0;i<90;i++){const u=((t-2.8)*.4+rnd(i))%1,a=rnd(i+2)*6.28;adr.put(i,.012+Math.cos(a)*u*.16,1.12+Math.sin(a)*u*.12,.05+.06*u,(1-u)*1.1)}}}},
 {lights:1,show:SANTA+' esophagus:v stomach:v',cam:[[0,1.47,0,1.35,-.2,.05],[0,1.42,0,1.25,.15,.05]],head:[['ANOTHER HOUSE',110,Y],['ANOTHER PLATE',110,O,1.5],['TOO FAST',150,R,4.2]],f:t=>{stom(vol(2.2)+.02*Math.sin(t*6),.95,t);cookies(t,7,.6)}},
 // 24 hours awake
 {bg:'purple',snow:.4,show:SANTA+' brain',cam:[[0,1.60,0,1.2,.5,.04],[0,1.60,0,.9,.2,.04]],head:[['THE REAL PROBLEM',100,R]],f:()=>{}},
 {bg:'purple',show:'skin bone:v jaw:v eyes brain',cam:[[0,1.60,0,.9,.3],[0,1.61,0,.75,0]],head:[['17 HOURS AWAKE',100,Y],['LIKE 0.05%',140,O,4.4],['BLOOD ALCOHOL',80,'#fff',4.7]],f:t=>{look('brain',{op:.9+.1*Math.sin(t*3)});Gp.brain.rotation.z=.02*Math.sin(t*1.5)}},
 {bg:'red',show:'skin bone:v jaw:v eyes brain',cam:[[0,1.61,0,.75,0],[0,1.61,0,.62,-.25]],head:[['24 HOURS AWAKE',100,Y],['LIKE 0.10%',150,R,1.9],['OVER THE LIMIT',90,'#fff',4.8]],f:t=>{Gp.brain.rotation.z=.05*Math.sin(t*1.7);look('brain',{op:.8})}},
 {snow:2.5,show:BODY,cam:[[0,1.48,0,1.5,.5,.04],[0,1.48,0,1.7,.1,.04]],head:[['7 HOURS LEFT',130,Y],['NO SEAT BELT',110,R,3.2]],f:(t,d,p,T)=>{heart(T,95);Gp.skin.rotation.z=0}},
 {bg:'purple',show:'skin bone:v jaw:v eyes brain',cam:[[0,1.61,0,.7,-.3],[0,1.61,0,.6,.15]],head:[['MICROSLEEPS',120,P,4.2],['A FEW SECONDS LONG',76,'#fff',4.8]],f:t=>{const off=Math.sin(t*1.9)>.35;look('brain',{op:off?.18:1.05});look('eyes',{op:off?.1:.8})}},
 {bg:'red',lights:1,show:BODY+' brain:v',cam:[[0,1.50,0,1.3,.2,.04],[0,1.58,0,.95,0,.04]],head:[['NOT THE COLD',90,B,1.6],['NOT THE COOKIES',90,O,2.7],['MISSING SLEEP',140,R,4.2]],f:(t,d,p,T)=>{heart(T,80)}},
 // What time is it
 {snow:1,show:'skin bone:v jaw:v eyes brain:v hypo thal:v',cam:[[0,1.60,0,.9,1.2],[0,1.61,0,.55,.9]],tag:[[[0,1.62,0],'BODY CLOCK',210,-230,1.2,Y]],f:t=>()=>{const h=(18+t*9)%24;clockHud(Math.floor(h),Math.floor(h%1*60),CX,H*.5,150,Y)}},
 {show:'skin bone:v jaw:v eyes brain:v hypo',cam:[[0,1.61,0,.55,.9],[0,1.61,0,.5,.6]],head:[['ABOUT 1 HOUR',130,Y,2.0],['PER DAY',110,'#fff',2.4],['JET LAG TAKES DAYS',76,B,4.4]]},
 {lights:1,snow:.4,show:SANTA+' brain:v hypo',cam:[[0,1.60,0,.9,.6,.03],[0,1.57,0,1.2,.1,.04]],head:[['LUCKY TWIST',120,G],['BACK WHERE',84,'#fff',2.6],['YOU STARTED',84,'#fff',2.9]]},
 // Christmas morning
 {bg:'gold',lights:1,show:BODY+' handv',cutY:.6,cam:[[0,1.28,0,2.0,-.2],[0,1.30,0,1.7,.15]],head:[['HOME',170,Y],['BLOOD FLOWS BACK',84,R,4.6]],f:(t,d,p,T)=>{heart(T,66);const k=seg(t,4,6);look('handv',{col:new THREE.Color(0x3a70c0).lerp(new THREE.Color(0xff3a44),k),op:lerp(.5,1.3,k)})}},
 {bg:'gold',show:'skin bone:v stomach:v duod:v sbowel:v colon:v',cutY:.75,cam:[[0,1.10,.02,1.05,.25],[0,1.05,.02,.85,-.1]],head:[['STILL ON THE ROAD',90],['ABOUT 2 DAYS',140,Y,3.4]],f:t=>{stom(vol(1.4),.6,t);dr.visible=true;for(let i=0;i<60;i++){const p=GUT.getPointAt((t*.04+i/60)%1);dr.put(i,p.x,p.y,p.z,.8)}}},
 {bg:'purple',show:SANTA+' brain',cam:[[0,1.60,0,.95,-.2,.04],[0,1.61,0,.75,.05,.04]],head:[['SLEEP',220,B,1.6]],f:t=>{look('brain',{col:new THREE.Color(0xff8fb0).lerp(new THREE.Color(0x6a8cff),seg(t,1.5,3)),op:.8+.15*Math.sin(t*1.6)});look('eyes',{op:lerp(.8,.05,seg(t,2,3))})}},
 {bg:'gold',lights:1,snow:.2,show:SANTA+' ventricle atria',cam:[[0,1.50,0,1.5,.4,.05],[0,1.48,0,1.3,.1,.05]],head:[["SANTA'S HELPERS",100,R,1.2],['LET THEM SLEEP IN',90,Y,5.6]],f:(t,d,p,T)=>heart(T,62)},
 {bg:'gold',lights:1,snow:.2,show:BODY,cam:[[0,1.48,0,1.4,.1,.05],[0,1.50,0,1.65,-.2,.05]],head:[['MERRY',170,R],['CHRISTMAS',170,G]],f:(t,d,p,T)=>heart(T,64)},
]);
export {setup};export const draw=e.draw,bg=e.bg,back=e.back;
