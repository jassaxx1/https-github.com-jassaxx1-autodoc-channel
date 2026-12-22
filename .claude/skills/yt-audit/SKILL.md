---
name: yt-audit
description: Audit the MEBODYO channel: real numbers, what works, what flops, and what to change next.
---
1. `gh api -X POST repos/jassaxx1/https-github.com-jassaxx1-autodoc-channel/actions/workflows/channel-tools.yml/dispatches -f ref=main -f 'inputs[tool]=audit'`
2. Wait for it (`gh api "repos/jassaxx1/https-github.com-jassaxx1-autodoc-channel/actions/workflows/channel-tools.yml/runs?per_page=1"`), then read the job log.
3. Summarise for the user: subscribers vs the 1,000 goal, videos still private, best and worst videos, and the 3 most important changes.
It also runs by itself every Monday.
