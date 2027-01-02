# Realistic 3D body Shorts

Lifelike organs, path-traced in Blender Cycles (free; `pip install bpy`). No faces, no see-through x-ray body.
To show the inside of an organ, cut it open (`s_cut` in `sets.py`), or go inside it (`s_tunnel`, `s_villi`).

Model: BodyParts3D, © The Database Center for Life Science, licensed under CC Attribution 4.0 International,
from the npm package `@dagno/anatomy-model`. Keep that credit in every description.

Wrapped and polar plunge also use heart, vessel and airway shapes from `open-anatomy-3d`; those descriptions also need its credit.

- `lib.py`: tissue, glass, lights, camera. `sets.py`, `sets2.py`: the sets. `ep_<name>.py`: one Short's shots (one per spoken line) and headlines.
- `voice/`: the scripts (`lines.py`), the narrator (Chatterbox, free, about 5x real time on CPU) and `mix.py`, which picks the
  best take of each line, sets the timing and adds music and sounds. The timing in `sound/<name>.json` drives the picture.
- `python run.py <name> look [shots]` renders one check frame per shot; `python run.py <name> <part> <parts>` renders a share of the film.
- A full Short takes over a day on one 4-core machine. Writing `<name> <folder in ready/>` in `render.txt` on a `claude/` branch
  and pushing it renders on 16 free GitHub machines, joins picture and sound with `over.py`, and saves the video in `ready/`.
- `xray/prep.py` and `anatomy2.mjs` build the model files, which are not kept in the repo.
- Change the script or voice only before the render: a new voice means new timing, so every frame has to be made again.
- Free GPU instead of the 16 machines: `SPP=18 python kaggle/real_push.py <kaggle user> <name> part 0 2` and `... part 1 2` start two private
  Kaggle kernels (2 GPUs each); `python kaggle/kaggle_run.py output <user> mebodyo-<name>-film-0 <folder>` fetches `f.zip`. They can wait 15 minutes in the queue. About 36 s a frame on each GPU at 1080p and SPP=18, and a kernel stops after 170 minutes: when frames are missing, run the same two commands again with `FROM=<number of the first missing frame>` and join both sets of frames.
  Then join with `over.py`. `... look 0 1 2` renders one check frame per line. Only sets that use the BodyParts3D model work there for now.
