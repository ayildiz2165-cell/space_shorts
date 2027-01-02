"""Per-scene ORIGINAL score with real sampled instruments (FluidSynth + FluidR3_GM, MIT) — royalty-free because we compose it.
Each scene type gets its own cue (Ayhan 2026-12-30: "tüm video boyunca aynı ses olmasın, konuya/görsele uygun müzik").
  python3 score.py cues.json OUTDIR      cues.json = [{"type": "mystery_build", "start": 0, "dur": 16, "silence_at": 15.2}, ...]
Cue types: mystery_build (black hole: low strings, choir, sparse piano, cello ostinato + timpani ROLL crescendo, cut to silence),
  wonder (rings/moons: celesta + harp arpeggios, Lydian strings, soft choir, horn line), majestic (giant planets: horns, low strings,
  tremolo storm, choir swell at the reveal), home (Earth: piano melody, warm strings, cello), awe (reveal/inside: choir + strings swell),
  calm (outro/questions: piano + pad). Apt: fluidsynth fluid-soundfont-gm."""
import sys, json, math, subprocess, os, numpy as np, soundfile as sf, mido
SF2 = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
class Song:
    def __init__(self, bpm):
        self.bpm = bpm; self.ev = []   # (time_s, msg)
    def prog(self, ch, p, vol=100, rev=110, cho=20, pan=64):
        for m in (mido.Message("program_change", channel=ch, program=p), mido.Message("control_change", channel=ch, control=7, value=vol),
                  mido.Message("control_change", channel=ch, control=91, value=rev), mido.Message("control_change", channel=ch, control=93, value=cho),
                  mido.Message("control_change", channel=ch, control=10, value=pan)):
            self.ev.append((0.0, m))
    def note(self, ch, n, t, d, v=70):
        self.ev.append((t, mido.Message("note_on", channel=ch, note=int(n), velocity=int(max(1, min(127, v))))))
        self.ev.append((t + d, mido.Message("note_off", channel=ch, note=int(n), velocity=0)))
    def expr(self, ch, pts):
        """expression (CC11) automation: list of (t, 0..127), linear, 20 steps/s"""
        for (a, va), (b, vb) in zip(pts, pts[1:]):
            k = max(1, int((b - a) * 20))
            for i in range(k + 1):
                self.ev.append((a + (b - a) * i / k, mido.Message("control_change", channel=ch, control=11, value=int(va + (vb - va) * i / k))))
    def save(self, path):
        mf = mido.MidiFile(ticks_per_beat=480); tr = mido.MidiTrack(); mf.tracks.append(tr)
        tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(120)))
        last = 0
        for t, m in sorted(self.ev, key=lambda e: (e[0], e[1].type != "note_off")):
            tick = int(round(t * 960)); m = m.copy(time=max(0, tick - last)); last = max(last, tick); tr.append(m)
        mf.save(path)
def chord_pad(s, ch, chords, v=60):
    for (t, d, notes) in chords:
        for n in notes: s.note(ch, n, t, d + 0.3, v)
def cue_mystery_build(dur, silence_at=None):
    s = Song(60); end = silence_at or dur
    s.prog(0, 43, 110, 90); s.prog(1, 42, 105, 90); s.prog(2, 48, 95, 120); s.prog(3, 53, 85, 127, 40); s.prog(4, 0, 80, 127, 0, 70); s.prog(5, 47, 100, 80)
    s.note(0, 26, 0.2, end - 0.3, 75); s.expr(0, [(0, 40), (end * 0.6, 80), (end - 0.4, 120), (end, 0)])
    chords = [(0.3, 4, [50, 57, 62, 64]), (4.3, 4, [46, 53, 57, 64]), (8.3, 3.5, [43, 50, 55, 57]), (11.8, end - 11.9, [45, 52, 55, 58])]
    chord_pad(s, 2, [(a, min(d, end - a - 0.1), n) for a, d, n in chords if a < end], 62)
    s.expr(2, [(0, 30), (4, 70), (end - 0.5, 115), (end, 0)])
    s.note(3, 74, 3.0, end - 3.2, 55); s.note(3, 81, 6.0, end - 6.2, 50); s.expr(3, [(0, 0), (3, 20), (end - 0.6, 110), (end, 0)])
    for t, n in [(1.0, 74), (2.6, 81), (4.0, 77), (5.5, 76), (7.2, 74), (8.6, 81), (10.0, 75)]:
        if t < end - 1: s.note(4, n, t, 2.2, 52)
    k = 9.0; pat = [38, 38, 41, 38, 40, 38, 39, 38]; i = 0
    while k < end - 0.25:                                   # cello ostinato, accelerating feel via crescendo
        s.note(1, pat[i % 8], k, 0.42, 50 + 60 * (k - 9) / max(1, end - 9)); k += 0.5; i += 1
    s.note(1, 38, 0.3, 8.5, 60); s.expr(1, [(0, 50), (9, 70), (end - 0.3, 127), (end, 0)])
    k = 11.0
    while k < end - 0.1:                                    # timpani ROLL (fast soft strokes), crescendo — no single "hits"
        s.note(5, 38, k, 0.06, 18 + 80 * ((k - 11) / max(0.1, end - 11)) ** 1.5); k += 0.07
    return s
def cue_wonder(dur):
    s = Song(72); s.prog(0, 8, 90, 127, 30, 50); s.prog(1, 46, 95, 110, 0, 78); s.prog(2, 48, 90, 120); s.prog(3, 52, 75, 127); s.prog(4, 60, 85, 110)
    chords = [[53, 57, 60, 64, 71], [57, 60, 64, 67], [50, 57, 62, 65], [46, 53, 58, 62, 69]]   # Fmaj7#11, Am7, Dm9, Bbmaj9
    seg = dur / 4
    for k, c in enumerate(chords):
        a = k * seg; chord_pad(s, 2, [(a + 0.1, seg, [n - 12 for n in c[:3]] + c[3:])], 55)
        arp = [c[0] + 12, c[1] + 12, c[2] + 12, c[3] + 12, c[-1] + 12, c[3] + 12, c[2] + 12, c[1] + 12]
        t = a + 0.1; i = 0
        while t < a + seg - 0.05: s.note(0, arp[i % 8], t, 0.5, 48 + 10 * math.sin(i)); t += 60 / 72 / 4; i += 1
        t = a + 0.1; harp = [c[0] - 12, c[0], c[1], c[2], c[0] + 12]
        for j, n in enumerate(harp): s.note(1, n, t + j * 0.22, 2.0, 55)
    s.expr(2, [(0, 30), (dur * 0.4, 90), (dur - 1, 100), (dur, 40)])
    s.note(3, 72, dur * 0.25, dur * 0.7, 45); s.expr(3, [(0, 0), (dur * 0.3, 60), (dur, 30)])
    for t, n, d in [(dur * 0.3, 72, 1.6), (dur * 0.45, 76, 1.2), (dur * 0.55, 74, 2.4), (dur * 0.75, 69, 2.8)]: s.note(4, n, t, d, 55)
    return s
def cue_majestic(dur, storm=(5, 10), reveal=12.0):
    s = Song(64); s.prog(0, 60, 95, 110); s.prog(1, 48, 95, 120); s.prog(2, 43, 105, 90); s.prog(3, 44, 85, 110); s.prog(4, 52, 85, 127); s.prog(5, 47, 95, 90)
    seg = dur / 4; chords = [[48, 55, 60, 63], [44, 51, 56, 60], [51, 58, 63, 67], [46, 53, 58, 62]]   # Cm, Ab, Eb, Bb
    for k, c in enumerate(chords):
        chord_pad(s, 1, [(k * seg + 0.1, seg, c)], 60); s.note(2, c[0] - 12, k * seg + 0.1, seg, 70)
    s.expr(1, [(0, 40), (reveal, 85), (dur - 1, 120), (dur, 50)])
    for t, n, d in [(0.8, 60, 2.5), (3.5, 63, 1.5), (5.0, 67, 3.0), (8.5, 65, 1.5), (10.0, 63, 2.0), (reveal + 0.5, 72, 4.0)]:
        if t < dur - 0.5: s.note(0, n, t, min(d, dur - t - 0.2), 70)
    a, b = storm
    for n in (36, 43, 48): s.note(3, n, a, b - a, 70)     # tremolo strings under the storm close-up
    s.expr(3, [(0, 0), (a, 0), (a + 1.5, 110), (b - 1, 110), (b + 0.5, 0), (dur, 0)])
    for n in (60, 67, 72, 75): s.note(4, n, reveal, dur - reveal, 60)
    s.expr(4, [(0, 0), (reveal, 0), (reveal + 2.5, 120), (dur, 80)])
    k = reveal - 2.0
    while k < reveal + 0.8: s.note(5, 36, k, 0.06, 15 + 70 * ((k - reveal + 2) / 2.8) ** 1.6); k += 0.07
    return s
def cue_home(dur, reveal=13.0):
    s = Song(70); s.prog(0, 0, 95, 100, 0, 60); s.prog(1, 48, 90, 120); s.prog(2, 42, 90, 100); s.prog(3, 52, 80, 127); s.prog(4, 43, 95, 90)
    seg = dur / 4; chords = [[43, 55, 59, 62], [42, 54, 57, 62], [40, 52, 55, 59], [36, 52, 55, 60]]   # G, D/F#, Em, C
    for k, c in enumerate(chords):
        chord_pad(s, 1, [(k * seg + 0.1, seg, c[1:])], 55); s.note(4, c[0] - 12, k * seg + 0.1, seg, 60)
        for j, n in enumerate([c[0] + 12, c[2] + 12, c[3] + 12, c[2] + 12]): s.note(0, n, k * seg + 0.1 + j * seg / 4, seg / 4 + 0.6, 45)
    mel = [(0.6, 74, 1.4), (2.2, 71, 0.9), (3.2, 72, 1.6), (5.0, 74, 2.4), (8.0, 76, 1.2), (9.3, 74, 0.8), (10.2, 71, 2.0), (reveal + 0.4, 79, 3.0)]
    for t, n, d in mel:
        if t < dur - 0.4: s.note(0, n, t, d, 62)
    s.note(2, 55, 4.5, 4, 55); s.note(2, 52, 8.6, 4, 55); s.expr(2, [(0, 50), (dur, 90)])
    s.expr(1, [(0, 40), (reveal, 80), (dur - 1, 115), (dur, 60)])
    for n in (67, 71, 74): s.note(3, n, reveal, dur - reveal, 55)
    s.expr(3, [(0, 0), (reveal, 0), (reveal + 2.5, 115), (dur, 70)])
    return s
def cue_calm(dur):
    s = Song(66); s.prog(0, 0, 90, 110); s.prog(1, 89, 80, 127)
    for k, c in enumerate([[57, 60, 64], [53, 57, 60], [55, 59, 62], [52, 55, 59]]):
        chord_pad(s, 1, [(k * dur / 4, dur / 4, c)], 50)
        for j, n in enumerate(c + [c[1] + 12]): s.note(0, n + 12, k * dur / 4 + j * 0.6, 1.8, 42)
    return s
def cue_suspense(dur, reveal=None, key=40):
    """Tension + curiosity from second 0 (Ayhan 2027-01-02: "gerilimli ve merak uyandıran müzik"): low drone, quiet pulsing cello ostinato that
    tightens, tremolo strings creeping up in semitones, sparse unresolved piano question motif, choir swell; drops to near-silence just before
    `reveal`, then opens on a wide suspended chord that never resolves (loop-friendly). No hits, booms or risers."""
    s = Song(60); rv = reveal if reveal else dur + 9; stop = min(dur, rv - 0.45) if reveal else dur
    s.prog(0, 43, 115, 90); s.prog(1, 42, 100, 70, 10, 50); s.prog(2, 44, 92, 110, 20, 78); s.prog(3, 53, 88, 127, 40); s.prog(4, 0, 92, 127, 0, 70); s.prog(5, 48, 105, 120)
    s.note(0, key - 12, 0.0, stop, 85); s.note(0, key - 5, 0.0, stop, 55); s.expr(0, [(0, 80), (stop * 0.7, 105), (stop, 20)])
    pat = [0, 0, 1, 0, 0, 6, 0, 1]; t = 0.0; i = 0                       # pulse: root, flat second, tritone
    while t < stop - 0.1:
        q = t / stop; step = 0.5 if q < 0.55 else 0.25
        s.note(1, key + pat[i % 8], t, step * 0.75, 42 + 45 * q + (10 if i % 4 == 0 else 0)); t += step; i += 1
    seg = max(1.5, stop / 5)                                             # tremolo cluster climbs by semitones
    for j in range(6):
        a = j * seg
        if a < stop: [s.note(2, key + 24 + j + iv, a, min(seg + 0.2, stop - a), 50 + 6 * j) for iv in (0, 1 if j % 2 else 7)]
    s.expr(2, [(0, 25), (stop * 0.5, 60), (stop - 0.3, 120), (stop, 0)])
    s.note(3, key + 24, stop * 0.35, stop * 0.65, 62); s.note(3, key + 30, stop * 0.6, stop * 0.4, 58); s.expr(3, [(0, 0), (stop * 0.35, 15), (stop - 0.3, 115), (stop, 0)])
    for a, n in [(0.35, 31), (0.95, 32), (1.55, 27), (4.1, 31), (4.7, 32), (5.3, 34), (8.1, 31), (8.7, 32), (9.3, 27), (12.1, 31), (12.7, 32), (13.3, 38), (17.0, 31), (17.6, 32), (18.2, 27)]:
        if a < stop - 0.4: s.note(4, key + 12 + n, a, 2.4, 60)
    if reveal:
        d = dur - reveal
        for n in (-12, 0, 7, 14, 17, 24): s.note(5, key + n, reveal, d, 88)
        for n in (24, 31, 38): s.note(3, key + n, reveal, d, 80)
        s.note(0, key - 12, reveal, d, 100); s.expr(5, [(reveal, 70), (reveal + min(1.2, d / 2), 127), (dur, 75)]); s.expr(3, [(reveal, 60), (reveal + min(1.5, d / 2), 120), (dur, 50)]); s.expr(0, [(reveal, 110), (dur, 70)])
        for k, n in enumerate((31, 36, 43)): s.note(4, key + 12 + n, reveal + 0.5 + 0.6 * k, 2.4, 62)
    return s
CUES = {"suspense": cue_suspense, "mystery_build": cue_mystery_build, "wonder": cue_wonder, "majestic": cue_majestic, "home": cue_home, "calm": cue_calm}
def render(cue, out):
    kw = {k: v for k, v in cue.items() if k not in ("type", "start", "dur")}
    s = CUES[cue["type"]](cue["dur"], **kw); mid = out.replace(".wav", ".mid"); s.save(mid)
    subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.7", "-R", "1", "-C", "1", "-r", "48000", "-F", out, SF2, mid], check=True, capture_output=True)
if __name__ == "__main__":
    cues = json.load(open(sys.argv[1])); outd = sys.argv[2]; os.makedirs(outd, exist_ok=True)
    total = max(c["start"] + c["dur"] for c in cues) + 3; sr = 48000; mix = np.zeros((int(total * sr), 2), np.float32)
    for i, c in enumerate(cues):
        p = f"{outd}/cue{i}_{c['type']}.wav"; render(c, p); a, _ = sf.read(p, dtype="float32")
        if a.ndim == 1: a = np.stack([a, a], 1)
        n = min(len(a), int((c["dur"] + 2.5) * sr)); a = a[:n].copy()      # keep reverb tail
        fi = int(0.4 * sr); a[:fi] *= np.linspace(0, 1, fi)[:, None]
        tail = int(2.5 * sr); a[-tail:] *= np.linspace(1, 0, tail)[:, None] ** 2
        s0 = int(c["start"] * sr); mix[s0:s0 + n] += a[:len(mix) - s0]
    mix /= np.abs(mix).max() + 1e-9; mix *= 0.85
    sf.write(f"{outd}/score.wav", mix, sr); print("score ok", round(total, 1))
