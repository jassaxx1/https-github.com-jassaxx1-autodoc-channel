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

## Christmas set (24-26 Dec 2026)

Two Shorts and one long film a day. Scripts are in `xmas.py`; shared shots in `kit.js`, `food.js`, `gut.js`; one `ep_x*.js` per video.
For each: `say2.py <ep>`, `asr2.py <ep>`, `look.sh <ep>` (contact sheet), `queue.sh <ep>` (frames),
`enc2.sh <ep> <output> <fps>` (30 for Shorts, 24 for films), then `meta_xmas.py`, `mkth.py` (thumbnails) and `fin.sh` (smaller files for `ready/`).

## Trending set (24 Dec 2026)

Norovirus, the flu day by day, a swallowed hair and eyebrows. Scripts are in `trend.py`, props in `trend.js`, one `ep_t*.js` per video,
titles and sources in `meta_trend.py`. Same steps as the Christmas set.

## New Year trends set (29 Dec 2026)

The body's 2026 Wrapped, champagne, the polar plunge and belly fat. Scripts are in `ny.py`, props in `ny.js`, one `ep_n*.js` per video,
titles and sources in `meta_ny.py`. Same steps. Brighter backgrounds (`aqua`, `sky`, `hot`, `sun`, `violet`, `lime`) and closer framing than the earlier sets.
A shot with `wet:1` draws its water before the headline, so the words stay readable.

## Gym and diet set (29 Dec 2026)

Creatine, where protein goes, walking after you eat, and why a first workout hurts later. Scripts are in `gym.py`, props in `gym.js`
(dumbbells, muscle fibres, ATP, sugar, amino acids), one `ep_g*.js` per video, titles and sources in `meta_gym.py`. Same steps.
`walking(t)` makes the whole body walk: the swing is in the vertex shader (`walk` in `engine.js`).
