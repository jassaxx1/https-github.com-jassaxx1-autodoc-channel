"""Where does your protein shake actually go?"""
from ep_champ import Y,WH,R,G
B=(140,214,255)
def shots():
    from sets3 import s_drink,s_cut,s_villi,s_arm,s_skin,s_tunnel,s_kidneys,s_fat,s_organs
    return [lambda d:s_drink(d,'shake'),lambda d:s_organs(('stomach',d)),lambda d:s_villi(d),lambda d:s_arm(d),lambda d:s_skin(d,0),lambda d:s_tunnel('blood',2.0,cells=150,gold=100),lambda d:s_kidneys(d),lambda d:s_fat(d),lambda d:s_arm(d,'lift','violet'),lambda d:s_kidneys(d,'blue',a=((1.9,-3.6,11.0),(-1.0,-4.0,11.5)))]
CHEAP={2,5}
HEAD=[(0,0,[('WHERE DOES YOUR',88,WH),('PROTEIN SHAKE GO?',82,Y)]),(1,0,[('1. STOMACH',112,Y)]),(2,0,[('2. SMALL INTESTINE',80,Y),('amino acids enter blood',54,WH)]),(3,'MUSCLES',[('3. MUSCLES',112,Y),('repair and grow',62,WH)]),(4,0,[('HAIR, SKIN',108,WH),('AND ORGANS TOO',86,Y)]),(5,0,[('TOO MUCH?',120,WH),('NO STORAGE',108,R)]),(6,'KIDNEYS',[('OUT AS PEE',116,Y)]),(7,0,[('THE REST?',108,WH),('ENERGY OR FAT',94,Y)]),(8,'WORKOUT',[('THE WORKOUT',98,G),('builds the muscle',60,WH)]),(9,0,[('KIDNEY PROBLEMS?',84,WH),('ASK YOUR DOCTOR',86,Y)])]
TAG=[]
CUTS={0:[('SO',1,20,1,1.15,.5,.5),('STRAIGHT',3,30,1,1,.5,.5),('HA!',0,None,1,1.35,.5,.55)],1:[('CUT',1,None,1,1.4,.6,.4)],2:[('TINY',2,None,1,1.3,.5,.5),('SLIP',5,10,1,1,.5,.5)],3:[('MUSCLES',3,None,1,1.3,.45,.45)],4:[('ORGANS',1,20,1,1,.5,.5)],5:[('STORE',5,None,1,1.4,.5,.5)],6:[(0,1,40,1,1.4,.4,.35),(1.8,6,None,1,1,.5,.5),('VERY',6,None,1,1.4,.3,.45)],7:[('STORED',7,None,1,1.35,.5,.5)],8:[('WORKOUT',8,None,1,1.3,.45,.45)]}
