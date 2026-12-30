"""52 s cinematic demo (2560x1440): black hole camera rise + fly-in while it tears a star apart ->
Jupiter dolly into the Great Red Spot -> pull back + cutaway of the interior -> Earth turns to Türkiye at dusk -> cutaway."""
import sys, time, math, subprocess, numpy as np, cv2, cairocffi as cairo
sys.path.insert(0, "/home/claude/space_shorts/tools/anim")
from cine import CineBlackHole, Globe, Keys, Dust, flare, finish, letterbox, eio, clamp
from space_anim import Starfield
W, H, FPS = 2560, 1440, 30; TA, TB, TC = 16.0, 18.0, 18.0; TOTAL = TA + TB + TC
bh = CineBlackHole(W, H, 0.75); st = Starfield(W, H, 9); dust = Dust(W, H)
jup = Globe("jupiter", spin=0.0, light=(-0.75, 0.15, 0.55)); earth = Globe("earth", spin=0.0, light=(-0.85, 0.12, 0.38))
KA = Keys([(0, dict(incl=0.06, roll=-10, r0=0.05 * H, cx=0.62 * W, cy=0.5 * H)), (7, dict(incl=0.36, roll=-3, r0=0.16 * H, cx=0.53 * W, cy=0.5 * H)),
           (11, dict(incl=0.22, roll=4, r0=0.24 * H, cx=0.5 * W, cy=0.5 * H)), (16, dict(incl=0.10, roll=9, r0=1.1 * H, cx=0.5 * W, cy=0.42 * H))])
KB = Keys([(0, dict(R=380, lat0=6, lon0=40, roll=-8, cx=0.5 * W, cy=0.52 * H, cut=0)), (6.5, dict(R=2900, lat0=-21, lon0=-47.4, roll=-2, cx=0.5 * W, cy=0.5 * H, cut=0)),
           (10, dict(R=3000, lat0=-20.5, lon0=-44, roll=0, cx=0.5 * W, cy=0.5 * H, cut=0)), (13, dict(R=560, lat0=12, lon0=-20, roll=0, cx=0.4 * W, cy=0.5 * H, cut=0)),
           (15.5, dict(R=600, lat0=12, lon0=-12, roll=0, cx=0.4 * W, cy=0.5 * H, cut=1)), (18, dict(R=620, lat0=12, lon0=-8, roll=0, cx=0.4 * W, cy=0.5 * H, cut=1))])
KC = Keys([(0, dict(R=300, lat0=10, lon0=-70, roll=-6, cx=0.55 * W, cy=0.5 * H, cut=0)), (7, dict(R=1350, lat0=37, lon0=33, roll=0, cx=0.5 * W, cy=0.55 * H, cut=0)),
           (10.5, dict(R=1450, lat0=38, lon0=36, roll=0, cx=0.5 * W, cy=0.55 * H, cut=0)), (13, dict(R=560, lat0=15, lon0=30, roll=0, cx=0.4 * W, cy=0.5 * H, cut=0)),
           (15.5, dict(R=600, lat0=15, lon0=34, roll=0, cx=0.4 * W, cy=0.5 * H, cut=1)), (18, dict(R=620, lat0=15, lon0=37, roll=0, cx=0.4 * W, cy=0.5 * H, cut=1))])
JL = [(1.0, (0.55, 0.72, 0.92)), (0.55, (0.62, 0.52, 0.48)), (0.25, (0.30, 0.48, 0.90))]
JN = ["MOLEKÜLER HİDROJEN", "METALİK HİDROJEN", "BULANIK ÇEKİRDEK (Juno)"]
EL = [(1.0, (0.35, 0.45, 0.55)), (0.965, (0.12, 0.33, 0.85)), (0.546, (0.18, 0.62, 1.0)), (0.196, (0.8, 0.93, 1.0))]
EN = ["KABUK · 5–30 km", "MANTO · ~2.900 km", "DIŞ ÇEKİRDEK (sıvı) · ~2.200 km", "İÇ ÇEKİRDEK (katı) · ~1.250 km"]
F = "Montserrat"
def overlay(fr, draw):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s); draw(c)
    a = np.ndarray((H, W, 4), np.uint8, s.get_data()); inv = cv2.merge([255 - a[..., 3]] * 3)
    return cv2.add(cv2.multiply(fr, inv, scale=1 / 255), a[..., :3])
def txt(c, s, x, y, size, rgb=(1, 1, 1), a=1.0, w=cairo.FONT_WEIGHT_BOLD, align="l"):
    if a <= 0.01: return
    c.select_font_face(F, 0, w); c.set_font_size(size); wd = c.text_extents(s)[4]; x0 = x - wd / 2 if align == "c" else x
    c.move_to(x0, y); c.text_path(s); c.set_source_rgba(0, 0, 0, 0.8 * a); c.set_line_width(size / 7); c.stroke()
    c.set_source_rgba(*rgb, a); c.move_to(x0, y); c.show_text(s)
def callout(c, x, y, tx, ty, label, sub, a, col=(1, 0.8, 0.3)):
    if a <= 0.01: return
    c.set_source_rgba(*col, a); c.set_line_width(3); c.arc(x, y, 10, 0, 6.283); c.stroke()
    c.move_to(x + 10, y - 10); c.line_to(x + (tx - x) * eio(a), y + (ty - y) * eio(a)); c.stroke()
    txt(c, label, tx + 14, ty + 12, 46, col, a); txt(c, sub, tx + 14, ty + 62, 32, (1, 1, 1), a, cairo.FONT_WEIGHT_NORMAL)
def layer_labels(c, g, p, layers, names, u0, u):
    for k, ((rf, _), nm) in enumerate(zip(layers, names)):
        rin = layers[k + 1][0] if k + 1 < len(layers) else 0
        rm = (rf + rin) / 2; ang = math.radians(25 + k * 12)
        x = p["cx"] + p["R"] * rm * math.cos(ang); y = p["cy"] - p["R"] * rm * math.sin(ang)
        a = eio((u - u0 - 0.45 * k) / 0.6)
        tx, ty = p["cx"] + p["R"] + 70, p["cy"] - 300 + k * 160
        if a > 0:
            c.set_source_rgba(1, 1, 1, 0.9 * a); c.set_line_width(2.5); c.arc(x, y, 8, 0, 6.283); c.fill()
            c.move_to(x, y); c.line_to(x + (tx - x) * eio(a), y + (ty - y) * eio(a)); c.stroke()
            txt(c, nm, tx + 16, ty + 14, 40, (1, 0.86, 0.5), a)
def shotA(t):
    p = KA(t); fr = bh.frame(t, **p)
    fr = flare(fr, 240, 0.35)
    if t > 13.0: fr = cv2.addWeighted(fr, 1 - 0.9 * eio((t - 14.6) / 1.4), np.zeros_like(fr), 0.9 * eio((t - 14.6) / 1.4), 0)
    fr = dust.draw(fr, t, -60, -10, 0.6)
    def d(c):
        txt(c, "BİR YILDIZ PARÇALANIYOR", 140, 330, 64, (1, 0.85, 0.5), eio((t - 3) / 0.8) * (1 - eio((t - 8.5) / 0.6)))
        txt(c, "gazı spiral çizerek kara deliğe akıyor", 140, 395, 38, (1, 1, 1), eio((t - 3.6) / 0.8) * (1 - eio((t - 8.5) / 0.6)), cairo.FONT_WEIGHT_NORMAL)
        txt(c, "OLAY UFKU", W / 2, 1060, 72, (1, 1, 1), eio((t - 10.5) / 0.6) * (1 - eio((t - 13) / 0.5)), align="c")
        txt(c, "Illustration", W - 300, 80, 24, (0.8, 0.8, 0.85), 0.7, cairo.FONT_WEIGHT_NORMAL)
    return letterbox(overlay(fr, d), 1.0)
def shotB(u, t):
    p = KB(u); bg = st.frame(t, 0.4)
    fr = jup.draw(bg, t, p["cx"], p["cy"], p["R"], p["lat0"], p["lon0"], p["roll"], p["cut"], JL, cut_start=0)
    fr = dust.draw(fr, t, -30, -6, 0.18)
    def d(c):
        a = eio((u - 6.8) / 0.7) * (1 - eio((u - 10.2) / 0.5))
        txt(c, "BÜYÜK KIRMIZI LEKE", W / 2, 260, 84, (1, 0.6, 0.4), a, align="c")
        txt(c, "Dünya'nın iki katı genişlikte bir fırtına", W / 2, 335, 42, (1, 1, 1), a, cairo.FONT_WEIGHT_NORMAL, "c")
        if u > 15.3: layer_labels(c, jup, p, JL, JN, 15.3, u)
        txt(c, "JÜPİTER'İN İÇİ", 140, 230, 64, (1, 1, 1), eio((u - 14.5) / 0.6))
        txt(c, "Texture: NASA/JPL/Univ. of Arizona (Cassini) · cutaway: illustration", W - 1180, 80, 24, (0.8, 0.8, 0.85), 0.7, cairo.FONT_WEIGHT_NORMAL)
    return letterbox(overlay(fr, d), 1.0 if u < 12 else 1 - eio((u - 12) / 1.0))
def shotC(u, t):
    p = KC(u); bg = st.frame(t, 0.4)
    fr = earth.draw(bg, t, p["cx"], p["cy"], p["R"], p["lat0"], p["lon0"], p["roll"], p["cut"], EL, cut_start=0)
    fr = flare(fr, 245, 0.25)
    def d(c):
        a = eio((u - 7.2) / 0.6) * (1 - eio((u - 11) / 0.5))
        pos = earth.screen_pos(p["cx"], p["cy"], p["R"], p["lat0"], p["lon0"], 39.0, 35.0, t)
        if pos and a > 0: callout(c, pos[0], pos[1], pos[0] + 260, pos[1] - 300, "TÜRKİYE", "akşam karanlığı çökerken", a)
        if u > 15.3: layer_labels(c, earth, p, EL, EN, 15.3, u)
        txt(c, "DÜNYA'NIN İÇİ", 140, 230, 64, (1, 1, 1), eio((u - 14.5) / 0.6))
        txt(c, "Texture: NASA Blue Marble (three.js) · cutaway: illustration (USGS depths)", W - 1260, 80, 24, (0.8, 0.8, 0.85), 0.7, cairo.FONT_WEIGHT_NORMAL)
    return overlay(fr, d)
def shot(t):
    if t < TA: return shotA(t)
    if t < TA + TB: return shotB(t - TA, t)
    return shotC(t - TA - TB, t)
def frame(fi):
    t = fi / FPS; f = shot(t)
    if TA <= t < TA + 0.6: f = cv2.convertScaleAbs(f, alpha=eio((t - TA) / 0.6))           # from black
    e = TA + TB
    if e - 0.5 <= t < e: a = eio((t - e + 0.5) / 0.5); f = cv2.addWeighted(f, 1 - a, shot(e + 0.001), a, 0)
    return finish(f, fi)
if __name__ == "__main__":
    if sys.argv[1] == "stills":
        for s in sys.argv[2:]:
            t0 = time.time(); cv2.imwrite(f"/tmp/claude-0/work/cine_{s}.jpg", frame(int(float(s) * FPS))); print(s, round(time.time() - t0, 2))
    else:
        a, b = int(sys.argv[2]), int(sys.argv[3])
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
             "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        t0 = time.time(); prev = None
        for fi in range(a, b):
            f = frame(fi); t = fi / FPS
            if 13.5 < t < TA and prev is not None: f = cv2.addWeighted(f, 0.6, prev, 0.4, 0)      # motion blur on the fly-in
            p.stdin.write(f.tobytes()); prev = f
        p.stdin.close(); p.wait(); print("fps", round((b - a) / (time.time() - t0), 2))
