"""Walk for 10 minutes right after you eat"""
from ep_champ import Y,WH,R,G
B=(140,214,255)
def shots():
    from sets3 import s_legs,s_villi,s_tunnel,s_drink,s_kidneys,s_fibres,s_organs
    return [lambda d:s_legs(d),lambda d:s_villi(d),lambda d:s_tunnel('blood',2.0,cells=150,gold=130),lambda d:s_legs(d,'blue',a=((7.0,-10.2,6.0),(9.0,-8.6,5.2))),lambda d:s_fibres(d,'pull'),lambda d:s_drink(d),lambda d:s_tunnel('blood',1.8,cells=170,gold=110),lambda d:s_tunnel('gut',2.2,gold=70),lambda d:s_legs(d,'green',a=((-5.4,-5.2,2.6),(-4.6,-6.0,2.0)),to=((0,0,2.0),(0,0,1.8))),lambda d:s_legs(d,'violet')]
CHEAP={1,2,6,7}
HEAD=[(0,0,[('WALK 10 MINUTES',92,Y),('RIGHT AFTER YOU EAT',74,WH)]),(1,'SUGAR',[('SUGAR ENTERS',92,Y),('YOUR BLOOD',100,WH)]),(2,0,[('SITTING?',112,WH),('IT CLIMBS HIGHER',84,R)]),(3,'WALK',[('WALK',170,G)]),(4,'SUGAR',[('MUSCLES PULL',92,WH),('SUGAR IN',116,Y)]),(5,'12',[('12 PEOPLE',112,WH),('10 MIN = LOWER PEAK',74,G)]),(6,'30',[('30 MIN, BUT LATER',80,WH),('NO CLEAR DROP',92,R)]),(7,0,[('TIMING MATTERS',94,Y),('START RIGHT AWAY',80,WH)]),(8,0,[('EASY PACE',120,G)]),(9,0,[('WHO ARE YOU',100,WH),('WALKING WITH?',96,Y)])]
TAG=[]
CUTS={0:[(1.6,0,None,1,1.4,.5,.65),('YES',3,10,1,1,.5,.5)],1:[('POURING',2,10,1,1,.5,.5)],2:[('AND',2,None,1,1.4,.5,.5)],4:[(0,0,30,1,1.3,.5,.7),('AND',4,None,1,1,.5,.5)],5:[('10',9,10,1,1,.5,.5),('MADE',5,None,1,1.3,.5,.5)],6:[('LATER',7,20,1,1,.5,.5),('PEAK',6,None,1,1.35,.5,.5)],7:[('START',7,None,1,1.35,.5,.45)],8:[(0,3,0,1,1,.5,.5),('RUNNING',0,12,1,1.25,.5,.6)],9:[('THE',9,None,1,1.4,.5,.6)]}
