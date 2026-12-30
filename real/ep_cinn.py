"""Six old cinnamon (dalchini) remedies, which one to skip, and a safe amount. One shot per spoken line."""
from ep_champ import Y,WH,R,G
def shots():
    from sets4 import s_sticks as st,s_powder as pw,s_caps as cp,s_liver,s_organs,s_brain,s_tunnel,s_honey,s_paste,recut
    S=[lambda d:st(d,'drop'),lambda d:pw(d,'pile'),lambda d:s_organs(('stomach',d)),lambda d:s_honey(d),lambda d:s_tunnel('throat',2.0),lambda d:s_brain(d),lambda d:s_paste(d),lambda d:cp(d,'row'),lambda d:cp(d,'pan'),lambda d:pw(d,'spoon'),lambda d:st(d,'pair'),lambda d:s_liver(d),lambda d:s_organs(('side',d)),lambda d:st(d,'ceylon')]
    CUT={1:(.55,.30,-.12,0),2:(.5,.28,.12,0),3:(.55,.28,-.15,.02),5:(.5,.30,-.25,0),6:(.52,.22,-.18,0),7:(.52,.34,-.12,0),9:(.42,.24,.12,0),11:(.55,.26,.14,0),12:(.5,.30,.10,0)}   # line: where the second angle starts, how much closer, sideways, up
    def two(i,f): return lambda d:recut(f(d),d,*CUT[i])
    return [two(i,f) if i in CUT else f for i,f in enumerate(S)]
CHEAP={4}
CAP=(485,820)   # captions between x=75 and x=895
HEAD=[(0,-.4,[('6 OLD CINNAMON',92,Y),('REMEDIES',110,WH)]),(0,"THERE'S",[]),(1,0,[('DALCHINI',120,Y),('= CINNAMON',84,WH)]),(1,'1',[]),(2,0,[('2. NO APPETITE',94,Y),('with ajwain seeds',60,WH)]),(3,0,[('3. VOMITING',104,Y),('a pinch + honey',62,WH)]),(4,0,[('4. DRY COUGH',100,Y),('chew a small piece',60,WH)]),(5,0,[('5. STRESS',120,Y),('just smell it',64,WH)]),(6,0,[('6. HEADACHE',104,Y),('paste on the forehead',56,WH)]),(7,0,[('DO THEY WORK?',98,WH)]),(8,0,[('ABOUT THE SAME',98,Y),('no clear difference',60,WH)]),(9,'UP',[('MAX 1/2 TEASPOON',88,G),('a day, adults',62,WH)]),(10,0,[('PICK CEYLON',110,G),('many thin layers',62,WH)]),(11,0,[('CASSIA',130,R),('too much can bother the liver',52,WH)]),(12,0,[('STILL SICK?',108,WH),('SEE A DOCTOR',96,Y)]),(13,0,[('WHICH ONE DID',84,WH),('GRANDMA USE?',96,Y)])]
HEAD=[h for h in HEAD if h[2]]
TAG=[(0,1.3,'SKIP ONE!',540,560,R),(1,'1','1. BAD DIGESTION',540,560,WH),(6,'SKIP','SKIP THIS ONE',540,560,R),(10,0,'CEYLON',290,1130,G),(10,0,'CASSIA',765,1130,R),(7,'64','64 PEOPLE',540,430,Y),(7,'TOOK','CINNAMON',250,560,Y),(7,'FAKE','FAKE',780,560,WH),(8,0,'CINNAMON',250,560,Y),(8,0,'FAKE',780,560,WH)]
