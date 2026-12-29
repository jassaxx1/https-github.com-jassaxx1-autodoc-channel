"""Voices, timing, mouth movement and sound for toons.py: say3.py <ep>"""
import sys,json,re,wave,subprocess,numpy as np
from pathlib import Path
sys.path.insert(0,'/home/user/https-github.com-jassaxx1-autodoc-channel')
from autodoc import tts,audio,util
import toons
name=sys.argv[1]; E=toons.EPS[name]; R=44100; d=Path(f'/tmp/x/a_{name}'); d.mkdir(exist_ok=True)
def rd(p):
    with wave.open(str(p)) as f: return np.frombuffer(f.readframes(f.getnframes()),np.int16).astype(float)/32768
def trim(x):
    i=np.flatnonzero(np.abs(x)>.012); return x[max(0,i[0]-500):i[-1]+2000]
nars={}
def say(who,txt,out):
    v,sp,pi=toons.CAST[who]
    if who not in nars:
        c=util.load_config(); c['tts'].update(kokoro_voice=v,kokoro_speed=sp/pi,fallback=None); nars[who]=tts.Narrator(c)
    raw=out.with_suffix('.r.wav'); nars[who].say(txt,raw)
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(raw),'-af',f'asetrate={int(R*pi)},aresample={R}','-ac','1',str(out)],check=True)
scenes=[];parts=[];t=0
for k,(who,line) in enumerate(E):
    txt=re.sub(r'\{([^|]*)\|[^}]*\}',r'\1',line).replace('*',''); cap=re.sub(r'\{[^|]*\|([^}]*)\}',r'\1',line)
    txt=re.sub(r'\b[A-Z]{2,}\b',lambda m:m[0] if m[0] in('PM','ATP') else m[0].lower(),txt); w=d/f'{k}.wav'; tag=f'{toons.CAST[who]}{txt}'; tf=d/f'{k}.txt'
    if not(w.exists() and tf.exists() and tf.read_text()==tag): say(who,txt,w); tf.write_text(tag)
    x=trim(rd(w)); x=x/np.sqrt(np.mean(x[np.abs(x)>.02]**2))*.13; dur=len(x)/R; last=k==len(E)-1; pause=.35 if last else .12
    toks=cap.split(); wt=np.array([len(re.sub(r'\W','',q))+1.6+(2.6 if q[-1] in '.?!' else 1.4 if q[-1] in ',:' else 0) for q in toks]); wt[-1]-=2.4
    c=np.concatenate([[0],np.cumsum(wt)])/wt.sum()*dur*.985; groups=[];cur=[]
    for i,q in enumerate(toks):
        cur.append(i); l=sum(len(toks[j]) for j in cur)
        if len(cur)==3 or l>=11 or q[-1] in '.,?!:' or i==len(toks)-1 or l+len(toks[i+1])>15: groups.append(cur);cur=[]
    cl=lambda q:re.sub(r'[*.:"]|,$','',q).upper()
    ws=[{'a':t+c[g[0]],'b':t+c[g[-1]+1],'t':[t+c[i] for i in g],'words':[cl(toks[i]) for i in g],'key':[int('*' in toks[i]) for i in g]} for g in groups]; ws[-1]['b']+=min(pause,.25)
    scenes.append(dict(start=t,end=t+dur+pause,say=dur,words=ws,who=who)); parts+=[x,np.zeros(int(pause*R))]; t+=dur+pause
nar=np.concatenate(parts); n=len(nar); T=n/R
hop=R/30; env=[float(np.nan_to_num(np.sqrt(np.mean(nar[int(max(0,i*hop-hop*.7)):int(i*hop+hop*.7)+1]**2)))) for i in range(int(T*30)+2)]; m=np.percentile([e for e in env if e>.01],88); env=[round(min(1,max(0,(e/m-.10))),3) for e in env]
json.dump(dict(dur=T,long=False,scenes=scenes,env=env),open(f'/tmp/x/t_{name}.json','w')); print(name,'%.1fs'%T,len(scenes),[round(s['end']-s['start'],1) for s in scenes])
fx=np.zeros(n+R*3); rng=np.random.default_rng(3)
def put(at,s,v):
    i=int(at*R)
    if 0<=i<n: fx[i:i+len(s)]+=s[:len(fx)-i]*v
def boing(f=260,l=.28):
    q=np.arange(int(l*R))/R; return np.sin(2*np.pi*np.cumsum(f+f*.9*q/l+40*np.sin(2*np.pi*22*q))/R)*np.exp(-q*11)
def ding(f=1320):
    q=np.arange(int(.7*R))/R; return (np.sin(2*np.pi*f*q)+.4*np.sin(2*np.pi*f*2.01*q))*np.exp(-q*8)/1.4
def bub():
    q=np.arange(int(.09*R))/R; f=rng.uniform(500,1100); return np.sin(2*np.pi*np.cumsum(f+f*8*q)/R)*np.exp(-q*40)
S=[s['start'] for s in scenes]; put(0,boing(200,.35),.4)
for a in S[1:]: put(max(0,a-.13),audio._whoosh(rng),.10); put(a,audio._pop(),.35)
SFX=getattr(toons,'SFX',{}).get(name)
if SFX: SFX(dict(put=put,S=S,T=T,boing=boing,ding=ding,bub=bub,pop=audio._pop,boom=audio._boom,rng=rng,scenes=scenes,np=np,R=R))
# bouncy cartoon music: plucked bass, off-beat chords, light shaker
bpm=toons.BPM.get(name,116) if hasattr(toons,'BPM') else 116; b=60/bpm; mus=np.zeros(n+R*2)
def pl(at,f,l,v,kind=0):
    q=np.arange(int(l*R))/R; s=(np.sin(2*np.pi*f*q)+(.5*np.sin(4*np.pi*f*q)+.25*np.sin(6*np.pi*f*q) if kind==0 else .35*np.sin(8*np.pi*f*q)))*np.exp(-q*(7 if kind==0 else 12)); s[:80]*=np.linspace(0,1,80); i=int(at*R); 
    if i<n: mus[i:i+len(s)]+=s[:len(mus)-i]*v
mid=lambda m:440*2**((m-69)/12); prog=[(48,(64,67,72)),(45,(64,69,72)),(41,(65,69,72)),(43,(62,67,71))]; mel=[76,None,79,76,None,74,72,None,72,None,76,74,None,71,67,None]
for i in range(int(T/b)+1):
    r,ch=prog[(i//4)%4]; at=i*b; pl(at,mid(r if i%2==0 else r+7-12*(i%4==3)),.35,.30)
    for q in ch: pl(at+b/2,mid(q),.16,.09,1)
    for j in(0,1):
        m0=mel[(i*2+j)%16]
        if m0 and (i//16)%2==0: pl(at+j*b/2,mid(m0),.3,.10,1)
    s=rng.standard_normal(int(.04*R))*np.exp(-np.arange(int(.04*R))/R*90); k=int((at+b/2)*R); 
    if k<n: mus[k:k+len(s)]+=s*.05
e=np.convolve(np.abs(nar),np.ones(int(.12*R))/int(.12*R),'same'); mix=nar*1.9+fx[:n]*.7+mus[:n]*.42/(1+7*e); fade=int(.25*R); mix[-fade:]*=np.linspace(1,.2,fade)
mix=np.tanh(mix); o=(mix/np.abs(mix).max()*.95*32767).astype(np.int16)
with wave.open(str(d/'mix.wav'),'wb') as f: f.setnchannels(1);f.setsampwidth(2);f.setframerate(R);f.writeframes(o.tobytes())
