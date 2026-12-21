"""Short (Reel): AI finds what Ctrl+F can't (meaning search). Kokoro -> voice.wav + timing.json"""
import json, sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
# (spoken, English keyword caption, Turkish subtitle)
LINES = [
    ("Paid time off. That's what your file says. But you ask about vacation days.",
     "Your file: PAID TIME OFF. You ask: VACATION DAYS.",
     "Dosyanda \"ücretli izin\" yazıyor. Sen ise \"tatil günleri\"ni soruyorsun."),
    ("Zero shared words. Control F finds nothing.",
     "ZERO shared words. Ctrl+F finds NOTHING.",
     "Ortak kelime sıfır. Ctrl+F hiçbir şey bulamaz."),
    ("But AI turns every paragraph into numbers. A point on a map of meaning.",
     "AI turns text into NUMBERS. A point on a MAP of meaning.",
     "Ama yapay zekâ her paragrafı sayılara çevirir: anlam haritasında bir nokta."),
    ("Similar meanings land side by side.",
     "Similar meanings land SIDE BY SIDE.",
     "Benzer anlamlar yan yana düşer."),
    ("Parking rules? Way over there.",
     "PARKING rules? Way over THERE.",
     "Otopark kuralları mı? Çok uzakta."),
    ("Your question lands right next to the answer. Page forty two.",
     "Your question lands next to the ANSWER. Page 42.",
     "Sorun, cevabın tam yanına düşer: sayfa 42."),
    ("That's why AI still finds it, when your file only says...",
     "That's why AI still FINDS it, when your file only says…",
     "Bu yüzden yapay zekâ yine de bulur, dosyanda sadece şu yazsa bile…"),
]
k = Kokoro(sys.argv[1], sys.argv[2]); sr = 24000
parts, meta, t = [], [], 0.0
gap = np.zeros(int(sr * 0.12), dtype=np.float32)
for i, (line, cap, tr) in enumerate(LINES):
    a, sr = k.create(line, voice="am_michael", speed=1.15, lang="en-us"); a = a.astype(np.float32)
    idx = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, idx[0] - 200): idx[-1] + 600]
    meta.append({"i": i, "start": t, "end": t + len(a) / sr, "cap": cap, "tr": tr})
    parts.append(a); t += len(a) / sr
    if i < len(LINES) - 1: parts.append(gap); t += len(gap) / sr
audio = np.concatenate(parts); audio = audio / np.abs(audio).max() * 0.89
sf.write("voice.wav", audio, sr)
json.dump({"total": t, "lines": meta}, open("timing.json", "w"), indent=1, ensure_ascii=False)
print(round(t, 2), [round(m["end"] - m["start"], 2) for m in meta])
