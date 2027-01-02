---
name: story-tools
description: Free open-source tools for story videos. Use when finding story ideas, writing or improving a script, hook or post caption, making a voiceover, titles, animated scenes or captions, editing clips, or reviewing how a video performed.
---

# Story tools

Start with the part of `creator-guide.md` the step needs, then pick one tool. Open a `library/` file only when the step needs more depth.
The project's own rules and tools come first: if it already has a way to do the step, use that.

| Step | Use | Cost |
|---|---|---|
| Any idea, hook, script, scene plan, edit, post caption or results review | `creator-guide.md` first: its table says which sections to read | Free |
| Building a new story, or fixing a weak one | `film-story-method.md`: fill in its plan before writing the script | Free |
| Topic research | Web search first. gpt-researcher for a long cited report | Needs a Google Gemini key |
| What people ask | PRAW (Reddit) | Needs the user's own Reddit app |
| Plot, hook, ending | `library/sw-story-structure/guide.md` | Free |
| One-line idea, theme | `library/sw-premise-theme/guide.md` | Free |
| Characters, conflict | `library/sw-character-conflict/guide.md` | Free |
| A scene that drags | `library/sw-scene-craft/guide.md` | Free |
| Dialogue | `library/sw-dialogue/guide.md` | Free |
| Episodes, cliffhangers | `library/sw-series-structure/guide.md` | Free |
| Funny stories | `library/sw-sitcom-comedy/guide.md` | Free |
| Final wording | `library/humanizer/guide.md` on the finished script | Free |
| Voice | Chatterbox | Free, slow without a graphics card |
| Titles, captions, scenes | HyperFrames | Free when rendered locally |
| Whole short from a topic | MoneyPrinterTurbo | Needs a stock-video key and an AI key |
| Word-timed captions | Faster-Whisper | Free |
| Trim and join by hand | LosslessCut, an app on the user's computer | Free |

## Rules

- Before showing a script or a finished video, go through the checklist at the end of `creator-guide.md`.
- Say the price and ask before anything paid. These tools also offer paid services: leave those off.
- Never ask for a key in chat. Use the environment's secure form for keys.
- Reddit posts are for spotting what people care about. Never copy someone's post, story or video.
- Clone a voice only if it is the user's own or they have permission.
- Humanizer changes wording only. Afterwards compare facts, names and numbers with the draft.
- The `sw-` files are in Chinese. Answer in the user's language. Use their methods; don't quote the books in them.
- Install Python tools in a virtual environment outside the project, and don't commit them.

## Commands

If a Hugging Face download hangs in a cloud session, set `HF_HUB_DISABLE_XET=1`.

**HyperFrames** (Node 22 and FFmpeg). Always set the three variables: they turn off usage tracking and extra installs.
```bash
export HYPERFRAMES_NO_TELEMETRY=1 DO_NOT_TRACK=1 HYPERFRAMES_SKIP_SKILLS=1
npx -y hyperframes@0.10.86 init my-clip --example blank --resolution portrait --non-interactive --skip-skills
cd my-clip     # edit index.html: one paused GSAP timeline, each timed element has class="clip", data-start, data-duration
npx -y hyperframes@0.10.86 check
npx -y hyperframes@0.10.86 render --output out.mp4
```
`docs` shows help. Don't use `cloud`, `publish`, `share` or `auth`: they upload the project or need an account.

**Chatterbox** (downloads about 4.5 GB the first time; about 13 seconds of work per second of speech without a
graphics card; adds an inaudible AI watermark)
```bash
python3 -m venv /tmp/chatterbox && /tmp/chatterbox/bin/pip install chatterbox-tts "setuptools<81" --extra-index-url https://download.pytorch.org/whl/cpu
```
```python
import soundfile as sf
from chatterbox.tts import ChatterboxTTS
m = ChatterboxTTS.from_pretrained(device="cpu")   # "cuda" with a graphics card
w = m.generate("One or two sentences at a time.")
sf.write("voice.wav", w.squeeze().numpy(), m.sr)
```

**Faster-Whisper** (the engine inside WhisperX; WhisperX itself needs a data file that cloud sessions could not download)
```bash
python3 -m venv /tmp/fw && /tmp/fw/bin/pip install faster-whisper "av<17"   # newer av breaks it
```
```python
from faster_whisper import WhisperModel
m = WhisperModel("small.en", device="cpu", compute_type="int8")
for s in m.transcribe("voice.wav", word_timestamps=True)[0]:
    for w in s.words: print(w.start, w.end, w.word)
```
It can mishear. When there is a script, take the words from the script and only the times from this.

**gpt-researcher**: `pip install gpt-researcher langchain-google-genai`, then set `RETRIEVER=duckduckgo` and the Gemini
settings from its docs (`docs/docs/gpt-researcher/llms/llms.md`). Check every claim against its source before using it.

**PRAW**: `pip install praw`. Read only: never post, vote or message. Cloud sessions may block Reddit.

**MoneyPrinterTurbo**: https://github.com/harry0703/MoneyPrinterTurbo. Copy `config.example.toml` to `config.toml`, use Pexels
and Gemini keys and Edge voices. Its README advertises many paid services; don't use them. It makes stock-footage videos,
so it doesn't suit a channel with its own characters.

**LosslessCut**: https://github.com/mifi/lossless-cut. It can't run in the cloud, so tell the user where to get it.
