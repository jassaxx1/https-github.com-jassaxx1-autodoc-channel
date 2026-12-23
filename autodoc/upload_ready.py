"""Upload a video made outside the pipeline: ready/<folder>/<kind>_meta.json + the video file.

Light on purpose (no rendering libraries): python -m autodoc.upload_ready ready/<folder>
"""
import json
from datetime import date
import logging
import sys
from pathlib import Path

from . import upload
from .util import ROOT, load_config

log = logging.getLogger("autodoc")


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
            continue
        thumb = d / meta.get("thumbnail", "")
        try:
            srt = d / meta.get("srt", "")
            vid = upload.upload(d / meta["video"], meta, cfg, thumb if meta.get("thumbnail") and thumb.is_file() else None,
                                srt if meta.get("srt") and srt.is_file() else None)
        except Exception as e:  # noqa: BLE001
            log.error("Upload of %s failed: %s", meta["kind"], e)
            failed = True
            continue
        meta["youtube_id"] = vid
        mp.write_text(json.dumps(meta, indent=1), encoding="utf-8")
        for v in reversed(state["videos"]):
            if v.get("kind") == meta["kind"] and v.get("title") == meta["title"]:
                v["youtube_id"] = vid
                break
        else:  # made outside the pipeline: add it so it is never uploaded or picked as a topic twice
            state["videos"].append({"date": date.today().isoformat(), "topic": meta["title"], "kind": meta["kind"],
                                    "title": meta["title"], "output": str(d), "youtube_id": vid})
        print(f"Uploaded {meta['kind']}: https://youtu.be/{vid}")
    state_path.write_text(json.dumps(state, indent=1), encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
