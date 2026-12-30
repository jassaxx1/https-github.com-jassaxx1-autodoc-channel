"""Why does champagne hit you faster? One shot per spoken line."""
Y=(255,214,64); WH=(255,255,255); R=(255,92,84); G=(140,236,150)
def shots():
    from sets import s_flute as fl,s_tunnel as tn,s_cut as cut,s_organs as org,s_villi,s_brain,s_food,s_keys
    return [lambda d:fl('hero',d),lambda d:tn('throat',4.0,bubbles=60,gold=50),lambda d:cut('fill',d),lambda d:org(('stomach',d)),lambda d:org(('gut',d)),lambda d:s_villi(d),lambda d:tn('gut',2.4,bubbles=110,gold=40),lambda d:cut('push',d),
     lambda d:fl('two',d),lambda d:tn('blood',1.6,cells=230,gold=80),lambda d:s_brain(d),lambda d:cut('fade',d),lambda d:s_food(d),lambda d:s_brain(d,1),lambda d:fl('macro',d),lambda d:s_keys(d)]
CHEAP={1,5,6,9}   # slow, soft shots that need fewer samples
HEAD=[(0,0,[('WHY DOES CHAMPAGNE',78,WH),('HIT YOU FASTER?',98,Y)]),(2,0,[('IT FILLS WITH GAS',92,Y)]),(3,.4,[('STOMACH',104,WH),('takes in a little alcohol',56,Y)]),(5,0,[('SMALL INTESTINE',96,WH),('takes in most of it',60,Y)]),
 (6,.2,[('BUBBLES PUSH IT',92,WH),('THERE SOONER?',92,Y)]),(7,0,[('THE LEADING IDEA',88,WH),('NOT PROVEN YET',92,R)]),(8,'12',[('12 PEOPLE',120,WH),('tested both',60,Y)]),(9,.3,[('MORE ALCOHOL',104,Y),('IN THE BLOOD',92,WH)]),(10,0,[('SLOWER',120,R),('REACTIONS',104,WH)]),
 (11,.2,[('IT FADES',120,WH),('in under an hour',64,Y)]),(12,'EAT',[('EAT FIRST',136,G)]),(13,.2,[('NOT IN YOUR HEAD',92,WH)]),(14,0,[('PROBABLY',84,WH),('THE BUBBLES',112,Y)]),(15,0,[('DRINKING?',108,WH),("DON'T DRIVE",124,R)])]
TAG=[(8,'CHAMPAGNE','WITH BUBBLES',485,1480,Y,'THEN'),(8,'THEN','FLAT',485,1480,WH)]
# extra cuts, so something changes every 2 to 4 seconds and the film opens on rushing bubbles
CUTS={0:[(0,14,0,1.2,1,.5,.5),(1.25,0,18,1.35,1,.5,.5)],5:[('NO',5,None,1,1.35,.5,.62)],7:[('SCIENCE',7,None,1,1.45,.55,.50)],8:[('12',8,None,1,1.22,.5,.42),('CHAMPAGNE',0,30,1,1.1,.5,.4),('THEN',8,None,1,1.75,.72,.38)],11:[('AND',11,None,1,1.4,.6,.48)]}
