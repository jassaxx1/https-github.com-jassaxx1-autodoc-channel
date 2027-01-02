---
name: credit-saver
description: Free first, then cheapest, then premium. Use before making any image, video, voice, music, sound or edit, before any tool that spends credits (Higgsfield, ElevenLabs, vidIQ, OpenArt, Descript, fal), and when the user asks to save credits or tokens or what a job will cost.
---

# Credit saver

Work down the ladder. Move to the next step only when the one above cannot do the job or its result was not good enough, and say which.

## 1. Free

| Need | Free way |
|---|---|
| Voice | Kokoro, Piper or edge-tts, run locally |
| Images | Openly licensed photos (Wikimedia Commons, NASA), HTML/SVG/Pillow drawings, pictures already made |
| Video | ffmpeg, HTML or canvas animation recorded with Playwright, three.js, still images with slow zoom |
| Captions, cuts, joins, resize, sound mix | ffmpeg |
| Transcript | Whisper, run locally |
| Sound effects, music | CC0 sounds, ffmpeg tones, files the user already has |
| Topic and keyword research | Web search, YouTube search suggestions, public pages |
| GPU work | Kaggle's free weekly hours, if the project is set up for it |

Look for a finished file to reuse before making a new one. Check licences.

## 2. Cheap: quote, then ask

Higgsfield prices seen on 2027-01-01. They change, so get a free quote (`estimate_*_cost`) before asking.

| Need | Model | Credits |
|---|---|---|
| 5 s video | `seedance_2_0_mini` at 720p (480p for a draft) | 5 |
| 5 s video | `happy_wan` at 720p | 10 |
| Picture of a new, realistic person | `soul_2` at 1.5k | 0.12 |
| Other picture | `auto`, or `gpt_image_2_6` at low quality, 1k | 0.75 |
| Short voiceover (about 170 letters) | `auto` with use_case `voiceover` | 1 |

## 3. Premium: only when cheap was tried and failed, or the user names it

Higgsfield's video model `auto` is Seedance 2.6: 35 credits for 5 s, seven times the mini model. Never leave a video model on `auto`. `seedance_2_5` at 480p is 15. Anything at 1080p or above, Kling, Veo, a rented GPU, an app or a preset belongs here too.

## Rules

- Ask once for the whole job, with the total: "This costs 25 Higgsfield credits (5 clips). OK?" The guard still shows its own prompt for the call.
- Make one test picture or clip before a set. Approve pictures before turning them into video.
- After two failed tries on one shot, stop and change the plan. Do not keep rerolling.
- Generate only the seconds that will be used, and no extra variants.
- If a platform is empty, use free tools or another platform. Never buy credits or upgrade a plan.
- If the user says no, do not reach the same tool another way.
- If nobody is there to approve (a scheduled task), use free tools or leave the job and say so.

## Claude model for the work

| Work | Model, effort |
|---|---|
| Find, read, list, rename, format, check a status | Haiku, low |
| Scripts, captions, ordinary code, edits, tests | Sonnet, medium |
| Hard bugs, design of a whole system, money or security | Opus, medium or high |

- Pass a model on every subagent. Start one only when it saves more than it costs.
- You cannot change the main chat's model. If a simpler one would do, tell the user once, in one line.
- Read only the part of a file you need, do not repeat a search, and keep replies short.

For a job with several paid parts, have the `credit-saver` agent plan it. For a single call, decide here.
