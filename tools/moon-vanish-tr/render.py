"""Cosmos TV long video (Turkish): "Ay Bir Gece Kaybolsaydı Ne Olurdu?" (2560x1440, 30 fps) — 2027-01-02.
Built on tools/black-hole-tr/render.py (lean uint8 pipeline) + tools/anim/cine.py Globe (rotating Moon/Earth/Mars with terminator).
usage: python3 render.py stills t1 t2 ...    -> stills/s_<t>.jpg
       python3 render.py part K N OUT.mp4     -> contiguous chunk K of N, video only"""
import json, math, sys, os, subprocess
import numpy as np, cv2, cairocffi as cairo

W, H, FPS = 2560, 1440, 30
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
NASA = "/tmp/claude-0/work/nasa"
TM = json.load(open(os.path.join(HERE, "timing.json")))
L = TM["lines"]; TOTAL = TM["total"]; CHS = TM["chapters"]
sys.path.insert(0, HERE)
from script import CHAPTERS, NCH
sys.path.insert(0, os.path.join(REPO, "tools", "anim"))
from cine import Globe
NF = int(round(TOTAL * FPS))
F = "Montserrat"; B, N = cairo.FONT_WEIGHT_BOLD, cairo.FONT_WEIGHT_NORMAL
GOLD = (1.0, 0.78, 0.22); RED = (1.0, 0.33, 0.28); ICE = (0.55, 0.85, 1.0); WHITE = (1, 1, 1)
VIO = (0.78, 0.6, 1.0); MINT = (0.35, 1.0, 0.78); GREY = (0.75, 0.78, 0.88)
CARD = 3.1; LB = 184

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eio(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3

# ---------------- timeline ----------------
SEG = []
ch_start = {c["ch"]: c["start"] for c in CHS}
for i, ln in enumerate(L):
    if i == 0 or ln["scene"] != L[i - 1]["scene"]:
        st = ln["start"] - 0.3 if i else 0.0
        if ln["ch"] in ch_start and abs(ch_start[ln["ch"]] + 3.0 - ln["start"]) < 0.3:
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
        hz = np.stack([acc * 60, acc * 36, acc * 18], -1).astype(np.uint8)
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
LUT = np.stack([np.clip(sc * 255 + 16 * (1 - x) ** 2 + 4 * x ** 2, 0, 255),            # B: teal shadows
                np.clip(sc * 255 + 4 * (1 - x) ** 2, 0, 255),
                np.clip(sc * 255 + 8 * x ** 2 - 6 * (1 - x) ** 2, 0, 255)], -1).astype(np.uint8).reshape(256, 1, 3)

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
    frame[ya:yb, xa:xb] = cv2.add(frame[ya:yb, xa:xb], np.clip(gg, 0, 255).astype(np.uint8))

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

ORANGE = (1.0, 0.62, 0.25)
MOON = (0.82, 0.88, 1.0)
def stamp(c, x, y, s=1.0, a=1.0, word="YANLIŞ"):
    """solid red YANLIŞ card (CHANNEL.md design), tilted ~-6 deg"""
    if a <= 0.01: return
    c.save(); c.translate(x, y); c.rotate(math.radians(-6)); c.scale(s, s)
    w, h = 760, 200
    c.set_source_rgba(0, 0, 0, 0.45 * a); rrect(c, -w / 2 + 12, -h / 2 + 16, w, h, 26); c.fill()
    g = cairo.LinearGradient(0, -h / 2, 0, h / 2); g.add_color_stop_rgba(0, 0.95, 0.16, 0.14, a); g.add_color_stop_rgba(1, 0.68, 0.04, 0.05, a)
    rrect(c, -w / 2, -h / 2, w, h, 26); c.set_source(g); c.fill_preserve()
    c.set_source_rgba(1, 1, 1, a); c.set_line_width(10); c.stroke()
    cx = -w / 2 + 110; c.set_source_rgba(1, 1, 1, a); c.arc(cx, 0, 62, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(0.85, 0.08, 0.08, a); c.set_line_width(16); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(cx - 28, -28); c.line_to(cx + 28, 28); c.move_to(cx + 28, -28); c.line_to(cx - 28, 28); c.stroke()
    c.set_line_cap(cairo.LINE_CAP_BUTT)
    text(c, word, 70, 52, 140, WHITE, a, shadow=False)
    c.restore()

def panel(fr, name, x, y, hgt, a=1.0, zoom=1.0):
    """portrait AI image in a framed panel (no upscaling)"""
    src = img(name, 1536)
    s = hgt / src.shape[0] * zoom
    im = cv2.resize(src, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    pw = int(hgt * 0.55); ph = hgt
    cy0 = (im.shape[0] - ph) // 2; cx0 = (im.shape[1] - pw) // 2
    crop = im[cy0:cy0 + ph, cx0:cx0 + pw]
    x, y = int(x), int(y)
    roi = fr[y:y + ph, x:x + pw]
    fr[y:y + ph, x:x + pw] = cv2.addWeighted(crop, a, roi, 1 - a, 0)
    return pw, ph

def tick_clock(c, x, y, r, ang, col, a, label):
    circle(c, x, y, r, col, a, 6)
    for k in range(12):
        q = k * math.pi / 6
        line(c, x + 0.82 * r * math.cos(q), y + 0.82 * r * math.sin(q), x + 0.95 * r * math.cos(q), y + 0.95 * r * math.sin(q), 1, col, a, 4)
    line(c, x, y, x + 0.75 * r * math.cos(ang - math.pi / 2), y + 0.75 * r * math.sin(ang - math.pi / 2), 1, WHITE, a, 7)
    circle(c, x, y, 10, WHITE, a, fill=True)
    text(c, label, x, y + r + 70, 40, col, a)

# ---------------- scenes ----------------

# ======================= Moon video scenes =======================
def lk(seg, t): return cur(seg, t)
def la(seg, t, k, d=0.8): return eio(lt(seg, t, k) / d)

def disc(name, size):
    """circular NASA full-disc photo (black surround) resized to `size` px wide, cached"""
    key = ("disc", name, size)
    if key not in _C:
        im = cv2.imread(f"{NASA}/{name}"); h, w = im.shape[:2]
        g = cv2.cvtColor(cv2.resize(im, (400, int(400 * h / w))), cv2.COLOR_BGR2GRAY)
        ys, xs = np.where(g > 18); sx = w / 400
        x0, x1, y0, y1 = int(xs.min() * sx), int(xs.max() * sx), int(ys.min() * sx), int(ys.max() * sx)
        cr = im[y0:y1, x0:x1]; s = size / cr.shape[1]
        _C[key] = cv2.resize(cr, (size, int(cr.shape[0] * s)), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    return _C[key]

def put_disc(fr, name, cx, cy, size, a=1.0, ang=0.0):
    if a <= 0.01 or size < 4: return fr
    d = disc(name, int(size))
    if ang:
        M = cv2.getRotationMatrix2D((d.shape[1] / 2, d.shape[0] / 2), ang, 1.0); d = cv2.warpAffine(d, M, (d.shape[1], d.shape[0]))
    h, w = d.shape[:2]; x0, y0 = int(cx - w / 2), int(cy - h / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xa >= xb or ya >= yb: return fr
    src = d[ya - y0:yb - y0, xa - x0:xb - x0]
    if a < 1: src = cv2.convertScaleAbs(src, alpha=a)
    roi = fr[ya:yb, xa:xb]
    m = (cv2.cvtColor(src, cv2.COLOR_BGR2GRAY) > 10 * a).astype(np.uint8) * 255
    m = cv2.GaussianBlur(m, (5, 5), 0); m3 = cv2.merge([m, m, m])
    fr[ya:yb, xa:xb] = cv2.add(cv2.multiply(roi, 255 - m3, scale=1 / 255), cv2.multiply(src, m3, scale=1 / 255))
    return fr

MOONP = "GSFC_20171208_Archive_e000868.jpg"; EARTHP = "GSFC_20171208_Archive_e001386.jpg"
def recap(c, n, s, a):
    if a <= 0.01: return
    c.set_source_rgba(0, 0, 0, 0.62 * a); c.rectangle(0, 0, W, H); c.fill()
    glass(c, W / 2 - 800, 470, 1600, 330, a, GOLD)
    text(c, f"DEĞİŞİKLİK {n} / 5", W / 2, 580, 50, GOLD, a)
    text(c, s, W / 2, 710, 96, WHITE, a)

def beach(width):
    return img("man-moonless-beach-milky-way.jpg", width)

def bg_beach(t, u, dim=1.0):
    """AI photo (1080 px source): soft enlarged backdrop + sharp framed panel — no upscaling beyond ~1.7x in the panel"""
    if "beachbg" not in _C:
        b = cv2.resize(beach(1080), (W, int(W * 607 / 1080)), interpolation=cv2.INTER_CUBIC)
        _C["beachbg"] = cv2.GaussianBlur(b, (0, 0), 9)
    bg = cam(_C["beachbg"], 0.5, 0.5, 1.02 + 0.03 * eio(t / max(u, 1)))
    return cv2.convertScaleAbs(bg, alpha=0.55 * dim)

def sc_open(seg, t, u):
    fr = space(seg["a"] + t, 0.5, 0.7)
    tv = lt(seg, t, 1) - 1.55                       # vanishes on "Sadece yok oluyor."
    a = 1.0 if tv < 0 else max(0.0, 1 - tv / 0.5)
    size = 820 + 60 * eio(t / max(u, 1))
    if a > 0:
        glowdot(fr, 1560, 700, size * 0.55, (0.55, 0.62, 0.8), 0.35 * a)
        fr = put_disc(fr, MOONP, 1560, 700, size, a, ang=3 * t)
    if 0 <= tv < 0.5: fr = cv2.add(fr, np.full_like(fr, int(40 * math.sin(math.pi * tv / 0.5))))
    def d(c):
        letterbox(c, 1)
        p = eio((t - 0.3) / 0.9)
        text(c, "AY BİR GECE KAYBOLSAYDI?", 180, LB + 150, 104, WHITE, p, align="l", stroke=10)
        q = eio(lt(seg, t, 0) / 0.6)
        tag(c, "BU GECE · 21:00", 180, LB + 210, GOLD, q, 40)
        if tv > 0.3:
            r = eio((tv - 0.3) / 0.8)
            circle(c, 1560, 700, size / 2, MOON, 0.55 * r, 4, dash=[18, 16])
            text(c, "YOK.", 1560, 730, 110, WHITE, r, stroke=8)
        credit(c, "Moon: NASA/GSFC/Arizona State Univ. (LRO)")
    return fr, d

def sc_hook(seg, t, u):
    fr = bg_beach(t, u)
    pw, ph = 1620, 911
    src = cv2.resize(beach(1080), (pw, ph), interpolation=cv2.INTER_CUBIC)
    src = cam(src, 0.5, 0.5, 1.0 + 0.05 * eio(t / max(u, 1))) [(H - ph) // 2:(H - ph) // 2 + ph, (W - pw) // 2:(W - pw) // 2 + pw]
    x0, y0 = 110, 250
    fr[y0:y0 + ph, x0:x0 + pw] = src
    def d(c):
        rrect(c, x0, y0, pw, ph, 4); c.set_source_rgba(*MOON, 0.7); c.set_line_width(4); c.stroke()
        text(c, "Temsili görüntü · yapay zekâ", x0 + 20, y0 + ph - 24, 26, GREY, 0.85, N, "l")
        credit(c, "AI-generated image (fictional person)")
        q = la(seg, t, 0)
        text(c, "DENİZLER TAŞAR MI?", x0 + pw / 2, y0 - 50, 56, WHITE, q * (1 - la(seg, t, 1)), stroke=6)
        p = la(seg, t, 1)
        if p > 0:
            text(c, "5 DEĞİŞİKLİK", 2135, 330, 64, GOLD, p)
            for k in range(5):
                a = eio((lt(seg, t, 1) - 0.25 * k) / 0.5)
                y = 400 + k * 150; col = RED if k == 4 else MOON
                glass(c, 1830, y, 610, 120, a, col)
                text(c, f"{k + 1}", 1900, y + 82, 64, col, a)
                lbl = "EN SİNSİSİ" if k == 4 else "?"
                if k == 4: a *= la(seg, t, 3)
                text(c, lbl, 2170, y + 80, 52 if k == 4 else 60, WHITE, a)
    return fr, d

def sc_card(seg, t, u):
    fr = space(seg["a"] + t, 0.6, 0.8)
    fr = cv2.convertScaleAbs(fr, alpha=0.8)
    trn, en = CHAPTERS[seg["ch"]]
    def d(c):
        a = eio(t / 0.45) * (1 - eio((t - CARD + 0.45) / 0.45))
        circle(c, W / 2, 560, 150, MOON, 0.45 * a, 3, dash=[14, 14], p=eio(t / 1.5))
        text(c, f"{seg['ch']}", W / 2, 605, 130, GOLD, a)
        text(c, f"BÖLÜM {seg['ch']} / {NCH}", W / 2, 800, 40, MOON, a, N)
        s = 1 + 0.04 * eio(t / CARD)
        text(c, trn, W / 2, 940, int(116 * s), WHITE, a, stroke=8)
        c.set_source_rgba(*GOLD, a); c.rectangle(W / 2 - 240 * eio(t / 1.2), 990, 480 * eio(t / 1.2), 5); c.fill()
        text(c, en, W / 2, 1065, 44, (0.85, 0.9, 1), a, N)
    return fr, d

def sc_delay(seg, t, u):
    fr = space(seg["a"] + t, 0.3, 0.6)
    ex, mx, y = 430, 2160, 760
    fr = put_disc(fr, EARTHP, ex, y, 430, 1.0, ang=-4 * t)
    gone = lt(seg, t, 5)                                 # "Balkonda ..." -> disc goes dark
    ma = 1.0 if gone < 0.9 else max(0.0, 1 - (gone - 0.9) / 0.4)
    fr = put_disc(fr, MOONP, mx, y, 118, ma)
    def d(c):
        line(c, ex + 230, y, mx - 70, y, la(seg, t, 2, 1.2), MOON, 0.5, 3, dash=[10, 12])
        p = la(seg, t, 2)
        if p > 0:
            text(c, f"{fmt(count(p, 384400)).replace(',', '.')} KM", (ex + mx) / 2, y - 60, 76, WHITE, p, stroke=6)
        # light pulses from the Moon toward Earth, 1.3 s per trip (only while light is still "in flight")
        if lt(seg, t, 2) > 0:
            lim = 1.3 if gone > 0 else 9e9
            for k in range(3):
                ph = (t * 1.0 / 1.3 + k / 3.0) % 1.0
                if gone > 0 and (gone - ph * 1.3) > lim: continue
                x = mx - 70 - ph * (mx - ex - 300)
                c.set_source_rgba(1, 0.97, 0.85, 0.9 * (1 - ph * 0.3)); c.arc(x, y, 11, 0, 2 * math.pi); c.fill()
        q = la(seg, t, 3)
        if q > 0:
            tt = min(1.3, max(0.0, lt(seg, t, 3)) % 2.6)
            glass(c, 1020, 900, 760, 230, q, GOLD)
            text(c, f"{tt:0.1f} SANİYE".replace(".", ","), 1400, 1020, 96, GOLD, q)
            text(c, "ışığın Ay'dan Dünya'ya yolculuğu", 1400, 1082, 32, WHITE, q, N)
        r = la(seg, t, 4)
        if r > 0: tag(c, "GÖRDÜĞÜN AY: 1,3 SANİYE ÖNCEKİ AY", 1020, 300, MOON, r, 40)
        if gone > 0.9:
            g = eio((gone - 0.9) / 0.6); circle(c, mx, y, 60, MOON, 0.6 * g, 3, dash=[10, 10])
        s_ = la(seg, t, 6)
        if s_ > 0: tag(c, "ÇEKİM DEĞİŞİMİ DE IŞIK HIZINDA GELİR", 1020, 420, GOLD, s_, 40)
        text(c, "DÜNYA", ex, y + 290, 40, ICE, 1); text(c, "AY", mx, y + 120, 40, MOON, ma)
        credit(c, "Earth: NASA (Blue Marble) · Moon: NASA/GSFC/ASU · Diagram not to scale")
    return fr, d

def sc_bary(seg, t, u):
    fr = space(seg["a"] + t, 0.3, 0.6)
    k = lk(seg, t); myth = k <= 1
    cx, cy, size = 1000, 760, 980
    if myth:
        fr = cv2.convertScaleAbs(put_disc(fr, EARTHP, cx, cy, size, 1.0, ang=-2 * t), alpha=0.45)
    else:
        fr = put_disc(fr, EARTHP, cx, cy, size, 1.0, ang=-2 * t)
    def d(c):
        if myth:
            tag(c, "DOĞRU BİLİNEN YANLIŞ", W / 2 - 300, 200, RED, 1, 40)
            p = eio(t / 0.6)
            text(c, "AY GİDERSE DÜNYA", W / 2, 470, 120, WHITE, p, stroke=12)
            text(c, "YÖRÜNGEDEN ÇIKAR", W / 2, 620, 120, WHITE, p, stroke=12)
            kk = lt(seg, t, 1); q = eio(kk / 0.35)
            if q > 0:
                pop = 1 + 0.25 * math.sin(math.pi * clamp(kk / 0.35)) * (kk < 0.35)
                stamp(c, W / 2, 860, 1.25 * pop, q)
            credit(c, "Earth: NASA (Blue Marble)")
            return
        R = size / 2; bx = cx + 0.733 * R
        p = la(seg, t, 2)
        mx = 2330; my = cy
        line(c, cx, cy, mx, my, p, MOON, 0.45, 3, dash=[10, 12])
        circle(c, mx, my, 40, MOON, p, fill=True); text(c, "AY", mx, my + 90, 38, MOON, p)
        q = la(seg, t, 4)
        if q > 0:
            ang = (seg["a"] + t) * 0.8
            circle(c, bx + 18 * math.cos(ang), cy + 18 * math.sin(ang), 20, GOLD, q, fill=True)
            circle(c, bx, cy, 70, GOLD, q, 4, p=q)
            line(c, bx + 50, cy - 50, 1700, 330, q, GOLD, q, 4)
            text(c, "ORTAK DÖNME NOKTASI", 1720, 300, 56, WHITE, q, align="l", stroke=6)
            text(c, "yüzeyin ~1.700 km altında", 1720, 360, 38, GOLD, q, N, "l")
        r = la(seg, t, 3)
        if r > 0: tag(c, "AY = DÜNYA KÜTLESİNİN ~1/81'İ", 1720, 440, MOON, r, 38)
        s_ = la(seg, t, 6)
        if s_ > 0: tag(c, "YÖRÜNGEYİ GÜNEŞ BELİRLER", 1720, 560, GOLD, s_, 38)
        recap(c, 1, "KIYAMET YOK", la(seg, t, 8) * (1 - eio((t - u + 0.5) / 0.4)))
        credit(c, "Earth: NASA (Blue Marble) · Diagram not to scale")
    return fr, d

def sc_night(seg, t, u):
    k = lk(seg, t)
    if k <= 1:
        fr = space(seg["a"] + t, 0.3, 0.5)
        glowdot(fr, 1800, 650, 420, (0.55, 0.62, 0.8), 0.35)
        fr = put_disc(fr, MOONP, 1800, 650, 700, 1.0, ang=2 * t)
    else:
        dim = 1.0 - 0.5 * eio(lt(seg, t, 2) / 1.5) + 0.5 * la(seg, t, 5, 1.5)
        fr = cam(cv2.resize(beach(1080), (int(W * 1.08), int(W * 1.08 * 607 / 1080)), interpolation=cv2.INTER_CUBIC), 0.5, 0.45, 1.0 + 0.04 * eio(t / max(u, 1)))
        fr = cv2.convertScaleAbs(cv2.GaussianBlur(fr, (0, 0), 1.2), alpha=dim)
    def d(c):
        if k <= 1:
            credit(c, "Moon: NASA/GSFC/Arizona State Univ. (LRO)")
            p = la(seg, t, 0)
            text(c, "GECENİN EN PARLAĞI", 160, 420, 90, WHITE, p, align="l", stroke=8)
            q = la(seg, t, 1)
            if q > 0:
                glass(c, 160, 500, 1120, 260, q, GOLD)
                text(c, f"{fmt(count(q, 400000)).replace(',', '.')} KAT", 720, 630, 110, GOLD, q)
                text(c, "Güneş'ten daha sönük", 720, 705, 40, WHITE, q, N)
            return
        credit(c, "AI-generated image (fictional person)")
        text(c, "Temsili görüntü · yapay zekâ", 60, H - 30, 26, GREY, 0.8, N, "l")
        p = la(seg, t, 2)
        if p > 0: tag(c, "HER GECE = AY'SIZ GECE", 140, 220, MOON, p, 44)
        q = la(seg, t, 4)
        if q > 0: tag(c, "ŞEHİRDEN UZAKTA: KAPKARA", 140, 330, WHITE, q, 44)
        r = la(seg, t, 5)
        if r > 0: tag(c, "SAMANYOLU HER GECE", 140, 440, GOLD, r, 44)
    return fr, d

def sc_animals(seg, t, u):
    T = seg["a"] + t
    if "ocean" not in _C:
        yy = np.linspace(0, 1, H)[:, None]
        g = np.stack([40 + 50 * (1 - yy), 18 + 30 * (1 - yy), 4 + 6 * (1 - yy)], -1) * np.ones((1, W, 1))
        _C["ocean"] = g.astype(np.uint8)
    fr = _C["ocean"].copy()
    off = eio(lt(seg, t, 5) / 1.5)                     # moon clock stops
    moon_a = 1 - off
    glowdot(fr, 1900, 160, 260, (0.6, 0.7, 0.85), 0.5 * moon_a)
    # light shafts
    if moon_a > 0:
        sh = np.zeros((H // 4, W // 4), np.uint8)
        for k in range(6):
            x = int((1500 + k * 140 + 40 * math.sin(T * 0.4 + k)) / 4)
            cv2.line(sh, (475, 20), (x - 200, H // 4), 40, 30)
        sh = cv2.GaussianBlur(sh, (0, 0), 12); sh = cv2.resize(sh, (W, H))
        fr = cv2.add(fr, cv2.merge([sh, sh, (sh * 0.8).astype(np.uint8)]) if moon_a >= 1 else cv2.convertScaleAbs(cv2.merge([sh, sh, sh]), alpha=moon_a))
    # coral spawn bundles rising (after line 3)
    sp = la(seg, t, 3, 1.5)
    if sp > 0:
        rng = np.random.default_rng(11)
        for i in range(160):
            x0 = rng.uniform(200, W - 200); v = rng.uniform(25, 70); ph = rng.uniform(0, 30)
            y = H - 120 - ((T * v + ph * 40) % (H - 300))
            glowdot(fr, x0 + 12 * math.sin(T + i), y, rng.uniform(3, 7), (1.0, 0.7, 0.75), 0.9 * sp * moon_a + 0.15)
    # reef silhouette
    if "reef" not in _C:
        r = np.zeros((H, W), np.uint8); rng = np.random.default_rng(3)
        pts = [(0, H)] + [(x, int(H - 150 - 60 * math.sin(x / 190) - rng.uniform(0, 50))) for x in range(0, W + 80, 80)] + [(W, H)]
        cv2.fillPoly(r, [np.array(pts, np.int32)], 255); _C["reef"] = cv2.merge([r, r, r])
    fr = cv2.subtract(fr, cv2.convertScaleAbs(_C["reef"], alpha=0.85))
    def d(c):
        credit(c, "Illustration")
        p = la(seg, t, 1)
        if p > 0: tag(c, "AVCI: AY IŞIĞINDA AVLANIR", 140, 220, GOLD, p, 42)
        q = la(seg, t, 2)
        if q > 0: tag(c, "AV: KARANLIKTA SAKLANIR", 140, 330, ICE, q, 42)
        r = la(seg, t, 3)
        if r > 0:
            glass(c, 140, 450, 1250, 200, r, (1.0, 0.7, 0.75))
            text(c, "MERCANLAR", 765, 540, 76, (1.0, 0.75, 0.8), r)
            text(c, "dolunaydan sonraki gecelerde, hep birlikte", 765, 605, 36, WHITE, r, N)
        s_ = la(seg, t, 4)
        if s_ > 0:
            T5 = seg["lines"][5]["start"] if len(seg["lines"]) > 5 else 9e9
            ang = 1.2 * min(seg["a"] + t, T5)
            tick_clock(c, 2150, 560, 150, ang, MOON if off < 0.5 else RED, s_, "AY IŞIĞI = SAAT" if off < 0.5 else "SAAT DURDU")
        recap(c, 2, "DOĞANIN TAKVİMİ BOZULUR", la(seg, t, 5) * (1 - eio((t - u + 0.5) / 0.4)))
    return fr, d

def ocean_earth(fr, cx, cy, size, moon_dir, bulge, sun_bulge=0.0, t=0.0):
    fr = put_disc(fr, EARTHP, cx, cy, size, 1.0, ang=-3 * t)
    return fr

def bulge_draw(c, cx, cy, R, amp, ang, col, a):
    """tidal bulge ellipse (exaggerated) around the Earth disc"""
    if a <= 0.01 or amp <= 0: return
    c.new_path(); c.save(); c.translate(cx, cy); c.rotate(ang); c.scale(1 + amp, 1 - amp * 0.35)
    c.arc(0, 0, R * 1.04, 0, 2 * math.pi); c.restore()
    c.set_source_rgba(*col, 0.22 * a); c.fill_preserve(); c.set_source_rgba(*col, 0.8 * a); c.set_line_width(4); c.stroke()

def sc_tides(seg, t, u):
    fr = space(seg["a"] + t, 0.3, 0.5)
    cx, cy, size = 1050, 760, 620
    fr = put_disc(fr, EARTHP, cx, cy, size, 1.0, ang=-3 * t)
    fr = put_disc(fr, MOONP, 2250, cy, 150, 1.0)
    def d(c):
        credit(c, "Earth: NASA (Blue Marble) · Moon: NASA/GSFC/ASU · Tidal bulge exaggerated, not to scale")
        p = la(seg, t, 2, 1.5)
        bulge_draw(c, cx, cy, size / 2, 0.22 * p, 0, ICE, p)
        line(c, cx + size / 2 + 80, cy, 2150, cy, la(seg, t, 3), MOON, 0.7, 4, dash=[12, 10])
        if la(seg, t, 3) > 0:
            text(c, "AY'IN ÇEKİMİ", 1780, cy - 40, 44, MOON, la(seg, t, 3))
        if p > 0: tag(c, "GELGİTİN BÜYÜK KISMI: AY", 140, 220, ICE, p, 42)
        q = la(seg, t, 3)
        if q > 0: tag(c, "OKYANUS İKİ YANDAN KABARIR", 140, 330, WHITE, q, 42)
        text(c, "DÜNYA", cx, cy + size / 2 + 80, 40, ICE, 1); text(c, "AY", 2250, cy + 140, 40, MOON, 1)
    return fr, d

def sc_tmyth(seg, t, u):
    fr = space(seg["a"] + t, 0.3, 0.5); k = lk(seg, t)
    if k == 0:
        fr = cv2.convertScaleAbs(put_disc(fr, EARTHP, 1280, 760, 900, 1.0, ang=-3 * t), alpha=0.4)
        def d(c):
            tag(c, "DOĞRU BİLİNEN YANLIŞ", W / 2 - 300, 200, RED, 1, 40)
            p = eio(t / 0.6)
            text(c, "GELGİTİ", W / 2, 470, 130, WHITE, p, stroke=12)
            text(c, "SADECE AY YAPAR", W / 2, 630, 130, WHITE, p, stroke=12)
            kk = t - 2.0; q = eio(kk / 0.35)
            if q > 0:
                pop = 1 + 0.25 * math.sin(math.pi * clamp(kk / 0.35)) * (kk < 0.35)
                stamp(c, W / 2, 860, 1.25 * pop, q)
            credit(c, "Earth: NASA (Blue Marble)")
        return fr, d
    cx, cy, size = 1280, 780, 560
    gone = la(seg, t, 2, 1.2)
    fr = put_disc(fr, EARTHP, cx, cy, size, 1.0, ang=-3 * t)
    glowdot(fr, 140, cy, 160, (1.0, 0.8, 0.45), 1.2); glowdot(fr, 140, cy, 80, (1, 1, 0.9), 1.5)
    if gone < 1: fr = put_disc(fr, MOONP, 2350, cy, 140, 1 - gone)
    def d(c):
        credit(c, "Earth: NASA (Blue Marble) · Moon: NASA/GSFC/ASU · Bulges exaggerated, not to scale")
        R = size / 2
        amp = 0.22 * (1 - gone) + 0.10 * gone
        bulge_draw(c, cx, cy, R, amp, 0, ICE if gone < 0.5 else GOLD, 1)
        text(c, "GÜNEŞ", 260, cy + 200, 40, GOLD, 1)
        if gone < 1: text(c, "AY", 2350, cy + 130, 40, MOON, 1 - gone)
        # force bars
        p = la(seg, t, 1)
        if p > 0:
            glass(c, 1700, 190, 760, 260, p, GOLD)
            text(c, "AY", 1760, 285, 40, MOON, p, align="l"); c.set_source_rgba(*MOON, p); c.rectangle(1990, 255, 420 * eio(lt(seg, t, 1) / 1.0) * (1 - gone), 36); c.fill()
            text(c, "GÜNEŞ", 1760, 385, 40, GOLD, p, align="l"); c.set_source_rgba(*GOLD, p); c.rectangle(1990, 355, 420 * 0.46 * eio(lt(seg, t, 1) / 1.0), 36); c.fill()
        if gone > 0:
            glass(c, 140, 200, 820, 260, gone, GOLD)
            text(c, "~⅓", 550, 350, 140, GOLD, gone)
            text(c, "bugünkü gelgitin", 550, 420, 36, WHITE, gone, N)
        q = la(seg, t, 3)
        if q > 0 and k <= 5:
            glass(c, 1700, 500, 760, 230, q, ICE)
            text(c, "FUNDY KÖRFEZİ", 2080, 585, 50, ICE, q); text(c, "bugün: 16 m'ye kadar", 2080, 650, 38, WHITE, q, N)
            text(c, "Ay'sız: küçücük", 2080, 705, 34, GOLD, q * la(seg, t, 4), N)
        r = la(seg, t, 5)
        if r > 0 and k <= 6: tag(c, "YENGEÇ · MİDYE · DENİZ YILDIZI: EVSİZ", 140, 520, RED, r, 38)
        s_ = la(seg, t, 6)
        if s_ > 0 and k <= 7:
            tag(c, "GÜNEŞ + AY AYNI HİZADA = EN YÜKSEK", 140, 620, GOLD, s_ * (1 - gone * 0), 36)
        w_ = la(seg, t, 7)
        if w_ > 0: tag(c, "AY'SIZ: HER GÜN AYNI KÜÇÜK GELGİT", 140, 720, MOON, w_, 36)
        recap(c, 3, "OKYANUS NEFESİNİ TUTAR", la(seg, t, 8) * (1 - eio((t - u + 0.5) / 0.4)))
    return fr, d

def sc_eclipse(seg, t, u):
    k = lk(seg, t)
    src = img("AFRC2017-0233-005.jpg", int(W * 1.1))
    fr = cam(src, 0.5, 0.5, 1.0 + 0.08 * eio(t / max(u, 1)))
    off = la(seg, t, 2, 1.0)
    if off > 0:
        sun = space(seg["a"] + t, 0.2, 0.3)
        glowdot(sun, W // 2, H // 2, 230, (1.0, 0.85, 0.6), 1.3); glowdot(sun, W // 2, H // 2, 120, (1, 1, 0.95), 2.0)
        back = la(seg, t, 5, 1.0) if k >= 5 else 0
        a_ = off * (1 - back)
        fr = cv2.addWeighted(sun, a_, fr, 1 - a_, 0)
    def d(c):
        credit(c, "Total solar eclipse 2017: NASA/Carla Thomas" if off < 0.5 else "Illustration")
        p = la(seg, t, 0)
        if p > 0 and k <= 1:
            text(c, "2 AĞUSTOS 2027", 160, 330, 96, WHITE, p, align="l", stroke=8)
        q = la(seg, t, 1)
        if q > 0 and k <= 1:
            glass(c, 160, 400, 880, 210, q, GOLD)
            text(c, "6 DK 23 SN", 600, 520, 100, GOLD, q); text(c, "en uzun tam tutulma süresi", 600, 580, 34, WHITE, q, N)
        if off > 0 and k in (2,):
            text(c, "TUTULMA YOK", W / 2, 330, 110, WHITE, off, stroke=8)
        r = la(seg, t, 3)
        if r > 0 and k in (3, 4):
            # 400x coincidence diagram
            c.set_source_rgba(0, 0, 0, 0.55 * r); c.rectangle(0, 0, W, H); c.fill()
            circle(c, 420, 720, 300, GOLD, r, fill=True); text(c, "GÜNEŞ", 420, 1100, 44, GOLD, r)
            circle(c, 2300, 720, 0.75 * 300 / 400 * 40 + 6, MOON, r, fill=True); text(c, "AY", 2300, 800, 40, MOON, r)
            text(c, "400× BÜYÜK", 1350, 560, 84, GOLD, r)
            text(c, "400× UZAK", 1350, 700, 84, MOON, la(seg, t, 3, 1.6))
            line(c, 720, 720, 2280, 720, r, WHITE, 0.4, 3, dash=[10, 12])
            s_ = la(seg, t, 4)
            if s_ > 0: text(c, "gökte aynı boy", 1350, 820, 48, WHITE, s_, N)
        w_ = la(seg, t, 5)
        if w_ > 0 and k >= 5:
            tag(c, "NE GÜNEŞ NE AY TUTULMASI · BİR DAHA ASLA", 160, 220, RED, w_, 40)
    return fr, d

def phase_moon(c, x, y, r, f, a):
    """moon phase icon: f in 0..1 (0 new, 0.5 full); waxing = right side lit"""
    dark = (0.12, 0.14, 0.2)
    c.new_path(); c.set_source_rgba(*dark, a); c.arc(x, y, r, 0, 2 * math.pi); c.fill()
    k = math.cos(2 * math.pi * f)                 # 1 new .. -1 full
    wax = f <= 0.5
    c.new_path(); c.set_source_rgba(*MOON, a)
    if wax: c.arc(x, y, r, -math.pi / 2, math.pi / 2)
    else: c.arc(x, y, r, math.pi / 2, 3 * math.pi / 2)
    c.fill()
    ex = abs(k) * r
    if ex > 0.5:
        c.new_path(); c.save(); c.translate(x, y); c.scale(ex / r, 1); c.arc(0, 0, r, 0, 2 * math.pi); c.restore()
        c.set_source_rgba(*(dark if k > 0 else MOON), a); c.fill()

def sc_calendar(seg, t, u):
    fr = space(seg["a"] + t, 0.3, 0.6); fr = cv2.convertScaleAbs(fr, alpha=0.85)
    def d(c):
        credit(c, "Diagram")
        p = la(seg, t, 1)
        if p > 0:
            text(c, "AY  =  AY", W / 2, 360, 150, WHITE, p, stroke=10)
            text(c, "gökteki Ay   ·   takvimdeki ay", W / 2, 440, 44, GOLD, p, N)
        q = la(seg, t, 2, 1.5)
        if q > 0:
            for i in range(9):
                f = i / 8.0; x = 330 + i * 237
                a = eio((lt(seg, t, 2) - 0.12 * i) / 0.5)
                phase_moon(c, x, 720, 80, f, a)
                text(c, f"{29.5 * f:.1f}".replace(".0", "").replace(".", ","), x, 850, 36, GREY, a, N)
            text(c, "GÜN", 2400, 850, 30, GREY, q, N, "l")
            text(c, "29,5 GÜNDE BİR", W / 2, 960, 64, MOON, q)
        r = la(seg, t, 3)
        if r > 0:
            glass(c, 380, 1020, 1800, 170, r, GOLD)
            text(c, "HİCRİ YIL ≈ 354 GÜN  →  RAMAZAN HER YIL ~11 GÜN ERKEN", W / 2, 1125, 50, WHITE, r)
        s_ = la(seg, t, 4)
        if s_ > 0:
            c.set_source_rgba(0, 0, 0, 0.65 * s_); c.rectangle(0, 0, W, H); c.fill()
            text(c, "AY YOKSA, AY DA YOK", W / 2, 720, 120, WHITE, s_, stroke=10)
    return fr, d

_G = {}
def globe(kind, spin=0.0, light=(-0.7, 0.2, 0.6)):
    key = (kind, spin, light)
    if key not in _G: _G[key] = Globe(kind, spin=spin, light=light)
    return _G[key]

def sc_days(seg, t, u):
    fr = space(seg["a"] + t, 0.3, 0.6)
    k = lk(seg, t)
    # young Earth spins fast, slows to a calm spin as the narration reaches "24 saat"
    slow = la(seg, t, 3, 2.0)
    w = 2.2 * (1 - slow) + 0.25 * slow
    tt = np.arange(0, max(t, 0.0), 0.1)
    ph = float(sum(0.1 * (2.2 - 1.95 * la(seg, x, 3, 2.0)) for x in tt))
    g = globe("earth", spin=1.0)
    fr = g.draw(fr, ph, 1050, 760, 430, lat0=15.0, roll=-23.4)
    fr = put_disc(fr, MOONP, 2250, 700, 170, 1.0 - 0.9 * la(seg, t, 4))
    def d(c):
        credit(c, "Animated globe: NASA Blue Marble textures · Moon: NASA/GSFC/ASU · Not to scale")
        p = la(seg, t, 1)
        if p > 0:
            c.set_source_rgba(*RED, p); c.set_line_width(8)
            c.new_path(); c.arc(1050, 760, 520, -0.55, 0.15); c.stroke()
            text(c, "FREN", 1660, 640, 60, RED, p)
        q = la(seg, t, 2)
        if q > 0 and k <= 2:
            glass(c, 140, 200, 900, 210, q, ORANGE); text(c, "1 GÜN = BİRKAÇ SAAT", 590, 325, 64, ORANGE, q)
            text(c, "genç Dünya (tahmini)", 590, 380, 32, WHITE, q, N)
        r = la(seg, t, 3)
        if r > 0:
            glass(c, 140, 200, 900, 210, r, GOLD); text(c, f"1 GÜN = {count(r, 24):.0f} SAAT", 590, 325, 64, GOLD, r)
            text(c, "bugün", 590, 380, 32, WHITE, r, N)
        s_ = la(seg, t, 4)
        if s_ > 0: tag(c, "AY YOKSA: FREN NEREDEYSE BİTER", 140, 470, MOON, s_, 40)
        recap(c, 4, "GÖKTEKİ SAAT DURUR", la(seg, t, 5) * (1 - eio((t - u + 0.5) / 0.4)))
    return fr, d

def axis(c, cx, cy, R, deg, col, a, lbl=None):
    th = math.radians(deg); dx, dy = math.sin(th), -math.cos(th)
    c.set_source_rgba(*col, a); c.set_line_width(5); c.set_dash([16, 10])
    c.move_to(cx - dx * R * 1.45, cy - dy * R * 1.45); c.line_to(cx + dx * R * 1.45, cy + dy * R * 1.45); c.stroke(); c.set_dash([])
    c.set_source_rgba(1, 1, 1, 0.5 * a); c.set_line_width(3)
    c.move_to(cx, cy - R * 1.45); c.line_to(cx, cy - R * 1.1); c.stroke()
    if lbl:
        c.new_path(); c.set_source_rgba(*col, a); c.set_line_width(4); c.arc(cx, cy, R * 1.25, -math.pi / 2, -math.pi / 2 + th) if th > 0 else c.arc_negative(cx, cy, R * 1.25, -math.pi / 2, -math.pi / 2 + th); c.stroke()
        text(c, lbl, cx + math.sin(th / 2) * R * 1.62, cy - math.cos(th / 2) * R * 1.55, 52, col, a)

def sc_spin(seg, t, u):
    fr = space(seg["a"] + t, 0.3, 0.6)
    k = lk(seg, t)
    wob = la(seg, t, 5)          # 41,000-yr rocking shown after line 5
    tilt = 23.4 + (1.2 * math.sin((seg["a"] + t) * 1.2) if wob > 0 else 0) * wob
    g = globe("earth", spin=0.25)
    cx, cy, R = 1280, 780, 400
    fr = g.draw(fr, seg["a"] + t, cx, cy, R, lat0=0.0, roll=-tilt)
    def d(c):
        credit(c, "Animated globe: NASA Blue Marble textures · Not to scale")
        p = la(seg, t, 2)
        if p > 0: axis(c, cx, cy, R, tilt, GOLD, p, f"{tilt:.1f}°".replace(".", ","))
        if p > 0 and k <= 2: tag(c, "EĞİKLİK = MEVSİMLER", 140, 220, GOLD, p, 42)
        q = la(seg, t, 3)
        if q > 0 and k <= 4:
            for i, (nm, x, y, col) in enumerate([("JÜPİTER", 330, 520, ORANGE), ("VENÜS", 380, 1080, (1, 0.9, 0.7)), ("SATÜRN", 2230, 470, GOLD)]):
                a = eio((lt(seg, t, 3) - 0.3 * i) / 0.6)
                circle(c, x, y, 26, col, a, fill=True); text(c, nm, x, y + 70, 34, col, a)
                c.set_source_rgba(*col, 0.6 * a); c.set_line_width(4); c.set_dash([8, 10])
                c.move_to(x, y); c.line_to(x + (cx - x) * 0.55, y + (cy - y) * 0.55); c.stroke(); c.set_dash([])
        r = la(seg, t, 4)
        if r > 0 and k <= 4:
            circle(c, 2150, 900, 60, MOON, r, fill=True); text(c, "AY", 2150, 1010, 40, MOON, r)
            glass(c, 1660, 180, 800, 200, r, MOON); text(c, "TOPACIN AĞIRLIĞI", 2060, 275, 60, MOON, r); text(c, "ekseni yerinde tutar", 2060, 335, 34, WHITE, r, N)
        if wob > 0:
            glass(c, 1660, 180, 800, 230, wob, GOLD); text(c, "22° ↔ 24,5°", 2060, 285, 76, GOLD, wob); text(c, "~41.000 yılda küçük bir salınım", 2060, 350, 32, WHITE, wob, N)
    return fr, d

def sc_mars(seg, t, u):
    fr = space(seg["a"] + t, 0.3, 0.6)
    k = lk(seg, t)
    sw = la(seg, t, 2, 2.0)
    deg = 25.2 + (20 * math.sin((seg["a"] + t) * 0.9) + 0) * sw if k >= 2 else 25.2
    deg = max(deg, 25.2) if k < 3 else deg
    cx, cy, size = 1300, 780, 760
    fr = put_disc(fr, "PIA00407.jpg", cx, cy, size, 1.0, ang=-deg + 25.2)
    def d(c):
        credit(c, "Mars: NASA/JPL/USGS (Viking) · Axis motion illustrative")
        p = la(seg, t, 0)
        if p > 0: text(c, "MARS", 160, 330, 120, (1, 0.6, 0.4), p, align="l", stroke=8)
        q = la(seg, t, 1)
        if q > 0:
            tag(c, "SADECE 2 MİNİK UYDU", 160, 400, WHITE, q, 40)
            for i, (x, y, r) in enumerate([(2050, 430, 12), (2230, 1010, 8)]):
                circle(c, x, y, r, GREY, q, fill=True)
        axis(c, cx, cy, size / 2, deg, (1, 0.6, 0.4), la(seg, t, 1), f"{deg:.0f}°")
        r = la(seg, t, 2)
        if r > 0:
            glass(c, 160, 520, 820, 220, r, RED); text(c, "EN AZ 45°", 570, 640, 96, RED, r); text(c, "milyonlarca yılda savrulma", 570, 700, 32, WHITE, r, N)
        s_ = la(seg, t, 3)
        if s_ > 0: tag(c, "İKLİM ALTÜST · BUZLAR YER DEĞİŞTİRİR", 160, 800, GOLD, s_, 36)
    return fr, d

def sc_debate(seg, t, u):
    fr = space(seg["a"] + t, 0.3, 0.6)
    g = globe("earth", spin=0.25)
    wob = 23.4 + 6 * math.sin((seg["a"] + t) * 0.7) * la(seg, t, 2)
    fr = g.draw(fr, seg["a"] + t, 1280, 820, 330, roll=-wob)
    fr = cv2.convertScaleAbs(fr, alpha=0.8)
    def d(c):
        credit(c, "Animated globe: NASA Blue Marble textures · Axis motion illustrative")
        axis(c, 1280, 820, 330, wob, GOLD, 0.8)
        p = la(seg, t, 0)
        if p > 0: text(c, "AY'SIZ DÜNYA?", W / 2, 300, 110, WHITE, p, stroke=8)
        q = la(seg, t, 1)
        if q > 0: tag(c, "BİLİM İNSANLARI HÂLÂ TARTIŞIYOR", W / 2 - 480, 350, GOLD, q, 40)
        r = la(seg, t, 2)
        if r > 0:
            glass(c, 100, 520, 700, 300, r, RED); text(c, "1993", 450, 620, 56, RED, r); text(c, "ÇILGINCA", 450, 710, 72, WHITE, r); text(c, "savrulabilir (Laskar)", 450, 775, 32, GREY, r, N)
        s_ = la(seg, t, 3)
        if s_ > 0:
            glass(c, 1760, 520, 700, 300, s_, MINT); text(c, "YENİ ÇALIŞMA", 2110, 620, 50, MINT, s_); text(c, "~10° FAZLA", 2110, 710, 72, WHITE, s_); text(c, "milyarlarca yılda (Lissauer)", 2110, 775, 32, GREY, s_, N)
        w_ = la(seg, t, 4)
        if w_ > 0: tag(c, "10° BİLE: ÇOK DAHA SERT MEVSİMLER", W / 2 - 560, 1020, ORANGE, w_, 42)
        x_ = la(seg, t, 5)
        if x_ > 0:
            c.set_source_rgba(0, 0, 0, 0.5 * x_); c.rectangle(0, 0, W, H); c.fill()
            text(c, "SICAK YAZ · UZUN, SERT KIŞ", W / 2, 700, 96, WHITE, x_, stroke=8)
    return fr, d

def sc_payoff(seg, t, u):
    src = img("as08-14-2383.jpg", int(W * 1.15))
    fr = cam(src, 0.42, 0.4, 1.0 + 0.10 * eio(t / max(u, 1)))
    def d(c):
        credit(c, "Earthrise, Apollo 8 (1968): NASA")
        p = la(seg, t, 0)
        text(c, "CEVAP", 160, 300, 90, GOLD, p * (1 - la(seg, t, 2)), align="l", stroke=8)
        q = la(seg, t, 1)
        if q > 0 and lk(seg, t) <= 1: tag(c, "DÜNYANIN SONU GELMEZ", 160, 360, MINT, q, 44)
        r = la(seg, t, 2, 0.6)
        if r > 0 and lk(seg, t) <= 3:
            items = ["KARANLIK GECELER", "KÜÇÜLEN GELGİTLER", "TUTULMASIZ GÖKYÜZÜ", "KORUMASIZ EKSEN"]
            for i, s in enumerate(items):
                a = eio((lt(seg, t, 2) - 0.9 * i) / 0.5)
                glass(c, 160, 240 + i * 135, 900, 110, a, RED if i == 3 else MOON)
                text(c, s, 610, 312 + i * 135, 50, WHITE, a)
        s_ = la(seg, t, 3)
        if s_ > 0 and lk(seg, t) == 3: text(c, "AY, DENGEYİ TUTUYOR", W / 2, 1060, 90, GOLD, s_, stroke=8)
        w_ = la(seg, t, 4)
        if w_ > 0:
            glass(c, 160, 240, 900, 240, w_, GOLD); text(c, "3,8 CM / YIL", 610, 370, 96, GOLD, w_); text(c, "Ay her yıl uzaklaşıyor", 610, 435, 34, WHITE, w_, N)
        x_ = la(seg, t, 5)
        if x_ > 0: tag(c, "AMA GÜNEŞ YAŞLANMADAN ÖNCE ASLA GİTMEZ", 160, 530, MINT, x_, 38)
    return fr, d

def sc_question(seg, t, u):
    fr = space(seg["a"] + t, 0.3, 0.6)
    fr = put_disc(fr, MOONP, 1280, 720, 900, 0.35, ang=2 * t)
    def d(c):
        credit(c, "Moon: NASA/GSFC/ASU")
        p = eio(t / 0.6)
        text(c, "SIRADAKİ VİDEO NE OLSUN?", W / 2, 330, 96, WHITE, p, stroke=8)
        for i, (l, s, col) in enumerate([("A", "GÜNEŞ PATLARSA NE OLUR?", GOLD), ("B", "UZAYLILAR NEREDE?", MINT)]):
            a = eio((t - 0.5 - 0.5 * i) / 0.6); x = 260 + i * 1060
            glass(c, x, 480, 980, 360, a, col)
            circle(c, x + 120, 660, 70, col, a, fill=True); text(c, l, x + 120, 690, 80, (0.04, 0.05, 0.12), a, shadow=False)
            text(c, s, x + 580, 680, 50, WHITE, a)
        q = la(seg, t, 1)
        if q > 0: tag(c, "YORUMLARA YAZ · YA DA KENDİ SORUNU SOR", W / 2 - 620, 930, GOLD, q, 44)
    return fr, d

def teaser_frame(t):
    if "tz" not in _C:
        cap = cv2.VideoCapture(os.path.join(REPO, "brand", "scenes", "planet-formation-disc-collision-lava-10s.mp4")); fr_ = []
        while True:
            ok, f = cap.read()
            if not ok: break
            fr_.append(cv2.resize(f, (960, 540), interpolation=cv2.INTER_AREA))
        _C["tz"] = fr_
    fs = _C["tz"]; n = len(fs); i = int(t * 18) % (2 * n - 2); i = i if i < n else 2 * n - 2 - i
    return cv2.resize(fs[i], (W, H), interpolation=cv2.INTER_CUBIC)

def sc_teaser(seg, t, u):
    fr = teaser_frame(t)
    fr = cv2.convertScaleAbs(fr, alpha=0.75)
    def d(c):
        letterbox(c, 1)
        credit(c, "Temsili görüntü · yapay zekâ (AI-generated video)")
        p = la(seg, t, 1)
        if p > 0:
            text(c, "ÇARŞAMBA", W / 2, 560, 60, GOLD, p)
            text(c, "DÜNYA NASIL OLUŞTU?", W / 2, 720, 130, WHITE, p, stroke=10)
        q = la(seg, t, 2)
        if q > 0:
            tag(c, "HER ÇARŞAMBA + CUMARTESİ", W / 2 - 360, 830, MOON, q, 40)
            w = tw(c, "ABONE OL", 60) + 90; rrect(c, W / 2 - w / 2, 930, w, 110, 55)
            c.set_source_rgba(0.9, 0.1, 0.1, q); c.fill(); text(c, "ABONE OL", W / 2, 1007, 60, WHITE, q, shadow=False)
    return fr, d

SCENES = {"open": sc_open, "hook": sc_hook, "card": sc_card, "delay": sc_delay, "bary": sc_bary, "night": sc_night,
          "animals": sc_animals, "tides": sc_tides, "tmyth": sc_tmyth, "eclipse": sc_eclipse, "calendar": sc_calendar,
          "days": sc_days, "spin": sc_spin, "mars": sc_mars, "debate": sc_debate, "payoff": sc_payoff,
          "question": sc_question, "teaser": sc_teaser}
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
        subtitle(c3, ln["en"], a); fr = over(fr, s3)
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
        if len(sys.argv) > 6: a, b = int(sys.argv[5]), int(sys.argv[6])
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                              "-i", "-", "-c:v", "libx264", "-preset", "medium", "-tune", "film", "-b:v", "1400k", "-maxrate", "2400k", "-bufsize", "4800k", "-g", "60", "-bf", "2", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        import time; t0 = time.time()
        for fi in range(a, b):
            p.stdin.write(frame(fi).tobytes())
            if (fi - a) % 300 == 0: print(K, fi - a, b - a, round(time.time() - t0), flush=True)
        p.stdin.close(); p.wait()
