"""Voice + timing + sound for one episode: say.py <name>"""
import sys,json,re,wave,numpy as np
from pathlib import Path
sys.path.insert(0,'/home/user/https-github.com-jassaxx1-autodoc-channel')
from autodoc import tts,audio,util
import eps
name=sys.argv[1]; E=eps.EPS[name]; cfg=util.load_config(); cfg['tts']['kokoro_speed']=1.16
N=tts.Narrator(cfg); d=Path(f'/tmp/x/a_{name}'); d.mkdir(exist_ok=True); R=44100
def rd(p):
    with wave.open(str(p)) as f: return np.frombuffer(f.readframes(f.getnframes()),np.int16).astype(float)/32768
def trim(x):
    e=np.abs(x)>.012; i=np.flatnonzero(e); return x[max(0,i[0]-600):i[-1]+2200]
scenes=[];parts=[];t=0
for k,(say,cap,pause) in enumerate(E['lines']):
    w=d/f'{k}.wav'; N.say(say,w); x=trim(rd(w)); dur=len(x)/R; cap=cap or say
    toks=cap.split(); wt=np.array([len(re.sub(r'\W','',q.replace('*','')))+1.6+(2.6 if q[-1] in '.?!' else 1.4 if q[-1] in ',:' else 0) for q in toks]); wt[-1]-=2.4 if toks[-1][-1] in '.?!' else 0
    c=np.concatenate([[0],np.cumsum(wt)])/wt.sum()*dur*.985
    groups=[];cur=[]
    for i,q in enumerate(toks):
        cur.append(i); L=sum(len(toks[j]) for j in cur)
        if len(cur)==3 or L>=11 or q[-1] in '.,?!:' or i==len(toks)-1 or L+len(toks[i+1])>15: groups.append(cur);cur=[]
    ws=[{'a':t+c[g[0]],'b':t+c[g[-1]+1],'t':[t+c[i] for i in g],'words':[re.sub(r'[*.,:]','',toks[i]).upper() for i in g],'key':[int('*' in toks[i]) for i in g]} for g in groups]
    ws[-1]['b']+=min(pause,.25)
    scenes.append({'start':t,'end':t+dur+pause,'say':dur,'words':ws}); parts+= [x,np.zeros(int(pause*R))]; t+=dur+pause
nar=np.concatenate(parts); T=len(nar)/R; print(name,'%.1fs'%T,N.used,[round(s['start'],2) for s in scenes]); json.dump({'dur':T,'scenes':scenes},open(f'/tmp/x/t_{name}.json','w'))
# sound design
n=len(nar); fx=np.zeros(n+R*3); rng=np.random.default_rng(3)
def put(at,s,v):
    i=int(at*R)
    if 0<=i<n: fx[i:i+len(s)]+=s[:len(fx)-i]*v
def thump(f=52):
    q=np.arange(int(.26*R))/R; return np.sin(2*np.pi*(f*q+9*(1-np.exp(-q*30))/30*6))*np.exp(-q*17)
def beat(at,v): put(at,thump(),v); put(at+.24,thump(66),v*.6)
def bell(f=392):
    q=np.arange(int(2.6*R))/R; return sum(a*np.sin(2*np.pi*f*r*q)*np.exp(-q*k) for r,a,k in((.5,.5,1.2),(1,1,1.7),(1.19,.5,2.2),(1.5,.35,2.6),(2,.5,3),(2.74,.25,4.5)))/2.4
def gulp():
    q=np.arange(int(.2*R))/R; return np.sin(2*np.pi*np.cumsum(300-190*np.sin(np.pi*q/.2))/R)*np.sin(np.pi*q/.2)**.7
S=[s['start'] for s in scenes]; W=[s['words'] for s in scenes]
for i,s in enumerate(S):
    put(max(0,s-.16 if i else 0),audio._boom() if i==0 else audio._whoosh(rng),.55 if i==0 else .16)
E['sfx'](dict(put=put,beat=beat,bell=bell,gulp=gulp,pop=audio._pop,boom=audio._boom,S=S,T=T,scenes=scenes))
audio.generate_music(T+1,d/'m.wav','mebodyo-'+name); m=rd(d/'m.wav')[:n]
q=np.arange(n)/R; pulse=np.zeros(n)
for b in np.arange(0,T,60/104): 
    i=int(b*R); z=thump(44)[:n-i]; pulse[i:i+len(z)]+=z*.10
env=np.abs(nar); k=int(.12*R); env=np.convolve(env,np.ones(k)/k,'same'); duck=1/(1+9*env)
mix=nar*.95+fx[:n]*.8+(m*.15+(pulse if E.get('pulse',1) else 0))*duck
mix=np.tanh(mix*1.05); audio_out=(mix/np.abs(mix).max()*.95*32767).astype(np.int16)
with wave.open(str(d/'mix.wav'),'wb') as f: f.setnchannels(1);f.setsampwidth(2);f.setframerate(R);f.writeframes(audio_out.tobytes())
