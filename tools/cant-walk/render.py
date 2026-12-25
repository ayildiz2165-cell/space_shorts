"""Short: "Why astronauts can't walk after landing" (6 months in space -> can't stand up).
AI person (Gamma, fictional) + NASA photos + procedural bone / blood / inner-ear diagrams, a 'BODY STATUS'
HUD as story device, warm steppe grade, 2.5D camera, whip/zoom transitions, bloom, CA, vignette, grain.
Helpers adapted from tools/helmet-off.  usage: python3 render.py [stills t1 t2 ...]"""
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


# ---------- this video ----------
RED = (1.0, 0.30, 0.28); MINT = (0.30, 1.0, 0.75); AMBER = (1.0, 0.66, 0.25); BONE = (0.98, 0.93, 0.82)
PERSON = load(os.path.join(REPO, "brand/people/astronaut-man-landing-chair-steppe-blanket.jpg"))  # 1536x2752
TREAD = load(f"{NASA}/iss040e074772_o.jpg")      # 2832x4256 portrait
HELI = load(f"{NASA}/NHQ201810040060_l.jpg")     # 1920x1347
HAZE3 = haze_tex(17, (0.20, 0.35, 0.55))         # warm amber haze (BGR)

def fit_text(c, s, x, y, size, rgb, a, stroke, scale=1.0, maxw=800):
    font(c, size * scale); tw = c.text_extents(s)[4]
    if tw > maxw: scale *= maxw / tw
    text(c, s, x, y, size, rgb, a, stroke=stroke, scale=scale)

def hook(c, a, pop=1.0):
    g = cairo.LinearGradient(0, 0, 0, 700)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.55 * a); g.add_color_stop_rgba(0.6, 0, 0, 0, 0.40 * a); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.rectangle(0, 0, W, 700); c.set_source(g); c.fill()
    s = 0.85 + 0.15 * pop
    fit_text(c, "6 MONTHS", 465, 350, 170, GOLD, a, 16, s, maxw=820)
    fit_text(c, "CAN'T STAND", 465, 490, 118, WHITE, a, 14, s, maxw=820)
    text(c, "Uzayda 6 ay: ayakta duramazsın", 465, 565, 36, (0.95, 0.94, 0.9), a * 0.95, N, stroke=6)

CHUNKS = [
    (1, 0.00, "YOUR BONES", False), (1, 0.30, "-1.5%", True), (1, 0.62, "EVERY MONTH", False),
    (2, 0.00, "6 MONTHS UP THERE", False), (2, 0.45, "= 20 YEARS", True), (2, 0.75, "ON EARTH", False),
    (3, 0.00, "BLOOD", False), (3, 0.17, "-15%", True), (3, 0.42, "STAND UP", False), (3, 0.58, "IT SINKS", False), (3, 0.80, "COULD FAINT", True),
    (4, 0.00, "THE REAL REASON", True),
    (5, 0.00, "INNER EAR", True), (5, 0.25, "NO GRAVITY", False), (5, 0.50, "BRAIN FORGOT", False), (5, 0.78, "WHICH WAY IS DOWN", True),
    (6, 0.00, "CARRIED", True), (6, 0.45, "TO A CHAIR", False),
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
    fit_text(c, s, 465, 1395, 84, GOLD if hl else WHITE, clamp(u / 0.08), 12, 0.8 + 0.2 * p)

def Ls(i, f=0.0): return L[i]["start"] + f * (L[i]["end"] - L[i]["start"]) - 0.06
T1, T2, T3, T4, T5, T6 = (Ls(i) for i in range(1, 7))
T_BONE = Ls(1, 0.28); T_FAINT = Ls(3, 0.78); T_CHAIR = Ls(6, 0.55)
T_REBUILD = TOTAL - 0.75
SCENES = [(0, T1, "person_a"), (T1, T_BONE, "tread"), (T_BONE, T2, "bone"), (T2, T3, "years"), (T3, T_FAINT, "blood"),
          (T_FAINT, T4, "faint"), (T4, T5, "ear"), (T5, T6, "inner"), (T6, T_CHAIR, "heli"), (T_CHAIR, TOTAL + 0.01, "person_b")]

def person_shot(t, z, cx=768, cy=1376, ang=0.0):
    img = cam(PERSON, cx, cy, z, ang)
    add_glow(img, 900, 120, 420, (0.55, 0.80, 1.0), 0.10 + 0.03 * math.sin(t * 2))   # low sun haze
    dust(img, t, seed=4, n=36, col=(0.6, 0.85, 1.0), a=0.35)                         # golden dust motes
    return img

def sc_person_a(t, u, d, ctx):
    return person_shot(t, 0.735 + 0.03 * eio(u / d))

def sc_tread(t, u, d, ctx):
    k = eio(u / d)
    img = cam(TREAD, 1400, 1700 + 120 * k, 0.56 + 0.04 * k)
    ctx["ui"].append(("tread", u)); return img

def sc_bone(t, u, d, ctx):
    img = space_bg(t, 0.7, HAZE3) * 0.7
    add_glow(img, 465, 820, 420, (0.5, 0.7, 1.0), 0.18)
    ctx["ui"].append(("bone", u)); return img

def sc_years(t, u, d, ctx):
    k = eio(u / d)
    img = cam(TREAD, 1300, 1500, 0.75 + 0.08 * k) * 0.35
    img = cv2.GaussianBlur(img, (0, 0), 6)
    add_glow(img, 465, 760, 500, (0.35, 0.65, 1.0), 0.20)
    ctx["ui"].append(("years", u)); return img

def sc_blood(t, u, d, ctx):
    img = space_bg(t, 0.5, HAZE) * 0.6
    add_glow(img, 465, 900, 520, (0.25, 0.25, 0.9), 0.16)
    ctx["ui"].append(("blood", u)); return img

def sc_faint(t, u, d, ctx):
    k = eio(u / d)
    img = space_bg(t, 0.5, HAZE) * 0.6
    add_glow(img, 465, 900, 520, (0.25, 0.25, 0.9), 0.16)
    img = cam(img, W / 2, H / 2, 1.0 + 0.06 * k, 4 * math.sin(u * 5) * k)
    ctx["ui"].append(("faint", u)); return img

def sc_ear(t, u, d, ctx):
    k = eio(u / d)
    return person_shot(t, 1.05 + 0.75 * k, 768 + 250 * k, 1330 - 10 * k)   # push toward his ear

def sc_inner(t, u, d, ctx):
    img = space_bg(t, 0.8, HAZE2) * 0.7
    img = cam(img, W / 2, H / 2, 1.05, 6 * math.sin(u * 2.2))
    add_glow(img, 465, 820, 430, (0.75, 1.0, 0.45), 0.16)
    ctx["ui"].append(("inner", u)); return img

def sc_heli(t, u, d, ctx):
    k = eio(u / d)
    img = cam(HELI, 720 + 60 * k, 640, 1.48 + 0.08 * k)
    ctx["ui"].append(("heli", u)); return img

def sc_person_b(t, u, d, ctx):
    return person_shot(t, 0.735 + 0.05 * (1 - eout(u / d)))   # settles exactly on frame-0 composition

FN = {"person_a": sc_person_a, "tread": sc_tread, "bone": sc_bone, "years": sc_years, "blood": sc_blood, "faint": sc_faint,
      "ear": sc_ear, "inner": sc_inner, "heli": sc_heli, "person_b": sc_person_b}

def scene_at(t):
    for i, (a, b, n) in enumerate(SCENES):
        if a <= t < b: return i
    return len(SCENES) - 1

HOLES = np.random.default_rng(3).uniform(0, 1, (90, 3))
def bone_draw(c, u, d):
    cx, cy, R, r = 465, 820, 300, 120
    k = eout(u / 0.4); por = eio(u / d)
    c.save(); c.translate(cx, cy); c.scale(0.9 + 0.1 * k, 0.9 + 0.1 * k)
    c.arc(0, 0, R, 0, 2 * math.pi); c.set_source_rgba(*BONE, 0.92 * k); c.fill()
    c.arc(0, 0, R - 70, 0, 2 * math.pi); c.set_source_rgba(0.86, 0.74, 0.58, k); c.fill()   # spongy inner bone
    c.arc(0, 0, r, 0, 2 * math.pi); c.set_source_rgba(0.45, 0.12, 0.10, k); c.fill()        # marrow
    nh = int(10 + 80 * por)
    for hx, hy, hs in HOLES[:nh]:
        a = hx * 2 * math.pi; rr = r + 20 + hy * (R - r - 55)
        c.arc(rr * math.cos(a), rr * math.sin(a), 4 + hs * 14 * (0.4 + por), 0, 2 * math.pi)
        c.set_source_rgba(0.05, 0.04, 0.06, 0.85 * k); c.fill()
    c.restore()
    text(c, "BONE CROSS-SECTION", 465, 440, 40, BONE, k, stroke=7)
    pct = 1.5 * eio((u - 0.2) / (d - 0.4))
    text(c, f"-{pct:.1f}%", 465, 1235, 120, RED, k, stroke=12)
    text(c, "PER MONTH", 465, 1290, 38, WHITE, k * 0.9, N, stroke=5)

def years_draw(c, u, d):
    k = eout(u / 0.35)
    text(c, "6 MONTHS IN SPACE", 465, 520, 58, WHITE, k, stroke=9)
    text(c, "=", 465, 620, 90, GOLD, k, stroke=9)
    y = int(round(20 * eio((u - 0.3) / (d * 0.6))))
    text(c, f"{y} YEARS", 465, 820, 190, GOLD, k, stroke=16, scale=0.95 + 0.05 * (y == 20))
    text(c, "of bone loss on Earth (age 50+)", 465, 900, 38, (0.95, 0.93, 0.88), k, N, stroke=5)
    # 20 little calendar tiles filling up
    for j in range(20):
        on = j < y
        x = 175 + (j % 10) * 60; yy = 960 + (j // 10) * 66
        rrect(c, x, yy, 46, 50, 8)
        c.set_source_rgba(*(GOLD if on else (1, 1, 1)), (0.95 if on else 0.18) * k); c.fill()

def body_path(c, cx, top, s):
    c.new_path()
    c.arc(cx, top + 70 * s, 62 * s, 0, 2 * math.pi)                       # head
    rrect(c, cx - 120 * s, top + 150 * s, 240 * s, 330 * s, 60 * s)      # torso
    rrect(c, cx - 112 * s, top + 450 * s, 100 * s, 420 * s, 45 * s)      # legs
    rrect(c, cx + 12 * s, top + 450 * s, 100 * s, 420 * s, 45 * s)
    rrect(c, cx - 190 * s, top + 165 * s, 62 * s, 300 * s, 30 * s)       # arms
    rrect(c, cx + 128 * s, top + 165 * s, 62 * s, 300 * s, 30 * s)

def blood_draw(c, u, d, faint=0.0):
    cx, top, s = 465, 380, 1.0
    full = Ls(3, 0.42) - T3                       # until "Stand up"
    drop = eio(u / (0.8 * full))                  # 100% -> 85%
    sink = eio((u - full) / 0.9)                  # pooling in the legs
    body_path(c, cx, top, s)
    c.set_source_rgba(1, 1, 1, 0.10); c.fill_preserve()
    c.set_source_rgba(1, 1, 1, 0.85); c.set_line_width(5); c.stroke()
    body_path(c, cx, top, s); c.save(); c.clip()
    yb = top + 870 * s
    g = cairo.LinearGradient(0, top, 0, yb)
    hi = 0.85 - 0.10 * drop
    g.add_color_stop_rgba(0, 0.9, 0.12, 0.14, (0.75 - 0.6 * sink) * (1 - faint))
    g.add_color_stop_rgba(0.5, 0.9, 0.12, 0.14, 0.75 - 0.35 * sink)
    g.add_color_stop_rgba(1, 0.75, 0.05, 0.10, 0.85)
    lvl = top + (870 * s) * (1 - (1 - 0.15 * drop))      # level line drops 15 %
    c.rectangle(0, lvl, W, yb - lvl); c.set_source(g); c.fill()
    c.restore()
    if drop > 0.05 and sink < 0.5:
        c.set_source_rgba(1, 1, 1, 0.7); c.set_dash([14, 10]); c.set_line_width(3)
        c.move_to(cx - 230, top); c.line_to(cx + 230, top); c.stroke(); c.set_dash([])
        text(c, "-15%", 790, lvl + 40, 92, RED, clamp(drop * 2), stroke=10)
    if sink > 0:
        for j, xx in enumerate((cx - 62, cx + 62)):          # arrows down the legs
            yy = top + 560 + 160 * ((u * 1.4 + j * 0.3) % 1.0)
            c.move_to(xx - 22, yy); c.line_to(xx, yy + 30); c.line_to(xx + 22, yy)
            c.set_source_rgba(1, 1, 1, 0.9 * sink); c.set_line_width(7); c.stroke()
    if faint > 0:
        text(c, "FAINT", 465, 760, 150, RED, faint, stroke=14, scale=0.9 + 0.1 * back(faint))

def inner_draw(c, u, d):
    k = eout(u / 0.4); cx, cy = 430, 830
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for (rx, ry, ang, ox, oy) in [(150, 210, -15, -40, -140), (210, 120, 20, 90, -40), (140, 170, 70, -20, 40)]:
        c.save(); c.translate(cx + ox, cy + oy); c.rotate(math.radians(ang)); c.scale(rx, ry)
        c.arc(0, 0, 1, 0.2, 2 * math.pi * (0.1 + 0.85 * k)); c.restore()
        c.set_source_rgba(*MINT, 0.25 * k); c.set_line_width(34); c.stroke_preserve()
        c.set_source_rgba(0.85, 1.0, 0.9, 0.95 * k); c.set_line_width(9); c.stroke()
    # cochlea spiral
    c.new_path()
    for j in range(120):
        a = j / 120 * 2.6 * 2 * math.pi * k; rr = 85 * (1 - j / 140)
        x = cx + 160 + rr * math.cos(a); y = cy + 210 + rr * math.sin(a)
        (c.line_to if j else c.move_to)(x, y)
    c.set_source_rgba(1.0, 0.85, 0.5, 0.9 * k); c.set_line_width(10); c.stroke()
    # floating crystals (otoliths) that don't settle
    r = np.random.default_rng(9)
    for j in range(18):
        px, py, ph = r.uniform(-120, 120), r.uniform(-70, 70), r.uniform(0, 6)
        x = cx - 40 + px + 18 * math.sin(u * 2 + ph); y = cy + 120 + py + 18 * math.cos(u * 1.7 + ph)
        c.arc(x, y, 7, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.9 * k); c.fill()
    text(c, "INNER EAR · illustration", 465, 440, 38, MINT, k, stroke=6)
    # spinning 'down' arrow: the brain has lost its sense of down
    ax, ay = 780, 1150; ang = u * 4.5 + math.sin(u * 7)
    c.save(); c.translate(ax, ay); c.rotate(ang)
    c.move_to(0, -60); c.line_to(0, 50); c.move_to(-30, 20); c.line_to(0, 55); c.line_to(30, 20)
    c.set_source_rgba(*GOLD, k); c.set_line_width(12); c.stroke(); c.restore()
    text(c, "DOWN", ax, ay + 110, 36, GOLD, k, stroke=5)

def hud(c, t):
    """BODY STATUS panel (story device): bars drain as each system fails."""
    if t < T1 - 0.05 or t >= T_CHAIR: return
    a = clamp((t - T1) / 0.3) * (1 - clamp((t - (T_CHAIR - 0.3)) / 0.3))
    x, y, w = 60, 196, 330
    rrect(c, x, y, w, 196, 18); c.set_source_rgba(0.02, 0.03, 0.06, 0.55 * a); c.fill()
    text(c, "BODY STATUS", x + 22, y + 38, 24, (0.85, 0.88, 0.95), a, B, "l")
    vals = [("BONE", 1 - 0.30 * eio((t - T_BONE) / (T3 - T_BONE))),
            ("BLOOD", 1 - 0.15 * eio((t - Ls(3, 0.15)) / 1.0) - 0.25 * eio((t - Ls(3, 0.5)) / 1.2)),
            ("BALANCE", 1 - 0.85 * eio((t - T5) / 2.0))]
    for j, (nm, v) in enumerate(vals):
        yy = y + 72 + j * 42
        text(c, nm, x + 22, yy + 12, 22, WHITE, a * 0.9, N, "l")
        bx = x + 150; bw = 150
        rrect(c, bx, yy - 6, bw, 18, 9); c.set_source_rgba(1, 1, 1, 0.15 * a); c.fill()
        col = MINT if v > 0.75 else (AMBER if v > 0.45 else RED)
        fl = 1.0 if not (nm == "BALANCE" and v < 0.45) else (0.55 + 0.45 * math.sin(t * 18))
        rrect(c, bx, yy - 6, max(18, bw * v), 18, 9); c.set_source_rgba(*col, a * fl); c.fill()

def ui_scene(c, kind, u, t):
    if kind == "tread":
        label(c, "Daily treadmill workout on the ISS · NASA", 1.0); 
    elif kind == "bone":
        label(c, "Illustration"); bone_draw(c, u, T2 - T_BONE)
    elif kind == "years":
        label(c, "Source: Canadian Space Agency (TBone study)"); years_draw(c, u, T3 - T2)
    elif kind == "blood":
        label(c, "Illustration"); blood_draw(c, u, T_FAINT - T3)
    elif kind == "faint":
        label(c, "Illustration"); blood_draw(c, u + (T_FAINT - T3), T4 - T3, faint=eout(u / 0.3))
    elif kind == "inner":
        label(c, "Illustration"); inner_draw(c, u, T6 - T5)
    elif kind == "heli":
        label(c, "Helped to a helicopter after a Soyuz landing, 2018 · NASA")
    elif kind == "end":
        k = eout(u / 0.4)
        rrect(c, 140, 600, 650, 170, 26); c.set_source_rgba(0.02, 0.03, 0.06, 0.6 * k); c.fill()
        text(c, "Would you do 6 months?", 465, 662, 44, WHITE, k, stroke=0)
        text(c, "YES", 350, 740, 62, MINT, k, stroke=8); text(c, "/", 465, 740, 62, WHITE, k, stroke=8)
        text(c, "NO", 575, 740, 62, RED, k, stroke=8)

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
    img = finish(img, t, warm=True)
    if flash > 0:
        add_glow(img, W * 0.7, H * 0.2, 900, (0.6, 0.85, 1.0), 0.5 * flash)
        img = np.clip(img, 0, 1)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    for kind, u in ctx["ui"]: ui_scene(c, kind, u, t)
    badge(c)
    if n in ("person_a", "ear", "person_b"):
        lab = "AI-generated image · fictional person"
        if n != "person_a" or t > 1.5: label(c, lab)
    if n == "person_b":
        ui_scene(c, "end", t - a, t)
    if t < L[0]["end"] + 0.1:
        hook(c, 1.0, 1.0)
    elif n == "person_b" and t >= T_REBUILD:
        k = (t - T_REBUILD) / 0.4
        hook(c, clamp(k * 1.3), back(k))
    else:
        caption(c, t)
    hud(c, t)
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
