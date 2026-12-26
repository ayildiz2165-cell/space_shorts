"""Cosmos TV long video: "How Big Is the Universe, Really?" (2560x1440, 30 fps).
Lean uint8 pipeline (time budget): photo layers with eased 2.5D push-in (cv2.warpAffine on uint8),
procedural parallax starfield, cairo diagrams + Turkish subtitles as one ARGB overlay per frame,
film finish (grade LUT, vignette, animated grain) in uint8.
usage: python3 render.py stills t1 t2 ...    -> stills/s_<t>.jpg
       python3 render.py part K N OUT.mp4     -> frames K::N chunk (contiguous) video only"""
import json, math, sys, os, subprocess
import numpy as np, cv2, cairocffi as cairo

W, H, FPS = 2560, 1440, 30
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
NASA = "/tmp/claude-0/work/nasa"
TM = json.load(open(os.path.join(HERE, "timing.json")))
L = TM["lines"]; TOTAL = TM["total"]; CHS = TM["chapters"]
sys.path.insert(0, HERE)
from script import CHAPTERS
NF = int(round(TOTAL * FPS))
F = "Montserrat"; B, N = cairo.FONT_WEIGHT_BOLD, cairo.FONT_WEIGHT_NORMAL
GOLD = (1.0, 0.78, 0.22); RED = (1.0, 0.33, 0.28); ICE = (0.55, 0.85, 1.0); WHITE = (1, 1, 1)
VIO = (0.78, 0.6, 1.0); MINT = (0.35, 1.0, 0.78); GREY = (0.75, 0.78, 0.88)
CARD = 3.45; LB = 184

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eio(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3

# ---------------- timeline ----------------
SEG = []
ch_start = {c["ch"]: c["start"] for c in CHS}
for i, ln in enumerate(L):
    if i == 0 or ln["scene"] != L[i - 1]["scene"]:
        st = ln["start"] - 0.3 if i else 0.0
        if ln["ch"] in ch_start and abs(ch_start[ln["ch"]] + 3.6 - ln["start"]) < 0.01:
            SEG.append({"kind": "card", "id": "card", "ch": ln["ch"], "a": ch_start[ln["ch"]] - 0.15, "lines": []})
            st = ln["start"] - 0.15
        SEG.append({"kind": "scene", "id": ln["scene"], "a": st, "lines": []})
    SEG[-1]["lines"].append(ln)
for k, s in enumerate(SEG):
    s["b"] = SEG[k + 1]["a"] if k + 1 < len(SEG) else TOTAL + 1

# ---------------- assets ----------------
_C = {}
def img(name, width=int(W * 1.10)):
    key = (name, width)
    if key not in _C:
        p = f"{NASA}/{name}" if os.path.exists(f"{NASA}/{name}") else f"{REPO}/brand/people/{name}"
        im = cv2.imread(p, cv2.IMREAD_COLOR); h, w = im.shape[:2]; s = width / w
        _C[key] = cv2.resize(im, (width, int(h * s)), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    return _C[key]

def cam(src, fx, fy, s, ang=0.0):
    h, w = src.shape[:2]; cx, cy = fx * w, fy * h
    M = cv2.getRotationMatrix2D((cx, cy), ang, s)
    M[0, 2] += W / 2 - cx; M[1, 2] += H / 2 - cy
    return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)

def stars_layers():
    if "stars" not in _C:
        out = []
        for seed, n, r0, r1, pad in [(1, 3200, 1, 3, 400), (2, 600, 2, 5, 400), (3, 90, 4, 8, 400)]:
            r = np.random.default_rng(seed); im = np.zeros((H + pad, W + pad), np.uint8)
            for x, y, b, s in zip(r.uniform(0, W + pad, n), r.uniform(0, H + pad, n), r.uniform(0.3, 1, n) ** 2, r.uniform(r0, r1, n)):
                cv2.circle(im, (int(x * 4), int(y * 4)), int(s * 2), int(255 * b), -1, cv2.LINE_AA, shift=2)
            out.append(cv2.GaussianBlur(im, (0, 0), 0.8))
        # nebula haze (violet/teal), uint8 BGR
        r = np.random.default_rng(7); acc = np.zeros((90, 160), np.float32)
        for k, sz in enumerate([3, 6, 12, 24]):
            acc += cv2.resize(r.standard_normal((sz, int(sz * 16 / 9) + 1)).astype(np.float32), (160, 90), interpolation=cv2.INTER_CUBIC) / (k + 1)
        acc = np.clip((acc - acc.mean()) / acc.std() * 0.5 + 0.2, 0, 1) ** 1.8
        acc = cv2.resize(acc, (W + 400, H + 400), interpolation=cv2.INTER_CUBIC)
        hz = np.stack([acc * 70, acc * 30, acc * 52], -1).astype(np.uint8)
        _C["stars"] = out; _C["haze"] = hz
    return _C["stars"], _C["haze"]

def space(t, drift=1.0, haze=1.0):
    st, hz = stars_layers(); pad = 400
    ox = int(pad / 2 + 80 * math.sin(t * 0.03)); oy = int(pad / 2 + 50 * math.cos(t * 0.025))
    base = hz[oy:oy + H, ox:ox + W].copy() if haze > 0 else np.zeros((H, W, 3), np.uint8)
    if haze != 1.0: base = cv2.convertScaleAbs(base, alpha=haze)
    base = cv2.add(base, np.full((H, W, 3), (14, 7, 5), np.uint8))
    for li, lay in enumerate(st):
        sp = (4 + li * 10) * drift
        x0 = int((pad / 2 + t * sp) % pad); y0 = int((pad / 2 + t * sp * 0.3) % pad)
        s = lay[y0:y0 + H, x0:x0 + W]
        base = cv2.add(base, cv2.merge([s, s, s]))
    return base

GRAIN = [((np.random.default_rng(k).standard_normal((H // 2, W // 2)) * 7) + 128).clip(0, 255).astype(np.uint8) for k in range(8)]
GRAIN = [cv2.resize(g, (W, H), interpolation=cv2.INTER_NEAREST) for g in GRAIN]
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
R2 = ((XX - W / 2) / (W / 2)) ** 2 + ((YY - H / 2) / (H / 2)) ** 2
VIG = (255 * (1 - 0.42 * np.clip(R2 - 0.3, 0, 1.6) / 1.6)).astype(np.uint8)
VIG3 = cv2.merge([VIG, VIG, VIG]); del YY, XX, R2
# grade: teal shadows / warm highlights + gentle S-curve
x = np.arange(256) / 255.0
sc = np.clip(x + 0.08 * np.sin(2 * math.pi * x) * -1 * 0 + 0.10 * (x - 0.5) * (1 - abs(2 * x - 1)), 0, 1)
LUT = np.stack([np.clip(sc * 255 + 10 * (1 - x) ** 2, 0, 255),            # B: teal shadows
                np.clip(sc * 255 + 4 * (1 - x) ** 2, 0, 255),
                np.clip(sc * 255 + 10 * x ** 2 - 4 * (1 - x) ** 2, 0, 255)], -1).astype(np.uint8).reshape(256, 1, 3)

def finish(frame, fi):
    frame = cv2.LUT(frame, LUT)
    frame = cv2.multiply(frame, VIG3, scale=1 / 255)
    g = GRAIN[fi % 8]
    frame = cv2.addWeighted(frame, 1.0, cv2.merge([g, g, g]), 0.15, -0.15 * 128)
    return frame

def over(frame, surf, alpha=1.0):
    a = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    al = a[..., 3]
    if not al.any(): return frame
    inv = cv2.merge([255 - al] * 3)
    fg = a[..., :3]
    return cv2.add(cv2.multiply(frame, inv, scale=1 / 255), fg)

def glowdot(frame, x, y, r, col, a=1.0):
    """additive soft glow (col RGB 0..1) on a crop"""
    R = int(r * 3); x0, y0 = int(x - R), int(y - R)
    if x0 + 2 * R < 0 or y0 + 2 * R < 0 or x0 >= W or y0 >= H: return
    key = ("g", R)
    if key not in _C:
        yy, xx = np.mgrid[-R:R, -R:R]; _C[key] = np.exp(-(xx ** 2 + yy ** 2) / (r * r)).astype(np.float32)
    g = _C[key]
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + 2 * R), min(H, y0 + 2 * R)
    gg = g[ya - y0:yb - y0, xa - x0:xb - x0, None] * np.array(col[::-1], np.float32) * 255 * a
    frame[ya:yb, xa:xb] = cv2.add(frame[ya:yb, xa:xb], gg.astype(np.uint8))

# ---------------- cairo helpers ----------------
def font(c, size, w=B): c.select_font_face(F, cairo.FONT_SLANT_NORMAL, w); c.set_font_size(size)
def tw(c, s, size, w=B): font(c, size, w); return c.text_extents(s)[4]
def text(c, s, x, y, size, rgb=WHITE, a=1.0, w=B, align="c", shadow=True, stroke=0):
    if a <= 0.01: return
    font(c, size, w); wd = c.text_extents(s)[4]
    x0 = x - wd / 2 if align == "c" else (x - wd if align == "r" else x)
    if stroke:
        c.move_to(x0, y); c.text_path(s); c.set_source_rgba(0, 0, 0, 0.85 * a); c.set_line_width(stroke); c.stroke()
    elif shadow:
        c.set_source_rgba(0, 0, 0, 0.55 * a); c.move_to(x0 + 3, y + 4); c.show_text(s)
    c.set_source_rgba(*rgb, a); c.move_to(x0, y); c.show_text(s)
def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()
def glass(c, x, y, w, h, a=1.0, edge=GOLD, r=28):
    rrect(c, x, y, w, h, r); c.set_source_rgba(0.03, 0.05, 0.12, 0.62 * a); c.fill_preserve()
    c.set_source_rgba(*edge, 0.55 * a); c.set_line_width(2.5); c.stroke()
def tag(c, s, x, y, col=GOLD, a=1.0, size=30):
    w = tw(c, s, size) + 44; rrect(c, x, y, w, size + 28, (size + 28) / 2)
    c.set_source_rgba(*col, 0.92 * a); c.fill(); text(c, s, x + w / 2, y + size + 6, size, (0.04, 0.05, 0.12), a, shadow=False)
def credit(c, s, a=1.0): text(c, s, W - 60, 70, 24, GREY, 0.75 * a, N, "r")
def line(c, x0, y0, x1, y1, p, col=WHITE, a=1.0, lw=4, dash=None):
    if p <= 0: return
    c.set_source_rgba(*col, a); c.set_line_width(lw)
    if dash: c.set_dash(dash)
    c.move_to(x0, y0); c.line_to(x0 + (x1 - x0) * p, y0 + (y1 - y0) * p); c.stroke(); c.set_dash([])
def circle(c, x, y, r, col, a=1.0, lw=4, fill=False, p=1.0, dash=None):
    c.set_source_rgba(*col, a); c.set_line_width(lw)
    if dash: c.set_dash(dash)
    c.new_sub_path(); c.arc(x, y, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * p)
    c.fill() if fill else c.stroke(); c.set_dash([])
def fmt(n): return f"{int(round(n)):,}"
def count(p, target): return target * eout(p)
def letterbox(c, a=1.0):
    c.set_source_rgba(0, 0, 0, a); c.rectangle(0, 0, W, LB); c.fill(); c.rectangle(0, H - LB, W, LB); c.fill()

def subtitle(c, tr, a):
    if a <= 0.01: return
    size = 50; font(c, size, B); maxw = 1900
    words = tr.split(); lines = [""]
    for wd in words:
        t2 = (lines[-1] + " " + wd).strip()
        if c.text_extents(t2)[4] > maxw and lines[-1]: lines.append(wd)
        else: lines[-1] = t2
    lh = 66; h = lh * len(lines) + 30; y0 = H - 70 - h
    wmax = max(c.text_extents(s)[4] for s in lines) + 70
    rrect(c, W / 2 - wmax / 2, y0, wmax, h, 20); c.set_source_rgba(0, 0, 0, 0.62 * a); c.fill()
    for k, s in enumerate(lines):
        text(c, s, W / 2, y0 + 15 + lh * (k + 1) - 16, size, (1, 0.97, 0.88), a, shadow=False)

def lt(seg, t, k): return t - (seg["lines"][k]["start"] - seg["a"]) if k < len(seg["lines"]) else -1
def cur(seg, t):
    k = 0
    for i, ln in enumerate(seg["lines"]):
        if t + seg["a"] >= ln["start"] - 0.2: k = i
    return k

# ---------------- scenes: return (frame_uint8, draw(c)) ----------------
def sc_sand(seg, t, u):
    src = img("stargazer-man-hilltop-milky-way.jpg")
    z = eio((t - 2.2) / max(1, u - 2.6))
    fr = cam(src, 0.5 + 0.08 * z, 0.32 * z + 0.5 * (1 - z), 1.0 + 0.04 * eio(t / 3) + 1.2 * z ** 2)
    def d(c):
        s = 90 + 2600 * z ** 3; X, Y = W * 0.5 + 0 * z, H * 0.40 * (1 - z) + H * 0.5 * z
        a = 1 - clamp((z - 0.7) / 0.3)
        c.set_source_rgba(*GOLD, a); c.set_line_width(6); c.rectangle(X - s / 2, Y - s / 2, s, s); c.stroke()
        text(c, "THIS TINY PATCH OF SKY…", X, Y - s / 2 - 50, 64, WHITE, a, stroke=8)
        text(c, "a grain of sand at arm's length", X, Y + s / 2 + 70, 44, GOLD, a, B)
        credit(c, "AI-generated image (fictional person)", a)
    return fr, d

def sc_deep(seg, t, u):
    src = img("webb_first_deep_field.png", int(W * 1.06))
    s = 1.0 + 0.07 * eio(t / max(u, 1)) ; fr = cam(src, 0.5, 0.52, s * 1.0)
    fr = cv2.add(fr, 0) if False else fr
    if t < 0.5: fr = cv2.addWeighted(fr, eio(t / 0.5), space(t), 1 - eio(t / 0.5), 0)
    def d(c):
        credit(c, "Image: NASA, ESA, CSA, STScI — Webb's First Deep Field")
        p = eio(lt(seg, t, 0) / 2.0)
        if p > 0:
            glass(c, 120, 200, 760, 210, p)
            text(c, fmt(count(p, 1000)) + "s", 500, 300, 92, GOLD, p)
            text(c, "OF GALAXIES IN ONE GRAIN", 500, 368, 32, WHITE, p, N)
        q = eio(lt(seg, t, 1) / 1.0)
        if q > 0: tag(c, "EACH: BILLIONS OF STARS", 120, 440, MINT, q)
    return fr, d

def sc_hill(seg, t, u):
    src = img("stargazer-man-hilltop-milky-way.jpg")
    fr = cam(src, 0.5, 0.5, 1.0 + 0.06 * eio(t / max(u, 1)))
    def d(c):
        letterbox(c, 1)
        p = eio(lt(seg, t, 0) / 1.2)
        text(c, "HOW BIG IS THE UNIVERSE?", W / 2, 420, 110, WHITE, p, stroke=10)
        q = eio(lt(seg, t, 1) / 1.0)
        text(c, "…and does space ever end?", W / 2, 520, 56, GOLD, q, N)
        credit(c, "AI-generated image (fictional person)", 1)
    return fr, d

def sc_card(seg, t, u):
    fr = space(seg["a"] + t, 2.5)
    en, trn = CHAPTERS[seg["ch"]]
    def d(c):
        a = eio(t / 0.5) * (1 - eio((t - CARD + 0.5) / 0.5))
        text(c, f"CHAPTER {seg['ch']}", W / 2, 560, 44, GOLD, a, N)
        s = 1 + 0.04 * eio(t / CARD)
        text(c, en, W / 2, 720, int(120 * s), WHITE, a, stroke=8)
        c.set_source_rgba(*GOLD, a); c.rectangle(W / 2 - 240 * eio(t / 1.2), 780, 480 * eio(t / 1.2), 5); c.fill()
        text(c, trn, W / 2, 870, 52, (0.85, 0.9, 1), a, N)
    return fr, d

def sc_earth(seg, t, u):
    fr = space(seg["a"] + t, 0.4, 0.6)
    src = img("GSFC_20171208_Archive_e001386.jpg", 1500)
    s = 0.62 + 0.04 * eio(t / max(u, 1))
    e = cv2.resize(src, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    h, w = e.shape[:2]; cx, cy = 900, 640
    m = np.zeros((h, w), np.uint8); cv2.circle(m, (w // 2, h // 2), int(w * 0.442), 255, -1, cv2.LINE_AA)
    x0, y0 = cx - w // 2, cy - h // 2; roi = fr[y0:y0 + h, x0:x0 + w]
    fr[y0:y0 + h, x0:x0 + w] = cv2.add(cv2.bitwise_and(roi, roi, mask=255 - m), cv2.bitwise_and(e, e, mask=m))
    R = w * 0.442
    k1 = lt(seg, t, 2)
    if k1 > 0:   # light beam circling 7.5 times per second -> slowed 'x7.5' trail
        ang = k1 * 2 * math.pi * 0.9
        for j in range(14):
            aj = ang - j * 0.07
            glowdot(fr, cx + (R + 40) * math.cos(aj), cy + (R + 40) * math.sin(aj), 14 - j * 0.8, (1, 0.95, 0.7), 1 - j / 14)
    def d(c):
        credit(c, "Image: NASA Goddard — Blue Marble 2012")
        p = eio(lt(seg, t, 1) / 1.5)
        if p > 0:
            line(c, cx - R, cy - R - 40, cx + R, cy - R - 40, p, GOLD, 1, 4)
            text(c, fmt(count(p, 12742)) + " km", cx, cy - R - 70, 56, GOLD, p)
        q = eio(k1 / 1.0)
        if q > 0:
            glass(c, 1640, 330, 780, 260, q, ICE)
            text(c, "× 7.5", 2030, 460, 120, ICE, q)
            text(c, "AROUND EARTH IN 1 SECOND", 2030, 540, 32, WHITE, q, N)
        r = eio(lt(seg, t, 3) / 1.0)
        if r > 0: tag(c, "LIGHT = OUR RULER", 1660, 640, GOLD, r, 36)
        m2 = eio(lt(seg, t, 4) / 1.0)
        if m2 > 0:
            glass(c, 1640, 760, 780, 200, m2, GREY)
            text(c, "MOON ≈ 1.3 light-seconds", 2030, 875, 44, WHITE, m2)
    return fr, d

def sc_sunline(seg, t, u):
    fr = space(seg["a"] + t, 0.8)
    k = cur(seg, t)
    zoom = eio(lt(seg, t, 2) / 2.5)   # zoom out after the 8-minute part
    sx = 420 - 300 * zoom; ex = sx + (1100 * (1 - zoom) + 28 * zoom)
    glowdot(fr, sx, 720, 90 * (1 - 0.7 * zoom) + 10, (1, 0.8, 0.4), 1.2)
    glowdot(fr, sx, 720, 40 * (1 - 0.7 * zoom) + 6, (1, 1, 0.9), 1.5)
    if zoom > 0.6: glowdot(fr, 2300, 720, 30, (1, 0.6, 0.45), eio((zoom - 0.6) / 0.4) * 1.3)
    def d(c):
        circle(c, ex, 720, 16 * (1 - 0.6 * zoom) + 4, ICE, 1, fill=True)
        text(c, "SUN", sx, 720 + 190 * (1 - 0.6 * zoom), 40, GOLD, 1 - zoom * 0.5, N)
        text(c, "EARTH", ex, 720 + 80, 34, ICE, 1 - zoom, N)
        p = eio(lt(seg, t, 0) / 2.0)
        line(c, sx + 100 * (1 - zoom), 640, ex, 640, p * (1 - zoom), GOLD, 1, 4, [16, 12])
        if p > 0: text(c, f"{count(p, 8):.0f} MIN  ·  8 LIGHT-MINUTES", (sx + ex) / 2, 600, 52, GOLD, p * (1 - zoom))
        if zoom > 0:
            line(c, ex + 40, 820, 2260, 820, zoom, WHITE, 0.8, 3)
            text(c, "PROXIMA CENTAURI", 2300, 640, 38, (1, 0.7, 0.55), zoom)
            text(c, "4.24 LIGHT-YEARS", 1300, 900, 64, WHITE, zoom)
            text(c, "8 light-minutes  vs  2.2 million light-minutes", 1300, 970, 34, GREY, zoom, N)
        v = eio(lt(seg, t, 3) / 1.2)
        if v > 0:
            glass(c, 760, 230, 1080, 230, v, RED)
            text(c, "VOYAGER: 70,000+ YEARS", 1300, 340, 70, RED, v)
            text(c, "~61,000 km/h", 1300, 410, 34, WHITE, v, N)
        w2 = eio(lt(seg, t, 4) / 1.2)
        if w2 > 0:
            line(c, ex, 1050, ex + 6 + 0.0003 * 1, 1050, 1, MINT, w2, 10)
            text(c, "VOYAGER 1 after ~49 years: 1 light-day", 1300, 1090, 40, MINT, w2)
    return fr, d

def sc_milky(seg, t, u, marker=False):
    src = img("PIA10748.jpg", 1900)
    fr = space(seg["a"] + t, 0.3, 0.5)
    rot = -6 * t / max(u, 1)
    g = cam(src, 0.5, 0.5, 0.75 + 0.06 * eio(t / max(u, 1)), rot)
    fr = cv2.max(fr, g)
    cx, cy, R = W / 2, H / 2, 1900 * 0.81 * 0.5 * 0.85
    def d(c):
        credit(c, "Artist's concept: NASA/JPL-Caltech/R. Hurt")
        if not marker:
            p = eio(lt(seg, t, 0) / 1.5)
            if p > 0:
                glass(c, 80, 200, 700, 220, p, VIO)
                text(c, f"{count(p, 100):.0f}–{count(p, 400):.0f}", 430, 300, 80, VIO, p)
                text(c, "BILLION STARS", 430, 375, 36, WHITE, p, N)
            q = eio(lt(seg, t, 1) / 1.5)
            if q > 0:
                line(c, cx - 700, 1180, cx + 700, 1180, q, GOLD, 1, 4)
                text(c, fmt(count(q, 100000)) + " LIGHT-YEARS", cx, 1250, 60, GOLD, q)
            r = eio(lt(seg, t, 2) / 1.2)
            if r > 0: tag(c, "LIGHT NEEDS 100,000 YEARS TO CROSS", 1640, 220, ICE, r, 32)
        else:
            p = eio(lt(seg, t, 0) / 1.0)
            hx, hy = cx + 40, cy + 345
            if p > 0:
                circle(c, hx, hy, 26 + 8 * math.sin(t * 4), GOLD, p, 5)
                line(c, hx + 30, hy + 10, hx + 330, hy + 120, p, GOLD, p, 3)
                text(c, "YOU ARE HERE", hx + 520, hy + 135, 46, GOLD, p)
    return fr, d

def sc_coin(seg, t, u):
    fr = space(seg["a"] + t, 0.3, 0.35)
    def d(c):
        p = eio(lt(seg, t, 0) / 1.5)
        cx, cy = 560, 640
        circle(c, cx, cy, 190, (0.85, 0.7, 0.35), 0.95 * p, 0, fill=True)
        circle(c, cx, cy, 190, (1, 0.85, 0.5), p, 8)
        for k, r in enumerate([30, 45, 60, 80, 115, 140, 160, 178]):
            circle(c, cx, cy, r * p, (0.15, 0.1, 0.02), 0.6 * p, 2)
        circle(c, cx, cy, 10, (1, 0.95, 0.6), p, fill=True)
        text(c, "SOLAR SYSTEM = 1 COIN", cx, cy + 290, 44, GOLD, p)
        q = eio(lt(seg, t, 1) / 2.0)
        if q > 0:
            x0 = 950; bw = 1450
            c.set_source_rgba(*VIO, 0.9 * q); rrect(c, x0, 520, bw * q, 70, 35); c.fill()
            text(c, "MILKY WAY ≈ 2,600 km", x0 + bw / 2, 500, 50, VIO, q)
            c.set_source_rgba(*RED, 0.9 * q); rrect(c, x0, 680, bw * 1600 / 2600 * q, 70, 35); c.fill()
            text(c, "TÜRKİYE end to end ≈ 1,600 km", x0 + bw * 0.31, 800, 40, RED, q, N)
        r = eio(lt(seg, t, 2) / 1.2)
        if r > 0:
            glass(c, 950, 920, 1450, 190, r, MINT)
            text(c, "NEAREST STAR ≈ 110 m  (a football pitch)", 1675, 1030, 48, MINT, r)
    return fr, d

def sc_milky2(seg, t, u):
    k1 = lt(seg, t, 1)
    if k1 < 0:
        return sc_milky(seg, t, u, marker=True)
    src = img("astronomer-woman-desert-telescope-alpha-centauri.jpg")
    fr = cam(src, 0.5, 0.5, 1.0 + 0.05 * eio(k1 / 12))
    if k1 < 0.6:
        f0, _ = sc_milky(seg, t, u, True); fr = cv2.addWeighted(fr, eio(k1 / 0.6), f0, 1 - eio(k1 / 0.6), 0)
    def d(c):
        letterbox(c, eio(k1 / 0.6))
        credit(c, "AI-generated image (fictional person)")
        p = eio(lt(seg, t, 2) / 1.0)
        if p > 0: tag(c, "1920s · EDWIN HUBBLE: OTHER GALAXIES EXIST", 140, LB + 50, GOLD, p, 34)
    return fr, d

def sc_recap(items, cols):
    def f(seg, t, u):
        fr = space(seg["a"] + t, 1.0, 0.7)
        def d(c):
            for k, (a_, b_) in enumerate(items):
                p = eio((t - 0.3 - k * 1.4) / 0.7)
                if p <= 0: continue
                x = 260 + k * 700; y = 520 + 40 * (1 - p)
                glass(c, x, y, 620, 330, p, cols[k])
                text(c, a_, x + 310, y + 140, 64, cols[k], p)
                text(c, b_, x + 310, y + 230, 44, WHITE, p, N)
        return fr, d
    return f

def sc_andromeda(seg, t, u):
    src = img("PIA04921.jpg", int(W * 1.5))
    fr = cam(src, 0.5, 0.5, 0.9 + 0.08 * eio(t / max(u, 1)), 3 * t / max(u, 1))
    def d(c):
        credit(c, "Image: NASA/JPL-Caltech (Andromeda, M31)")
        p = eio(lt(seg, t, 0) / 1.5)
        if p > 0:
            glass(c, 100, 200, 900, 220, p, ICE)
            text(c, f"{count(p, 2.5):.1f} MILLION", 550, 305, 80, ICE, p)
            text(c, "LIGHT-YEARS AWAY", 550, 375, 36, WHITE, p, N)
        q = eio(lt(seg, t, 1) / 1.2)
        if q > 0: tag(c, "THIS LIGHT IS OLDER THAN MODERN HUMANS", 100, 460, GOLD, q, 32)
        r = eio(lt(seg, t, 2) / 1.2)
        if r > 0:
            glass(c, 1700, 950, 760, 200, r, RED)
            text(c, "COLLISION: ~50 / 50", 2080, 1060, 56, RED, r)
            text(c, "in the next ~10 billion years", 2080, 1120, 30, WHITE, r, N)
    return fr, d

def web_img():
    if "web" not in _C:
        r = np.random.default_rng(42); im = np.zeros((H + 600, W + 600, 3), np.uint8)
        nodes = r.uniform(0, 1, (70, 2)) * [W + 600, H + 600]
        for i in range(len(nodes)):
            d = np.linalg.norm(nodes - nodes[i], axis=1); nb = np.argsort(d)[1:4]
            for j in nb:
                if d[j] > 700: continue
                for s in np.linspace(0, 1, int(d[j] / 6)):
                    p = nodes[i] * (1 - s) + nodes[j] * s + r.normal(0, 14, 2)
                    b = int(r.uniform(60, 230)); cv2.circle(im, (int(p[0]), int(p[1])), 1 + int(r.random() < 0.15), (b, int(b * 0.75), int(b * 0.85)), -1, cv2.LINE_AA)
            cv2.circle(im, tuple(int(v) for v in nodes[i]), 6, (255, 220, 235), -1, cv2.LINE_AA)
        glow = cv2.GaussianBlur(im, (0, 0), 6)
        _C["web"] = cv2.add(im, glow)
    return _C["web"]

def sc_web(seg, t, u):
    wi = web_img(); s = 1.15 - 0.15 * eio(t / max(u, 1))
    fr = cv2.add(space(seg["a"] + t, 0.2, 0.4), cam(wi, 0.5, 0.5, s))
    def d(c):
        cx, cy = W / 2, H / 2
        p = eio(lt(seg, t, 0) / 1.5)
        if p > 0:
            circle(c, cx, cy, 380 * p, GOLD, p, 5, dash=[22, 14])
            text(c, "LANIAKEA", cx, 230, 64, GOLD, p)
            circle(c, cx + 40, cy + 30, 9, MINT, p, fill=True); text(c, "us", cx + 80, cy + 40, 34, MINT, p, N, "l")
        q = eio(lt(seg, t, 1) / 1.0)
        if q > 0: text(c, "“immense heaven” in Hawaiian", cx, 295, 40, WHITE, q, N)
        r = eio(lt(seg, t, 2) / 1.5)
        if r > 0:
            glass(c, 80, 940, 900, 200, r, GOLD)
            text(c, f"~{count(r, 500):.0f} MILLION LY · {fmt(count(r, 100000))} GALAXIES", 530, 1055, 38, GOLD, r)
        w2 = eio(lt(seg, t, 3) / 1.2)
        if w2 > 0: tag(c, "THE COSMIC WEB", 1980, 200, VIO, w2, 38)
        credit(c, "Illustration (not to scale)")
    return fr, d

def sc_count(seg, t, u):
    src = img("GSFC_20171208_Archive_e001651.jpg", int(W * 1.0))
    fr = cam(src, 0.5, 0.5, 1.0 + 0.08 * eio(t / max(u, 1)))
    fr = cv2.convertScaleAbs(fr, alpha=0.8)
    def d(c):
        credit(c, "Image: NASA, ESA — Hubble eXtreme Deep Field")
        p = eio(lt(seg, t, 1) / 2.5)
        if p > 0:
            glass(c, 380, 420, 1800, 330, p, GOLD)
            v = 200e9 + (2e12 - 200e9) * eout(p)
            text(c, f"{v / 1e9:,.0f},000,000,000", W / 2, 570, 120, GOLD, p)
            text(c, "a few hundred billion … ~2 trillion galaxies", W / 2, 680, 42, WHITE, p, N)
        q = eio(lt(seg, t, 2) / 1.2)
        if q > 0: tag(c, "1 PER SECOND → 63,000+ YEARS TO COUNT", 680, 800, ICE, q, 40)
        r = eio(lt(seg, t, 3) / 1.0)
        if r > 0: text(c, "almost every speck = a galaxy", W / 2, 380, 48, MINT, r)
    return fr, d

def sc_age(seg, t, u):
    fr = space(seg["a"] + t, 0.5, 0.8)
    def d(c):
        p = eio(lt(seg, t, 0) / 2.5)
        x0, x1, y = 300, 2260, 760
        line(c, x0, y, x1, y, 1, GREY, 0.5, 3)
        line(c, x0, y, x1, y, p, GOLD, 1, 10)
        text(c, "BIG BANG", x0, y + 80, 36, WHITE, 1, N); text(c, "TODAY", x1, y + 80, 36, WHITE, p, N)
        text(c, f"{count(p, 13.8):.1f} BILLION YEARS", W / 2, 600, 96, GOLD, p)
        q = eio(lt(seg, t, 1) / 1.5)
        if q > 0:
            for k in range(5):
                xx = x0 + 120 + (x1 - x0 - 200) * ((q + k * 0.2) % 1)
                glowdot_c(c, xx, y - 60, (1, 0.95, 0.7), q)
            text(c, "light from the first galaxies", W / 2, y - 120, 36, (1, 0.95, 0.7), q, N)
        r = eio(lt(seg, t, 2) / 1.2)
        if r > 0: text(c, "13.8 billion light-years?", W / 2, 1000, 70, WHITE, r)
        s_ = eio(lt(seg, t, 3) / 1.0)
        if s_ > 0: text(c, "BUT SPACE WAS STRETCHING", W / 2, 1100, 56, RED, s_)
    return fr, d

def glowdot_c(c, x, y, col, a):
    g = cairo.RadialGradient(x, y, 0, x, y, 30); g.add_color_stop_rgba(0, *col, a); g.add_color_stop_rgba(1, *col, 0)
    c.set_source(g); c.arc(x, y, 30, 0, 2 * math.pi); c.fill()

def sc_balloon(seg, t, u):
    fr = space(seg["a"] + t, 0.3, 0.5)
    def d(c):
        cx, cy = W / 2, 700
        g = clamp(t / max(u, 1))
        R = 250 + 330 * eio(g)
        grd = cairo.RadialGradient(cx - R * 0.3, cy - R * 0.3, R * 0.1, cx, cy, R)
        grd.add_color_stop_rgba(0, 0.95, 0.45, 0.5, 0.9); grd.add_color_stop_rgba(1, 0.45, 0.08, 0.2, 0.9)
        c.set_source(grd); c.arc(cx, cy, R, 0, 2 * math.pi); c.fill()
        r_ = np.random.default_rng(3)
        for k in range(26):
            a = r_.uniform(0, 2 * math.pi); rr = r_.uniform(0.15, 0.9)
            circle(c, cx + R * rr * math.cos(a), cy + R * rr * math.sin(a), 6, WHITE, 0.6, fill=True)
        # ant path: start point A fixed on surface (moves with expansion), ant walks towards B (center)
        a0 = math.radians(200); sA = (cx + R * 0.85 * math.cos(a0), cy + R * 0.85 * math.sin(a0))
        walk = eio(g * 1.2)
        ax = sA[0] + (cx - sA[0]) * walk; ay = sA[1] + (cy - sA[1]) * walk
        circle(c, sA[0], sA[1], 14, GOLD, 1, fill=True); text(c, "START", sA[0], sA[1] - 30, 32, GOLD, 1, B)
        circle(c, cx, cy, 14, MINT, 1, fill=True); text(c, "YOU", cx + 60, cy + 12, 32, MINT, 1, B, "l")
        line(c, sA[0], sA[1], ax, ay, 1, GOLD, 0.9, 4, [10, 8])
        circle(c, ax, ay, 10, (0.1, 0.05, 0.02), 1, fill=True); circle(c, ax, ay, 10, WHITE, 1, 2)
        q = eio(lt(seg, t, 1) / 1.2)
        if q > 0:
            glass(c, 560, 1100, 1440, 120, q, GOLD)
            text(c, "distance now  >  distance travelled", W / 2, 1178, 52, GOLD, q)
        credit(c, "Analogy (not to scale)")
    return fr, d

def sc_sphere(seg, t, u, mode="sphere"):
    fr = space(seg["a"] + t, 0.3, 0.6)
    cx, cy = W / 2, 690
    def d(c):
        p = eio(t / 1.8)
        R = 520 * p
        grd = cairo.RadialGradient(cx, cy, R * 0.2, cx, cy, max(R, 1))
        grd.add_color_stop_rgba(0, 0.2, 0.35, 0.8, 0.05); grd.add_color_stop_rgba(0.9, 0.35, 0.5, 1.0, 0.18); grd.add_color_stop_rgba(1, 1, 0.6, 0.3, 0.6)
        c.set_source(grd); c.arc(cx, cy, max(R, 1), 0, 2 * math.pi); c.fill()
        circle(c, cx, cy, R, (1, 0.7, 0.4), p, 5)
        circle(c, cx, cy, 10, MINT, 1, fill=True); text(c, "YOU", cx, cy + 50, 34, MINT, 1)
        if mode == "sphere":
            q = eio(lt(seg, t, 0) / 1.5)
            if q > 0:
                line(c, cx, cy, cx + 520, cy, q, GOLD, 1, 5)
                text(c, f"{count(q, 46):.0f} BILLION LY", cx + 260, cy - 30, 46, GOLD, q)
            r = eio(lt(seg, t, 1) / 1.0)
            if r > 0:
                for k in range(8):
                    a = k * math.pi / 4 + 0.3
                    line(c, cx, cy, cx + 520 * math.cos(a), cy + 520 * math.sin(a), r, GOLD, 0.45, 3)
            s_ = eio(lt(seg, t, 2) / 1.5)
            if s_ > 0:
                glass(c, 1880, 1000, 620, 210, s_, GOLD)
                text(c, f"~{count(s_, 93):.0f} BILLION LY", 2190, 1095, 54, GOLD, s_)
                text(c, "ACROSS", 2190, 1160, 34, WHITE, s_, N)
                tag(c, "THE OBSERVABLE UNIVERSE", 80, 200, ICE, s_, 36)
        elif mode == "reach":
            q = eio(lt(seg, t, 1) / 1.5)
            r18 = 520 * 18 / 46
            if q > 0:
                c.set_source_rgba(*RED, 0.25 * q); c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); c.new_sub_path(); c.arc(cx, cy, 520, 0, 2 * math.pi); c.new_sub_path(); c.arc(cx, cy, r18, 0, 2 * math.pi); c.fill(); c.set_fill_rule(cairo.FILL_RULE_WINDING)
                circle(c, cx, cy, r18, MINT, q, 5)
                text(c, "18 BILLION LY", cx, cy - r18 - 25, 40, MINT, q)
            r = eio(lt(seg, t, 3) / 1.5)
            if r > 0:
                glass(c, 80, 950, 640, 230, r, RED); text(c, f"{count(r, 94):.0f}%", 400, 1065, 96, RED, r); text(c, "UNREACHABLE", 400, 1140, 34, WHITE, r, N)
                glass(c, 1840, 950, 640, 230, r, MINT); text(c, "6%", 2160, 1065, 96, MINT, r); text(c, "REACHABLE", 2160, 1140, 34, WHITE, r, N)
            m = eio(lt(seg, t, 2) / 1.0)
            if m > 0: tag(c, "OLD LIGHT ARRIVES · OUR MESSAGES NEVER WILL", 80, 200, GOLD, m, 36)
    return fr, d

def sc_cmb(seg, t, u):
    src = img("PIA16873.jpg", int(W * 1.05))
    fr = space(seg["a"] + t, 0.3, 0.4)
    g = cam(src, 0.5, 0.5, 0.95 + 0.06 * eio(t / max(u, 1)))
    a = eio(t / 1.2); fr = cv2.addWeighted(fr, 1, g, a, 0)
    def d(c):
        credit(c, "Image: ESA and the Planck Collaboration (via NASA/JPL)")
        p = eio(lt(seg, t, 0) / 1.2)
        if p > 0: tag(c, "THE OLDEST LIGHT", 120, 200, GOLD, p, 40)
        q = eio(lt(seg, t, 1) / 1.0)
        if q > 0: text(c, "COSMIC MICROWAVE BACKGROUND", W / 2, 1070, 64, WHITE, q, stroke=8)
        r = eio(lt(seg, t, 2) / 1.2)
        if r > 0:
            glass(c, 1720, 180, 760, 240, r, ICE)
            text(c, "380,000 YEARS", 2100, 285, 64, ICE, r); text(c, "after the Big Bang · 2.7 K", 2100, 360, 34, WHITE, r, N)
    return fr, d

def sc_horizon(seg, t, u):
    k2 = lt(seg, t, 2)
    if k2 > 0:
        src = img("stargazer-man-hilltop-milky-way.jpg")
        fr = cam(src, 0.62, 0.55, 1.12 + 0.05 * eio(k2 / 8))
        def d(c):
            letterbox(c, 1); credit(c, "AI-generated image (fictional person)")
            p = eio(k2 / 1.2)
            text(c, "WE SEE TO OUR HORIZON", W / 2, 430, 84, WHITE, p, stroke=8)
            q = eio((k2 - 2.5) / 1.0)
            text(c, "the universe doesn't stop there", W / 2, 520, 50, GOLD, q, N)
        return fr, d
    fr = space(seg["a"] + t, 0.3, 0.6)
    def d(c):
        for k, (cx, col, lbl) in enumerate([(1000, MINT, "YOUR VIEW"), (1600, VIO, "THEIR VIEW")]):
            p = eio((lt(seg, t, k)) / 1.5)
            if p <= 0: continue
            c.set_source_rgba(*col, 0.12 * p); c.arc(cx, 700, 460 * p, 0, 2 * math.pi); c.fill()
            circle(c, cx, 700, 460 * p, col, p, 4)
            circle(c, cx, 700, 10, col, p, fill=True)
            text(c, lbl, cx, 700 - 490, 42, col, p)
        q = eio(lt(seg, t, 0) / 1.0)
        if q > 0: text(c, "everyone is at the centre of their own bubble", W / 2, 1150, 44, WHITE, q, N)
    return fr, d

def sc_x250(seg, t, u):
    fr = space(seg["a"] + t, 0.3, 0.6)
    def d(c):
        p = eio(lt(seg, t, 0) / 1.5)
        if p > 0:
            # flat grid
            for k in range(-8, 9):
                x = W / 2 + k * 140
                line(c, W / 2 + k * 40, 540, x, 840, p, ICE, 0.35, 2)
            for j in range(6):
                y = 540 + j * 60; c.set_source_rgba(*ICE, 0.35 * p); c.set_line_width(2)
                c.move_to(W / 2 - 340 - j * 166, y); c.line_to(W / 2 + 340 + j * 166, y); c.stroke()
            text(c, "SPACE IS FLAT  (within ~0.25%)", W / 2, 460, 54, ICE, p)
        q = eio(lt(seg, t, 1) / 2.0)
        if q > 0:
            fade = 1 - eio(lt(seg, t, 0) / 1.5) * 0
            c.set_source_rgba(0, 0, 0, 0.6 * q); c.rectangle(0, 0, W, H); c.fill()
            circle(c, 500, 760, 22, MINT, q, fill=True); text(c, "what we see", 500, 830, 34, MINT, q, N)
            R = 22 * (1 + 249 * eio(q))
            c.set_source_rgba(*GOLD, 0.9 * q); c.set_line_width(5); c.new_sub_path(); c.arc(500, 760, R, -0.9, 0.9); c.stroke()
            glass(c, 1300, 420, 1060, 300, q, GOLD)
            text(c, f"≥ {count(q, 250):.0f}×", 1830, 570, 130, GOLD, q)
            text(c, "the whole universe (one estimate, 2011)", 1830, 660, 36, WHITE, q, N)
        r = eio(lt(seg, t, 2) / 1.0)
        if r > 0: tag(c, "…OR EVEN BIGGER", 1300, 760, RED, r, 40)
    return fr, d

def sc_answer(seg, t, u):
    src = img("stargazer-man-hilltop-milky-way.jpg")
    fr = cam(src, 0.45, 0.5, 1.02 + 0.06 * eio(t / max(u, 1)))
    def d(c):
        letterbox(c, 1); credit(c, "AI-generated image (fictional person)")
        p = eio(lt(seg, t, 1) / 1.2)
        text(c, "DOES SPACE EVER END?", W / 2, 420, 100, WHITE, p, stroke=10)
        q = eio((lt(seg, t, 1) - 2.2) / 1.0)
        text(c, "no one knows — yet", W / 2, 520, 56, GOLD, q, N)
        r = eio(lt(seg, t, 2) / 1.0)
        if r > 0: tag(c, "BUT: NO EDGE YOU COULD FLY TO", 140, H - LB - 120, RED, r, 38)
    return fr, d

def sc_shapes(seg, t, u):
    fr = space(seg["a"] + t, 0.3, 0.6)
    def d(c):
        p = eio(lt(seg, t, 0) / 1.5)
        cx = 750
        for k in range(-10, 11):
            line(c, cx + k * 30, 600, cx + k * 90, 900, p, MINT, 0.5, 2)
        for j in range(7):
            y = 600 + j * 50; w = 300 + j * 100
            c.set_source_rgba(*MINT, 0.5 * p); c.set_line_width(2); c.move_to(cx - w, y); c.line_to(cx + w, y); c.stroke()
        text(c, "INFINITE", cx, 500, 70, MINT, p); text(c, "goes on forever", cx, 1000, 40, WHITE, p, N)
        q = eio((lt(seg, t, 0) - 3.5) / 1.5)
        sx, sy, R = 1850, 750, 260
        if q > 0:
            rot = t * 0.4
            for k in range(8):
                a = rot + k * math.pi / 8; rx = abs(R * math.cos(a))
                c.save(); c.translate(sx, sy); c.scale(max(rx, 1) / R, 1); c.arc(0, 0, R, 0, 2 * math.pi); c.restore()
                c.set_source_rgba(*GOLD, 0.6 * q); c.set_line_width(2); c.stroke()
            for j in range(1, 6):
                yy = -R + j * R / 3; rr = math.sqrt(max(R * R - yy * yy, 0))
                c.save(); c.translate(sx, sy + yy); c.scale(1, 0.25); c.arc(0, 0, rr, 0, 2 * math.pi); c.restore()
                c.set_source_rgba(*GOLD, 0.6 * q); c.stroke()
            text(c, "FINITE, NO EDGE", sx, 430, 70, GOLD, q); text(c, "curves back on itself", sx, 1080, 40, WHITE, q, N)
        r = eio(lt(seg, t, 1) / 1.0)
        if r > 0: text(c, "either way: no “outside”", W / 2, 1140, 56, RED, r)
        s_ = eio(lt(seg, t, 2) / 1.0)
        if s_ > 0: tag(c, "STILL BEING MEASURED", 80, 200, ICE, s_, 36)
    return fr, d

def sc_goodbye(seg, t, u):
    src = img("webb_first_deep_field.png", int(W * 1.06))
    fr = cam(src, 0.5, 0.5, 1.07 - 0.05 * eio(t / max(u, 1)))
    dim = 1 - 0.75 * eio(t / max(u, 1))
    fr = cv2.convertScaleAbs(fr, alpha=dim)
    def d(c):
        credit(c, "Image: NASA, ESA, CSA, STScI")
        p = eio(lt(seg, t, 0) / 2.0)
        if p > 0:
            glass(c, 560, 520, 1440, 300, p, RED)
            text(c, f"{count(p, 160):.0f} BILLION STARS", W / 2, 650, 100, RED, p)
            text(c, "slip out of reach every year", W / 2, 740, 44, WHITE, p, N)
        r = eio(lt(seg, t, 2) / 1.0)
        if r > 0: text(c, "a universe slowly saying goodbye", W / 2, 1000, 60, GOLD, r)
    return fr, d

def sc_question(seg, t, u):
    src = img("stargazer-man-hilltop-milky-way.jpg")
    fr = cv2.convertScaleAbs(cam(src, 0.5, 0.45, 1.1), alpha=0.45)
    def d(c):
        p = eio(t / 0.8)
        text(c, "DOES SPACE GO ON FOREVER?", W / 2, 420, 90, WHITE, p, stroke=8)
        for k, (lb, col, x) in enumerate([("YES", MINT, W / 2 - 330), ("NO", RED, W / 2 + 330)]):
            q = eio((t - 0.6 - 0.3 * k) / 0.6)
            glass(c, x - 250, 560, 500, 260, q, col)
            text(c, lb, x, 730, 140, col, q)
        text(c, "Tell me in the comments", W / 2, 940, 46, GOLD, p, N)
    return fr, d

def sc_teaser(seg, t, u):
    fr = space(seg["a"] + t, 1.4, 0.5)
    cx, cy = W / 2, 640
    glowdot(fr, cx, cy, 300, (1, 0.5, 0.15), 0.8)
    cv2.ellipse(fr, (int(cx), int(cy)), (430, 90), -8, 0, 360, (60, 150, 255), 22, cv2.LINE_AA)
    cv2.circle(fr, (int(cx), int(cy)), 190, (0, 0, 0), -1, cv2.LINE_AA)
    cv2.ellipse(fr, (int(cx), int(cy)), (430, 90), -8, 180, 360, (90, 190, 255), 26, cv2.LINE_AA)
    def d(c):
        p = eio(t / 0.8)
        tag(c, "NEXT VIDEO", 120, 200, GOLD, p, 40)
        text(c, "WHAT HAPPENS IF YOU FALL INTO A BLACK HOLE?", W / 2, 1050, 72, WHITE, p, stroke=8)
        q = eio(lt(seg, t, 1) / 0.8)
        if q > 0:
            rrect(c, W / 2 - 260, 1120, 520, 100, 50); c.set_source_rgba(0.85, 0.1, 0.1, q); c.fill()
            text(c, "SUBSCRIBE", W / 2, 1188, 48, WHITE, q, shadow=False)
        credit(c, "Illustration")
    return fr, d

SCENES = {"sand": sc_sand, "deep": sc_deep, "hill": sc_hill, "card": sc_card, "earth": sc_earth, "sunline": sc_sunline,
          "milky": sc_milky, "coin": sc_coin, "milky2": sc_milky2,
          "recap2": sc_recap([("EARTH", "a dot"), ("SUN", "one star"), ("MILKY WAY", "one island")], [ICE, GOLD, VIO]),
          "andromeda": sc_andromeda, "web": sc_web, "count": sc_count, "age": sc_age, "balloon": sc_balloon,
          "sphere": sc_sphere, "cmb": sc_cmb, "horizon": sc_horizon, "x250": sc_x250,
          "reach": lambda s, t, u: sc_sphere(s, t, u, "reach"), "answer": sc_answer, "shapes": sc_shapes,
          "goodbye": sc_goodbye, "question": sc_question, "teaser": sc_teaser}

def seg_at(T):
    for k, s in enumerate(SEG):
        if s["a"] <= T < s["b"]: return k
    return len(SEG) - 1

def render_seg(k, T):
    s = SEG[k]; t = T - s["a"]; u = s["b"] - s["a"]
    fr, d = SCENES[s["id"]](s, t, u)
    return fr, d

def frame(fi):
    T = fi / FPS; k = seg_at(T); s = SEG[k]
    fr, d = render_seg(k, T)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    d(c)
    fr = over(fr, surf)
    # transition: 0.5 s light-leak crossfade from previous segment
    t = T - s["a"]
    if k > 0 and t < 0.45:
        pf, pd = render_seg(k - 1, T)
        s2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c2 = cairo.Context(s2); pd(c2); pf = over(pf, s2)
        a = eio(t / 0.45); fr = cv2.addWeighted(fr, a, pf, 1 - a, 0)
        flash = math.sin(math.pi * a) * 28
        fr = cv2.add(fr, np.full_like(fr, (int(flash * 0.4), int(flash * 0.7), int(flash))))
    fr = finish(fr, fi)
    # subtitles on top (after grain), not on chapter cards
    ln = None
    for x in L:
        if x["start"] - 0.1 <= T <= x["end"] + 0.35: ln = x
    if ln is not None and s["kind"] != "card":
        s3 = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c3 = cairo.Context(s3)
        a = clamp((T - ln["start"] + 0.1) / 0.15) * clamp((ln["end"] + 0.35 - T) / 0.15)
        subtitle(c3, ln["tr"], a); fr = over(fr, s3)
    return fr

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "stills":
        os.makedirs(os.path.join(HERE, "stills"), exist_ok=True)
        for a in sys.argv[2:]:
            cv2.imwrite(os.path.join(HERE, "stills", f"s_{a}.jpg"), frame(int(float(a) * FPS)), [cv2.IMWRITE_JPEG_QUALITY, 85])
    elif mode == "part":
        K, Nn, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        a, b = NF * K // Nn, NF * (K + 1) // Nn
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                              "-i", "-", "-c:v", "libx264", "-preset", "medium", "-tune", "film", "-b:v", "1650k", "-maxrate", "2600k", "-bufsize", "5200k", "-g", "60", "-bf", "2", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        import time; t0 = time.time()
        for fi in range(a, b):
            p.stdin.write(frame(fi).tobytes())
            if (fi - a) % 300 == 0: print(K, fi - a, b - a, round(time.time() - t0), flush=True)
        p.stdin.close(); p.wait()
