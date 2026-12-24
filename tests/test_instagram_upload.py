"""Reels: what happens when Meta's upload server gives up on a good file."""
import pytest

from autodoc import instagram, upload_ready
from autodoc.util import ROOT

FAIL = RuntimeError('Instagram API 400: {"debug_info":{"type":"ProcessingFailedError"}}')


@pytest.fixture
def api(monkeypatch, tmp_path):
    video = tmp_path / "v.mp4"
    video.write_bytes(b"x")
    state = {"calls": [], "upload": None, "status": {}, "video": video}

    def call(method, url, params=None, data=None, headers=None, timeout=120):
        params = params or {}
        state["calls"].append((url, params))
        if "rupload" in url:
            if state["upload"]:
                raise state["upload"]
            return {}
        if url.endswith("/media_publish"):
            return {"id": "m1"}
        if url.endswith("/media"):
            return {"id": "fetched" if "video_url" in params else "uploaded"}
        if "status_code" in params.get("fields", ""):
            return {"status_code": state["status"].get(url.rsplit("/", 1)[1], "FINISHED")}
        return {"permalink": "https://ig/m1"}

    monkeypatch.setattr(instagram, "_call", call)
    monkeypatch.setattr(instagram, "account", lambda *a: {"id": "7", "username": "me"})
    monkeypatch.setattr(instagram.time, "sleep", lambda s: None)
    monkeypatch.setenv("IG_ACCESS_TOKEN", "tok")
    return state


def published(state):
    return [p["creation_id"] for u, p in state["calls"] if u.endswith("/media_publish")]


def test_normal_upload(api):
    assert instagram.post_reel(api["video"], {}, {}, "https://x/v.mp4")["permalink"] == "https://ig/m1"
    assert published(api) == ["uploaded"]


def test_container_that_still_finishes_is_used(api):
    api["upload"] = FAIL
    instagram.post_reel(api["video"], {}, {}, "https://x/v.mp4")
    assert published(api) == ["uploaded"]


def test_falls_back_to_public_address_once(api):
    api["upload"], api["status"] = FAIL, {"uploaded": "ERROR"}
    instagram.post_reel(api["video"], {}, {}, "https://x/v.mp4")
    assert published(api) == ["fetched"]


def test_no_public_address_fails_without_publishing(api):
    api["upload"], api["status"] = FAIL, {"uploaded": "ERROR"}
    with pytest.raises(RuntimeError, match="could not process"):
        instagram.post_reel(api["video"], {}, {})
    assert published(api) == []


def test_other_upload_errors_are_not_retried(api):
    api["upload"] = RuntimeError("Instagram API 401: bad token")
    with pytest.raises(RuntimeError, match="401"):
        instagram.post_reel(api["video"], {}, {}, "https://x/v.mp4")
    assert published(api) == []


def test_public_url(monkeypatch):
    monkeypatch.setenv("GITHUB_REPOSITORY", "me/repo")
    monkeypatch.setenv("GITHUB_SHA", "abc")
    assert upload_ready.public_url(ROOT / "ready/a/b.mp4") == "https://raw.githubusercontent.com/me/repo/abc/ready/a/b.mp4"
    monkeypatch.delenv("GITHUB_SHA")
    assert upload_ready.public_url(ROOT / "ready/a/b.mp4") == ""
