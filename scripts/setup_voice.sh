#!/usr/bin/env bash
# Installs the lively voice (Chatterbox-Turbo, MIT) in its own Python 3.11: its library versions clash with the bot's.
# About 2 GB of libraries; the models (about 3.3 GB) download on first use.
set -euo pipefail
home="${AUTODOC_CACHE:-$HOME/.cache/autodoc}/chatterbox"
py="$home/venv/bin/python"
if [ -x "$py" ] && "$py" -c "import chatterbox, faster_whisper" 2>/dev/null; then echo "Voice already installed"; exit 0; fi
pip install -q uv
rm -rf "$home/venv"
uv venv -q --python 3.11 "$home/venv"
uv pip install -q -p "$py" torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cpu
uv pip install -q -p "$py" -c "$(dirname "$0")/voice-constraints.txt" chatterbox-tts==0.1.7 faster-whisper==1.2.1 setuptools
"$py" -c "import chatterbox, faster_whisper; print('Voice installed')"
