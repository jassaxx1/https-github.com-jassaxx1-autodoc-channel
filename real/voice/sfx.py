"""Sound effects per Short. STOP = moments where the music cuts out for a joke."""
def kit(np,R,rng):
    def bub(): q=np.arange(int(.09*R))/R; f=rng.uniform(500,1100); return np.sin(2*np.pi*np.cumsum(f+f*8*q)/R)*np.exp(-q*40)
    def boing(f=200,l=.35): q=np.arange(int(l*R))/R; return np.sin(2*np.pi*np.cumsum(f+f*.9*q/l+40*np.sin(2*np.pi*22*q))/R)*np.exp(-q*11)
    def ding(f=1320): q=np.arange(int(.7*R))/R; return (np.sin(2*np.pi*f*q)+.4*np.sin(2*np.pi*f*2.01*q))*np.exp(-q*8)/1.4
    def rim(): # ba-dum-tss
        o=np.zeros(int(1.1*R)); q=np.arange(int(.16*R))/R; t=np.sin(2*np.pi*(150*q-120*q*q))*np.exp(-q*22); o[:len(t)]+=t; k=int(.13*R); o[k:k+len(t)]+=t*.9; k=int(.30*R); h=rng.standard_normal(len(o)-k); h=np.diff(h,prepend=0); o[k:]+=h*np.exp(-np.arange(len(h))/R*6)*.45; return o
    def swell(l=.9): q=np.arange(int(l*R))/R; return np.sin(2*np.pi*np.cumsum(120+260*q/l)/R)*np.sin(np.pi*q/l)**.6*.7
    return dict(bub=bub,boing=boing,ding=ding,rim=rim,swell=swell)
F={}; STOP={}
def champ(h):
    p,S,at,A=h['put'],h['S'],h['at'],h['audio']; r=h['rng']; p(0,A._pop(),.9); p(.02,A._boom(),.4)
    for a,b,n,v in((0,S[1],26,.14),(S[1],S[2],20,.2),(S[2],S[3],26,.16),(S[6],S[7],30,.16),(S[8],at(8,'FLAT'),24,.12),(S[14],S[15],30,.18)): [p(q,h['bub'](),v) for q in r.uniform(a,b,n)]
    p(S[2]+.3,h['swell'](),.22); p(at(7,'HUNGOVER')+.55,h['rim'](),.30); p(at(6,'BUFFET')-.1,h['boing'](),.3); p(at(8,'TRAGIC')-.05,h['boing'](150,.5),.25); p(S[9],A._boom(),.3); p(at(12,'CHEESE')+.05,h['ding'](),.14); p(at(10,'HELLO'),h['boing'](320,.25),.16); p(at(15,'THAT'),A._boom(),.4)
F['champ']=champ; STOP['champ']=lambda at,S:[(at(7,'STILL'),at(7,'HUNGOVER')+.5),(at(8,'TRAGIC')-.1,S[9]),(at(10,'HELLO')-.1,S[11]),(S[15],S[16])]
def wrap(h):
    p,S,at,A=h['put'],h['S'],h['at'],h['audio']; p(0,A._pop(),.9); p(.02,A._boom(),.4); [p(S[i],h['ding'](),.12) for i in(1,2,3,4)]; p(at(4,'CAUGHT')-.05,h['boing'](320,.25),.2); p(at(3,'SIGHS')-.05,h['swell'](),.2); p(S[5],A._boom(),.4); p(at(6,'BIRTHDAY')+.5,h['rim'](),.26); p(at(7,'HAND')-.05,h['boing'](150,.5),.25); p(at(2,'SWIM'),h['boing'](),.2)
F['wrap']=wrap; STOP['wrap']=lambda at,S:[(at(2,'PLEASE'),S[3]),(at(7,'WHICH'),S[8]),(at(8,'AWW'),S[9])]
def plunge(h):
    p,S,at,A=h['put'],h['S'],h['at'],h['audio']; p(0,A._pop(),.9); p(.02,A._boom(),.4); p(at(1,'GASP')-.1,h['swell'](.6),.25); p(S[3],A._boom(),.35); p(at(3,'BALANCE')+.4,h['rim'](),.26); p(at(4,'TOES'),h['boing'](),.25); p(S[6],h['ding'](),.14); p(at(7,'RUDE'),h['boing'](150,.5),.25); p(at(9,'COUSIN'),h['boing'](),.22)
F['plunge']=plunge; STOP['plunge']=lambda at,S:[(S[2],S[3]),(at(7,'RUDE')-.1,S[9]),(at(9,'NOT'),S[10])]
def cinn(h):
    p,S,at,A=h['put'],h['S'],h['at'],h['audio']; p(.13,A._boom(),.5); p(.36,A._pop(),.8); [p(S[i],h['ding'](),.12) for i in(1,2,3,4,5)]; p(at(3,'FANCY'),h['ding'](1760),.12); p(at(4,'BEAVER')+.35,h['rim'](),.26); p(at(5,'BAKERY')-.05,h['boing'](),.2); p(at(6,'SKIP')-.03,A._boom(),.4); [p(q,h['bub'](),.12) for q in h['rng'].uniform(S[7],S[7]+1.1,14)]; p(S[8],h['ding'](),.14); p(at(8,'AWKWARD')-.05,h['boing'](150,.5),.25); p(at(9,'DRY'),A._boom(),.35); p(S[10],h['swell'](),.2); p(S[11],A._boom(),.3); p(at(12,'RACK'),h['rim'](),.24); p(S[13],A._pop(),.7)
F['cinn']=cinn; STOP['cinn']=lambda at,S:[(at(6,'SKIP')-.1,S[7]),(at(8,'AWKWARD')-.1,S[9]),(at(9,'NEVER'),S[10])]
