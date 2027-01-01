# Clay-cartoon Shorts

The look since 29 Dec 2026, when jas asked for something fresher than x-ray: organs as clay characters with faces, arms and
their own voices, who tell the story as a short conversation. The older x-ray renderer stays in `../xray/` for its finished videos.

- `toons.py`: the cast (voice, speed, pitch) and the scripts. `who> line` is one shot, `*WORD` is a highlighted caption,
  `{spoken|shown}` splits what is said from what is written. Facts come from the sources in each `ready/<name>/short_meta.json`.
- `toon.js`: the renderer. Bodies are blends of spheres (`KINDS`); `make(kind).pose(t, {...})` sets mood, arms, walking and talking.
- `props.js`: hats, dumbbells, a clock, bubbles, sugar and so on. `cast.js`: shared characters, arm poses and colours.
- `ep_<name>.js`: one entry per shot, in the same order as the script.

Work in `/tmp/x` with three.js 0.188.0 unpacked in `/tmp/npm/three-0.188.0` and `serve.py` running, then:

1. `python3 say3.py <ep>`: free Kokoro voices, music and effects, plus how far each mouth opens per frame.
2. `python3 asr2.py <ep>`: lines the captions up with the words. Check that no caption is shorter than about 0.2 s.
3. `bash tlook.sh <ep> .7`: contact sheet in `s/`. Look at it before rendering.
4. `bash tqueue.sh <ep>`: all frames, about 2.5 minutes. Delete `f_<ep>/` first if the scenes or timing changed.
5. `bash enc2.sh <ep> <name> 30 22`: the finished mp4.

Font: Lilita One (SIL Open Font License, `LILITA-LICENSE`).
