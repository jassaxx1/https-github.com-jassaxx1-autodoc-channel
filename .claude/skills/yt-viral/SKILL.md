---
name: yt-viral
description: Find new viral-potential topics for MEBODYO (body hacks for Shorts, big survival/body stories for long films) and add them to the backlog.
---
1. Read what performed best: the stats in state/published.json (views, likes, comments).
2. Search the web for what is trending now in health / body hacks / home remedies, and the season.
3. Suggest 10 ideas: Shorts as hacks people save and share ("Does X really work?"), long films as a gripping situation one person lives through.
4. Only keep ideas with well-documented science; map each to 1-4 real English Wikipedia articles (verify with `autodoc.research.resolve_title`).
5. After the user picks, add lines near the top of topics.txt or long_topics.txt, run `python -m pytest -q`, commit and push.
No dangerous challenges, no medical advice, no reposting other people's videos.
