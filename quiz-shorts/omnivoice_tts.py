#!/usr/bin/env python3
"""Render lines with VoiceStudio's OmniVoice engine (voice design, no cloning).
Run with the Python env that has torch + the voicestudio repo:
    python omnivoice_tts.py <jobs.json>      # jobs.json: [{"text": ..., "out": ...}, ...]
Env: VOICESTUDIO_REPO, OMNIVOICE_MODEL, OV_INSTRUCT, OV_SEED
"""
import json, os, sys
import soundfile as sf
import torch

sys.path.insert(0, os.environ.get('VOICESTUDIO_REPO', '/home/user/debpalash/voicestudio'))
from omnivoice.models.omnivoice import OmniVoice

jobs = json.load(open(sys.argv[1]))
model = OmniVoice.from_pretrained(os.environ.get('OMNIVOICE_MODEL', 'k2-fsa/OmniVoice'), device_map='cpu',
                                  dtype=torch.float32, allow_tokenizer_fallback=True)
sr = getattr(model, 'sampling_rate', None) or 24000
for j in jobs:
    a = model.generate(text=j['text'], language='English', instruct=j.get('instruct') or os.environ.get('OV_INSTRUCT', 'male, middle-aged, moderate pitch'),
                       num_step=32, guidance_scale=2.0, seed=int(j.get('seed', os.environ.get('OV_SEED', '42'))))[0]
    a = (a.detach().cpu().numpy() if hasattr(a, 'detach') else a).squeeze()
    sf.write(j['out'], a, sr, subtype='PCM_16')
    print('voiced', j['out'], round(len(a) / sr, 2), flush=True)
