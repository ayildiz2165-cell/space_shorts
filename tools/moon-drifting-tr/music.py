"""Cold, spacious E-minor(add9) pad + slow bell motif (70 bpm): calm 'moonlight' mood, unlike the warm D-Lydian
steppe pad and the tense helmet drone. SFX: whooshes on cuts, laser 'ping' on the reflector, pops on numbers
(3,8 cm, +2 m, 18 saat), a low rumble as the Sun swells, a riser into the loop. Writes music.wav + sfx.wav."""
import json, numpy as np, soundfile as sf
sr = 44100
T = json.load(open("timing.json")); L = T["lines"]; total = T["total"]
n = int(sr * total); t = np.arange(n) / sr
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def Ls(i, f=0.0): return L[i]["start"] + f * (L[i]["end"] - L[i]["start"]) - 0.06
bed = np.zeros(n)
for m, g in [(40, 1.0), (47, 0.6), (52, 0.45), (54, 0.3), (55, 0.35), (59, 0.2), (66, 0.1)]:
    f = hz(m)
    bed += g * (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 2.003 * t + m)) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.07 * t + m))
bed /= np.abs(bed).max()
bell = np.zeros(n); beat = 60 / 70
seq = [76, 71, 74, 79, 78, 71, 74, 69]
k = 0; pos = 0.0
while pos < total:
    f = hz(seq[k % len(seq)]); m = int(sr * 2.0); tt = np.arange(m) / sr
    s = (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * 2.76 * f * tt) * np.exp(-tt * 3)) * np.exp(-tt * 2.2)
    s0 = int(pos * sr); mm = min(m, n - s0); bell[s0:s0 + mm] += s[:mm]
    pos += beat; k += 1
bell /= np.abs(bell).max()
out = bed * 0.5 + bell * 0.22
out *= np.minimum(1, np.minimum(t / 0.03, (total - t) / 0.03))
sf.write("music.wav", np.stack([out, out], 1).astype(np.float32), sr)

sfx = np.zeros(n); rng = np.random.default_rng(12)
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
def ping():
    m = int(sr * 0.5); tt = np.arange(m) / sr
    return np.sin(2 * np.pi * (2400 - 1400 * tt) * tt) * np.exp(-tt * 9) * 0.5
def rumble(d):
    m = int(sr * d); tt = np.arange(m) / sr; x = rng.standard_normal(m); y = np.zeros(m)
    for j in range(1, m): y[j] = y[j - 1] + 0.01 * (x[j] - y[j - 1])
    y /= np.abs(y).max()
    return (y + 0.5 * np.sin(2 * np.pi * 45 * tt)) * (tt / d) ** 1.5
def riser(d):
    m = int(sr * d); x = rng.standard_normal(m); tt = np.arange(m) / sr
    return x * (tt / d) ** 2 * 0.25
Wh = whoosh(); Wh /= np.abs(Wh).max()
cuts = [Ls(1), Ls(2), Ls(2, 0.47), Ls(3), Ls(4), Ls(5), Ls(6)]
for c in cuts: add(c - 0.22, Wh * 0.6)
add(0.0, pop(990) * 0.6)
add(Ls(1, 0.45), pop(880) * 0.6)
for j in range(3): add(Ls(2, 0.47) + 0.3 + j / 1.6, ping())
add(Ls(3, 0.55), pop(990) * 0.7)
add(Ls(4, 0.68), pop(880) * 0.6)
add(Ls(5, 0.33), pop(700) * 0.7)
add(Ls(5, 0.42), rumble(Ls(6) - Ls(5, 0.42)) * 0.8)
add(total - 0.75, riser(0.75))
sfx /= np.abs(sfx).max(); sfx *= 0.5
sf.write("sfx.wav", np.stack([sfx, sfx], 1).astype(np.float32), sr)
print("ok", round(total, 2))
