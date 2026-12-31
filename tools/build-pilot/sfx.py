"""Build sounds for the pilot, locked to the render's events: axe chops, tree fall, log thunks, stone clicks, hammer taps,
campfire crackle; ambience = light wind + birds by day, crickets at night.  python3 sfx.py events.json out.wav"""
import sys, json, numpy as np, soundfile as sf
E = json.load(open(sys.argv[1])); T = E["total"]; sr = 48000; n = int(T * sr); t = np.arange(n) / sr
rng = np.random.default_rng(5); L = np.zeros(n, np.float32); R = np.zeros(n, np.float32)
def bp(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / sr)
    X *= (1 / np.sqrt(1 + (lo / np.maximum(f, 1)) ** 4)) / np.sqrt(1 + (f / hi) ** 4); return np.fft.irfft(X, len(x)).astype(np.float32)
def env(m, tau): return np.exp(-np.arange(m) / (sr * tau)).astype(np.float32)
def put(t0, x, g, pan=0.0):
    i = int(t0 * sr); m = min(len(x), n - i)
    if m <= 0 or i < 0: return
    L[i:i + m] += x[:m] * g * np.sqrt(0.5 * (1 - pan)); R[i:i + m] += x[:m] * g * np.sqrt(0.5 * (1 + pan))
def tone(f, m, tau, ph=0.0): return np.sin(2 * np.pi * f * np.arange(m) / sr + ph).astype(np.float32) * env(m, tau)
def snd(kind):
    if kind == "chop":
        m = int(0.25 * sr); x = bp(rng.standard_normal(m).astype(np.float32), 250, 1800) * env(m, 0.03) * 1.6 + tone(170, m, 0.06) * 0.8
    elif kind == "fall":
        m = int(1.0 * sr); x = bp(rng.standard_normal(m).astype(np.float32), 30, 180) * env(m, 0.25) * 3 + bp(rng.standard_normal(m).astype(np.float32), 2000, 7000) * env(m, 0.3) * 0.25
    elif kind == "log":
        m = int(0.3 * sr); x = tone(135 * rng.uniform(0.9, 1.1), m, 0.09) + 0.6 * tone(240 * rng.uniform(0.9, 1.1), m, 0.05) + bp(rng.standard_normal(m).astype(np.float32), 400, 3000) * env(m, 0.01) * 0.8
    elif kind == "stone":
        m = int(0.12 * sr); x = bp(rng.standard_normal(m).astype(np.float32), 1500, 6000) * env(m, 0.012) * 1.2 + tone(900 * rng.uniform(0.8, 1.2), m, 0.02) * 0.4
    elif kind == "hammer":
        m = int(0.2 * sr); x = bp(rng.standard_normal(m).astype(np.float32), 700, 4000) * env(m, 0.008) * 1.3 + tone(520 * rng.uniform(0.9, 1.1), m, 0.05) * 0.5 + tone(160, m, 0.04) * 0.4
    elif kind == "door":
        m = int(0.35 * sr); x = tone(110, m, 0.12) + bp(rng.standard_normal(m).astype(np.float32), 300, 1500) * env(m, 0.02) * 0.6
    else: return None
    return x / (np.abs(x).max() + 1e-9)
G = {"chop": 0.55, "fall": 0.6, "log": 0.5, "stone": 0.28, "hammer": 0.3, "door": 0.4}
for t0, kind in E["events"]:
    x = snd(kind)
    if x is not None: put(t0, x, G[kind], rng.uniform(-0.4, 0.4))
# campfire crackle from the fire event to the rewind
fire0 = [e[0] for e in E["events"] if e[1] == "fire"][0]; fe = min(T, 38.8)
for _ in range(int((fe - fire0) * 14)):
    t0 = rng.uniform(fire0, fe); m = int(0.03 * sr); put(t0, bp(rng.standard_normal(m).astype(np.float32), 1500, 8000) * env(m, 0.004), rng.uniform(0.05, 0.2), 0.3)
hum = bp(rng.standard_normal(n).astype(np.float32), 60, 400); hum /= np.abs(hum).max()
fm = np.clip((t - fire0) / 0.6, 0, 1) * (t < fe); L += hum * 0.05 * fm; R += hum * 0.05 * fm
# ambience: wind (always), birds (day, before ~32 s), crickets (night)
wind = bp(rng.standard_normal(n).astype(np.float32), 150, 900); wind /= np.abs(wind).max(); wm = 0.035 * (0.7 + 0.3 * np.sin(2 * np.pi * 0.11 * t))
L += wind * wm; R += np.roll(wind, 3000) * wm
for _ in range(26):
    t0 = rng.uniform(0.5, 31); m = int(0.18 * sr); tt = np.arange(m) / sr; f0 = rng.uniform(2500, 4200)
    ch = np.sin(2 * np.pi * np.cumsum(f0 + 900 * np.sin(2 * np.pi * 18 * tt)) / sr) * np.sin(np.pi * tt / tt[-1]) ** 2
    put(t0, ch.astype(np.float32), 0.05, rng.uniform(-0.8, 0.8))
night = np.clip((t - 33) / 1.5, 0, 1) * (t < 38.8)
cr = np.sin(2 * np.pi * 4600 * t) * (np.sin(2 * np.pi * 30 * t) > 0.3) * (np.sin(2 * np.pi * 0.9 * t) > 0) * 0.02
L += (cr * night).astype(np.float32); R += (np.roll(cr, 9000) * night).astype(np.float32)
out = np.stack([L, R], 1); out /= np.abs(out).max() + 1e-9; out *= 0.9
sf.write(sys.argv[2], out, sr); print("sfx ok")
