"""Video rendering: smooth sub-pixel Ken Burns moves (Pillow), crossfades, captions and the final mix (FFmpeg)."""
from __future__ import annotations

import os
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

from .util import ROOT, run

MOTIONS = ["zoom_in", "pan_right", "zoom_out", "pan_left", "zoom_in_up", "pan_down"]


def _motion_params(motion: str, p: float, sw: int, sh: int, w: int, h: int):
    """Return (zoom, cx, cy) at progress p (0..1) in source pixels."""
    z0, z1 = 1.0, 1.12
    if motion == "zoom_in":
        z, fx, fy = z0 + (z1 - z0) * p, 0.5, 0.5
    elif motion == "zoom_out":
        z, fx, fy = z1 - (z1 - z0) * p, 0.5, 0.5
    elif motion == "zoom_in_up":
        z, fx, fy = z0 + (z1 - z0) * p, 0.5, 0.55 - 0.1 * p
    elif motion == "pan_right":
        z, fx, fy = 1.08, 0.15 + 0.7 * p, 0.5
    elif motion == "pan_left":
        z, fx, fy = 1.08, 0.85 - 0.7 * p, 0.5
    else:  # pan_down
        z, fx, fy = 1.08, 0.5, 0.2 + 0.6 * p
    k = max(w / sw, h / sh) * z * 1.0001     # output px per source px
    half_w, half_h = w / (2 * k), h / (2 * k)
    cx = half_w + fx * (sw - 2 * half_w)
    cy = half_h + fy * (sh - 2 * half_h)
    return k, cx, cy


def render_segment(args) -> str:
    img_path, out, seconds, size, fps, motion = args
    w, h = size
    src = Image.open(img_path).convert("RGB")
    sw, sh = src.size
    frames = max(1, round(seconds * fps))
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps),
           "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
           "-threads", "2", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for i in range(frames):
            p = i / max(1, frames - 1)
            k, cx, cy = _motion_params(motion, p, sw, sh, w, h)
            inv = 1 / k
            # Affine maps output pixel -> source pixel; fractional offsets give smooth, jitter-free motion.
            frame = src.transform((w, h), Image.AFFINE, (inv, 0, cx - w / 2 * inv, 0, inv, cy - h / 2 * inv),
                                  resample=Image.BILINEAR)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
    except BrokenPipeError:
        pass
    if proc.wait() != 0:
        raise RuntimeError(f"segment encode failed: {proc.stderr.read().decode()[-2000:]}")
    return str(out)


def render_clip(clip: str, out: str, seconds: float, size, fps: int) -> str:
    """Real footage: short clips are slowed down (down to half speed) and then looped to fill the scene."""
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", clip],
                           capture_output=True, text=True)
    have = float(probe.stdout.strip() or 0) or seconds
    slow = min(2.0, max(1.0, seconds / have))
    w, h = size
    vf = (f"setpts={slow:.3f}*PTS,fps={fps},scale={w}:{h},"   # a slow push-in keeps still shots alive
          f"zoompan=z='min(1+0.0009*on,1.12)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={w}x{h}:fps={fps},"
          "format=yuv420p")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", clip, "-t", f"{seconds:.3f}", "-an",
                    "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-threads", "2", out],
                   check=True, capture_output=True)
    return out


def _render_any(args) -> str:
    item, out, seconds, size, fps, i = args
    if str(item).endswith(".mp4"):
        return render_clip(str(item), out, seconds, size, fps)
    if isinstance(item, dict):
        from . import anim
        return anim.render_segment((item, out, seconds, size, fps, i))
    return render_segment((str(item), out, seconds, size, fps, MOTIONS[i % len(MOTIONS)]))


def render_segments(items: list, lengths: list[float], size, fps, workdir: Path) -> list[Path]:
    """items: a framed image path (Ken Burns move) or an animation spec dict (2D motion graphics)."""
    jobs = [(item, str(workdir / f"seg_{i:03d}.mp4"), ln, size, fps, i)
            for i, (item, ln) in enumerate(zip(items, lengths))]
    models = [(item, job[1], ln, size, fps, i) for i, (item, ln, job) in enumerate(zip(items, lengths, jobs))
              if isinstance(item, dict) and item.get("type") == "3d"]
    if models:   # 3D scenes run in their own browser processes
        from . import body3d
        body3d.render(models)
        jobs = [j for j in jobs if not (isinstance(j[0], dict) and j[0].get("type") == "3d")]
    done = [workdir / f"seg_{i:03d}.mp4" for i in range(len(items))]
    if not jobs:
        return done
    workers = max(1, min(len(jobs), (os.cpu_count() or 2)))
    with ProcessPoolExecutor(max_workers=workers) as ex:
        list(ex.map(_render_any, jobs))
    return done


def _escape_filter_path(p: Path) -> str:
    return str(p).replace("\\", "/").replace(":", r"\:").replace("'", r"\'")


# Mixed scene transitions (all built into FFmpeg's xfade); plain fades between, so it never feels busy.
TRANSITIONS = ("fade", "smoothleft", "fade", "circleopen", "fade", "smoothup", "fade", "slideleft", "fade", "zoomin")
CLEAN = ("fade", "smoothleft", "zoomin", "smoothup")   # the 3D look: camera-like moves only


def assemble(segments: list[Path], scene_durs: list[float], narration: Path, music: Path | None,
             ass: Path | None, out: Path, cfg: dict, fmt: dict, tail: float) -> None:
    """One final encode: crossfade chain + optional burned captions + ducked music + loudness normalisation."""
    fps, xf = fmt["fps"], fmt.get("crossfade", cfg["visuals"]["crossfade"])
    total = sum(scene_durs) + tail
    inputs, filters = [], []
    for s in segments:
        inputs += ["-i", str(s)]
    for i in range(len(segments)):
        filters.append(f"[{i}:v]settb=AVTB,fps={fps},format=yuv420p[v{i}]")
    last = "v0"
    t = 0.0
    for i in range(1, len(segments)):
        t += scene_durs[i - 1]
        kinds = CLEAN if fmt.get("style") == "3d" else TRANSITIONS
        tr = kinds[i % len(kinds)] if cfg["visuals"].get("varied_transitions", True) else "fade"
        filters.append(f"[{last}][v{i}]xfade=transition={tr}:duration={xf}:offset={t:.3f}[x{i}]")
        last = f"x{i}"
    # Shorts start on the hook (no fade from black) and loop cleanly (no fade-out).
    vchain = (f"[{last}]fade=t=in:d=0.4,fade=t=out:st={total - 1.2:.3f}:d=1.2" if fmt.get("fades", True)
              else f"[{last}]null")
    if ass:
        fonts = ROOT / "assets" / "fonts"
        vchain += f",subtitles='{_escape_filter_path(ass)}'"
        if any(fonts.glob("*.ttf")):
            vchain += f":fontsdir='{_escape_filter_path(fonts)}'"
    filters.append(vchain + f",trim=duration={total:.3f}[vout]")

    n = len(segments)
    inputs += ["-i", str(narration)]
    if music:
        inputs += ["-stream_loop", "-1", "-i", str(music)]
        vol = cfg["audio"]["music_volume"]
        filters += [
            f"[{n}:a]aformat=channel_layouts=mono,asplit=2[nar][sc]",
            f"[{n + 1}:a]aformat=channel_layouts=mono,volume={vol},atrim=duration={total:.3f},"
            f"afade=t=out:st={max(0, total - 3):.3f}:d=3[mus]",
            "[mus][sc]sidechaincompress=threshold=0.03:ratio=4:attack=80:release=900[duck]",
            "[nar][duck]amix=inputs=2:duration=first:normalize=0[mix]",
        ]
        alabel = "mix"
    else:
        alabel = f"{n}:a"
    lufs = cfg["audio"]["loudness_lufs"]
    filters.append(f"[{alabel}]loudnorm=I={lufs}:TP=-1.5:LRA=11,aresample=48000[aout]")

    script = out.with_suffix(".filter.txt")
    script.write_text(";\n".join(filters), encoding="utf-8")
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex_script", str(script),
         "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
         "-pix_fmt", "yuv420p", "-r", str(fps), "-c:a", "aac", "-b:a", "192k", "-ac", "2",
         "-movflags", "+faststart", "-t", f"{total:.3f}", str(out)])
    script.unlink(missing_ok=True)
