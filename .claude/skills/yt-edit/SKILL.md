---
name: yt-edit
description: Make (render and upload) a MEBODYO video now: a Short, a ~5 min story film, or both, for a given topic.
---
Start the "Make videos" GitHub workflow:

`gh api -X POST repos/jassaxx1/https-github.com-jassaxx1-autodoc-channel/actions/workflows/produce.yml/dispatches -f ref=main -f 'inputs[format]=<short|long|both>' -f 'inputs[upload]=true' -f "inputs[topic]=<Title | Article; Article>"`

- Without a topic it takes the next one from topics.txt (Shorts) or long_topics.txt (story films).
- Check the run: `gh api "repos/jassaxx1/https-github.com-jassaxx1-autodoc-channel/actions/workflows/produce.yml/runs?per_page=1"`, then read the job log for "Uploaded https://youtu.be/...".
- Uploads are private until the YouTube API audit is approved; tell the user to set them Public in YouTube Studio.
