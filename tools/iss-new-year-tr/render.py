"""TR Short 2026-12-31: "Uzay İstasyonunda Yılbaşı 16 Kez Gelir" — 1080x1920, Turkish voice, Turkish keyword captions,
English subtitle box, seamless loop. Moving 3D Earth (tools/anim/cine.py Globe: clouds, city lights, moving sun/terminator),
procedural ISS silhouette, fireworks over the night side, orbit / midnight-line / Moon-distance diagrams, AI astronaut close.
New look vs previous Shorts: midnight-blue + champagne gold + magenta firework accents.
  python3 render.py stills 0 3 9 ...   |   python3 render.py video out.mp4   |   python3 render.py controls controls.json"""
import json, math, os, sys, subprocess, numpy as np, cv2, cairocffi as cairo
sys.path.insert(0, "/home/claude/space_shorts/tools/anim")
from cine import Globe, Keys, eio, finish, flare, Dust
from space_anim import Starfield
W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = "/tmp/claude-0/work"
TM = json.load(open(os.path.join(HERE, "timing.json"))); L = TM["lines"]; TOTAL = TM["total"]; NF = int(round(TOTAL * FPS))
F = "Montserrat"; B, N = cairo.FONT_WEIGHT_BOLD, cairo.FONT_WEIGHT_NORMAL
GOLD = (1.0, 0.84, 0.45); MAG = (1.0, 0.35, 0.75); WHITE = (1, 1, 1); MINT = (0.35, 1.0, 0.78); RED = (1, 0.3, 0.3); CYAN = (0.45, 0.85, 1.0)
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
earth = Globe("earth", spin=0.0); moon = Globe("moon", spin=0.0)
stars = Starfield(W, H, 11); dust = Dust(W, H, 30, 4)
PERSON = cv2.imread("/home/claude/space_shorts/brand/people/astronaut-woman-airlock-holding-helmet.jpg")
def setL(g, v): v = np.array(v, np.float32); g.L = v / np.linalg.norm(v)
def bg(t):
    b = stars.frame(t, 0.5); return cv2.add(b, np.full_like(b, (18, 6, 4)))   # midnight blue lift
# ---------------------------------------------------------------- fireworks (gold / magenta, additive)
RNG = np.random.default_rng(7)
def bursts(t, spots, period=1.3, n=46, size=150):
    lay = np.zeros((H, W, 3), np.uint8)
    for j, (x, y) in enumerate(spots):
        ph = (t + j * period * 0.37) % period; age = ph / 0.95
        if age > 1: continue
        r = np.random.default_rng(int((t + j * period * 0.37) // period) * 31 + j)
        col = (np.array([120, 215, 255]) if r.random() < 0.6 else np.array([190, 90, 255])) * (1 - age) ** 1.3
        ang = r.uniform(0, 2 * np.pi, n); sp = r.uniform(0.55, 1.0, n) * size
        for a_, s_ in zip(ang, sp):
            d = s_ * (1 - (1 - age) ** 2.2); px = x + math.cos(a_) * d; py = y + math.sin(a_) * d + 40 * age * age
            cv2.circle(lay, (int(px * 4), int(py * 4)), 12, tuple(int(v) for v in col), -1, cv2.LINE_AA, shift=2)
    return cv2.add(lay, cv2.GaussianBlur(lay, (0, 0), 5))
# ---------------------------------------------------------------- ISS silhouette (cairo)
def iss(c, x, y, s, rot, glow=1.0):
    c.save(); c.translate(x, y); c.rotate(math.radians(rot)); c.scale(s, s)
    c.set_source_rgba(0.75, 0.78, 0.85, 0.95); c.rectangle(-120, -5, 240, 10); c.fill()        # main truss
    for sx in (-100, -70, 70, 100):                                                            # solar wings
        for sy in (-1, 1):
            g = cairo.LinearGradient(sx - 11, 0, sx + 11, 0)
            g.add_color_stop_rgba(0, 0.55, 0.38, 0.12, 0.95); g.add_color_stop_rgba(0.5, 0.95 * glow + 0.05, 0.72 * glow + 0.05, 0.3, 0.95); g.add_color_stop_rgba(1, 0.5, 0.34, 0.1, 0.95)
            c.set_source(g); c.rectangle(sx - 11, sy * 8 if sy > 0 else -8 - 78, 22, 78); c.fill()
    c.set_source_rgba(0.9, 0.9, 0.95, 1); c.rectangle(-12, -30, 24, 60); c.fill()              # modules
    c.rectangle(-45, -9, 90, 18); c.fill(); c.set_source_rgba(0.85, 0.87, 0.95, 0.9)
    for sx in (-28, 28): c.rectangle(sx - 18, 22, 36, 12); c.fill()                           # radiators
    c.restore()
# ---------------------------------------------------------------- text helpers
def font(c, s, w=B): c.select_font_face(F, 0, w); c.set_font_size(s)
def text(c, s, x, y, size, rgb=WHITE, a=1.0, w=B, stroke=10, align="c"):
    font(c, size, w); wd = c.text_extents(s)[4]; x0 = x - wd / 2 if align == "c" else x
    if stroke: c.move_to(x0, y); c.text_path(s); c.set_source_rgba(0, 0, 0, 0.88 * a); c.set_line_width(stroke); c.set_line_join(1); c.stroke()
    c.set_source_rgba(*rgb, a); c.move_to(x0, y); c.show_text(s); return wd
def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()
def wrap(c, s, size, maxw, w=B):
    font(c, size, w); out = [""]
    for wd in s.split():
        t2 = (out[-1] + " " + wd).strip()
        if c.text_extents(t2)[4] > maxw and out[-1]: out.append(wd)
        else: out[-1] = t2
    return out
def badge(c):
    font(c, 29); s = "ASTRONOT HAYATI #1"; tw = c.text_extents(s)[4]
    rrect(c, 60, 70, tw + 52, 54, 27); c.set_source_rgba(0.03, 0.04, 0.14, 0.78); c.fill_preserve()
    c.set_source_rgba(*GOLD, 1); c.set_line_width(2.5); c.stroke(); c.arc(84, 97, 7, 0, 2 * math.pi); c.fill()
    text(c, s, 100, 107, 29, GOLD, 1, B, 0, "l")
    font(c, 24); s2 = "🎆 YILBAŞI ÖZEL"; s2 = "YILBAŞI ÖZEL"; tw2 = c.text_extents(s2)[4]; x2 = 60 + tw + 52 + 14
    rrect(c, x2, 76, tw2 + 36, 42, 21); c.set_source_rgba(*MAG, 0.9); c.fill()
    text(c, s2, x2 + 18, 106, 24, (0.08, 0.02, 0.08), 1, B, 0, "l")
def credit(c, s):
    font(c, 21, N); c.set_source_rgba(0.82, 0.84, 0.9, 0.62); c.move_to(62, 160); c.show_text(s)
def callout(c, x, y, s, col, a=1.0, size=40, dx=0):
    font(c, size); tw = c.text_extents(s)[4]; bx = x - tw / 2 - 22 + dx
    rrect(c, bx, y - size - 14, tw + 44, size + 30, 14); c.set_source_rgba(0.02, 0.03, 0.1, 0.72 * a); c.fill_preserve()
    c.set_source_rgba(*col, 0.95 * a); c.set_line_width(3); c.stroke(); text(c, s, x + dx, y, size, col, a, B, 0)
# ---------------------------------------------------------------- scenes (each returns base image + overlay drawer)
def line_at(T):
    k = 0
    for i, ln in enumerate(L):
        if T >= ln["start"] - 0.05: k = i
    st = L[k]["start"]; en = L[k + 1]["start"] if k + 1 < len(L) else TOTAL
    return k, T - st, en - st
LIMB_R = 1650.0
def scene_open(t, lt, u, fi, sweep=False):
    """huge Earth limb from orbit, night side with city lights, sun rising on the limb, ISS above, fireworks below"""
    p = clamp(lt / max(u, 0.1))
    if sweep:   # time-lapse: the sun circles -> 16 sunrises; light vector swings behind/in front of the limb
        ph = lt / u * 16 * 2 * math.pi * 0.25 + 0.6
        setL(earth, (0.9 * math.sin(ph), 0.35, -0.95 * math.cos(ph) + 0.25))
    else:
        setL(earth, (-0.35, 0.42, -0.86 + 0.25 * p))
    cy = 1080 + LIMB_R - 40 * eio(p); lon0 = 20 + 9 * (t)                         # surface scrolls under the station
    fr = earth.draw(bg(t), t, W / 2 + 60, cy, LIMB_R, 18, lon0, -7, 0)
    # sunrise glow on the limb
    gl = np.zeros((H // 4, W // 4), np.float32); sx, sy = (W / 2 - 200) / 4, (cy - LIMB_R * 0.985) / 4
    yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
    inten = (0.55 + 0.45 * math.sin(lt * 1.3)) if not sweep else max(0.0, math.sin(lt / u * 16 * math.pi)) ** 2
    gl = np.exp(-(((xx - sx) / 70) ** 2 + ((yy - sy) / 9) ** 2)) * 1.0 + np.exp(-(((xx - sx) / 14) ** 2 + ((yy - sy) / 14) ** 2)) * 1.3
    gl = cv2.resize((gl * inten * 255).clip(0, 255).astype(np.uint8), (W, H))
    fr = cv2.add(fr, cv2.merge([cv2.convertScaleAbs(gl, alpha=0.75), cv2.convertScaleAbs(gl, alpha=0.92), gl]))
    fr = flare(fr, 230, 0.45)
    fr = cv2.add(fr, bursts(t + 0.55, [(260, 1500), (800, 1600), (540, 1760), (880, 1380), (180, 1250)], 1.5, 50, 170))
    def ov(c):
        iss(c, W * 0.60 + 20 * math.sin(t * 0.5), 760 + 15 * math.sin(t * 0.7), 1.25, -14 + 4 * math.sin(t * 0.4), 0.6 + 0.4 * inten)
        if not sweep:
            text(c, "16", W / 2, 560, 330, GOLD, 1, B, 18)
        else:
            n_ = min(16, 1 + int(lt / u * 16)); callout(c, W / 2, 420, f"GÜN DOĞUMU  {n_} / 16", GOLD, 1, 58)
        credit(c, "Illustration · Earth maps: NASA Blue Marble")
    return fr, ov
def scene_orbit(t, lt, u, fi):
    setL(earth, (-0.8, 0.25, 0.55)); p = clamp(lt / u)
    R = 330 + 40 * eio(p); cx, cy = W / 2, 880
    lap = p                                                # one full lap during the line
    inc = 0.36                                             # orbit ellipse seen at an angle
    pts = [(cx + 1.32 * R * math.cos(a), cy + 1.32 * R * inc * math.sin(a) - 0.25 * R * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 240)]
    fr = bg(t)
    def ring(c, front):
        c.set_line_width(5)
        for j in range(len(pts) - 1):
            a = j / (len(pts) - 1) * 2 * math.pi; isfront = math.sin(a) > 0
            if isfront != front: continue
            done = (a / (2 * math.pi)) <= lap
            c.set_source_rgba(*(GOLD if done else (0.6, 0.7, 0.9)), 0.95 if done else 0.35)
            c.move_to(*pts[j]); c.line_to(*pts[j + 1]); c.stroke()
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf); ring(c, False)
    a = np.ndarray((H, W, 4), np.uint8, surf.get_data()); al = cv2.merge([255 - a[..., 3]] * 3)
    fr = cv2.add(cv2.multiply(fr, al, scale=1 / 255), a[..., :3])
    fr = earth.draw(fr, t, cx, cy, R, 22, 30 + 40 * t, -12, 0)
    def ov(c):
        ring(c, True)
        aa = lap * 2 * math.pi; x = cx + 1.32 * R * math.cos(aa); y = cy + 1.32 * R * inc * math.sin(aa) - 0.25 * R * math.cos(aa)
        if math.sin(aa) > 0 or True: iss(c, x, y, 0.38, -10)
        mins = int(90 * lap); callout(c, W / 2, 330, f"{mins:02d} / 90 DK", GOLD, 1, 60)
        callout(c, W / 2, 450, "≈ 28.000 KM/SA", CYAN, clamp(lt / 0.5), 38)
        credit(c, "Illustration · Earth maps: NASA Blue Marble")
    return fr, ov
def scene_midnight(t, lt, u, fi):
    setL(earth, (0.45, 0.08, -0.89)); p = clamp(lt / u)
    R = 470; cx, cy = W / 2, 830; fr = earth.draw(bg(t), t, cx, cy, R, 15, 10 + 25 * t, 0, 0)
    ax, az = -0.45, 0.89                                   # anti-solar horizontal direction -> midnight meridian
    mer = [(cx + ax * math.cos(la) * R, cy - math.sin(la) * R) for la in np.linspace(-1.45, 1.45, 80)]
    lay = np.zeros_like(fr)
    for (x0, y0), (x1, y1) in zip(mer, mer[1:]): cv2.line(lay, (int(x0), int(y0)), (int(x1), int(y1)), (200, 90, 255), 5, cv2.LINE_AA)
    fr = cv2.add(fr, cv2.add(lay, cv2.GaussianBlur(lay, (0, 0), 9)))
    # ISS path across the disc: crosses the midnight line at ~45 % of the line
    sx = cx - 0.15 * R + (-1.1 + 2.2 * p) * R * 0.95; sy = cy + 0.35 * R - 0.55 * R * (p - 0.5) - 0.2 * R * (p - 0.5) ** 2
    xm = cx + ax * R * 0.98
    cross = abs(sx - xm) < 60 or (p > 0.4)
    if p > 0.38:
        fr = cv2.add(fr, bursts(t, [(int(xm), int(sy) - 10)], 0.9, 52, 110))
    def ov(c):
        c.set_source_rgba(*GOLD, 0.6); c.set_line_width(3); c.set_dash([10, 10])
        c.move_to(cx - 1.25 * R, cy + 0.35 * R + 0.55 * R * 0.5 - 0.05 * R); c.line_to(sx, sy); c.stroke(); c.set_dash([])
        iss(c, sx, sy, 0.4, -18)
        callout(c, cx + ax * R * 0.55, 330, "GECE YARISI 00:00", MAG, 1, 46)
        if p > 0.4: callout(c, min(W - 220, xm + 260), sy - 150, "YENİ YIL!", GOLD, clamp((p - 0.4) / 0.1), 48)
        credit(c, "Illustration · Earth maps: NASA Blue Marble")
    return fr, ov
def scene_moon(t, lt, u, fi):
    setL(earth, (-0.6, 0.3, 0.75)); setL(moon, (-0.6, 0.3, 0.75)); p = clamp(lt / u)
    ex, ey, mx, my = 250, 1040, 870, 500
    fr = earth.draw(bg(t), t, ex, ey, 190, 20, 30 + 20 * t, -10, 0); fr = moon.draw(fr, t, mx, my, 62, 0, 0, 0, 0)
    def ov(c):
        q = eio(p / 0.85); dx, dy = mx - ex, my - ey; d = math.hypot(dx, dy); ux, uy = dx / d, dy / d
        a0, a1 = 200, d - 75; s1 = min(q * 2, 1.0); s2 = max(0.0, q * 2 - 1)
        for off, prog, col in ((-14, s1, GOLD), (14, s2, CYAN)):
            nx, ny = -uy * off, ux * off
            if prog <= 0: continue
            if col == GOLD: xa, ya, xb, yb = ex + ux * a0, ey + uy * a0, ex + ux * (a0 + (a1 - a0) * prog), ey + uy * (a0 + (a1 - a0) * prog)
            else: xa, ya, xb, yb = ex + ux * a1, ey + uy * a1, ex + ux * (a1 - (a1 - a0) * prog), ey + uy * (a1 - (a1 - a0) * prog)
            c.set_source_rgba(*col, 0.95); c.set_line_width(6); c.set_dash([18, 12], -t * 60)
            c.move_to(xa + nx, ya + ny); c.line_to(xb + nx, yb + ny); c.stroke(); c.set_dash([])
            iss(c, xb + nx, yb + ny, 0.28, math.degrees(math.atan2(uy, ux)))
        callout(c, 300, 1290 - 60, "DÜNYA", CYAN, 1, 34); callout(c, 870, 640, "AY", (0.9, 0.9, 0.95), 1, 34)
        callout(c, W / 2 + 120, 800, "1 GÜNDE", GOLD, clamp(lt / 0.6), 52)
        credit(c, "Illustration · Earth/Moon maps: NASA")
    return fr, ov
def scene_answer(t, lt, u, fi):
    p = clamp(lt / u); im = PERSON; h, w = im.shape[:2]; s = 1.40 + 0.10 * eio(p)
    M = cv2.getRotationMatrix2D((w * 0.5, h * 0.36), 0, s); M[0, 2] += W / 2 - w * 0.5; M[1, 2] += H / 2 - h * 0.36
    fr = cv2.warpAffine(im, M, (W, H)); fr = cv2.convertScaleAbs(fr, alpha=0.82)
    fr = cv2.add(fr, bursts(t, [(250, 520), (820, 640)], 1.4, 40, 110))
    def ov(c):
        a = clamp(lt / 0.4)
        rrect(c, 200, 200, 680, 250, 30); c.set_source_rgba(0.02, 0.03, 0.12, 0.8 * a); c.fill_preserve(); c.set_source_rgba(*GOLD, a); c.set_line_width(4); c.stroke()
        text(c, "GREENWICH (GMT)", W / 2, 262, 36, (0.85, 0.88, 1), a, B, 0)
        text(c, "00:00", W / 2, 405, 130, GOLD, a, B, 0)
        b = clamp((lt - 2.2) / 0.4)
        callout(c, W / 2, 545, "TÜRKİYE = 03:00", MAG, b, 50)
        credit(c, "AI-generated image (fictional person)")
    return fr, ov
SCN = {"open": scene_open, "orbit": scene_orbit, "sunrise": lambda t, lt, u, fi: scene_open(t, lt, u, fi, True),
       "midnight": scene_midnight, "moon": scene_moon, "answer": scene_answer}
def compose(fi, T=None):
    T = fi / FPS if T is None else T; k, lt, u = line_at(T); ln = L[k]
    fr, ov = SCN[ln["scene"]](T, lt, u, fi)
    if ln["scene"] in ("open", "sunrise"): fr = dust.draw(fr, T, -40, -6, 0.25)
    if k > 0 and lt < 0.14: fr = cv2.add(fr, np.full_like(fr, int(70 * (1 - lt / 0.14))))       # silent light-flash cut
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    ov(c); badge(c)
    pop = 1 + 0.07 * math.sin(math.pi * clamp(lt / 0.25)) if k > 0 else 1
    caps = wrap(c, ln["cap"], 118, 900)
    for j, s in enumerate(caps):
        y = 1330 - 66 * (len(caps) - 1) + j * 128; sz = 118 if len(caps) == 1 else 100
        c.save(); c.translate(W / 2, y); c.scale(pop, pop); text(c, s, 0, 0, sz, GOLD if j == 0 else WHITE, 1, B, 16); c.restore()
    if k == 4 or (k == 5 and lt > 3.0):            # on-screen comment question (no CTA in the narration)
        q = "Sen 16 kez kutlar mıydın?"; yq = 250 if k == 4 else 1010
        text(c, q, W / 2, yq, 46, WHITE, 1, B, 8)
        for (lb, col, x) in (("EVET", MINT, W / 2 - 170), ("HAYIR", RED, W / 2 + 170)):
            rrect(c, x - 140, yq + 30, 280, 96, 22); c.set_source_rgba(0.03, 0.05, 0.12, 0.78); c.fill_preserve(); c.set_source_rgba(*col, 0.9); c.set_line_width(4); c.stroke()
            text(c, lb, x, yq + 97, 54, col, 1, B, 0)
    sl = wrap(c, ln["en"], 34, 840, B); lh = 46; hb = lh * len(sl) + 24; y0 = 1440
    wb = max(c.text_extents(s)[4] for s in sl) + 48
    rrect(c, W / 2 - wb / 2, y0, wb, hb, 16); c.set_source_rgba(0, 0, 0, 0.55); c.fill()
    for j, s in enumerate(sl): text(c, s, W / 2, y0 + 12 + lh * (j + 1) - 12, 34, (0.95, 0.94, 0.9), 0.92, B, 0)
    a = np.ndarray((H, W, 4), np.uint8, surf.get_data()); al = cv2.merge([255 - a[..., 3]] * 3)
    return finish(cv2.add(cv2.multiply(fr, al, scale=1 / 255), a[..., :3]), fi)
F0 = None
def frame(fi):
    global F0
    f = compose(fi); T = fi / FPS
    if T > TOTAL - 0.45:                              # seamless loop: dissolve into frame 0
        if F0 is None: F0 = compose(0, 0.0)
        a = eio((T - (TOTAL - 0.45)) / 0.45); f = cv2.addWeighted(f, 1 - a, F0, a, 0)
    return f
def controls(fi):
    T = fi / FPS; k, lt, u = line_at(T); sc = L[k]["scene"]
    close = {"open": 1.0, "sunrise": 0.9, "orbit": 0.35, "midnight": 0.5, "moon": 0.2, "answer": 0.3}[sc]
    return dict(scene="earth", close=close, pan=0.0)
if __name__ == "__main__":
    if sys.argv[1] == "stills":
        for s in sys.argv[2:]: cv2.imwrite(f"{WORK}/iss_{s}.jpg", frame(int(float(s) * FPS)))
    elif sys.argv[1] == "controls":
        json.dump({"fps": FPS, "total": TOTAL, "frames": [controls(i) for i in range(NF)]}, open(sys.argv[2], "w"))
    else:
        a, b = int(sys.argv[3]), int(sys.argv[4])
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "medium", "-b:v", "9M", "-maxrate", "12M", "-bufsize", "18M", "-pix_fmt", "yuv420p", sys.argv[2]], stdin=subprocess.PIPE)
        for fi in range(a, min(b, NF)): p.stdin.write(frame(fi).tobytes())
        p.stdin.close(); p.wait(); print("done", a, b)
