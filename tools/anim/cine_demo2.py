"""66 s cinematic demo v2: black hole -> Saturn (spinning rings) -> Jupiter (Great Red Spot + cutaway) -> Earth (Türkiye + cutaway).
Planets now sit on a real NASA Milky Way backdrop. controls(t) exports the motion curves that drive the sound design."""
import sys, time, math, json, subprocess, numpy as np, cv2
sys.path.insert(0, "/home/claude/space_shorts/tools/anim")
import cine_demo as D
from cine import Saturn, NebulaBG, Keys, eio, finish, letterbox
W, H, FPS = D.W, D.H, D.FPS
TA, TS, TJ, TE = 16.0, 14.0, 18.0, 18.0; S0, J0, E0 = TA, TA + TS, TA + TS + TJ; TOTAL = E0 + TE
neb = NebulaBG(W, H, "/tmp/claude-0/work/nasa/PIA12348.jpg"); _sf = D.st.frame
D.st.frame = lambda t, d=0.4: neb.frame(t, _sf(t, d))            # real Milky Way behind every planet
sat = Saturn(spin=0.18)
KS = Keys([(0, dict(R=230, tilt=26, roll=-14, cx=0.56 * W, cy=0.5 * H)), (6, dict(R=640, tilt=16, roll=-6, cx=0.5 * W, cy=0.5 * H)),
           (11, dict(R=1100, tilt=10, roll=-3, cx=-0.12 * W, cy=0.60 * H)), (14, dict(R=1450, tilt=6, roll=0, cx=-0.30 * W, cy=0.62 * H))])
def shotS(u, t):
    p = KS(u); fr = sat.draw(D.st.frame(t, 0.4), t, p["cx"], p["cy"], p["R"], p["tilt"], p["roll"])
    fr = D.dust.draw(fr, t, -50, -6, 0.25)
    def d(c):
        a = eio((u - 2.5) / 0.7) * (1 - eio((u - 8.5) / 0.6))
        D.txt(c, "SATÜRN'ÜN HALKALARI", 140, 330, 72, (1, 0.86, 0.55), a)
        D.txt(c, "milyarlarca buz parçası · içteki halkalar daha hızlı döner", 140, 395, 38, (1, 1, 1), a, D.cairo.FONT_WEIGHT_NORMAL)
        D.txt(c, "Illustration · background: NASA/JPL-Caltech/ESA/CXC/STScI", W - 1000, 80, 24, (0.8, 0.8, 0.85), 0.7, D.cairo.FONT_WEIGHT_NORMAL)
    return letterbox(D.overlay(fr, d), 1.0)
def shot(t):
    if t < S0: return D.shotA(t)
    if t < J0: return shotS(t - S0, t)
    if t < E0: return D.shotB(t - J0, t)
    return D.shotC(t - E0, t)
def frame(fi):
    t = fi / FPS; f = shot(t)
    if S0 <= t < S0 + 0.8: f = cv2.convertScaleAbs(f, alpha=eio((t - S0) / 0.8))
    for e in (J0, E0):
        if e - 0.6 <= t < e: a = eio((t - e + 0.6) / 0.6); f = cv2.addWeighted(f, 1 - a, shot(e + 0.001), a, 0)
    return finish(f, fi)
def controls(t):
    """motion curves for the sound design (all 0..1 unless noted)"""
    c = dict(scene="bh" if t < S0 else "sat" if t < J0 else "jup" if t < E0 else "earth")
    if t < S0:
        p = D.KA(t); c["close"] = min(1.0, p["r0"] / (0.6 * H)); c["pan"] = (p["cx"] / W - 0.5) * 2; c["spin"] = 1.0
        c["silence"] = 1.0 if t > 15.2 else 0.0
    elif t < J0:
        p = KS(t - S0); c["close"] = min(1.0, p["R"] / 1450); c["pan"] = (p["cx"] / W - 0.5) * 2; c["spin"] = 1.0
    elif t < E0:
        u = t - J0; p = D.KB(u); c["close"] = min(1.0, p["R"] / 3000); c["pan"] = (p["cx"] / W - 0.5) * 2
        c["storm"] = max(0.0, min(1.0, (p["R"] - 1200) / 1700)); c["cut"] = p["cut"]
    else:
        u = t - E0; p = D.KC(u); c["close"] = min(1.0, p["R"] / 1450); c["pan"] = (p["cx"] / W - 0.5) * 2; c["cut"] = p["cut"]
    return c
if __name__ == "__main__":
    if sys.argv[1] == "stills":
        for s in sys.argv[2:]: cv2.imwrite(f"/tmp/claude-0/work/c2_{s}.jpg", frame(int(float(s) * FPS)))
    elif sys.argv[1] == "controls":
        json.dump({"fps": FPS, "total": TOTAL, "cuts": [S0, J0, E0], "frames": [controls(i / FPS) for i in range(int(TOTAL * FPS))]}, open(sys.argv[2], "w"))
    else:
        a, b = int(sys.argv[2]), int(sys.argv[3])
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
             "-c:v", "libx264", "-preset", "veryfast", "-b:v", "9M", "-maxrate", "14M", "-bufsize", "28M", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        prev = None
        for fi in range(a, b):
            f = frame(fi); t = fi / FPS
            if 13.5 < t < TA and prev is not None: f = cv2.addWeighted(f, 0.6, prev, 0.4, 0)
            p.stdin.write(f.tobytes()); prev = f
        p.stdin.close(); p.wait(); print("done")
