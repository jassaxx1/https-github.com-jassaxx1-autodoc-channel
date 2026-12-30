"""Renders a realistic Short on Kaggle's free GPUs (2x T4). Pushed by kaggle/real_push.py; job.json says what to make.
Leaves frames.zip (or look.zip) and speed.txt in /kaggle/working."""
import glob, json, os, shutil, subprocess, sys, time
W, S = "/kaggle/working", "/tmp/repo/real"
sh = lambda c, **k: subprocess.run(c, shell=True, check=True, **k)
t0 = time.time()
job = json.load(open(W + "/src/job.json"))
os.makedirs(S + "/sound", exist_ok=True); os.makedirs("/tmp/repo/xray", exist_ok=True)
for f in glob.glob(W + "/src/*"):
    b = os.path.basename(f)
    shutil.copy(f, "/tmp/repo/xray/" if b == "prep.py" else S + "/sound/" if b == job["ep"] + ".json" else S + "/")
shutil.rmtree(W + "/src")
sh("nvidia-smi -L; pip install -q uv; uv venv -q --python 3.13 /tmp/v; uv pip install -q -p /tmp/v/bin/python bpy==5.2.6 numpy scipy pillow")
sh("(apt-get update -qq; apt-get install -y -qq libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libegl1 libxkbcommon0 libsm6 libice6) >/dev/null 2>&1 || true")
sh("""mkdir -p /tmp/npm /tmp/x && cd /tmp/npm
get() { curl -sfL "$1" -o "$2.tgz"; mkdir -p "$2"; tar xzf "$2.tgz" -C "$2"; }
get https://registry.npmjs.org/@dagno/anatomy-model/-/anatomy-model-0.1.2.tgz dagno-anatomy-model-0.1.2
cd /tmp/x && /tmp/v/bin/python /tmp/repo/xray/prep.py | tail -1""")
gpus = max(1, subprocess.run("nvidia-smi -L | wc -l", shell=True, capture_output=True, text=True).stdout.strip().isdigit() and int(subprocess.run("nvidia-smi -L | wc -l", shell=True, capture_output=True, text=True).stdout))
print("setup", round(time.time() - t0), "s,", gpus, "GPUs", flush=True)
P = []
for g in range(gpus):
    env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(g), RGPU="CUDA", RW="1080", RH="1920", SPP=str(job.get("spp", 48)), FROM=str(job.get("start", 0)))
    look = job.get("look")
    a = ["look"] + [str(x) for x in look[g::gpus]] if look else [str(job['part'][0] * gpus + g), str(job['part'][1] * gpus)]
    P.append(subprocess.Popen(["timeout", str(job.get("minutes", 170) * 60), "/tmp/v/bin/python", "run.py", job["ep"], *a], cwd=S, env=env, stdout=open(f"{W}/log{g}.txt", "w"), stderr=subprocess.STDOUT))
code = [p.wait() for p in P]
d = "look" if job.get("look") else "f"
sh(f"cd {S} && zip -q -0 -r {W}/{d}.zip {d}")
for g in range(gpus):
    L = open(f"{W}/log{g}.txt").read().splitlines(); F = [x for x in L if x.startswith("FRAME")]
    open(f"{W}/speed.txt", "a").write(f"gpu {g} exit {code[g]} frames {len(F)}\n" + "\n".join(F[:3] + F[-12:]) + "\n" + "\n".join(x for x in L if "rror" in x)[:3000] + "\n")
    os.remove(f"{W}/log{g}.txt")
print(open(W + "/speed.txt").read(), "total", round(time.time() - t0), flush=True)
