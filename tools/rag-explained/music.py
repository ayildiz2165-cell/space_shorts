"""Ambient bed in A minor / C major (new key vs earlier videos), 92 bpm soft pulse + pad,
chapter-card whooshes + risers, pops on key numbers. Writes music.wav and sfx.wav."""
import numpy as np, soundfile as sf, json
sr = 44100
T = json.load(open("timing.json")); L = T["lines"]; CH = T["chapters"]; total = T["total"] + 0.5
n = int(sr * total); t = np.arange(n) / sr
rng = np.random.default_rng(4)
def note(m): return 440 * 2 ** ((m - 69) / 12)
prog = [[57, 60, 64, 67], [53, 57, 60, 64], [48, 52, 55, 59], [55, 59, 62, 66]]   # Am7, Fmaj7, Cmaj7, G(add)
bar = 60 / 92 * 4
bed = np.zeros(n)
# pad: detuned saws softened by averaging sines, crossfaded per 2 bars
for k in range(int(total / (bar * 2)) + 2):
    ch = prog[k % 4]; a0 = k * bar * 2
    env = np.clip(1 - np.abs((t - a0 - bar) / (bar * 1.25)), 0, 1) ** 1.2
    m = env > 0
    for mn in ch:
        for det in (-0.12, 0.12):
            f = note(mn - 12) * 2 ** (det / 12)
            bed[m] += env[m] * (np.sin(2 * np.pi * f * t[m]) + 0.3 * np.sin(4 * np.pi * f * t[m])) * 0.035
# soft pluck pulse on eighths, gentle
step = bar / 8; pos = 0.0; i = 0
while pos < total:
    ch = prog[int(pos / (bar * 2)) % 4]
    f = note(ch[[0, 2, 1, 3, 2, 1, 3, 2][i % 8]] + 12)
    s0 = int(pos * sr); mlen = min(n - s0, int(sr * 0.9))
    tt = np.arange(mlen) / sr
    env = np.exp(-tt * 6) * (1 - np.exp(-tt * 400))
    bed[s0:s0 + mlen] += env * np.sin(2 * np.pi * f * tt) * (0.07 if i % 2 == 0 else 0.045)
    i += 1; pos += step
# sub pulse on beats
beat = bar / 4; pos = 0.0
while pos < total:
    s0 = int(pos * sr); mlen = min(n - s0, int(sr * 0.3)); tt = np.arange(mlen) / sr
    bed[s0:s0 + mlen] += np.sin(2 * np.pi * 55 * tt) * np.exp(-tt * 14) * 0.08
    pos += beat
# lowpass-ish smoothing
kern = np.ones(6) / 6; bed = np.convolve(bed, kern, mode="same")
fade = np.minimum(1, np.minimum(t / 1.5, (total - t) / 2.5))
bed *= fade; bed = bed / np.abs(bed).max() * 0.5
sf.write("music.wav", np.stack([bed, bed], 1).astype(np.float32), sr)

sfx = np.zeros(n)
def add(at, sig, g=1.0):
    s0 = int(at * sr); m = min(len(sig), n - s0)
    if m > 0 and s0 >= 0: sfx[s0:s0 + m] += sig[:m] * g
def whoosh(d=0.7):
    m = int(sr * d); x = rng.standard_normal(m); y = np.zeros(m)
    a = np.concatenate([np.linspace(0.01, 0.3, m // 2), np.linspace(0.3, 0.01, m - m // 2)])
    for j in range(1, m): y[j] = y[j - 1] + a[j] * (x[j] - y[j - 1])
    return y * np.sin(np.pi * np.arange(m) / m) ** 2 / (np.abs(y).max() + 1e-9)
def pop(f=880):
    m = int(sr * 0.12); tt = np.arange(m) / sr
    return np.sin(2 * np.pi * f * tt * (1 + 0.6 * np.exp(-tt * 40))) * np.exp(-tt * 38)
def riser(d=1.2):
    m = int(sr * d); tt = np.arange(m) / sr
    f = 200 + 900 * (tt / d) ** 2
    return np.sin(2 * np.pi * np.cumsum(f) / sr) * (tt / d) ** 2 * 0.3
Wh = whoosh()
for ch in CH:
    if ch["card"] is not None:
        add(ch["card"] - 0.55, riser(0.6), 0.4)
        add(ch["card"] - 0.15, Wh, 0.7)
        add(ch["start"] + 0.1, Wh[::-1], 0.35)
def ls(c, li): return next(x["start"] for x in L if x["ch"] == c and x["li"] == li)
# pops on key numbers / reveals
for (c, li, off, f) in [(0, 1, 2.3, 990), (0, 2, 1.7, 880), (0, 5, 0.8, 660), (0, 5, 1.15, 740), (0, 5, 1.5, 830), (0, 5, 1.85, 990),
                        (1, 1, 3.4, 520), (1, 4, 3.3, 440), (1, 8, 0.3, 990), (1, 8, 2.6, 330), (2, 2, 3.2, 880), (2, 4, 0.1, 990),
                        (3, 6, 3.0, 880), (4, 2, 2.4, 330), (4, 3, 0.3, 990), (4, 6, 0.4, 880), (4, 8, 5.0, 300),
                        (5, 3, 3.0, 990), (5, 6, 2.6, 300), (6, 8, 0.2, 880), (6, 9, 0.1, 1175)]:
    try: add(ls(c, li) + off, pop(f), 0.6)
    except StopIteration: pass
# soft whoosh at each recap card
for x in L:
    if x["en"].startswith("Recap"): add(x["start"] - 0.2, Wh, 0.35)
sfx = sfx / np.abs(sfx).max() * 0.5
sf.write("sfx.wav", np.stack([sfx, sfx], 1).astype(np.float32), sr)
print("ok", round(total, 1))
