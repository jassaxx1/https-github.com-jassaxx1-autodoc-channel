"""Voice, timing and sound for xmas.py episodes: say2.py <name>"""
import sys,json,re,wave,numpy as np
from pathlib import Path
sys.path.insert(0,'/home/user/https-github.com-jassaxx1-autodoc-channel')
from autodoc import tts,audio,util
import xmas,trend,ny,gym
name=sys.argv[1]; E=xmas.EPS[name]; long=E['kind']=='long'
cfg=util.load_config(); cfg['tts']['kokoro_speed']=1.05 if long else 1.16
N=tts.Narrator(cfg); d=Path(f'/tmp/x/a_{name}'); d.mkdir(exist_ok=True); R=44100
def rd(p):
    with wave.open(str(p)) as f: return np.frombuffer(f.readframes(f.getnframes()),np.int16).astype(float)/32768
def trim(x):
    i=np.flatnonzero(np.abs(x)>.012); return x[max(0,i[0]-600):i[-1]+2200]
scenes=[];parts=[];t=0;chap=[];ch=None;k=0
L=[l for l in E['lines']]
for n,line in enumerate(L):
    if line.startswith('#'): ch=line[1:].strip(); chap.append([None,ch]); continue
    say=re.sub(r'\{([^|]*)\|[^}]*\}',r'\1',line).replace('*',''); cap=re.sub(r'\{[^|]*\|([^}]*)\}',r'\1',line)
    say=re.sub(r'\b[A-Z]{2,}\b',lambda m:m[0] if m[0] in('PM','US') else m[0].lower(),say)
    if chap and chap[-1][0] is None: chap[-1][0]=t
    w=d/f'{k}.wav'
    if not w.exists() or (d/f'{k}.txt').exists() is False or (d/f'{k}.txt').read_text()!=say: N.say(say,w); (d/f'{k}.txt').write_text(say)
    x=trim(rd(w)); dur=len(x)/R
    last=n==len(L)-1; nxt=L[n+1] if not last else ''
    pause=(.9 if nxt.startswith('#') else .38) if long else .09
    if last: pause=1.4 if long else .12
    toks=cap.split(); wt=np.array([len(re.sub(r'\W','',q))+1.6+(2.6 if q[-1] in '.?!"' else 1.4 if q[-1] in ',:' else 0) for q in toks]); wt[-1]-=2.4 if toks[-1][-1] in '.?!' else 0
    c=np.concatenate([[0],np.cumsum(wt)])/wt.sum()*dur*.985
    groups=[];cur=[]
    for i,q in enumerate(toks):
        cur.append(i); l=sum(len(toks[j]) for j in cur)
        if long:
            if q[-1] in '.?!' or (q[-1]==',' and l>28) or l>58 or i==len(toks)-1: groups.append(cur);cur=[]
        elif len(cur)==3 or l>=11 or q[-1] in '.,?!:' or i==len(toks)-1 or l+len(toks[i+1])>15: groups.append(cur);cur=[]
    cl=lambda q:re.sub(r'[*.:"]|,$','',q).upper()
    ws=[{'a':t+c[g[0]],'b':t+c[g[-1]+1],'t':[t+c[i] for i in g],'words':[toks[i] if long else cl(toks[i]) for i in g],'key':[int('*' in toks[i]) for i in g]} for g in groups]
    ws[-1]['b']+=min(pause,.25)
    scenes.append({'start':t,'end':t+dur+pause,'say':dur,'words':ws,'chapter':ch}); parts+=[x,np.zeros(int(pause*R))]; t+=dur+pause; k+=1
nar=np.concatenate(parts); T=len(nar)/R; print(name,'%.1fs'%T,N.used,len(scenes)); json.dump({'dur':T,'long':long,'scenes':scenes,'chapters':chap},open(f'/tmp/x/t_{name}.json','w'))
n=len(nar); fx=np.zeros(n+R*3); rng=np.random.default_rng(3)
def put(at,s,v):
    i=int(at*R)
    if 0<=i<n: fx[i:i+len(s)]+=s[:len(fx)-i]*v
def thump(f=52):
    q=np.arange(int(.26*R))/R; return np.sin(2*np.pi*(f*q+9*(1-np.exp(-q*30))/30*6))*np.exp(-q*17)
def bell(f=1180):
    q=np.arange(int(.9*R))/R; return sum(a*np.sin(2*np.pi*f*r*q)*np.exp(-q*k) for r,a,k in((1,1,6),(2.01,.5,9),(3.02,.3,13)))/1.8
def jingle(at,v):
    for j in range(5): put(at+j*.17,bell(rng.choice([1180,1320,1480])),v*(.6+.4*(j%2==0)))
def gulp():
    q=np.arange(int(.2*R))/R; return np.sin(2*np.pi*np.cumsum(300-190*np.sin(np.pi*q/.2))/R)*np.sin(np.pi*q/.2)**.7
S=[s['start'] for s in scenes]
prev=None
for i,s in enumerate(S):
    new=scenes[i]['chapter']!=prev; prev=scenes[i]['chapter']
    if i==0: put(0,audio._boom(),.5); 
    elif long: put(max(0,s-.2),audio._whoosh(rng),.15 if new else .07); (put(s,audio._boom(),.3) if new else None)
    else: put(max(0,s-.16),audio._whoosh(rng),.15)
if name[0]=='x' and name not in('xeve','xleft'): jingle(.15,.16)
H=dict(put=put,S=S,T=T,gulp=gulp,pop=audio._pop,thump=thump,boom=audio._boom,jingle=jingle,scenes=scenes)
if name=='xeve':
    b=[];q=.1
    while q<T-.1:
        i=max(j for j in range(len(S)) if S[j]<=q+1e-6); b.append(round(q,3)); q+={0:.62,3:.72,4:.62,5:.5,7:.7,8:.55}.get(i,.8)
    json.dump(b,open('/tmp/x/beats_xeve.json','w'))
    for q in b: put(q,thump(),.5); put(q+.24,thump(66),.3)
if name=='xmilk':
    for j in range(8): put(S[3]+.2+j*(S[4]-S[3]-.8)/8,gulp(),.45)
    put(S[7]+1.6,audio._boom(),.5)
audio.generate_music(T+1,d/'m.wav','mebodyo-'+name); m=rd(d/'m.wav')[:n]
q=np.arange(n)/R; pulse=np.zeros(n)
if not long and name!='xeve':
    for b in np.arange(0,T,60/104):
        i=int(b*R); z=thump(44)[:n-i]; pulse[i:i+len(z)]+=z*.10
env=np.abs(nar); k=int(.12*R); env=np.convolve(env,np.ones(k)/k,'same'); duck=1/(1+9*env)
mix=nar*.95+fx[:n]*.8+(m*.15+pulse)*duck
mix=np.tanh(mix*1.05); o=(mix/np.abs(mix).max()*.95*32767).astype(np.int16)
with wave.open(str(d/'mix.wav'),'wb') as f: f.setnchannels(1);f.setsampwidth(2);f.setframerate(R);f.writeframes(o.tobytes())
