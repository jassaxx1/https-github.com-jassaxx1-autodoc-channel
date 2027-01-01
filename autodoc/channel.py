"""Channel tools run from the "Channel tools" workflow (or the /yt-audit, /yt-comment, /yt-retention skills).

  python -m autodoc.channel audit       # how the channel is doing + what to change (markdown)
  python -m autodoc.channel comments    # draft replies to new comments (add --post to publish them)
  python -m autodoc.channel retention   # real watch-time numbers (needs the yt-analytics.readonly scope)
  python -m autodoc.channel rivals      # competitors: how often they post, typical views, what breaks out

Everything prints markdown, so the workflow can show it on the run page. Comment text is only shown,
never stored. Scores are our own derived metric, not a YouTube number.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys

from . import rivals, stats, topics, upload
from .util import load_config, log


def _llm(cfg):
    from .llm import LLM
    return LLM(cfg)


def _channel(yt) -> dict:
    items = yt.channels().list(part="snippet,statistics", mine=True).execute().get("items", [])
    return items[0] if items else {}


# ── /yt-audit ────────────────────────────────────────────────────────────────
def audit(cfg: dict) -> str:
    state = topics.load_state()
    stats.refresh(state)
    yt = upload._client()
    ch = _channel(yt)
    st = ch.get("statistics", {})
    vids = list({v["youtube_id"]: v for v in state["videos"] if v.get("youtube_id")}.values())
    private = [v for v in vids if v.get("privacy") == "private"]
    pub = [v for v in vids if v.get("privacy") == "public"]
    out = [f"# Channel audit: {ch.get('snippet', {}).get('title', '?')} ({dt.date.today():%d %b %Y})", "",
           f"- Subscribers: **{st.get('subscriberCount', '?')}** (goal 1,000)",
           f"- Total views: **{st.get('viewCount', '?')}**",
           f"- Videos uploaded by the bot: {len(vids)} (public {len(pub)}, still private {len(private)})", ""]
    if private:
        out += ["## Fix first: these are still private (nobody can see them)", ""]
        out += [f"- [{v.get('title', v['topic'])[:70]}](https://studio.youtube.com/video/{v['youtube_id']}/edit)"
                for v in private[:20]]
        out.append("")
    rep = stats.report(state)
    if rep:
        out.append(rep)
    if len(pub) >= 3:
        rows = "\n".join(f"- {v['title']} | {v.get('kind')} | {v['views']} views, {v.get('likes', 0)} likes, "
                         f"{v.get('comments', 0)} comments, {max(1, (dt.date.today() - dt.date.fromisoformat(v['date'])).days)} days old"
                         for v in sorted(pub, key=stats.score, reverse=True)[:30])
        try:
            adv = _llm(cfg).json(
                "You are a YouTube growth strategist for a health-science channel. JSON only.",
                "Here are this channel's public videos with real numbers (best first):\n" + rows +
                "\n\nGive 5 specific, honest recommendations: which topics/formats/hooks to make more of, which to "
                "stop, and title or thumbnail patterns that differ between the winners and the losers. No generic "
                'advice, no buying views. {"recommendations": ["..."], "next_topics": ["5 video ideas"]}')
            out += ["## What to change (AI analysis of the numbers above)", ""]
            adv = adv if isinstance(adv, dict) else {"recommendations": adv}
            out += [f"{i}. {r}" for i, r in enumerate(adv.get("recommendations", []), 1)]
            if adv.get("next_topics"):
                out += ["", "**Next ideas:** " + "; ".join(adv["next_topics"])]
        except Exception as e:  # noqa: BLE001
            out.append(f"(AI analysis unavailable: {e})")
    else:
        out += ["## What to change", "",
                "Not enough public videos yet to compare. Make the private videos public first; the audit "
                "gets useful after about a week of public uploads."]
    out += ["", "_Score = our own metric (views + likes + comments per day), not a YouTube number._"]
    return "\n".join(out) + "\n"


# ── /yt-comment ──────────────────────────────────────────────────────────────
def comments(cfg: dict, post: bool = False, limit: int = 30) -> str:
    yt = upload._client()
    ch = _channel(yt)
    cid = ch.get("id")
    resp = yt.commentThreads().list(part="snippet,replies", allThreadsRelatedToChannelId=cid,
                                    maxResults=min(100, limit * 2), order="time", textFormat="plainText").execute()
    todo = []
    for th in resp.get("items", []):
        top = th["snippet"]["topLevelComment"]["snippet"]
        if top.get("authorChannelId", {}).get("value") == cid:
            continue
        replies = th.get("replies", {}).get("comments", [])
        if any(r["snippet"].get("authorChannelId", {}).get("value") == cid for r in replies):
            continue   # already answered
        todo.append({"id": th["snippet"]["topLevelComment"]["id"], "video": th["snippet"].get("videoId", ""),
                     "author": top.get("authorDisplayName", ""), "text": top.get("textDisplay", "")[:500]})
        if len(todo) >= limit:
            break
    if not todo:
        return "# Comment replies\n\nNo unanswered comments. 🎉\n"
    host = (cfg.get("host") or {}).get("name") or "the channel"
    numbered = "\n".join(f"[{i}] {c['text']}" for i, c in enumerate(todo))
    data = _llm(cfg).json(
        "You reply to YouTube comments for a health-science channel. JSON only.",
        f"Write a short, warm reply (max 2 sentences) as {host} to each comment. Answer questions simply and "
        "accurately; never give personal medical advice, diagnoses or doses (suggest a doctor instead). Ask a "
        "light follow-up question where natural, to keep the conversation going. For spam, insults or links, "
        'reply "" (skip).\n' + numbered + '\n{"replies": ["reply for [0]", "reply for [1]", ...]}')
    replies = data if isinstance(data, list) else data.get("replies", [])
    replies = [r if isinstance(r, str) else str((r or {}).get("reply", "")) for r in replies]
    out = ["# Comment replies " + ("(posted)" if post else "(drafts, nothing posted yet)"), ""]
    posted = 0
    for i, c in enumerate(todo):
        r = (replies[i] if i < len(replies) else "").strip()
        status = "skipped"
        if r and post:
            try:
                yt.comments().insert(part="snippet", body={"snippet": {"parentId": c["id"], "textOriginal": r}}).execute()
                status, posted = "posted", posted + 1
            except Exception as e:  # noqa: BLE001
                status = f"failed: {str(e)[:120]}"
        elif r:
            status = "draft"
        out += [f"**{c['author']}** on [video](https://youtu.be/{c['video']}): {c['text']}",
                f"> ↳ {r or '(no reply)'}  _({status})_", ""]
    if not post:
        out.append("To publish these replies, run the workflow again with **post replies** ticked.")
    else:
        out.append(f"Posted {posted} replies.")
    return "\n".join(out) + "\n"


# ── /yt-retention ────────────────────────────────────────────────────────────
def retention(cfg: dict, days: int = 28) -> str:
    ya = upload.analytics_client()
    end = dt.date.today()
    try:
        rep = ya.reports().query(ids="channel==MINE", startDate=(end - dt.timedelta(days=days)).isoformat(),
                                 endDate=end.isoformat(), dimensions="video", sort="-views", maxResults=50,
                                 metrics="views,averageViewDuration,averageViewPercentage,subscribersGained").execute()
    except Exception as e:  # noqa: BLE001
        msg = str(e)
        if "insufficient" in msg.lower() or "403" in msg or "scope" in msg.lower():
            return ("# Retention\n\nThe YouTube token can't read Analytics yet. One-time fix: in Google Cloud, enable "
                    "**YouTube Analytics API**; then make a new refresh token in the OAuth Playground with the scopes "
                    "`youtube.upload`, `youtube.force-ssl` **and** `yt-analytics.readonly`, and replace the "
                    "YT_REFRESH_TOKEN secret (see docs/SETUP.md).\n\nError: " + msg[:300] + "\n")
        raise
    rows = rep.get("rows", [])
    if not rows:
        return f"# Retention (last {days} days)\n\nNo views in this period yet.\n"
    state = topics.load_state()
    titles = {v["youtube_id"]: (v.get("title") or v["topic"], v.get("kind", "")) for v in state["videos"] if v.get("youtube_id")}
    out = [f"# Retention (last {days} days, from YouTube Analytics)", "",
           "| Video | Type | Views | Avg watched | % watched | Subs gained |", "|---|---|---|---|---|---|"]
    for vid, views, avd, pct, subs in rows:
        t, k = titles.get(vid, (vid, ""))
        out.append(f"| [{t[:55]}](https://youtu.be/{vid}) | {k} | {views} | {int(avd)} s | {pct:.0f}% | {subs} |")
    shorts = [r for r in rows if titles.get(r[0], ("", ""))[1] == "short"]
    if shorts:
        best = max(shorts, key=lambda r: r[3])
        out += ["", f"Best-held Short: **{titles[best[0]][0]}** ({best[3]:.0f}% watched). "
                "Shorts above ~70% get pushed hardest; copy its hook style."]
    return "\n".join(out) + "\n"


def trending(cfg: dict, regions=("US", "IN", "GB", "CA", "AU")) -> str:
    """Today's YouTube most-popular charts (1 quota unit per call): what is being watched right now,
    per country and category, with views per hour since upload to spot breakouts."""
    yt = upload._client()
    cats = {}
    try:
        for it in yt.videoCategories().list(part="snippet", regionCode="US").execute().get("items", []):
            cats[it["id"]] = it["snippet"]["title"]
    except Exception:  # noqa: BLE001
        pass
    now = dt.datetime.now(dt.timezone.utc)
    out, tally = [f"# YouTube trending now ({now:%d %b %Y %H:%M} UTC)", ""], {}
    for reg in regions:
        try:
            items = yt.videos().list(part="snippet,statistics,contentDetails", chart="mostPopular", regionCode=reg,
                                     maxResults=50).execute().get("items", [])
        except Exception as e:  # noqa: BLE001
            out.append(f"{reg}: failed ({str(e)[:100]})")
            continue
        rows = []
        for it in items:
            sn, st = it["snippet"], it.get("statistics", {})
            views = int(st.get("viewCount", 0))
            age_h = max(1.0, (now - dt.datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))).total_seconds() / 3600)
            cat = cats.get(sn.get("categoryId", ""), sn.get("categoryId", ""))
            tally[cat] = tally.get(cat, 0) + 1
            rows.append((views / age_h, views, cat, sn["title"][:70], sn["channelTitle"][:25], it["id"]))
        rows.sort(reverse=True)
        out += [f"## {reg}: top 15 by views per hour", "", "| Views/h | Views | Category | Title | Channel |", "|---|---|---|---|---|"]
        out += [f"| {int(r[0]):,} | {r[1]:,} | {r[2]} | [{r[3]}](https://youtu.be/{r[5]}) | {r[4]} |" for r in rows[:15]]
        out.append("")
    out += ["## Categories across all charts", ""] + [f"- {k}: {v}" for k, v in sorted(tally.items(), key=lambda x: -x[1])]
    return "\n".join(out) + "\n"


def imagetest(cfg: dict) -> str:
    """Try every image generator once and report which ones work (for the 'real' look)."""
    import tempfile
    from pathlib import Path
    from .visuals import AIImageFinder
    out = ["# Image generators", ""]
    f = AIImageFinder(cfg, Path(tempfile.mkdtemp()), (1080, 1920))
    for name in list(f.backends):
        try:
            data = getattr(f, "_gen_" + name)("a hand holding one clove above a wooden table, dark studio", 768, 1344, 1)
            out.append(f"- **{name}**: works ({len(data) // 1024} KB image)")
        except Exception as e:  # noqa: BLE001
            out.append(f"- **{name}**: fails ({str(e)[:200]})")
    from . import kaggle_video
    if not kaggle_video.configured():
        import os
        miss = [k for k in ("KAGGLE_USERNAME", "KAGGLE_API_TOKEN") if not os.environ.get(k)]
        out.append("- **kaggle**: missing secret(s): " + ", ".join(miss))
    else:
        import os
        try:
            kr = kaggle_video._runner()
            r = kr.call("GET", "/kernels/list?" + __import__("urllib.parse").parse.urlencode(
                {"user": os.environ["KAGGLE_USERNAME"], "pageSize": 5}))
            out.append(f"- **kaggle**: login works for {os.environ['KAGGLE_USERNAME']} ({len(r) if isinstance(r, list) else 0} notebooks)")
        except BaseException as e:  # noqa: BLE001
            out.append(f"- **kaggle**: login fails ({str(e)[:200]})")
    return "\n".join(out) + "\n"


def scout(cfg: dict) -> str:
    """What the topic scouts and analysts would pick right now. Makes and changes nothing."""
    from . import crew
    from .crew import analysts
    _, text = analysts.trending_topic(cfg, topics.load_state(), crew.Report())
    return text


def draft(cfg: dict, topic: str = "", kind: str = "short") -> str:
    """The whole writers' team on one topic, plus the content check. No video, nothing posted or recorded."""
    from . import crew, research, script as scripting
    from .crew import inspectors, writers
    llm, helper, report, state = _llm(cfg), crew.HelperLLM(cfg), crew.Report(), topics.load_state()
    res = research.fetch(topics.plan(llm, topic), cfg["llm"]["max_source_chars"]) if topic else topics.pick(llm, cfg, state, story=kind == "long")
    s = scripting.write(llm, cfg, res, kind)
    writers.before_factcheck(helper, s, res, report)
    s = scripting.fact_check(llm, s, res)
    writers.after_factcheck(helper, s, res, report)
    meta = {"title": s.title, "description": " ".join(res.sources) + " " + cfg["channel"]["disclaimer"]}
    bad, note, hold = inspectors.content(helper, meta, s, res, cfg, False)
    report.add("Inspectors", "Content", "; ".join([f"BLOCK: {b}" for b in bad] + [f"HOLD: {h}" for h in hold] + note) or "ok")
    out = [f"# Draft: {s.title}", "", f"Thumbnail: {s.thumbnail_text}", ""]
    out += [f"{i}. {sc.narration}" for i, sc in enumerate(s.scenes, 1)]
    out += ["", "Pictures, scene by scene:"] + [f"SCENE {json.dumps(sc.visual, ensure_ascii=False)}" for sc in s.scenes]
    out += [""] + [f"**{k.title()}:** {v}\n" for k, v in s.captions.items()]
    return "\n".join(out + ["Sources: " + ", ".join(res.sources), "", report.markdown()])


def coach(cfg: dict) -> str:
    """The coaches' report on the latest numbers. Prints only; the weekly run is what saves the lessons."""
    from . import crew
    from .crew import coaches
    state = topics.load_state()
    stats.refresh(state)
    return coaches.review(cfg, state, crew.HelperLLM(cfg), coach_llm=coaches.main_ai(cfg))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="autodoc.channel")
    ap.add_argument("tool", choices=["audit", "comments", "retention", "imagetest", "trending", "scout", "draft", "draft-film", "postiz", "coach", "rivals", "optimize"])
    ap.add_argument("--topic", default="", help="draft: any idea (default: the next one in topics.txt). rivals: searches to use instead of the usual ones, split by ;")
    ap.add_argument("--post", action="store_true", help="comments: publish the replies (default: drafts only)")
    a = ap.parse_args(argv)
    if a.tool == "imagetest":
        print(imagetest(load_config()))
        return 0
    if a.tool == "postiz":
        from . import postiz
        return postiz.check()
    if a.tool in ("draft", "draft-film"):
        print(draft(load_config(), a.topic, "long" if a.tool == "draft-film" else "short"))
        return 0
    if a.tool == "optimize":
        from . import crew
        from .crew import optimizer
        cfg = load_config()
        print(optimizer.save_titles(upload._client(), a.topic) if a.post and a.topic
              else optimizer.published(upload._client(), crew.HelperLLM(cfg)))
        return 0
    if a.tool == "scout":
        print(scout(load_config()))
        return 0
    if not upload.configured():
        print("YouTube secrets are missing (YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN).")
        return 2
    cfg = load_config()
    try:
        print({"audit": audit, "coach": coach, "retention": retention, "trending": trending, "rivals": lambda c: rivals.run(c, a.topic)}.get(a.tool, lambda c: comments(c, a.post))(cfg))
    except Exception as e:  # noqa: BLE001
        log.error("%s failed: %s", a.tool, e)
        print(f"{a.tool} failed: {str(e)[:400]}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
