---
name: yt-shorts
description: Make a MEBODYO Short now (body hack or body question), or several, from a topic or the backlog.
---
For each Short: `gh api -X POST repos/jassaxx1/https-github.com-jassaxx1-autodoc-channel/actions/workflows/produce.yml/dispatches -f ref=main -f 'inputs[format]=short' -f 'inputs[upload]=true' -f "inputs[topic]=<Title | Article; Article>"`
Runs queue one at a time (only one can wait), so start the next after the previous one begins.
Keep to about 2-3 Shorts a day; more does not help reach. Uploads are private until the API audit is approved.
