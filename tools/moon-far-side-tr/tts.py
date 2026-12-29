# Tuesday Turkish Short (Doğru Bilinen Yanlış #1 / Ay serisi #2): "Ay'ın karanlık yüzü diye bir şey yok".
# Piper tr_TR-dfki-medium. Each line: (spoken Turkish with numbers as words, caption chunks, English subtitle)
import json, subprocess, sys, os, numpy as np, soundfile as sf
M = sys.argv[1]
LS = float(sys.argv[2]) if len(sys.argv) > 2 else 0.85
LINES = [
 ("Ay'ın karanlık yüzü diye bir şey yok.", ["KARANLIK YÜZ", "YANLIŞ"],
  "There is no such thing as the dark side of the Moon."),
 ("Arka yüzü de, tam ön yüzü kadar güneş alıyor.", ["ARKA YÜZ", "AYNI GÜNEŞ"],
  "Its far side gets just as much sunlight as the near side."),
 ("Ay'ı hiç göremediğin yeni ay gecelerinde, arka yüzü pırıl pırıl gündüz.", ["YENİ AY GECESİ", "ARKASI GÜNDÜZ"],
  "On new-moon nights, when you can't see the Moon at all, its far side is in bright daylight."),
 ("Çünkü Ay kendi etrafında yirmi yedi günde döner. Dünya'nın etrafında da, yirmi yedi günde.", ["KENDİ ETRAFINDA 27,3 GÜN", "DÜNYA ETRAFINDA 27,3 GÜN"],
  "Because the Moon spins once every 27 days, and it circles Earth every 27 days too."),
 ("Bu yüzden bize hep aynı yüzünü gösterir. Arkasını ilk kez, bin dokuz yüz elli dokuzda bir uzay aracı fotoğrafladı.", ["HEP AYNI YÜZ", "İLK FOTOĞRAF: 1959"],
  "So it always shows us the same face. A spacecraft first photographed the other side in 1959."),
 ("Yani ona karanlık dememizin sebebi ışık değil. Onu hiç görmememiz.", ["SEBEP IŞIK DEĞİL", "HİÇ GÖRMEMEMİZ"],
  "So we call it dark not because of light, but because we never get to see it."),
 ("Ama hâlâ herkes der ki...", ["AMA HERKES DER Kİ…"],
  "But everyone still says…"),
]
SP = os.environ["SP"]
sr = 22050; parts = []; meta = []; t = 0.0
gap = np.zeros(int(sr * 0.12), np.float32)
for i, (tr, cap, en) in enumerate(LINES):
    out = f"{SP}/l{i}.wav"
    subprocess.run([sys.executable, "-m", "piper", "-m", f"{M}/tr.onnx", "--length-scale", str(LS), "-f", out],
                   input=tr.encode(), check=True, capture_output=True)
    a, sr = sf.read(out, dtype="float32")
    idx = np.where(np.abs(a) > 0.01)[0]
    a = a[max(0, idx[0] - 200): idx[-1] + (150 if i == len(LINES) - 1 else 600)]
    meta.append({"i": i, "start": round(t, 3), "end": round(t + len(a) / sr, 3), "tr": tr, "cap": cap, "en": en})
    parts.append(a); t += len(a) / sr
    if i < len(LINES) - 1: parts.append(gap); t += len(gap) / sr
audio = np.concatenate(parts); audio = audio / np.abs(audio).max() * 0.89
sf.write("voice.wav", audio, sr)
json.dump({"total": round(t, 3), "lines": meta}, open("timing.json", "w"), indent=1, ensure_ascii=False)
print(round(t, 2), [round(m["end"] - m["start"], 2) for m in meta])
