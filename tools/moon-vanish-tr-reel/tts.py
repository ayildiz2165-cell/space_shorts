import json, subprocess, sys, os, hashlib, numpy as np, soundfile as sf
from script import LINES
M = "/tmp/claude-0/work"; LS = "0.85"; CACHE = f"{M}/ttscache"; os.makedirs(CACHE, exist_ok=True)
sr = 22050; parts = [np.zeros(int(sr * 0.08), np.float32)]; t = 0.08; meta = []
for i, (sc, tr, en, cap) in enumerate(LINES):
    cp = f"{CACHE}/{hashlib.md5((tr + LS + 'r').encode()).hexdigest()}.wav"
    if not os.path.exists(cp):
        subprocess.run([sys.executable, "-m", "piper", "-m", f"{M}/tr.onnx", "--length-scale", LS, "--noise-scale", "0.75", "--noise-w", "0.9", "-f", cp], input=tr.encode(), check=True, capture_output=True)
    a, sr = sf.read(cp, dtype="float32"); idx = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, idx[0] - 150): idx[-1] + (300 if i == len(LINES) - 1 else 600)]
    meta.append({"scene": sc, "start": round(t, 3), "end": round(t + len(a) / sr, 3), "tr": tr, "en": en, "cap": cap})
    parts.append(a); t += len(a) / sr
    g = 0.0 if i == len(LINES) - 1 else 0.12; parts.append(np.zeros(int(sr * g), np.float32)); t += g
audio = np.concatenate(parts); audio = audio / np.abs(audio).max() * 0.89; sf.write("voice_raw.wav", audio, sr)
json.dump({"total": round(t, 3), "lines": meta}, open("timing.json", "w"), indent=1, ensure_ascii=False)
fx = ("rubberband=pitch=0.95:formant=preserved,highpass=f=70,equalizer=f=130:t=q:w=1:g=4,equalizer=f=3200:t=q:w=1.2:g=2.5,"
      "acompressor=threshold=0.08:ratio=3:attack=8:release=120:makeup=2,aecho=0.8:0.5:45|90:0.12|0.06")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "voice_raw.wav", "-af", fx, "-ar", "48000", "voice.wav"], check=True)
print("total", round(t, 2))
