# Automated health-explainer channel (free tools only)

> **Uses YouTube API Services.** By using this tool you agree to the [YouTube Terms of Service](https://www.youtube.com/t/terms). [Privacy Policy](PRIVACY.md) · [Terms of Service](TERMS.md) · [Google Privacy Policy](https://policies.google.com/privacy)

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

## The look and the 30-day series

- **Narrator:** a voice only. Nobody presents on camera (`host.on_screen: false` in `config.yaml`).
- **Look:** `style: 3d`: real 3D models of the body in bright studio light (`autodoc/body3d.py`, `autodoc/web3d/`). If 3D fails, the same script is drawn as the `daylight` cartoon (`autodoc/closeups.py`, `autodoc/cozy.py`), so a day is never missed.
- **Every video opens with a question and ends with its answer.** The writers do it, and `script.question_first_answer_last` checks it in code.
- **Optimizer** (`autodoc/crew/optimizer.py`): scores and improves the title, thumbnail and details of every video before posting. For videos already online, run Channel tools → `optimize`; it only reports. To save titles you like, tick `post` and paste the lines it gives you.
- **3D credit:** BodyParts3D, © The Database Center for Life Science, CC BY 4.0. It is added to every description; keep it there.

**30 Days of Hidden Health Secrets** (`series/30-days.txt`) is a daily Short series.
- Each episode opens with "Day N of 30…", shows a DAY N/30 tag and ends by teasing tomorrow's topic.
- The daily run makes the next day automatically. Use `./video day 5` to make a specific day.
- When the 30 days are done, the bot goes back to `topics.txt`.
- Configure it under `series:` in `config.yaml`.

## Make a video: one click or one command

### 📱 One click (phone or browser, nothing to install)

1. Open the repo → **Issues → New issue → 🎬 Make a video**.
2. Type an idea (or leave it empty for the next topic in `topics.txt`), pick Short/long, then tap **Create**.
3. The bot replies on the issue right away, and again in about 10–25 minutes with a download link and the review. Only the repo owner's issues start a run.

Tip: bookmark `https://github.com/jassaxx1/https-github.com-jassaxx1-autodoc-channel/issues/new?template=make-video.yml` on your home screen. That bookmark *is* the button.

Alternative: **Actions → Produce videos → Run workflow** (also works in the GitHub app).

### 💻 One command (your own computer: Linux, Mac or WSL)

```bash
git clone https://github.com/jassaxx1/https-github.com-jassaxx1-autodoc-channel.git channel && cd channel
./video setup          # once: installs FFmpeg + Python packages, creates .env
# paste your Gemini key into .env:  GEMINI_API_KEY=...
./video                # makes the next topic (Short + long) → out/<date-topic>/
```

| Command | What it does |
|---|---|
| `./video` | the next day of the 30-day series (then topics from `topics.txt`) |
| `./video day 5` | a specific day of the series |
| `./video make "what happens if you skip breakfast"` | any idea; the AI finds the right Wikipedia sources |
| `./video short "idea"` / `./video long "idea"` | one format only |
| `./video ready christmas` | render a hand-checked script from `scripts/ready/` (no AI) |
| `./video upload` | upload the newest videos to YouTube (needs `YT_*` in `.env`) |
| `./video publish "idea"` | make **and** upload in one go |
| `./video cloud "idea"` | run it on GitHub instead (needs `gh`) |
| `./video topics` · `./video latest` · `./video test` | queue, newest result, offline self-test |

`.env` is git-ignored, so your keys never leave your computer.

## Automatic setup (daily schedule)

1. Push this repo to GitHub (public recommended).
2. Go to **Settings → Actions → General** and allow read/write workflow permissions.
3. Add a free `GEMINI_API_KEY` secret (aistudio.google.com → Get API key), see [docs/SETUP.md](docs/SETUP.md).
4. Go to **Actions → Produce videos → Run workflow** and download the videos from the run's artifacts.
5. When you're happy with them, add the YouTube secrets ([docs/SETUP.md](docs/SETUP.md)). The daily schedule then uploads automatically.

## The crew: five agents per stage

| Team | Agents |
|---|---|
| Scouts (find topics) | search trends, viral health Shorts, most-read Wikipedia pages, health news, YouTube search-box questions |
| Analysts (choose) | idea strategist, originality, demand, science and safety, sources |
| Writers | head writer, hook doctor, plain-words editor, packager (title + a caption per platform), fact-checker, safety editor |
| Editors | voice, scenes, captions, sound, cut |
| Inspectors (quality check) | file format, picture, sound, captions, content |
| Publishers | YouTube, Instagram, TikTok, post pack (captions to copy), records |
| Coaches (after posting) | results, watch time, audience (comments), packaging (titles), head coach |

Some agents use the free AI, others are plain code. `REVIEW.md` shows what each one did.

- **Topics:** the evening Short rides a topic of the moment if it scores 7.5/10 or more (at most 3 a week); otherwise it
  follows `topics.txt`. The morning series and the films are unchanged. Preview: Actions → Channel tools → `scout`
  (topics only) or `draft` (a full script with captions and the content check, no video).
- **Quality check:** *pass* posts everywhere that is connected. *Hold* (something could not be confirmed) only uploads
  to YouTube as private. *Block* posts nowhere and turns the run red.
- **TikTok:** needs the `POSTIZ_API_KEY` secret (Postiz is a paid service) with TikTok connected in Postiz. Check it with
  Channel tools → `postiz`. Without it, copy the caption from `post_pack.md` and post by hand.
- **Learning:** once a week the coaches compare our videos, say why some stall, and save three things to try, which the
  idea strategist and head writer then follow (style and topics only, never facts). Read it any time: Channel tools → `coach`.
- Settings: `crew:` and `postiz:` in `config.yaml`.

## Files

```
autodoc/
  crew/         the agent teams (see above)
  postiz.py     TikTok (and Instagram) through Postiz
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

## Instagram (Reels, free)

Every Short is also posted as an Instagram Reel when the `IG_ACCESS_TOKEN` secret exists.
This uses the official Instagram API, so no Facebook Page is needed.

1. In the Instagram app, switch to a **Professional account (Creator)**: Settings → Account type and tools.
2. At developers.facebook.com, create an app with only the use case **"Manage messaging & content on Instagram"**, connected
   to a (free) business portfolio. In business.facebook.com/settings, add the Instagram account to that portfolio.
3. Use cases → Customize → **API setup with Unified login**: create a configuration that includes `instagram_content_publish`
   and use it. Then **Generate access tokens → Add account**, accept the tester invite on instagram.com (Settings → Apps and
   websites → Tester invites), and click **Generate token**. It is shown only once.
4. Save the token as the repo secret **`IG_ACCESS_TOKEN`**.
5. Actions → **Check Instagram** → Run workflow. It should print `Instagram connected: @yourname`.

By default a Unified login token does not expire. Tokens from the older Instagram login (starting with `IG`) still work and last 60 days.
