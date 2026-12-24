# Setup (about 30 minutes, once)

## 1. Repository

1. Push this folder to a GitHub repository. Public is recommended: unlimited free Actions minutes (see MATH.md).
2. Go to **Settings → Actions → General → Workflow permissions** and select **Read and write permissions**, so the bot can record which topics are used.
3. Go to the **Actions** tab and enable workflows if GitHub asks.

## 2. Free AI key (required)

The script writer and fact-checker need a free AI key. Add it under **Settings → Secrets and variables → Actions → New repository secret**:

| Secret | Where to get it (free) | |
|---|---|---|
| `GEMINI_API_KEY` | aistudio.google.com → **Get API key** → Create API key | main |
| `GROQ_API_KEY` | console.groq.com → **API Keys** → Create | optional backup |

After that, **Actions → Produce videos → Run workflow** makes the videos and attaches them to the run as a downloadable artifact.

(GitHub's own free AI service, GitHub Models, was shut down on 2026-07-30, which is why a key is needed.)

## 3. YouTube upload (free)

1. Go to console.cloud.google.com and create a project, for example `autodoc`.
2. Under **APIs & Services → Library**, enable **YouTube Data API v3**.
3. Under **OAuth consent screen**, choose External, fill in an app name and your email, and add yourself as a test user.
   Then click **Publish app** to set the status to **In production**.
   **Important:** while the app is in "Testing", the refresh token expires after 7 days and uploads stop.
   An unverified app in production works for your own account. You'll see a "Google hasn't verified this app" warning: click *Advanced → Continue*.
4. Under **Credentials → Create credentials → OAuth client ID**, choose type **Desktop app** and download the JSON.
5. On your own computer, run:
   ```bash
   pip install google-auth-oauthlib
   python scripts/youtube_auth.py ~/Downloads/client_secret_XXXX.json
   ```
   Sign in with the account that owns the channel.
6. Add the three printed values as repository secrets: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`.
7. To allow custom thumbnails, verify the channel by phone at youtube.com/verify.
8. Actions → **Check YouTube** → Run workflow. It should print `YouTube connected: <your channel>`.

**No computer? Get the token on your phone instead of steps 4–5:**
create the OAuth client as type **Web application** with the authorized redirect URI
`https://developers.google.com/oauthplayground`. Open that address, tap the gear icon, tick
**Use your own OAuth credentials** and paste the client ID and secret. In "Step 1" type the scopes
`https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.force-ssl`,
tap **Authorize APIs**, sign in with the channel's account, then in "Step 2" tap
**Exchange authorization code for tokens** and copy the **Refresh token**.

### Watch time (lets the coaches see where viewers leave)
1. In Google Cloud, in the same project, enable the **YouTube Analytics API**.
2. Make a new refresh token as above, with a third scope added to the other two:
   `https://www.googleapis.com/auth/yt-analytics.readonly`.
3. Replace the `YT_REFRESH_TOKEN` secret with it, then run Channel tools → `coach`.

### The private-upload rule (read this)

YouTube locks videos uploaded through a new, **unaudited** API project to **private**, whatever privacy setting you request. That's why `upload.privacy` defaults to `private` and the daily flow is:

1. The bot uploads the video as private (with thumbnail and captions).
2. You watch it, check `REVIEW.md` in the run's artifact, and click **Public** in YouTube Studio, or delete it.

To publish without the manual step, apply for the free **YouTube API Services audit**: search for "YouTube API Services Audit and Quota Extension Form". Once you're approved, set `upload.privacy: public` (or `unlisted`). Even then I'd keep reviewing at least the long videos. The [YouTube policies section](../README.md#staying-monetizable) explains why.

## 4. Make it yours

- `config.yaml` → `channel.name`, `niche`, `narrator_style`, voice (`tts.edge_voice`; list them with `edge-tts --list-voices`).
- `topics.txt` → your backlog, one Wikipedia article title per line.
- `assets/fonts/` → drop in one free `.ttf` (Anton, Oswald, Bebas Neue…) for a branded look.
- `.github/workflows/produce.yml` → the `cron` time (UTC).

## 5. Run it locally (optional)

```bash
sudo apt install ffmpeg            # macOS: brew install ffmpeg
pip install -r requirements.txt
python -m autodoc --offline --format short --tts piper      # no keys, no network services: pipeline test
GEMINI_API_KEY=... python -m autodoc --format both --topic "Halifax Explosion" --no-upload
```

To fix a line in a script and rebuild, edit `long_script.json` from the run's artifact, then:

```bash
python -m autodoc --topic "Halifax Explosion" --script long_script.json --no-upload
```

Output goes to `out/<date>-<topic>/`: `long.mp4`, `short.mp4`, thumbnails, `.srt` captions, the scripts and `REVIEW.md`.

## Realistic 3D look with real motion (optional, free)

The "real" look (`--style real`, or Look = Realistic 3D) makes a photoreal image and a short AI video clip for
every scene on Kaggle's free GPUs (RealVisXL + Wan 2.2, about 1-1.5 h of GPU per Short; Kaggle gives ~30 h a week).

1. Make a free account at kaggle.com and verify your phone number (Settings), so notebooks may use GPU + internet.
2. Kaggle → Settings → API → **Create New Token**.
3. Add GitHub secrets `KAGGLE_USERNAME` (your Kaggle username) and `KAGGLE_API_TOKEN` (the token).

Without them the "real" look falls back to generated or licensed still images.
