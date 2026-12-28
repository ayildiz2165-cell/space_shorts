"""Driving B-minor pulse (8th-note arpeggio, 132 bpm) over a low drone, rising filter toward the black-hole reveal,
sub-boom on the reveal. Whooshes on cuts, a doppler 'zip' on the Earth->Moon run, pops on key numbers.
Writes music.wav and sfx.wav (44.1 kHz). No fades: seamless loop."""
import json, numpy as np, soundfile as sf
sr = 44100
T = json.load(open("timing.json")); L = T["lines"]; total = T["total"]
n = int(sr * total); t = np.arange(n) / sr
def hz(m): return 440 * 2 ** ((m - 69) / 12)
Tc = [l["start"] - 0.06 for l in L]
T_REVEAL = Tc[5] + 0.40 * (Tc[6] - Tc[5])
drone = np.zeros(n)
for m, g in [(35, 1.0), (42, 0.6), (47, 0.4)]:
    f = hz(m); drone += g * (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2.002 * f * t)) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.11 * t + m))
drone /= np.abs(drone).max()
# arpeggio, 8th notes at 132 bpm, chord changes each bar: Bm - G - D - A
step = 60 / 132 / 2
chords = [[59, 62, 66, 71], [55, 59, 62, 67], [62, 66, 69, 74], [57, 61, 64, 69]]
arp = np.zeros(n); k = 0; pos = 0.0
while pos < total:
    ch = chords[(k // 8) % 4]; f = hz(ch[[0, 1, 2, 3, 2, 1, 3, 2][k % 8]])
    s0 = int(pos * sr); m = int(sr * step * 1.6); tt = np.arange(m) / sr
    note = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * 3 * f * tt)) * np.exp(-tt * 9)
    mm = min(m, n - s0); arp[s0:s0 + mm] += note[:mm]
    pos += step; k += 1
arp /= np.abs(arp).max()
build = np.clip((t - 2) / (T_REVEAL - 2), 0, 1)
arp *= 0.45 + 0.55 * build
out = drone * 0.5 + arp * 0.35
# soft kick on quarter notes
kick = np.zeros(n); pos = 0.0
while pos < total:
    s0 = int(pos * sr); m = int(sr * 0.18); tt = np.arange(m) / sr
    sig = np.sin(2 * np.pi * (50 + 70 * np.exp(-tt * 35)) * tt) * np.exp(-tt * 18); mm = min(m, n - s0)
    kick[s0:s0 + mm] += sig[:mm]; pos += 2 * step
out += kick * 0.35 * (0.3 + 0.7 * build)
out *= np.minimum(1, np.minimum(t / 0.02, (total - t) / 0.02))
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
def zip_(d=1.4):
    m = int(sr * d); tt = np.arange(m) / sr
    f = 300 + 1400 * (tt / d) ** 2
    return np.sin(2 * np.pi * np.cumsum(f) / sr) * np.sin(np.pi * tt / d) ** 2 * 0.5
def boom():
    m = int(sr * 1.6); tt = np.arange(m) / sr
    return np.sin(2 * np.pi * (70 * np.exp(-tt * 2) + 30) * tt) * np.exp(-tt * 2.2)
Wh = whoosh(); Wh /= np.abs(Wh).max()
for c in Tc[1:]: add(c - 0.22, Wh * 0.6)
add(0.0, pop(1100) * 0.6)
add(Tc[1] + 0.3, zip_())
add(Tc[2] + 0.05, pop(990) * 0.6)
for j in range(3): add(Tc[2] + 1.2 + 0.45 * j, pop(700 + 200 * j) * 0.5)
add(T_REVEAL, boom())
add(Tc[6] + 0.1, pop(990) * 0.5)
add(total - 0.42, pop(1100) * 0.5)
sfx /= np.abs(sfx).max(); sfx *= 0.5
sf.write("sfx.wav", np.stack([sfx, sfx], 1).astype(np.float32), sr)
print("ok", total)
