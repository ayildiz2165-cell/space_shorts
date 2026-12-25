"""Warm D-Lydian pad + soft plucked arpeggio (92 bpm) — hopeful 'homecoming' mood, unlike the tense helmet drone.
SFX: whooshes on cuts, pops on numbers (-1.5 %, 20 years, -15 %), a heavy thud on FAINT, a dizzy pitch-wobble
swirl on the inner-ear line, a light riser into the loop. Writes music.wav + sfx.wav. No fades: seamless loop."""
import json, numpy as np, soundfile as sf
sr = 44100
T = json.load(open("timing.json")); L = T["lines"]; total = T["total"]
n = int(sr * total); t = np.arange(n) / sr
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def Ls(i, f=0.0): return L[i]["start"] + f * (L[i]["end"] - L[i]["start"]) - 0.06
bed = np.zeros(n)
for m, g in [(38, 1.0), (45, 0.6), (50, 0.5), (54, 0.4), (56, 0.25), (61, 0.15)]:   # D, A, D, F#, G#(lydian), C#
    f = hz(m)
    bed += g * (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * 1.998 * t + m)) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.11 * t + m))
bed /= np.abs(bed).max()
# plucked arpeggio
arp = np.zeros(n); beat = 60 / 92 / 2
seq = [62, 66, 69, 68, 74, 69, 66, 68]
k = 0; pos = 0.0
while pos < total:
    f = hz(seq[k % len(seq)]); m = int(sr * 0.9); tt = np.arange(m) / sr
    s = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)) * np.exp(-tt * 5)
    s0 = int(pos * sr); mm = min(m, n - s0); arp[s0:s0 + mm] += s[:mm]
    pos += beat; k += 1
arp /= np.abs(arp).max()
# dizzy section: arp detunes/ducks during inner-ear line
wob = np.clip((t - Ls(5)) / 0.4, 0, 1) * np.clip((Ls(6) - t) / 0.3, 0, 1)
out = bed * 0.5 + arp * 0.28 * (1 - 0.6 * wob)
out *= np.minimum(1, np.minimum(t / 0.03, (total - t) / 0.03))
sf.write("music.wav", np.stack([out, out], 1).astype(np.float32), sr)

sfx = np.zeros(n); rng = np.random.default_rng(8)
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
    m = int(sr * 0.9); tt = np.arange(m) / sr
    return np.sin(2 * np.pi * (70 * np.exp(-tt * 4) + 32) * tt) * np.exp(-tt * 4)
def swirl(d):
    m = int(sr * d); tt = np.arange(m) / sr
    f = 520 + 160 * np.sin(2 * np.pi * 1.3 * tt)
    return np.sin(2 * np.pi * np.cumsum(f) / sr) * np.sin(np.pi * tt / d) ** 2 * 0.35
def riser(d):
    m = int(sr * d); x = rng.standard_normal(m); tt = np.arange(m) / sr
    return x * (tt / d) ** 2 * 0.25
Wh = whoosh(); Wh /= np.abs(Wh).max()
cuts = [Ls(1), Ls(1, 0.28), Ls(2), Ls(3), Ls(3, 0.78), Ls(4), Ls(5), Ls(6), Ls(6, 0.55)]
for c in cuts: add(c - 0.22, Wh * 0.6)
add(0.0, pop(990) * 0.6)
add(Ls(1, 0.30), pop(880) * 0.6)       # -1.5 %
add(Ls(2, 0.45), pop(990) * 0.7)       # 20 years
add(Ls(3, 0.17), pop(880) * 0.6)       # -15 %
add(Ls(3, 0.78), thud())               # faint
add(Ls(5), swirl(Ls(6) - Ls(5)))       # dizzy inner ear
add(total - 0.75, riser(0.75))         # into the loop
sfx /= np.abs(sfx).max(); sfx *= 0.5
sf.write("sfx.wav", np.stack([sfx, sfx], 1).astype(np.float32), sr)
print("ok", round(total, 2))
