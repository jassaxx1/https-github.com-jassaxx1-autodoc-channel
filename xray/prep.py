"""Merge the BodyParts3D meshes (CC BY 4.0) into a few groups for the X-ray scenes."""
import json,gzip,re,sys,numpy as np
M='/tmp/npm/dagno-anatomy-model-0.1.2/package/model/'
a=json.load(open(M+'atlas.json')); B=[gzip.open(M+c['gzip']).read() for c in a['chunks']]
def mesh(p):
    b=B[p['chunk']]; n=p['vertexCount']
    v=np.frombuffer(b,np.float32,n*3,p['positions']).reshape(-1,3)
    nn=np.frombuffer(b,np.int16,n*3,p['normals']).reshape(-1,3)
    span=p['normals']+n*6
    i=np.frombuffer(b,np.uint32,p['indexCount'],p['indices'])
    assert i.max()<n,(p['name'],i.max(),n)
    return v,nn,i.astype(np.uint32)
g={}
def put(k,p): g.setdefault(k,[]).append(p)
heartA=re.compile(r'coronary|interventricular|ventricular branch|posterior vein of left|conus branch|septal branch|atrial branch|cardiac vein',re.I)
for p in a['parts']:
    if re.search('intercostal|subcostal|lumbar|internal thoracic|musculophrenic|epigastric|phrenic|pericard|oesophag|esophageal',p['name'],re.I): continue
    n,s=p['name'],p['system']; lo,hi=p['bounds']; cy=(lo[1]+hi[1])/2; cx=(lo[0]+hi[0])/2
    if n!='Skin' and hi[1]<.9: 
        if s=='skeletal': put('bone',p)
        continue
    if n=='Skin': put('skin',p)
    elif n=='Tongue': put('tongue',p)
    elif n=='Epiglottis': put('epiglottis',p)
    elif n=='Esophagus': put('esophagus',p)
    elif n=='Stomach': put('stomach',p)
    elif n=='Trachea' or 'bronch' in n and s=='respiratory': put('airway',p)
    elif 1.45<cy<1.53 and abs(cx)<.03 and re.search('Cricoid|Thyroid cartilage|arytenoid|Hyoid|vocal|cornicul|cuneiform',n,re.I): put('larynx',p)
    elif re.search('Mandible|Gingiva of lower|lower .*tooth|lower .*(molar|incisor|canine|premolar)',n,re.I): put('jaw',p)
    elif s=='skeletal': put('bone',p)
    elif re.search('Wall of (left|right) atrium',n): put('atria',p)
    elif n=='Wall of ventricle': put('ventricle',p)
    elif heartA.search(n) and 1.24<cy<1.36: put('coronary',p)
    elif s=='arterial' and (cy>1.24 or 'aorta' in n) and (abs(cx)<.12 or cy>1.4) and cy>1.0: put('artery',p)
    elif s=='venous' and (cy>1.24 or 'vena cava' in n) and 'hepat' not in n.lower() and 'portal' not in n.lower() and (abs(cx)<.12 or cy>1.4) and cy>1.0: put('vein',p)
    elif ( 'gyrus' in n or 'lobule' in n or 'occipital lobe' in n or n=='Cerebellum'): put('brain',p)
    elif re.search('sclera|iris|cornea',n,re.I): put('eyes',p)
    elif n=='Lip': put('lip',p)
    elif re.search('liver|hepat',n,re.I): put('liver',p)
out={}; blob=bytearray()
for k,ps in g.items():
    V=[];N=[];I=[];o=0
    for p in ps:
        v,n,i=mesh(p); V.append(v);N.append(n);I.append(i+o);o+=len(v)
    V=np.concatenate(V).astype('<f4');N=np.concatenate(N).astype('<i2');I=np.concatenate(I).astype('<u4')
    N4=np.zeros((len(N),4),'<i2');N4[:,:3]=N
    e={'v':len(V),'i':len(I)}
    for key,arr in(('pos',V),('nor',N4),('idx',I)): e[key]=len(blob); blob+=arr.tobytes()
    out[k]=e; print(k,len(ps),len(I)//3,V.min(0).round(3),V.max(0).round(3))
open('body.bin','wb').write(blob); json.dump(out,open('body.json','w')); print(len(blob)/1e6,'MB')

e=[p for p in a['parts'] if p['name']=='Esophagus'][0]; v=mesh(e)[0]
for y in np.arange(1.46,1.19,-.03):
    q=v[abs(v[:,1]-y)<.02]; print(round(y,2),q.mean(0).round(4) if len(q) else None)
k=[p for p in a['parts'] if p['name']=='Skin'][0]; v=mesh(k)[0]
for y in np.arange(1.70,1.38,-.02):
    q=v[(abs(v[:,1]-y)<.01)&(abs(v[:,0])<.02)]; print('skin',round(y,2),q[:,2].max().round(3),q[:,2].min().round(3))
