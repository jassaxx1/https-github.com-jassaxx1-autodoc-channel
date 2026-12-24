import {episode,EAT,GUT,Gp,C,look,milk,cookie,many,prop,deep,tag,seg,ease,lerp,clamp,rnd,THREE,V3,text,c2,W,Y,R,G,B,O} from '/kit.js';
const BODY='skin bone:v jaw:v eyes hat beard esophagus:v stomach:v',ST=[.032,1.178,.035];
let fill,gls,ck=[],drops;
function setup(){gls=[0,1,2,3].map(i=>prop('m'+i,milk()));ck=[...Array(6)].map((_,i)=>prop('c'+i,cookie()));
 // milk level = the stomach mesh itself, cut at a height
 fill=new THREE.Group();const g=Gp.stomach.children[0].geometry,m=new THREE.Mesh(g,new THREE.ShaderMaterial({uniforms:{lv:{value:0},t:{value:0}},side:THREE.DoubleSide,vertexShader:'varying vec3 q,n;varying vec3 w;void main(){q=position;n=normalize(normalMatrix*normal);w=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position*1.,1.);}',fragmentShader:'uniform float lv,t;varying vec3 q,n,w;void main(){float y=1.118+lv*.118+.0016*sin(q.x*160.+t*5.);if(q.y>y)discard;float e=smoothstep(.006,0.,y-q.y);vec3 N=normalize(n);float l=.62+.3*max(0.,dot(N,normalize(vec3(-.5,.7,.6))));gl_FragColor=vec4(gl_FrontFacing?vec3(.93,.96,1.)*l+e*.25:vec3(1.),1.);}'}));
 m.position.copy(C.stomach).negate();fill.add(m);fill.userData.layer=2;prop('fill',fill);fill.mat=m.material;
 drops=many(40,new THREE.IcosahedronGeometry(.006,2),0xf4f8ff,{rim:0xffffff,op:.95});prop('drops',drops)}
const stom=(sc,lv,t)=>{Gp.stomach.scale.setScalar(sc);fill.visible=lv>0;fill.position.copy(C.stomach);fill.scale.setScalar(sc*.955);fill.mat.uniforms.lv.value=lv;fill.mat.uniforms.t.value=t};
const pour=(t)=>{drops.visible=true;for(let i=0;i<40;i++){const u=(t*.55+i/40)%1,p=EAT.getPointAt(lerp(.05,.99,u));drops.put(i,p.x+(rnd(i)-.5)*.004,p.y,p.z,.75+.5*rnd(i+9))}};
const glass=(k,x,y,z,r=0,s=1)=>{const g=gls[k];g.visible=true;g.position.set(x,y,z);g.rotation.set(r,0,0);g.scale.setScalar(s)};
const sip=t=>{const q=seg(t,.1,.7);glass(0,0,lerp(1.50,1.560,q),lerp(.22,.150,q),lerp(0,-1.25,q),.8)};
const S0=.72; // empty scale; 4x volume = 1.59x size
const vol=v=>S0*Math.cbrt(Math.max(.5,v)/.5);
const counter=(n,l)=>()=>{};
const e=episode([
 {lights:1,snow:.2,show:BODY,cam:[[0,1.49,0,2.35,.5,.06],[0,1.47,0,1.95,.3,.06]],head:[["SANTA'S STOMACH",112,R],['1 GLASS PER HOUSE',84]],f:t=>{sip(t);pour(t);stom(S0,.25+.1*Math.min(3,t),t)}},
 {show:BODY,cam:[[.02,1.22,.02,.75,.35],[.03,1.18,.03,.45,.15]],head:[['EMPTY',130,Y],['ABOUT A SODA CAN',84,'#fff',1.0]],f:t=>stom(S0,0,t)},
 {show:'skin stomach:v esophagus:v',cam:[[.032,1.178,.035,.42,.1],[.032,1.178,.035,.46,-.3]],head:[['IT STRETCHES',120,O]],f:(t,d)=>{stom(lerp(S0,1.0,ease((t-.8)/1.6)),seg(t,1,3)*.5,t)}},
 {lights:1,show:BODY,cam:[[0,1.50,0,2.5,.3,.06],[.01,1.46,0,2.1,.12,.06]],f:(t,d)=>{const n=clamp(t/(d-1.6))*8;const v=Math.min(2,.05+n*.25);stom(vol(v),Math.min(.95,.3+n*.085),t);pour(t);sip((t%.5)+.35);return()=>{const h=Math.max(1,Math.min(8,Math.ceil(n)));text('HOUSE '+h,W/2,290,170,{col:h>=8?R:Y});text((h*.25).toFixed(2).replace(/0$/,'')+' LITERS',W/2,440,100)}}},
 {lights:1,show:BODY,cam:[[0,1.50,0,2.3,.15,.06],[0,1.48,0,2.1,-.1,.06]],head:[['+ COOKIES',150,O]],f:t=>{stom(vol(2),.95,t);ck.forEach((c,i)=>{const u=t*.9-i*.28;if(u<0||u>1)return;c.visible=true;c.position.set(lerp((i%2?-.2:.2),0,u),lerp(1.52,1.54,u)+.07*Math.sin(Math.PI*u),lerp(.26,.12,u));c.rotation.set(1.2+t*2,i,t*3);c.scale.setScalar(lerp(1.3,.6,u))})}},
 {show:'skin stomach:v esophagus:v liver:v',cam:[[.03,1.19,.03,.62,-.2],[.03,1.18,.03,.55,.15]],head:[['YOU STOP HERE',104],['COMPETITIVE EATERS',72,O,1.3],['ABOUT 4 LITERS',120,R,2.3]],f:(t,d)=>stom(vol(lerp(2,4,ease((t-1.4)/1.8))),.96,t)},
 {lights:1,show:BODY,cam:[[0,1.52,0,2.3,.35,.06],[0,1.50,0,2.1,.2,.06]],head:[['HOUSE 16',200,R]],f:t=>stom(vol(4),.97,t)},
 {lights:1,snow:.3,show:BODY,cam:[[0,1.52,0,2.3,-.35,.06],[0,1.54,0,2.7,0,.06]],head:[['HOMES LEFT',100],[(t,d)=>{const n=Math.round(132e6*Math.pow(clamp((t-1.0)/2.4),3));return n.toLocaleString('en-US')},150,Y,.8]],f:t=>stom(vol(4),.97,t)},
 {show:'skin bone:v stomach:v duod:v sbowel:v',cutY:.8,cam:[[0,1.12,.02,.95,.2],[0,1.07,.02,.8,-.05]],head:[['ABOUT 6 HOURS',124,Y],['STOMACH + SMALL INTESTINE',64]],f:t=>{stom(vol(2.6),.9,t);drops.visible=true;for(let i=0;i<40;i++){const p=GUT.getPointAt((t*.05+i/40*.62)%1);drops.put(i,p.x,p.y,p.z,.8)}}},
 {bg:'purple',lights:1,snow:.2,show:BODY,cam:[[0,1.50,0,2.2,.1,.06],[0,1.52,0,2.5,.4,.06]],head:[['MAGIC STOMACH?',110,Y],['OR REINDEER HELP?',92,O,1.5]],f:t=>{stom(vol(2)+.03*Math.sin(t*5),.9,t);look('stomach',{col:0xffd23a,rim:0xfff0a0})}},
 {lights:1,snow:.2,show:BODY,cam:[[0,1.56,0,2.0,.3,.06],[0,1.57,0,1.7,.12,.06]],head:[['WHAT ARE YOU',100],['LEAVING OUT?',124,Y]],f:t=>{stom(S0,.4,t);const c=ck[0];c.visible=true;c.position.set(.13,1.46+.005*Math.sin(t*3),.17);c.scale.setScalar(1.5);c.rotation.set(1.15,.25*Math.sin(t*2),0);glass(1,-.13,1.46,.2,0,1.15)}},
]);
export {setup};export const draw=e.draw,bg=e.bg,back=e.back;
