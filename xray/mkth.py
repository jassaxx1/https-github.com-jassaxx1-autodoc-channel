base={'one-night-as-santa':"""{bg:'red',lights:1,snow:3,show:'skin bone:v jaw:v eyes hat beard artery vein ventricle atria coronary',cam:[[0,1.52,0,1.15,.15,.05]],head:[['1 NIGHT',250,'#fff'],['AS SANTA',210,R]],f:()=>{}}""",
'christmas-dinner-journey':"""{bg:'gold',lights:1,show:'skin bone:v jaw:v eyes stomach:v duod:v sbowel:v colon:v',cutY:.75,cam:[[0,1.16,.02,1.15,.12]],head:[['48 HOURS',210,Y],['INSIDE YOU',190,'#fff']],f:t=>{X.stom(S0*1.3,.8,t);along(X.food,110,GUT,t,{sp:.04,r:.006,s:1.2});plate(-.27,1.27,.25,.75,2)}}""",
'bad-leftovers':"""{bg:'red',lights:1,show:'',cam:[[0,3,0,.95,-.2,.15]],head:[["DON'T EAT",200,'#fff'],['THIS',330,R]],f:t=>{X.turkey.visible=true;X.turkey.position.set(0,2.98,0);X.turkey.scale.setScalar(1.45);X.turkey.rotation.set(0,.3,0);X.bac.visible=true;for(let i=0;i<220;i++){const a=rnd(i)*6.283,r=.19+.05*rnd(i+3),q=rnd(i+2)*1.7-.8;X.bac.put(i,r*Math.cos(a),2.98+.15*q,r*Math.sin(a),i<90?2:0,i,i*2,i*3)}}}"""}
import subprocess,shutil
from PIL import Image
for i,(k,s) in enumerate(base.items()):
    open(f'ep_th{i}.js','w').write("import {episode,EAT,GUT,COLON,Gp,C,look,rnd,THREE,Y,R,G,B,O,P} from '/kit.js';import {setup as gs,X,S0,along,plate} from '/gut.js';export const setup=gs;const e=episode(["+s+"]);export const draw=e.draw,bg=e.bg,back=e.back;")
    subprocess.run(['node','shot.js',f'th{i}','t_th.json',f's/th{i}','2'],capture_output=True)
    Image.open(f's/th{i}_2.jpg').resize((1280,720),3).save(f'ready/{k}/thumb.jpg',quality=88)
S=Image.new('RGB',(1920,360))
for i,k in enumerate(base): S.paste(Image.open(f'ready/{k}/thumb.jpg').resize((640,360)),(i*640,0))
S.save('s/ths.jpg')
