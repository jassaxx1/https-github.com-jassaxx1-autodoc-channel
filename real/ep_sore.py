"""Why your first workout hurts two days later"""
from ep_champ import Y,WH,R,G
B=(140,214,255)
def shots():
    from sets3 import s_arm,s_fibres,s_legs,s_tunnel,s_kidneys
    return [lambda d:s_legs(d,'wine',rate=.45),lambda d:s_arm(d),lambda d:s_fibres(d,'tear'),lambda d:s_arm(d,'lower','violet'),lambda d:s_tunnel('blood',2.4,cells=200),lambda d:s_fibres(d,'swell','wine'),lambda d:s_legs(d,'blue',a=((-5.4,-6.2,7.4),(-4.6,-7.0,6.4)),to=((0,0,6.4),(0,0,5.9)),rate=.6),lambda d:s_arm(d,'lift','teal'),lambda d:s_legs(d,'green'),lambda d:s_kidneys(d)]
CHEAP={4}
HEAD=[(0,0,[('WHY IT HURTS MORE',84,WH),('2 DAYS LATER',112,Y)]),(1,'FINE',[('DAY 1: FINE',112,G)]),(2,'FIBERS',[('TINY DAMAGE',108,R),('inside the fibers',60,WH)]),(3,0,[('LOWERING THE WEIGHT',72,WH),('DOES MOST OF IT',88,Y)]),(4,0,[('NOT LACTIC ACID',92,R)]),(5,0,[('WHY THE DELAY?',96,WH),('not fully known',62,Y)]),(6,0,[('PEAK: DAYS 1 TO 3',88,R)]),(7,'ADAPT',[('MUSCLES ADAPT',98,G),('next time hurts less',58,WH)]),(8,'LIGHT',[('GO LIGHT',124,G),('NOT ZERO',110,WH)]),(9,0,[('SEVERE PAIN?',98,WH),('BROWN PEE? GET HELP',78,R)])]
TAG=[]
CUTS={0:[('TWO',2,5,1,1,.5,.5)],1:[('MAYBE',1,None,1,1.3,.5,.45),('FLEX',7,40,1,1,.5,.5)],2:[('TINY',2,None,1,1.4,.5,.5)],3:[('STRETCHING',3,None,1,1.35,.5,.45)],4:[("THAT'S",4,None,1,1.35,.5,.5),('ALIBI',4,None,1,1.7,.5,.5)],5:[('NOBODY',0,20,1,1,.5,.5),('LEADING',5,None,1,1.2,.5,.5)],6:[('HELLO',6,None,1,1.35,.5,.55)],7:[('SAME',7,None,1,1.3,.5,.45)],9:[(2.8,9,None,1,1.4,.3,.45)]}
