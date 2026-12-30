"""Draws captions and headlines on the frames and joins them with the sound.
python over.py <episode> <timings.json> <mix.wav> <frames dir> <out.mp4>   (or: ... still <frame> <out.jpg>)"""
import json,sys,subprocess,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from functools import lru_cache
D=os.path.dirname(os.path.abspath(__file__)); Y=(255,214,64); WH=(255,255,255); R=(255,92,84); G=(140,236,150)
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
_tx={}
def text(ep,T):
    """headlines and tags from the episode file; a start is a word of the line, or seconds into it"""
    if ep not in _tx:
        import importlib; m=importlib.import_module('ep_'+ep); S=T['scenes']
        def at(i,w): return S[i]['start']+w if not isinstance(w,str) else next(q for g in S[i]['words'] for q,x in zip(g['t'],g['words']) if w in x)
        _tx[ep]=([(at(i,w),S[i]['end'],ls) for i,w,ls in m.HEAD],[(at(i,w),S[i]['end'],*r) for i,w,*r in m.TAG])
    return _tx[ep]
def cap(ep):
    """caption centre and widest width; an episode file can set CAP to stay clear of the app buttons on the right"""
    import importlib; return getattr(importlib.import_module('ep_'+ep),'CAP',(540,960))
def pop(t): return 1 if t>.16 else .82+.18*(1-(1-t/.16)**2)
def frame(im,t,ep,T):
    if im.size!=(1080,1920): im=im.resize((1080,1920),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2,45,2))
    H,G_=text(ep,T)
    for a,b,ls in H:
        if a<=t<b:
            y=250
            for i,(s,z,c) in enumerate(ls):
                q=t-a-i*.10
                if q>=0: put(im,label(((s,c),),z),540,y,pop(q),min(1,q/.08+.3))
                y+=int(z*1.18)
    for a,b,s,x,y,c in G_:
        if a<=t<b: put(im,label(((s,c),),64),x,y,pop(t-a))
    for s in T['scenes']:
        for w in s['words']:
            if w['a']<=t<w['b']:
                on=max([i for i,q in enumerate(w['t']) if t>=q-.02] or [0]); put(im,label(tuple((x,Y if i==on else WH) for i,x in enumerate(w['words'])),84,cap(ep)[1]),cap(ep)[0],1330,.9+.1*min(1,(t-w['a'])/.08))
    return im
def one(a,ep,T): return frame(Image.open(a[1]).convert('RGB'),a[0]/30,ep,T).tobytes()
def names(T):
    out=[]; S=T['scenes']; k=0; p=-1
    for m in range(round(T['dur']*30)):
        i=max(j for j,s in enumerate(S) if s['start']<=m/30+1e-6); k=k+1 if i==p else 0; p=i; out.append((i,k))
    return out
if __name__=='__main__':
    ep,tj,wav,fd,out=sys.argv[1:6]; T=json.load(open(tj)); P=[f'{fd}/{i:02d}_{k:04d}.jpg' for i,k in names(T)]; N=len(P)
    if len(sys.argv)>7: n=int(sys.argv[7]); frame(Image.open(P[n]).convert('RGB'),n/30,ep,T).save(out,quality=93); sys.exit()
    miss=[n for n in range(N) if not os.path.exists(P[n])]; assert not miss,(len(miss),miss[:9])
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-i',wav,'-af','loudnorm=I=-14:TP=-1.5:LRA=11,volume=1.2dB,aresample=48000','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','medium','-crf','20','-c:a','aac','-b:a','192k','-ac','2','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
    from concurrent.futures import ProcessPoolExecutor; import functools
    with ProcessPoolExecutor(4) as ex:
        for b in ex.map(functools.partial(one,ep=ep,T=T),enumerate(P),chunksize=8): p.stdin.write(b)
    p.stdin.close(); assert p.wait()==0
