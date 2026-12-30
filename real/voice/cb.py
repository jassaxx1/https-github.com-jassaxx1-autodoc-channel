import torch,sys,json,os,time,torchaudio as ta; torch.set_num_threads(4)
from chatterbox.tts import ChatterboxTTS
M=ChatterboxTTS.from_pretrained('cpu')
def go(jobs):
    for ref,txt,out,ex,cfg,seed in jobs:
        if os.path.exists(out): continue
        t=time.time(); torch.manual_seed(seed); w=M.generate(txt,audio_prompt_path=ref,exaggeration=ex,cfg_weight=cfg,temperature=.8); ta.save(out,w,M.sr); print(out,'%.1fs audio, %.0fs'%(w.shape[1]/M.sr,time.time()-t),flush=True)
if __name__=='__main__': go(json.load(open(sys.argv[1])))
