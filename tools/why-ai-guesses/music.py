"""Soft plucked arpeggio bed (F major / D minor, different key from the Venus pad) + whooshes + pops.
Writes music.wav (bed) and sfx.wav. Levels kept low; final mix ducks the bed under the voice."""
import numpy as np, soundfile as sf, json
sr = 44100
T = json.load(open("timing.json")); L = T["lines"]; total = T["total"] + 1.2
n = int(sr * total); t = np.arange(n) / sr
def note(f): return 440 * 2 ** ((f - 69) / 12)
prog = [[53, 57, 60, 64], [50, 53, 57, 62], [46, 50, 53, 58], [48, 52, 55, 60]]  # F, Dm, Bb, C
bed = np.zeros(n)
step = 60 / 104 / 2  # 104 bpm eighths
i = 0; pos = 0.0
while pos < total:
    ch = prog[int(pos / (step * 16)) % 4]
    f = note(ch[i % 4] + (12 if (i // 4) % 2 else 0))
    s0 = int(pos * sr); m = min(n - s0, int(sr * 1.2))
    tt = np.arange(m) / sr
    env = np.exp(-tt * 4.5) * (1 - np.exp(-tt * 300))
    bed[s0:s0 + m] += env * (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(2 * np.pi * 2 * f * tt)) * 0.18
    i += 1; pos += step
# warm sustained root pad
for k in range(int(total / (step * 16)) + 1):
    ch = prog[k % 4]; a0 = k * step * 16
    env = np.clip(1 - np.abs((t - a0 - step * 8) / (step * 10)), 0, 1) ** 0.8
    for mnote in ch[:3]:
        bed += env * np.sin(2 * np.pi * note(mnote - 12) * t) * 0.06
fade = np.minimum(1, np.minimum(t / 1.0, (total - t) / 1.5))
bed *= fade; bed = bed / np.abs(bed).max() * 0.5
sf.write("music.wav", np.stack([bed, bed], 1).astype(np.float32), sr)

sfx = np.zeros(n); rng = np.random.default_rng(1)
def add(at, sig):
    s0 = int(at * sr); m = min(len(sig), n - s0)
    if m > 0: sfx[s0:s0 + m] += sig[:m]
def whoosh(d=0.45):
    m = int(sr * d); x = rng.standard_normal(m)
    # sweeping one-pole lowpass
    y = np.zeros(m); a = np.linspace(0.02, 0.35, m); a = np.concatenate([a[: m // 2 * 1], a[::-1]])[:m]
    for j in range(1, m): y[j] = y[j - 1] + a[j] * (x[j] - y[j - 1])
    env = np.sin(np.pi * np.arange(m) / m) ** 2
    return y * env
def pop(f=880):
    m = int(sr * 0.12); tt = np.arange(m) / sr
    return np.sin(2 * np.pi * f * tt * (1 + 0.6 * np.exp(-tt * 40))) * np.exp(-tt * 38)
W = whoosh(); W /= np.abs(W).max()
for l in L[1:]: add(l["start"] - 0.2, W * 0.5)
dur = lambda i: (L[i + 1]["start"] if i + 1 < len(L) else total) - L[i]["start"]
for at, f in [(L[0]["start"] + 1.05, 990), (L[4]["start"] + 0.4 * dur(4), 880), (L[4]["start"] + 0.62 * dur(4), 520),
              (L[5]["start"] + 0.72 * dur(5), 330), (L[6]["start"] + 0.78 * dur(6), 1175), (L[7]["start"] + 0.2, 1320)]:
    add(at, pop(f) * 0.7)
sfx = sfx / np.abs(sfx).max() * 0.5
sf.write("sfx.wav", np.stack([sfx, sfx], 1).astype(np.float32), sr)
print("ok", round(total, 2))
