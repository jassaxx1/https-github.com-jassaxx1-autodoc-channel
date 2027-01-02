"""Picks the best take of each line, sets the timing, adds music and sound: python mix.py <ep> <takes dir>  -> real/sound/<ep>.json/.flac"""
import sys,re,json,wave,subprocess,difflib,glob,numpy as np
sys.path.insert(0,'/home/user/https-github.com-jassaxx1-autodoc-channel'); sys.path.insert(0,'/tmp/cb')
from autodoc import audio; from faster_whisper import WhisperModel; from lines import L; import sfx
ep,d=sys.argv[1:3]; R=44100; OUT='/home/user/https-github.com-jassaxx1-autodoc-channel/real/sound/'; m=WhisperModel('base.en' if 0 else 'tiny.en',compute_type='int8',cpu_threads=4)
def rd(p,r=R): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-ar',str(r),'-ac','1','-f','f32le','-'],capture_output=True).stdout,np.float32).astype(float)
NUM=dict(twelve='12',seven='7',five='5',two='2',three='3',thirty='30',six='6',ten='10',four='4',one='1',half='1/2')
def norm(s): return [NUM.get(w,w) for w in re.findall(r"[a-z0-9']+",s.lower().replace('-',' ').replace('%',''))]
def hear(x): s,_=m.transcribe(np.asarray(x,np.float32),word_timestamps=True,language='en'); return [w for q in s for w in q.words]
def trim(x):
    e=np.convolve(np.abs(x),np.ones(400)/400,'same'); i=np.flatnonzero(e>.012); return x[max(0,i[0]-700):i[-1]+2600]
SP=float(sys.argv[3]) if len(sys.argv)>3 else 1.0
scenes=[];parts=[];t=0
for i,(l,ex) in enumerate(L[ep]):
    say=re.sub(r'\{([^|]*)\|[^}]*\}',r'\1',l).replace('*',''); cap=re.sub(r'\{[^|]*\|([^}]*)\}',r'\1',l); toks=cap.split(); best=None
    for f in sorted(glob.glob(f'{d}/{i:02d}_*.wav')):
        x16=rd(f,16000); W=hear(x16); a=norm(' '.join(w.word for w in W)); b=norm(say); r=difflib.SequenceMatcher(None,a,b,False).ratio(); dur=len(trim(rd(f)))/R; exp=.32*len(b)+.3; sc=r-.12*max(0,dur/exp-1.25)-.2*max(0,.6-dur/exp)
        if best is None or sc>best[0]+.005: best=(sc,f,' '.join(w.word.strip() for w in W),dur)
    if SP!=1: subprocess.run(['ffmpeg','-v','error','-y','-i',best[1],'-af',f'atempo={SP}','/tmp/cb/_t.wav'],check=True); x=trim(rd('/tmp/cb/_t.wav'))
    else: x=trim(rd(best[1]))
    v=x[np.abs(x)>.02]; x=x/np.sqrt(np.mean(v**2))*.13; dur=len(x)/R; last=i==len(L[ep])-1; pause=.45 if last else .10; print(i,'%.2f %.1fs'%(best[0],dur),best[2])
    W=hear(np.interp(np.arange(0,len(x),R/16000),np.arange(len(x)),x)); b=[' '.join(norm(q)) for q in toks]; a=[' '.join(norm(w.word)) for w in W]
    wt=np.array([len(re.sub(r'\W','',q))+1.6+(2.6 if q[-1] in '.?!' else 1.4 if q[-1]==',' else 0) for q in toks]); c=np.concatenate([[0],np.cumsum(wt)])/wt.sum()*dur; tt=[None]*len(toks); tt[0]=0
    for p,q,k in difflib.SequenceMatcher(None,a,b,False).get_matching_blocks():
        for z in range(k):
            if q+z: tt[q+z]=max(0,float(W[p+z].start)-.03)
    kn=[j for j,z in enumerate(tt) if z is not None]
    for p,q in zip(kn,kn[1:]+[None]):
        e=dur if q is None else tt[q]; o=c[len(toks)] if q is None else c[q]
        for z in range(p+1,len(toks) if q is None else q): tt[z]=tt[p]+(c[z]-c[p])/max(.01,o-c[p])*(e-tt[p])
    for z in range(1,len(tt)): tt[z]=max(tt[z],tt[z-1]+.03)
    groups=[];cur=[]
    for j,q in enumerate(toks):
        cur.append(j); n=sum(len(toks[z]) for z in cur)
        if len(cur)==3 or n>=11 or q[-1] in '.,?!' or j==len(toks)-1 or n+len(toks[j+1])>15: groups.append(cur);cur=[]
    cl=lambda q:re.sub(r'[*."]|,$|(?<=.)…','',q).upper(); ws=[{'a':round(t+tt[g[0]],3),'t':[round(t+tt[z],3) for z in g],'words':[cl(toks[z]) for z in g],'key':[int('*' in toks[z]) for z in g]} for g in groups]
    for p,q in zip(ws,ws[1:]): p['b']=q['a']
    ws[-1]['b']=t+dur+min(pause,.2); scenes.append(dict(start=t,end=t+dur+pause,say=dur,words=ws)); parts+=[x,np.zeros(int(pause*R))]; t+=dur+pause
nar=np.concatenate(parts); n=len(nar); T=n/R; S=[s['start'] for s in scenes]; print(ep,'%.1fs'%T,'shortest caption %.2f'%min(w['b']-w['a'] for s in scenes for w in s['words']))
json.dump(dict(dur=T,scenes=scenes),open(OUT+ep+'.json','w'))
fx=np.zeros(n+3*R); rng=np.random.default_rng(3)
def put(at,s,v):
    i=int(at*R)
    if 0<=i<n: fx[i:i+len(s)]+=s[:len(fx)-i]*v
for s in S[1:]: put(max(0,s-.16),audio._whoosh(rng),.12)
at=lambda i,word: next((q for w in scenes[i]['words'] for q,x in zip(w['t'],w['words']) if word in x),S[i]); sfx.F[ep](dict(put=put,S=S+[T],at=at,rng=rng,audio=audio,np=np,R=R,**sfx.kit(np,R,rng)))
# playful plucked music
b=60/112; mus=np.zeros(n+2*R); mid=lambda k:440*2**((k-69)/12)
def pl(a,f,l,v,h=(1,.45,.2)):
    q=np.arange(int(l*R))/R; s=sum(g*np.sin(2*np.pi*f*(k+1)*q)*np.exp(-q*(7+5*k)) for k,g in enumerate(h)); s[:90]*=np.linspace(0,1,90); i=int(a*R)
    if i<n: mus[i:i+len(s)]+=s[:len(mus)-i]*v
prog=[(45,(60,64,69)),(41,(60,65,69)),(48,(60,64,67)),(43,(59,62,67))]; mel=[76,None,None,72,None,74,None,None,72,None,69,None,71,None,None,None]
for i in range(int(T/b)+1):
    r,ch=prog[(i//4)%4]; a=i*b; pl(a,mid(r-12 if i%2==0 else r-5),.5,.30); [pl(a+b/2,mid(q),.18,.075) for q in ch]
    for j in(0,1):
        k=mel[(i*2+j)%16]
        if k and (i//16)%2==0: pl(a+j*b/2,mid(k),.35,.08,(1,.2,.3))
    s=rng.standard_normal(int(.05*R))*np.exp(-np.arange(int(.05*R))/R*80); k=int((a+b/2)*R)
    if k<n: mus[k:k+len(s)]+=s*.035
gate=np.ones(n)
for a,z in sfx.STOP.get(ep,lambda at,S:[])(at,S+[T]): gate[int(a*R):int(z*R)]=0
gate=np.convolve(gate,np.ones(900)/900,'same'); e=np.convolve(np.abs(nar),np.ones(int(.12*R))/int(.12*R),'same'); mix=nar*1.9+fx[:n]*.7+mus[:n]*gate*.40/(1+7*e); k=int(.3*R); mix[-k:]*=np.linspace(1,.15,k); mix=np.tanh(mix); o=(mix/np.abs(mix).max()*.95*32767).astype(np.int16)
with wave.open('/tmp/cb/_m.wav','wb') as f: f.setnchannels(1);f.setsampwidth(2);f.setframerate(R);f.writeframes(o.tobytes())
subprocess.run(['ffmpeg','-v','error','-y','-i','/tmp/cb/_m.wav',OUT+ep+'.flac'],check=True)
