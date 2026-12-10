"""Time a lyrics file to a song and write karaoke captions (.ass) in the glowing-word style.

    python make_captions.py --audio song.wav --lyrics lyrics.txt --out lyrics.ass

lyrics.txt: the words as they should appear, one sung line per line (blank lines are ignored).
Word timings come from a speech model (faster-whisper) run on the audio, then matched to your
words, so the captions always show YOUR text. Timings are also saved next to the .ass as
<name>.timings.json: fix any word there and re-run with --timings to skip the model.
"""
import argparse, difflib, json, os, re

ap = argparse.ArgumentParser()
ap.add_argument("--audio", required=True)
ap.add_argument("--lyrics", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--timings", help="reuse an edited .timings.json instead of running the model")
ap.add_argument("--model", default="small.en")
ap.add_argument("--max-words", type=int, default=5, help="max words per caption")
ap.add_argument("--offset", type=float, default=0.0, help="shift all captions (s); negative = earlier")
ap.add_argument("--lead", type=float, default=0.12, help="highlight each word this much before it is sung (s)")
ap.add_argument("--font", default="Montserrat ExtraBold")
ap.add_argument("--size", type=int, default=66)
ap.add_argument("--x", type=int, default=110, help="left edge of the text (px of 1920)")
args = ap.parse_args()


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower()).strip("'")


# ---------- lyrics: lines -> words
lines = [l.strip() for l in open(args.lyrics, encoding="utf-8") if l.strip()]
words = []  # (line_idx, display_word)
for li, line in enumerate(lines):
    for w in line.split():
        words.append([li, w])
keys = [norm(w) for _, w in words]

# ---------- timings
tpath = os.path.splitext(args.out)[0] + ".timings.json"
if args.timings:
    times = [tuple(t) for t in json.load(open(args.timings))["times"]]
else:
    from faster_whisper import WhisperModel
    import subprocess, numpy as np
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", args.audio, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                         check=True, capture_output=True).stdout
    audio = np.frombuffer(pcm, np.float32)
    model = WhisperModel(args.model, device="cpu", compute_type="int8")
    segs, _ = model.transcribe(audio, language="en", word_timestamps=True, vad_filter=False,
                               condition_on_previous_text=False, beam_size=5,
                               initial_prompt=" ".join(lines)[:800])  # biases the model toward your words
    heard = [(norm(w.word), w.start, w.end) for s in segs for w in (s.words or []) if norm(w.word)]
    sm = difflib.SequenceMatcher(a=keys, b=[h[0] for h in heard], autojunk=False)
    times = [None] * len(words)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            times[a + k] = (heard[b + k][1], heard[b + k][2])
    # near-misses inside replaced blocks: pair them up in order
    for tag, a1, a2, b1, b2 in sm.get_opcodes():
        if tag == "replace":
            for k in range(min(a2 - a1, b2 - b1)):
                times[a1 + k] = (heard[b1 + k][1], heard[b1 + k][2])
    matched = sum(t is not None for t in times)
    # fill words the model missed by spreading them between their neighbours
    i = 0
    while i < len(times):
        if times[i] is None:
            j = i
            while j < len(times) and times[j] is None:
                j += 1
            t0 = times[i - 1][1] if i > 0 else (max(0.0, times[j][0] - 0.4 * (j - i)) if j < len(times) else 0.0)
            t1 = times[j][0] if j < len(times) else t0 + 0.4 * (j - i)
            step = max(0.05, (t1 - t0) / (j - i))
            for k in range(i, j):
                times[k] = (t0 + step * (k - i), t0 + step * (k - i + 1))
            i = j
        i += 1
    print(f"matched {matched}/{len(words)} words to the audio; {len(words) - matched} placed between neighbours")
    json.dump({"words": [w for _, w in words], "times": times}, open(tpath, "w"), indent=0)
    print("timings saved:", tpath)

times = [(max(0.0, s + args.offset - args.lead), e + args.offset) for s, e in times]

# ---------- captions: split each line into chunks of <= max-words, balanced
caps = []  # list of word indices
idx = 0
for li in range(len(lines)):
    ids = [k for k in range(len(words)) if words[k][0] == li]
    n = len(ids)
    parts = max(1, -(-n // args.max_words))
    size = -(-n // parts)
    for p in range(0, n, size):
        caps.append(ids[p:p + size])


def ts(t):
    t = max(0.0, t)
    h, m = int(t // 3600), int(t % 3600 // 60)
    return f"{h}:{m:02d}:{t % 60:05.2f}"


def esc(s):
    return s.replace("{", "(").replace("}", ")").replace("\\", "/")


events = []
for ci, ids in enumerate(caps):
    start = times[ids[0]][0] - 0.15
    end_last = times[ids[-1]][1]
    nxt = times[caps[ci + 1][0]][0] - 0.15 if ci + 1 < len(caps) else end_last + 1.2
    end = min(max(end_last + 0.35, nxt), end_last + 1.5) if nxt - end_last > 1.5 else nxt
    # karaoke: \k = centiseconds until the next word lights up
    def kline():
        out = [f"{{\\k{max(0, round((times[ids[0]][0] - start) * 100))}}}"]
        for n, k in enumerate(ids):
            t_next = times[ids[n + 1]][0] if n + 1 < len(ids) else end
            out.append(f"{{\\k{max(1, round((t_next - times[k][0]) * 100))}}}{esc(words[k][1].upper())}{' ' if n + 1 < len(ids) else ''}")
        return "".join(out)
    k = kline()
    pos = f"\\an4\\pos({args.x},540)\\fad(90,140)"
    # layer 0: blurred glow of the sung words only (unsung words fully transparent)
    events.append(f"Dialogue: 0,{ts(start)},{ts(end)},Glow,,0,0,0,,{{{pos}\\blur14\\2a&HFF&}}{k}")
    events.append(f"Dialogue: 1,{ts(start)},{ts(end)},Glow,,0,0,0,,{{{pos}\\blur5\\2a&HFF&\\1a&H60&}}{k}")
    # layer 2: crisp text, white when sung, grey before
    events.append(f"Dialogue: 2,{ts(start)},{ts(end)},Lyric,,0,0,0,,{{{pos}}}{k}")

header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Lyric,{args.font},{args.size},&H00FFFFFF,&H00555555,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,0,0,4,0,0,0,1
Style: Glow,{args.font},{args.size},&H00FFFFFF,&HFF000000,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,0,0,4,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
open(args.out, "w", encoding="utf-8").write(header + "\n".join(events) + "\n")
print(f"wrote {len(caps)} captions -> {args.out}")
