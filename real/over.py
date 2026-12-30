"""Draws captions and headlines on the frames and joins them with the sound.
python over.py <episode> <timings.json> <mix.wav> <frames dir> <out.mp4>   (or: ... still <frame> <out.jpg>)"""
import json,sys,subprocess,os; from PIL import Image,ImageDraw,ImageFont,ImageFilter
from functools import lru_cache
D=os.path.dirname(os.path.abspath(__file__)); Y=(255,214,64); WH=(255,255,255); R=(255,92,84); G=(140,236,150)
HEAD=dict(champ=[  # start, end, lines of (text, size, colour)
 (.0,1.749,[('WHY DOES CHAMPAGNE',78,WH),('HIT YOU FASTER?',98,Y)]),(3.3,4.473,[('IT FILLS WITH GAS',92,Y)]),(5.1,7.15,[('STOMACH',104,WH),('takes in a little alcohol',56,Y)]),(7.6,9.98,[('SMALL INTESTINE',96,WH),('takes in most of it',60,Y)]),
 (10.1,11.93,[('BUBBLES PUSH IT',92,WH),('THERE SOONER?',92,Y)]),(12.3,14.65,[('THE LEADING IDEA',88,WH),('NOT PROVEN YET',92,R)]),(15.2,20.362,[('12 PEOPLE',120,WH),('tested both',60,Y)]),(21.2,23.13,[('MORE ALCOHOL',104,Y),('IN THE BLOOD',92,WH)]),(23.13,24.796,[('SLOWER',120,R),('REACTIONS',104,WH)]),
 (25.0,27.15,[('IT FADES',120,WH),('in under an hour',64,Y)]),(27.15,28.921,[("NOT EVERYONE",96,WH),('GETS IT',110,Y)]),(28.95,31.129,[('EAT FIRST',136,G)]),(31.5,33.11,[('NOT IN YOUR HEAD',92,WH)]),(33.11,34.347,[("PROBABLY",84,WH),('THE BUBBLES',112,Y)]),(34.5,36.5,[('DRINKING?',108,WH),("DON'T DRIVE",124,R)])])
TAG=dict(champ=[(16.4,20.362,'BUBBLES',290,1445,Y),(18.4,20.362,'FLAT',790,1445,WH)])
@lru_cache(None)
def F(s,b=1): return ImageFont.truetype(D+'/font/'+('Montserrat_900Black.ttf' if b else 'Montserrat_800ExtraBold.ttf'),s)
@lru_cache(300)
def label(parts,size,maxw=980):
    """one line; parts = ((text,colour),...); white letters with a soft dark shadow"""
    sp=int(size*.28); w=lambda s: sum(F(s).getlength(t) for t,_ in parts)+int(s*.28)*(len(parts)-1)
    while w(size)>maxw: size-=2
    sp=int(size*.28); P=50; im=Image.new('RGBA',(int(w(size))+2*P,int(size*1.35)+2*P),(0,0,0,0)); sh=Image.new('RGBA',im.size,(0,0,0,0)); d=ImageDraw.Draw(im); e=ImageDraw.Draw(sh); x=P
    for t,c in parts: e.text((x,P+4),t,font=F(size),fill=(0,0,0,235),stroke_width=max(5,size//11),stroke_fill=(0,0,0,235)); x+=F(size).getlength(t)+sp
    sh=sh.filter(ImageFilter.GaussianBlur(9)); x=P
    for t,c in parts: d.text((x,P),t,font=F(size),fill=c+(255,),stroke_width=3,stroke_fill=(15,8,8,255)); x+=F(size).getlength(t)+sp
    return Image.alpha_composite(sh,im)
def put(im,l,cx,cy,k=1,a=1):
    if k!=1: l=l.resize((max(1,int(l.width*k)),max(1,int(l.height*k))),Image.BILINEAR)
    if a<1: l=l.copy(); l.putalpha(l.getchannel('A').point(lambda v:int(v*a)))
    im.paste(l,(int(cx-l.width/2),int(cy-l.height/2)),l)
def pop(t): return 1 if t>.16 else .82+.18*(1-(1-t/.16)**2)
def frame(im,t,ep,T):
    if im.size!=(1080,1920): im=im.resize((1080,1920),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2,45,2))
    for a,b,ls in HEAD[ep]:
        if a<=t<b:
            y=250
            for i,(s,z,c) in enumerate(ls):
                q=t-a-i*.10
                if q>=0: put(im,label(((s,c),),z),540,y,pop(q),min(1,q/.08+.3))
                y+=int(z*1.18)
    for a,b,s,x,y,c in TAG.get(ep,[]):
        if a<=t<b: put(im,label(((s,c),),64),x,y,pop(t-a))
    for s in T['scenes']:
        for w in s['words']:
            if w['a']<=t<w['b']:
                on=max([i for i,q in enumerate(w['t']) if t>=q-.02] or [0]); put(im,label(tuple((x,Y if i==on else WH) for i,x in enumerate(w['words'])),84,960),540,1330,.9+.1*min(1,(t-w['a'])/.08))
    return im
def one(n,fd,ep,T): return frame(Image.open(f'{fd}/{n:05d}.jpg').convert('RGB'),n/30,ep,T).tobytes()
if __name__=='__main__':
    ep,tj,wav,fd,out=sys.argv[1:6]; T=json.load(open(tj)); N=round(T['dur']*30)
    if len(sys.argv)>7: n=int(sys.argv[7]); frame(Image.open(f'{fd}/{n:05d}.jpg').convert('RGB'),n/30,ep,T).save(out,quality=93); sys.exit()
    miss=[n for n in range(N) if not os.path.exists(f'{fd}/{n:05d}.jpg')]; assert not miss,(len(miss),miss[:9])
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-i',wav,'-af','loudnorm=I=-14:TP=-1.5:LRA=11,volume=1.2dB,aresample=48000','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','medium','-crf','20','-c:a','aac','-b:a','192k','-ac','2','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
    from concurrent.futures import ProcessPoolExecutor; import functools
    with ProcessPoolExecutor(4) as ex:
        for b in ex.map(functools.partial(one,fd=fd,ep=ep,T=T),range(N),chunksize=8): p.stdin.write(b)
    p.stdin.close(); assert p.wait()==0
