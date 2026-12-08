#!/usr/bin/env python3
"""Builds a "Would you rather" quiz short (1080x1920, 30 fps) from a content.json.

    python3 build.py jobs            # -> out/jobs.mp4
    python3 build.py jobs --still 5  # write a single frame at t=5s to out/still.png

Needs: cards rendered by `node cards.mjs build/cards`, piper-tts + a voice model in build/voice/.
"""
import json, math, os, subprocess, sys, wave
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, SR = 1080, 1920, 30, 44100
RED, BLUE, GREEN = (214, 8, 8), (24, 112, 214), (60, 255, 60)
FONT = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
FONT_BLACK = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
VOICE = 'en_US-bryce-medium'  # overridable with "voice" in content.json
VOICE_MODEL = os.path.join(ROOT, 'build/voice', VOICE + '.onnx')
VOICE_NAME = VOICE
MUSIC = True  # "music": false in content.json turns the background track off
CARD_W, CARD_H = 900, 525
TOP_CARD_Y, TOP_LABEL_Y = 165, 830
BOT_LABEL_Y, BOT_CARD_Y = 1095, 1240
MID = H // 2


# ---------------------------------------------------------------- helpers
def font(size, black=False):
    return ImageFont.truetype(FONT_BLACK if black else FONT, size)


def clamp01(x):
    return max(0.0, min(1.0, x))


def ease_out_back(x, s=1.7):
    x = clamp01(x) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def ease_out(x):
    return 1 - (1 - clamp01(x)) ** 3


def ease_in(x):
    return clamp01(x) ** 3


# ---------------------------------------------------------------- voice
OMNIVOICE_PRESETS = {  # VoiceStudio archetypes (designed voices)
    'omnivoice:game_host': ('male, middle-aged, moderate pitch', 42),
    'omnivoice:anchor': ('male, middle-aged, moderate pitch, american accent', 42),
}


def omnivoice_batch(lines):
    """lines: [(text, path)]; renders the missing ones in one engine run."""
    todo = [{'text': t, 'out': p} for t, p in lines if not os.path.exists(p)]
    if not todo:
        return
    instruct, seed = OMNIVOICE_PRESETS[VOICE_NAME]
    jf = os.path.join(os.path.dirname(todo[0]['out']), 'jobs.json')
    json.dump(todo, open(jf, 'w'))
    env = dict(os.environ, OV_INSTRUCT=instruct, OV_SEED=str(seed), HF_HUB_DISABLE_XET='1')
    py = os.environ.get('OMNIVOICE_PY', '/tmp/claude-0/s/341284525762/scratchpad/ovenv/bin/python')
    env.setdefault('OMNIVOICE_MODEL', '/tmp/claude-0/s/341284525762/scratchpad/omnivoice-model')
    subprocess.run([py, os.path.join(ROOT, 'omnivoice_tts.py'), jf], check=True, env=env)


def tts(text, path):
    if not os.path.exists(path):
        if VOICE_NAME.startswith('omnivoice:'):
            raise RuntimeError('omnivoice line not pre-rendered: ' + path)
        subprocess.run([sys.executable, '-m', 'piper', '-m', VOICE_MODEL, '-f', path,
                        '--length-scale', '0.8', '--sentence-silence', '0.1'],
                       input=text.encode(), check=True, capture_output=True)
    with wave.open(path) as w:
        sr = w.getframerate()
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    # resample to SR (linear) and trim silence
    if sr != SR:
        n = int(len(a) * SR / sr)
        a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)
    idx = np.where(np.abs(a) > 0.02)[0]
    if len(idx):
        a = a[max(0, idx[0] - 600): idx[-1] + 2000]
    return a / (np.abs(a).max() + 1e-9) * 0.9


# ---------------------------------------------------------------- timeline
def build_timeline(content, vdir):
    os.makedirs(vdir, exist_ok=True)
    segs, voice = [], []  # voice: (t, samples)
    if VOICE_NAME.startswith('omnivoice:'):
        lines = [(content['outro_voice'], f'{vdir}/outro.wav')]
        if content.get('intro_voice'):
            lines.append((content['intro_voice'], f'{vdir}/intro.wav'))
        for i, q in enumerate(content['questions']):
            lines += [(q['a']['say'], f'{vdir}/q{i}a.wav'), (q['b']['say'], f'{vdir}/q{i}b.wav')]
        omnivoice_batch(lines)
    t = 0.0

    if content.get('intro_voice'):
        intro = tts(content['intro_voice'], f'{vdir}/intro.wav')
        voice.append((0.5, intro))
        dur = 0.5 + len(intro) / SR + 0.5
        segs.append(dict(kind='intro', t0=t, t1=t + dur))
        t += dur

    real = [q for q in content['questions'] if q['pct']]
    n_real, k = len(real), 0
    for i, q in enumerate(content['questions']):
        va = tts(q['a']['say'], f'{vdir}/q{i}a.wav')
        vb = tts(q['b']['say'], f'{vdir}/q{i}b.wav')
        s = dict(kind='q', q=q, t0=t)
        s['ta'] = t - 0.2 if t == 0 else t + 0.05
        voice.append((max(0.0, s['ta'] + 0.2), va))
        s['tb'] = s['ta'] + 0.2 + len(va) / SR + 0.3
        voice.append((s['tb'] + 0.2, vb))
        tend_b = s['tb'] + 0.2 + len(vb) / SR
        s['spin'] = tend_b + 0.05          # OR badge spin right after both options are said
        if q['pct']:
            k += 1
            s['num'] = (k, n_real)
            # timing measured from the reference: ticks start ~0.7 s after the voice, 16 ticks
            # 0.2 s apart (3 s), ~0.65 s of silence, then ding + instant reveal, ~2.3 s hold
            s['tc'] = tend_b + 0.6
            s['tr'] = s['tc'] + (CD_DING - CD_FIRST_TICK if os.path.exists(COUNTDOWN_WAV) else TICKS * TICK_GAP + 0.65)
            s['t1'] = s['tr'] + 2.3
        else:
            s['tc'] = s['tr'] = None
            s['t1'] = tend_b + 1.6
        segs.append(s)
        t = s['t1']

    outro = tts(content['outro_voice'], f'{vdir}/outro.wav')
    voice.append((t + 0.3, outro))
    dur = 0.3 + len(outro) / SR + 1.2
    segs.append(dict(kind='outro', t0=t, t1=t + dur))
    t += dur
    return segs, voice, t


# ---------------------------------------------------------------- audio
def adsr_env(n, a=0.005, d=0.2, sr=SR):
    t = np.arange(n) / sr
    return np.minimum(1, t / a) * np.exp(-t / d)


def tone(freq, dur, kind='saw', d=0.25, vol=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    if kind == 'sine':
        x = np.sin(2 * np.pi * freq * t)
    elif kind == 'square':
        x = np.sign(np.sin(2 * np.pi * freq * t)) * 0.6
    else:  # soft saw (few harmonics)
        x = sum(np.sin(2 * np.pi * freq * h * t) / h for h in range(1, 7)) * 0.6
    return (x * adsr_env(n, d=d) * vol).astype(np.float32)


def add(buf, t, x, g=1.0):
    i = int(t * SR)
    if i < 0:
        x, i = x[-i:], 0
    if i >= len(buf) or len(x) == 0:
        return
    x = x[: len(buf) - i]
    buf[i: i + len(x)] += x * g


def music(total):
    rng = np.random.default_rng(4)
    bpm = 116
    beat = 60 / bpm
    buf = np.zeros(int(total * SR) + SR, np.float32)
    # chords (C, Am, F, G) as midi
    prog = [[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]]
    m2f = lambda m: 440 * 2 ** ((m - 69) / 12)
    nb = int(total / beat) + 1
    kick_n = int(0.25 * SR)
    tk = np.arange(kick_n) / SR
    kick = (np.sin(2 * np.pi * (50 + 120 * np.exp(-tk * 30)) * tk) * np.exp(-tk * 9)).astype(np.float32)
    hat = (rng.standard_normal(int(0.05 * SR)) * np.exp(-np.arange(int(0.05 * SR)) / SR * 90)).astype(np.float32)
    hat = np.diff(hat, prepend=0) * 0.5
    snn = int(0.18 * SR)
    snare = (rng.standard_normal(snn) * np.exp(-np.arange(snn) / SR * 22) * 0.6
             + np.sin(2 * np.pi * 190 * np.arange(snn) / SR) * np.exp(-np.arange(snn) / SR * 30) * 0.5).astype(np.float32)
    for b in range(nb):
        t = b * beat
        bar = (b // 4) % 4
        ch = prog[bar]
        add(buf, t, kick, 0.9 if b % 4 in (0, 2) else 0.0)
        if b % 4 in (1, 3):
            add(buf, t, snare, 0.45)
        add(buf, t + beat / 2, hat, 0.25)
        add(buf, t, hat, 0.12)
        # bass: root, octave bounce on offbeat
        add(buf, t, tone(m2f(ch[0] - 24), beat * 0.9, 'sine', d=0.3), 0.5)
        add(buf, t + beat / 2, tone(m2f(ch[0] - 12), beat * 0.45, 'sine', d=0.12), 0.25)
        # plucky chord stabs on offbeats
        for m in ch:
            add(buf, t + beat / 2, tone(m2f(m + 12), beat * 0.5, 'saw', d=0.09), 0.06)
        # little melody every 2 beats
        if b % 2 == 0:
            m = ch[(b // 2) % 3] + 24
            add(buf, t, tone(m2f(m), beat, 'square', d=0.12), 0.035)
    return buf[: int(total * SR)]


TICKS, TICK_GAP = 16, 0.2
# countdown sound taken from the reference video (ticks + ding, music filtered out); synthesized if missing
COUNTDOWN_WAV = os.path.join(ROOT, 'assets', 'countdown.wav')
CD_FIRST_TICK, CD_DING = 0.032, 3.704  # seconds into the clip


def load_wav(path):
    with wave.open(path) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        if w.getnchannels() > 1:
            a = a.reshape(-1, w.getnchannels()).mean(axis=1)
        sr = w.getframerate()
    if sr != SR:
        a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * SR / sr)), np.arange(len(a)), a).astype(np.float32)
    return a / (np.abs(a).max() + 1e-9)


def sfx_tick(alt=False):
    """Clock tick: short click with resonances around 5.2-5.7 kHz (measured from the reference)."""
    rng = np.random.default_rng(7 if alt else 8)
    n = int(0.035 * SR)
    t = np.arange(n) / SR
    click = rng.standard_normal(n) * np.exp(-t * 900)
    sh = 1.06 if alt else 1.0
    res = sum(np.sin(2 * np.pi * f * sh * t + ph) * np.exp(-t * d) * g for f, d, g, ph in
              [(5250, 350, 1, 0), (5740, 420, .6, 1), (2600, 500, .2, 2), (8200, 600, .2, 0)])
    x = click * 0.5 + res
    return (x / np.abs(x).max()).astype(np.float32)


def sfx_ding():
    n = int(1.4 * SR)
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * d) * a for f, d, a in
            [(2643, 3.2, 1), (5284, 7, .3), (6719, 9, .35), (9820, 12, .2)])
    return (x * np.minimum(1, t / 0.002)).astype(np.float32) * 0.6


def sfx_whoosh(dur=0.35, up=True):
    rng = np.random.default_rng(1)
    n = int(dur * SR)
    noise = rng.standard_normal(n).astype(np.float32)
    # moving one-pole lowpass
    cut = np.linspace(0.02, 0.35, n) if up else np.linspace(0.35, 0.02, n)
    y = np.zeros(n, np.float32)
    acc = 0.0
    for i in range(n):
        acc += cut[i] * (noise[i] - acc)
        y[i] = acc
    env = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    return y * env * 0.9


def sfx_pop():
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * (300 + 900 * np.exp(-t * 40)) * t) * np.exp(-t * 30)).astype(np.float32) * 0.6


def mix_audio(segs, voice, total, path):
    n = int(total * SR)
    vbuf = np.zeros(n + SR, np.float32)
    for t, a in voice:
        add(vbuf, t, a)
    fx = np.zeros(n + SR, np.float32)
    whoosh, tick, tick2, ding, pop = sfx_whoosh(), sfx_tick(), sfx_tick(True), sfx_ding(), sfx_pop()
    cd_clip = load_wav(COUNTDOWN_WAV) if os.path.exists(COUNTDOWN_WAV) else None
    for s in segs:
        if s['kind'] == 'q':
            add(fx, s['ta'], whoosh, 0.35)
            add(fx, s['ta'] + 0.25, pop, 0.4)
            add(fx, s['tb'], whoosh, 0.35)
            add(fx, s['tb'] + 0.25, pop, 0.4)
            if s['tc'] is not None:
                if cd_clip is not None:
                    add(fx, s['tc'] - CD_FIRST_TICK, cd_clip, 0.8)
                else:
                    for j in range(TICKS):
                        add(fx, s['tc'] + j * TICK_GAP, tick if j % 2 == 0 else tick2, 0.5)
                    add(fx, s['tr'], ding, 0.75)
            else:
                add(fx, s['tb'] + 0.9, pop, 0.5)
        elif s['kind'] in ('intro', 'outro'):
            add(fx, s['t0'] + 0.05, whoosh, 0.4)
    mus = music(total + 1) if MUSIC else np.zeros(int((total + 1) * SR), np.float32)
    mus = np.pad(mus, (0, max(0, len(vbuf) - len(mus))))[: len(vbuf)]
    # duck music under voice
    env = np.abs(vbuf)
    k = int(0.15 * SR)
    env = np.convolve(env, np.ones(k) / k, mode='same')
    duck = 1 - 0.55 * np.clip(env * 12, 0, 1)
    # music sits low while the clock ticks, like the reference
    for s in segs:
        if s['kind'] == 'q' and s['tc'] is not None:
            i0, i1 = int((s['tc'] - 0.2) * SR), int(s['tr'] * SR)
            ramp = int(0.15 * SR)
            duck[i0:i1] *= 0.35
            duck[i0 - ramp:i0] *= np.linspace(1, 0.35, ramp)
    out = vbuf * 1.0 + fx * 0.8 + mus * 0.22 * duck
    # fade in/out, normalize
    f = int(0.4 * SR)
    out[:f] *= np.linspace(0, 1, f)
    out = out[:n]
    out[-int(1.0 * SR):] *= np.linspace(1, 0, int(1.0 * SR))
    out = np.tanh(out * 1.1) / np.tanh(1.1)
    out = out / (np.abs(out).max() + 1e-9) * 0.95
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())


# ---------------------------------------------------------------- graphics
_cache = {}
PHOTO_MAX_H = 610
PHOTO_FOCUS_Y = {}  # per-photo vertical crop position (0 = top, 1 = bottom)


def card(name):
    """Card with white rounded border and soft shadow, RGBA."""
    if name in _cache:
        return _cache[name]
    photo = next((os.path.join(ROOT, 'photos', f'{name}.{ext}') for ext in ('png', 'jpg')
                  if os.path.exists(os.path.join(ROOT, 'photos', f'{name}.{ext}'))), None)
    if photo:  # real picture: keep its shape (up to 900 wide x 610 tall), cover-crop if wider
        img = Image.open(photo).convert('RGB')
        ch = PHOTO_MAX_H
        cwid = min(CARD_W, round(ch * img.width / img.height))
        sc = max(cwid / img.width, ch / img.height)
        img = img.resize((math.ceil(img.width * sc), math.ceil(img.height * sc)), Image.LANCZOS)
        x0 = (img.width - cwid) // 2
        y0 = int((img.height - ch) * PHOTO_FOCUS_Y.get(name, 0.4))
        img = img.crop((x0, y0, x0 + cwid, y0 + ch))
        img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
    else:
        img = Image.open(os.path.join(ROOT, 'build/cards', f'{name}.png')).convert('RGB').resize((CARD_W, CARD_H), Image.LANCZOS)
    iw, ih = img.size
    pad, b, r = 40, 10, 34
    cw, chh = iw + 2 * b, ih + 2 * b
    out = Image.new('RGBA', (cw + 2 * pad, chh + 2 * pad), (0, 0, 0, 0))
    sh = Image.new('L', out.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 14, pad + cw, pad + chh + 14], r, fill=120)
    sh = sh.filter(ImageFilter.GaussianBlur(16))
    out.paste((0, 0, 0, 255), (0, 0), sh)
    frame = Image.new('RGBA', (cw, chh), (0, 0, 0, 0))
    ImageDraw.Draw(frame).rounded_rectangle([0, 0, cw - 1, chh - 1], r, fill=(255, 255, 255, 255))
    m = Image.new('L', (iw, ih), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, iw - 1, ih - 1], r - b, fill=255)
    frame.paste(img, (b, b), m)
    out.alpha_composite(frame, (pad, pad))
    _cache[name] = (out, pad + b)
    return _cache[name]


def text_img(s, size, fill=(255, 255, 255), stroke=9, black=False, maxw=1000):
    key = ('t', s, size, fill, stroke, black)
    if key in _cache:
        return _cache[key]
    f = font(size, black)
    while f.getlength(s) > maxw and size > 40:
        size -= 4
        f = font(size, black)
    bb = f.getbbox(s, stroke_width=stroke)
    im = Image.new('RGBA', (bb[2] - bb[0] + 20, bb[3] - bb[1] + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # drop shadow
    d.text((10 - bb[0] + 5, 10 - bb[1] + 8), s, font=f, fill=(0, 0, 0, 150), stroke_width=stroke, stroke_fill=(0, 0, 0, 150))
    d.text((10 - bb[0], 10 - bb[1]), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
    _cache[key] = im
    return im


def paste_center(base, im, cx, cy, scale=1.0, alpha=1.0, angle=0.0):
    if scale <= 0.01 or alpha <= 0.01:
        return
    if abs(scale - 1) > 1e-3:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if angle:
        im = im.rotate(angle, resample=Image.BICUBIC, expand=True)
    if alpha < 1:
        a = im.getchannel('A').point(lambda v: int(v * alpha))
        im = im.copy(); im.putalpha(a)
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def background():
    if 'bg' in _cache:
        return _cache['bg']
    bg = Image.new('RGBA', (W, H), RED + (255,))
    d = ImageDraw.Draw(bg)
    d.rectangle([0, MID, W, H], fill=BLUE + (255,))
    # subtle radial light
    glow = Image.new('L', (W, H), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-300, -200, W + 300, MID + 100], fill=40)
    gd.ellipse([-300, MID - 100, W + 300, H + 200], fill=40)
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    bg.paste((255, 255, 255, 255), (0, 0), glow.point(lambda v: v // 2))
    d.rectangle([0, MID - 7, W, MID + 7], fill=(10, 10, 10, 255))
    _cache['bg'] = bg
    return bg


SPIN_DUR = 0.35  # measured from the reference (7.93-8.27 s)


def ease_in_out(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def or_badge(base, t_since=None, countdown=None, ring=None, pulse=0.0, spin=None):
    cx, cy, r = W // 2, MID, 86
    s = 1 + 0.12 * pulse
    rr = int(r * s)
    layer = Image.new('RGBA', (2 * rr + 40, 2 * rr + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    c = rr + 20
    d.ellipse([c - rr, c - rr, c + rr, c + rr], fill=(8, 8, 8, 255))
    if ring is not None:  # remaining fraction of countdown ring
        d.arc([c - rr + 8, c - rr + 8, c + rr - 8, c + rr - 8], -90, -90 + 360 * ring, fill=(255, 214, 0, 255), width=12)
    label = 'OR' if countdown is None else str(countdown)
    f = font(int((64 if countdown is None else 90) * s), black=True)
    d.text((c, c + 2), label, font=f, fill=(255, 255, 255), anchor='mm')
    if spin is not None and 0 < spin < 1:
        # like the reference: the badge orbits the screen once around a vertical axis -
        # swings off left, passes behind (mirrored), comes back in from the right
        th = 2 * math.pi * ease_in_out(spin)
        x = cx - 0.62 * W * math.sin(th)
        sx = math.cos(th)
        w = max(2, int(layer.width * abs(sx)))
        layer = layer.resize((w, layer.height), Image.BILINEAR)
        if sx < 0:
            layer = layer.transpose(Image.FLIP_LEFT_RIGHT)
        speed = abs(math.cos(th)) * (1 - abs(2 * spin - 1)) * 2  # blur while moving fast
        if speed > 0.2:
            layer = layer.filter(ImageFilter.BoxBlur(int(3 * speed)))
        base.alpha_composite(layer, (int(x - layer.width / 2), cy - c))
        return
    base.alpha_composite(layer, (cx - c, cy - c))


def pill(base, s, cy, alpha=1.0):
    f = font(40, black=True)
    w = int(f.getlength(s)) + 60
    layer = Image.new('RGBA', (w, 70), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([0, 0, w - 1, 69], 35, fill=(0, 0, 0, int(150 * alpha)))
    d.text((w / 2, 36), s, font=f, fill=(255, 255, 255, int(255 * alpha)), anchor='mm')
    base.alpha_composite(layer, ((W - w) // 2, cy - 35))


def draw_card(base, name, cy, t_in, t, from_left, t_out=None):
    """slide in from side with overshoot, gentle Ken Burns zoom while on screen."""
    im, inset = card(name)
    p = ease_out_back((t - t_in) / 0.45, 1.2)
    if t < t_in:
        return
    x0 = -W if from_left else 2 * W
    cx = x0 + (W / 2 - x0) * p
    scale = 1 + 0.025 * math.sin(min(t - t_in, 8) * 0.35)
    if t_out is not None and t > t_out:
        q = ease_in((t - t_out) / 0.3)
        cx = W / 2 + (-W if from_left else W) * 1.2 * q
    paste_center(base, im, cx, cy, scale)


def label_pop(base, s, cy, t_in, t, size=92, fill=(255, 255, 255), t_out=None):
    if t < t_in:
        return
    p = ease_out_back((t - t_in) / 0.3, 2.2)
    a = 1.0
    if t_out is not None and t > t_out:
        a = 1 - clamp01((t - t_out) / 0.15)
    paste_center(base, text_img(s, size, fill), W / 2, cy, max(0.01, p), a)


def frame_q(s, t):
    base = background().copy()
    q = s['q']
    t_out = s['t1'] - 0.3
    top_cy = TOP_CARD_Y + CARD_H // 2 + 10
    bot_cy = BOT_CARD_Y + CARD_H // 2 + 10
    draw_card(base, q['a']['card'], top_cy, s['ta'], t, True, t_out)
    draw_card(base, q['b']['card'], bot_cy, s['tb'], t, False, t_out)
    if 'num' in s:
        k, n = s['num']
        pill(base, f'JOB {k}/{n}', 78, clamp01((t - s['t0']) / 0.3) * (1 - clamp01((t - t_out) / 0.3)))

    tr = s['tr']
    if tr is None or t < tr:
        label_pop(base, q['a']['label'], TOP_LABEL_Y, s['ta'] + 0.15, t, t_out=t_out)
        label_pop(base, q['b']['label'], BOT_LABEL_Y, s['tb'] + 0.15, t, t_out=t_out)
    else:
        pa, pb = q['pct']
        win_a = pa > pb
        for pct, cy, win in ((pa, TOP_LABEL_Y, win_a), (pb, BOT_LABEL_Y, not win_a)):
            # like the reference: the labels switch straight to the final numbers, winner in green
            a = 1 - clamp01((t - t_out) / 0.15)
            paste_center(base, text_img(f'{pct}%', 120, GREEN if win else (255, 255, 255), stroke=10, black=True),
                         W / 2, cy, 1.0, a)

    # OR badge / countdown
    tc = s['tc']
    # the reference shows no countdown graphic: the badge spins once after both options,
    # then holds still while the clock ticks
    tc, tr = s['tc'], s['tr']
    if tc is not None and tc <= t < tr:
        # 3-2-1 inside the OR circle while the clock ticks (one number per second of ticks);
        # each number pops in, and the badge shows OR again for the reveal
        k = min(2, int((t - tc) / 1.0))
        pop = max(0.0, 1 - ((t - tc) - k) / 0.25)
        or_badge(base, countdown=3 - k, pulse=pop)
    else:
        or_badge(base, spin=(t - s['spin']) / SPIN_DUR)

    # "like" gag: thumbs bounce + finger tap ring
    if tr is None and q['b']['card'] == 'like' and t > s['tb'] + 0.9:
        u = t - (s['tb'] + 0.9)
        rr = int(60 + 260 * clamp01(u / 0.6))
        a = int(200 * (1 - clamp01(u / 0.6)))
        ring = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(ring).ellipse([W / 2 - rr, bot_cy - rr, W / 2 + rr, bot_cy + rr], outline=(255, 255, 255, a), width=14)
        base.alpha_composite(ring)
    return base


def frame_intro(s, t):
    base = background().copy()
    u = t - s['t0']
    or_badge(base, pulse=max(0, 1 - abs(u - 0.4) / 0.25))
    paste_center(base, text_img('WOULD YOU', 150, stroke=12, black=True), W / 2, 560, ease_out_back(u / 0.4, 2), 1, -4)
    paste_center(base, text_img('RATHER?', 190, (255, 230, 0), stroke=13, black=True), W / 2, 740, ease_out_back((u - 0.25) / 0.4, 2), 1, -4)
    paste_center(base, text_img('JOB', 170, stroke=12, black=True), W / 2, 1200, ease_out_back((u - 0.7) / 0.4, 2), 1, 3)
    paste_center(base, text_img('EDITION', 170, GREEN, stroke=12, black=True), W / 2, 1390, ease_out_back((u - 0.9) / 0.4, 2), 1, 3)
    # little floating cards
    names = ['doctor', 'astronaut', 'chef', 'pilot']
    for i, nm in enumerate(names):
        im, _ = card(nm)
        small = _cache.get(('small', nm))
        if small is None:
            small = im.resize((im.width // 3, im.height // 3), Image.LANCZOS)
            _cache[('small', nm)] = small
        cx = [200, 880, 200, 880][i]
        cy = [210, 210, 1720, 1720][i] + 12 * math.sin(u * 2 + i)
        paste_center(base, small, cx, cy, ease_out_back((u - 1.1 - i * 0.1) / 0.4), 1, [-8, 8, 8, -8][i])
    end = s['t1'] - 0.25
    if t > end:
        a = clamp01((t - end) / 0.25)
        base.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(255 * a))))
    return base


def frame_outro(s, t):
    base = background().copy()
    u = t - s['t0']
    or_badge(base, pulse=0.5 + 0.5 * math.sin(u * 6))
    paste_center(base, text_img('WHICH JOB', 130, stroke=11, black=True), W / 2, 560, ease_out_back(u / 0.4, 2))
    paste_center(base, text_img('DID YOU PICK?', 130, (255, 230, 0), stroke=11, black=True), W / 2, 720, ease_out_back((u - 0.2) / 0.4, 2))
    paste_center(base, text_img('COMMENT BELOW', 110, stroke=10, black=True), W / 2, 1200, ease_out_back((u - 0.6) / 0.4, 2))
    bob = 1 + 0.06 * math.sin(u * 5)
    paste_center(base, text_img('FOLLOW FOR PART 2', 96, GREEN, stroke=10, black=True), W / 2, 1360, ease_out_back((u - 0.9) / 0.4, 2) * bob)
    # down arrow
    ay = 1530 + 20 * math.sin(u * 6)
    if u > 1.1:
        arrow = Image.new('RGBA', (220, 200), (0, 0, 0, 0))
        ImageDraw.Draw(arrow).polygon([(70, 0), (150, 0), (150, 90), (210, 90), (110, 195), (10, 90), (70, 90)], fill=(255, 255, 255), outline=(0, 0, 0), width=8)
        paste_center(base, arrow, W / 2, ay, ease_out_back((u - 1.1) / 0.4))
    return base


SEGS = None


def render_frame(fi):
    t = fi / FPS
    for s in SEGS:
        if s['t0'] <= t < s['t1'] or s is SEGS[-1]:
            fn = {'intro': frame_intro, 'q': frame_q, 'outro': frame_outro}[s['kind']]
            return fn(s, t).convert('RGB').tobytes()


def init_worker(segs):
    global SEGS
    SEGS = segs


def main():
    global SEGS
    name = sys.argv[1] if len(sys.argv) > 1 else 'jobs'
    content = json.load(open(os.path.join(ROOT, name, 'content.json')))
    os.makedirs(os.path.join(ROOT, 'out'), exist_ok=True)
    global VOICE_MODEL, VOICE_NAME, MUSIC
    MUSIC = content.get('music', True)
    voice_name = content.get('voice', VOICE)
    VOICE_NAME = voice_name
    VOICE_MODEL = os.path.join(ROOT, 'build/voice', voice_name + '.onnx')
    segs, voice, total = build_timeline(content, os.path.join(ROOT, 'build/voice', name, voice_name.replace(':', '_')))
    SEGS = segs
    print(f'total duration {total:.2f}s, {len(segs)} segments')
    if '--still' in sys.argv:
        t = float(sys.argv[sys.argv.index('--still') + 1])
        Image.frombytes('RGB', (W, H), render_frame(int(t * FPS))).save(os.path.join(ROOT, 'out/still.png'))
        return
    wav = os.path.join(ROOT, 'build', f'{name}.wav')
    mix_audio(segs, voice, total, wav)
    out = os.path.join(ROOT, 'out', f'{name}.mp4')
    nframes = int(total * FPS)
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                           '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p',
                           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    with Pool(4, initializer=init_worker, initargs=(segs,)) as pool:
        for i, buf in enumerate(pool.imap(render_frame, range(nframes), chunksize=8)):
            ff.stdin.write(buf)
            if i % 150 == 0:
                print(f'frame {i}/{nframes}', flush=True)
    ff.stdin.close()
    ff.wait()
    print('wrote', out)


if __name__ == '__main__':
    main()
