# Realistic 3D body Shorts

Lifelike organs, path-traced in Blender Cycles (free; `pip install bpy`). No faces, no see-through x-ray body.
To show the inside of an organ, cut it open (`s_cut` in `sets.py`), or go inside it (`s_tunnel`, `s_villi`).

Model: BodyParts3D, © The Database Center for Life Science, licensed under CC Attribution 4.0 International,
from the npm package `@dagno/anatomy-model`. Keep that credit in every description.

- `lib.py`: tissue, glass, lights, camera. `sets.py`: the sets. `champ.py`: one file per Short, listing its shots and times.
- `python champ.py look [shot numbers]` renders one check frame per shot; `python champ.py 0 1092 1` renders everything.
- A full Short takes about 15 hours on one 4-core machine. Writing `<episode> <frames>` in `render.txt` on a `claude/` branch
  and pushing it renders the frames on 18 free GitHub machines at once (`.github/workflows/real-render.yml`).
- `xray/prep.py` builds the model file (`body.bin`), which is not kept in the repo.
- The voice comes from `xray/say2.py`; `over.py` draws the captions and joins picture and sound.
