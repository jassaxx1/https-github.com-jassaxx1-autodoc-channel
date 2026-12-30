"""python kaggle/real_push.py <kaggle user> <episode> [look 0 1 2 ... | part k n]   -> private kernel mebodyo-<episode>-<film|look>"""
import glob, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kaggle_run as K
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
user, ep, look = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[4:]] if sys.argv[3:4] == ['look'] else None
part = [int(x) for x in sys.argv[4:6]] if sys.argv[3:4] == ['part'] else [0, 1]
with tempfile.TemporaryDirectory() as t:
    json.dump(dict(ep=ep, look=look, part=part, spp=int(os.environ.get("SPP", 48)), start=int(os.environ.get("FROM", 0))), open(t + "/job.json", "w"))
    f = glob.glob(R + "/real/*.py") + [R + "/xray/prep.py", R + f"/real/sound/{ep}.json", t + "/job.json"]
    slug = f"mebodyo-{ep}-{'look' if look else 'film'}" + (f"-{part[0]}" if part[1] > 1 else "")
    K.push(user, slug, R + "/kaggle/real_render.py", slug, *f)
