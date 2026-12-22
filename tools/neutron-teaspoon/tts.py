# Narration for "One teaspoon = Mount Everest" (neutron star Short). Kokoro am_michael.
import json, numpy as np, soundfile as sf, sys
from kokoro_onnx import Kokoro
M = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/work"
LINES = [
    ("One teaspoon of this star weighs as much as Mount Everest.",
     "Bu yıldızın tek bir çay kaşığı, Everest Dağı kadar ağır."),
    ("It's a neutron star. The crushed core left behind when a giant star explodes.",
     "Bu bir nötron yıldızı: dev bir yıldız patlayınca geriye kalan ezilmiş çekirdek."),
    ("About one point four Suns, squeezed into a ball just twenty kilometers wide.",
     "Yaklaşık 1,4 Güneş kütlesi, sadece 20 km genişliğinde bir topa sıkışmış."),
    ("Gravity crushes its atoms until almost nothing is left but neutrons.",
     "Kütleçekimi atomları öyle eziyor ki geriye neredeyse sadece nötronlar kalıyor."),
    ("Some spin seven hundred sixteen times a second. Faster than a kitchen blender.",
     "Bazıları saniyede 716 kez dönüyor. Mutfak blenderından bile hızlı."),
    ("Technically, it's not even a real star anymore. It burns no fuel.",
     "Aslında artık gerçek bir yıldız bile sayılmaz. Hiç yakıt yakmıyor."),
    ("So please, don't try to scoop it up. Because one teaspoon",
     "Yani sakın onu kaşıklamaya kalkma. Çünkü tek bir çay kaşığı…"),
]
k = Kokoro(f"{M}/kokoro.onnx", f"{M}/voices-v1.0.bin")
parts, meta, t, sr = [], [], 0.0, 24000
gap = np.zeros(int(sr * 0.12), dtype=np.float32)
for i, (en, tr) in enumerate(LINES):
    a, sr = k.create(en, voice="am_michael", speed=1.15, lang="en-us")
    a = a.astype(np.float32)
    idx = np.where(np.abs(a) > 0.01)[0]
    a = a[max(0, idx[0] - 300): idx[-1] + (300 if i == len(LINES) - 1 else 900)]
    meta.append({"i": i, "start": round(t, 3), "end": round(t + len(a) / sr, 3), "en": en, "tr": tr})
    parts.append(a); t += len(a) / sr
    if i < len(LINES) - 1:
        parts.append(gap); t += len(gap) / sr
audio = np.concatenate(parts)
audio = audio / max(1e-6, np.abs(audio).max()) * 0.89
sf.write("voice.wav", audio, sr)
json.dump({"total": round(t, 3), "lines": meta}, open("timing.json", "w"), indent=1, ensure_ascii=False)
print(round(t, 2), [round(m["end"] - m["start"], 2) for m in meta])
