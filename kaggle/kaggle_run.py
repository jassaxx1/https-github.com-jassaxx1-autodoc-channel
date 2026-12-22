"""Push a script to Kaggle as a private GPU kernel, wait for it, download its outputs.

Uses Kaggle's REST API at www.kaggle.com/api/v1. The API token is never in this code:
locally the network proxy adds it; on GitHub Actions set KAGGLE_API_TOKEN (a secret).

  python kaggle/kaggle_run.py push   <username> <slug> <script.py> "Title" [files to bundle...]
  python kaggle/kaggle_run.py status <username> <slug>
  python kaggle/kaggle_run.py wait   <username> <slug> [max_minutes]
  python kaggle/kaggle_run.py output <username> <slug> <out_dir>
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

API = "https://www.kaggle.com/api/v1"
CA = "/root/.ccr/ca-bundle.crt"


def call(method, path, body=None):
    headers = {"Content-Type": "application/json"}
    tok = os.environ.get("KAGGLE_API_TOKEN")
    if tok:
        headers["Authorization"] = "Bearer " + tok
    req = urllib.request.Request(API + path, method=method, headers=headers,
                                 data=json.dumps(body).encode() if body is not None else None)
    ctx = None
    if os.path.exists(CA):
        import ssl
        ctx = ssl.create_default_context(cafile=CA)
    try:
        with urllib.request.urlopen(req, timeout=120, context=ctx) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"HTTP {e.code} on {path}: {e.read()[:500]!r}")


def bundled(script, files):
    """Prepend a small header that writes our own files (song, picture, helpers) into
    /kaggle/working/src at run time, since a Kaggle script kernel is a single file."""
    import base64
    blob = {}
    for f in files:
        blob[os.path.basename(f)] = base64.b64encode(open(f, "rb").read()).decode()
    head = ("import base64 as _b, os as _o, sys as _s\n"
            "_o.makedirs('/kaggle/working/src', exist_ok=True)\n_n = _d = None\n"
            f"for _n, _d in {blob!r}.items():\n"
            "    open('/kaggle/working/src/' + _n, 'wb').write(_b.b64decode(_d))\n"
            "_s.path.insert(0, '/kaggle/working/src')\n"
            "del _b, _n, _d\n# ---- end of bundled files ----\n")
    return head + open(script).read()


def push(user, slug, script, title=None, *files):
    body = {
        "slug": f"{user}/{slug}", "newTitle": title or slug, "text": bundled(script, files),
        "language": "python", "kernelType": "script", "isPrivate": True,
        "enableGpu": True, "enableInternet": True, "enableTpu": False,
        "datasetDataSources": [], "competitionDataSources": [], "kernelDataSources": [],
        "modelDataSources": [], "categoryIds": [],
    }
    r = call("POST", "/kernels/push", body)
    print(json.dumps(r, indent=1))
    if r.get("error"):
        raise SystemExit(1)


def status(user, slug):
    q = urllib.parse.urlencode({"userName": user, "kernelSlug": slug})
    return call("GET", "/kernels/status?" + q)


def wait(user, slug, max_min=240):
    t0 = time.time()
    while True:
        s = status(user, slug)
        st = str(s.get("status", "")).lower()
        print(time.strftime("%H:%M:%S"), st, s.get("failureMessage") or "", flush=True)
        if any(k in st for k in ("complete", "error", "cancel")):
            return st
        if time.time() - t0 > max_min * 60:
            return "timeout"
        time.sleep(180)  # gentle polling: Kaggle rate-limits frequent calls (HTTP 429)


def output(user, slug, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    q = urllib.parse.urlencode({"userName": user, "kernelSlug": slug})
    r = call("GET", "/kernels/output?" + q)
    for f in r.get("files", []):
        name = os.path.basename(f["fileName"])
        dst = os.path.join(out_dir, name)
        import ssl
        ctx = ssl.create_default_context(cafile=CA) if os.path.exists(CA) else None
        with urllib.request.urlopen(f["url"], timeout=600, context=ctx) as src, open(dst, "wb") as o:
            o.write(src.read())
        print("got", dst)
    if r.get("log"):
        open(os.path.join(out_dir, "kaggle_log.json"), "w").write(r["log"])


if __name__ == "__main__":
    cmd, *a = sys.argv[1:]
    if cmd == "push":
        push(*a)
    elif cmd == "status":
        print(status(*a))
    elif cmd == "wait":
        print(wait(a[0], a[1], int(a[2]) if len(a) > 2 else 240))
    elif cmd == "output":
        output(*a)
