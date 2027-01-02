"""End-to-end: topic -> research -> script -> fact-check -> voice -> visuals -> render -> thumbnail -> upload."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import os
import shutil
import sys
import time
from pathlib import Path

from . import actors as A
from . import anim, body3d, stats, audio, captions, crew, render, research, script as scripting, thumbnail, topics, upload, instagram
from . import approval
from .crew import analysts, inspectors, optimizer, publishers, writers
from .llm import LLM
from . import tts
from .tts import Narrator, fallbacks
from .util import ROOT, duration, load_config, log, run, slugify, write_json
from .visuals import AIImageFinder, ClipFinder, ImageFinder, Visual, callout, frame_image, overlay_png, prepare_clip, title_card

TAIL = 1.5  # seconds of music after the last line


def fit_to_length(narrator_out: list[tuple[Path, float]], scenes, fmt, pause) -> tuple[list, list]:
    """Keep the video under its hard cap: speed up slightly (≤12%) or drop late-middle scenes."""
    items = list(zip(scenes, narrator_out))
    limit = fmt["max_seconds"]

    def total(its):
        return sum(d + pause for _, (_, d) in its) + TAIL

    while total(items) > limit * 1.12 and len(items) > 3:
        dropped = items.pop(-2)  # keep the closing line / call to action
        log.info("Over length; dropped scene: %.60s…", dropped[0].narration)
    if total(items) > limit:
        factor = (sum(d for _, (_, d) in items)) / (limit - TAIL - pause * len(items))
        log.info("Speeding narration up by %.1f%% to fit %ss", (factor - 1) * 100, limit)
        new = []
        for sc, (wav, _) in items:
            fast = wav.with_name(wav.stem + "_fit.wav")
            run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-af", f"atempo={factor:.4f}", str(fast)])
            new.append((sc, (fast, duration(fast))))
        items = new
    return [s for s, _ in items], [n for _, n in items]


PERSON_WORDS = [(("tired", "sleepy", "exhaust", "fatigue", "crash"), "tired"), (("yawn",), "yawn"),
                (("sleep", "bed", "night"), "sleep"), (("stress", "anxi", "cortisol", "panic"), "stressed"),
                (("exercise", "workout", "lift", "gym"), "exercise"), (("run", "walk", "jog"), "run"),
                (("drink", "sip", "cup"), "drink"), (("eat", "meal", "bite", "snack", "breakfast"), "eat"),
                (("happy", "mood", "dopamine", "reward", "pleasure"), "happy"), (("think", "focus", "remember", "learn"), "think")]


SETTING_WORDS = [(("doctor", "hospital", "diagnos", "blood test", "patient", "disease", "medicine"), "clinic"),
                 (("sleep", "night", "bed", "melatonin", "insomnia", "wake"), "bedroom_night"),
                 (("eat", "meal", "breakfast", "cook", "food", "drink", "kitchen", "sugar", "snack"), "kitchen"),
                 (("exercise", "muscle", "workout", "gym", "lift"), "gym"),
                 (("walk", "run", "sun", "outside", "fresh air", "park"), "park"),
                 (("work", "focus", "office", "desk", "screen", "study"), "office"),
                 (("restaurant", "fast food", "dinner"), "restaurant"), (("tooth", "teeth", "brush", "shower"), "bathroom")]
ITEMS = [(("coffee", "caffeine", "espresso"), "coffee"), (("donut", "doughnut", "pastry"), "donut"),
         (("soda", "soft drink", "cola"), "soda"), (("energy drink",), "energy_drink"), (("water", "hydrat"), "water"),
         (("phone", "screen", "scroll"), "phone"), (("pill", "drug", "medicine", "painkiller"), "pill"),
         (("burger", "fast food"), "burger"), (("pizza",), "pizza"), (("candy", "sweets"), "candy"),
         (("cake", "dessert"), "cake"), (("ice cream",), "icecream"), (("salad", "vegetable", "fibre", "fiber"), "salad"),
         (("alcohol", "wine", "beer"), "alcohol"), (("apple", "fruit"), "apple"), (("sugar", "glucose"), "sugar")]


def auto_visual(narration: str, i: int, title: str) -> dict:
    """Pick a cartoon story scene from the words of a scene (used when the script gave none)."""
    low = narration.lower()
    action = next((act for words, act in PERSON_WORDS if any(w in low for w in words)), None)
    item = next((it for words, it in ITEMS if any(w in low for w in words)), "")
    setting = next((st for words, st in SETTING_WORDS if any(w in low for w in words)), "living_room")
    action = {"sleep": "lie", "tired": "yawn"}.get(action, action)
    if not action:
        action = "drink" if item in ("coffee", "soda", "water", "energy_drink", "alcohol") else (
            "eat" if item in ("donut", "burger", "pizza", "candy", "cake", "icecream", "salad", "apple") else
            ("phone" if item == "phone" else ("think", "talk", "idle", "shrug")[i % 4]))
    chars = [{"who": "you", "action": action, "item": item if action in ("drink", "eat", "phone", "lie") else ""}]
    if setting == "clinic":
        chars = [{"who": "doctor", "action": "talk", "talking": True}, {"who": "you", "action": "idle", "expression": "worried"}]
    actor = A.guess_actor(narration)
    thought = actor if action in ("think", "idle", "shrug", "talk") and actor else ""
    return anim.validate({"type": "story", "setting": setting, "characters": chars, "thought": thought})



def produce(cfg: dict, script: scripting.Script, res: research.Research, workdir: Path, tts_engine: str | None) -> dict:
    kind = script.kind
    fmt = cfg["formats"][kind]
    size = (fmt["width"], fmt["height"])
    pause = fmt.get("scene_pause", cfg["tts"]["scene_pause"])   # Shorts: tight cuts
    tail = fmt.get("tail", TAIL)
    work = workdir / f"_{kind}"
    work.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    # 1. Voice. If the primary engine dies mid-video, redo everything with the fallback so the voice stays consistent.
    tcfg = cfg
    if fmt.get("tts_rate") or fmt.get("kokoro_speed") or fmt.get("voice"):   # Shorts: a livelier voice that talks a little faster
        tcfg = type(cfg)(cfg)
        tcfg["tts"] = {**cfg["tts"], **({"edge_rate": fmt["tts_rate"]} if fmt.get("tts_rate") else {}),
                       **({"kokoro_speed": fmt["kokoro_speed"]} if fmt.get("kokoro_speed") else {}), **(fmt.get("voice") or {})}

    def narrate(engine):
        nar = Narrator(tcfg, engine)
        return [(work / f"vo_{i:03d}.wav", nar.say(s.narration, work / f"vo_{i:03d}.wav", s.sound)) for i, s in enumerate(script.scenes)], nar.used
    try:
        voiced, engine_used = narrate(tts_engine)
    except Exception as e:  # noqa: BLE001
        fb = next((x for x in fallbacks(tcfg["tts"]) if x != (tts_engine or tcfg["tts"]["engine"])), None)
        if not fb:
            raise
        log.warning("Narration failed (%s); redoing with %s", e, fb)
        voiced, engine_used = narrate(fb)
    finally:
        tts.close()
    scenes, voiced = fit_to_length(voiced, script.scenes, fmt, pause)
    script.scenes = scenes
    scene_durs = [d + pause for _, d in voiced]
    t_voice = time.time()

    # 2. Visuals. Animated scenes are drawn in code. Image scenes, pass 1: a licensed image each;
    #    pass 2: fill gaps with the nearest real image (it gets a different camera move), or a title animation.
    specs = [sc.visual for sc in scenes]
    if fmt.get("style") in ("footage", "real"):   # photos/footage only, even if the script asked for an animation
        specs = [None] * len(scenes)
    all_anim = cfg["visuals"].get("animation_share", 1.0) >= 1.0
    if all_anim:   # cartoon-only channel: any scene without a usable animation gets one from its words
        for i, sc in enumerate(scenes):
            if not specs[i]:
                specs[i] = auto_visual(sc.narration, i, res.title)
                sc.visual = specs[i]
    host = host_info(cfg, res)
    if host and host["hidden"]:   # a voice only: nobody presents on camera, whatever the script asked for
        specs = [anim.without_host(sp) for sp in specs]
    if fmt.get("style") == "3d":   # one look for the whole video: every scene is a 3D model
        specs = [sp if sp and sp["type"] == "3d" else body3d.from_words(sc.narration, res.title, sp) for sp, sc in zip(specs, scenes)]
        question = scripting.opening_question(scenes[0].narration)
        if question and len(scenes) > 1:
            specs[0] = dict(specs[0], _role="question", _question=question)
            specs[-1] = dict(specs[-1], _role="answer")
    footage = fmt.get("style") == "footage"
    real = fmt.get("style") == "real"
    finder = None
    if not getattr(cfg, "_offline", False) and not all(specs):
        finder = (ClipFinder(cfg, workdir, size, fmt["fps"]) if footage
                  else AIImageFinder(cfg, workdir, size) if real else ImageFinder(cfg, workdir))

    def look(i, sc):   # footage: a real clip first; real: a generated photoreal image; then a licensed photo
        qs = [sc.visual_query, sc.fallback_query]
        return ((footage and finder.find_clip(qs))
                or (real and finder.generate(sc.image or sc.narration, seed=abs(hash(res.title)) % 9999 + i))
                or finder.find(qs))
    made = {}
    from . import kaggle_video
    if real and finder:   # free Kaggle GPUs: a sharp photoreal 3D render per scene (the reel look)
        made = kaggle_video.make(scenes, work, max_clips=int(fmt.get("ai_clips", 0)))

    def from_kaggle(i):
        m = made.get(i)
        if not m:
            return None
        v = Visual(path=m["key"], title="AI-generated", author="", license="generated", source_url="")
        if m["clip"]:
            dst = work / f"kclip_{i:03d}.mp4"
            try:
                prepare_clip(m["clip"], dst, size, fmt["fps"], duration(m["clip"]))
                if scenes[i].label:
                    png = work / f"label_{i:03d}.png"
                    callout(png, scenes[i].label, i, size=size)
                    overlay_png(dst, png)
                v.clip = dst
            except Exception as e:  # noqa: BLE001
                log.warning("Clip %d unusable: %s", i, e)
        return v
    if real and made:   # the reel look: every scene is a Kaggle render, moved by the camera, with a label
        found = [from_kaggle(i) for i in range(len(scenes))]
    elif real and finder and kaggle_video.configured():
        raise RuntimeError("Kaggle made no images; not falling back to lower-quality images for the 3D look")
    else:
        found = [None if specs[i] else (from_kaggle(i) or (look(i, sc) if finder else None)) for i, sc in enumerate(scenes)]
    image_idx = [i for i, sp in enumerate(specs) if not sp]
    if finder and image_idx and not any(found):
        found[image_idx[0]] = finder.find(res.articles or [res.title])
    visuals = []          # Visual for image scenes, None for animated ones
    items = []            # what render_segments draws: framed image path or animation spec
    for i, sc in enumerate(scenes):
        if specs[i]:
            visuals.append(None)
            items.append(specs[i])
            continue
        v = found[i]
        if v is None:
            prev = visuals[-1] if visuals else None
            near = sorted((j for j, x in enumerate(found) if x), key=lambda j: (abs(j - i), j))
            near = [j for j in near if found[j] is not prev] or near
            v = found[near[0]] if near else None
        if v is None:
            visuals.append(None)
            items.append({"type": "title", "text": res.title, "subtitle": ""})
            continue
        visuals.append(v)
        if v.clip:
            items.append(v.clip)
            continue
        dst = work / f"frame_{i:03d}.jpg"
        frame_image(v.path, dst, size)
        if real and sc.label:
            callout(dst, sc.label, i)
        items.append(dst)
    if host:   # the series tag, and the narrator himself unless he is a voice only
        items = [dict(it, _host=host) if isinstance(it, dict) else it for it in items]
    if fmt.get("style"):   # e.g. "bright": vivid colours, jump cuts
        items = [dict(it, _style=fmt["style"]) if isinstance(it, dict) else it for it in items]
    for i, it in enumerate(items):   # lip-sync: the narrator's mouth follows his voice
        if isinstance(it, dict):
            env = None if it["type"] == "3d" else voice_envelope(voiced[i][0], fmt["fps"])
            if env:
                items[i] = dict(it, _env=env, _fps=fmt["fps"])
    t_vis = time.time()

    # 3. Captions, narration bed, music.
    starts, t = [], 0.0
    for d in scene_durs:
        starts.append(t)
        t += d
    cues = captions.timeline([(s, d, sc.narration) for s, (_, d), sc in zip(starts, voiced, scenes)], fmt["caption_words"])
    srt = workdir / f"{kind}.srt"
    captions.write_srt(cues, srt)
    ass = None
    if fmt["burn_captions"]:
        ass = work / "captions.ass"
        captions.write_ass(cues, ass, size, vertical=size[1] > size[0], style=fmt.get("style", ""))
    narration = work / "narration.wav"
    audio.build_narration([p for p, _ in voiced], scene_durs, narration, tail)
    if cfg["audio"].get("sfx", False):   # a boom on the hook, a whoosh on every cut, a pop on numbers and tags
        events = [(0.0, "boom")] + [(max(0.0, st - 0.25), "whoosh") for st in starts[1:]]
        for st, sp in zip(starts, specs):
            if sp and (sp.get("type") == "big_number" or sp.get("sign") or sp.get("item")):
                events.append((st + 0.35, "pop"))
        audio.add_sfx(narration, events, cfg["audio"].get("sfx_volume", 0.3))
    music = audio.pick_music(cfg, sum(scene_durs) + tail, work, res.title + kind)

    # 4. Render.
    xf = fmt.get("crossfade", cfg["visuals"]["crossfade"])
    seg_lengths = [d + xf for d in scene_durs[:-1]] + [scene_durs[-1] + tail]
    look_used = fmt.get("style", "")
    try:
        segments = render.render_segments(items, seg_lengths, size, fmt["fps"], work)
    except body3d.Unavailable as e:   # never miss a day: the same script as the daylight cartoon
        log.error("3D did not work (%s); drawing this video in the daylight cartoon style instead", e)
        look_used = "daylight"
        items = [dict(anim.flat(it), _style="daylight") if isinstance(it, dict) and it["type"] == "3d" else it for it in items]
        segments = render.render_segments(items, seg_lengths, size, fmt["fps"], work)
    t_seg = time.time()
    video = workdir / f"{kind}.mp4"
    render.assemble(segments, scene_durs, narration, music, ass, video, cfg, fmt, tail)
    t_end = time.time()

    # 5. Thumbnail and metadata.
    thumb = workdir / f"{kind}_thumbnail.jpg"
    real = [v for v in visuals if v and v.license != "generated"]
    if real:
        bg = real[0].path
    else:   # no photo: use a frame of the most visual animation
        pick = next((sp for t in ("3d", "closeup", "story", "person", "scene", "dock", "body", "particles", "flow", "chart")
                     for sp in specs if sp and sp["type"] == t), None)
        bg = work / "thumb_bg.png"
        if host and not host["hidden"]:   # series look: the narrator, big and surprised, on every thumbnail
            pick = anim.validate({"type": "host", "action": "shocked", "expression": "shocked"})
        if pick:
            drawn = False
            if pick["type"] == "3d" and look_used == "3d":
                try:
                    choices = []
                    for i, sp in enumerate([sp for sp in specs if sp and sp["type"] == "3d"][:4]):   # keep the strongest picture
                        shot, trial = work / f"thumb_{i}.png", work / f"thumb_{i}.jpg"
                        body3d.thumbnail(sp, str(shot))
                        thumbnail.make(shot, script.thumbnail_text or res.title, trial, clean=True)
                        choices.append((optimizer.thumbnail_score(trial, script.thumbnail_text)[0], -i, shot))
                    bg = max(choices)[2]
                    drawn = True
                except Exception as e:  # noqa: BLE001 - the video is finished; a drawn thumbnail will do
                    log.warning("3D thumbnail failed (%s)", e)
            if not drawn:
                pick = anim.flat(pick)
                anim.still(dict(pick, _host=host, _style=look_used) if host else pick, (1280, 720), 5.0, str(bg), seconds=6)
        else:
            bg = title_card("", work / "thumb_bg.jpg", (1280, 720), res.title).path
    thumbnail.make(bg, script.thumbnail_text or res.title, thumb, clean=look_used == "3d")
    credits = sorted({v.credit() for v in visuals if v and v.credit()})
    if look_used == "3d":
        credits.append(body3d.CREDIT)
    desc = script.description.strip() + "\n\n"
    if kind == "long":
        chap = scripting.chapters(scenes, starts)
        if chap:
            desc += "Chapters:\n" + chap + "\n\n"
    desc += "Sources:\n" + "\n".join(f"• {s}" for s in res.sources) + "\n\n"
    if credits:
        desc += "Images and models (free licences, used with thanks):\n" + "\n".join(f"• {c}" for c in credits) + "\n\n"
    ch = cfg["channel"]
    if ch.get("disclaimer"):
        desc += ch["disclaimer"] + "\n"
    desc += f"Narration: synthetic voice. Music: generated. {ch['call_to_action']}\n"
    tags_line = ch.get("hashtags", "")
    if kind == "short":
        tags_line = ("#Shorts " + tags_line).strip()
    if tags_line:
        desc += "\n" + tags_line
    length = duration(video)
    meta = {"kind": kind, "title": script.title, "description": desc, "tags": script.tags,
            "captions": script.captions, "look": look_used, "thumbnail_text": script.thumbnail_text,
            "video": str(video), "thumbnail": str(thumb), "srt": str(srt), "seconds": round(length, 1),
            "words": script.words, "scenes": len(scenes), "tts_engine": engine_used,
            "real_images": sum(1 for v in visuals if v and v.license != "generated"),
            "animated_scenes": sum(1 for it in items if isinstance(it, dict)),
            "factcheck_issues": len(script.factcheck.get("issues", [])),
            "factchecked": script.factcheck.get("checked", False),
            "timings_s": {"voice": round(t_voice - t0), "visuals": round(t_vis - t_voice),
                          "segments": round(t_seg - t_vis), "final_encode": round(t_end - t_seg), "total": round(t_end - t0)}}
    write_json(workdir / f"{kind}_script.json", script.to_dict())
    write_json(workdir / f"{kind}_meta.json", meta)
    if length > fmt["max_seconds"] + 0.5:
        raise RuntimeError(f"{kind} video is {length:.1f}s, over the {fmt['max_seconds']}s cap")
    log.info("%s video done: %.1fs, %d scenes (%d animated, %d photos), rendered in %ss", kind, length, len(scenes),
             meta["animated_scenes"], meta["real_images"], meta["timings_s"]["total"])
    shutil.rmtree(work, ignore_errors=True)
    return meta


def _quality_line(meta: dict) -> str:
    q = meta.get("quality")
    if not q:
        return "not run"
    word = {"pass": "passed", "hold": "needs your eyes (private YouTube upload only)", "block": "FAILED, not posted"}[q["verdict"]]
    return word + (": " + "; ".join(q["problems"]) if q["problems"] else "")


def write_report(workdir: Path, res: research.Research, metas: list[dict], scripts: list[scripting.Script],
                 report: crew.Report | None = None) -> None:
    lines = [f"# Review: {res.title}", "", f"Source: {res.url}", ""]
    for m, s in zip(metas, scripts):
        lines += [f"## {m['kind'].title()}: {m['title']}",
                  f"- Length: {m['seconds']}s · {m['scenes']} scenes · {m['words']} words · voice: {m['tts_engine']}",
                  f"- Visuals: {m.get('animated_scenes', 0)} animated scenes, {m['real_images']} real images ({m['scenes']} scenes)",
                  f"- Fact-check: {'ran' if m['factchecked'] else 'NOT RUN (offline or --script)'}, {m['factcheck_issues']} claim(s) corrected",
                  f"- YouTube: {('https://youtu.be/' + m['youtube_id']) if m.get('youtube_id') else 'not uploaded'}",
                  f"- Instagram: {m.get('instagram_url') or m.get('instagram_id') or m.get('instagram_post') or 'not posted'}",
                  f"- TikTok: {'sent through Postiz' if m.get('tiktok_post') else 'not posted'}",
                  f"- Quality check: {_quality_line(m)}", ""]
        for issue in s.factcheck.get("issues", []):
            lines.append(f"  - Scene {issue.get('scene')}: \"{issue.get('claim')}\": {issue.get('problem')}")
        lines += ["", "### Script", ""] + [f"{i + 1}. {sc.narration}" for i, sc in enumerate(s.scenes)] + [""]
    if report and report.rows:
        lines += [report.markdown()]
    (workdir / "REVIEW.md").write_text("\n".join(lines), encoding="utf-8")


FOOTAGE_HINT = ("REAL VIDEO FOOTAGE that exists on Wikimedia Commons: things that were actually filmed, such as "
                "microscopy (e.g. \"neutrophil chasing bacteria\", \"cell division mitosis\"), medical imaging "
                "(\"echocardiogram\", \"MRI brain scan\", \"endoscopy stomach\"), NASA footage (\"astronaut ISS\"), "
                "slow motion (\"sneeze slow motion\"), people and nature. 2-4 plain words, no abstract ideas")


def real_config(cfg: dict) -> dict:
    """Photoreal 3D-render explainer Shorts: an AI image per scene, callout labels, top captions, fast cuts."""
    import copy
    cfg = copy.deepcopy(cfg)
    cfg["visuals"]["animation_share"] = 0.0
    cfg["upload"]["synthetic_media"] = True   # realistic AI imagery: YouTube's altered-content label
    if cfg.get("host"):
        cfg["host"] = {**cfg["host"], "on_screen": False}
    cfg["formats"]["short"] = {**cfg["formats"]["short"], "style": "real", "crossfade": 0.12,
                               "burn_captions": True, "caption_words": 3}
    cfg["formats"]["long"] = {**cfg["formats"]["long"], "style": "real", "crossfade": 0.25}
    return cfg


def footage_config(cfg: dict) -> dict:
    """Real-footage Shorts: no cartoon, no on-screen host (his voice still narrates), clips searched per scene."""
    import copy
    cfg = copy.deepcopy(cfg)
    cfg["visuals"]["animation_share"] = 0.0
    cfg["visuals"]["time_budget_s"] = max(cfg["visuals"].get("time_budget_s", 600), 900)
    cfg["channel"]["visual_hint"] = FOOTAGE_HINT
    if cfg.get("host"):
        cfg["host"] = {**cfg["host"], "on_screen": False}
    for kind in ("short", "long"):
        cfg["formats"][kind] = {**cfg["formats"][kind], "style": "footage", "crossfade": 0.18}
    return cfg


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="autodoc", description="Make (and optionally upload) documentary videos.")
    ap.add_argument("--format", choices=["auto", "long", "short", "both"], default="auto")
    ap.add_argument("--topic", help="force a topic (any Wikipedia article name)")
    ap.add_argument("--offline", action="store_true", help="no network for LLM/research/images (pipeline test)")
    ap.add_argument("--no-upload", action="store_true")
    ap.add_argument("--script", action="append", metavar="JSON",
                    help="render from an existing/edited script file (e.g. out/.../long_script.json); "
                         "skips writing and fact-checking. Use with --topic. Repeatable.")
    ap.add_argument("--day", type=int, help="make this day of the series (default: the next one)")
    ap.add_argument("--no-series", action="store_true", help="make a normal video, not the next series episode")
    ap.add_argument("--upload-only", metavar="DIR",
                    help="upload videos that were already made (an out/<date-topic> folder) and stop")
    ap.add_argument("--style", choices=["default", "footage", "real"], default="default",
                    help="footage = real free-licensed video clips; real = photoreal AI 3D-render images with labels")
    ap.add_argument("--tts", choices=["chatterbox", "kokoro", "edge", "piper", "espeak"], help="override tts.engine")
    ap.add_argument("--out", default=str(ROOT / "out"))
    ap.add_argument("--config", default=None)
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if a.verbose else logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        datefmt="%H:%M:%S")

    cfg = load_config(a.config)
    if a.upload_only:
        return upload_folder(Path(a.upload_only), cfg)
    if a.style == "footage":
        cfg = footage_config(cfg)
    elif a.style == "real":
        cfg = real_config(cfg)
    if a.offline:
        cfg = _OfflineCfg(cfg)
    fmt = a.format
    if fmt == "auto":
        fmt = "both" if _schedule_day() in cfg["schedule"]["long_days"] else "short"
    kinds = ["long", "short"] if fmt == "both" else [fmt]
    given = {}
    for path in a.script or []:
        given_script = scripting.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
        given[given_script.kind] = given_script
    if given:
        kinds = [k for k in ("long", "short") if k in given]
        if not a.topic and not a.offline:
            ap.error("--script needs --topic (the Wikipedia article, for sources)")

    llm = LLM(cfg, offline=a.offline or bool(given))
    state = topics.load_state()
    if not a.offline and stats.refresh(state):   # learn from how earlier videos did
        topics.save_state(state)
        rep = stats.report(state)
        if rep and os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
                f.write(rep + "\n")
    if a.no_series and not (a.offline or given or a.topic) and crew.enabled(cfg):
        _weekly_review(cfg, state)
    if not a.offline:
        cfg["_lessons"] = state.get("lessons")   # read by the idea strategist and the head writer
    episode = None   # (day, topic line, next title) when this run makes a series episode
    if a.day:
        episode = (a.day, *topics.series_episode(cfg, a.day))
    elif not (a.topic or a.offline or a.no_series):
        episode = topics.series_next(cfg, state)
    if a.offline:
        res = research.offline_fixture()
    elif episode and not a.topic:
        res = research.fetch(episode[1], cfg["llm"]["max_source_chars"])
    elif a.topic:
        topic = a.topic if given else topics.plan(llm, a.topic)
        res = research.fetch(topic, cfg["llm"]["max_source_chars"])
    else:
        res = _trend_topic(cfg, state) or topics.pick(llm, cfg, state)
    if episode:
        res.day, res.next_title = episode[0], episode[2]
        res.total = len(topics.series_topics(cfg))
        log.info("Series episode: day %d/%d", res.day, res.total)
        if a.format == "auto" and not given:
            sf = (cfg.get("series") or {}).get("format", "short")
            kinds = ["long", "short"] if sf == "both" else [sf]

    jobs = [(res, kinds)]
    if not episode and not a.topic and not a.offline and not given and "long" in kinds:
        try:   # long = ~5 min story film with its own topic (long_topics.txt, then AI ideas)
            story = topics.pick(llm, cfg, state, story=True)
            jobs = ([(res, [k for k in kinds if k != "long"])] if len(kinds) > 1 else []) + [(story, ["long"])]
        except Exception as e:  # noqa: BLE001 - fall back to a long video on the Short's topic
            log.warning("No story topic (%s); the long video uses the Short's topic", e)
    failed = False
    for res, kinds in jobs:
        failed = _make(a, cfg, llm, state, res, kinds, given) or failed
    if not a.offline:
        topics.save_state(state)
    log.info("Done. Review the REVIEW.md in each output folder.")
    return 1 if failed else 0



def _weekly_review(cfg: dict, state: dict) -> None:
    """Once a week the coaches study the numbers. A failure never stops the evening video."""
    from .crew import coaches
    if not coaches.due(cfg, state):
        return
    try:
        text = coaches.review(cfg, state, crew.HelperLLM(cfg), coach_llm=coaches.main_ai(cfg))
    except Exception as e:  # noqa: BLE001
        log.warning("The weekly review failed: %s", e)
        return
    topics.save_state(state)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(text + "\n")


def _schedule_day(now: dt.datetime | None = None) -> str:
    """The weekday ('wed') an automatic run belongs to. The evening run is due at 14:47 UTC but GitHub sometimes
    starts it after midnight, so the first hours of a UTC day still count as the evening before."""
    now = now or dt.datetime.now(dt.timezone.utc)
    return (now - dt.timedelta(hours=8)).strftime("%a").lower()


def _trend_topic(cfg: dict, state: dict) -> research.Research | None:
    """Ask the scouts and analysts for a topic of the moment. None = use the calendar (topics.txt)."""
    if not crew.enabled(cfg) or not (cfg["crew"].get("trends") or {}).get("enabled", True):
        return None
    if analysts.trend_quota_left(cfg, state) <= 0:
        log.info("Enough trend videos this week; using the calendar topic")
        return None
    try:
        res, text = analysts.trending_topic(cfg, state, crew.Report())
    except Exception as e:  # noqa: BLE001 - the calendar always works
        log.warning("Topic search failed (%s); using the calendar topic", e)
        return None
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(text + "\n")
    return res


def _make(a, cfg, llm, state, res, kinds, given) -> bool:
    """Write, render and upload the given kinds of video for one topic. Returns True if anything failed."""
    workdir = Path(a.out) / f"{dt.date.today().isoformat()}-{slugify(res.title)}"
    workdir.mkdir(parents=True, exist_ok=True)
    log.info("Topic: %s → %s", res.title, workdir)

    hold = bool((cfg.get("approval") or {}).get("required", True))   # owner, 30 Dec 2026: nothing goes out without a yes
    posting = not a.no_upload and not a.offline and not hold
    if not (posting and upload.configured()):
        log.info("Upload disabled (no YT_* secrets, --no-upload, or --offline); files stay in %s", workdir)
    team = crew.enabled(cfg)
    report = crew.Report()
    helper = crew.HelperLLM(cfg, offline=llm.offline) if team else None
    metas, scripts, failed = [], [], False
    for kind in kinds:
        by_hand = kind in given
        if by_hand:
            s = given[kind]
        else:
            s = scripting.write(llm, cfg, res, kind, teaser=(kind == "short" and "long" in kinds))
            if team and not llm.offline:
                writers.before_factcheck(helper, s, res, report, scripting.joke_words(cfg, kind), llm)
            s = scripting.fact_check(llm, s, res)
            if team and not llm.offline:
                writers.after_factcheck(helper, s, res, report)
        meta = produce(cfg, s, res, workdir, a.tts)
        if team:
            _editing_rows(report, meta)
            optimizer.add_scores(report, meta)
            meta["quality"] = inspectors.inspect(helper, meta, s, res, cfg, cfg["formats"][kind], report, by_hand)
            if meta["quality"]["verdict"] == "block":
                log.error("Quality check failed: %s", "; ".join(meta["quality"]["problems"]))
                failed = True   # turns the run red, so the owner gets GitHub's email
        if posting:
            failed = publishers.publish(meta, cfg, workdir, report) or failed
        elif kind == "short":
            publishers.post_pack(meta, cfg, workdir)
        write_json(workdir / f"{kind}_meta.json", meta)
        if hold and not a.offline:
            log.info("Held for approval: %s, code %s", kind, approval.code(workdir, meta, cfg))
        metas.append(meta)
        scripts.append(s)
        if not a.offline:
            topics.record(state, res, kind, meta["title"], meta.get("youtube_id"), str(workdir.relative_to(ROOT)) if workdir.is_relative_to(ROOT) else str(workdir))
            state["videos"][-1].update({k: meta[k] for k in ("instagram_url", "instagram_post", "tiktok_post") if meta.get(k)})
            if meta.get("quality"):
                state["videos"][-1]["quality"] = meta["quality"]["verdict"]
    write_report(workdir, res, metas, scripts, report)
    shutil.rmtree(workdir / "images", ignore_errors=True)
    return failed


def _editing_rows(report: crew.Report, meta: dict) -> None:
    """Team 4 is the render code itself; say what each part did."""
    t = meta["timings_s"]
    for agent, note in (("Voice", f"{meta['tts_engine']}, {meta['words']} words"),
                        ("Scenes", f"{meta['animated_scenes']} animated ({meta.get('look') or 'default'} look), {meta['real_images']} real images"),
                        ("Captions", "timed to the voice"),
                        ("Sound", "music, effects and loudness mixed"),
                        ("Cut", f"{meta['seconds']}s, rendered in {t['total']}s")):
        report.add("Editors", agent, note)


def voice_envelope(wav_path, fps: int) -> list[float]:
    """Loudness of a mono 16-bit WAV per video frame, scaled 0..1 (for lip-sync)."""
    import array
    import wave
    try:
        with wave.open(str(wav_path), "rb") as wf:
            if wf.getsampwidth() != 2:
                return []
            rate, ch = wf.getframerate(), wf.getnchannels()
            data = array.array("h", wf.readframes(wf.getnframes()))
    except Exception:  # noqa: BLE001 - no lip-sync is fine
        return []
    if ch > 1:
        data = data[::ch]
    hop = max(1, int(rate / fps))
    rms = []
    for i in range(0, len(data), hop):
        chunk = data[i:i + hop]
        rms.append((sum(x * x for x in chunk[::4]) / max(1, len(chunk[::4]))) ** 0.5)
    if not rms:
        return []
    ref = sorted(rms)[int(len(rms) * 0.95)] or 1.0
    out, prev = [], 0.0
    for v in rms:
        v = min(1.0, max(0.0, (v / ref - 0.12) / 0.75))
        prev = v if v > prev else prev * 0.55 + v * 0.45   # open fast, close a bit slower
        out.append(round(prev, 3))
    return out


def host_info(cfg: dict, res) -> dict | None:
    h = cfg.get("host") or {}
    if not h.get("enabled"):
        return None
    hidden = h.get("on_screen") is False
    return {"name": "" if hidden else h.get("name", ""), "hidden": hidden, "day": getattr(res, "day", 0), "total": getattr(res, "total", 0)}


def _post_instagram(meta: dict, cfg: dict) -> bool:
    """Post a Short as a Reel; returns True if it failed."""
    try:
        r = instagram.post_reel(Path(meta["video"]), meta, cfg)
        meta["instagram_id"], meta["instagram_url"] = r["id"], r["permalink"]
        return False
    except Exception as e:  # noqa: BLE001
        log.error("Instagram post failed: %s", e)
        return True


def upload_folder(folder: Path, cfg: dict) -> int:
    """Upload every <kind>_meta.json video in an output folder that has no YouTube id (or Instagram post) yet."""
    if instagram.configured() and (cfg.get("instagram") or {}).get("enabled", True):
        for mp in sorted(folder.glob("short_meta.json")):
            meta = json.loads(mp.read_text(encoding="utf-8"))
            if not meta.get("instagram_id"):
                meta["video"] = str(folder / Path(meta["video"]).name)
                if not _post_instagram(meta, cfg):
                    write_json(mp, meta)
    if not upload.configured():
        log.error("YouTube is not connected: set YT_CLIENT_ID, YT_CLIENT_SECRET and YT_REFRESH_TOKEN")
        return 2
    metas = sorted(folder.glob("*_meta.json"))
    if not metas:
        log.error("No *_meta.json in %s", folder)
        return 2
    state, failed = topics.load_state(), False
    for mp in metas:
        meta = json.loads(mp.read_text(encoding="utf-8"))
        if meta.get("youtube_id"):
            log.info("%s already uploaded: %s", meta["kind"], meta["youtube_id"])
            continue
        kind = meta["kind"]
        files = {k: folder / Path(meta[k]).name for k in ("video", "thumbnail", "srt")}
        try:
            vid = upload.upload(files["video"], meta, cfg, files["thumbnail"] if files["thumbnail"].exists() else None,
                                files["srt"] if kind == "long" and files["srt"].exists() else None)
        except Exception as e:  # noqa: BLE001
            log.error("Upload of %s failed: %s", kind, e)
            failed = True
            continue
        meta["youtube_id"] = vid
        write_json(mp, meta)
        for v in reversed(state["videos"]):
            if v.get("kind") == kind and v.get("title") == meta["title"]:
                v["youtube_id"] = vid
                break
        log.info("Uploaded %s: https://youtu.be/%s", kind, vid)
    topics.save_state(state)
    return 1 if failed else 0


class _OfflineCfg(dict):
    """Config wrapper that marks a run as offline (no image search)."""
    _offline = True


if __name__ == "__main__":
    sys.exit(main())
