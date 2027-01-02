"""Renders a Short: python run.py <ep> <part> <parts>   |   python run.py <ep> look [shot ...]  |  python run.py <ep> ends"""
import sys,os,json,importlib,time; D=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,D)
W,H,SPP=int(os.environ.get('RW',864)),int(os.environ.get('RH',1536)),int(os.environ.get('SPP',16))
def main():
    from over import names; from lib import reset,shot
    ep=sys.argv[1]; T=json.load(open(f'{D}/sound/{ep}.json')); m=importlib.import_module('ep_'+ep); sh=m.shots(); S=T['scenes']; assert len(sh)==len(S),(len(sh),len(S)); d=[s['end']-s['start'] for s in S]
    if sys.argv[2]=='look': out='look'; J=[(i,int(d[i]*.6*30)) for i in ([int(x) for x in sys.argv[3:]] or range(len(sh)))]
    elif sys.argv[2]=='ends': out='ends'; J=[(i,k) for i in ([int(x) for x in sys.argv[3:]] or range(len(sh))) for k in(1,int(d[i]*30)-2)]
    else: out='f'; J=names(T)[int(os.environ.get('FROM',0)):][int(sys.argv[2])::int(sys.argv[3])]   # FROM: first frame still to do
    os.makedirs(out,exist_ok=True); cur=None
    for i,k in J:
        p=f'{out}/{i:02d}_{k:04d}.jpg'
        if os.path.exists(p) or out=='f' and os.path.exists(p.replace('f/','prev/',1)): continue
        t=time.time()
        if i!=cur: reset(); f=sh[i](d[i]); cur=i
        f(k/30); shot(p,W,H,int(SPP*.65) if i in m.CHEAP else SPP); print('FRAME',i,k,'%.1f'%(time.time()-t),flush=True)
main()
