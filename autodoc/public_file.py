"""Give one file a public web address for a few minutes, so Instagram can fetch it.

On GitHub Actions the file goes into a temporary release of this (public) repository, removed again afterwards.
"""
from __future__ import annotations

import json
import os
import time
import urllib.request
from contextlib import contextmanager
from pathlib import Path

from .util import log


def available() -> bool:
    return bool(os.environ.get("GITHUB_TOKEN") and os.environ.get("GITHUB_REPOSITORY"))


def _api(method: str, url: str, data: bytes | None = None, kind: str = "application/json") -> dict:
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json",
        "Content-Type": kind})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read().decode() or "{}")


def _direct(url: str) -> str:
    """Follow the redirect without a token: proves the file is public and gives the final address."""
    with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as r:
        return r.url


@contextmanager
def shared(path: Path):
    """Yield a public address for the file. The temporary release and its tag are always cleaned up."""
    repo = f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}"
    tag = f"reel-upload-{int(time.time())}"
    rel = _api("POST", f"{repo}/releases", json.dumps({
        "tag_name": tag, "target_commitish": os.environ.get("GITHUB_SHA", "main"), "name": "Temporary Reel upload",
        "body": "Removed automatically once Instagram has the video.", "prerelease": True}).encode())
    try:
        asset = _api("POST", rel["upload_url"].split("{")[0] + "?name=reel.mp4", path.read_bytes(), "video/mp4")
        yield _direct(asset["browser_download_url"])
    finally:
        for url in (f"{repo}/releases/{rel['id']}", f"{repo}/git/refs/tags/{tag}"):
            try:
                _api("DELETE", url)
            except Exception as e:  # noqa: BLE001
                log.warning("Could not remove the temporary upload (%s)", e)
