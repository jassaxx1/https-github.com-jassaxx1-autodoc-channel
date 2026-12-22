"""Photoreal images + AI video clips for the "real" look, made on Kaggle's free T4 GPUs.

Needs two GitHub secrets: KAGGLE_USERNAME and KAGGLE_API_TOKEN (kaggle.com -> Settings -> API -> Create New
Token). One Short (~12 scenes, up to 12 clips) takes about 1-1.5 hours of Kaggle GPU time (free: ~30 h/week).
"""
from __future__ import annotations

import importlib.util
import json
import os
import tempfile
from pathlib import Path

from .util import ROOT, log

JOB = ROOT / "kaggle" / "real3d" / "run.py"
SLUG = "mebodyo-real3d"


def configured() -> bool:
    return bool(os.environ.get("KAGGLE_USERNAME") and os.environ.get("KAGGLE_API_TOKEN"))


def _runner():
    spec = importlib.util.spec_from_file_location("kaggle_run", ROOT / "kaggle" / "kaggle_run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def make(scenes, workdir: Path, max_clips: int = 18, max_minutes: int = 200) -> dict[int, dict]:
    """Returns {scene index: {"key": Path, "clip": Path | None}} for what Kaggle made. Never raises."""
    if not configured() or not scenes:
        return {}
    user = os.environ["KAGGLE_USERNAME"]
    n = len(scenes)
    if max_clips <= 0:
        clip_idx = set()   # sharp still renders only (about 15 minutes instead of 2 hours)
    elif n <= max_clips or max_clips == 1:
        clip_idx = set(range(min(n, max_clips)))
    else:
        clip_idx = {round(i * (n - 1) / (max_clips - 1)) for i in range(max_clips)}
    shots = [{"id": f"s{i:02d}", "image": sc.image or sc.narration, "motion": getattr(sc, "motion", ""),
              "clip": i in clip_idx} for i, sc in enumerate(scenes)]
    out = workdir / "kaggle"
    out.mkdir(parents=True, exist_ok=True)
    try:
        kr = _runner()
        with tempfile.TemporaryDirectory() as td:
            sj = Path(td) / "shots.json"
            sj.write_text(json.dumps({"shots": shots}), encoding="utf-8")
            log.info("Kaggle: making %d images and %d video clips", n, len(clip_idx))
            kr.push(user, SLUG, str(JOB), "MEBODYO real3d", str(sj))
        st = kr.wait(user, SLUG, max_minutes)
        log.info("Kaggle job ended: %s", st)
        kr.output(user, SLUG, str(out))
    except BaseException as e:  # noqa: BLE001 - SystemExit from the runner included; fall back to other images
        log.warning("Kaggle video failed: %s", str(e)[:300])
    got = {}
    for i, s in enumerate(shots):
        key, clip = out / f"key_{s['id']}.jpg", out / f"clip_{s['id']}.mp4"
        if key.exists():
            got[i] = {"key": key, "clip": clip if clip.exists() and clip.stat().st_size > 20000 else None}
    log.info("Kaggle: got %d images, %d clips", len(got), sum(1 for g in got.values() if g["clip"]))
    return got
