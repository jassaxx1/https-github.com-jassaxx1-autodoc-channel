"""Why does champagne hit you faster? python champ.py <first frame> <last frame> [step]  or  python champ.py look"""
import sys,os; from sets import *
SH=[(0,1.749,lambda:s_flute('hero')),(1.749,2.70,lambda:s_tunnel('throat',4.2,bubbles=60,gold=50)),(2.70,4.473,lambda:s_cut('fill',1.77)),(4.473,7.15,lambda:s_organs(('stomach',2.68))),(7.15,8.71,lambda:s_organs(('gut',1.56))),(8.71,9.98,lambda:s_villi(1.27)),
(9.98,11.93,lambda:s_tunnel('gut',2.6,bubbles=110,gold=40)),(11.93,14.65,lambda:s_cut('push',2.72)),(14.65,20.362,lambda:s_flute('two')),(20.362,23.13,lambda:s_tunnel('blood',1.6,cells=230,gold=80)),(23.13,24.796,lambda:s_brain(1.67)),(24.796,28.921,lambda:s_cut('fade',4.13)),
(28.921,31.129,lambda:s_food(2.21)),(31.129,33.11,lambda:s_brain(1.98,1)),(33.11,34.347,lambda:s_flute('macro')),(34.347,36.5,lambda:s_keys(2.1))]
N=1093; W,H,SPP=int(os.environ.get('RW',720)),int(os.environ.get('RH',1280)),int(os.environ.get('SPP',14))
def run(frames,out):
    import time; cur=None
    for n in frames:
        t=n/30; i=max(k for k,s in enumerate(SH) if t>=s[0]-1e-6)
        if i!=cur: reset(); f=SH[i][2](); cur=i
        p=f'{out}/{n:05d}.jpg'
        if os.path.exists(p): continue
        T=time.time(); f(t-SH[i][0]); shot(p,W,H,SPP); print('FRAME',n,'shot',i,round(time.time()-T,1),flush=True)
if __name__=='__main__':
    a=sys.argv[1:]
    if a[0]=='look':
        os.makedirs('look',exist_ok=True); ids=[int(x) for x in a[1:]] or range(len(SH)); run([int((SH[i][0]*.4+SH[i][1]*.6)*30) for i in ids],'look')
    else: os.makedirs('f',exist_ok=True); run(range(int(a[0]),min(N,int(a[1])+1),int(a[2]) if len(a)>2 else 1),'f')
