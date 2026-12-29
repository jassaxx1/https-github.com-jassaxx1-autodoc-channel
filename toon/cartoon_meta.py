"""Point the eight New Year and gym Shorts at their clay-cartoon versions (no more 3D anatomy credit or tags)."""
import json,re,sys,pathlib
R=pathlib.Path(sys.argv[1])
for k in ['champagne-hits-faster','body-2026-wrapped','polar-plunge','belly-fat','what-creatine-does','where-protein-goes','walk-after-eating','first-workout-sore']:
    p=R/'ready'/k/'short_meta.json'; m=json.load(open(p)); assert 'youtube_id' not in m and 'instagram_id' not in m,k
    strip=lambda s:re.sub(r'\n{3,}','\n\n',re.sub(r'\n?3D anatomy: BodyParts3D[^\n]*','',s)).strip()
    m['description']=strip(m['description']); m['captions']['instagram']=strip(m['captions']['instagram'])
    m['tags']=[t for t in m['tags'] if t!='3d anatomy']+(['cartoon organs'] if 'cartoon organs' not in m['tags'] else [])
    assert 'BodyParts' not in json.dumps(m); json.dump(m,open(p,'w'),indent=1,ensure_ascii=False)
