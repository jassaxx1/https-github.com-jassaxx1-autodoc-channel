"""Kaggle GPU job for MEBODYO's "real" look: a photoreal image and a short AI video clip per scene.

Bundled into /kaggle/working/src: shots.json  {"shots": [{"id": "s00", "image": "...", "motion": "...", "clip": true}]}
Outputs in /kaggle/working: key_<id>.jpg (every shot), clip_<id>.mp4 (shots with "clip": true), log.txt

  main:    keyframes with RealVisXL V4.0 (photoreal SDXL) -> Wan prompt embeddings on the CPU
  workers: python script.py --worker K  (K = 0/1, one per T4) animate their half of the clips with
           Wan 2.2 TI2V-5B: latents first, then free the GPU and decode with the VAE on the GPU.
Adapted from the kids channel's job (kids-cartoon-channel/kaggle/mango_video/run.py).
Models: RealVisXL V4.0 / SDXL base 1.0 (Open RAIL++-M), Wan 2.2 TI2V-5B (Apache 2.0).
"""
import gc
import json
import os
import subprocess
import sys
import time
import traceback

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
T0 = time.time()
OUT = "/kaggle/working"
SRC = "/kaggle/working/src"
TMP = "/kaggle/temp"
os.makedirs(TMP, exist_ok=True)
WORKER = int(sys.argv[sys.argv.index("--worker") + 1]) if "--worker" in sys.argv else None
MODE = "worker" if WORKER is not None else ("keys" if "--keys" in sys.argv else
                                            "embed" if "--embed" in sys.argv else "main")
LOG = open(os.path.join(OUT, "log.txt" if WORKER is None else f"log_worker{WORKER}.txt"), "a")


def log(*a):
    msg = "[%5.0fs] " % (time.time() - T0) + " ".join(str(x) for x in a)
    print(msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


STYLE = ("photorealistic 3D render, cinematic product-shot lighting, dark moody studio background, "
         "shallow depth of field, highly detailed, sharp focus")
NEG = ("cartoon, illustration, drawing, anime, text, letters, watermark, logo, face, deformed hands, "
       "extra fingers, blurry, lowres, oversaturated, ugly")
VNEG = NEG + ", jittery, morphing, distorted, flicker, camera shake, fast motion, out of frame"
CAM = "slow smooth subtle motion, the camera slowly pushes in, cinematic"
W, H, FRAMES = 480, 832, 57   # multiples of 32; 57 frames = 2.4 s at 24 fps (scenes are short)
MID = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"

SHOTS = json.load(open(os.path.join(SRC, "shots.json")))["shots"]
CLIPS = [s for s in SHOTS if s.get("clip")]

import torch  # noqa: E402


def key_path(shot):
    return os.path.join(OUT, f"key_{shot['id']}.jpg")


# ================================================================ worker: animate clips on one GPU
if WORKER is not None:
    try:
        dev = f"cuda:{WORKER}"
        if WORKER == 1:  # stagger loading so both workers don't hold the weights in RAM at once
            while not os.path.exists(os.path.join(TMP, "w0_ready")):
                time.sleep(10)
        from diffusers import AutoencoderKLWan, WanImageToVideoPipeline
        from diffusers.utils import export_to_video, load_image
        vae = AutoencoderKLWan.from_pretrained(MID, subfolder="vae", torch_dtype=torch.float32)
        vp = WanImageToVideoPipeline.from_pretrained(MID, vae=vae, text_encoder=None, torch_dtype=torch.float16)
        try:
            vp.transformer.to(dev)
            gc.collect()
        finally:  # even on failure, so worker 1 never waits forever
            open(os.path.join(TMP, f"w{WORKER}_ready"), "w").write("1")
        vae.enable_tiling()
        _enc = vae.encode

        def enc_cpu(x, *a, **k):  # only the first frame is encoded, so the CPU is fine here
            out = _enc(x.to("cpu", torch.float32), *a, **k)
            dist = out.latent_dist if hasattr(out, "latent_dist") else out[0]
            for n in ("parameters", "mean", "logvar", "std", "var"):
                if torch.is_tensor(getattr(dist, n, None)):
                    setattr(dist, n, getattr(dist, n).to(dev))
            return out

        vae.encode = enc_cpu
        emb = torch.load(os.path.join(TMP, "embeds.pt"))
        log("worker", WORKER, "ready on", dev)
        mine = [s for i, s in enumerate(CLIPS) if i % 2 == WORKER and os.path.exists(key_path(s))]
        for shot in mine:   # pass 1: latents only
            t = time.time()
            img = load_image(key_path(shot)).convert("RGB").resize((W, H))
            lat = vp(image=img, prompt_embeds=emb[shot["id"]].to(dev),
                     negative_prompt_embeds=emb["__neg__"].to(dev), output_type="latent",
                     width=W, height=H, num_frames=FRAMES, num_inference_steps=25, guidance_scale=5.0,
                     generator=torch.Generator("cpu").manual_seed(7)).frames
            torch.save(lat.cpu(), os.path.join(TMP, f"lat_{shot['id']}.pt"))
            log("latent", shot["id"], "%.0fs" % (time.time() - t))
        vae.encode = _enc   # pass 2: free the GPU, decode on the GPU
        del vp
        gc.collect()
        torch.cuda.empty_cache()
        vae.to(dev)
        mean = torch.tensor(vae.config.latents_mean).view(1, vae.config.z_dim, 1, 1, 1).to(dev)
        std = torch.tensor(vae.config.latents_std).view(1, vae.config.z_dim, 1, 1, 1).to(dev)
        from diffusers.video_processor import VideoProcessor
        vproc = VideoProcessor(vae_scale_factor=16)
        for shot in mine:
            t = time.time()
            z = torch.load(os.path.join(TMP, f"lat_{shot['id']}.pt")).to(dev, torch.float32)
            with torch.no_grad():
                video = vae.decode(z * std + mean, return_dict=False)[0]
            frames = vproc.postprocess_video(video, output_type="np")[0]
            export_to_video(frames, os.path.join(OUT, f"clip_{shot['id']}.mp4"), fps=24)
            log("clip", shot["id"], "%.0fs" % (time.time() - t))
    except Exception:
        log("worker failed\n" + traceback.format_exc())
    sys.exit(0)

# ================================================================ main: each step in its own process
if MODE == "main":
    r = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True)
    log("gpus", r.stdout.strip().replace("\n", " | "), "shots", len(SHOTS), "clips", len(CLIPS))
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "ftfy"])
    script = os.path.abspath(sys.argv[0])
    subprocess.run([sys.executable, script, "--keys"])
    if CLIPS:
        subprocess.run([sys.executable, script, "--embed"])
        n_gpu = r.stdout.count("GPU ")
        procs = [subprocess.Popen([sys.executable, script, "--worker", str(k)]) for k in range(max(1, min(2, n_gpu)))]
        for p in procs:
            p.wait()
    log("finished:", sorted(f for f in os.listdir(OUT) if f.startswith(("key_", "clip_"))))
    sys.exit(0)


def make_keyframes():
    from diffusers import StableDiffusionXLPipeline
    pipe = None
    for mid in ("SG161222/RealVisXL_V4.0", "stabilityai/stable-diffusion-xl-base-1.0"):
        try:
            pipe = StableDiffusionXLPipeline.from_pretrained(mid, torch_dtype=torch.float16, use_safetensors=True)
            log("image model", mid)
            break
        except Exception as e:  # noqa: BLE001
            log("could not load", mid, str(e)[:200])
    pipe.to("cuda:0")
    pipe.vae.enable_slicing()
    for n, shot in enumerate(SHOTS):
        img = pipe(prompt=f"{shot['image']}, {STYLE}", negative_prompt=NEG, width=768, height=1344,
                   num_inference_steps=28, guidance_scale=5.5,
                   generator=torch.Generator("cuda:0").manual_seed(100 + n)).images[0]
        img.save(key_path(shot), quality=93)
        log("keyframe", shot["id"])


def make_embeddings():
    from transformers import AutoTokenizer, UMT5EncoderModel
    tok = AutoTokenizer.from_pretrained(MID, subfolder="tokenizer")
    te = UMT5EncoderModel.from_pretrained(MID, subfolder="text_encoder", torch_dtype=torch.bfloat16)

    @torch.no_grad()
    def embed(text):
        ids = tok([text], padding="max_length", max_length=512, truncation=True, return_tensors="pt")
        h = te(ids.input_ids, ids.attention_mask).last_hidden_state
        h[:, int(ids.attention_mask.sum()):] = 0
        return h.to(torch.float16)

    emb = {"__neg__": embed(VNEG)}
    for shot in CLIPS:
        emb[shot["id"]] = embed(f"{shot.get('motion') or 'gentle natural movement'}. {shot['image']}. {CAM}, {STYLE}")
    torch.save(emb, os.path.join(TMP, "embeds.pt"))
    log("prompts encoded", len(emb))


try:
    if MODE == "keys":
        make_keyframes()
    elif MODE == "embed":
        make_embeddings()
except Exception:
    log(MODE, "failed\n" + traceback.format_exc())
