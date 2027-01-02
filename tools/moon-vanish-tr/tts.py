# Piper tr_TR-dfki-medium narration (GERİLİM settings), one call per sentence (cached) -> voice_raw.wav + timing.json; then FX -> voice.wav
import json, subprocess, sys, os, hashlib, numpy as np, soundfile as sf
from script import LINES
M = "/tmp/claude-0/work"; LS = "0.9"
CACHE = f"{M}/ttscache"; os.makedirs(CACHE, exist_ok=True)
sr = 22050; LEAD, CH_GAP = 0.25, 3.0
parts = [np.zeros(int(sr * LEAD), np.float32)]; t = LEAD; meta = []; chapters = []; prev_ch = 0
for i, (ch, scene, tr, en, pause) in enumerate(LINES):
    if ch != prev_ch:
        chapters.append({"ch": ch, "start": round(t, 3)})
        parts.append(np.zeros(int(sr * CH_GAP), np.float32)); t += CH_GAP; prev_ch = ch
    cp = f"{CACHE}/{hashlib.md5((tr + LS).encode()).hexdigest()}.wav"
    if not os.path.exists(cp):
        subprocess.run([sys.executable, "-m", "piper", "-m", f"{M}/tr.onnx", "--length-scale", LS, "--noise-scale", "0.75", "--noise-w", "0.9", "-f", cp],
                       input=tr.encode(), check=True, capture_output=True)
    a, sr = sf.read(cp, dtype="float32")
    idx = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, idx[0] - 200): idx[-1] + 700]
    meta.append({"i": i, "ch": ch, "scene": scene, "start": round(t, 3), "end": round(t + len(a) / sr, 3), "tr": tr, "en": en})
    parts.append(a); t += len(a) / sr
    parts.append(np.zeros(int(sr * pause), np.float32)); t += pause
parts.append(np.zeros(int(sr * 1.5), np.float32)); t += 1.5
audio = np.concatenate(parts); audio = audio / np.abs(audio).max() * 0.89
sf.write("voice_raw.wav", audio, sr)
json.dump({"total": round(t, 3), "chapters": chapters, "lines": meta}, open("timing.json", "w"), indent=1, ensure_ascii=False)
fx = ("rubberband=pitch=0.95:formant=preserved,highpass=f=70,equalizer=f=130:t=q:w=1:g=4,equalizer=f=3200:t=q:w=1.2:g=2.5,"
      "acompressor=threshold=0.08:ratio=3:attack=8:release=120:makeup=2,aecho=0.8:0.5:45|90:0.12|0.06")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "voice_raw.wav", "-af", fx, "-ar", "48000", "voice.wav"], check=True)
sp = sum(m["end"] - m["start"] for m in meta)
print("total", round(t, 1), "speech", round(sp, 1), round(sp / (t - CH_GAP * len(chapters)) * 100), "%", [c["start"] for c in chapters])
