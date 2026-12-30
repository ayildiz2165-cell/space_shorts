"""Suspense score driven by timing.json: low detuned drone, accelerating heartbeat, dissonant high shimmer,
risers into reveals and chapter cards, sub-boom impacts, pre-hit 'suck' silence. -> music.wav (stereo 48 kHz)
Reveal = a line followed by a pause >= 0.9 s (from the script's pause column, read back from the timing gaps)."""
import json, numpy as np, soundfile as sf
sr = 48000
T = json.load(open("timing.json")); L = T["lines"]; CH = T["chapters"]; total = T["total"] + 0.5
n = int(sr * total); t = np.arange(n) / sr; rng = np.random.default_rng(11)
def note(m): return 440 * 2 ** ((m - 69) / 12)
out = np.zeros((n, 2))
# 1) drone: D1 + A1 + D2, detuned, slow breathing; brighter harmonics swell with tension
ten = np.clip(t / 25, 0, 1)                       # tension rises over the cold open
dr = np.zeros(n)
for m, g in ((26, 1.0), (33, 0.7), (38, 0.5)):
    for det in (-0.07, 0.0, 0.06):
        f = note(m) * 2 ** (det / 12); ph = rng.uniform(0, 6.28)
        for h in range(1, 7):
            dr += g * np.sin(2 * np.pi * f * h * t + ph * h) / h ** (1.6 - 0.5 * ten) * 0.05
dr *= 0.75 + 0.25 * np.sin(2 * np.pi * 0.07 * t)
# 2) heartbeat (lub-dub), 62 -> 86 bpm through the cold open, quieter later
hb = np.zeros(n)
pos = 1.2
while pos < total - 1:
    bpm = 62 + 24 * min(pos / 25, 1) if pos < (CH[0]["start"] if CH else total) else 66
    for off, g in ((0, 1.0), (0.22, 0.65)):
        s0 = int((pos + off) * sr); m = min(int(sr * 0.25), n - s0)
        if m <= 0: continue
        tt = np.arange(m) / sr
        hb[s0:s0 + m] += g * np.sin(2 * np.pi * (48 + 30 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 14)
    pos += 60 / bpm
# 3) dissonant shimmer (D6 + Eb6) with tremolo, enters at 6 s
sh = (np.sin(2 * np.pi * note(86) * t) + np.sin(2 * np.pi * note(87) * t + 1)) * 0.5
sh *= (0.5 + 0.5 * np.sin(2 * np.pi * 5.5 * t)) * np.clip((t - 6) / 8, 0, 1) * 0.035
mus = dr * 0.9 + hb * 0.55 + sh
# reveals: lines followed by a long gap
rev = []
for i, x in enumerate(L):
    nxt = L[i + 1]["start"] if i + 1 < len(L) else T["total"]
    gap = nxt - x["end"]
    if gap >= 0.85 and not any(abs(c["start"] - x["end"]) < 0.05 for c in CH): rev.append(x["end"])
hits0 = sorted(set([round(r, 2) for r in rev] + [c["start"] + 0.05 for c in CH]))
hits = [h for k, h in enumerate(hits0) if k == 0 or h - hits0[k - 1] > 0.8]
# pre-hit suck (dip 0.35 s before each hit) and risers
g = np.ones(n)
fx = np.zeros(n)
for h in hits:
    g *= 1 - 0.8 * np.exp(-((t - (h - 0.15)) / 0.18) ** 2)
    d = 1.6; s0 = int((h - d) * sr)
    if s0 > 0:
        tt = np.arange(int(d * sr)) / sr; f = 120 + 900 * (tt / d) ** 2.2
        ri = (np.sin(2 * np.pi * np.cumsum(f) / sr) * 0.35 + rng.standard_normal(len(tt)) * 0.25 * (tt / d)) * (tt / d) ** 2.5
        fx[s0:s0 + len(tt)] += ri * 0.5
    s0 = int(h * sr); m = min(int(sr * 2.5), n - s0)
    if m > 0:
        tt = np.arange(m) / sr
        boom = np.sin(2 * np.pi * (30 + 50 * np.exp(-tt * 6)) * tt) * np.exp(-tt * 1.8)
        nz = rng.standard_normal(m); nz = np.convolve(nz, np.ones(40) / 40, "same") * np.exp(-tt * 5) * 2.5
        fx[s0:s0 + m] += (boom + nz) * 0.9
mus = mus * g + fx
mus *= np.clip(t / 0.8, 0, 1) * np.clip((total - t) / 2.0, 0, 1)
mus = mus / np.abs(mus).max() * 0.8
out[:, 0] = mus; out[:, 1] = np.roll(mus, 180)
sf.write("music.wav", out.astype(np.float32), sr)
print("hits", hits)
