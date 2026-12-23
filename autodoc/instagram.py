"""Post Shorts to Instagram as Reels with the free Instagram API (Instagram Login, no Facebook Page needed).

Needs one secret, IG_ACCESS_TOKEN: the 60-day token from the Meta app dashboard
(Instagram > API setup with Instagram business login > Generate token). Every run refreshes it.

Flow: create a resumable REELS container -> send the mp4 bytes -> wait until FINISHED -> media_publish.
`python -m autodoc.instagram --check` prints the connected account and how long the token lasts.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .util import log

GRAPH = "https://graph.instagram.com"
RUPLOAD = "https://rupload.facebook.com/ig-api-upload"


def configured() -> bool:
    return bool(os.environ.get("IG_ACCESS_TOKEN", "").strip())


def _version(cfg: dict | None) -> str:
    return str(((cfg or {}).get("instagram") or {}).get("api_version", "v23.0"))


def _call(method: str, url: str, params: dict | None = None, data: bytes | None = None,
          headers: dict | None = None, timeout: int = 120) -> dict:
    if params and method == "GET":
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    elif params:
        data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        try:
            msg = json.loads(body).get("error", {}).get("message", body)
        except ValueError:
            msg = body
        raise RuntimeError(f"Instagram API {e.code}: {msg[:300]}") from None


def _token() -> str:
    return os.environ["IG_ACCESS_TOKEN"].strip()


def refresh(token: str) -> tuple[str, int]:
    """Extend the long-lived token by 60 days (allowed once it is 24 h old). Returns (token, days_left)."""
    try:
        r = _call("GET", f"{GRAPH}/refresh_access_token", {"grant_type": "ig_refresh_token", "access_token": token})
        return r.get("access_token", token), int(r.get("expires_in", 0)) // 86400
    except RuntimeError as e:
        log.info("Instagram token not refreshed (%s)", e)
        return token, -1


def account(token: str, cfg: dict | None = None) -> dict:
    return _call("GET", f"{GRAPH}/{_version(cfg)}/me", {"fields": "user_id,username", "access_token": token})


def caption(meta: dict, cfg: dict) -> str:
    """Title + the story part of the description + hashtags, within Instagram's limits."""
    title = re.sub(r"\s*#shorts\b", "", meta.get("title", ""), flags=re.I).strip()
    desc = meta.get("description", "").split("\n\nSources:")[0].strip()
    desc = re.sub(r"#\w+", "", desc).strip()
    desc = (meta.get("captions") or {}).get("instagram") or desc   # written for Instagram by the packager
    ig = cfg.get("instagram") or {}
    cta = ig.get("call_to_action", "Follow so you don't miss tomorrow's episode.")
    tags = []
    for t in list(meta.get("tags", [])) + list(ig.get("hashtags", [])):
        h = "#" + re.sub(r"[^0-9A-Za-z_]", "", str(t).replace(" ", "")).lower()
        if len(h) > 2 and h not in tags:
            tags.append(h)
    text = f"{title}\n\n{desc}\n\n{cta}\n\n{' '.join(tags[:15])}"
    return text[:2150]


def post_reel(video: Path, meta: dict, cfg: dict) -> dict:
    """Publish one video as a Reel. Returns {"id", "permalink"}."""
    v = _version(cfg)
    token = _token()
    me = account(token, cfg)
    uid = me.get("user_id") or me.get("id")
    log.info("Instagram: posting %s as @%s", video.name, me.get("username"))
    ig = cfg.get("instagram") or {}
    c = _call("POST", f"{GRAPH}/{v}/{uid}/media", {
        "media_type": "REELS", "upload_type": "resumable", "caption": caption(meta, cfg),
        "share_to_feed": "true" if ig.get("share_to_feed", True) else "false",
        "thumb_offset": str(int(ig.get("cover_ms", 1200))), "access_token": token})
    cid = c["id"]
    size = video.stat().st_size
    _call("POST", f"{RUPLOAD}/{v}/{cid}", data=video.read_bytes(), timeout=600,
          headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size),
                   "Content-Type": "application/octet-stream"})
    for _ in range(60):  # Instagram transcodes the video; usually 30-90 s
        st = _call("GET", f"{GRAPH}/{v}/{cid}", {"fields": "status_code,status", "access_token": token})
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram could not process the video: {st.get('status')}")
        time.sleep(10)
    else:
        raise RuntimeError("Instagram is still processing the video after 10 minutes")
    pub = _call("POST", f"{GRAPH}/{v}/{uid}/media_publish", {"creation_id": cid, "access_token": token})
    mid = pub["id"]
    try:
        link = _call("GET", f"{GRAPH}/{v}/{mid}", {"fields": "permalink", "access_token": token}).get("permalink", "")
    except RuntimeError:
        link = ""
    log.info("Instagram Reel published: %s", link or mid)
    return {"id": mid, "permalink": link}


def check(cfg: dict | None = None) -> int:
    if not configured():
        print("IG_ACCESS_TOKEN is not set. Add it as a GitHub secret (see README: Instagram).")
        return 2
    token, days = refresh(_token())
    try:
        me = account(token, cfg)
    except RuntimeError as e:
        print(f"Instagram token does not work: {e}")
        return 1
    print(f"Instagram connected: @{me.get('username')} (id {me.get('user_id') or me.get('id')})")
    if days >= 0:
        print(f"Token is good for about {days} more days; every run renews it.")
    return 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        from .util import load_config
        sys.exit(check(load_config()))
    print(__doc__)
