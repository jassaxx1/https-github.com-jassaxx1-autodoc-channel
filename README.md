# Automated health-explainer channel (free tools only)

A GitHub Actions bot that researches, writes, fact-checks, narrates, edits and uploads health and human-body explainers ("What happens in your body after you eat sugar?"): **long videos under 10 minutes** plus **YouTube Shorts**, at **$0 a month**.

```
topics.txt (40 health questions) / AI-suggested new topics
        │
        ▼
 Research ── 2-4 Wikipedia articles per topic (all linked in every description)
        │
        ▼
 Script ──── free LLM (Google Gemini → Groq fallback), grounded only in the source
        │
        ▼
 Fact-check  second LLM pass rewrites any claim the source doesn't support
        │
        ▼
 Voice ───── Edge neural TTS (free) → Piper offline fallback
        │
        ▼
 Animation ─ stick-figure cartoon stories drawn in code (cairo): outlined round-head characters
        │    in illustrated sets (bedroom, kitchen, clinic, street, gym...), drinking,
        │    yawning, running; a beating heart, molecules locking into receptors, sugar
        │    travelling to the brain... (photos from Wikimedia/Openverse only if
        │    visuals.animation_share < 1)
        ▼
 Edit ────── camera push-ins, mixed slide/circle/zoom transitions, captions, generated ambient music,
        │    ducking, −14 LUFS loudness (Pillow + FFmpeg)
        ▼
 Thumbnail · SRT captions · REVIEW.md
        │
        ▼
 Upload ──── YouTube Data API (private by default; you approve)
```

| Schedule (configurable) | Output |
|---|---|
| Mon / Wed / Fri | 1 long video (~7.5 min, 16:9) + 1 Short teaser from the same story |
| Other days | 1 standalone Short (~48 s, 9:16) |

**Cost: $0.** Every service is free. See [docs/MATH.md](docs/MATH.md) for render times, Actions minutes, API quotas, LLM token budgets and the monetization math.

## Quick start

1. Push this repo to GitHub (public recommended).
2. Go to **Settings → Actions → General** and allow read/write workflow permissions.
3. Add a free `GEMINI_API_KEY` secret (aistudio.google.com → Get API key), see [docs/SETUP.md](docs/SETUP.md).
4. Go to **Actions → Produce videos → Run workflow** and download the videos from the run's artifacts.
5. When you're happy with them, add the YouTube secrets ([docs/SETUP.md](docs/SETUP.md)). The daily schedule then uploads automatically.

## Files

```
autodoc/
  pipeline.py   orchestration + CLI (python -m autodoc --help)
  topics.py     backlog / On-this-day picking, no repeats (state/published.json)
  research.py   Wikipedia
  script.py     prompts, word budgets, fact-check
  llm.py        free OpenAI-compatible providers with fallback
  tts.py        edge-tts / Piper / espeak
  visuals.py    Wikimedia Commons + Openverse search, licence filtering, framing
  render.py     Ken Burns segments (parallel), crossfades, final mix
  captions.py   ASS (burned-in for Shorts) and SRT (uploaded for long videos)
  audio.py      narration bed + generated copyright-free music
  thumbnail.py  1280×720 thumbnail
  upload.py     YouTube Data API
config.yaml     every knob
topics.txt      your topic backlog
```

## Staying monetizable

YouTube demonetizes "inauthentic" (mass-produced, repetitive) content, and a fully hands-off channel is the classic way to get hit. This setup is built to avoid that:

- **Human approval is built in.** Uploads are private until you publish them, and `REVIEW.md` shows the script and every claim the fact-checker corrected.
- **Sourced facts and original 2D animation**, not stock-footage filler or invented claims. Every description carries a not-medical-advice disclaimer.
- **Health topics get extra scrutiny on YouTube.** The script rules forbid personal medical advice, dosages and cure claims; keep reviewing before you publish.
- **Vary the output.** Rotate voices and music, add your own intro or opinion lines to scripts now and then, and respond to comments.
- **Disclosure.** Set `upload.synthetic_media: true` if you ever add realistic AI-generated imagery. Archival photos with a synthetic narrator don't need it.

## Known limits

- `edge-tts` is free but unofficial. If Microsoft changes it, the run switches to Piper automatically (a good but less natural voice).
- New YouTube API projects can only upload private videos until they pass the free audit (see SETUP.md).
- Wikimedia and Openverse rate-limit busy shared IPs (HTTP 429). The pipeline follows Wikimedia's robot policy
  (descriptive User-Agent, Retry-After, standard thumbnail sizes) and has a per-video image time budget
  (`visuals.time_budget_s`). If that runs out, it reuses earlier images or shows text cards instead of failing.
  `REVIEW.md` reports how many real images each video got.
- Wikipedia text is CC BY-SA: scripts are rewritten in new words and each description links the source article.
