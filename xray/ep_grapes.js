import {makeBody,scene,camTo,callout,text,seg,ease,clamp,lerp,THREE,solid,project,c2,W,V3} from '/engine.js';
let b,gr=[],path,tube,air;const X=[...Array(8)];
const PTS=[[0,1.537,.135],[0,1.538,.095],[0,1.549,.062],[0,1.549,.035],[0,1.538,.012],[0,1.516,-.002],[0,1.490,-.007],[0,1.462,-.006],[0,1.424,-.0095],[0,1.40,-.0145],[0,1.363,-.0215],[0,1.34,-.0235],[0,1.311,-.0215],[.0015,1.283,-.017],[.004,1.248,-.007],[.011,1.217,.006],[.022,1.198,.022]];
const BAD=[[0,1.549,.045],[0,1.541,.016],[0,1.522,.002],[0,1.505,.003],[0,1.490,.004]];
export function setup(){b=makeBody();scene.add(b.root);path=new THREE.CatmullRomCurve3(PTS.map(p=>V3(...p)));air=new THREE.CatmullRomCurve3(BAD.map(p=>V3(...p)));
 for(let i=0;i<9;i++){const g=new THREE.Group();const m=solid(new THREE.SphereGeometry(0.0105,32,24),0x7ad12e,{rim:0xd8ff8a,base:1.5,layer:4});m.scale.set(1,1.16,1);g.add(m);scene.add(g);gr.push(g)}
 {const c=new THREE.CatmullRomCurve3([[0,1.540,.014],[0,1.520,-.001],[0,1.495,-.006],[0,1.466,-.0065]].map(p=>V3(...p)));const ph=solid(new THREE.TubeGeometry(c,40,.0105,24),0xff8a35,{});ph.material=b.m.esophagus.material;ph.layers.set(3);ph.renderOrder=2;b.g.esophagus.add(ph)}
 b.m.esophagus.material.uniforms.base.value=.2;b.epi=b.g.epiglottis;const e=b.m.epiglottis;e.position.set(0,-1.489,-.012);b.epi.position.set(0,1.489,.012);
 b.jawG=b.g.jaw;b.m.jaw.position.set(0,-1.575,.004);b.jawG.position.set(0,1.575,-.004);}
function cut(on){for(const k of['bone','jaw'])b.m[k].material.uniforms.cutX.value=on?.001:9;b.m.skin.material.uniforms.cutX.value=on?.03:9}
function swallow(k){ // 0 rest .. 1 airway shut
 const up=.013*k;b.g.larynx.position.set(0,up,up*.5);b.g.airway.position.set(0,up*.8,up*.4);b.epi.position.set(0,1.489+up,.012+up*.5);b.epi.rotation.x=-1.75*k}
function grape(i,u,curve=path){gr[i].visible=u>=0&&u<=1;if(gr[i].visible){const p=curve.getPointAt(clamp(u));gr[i].position.copy(p);const q=curve.getTangentAt(clamp(u));gr[i].quaternion.setFromUnitVectors(V3(0,1,0),q)}}
const col=(k,c,op)=>{const u=b.m[k].material.uniforms;u.col.value.set(c);u.rim.value.set(c);u.op.value=op};
const Y=Math.PI/2;
export function draw(i,t,d,T){
 gr.forEach(g=>g.visible=false);cut(true);swallow(0);b.jawG.rotation.x=0;const p=t/d;
 b.show('bone','jaw','skin','eyes','tongue','airway','larynx','epiglottis','esophagus');
 b.m.airway.material.uniforms.op.value=.85;b.m.airway.material.uniforms.col.value.set(0x1fa8dc);b.m.airway.material.uniforms.rim.value.set(0x60d8ff);b.m.larynx.material.uniforms.op.value=.75;b.m.larynx.material.uniforms.rim.value.set(0xa8ecff);b.m.larynx.material.uniforms.col.value.set(0x4fc0f0);b.m.skin.material.uniforms.rim.value.set(0x2f8cff);b.m.esophagus.material.uniforms.op.value=.9;
 if(i==0){const dx=lerp(.95,.72,ease(p));camTo([0,lerp(1.535,1.505,ease(p)),.02],dx,Y-.12+.1*p);
  const open=Math.abs(Math.sin(t*5.2))*.16*(t<3.4?1:0);b.jawG.rotation.x=open;
  for(let k=0;k<7;k++){const u=(t-.05-k*.38)*.42;grape(k,u)}
  swallow(clamp(Math.sin(t*5.2-1)*1.3));
  const m=11.98+t; return()=>{const a=1;text('12 GRAPES',W/2,250,150,{a,col:'#a6f04a'});text('IN YOUR THROAT',W/2,380,92,{a})}}
 if(i==1){cut(false);camTo([0,1.5,.02],lerp(1.05,.95,p),lerp(.95,.55,ease(p)));
  for(let k=0;k<3;k++){const u=(t-.25-k*1.05)/.55;if(u>=0&&u<=1){gr[k].visible=true;gr[k].position.set(lerp(.16,0,u),lerp(1.60,1.538,u)+.05*Math.sin(Math.PI*u),lerp(.25,.085,u));}}
  b.jawG.rotation.x=.17*Math.max(...[0,1,2].map(k=>{const u=(t-.05-k*1.05);return u>0&&u<.8?Math.sin(Math.PI*u/.8):0}));
  const n=Math.min(3,Math.floor((t-.25)/1.05)+1);
  return()=>{const x=W/2,y=330,R=150;c2.save();c2.lineWidth=14;c2.strokeStyle='#ffd62e';c2.fillStyle='rgba(3,12,30,.92)';c2.beginPath();c2.arc(x,y,R,0,7);c2.fill();c2.stroke();c2.lineCap='round';for(let q=0;q<12;q++){const a=q*Math.PI/6;c2.lineWidth=q%3?6:12;c2.strokeStyle='#fff';c2.beginPath();c2.moveTo(x+Math.sin(a)*(R-30),y-Math.cos(a)*(R-30));c2.lineTo(x+Math.sin(a)*(R-14),y-Math.cos(a)*(R-14));c2.stroke()}
   for(const[l,w]of[[62,16],[98,10]]){c2.lineWidth=w;c2.beginPath();c2.moveTo(x,y);c2.lineTo(x,y-l);c2.stroke()}c2.restore();if(n>0)text('×'+n,x+270,y,120,{col:'#a6f04a'})}}
 if(i==2){camTo([0,1.455,0],lerp(.62,.55,p),Y-.10*p);const a=seg(t,1.6,2),e=seg(t,3.3,3.7);b.m.airway.material.uniforms.op.value=lerp(.85,1.25,a*(1-e*.5));b.m.esophagus.material.uniforms.op.value=lerp(.8,1.3,e);
  return()=>{callout([0,1.43,-.002],'LUNGS',215,960,a,'#5fe3ff');callout([0,1.41,-.016],'STOMACH',845,1090,e,'#ffb35c')}}
 if(i==3){camTo([0,1.505,0],lerp(.50,.42,p),Y);const u=t/d;grape(0,lerp(.08,.21,seg(t,0,1.5))+lerp(0,.16,seg(t,1.5,d)));const k=seg(t,1.1,1.6);swallow(k);b.jawG.rotation.x=0;
  return()=>{if(k>.6)callout([0,1.497,.004],'SHUT',250,1080,seg(t,1.7,2),'#ff5964')}}
 if(i==4){const s=Math.sin(Math.PI*clamp((t%2.2)/1.6))**.6||0;const k=t<4.2?clamp(s*1.1):1;camTo([0,1.497,.004],lerp(.33,.28,p),Y-.12*Math.sin(t*.7));swallow(k);
  return()=>{callout([.0,1.482,.02],'VOICE BOX',235,1085,seg(t,.1,.35)*(1-seg(t,1.7,1.9)),'#8fe6ff');const e=b.epi.position;callout([0,e.y+.018*Math.cos(b.epi.rotation.x),e.z+.018*Math.sin(b.epi.rotation.x)],'THE FLAP',850,560,seg(t,1.8,2.05)*(1-seg(t,3.3,3.5)),'#ffd62e');
   const q=seg(t,3.4,3.7);if(q>0)text('½ SECOND',W/2,330,130,{a:q,col:'#ff6a72'}),text('NO BREATHING',W/2,450,74,{a:q})}}
 if(i==5){const u=lerp(.30,.97,clamp(t/(d*.98)));grape(0,u);const y=gr[0].position.y;b.show('bone','jaw','skin','eyes','tongue','airway','larynx','epiglottis','esophagus','stomach');camTo([0,lerp(1.46,1.30,ease(p)),0],lerp(.6,.95,ease(p)),Y-.25*ease(p));swallow(1-seg(t,.2,.6));
  const s=Math.min(10,t/(d*.95)*10);return()=>{text(s.toFixed(1)+'s',W/2,300,150,{col:'#ffd62e'});text('MOUTH TO STOMACH',W/2,415,60)}}
 if(i==6){b.show('bone','jaw','skin','eyes','tongue','airway','larynx','epiglottis','esophagus','stomach');camTo([0,1.375,0],lerp(1.12,.95,ease(p)),Y-.32+.1*p);
  for(let k=0;k<8;k++)grape(k,.10+((t*.075+k*.115)%.88));swallow(clamp(Math.sin(t*7)));b.jawG.rotation.x=.1*Math.abs(Math.sin(t*7));
  return()=>{text('TRAFFIC JAM',W/2,310,125,{col:'#a6f04a',a:seg(t,.3,.5)})}}
 if(i==7){const k=seg(t,1.7,2.3),r=seg(t,2.0,2.4);camTo([0,1.507,.008],lerp(.46,.33,ease(p)),Y);swallow(0);b.jawG.rotation.x=t<1.7?.13*Math.abs(Math.sin(t*11)):.05;grape(0,k,air);if(k<=0)grape(0,0,air);
  const pul=r*(.6+.4*Math.sin(t*14));for(const q of['airway','larynx']){b.m[q].material.uniforms.col.value.set(0x35d6ff).lerp(new THREE.Color(0xff2030),r);b.m[q].material.uniforms.rim.value.set(0x9af0ff).lerp(new THREE.Color(0xff5050),r)}b.m.larynx.material.uniforms.op.value=.5+.5*pul;
  return()=>{if(r>.1){c2.save();const g=c2.createRadialGradient(W/2,900,500,W/2,900,1150);g.addColorStop(0,'rgba(255,0,20,0)');g.addColorStop(1,`rgba(255,10,30,${.5*pul})`);c2.fillStyle=g;c2.fillRect(0,0,W,1920);c2.restore();text('WRONG PIPE',W/2,310,135,{col:'#ff5964',a:r})}}}
 if(i==8){const r=1;camTo([0,1.503,.004],lerp(.30,.36,p),Y-.35*ease(p));swallow(0);grape(0,1,air);for(const q of['airway','larynx']){b.m[q].material.uniforms.col.value.set(0xff2030);b.m[q].material.uniforms.rim.value.set(0xff5050)}b.m.larynx.material.uniforms.op.value=.7;
  const a=seg(t,3,3.3);return()=>{callout([0,1.492,.004],'BLOCKED',240,1060,seg(t,.8,1.1)*(1-seg(t,3,3.2)),'#ff5964');if(a>0){text('UNDER 5?',W/2,290,130,{a});text('NO WHOLE GRAPES',W/2,415,84,{a,col:'#ff6a72'})}}}
 if(i==9){camTo([0,1.53,.01],lerp(.72,.95,ease(p)),Y-.12);const ch=t<2.6;b.jawG.rotation.x=ch?.11*Math.abs(Math.sin(t*8)):0;if(ch){grape(0,.17);gr[0].scale.setScalar(1-.45*clamp(t/2.6));}else gr[0].scale.setScalar(1);
  return()=>{if(ch)text('CHEW',W/2,300,170,{col:'#a6f04a',a:seg(t,1.0,1.2)});else{text('SEND THIS TO YOUR',W/2,290,76,{a:seg(t,2.6,2.8)});text('GRAPE BUDDY 🍇',W/2,400,100,{a:seg(t,2.6,2.8),col:'#a6f04a'})}}}
}
