"""Landing-sound voices. Each returns a mono sample for MIDI note m; CLICK sets how much
contact transient is layered on top of each landing."""
import numpy as np

SR = 44100
t = np.arange(int(1.6 * SR)) / SR
rng = np.random.default_rng(3)


def mtof(m): return 440 * 2 ** ((m - 69) / 12)


def att(ms): return np.minimum(1, t / (ms / 1000))


def marimba(m):
    f = mtof(m); dec = 0.55 * (440 / f) ** 0.35
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t / dec)
         + 0.35 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t / (dec * 0.18))
         + 0.12 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t / (dec * 0.5))
         + 0.06 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t / 0.015))
    return x * att(1.5)


def glass(m):
    """Glass marble clinking on a glass plate: bright inharmonic bell partials."""
    f = mtof(m + 12)
    x = np.zeros_like(t)
    for r, a, d in ((1, 1.0, 0.45), (2.76, 0.5, 0.18), (5.40, 0.3, 0.08), (8.93, 0.18, 0.04)):
        x += a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / d)
    return x * att(0.5)


def handpan(m):
    """Warm steel handpan: fundamental + octave + compound fifth, slow shimmer."""
    f = mtof(m)
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t / 1.1)
         + 0.45 * np.sin(2 * np.pi * f * 2.003 * t) * np.exp(-t / 0.6)
         + 0.25 * np.sin(2 * np.pi * f * 3.0 * t) * np.exp(-t / 0.35)
         + 0.4 * np.sin(2 * np.pi * f * 1.004 * t) * np.exp(-t / 1.1))
    return x * att(4)


def kalimba(m):
    """Thumb-piano tine: pure fundamental, bright metallic overtone, tiny tine click."""
    f = mtof(m + 12)
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.7)
         + 0.25 * np.sin(2 * np.pi * f * 5.95 * t) * np.exp(-t / 0.05)
         + 0.1 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t / 0.2))
    return x * att(1)


def droplet(m):
    """Water droplet 'bloop': short sine whose pitch sweeps upward."""
    f = mtof(m + 12)
    fr = f * (1 + 0.9 * (1 - np.exp(-t / 0.035)))
    ph = 2 * np.pi * np.cumsum(fr) / SR
    return np.sin(ph) * np.exp(-t / 0.09) * att(1)


VOICES = {"marimba": marimba, "glass": glass, "handpan": handpan, "kalimba": kalimba, "droplet": droplet}
CLICK = {"marimba": 0.5, "glass": 0.9, "handpan": 0.15, "kalimba": 0.25, "droplet": 0.05}
