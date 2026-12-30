"""Cosmos TV long video (Turkish): "Kara Deliğe Düşersen Ne Olur?" (2560x1440, 30 fps).
Lean uint8 pipeline (time budget): photo layers with eased 2.5D push-in (cv2.warpAffine on uint8),
procedural parallax starfield, cairo diagrams + English subtitles as one ARGB overlay per frame,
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
        hz = np.stack([acc * 40, acc * 28, acc * 62], -1).astype(np.uint8)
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
                np.clip(sc * 255 + 16 * x ** 2 - 4 * (1 - x) ** 2, 0, 255)], -1).astype(np.uint8).reshape(256, 1, 3)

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

ORANGE = (1.0, 0.55, 0.18)

# ---------------- procedural black hole hero (computed once, cached on disk) ----------------
def bh_hero():
    if "bh" in _C: return _C["bh"]
    p = "/tmp/claude-0/work/bh_hero.png"
    if os.path.exists(p):
        _C["bh"] = cv2.imread(p); return _C["bh"]
    w, h = int(W * 1.25), int(H * 1.25); r0 = h * 0.15
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); x = xx - w / 2; y = yy - h / 2
    b = np.sqrt(x * x + y * y) + 1e-3; th = np.arctan2(y, x)
    rng = np.random.default_rng(5)
    def streak(theta, lr, k=7):
        acc = np.zeros_like(theta)
        for j in range(k * 2):
            f = rng.uniform(20, 140); g = rng.uniform(8, 40); ph = rng.uniform(0, 6.28)
            acc += np.sin(theta * int(f) + lr * g + ph) / (1 + j * 0.5)
        return 0.72 + 0.28 * np.tanh(acc * 0.6)
    # stars
    bg = np.zeros((h, w), np.float32)
    for sx, sy, sb in zip(rng.uniform(0, w, 5000), rng.uniform(0, h, 5000), rng.uniform(0.2, 1, 5000) ** 3):
        bg[int(sy), int(sx)] = sb
    bg = cv2.GaussianBlur(bg, (0, 0), 1.1) * 6
    # lensing of the background: stretch stars near the hole (cheap: blur tangentially by mask)
    img = np.stack([bg * 0.95, bg * 0.97, bg], -1)
    dop = 1 + 0.55 * np.cos(th - math.pi)          # left side approaching -> brighter
    # lensed back disk = halo ring around the shadow
    halo = np.exp(-((b - 1.55 * r0) / (0.42 * r0)) ** 2) * (b > r0) * streak(th, np.log(b)) * dop
    # photon ring
    pr = np.exp(-((b - 1.04 * r0) / (0.025 * r0)) ** 2) * 1.6 * (0.8 + 0.2 * dop)
    # front disk (thin, inclined)
    ci = 0.16; u = x; v = y / ci; rd = np.sqrt(u * u + v * v) + 1e-3; thd = np.arctan2(v, u)
    band = ((rd > 1.35 * r0) & (rd < 5.2 * r0)).astype(np.float32)
    band *= np.clip((rd - 1.35 * r0) / (0.25 * r0), 0, 1) * (1.35 * r0 / rd) ** 1.3
    disk = band * streak(thd, np.log(rd) * 3, 9) * (1 + 0.55 * np.cos(thd - math.pi))
    disk *= ~((b < 1.02 * r0) & (y < 0))           # far half hidden behind the shadow
    def col(I, hot):
        return np.stack([I * (0.25 + 0.7 * hot), I * (0.55 + 0.4 * hot), I * 1.0], -1)
    hotd = np.clip(1.6 * r0 / rd, 0, 1); hoth = np.clip(1 - (b - r0) / (1.5 * r0), 0, 1)
    img = img * (b > 1.0 * r0)[..., None]
    img += col(halo * 1.15, hoth) + col(pr, np.ones_like(pr)) 
    dk = col(disk * 1.25, hotd)
    m = (disk > 0.001)[..., None]
    img = np.where(m & (y > 0)[..., None], img * 0.15 + dk, img + dk)
    glow = cv2.GaussianBlur(img, (0, 0), r0 * 0.12) * 0.8 + cv2.GaussianBlur(img, (0, 0), r0 * 0.5) * 0.5
    img = img + glow
    img = 1 - np.exp(-img * 0.85)                   # tone map
    out = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    cv2.imwrite(p, out); _C["bh"] = out
    return out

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
def bh_cam(t, s, fx=0.5, fy=0.5, ang=0.0):
    return cam(bh_hero(), fx, fy, s, ang)

def sc_open(seg, t, u):
    fr = bh_cam(t, 0.82 + 0.10 * eio(t / max(u, 1)), ang=1.2 * t / max(u, 1))
    if t < 1.0: fr = cv2.convertScaleAbs(fr, alpha=0.35 + 0.65 * eio(t))
    def d(c):
        letterbox(c, 1)
        p = eio((t - 0.4) / 1.0)
        text(c, "KARA DELİĞE DÜŞERSEN NE OLUR?", W / 2, LB + 130, 96, WHITE, p, stroke=10)
        q = eio(lt(seg, t, 1) / 0.8)
        if q > 0:
            tag(c, "1 · SPAGETTİ GİBİ PARÇALANIRSIN", 160, H - LB - 150, RED, q, 42)
        credit(c, "Illustration (procedural render)", 1)
    return fr, d

def sc_hook(seg, t, u):
    fr = cv2.convertScaleAbs(bh_cam(t, 1.0 + 0.04 * eio(t / max(u, 1)), 0.62, 0.5), alpha=0.55)
    panel(fr, "astronaut-saturn-cockpit.jpg", 1600, 170, 1100, 1.0, 1.0 + 0.05 * eio(t / max(u, 1)))
    def d(c):
        credit(c, "AI-generated image (fictional person) · Illustration")
        rrect(c, 1600, 170, 605, 1100, 4); c.set_source_rgba(*ORANGE, 0.8); c.set_line_width(5); c.stroke()
        tag(c, "1 · SPAGETTİ GİBİ PARÇALANIRSIN", 140, 230, RED, 1, 42)
        p = eio(lt(seg, t, 0) / 0.8)
        if p > 0: tag(c, "2 · HİÇBİR ŞEY HİSSETMEZSİN", 140, 340, MINT, p, 42)
        q = eio(lt(seg, t, 1) / 1.0)
        if q > 0:
            glass(c, 140, 470, 1300, 230, q, ORANGE)
            text(c, "KÜÇÜK MÜ?  DEV Mİ?", 790, 600, 96, ORANGE, q)
            text(c, "her şey kara deliğin büyüklüğüne bağlı", 790, 665, 36, WHITE, q, N)
        r = eio(lt(seg, t, 3) / 1.0)
        if r > 0: tag(c, "HAYATTA KALMA REHBERİ", 140, 760, GOLD, r, 40)
        s_ = eio(lt(seg, t, 4) / 1.0)
        if s_ > 0:
            glass(c, 140, 880, 1300, 180, s_, RED)
            text(c, "SON BÖLÜM: KAÇIŞ NEDEN İMKÂNSIZ?", 790, 990, 56, WHITE, s_)
    return fr, d

def sc_card(seg, t, u):
    fr = cv2.convertScaleAbs(bh_cam(seg["a"] + t, 0.55 + 0.03 * eio(t / CARD), 0.5, 0.5, 3 * t), alpha=0.4)
    trn, en = CHAPTERS[seg["ch"]]
    def d(c):
        a = eio(t / 0.5) * (1 - eio((t - CARD + 0.5) / 0.5))
        text(c, f"BÖLÜM {seg['ch']} / 5", W / 2, 560, 44, ORANGE, a, N)
        s = 1 + 0.04 * eio(t / CARD)
        text(c, trn, W / 2, 730, int(124 * s), WHITE, a, stroke=8)
        c.set_source_rgba(*ORANGE, a); c.rectangle(W / 2 - 260 * eio(t / 1.2), 790, 520 * eio(t / 1.2), 6); c.fill()
        text(c, en, W / 2, 880, 50, (0.85, 0.9, 1), a, N)
    return fr, d

def sc_what(seg, t, u):
    src = img("PIA16695.jpg", int(W * 1.12))
    fr = cam(src, 0.52, 0.58, 1.0 + 0.07 * eio(t / max(u, 1)))
    def d(c):
        credit(c, "Artist's concept: NASA/JPL-Caltech")
        p = eio(lt(seg, t, 0) / 1.0)
        if p > 0: tag(c, "DEV KÜTLE  →  MİNİK ALAN", 120, 220, ORANGE, p, 42)
        q = eio(lt(seg, t, 1) / 1.0)
        if q > 0: tag(c, "IŞIK BİLE KAÇAMAZ", 120, 330, WHITE, q, 42)
        r = eio(lt(seg, t, 2) / 1.2)
        if r > 0:
            hx, hy = 1350, 905
            circle(c, hx, hy, 150, RED, r, 7, p=r)
            line(c, hx + 140, hy - 70, hx + 520, hy - 320, r, RED, 1, 5)
            text(c, "OLAY UFKU", hx + 760, hy - 330, 76, WHITE, r, stroke=8)
            text(c, "event horizon", hx + 760, hy - 270, 36, GREY, r, N)
        s_ = eio(lt(seg, t, 3) / 1.0)
        if s_ > 0: tag(c, "DEV YILDIZ ÇÖKER  →  KARA DELİK", 120, 440, GOLD, s_, 40)
    return fr, d

def sc_myth(seg, t, u, myth=("KARA DELİK", "HER ŞEYİ EMER"), srcname="PIA22085.jpg", key=1, quote=None):
    src = img(srcname, int(W * 1.12)) if srcname else None
    fr = cv2.convertScaleAbs(cam(src, 0.42, 0.5, 1.0 + 0.06 * eio(t / max(u, 1))), alpha=0.45) if srcname else \
        cv2.convertScaleAbs(bh_cam(t, 1.3 + 0.1 * eio(t / max(u, 1)), 0.5, 0.5), alpha=0.45)
    def d(c):
        credit(c, "Artist's concept: NASA/JPL-Caltech" if srcname else "Illustration (procedural render)")
        tag(c, "DOĞRU BİLİNEN YANLIŞ", W / 2 - 300, 200, RED, 1, 40)
        p = eio(t / 0.6)
        text(c, myth[0], W / 2, 470, 130, WHITE, p, stroke=12)
        text(c, myth[1], W / 2, 630, 130, WHITE, p, stroke=12)
        k = lt(seg, t, key) if key is not None else t - 1.5
        q = eio(k / 0.35)
        if q > 0:
            pop = 1 + 0.25 * math.sin(math.pi * clamp(k / 0.35)) * (k < 0.35)
            stamp(c, W / 2, 860, 1.25 * pop, q)
        if quote:
            r = eio(lt(seg, t, quote[0]) / 1.0)
            if r > 0:
                glass(c, 300, 1010, 1960, 170, r, MINT)
                text(c, quote[1], W / 2, 1095, 48, WHITE, r)
                text(c, quote[2], W / 2, 1150, 30, MINT, r, N)
            s_ = eio(lt(seg, t, quote[0] + 1) / 1.0)
            if s_ > 0:
                c.set_source_rgba(0, 0, 0, 0.7 * s_); c.rectangle(0, 0, W, H); c.fill()
                glass(c, 360, 520, 860, 300, s_, RED); text(c, "KÜÇÜK", 790, 650, 90, RED, s_); text(c, "ufuktan önce spagetti", 790, 735, 40, WHITE, s_, N)
                glass(c, 1340, 520, 860, 300, s_, MINT); text(c, "DEV", 1770, 650, 90, MINT, s_); text(c, "sessiz bir geçiş", 1770, 735, 40, WHITE, s_, N)
    return fr, d

def sc_sunbh(seg, t, u):
    fr = space(seg["a"] + t, 0.4, 0.6)
    k0 = lt(seg, t, 0); m = eio(k0 / 2.0)              # Sun -> black hole morph
    dark = eio(lt(seg, t, 2) / 1.0) * (1 - eio(lt(seg, t, 3) / 1.0) * 0.6)
    cx, cy = 1000, 720
    sunr = 150 * (1 - m) + 1
    glowdot(fr, cx, cy, sunr + 40 * (1 - m), (1, 0.75, 0.35), 1.3 * (1 - m) * (1 - dark))
    glowdot(fr, cx, cy, sunr * 0.6, (1, 1, 0.9), 1.6 * (1 - m))
    if m > 0:
        glowdot(fr, cx, cy, 40, (1, 0.6, 0.25), 0.9 * m)
        cv2.circle(fr, (cx, cy), 16, (0, 0, 0), -1, cv2.LINE_AA)
    if dark > 0: fr = cv2.convertScaleAbs(fr, alpha=1 - 0.55 * dark)
    def d(c):
        R = 560
        circle(c, cx, cy, R, ICE, 0.5, 3, dash=[14, 12])
        ang = (seg["a"] + t) * 0.35
        ex, ey = cx + R * math.cos(ang), cy + R * 0.62 * math.sin(ang) * 0 + R * math.sin(ang)
        circle(c, ex, ey, 26, (0.35, 0.65, 1.0), 1, fill=True); text(c, "DÜNYA", ex, ey - 46, 34, ICE, 1)
        if m < 1: text(c, "GÜNEŞ", cx, cy + 230, 40, GOLD, 1 - m)
        if m > 0:
            circle(c, cx, cy, 70, RED, m, 4)
            line(c, cx + 60, cy - 50, cx + 260, cy - 260, m, RED, m, 3)
            text(c, f"≈ {count(m, 6):.0f} KM", cx + 380, cy - 280, 62, WHITE, m, stroke=6)
            text(c, "aynı kütle", cx + 380, cy - 225, 34, GREY, m, N)
        q = eio(lt(seg, t, 1) / 1.0)
        if q > 0:
            glass(c, 1720, 360, 760, 230, q, MINT)
            text(c, "YÖRÜNGE AYNI", 2100, 480, 70, MINT, q); text(c, "Earth's orbit doesn't change", 2100, 545, 30, WHITE, q, N)
        r = eio(lt(seg, t, 2) / 1.0)
        if r > 0: tag(c, "AMA: KARANLIK VE SOĞUK", 1720, 650, ICE, r, 38)
        s_ = eio(lt(seg, t, 3) / 1.0)
        if s_ > 0: tag(c, "GÜNEŞ ASLA KARA DELİK OLMAYACAK", 1720, 760, GOLD, s_, 34)
        w2 = eio(lt(seg, t, 4) / 1.0)
        if w2 > 0:
            glass(c, 1720, 880, 760, 200, w2, ORANGE)
            text(c, "UZAKTAN ZARARSIZ", 2100, 975, 56, ORANGE, w2); text(c, "tehlike: çok yaklaşınca", 2100, 1035, 32, WHITE, w2, N)
        credit(c, "Diagram (not to scale)")
    return fr, d

def sc_small(seg, t, u):
    src = img("PIA25440.jpg", int(W * 1.15))
    fr = cam(src, 0.40, 0.42, 1.0 + 0.08 * eio(t / max(u, 1)))
    def d(c):
        credit(c, "Illustration: NASA/JPL-Caltech")
        p = eio(lt(seg, t, 0) / 1.2)
        if p > 0:
            glass(c, 1650, 220, 800, 230, p, ORANGE)
            text(c, f"{count(p, 10):.0f} × GÜNEŞ", 2050, 345, 92, ORANGE, p); text(c, "kütle / mass", 2050, 410, 32, WHITE, p, N)
        q = eio(lt(seg, t, 1) / 1.2)
        if q > 0:
            glass(c, 1650, 500, 800, 230, q, ICE)
            text(c, "GAIA BH1", 2050, 600, 70, ICE, q); text(c, f"≈ {fmt(count(q, 1600)).replace(',', '.')} ışık yılı", 2050, 670, 40, WHITE, q, N)
        r = eio(lt(seg, t, 2) / 1.2)
        if r > 0:
            glass(c, 1650, 780, 800, 230, r, RED)
            text(c, f"UFUK ≈ {count(r, 60):.0f} KM", 2050, 885, 72, RED, r); text(c, "bir şehir kadar", 2050, 955, 36, WHITE, r, N)
    return fr, d

def sc_tidal(seg, t, u):
    fr = space(seg["a"] + t, 0.3, 0.5)
    bx, by = W / 2, 1500
    glowdot(fr, bx, by - 120, 360, (1, 0.5, 0.15), 0.9)
    cv2.ellipse(fr, (int(bx), int(by - 120)), (700, 90), 0, 180, 360, (60, 140, 255), 18, cv2.LINE_AA)
    cv2.circle(fr, (int(bx), int(by)), 300, (0, 0, 0), -1, cv2.LINE_AA)
    def d(c):
        credit(c, "Diagram (not to scale)")
        st = eio(lt(seg, t, 4) / 3.0) * 0.9 + eio(lt(seg, t, 3) / 3.0) * 0.4
        cxp = W / 2; top = 330 - 120 * st; bot = 900 + 60 * st; wid = 110 * (1 - 0.55 * st)
        p = eio(t / 0.6)
        # body (capsule) + head
        rrect(c, cxp - wid / 2, top + 120, wid, bot - top - 120, wid / 2); c.set_source_rgba(0.92, 0.94, 1.0, 0.95 * p); c.fill()
        c.save(); c.translate(cxp, top + 50); c.scale(1 - 0.4 * st, 1 + 0.5 * st); c.arc(0, 0, 60, 0, 2 * math.pi); c.restore()
        c.set_source_rgba(0.92, 0.94, 1.0, 0.95 * p); c.fill()
        text(c, "SEN", cxp, top - 50, 44, WHITE, p)
        q = eio(lt(seg, t, 1) / 1.0)
        if q > 0:
            for (yy, L_, col, lab) in [(top + 60, 90, ICE, "BAŞ: daha zayıf"), (bot - 40, 260, RED, "AYAK: daha güçlü")]:
                line(c, cxp + 200, yy - 40, cxp + 200, yy - 40 + L_ * q, 1, col, q, 12)
                c.set_source_rgba(*col, q); c.move_to(cxp + 180, yy - 40 + L_ * q); c.line_to(cxp + 220, yy - 40 + L_ * q); c.line_to(cxp + 200, yy - 40 + L_ * q + 34); c.close_path(); c.fill()
                text(c, lab, cxp + 260, yy + 10, 44, col, q, B, "l")
        r = eio(lt(seg, t, 2) / 1.0)
        if r > 0: tag(c, "GELGİT KUVVETİ = ÇEKİM FARKI", 120, 220, GOLD, r, 42)
        s_ = eio(lt(seg, t, 4) / 1.0)
        if s_ > 0:
            for sgn in (-1, 1):
                x0 = cxp + sgn * 380
                line(c, x0, 620, x0 - sgn * 150 * s_, 620, 1, MINT, s_, 10)
            text(c, "UZAR  ·  SIKIŞIR", 500, 640, 56, MINT, s_)
    return fr, d

def sc_spag(seg, t, u):
    src = img("PIA22355.jpg", int(W * 1.15))
    fr = cam(src, 0.33, 0.6, 1.0 + 0.09 * eio(t / max(u, 1)))
    def d(c):
        credit(c, "Artist's concept: NASA/JPL-Caltech (tidal disruption event)")
        p = eio(lt(seg, t, 0) / 0.8)
        text(c, "SPAGETTİLEŞME", W * 0.62, 300, 140, WHITE, p, stroke=12)
        text(c, "spaghettification", W * 0.62, 370, 44, GREY, p, N)
        q = eio(lt(seg, t, 1) / 1.0)
        if q > 0: tag(c, "UFKA VARMADAN ÖNCE", 1500, 440, RED, q, 44)
        r = eio(lt(seg, t, 2) / 1.0)
        if r > 0: tag(c, "YILDIZLAR BİLE PARÇALANIR", 1500, 550, ORANGE, r, 40)
        s_ = eio(lt(seg, t, 4) / 0.8)
        if s_ > 0:
            glass(c, 1450, 980, 1000, 190, s_, RED)
            text(c, "KÜÇÜK = UFUKTAN ÖNCE SPAGETTİ", 1950, 1090, 46, RED, s_)
    return fr, d

def sc_sgra(seg, t, u):
    src = img("PIA12348.jpg", int(W * 1.6))
    z = eio(t / max(u, 1))
    fr = cam(src, 0.5 + 0.10 * z, 0.5 + 0.03 * z, 1.0 + 0.25 * z)
    def d(c):
        credit(c, "Image: NASA/JPL-Caltech/ESA/CXC/STScI — Milky Way centre")
        p = eio(lt(seg, t, 1) / 1.5)
        if p > 0:
            glass(c, 100, 200, 900, 220, p, ICE)
            text(c, f"{fmt(count(p, 27000)).replace(',', '.')}", 550, 310, 92, ICE, p); text(c, "IŞIK YILI UZAKTA", 550, 380, 36, WHITE, p, N)
            tag(c, "SAGITTARIUS A*", 100, 450, GOLD, p, 44)
        q = eio(lt(seg, t, 2) / 1.5)
        if q > 0:
            glass(c, 1560, 200, 900, 220, q, ORANGE)
            text(c, f"{count(q, 4):.0f} MİLYON × GÜNEŞ", 2010, 315, 74, ORANGE, q); text(c, "kütle / mass", 2010, 385, 32, WHITE, q, N)
        r = eio(lt(seg, t, 3) / 1.0)
        if r > 0: tag(c, "İLK FOTOĞRAF: 2022 · EVENT HORIZON TELESCOPE", 1560, 450, WHITE, r, 32)
    return fr, d

def sc_plunge(seg, t, u):
    z = eio(t / max(u, 1))
    fr = bh_cam(t, 0.7 + 1.6 * z ** 1.6, 0.5, 0.5 - 0.02 * z, 6 * z)
    def d(c):
        credit(c, "Illustration (procedural render) — not NASA's simulation")
        p = eio(lt(seg, t, 0) / 1.0)
        if p > 0: tag(c, "NASA SÜPER BİLGİSAYAR SİMÜLASYONU · 2024", 120, 220, ICE, p, 36)
        q = eio(lt(seg, t, 1) / 1.5) * (1 - eio(lt(seg, t, 3) / 0.6))
        if q > 0:
            glass(c, 120, 330, 1100, 380, q, ORANGE)
            text(c, f"{count(q, 25):.0f} MİLYON KM", 670, 450, 84, ORANGE, q); text(c, "olay ufku genişliği", 670, 505, 34, WHITE, q, N)
            line(c, 200, 600, 1140, 600, 1, GREY, q, 6); text(c, "DÜNYA → GÜNEŞ  150 milyon km", 670, 660, 30, GREY, q, N)
            line(c, 200, 580, 200 + 940 / 6, 580, q, ORANGE, q, 14)
        r = eio(lt(seg, t, 2) / 1.0) * (1 - eio(lt(seg, t, 3) / 0.6))
        if r > 0: tag(c, "IŞIK: ~1,5 DAKİKADA GEÇER", 120, 740, GOLD, r, 40)
        s_ = eio(lt(seg, t, 3) / 1.0) * (1 - eio(lt(seg, t, 5) / 0.6))
        if s_ > 0:
            glass(c, 1460, 300, 980, 230, s_, ICE)
            text(c, "~3 SAAT DÜŞÜŞ", 1950, 410, 72, ICE, s_); text(c, "ufka kadar neredeyse 2 tur", 1950, 475, 36, WHITE, s_, N)
        l4 = eio(lt(seg, t, 4) / 1.0) * (1 - eio(lt(seg, t, 5) / 0.6))
        if l4 > 0: tag(c, "IŞIK BÜKÜLÜR: GÖKYÜZÜ ÇARPILIR", 1460, 570, VIO, l4, 38)
        w2 = eio(lt(seg, t, 6) / 1.0)
        if w2 > 0:
            text(c, "HİÇBİR ŞEY HİSSETMEZSİN", W / 2, 640, 120, WHITE, w2, stroke=12)
            text(c, "ne duvar var, ne çizgi", W / 2, 740, 52, MINT, w2, N)
    return fr, d

def sc_myth2(seg, t, u):
    return sc_myth(seg, t, u, ("GİREN", "ANINDA ÖLÜR"), None, 0,
                   quote=(1, "“Seçme şansın varsa, dev bir kara deliğe düş.”", "Jeremy Schnittman, NASA Goddard (2024)"))

def sc_friend(seg, t, u):
    src = img("astronomer-man-control-room-star-orbit-screen.jpg", 1536)
    fr = cv2.convertScaleAbs(space(seg["a"] + t, 0.3, 0.6), alpha=1.0)
    panel(fr, "astronomer-man-control-room-star-orbit-screen.jpg", 180, 170, 1100, 1.0, 1.0 + 0.05 * eio(t / max(u, 1)))
    def d(c):
        credit(c, "AI-generated image (fictional person)")
        rrect(c, 180, 170, 605, 1100, 4); c.set_source_rgba(*ICE, 0.8); c.set_line_width(5); c.stroke()
        p = eio(lt(seg, t, 0) / 1.0)
        if p > 0: tag(c, "ARKADAŞIN: GÜVENLİ UZAKLIKTA", 1000, 230, ICE, p, 42)
        q = eio(lt(seg, t, 1) / 1.0)
        if q > 0: tick_clock(c, 1500, 650, 200, (seg["a"] + t) * 2 * math.pi / 6, MINT, q, "SENİN SAATİN: NORMAL")
        r = eio(lt(seg, t, 2) / 1.0)
        if r > 0:
            glass(c, 1850, 480, 560, 300, r, ORANGE); text(c, "AMA…", 2130, 650, 110, ORANGE, r)
    return fr, d

def sc_clock(seg, t, u):
    fr = space(seg["a"] + t, 0.2, 0.5)
    hx = 2050
    glowdot(fr, hx + 300, 720, 420, (1, 0.45, 0.12), 0.6)
    cv2.rectangle(fr, (hx, 0), (W, H), (0, 0, 0), -1)
    def d(c):
        credit(c, "Diagram (not to scale)")
        c.set_source_rgba(*ORANGE, 0.9); c.set_line_width(6); c.move_to(hx, 120); c.line_to(hx, H - 300); c.stroke()
        text(c, "OLAY UFKU", hx + 250, 200, 44, ORANGE, 1)
        k = t / max(u, 1)
        xpos = 300 + (hx - 330) * (1 - math.exp(-4.0 * k))      # approaches but never reaches
        red = clamp(lt(seg, t, 2) / 4.0) if lt(seg, t, 2) > 0 else 0
        fade = 1 - 0.75 * clamp(lt(seg, t, 3) / 3.0) if lt(seg, t, 3) > 0 else 1
        col = (1, 1 - 0.75 * red, 1 - 0.85 * red)
        circle(c, xpos, 560, 34, col, fade, fill=True)
        text(c, "SEN", xpos, 500, 40, col, fade)
        slow = 1 - math.exp(-4.0 * k)
        tick_clock(c, 520, 900, 140, (seg["a"] + t) * 2 * math.pi / 6, MINT, eio(t / 0.6), "SENİN İÇİN")
        tick_clock(c, 1250, 900, 140, ((seg["a"] + 2) * 2 * math.pi / 6) + 2 * math.pi / 6 * (t - 3.0 * slow * t) * 0.6, RED, eio(lt(seg, t, 1) / 0.8), "ARKADAŞININ GÖZÜNDE")
        q = eio(lt(seg, t, 0) / 1.0)
        if q > 0: tag(c, "YAVAŞLARSIN", 120, 220, ICE, q, 42)
        r = eio(lt(seg, t, 2) / 1.0)
        if r > 0: tag(c, "IŞIĞIN KIZARIR, SÖNER", 600, 220, RED, r, 42)
        s_ = eio(lt(seg, t, 3) / 1.0)
        if s_ > 0: text(c, "UFUKTA DONARSIN", 1100, 400, 90, WHITE, s_, stroke=10)
        w2 = eio(lt(seg, t, 4) / 1.0)
        if w2 > 0: tag(c, "İÇERİ GİRİŞİNİ ASLA GÖRMEZ", 120, 330, GOLD, w2, 42)
    return fr, d

def sc_frozen(seg, t, u):
    src = img("PIA16695.jpg", int(W * 1.12))
    fr = cv2.convertScaleAbs(cam(src, 0.5, 0.6, 1.08 - 0.06 * eio(t / max(u, 1))), alpha=0.6)
    def d(c):
        credit(c, "Artist's concept: NASA/JPL-Caltech")
        p = eio(lt(seg, t, 0) / 1.0)
        text(c, "“DONMUŞ YILDIZLAR”", W / 2, 330, 120, ICE, p, stroke=12)
        text(c, "frozen stars", W / 2, 400, 44, GREY, p, N)
        q = eio(lt(seg, t, 1) / 1.0)
        if q > 0:
            glass(c, 460, 470, 1640, 200, q, GOLD)
            text(c, "KÜTLEÇEKİM ↑   ZAMAN ↓", W / 2, 595, 84, GOLD, q)
        r = eio(lt(seg, t, 2) / 1.2)
        if r > 0:
            glass(c, 460, 720, 1640, 230, r, MINT)
            text(c, f"{count(r, 36):.0f} DAKİKA DAHA GENÇ", W / 2, 840, 84, MINT, r); text(c, "sadece yaklaşıp geri dönen astronot (NASA hesabı)", W / 2, 905, 34, WHITE, r, N)
        s_ = eio(lt(seg, t, 3) / 1.0)
        if s_ > 0: tag(c, "SEN İÇERİDE · O SENİ KAPIDA GÖRÜR", 560, 1000, ORANGE, s_, 40)
    return fr, d

def sc_inside(seg, t, u):
    z = eio(t / max(u, 1))
    fr = bh_cam(t, 2.4 + 2.0 * z, 0.5, 0.5, 20 * z)
    fr = cv2.convertScaleAbs(fr, alpha=1 - 0.5 * z)
    def d(c):
        credit(c, "Illustration (procedural render)")
        k = lt(seg, t, 1)
        if k > 0:
            v = max(0.0, 12.8 - k * 12.8 / max(1, u - (seg["lines"][1]["start"] - seg["a"])))
            p = eio(k / 0.8)
            text(c, f"{v:4.1f} sn".replace(".", ","), W / 2, 760, 220, RED, p, stroke=14)
            text(c, "ufuktan sonra kalan süre (NASA simülasyonu)", W / 2, 850, 40, WHITE, p, N)
        q = eio(lt(seg, t, 2) / 1.0)
        if q > 0:
            for j in range(12):
                a = j * math.pi / 6 + t * 0.2
                r0, r1 = 620, 420 - 60 * ((t * 1.5 + j * 0.1) % 1)
                line(c, W / 2 + r0 * math.cos(a), 720 + r0 * math.sin(a) * 0.9, W / 2 + r1 * math.cos(a), 720 + r1 * math.sin(a) * 0.9, q, ORANGE, q * 0.8, 5)
            tag(c, "IŞIK BİLE İÇERİ GİDER", 120, 220, ORANGE, q, 42)
    return fr, d

def sc_future(seg, t, u):
    fr = space(seg["a"] + t, 0.2, 0.4)
    def d(c):
        credit(c, "Diagram")
        p = eio(lt(seg, t, 0) / 0.8)
        if p > 0: text(c, "SÖZ VERDİĞİM GERÇEK", W / 2, 260, 84, GOLD, p, stroke=8)
        q = eio(lt(seg, t, 1) / 1.0)
        if q > 0:
            glass(c, 160, 360, 1050, 760, q, ICE); text(c, "DIŞARIDA", 685, 450, 60, ICE, q)
            cx, cy = 685, 760
            for j in range(8):
                a = j * math.pi / 4
                line(c, cx, cy, cx + 200 * math.cos(a), cy + 200 * math.sin(a), q, ICE, q, 6)
            circle(c, cx, cy, 16, WHITE, q, fill=True)
            line(c, 260, 1060, 1110, 1060, q, GOLD, q, 6); text(c, "ZAMAN → YARIN MUTLAKA GELİR", 685, 1040, 32, GOLD, q, N)
            text(c, "her yöne gidebilirsin", 685, 520, 34, WHITE, q, N)
        r = eio(lt(seg, t, 2) / 1.0)
        if r > 0:
            glass(c, 1350, 360, 1050, 760, r, RED); text(c, "İÇERİDE", 1875, 450, 60, RED, r)
            cx, cy = 1875, 760
            circle(c, cx, cy, 36, (0, 0, 0), r, fill=True); circle(c, cx, cy, 36, ORANGE, r, 4)
            text(c, "MERKEZ = GELECEĞİN", 1875, 520, 38, WHITE, r)
            s_ = eio(lt(seg, t, 3) / 2.0)
            for j in range(10):
                a = j * math.pi / 5 + 0.3
                sx, sy = cx + 260 * math.cos(a), cy + 220 * math.sin(a)
                c.set_source_rgba(*ORANGE, r); c.set_line_width(5)
                c.move_to(sx, sy)
                ex, ey = sx + (cx - sx) * (0.25 + 0.65 * s_), sy + (cy - sy) * (0.25 + 0.65 * s_)
                c.curve_to(sx + 80 * math.cos(a + 1.6), sy + 80 * math.sin(a + 1.6), ex, ey, ex, ey); c.stroke()
                circle(c, sx, sy, 9, WHITE, r, fill=True)
            text(c, "her yol merkeze çıkar", 1875, 1060, 34, WHITE, r, N)
        w2 = eio(lt(seg, t, 4) / 1.0)
        if w2 > 0:
            c.set_source_rgba(0, 0, 0, 0.55 * w2); c.rectangle(0, 0, W, H); c.fill()
            text(c, "YARINDAN KAÇAMAZSIN.", W / 2, 640, 110, WHITE, w2, stroke=10)
            text(c, "MERKEZDEN DE.", W / 2, 790, 110, RED, w2, stroke=10)
    return fr, d

def sc_end(seg, t, u):
    src = img("astronomer-woman-desert-telescope-alpha-centauri.jpg", int(W * 1.07))
    fr = cam(src, 0.5, 0.5, 1.0 + 0.06 * eio(t / max(u, 1)))
    def d(c):
        letterbox(c, 1); credit(c, "AI-generated image (fictional person)")
        p = eio(lt(seg, t, 0) / 1.0)
        text(c, "ORADA NE VAR? KİMSE BİLMİYOR", W / 2, LB + 120, 84, WHITE, p, stroke=10)
        q = eio(lt(seg, t, 1) / 1.0)
        if q > 0:
            glass(c, 200, H - LB - 300, 1000, 230, q, RED); text(c, "KÜÇÜK", 700, H - LB - 180, 80, RED, q); text(c, "ufuktan önce parçalar", 700, H - LB - 115, 38, WHITE, q, N)
            glass(c, 1360, H - LB - 300, 1000, 230, q, MINT); text(c, "DEV", 1860, H - LB - 180, 80, MINT, q); text(c, "sessizce içeri alır", 1860, H - LB - 115, 38, WHITE, q, N)
    return fr, d

def sc_question(seg, t, u):
    fr = cv2.convertScaleAbs(bh_cam(t, 0.9, 0.5, 0.5, t), alpha=0.35)
    def d(c):
        p = eio(t / 0.8)
        text(c, "SIRADAKİ VİDEO NE OLSUN?", W / 2, 360, 96, WHITE, p, stroke=10)
        for k, (lb, sub, col, x) in enumerate([("A", "GÜNEŞ PATLARSA?", GOLD, W / 2 - 560), ("B", "UZAYLILAR NEREDE?", MINT, W / 2 + 560)]):
            q = eio((t - 0.6 - 0.3 * k) / 0.6)
            glass(c, x - 480, 470, 960, 400, q, col)
            text(c, lb, x, 650, 170, col, q); text(c, sub, x, 790, 60, WHITE, q)
        text(c, "Yorumlara yaz · ya da kendi sorunu sor", W / 2, 990, 52, GOLD, p, N)
        credit(c, "Illustration (procedural render)")
    return fr, d

def sc_teaser(seg, t, u):
    src = img("GSFC_20171208_Archive_e001386.jpg", 1700)
    fr = space(seg["a"] + t, 1.0, 0.5)
    s = 0.44 + 0.04 * eio(t / max(u, 1)); e = cv2.resize(src, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    h, w = e.shape[:2]; cx, cy = W // 2, 500
    m = np.zeros((h, w), np.uint8); cv2.circle(m, (w // 2, h // 2), int(w * 0.442), 255, -1, cv2.LINE_AA)
    x0, y0 = cx - w // 2, cy - h // 2; roi = fr[y0:y0 + h, x0:x0 + w]
    fr[y0:y0 + h, x0:x0 + w] = cv2.add(cv2.bitwise_and(roi, roi, mask=255 - m), cv2.bitwise_and(e, e, mask=m))
    def d(c):
        credit(c, "Image: NASA Goddard — Blue Marble 2012")
        p = eio(t / 0.8)
        tag(c, "SIRADAKİ BÜYÜK SORU", 120, 200, GOLD, p, 40)
        text(c, "AY BİR GECE KAYBOLSAYDI?", W / 2, 960, 96, WHITE, p, stroke=10)
        q = eio((t - 2.5) / 0.8)
        if q > 0:
            rrect(c, W / 2 - 270, 1010, 540, 100, 50); c.set_source_rgba(0.85, 0.1, 0.1, q); c.fill()
            text(c, "ABONE OL", W / 2, 1080, 52, WHITE, q, shadow=False)
    return fr, d

SCENES = {"open": sc_open, "hook": sc_hook, "card": sc_card, "what": sc_what, "myth": sc_myth, "sunbh": sc_sunbh,
          "small": sc_small, "tidal": sc_tidal, "spag": sc_spag, "sgra": sc_sgra, "plunge": sc_plunge, "myth2": sc_myth2,
          "friend": sc_friend, "clock": sc_clock, "frozen": sc_frozen, "inside": sc_inside, "future": sc_future,
          "end": sc_end, "question": sc_question, "teaser": sc_teaser}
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
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                              "-i", "-", "-c:v", "libx264", "-preset", "medium", "-tune", "film", "-b:v", "1650k", "-maxrate", "2600k", "-bufsize", "5200k", "-g", "60", "-bf", "2", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        import time; t0 = time.time()
        for fi in range(a, b):
            p.stdin.write(frame(fi).tobytes())
            if (fi - a) % 300 == 0: print(K, fi - a, b - a, round(time.time() - t0), flush=True)
        p.stdin.close(); p.wait()
