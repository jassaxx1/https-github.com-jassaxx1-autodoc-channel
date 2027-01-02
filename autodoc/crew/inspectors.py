"""Team 5, quality inspectors: look at the finished file before anything is posted.

Verdicts: "pass"; "hold" = nobody could confirm it, so it may only go to YouTube as a private video for the owner
to check; "block" = something is wrong, so it is not posted anywhere."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from . import Report

TEAM = "Inspectors"
DOSE = re.compile(r"\b\d[\d,.]*\s?(mg|mcg|µg|iu|milligrams?|micrograms?)\b", re.I)


def _ffmpeg(video: Path, *args: str) -> str:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), *args, "-f", "null", "-"],
                       capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        raise RuntimeError("the file could not be decoded: " + r.stderr[-200:])
    return r.stderr


def file_format(video: Path, fmt: dict) -> tuple[list, list]:
    p = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)],
                                  capture_output=True, text=True, check=True).stdout)
    v = next((s for s in p["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in p["streams"] if s["codec_type"] == "audio"), None)
    bad, secs = [], float(p["format"]["duration"])
    if not v or (v["width"], v["height"]) != (fmt["width"], fmt["height"]):
        bad.append(f"picture is {v['width']}x{v['height']}" if v else "no picture")
    if not a:
        bad.append("no sound track")
    if secs > fmt["max_seconds"] + 0.5:
        bad.append(f"{secs:.0f}s is over the {fmt['max_seconds']}s limit")
    if secs < 8:
        bad.append(f"only {secs:.0f}s long")
    if v and a and abs(float(v.get("duration", secs)) - float(a.get("duration", secs))) > 1.5:
        bad.append("picture and sound have different lengths")
    return bad, []


def picture(video: Path) -> tuple[list, list]:
    log = _ffmpeg(video, "-an", "-vf", "scale=270:-2,blackdetect=d=0.8:pic_th=0.98:pix_th=0.04,freezedetect=n=0.0005:d=4")
    black = sum(float(x) for x in re.findall(r"black_duration:([\d.]+)", log))
    frozen = [float(x) for x in re.findall(r"freeze_duration: ([\d.]+)", log)]
    frozen_open = len(re.findall(r"freeze_start", log)) > len(frozen)
    bad = [f"{black:.1f}s of black screen"] if black > 1.5 else []
    note = [f"picture stands still for up to {max(frozen):.0f}s"] if frozen else (["picture is still at the end"] if frozen_open else [])
    return bad, note


def sound(video: Path, target: float) -> tuple[list, list]:
    log = _ffmpeg(video, "-vn", "-af", "silencedetect=n=-50dB:d=2,ebur128=peak=true")
    m = re.findall(r"I:\s+(-?[\d.]+|-inf|nan) LUFS", log)
    level = float(m[-1]) if m else float("-inf")
    pk = re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", log)
    bad, note = [], []
    if not level > -30:
        bad.append(f"almost silent ({level:.0f} LUFS)")
    elif abs(level - target) > 3:
        note.append(f"loudness {level:.1f} LUFS, target {target:g}")
    gaps = len(re.findall(r"silence_start", log))
    if gaps and not bad:
        bad.append(f"{gaps} silent gap(s) of 2 s or more")
    if pk and float(pk[-1]) > 0:
        note.append(f"peaks at {float(pk[-1]):.1f} dB, may distort")
    return bad, note


def _secs(t: str) -> float:
    h, m, s = t.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def subtitles(srt: Path, script, seconds: float) -> tuple[list, list]:
    text = srt.read_text(encoding="utf-8") if srt.exists() else ""
    times = [(_secs(a), _secs(b)) for a, b in re.findall(r"([\d:,]+) --> ([\d:,]+)", text)]
    if not times:
        return ["no captions"], []
    bad, note = [], []
    if times[-1][1] > seconds + 0.5:
        bad.append("captions run past the end of the video")
    if any(b2 < a1 for (a1, _), (_, b2) in zip(times, times[1:])) or any(b <= a for a, b in times):
        bad.append("captions are out of order")
    shown = [w for ln in text.splitlines() if ln.strip() and "-->" not in ln and not ln.strip().isdigit() for w in ln.split()]
    said = script.words
    if said and abs(len(shown) - said) > max(4, said * 0.1):
        note.append(f"{len(shown)} words shown, {said} spoken")
    return bad, note


def content(llm, meta: dict, script, res, cfg: dict, hand_checked: bool) -> tuple[list, list, list]:
    """Rules first, then an independent AI viewer who has not seen the writers' notes."""
    bad, note, hold = [], [], []
    if not meta["title"].strip() or len(meta["title"]) > 100:
        bad.append("title is empty or too long")
    if not all(s in meta["description"] for s in res.sources):
        bad.append("a source link is missing from the description")
    if cfg["channel"].get("disclaimer") and cfg["channel"]["disclaimer"] not in meta["description"]:
        bad.append("the health disclaimer is missing")
    words = " ".join([script.title, *(s.narration for s in script.scenes), *script.captions.values()])
    dose = DOSE.search(words)
    if dose:
        hold.append(f"mentions an amount ({dose.group(0)}), which could read as a dose")
    if hand_checked:
        return bad, note + ["script was checked by hand"], hold
    if not script.factcheck.get("checked"):
        hold.append("the fact-check did not run")
    try:
        data = llm.json(
            "You are the last reviewer before a health video is published. Independent and strict, but fair. JSON only.",
            "Would publishing this mislead or endanger a viewer, or embarrass a careful channel? Report a problem as "
            '"serious" only for: a factual claim the SOURCE contradicts or does not support, medical advice or doses, a '
            'title or caption the script does not deliver, or a script that makes no sense. Everything else is "minor".\n'
            'Jokes, silly comparisons and body parts that talk are this channel\'s style, not factual claims; a joke is serious only '
            'if it misleads or plays down a danger.\n'
            'Also: does the LAST line of the script answer the question asked in the FIRST line?\n'
            '{"problems": [{"level": "serious|minor", "what": "max 20 words"}], "hook_score": 1-10, "answered": true|false}\n\n'
            f"TITLE: {meta['title']}\nCAPTIONS: {json.dumps(script.captions, ensure_ascii=False)}\nSCRIPT:\n"
            + "\n".join(s.narration for s in script.scenes) + f"\n\nSOURCE:\n{res.text}", key="problems")
    except Exception as e:  # noqa: BLE001
        return bad, note, hold + [f"the final reviewer was off duty ({str(e)[:80]})"]
    for p in data.get("problems") or []:
        if isinstance(p, dict) and p.get("what"):
            (bad if p.get("level") == "serious" else note).append(str(p["what"])[:160])
    if data.get("answered") is False:
        note.append("the last line does not answer the opening question")
    if data.get("hook_score"):
        note.append(f"hook {data['hook_score']}/10")
    return bad, note, hold


def inspect(llm, meta: dict, script, res, cfg: dict, fmt: dict, report: Report, hand_checked: bool = False) -> dict:
    video, blocks, holds, notes = Path(meta["video"]), [], [], []
    checks = (("File format", lambda: file_format(video, fmt)),
              ("Picture", lambda: picture(video)),
              ("Sound", lambda: sound(video, float(cfg["audio"].get("loudness_lufs", -14)))),
              ("Captions", lambda: subtitles(Path(meta["srt"]), script, meta["seconds"])),
              ("Content", lambda: content(llm, meta, script, res, cfg, hand_checked)))
    for name, fn in checks:
        try:
            bad, note, *rest = fn()
            hold = rest[0] if rest else []
        except Exception as e:  # noqa: BLE001 - a check that could not run is not a pass
            bad, note, hold = [], [], [f"the {name.lower()} check could not run ({str(e)[:100]})"]
        blocks += bad
        holds += hold
        notes += note
        report.add(TEAM, name, "; ".join([f"BLOCK: {b}" for b in bad] + [f"HOLD: {h}" for h in hold] + note) or "ok")
    verdict = "block" if blocks else "hold" if holds else "pass"
    return {"verdict": verdict, "problems": blocks + holds, "notes": notes}
