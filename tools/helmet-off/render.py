"""Helmet-off Short: "Take off your helmet in space = 15 seconds".
AI person (Canva, fictional) + NASA photos + procedural lungs/bubbles/countdown, 2.5D camera,
zoom-through transitions, bloom, CA, vignette, grain, cold grade. Helpers adapted from tools/neutron-teaspoon.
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
GOLD = (1.0, 0.78, 0.22); ICE = (0.55, 0.85, 1.0); WHITE = (1, 1, 1)

def load(p):
    return cv2.imread(p, cv2.IMREAD_COLOR).astype(np.float32) / 255.0


# ---------- helpers ----------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eio(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x):
    x = clamp(x); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def cam(img, cx, cy, s, ang=0.0, ox=0.0, oy=0.0):
    """map source point (cx,cy) to frame centre (+offset), scale s (out px per src px), rotate ang deg"""
    M = cv2.getRotationMatrix2D((cx, cy), ang, s)
    M[0, 2] += W / 2 + ox - cx; M[1, 2] += H / 2 + oy - cy
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
R2 = ((XX - W / 2) / (W / 2)) ** 2 + ((YY - H / 2) / (H / 2)) ** 2
VIG = (1 - 0.42 * np.clip(R2 - 0.25, 0, 1.6) / 1.6)[..., None].astype(np.float32)

rng0 = np.random.default_rng(7)
def starfield(n, seed, size):
    r = np.random.default_rng(seed)
    return r.uniform(0, 1, (n, 2)), r.uniform(0.3, 1.0, n), r.uniform(0.5, size, n)
STARS = [starfield(260, 1, 1.6), starfield(90, 2, 2.6), starfield(25, 3, 4.0)]
# nebula haze texture (low-res noise, colored)
def haze_tex(seed, tint):
    r = np.random.default_rng(seed)
    acc = np.zeros((480, 270), np.float32)
    for k, sz in enumerate([4, 8, 16, 32]):
        n = r.standard_normal((sz * 2, sz)).astype(np.float32)
        acc += cv2.resize(n, (270, 480), interpolation=cv2.INTER_CUBIC) / (k + 1)
    acc = np.clip((acc - acc.mean()) / acc.std() * 0.5 + 0.2, 0, 1) ** 1.6
    return acc[..., None] * np.array(tint, np.float32)
HAZE = haze_tex(11, (0.55, 0.25, 0.30))   # BGR: violet-blue haze
HAZE2 = haze_tex(5, (0.45, 0.30, 0.12))

def space_bg(t, drift=1.0, haze=HAZE):
    """3-layer parallax: haze (slow), far stars, near stars."""
    hz = cv2.resize(haze, (int(W * 1.2), int(H * 1.2)))
    ox = int(40 + 30 * math.sin(t * 0.25 * drift)); oy = int(60 + t * 6 * drift) % 120
    img = hz[oy:oy + H, ox:ox + W].copy() * 0.55
    img += np.array([0.035, 0.018, 0.012], np.float32)
    for li, (pos, br, sz) in enumerate(STARS):
        sp = (4 + li * 14) * drift
        xs = ((pos[:, 0] * W + t * sp * 0.6) % W).astype(int)
        ys = ((pos[:, 1] * H + t * sp) % H).astype(int)
        tw = 0.75 + 0.25 * np.sin(t * 3 + np.arange(len(br)))
        for x, y, b, s, w in zip(xs, ys, br, sz, tw):
            cv2.circle(img, (int(x), int(y)), max(1, int(s / 1.6)), (float(b * w),) * 3, -1, cv2.LINE_AA)
    return img

def add_glow(img, x, y, r, col, a):
    d = ((XX - x) ** 2 + (YY - y) ** 2) / (r * r)
    img += (np.exp(-d)[..., None] * np.array(col, np.float32) * a)

def dust(img, t, seed=3, n=40, col=(0.75, 0.85, 1.0), a=0.5):
    """foreground bokeh particles (nearest parallax layer)"""
    r = np.random.default_rng(seed); p = r.uniform(0, 1, (n, 2)); s = r.uniform(3, 9, n); v = r.uniform(10, 40, n)
    lay = np.zeros_like(img)
    for (px, py), ss, vv in zip(p, s, v):
        x = (px * W + t * vv * 0.4) % W; y = (py * H - t * vv) % H
        cv2.circle(lay, (int(x), int(y)), int(ss), col, -1, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 3)
    img += lay * a

def finish(img, t, warm=True):
    # grade: teal shadows, warm highlights
    lum = img.mean(axis=2, keepdims=True)
    img = img + (1 - lum) * np.array([0.035, 0.02, -0.01], np.float32) * 0.8 + lum * np.array([-0.02, 0.01, 0.035], np.float32) * (0.9 if warm else 0.3)
    # bloom
    hi = np.clip(img - 0.62, 0, None)
    sm = cv2.resize(hi, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
    sm = cv2.GaussianBlur(sm, (0, 0), 6)
    img = img + cv2.resize(sm, (W, H), interpolation=cv2.INTER_LINEAR) * 0.9
    # chromatic aberration at the edges
    b, g, r = cv2.split(img)
    Mr = cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1.004); Mb = cv2.getRotationMatrix2D((W / 2, H / 2), 0, 0.996)
    r = cv2.warpAffine(r, Mr, (W, H), borderMode=cv2.BORDER_REFLECT); b = cv2.warpAffine(b, Mb, (W, H), borderMode=cv2.BORDER_REFLECT)
    img = cv2.merge([b, g, r]) * VIG
    # animated grain
    gr = np.random.default_rng(int(t * FPS) + 99).standard_normal((H // 2, W // 2)).astype(np.float32)
    gr = cv2.resize(gr, (W, H), interpolation=cv2.INTER_LINEAR)
    img += gr[..., None] * 0.022
    return np.clip(img, 0, 1)

# ---------- cairo UI ----------
def font(c, size, w=B):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, w); c.set_font_size(size)

def text(c, s, x, y, size, rgb=WHITE, a=1.0, w=B, align="c", stroke=0, scale=1.0):
    font(c, size * scale)
    e = c.text_extents(s); tw = e[4]
    xx = x - tw / 2 if align == "c" else (x - tw if align == "r" else x)
    c.move_to(xx, y); c.text_path(s)
    if stroke:
        c.set_source_rgba(0, 0, 0, 0.85 * a); c.set_line_width(stroke); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgba(*rgb, a); c.fill()
    return tw

def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def badge(c):
    font(c, 30); s = "SPACE FACT"; tw = c.text_extents(s)[4]
    rrect(c, 60, 70, tw + 52, 54, 27); c.set_source_rgba(0.03, 0.05, 0.12, 0.72); c.fill_preserve()
    c.set_source_rgba(*GOLD, 1); c.set_line_width(2.5); c.stroke()
    c.arc(84, 97, 7, 0, 2 * math.pi); c.fill()
    text(c, s, 100, 108, 30, GOLD, align="l")

def label(c, s, a=1.0):
    font(c, 24, N); tw = c.text_extents(s)[4]
    rrect(c, 60, 140, tw + 28, 38, 10); c.set_source_rgba(0, 0, 0, 0.45 * a); c.fill()
    text(c, s, 74, 167, 24, (0.85, 0.88, 0.95), a, N, "l")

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
            lines = wrap(c, l["tr"], 34, 760)
            h = 22 + 44 * len(lines)
            rrect(c, 90, 1450, 750, h, 16); c.set_source_rgba(0.02, 0.03, 0.08, 0.55); c.fill()
            for k, s in enumerate(lines):
                text(c, s, 465, 1450 + 46 + 44 * k, 34, (0.93, 0.93, 0.93), 0.92, N)
            return

# English keyword chunks: (line, start fraction, text, highlight)

# ---------- this video ----------
RED = (1.0, 0.33, 0.26); MINT = (0.30, 1.0, 0.75); AMBER = (1.0, 0.66, 0.25)
PERSON = load(os.path.join(REPO, "brand/people/astronaut-woman-airlock-holding-helmet.jpg"))
VISOR = load(f"{NASA}/iss059e002710_w.jpg")
WALK = load(f"{NASA}/iss038e020281_w.jpg")
ARRAY = load(f"{NASA}/iss053e079613_w.jpg")
CHAMB = load(f"{NASA}/S99-00157_w.jpg")

def fit_text(c, s, x, y, size, rgb, a, stroke, scale=1.0, maxw=780):
    font(c, size * scale); tw = c.text_extents(s)[4]
    if tw > maxw: scale *= maxw / tw
    text(c, s, x, y, size, rgb, a, stroke=stroke, scale=scale)

def hook(c, a, pop=1.0):
    g = cairo.LinearGradient(0, 0, 0, 640)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.45 * a); g.add_color_stop_rgba(0.6, 0, 0, 0, 0.35 * a); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.rectangle(0, 0, W, 640); c.set_source(g); c.fill()
    s = 0.85 + 0.15 * pop
    fit_text(c, "HELMET OFF?", 465, 330, 122, WHITE, a, 14, s, maxw=800)
    fit_text(c, "15 SECONDS", 465, 465, 122, RED, a, 14, s, maxw=800)
    text(c, "Kask çıkarsa: 15 saniye", 465, 545, 36, (0.92, 0.94, 1.0), a * 0.95, N, stroke=6)

CHUNKS = [
    (1, 0.00, "WON'T EXPLODE", True), (1, 0.50, "SKIN HOLDS YOU", False),
    (2, 0.00, "WON'T FREEZE", True), (2, 0.55, "INSTANTLY", False),
    (3, 0.00, "DON'T HOLD", False), (3, 0.25, "YOUR BREATH", True), (3, 0.55, "IT TEARS", False), (3, 0.75, "YOUR LUNGS", True),
    (4, 0.00, "1960s NASA TEST", True), (4, 0.22, "SUIT LEAKED", False), (4, 0.45, "LAST MEMORY?", True), (4, 0.70, "SPIT BOILING", True),
    (5, 0.00, "15 SECONDS", True), (5, 0.17, "AWAKE", False), (5, 0.45, "AIR WITHIN ~90 s", True), (5, 0.78, "YOU'D LIKELY LIVE", False),
    (6, 0.00, "ANY LONGER…", False),
]
def caption(c, t):
    cur = None
    for i, (li, f, s, hl) in enumerate(CHUNKS):
        l = L[li]; st = l["start"] + f * (l["end"] - l["start"])
        nxt = CHUNKS[i + 1] if i + 1 < len(CHUNKS) else None
        en = l["end"] + 0.1
        if nxt and nxt[0] == li: en = L[li]["start"] + nxt[1] * (l["end"] - l["start"])
        if st <= t < en: cur = (s, hl, t - st)
    if not cur: return
    s, hl, u = cur
    p = back(u / 0.22)
    fit_text(c, s, 465, 1395, 84, RED if hl else WHITE, clamp(u / 0.08), 12, 0.8 + 0.2 * p)

T1 = L[1]["start"] - 0.06; T2 = L[2]["start"] - 0.06; T3 = L[3]["start"] - 0.06
T4 = L[4]["start"] - 0.06; T5 = L[5]["start"] - 0.06; T6 = L[6]["start"] - 0.06
T_HK = 1.8; T_CH = T4 + 0.45 * (T5 - T4)
T_BLACK = L[5]["start"] + 0.95          # "...is how long you stay awake"
T_REBUILD = L[6]["start"] + 0.66 * (L[6]["end"] - L[6]["start"])
SCENES = [(0, T_HK, "person_a"), (T_HK, T1, "visor"), (T1, T2, "walk"), (T2, T3, "array"), (T3, T4, "lungs"),
          (T4, T_CH, "chamber"), (T_CH, T5, "bubbles"), (T5, T6, "face"), (T6, TOTAL + 0.01, "person_b")]

def sc_person_a(t, u, d, ctx):
    z = 1.12 + 0.05 * eio(u / T_HK)
    img = cam(PERSON, 540, 930, z, 0, 0, 60)
    add_glow(img, 120 * z, 1000, 160, (1.0, 0.75, 0.45), 0.10 + 0.04 * math.sin(t * 5))
    dust(img, t, a=0.3)
    return img

def sc_visor(t, u, d, ctx):
    z = 1.38 + 0.12 * eio(u / d)
    img = cam(VISOR, 1000 - 60 * eio(u / d), 700, z, -2 * eio(u / d))
    dust(img, t, seed=8, col=(1, 1, 1), a=0.2)
    ctx["ui"].append(("visor", u))
    return img

def sc_walk(t, u, d, ctx):
    z = 1.45 + 0.10 * eio(u / d)
    img = cam(WALK, 1230 + 50 * eio(u / d), 640, z, 2 * eio(u / d))
    # pressure 'push' ring that stops at the suit (skin holds)
    k = eout(u / 0.9)
    ring = np.exp(-((np.sqrt((XX - 560) ** 2 + (YY - 760) ** 2) - (120 + 260 * k)) / 26) ** 2)
    img += ring[..., None] * np.array([1.0, 0.8, 0.5], np.float32) * 0.35 * (1 - clamp((u - 1.4) / 0.6))
    ctx["ui"].append(("walk", u))
    return img

def sc_array(t, u, d, ctx):
    z = 1.40 + 0.09 * eio(u / d)
    img = cam(ARRAY, 1120, 720 - 40 * eio(u / d), z)
    img = img * 0.92 + np.array([0.06, 0.03, 0.0], np.float32) * eio(u / d)   # icy tint creeping in
    ctx["ui"].append(("array", u))
    return img

def sc_lungs(t, u, d, ctx):
    img = space_bg(t, 1.0, HAZE) * 0.8
    ctx["ui"].append(("lungs", u))
    return img

def sc_chamber(t, u, d, ctx):
    z = 0.92 + 0.40 * eio(u / d)
    img = cam(CHAMB, 990, 1000, z)
    ctx["ui"].append(("chamber", u))
    return img

BUB = np.random.default_rng(21).uniform(0, 1, (70, 4))
def sc_bubbles(t, u, d, ctx):
    k = eio(u / d)
    img = cam(CHAMB, 990, 1000, 1.32 + 0.25 * k) * (0.55 - 0.15 * k)
    add_glow(img, W / 2, 900, 380, (0.9, 0.55, 0.25), 0.25)
    lay = np.zeros((H // 2, W // 2, 3), np.float32)
    nb = int(15 + 55 * clamp(u / (0.6 * d)))
    for bx, by, br, bv in BUB[:nb]:
        x = (180 + bx * 720) / 2; y = ((1250 - ((by * 700 + u * (120 + 220 * bv)) % 800))) / 2
        r = (4 + br * 18) * (0.6 + 0.6 * k) / 2
        cv2.circle(lay, (int(x), int(y)), max(1, int(r)), (0.95, 0.9, 0.8), 1, cv2.LINE_AA)
        cv2.circle(lay, (int(x - r * 0.35), int(y - r * 0.35)), max(1, int(r * 0.25)), (1, 1, 1), -1, cv2.LINE_AA)
    lay = cv2.resize(cv2.GaussianBlur(lay, (0, 0), 0.8), (W, H))
    img += lay * 0.9
    ctx["ui"].append(("bubbles", u))
    return img

def sc_face(t, u, d, ctx):
    k = eio(u / d)
    img = cam(PERSON, 520 + 20 * k, 640 + 180 * k, 1.75 - 0.3 * k)
    # blackout: drop to near black + desaturate, then slowly back (air returns)
    tb = T_BLACK - T5
    dark = clamp((u - tb) / 0.35) * (1 - 0.75 * clamp((u - tb - 1.6) / 1.4))
    g = img.mean(axis=2, keepdims=True)
    img = (img * (1 - 0.8 * dark) + g * 0.8 * dark) * (1 - 0.82 * dark)
    dust(img, t, seed=6, a=0.25)
    ctx["ui"].append(("face", u))
    return img

def sc_person_b(t, u, d, ctx):
    z = 1.12 + 0.06 * (1 - eout(u / d))     # settles exactly on the frame-0 composition
    img = cam(PERSON, 540, 930, z, 0, 0, 60)
    add_glow(img, 120 * z, 1000, 160, (1.0, 0.75, 0.45), 0.10 + 0.04 * math.sin(t * 5))
    dust(img, t, a=0.3)
    return img

FN = {"person_a": sc_person_a, "visor": sc_visor, "walk": sc_walk, "array": sc_array, "lungs": sc_lungs,
      "chamber": sc_chamber, "bubbles": sc_bubbles, "face": sc_face, "person_b": sc_person_b}

def scene_at(t):
    for i, (a, b, n) in enumerate(SCENES):
        if a <= t < b: return i
    return len(SCENES) - 1

def lung_path(c, cx, cy, s, side):
    c.save(); c.translate(cx + side * 105 * s, cy); c.scale(side * s, s)
    c.move_to(-20, -230); c.curve_to(70, -250, 170, -60, 165, 120)
    c.curve_to(162, 230, 60, 250, -10, 200); c.curve_to(-40, 120, -30, -50, -20, -230)
    c.close_path(); c.restore()

def lungs_draw(c, u, t):
    d = T4 - T3
    grow = eout(u / (0.55 * d)); tear = clamp((u - 0.62 * d) / 0.25)
    s = 1.0 + 0.32 * grow
    cx, cy = 465, 820
    c.set_source_rgba(0.85, 0.92, 1.0, 0.9); c.set_line_width(14); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(cx, cy - 330); c.line_to(cx, cy - 190); c.stroke()
    for side in (-1, 1):
        lung_path(c, cx, cy, s, side)
        r, g, b = 0.45 + 0.55 * grow, 0.75 - 0.45 * grow, 0.95 - 0.65 * grow
        c.set_source_rgba(r, g, b, 0.42); c.fill_preserve()
        c.set_source_rgba(r, g, b, 1); c.set_line_width(6); c.stroke()
    # outward pressure arrows (air expanding)
    pa = clamp((u - 0.2) / 0.4) * (1 - tear)
    for ang in (-50, -10, 30, 150, 190, 230):
        a = math.radians(ang); r0 = 250 * s
        x0, y0 = cx + r0 * math.cos(a), cy + r0 * math.sin(a) * 1.1; x1, y1 = cx + (r0 + 70) * math.cos(a), cy + (r0 + 70) * math.sin(a) * 1.1
        c.set_source_rgba(*AMBER, 0.9 * pa); c.set_line_width(8); c.move_to(x0, y0); c.line_to(x1, y1); c.stroke()
    if tear > 0:
        c.set_source_rgba(*RED, tear); c.set_line_width(5)
        for side in (-1, 1):
            x = cx + side * 220 * s; y = cy - 40
            c.move_to(x, y)
            for j in range(5):
                c.line_to(x + side * (18 if j % 2 else -14), y + 30 * (j + 1) * eout(tear))
            c.stroke()
        text(c, "!", cx, cy + 40, 150, RED, tear, stroke=10)
    text(c, "AIR EXPANDS IN A VACUUM", 465, 400, 44, ICE, clamp(u / 0.3), stroke=8)

def timer(c, t, alpha=1.0):
    """15-second countdown ring, always visible (story clock)"""
    if t < T_HK: p = 0.0
    elif t >= T_REBUILD: p = 0.0
    else: p = clamp((t - T_HK) / (T_BLACK - T_HK))
    left = 15 * (1 - p)
    x, y, r = 830, 760, 78
    if T_HK <= t < T_REBUILD and t > T_BLACK + 1.4: alpha *= 1 - clamp((t - T_BLACK - 1.4) / 0.4)
    if alpha <= 0: return
    c.arc(x, y, r + 14, 0, 2 * math.pi); c.set_source_rgba(0.02, 0.03, 0.08, 0.55 * alpha); c.fill()
    c.set_line_width(10); c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.18 * alpha); c.stroke()
    col = RED if left < 5 else (AMBER if left < 10 else ICE)
    c.arc(x, y, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * (1 - p)); c.set_source_rgba(*col, alpha); c.stroke()
    n = int(math.ceil(left - 1e-6))
    pulse = 1.0 + 0.08 * math.exp(-((left % 1.0) - 0.0) * 0) * (1 - (left % 1.0)) if left > 0 else 1.0
    text(c, f"{n}", x, y + 26, 74, WHITE if n else RED, alpha, stroke=8, scale=pulse)
    text(c, "SECONDS", x, y + r + 50, 24, (0.85, 0.88, 0.95), alpha * 0.9, N, stroke=4)

def ui_scene(c, kind, u, t):
    if kind == "visor":
        label(c, "Spacewalk helmet selfie · NASA")
    elif kind == "walk":
        label(c, "Spacewalk, 400 km above Earth · NASA")
    elif kind == "array":
        label(c, "Space station spacewalk · NASA")
        k = eout(u / 0.6)
        # thermometer that barely drops
        x, y0, y1 = 150, 520, 1000
        c.set_source_rgba(1, 1, 1, 0.85 * k); c.set_line_width(6); rrect(c, x - 24, y0, 48, y1 - y0, 24); c.stroke()
        lvl = y0 + 60 + 60 * eio(u / 1.6)
        c.set_source_rgba(*ICE, k); rrect(c, x - 14, lvl, 28, y1 - lvl - 10, 14); c.fill()
        c.arc(x, y1 + 30, 46, 0, 2 * math.pi); c.fill()
        text(c, "SLOW", x + 40, lvl + 14, 40, ICE, k, stroke=6, align="l")
    elif kind == "lungs":
        label(c, "Illustration"); lungs_draw(c, u, t)
    elif kind == "chamber":
        label(c, "NASA vacuum Chamber A, Johnson Space Center (1998 photo)")
        k = eout(u / 0.5)
        text(c, "1960s", 465, 470, 150, AMBER, k, stroke=14)
        text(c, "SUIT TEST IN A VACUUM", 465, 540, 42, WHITE, k, stroke=7)
    elif kind == "bubbles":
        label(c, "Illustration")
    elif kind == "face":
        label(c, "AI-generated image · fictional person")
        tb = T_BLACK - T5
        kb = clamp((u - tb) / 0.25) * (1 - clamp((u - tb - 1.5) / 0.3))
        if kb > 0: text(c, "BLACKOUT", 465, 590, 120, RED, kb, stroke=12, scale=0.9 + 0.1 * back((u - tb) / 0.3))
        k2 = eout((u - tb - 1.7) / 0.6)
        if k2 > 0:
            text(c, "~90 s", 465, 800, 170, MINT, k2, stroke=14)
            text(c, "TO GET AIR BACK", 465, 870, 46, WHITE, k2, stroke=7)
            # rescue window bar
            bx, by, bw = 215, 930, 500
            c.set_source_rgba(1, 1, 1, 0.25 * k2); rrect(c, bx, by, bw, 22, 11); c.fill()
            c.set_source_rgba(*MINT, k2); rrect(c, bx, by, max(22, bw * eio((u - tb - 1.7) / 2.2)), 22, 11); c.fill()
    elif kind == "end":
        k = eout(u / 0.4)
        rrect(c, 140, 1110, 650, 170, 26); c.set_source_rgba(0.02, 0.03, 0.08, 0.6 * k); c.fill()
        text(c, "Could you stay calm 15 s?", 465, 1172, 44, WHITE, k, stroke=0)
        text(c, "YES", 350, 1250, 62, MINT, k, stroke=8); text(c, "/", 465, 1250, 62, WHITE, k, stroke=8)
        text(c, "NO", 575, 1250, 62, RED, k, stroke=8)

TR_D = 0.16
def frame(fi):
    t = fi / FPS
    ctx = {"ui": []}
    i = scene_at(t)
    a, b, n = SCENES[i]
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
    img = finish(img, t, warm=False)
    if flash > 0:
        add_glow(img, W * 0.3, H * 0.35, 900, (0.95, 0.85, 0.7), 0.5 * flash)
        img = np.clip(img, 0, 1)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    for kind, u in ctx["ui"]: ui_scene(c, kind, u, t)
    badge(c)
    if n == "person_b":
        ui_scene(c, "end", t - a, t)
    if t < L[0]["end"] + 0.1:
        hook(c, 1.0, 1.0)
    elif n == "person_b" and t >= T_REBUILD:
        k = (t - T_REBUILD) / 0.4
        hook(c, clamp(k * 1.3), back(k))
    else:
        caption(c, t)
    if n != "lungs": timer(c, t)
    subtitle_tr(c, t)
    surf.flush()
    ov = np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4).astype(np.float32) / 255.0
    al = ov[..., 3:4]
    out = img * (1 - al) + ov[..., :3]
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        os.makedirs("stills", exist_ok=True)
        for s in sys.argv[2:]:
            fi = min(NF - 1, int(float(s) * FPS))
            cv2.imwrite(f"stills/s_{float(s):05.2f}.jpg", frame(fi), [cv2.IMWRITE_JPEG_QUALITY, 88])
        sys.exit()
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "medium", "-b:v", "9M", "-maxrate", "12M", "-bufsize", "18M",
                          "-pix_fmt", "yuv420p", "-g", "60", "-movflags", "+faststart", "video_only.mp4"], stdin=subprocess.PIPE)
    with Pool(2) as pool:
        for k, fr in enumerate(pool.imap(frame, range(NF), chunksize=4)):
            p.stdin.write(fr.tobytes())
            if k % 120 == 0: print(k, "/", NF, flush=True)
    p.stdin.close(); p.wait(); print("done", NF)
