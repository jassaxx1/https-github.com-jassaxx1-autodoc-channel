"""What a polar plunge does to your body."""
from ep_champ import Y,WH,R,G
B=(140,214,255)
def shots():
    from sets2 import s_heart,s_lungs,s_water,s_skin,s_tunnel,s_cut,s_brain
    gasp=lambda t:(.1 if t<.5 else .1+1.35*min(1,(t-.5)/.22) if t<1.5 else 1.45-.9*min(1,(t-1.5)/.8))
    return [lambda d:s_water(d,'above'),lambda d:s_skin(d),lambda d:s_lungs(d,20,'ice',gasp=gasp,heart=False,a=((.7,-6.8,13.6),(-.4,-5.6,13.1))),lambda d:s_heart(d,110,'ice',rise=50,cold=1),lambda d:s_tunnel('blood',2.6,cells=200),lambda d:s_water(d,'low'),lambda d:s_lungs(d,22,'ice',a=((-1.8,-7.2,13.5),(1.2,-6.2,13.0))),
     lambda d:s_heart(d,80,'blue',cold=1,a=((1.5,-4.0,13.3),(-.4,-3.5,13.15))),lambda d:s_water(d,'dive'),lambda d:s_heart(d,84,'wine'),lambda d:s_water(d,'above')]
CHEAP={4}
HEAD=[(0,0,[('POLAR PLUNGE?',108,B),("ON NEW YEAR'S DAY?",84,WH)]),(1,0,[('SECOND 1',130,B),('YOU GASP',104,WH)]),(2,0,[('COLD SHOCK',118,B)]),(3,.2,[('30 SECONDS',118,WH),('IT PEAKS',110,R)]),(4,.3,[('VESSELS SQUEEZE',92,WH),('blood moves to your organs',56,B)]),(5,'25',[('HEAT LOSS',100,WH),('25x FASTER THAN AIR',80,B)]),
 (6,.2,[('YOU FEEL AMAZING',92,Y)]),(7,0,[('AFTERDROP',124,B),('coldest AFTER you get out',56,WH)]),(8,.2,[('GO SLOW',120,Y),('NEVER ALONE',110,R)]),(9,0,[('HEART OR LUNG PROBLEM?',72,WH),('ASK YOUR DOCTOR',94,Y)]),(10,'YES',[('YES OR NO?',130,Y)])]
TAG=[]
CUTS={0:[(0,8,0,1.6,1,.5,.5),(.9,2,5,1.4,1.1,.5,.45),(1.8,3,0,1.4,1.1,.5,.45)],1:[('AND',2,10,1,1,.5,.5),('STOP',1,None,1,1.25,.5,.5)],2:[('THAT',8,20,1,1,.5,.5)],3:[('LIKE',3,None,1,1.35,.55,.45)],4:[('MOVES',4,None,1,1.4,.5,.5),('SORRY',1,90,1,1,.5,.5)],5:[('BUT',7,30,1,1,.5,.5),('FASTER',5,None,1,1.25,.5,.5)],6:[('TELL',6,None,1,1.4,.5,.42)],7:[("IT'S",1,70,1,1.2,.5,.5),('POINT',7,None,1,1.35,.5,.45)]}
