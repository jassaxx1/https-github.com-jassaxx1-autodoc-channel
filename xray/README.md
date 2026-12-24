# X-ray body Shorts

3D "glass body" Shorts (first set: 12 grapes, midnight kiss, holiday heart; Dec 2026). All free tools.

Model: BodyParts3D, © The Database Center for Life Science, licensed under CC Attribution 4.0 International,
from the npm package `@dagno/anatomy-model`. Keep that credit in every description.

The scripts expect a work folder at `/tmp/x` holding these files, with the npm packages
`@dagno/anatomy-model@0.1.2` and `three@0.188.0` unpacked under `/tmp/npm/<name>-<version>/`.

1. `prep.py` merges the meshes into `body.bin` / `body.json`.
2. `say.py <episode>` records the voice (Kokoro), mixes the sound and writes `t_<episode>.json`; lines are in `eps.py`.
3. `asr.py` snaps the captions to the spoken words.
4. `serve.py` (keep running), then `all.sh` renders the frames; `shot.js` renders single frames to check.
5. `enc.sh <episode> <output>` makes the MP4; `meta.py` writes titles, descriptions and sources (posted from `ready/<name>/`).
