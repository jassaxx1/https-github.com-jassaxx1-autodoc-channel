import json,sys
from faster_whisper import WhisperModel
import subprocess,numpy as np
rd=lambda n:np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'a_{n}/mix.wav','-ar','16000','-ac','1','-f','f32le','-'],capture_output=True).stdout,np.float32)
m=WhisperModel('tiny.en',compute_type='int8',cpu_threads=2)
for n in('grapes','kiss','heart'):
    s,_=m.transcribe(rd(n),word_timestamps=True); W=[w for x in s for w in x.words]
    print(n,' '.join(w.word.strip() for w in W))
    T=json.load(open(f't_{n}.json')); C=[(t,q) for S in T['scenes'] for g in S['words'] for t,q in zip(g['t'],g['words'])]
    import re,difflib
    a=[re.sub(r'\W','',w.word).lower() for w in W]; b=[re.sub(r'\W','',q).lower() for t,q in C]
    e=[(C[j+k][0]-W[i+k].start,C[j+k][1],round(C[j+k][0],1)) for i,j,l in difflib.SequenceMatcher(None,a,b,False).get_matching_blocks() for k in range(l)]
    d=sorted(abs(x[0]) for x in e); print(' median err %.2f p90 %.2f'%(d[len(d)//2],d[int(len(d)*.9)]),[(round(x[0],2),)+x[1:] for x in e if abs(x[0])>.4])
    # snap captions to the heard words, filling gaps in between
    toks=[(S,g,i) for S in T['scenes'] for g in S['words'] for i in range(len(g['words']))]; t=[None]*len(toks)
    for i,j,l in difflib.SequenceMatcher(None,a,b,False).get_matching_blocks():
        for k in range(l): t[j+k]=float(W[i+k].start)
    old=[g['t'][i] for S,g,i in toks]
    for k,(S,g,i) in enumerate(toks):      # only trust times inside the right line
        if t[k] is not None and not S['start']-.25<=t[k]<=S['end']: t[k]=None
        if g is S['words'][0] and i==0: t[k]=S['start']
    known=[k for k in range(len(t)) if t[k] is not None]
    for x,y in zip(known,known[1:]+[None]):
        end=toks[x][0]['end'] if y is None else t[y]; o1=old[y] if y is not None else end
        for k in range(x+1,y if y is not None else len(t)): t[k]=t[x]+(old[k]-old[x])/max(.01,o1-old[x])*(end-t[x])
    for k in range(1,len(t)): t[k]=max(t[k],t[k-1]+.03)
    for k,(S,g,i) in enumerate(toks): g['t'][i]=round(t[k]-.03 if i or g is not S['words'][0] else t[k],3)
    for S in T['scenes']:
        for g in S['words']: g['a']=g['t'][0]
        for p,q in zip(S['words'],S['words'][1:]): p['b']=q['a']
        S['words'][-1]['b']=S['end']
    print(' shortest caption %.2f s'%min(g['b']-g['a'] for S in T['scenes'] for g in S['words'])); json.dump(T,open(f't_{n}.json','w'))
