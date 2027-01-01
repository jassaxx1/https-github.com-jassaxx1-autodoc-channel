import {make,voiceCol,lerp,clamp,ease,seg,pop,rnd} from '/toon.js';
export * from '/toon.js';
voiceCol({stomach:'#ff9d86',bubble:'#ffe45c',gut:'#ffb26b',brain:'#ff9fd0',heart:'#ff7484',lung:'#ffb0c8',cell:'#ff7a7a',fat:'#ffe14d',muscle:'#ff8a78',liver:'#ff9a7a',creatine:'#7fdcff',protein:'#ffe9c9',kidney:'#ff9ab8'});
export const Y='#ffe14d',PK='#ff8fc4',GR='#7dffb0',R='#ff6b6b',B='#8fe0ff',WH='#fff';
const SH={stomach:0x3a2b6b,gut:0x18b57a,brain:0x1f7fe0,heart:0xffc52e,lung:0x7b4dff,cell:0x1f7fe0,fat:0xff5fa8,muscle:0x1f7fe0,liver:0x18b57a,kidney:0xffc52e,creatine:0xff5fa8,protein:0x7b4dff,bubble:0xff5fa8};
const cache={};export const who=(k,n=0,o={})=>cache[k+n]??=make(k,{shoe:SH[k],...o});
/* arm poses: up, hips, shrug, point, out, cheer */
export const A={up:t=>({L:[-1.1,1.95+.1*Math.sin(t*9),.35],R:[1.1,1.95+.1*Math.cos(t*9),.35]}),hips:()=>({L:[-.92,.92,.45],R:[.92,.92,.45]}),shrug:t=>({L:[-1.35,1.55+.05*Math.sin(t*8),.4],R:[1.35,1.55+.05*Math.sin(t*8),.4]}),me:t=>({L:[-1.0,.9,.4],R:[.35,1.0+.05*Math.sin(t*12),1.0]}),one:t=>({L:[-1.0,.9,.4],R:[1.15,1.95+.08*Math.sin(t*10),.45]}),wide:t=>({L:[-1.4,1.3+.2*Math.sin(t*5),.4],R:[1.4,1.3-.2*Math.sin(t*5),.4]}),hold:()=>({L:[-.62,1.0,1.0],R:[.62,1.0,1.0]})};
export const cam=(y=1.6,d=6.2,d2=d-.9,yaw=.1,x=0)=>[[x,y,0,d,-yaw,.03],[x,y,0,d2,yaw,.03]];
