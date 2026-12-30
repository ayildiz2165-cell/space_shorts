"""24 s motion demo at 2560x1440: spinning black hole -> rotating Earth (clouds, city lights) -> rotating Jupiter."""
import sys, time, math, subprocess, numpy as np, cv2
sys.path.insert(0, "/home/claude/space_shorts/tools/anim")
from space_anim import BlackHole, Planet, Starfield
W, H, FPS = 2560, 1440, 30
def eio(x): x = max(0, min(1, x)); return 0.5 - 0.5 * math.cos(math.pi * x)
def cam(img, s, ang=0.0):
    M = cv2.getRotationMatrix2D((W / 2, H / 2), ang, s); return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR)
bh = BlackHole(W, H); st = Starfield(W, H, 9)
earth = Planet("earth", R=560, tilt=23.4, spin=0.22, clouds=True, lights=True, light=(-0.75, -0.2, 0.55))
jup = Planet("jupiter", R=600, tilt=3.1, spin=0.35, light=(-0.85, -0.1, 0.4))
def shot(t):
    if t < 9:   return cam(bh.frame(t), 1.0 + 0.12 * eio(t / 9), 1.5 * t / 9)
    if t < 16:  u = t - 9; return earth.composite(st.frame(t, 0.6), u, W * 0.56, H * 0.5, 0.95 + 0.06 * eio(u / 7))
    u = t - 16; return jup.composite(st.frame(t, 0.6), u, W * 0.5, H * 0.52, 1.0 + 0.08 * eio(u / 8))
def frame(fi):
    t = fi / FPS; f = shot(t)
    for edge in (9, 16):
        if edge - 0.5 <= t < edge:
            a = eio((t - edge + 0.5) / 0.5); f = cv2.addWeighted(f, 1 - a, shot(edge + 0.001), a, 0)
    return f
if __name__ == "__main__":
    if sys.argv[1] == "stills":
        for s in sys.argv[2:]: cv2.imwrite(f"/tmp/claude-0/work/anim_{s}.jpg", frame(int(float(s) * FPS)))
    else:
        a, b = int(sys.argv[2]), int(sys.argv[3])
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
             "-c:v", "libx264", "-preset", "medium", "-b:v", "12M", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        t0 = time.time()
        for fi in range(a, b): p.stdin.write(frame(fi).tobytes())
        p.stdin.close(); p.wait(); print("fps", round((b - a) / (time.time() - t0), 2))
