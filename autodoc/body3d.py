"""Real 3D scenes for the Shorts: a shaded anatomy model, skin blocks and props, drawn by three.js in a headless browser.

The drawing lives in autodoc/web3d/scene.js. Two npm packages are downloaded once (checked against fixed hashes) and
kept in ~/.cache/autodoc/body3d: three.js (MIT) and the BodyParts3D meshes (CC BY 4.0, credited in the description).
If the browser or the download is missing, the caller falls back to the drawn cartoon scenes."""
from __future__ import annotations

import base64
import functools
import gzip
import hashlib
import http.server
import io
import json
import os
import re
import subprocess
import tarfile
import threading
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import requests

from .util import log

WEB = Path(__file__).parent / "web3d"
CACHE = Path(os.environ.get("AUTODOC_BODY3D", Path.home() / ".cache" / "autodoc" / "body3d"))
CREDIT = "3D anatomy: BodyParts3D, © The Database Center for Life Science, CC BY 4.0 (modified)"
PACKAGES = {
    "three": ("https://registry.npmjs.org/three/-/three-0.188.0.tgz",
              "19a8af9aa8006a772177925cc37a95d8163a1f05a3909b180c8b86ecc1c534089516aac9263814b5947ec1f08d3487e859bee9146708e67cb0cdf7b2bc26a662"),
    "anatomy": ("https://registry.npmjs.org/@dagno/anatomy-model/-/anatomy-model-0.1.2.tgz",
                "38b11fa94aa7209ec330dd72d001595a221663cda89e84cde4bdcada4491b28a0af4eaa8cb0c37eed6c62272ea033dce885783f1ed851591528977f155313260"),
}

SUBJECTS = ("body", "head", "brain", "eye", "ear", "nose", "mouth", "tonsils", "throat", "heart", "lungs", "stomach",
            "liver", "pancreas", "kidneys", "bladder", "intestines", "muscles", "arm", "calf", "foot", "hand", "bones",
            "spine", "vessels", "blood", "nerve", "fibres", "skin", "blister", "bruise", "scab", "splinter", "pimple",
            "goosebumps", "wrinkle", "bite", "sunburn", "toenail")
ACTIONS = ("still", "pain", "swell", "shrink", "flow", "shake", "glow", "fill", "heal", "fight", "bleed", "change")
ITEMS = ("water", "alcohol", "milk", "coffee", "gum", "pill", "food", "salt", "pepper", "phone", "sun", "ice", "smoke",
         "bolt", "mosquito", "berries", "broccoli", "greens", "fish", "nuts", "egg", "oats", "beet", "juice", "soda", "headphones")
ROLES = ("question", "answer")

# Words in a sentence -> the subject to show. First match wins, so the specific ones come first.
WORDS = (("toenail", r"toe ?nails?|ingrown|\bnails?\b"), ("blister", r"blister"), ("splinter", r"splinter"),
         ("scab", r"\bscabs?\b"), ("bruise", r"bruis"), ("pimple", r"pimple|acne|zit\b"), ("goosebumps", r"goose ?bump|arrector"),
         ("bite", r"mosquito|\bitch|insect|\bsting"), ("sunburn", r"sunburn|ultraviolet|\buv\b"), ("tonsils", r"tonsil"),
         ("mouth", r"mouth|\blips?\b|tongue|teeth|tooth|saliva|chew|gums?\b|ulcer|taste"), ("ear", r"\bears?\b|eardrum|cochlea|hearing|eustachian|vestibular"),
         ("eye", r"\beyes?\b|retina|pupil|vision|\btears?\b"), ("nose", r"\bnos(e|tril)|sneez|sinus|smell"),
         ("bladder", r"bladder|\bpee|urin|\bpeed\b"), ("kidneys", r"kidney"), ("pancreas", r"pancrea|insulin"),
         ("liver", r"\bliver|bile|gallbladder"), ("intestines", r"intestin|\bgut\b|bowel|colon\b|digest|\bfart|flatul|microb|\bgas\b"),
         ("throat", r"throat|swallow|esophag|oesophag|windpipe|epiglott|vocal|gulp"), ("stomach", r"stomach|\bacid\b|nausea|vomit|belly|\bmeal|hunger|\beat(ing)?\b|\bfood"),
         ("lungs", r"\blungs?\b|breath|oxygen|\bair\b|inhal|exhal|diaphragm|hiccup|cough"), ("heart", r"\bheart|pulse\b|heartbeat"),
         ("calf", r"\bcalf\b|\bcalves|\blegs?\b"), ("spine", r"\bspine|\bneck\b|vertebra|\bback\b"),
         ("fibres", r"muscle fib|contract|cramp|protein"), ("muscles", r"muscle|workout|strength|exercis|shiver"),
         ("bones", r"\bbones?\b|skeleton|joint"), ("nerve", r"nerve|neuron|\bsignal|tickl|tingl|pain\b"),
         ("blood", r"blood|platelet|white cell|immune|bacteri|virus|infect|hemoglobin|sodium|\bcells?\b"),
         ("hand", r"\bhands?\b|finger|wrist"), ("foot", r"\bfeet\b|\bfoot\b|\btoes?\b"), ("skin", r"\bskin\b|sweat|hair"),
         ("brain", r"brain|sleep|dream|memor|headache|mood|dopamine|melatonin|awake|\bmind\b"))
ITEM_WORDS = (("mosquito", r"mosquito"), ("berries", r"berr(y|ies)\b(?! juice)"), ("juice", r"juice|cranberry"), ("broccoli", r"broccoli|vegetable|cabbage|cauliflower"),
              ("greens", r"spinach|\bkale|leafy|greens|lettuce"), ("fish", r"\bfish|salmon|sardine|omega"), ("nuts", r"\bnuts?\b|walnut|almond"),
              ("egg", r"\beggs?\b|yolk"), ("oats", r"\boats?\b|oatmeal|porridge|\bfib(er|re)\b|whole grain"), ("beet", r"beet"),
              ("soda", r"\bsoda|soft drink|\bcola"), ("headphones", r"headphone|earbud|loud music"), ("gum", r"\bgum\b"), ("coffee", r"coffee|caffeine|espresso"), ("alcohol", r"alcohol|\bbeer|\bwine|drunk|hangover"),
              ("milk", r"\bmilk"), ("salt", r"\bsalt|sodium"), ("pepper", r"spicy|capsaicin|chil[il]|pepper"), ("smoke", r"smok|cigar|vap(e|ing)|nicotine"),
              ("phone", r"\bphone|\bscreen|scroll"), ("pill", r"\bpills?\b|painkiller|tablet"), ("ice", r"\bice\b|freez|frozen|brain freeze"),
              ("bolt", r"lightning|electr(ic|ocut)"), ("sun", r"\bsun\b|sunlight|sunburn"), ("water", r"\bwater\b|dehydrat"),
              ("food", r"\bfood|burger|\bmeal"))
ACTION_WORDS = (("pain", r"pain|hurt|\bsore|ache|sting|burn|cramp|throb"), ("fight", r"immune|white cell|attack|bacteri|virus|infect"),
                ("heal", r"heal|repair|recover|rebuild"), ("swell", r"swell|swollen|expand|grow|stretch|inflam|widen|bigger"),
                ("shrink", r"shrink|narrow|tighten|squeez|constrict|smaller"), ("fill", r"\bfill"), ("shake", r"shak|trembl|spasm|shiver|vibrat"),
                ("change", r"colou?r|purple|yellow|green"), ("glow", r"signal|alarm|hormone|releas|activat"),
                ("flow", r"flow|flood|travel|pour|rush|pump|slide|move|enter|leak"))
ALIASES = {"kidney": "kidneys", "lung": "lungs", "gut": "intestines", "intestine": "intestines", "colon": "intestines", "bowel": "intestines",
           "esophagus": "throat", "tongue": "mouth", "teeth": "mouth", "nerves": "nerve", "neuron": "nerve", "neurons": "nerve", "muscle": "muscles",
           "muscle fibres": "fibres", "muscle fibers": "fibres", "fibers": "fibres", "blood cells": "blood", "blood vessel": "blood", "blood vessels": "vessels",
           "eyes": "eye", "ears": "ear", "nail": "toenail", "toe": "toenail", "feet": "foot", "leg": "calf", "skeleton": "bones", "bone": "bones",
           "person": "body", "whole body": "body", "wrist": "hand", "finger": "hand", "fingers": "hand", "cell": "blood", "cells": "blood",
           "mosquito bite": "bite", "acne": "pimple", "neck": "spine", "tonsil": "tonsils", "artery": "vessels"}


# There is no graphics card on the free machines: 3/4 size takes about half the time and looks the same on a phone.
VIDEO_SCALE = float(os.environ.get("BODY3D_SCALE", "0.75"))


class Unavailable(RuntimeError):
    """3D can't be drawn on this machine right now; use the cartoon look."""


def _find(table, text: str) -> str:
    low = (text or "").lower()
    return next((k for k, pat in table if re.search(pat, low)), "")


def subject_name(v) -> str:
    v = re.sub(r"[_\s]+", " ", str(v or "").strip().lower())
    return v if v in SUBJECTS else ALIASES.get(v) or _find(WORDS, v)


def spec(raw: dict) -> dict | None:
    """Normalise {"type":"3d","subject":...,"action":...,"item":...,"sign":...}; None when no subject fits."""
    sub = subject_name(raw.get("subject") or raw.get("organ") or raw.get("title"))
    if not sub:
        return None
    pick = lambda k, ok, d: v if (v := str(raw.get(k) or "").strip().lower()) in ok else d  # noqa: E731
    return {"type": "3d", "subject": sub, "action": pick("action", ACTIONS, "still"), "item": pick("item", ITEMS, ""),
            "rate": pick("rate", ("slow", "normal", "fast"), "normal"),
            "sign": " ".join(str(raw.get("sign") or raw.get("label") or raw.get("text") or "").split())[:44]}


def from_words(narration: str, topic: str = "", old: dict | None = None) -> dict:
    """A 3D scene for a sentence whose script asked for something else (or for nothing)."""
    old = old or {}
    sub = subject_name(old.get("subject") or old.get("organ")) or _find(WORDS, narration) or _find(WORDS, topic) or "body"
    act = _find(ACTION_WORDS, narration) or "still"
    if act == "fill" and sub not in ("stomach", "bladder"):
        act = "still"
    return spec({"subject": sub, "action": act, "item": _find(ITEM_WORDS, narration), "rate": old.get("rate"),
                 "sign": old.get("sign") or old.get("text") or ""})


# ── files ────────────────────────────────────────────────────────────────────
def _package(name: str) -> Path:
    url, sha = PACKAGES[name]
    dst = CACHE / f"{name}-{sha[:12]}"
    if dst.exists():
        return dst
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    if hashlib.sha512(r.content).hexdigest() != sha:
        raise RuntimeError(f"{name}: the download does not match its known hash")
    tmp = CACHE / f".{name}-{os.getpid()}"
    with tarfile.open(fileobj=io.BytesIO(r.content), mode="r:gz") as t:
        t.extractall(tmp, filter="data")
    (tmp / "package").rename(dst)
    tmp.rmdir()
    return dst


_HEART_ART = re.compile(r"coronary|interventricular|ventricular branch|posterior vein of left|conus branch|septal branch|atrial branch|cardiac vein", re.I)
_SKIP = re.compile(r"intercostal|subcostal|lumbar|internal thoracic|musculophrenic|epigastric|phrenic|pericard|oesophag|esophageal", re.I)
_BY_NAME = ((r"^Duodenum$", "duod"), (r"^(Ascending|Transverse|Descending) colon$|^(Rectum|Appendix|Cecum)$", "colon"),
            (r"^(Left|Right) kidney$", "kidney"), (r"^(Left|Right) adrenal gland$", "adrenal"), (r"^(Left|Right) ureter$", "ureter"),
            (r"^Urinary bladder$", "bladder"), (r"^Pancreas$", "pancreas"), (r"^Gallbladder$", "gall"), (r"^(Pons|Medulla oblongata)$", "stem"),
            (r"gastrocnemius|soleus", "calf"), (r"calcaneal tendon", "tendon"), (r"^Skin$", "skin"), (r"^Tongue$", "tongue"),
            (r"^Epiglottis$", "epiglottis"), (r"^Esophagus$", "esophagus"), (r"^Stomach$", "stomach"), (r"^Lip$", "lip"),
            (r"^Wall of (left|right) atrium$", "atria"), (r"^Wall of ventricle$", "ventricle"))


def _group(p: dict) -> str | None:
    """Which merged mesh a part of the atlas belongs to (None = not shown)."""
    n, s = p["name"], p["system"]
    if _SKIP.search(n):
        return None
    lo, hi = p["bounds"]
    cy, cx = (lo[1] + hi[1]) / 2, (lo[0] + hi[0]) / 2
    if s == "digestive" and re.search("jejunum|ileum$", n, re.I) and "Meso" not in n:
        return "sbowel"
    for pat, k in _BY_NAME:
        if re.search(pat, n):
            return k
    if s in ("arterial", "venous") and lo[1] < 1.0 and min(abs(lo[0]), abs(hi[0])) > .19:
        return "handv"
    if s == "muscular":
        return "muscle" if re.search(r"pectoralis major|deltoid|biceps brachii|external oblique|trapezius|rectus femoris|vastus|rectus abdominis|"
                                     r"sartorius|brachioradialis|triceps brachii|latissimus|tibialis anterior|gluteus maximus|flexor carpi|extensor digitorum", n, re.I) else None
    if s == "respiratory" and (n == "Trachea" or "bronch" in n):
        return "airway"
    if 1.45 < cy < 1.53 and abs(cx) < .03 and re.search("Cricoid|Thyroid cartilage|arytenoid|Hyoid|vocal|cornicul|cuneiform", n, re.I):
        return "larynx"
    if re.search("Mandible|Gingiva of lower|lower .*tooth|lower .*(molar|incisor|canine|premolar)", n, re.I):
        return "jaw"
    if s == "skeletal":
        return "bone"
    if _HEART_ART.search(n) and 1.24 < cy < 1.36:
        return "coronary"
    trunk = (abs(cx) < .12 or cy > 1.4) and cy > 1.0
    if s == "arterial" and (cy > 1.24 or "aorta" in n) and trunk:
        return "artery"
    if s == "venous" and (cy > 1.24 or "vena cava" in n) and not re.search("hepat|portal", n, re.I) and trunk:
        return "vein"
    if re.search("gyrus|lobule|occipital lobe", n) or n == "Cerebellum":
        return "brain"
    if re.search("sclera|iris|cornea", n, re.I):
        return "eyes"
    if re.search("liver|hepat", n, re.I):
        return "liver"
    return None


def _build_body(model: Path, out: Path) -> None:
    import numpy as np
    atlas = json.loads((model / "atlas.json").read_text(encoding="utf-8"))
    chunks = [gzip.open(model / c["gzip"]).read() for c in atlas["chunks"]]
    groups: dict[str, list] = {}
    for p in atlas["parts"]:
        k = _group(p)
        if k:
            groups.setdefault(k, []).append(p)
    meta, blob = {}, bytearray()
    for k, parts in groups.items():
        vs, ns, ix, o = [], [], [], 0
        for p in parts:
            b, n = chunks[p["chunk"]], p["vertexCount"]
            vs.append(np.frombuffer(b, "<f4", n * 3, p["positions"]).reshape(-1, 3))
            ns.append(np.frombuffer(b, "<i2", n * 3, p["normals"]).reshape(-1, 3))
            ix.append(np.frombuffer(b, "<u4", p["indexCount"], p["indices"]) + o)
            o += n
        n4 = np.zeros((o, 4), "<i2")
        n4[:, :3] = np.concatenate(ns)
        entry = {"v": o, "i": int(sum(len(i) for i in ix))}
        for key, arr in (("pos", np.concatenate(vs).astype("<f4")), ("nor", n4), ("idx", np.concatenate(ix).astype("<u4"))):
            entry[key] = len(blob)
            blob += arr.tobytes()
        meta[k] = entry
    tmp = out.with_name(f".body-{os.getpid()}")
    tmp.mkdir(parents=True)
    (tmp / "body.bin").write_bytes(blob)
    (tmp / "body.json").write_text(json.dumps(meta))
    tmp.rename(out)


@functools.lru_cache(1)
def assets() -> dict[str, Path]:
    """Download and prepare everything once; raises when that is not possible."""
    CACHE.mkdir(parents=True, exist_ok=True)
    three = _package("three")
    key = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:10]   # rebuilt when the grouping changes
    body = CACHE / f"body-{key}"
    if not body.exists():
        _build_body(_package("anatomy") / "model", body)
    return {"three": three, "body": body}


# ── browser ──────────────────────────────────────────────────────────────────
def _serve(files: dict[str, Path]) -> int:
    class Handler(http.server.SimpleHTTPRequestHandler):
        def translate_path(self, path):
            path = path.split("?")[0].split("#")[0].lstrip("/")
            base = files["three"] if path.startswith("three/") else files["body"] if path.startswith("body.") else WEB
            path = path.removeprefix("three/")
            full = (base / path).resolve()
            return str(full if full.is_relative_to(base.resolve()) else base / "missing")

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv.server_address[1]


_page: dict = {}   # one browser page per worker process and size


def _browser():
    from playwright.sync_api import sync_playwright
    if "pw" not in _page:
        _page["pw"] = sync_playwright().start()
    flags = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
    errors = []
    for how in ({}, {"channel": "chrome"}, {"executable_path": "/opt/pw-browsers/chromium"}):   # GitHub's runners have Chrome
        try:
            return _page["pw"].chromium.launch(args=flags, **how)
        except Exception as e:  # noqa: BLE001
            errors.append(str(e).splitlines()[0][:120])
    raise RuntimeError("no browser for 3D: " + "; ".join(errors))


def _open(size: tuple[int, int], scale: float = 1.0):
    """scale: size of the 3D picture inside the frame; the words on top are always drawn at full size."""
    if _page.get("size") != (size, scale):
        if "browser" not in _page:
            _page["browser"], _page["port"] = _browser(), _serve(assets())
        page = _page["browser"].new_page(viewport={"width": size[0], "height": size[1]})
        problems: list[str] = []
        page.on("pageerror", lambda e: problems.append(str(e)))
        page.goto(f"http://127.0.0.1:{_page['port']}/page.html?w={size[0]}&h={size[1]}&s={scale}")
        try:
            page.wait_for_function("window.ready", timeout=120_000)
        except Exception as e:
            raise RuntimeError(f"the 3D page did not start: {problems or e}") from e
        _page.update(page=page, size=(size, scale))
    return _page["page"]


def close() -> None:
    """Shut this process's browser (tests and stills; render workers simply exit)."""
    if "browser" in _page:
        _page["browser"].close()
    if "pw" in _page:
        _page["pw"].stop()
    _page.clear()


def _scene(sp: dict, seed: int) -> dict:
    host = sp.get("_host") or {}
    day = f"DAY {host['day']}/{host['total']}" if host.get("day") else ""
    return {**{k: v for k, v in sp.items() if not k.startswith("_")}, "seed": seed, "day": day, "role": sp.get("_role", ""),
            "question": sp.get("_question", ""), "black": "black" in sp.get("sign", "").lower(), "plain": bool(sp.get("_plain"))}


def _frame(page, sp: dict, t: float, seconds: float) -> bytes:
    return base64.b64decode(page.evaluate("([s,t,d])=>frame(s,t,d)", [sp, t, seconds]).split(",", 1)[1])


def still(sp: dict, size: tuple[int, int], t: float, path: str, seconds: float = 6.0, seed: int = 0) -> None:
    from PIL import Image
    Image.open(io.BytesIO(_frame(_open(size), _scene(sp, seed), t, seconds))).save(path)


def thumbnail(sp: dict, path: str) -> None:
    """A clean wide picture of the subject, without cards (the words are added by thumbnail.py)."""
    try:
        still({**sp, "_plain": True, "_role": ""}, (1280, 720), 2.4, path)
    finally:
        close()


def _render(job) -> str:
    sp, out, seconds, size, fps, seed = job
    page, scene = _open(tuple(size), VIDEO_SCALE), _scene(sp, seed)
    proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(fps), "-i", "-",
                             "-vf", "scale=in_range=pc:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
                             "-crf", "17", "-threads", "2", str(out)], stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for i in range(max(1, round(seconds * fps))):
            proc.stdin.write(_frame(page, scene, i / fps, seconds))
        proc.stdin.close()
    except BrokenPipeError:
        pass
    if proc.wait() != 0:
        raise RuntimeError(f"3D encode failed: {proc.stderr.read().decode()[-1000:]}")
    return str(out)


def render(jobs: list[tuple]) -> None:
    """jobs: (spec, out, seconds, size, fps, seed). Raises if any scene could not be made, so a video never mixes looks."""
    if not jobs:
        return
    try:
        assets()   # once, before the workers start
        _render_all(jobs)
    except Exception as e:  # noqa: BLE001
        raise Unavailable(str(e)[:300]) from e


def _render_all(jobs: list[tuple]) -> None:
    import multiprocessing as mp
    workers = max(1, min(len(jobs), os.cpu_count() or 2))
    with ProcessPoolExecutor(max_workers=workers, mp_context=mp.get_context("spawn")) as ex:
        for f in list(ex.map(_render, sorted(jobs, key=lambda j: -j[2]))):
            log.debug("3D scene ready: %s", f)
