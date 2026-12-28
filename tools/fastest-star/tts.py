# Narration for "The fastest star ever seen: S4714, 24,000 km/s" Short. Kokoro am_michael 1.15.
# Facts: Peissker et al. 2020, ApJ 899, 50 (arXiv 2008.04764): S4714 period 12.0 yr, e 0.985,
# periapse ~12.6 AU, v_p ~23,928 km/s (~8 % c); Sgr A* ~4.1 million solar masses, 8.3 kpc.
import json, numpy as np, soundfile as sf, sys
from kokoro_onnx import Kokoro
M = sys.argv[1] if len(sys.argv) > 1 else "/tmp/claude-0/work"
LINES = [
    ("This star is moving at twenty-four thousand kilometers per second.",
     "Bu yıldız saniyede 24.000 kilometre hızla gidiyor."),
    ("That's Earth to the Moon in sixteen seconds.",
     "Yani Dünya'dan Ay'a 16 saniyede."),
    ("It's called S forty-seven fourteen, the fastest star ever seen. Eight percent of light speed.",
     "Adı S4714: görülmüş en hızlı yıldız. Işık hızının yüzde 8'i."),
    ("And it can't escape. Something keeps swinging it, like a sling.",
     "Ve kaçamıyor. Bir şey onu sapan gibi savuruyor."),
    ("It dives in closer than Uranus is to our Sun, then gets flung back out.",
     "Uranüs'ün Güneş'e uzaklığından daha yakına dalıyor, sonra geri fırlatılıyor."),
    ("The something? A black hole, four million times heavier than the Sun, at the heart of our galaxy.",
     "O şey mi? Güneş'ten 4 milyon kat ağır bir kara delik, galaksimizin tam merkezinde."),
    ("Every twelve years it falls back in, and once again,",
     "Her 12 yılda bir yeniden düşüyor ve yine—"),
]
k = Kokoro(f"{M}/kokoro.onnx", f"{M}/voices-v1.0.bin")
parts, meta, t, sr = [], [], 0.0, 24000
gap = np.zeros(int(sr * 0.10), dtype=np.float32)
for i, (en, tr) in enumerate(LINES):
    a, sr = k.create(en, voice="am_michael", speed=1.15, lang="en-us")
    a = a.astype(np.float32)
    idx = np.where(np.abs(a) > 0.01)[0]
    a = a[max(0, idx[0] - 300): idx[-1] + (300 if i == len(LINES) - 1 else 700)]
    meta.append({"i": i, "start": round(t, 3), "end": round(t + len(a) / sr, 3), "en": en, "tr": tr})
    parts.append(a); t += len(a) / sr
    if i < len(LINES) - 1:
        parts.append(gap); t += len(gap) / sr
audio = np.concatenate(parts)
audio = audio / max(1e-6, np.abs(audio).max()) * 0.89
sf.write("voice.wav", audio, sr)
json.dump({"total": round(t, 3), "lines": meta}, open("timing.json", "w"), indent=1, ensure_ascii=False)
print(round(t, 2), [round(m["end"] - m["start"], 2) for m in meta])
