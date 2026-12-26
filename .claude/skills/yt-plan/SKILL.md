---
name: yt-plan
description: Show or change the MEBODYO posting plan, schedule and upcoming topics.
---
The plan lives in:
- `.github/workflows/produce.yml` crons: 13:23 UTC = next 30-day series episode; 23:47 UTC = a Short from topics.txt.
- `config.yaml` `schedule.long_days` (currently empty: films are paused until a Short breaks out; was wed, sun): on those evenings also a ~5 min story film from long_topics.txt.
- `series/30-days.txt`, `topics.txt` (body hacks first), `long_topics.txt` (story films). Used topics are in state/published.json.
Show the next 7 days as a table (date, time, format, topic). To change it, edit those files, run `python -m pytest -q`, commit and push.
