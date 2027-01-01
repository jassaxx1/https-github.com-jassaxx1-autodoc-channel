"""What does creatine actually do inside you?"""
from ep_champ import Y,WH,R,G
B=(140,214,255)
def shots():
    from sets3 import s_powder,s_organs,s_arm,s_fibres,s_skin,s_kidneys,s_legs,s_abs
    return [lambda d:s_powder(d),lambda d:s_organs(('side',d)),lambda d:s_abs(d,'blue',crunch=0),lambda d:s_arm(d),lambda d:s_arm(d,'hold','wine'),lambda d:s_fibres(d,'pull'),lambda d:s_fibres(d,'swell','blue'),lambda d:s_skin(d,0),lambda d:s_kidneys(d),lambda d:s_arm(d,'lift','violet')]
CHEAP=set()
HEAD=[(0,0,[('WHAT CREATINE',96,WH),('DOES INSIDE YOU',88,Y)]),(1,'HALF',[('ABOUT HALF',108,Y),('you make yourself',60,WH)]),(2,'95',[('95%',170,Y),('IN YOUR MUSCLES',88,WH)]),(3,'ATP',[('ATP',160,Y),('your fast fuel',60,WH)]),(4,'ONE',[('+1 REP',160,G)]),(5,'STEROID',[('NOT A STEROID',96,WH)]),(6,'WATER',[('IT IS WATER',112,B),('at first, some of it',56,WH)]),(7,0,[('HAIR LOSS?',112,WH),('mostly no link',64,G)]),(8,0,[('KIDNEYS?',120,WH),('PROBLEMS? ASK A DOCTOR',64,Y)]),(9,'BATTERY',[('SPARE BATTERY',98,Y),('YOU STILL LIFT',88,WH)])]
TAG=[]
CUTS={0:[('INSIDE',9,30,1.5,1.1,.5,.45),('NO',0,None,1,1.4,.55,.45)],1:[('THE',1,None,1,1.4,.5,.35)],2:[('HERE',2,None,1,1.4,.5,.55)],3:[('BURN',5,10,1,1,.5,.5),('LIKE',3,None,1,1.2,.5,.45)],4:[('SO',4,None,1,1.3,.5,.45)],5:[('AND',9,20,1,1,.5,.5),('RELAX',5,None,1,1.3,.5,.5)],6:[('SOME',6,None,1,1.4,.6,.4)],8:[(1.9,8,None,1,1.4,.3,.45),(4.2,8,None,1,1.05,.5,.5)]}
