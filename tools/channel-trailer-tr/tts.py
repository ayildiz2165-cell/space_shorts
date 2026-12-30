# Channel trailer (non-subscribers), Turkish voice (Piper tr_TR-dfki-medium) + English subtitles. 16:9.
import json, subprocess, sys, os, numpy as np, soundfile as sf
M = sys.argv[1]; LS = float(sys.argv[2]) if len(sys.argv) > 2 else 0.95
LINES = [
 ("Ay, her yıl senden üç virgül sekiz santim kaçıyor.", ["AY KAÇIYOR", "3,8 CM / YIL"], "Every year, the Moon drifts 3.8 cm away from you."),
 ("Bir çay kaşığı nötron yıldızı, Everest Dağı kadar ağır.", ["1 ÇAY KAŞIĞI", "= EVEREST"], "One teaspoon of a neutron star weighs as much as Mount Everest."),
 ("Ay'ın karanlık yüzü mü? Aslında hiç karanlık değil.", ["AY'IN KARANLIK YÜZÜ"], "The dark side of the Moon? It isn't dark at all."),
 ("En yakın yıldıza Voyager ile gitsen, yetmiş üç bin yıl sürer.", ["EN YAKIN YILDIZ", "73.000 YIL"], "Travelling to the nearest star on Voyager would take 73,000 years."),
 ("Bu kanalda uzayın en şaşırtıcı gerçeklerini, Türkçe ve kısa anlatıyoruz. Hepsi NASA ve ESA kaynaklarıyla doğrulanmış.", ["UZAYIN EN ŞAŞIRTICI", "GERÇEKLERİ"], "On this channel we explain the most surprising facts about space, in Turkish and in short. All verified with NASA and ESA sources."),
 ("Doğru bilinen yanlışlar, Ay serisi, kara delikler ve evrenin sonu.", ["KARA DELİKLER", "EVRENİN SONU"], "Common myths, the Moon series, black holes and the end of the universe."),
 ("Haftada beş kısa video, her çarşamba da bir Türkçe uzay belgeseli.", ["HAFTADA 5 SHORTS", "ÇARŞAMBA: BELGESEL"], "Five Shorts a week, and a Turkish space documentary every Wednesday."),
 ("Merak ettiğin bir uzay sorusu varsa yorumlara yaz, cevabını biz verelim.", ["SORUNU YORUMA YAZ"], "Got a space question? Write it in the comments and we'll answer it."),
 ("Evreni merak ediyorsan, doğru yerdesin. Abone ol.", ["DOĞRU YERDESİN"], "If you're curious about the universe, you're in the right place. Subscribe."),
]
SP = os.environ["SP"]; sr = 22050; parts = []; meta = []; t = 0.0
for i, (tr, cap, en) in enumerate(LINES):
    out = f"{SP}/l{i}.wav"
    subprocess.run([sys.executable, "-m", "piper", "-m", f"{M}/tr.onnx", "--length-scale", str(LS), "-f", out], input=tr.encode(), check=True, capture_output=True)
    a, sr = sf.read(out, dtype="float32")
    idx = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, idx[0] - 200): idx[-1] + 600]
    gap = np.zeros(int(sr * (0.55 if i in (3, 7) else 0.25)), np.float32)
    meta.append({"i": i, "start": round(t, 3), "end": round(t + len(a) / sr, 3), "tr": tr, "cap": cap, "en": en})
    parts.append(a); t += len(a) / sr
    parts.append(gap); t += len(gap) / sr
audio = np.concatenate(parts + [np.zeros(int(sr * 1.6), np.float32)]); t += 1.6
audio = audio / np.abs(audio).max() * 0.89
sf.write("voice.wav", audio, sr)
json.dump({"total": round(t, 3), "lines": meta}, open("timing.json", "w"), indent=1, ensure_ascii=False)
print(round(t, 2), [round(m["end"] - m["start"], 2) for m in meta])
