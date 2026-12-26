# Reel cut of the universe-size long video. Kokoro am_michael 1.15 -> voice.wav + timing.json
import json, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
LINES = [
 ("Ninety-four percent of the galaxies you can see, you can never reach.", "Görebildiğin galaksilerin yüzde 94'üne asla ulaşamazsın.", ["94%", "NEVER REACH"]),
 ("A grain of sand held up to the sky hides thousands of galaxies.", "Gökyüzüne tuttuğun bir kum tanesi binlerce galaksiyi saklar.", ["GRAIN OF SAND", "1,000s"]),
 ("The part we can see is ninety-three billion light-years wide.", "Görebildiğimiz kısım 93 milyar ışık-yılı genişliğinde.", ["WE CAN SEE", "93 BILLION"]),
 ("But space keeps stretching, faster and faster.", "Ama uzay giderek daha hızlı genişliyor.", ["SPACE", "STRETCHES"]),
 ("Past eighteen billion light-years, even light could never get there.", "18 milyar ışık-yılının ötesine ışık bile asla varamaz.", ["18 BILLION", "OUT OF REACH"]),
 ("And every year, a hundred and sixty billion more stars slip away. So", "Ve her yıl 160 milyar yıldız daha uzaklaşıyor. Yani…", ["EVERY YEAR", "160 BILLION"]),
]
k = Kokoro("/tmp/claude-0/work/kokoro.onnx", "/tmp/claude-0/work/voices-v1.0.bin")
parts, meta, t, sr = [], [], 0.0, 24000
gap = np.zeros(int(sr * 0.25), np.float32)
for i, (en, tr, kw) in enumerate(LINES):
    a, sr = k.create(en, voice="am_michael", speed=1.15, lang="en-us"); a = a.astype(np.float32)
    idx = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, idx[0] - 200): idx[-1] + (250 if i == len(LINES) - 1 else 900)]
    meta.append({"i": i, "start": round(t, 3), "end": round(t + len(a) / sr, 3), "en": en, "tr": tr, "kw": kw})
    parts.append(a); t += len(a) / sr
    if i < len(LINES) - 1: parts.append(gap); t += len(gap) / sr
audio = np.concatenate(parts); audio = audio / np.abs(audio).max() * 0.89
sf.write("voice.wav", audio, sr)
json.dump({"total": round(t, 3), "lines": meta}, open("timing.json", "w"), indent=1, ensure_ascii=False)
print(round(t, 2), [round(m["end"] - m["start"], 2) for m in meta])
