"""Ambient documentary bed in E minor (Em9 - Cmaj7 - Am9 - Bsus4), 60 bpm, warm pad + sparse bell
arpeggio + deep sub; silent cold open (music enters at ~4 s), swells into each chapter card.
Writes music.wav and sfx.wav (whooshes on cards/scene cuts, risers, soft pops on key numbers)."""
import numpy as np, soundfile as sf, json
sr = 44100
T = json.load(open("timing.json")); L = T["lines"]; CH = T["chapters"]; total = T["total"] + 0.5
n = int(sr * total); t = np.arange(n) / sr
rng = np.random.default_rng(31)
def note(m): return 440 * 2 ** ((m - 69) / 12)
prog = [[52, 59, 62, 66, 67], [48, 55, 59, 62, 64], [45, 52, 55, 59, 60], [47, 54, 57, 59, 64]]
bar = 60 / 60 * 4
bed = np.zeros(n)
for k in range(int(total / (bar * 2)) + 2):
    ch = prog[k % 4]; a0 = k * bar * 2
    env = np.clip(1 - np.abs((t - a0 - bar) / (bar * 1.3)), 0, 1) ** 1.3
    m = env > 0
    for j, mn in enumerate(ch):
        for det in (-0.08, 0.0, 0.09):
            f = note(mn - (12 if j else 0)) * 2 ** (det / 12)
            ph = rng.uniform(0, 6.28)
            bed[m] += env[m] * (np.sin(2 * np.pi * f * t[m] + ph) + 0.18 * np.sin(6 * np.pi * f * t[m] + ph)) * 0.022
# slow tremolo shimmer
bed *= 1 + 0.12 * np.sin(2 * np.pi * 0.11 * t)
# sparse bell arpeggio (quarter notes, every other bar thinned)
beat = bar / 4; pos = 0.0; i = 0
pat = [4, 2, 3, 1, 4, 3, 2, 3]
while pos < total:
    ch = prog[int(pos / (bar * 2)) % 4]
    if not (i % 16 in (5, 7, 13, 15)):
        f = note(ch[pat[i % 8]] + 12)
        s0 = int(pos * sr); mlen = min(n - s0, int(sr * 2.2)); tt = np.arange(mlen) / sr
        env = np.exp(-tt * 2.2) * (1 - np.exp(-tt * 300))
        bed[s0:s0 + mlen] += env * (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(2 * np.pi * 2.01 * f * tt) * np.exp(-tt * 4)) * 0.035
    i += 1; pos += beat
# deep sub swell per bar
pos = 0.0
while pos < total:
    s0 = int(pos * sr); mlen = min(n - s0, int(sr * bar)); tt = np.arange(mlen) / sr
    f = note(prog[int(pos / (bar * 2)) % 4][0] - 12)
    bed[s0:s0 + mlen] += np.sin(2 * np.pi * f * tt) * np.sin(np.pi * tt / bar) ** 2 * 0.05
    pos += bar
bed = np.convolve(bed, np.ones(5) / 5, mode="same")
# dynamics: silent cold open, fade in 4-8 s, swell into chapter cards, fade out
gain = np.clip((t - 4.0) / 4.0, 0, 1) * 0.75
for c in CH:
    s = c["start"]
    sw = np.exp(-((t - (s + 0.4)) / 1.6) ** 2)
    gain = gain + sw * 0.9
gain = np.minimum(gain, 1.6) * np.minimum(1, (total - t) / 3.0).clip(0, 1)
bed *= gain; bed = bed / np.abs(bed).max() * 0.55
sf.write("music.wav", np.stack([bed, np.roll(bed, 220)], 1).astype(np.float32), sr)

sfx = np.zeros(n)
def add(at, sig, g=1.0):
    s0 = int(at * sr); m = min(len(sig), n - s0)
    if m > 0 and s0 >= 0: sfx[s0:s0 + m] += sig[:m] * g
def whoosh(d=0.8):
    m = int(sr * d); x = rng.standard_normal(m); y = np.zeros(m)
    a = np.concatenate([np.linspace(0.01, 0.25, m // 2), np.linspace(0.25, 0.01, m - m // 2)])
    for j in range(1, m): y[j] = y[j - 1] + a[j] * (x[j] - y[j - 1])
    return y * np.sin(np.pi * np.arange(m) / m) ** 2 / (np.abs(y).max() + 1e-9)
def pop(f=880):
    m = int(sr * 0.14); tt = np.arange(m) / sr
    return np.sin(2 * np.pi * f * tt * (1 + 0.5 * np.exp(-tt * 40))) * np.exp(-tt * 34)
def riser(d=1.4):
    m = int(sr * d); tt = np.arange(m) / sr
    f = 160 + 700 * (tt / d) ** 2
    return np.sin(2 * np.pi * np.cumsum(f) / sr) * (tt / d) ** 2 * 0.3
Wh = whoosh()
for c in CH:
    add(c["start"] - 1.2, riser(1.2), 0.35)
    add(c["start"] - 0.1, Wh, 0.7)
prev = None
for x in L:
    if prev is not None and x["scene"] != prev and x["ch"] == L[x["i"] - 1]["ch"]:
        add(x["start"] - 0.35, Wh, 0.3)
    prev = x["scene"]
# pop on the first big number of every line that has a digit-like number word
KEY = ["thousands", "twelve thousand", "seven and a half", "eight minutes", "four light-years", "seventy thousand", "one light-day",
       "four hundred billion", "one hundred thousand", "football", "two and a half million", "fifty-fifty", "five hundred million",
       "two trillion", "sixty thousand", "thirteen point eight", "forty-six", "ninety-three", "three hundred and eighty",
       "two hundred and fifty", "eighteen billion", "ninety-four", "one hundred and sixty"]
for x in L:
    en = x["en"].lower()
    for k in KEY:
        p = en.find(k)
        if p >= 0:
            frac = p / max(1, len(en)); add(x["start"] + frac * (x["end"] - x["start"]) + 0.25, pop(660 + 40 * (x["i"] % 6)), 0.55)
            break
sfx = sfx / np.abs(sfx).max() * 0.5
sf.write("sfx.wav", np.stack([sfx, sfx], 1).astype(np.float32), sr)
print("ok", round(total, 1))
