---
name: yt-comment
description: Draft friendly replies to new comments on the MEBODYO channel, and post them once the user approves.
---
1. Draft: `gh api -X POST repos/jassaxx1/https-github.com-jassaxx1-autodoc-channel/actions/workflows/channel-tools.yml/dispatches -f ref=main -f 'inputs[tool]=comments'`
2. Wait for the run, then show the user the drafts from the run's job log (`gh api repos/jassaxx1/https-github.com-jassaxx1-autodoc-channel/actions/jobs/<id>/logs`).
3. Only after the user says to post them: run it again with `-F 'inputs[post]=true'`.
Never post without the user's go-ahead.
