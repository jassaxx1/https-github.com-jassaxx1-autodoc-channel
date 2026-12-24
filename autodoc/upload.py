"""YouTube Data API v3 upload (free, 10,000 quota units/day)."""
from __future__ import annotations

import os
from pathlib import Path

from .util import log

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl"]


def configured() -> bool:
    return all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))


def _client():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
                        client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token",
                        scopes=SCOPES)
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def analytics_client():
    """YouTube Analytics (watch time). Works only if the refresh token was made with yt-analytics.readonly."""
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
                        client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
    return build("youtubeAnalytics", "v2", credentials=creds, cache_discovery=False)


def upload(video: Path, meta: dict, cfg: dict, thumbnail: Path | None = None, srt: Path | None = None) -> str:
    """Upload a video and return its id. Quota: 1600 (video) + 50 (thumbnail) + 400 (captions)."""
    from googleapiclient.http import MediaFileUpload

    up = cfg["upload"]
    yt = _client()
    body = {
        "snippet": {"title": meta["title"][:100], "description": meta["description"][:4900],
                    "tags": meta["tags"][:15], "categoryId": up["category_id"],
                    "defaultLanguage": cfg["channel"]["language"], "defaultAudioLanguage": cfg["channel"]["language"]},
        "status": {"privacyStatus": up["privacy"], "selfDeclaredMadeForKids": False,
                   "containsSyntheticMedia": bool(up.get("synthetic_media", False))},
    }
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(video), chunksize=8 << 20, resumable=True, mimetype="video/mp4"))
    resp = None
    while resp is None:
        status, resp = req.next_chunk()
        if status:
            log.info("Upload %d%%", int(status.progress() * 100))
    vid = resp["id"]
    log.info("Uploaded https://youtu.be/%s (%s)", vid, up["privacy"])

    if thumbnail and up.get("set_thumbnail"):
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumbnail), mimetype="image/jpeg")).execute()
        except Exception as e:  # noqa: BLE001 - unverified channels cannot set thumbnails
            log.warning("Thumbnail not set (is the channel phone-verified?): %s", e)
    if srt and up.get("upload_captions"):
        try:
            yt.captions().insert(part="snippet", body={"snippet": {
                "videoId": vid, "language": cfg["channel"]["language"], "name": "English", "isDraft": False}},
                media_body=MediaFileUpload(str(srt), mimetype="application/octet-stream")).execute()
        except Exception as e:  # noqa: BLE001
            log.warning("Captions not uploaded: %s", e)
    return vid


def check() -> int:
    """Print which channel the YT_* secrets upload to (run by the 'Check YouTube' workflow)."""
    if not configured():
        missing = [k for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN") if not os.environ.get(k)]
        print("Missing secrets: " + ", ".join(missing))
        return 2
    try:
        items = _client().channels().list(part="snippet,statistics", mine=True).execute().get("items", [])
    except Exception as e:  # noqa: BLE001
        print(f"YouTube connection does not work: {str(e)[:300]}")
        if "invalid_grant" in str(e):
            print("The refresh token was revoked or expired: make a new one (if the app is still in 'Testing', "
                  "publish it to 'In production' first, or the token dies after 7 days).")
        return 1
    if not items:
        print("Signed in, but this Google account has no YouTube channel. Sign in with the account that owns it.")
        return 1
    ch = items[0]
    print(f"YouTube connected: {ch['snippet']['title']} ({ch['statistics'].get('subscriberCount', '?')} subscribers)")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(check())
