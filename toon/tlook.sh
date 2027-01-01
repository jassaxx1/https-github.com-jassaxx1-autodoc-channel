# look.sh ep [frac] -> s/ep.jpg contact sheet
cd /tmp/x; rm -f s/$1_*; node tshot.js $1 t_$1.json s/$1 $(python3 mids.py $1 ${2:-.6}) | grep -v ms$ | head -20
python3 - $1 <<'P'
import sys,glob
from PIL import Image
n=sys.argv[1]; fs=sorted(glob.glob(f's/{n}_*.jpg'),key=lambda f:float(f.split('_')[-1][:-4])); ims=[Image.open(f) for f in fs]
w,h=ims[0].size; W=300 if h>w else 480; c=6 if h>w else 4; H=W*h//w
import math
per=12 if h>w else 20
for p in range(0,len(ims),per):
    q=ims[p:p+per]; S=Image.new('RGB',(W*c,H*math.ceil(len(q)/c)))
    for i,m in enumerate(q): S.paste(m.resize((W,H)),(i%c*W,i//c*H))
    S.save(f's/{n}.sheet{p//per}.jpg',quality=85)
P
