"""Post Shorts to Instagram as Reels with the free Instagram API (no Facebook Page needed).

Needs one secret, IG_ACCESS_TOKEN, from the Meta app dashboard. Two kinds work:
- Unified login (all new Meta apps): a system-user token for graph.facebook.com. By default it never expires.
- Instagram login (older apps): starts with "IG", for graph.instagram.com, lasts 60 days; the check renews it.

Flow: create a resumable REELS container -> send the mp4 bytes -> wait until FINISHED -> media_publish.
`python -m autodoc.instagram --check` prints the connected account and how long the token lasts.
`python -m autodoc.instagram --stats` prints followers and how the newest posts did.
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

from . import public_file
from .util import log

GRAPH = "https://graph.instagram.com"
FB_GRAPH = "https://graph.facebook.com"
RUPLOAD = "https://rupload.facebook.com/ig-api-upload"


def configured() -> bool:
    return bool(os.environ.get("IG_ACCESS_TOKEN", "").strip())


def _unified(token: str) -> bool:
    """Tokens from Instagram login start with IG; everything else is Meta's newer Unified login."""
    return not token.startswith("IG")


def _version(cfg: dict | None, token: str = "IG") -> str:
    ig = (cfg or {}).get("instagram") or {}
    return str(ig.get("unified_api_version", "v26.0") if _unified(token) else ig.get("api_version", "v23.0"))


def _graph(token: str) -> str:
    return FB_GRAPH if _unified(token) else GRAPH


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
    if _unified(token):
        accts = _call("GET", f"{FB_GRAPH}/{_version(cfg, token)}/me/assigned_instagram_accounts",
                      {"fields": "id,username", "access_token": token}).get("data", [])
        want = str(((cfg or {}).get("instagram") or {}).get("username") or "").lstrip("@").lower()
        if want:
            accts = [a for a in accts if a.get("username", "").lower() == want]
        if not accts:
            raise RuntimeError("the token has no Instagram account: generate it again and select your account")
        if len(accts) > 1:   # never guess where to post
            raise RuntimeError("the token has several Instagram accounts ("
                               + ", ".join("@" + a.get("username", "?") for a in accts)
                               + "): set instagram.username in config.yaml")
        return accts[0]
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


def _wait(base: str, cid: str, token: str, minutes: float) -> str:
    """Poll a container while Instagram transcodes it (usually 30-90 s). Returns "" when ready, else the reason."""
    for _ in range(int(minutes * 6)):
        st = _call("GET", f"{base}/{cid}", {"fields": "status_code,status", "access_token": token})
        code = st.get("status_code")
        if code in ("FINISHED", "PUBLISHED"):
            return ""
        if code in ("ERROR", "EXPIRED"):
            return f"Instagram could not process the video: {st.get('status')}"
        time.sleep(10)
    return f"Instagram is still processing the video after {minutes:g} minutes"


def post_reel(video: Path, meta: dict, cfg: dict) -> dict:
    """Publish one video as a Reel. Returns {"id", "permalink"}.

    Meta's upload server sometimes gives up after about 35 s with a ProcessingFailedError although the file is
    fine. The container may still finish, so wait for it; if it doesn't, let Instagram fetch the file from a
    temporary public address instead. Only one container is ever published.
    """
    token = _token()
    v, graph = _version(cfg, token), _graph(token)
    me = account(token, cfg)
    uid = me.get("user_id") or me.get("id")
    base = f"{graph}/{v}"
    log.info("Instagram: posting %s as @%s", video.name, me.get("username"))
    ig = cfg.get("instagram") or {}
    params = {"media_type": "REELS", "caption": caption(meta, cfg),
              "share_to_feed": "true" if ig.get("share_to_feed", True) else "false",
              "thumb_offset": str(int(ig.get("cover_ms", 1200))), "access_token": token}
    cid = _call("POST", f"{base}/{uid}/media", {**params, "upload_type": "resumable"})["id"]
    minutes = 10
    try:
        _call("POST", f"{RUPLOAD}/{v}/{cid}", data=video.read_bytes(), timeout=600,
              headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(video.stat().st_size),
                       "Content-Type": "application/octet-stream"})
    except RuntimeError as e:
        if "ProcessingFailedError" not in str(e):
            raise
        log.info("Instagram: the upload server gave up, checking whether the video still finishes")
        minutes = 2 if public_file.available() else 10
    problem = _wait(base, cid, token, minutes)
    if problem and public_file.available():
        log.info("Instagram: %s; asking it to fetch the file instead", problem)
        with public_file.shared(video) as url:
            cid = _call("POST", f"{base}/{uid}/media", {**params, "video_url": url})["id"]
            problem = _wait(base, cid, token, 10)
    if problem:
        raise RuntimeError(problem)
    pub = _call("POST", f"{graph}/{v}/{uid}/media_publish", {"creation_id": cid, "access_token": token})
    mid = pub["id"]
    try:
        link = _call("GET", f"{graph}/{v}/{mid}", {"fields": "permalink", "access_token": token}).get("permalink", "")
    except RuntimeError:
        link = ""
    log.info("Instagram Reel published: %s", link or mid)
    return {"id": mid, "permalink": link}


def check(cfg: dict | None = None) -> int:
    if not configured():
        print("IG_ACCESS_TOKEN is not set. Add it as a GitHub secret (see README: Instagram).")
        return 2
    token, days = _token(), -1
    if not _unified(token):
        token, days = refresh(token)
    try:
        me = account(token, cfg)
    except RuntimeError as e:
        print(f"Instagram token does not work: {e}")
        return 1
    print(f"Instagram connected: @{me.get('username')} (id {me.get('user_id') or me.get('id')})")
    if _unified(token):
        try:
            perms = _call("GET", f"{FB_GRAPH}/{_version(cfg, token)}/me/permissions", {"access_token": token})
            granted = {p["permission"] for p in perms.get("data", []) if p.get("status") == "granted"}
        except RuntimeError as e:
            print(f"Could not read the token's permissions: {e}")
            return 0
        if "instagram_content_publish" not in granted:
            print("The token may not post: add instagram_content_publish to the configuration and generate it again.")
            return 1
        print("Posting is allowed.")
    if days >= 0:
        print(f"Token is good for about {days} more days; every run renews it.")
    return 0


def stats(cfg: dict | None = None, limit: int = 30) -> str:
    """Followers and the newest posts, best first. Views and saves need the token's insights permission."""
    token = _token()
    me = account(token, cfg)
    base, auth = f"{_graph(token)}/{_version(cfg, token)}", {"access_token": token}
    uid = me.get("user_id") or me.get("id")
    who = _call("GET", f"{base}/{uid}", {"fields": "username,followers_count,media_count", **auth})
    media = _call("GET", f"{base}/{uid}/media", {
        "fields": "id,caption,permalink,timestamp,like_count,comments_count", "limit": str(limit), **auth}).get("data", [])
    rows, error = [], ""
    for m in media:
        got = {}
        if not error:   # one refusal means the permission is missing for every post
            try:
                got = {d["name"]: d["values"][0]["value"] for d in _call("GET", f"{base}/{m['id']}/insights", {
                    "metric": "views,reach,saved,shares,ig_reels_avg_watch_time", **auth}).get("data", [])}
            except RuntimeError as e:
                error = str(e)
        rows.append((m, got))
    rows.sort(key=lambda r: (r[1].get("views", 0), r[0].get("like_count", 0)), reverse=True)
    out = [f"# Instagram @{who.get('username')}: {who.get('followers_count', '?')} followers, {who.get('media_count', '?')} posts",
           "", "| Date | Post | Views | Likes | Comments | Saves | Shares | Avg watched |", "|---|---|---|---|---|---|---|---|"]
    for m, g in rows:
        first = " ".join((m.get("caption") or "").split("\n")[0].replace("|", "/").split())[:60]
        watched = f"{g['ig_reels_avg_watch_time'] / 1000:.0f} s" if g.get("ig_reels_avg_watch_time") else "?"
        out.append(f"| {m.get('timestamp', '')[:10]} | [{first}]({m.get('permalink', '')}) | {g.get('views', '?')} | "
                   f"{m.get('like_count', '?')} | {m.get('comments_count', '?')} | {g.get('saved', '?')} | {g.get('shares', '?')} | {watched} |")
    if error:
        out += ["", f"Views and saves could not be read: {error}"]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    if "--check" in sys.argv:
        from .util import load_config
        sys.exit(check(load_config()))
    if "--stats" in sys.argv:
        from .util import load_config
        try:
            print(stats(load_config()))
        except (KeyError, RuntimeError) as e:
            print(f"Instagram numbers could not be read: {e}")
            sys.exit(1)
        sys.exit(0)
    print(__doc__)
