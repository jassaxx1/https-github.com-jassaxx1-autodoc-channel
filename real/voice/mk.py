import sys,re,json,os; from lines import L
ep=sys.argv[1]; v=sys.argv[2]; os.makedirs(f'{ep}_{v}',exist_ok=True); J=[]
for sd in(1,2,3):
    for i,(l,x) in enumerate(L[ep]):
        s=re.sub(r'\{([^|]*)\|[^}]*\}',r'\1',l).replace('*',''); s=re.sub(r'\b[A-Z]{2,}\b',lambda m:m[0].lower(),s)
        J.append([f'ref_{v}.wav',s,f'{ep}_{v}/{i:02d}_{sd}.wav',x,.35,sd*11+i])
json.dump(J,open(f'{ep}_{v}.json','w'))
