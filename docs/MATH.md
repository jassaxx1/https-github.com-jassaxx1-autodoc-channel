# The numbers

Everything below uses free tiers only. "Measured" figures come from test renders of this pipeline;
the rest are estimates with the reasoning shown.

## 1. Video length → word budget

Narration speed is about **150 words per minute** (Edge `en-GB-RyanNeural` at −4%, Piper `alan` at 1.0×).

| Format | Target | Hard cap | Word budget | Scenes | Image changes every |
|---|---|---|---|---|---|
| Long (16:9, 1080p24) | 7.5 min (450 s) | 9.5 min (570 s) | 1,125 words | ~30 | ~15 s |
| Short (9:16, 1080×1920 at 30 fps) | 48 s | 58 s | 120 words | 5–7 | ~8 s |

Why these targets:
- 7.5 minutes leaves two minutes of headroom under your 10-minute limit even if the model writes long or a voice reads slowly.
- If a script does come out long, the pipeline first drops late-middle scenes, then speeds narration up by at most 12%, and refuses to publish anything over the cap.
- The 58-second cap keeps Shorts under a minute, which counts as a Short everywhere on YouTube.

## 2. Render time (measured)

Measured on a 4-core machine with the Piper voice and text-card visuals:

| Clip | Video length | Wall time | Render speed |
|---|---|---|---|
| Short | 46.7 s | 47 s | 1.0 s per video second (fixed overhead dominates) |
| Long (test fixture) | 227 s | 162 s | 0.71 s per video second |
| Long, live run (Edge voice, real archival photos, 29 scenes) | 303 s | 208 s render + 17 s voice | 0.69 s per video second |

Projected for real runs. Photos encode slower than flat cards, so I added 30%. Image search and the LLM calls add about 2–3 minutes, and setup (apt plus a cached pip install) adds about 2 minutes:

| Run | Public repo (4 vCPU) | Private repo (2 vCPU) |
|---|---|---|
| Long-video day (7.5 min long + Short) | ~12 min | ~18 min |
| Short-only day | ~5 min | ~6 min |

## 3. GitHub Actions budget

Schedule: long videos on Mon/Wed/Fri (about 13 days a month) and Shorts every day (30 a month).

| | Public repo | Private repo (GitHub Free: 2,000 min/month) |
|---|---|---|
| Long days | free | 13 × 18 = 234 min |
| Short-only days | free | 17 × 6 = 102 min |
| Test workflow (~4 min per push) | free | ~40 min |
| **Total** | **$0** | **~376 min = 19% of the free allowance** |

Artifact storage: a long video is about 150–250 MB at ~3–4 Mbps and a Short about 20–30 MB. Public repos get artifact storage free. Private repos share 500 MB, so if you go private, drop `retention-days` to 2 in `produce.yml`. The videos are on YouTube by then anyway.

**Recommendation:** use a public repo. Nothing secret lives in the code, since keys are stored as GitHub Secrets.

## 4. YouTube Data API quota (free: 10,000 units/day)

| Call | Units | Long day | Short-only day |
|---|---|---|---|
| `videos.insert` | 1,600 | 2 × 1,600 | 1,600 |
| `thumbnails.set` | 50 | 2 × 50 | 50 |
| `captions.insert` (long only) | 400 | 400 | 0 |
| **Total** | | **3,700 (37%)** | **1,650 (17%)** |

That leaves room for one full retry on any day.

## 5. LLM budget (Google Gemini free tier, Groq as backup)

| Request | Input tokens | Output tokens |
|---|---|---|
| Topic ranking (only when the backlog is empty) | ~600 | ~100 |
| Long script | ~4,100 (source capped at 14,000 chars ≈ 3,500 tokens) | ~2,300 |
| Fact-check, long | ~5,300 | ≤ 800 |
| Short script | ~3,900 | ~400 |
| Fact-check, short | ~3,800 | ≤ 300 |

- **Requests per day:** at most 6 (one possible length retry). That's a tiny fraction of Gemini's free-tier daily request allowance. Google changes the exact limits, so check them in AI Studio.
- **Per-request size:** every request is under ~6k input tokens, because `max_source_chars` caps the source text.
- **Fallback:** if Gemini rate-limits or goes down, the pipeline moves on to Groq, if you've added that free key.
- **Note:** GitHub Models, the originally planned free option, was shut down by GitHub on 2026-07-30.

## 6. Monthly output and cost

| | Per month |
|---|---|
| Long videos | ~13 (about 97 minutes of content) |
| Shorts | ~30 |
| Money | **$0** |
| Your time | ~10 min/day reviewing, then flipping videos from private to public |

The 30-topic backlog lasts about 30 days. After that, topics come from Wikipedia's "On this day" automatically, or you can add more lines to `topics.txt`.

## 7. Monetization math

YouTube Partner Program entry requires 1,000 subscribers plus either 4,000 public watch hours in 12 months or 10M Shorts views in 90 days.

- 4,000 hours = 240,000 minutes.
- At a typical 35–40% average view duration on a 7.5-minute video (~3 minutes per view), that's **~80,000 long-form views a year**.
- With ~156 long videos a year, that's an **average of ~515 views per video**. That's realistic for a consistent niche channel after the first few months, but nothing guarantees it.
- Shorts views don't count toward watch hours. Their job is to send people to the long videos, which is why each long video gets a Short teaser.

Revenue once you're in YPP = views ÷ 1,000 × RPM. RPM varies widely by niche, country and season, so measure your own in YouTube Studio rather than trusting a quoted figure. For example, 100k long-form views a month at a $3 RPM is $300 a month.
