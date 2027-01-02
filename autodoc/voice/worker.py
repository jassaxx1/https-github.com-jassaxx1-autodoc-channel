"""The lively voice: Chatterbox-Turbo (MIT, free), run in its own Python so its pinned libraries never touch the bot's.

Reads one JSON job per line on stdin: {"text": "...", "sound": "laugh", "ref": "voice.flac", "out": "line.wav"} and answers one
JSON line each. Every take is written down again by a speech recogniser: the model sometimes skips words, so a line with
missing words is spoken again, and a line that never comes out right is an error (the bot then uses its backup voice)."""
import json
import os
import re
import sys

AFTER = ("laugh", "chuckle")   # these come after the line, the others before it
NUMBERS = set("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
              "eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion half "
              "quarter percent point and a an the".split())


def tagged(text: str, sound: str = "") -> str:
    if not sound:
        return text
    return f"{text} [{sound}]" if sound in AFTER else f"[{sound}] {text}"


def _words(text: str) -> list:
    return [w for w in re.sub(r"[^a-z' ]", " ", text.lower().replace("’", "'")).split() if w not in NUMBERS]


def heard_share(text: str, heard: str) -> float:
    """How much of the line was really said (numbers are skipped: "three percent" is written down as "3%")."""
    want, got = _words(text), "".join(_words(heard))
    left, hit = got, 0
    for w in want:   # in order, and joined up, so "sea water" still counts as "seawater"
        at = left.find(w)
        if at >= 0:
            hit, left = hit + 1, left[at + len(w):]
    return hit / len(want) if want else 1.0


def main() -> None:
    answers = os.fdopen(os.dup(1), "w")
    os.dup2(2, 1)   # libraries print progress: keep stdout for the answers
    import soundfile as sf
    import torch
    from chatterbox.tts_turbo import ChatterboxTurboTTS
    from faster_whisper import WhisperModel

    torch.set_num_threads(os.cpu_count() or 4)
    model = ChatterboxTurboTTS.from_pretrained("cpu")
    ears = WhisperModel("small.en", device="cpu", compute_type="int8")
    ref = None

    def reply(**kw):
        answers.write(json.dumps(kw) + "\n")
        answers.flush()

    reply(ready=True)
    for line in sys.stdin:
        try:
            job = json.loads(line)
            if job["ref"] != ref:
                model.prepare_conditionals(job["ref"])
                ref = job["ref"]
            best, text = (-1.0, None), job["text"]
            for take in range(4):
                torch.manual_seed(7 + take)
                # a line that keeps going wrong is tried without its laugh or sigh
                wav = model.generate(tagged(text, job.get("sound", "") if take < 3 else ""), temperature=0.8).squeeze(0).numpy()
                sf.write(job["out"], wav, model.sr)
                heard = " ".join(s.text for s in ears.transcribe(job["out"], beam_size=5)[0])
                share = heard_share(text, heard)
                if len(wav) / model.sr > 3.5 + 0.65 * len(text.split()):   # rambling or a long silence
                    share -= 0.3
                if share > best[0]:
                    best = (share, wav)
                if share >= 0.9:
                    break
            if best[0] < 0.75:
                raise RuntimeError(f"words went missing ({best[0]:.0%} heard): {text[:60]}")
            sf.write(job["out"], best[1], model.sr)
            reply(ok=True, heard=round(best[0], 2), takes=take + 1)
        except Exception as e:  # noqa: BLE001
            reply(ok=False, error=str(e)[:200])


if __name__ == "__main__":
    main()
