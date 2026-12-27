# Sunday Turkish-narration Short: "Ay her yıl 3,8 cm uzaklaşıyor". Piper tr_TR-dfki-medium.
# Each line: (spoken Turkish with numbers in words, big Turkish caption chunks, English subtitle)
import json, subprocess, sys, numpy as np, soundfile as sf
M = sys.argv[1]
LS = float(sys.argv[2]) if len(sys.argv) > 2 else 0.85
LINES = [
 ("Ay, her yıl senden üç virgül sekiz santim kaçıyor.", ["AY KAÇIYOR", "3,8 CM / YIL"],
  "The Moon runs away from you 3.8 cm every year."),
 ("Tam tırnağının uzadığı hızda.", ["TIRNAĞIN", "KADAR HIZLI"],
  "Exactly as fast as your fingernails grow."),
 ("Astronotlar Ay'a ayna bıraktı. Lazerle hâlâ ölçüyoruz.", ["AYNA", "+ LAZER"],
  "Astronauts left mirrors on the Moon. We still measure it with lasers."),
 ("Bin dokuz yüz altmış dokuzdan beri, yaklaşık iki metre uzaklaştı.", ["1969'DAN BERİ", "+2 METRE"],
  "Since 1969 it has drifted about two meters farther away."),
 ("Bir virgül dört milyar yıl önce Ay daha yakındı. Bir gün, sadece on sekiz saatti.", ["1,4 MİLYAR YIL", "GÜN = 18 SAAT"],
  "1.4 billion years ago the Moon was closer. A day lasted just 18 hours."),
 ("Peki Ay bizi terk edecek mi? Hayır. Ondan önce Güneş şişip, ikimizi de yutacak.", ["TERK EDER Mİ?", "HAYIR"],
  "So will the Moon ever leave us? No. The Sun will swell and swallow us both first."),
 ("Ama o güne kadar, her yıl...", ["O GÜNE", "KADAR…"],
  "But until that day, every year…"),
]
sr = 22050; parts = []; meta = []; t = 0.0
gap = np.zeros(int(sr * 0.12), np.float32)
for i, (tr, cap, en) in enumerate(LINES):
    out = f"/tmp/claude-0/-home-claude-space-shorts/fee7f57c-1aed-5739-9199-d197d0f473e3/scratchpad/m/l{i}.wav"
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
