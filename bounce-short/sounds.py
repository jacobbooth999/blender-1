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


def square(ph):
    return np.sign(np.sin(ph))


def pingpong(m):
    """Hollow ping-pong ball 'tok' on a table: short tuned body + papery noise."""
    f = mtof(m + 12)
    nz = rng.normal(0, 1, len(t)) * np.exp(-t / 0.006)
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.05)
         + 0.4 * np.sin(2 * np.pi * f * 2.31 * t) * np.exp(-t / 0.025) + 0.25 * nz)
    return x * att(0.3)


def pop(m):
    """Cartoon bubble pop: pitch drops quickly into the note, very short."""
    f = mtof(m + 12)
    fr = f * (1 + 1.2 * np.exp(-t / 0.012))
    ph = 2 * np.pi * np.cumsum(fr) / SR
    return np.sin(ph) * np.exp(-t / 0.06) * att(0.5)


def steel(m):
    """Steel ball bearing on a metal plate: high, glassy-metallic 'tink' that rings."""
    f = mtof(m + 24)
    x = np.zeros_like(t)
    for r, a, d in ((1, 1.0, 0.35), (2.32, 0.6, 0.15), (4.25, 0.35, 0.07), (6.63, 0.2, 0.03)):
        x += a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / d)
    return x * att(0.2) * 0.8


def woodblock(m):
    """Hollow wooden temple block: dry tuned knock."""
    f = mtof(m)
    nz = rng.normal(0, 1, len(t)) * np.exp(-t / 0.004)
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.07)
         + 0.5 * np.sin(2 * np.pi * f * 2.72 * t) * np.exp(-t / 0.03)
         + 0.2 * np.sin(2 * np.pi * f * 5.1 * t) * np.exp(-t / 0.012) + 0.2 * nz)
    return x * att(0.4)


def chiptune(m):
    """Retro 8-bit game blip: square wave with a stepped decay and tiny pitch drop."""
    f = mtof(m + 12) * (1 + 0.03 * np.exp(-t / 0.02))
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.floor(np.exp(-t / 0.08) * 8) / 8
    return square(ph) * env * 0.35


def celesta(m):
    """Celesta / glockenspiel: sweet bell that twinkles and sustains."""
    f = mtof(m + 24)
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.9)
         + 0.15 * np.sin(2 * np.pi * f * 4.0 * t) * np.exp(-t / 0.12)
         + 0.08 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t / 0.4))
    return x * att(1.5)


VOICES = {"pingpong": pingpong, "pop": pop, "steel": steel, "woodblock": woodblock,
          "chiptune": chiptune, "celesta": celesta, "marimba": marimba, "glass": glass, "handpan": handpan, "kalimba": kalimba, "droplet": droplet}
CLICK = {"pingpong": 0.7, "pop": 0.1, "steel": 0.8, "woodblock": 0.4, "chiptune": 0.0, "celesta": 0.1, "marimba": 0.5, "glass": 0.9, "handpan": 0.15, "kalimba": 0.25, "droplet": 0.05}
