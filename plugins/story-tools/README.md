# story-tools

One small skill that points Claude to free open-source tools for story videos. Only its short description loads in each
chat; a tool's file is read when it is needed.

`creator-guide.md` turns nine creator skills (story, hooks, rhythm, pattern interrupts, curiosity, emotion, retention, post
captions, analytics) into steps and a checklist.

`film-story-method.md` is a story-building method based on Matthew Luhn's public talks and interviews and on readers' notes
about his book *The Best Story Wins*. It is written in our own words and holds no text from the book.

Build the plugin file to upload at claude.ai/customize/plugins:

```bash
plugins/story-tools/build.sh story-tools.plugin
```

The script adds Humanizer (MIT) and seven screenwriting-skills (MIT) at fixed versions, with their licences. They are not kept
in this repository, because the screenwriting notes quote books that their licence does not cover. Keep the built file private.
