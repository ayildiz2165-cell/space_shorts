"""Fastest-star Short: "S4714 moves at 24,000 km/s" (English voice, Turkish subtitles).
Real NASA imagery (galactic centre PIA12348, Galileo Earth+Moon PIA00342) + AI person (Canva, fictional)
+ procedural star streak / to-scale orbit / black hole. Violet-cyan grade (new look vs. the moon Short).
usage: python3 render.py [stills t1 t2 ...]   (no args = full render to video_only.mp4)"""
import json, math, sys, subprocess, os
import numpy as np, cv2, cairocffi as cairo
from multiprocessing import Pool

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
NASA = "/tmp/claude-0/work/nasa"
TM = json.load(open(os.path.join(HERE, "timing.json")))
L = TM["lines"]; TOTAL = TM["total"]
NF = int(round(TOTAL * FPS))
FONT = "Montserrat"
B, N = cairo.FONT_WEIGHT_BOLD, cairo.FONT_WEIGHT_NORMAL
GOLD = (1.0, 0.78, 0.22); CYAN = (0.42, 0.92, 1.0); WHITE = (1, 1, 1); MAG = (1.0, 0.42, 0.85)
MINT = (0.30, 1.0, 0.75); RED = (1.0, 0.33, 0.30); ORANGE = (1.0, 0.62, 0.25)

def load(p, sc=1.0):
    im = cv2.imread(p, cv2.IMREAD_COLOR)
    if sc != 1.0: im = cv2.resize(im, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
    return im.astype(np.float32) / 255.0

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eio(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def ein(x): x = clamp(x); return x ** 3
def back(x):
    x = clamp(x); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def cam(img, cx, cy, s, ang=0.0, ox=0.0, oy=0.0):
    M = cv2.getRotationMatrix2D((cx, cy), ang, s)
    M[0, 2] += W / 2 + ox - cx; M[1, 2] += H / 2 + oy - cy
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT), M

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
R2 = ((XX - W / 2) / (W / 2)) ** 2 + ((YY - H / 2) / (H / 2)) ** 2
VIG = (1 - 0.45 * np.clip(R2 - 0.25, 0, 1.6) / 1.6)[..., None].astype(np.float32)

def add_glow(img, x, y, r, col, a):
    x0, x1 = int(max(0, x - 3 * r)), int(min(W, x + 3 * r)); y0, y1 = int(max(0, y - 3 * r)), int(min(H, y + 3 * r))
    if x1 <= x0 or y1 <= y0: return
    d = ((XX[y0:y1, x0:x1] - x) ** 2 + (YY[y0:y1, x0:x1] - y) ** 2) / (r * r)
    img[y0:y1, x0:x1] += np.exp(-d)[..., None] * np.array(col, np.float32) * a

def starfield(n, seed, size):
    r = np.random.default_rng(seed)
    return r.uniform(0, 1, (n, 2)), r.uniform(0.3, 1.0, n), r.uniform(0.5, size, n)
STARS = [starfield(300, 1, 1.6), starfield(90, 2, 2.6), starfield(20, 3, 3.6)]
def haze_tex(seed, tint):
    r = np.random.default_rng(seed); acc = np.zeros((480, 270), np.float32)
    for k, sz in enumerate([4, 8, 16, 32]):
        acc += cv2.resize(r.standard_normal((sz * 2, sz)).astype(np.float32), (270, 480), interpolation=cv2.INTER_CUBIC) / (k + 1)
    acc = np.clip((acc - acc.mean()) / acc.std() * 0.5 + 0.2, 0, 1) ** 1.6
    return cv2.resize(acc[..., None] * np.array(tint, np.float32), (int(W * 1.2), int(H * 1.2)))
HAZE = haze_tex(17, (0.55, 0.18, 0.42))     # BGR violet

def space_bg(t):
    ox = int(40 + 30 * math.sin(t * 0.25)); oy = int(60 + t * 6) % 120
    img = HAZE[oy:oy + H, ox:ox + W].copy() * 0.5 + np.array([0.04, 0.012, 0.02], np.float32)
    for li, (pos, br, sz) in enumerate(STARS):
        sp = 4 + li * 14
        xs = ((pos[:, 0] * W + t * sp * 0.6) % W).astype(int); ys = ((pos[:, 1] * H + t * sp) % H).astype(int)
        for x, y, b, s in zip(xs, ys, br, sz):
            cv2.circle(img, (int(x), int(y)), max(1, int(s / 1.6)), (float(b),) * 3, -1, cv2.LINE_AA)
    return img

def dust(img, t, seed=3, n=36, col=(1.0, 0.85, 0.9), a=0.35):
    r = np.random.default_rng(seed); p = r.uniform(0, 1, (n, 2)); s = r.uniform(3, 8, n); v = r.uniform(10, 40, n)
    lay = np.zeros((H // 2, W // 2, 3), np.float32)
    for (px, py), ss, vv in zip(p, s, v):
        x = (px * W + t * vv * 0.4) % W; y = (py * H - t * vv) % H
        cv2.circle(lay, (int(x / 2), int(y / 2)), max(1, int(ss / 2)), col, -1, cv2.LINE_AA)
    img += cv2.resize(cv2.GaussianBlur(lay, (0, 0), 1.5), (W, H)) * a

GRAIN = [cv2.resize(np.random.default_rng(k).standard_normal((H // 2, W // 2)).astype(np.float32), (W, H))[..., None] * 0.022 for k in range(30)]
def finish(img, t):
    lum = img.mean(axis=2, keepdims=True)
    img = img + (1 - lum) * np.array([0.04, 0.0, 0.025], np.float32) * 0.8 + lum * np.array([0.03, 0.02, -0.01], np.float32)
    hi = np.clip(img - 0.6, 0, None)
    sm = cv2.GaussianBlur(cv2.resize(hi, (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 6)
    img = img + cv2.resize(sm, (W, H)) * 1.0
    b, g, r = cv2.split(img)
    r = cv2.warpAffine(r, cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1.004), (W, H), borderMode=cv2.BORDER_REFLECT)
    b = cv2.warpAffine(b, cv2.getRotationMatrix2D((W / 2, H / 2), 0, 0.996), (W, H), borderMode=cv2.BORDER_REFLECT)
    img = cv2.merge([b, g, r]) * VIG + GRAIN[int(t * FPS) % 30]
    return np.clip(img, 0, 1)

# ---------- cairo UI ----------
def font(c, size, w=B): c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, w); c.set_font_size(size)
def text(c, s, x, y, size, rgb=WHITE, a=1.0, w=B, align="c", stroke=0, scale=1.0):
    font(c, size * scale, w); tw = c.text_extents(s)[4]
    xx = x - tw / 2 if align == "c" else (x - tw if align == "r" else x)
    c.move_to(xx, y); c.text_path(s)
    if stroke:
        c.set_source_rgba(0, 0, 0, 0.85 * a); c.set_line_width(stroke); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgba(*rgb, a); c.fill(); return tw
def fit_text(c, s, x, y, size, rgb, a, stroke, scale=1.0, maxw=790, w=B):
    font(c, size * scale, w); tw = c.text_extents(s)[4]
    if tw > maxw: scale *= maxw / tw
    text(c, s, x, y, size, rgb, a, w, stroke=stroke, scale=scale)
def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()
def badge(c):
    font(c, 30); s = "SPACE FACT"; tw = c.text_extents(s)[4]
    rrect(c, 60, 70, tw + 52, 54, 27); c.set_source_rgba(0.05, 0.02, 0.10, 0.72); c.fill_preserve()
    c.set_source_rgba(*GOLD, 1); c.set_line_width(2.5); c.stroke(); c.arc(84, 97, 7, 0, 2 * math.pi); c.fill()
    text(c, s, 100, 108, 30, GOLD, align="l")
def label(c, s, a=1.0):
    font(c, 24, N); tw = c.text_extents(s)[4]
    rrect(c, 60, 140, tw + 28, 38, 10); c.set_source_rgba(0, 0, 0, 0.45 * a); c.fill()
    text(c, s, 74, 167, 24, (0.86, 0.86, 0.95), a, N, "l")
def wrap(c, s, size, maxw, w=N):
    font(c, size, w); out, cur = [], ""
    for wd in s.split():
        tst = (cur + " " + wd).strip()
        if c.text_extents(tst)[4] > maxw and cur: out.append(cur); cur = wd
        else: cur = tst
    out.append(cur); return out
def subtitle_tr(c, t):
    for l in L:
        if l["start"] - 0.05 <= t < l["end"] + 0.12:
            lines = wrap(c, l["tr"], 34, 740); h = 22 + 44 * len(lines)
            rrect(c, 90, 1450, 750, h, 16); c.set_source_rgba(0.04, 0.02, 0.08, 0.55); c.fill()
            for k, s in enumerate(lines): text(c, s, 465, 1450 + 46 + 44 * k, 34, (0.93, 0.93, 0.93), 0.9, N)
            return

CHUNKS = [
    (1, 0.00, "EARTH → MOON", False), (1, 0.45, "16 SECONDS", True),
    (2, 0.00, "S4714", True), (2, 0.28, "FASTEST STAR", False), (2, 0.50, "EVER SEEN", False), (2, 0.70, "8% LIGHT SPEED", True),
    (3, 0.00, "IT CAN'T ESCAPE", True), (3, 0.45, "SWUNG AROUND", False), (3, 0.72, "LIKE A SLING", False),
    (4, 0.00, "CLOSER THAN", False), (4, 0.24, "URANUS", True), (4, 0.42, "IS TO OUR SUN", False), (4, 0.70, "FLUNG BACK OUT", True),
    (5, 0.00, "THE SOMETHING?", False), (5, 0.16, "A BLACK HOLE", True), (5, 0.42, "4 MILLION SUNS", True), (5, 0.72, "OUR GALAXY'S HEART", False),
    (6, 0.00, "EVERY 12 YEARS", True), (6, 0.55, "ONCE AGAIN…", False),
]
def caption(c, t):
    cur = None
    for i, (li, f, s, hl) in enumerate(CHUNKS):
        l = L[li]; st = l["start"] + f * (l["end"] - l["start"])
        nxt = CHUNKS[i + 1] if i + 1 < len(CHUNKS) else None
        en = l["end"] + 0.1
        if nxt and nxt[0] == li: en = l["start"] + nxt[1] * (l["end"] - l["start"])
        if st <= t < en: cur = (s, hl, t - st)
    if not cur: return
    s, hl, u = cur
    fit_text(c, s, 465, 1395, 84, CYAN if hl else WHITE, clamp(u / 0.08), 12, 0.8 + 0.2 * back(u / 0.22))

def hook(c, a, pop=1.0):
    g = cairo.LinearGradient(0, 0, 0, 640)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.5 * a); g.add_color_stop_rgba(0.6, 0, 0, 0, 0.35 * a); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.rectangle(0, 0, W, 640); c.set_source(g); c.fill()
    s = 0.85 + 0.15 * pop
    fit_text(c, "FASTEST STAR", 465, 330, 118, WHITE, a, 14, s, maxw=810)
    fit_text(c, "24,000 KM/S", 465, 465, 128, CYAN, a, 14, s, maxw=810)
    text(c, "En hızlı yıldız: saniyede 24.000 km", 465, 545, 34, (0.94, 0.92, 1.0), a * 0.95, N, stroke=6)

# ---------- assets ----------
GC_SC = 0.5
GC = load(f"{NASA}/gc.jpg", GC_SC); SGR = (6525 * GC_SC, 2950 * GC_SC)
EM = load(f"{NASA}/em.jpg")
PERSON = load(os.path.join(REPO, "brand/people/astronomer-man-control-room-star-orbit-screen.jpg"))

def kepler(Mn, e):
    E = Mn
    for _ in range(30): E = E - (E - e * math.sin(E) - Mn) / (1 - e * math.cos(E))
    return math.cos(E) - e, math.sqrt(1 - e * e) * math.sin(E)      # focus at origin, units of a

def star_streak(img, pts, core=(1.0, 0.97, 0.9), tint=(1.0, 0.85, 0.55), size=1.0):
    """pts: list of (x,y) newest last; glowing comet-like trail + flare."""
    lay = np.zeros((H // 2, W // 2, 3), np.float32); n = len(pts)
    for j in range(1, n):
        f = j / n
        p0 = (int(pts[j - 1][0] / 2), int(pts[j - 1][1] / 2)); p1 = (int(pts[j][0] / 2), int(pts[j][1] / 2))
        cv2.line(lay, p0, p1, tuple(float(v * f ** 1.5) for v in tint), max(1, int(9 * size * f)), cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 2.5)
    img += cv2.resize(lay, (W, H)) * 1.3
    x, y = pts[-1]
    add_glow(img, x, y, 70 * size, tint, 0.55); add_glow(img, x, y, 18 * size, core, 1.6)
    cv2.line(img, (int(x - 110 * size), int(y)), (int(x + 110 * size), int(y)), (0.9, 0.85, 0.8), 1, cv2.LINE_AA)
    cv2.line(img, (int(x), int(y - 70 * size)), (int(x), int(y + 70 * size)), (0.9, 0.85, 0.8), 1, cv2.LINE_AA)

HOOK_C = (540, 940)
def hook_orbit(img, ph, sc=1.0, cx=HOOK_C[0], cy=HOOK_C[1]):
    """stylised orbit around Sgr A* in the hook; ph = phase time (s), continuous across the loop."""
    P, e, a = 3.4, 0.62, 265 * sc; rot = math.radians(-105)
    pts = []
    for k in range(26):
        tt = ph - 0.28 * (25 - k) / 25
        x, y = kepler(2 * math.pi * ((tt / P + 0.10) % 1.0), e)
        x *= a; y *= a
        pts.append((cx + x * math.cos(rot) - y * math.sin(rot), cy + x * math.sin(rot) + y * math.cos(rot)))
    star_streak(img, pts, core=(1.0, 1.0, 1.0), tint=(1.0, 0.92, 0.55), size=1.25 * sc)

def gc_view(t, z, cx=None, cy=None, ox=0, oy=0):
    cx = SGR[0] if cx is None else cx; cy = SGR[1] if cy is None else cy
    img, _ = cam(GC, cx, cy, z, 0, ox + HOOK_C[0] - W / 2, oy + HOOK_C[1] - H / 2)
    return img

T = [l["start"] - 0.06 for l in L]; T[0] = 0.0
T_REBUILD = TOTAL - 0.42
SCENES = [(0, T[1], "hook"), (T[1], T[2], "earthmoon"), (T[2], T[3], "speed"), (T[3], T[4], "person"),
          (T[4], T[5], "orbit"), (T[5], T[6], "blackhole"), (T[6], TOTAL + 0.01, "end")]
Z0 = 1.10   # GC (half-res) zoom on frame 0

def sc_hook(t, u, d, ctx):
    img = gc_view(t, Z0 * (1 + 0.05 * eio(u / d))) * 0.78
    hook_orbit(img, t)
    dust(img, t)
    return img

def sc_end(t, u, d, ctx):
    k = eout(u / (d - 0.3))
    img = gc_view(t, Z0 * (2.6 - 1.6 * k)) * (0.78 + 0.0 * k)
    hook_orbit(img, t - TOTAL, 1.0 + 1.6 * (1 - k))
    dust(img, t)
    ctx["ui"].append(("end", u))
    return img

EM_C = (1000, 1082)
def sc_earthmoon(t, u, d, ctx):
    k = eio(u / d)
    img, M = cam(EM, EM_C[0] + 40 * k, EM_C[1], 0.90 + 0.06 * k)
    p0 = np.array([1035, 1150, 1.0]); p1 = np.array([1360, 1745, 1.0])
    q0 = M @ p0; q1 = M @ p1
    f = eio(clamp((u - 0.15) / (d - 0.35)))
    pts = [tuple(q0 + (q1 - q0) * max(0, f - 0.25 * (11 - j) / 11)) for j in range(12)]
    if f > 0.01: star_streak(img, pts, core=(1, 1, 0.95), tint=(1.0, 0.92, 0.45), size=0.55)
    ctx["ui"].append(("earthmoon", u, f, tuple(q0), tuple(q1)))
    return img

def sc_speed(t, u, d, ctx):
    k = eio(u / d)
    img = gc_view(t, 0.85 + 0.08 * k, 4300 * GC_SC + 120 * k, 1900 * GC_SC) * 0.42
    ctx["ui"].append(("speed", u))
    return img

def sc_person(t, u, d, ctx):
    k = eio(u / d)
    img, _ = cam(PERSON, 520, 900 - 60 * k, 1.02 + 0.08 * k)
    add_glow(img, 820, 1330, 220, (1.0, 0.85, 0.6), 0.10 + 0.05 * math.sin(t * 6))
    dust(img, t, seed=9, a=0.25)
    ctx["ui"].append(("person", u))
    return img

ORB_A, ORB_E = 841.0, 0.985          # AU (Peissker et al. 2020: a = 4.079 mpc, e = 0.985)
def orbit_xf(u, d):
    """world (AU, focus=origin, periapse toward +y/down) -> screen; zooms from whole orbit to periapse."""
    z = eio(clamp((u - 0.5) / (d - 1.2)))
    s = math.exp(math.log(0.72) * (1 - z) + math.log(17.0) * z)       # px per AU
    cxw = -828.0 * (1 - z) ** 2 * (0.72 / s)                           # focus slides from y~1456 up to screen centre
    return s, cxw
def orb_mn(f):
    return -0.2 * (max(0.0, 0.85 - f) / 0.85) ** 3 if f < 0.85 else 0.006 * (f - 0.85) / 0.15
def sc_orbit(t, u, d, ctx):
    img = space_bg(t) * 0.75
    s, cyw = orbit_xf(u, d)
    def P(x, y): return (465 + x * s, 860 + (y - cyw) * s)
    bx, by = P(0, 0)
    add_glow(img, bx, by, max(20, 6 * s), (0.25, 0.55, 1.0), 0.8)
    # star position: falling in from far out, accelerating through periapse
    f0 = clamp(u / (d - 0.15))
    pts = []
    for j in range(20):
        x, y = kepler(orb_mn(max(0.0, f0 - 0.05 * (19 - j) / 19)), ORB_E)
        pts.append(P(-y * ORB_A, x * ORB_A))
    star_streak(img, pts, size=0.6)
    ctx["ui"].append(("orbit", u, s, cyw))
    return img

def sc_blackhole(t, u, d, ctx):
    k = eio(clamp(u / (0.45 * d)))
    img = gc_view(t, Z0 * (1.0 + 2.2 * k))
    r = clamp((u - 0.40 * d) / 0.6)
    if r > 0:
        rr = 120 * (0.6 + 0.4 * eout(r)); cx, cy = HOOK_C
        add_glow(img, cx, cy, rr * 2.0, (0.35, 0.65, 1.0), 0.65 * r)
        ring = np.zeros((H, W), np.float32)
        cv2.ellipse(ring, (cx, cy), (int(rr * 2.3), int(rr * 0.55)), -12, 0, 360, 1.0, 10, cv2.LINE_AA)
        cv2.circle(ring, (cx, cy), int(rr * 1.12), 1.0, 7, cv2.LINE_AA)
        ring = cv2.GaussianBlur(ring, (0, 0), 6)
        img += ring[..., None] * np.array([0.55, 0.85, 1.0], np.float32) * 1.4 * r
        mask = np.zeros((H, W), np.float32); cv2.circle(mask, (cx, cy), int(rr), 1.0, -1, cv2.LINE_AA)
        mask = cv2.GaussianBlur(mask, (0, 0), 3)[..., None]
        img = img * (1 - 0.97 * mask * r)
        hook_orbit(img, t, 1.1)
    dust(img, t, seed=4, a=0.25)
    ctx["ui"].append(("blackhole", u, r))
    return img

FN = {"hook": sc_hook, "earthmoon": sc_earthmoon, "speed": sc_speed, "person": sc_person,
      "orbit": sc_orbit, "blackhole": sc_blackhole, "end": sc_end}

def scene_at(t):
    for i, (a, b, n) in enumerate(SCENES):
        if a <= t < b: return i
    return len(SCENES) - 1

def dashed_circle(c, x, y, r, rgb, a, dash=14):
    c.set_dash([dash, dash * 0.8]); c.set_source_rgba(*rgb, a); c.set_line_width(4)
    c.arc(x, y, r, 0, 2 * math.pi); c.stroke(); c.set_dash([])

def ui_scene(c, item, t):
    kind, u = item[0], item[1]
    if kind == "earthmoon":
        f, q0, q1 = item[2], item[3], item[4]
        label(c, "Earth & Moon · NASA/JPL Galileo (composite)")
        secs = 16 * f
        text(c, f"{secs:4.1f} s", 465, 700, 150, WHITE, clamp(u / 0.2), stroke=14)
        text(c, "384,400 km", 465, 770, 44, (0.9, 0.9, 1.0), clamp(u / 0.2), N, stroke=6)
    elif kind == "speed":
        label(c, "Milky Way centre · NASA/JPL-Caltech/ESA/CXC/STScI")
        k = eout(u / 0.35)
        text(c, "S4714", 465, 430, 170, WHITE, k, stroke=14, scale=0.9 + 0.1 * back(u / 0.3))
        text(c, "FASTEST STAR EVER SEEN", 465, 500, 40, CYAN, k, stroke=6)
        rows = [("Space station", 7.7, "7.7 km/s", MINT), ("Fastest probe (Parker)", 192, "192 km/s", ORANGE), ("Star S4714", 24000, "24,000 km/s", CYAN)]
        for j, (nm, v, vs, col) in enumerate(rows):
            kk = eout((u - 1.2 - 0.45 * j) / 0.8)
            if kk <= 0: continue
            y = 640 + j * 170
            text(c, nm, 130, y, 38, WHITE, kk, N, "l", stroke=5)
            bw = max(8, 720 * v / 24000) * (eio((u - 1.2 - 0.45 * j) / 1.1) if j == 2 else 1)
            rrect(c, 130, y + 22, max(8, bw), 44, 12); c.set_source_rgba(*col, 0.95 * kk); c.fill()
            text(c, vs, 130 + max(8, bw) + 16 if j < 2 else 130 + max(8, bw) - 14, y + 58, 34, WHITE if j == 2 else col, kk, B, "l" if j < 2 else "r", stroke=5)
    elif kind == "person":
        label(c, "AI-generated image · fictional person")
    elif kind == "orbit":
        s, cyw = item[2], item[3]
        label(c, "S4714's orbit to scale · Peißker et al. 2020")
        def P(x, y): return (465 + x * s, 860 + (y - cyw) * s)
        # the orbit
        b = ORB_A * math.sqrt(1 - ORB_E ** 2)
        c.set_source_rgba(1, 1, 1, 0.45); c.set_line_width(3); c.set_dash([10, 8])
        for j in range(361):
            E = math.radians(j); x, y = math.cos(E) - ORB_E, math.sqrt(1 - ORB_E ** 2) * math.sin(E)
            px, py = P(-y * ORB_A, x * ORB_A)
            (c.move_to if j == 0 else c.line_to)(px, py)
        c.stroke(); c.set_dash([])
        bx, by = P(0, 0)
        zk = clamp((s - 3.0) / 6.0)
        if zk > 0:
            dashed_circle(c, bx, by, 19.2 * s, GOLD, 0.9 * zk)
            text(c, "URANUS ↔ SUN: 19 AU", bx, by - 19.2 * s - 24, 36, GOLD, zk, B, stroke=6)
            text(c, "S4714: ~13 AU", bx, by + 12.6 * s + 70, 40, CYAN, zk, B, stroke=6)
        else:
            text(c, "1 ORBIT = 12 YEARS", 465, 420, 54, WHITE, clamp(u / 0.3) * (1 - clamp((s - 1.5) / 1.5)), stroke=8)
        c.arc(bx, by, max(5, 0.6 * s), 0, 2 * math.pi); c.set_source_rgba(0, 0, 0, 1); c.fill_preserve()
        c.set_source_rgba(*CYAN, 0.9); c.set_line_width(2); c.stroke()
    elif kind == "blackhole":
        r = item[2]
        label(c, "Milky Way centre · NASA/JPL-Caltech/ESA/CXC/STScI" if r <= 0 else "Illustration: black hole Sagittarius A*")
        if r > 0:
            n = int(4_000_000 * eout(r / 1.0 if r < 1 else 1))
            n = int(4_000_000 * eout(clamp((u - 0.4 * (T[6] - T[5])) / 1.2)))
            text(c, f"{n:,}", 465, 520, 140, WHITE, r, stroke=14)
            text(c, "SUNS OF MASS", 465, 590, 46, CYAN, r, stroke=7)
            text(c, "27,000 light-years away", 465, 1290, 38, (0.9, 0.9, 1.0), r, N, stroke=6)
    elif kind == "end":
        k = eout(u / 0.4) * (1 - clamp((t - (T_REBUILD - 0.15)) / 0.15))
        if k <= 0: return
        rrect(c, 150, 640, 630, 170, 26); c.set_source_rgba(0.04, 0.02, 0.08, 0.62 * k); c.fill()
        text(c, "Faster than you imagined?", 465, 702, 42, WHITE, k)
        text(c, "YES", 350, 780, 62, MINT, k, stroke=8); text(c, "/", 465, 780, 62, WHITE, k, stroke=8)
        text(c, "NO", 575, 780, 62, RED, k, stroke=8)

TR_D = 0.16
def frame(fi):
    t = fi / FPS
    ctx = {"ui": []}
    i = scene_at(t); a, b, n = SCENES[i]
    img = FN[n](t, t - a, b - a, ctx)
    flash = 0.0
    if i + 1 < len(SCENES) and t > b - TR_D:
        k = (t - (b - TR_D)) / TR_D
        img = cv2.warpAffine(img, cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1 + 0.35 * k * k), (W, H), borderMode=cv2.BORDER_REFLECT)
        img = cv2.blur(img, (1 + int(40 * k), 1)) if i % 2 else cv2.blur(img, (1, 1 + int(40 * k)))
        flash = k
    if i > 0 and t < a + TR_D:
        k = 1 - (t - a) / TR_D
        img = cv2.warpAffine(img, cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1 - 0.15 * k), (W, H), borderMode=cv2.BORDER_REFLECT)
        img = cv2.blur(img, (1 + int(40 * k), 1)) if i % 2 == 0 else cv2.blur(img, (1, 1 + int(40 * k)))
        flash = max(flash, k)
    img = finish(img, t)
    if flash > 0:
        add_glow(img, W * 0.5, H * 0.45, 700, (1.0, 0.8, 0.95), 0.45 * flash); img = np.clip(img, 0, 1)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    for item in ctx["ui"]: ui_scene(c, item, t)
    badge(c)
    if t < L[0]["end"] + 0.1: hook(c, 1.0, 1.0)
    elif n == "end" and t >= T_REBUILD:
        k = (t - T_REBUILD) / (TOTAL - T_REBUILD - 1 / FPS); hook(c, clamp(k * 1.3), back(k))
    else: caption(c, t)
    subtitle_tr(c, t)
    surf.flush()
    ov = np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4).astype(np.float32) / 255.0
    out = img * (1 - ov[..., 3:4]) + ov[..., :3]
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        os.makedirs("stills", exist_ok=True)
        for s in sys.argv[2:]:
            fi = min(NF - 1, int(float(s) * FPS))
            cv2.imwrite(f"stills/s_{float(s):05.2f}.jpg", frame(fi), [cv2.IMWRITE_JPEG_QUALITY, 85])
        sys.exit()
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "medium", "-b:v", "9M", "-maxrate", "12M", "-bufsize", "18M",
                          "-pix_fmt", "yuv420p", "-g", "60", "-movflags", "+faststart", "video_only.mp4"], stdin=subprocess.PIPE)
    with Pool(2) as pool:
        for k, fr in enumerate(pool.imap(frame, range(NF), chunksize=4)):
            p.stdin.write(fr.tobytes())
            if k % 120 == 0: print(k, "/", NF, flush=True)
    p.stdin.close(); p.wait(); print("done", NF)
