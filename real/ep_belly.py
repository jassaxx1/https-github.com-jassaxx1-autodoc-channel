"""Why is belly fat so hard to lose?"""
from ep_champ import Y,WH,R,G
B=(140,214,255)
def shots():
    from sets3 import s_abs,s_layers,s_fat,s_tunnel,s_legs,s_organs,s_lungs,s_fibres,s_cells
    return [lambda d:s_abs(d),lambda d:s_layers(d),lambda d:s_abs(d,'violet',a=((2.4,-5.6,11.4),(-.8,-4.6,11.0))),lambda d:s_tunnel('blood',2.2,cells=170,gold=70),lambda d:s_fat(d,'violet',leave=1),lambda d:s_fat(d,'wine',a=((1.8,-4.4,-.8),(-.8,-5.6,.6))),lambda d:s_organs(('gut',d)),lambda d:s_legs(d,'green'),lambda d:s_lungs(d,20,'teal',heart=False),lambda d:s_legs(d,'blue',a=((7.0,-10.2,6.0),(9.0,-8.6,5.2)))]
CHEAP={3,4,5}
HEAD=[(0,0,[('WHY IS BELLY FAT',84,WH),('SO HARD TO LOSE?',88,Y)]),(1,'FAT',[('FAT ON TOP',104,Y),('MUSCLE BELOW',84,R)]),(2,'6',[('6 WEEKS OF ABS',92,WH),('NO CHANGE',116,R)]),(3,0,[('MUSCLES CANNOT',84,WH),('EAT THE FAT NEXT DOOR',70,Y)]),(4,0,[('IT COMES OFF',92,WH),('ALL OVER',120,Y)]),(5,0,[('YOUR GENES',104,Y),('pick the storage spot',56,WH)]),(6,'DEEPER',[('THE DEEP FAT',96,WH),('IS THE RISKY ONE',84,R)]),(7,0,[('MOVE YOUR',100,WH),('WHOLE BODY',112,G)]),(8,'BREATH',[('YOU BREATHE',96,WH),('MOST OF IT OUT',92,Y)]),(9,'GET',[('GET MOVING',116,G)])]
TAG=[]
CUTS={0:[('BELLY',1,20,1,1,.5,.5),('PAYING',0,None,1,1.3,.5,.55)],1:[(0,0,40,1,1.2,.5,.5),('FAT',1,None,1,1,.5,.5),('LIKE',4,10,1,1,.5,.5)],2:[('BELLY',1,60,1,1.3,.5,.5)],3:[(0,0,20,1,1.4,.5,.6),('IT',4,40,1,1,.5,.5),('TRAVEL',3,None,1,1,.5,.5)],4:[('ALL',7,20,1,1,.5,.5),('AND',4,None,1,1.4,.5,.5)],5:[('ABOUT',9,20,1,1,.5,.5),('SO',5,None,1,1.4,.45,.5)],6:[("THAT'S",6,None,1,1.35,.5,.5)],8:[('YES',8,None,1,1.35,.3,.5)]}
