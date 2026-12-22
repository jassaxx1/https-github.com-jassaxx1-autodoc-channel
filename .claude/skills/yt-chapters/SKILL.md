---
name: yt-chapters
description: Write YouTube chapters (0:00 timestamps) for a MEBODYO long video.
---
New long videos get chapters automatically (the script marks "chapter" scenes; autodoc.script.chapters puts them in the description).
For an older video: read its long_script.json and the narration timing from REVIEW.md in the output folder, or ask the user for the video length,
then write 4-7 chapters: first at 0:00, at least 3, each at least 10 seconds apart, 2-5 intriguing words each.
The user pastes them into the description in YouTube Studio.
