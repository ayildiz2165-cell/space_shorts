# REAL NASA space-sound bed: Chandra galactic-centre sonification (slowed, reverberated) everywhere, + Van Allen Probes whistlers
# (Earth's magnetosphere) rising under the Earth-globe scenes. No hits, no whooshes.
import json, subprocess, numpy as np, soundfile as sf
SND = "/tmp/claude-0/work/snd"; sr = 48000
T = json.load(open("timing.json")); tot = T["total"]; n = int((tot + 1) * sr)
def fx(src, flt, out):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{SND}/{src}", "-af", flt, "-ac", "2", "-ar", str(sr), out], check=True)
    a, _ = sf.read(out, dtype="float32"); return a
REV = "anull"  # 2027-01-02 Ayhan: "aşırı yankı" -> no multi-tap echo on the bed
gal = fx("sonify_galactic_all.wav", f"atrim=0:61,rubberband=tempo=0.5:pitch=0.75,lowpass=f=2400,highpass=f=45,{REV},loudnorm=I=-20", "/tmp/claude-0/work/moon/gal.wav")
wh = fx("whistler.wav", f"rubberband=tempo=0.8:pitch=0.85,highpass=f=180,lowpass=f=5000,{REV},loudnorm=I=-22", "/tmp/claude-0/work/moon/wh.wav")
def loop(a, length, xf=4.0):
    out = np.zeros((length, 2), np.float32); x = int(xf * sr); pos = 0
    fi = np.sin(np.linspace(0, np.pi / 2, x))[:, None]; fo = np.cos(np.linspace(0, np.pi / 2, x))[:, None]
    while pos < length:
        s = a.copy(); s[:x] *= fi; s[-x:] *= fo; e = min(length, pos + len(s)); out[pos:e] += s[:e - pos]; pos += len(s) - x
    return out
g = loop(gal, n); w = loop(wh, n)
t = np.arange(n) / sr; m = np.zeros(n, np.float32)
EARTH = {"delay", "bary", "tides", "tmyth", "days", "spin", "debate"}
scenes = []
for i, l in enumerate(T["lines"]):
    if not scenes or scenes[-1][0] != l["scene"]: scenes.append([l["scene"], l["start"], l["end"]])
    else: scenes[-1][2] = l["end"]
for s, a, b in scenes:
    if s in EARTH: m[int(a * sr):int((b + 0.6) * sr)] = 1.0
k = int(1.5 * sr); cs = np.cumsum(np.pad(m, (k // 2, k - k // 2)), dtype=np.float64); m = ((cs[k:] - cs[:-k]) / k)[:n].astype(np.float32)
bed = g * 0.55 + w * (0.15 + 0.6 * m)[:, None]
bed /= np.abs(bed).max() + 1e-9; sf.write("/tmp/claude-0/work/moon/bed.wav", bed * 0.8, sr); print("bed ok")
