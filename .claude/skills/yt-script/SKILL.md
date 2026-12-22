---
name: yt-script
description: Write a MEBODYO video script (Short or ~5 min story film) for a topic and show it for review before anything is rendered.
---
Write a script for the MEBODYO health channel.

1. Turn the user's idea into a topic line `Title | Wikipedia article; Article` (check each article exists with `python -c "from autodoc import research as r; print(r.resolve_title('X'))"`).
2. Generate the script without rendering:
   `python -c "from autodoc import research,script as s; from autodoc.llm import LLM; from autodoc.util import load_config; c=load_config(); r=research.fetch('<line>', c['llm']['max_source_chars']); l=LLM(c); x=s.fact_check(l, s.write(l,c,r,'<short|long>'), r); import json,dataclasses; print(json.dumps(dataclasses.asdict(x), indent=1))"`
   If no LLM key is available locally, write the script yourself following `short_structure` / `long_structure` in config.yaml, using only facts from the Wikipedia articles.
3. Show the narration scene by scene. When the user approves, use /yt-edit to make it.
Rules: facts only from the sources, no medical advice or doses, honest verdict for hacks.
