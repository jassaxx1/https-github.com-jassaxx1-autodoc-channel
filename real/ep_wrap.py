"""Your body's 2026 Wrapped."""
from ep_champ import Y,WH,R,G
def shots():
    from sets2 import s_heart,s_lungs,s_eye,s_cells,s_brain,s_tunnel
    return [lambda d:s_lungs(d,14,'violet',a=((-2.6,-7.8,13.6),(1.6,-6.4,13.1))),lambda d:s_heart(d,72,'wine'),lambda d:s_tunnel('blood',2.3,cells=230),lambda d:s_lungs(d,20,'teal',heart=False,a=((.6,-6.6,13.6),(-.5,-5.6,13.1))),lambda d:s_eye(d,tuple(x*d for x in(.30,.62,.90))),
     lambda d:s_cells(d,cam_=((0,-6.5,.2),(.5,-4.4,.1))),lambda d:s_cells(d,230,((-.6,-5.2,.6),(1.6,-8.6,-.3)),fall=3),lambda d:s_brain(d),lambda d:s_heart(d,72,'violet',a=((1.6,-4.0,13.3),(-.3,-3.5,13.15)))]
CHEAP={2}
HEAD=[(0,0,[('YOUR BODY',104,WH),('2026 WRAPPED',112,Y)]),(1,'37',[('37 MILLION',124,Y),('HEARTBEATS',100,WH)]),(2,'3',[('3 MILLION LITERS',96,Y),('OF BLOOD PUMPED',88,WH)]),(3,'7',[('7 MILLION+',124,Y),('BREATHS',110,WH)]),(4,'5',[('5 MILLION',124,Y),('BLINKS',110,WH)]),
 (5,0,[('#1',170,Y),('RED BLOOD CELLS',92,WH)]),(6,'75',[('75 TRILLION',118,Y),('NEW CELLS IN A YEAR',76,WH)]),(7,.3,[('24/7',150,WH),('no thank-you card',60,Y)]),(8,'2027',[('2027',170,Y)])]
TAG=[]
CUTS={0:[(0,1,0,1,1,.5,.5),(.7,4,20,1,1,.5,.5),(2.0,0,None,1,1,.5,.5),(3.2,2,0,1,1,.5,.5)],1:[('ZERO',1,None,1,1.35,.55,.45)],2:[("THAT'S",1,60,1,1,.5,.5),('PLEASE',2,None,1,1.25,.5,.5)],3:[('ABOUT',3,None,1,1.4,.7,.5)],4:[('AND',4,None,1,1.4,.45,.52)],5:[('YOUR',5,None,1,1.3,.5,.45)],
 6:[('AND',5,20,1,1,.5,.5)],7:[('STRESSED',1,20,1,1.2,.5,.5),('OR',4,0,1,1,.5,.5),('WHICH',7,None,1,1.3,.5,.45)],8:[('AWW',8,None,1,1.35,.5,.5)]}
