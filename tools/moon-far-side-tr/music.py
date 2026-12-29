"""Warm A-minor(add9) pad + plucked 92-bpm arpeggio ('reveal' mood; unlike the E-minor bell of the moon Short and
the B-minor arp of the fastest-star Short). SFX: stamp 'thud' on frame 0 + loop, whooshes on cuts, pops on numbers
(27,3 / 1959), shutter click on the photo, riser into the loop. Writes music.wav + sfx.wav."""
import json, numpy as np, soundfile as sf
sr = 44100
T = json.load(open("timing.json")); L = T["lines"]; total = T["total"]
n = int(sr * total); t = np.arange(n) / sr
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def Ls(i, f=0.0): return L[i]["start"] + f * (L[i]["end"] - L[i]["start"]) - 0.06
bed = np.zeros(n)
for m, g in [(45, 1.0), (52, 0.6), (57, 0.45), (59, 0.3), (60, 0.35), (64, 0.25), (71, 0.08)]:
    f = hz(m)
    bed += g * (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * 1.998 * t + m)) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.09 * t + m))
bed /= np.abs(bed).max()
arp = np.zeros(n); step = 60 / 92 / 2
seq = [69, 72, 76, 79, 76, 72, 71, 74]
k = 0; pos = 0.0
while pos < total:
    f = hz(seq[k % len(seq)]); m = int(sr * 0.9); tt = np.arange(m) / sr
    s = (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(4 * np.pi * f * tt) * np.exp(-tt * 12)) * np.exp(-tt * 6)
    s0 = int(pos * sr); mm = min(m, n - s0); arp[s0:s0 + mm] += s[:mm] * (0.6 if k % 2 else 1.0)
    pos += step; k += 1
arp /= np.abs(arp).max()
out = bed * 0.5 + arp * 0.2
out *= np.minimum(1, np.minimum(t / 0.03, (total - t) / 0.03))
sf.write("music.wav", np.stack([out, out], 1).astype(np.float32), sr)

sfx = np.zeros(n); rng = np.random.default_rng(29)
def add(at, sig):
    s0 = int(at * sr)
    if s0 < 0: sig = sig[-s0:]; s0 = 0
    m = min(len(sig), n - s0)
    if m > 0: sfx[s0:s0 + m] += sig[:m]
def whoosh(d=0.4):
    m = int(sr * d); x = rng.standard_normal(m); y = np.zeros(m)
    a = np.concatenate([np.linspace(0.02, 0.5, m // 2), np.linspace(0.5, 0.02, m - m // 2)])
    for j in range(1, m): y[j] = y[j - 1] + a[j] * (x[j] - y[j - 1])
    return y * np.sin(np.pi * np.arange(m) / m) ** 2
def pop(f):
    m = int(sr * 0.12); tt = np.arange(m) / sr
    return np.sin(2 * np.pi * f * tt * (1 + 0.6 * np.exp(-tt * 40))) * np.exp(-tt * 38)
def thud():
    m = int(sr * 0.35); tt = np.arange(m) / sr
    return (np.sin(2 * np.pi * (90 - 40 * tt) * tt) * np.exp(-tt * 14) + 0.3 * rng.standard_normal(m) * np.exp(-tt * 60))
def click():
    m = int(sr * 0.06); return rng.standard_normal(m) * np.exp(-np.arange(m) / sr * 120) * 0.6
def riser(d):
    m = int(sr * d); x = rng.standard_normal(m); tt = np.arange(m) / sr
    return x * (tt / d) ** 2 * 0.25
Wh = whoosh(); Wh /= np.abs(Wh).max()
for c in [Ls(1), Ls(2), Ls(3), Ls(4), Ls(4, 0.36), Ls(5), Ls(6)]: add(c - 0.22, Wh * 0.6)
add(0.0, thud() * 0.9)
add(Ls(1, 0.45), pop(880) * 0.6)
add(Ls(2, 0.55), pop(990) * 0.6)
add(Ls(3, 0.24), pop(880) * 0.7); add(Ls(3, 0.80), pop(990) * 0.7)
add(Ls(4, 0.40), click()); add(Ls(4, 0.75), pop(880) * 0.7)
add(Ls(5, 0.30), pop(700) * 0.6)
add(total - 0.75, riser(0.75)); add(total - 0.30, thud() * 0.5)
sfx /= np.abs(sfx).max(); sfx *= 0.5
sf.write("sfx.wav", np.stack([sfx, sfx], 1).astype(np.float32), sr)
print("ok", round(total, 2))
