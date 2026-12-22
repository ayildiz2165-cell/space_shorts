"""Dark E-minor drone + pulsar 'tick' rhythm (new key/feel vs earlier Shorts) + whooshes, pops, a low boom.
Writes music.wav and sfx.wav at 44.1 kHz; mix.sh ducks the bed under the voice."""
import json, numpy as np, soundfile as sf
sr = 44100
T = json.load(open("timing.json")); L = T["lines"]; total = T["total"]
n = int(sr * total); t = np.arange(n) / sr
def hz(m): return 440 * 2 ** ((m - 69) / 12)
bed = np.zeros(n)
prog = [[40, 47, 52, 55], [36, 43, 48, 52], [38, 45, 50, 54], [35, 42, 47, 50]]  # Em, C, D, Bm
seg = total / 4
for i, ch in enumerate(prog):
    env = np.clip(1 - np.abs((t - (i + 0.5) * seg) / (seg * 0.8)), 0, 1) ** 0.6
    for m in ch:
        f = hz(m)
        bed += env * (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * 2.01 * t + 1)) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.2 * t + m))
bed /= np.abs(bed).max()
# pulsar ticks: steady 2 Hz, speeding up during the spin line
tick = np.zeros(n); pos = 0.25
while pos < total:
    s0 = int(pos * sr); m = min(int(sr * 0.05), n - s0); tt = np.arange(m) / sr
    tick[s0:s0 + m] += np.sin(2 * np.pi * 1760 * tt) * np.exp(-tt * 90)
    rate = 2.0
    if L[4]["start"] <= pos < L[4]["end"]: rate = 2 + 10 * (pos - L[4]["start"]) / (L[4]["end"] - L[4]["start"])
    pos += 1 / rate
out = bed * 0.5 + tick * 0.12
out *= np.minimum(1, np.minimum(t / 0.05, (total - t) / 0.05))   # no fade: the loop must be seamless
sf.write("music.wav", np.stack([out, out], 1).astype(np.float32), sr)

sfx = np.zeros(n); rng = np.random.default_rng(3)
def add(at, sig):
    s0 = int(at * sr)
    if s0 < 0: sig = sig[-s0:]; s0 = 0
    m = min(len(sig), n - s0)
    if m > 0: sfx[s0:s0 + m] += sig[:m]
def whoosh(d=0.4):
    m = int(sr * d); x = rng.standard_normal(m); y = np.zeros(m)
    a = np.concatenate([np.linspace(0.02, 0.4, m // 2), np.linspace(0.4, 0.02, m - m // 2)])
    for j in range(1, m): y[j] = y[j - 1] + a[j] * (x[j] - y[j - 1])
    return y * np.sin(np.pi * np.arange(m) / m) ** 2
def pop(f):
    m = int(sr * 0.12); tt = np.arange(m) / sr
    return np.sin(2 * np.pi * f * tt * (1 + 0.6 * np.exp(-tt * 40))) * np.exp(-tt * 38)
def boom():
    m = int(sr * 1.2); tt = np.arange(m) / sr
    return np.sin(2 * np.pi * (70 * np.exp(-tt * 2) + 30) * tt) * np.exp(-tt * 3.5) + rng.standard_normal(m) * np.exp(-tt * 9) * 0.3
Wh = whoosh(); Wh /= np.abs(Wh).max()
cuts = [1.75] + [L[i]["start"] - 0.06 for i in range(1, 7)]
for c in cuts: add(c - 0.22, Wh * 0.6)
d1 = L[2]["start"] - L[1]["start"]
add(L[1]["start"] - 0.06 + 0.80 * d1, boom() * 0.9)
add(0.0, pop(990) * 0.6)                                   # hook
add(L[2]["start"] - 0.06 + 1.0, pop(880) * 0.6)            # 1.4
add(L[2]["start"] - 0.06 + 2.4, pop(660) * 0.6)            # 20 km
d4 = L[5]["start"] - L[4]["start"]
add(L[4]["start"] - 0.06 + 0.55 * d4, pop(1175) * 0.7)     # 716 lands
sfx /= np.abs(sfx).max(); sfx *= 0.5
sf.write("sfx.wav", np.stack([sfx, sfx], 1).astype(np.float32), sr)
print("ok", round(total, 2))
