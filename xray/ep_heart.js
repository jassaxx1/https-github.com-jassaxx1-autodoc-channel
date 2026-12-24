import {makeBody,scene,camTo,callout,text,seg,ease,clamp,lerp,THREE,solid,project,c2,W,V3,rnd} from '/engine.js';
let b,beats,clot,parts=[];const C=[.025,1.302,.026];
export async function setup(){b=makeBody();scene.add(b.root);beats=[-2.5,-2.1,-1.35,-.9,-.4,...await (await fetch('/beats.json')).json()];
 for(const k of['ventricle','atria','coronary']){b.m[k].position.set(-C[0],-C[1],-C[2]);b.g[k].position.set(...C)}
 clot=new THREE.Group();for(let i=0;i<9;i++){const m=solid(new THREE.IcosahedronGeometry(.0045+.0025*rnd(i),2),0x6a0a18,{rim:0xff3050,base:1.2,layer:4});m.renderOrder=5;m.position.set((rnd(i+20)-.5)*.011,(rnd(i+40)-.5)*.011,(rnd(i+60)-.5)*.011);clot.add(m)}scene.add(clot)}
const kick=x=>x<0?0:Math.exp(-x*9)*Math.sin(Math.min(1,x*9)*Math.PI/2)*1.35;
function pulse(t){let a=0,v=0;for(const q of beats){if(q>t+.2||q<t-1)continue;a+=kick(t-q+.13);v+=kick(t-q)}return[a,v]}
const wild=i=>i==0||i==5||i==6||i==7;
function ecg(t,irregular,y,h,colr){ // moving trace; P wave only when the rhythm is normal
 const val=u=>{let s=0;for(const q of beats){const d=u-q;if(d<-.4||d>.55)continue;s+=1.0*Math.exp(-((d/.013)**2))-.22*Math.exp(-(((d+.028)/.012)**2))-.3*Math.exp(-(((d-.03)/.014)**2))+.24*Math.exp(-(((d-.24)/.045)**2));if(!irregular)s+=.14*Math.exp(-(((d+.15)/.026)**2))}
  if(irregular)s+=.045*Math.sin(u*52)+.035*Math.sin(u*71+1);return s};
 c2.save();c2.fillStyle='rgba(2,8,20,.72)';c2.beginPath();c2.roundRect(50,y-h*.86,W-100,h*1.3,36);c2.fill();c2.strokeStyle=colr;c2.lineWidth=8;c2.lineJoin='round';c2.shadowColor=colr;c2.shadowBlur=22;c2.beginPath();
 const span=2.6;for(let x=0;x<=W-180;x+=3){const u=t-span*(1-x/(W-180));const Y=y-val(u)*h*.68;x?c2.lineTo(80+x,Y):c2.moveTo(80+x,Y)}c2.stroke();c2.fillStyle='#fff';c2.beginPath();c2.arc(W-100,y-val(t)*h*.68,13,0,7);c2.fill();c2.restore()}
const U=(k)=>b.m[k].material.uniforms;
export function draw(i,t,d,T){const p=t/d;const[a,v]=pulse(T);const w=wild(i)&&!(i==5&&p<.35);const af=i==6?1:w?.6:0;
 b.g.ventricle.scale.setScalar(1-.085*v);b.g.coronary.scale.setScalar(1-.083*v);b.g.atria.scale.setScalar(1-(af?0:.07*a));
 U('atria').jit.value=af*.0011;U('ventricle').op.value=1;U('coronary').op.value=1;U('atria').col.value.set(0xe8506a);clot.visible=false;
 const body=['bone','jaw','skin','eyes','ventricle','atria','coronary','artery','vein'],hrt=['ventricle','atria','coronary','artery','vein'];
 U('bone').op.value=.5;const E=(col,y=1530)=>ecg(T,w,y,170,col);const G='#5dff9a',Rr='#ff5964';
 if(i==0){b.show(...body);const k=ease(t/3.2);camTo([lerp(0,.02,k),lerp(1.40,1.315,k),0],lerp(1.25,.52,k),lerp(-.25,.2,ease(p)));return()=>{text('ONE NIGHT',W/2,235,160,{});text('OF HEAVY DRINKING',W/2,365,86,{col:'#ff5964'});E(Rr)}}
 if(i==1){b.show(...body);camTo([0,1.36,0],lerp(1.25,1.12,p),lerp(-.35,-.1,p));const k=seg(t,1.35,1.55);return()=>{text('HOLIDAY',W/2,lerp(300,260,k),160,{a:k});text('HEART',W/2,430,190,{a:k,col:'#ff5964'})}}
 if(i==2){b.show(...hrt);camTo([.022,1.312,.02],lerp(.44,.40,p),lerp(.05,.3,p));return()=>{text('NORMAL NIGHT',W/2,290,110,{col:G});E(G)}}
 if(i==3){b.show(...body);camTo([.01,1.34,0],lerp(.85,.62,ease(p)),lerp(.35,0,p));const bpm=Math.round(lerp(72,104,seg(t,.3,d-.9)));return()=>{text(bpm>=100?'100+':bpm+'',W/2,270,220,{col:bpm>=100?'#ff8a3d':'#ffd62e'});text('BEATS A MINUTE',W/2,415,68);E('#ffb03a')}}
 if(i==4){b.show(...body);camTo([0,1.42,0],lerp(1.3,1.45,p),lerp(-.1,.25,p));const k=seg(t,1.7,1.95);return()=>{const h=Math.floor(lerp(0,8,seg(t,.4,2.6)));text('HOURS LATER',W/2,300,130,{a:k,col:'#8fb8ff'});E('#ffb03a')}}
 if(i==5){b.show(...body);camTo([.02,1.33,.01],lerp(.95,.55,ease(p)),lerp(-.4,.15,ease(p)));const cw=w;return()=>{const st=seg(t,.1,.3);text(cw?'SOBERING UP':'PARTY OVER',W/2,280,118,{a:st,col:cw?'#ff5964':'#8fb8ff'});if(cw)text('RHYTHM GOES WRONG',W/2,395,72);E(cw?Rr:'#ffb03a')}}
 if(i==6){b.show(...hrt);const k=seg(t,.4,1.0);U('ventricle').op.value=lerp(1,.42,k);U('coronary').op.value=lerp(1,.4,k);U('atria').col.value.set(0xe8506a).lerp(new THREE.Color(0xff4f9a),k);camTo([.018,1.322,.014],lerp(.40,.33,p),lerp(-.45,-.15,p),.12);U('artery').op.value=.35;U('vein').op.value=.35;
  return()=>{U('artery').op.value=.9;U('vein').op.value=.8;callout([-.022,1.318,.05],'JUST QUIVERS',640,1130,seg(t,1.0,1.3),'#ff7ab8');text('TOP OF THE HEART',W/2,290,92,{a:k});E(Rr)}}
 if(i==7){const up=ease((t-2.0)/1.7);if(t<2.0){b.show(...hrt);U('ventricle').op.value=.5;U('coronary').op.value=.4;U('atria').op.value=.6;camTo([.045,1.325,.02],lerp(.36,.28,t/2),.55,.1);clot.visible=true;clot.scale.setScalar(ease((t-.3)/1.3)*.95+.01);clot.position.set(.052,1.334,.032);return()=>{U('atria').op.value=1;callout([.052,1.334,.032],'CLOT',300,900,seg(t,1.0,1.3),'#ff5964');E(Rr)}}
  b.show(...body,'brain');U('brain').op.value=.8;const P=[[.02,1.35,.02],[.012,1.385,.01],[.022,1.44,.0],[.03,1.52,.005],[.026,1.58,.0],[.035,1.63,.01]].map(q=>V3(...q));const cv=new THREE.CatmullRomCurve3(P);const q=cv.getPoint(clamp(up));clot.visible=true;clot.scale.setScalar(1);clot.position.copy(q);
  U('brain').col.value.set(0xff8fb0);camTo([.01,lerp(1.42,1.56,up),0],lerp(1.0,.85,up),.45);const hit=seg(t,3.6,3.8);return()=>{text('STROKE',W/2,300,190,{a:hit,col:'#ff5964'})}}
 if(i==8){b.show(...body);camTo([.01,1.34,0],lerp(.62,.85,p),lerp(.3,.05,p));return()=>{text('USUALLY GONE',W/2,280,112,{a:seg(t,.2,.4)});text('WITHIN A DAY',W/2,400,112,{a:seg(t,1.2,1.4),col:G});E(G)}}
 if(i==9){b.show(...body);camTo([0,1.38,0],lerp(1.15,1.0,p),lerp(-.1,.1,p));const L=['CHEST PAIN','FAINTING','TROUBLE BREATHING'],at=[.2,.85,1.45];return()=>{L.forEach((s,k)=>{const q=seg(t,at[k],at[k]+.15);if(q)text(s,W/2,225+k*112,88,{a:q,col:'#ff6a72'})});const q=seg(t,3.2,3.4);if(q){text('GET HELP NOW',W/2,600,96,{a:q});}}}
 if(i==10){b.show(...body);const k=ease(p);camTo([0,1.40,0],lerp(1.12,1.25,k),lerp(-.05,-.25,k));return()=>{text('SEND THIS TO',W/2,280,100);text('YOUR NYE CREW',W/2,400,122,{col:'#ffd62e'})}}
}
