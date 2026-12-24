"""Upload a video made outside the pipeline: ready/<folder>/<kind>_meta.json + the video file.

With "instagram": true in the meta file a Short is also published as an Instagram Reel (public right away).

Light on purpose (no rendering libraries): python -m autodoc.upload_ready ready/<folder>
"""
import json
from datetime import date
import logging
import os
import sys
from pathlib import Path
from urllib.parse import quote

from . import instagram, upload
from .util import ROOT, load_config

log = logging.getLogger("autodoc")


def public_url(video: Path) -> str:
    """Address of a committed file in this public repository, so Instagram can fetch it; "" outside Actions."""
    repo, sha = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GITHUB_SHA")
    if not (repo and sha):
        return ""
    path = video.resolve().relative_to(ROOT.resolve()).as_posix()
    return f"https://raw.githubusercontent.com/{repo}/{sha}/{quote(path)}"


def main(folder: str) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    d = Path(folder)
    if not upload.configured():
        log.error("YouTube is not connected")
        return 2
    cfg, failed = load_config(), False
    state_path = ROOT / "state" / "published.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    for mp in sorted(d.glob("*_meta.json")):
        meta = json.loads(mp.read_text(encoding="utf-8"))
        if meta.get("youtube_id"):
            log.info("%s already uploaded: https://youtu.be/%s", meta["kind"], meta["youtube_id"])
        else:
            thumb = d / meta.get("thumbnail", "")
            srt = d / meta.get("srt", "")
            try:
                meta["youtube_id"] = upload.upload(
                    d / meta["video"], meta, cfg, thumb if meta.get("thumbnail") and thumb.is_file() else None,
                    srt if meta.get("srt") and srt.is_file() else None)
                print(f"Uploaded {meta['kind']}: https://youtu.be/{meta['youtube_id']}")
            except Exception as e:  # noqa: BLE001
                log.error("Upload of %s failed: %s", meta["kind"], e)
                failed = True
        if meta.get("instagram") and meta["kind"] == "short" and not meta.get("instagram_id"):
            try:
                if not instagram.configured():
                    raise RuntimeError("Instagram is not connected")
                r = instagram.post_reel(d / meta["video"], meta, cfg, public_url(d / meta["video"]))
                meta["instagram_id"], meta["instagram_url"] = r["id"], r["permalink"]
                print(f"Posted on Instagram: {r['permalink'] or r['id']}")
            except Exception as e:  # noqa: BLE001
                log.error("Instagram post failed: %s", e)
                failed = True
        done = {k: meta[k] for k in ("youtube_id", "instagram_url") if meta.get(k)}
        if not done:
            continue
        mp.write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")   # never post twice
        for v in reversed(state["videos"]):
            if v.get("kind") == meta["kind"] and (v.get("title") == meta["title"]
                                                  or v.get("youtube_id") == meta.get("youtube_id", "-")):
                v.update(done)
                break
        else:  # made outside the pipeline: add it so it is never uploaded or picked as a topic twice
            state["videos"].append({"date": date.today().isoformat(), "topic": meta["title"], "kind": meta["kind"],
                                    "title": meta["title"], "output": str(d), **done})
    state_path.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
