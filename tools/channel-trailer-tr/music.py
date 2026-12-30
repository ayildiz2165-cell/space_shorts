"""Trailer bed: D-minor(add9) pad + slow 80-bpm pulse that builds toward the end; whooshes on scene cuts,
pops on numbers, stamp thud on YANLIŞ, riser + hit into the subscribe card. Writes music.wav + sfx.wav."""
import json, numpy as np, soundfile as sf
sr = 44100; T = json.load(open("timing.json")); L = T["lines"]; total = T["total"]
n = int(sr * total); t = np.arange(n) / sr
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def Ls(i, f=0.0): return L[i]["start"] + f * (L[i]["end"] - L[i]["start"])
bed = np.zeros(n)
for m, g in [(38, 1.0), (45, 0.6), (50, 0.45), (52, 0.3), (53, 0.35), (57, 0.25), (64, 0.08)]:
    f = hz(m); bed += g * (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * 2.003 * t + m)) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.07 * t + m))
bed /= np.abs(bed).max()
pulse = np.zeros(n); step = 60 / 80; pos = 0.0; k = 0
while pos < total:
    m = int(sr * 0.5); tt = np.arange(m) / sr; f = hz([50, 50, 53, 48][k % 4])
    s = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 7); s0 = int(pos * sr); mm = min(m, n - s0); pulse[s0:s0 + mm] += s[:mm]
    pos += step / (2 if pos > Ls(4) else 1); k += 1
pulse /= np.abs(pulse).max()
build = np.clip((t - Ls(4)) / (Ls(8) - Ls(4)), 0, 1)
out = bed * 0.5 + pulse * (0.12 + 0.18 * build)
out *= np.minimum(1, np.minimum(t / 0.02, (total - t) / 1.2))
sf.write("music.wav", np.stack([out, out], 1).astype(np.float32), sr)
sfx = np.zeros(n); rng = np.random.default_rng(11)
def add(at, sig):
    s0 = int(at * sr); s0 = max(0, s0); m = min(len(sig), n - s0)
    if m > 0: sfx[s0:s0 + m] += sig[:m]
def whoosh(d=0.45):
    m = int(sr * d); x = rng.standard_normal(m); y = np.zeros(m)
    a = np.concatenate([np.linspace(0.02, 0.5, m // 2), np.linspace(0.5, 0.02, m - m // 2)])
    for j in range(1, m): y[j] = y[j - 1] + a[j] * (x[j] - y[j - 1])
    y *= np.sin(np.pi * np.arange(m) / m) ** 2; return y / np.abs(y).max()
def pop(f):
    m = int(sr * 0.12); tt = np.arange(m) / sr; return np.sin(2 * np.pi * f * tt * (1 + 0.6 * np.exp(-tt * 40))) * np.exp(-tt * 38)
def thud():
    m = int(sr * 0.4); tt = np.arange(m) / sr
    return np.sin(2 * np.pi * (85 - 40 * tt) * tt) * np.exp(-tt * 12) + 0.3 * rng.standard_normal(m) * np.exp(-tt * 60)
Wh = whoosh()
for i in range(1, len(L)): add(Ls(i) - 0.45, Wh * 0.6)
add(0.0, thud() * 0.8)
add(Ls(0, 0.55), pop(880) * 0.6); add(Ls(1, 0.45), pop(990) * 0.6); add(Ls(3, 0.45), pop(880) * 0.7)
add(Ls(2, 0.45), thud() * 0.8)
add(Ls(8, 0.72) - 0.8, rng.standard_normal(int(sr * 0.8)) * (np.arange(int(sr * 0.8)) / (sr * 0.8)) ** 2 * 0.3)
add(Ls(8, 0.72), thud() * 0.7)
sfx /= np.abs(sfx).max(); sfx *= 0.5
sf.write("sfx.wav", np.stack([sfx, sfx], 1).astype(np.float32), sr)
