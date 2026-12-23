"""Team 6, publishers: send one finished video to each platform, within what the inspectors allow."""
from __future__ import annotations

from pathlib import Path

from .. import instagram, postiz, upload
from . import Report

TEAM = "Publishers"


def tiktok_caption(meta: dict, cfg: dict) -> str:
    title = meta["title"].replace("#Shorts", "").strip()
    tags = " ".join("#" + t for t in ((cfg.get("postiz") or {}).get("tiktok") or {}).get("hashtags", []))
    return f"{(meta.get('captions') or {}).get('tiktok') or title}\n\n{tags}".strip()


def post_pack(meta: dict, cfg: dict, folder: Path) -> Path:
    """Text ready to copy, for posting by hand where no account is connected."""
    p = folder / "post_pack.md"
    p.write_text(f"# Post pack: {meta['title']}\n\nVideo file: {Path(meta['video']).name}\n\n## TikTok\n\n"
                 f"{tiktok_caption(meta, cfg)}\n\n## Instagram\n\n{instagram.caption(meta, cfg)}\n", encoding="utf-8")
    return p


def allowed(platform: str, verdict: str, cfg: dict) -> bool:
    if verdict == "hold":   # unconfirmed: only where nobody but the owner can see it
        return platform == "youtube" and cfg["upload"]["privacy"] == "private"
    return verdict == "pass"


def publish(meta: dict, cfg: dict, folder: Path, report: Report) -> bool:
    """Post everywhere that is connected. Fills in the ids on meta; returns True if a post failed."""
    kind, verdict = meta["kind"], (meta.get("quality") or {}).get("verdict", "pass")
    failed = False

    def go(platform: str, name: str, ready: bool, why_not: str, fn) -> None:
        nonlocal failed
        if not ready:
            report.add(TEAM, name, why_not)
        elif not allowed(platform, verdict, cfg):
            report.add(TEAM, name, f"not posted: quality check said {verdict}")
        else:
            try:
                report.add(TEAM, name, fn())
            except Exception as e:  # noqa: BLE001 - one platform must not stop the others
                failed = True
                report.add(TEAM, name, f"FAILED: {str(e)[:200]}")

    def youtube() -> str:
        meta["youtube_id"] = upload.upload(Path(meta["video"]), meta, cfg, Path(meta["thumbnail"]),
                                           Path(meta["srt"]) if kind == "long" else None)
        return f"https://youtu.be/{meta['youtube_id']} ({cfg['upload']['privacy']})"

    go("youtube", "YouTube", upload.configured(), "not connected", youtube)
    if kind != "short":
        return failed

    accts, trouble, media = [], "", {}
    if postiz.configured() and (cfg.get("postiz") or {}).get("enabled", True) and verdict == "pass":
        try:
            accts = postiz.accounts()
        except Exception as e:  # noqa: BLE001
            trouble, failed = f"Postiz did not answer: {str(e)[:150]}", True

    def via_postiz(platform: str, text: str) -> str:
        if not media:
            media.update(postiz.upload(Path(meta["video"])))
        meta[f"{platform}_post"] = postiz.post(postiz.find(platform, accts), media, text, meta, cfg)
        return "sent through Postiz"

    def ig_direct() -> str:
        r = instagram.post_reel(Path(meta["video"]), meta, cfg)
        meta["instagram_id"], meta["instagram_url"] = r["id"], r["permalink"]
        return r["permalink"] or "posted"

    ig_on = (cfg.get("instagram") or {}).get("enabled", True)
    if instagram.configured() and ig_on:
        go("instagram", "Instagram", True, "", ig_direct)
    else:
        go("instagram", "Instagram", bool(ig_on and postiz.find("instagram", accts)), trouble or "not connected",
           lambda: via_postiz("instagram", instagram.caption(meta, cfg)))
    go("tiktok", "TikTok", bool(postiz.find("tiktok", accts)), trouble or "not connected",
       lambda: via_postiz("tiktok", tiktok_caption(meta, cfg)))
    report.run(TEAM, "Post pack", lambda: (None, f"captions to copy are in {post_pack(meta, cfg, folder).name}"))
    return failed
