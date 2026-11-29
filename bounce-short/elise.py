"""Für Elise (Beethoven, public domain) played by the plate.

Every pitch owns a ring group (low notes in the centre, high notes at the edge). A ring
lands exactly when its note sounds; between notes it flies a single arc (short gap =
tiny hop, long gap = tall slow arc). Final A-minor chord: every ring lands together.
"""
import numpy as np
import choreo as C

S16 = 0.165                     # one 16th note (s)
BAR = 6                         # 3/8 time = six 16ths
LAUNCH = 0.35                   # plate throws everything at the start
START = 1.0                     # time of bar 0 pos 0 (pickup sits just before)
HMAX = 3.4
TAU = 0.9
CAP = 2.6                       # longest single arc; longer waits rest on the plate

NN = {"E2": 40, "G2": 43, "A2": 45, "C3": 48, "E3": 52, "G3": 55, "G#3": 56, "A3": 57, "B3": 59,
      "C4": 60, "E4": 64, "F4": 65, "G4": 67, "G#4": 68, "A4": 69, "B4": 71, "C5": 72, "D5": 74,
      "D#5": 75, "E5": 76, "F5": 77, "E6": 88}

# bar = (right-hand {pos: note}, left-hand {pos: note})
LH_A = {0: "A2", 1: "E3", 2: "A3"}
LH_E = {0: "E2", 1: "E3", 2: "G#3"}
BARS = {
    "pick": ({4: "E5", 5: "D#5"}, {}),
    "A1": ({0: "E5", 1: "D#5", 2: "E5", 3: "B4", 4: "D5", 5: "C5"}, {}),
    "A2": ({0: "A4", 3: "C4", 4: "E4", 5: "A4"}, LH_A),
    "A3": ({0: "B4", 3: "E4", 4: "G#4", 5: "B4"}, LH_E),
    "A4": ({0: "C5", 3: "E4", 4: "E5", 5: "D#5"}, LH_A),
    "A7": ({0: "B4", 3: "E4", 4: "C5", 5: "B4"}, LH_E),
    "A8a": ({0: "A4", 4: "E5", 5: "D#5"}, LH_A),
    "A8b": ({0: "A4", 3: "B4", 4: "C5", 5: "D5"}, LH_A),
    "B1": ({0: "E5", 3: "G4", 4: "F5", 5: "E5"}, {0: "C3", 1: "G3", 2: "C4"}),
    "B2": ({0: "D5", 3: "F4", 4: "E5", 5: "D5"}, {0: "G2", 1: "G3", 2: "B3"}),
    "B3": ({0: "C5", 3: "E4", 4: "D5", 5: "C5"}, LH_A),
    "B4": ({0: "B4", 3: "E4", 4: "E5", 5: "E4"}, {0: "E2", 1: "E3"}),
    "B5": ({0: "E5", 2: "E6", 3: "D#5", 4: "E5", 5: "D#5"}, {}),
    "B6": ({0: "E5", 1: "D#5", 2: "E5", 3: "D#5", 4: "E5", 5: "D#5"}, {}),
}
THEME = ["A1", "A2", "A3", "A4", "A1", "A2", "A7"]
FORM = ["pick"] + THEME + ["A8a"] + THEME + ["A8b", "B1", "B2", "B3", "B4", "B5", "B6"] + THEME
FINAL_CHORD = ["A2", "E3", "A3", "C4", "E4", "A4"]


def build_events():
    """(time, midi, velocity) with a gentle ritardando over the last two bars."""
    ev = []
    t_bar = START - BAR * S16  # pickup bar starts one bar early
    nb = len(FORM)
    for bi, name in enumerate(FORM):
        stretch = 1.0 + (0.25 if bi == nb - 2 else 0) + (0.55 if bi == nb - 1 else 0)
        rh, lh = BARS[name]
        for pos, n in rh.items():
            ev.append((t_bar + pos * S16 * stretch, NN[n], 1.0))
        for pos, n in lh.items():
            ev.append((t_bar + pos * S16 * stretch, NN[n], 0.5))
        t_bar += BAR * S16 * stretch
    t_final = t_bar + 0.12
    for n in FINAL_CHORD:
        ev.append((t_final, NN[n], 1.25))
    ev.sort()
    return ev, t_final


EVENTS, T_FINAL = build_events()
PITCHES = sorted({m for _, m, _ in EVENTS})
NP = len(PITCHES)
RING_PITCH = np.array([PITCHES[int(round(k * (NP - 1) / (C.K - 1)))] for k in range(C.K)])
BALL_PITCH = RING_PITCH[C.RING]
# landing list per pitch (+ every ring lands on the final chord)
LANDINGS = {}
for p in PITCHES:
    ts = sorted({round(t, 5) for t, m, _ in EVENTS if m == p} | {round(T_FINAL, 5)})
    LANDINGS[p] = np.array(ts)
POST = [0.5, 0.25, 0.125, 0.0625]    # dying synced hops after the final chord
DURATION = T_FINAL + sum(POST) + 1.6
NFRAMES = int(round(DURATION * C.FPS))


def arc_h(G):
    return HMAX * (1 - np.exp(-G / TAU))


def _ring_state(p, t):
    """height above rest and time since last landing for pitch group p."""
    L = LANDINGS[p]
    if t < LAUNCH:
        return 0.0, 9.0
    if t >= T_FINAL:
        tau = t - T_FINAL; s = 0.0
        for k, d in enumerate(POST):
            if tau < s + d:
                x = tau - s
                return 4 * HMAX * 0.35 * (0.5 ** k) * x * (d - x) / d ** 2 * (d / 0.5), tau
            s += d
        return 0.0, tau
    i = np.searchsorted(L, t, side="right")
    a = LAUNCH if i == 0 else L[i - 1]
    b = L[i]
    since = 9.0 if i == 0 else t - a
    G = b - a
    if G > CAP:
        a = b - CAP; G = CAP
        if t < a:
            return 0.0, since
    x = t - a
    return 4 * arc_h(G) * x * (G - x) / G ** 2, since


def ring_states(t):
    h = {}; s = {}
    for p in PITCHES:
        h[p], s[p] = _ring_state(p, t)
    return h, s


def heights(t):
    h, _ = ring_states(t)
    return np.array([h[p] for p in BALL_PITCH]), -1


def plate_offset(t):
    y = 0.0
    for t0, amp in ((LAUNCH, 0.05), (T_FINAL, 0.09)):
        tau = t - t0
        if -0.09 < tau < 0:
            x = (tau + 0.09) / 0.09; y -= amp * x * x * (3 - 2 * x)
        elif 0 <= tau < 0.6:
            y += amp * np.exp(-tau * 14) * np.cos(tau * 45)
    return y


def make_audio(out_path):
    import wave, sounds
    from scipy.signal import fftconvolve, butter, sosfilt
    SR = 44100
    LEN = int(DURATION * SR)
    rng = np.random.default_rng(5)
    L = np.zeros(LEN + 2 * SR); R = np.zeros_like(L)
    click = rng.normal(0, 1, int(0.01 * SR))
    click = sosfilt(butter(2, [2500, 9000], "bandpass", fs=SR, output="sos"), click) * np.exp(-np.arange(len(click)) / (0.0016 * SR))
    for t, m, v in EVENTS:
        s = sounds.marimba(m) * v * (0.8 if m >= 84 else 1.0)
        i = int(t * SR)
        pan = np.clip((m - 64) / 30, -0.7, 0.7)
        gl, gr = np.sqrt((1 - pan) / 2), np.sqrt((1 + pan) / 2)
        L[i:i + len(s)] += s * gl; R[i:i + len(s)] += s * gr
        L[i:i + len(click)] += 0.25 * v * click * gl; R[i:i + len(click)] += 0.25 * v * click * gr
    # final impact + dying taps
    bt = np.arange(int(2.0 * SR)) / SR
    boom = np.sin(2 * np.pi * np.cumsum(38 + 50 * np.exp(-bt / 0.07)) / SR) * np.exp(-bt / 0.8) * 0.9
    i = int(T_FINAL * SR); L[i:i + len(bt)] += boom; R[i:i + len(bt)] += boom
    s0 = T_FINAL
    for k, d in enumerate(POST):
        s0 += d; i = int(s0 * SR)
        for m in (57, 64, 69):
            s = sounds.marimba(m) * 0.35 * 0.55 ** k
            L[i:i + len(s)] += s; R[i:i + len(s)] += s
    mix = np.stack([L, R])[:, :LEN]
    ir_t = np.arange(int(2.0 * SR)) / SR
    ir = np.stack([rng.normal(0, 1, len(ir_t)), rng.normal(0, 1, len(ir_t))]) * np.exp(-ir_t / 0.5)
    ir = sosfilt(butter(1, 5000, "lowpass", fs=SR, output="sos"), ir)
    ir /= np.sqrt((ir ** 2).sum(axis=1, keepdims=True))
    wet = np.stack([fftconvolve(mix[c], ir[c])[:LEN] for c in range(2)])
    out = mix + 0.3 * wet
    out = np.tanh(out / np.abs(out).max() * 1.3) / np.tanh(1.3) * 0.92
    fo = int(0.5 * SR); out[:, -fo:] *= np.linspace(1, 0, fo)
    with wave.open(out_path, "wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((out.T * 32767).astype(np.int16).tobytes())


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        make_audio(sys.argv[1]); print("wrote", sys.argv[1])
    print("notes", len(EVENTS), "pitches", NP, "final", round(T_FINAL, 2), "duration", round(DURATION, 2))
    print("ring pitches", list(RING_PITCH))
