"""Narration track assembly and a generated, copyright-free ambient music bed."""
from __future__ import annotations

import hashlib
import random
import wave
from pathlib import Path

import numpy as np

from .util import ROOT, run

RATE = 44100


def build_narration(scene_wavs: list[Path], scene_durs: list[float], out: Path, tail: float) -> None:
    """Concatenate scene clips, padding each with silence to its exact scene length."""
    with wave.open(str(out), "wb") as dst:
        dst.setnchannels(1)
        dst.setsampwidth(2)
        dst.setframerate(RATE)
        written = 0
        target = 0
        for wav, dur in zip(scene_wavs, scene_durs):
            with wave.open(str(wav), "rb") as src:
                assert src.getframerate() == RATE and src.getnchannels() == 1
                frames = src.readframes(src.getnframes())
            target += int(round(dur * RATE))
            n = min(len(frames) // 2, target - written)
            dst.writeframes(frames[: n * 2])
            written += n
            dst.writeframes(b"\x00\x00" * (target - written))
            written = target
        dst.writeframes(b"\x00\x00" * int(tail * RATE))


# ── sound effects (synthesised, copyright-free) ─────────────────
def _whoosh(rng) -> np.ndarray:
    n = int(0.42 * RATE)
    noise = rng.standard_normal(n)
    out = np.empty(n)
    y = 0.0
    t = np.linspace(0, 1, n)
    cut = 0.03 + 0.35 * np.sin(np.pi * t) ** 2          # brighter in the middle: a sweep past the ear
    for i in range(n):
        y += cut[i] * (noise[i] - y)
        out[i] = y
    return out * np.sin(np.pi * t) ** 2 * 0.9


def _pop() -> np.ndarray:
    n = int(0.12 * RATE)
    t = np.arange(n) / RATE
    f = 950 * np.exp(-t * 18) + 280
    return np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.exp(-t * 32) * 0.9


def _boom() -> np.ndarray:
    n = int(0.9 * RATE)
    t = np.arange(n) / RATE
    f = 70 * np.exp(-t * 3) + 38
    return np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.exp(-t * 4.5) * 1.0


def add_sfx(narration: Path, events: list[tuple[float, str]], volume: float = 0.3, seed: int = 1) -> None:
    """Mix sound effects into the narration track: (time_s, "whoosh" | "pop" | "boom")."""
    with wave.open(str(narration), "rb") as f:
        rate, data = f.getframerate(), np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float64)
    rng = np.random.default_rng(seed)
    sounds = {"pop": _pop(), "boom": _boom()}
    for at, kind in events:
        snd = _whoosh(rng) if kind == "whoosh" else sounds.get(kind)
        if snd is None:
            continue
        i = max(0, int(at * rate))
        j = min(len(data), i + len(snd))
        if j > i:
            data[i:j] += snd[: j - i] * 32767 * volume
    with wave.open(str(narration), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(np.clip(data, -32767, 32767).astype(np.int16).tobytes())


# Minor-key progressions (semitones from the root). They read as "documentary" without being dramatic.
PROGRESSIONS = [[0, 8, 3, 10], [0, 5, 8, 7], [0, 8, 5, 7], [0, 3, 8, 10]]


def generate_music(seconds: float, out: Path, seed: str) -> None:
    rng = random.Random(int(hashlib.md5(seed.encode()).hexdigest()[:8], 16))
    root = 110.0 * 2 ** (rng.choice([-5, -3, -2, 0, 2]) / 12)   # around A2
    prog = rng.choice(PROGRESSIONS)
    chord_len = rng.choice([8.0, 10.0, 12.0])
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    out_sig = np.zeros(n)
    fade = 2.5
    for i in range(int(seconds // chord_len) + 2):
        start = i * chord_len - fade
        a, b = max(0, int(start * RATE)), min(n, int((start + chord_len + 2 * fade) * RATE))
        if a >= b:
            continue
        tt = t[a:b]
        local = tt - start
        env = np.clip(local / fade, 0, 1) * np.clip((chord_len + 2 * fade - local) / fade, 0, 1)
        env = env * env * (3 - 2 * env)  # smoothstep
        semis = prog[i % len(prog)]
        f0 = root * 2 ** (semis / 12)
        minor_third = 3 if semis in (0, 5, 7) else 4
        voices = [(f0 / 2, 0.30), (f0, 0.22), (f0 * 2 ** (minor_third / 12), 0.14), (f0 * 1.5, 0.14), (f0 * 2, 0.06)]
        sig = np.zeros_like(tt)
        for f, amp in voices:
            for det in (-0.0025, 0.0025):  # slight detune = warmer, chorus-like
                sig += amp * np.sin(2 * np.pi * f * (1 + det) * tt + rng.random() * 6.28)
        out_sig[a:b] += sig * env
    swell = 0.75 + 0.25 * np.sin(2 * np.pi * t / 23.0)
    out_sig *= swell
    out_sig /= max(1e-9, np.abs(out_sig).max())
    pcm = (out_sig * 0.8 * 32767).astype(np.int16)
    raw = out.with_suffix(".raw.wav")
    with wave.open(str(raw), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.tobytes())
    # Soften: low-pass plus a little echo for space.
    run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-af",
         "lowpass=f=900,aecho=0.8:0.6:180|360:0.25|0.15,afade=t=in:d=3", "-ar", str(RATE), "-ac", "1", str(out)])
    raw.unlink(missing_ok=True)


def pick_music(cfg: dict, seconds: float, workdir: Path, seed: str) -> Path | None:
    mode = cfg["audio"]["music"]
    if mode == "none":
        return None
    if mode == "folder":
        tracks = sorted(p for p in (ROOT / "assets" / "music").iterdir() if p.suffix.lower() in (".mp3", ".wav", ".ogg", ".m4a"))
        if tracks:
            return random.Random(seed).choice(tracks)
    out = workdir / "music.wav"
    generate_music(seconds + 2, out, seed)
    return out
