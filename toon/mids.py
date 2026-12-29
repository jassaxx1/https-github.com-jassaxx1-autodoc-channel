import json,sys
T=json.load(open(f't_{sys.argv[1]}.json')); f=float(sys.argv[2]) if len(sys.argv)>2 else .6
print(' '.join('%.2f'%(s['start']+(s['end']-s['start'])*f) for s in T['scenes']))
