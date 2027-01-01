# invented voices (Kokoro) as the starting timbre; nobody real is copied
import sys; sys.path.insert(0,'/home/user/https-github.com-jassaxx1-autodoc-channel')
from autodoc import tts,util
for v in('am_fenrir','am_puck','bm_fable','af_bella','bm_george','am_michael'):
    c=util.load_config(); c['tts'].update(kokoro_voice=v,kokoro_speed=1.08,fallback=None); from pathlib import Path
    tts.Narrator(c).say("Okay, so get this! Your stomach is basically a bag of acid. And you just poured champagne into it? Wow. Bold move! Let's see what happens next, because honestly, it gets weird.",Path(f'/tmp/cb/ref_{v}.wav'))
