"""Free text-to-speech: Edge neural voices (no key), Piper (offline), or espeak-ng."""
from __future__ import annotations

import asyncio
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import requests

from .util import CACHE, duration, log, run

PIPER_BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0"


def clean_for_speech(text: str) -> str:
    text = text.replace("—", ", ").replace("–", " to ").replace("&", " and ")
    text = re.sub(r"\s*\([^)]*\)", "", text)        # parentheticals read badly aloud
    text = re.sub(r"(\d),(\d{3})", r"\1\2", text)    # 2,150 -> 2150 (engines read it better)
    return re.sub(r"\s+", " ", text).strip()


def _to_wav(src: Path, dst: Path) -> None:
    run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-ar", "44100", "-ac", "1", str(dst)])


def _edge(text: str, out: Path, cfg: dict) -> None:
    import edge_tts

    mp3 = out.with_suffix(".mp3")
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    # The free Edge service sometimes drops a connection; retry before giving up on the voice.
    for attempt in range(4):
        try:
            comm = edge_tts.Communicate(text, cfg["edge_voice"], rate=cfg.get("edge_rate", "+0%"), proxy=proxy)
            asyncio.run(comm.save(str(mp3)))
            break
        except Exception as e:  # noqa: BLE001
            if attempt == 3:
                raise
            log.info("Edge TTS hiccup (%s); retrying in %ss", str(e)[:80], 3 * (attempt + 1) ** 2)
            time.sleep(3 * (attempt + 1) ** 2)
    _to_wav(mp3, out)
    mp3.unlink(missing_ok=True)


def piper_model(voice: str) -> Path:
    lang, name, quality = voice.split("-", 2)
    folder = CACHE / "piper"
    folder.mkdir(parents=True, exist_ok=True)
    model = folder / f"{voice}.onnx"
    for path in (model, Path(str(model) + ".json")):
        if not path.exists():
            url = f"{PIPER_BASE}/{lang.split('_')[0]}/{lang}/{name}/{quality}/{path.name}"
            log.info("Downloading Piper voice %s", path.name)
            with requests.get(url, stream=True, timeout=120) as r:
                r.raise_for_status()
                tmp = path.with_suffix(path.suffix + ".part")
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
                tmp.rename(path)
    return model


def _piper(text: str, out: Path, cfg: dict) -> None:
    raw = out.with_suffix(".raw.wav")
    subprocess.run([sys.executable, "-m", "piper", "-m", str(piper_model(cfg["piper_voice"])), "-f", str(raw),
                    "--length-scale", str(cfg.get("piper_length_scale", 1.0))],
                   input=text, text=True, check=True, capture_output=True)
    _to_wav(raw, out)
    raw.unlink(missing_ok=True)


def _espeak(text: str, out: Path, cfg: dict) -> None:
    exe = shutil.which("espeak-ng") or shutil.which("espeak")
    if not exe:
        raise RuntimeError("espeak-ng not installed")
    raw = out.with_suffix(".raw.wav")
    run([exe, "-s", "155", "-w", str(raw), text])
    _to_wav(raw, out)
    raw.unlink(missing_ok=True)


KOKORO_BASE = "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main"
_KOKORO = {}


def _download(url: str, path: Path) -> None:
    if path.exists():
        return
    log.info("Downloading %s", path.name)
    path.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, stream=True, timeout=300) as r:
        r.raise_for_status()
        tmp = path.with_suffix(path.suffix + ".part")
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
        tmp.rename(path)


def _kokoro(text: str, out: Path, cfg: dict) -> None:
    """Kokoro-82M (Apache-2.0), run locally with ONNX: natural, expressive and free."""
    import numpy as np
    import soundfile as sf
    from kokoro_onnx import Kokoro

    voice = cfg.get("kokoro_voice", "am_michael")
    folder = CACHE / "kokoro"
    model = folder / "model_quantized.onnx"
    _download(f"{KOKORO_BASE}/onnx/model_quantized.onnx", model)
    vbin = folder / f"{voice}.bin"
    _download(f"{KOKORO_BASE}/voices/{voice}.bin", vbin)
    key = (str(model), voice)
    if key not in _KOKORO:
        npz = folder / f"voices_{voice}.npz"
        if not npz.exists():
            np.savez(npz, **{voice: np.fromfile(vbin, dtype=np.float32).reshape(-1, 1, 256)})
        _KOKORO[key] = Kokoro(str(model), str(npz))
    samples, sr = _KOKORO[key].create(text, voice=voice, speed=float(cfg.get("kokoro_speed", 1.1)), lang="en-us")
    raw = out.with_suffix(".raw.wav")
    sf.write(str(raw), samples, sr)
    _to_wav(raw, out)
    raw.unlink(missing_ok=True)


ENGINES = {"edge": _edge, "piper": _piper, "espeak": _espeak, "kokoro": _kokoro}


class Narrator:
    def __init__(self, cfg: dict, engine: str | None = None):
        self.cfg = cfg["tts"]
        self.order = [engine or self.cfg["engine"]]
        fb = self.cfg.get("fallback")
        if fb and fb not in self.order:
            self.order.append(fb)
        self.used: str | None = None

    def say(self, text: str, out: Path) -> float:
        """Synthesize one scene to WAV and return its length in seconds."""
        text = clean_for_speech(text)
        for engine in list(self.order):
            try:
                ENGINES[engine](text, out, self.cfg)
                if self.used != engine:
                    log.info("TTS engine: %s", engine)
                self.used = engine
                # Once an engine fails, stop trying it for the rest of the video so the voice never switches mid-video.
                self.order = self.order[self.order.index(engine):]
                return duration(out)
            except Exception as e:  # noqa: BLE001
                log.warning("TTS engine %s failed: %s", engine, e)
                if self.used == engine:
                    raise
        raise RuntimeError("All TTS engines failed")
