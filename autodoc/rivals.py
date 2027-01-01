"""Competitor scout: what other body-science channels post, how often, and what breaks out. Read-only.

  python -m autodoc.channel rivals
  python -m autodoc.channel rivals --topic "polar plunge body; champagne cork eye"   # these searches instead

Cost: about 100 quota units per search in config.yaml (rivals.searches) plus ~3 per channel, of the free
10,000 a day. Titles are shown for comparison only; never copy them.
"""
from __future__ import annotations

import datetime as dt
import re
import statistics

from . import upload

SHORT_MAX = 180   # YouTube's own limit for a Short


def seconds(iso: str) -> int:
    """'PT1M5S' -> 65"""
    m = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def _row(it: dict, now: dt.datetime) -> dict:
    sn, st = it["snippet"], it.get("statistics", {})
    born = dt.datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))
    return {"id": it["id"], "title": sn["title"], "channel": sn["channelTitle"], "channel_id": sn["channelId"],
            "views": int(st.get("viewCount", 0)), "likes": int(st.get("likeCount", 0)),
            "comments": int(st.get("commentCount", 0)), "born": born,
            "days": max(0.04, (now - born).total_seconds() / 86400),
            "secs": seconds(it.get("contentDetails", {}).get("duration", ""))}


def _videos(yt, ids: list[str], now: dt.datetime) -> list[dict]:
    out, ids = [], list(dict.fromkeys(ids))
    for i in range(0, len(ids), 50):
        out += [_row(it, now) for it in yt.videos().list(
            part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50])).execute().get("items", [])]
    return out


def _channel(it: dict) -> dict:
    st = it.get("statistics", {})
    return {"id": it["id"], "name": it["snippet"]["title"], "subs": int(st.get("subscriberCount", 0)),
            "views": int(st.get("viewCount", 0)), "born": it["snippet"].get("publishedAt", "")[:10],
            "uploads": it["contentDetails"]["relatedPlaylists"]["uploads"]}


def _channels(yt, **by) -> list[dict]:
    return [_channel(it) for it in
            yt.channels().list(part="snippet,statistics,contentDetails", **by).execute().get("items", [])]


def _recent(yt, ch: dict, now: dt.datetime) -> list[dict]:
    items = yt.playlistItems().list(part="contentDetails", playlistId=ch["uploads"], maxResults=50).execute()
    return _videos(yt, [i["contentDetails"]["videoId"] for i in items.get("items", [])], now)


def summary(ch: dict, vids: list[dict], days: int = 30) -> dict:
    """Last `days` of Shorts: how many a week, the typical views and length, and the best ones.
    A new channel, or one whose newest 50 uploads (all we read) are recent, is rated over the time those cover."""
    new = [v for v in vids if v["days"] <= days and 0 < v["secs"] <= SHORT_MAX]
    span = max(1.0, min(days, max((v["days"] for v in vids), default=days)))
    med = lambda k: int(statistics.median(v[k] for v in new)) if new else 0  # noqa: E731
    return {**ch, "n": len(new), "per_week": round(len(new) / span * 7, 1), "median": med("views"),
            "secs": med("secs"), "top": sorted(new, key=lambda v: v["views"], reverse=True)[:8]}


def breakouts(vids: list[dict], subs: dict[str, int], max_subs: int, n: int = 20) -> list[dict]:
    """Shorts from small channels that travelled far beyond their followers: the reach a new channel can hope for."""
    out = [{**v, "subs": subs[v["channel_id"]]} for v in vids
           if v["channel_id"] in subs and subs[v["channel_id"]] <= max_subs and 0 < v["secs"] <= SHORT_MAX]
    return sorted(out, key=lambda v: v["views"], reverse=True)[:n]


def _cell(s: str, n: int = 70) -> str:
    return " ".join(s.replace("|", "/").split())[:n]


def _table(rows: list[dict]) -> list[str]:
    out = ["| Channel | Subs | Started | Shorts/week | Typical views | Length | Best Shorts (30 days) |",
           "|---|---|---|---|---|---|---|"]
    for r in rows:
        top = "; ".join(f"[{_cell(v['title'], 60)}](https://youtu.be/{v['id']}) {v['views']:,}" for v in r["top"])
        out.append(f"| {_cell(r['name'], 40)} | {r['subs']:,} | {r['born']} | {r['per_week']} | {r['median']:,} | "
                   f"{r['secs']} s | {top} |")
    return out


def _sources(days: int = 28) -> list[str]:
    """Where our own views come from."""
    end = dt.date.today()
    out = []
    for dim, name in (("insightTrafficSourceType", "Source"), ("country", "Country")):
        rep = upload.analytics_client().reports().query(
            ids="channel==MINE", startDate=(end - dt.timedelta(days=days)).isoformat(), endDate=end.isoformat(),
            dimensions=dim, sort="-views", maxResults=10, metrics="views,averageViewPercentage").execute()
        out += ["", f"| {name} | Views | % watched |", "|---|---|---|"]
        out += [f"| {r[0]} | {r[1]} | {r[2]:.0f}% |" for r in rep.get("rows", [])[:10]]
    return out


def run(cfg: dict, searches: str = "") -> str:
    c = dict(cfg.get("rivals") or {})
    if searches.strip():   # a one-off look at given subjects: skip the big channels, they don't change
        c.update(searches=[q.strip() for q in searches.split(";") if q.strip()], handles=[], peers=0)
    yt, now = upload._client(), dt.datetime.now(dt.timezone.utc)
    max_subs = int(c.get("small_channel_subs", 100000))
    out, notes = [f"# Competitors ({now:%d %b %Y})", ""], []

    me = _channels(yt, mine=True)[0]
    mine = _recent(yt, me, now)
    out += ["## Us", "", *_table([summary(me, mine)]), "", "| Our video | Length | Days old | Views | Likes | Comments |",
            "|---|---|---|---|---|---|"]
    out += [f"| [{_cell(v['title'])}](https://youtu.be/{v['id']}) | {v['secs']} s | {v['days']:.1f} | {v['views']:,} | "
            f"{v['likes']} | {v['comments']} |" for v in sorted(mine, key=lambda v: v["views"], reverse=True)]
    try:
        out += _sources()
    except Exception as e:  # noqa: BLE001
        notes.append(f"traffic sources: {str(e)[:120]}")

    big = []
    for handle in c.get("handles") or []:
        try:
            ch = _channels(yt, forHandle=handle)
            if not ch:
                notes.append(f"{handle}: no such channel")
                continue
            big.append(summary(ch[0], _recent(yt, ch[0], now)))
        except Exception as e:  # noqa: BLE001
            notes.append(f"{handle}: {str(e)[:120]}")
    out += ["", "## The big channels", "", *_table(sorted(big, key=lambda r: r["median"], reverse=True))]

    ids = []
    after = (now - dt.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    for q in c.get("searches") or []:
        try:
            res = yt.search().list(part="id", q=q, type="video", videoDuration="short", order="viewCount",
                                   relevanceLanguage="en", maxResults=50, publishedAfter=after).execute()
            ids += [i["id"]["videoId"] for i in res.get("items", []) if i.get("id", {}).get("videoId")]
        except Exception as e:  # noqa: BLE001
            notes.append(f"search “{q}”: {str(e)[:120]}")
    found = [v for v in _videos(yt, ids, now) if v["channel_id"] != me["id"]]
    hot = sorted((v for v in found if 0 < v["secs"] <= SHORT_MAX), key=lambda v: v["views"], reverse=True)[:60]
    out += ["", "## Most viewed in the searches, channels of any size (last 30 days)", "",
            "| Views | Likes per 1,000 | Length | Title | Channel |", "|---|---|---|---|---|"]
    out += [f"| {v['views']:,} | {1000 * v['likes'] / max(1, v['views']):.0f} | {v['secs']} s | "
            f"[{_cell(v['title'])}](https://youtu.be/{v['id']}) | {_cell(v['channel'], 40)} |" for v in hot]
    chans, cids = {}, list(dict.fromkeys(v["channel_id"] for v in found))
    for i in range(0, len(cids), 50):
        chans.update({x["id"]: x for x in _channels(yt, id=",".join(cids[i:i + 50]), maxResults=50)})
    hits = breakouts(found, {k: v["subs"] for k, v in chans.items()}, max_subs, 60)
    out += ["", f"## Breakouts on channels under {max_subs:,} subscribers (last 30 days)", "",
            "| Views | Subs | Length | Days old | Title | Channel |", "|---|---|---|---|---|---|"]
    out += [f"| {v['views']:,} | {v['subs']:,} | {v['secs']} s | {v['days']:.0f} | "
            f"[{_cell(v['title'])}](https://youtu.be/{v['id']}) | {_cell(v['channel'], 40)} |" for v in hits]

    peers = []
    for cid in list(dict.fromkeys(v["channel_id"] for v in hits))[:int(c.get("peers", 10))]:
        try:
            peers.append(summary(chans[cid], _recent(yt, chans[cid], now)))
        except Exception as e:  # noqa: BLE001
            notes.append(f"{chans[cid]['name']}: {str(e)[:120]}")
    out += ["", "## Small channels like ours that are growing", "",
            *_table(sorted(peers, key=lambda r: r["median"], reverse=True))]
    if notes:
        out += ["", "Not read: " + "; ".join(notes)]
    return "\n".join(out) + "\n"
