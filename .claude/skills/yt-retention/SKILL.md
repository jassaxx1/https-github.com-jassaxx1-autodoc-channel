---
name: yt-retention
description: Check real watch-time / retention numbers for MEBODYO videos and suggest how to keep viewers watching.
---
1. `gh api -X POST repos/jassaxx1/https-github.com-jassaxx1-autodoc-channel/actions/workflows/channel-tools.yml/dispatches -f ref=main -f 'inputs[tool]=retention'`, then read the run's job log.
2. If it says the token can't read Analytics, walk the user through: enable "YouTube Analytics API" in Google Cloud, make a new refresh token in the OAuth Playground with youtube.upload, youtube.force-ssl and yt-analytics.readonly, and replace the YT_REFRESH_TOKEN GitHub secret. Never ask them to paste the token in chat.
3. Compare the best- and worst-held videos and suggest concrete changes to `short_structure` / `long_structure` in config.yaml (hook, pacing, loop ending).
