"""Short: Why AI guesses instead of saying "I don't know". Kokoro TTS -> voice.wav + timing.json"""
import json, sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

# (spoken, on-screen caption, Turkish subtitle)
LINES = [
    ("Your AI would rather guess than say, I don't know.",
     "Your AI would rather GUESS than say \"I don't know.\"",
     "Yapay zekân \"bilmiyorum\" demektense tahmin etmeyi seçer."),
    ("It learned by predicting the next word, in huge amounts of text.",
     "It learned by predicting the next word in huge amounts of text.",
     "Devasa metinlerde bir sonraki kelimeyi tahmin ederek öğrendi."),
    ("Patterns are easy. But a random fact, like someone's birthday, can't be predicted.",
     "Patterns are easy. But a random fact, like a birthday, can't be predicted.",
     "Kalıplar kolay. Ama doğum günü gibi rastgele bir bilgi tahmin edilemez."),
    ("Then it's graded like a multiple choice test.",
     "Then it's graded like a multiple-choice test.",
     "Sonra çoktan seçmeli bir sınav gibi puanlanır."),
    ("A guess has a one in three hundred sixty-five chance. I don't know, scores zero.",
     "A guess has a 1 in 365 chance. \"I don't know\" scores ZERO.",
     "Tahminin 365'te 1 şansı var. \"Bilmiyorum\" ise sıfır puan alır."),
    ("So guessing wins the scoreboard. And you get a confident, wrong answer.",
     "So guessing wins the scoreboard. You get a confident, WRONG answer.",
     "Tahmin skor tablosunu kazanır; sen de emin ama yanlış bir cevap alırsın."),
    ("The fix? Tell it: if you're not sure, say I don't know.",
     "The fix? Tell it: \"If you're not sure, say I don't know.\"",
     "Çözüm mü? Ona şunu yaz: \"Emin değilsen, bilmiyorum de.\""),
    ("Follow for a new video every day.",
     "Follow for a new video every day.",
     "Her gün yeni bir video için takip et."),
]
k = Kokoro(sys.argv[1], sys.argv[2])
sr = 24000
parts, meta, t = [], [], 0.0
gap = np.zeros(int(sr * 0.26), dtype=np.float32)
lead = np.zeros(int(sr * 0.12), dtype=np.float32)
parts.append(lead); t += len(lead) / sr
for i, (line, cap, tr) in enumerate(LINES):
    a, sr = k.create(line, voice="am_michael", speed=1.1, lang="en-us")
    a = a.astype(np.float32)
    idx = np.where(np.abs(a) > 0.01)[0]
    a = a[max(0, idx[0] - 400): idx[-1] + 1200]
    meta.append({"i": i, "start": t, "end": t + len(a) / sr, "cap": cap, "tr": tr})
    parts.append(a); t += len(a) / sr
    parts.append(gap); t += len(gap) / sr
audio = np.concatenate(parts)
audio = audio / max(1e-6, np.abs(audio).max()) * 0.89
sf.write("voice.wav", audio, sr)
json.dump({"total": t, "lines": meta}, open("timing.json", "w"), indent=1, ensure_ascii=False)
print(round(t, 2), [round(m["end"] - m["start"], 2) for m in meta])
