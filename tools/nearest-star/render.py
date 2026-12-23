"""Cosmos TV long video: "How Long Would It Take to Reach the Nearest Star?" (2560x1440, 30 fps).
Layers: NASA / ESA/Hubble photos + AI-generated fictional people (2.5D push-in, letterbox on heroes)
+ procedural space (3-layer parallax starfield, haze, Sun, Proxima b) + cairo diagrams per chapter
+ film finish (grade, bloom, edge CA, vignette, grain) + Turkish subtitles.
usage: python3 render.py stills t1 t2 ...  -> stills/s_<t>.jpg
       python3 render.py full OUT.mp4 [crf]  -> video only"""
import json, math, sys, subprocess, os
import numpy as np, cv2, cairocffi as cairo
from multiprocessing import Pool

W, H, FPS = 2560, 1440, 30
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
NASA = "/home/claude/work/nasa"
TM = json.load(open(os.path.join(HERE, "timing.json")))
L = TM["lines"]; TOTAL = TM["total"]; CHS = TM["chapters"]
sys.path.insert(0, HERE)
from script import CHAPTERS
NF = int(round(TOTAL * FPS))
FONT = "Montserrat"
B, N = cairo.FONT_WEIGHT_BOLD, cairo.FONT_WEIGHT_NORMAL
GOLD = (1.0, 0.78, 0.22); RED = (1.0, 0.36, 0.25); ICE = (0.55, 0.85, 1.0); WHITE = (1, 1, 1)
CORAL = (1.0, 0.55, 0.42); MINT = (0.35, 1.0, 0.78); GREY = (0.72, 0.76, 0.85)
CARD = 3.45     # chapter card length (s) -> tts CH_GAP is 3.6
LB = 184        # 2.39:1 letterbox bar height at 1440p

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eio(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x):
    x = clamp(x); c = 1.6; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

# ---------------- timeline: segments (chapter cards + scenes) ----------------
SEG = []
ch_start = {c["ch"]: c["start"] for c in CHS}
for i, ln in enumerate(L):
    if i == 0 or ln["scene"] != L[i - 1]["scene"]:
        st = ln["start"] - 0.3 if i else 0.0
        if ln["ch"] in ch_start and abs(ch_start[ln["ch"]] + 3.6 - ln["start"]) < 0.01:
            SEG.append({"kind": "card", "ch": ln["ch"], "a": ch_start[ln["ch"]] - 0.15})
            st = ln["start"] - 0.15
        SEG.append({"kind": "scene", "id": ln["scene"], "a": st, "lines": []})
    SEG[-1]["lines"].append(ln)
for k, s in enumerate(SEG):
    s["b"] = SEG[k + 1]["a"] if k + 1 < len(SEG) else TOTAL + 1

# ---------------- assets (lazy, per worker) ----------------
_C = {}
def photo(name, width=int(W * 1.12)):
    key = (name, width)
    if key not in _C:
        p = name if name.startswith("/") else (f"{REPO}/brand/people/{name}" if not os.path.exists(f"{NASA}/{name}") else f"{NASA}/{name}")
        im = cv2.imread(p, cv2.IMREAD_COLOR)
        h, w = im.shape[:2]; s = width / w
        im = cv2.resize(im, (width, int(h * s)), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
        _C[key] = im.astype(np.float32) / 255.0
    return _C[key]

def cam(img, fx, fy, s, ang=0.0, ox=0.0, oy=0.0):
    """centre source point (fx,fy as fraction of source) on screen (+offset), scale s, rotate ang"""
    h, w = img.shape[:2]; cx, cy = fx * w, fy * h
    M = cv2.getRotationMatrix2D((cx, cy), ang, s)
    M[0, 2] += W / 2 + ox - cx; M[1, 2] += H / 2 + oy - cy
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
R2 = ((XX - W / 2) / (W / 2)) ** 2 + ((YY - H / 2) / (H / 2)) ** 2
VIG = (1 - 0.40 * np.clip(R2 - 0.3, 0, 1.6) / 1.6)[..., None].astype(np.float32)
EDGE = np.clip((R2 - 0.5) / 1.2, 0, 1)[..., None].astype(np.float32)

def _stars(seed, n, smin, smax, pad=480):
    r = np.random.default_rng(seed); img = np.zeros((H + pad, W + pad), np.float32)
    xs = r.uniform(0, W + pad, n); ys = r.uniform(0, H + pad, n); br = r.uniform(0.25, 1, n) ** 2; sz = r.uniform(smin, smax, n)
    for x, y, b, s in zip(xs, ys, br, sz):
        cv2.circle(img, (int(x * 4), int(y * 4)), int(s * 4), float(b), -1, cv2.LINE_AA, shift=2)
    return cv2.GaussianBlur(img, (0, 0), 0.7)
def _haze(seed, tint, pad=480):
    r = np.random.default_rng(seed); acc = np.zeros((180, 320), np.float32)
    for k, sz in enumerate([3, 6, 12, 24, 48]):
        acc += cv2.resize(r.standard_normal((sz, int(sz * 16 / 9) + 1)).astype(np.float32), (320, 180), interpolation=cv2.INTER_CUBIC) / (k + 1) ** 0.9
    acc = np.clip((acc - acc.mean()) / acc.std() * 0.45 + 0.15, 0, 1) ** 1.7
    acc = cv2.resize(acc, (W + pad, H + pad), interpolation=cv2.INTER_CUBIC)
    return acc[..., None] * np.array(tint, np.float32)
def bgassets():
    if "stars" not in _C:
        _C["stars"] = [_stars(1, 2600, 0.5, 1.3), _stars(2, 700, 0.9, 2.0), _stars(3, 120, 1.6, 3.2)]
        _C["haze"] = {"violet": _haze(11, (0.55, 0.22, 0.30)), "teal": _haze(5, (0.42, 0.32, 0.10)),
                      "red": _haze(8, (0.10, 0.16, 0.50)), "gold": _haze(14, (0.10, 0.30, 0.48))}
        r = np.random.default_rng(99)
        _C["grain"] = [cv2.resize(r.standard_normal((H // 2, W // 2)).astype(np.float32), (W, H)) for _ in range(6)]
    return _C

def space(t, haze="violet", drift=1.0, hz=0.5, dx=1.0, dy=0.25):
    A = bgassets(); pad = 480
    ox = int((pad / 2 + 60 * math.sin(t * 0.05)) * 1) ; oy = int(pad / 2 + 40 * math.cos(t * 0.04))
    hzimg = A["haze"][haze]
    img = hzimg[oy:oy + H, ox:ox + W].copy() * hz + np.array([0.030, 0.014, 0.010], np.float32)
    for li, lay in enumerate(A["stars"]):
        sp = (3 + li * 9) * drift
        x0 = int((pad / 2 + t * sp * dx) % pad); y0 = int((pad / 2 + t * sp * dy) % pad)
        tw = 1.0 if li < 2 else (0.85 + 0.15 * math.sin(t * 2.3))
        img += (lay[y0:y0 + H, x0:x0 + W] * (0.75 + 0.15 * li) * tw)[..., None]
    return img

def glow(img, x, y, r, col, a):
    x0, x1 = int(max(0, x - 3 * r)), int(min(W, x + 3 * r)); y0, y1 = int(max(0, y - 3 * r)), int(min(H, y + 3 * r))
    if x1 <= x0 or y1 <= y0: return
    d = ((XX[y0:y1, x0:x1] - x) ** 2 + (YY[y0:y1, x0:x1] - y) ** 2) / (r * r)
    img[y0:y1, x0:x1] += np.exp(-d)[..., None] * np.array(col[::-1], np.float32) * a   # col given RGB

def blurred_bg(img_src, t, dark=0.35):
    sm = cv2.resize(img_src, (W // 8, int(img_src.shape[0] * (W // 8) / img_src.shape[1])))
    sm = cv2.GaussianBlur(sm, (0, 0), 6)
    big = cv2.resize(sm, (W, int(sm.shape[0] * W / sm.shape[1])))
    if big.shape[0] < H: big = cv2.resize(sm, (int(W * H / big.shape[0]), H))
    y = (big.shape[0] - H) // 2; x = (big.shape[1] - W) // 2
    return big[y:y + H, x:x + W] * dark

def framed(img, src, cx, cy, w, t, push=0.04, dur=8.0, a=1.0, round_=24):
    """photo card (no upscale beyond native) with soft shadow, slow internal push-in"""
    hs, ws = src.shape[:2]; h = int(w * hs / ws)
    s = 1 + push * eio(t / dur)
    crop_w, crop_h = int(ws / s), int(hs / s)
    x0 = (ws - crop_w) // 2; y0 = (hs - crop_h) // 2
    tile = cv2.resize(src[y0:y0 + crop_h, x0:x0 + crop_w], (w, h), interpolation=cv2.INTER_AREA if w < crop_w else cv2.INTER_CUBIC)
    X0, Y0 = int(cx - w / 2), int(cy - h / 2)
    mask = np.zeros((h, w), np.float32); cv2.rectangle(mask, (round_, round_), (w - round_, h - round_), 1, -1)
    mask = cv2.GaussianBlur(mask, (0, 0), round_ / 2.2)
    sh = np.zeros((H, W), np.float32); cv2.rectangle(sh, (X0 + 20, Y0 + 30), (X0 + w + 20, Y0 + h + 30), 1, -1)
    sh = cv2.GaussianBlur(sh, (0, 0), 40)
    img *= (1 - 0.55 * a * sh)[..., None]
    ya, yb = max(0, Y0), min(H, Y0 + h); xa, xb = max(0, X0), min(W, X0 + w)
    m = mask[ya - Y0:yb - Y0, xa - X0:xb - X0, None] * a
    img[ya:yb, xa:xb] = img[ya:yb, xa:xb] * (1 - m) + tile[ya - Y0:yb - Y0, xa - X0:xb - X0] * m
    return (X0, Y0, w, h)

_SUN = {}
def sun_disc(img, x, y, r, t, a=1.0):
    """procedural Sun: limb-darkened disc with drifting granulation + corona glow"""
    if "tex" not in _SUN:
        rr = np.random.default_rng(4); acc = np.zeros((512, 512), np.float32)
        for k, sz in enumerate([8, 16, 32, 64, 128]):
            acc += cv2.resize(rr.standard_normal((sz, sz)).astype(np.float32), (512, 512), interpolation=cv2.INTER_CUBIC) / (k + 1) ** 0.6
        _SUN["tex"] = (acc - acc.min()) / (acc.max() - acc.min())
    glow(img, x, y, r * 2.6, (1.0, 0.55, 0.15), 0.35 * a); glow(img, x, y, r * 1.35, (1.0, 0.75, 0.35), 0.6 * a)
    R = int(r); x0, y0 = int(x - R), int(y - R)
    if R < 2: return
    yy, xx = np.mgrid[-R:R, -R:R].astype(np.float32)
    d = np.sqrt(xx ** 2 + yy ** 2) / R; m = np.clip((1 - d) * R / 1.5, 0, 1)
    M = cv2.getRotationMatrix2D((256, 256), t * 1.5, 1.0)
    tex = cv2.resize(cv2.warpAffine(_SUN["tex"], M, (512, 512), borderMode=cv2.BORDER_REFLECT), (2 * R, 2 * R))
    mu = np.sqrt(np.clip(1 - d ** 2, 0, 1)); limb = 0.35 + 0.65 * mu ** 0.6
    base = np.stack([0.35 + 0.25 * tex, 0.72 + 0.2 * tex, 1.15 + 0.1 * tex], -1) * limb[..., None]
    ya, yb = max(0, y0), min(H, y0 + 2 * R); xa, xb = max(0, x0), min(W, x0 + 2 * R)
    if yb <= ya or xb <= xa: return
    mm = (m[ya - y0:yb - y0, xa - x0:xb - x0] * a)[..., None]
    img[ya:yb, xa:xb] = img[ya:yb, xa:xb] * (1 - mm) + base[ya - y0:yb - y0, xa - x0:xb - x0] * mm

_PL = {}
def planet(img, x, y, r, t, light=(-0.85, -0.2), a=1.0):
    """procedural Proxima b (illustration): rocky world, red-dwarf light, terminator, rim atmosphere"""
    if "tex" not in _PL:
        rr = np.random.default_rng(31); acc = np.zeros((512, 1024), np.float32)
        for k, sz in enumerate([4, 8, 16, 32, 64, 128, 256]):
            acc += cv2.resize(rr.standard_normal((sz, sz * 2)).astype(np.float32), (1024, 512), interpolation=cv2.INTER_CUBIC) / (k + 1) ** 0.75
        acc = (acc - acc.min()) / (acc.max() - acc.min())
        land = np.clip((acc - 0.47) * 6, 0, 1)
        cr = np.stack([0.25 + 0.20 * acc, 0.32 + 0.25 * acc, 0.48 + 0.30 * acc], -1)   # BGR land: rust-brown
        sea = np.stack([0.30 + 0.1 * acc, 0.16 + 0.05 * acc, 0.08 + 0.02 * acc], -1)    # dark ocean
        ice = np.clip((np.abs(np.linspace(-1, 1, 512))[:, None] - 0.78) * 6, 0, 1)[..., None]
        tex = sea * (1 - land[..., None]) + cr * land[..., None]
        _PL["tex"] = tex * (1 - ice) + 0.85 * ice
    R = int(r); x0, y0 = int(x - R), int(y - R)
    yy, xx = np.mgrid[-R:R, -R:R].astype(np.float32) / R
    d2 = xx ** 2 + yy ** 2; inside = d2 < 1
    z = np.sqrt(np.clip(1 - d2, 0, 1))
    lon = (np.arctan2(xx, z) / math.pi * 0.5 + 0.5 + t * 0.006) % 1.0; lat = np.arcsin(np.clip(yy, -1, 1)) / math.pi + 0.5
    tex = cv2.remap(_PL["tex"].astype(np.float32), (lon * 1023).astype(np.float32), (lat * 511).astype(np.float32), cv2.INTER_LINEAR)
    lx, ly = light; lz = 0.35; ln = math.sqrt(lx * lx + ly * ly + lz * lz)
    ndl = np.clip((xx * lx + yy * ly + z * lz) / ln, 0, 1)
    shade = (ndl ** 0.8)[..., None] * np.array([0.55, 0.75, 1.25], np.float32) + 0.015
    col = tex * shade
    rim = np.clip(1 - z, 0, 1) ** 3 * np.clip(ndl * 2 + 0.15, 0, 1)
    col += rim[..., None] * np.array([0.35, 0.45, 0.95], np.float32)
    m = np.clip((1 - np.sqrt(d2)) * R / 1.5, 0, 1)[..., None] * a
    ya, yb = max(0, y0), min(H, y0 + 2 * R); xa, xb = max(0, x0), min(W, x0 + 2 * R)
    img[ya:yb, xa:xb] = img[ya:yb, xa:xb] * (1 - m[ya - y0:yb - y0, xa - x0:xb - x0]) + col[ya - y0:yb - y0, xa - x0:xb - x0] * m[ya - y0:yb - y0, xa - x0:xb - x0]
    glow(img, x + lx * r * 0.9, y + ly * r * 0.9, r * 0.9, (1.0, 0.45, 0.3), 0.18 * a)

def finish(img, t, warm=True):
    A = bgassets()
    lum = img.mean(axis=2, keepdims=True)
    img = img + (1 - np.clip(lum, 0, 1)) * np.array([0.030, 0.018, -0.008], np.float32) + lum * np.array([-0.025, 0.006, 0.03], np.float32) * (1.0 if warm else 0.4)
    hi = np.clip(img - 0.65, 0, None)
    sm = cv2.resize(hi, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
    sm = cv2.GaussianBlur(sm, (0, 0), 5)
    img += cv2.resize(sm, (W, H), interpolation=cv2.INTER_LINEAR) * 0.8
    # edge chromatic aberration (R out, B in, 3 px at the corners)
    r = img[..., 2]; b = img[..., 0]
    img[..., 2] = r + (np.roll(r, 3, axis=1) - r) * EDGE[..., 0]
    img[..., 0] = b + (np.roll(b, -3, axis=1) - b) * EDGE[..., 0]
    img *= VIG
    img += A["grain"][int(t * FPS) % 6][..., None] * 0.02
    return img

# ---------------- cairo overlay ----------------
def font(c, size, w=B):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, w); c.set_font_size(size)

def text(c, s, x, y, size, rgb=WHITE, a=1.0, w=B, align="c", stroke=0, shadow=True):
    if a <= 0.003: return 0
    font(c, size); e = c.text_extents(s); tw = e[4]
    xx = x - tw / 2 if align == "c" else (x - tw if align == "r" else x)
    if shadow:
        c.move_to(xx + 3, y + 4); c.text_path(s); c.set_source_rgba(0, 0, 0, 0.55 * a); c.fill()
    c.move_to(xx, y); c.text_path(s)
    if stroke:
        c.set_source_rgba(0, 0, 0, 0.85 * a); c.set_line_width(stroke); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgba(*rgb, a); c.fill()
    return tw

def twidth(c, s, size, w=B):
    font(c, size, w); return c.text_extents(s)[4]

def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def glass(c, x, y, w, h, a=1.0, edge=GOLD, r=26):
    rrect(c, x, y, w, h, r); c.set_source_rgba(0.04, 0.06, 0.14, 0.62 * a); c.fill_preserve()
    c.set_source_rgba(*edge, 0.55 * a); c.set_line_width(2.5); c.stroke()
    g = cairo.LinearGradient(x, y, x, y + h * 0.5); g.add_color_stop_rgba(0, 1, 1, 1, 0.07 * a); g.add_color_stop_rgba(1, 1, 1, 1, 0)
    rrect(c, x + 2, y + 2, w - 4, h * 0.5, r); c.set_source(g); c.fill()

def credit(c, s, a=1.0):
    font(c, 26, N); tw = c.text_extents(s)[4]
    text(c, s, W - 70, LB + 50 if False else 90, 26, (0.85, 0.88, 0.95), 0.8 * a, N, "r")

def tag(c, s, x, y, col=GOLD, a=1.0, size=30):
    if a <= 0.003: return
    tw = twidth(c, s, size)
    rrect(c, x, y, tw + 56, size + 28, (size + 28) / 2); c.set_source_rgba(0.03, 0.05, 0.12, 0.7 * a); c.fill_preserve()
    c.set_source_rgba(*col, a); c.set_line_width(2.5); c.stroke()
    c.set_source_rgba(*col, a); c.arc(x + 26, y + (size + 28) / 2, 7, 0, 2 * math.pi); c.fill()
    text(c, s, x + 42, y + size + 6, size, col, a, B, "l", shadow=False)

def callout(c, x0, y0, x1, y1, p, col=WHITE, a=1.0, lw=3):
    """line that draws on with easing from (x0,y0) to (x1,y1)"""
    if p <= 0: return
    p = eout(p); c.set_source_rgba(*col, a); c.set_line_width(lw)
    c.move_to(x0, y0); c.line_to(x0 + (x1 - x0) * p, y0 + (y1 - y0) * p); c.stroke()
    c.arc(x0, y0, 7, 0, 2 * math.pi); c.fill()

def fmt(n):
    return f"{int(round(n)):,}"

def count(p, target):
    return target if p >= 0.985 else target * eout(p)

def subtitle(c, tr, a):
    if a <= 0.01: return
    size = 50; maxw = 2050
    words = tr.split(); lines = [tr]
    if twidth(c, tr, size, N) > maxw:
        best = None
        for k in range(1, len(words)):
            l1, l2 = " ".join(words[:k]), " ".join(words[k:])
            w1, w2 = twidth(c, l1, size, N), twidth(c, l2, size, N)
            sc = max(w1, w2) + (0 if w1 >= w2 * 0.8 else 40)
            if best is None or sc < best[0]: best = (sc, [l1, l2])
        lines = best[1]
    ws = [twidth(c, l, size, N) for l in lines]; bw = max(ws) + 70; lh = 64
    bh = lh * len(lines) + 34; y0 = H - 46 - bh
    rrect(c, W / 2 - bw / 2, y0, bw, bh, 18); c.set_source_rgba(0.0, 0.0, 0.02, 0.70 * a); c.fill()
    for k, l in enumerate(lines):
        text(c, l, W / 2, y0 + 17 + lh * k + 48, size, (1, 1, 1), a, N, shadow=False)

def letterbox(c, a=1.0):
    if a <= 0: return
    h = LB * eio(a)
    c.set_source_rgba(0, 0, 0, 1); c.rectangle(0, 0, W, h); c.fill(); c.rectangle(0, H - h, W, h); c.fill()

# ---------------- scene painters: return (img, draw(c)) ----------------
def lt(seg, t, k):  # time since line k of this segment started
    return t - seg["lines"][min(k, len(seg["lines"]) - 1)]["start"] if k < len(seg["lines"]) else -1e9
def ldur(seg, k):
    ln = seg["lines"][min(k, len(seg["lines"]) - 1)]; return ln["end"] - ln["start"]

def sc_hook_person(seg, t, u):
    src = photo("PIA17462.jpg", int(W * 1.25))
    img = cam(src, 0.55, 0.42, 1.0 + 0.06 * eio(u / 12), 0, 0, 0)
    def draw(c):
        letterbox(c, 1)
        text(c, "THE NEAREST STAR IS", 200, 560, 56, WHITE, 1, B, "l", stroke=5)
        text(c, "73,000", 190, 790, int(230 * (1 + 0.03 * eio(t / 8))), GOLD, 1, B, "l", stroke=10)
        text(c, "YEARS AWAY", 202, 900, 92, WHITE, 1, B, "l", stroke=6)
        text(c, "at the speed of Voyager 1", 206, 970, 40, GREY, ease((t - 4.5) / 0.6), N, "l")
        text(c, "Artist's concept · NASA/JPL-Caltech", W - 70, LB + 56, 26, GREY, 0.8, N, "r")
    return img, draw

ROWS = [("CAR", "46,000,000", CORAL), ("PASSENGER JET", "?", GREY), ("VOYAGER 1", "73,000", ICE), ("PARKER PROBE", "?", GREY), ("LIGHT SAIL", "≈ 20", GOLD)]
def draw_car(c, x, y, s, col=CORAL, a=1.0):
    c.save(); c.translate(x, y); c.scale(s, s); c.set_source_rgba(*col, a)
    c.move_to(-60, 0); c.line_to(-60, -22); c.line_to(-36, -24); c.line_to(-18, -44); c.line_to(24, -44); c.line_to(42, -24); c.line_to(62, -20); c.line_to(62, 0); c.close_path(); c.fill()
    c.set_source_rgba(0.05, 0.07, 0.14, a)
    for wx in (-34, 36): c.arc(wx, 0, 13, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(*col, a)
    for wx in (-34, 36): c.arc(wx, 0, 6, 0, 2 * math.pi); c.fill()
    c.restore()
def draw_plane(c, x, y, s, col=GREY, a=1.0):
    c.save(); c.translate(x, y); c.scale(s, s); c.set_source_rgba(*col, a)
    c.move_to(-70, -6); c.line_to(60, -6); c.curve_to(76, -6, 76, 6, 60, 6); c.line_to(-70, 6); c.close_path(); c.fill()
    c.move_to(-5, -5); c.line_to(-30, -48); c.line_to(-14, -48); c.line_to(25, -5); c.close_path(); c.fill()
    c.move_to(-5, 5); c.line_to(-30, 48); c.line_to(-14, 48); c.line_to(25, 5); c.close_path(); c.fill()
    c.move_to(-66, -5); c.line_to(-80, -26); c.line_to(-70, -26); c.line_to(-52, -5); c.close_path(); c.fill()
    c.restore()
def draw_probe(c, x, y, s, col=ICE, a=1.0):
    c.save(); c.translate(x, y); c.scale(s, s); c.set_source_rgba(*col, a); c.set_line_width(4)
    c.arc(0, 0, 26, math.pi * 0.5, math.pi * 1.5); c.close_path(); c.fill()
    c.rectangle(4, -10, 18, 20); c.fill(); c.move_to(20, 0); c.line_to(70, 0); c.stroke(); c.move_to(14, 8); c.line_to(40, 40); c.stroke()
    c.restore()
def draw_sail(c, x, y, s, col=GOLD, a=1.0):
    c.save(); c.translate(x, y); c.scale(s, s); c.set_source_rgba(*col, 0.35 * a)
    c.move_to(-40, -40); c.line_to(40, -40); c.line_to(40, 40); c.line_to(-40, 40); c.close_path(); c.fill_preserve()
    c.set_source_rgba(*col, a); c.set_line_width(3); c.stroke(); c.rectangle(-7, -7, 14, 14); c.fill(); c.restore()
ICONS = [draw_car, draw_plane, draw_probe, draw_probe, draw_sail]

def sc_hook_numbers(seg, t, u):
    img = space(t, "violet", 1.2)
    glow(img, 2150, 700, 160, (1, 0.35, 0.2), 0.55); glow(img, 2150, 700, 40, (1, 0.8, 0.7), 1.0)
    def draw(c):
        text(c, "PROXIMA CENTAURI", 2150, 900, 34, CORAL, 0.9, B)
        text(c, "4.24 light-years", 2150, 950, 30, GREY, 0.9, N)
        show = [0] if lt(seg, t, 1) < 0 else ([0, 4] if lt(seg, t, 2) < 0 else [0, 1, 2, 3, 4])
        for k, (name, val, col) in enumerate(ROWS):
            if k not in show: continue
            born = 0 if k == 0 else (lt(seg, t, 1) if k == 4 and lt(seg, t, 2) < 0 else lt(seg, t, 2) - (0 if k == 4 else 0.25 * k))
            if k == 4 and lt(seg, t, 2) >= 0: born = 10
            p = ease(born / 0.6) if k else ease(u / 0.6)
            y = 330 + k * 170; x = 220 - 60 * (1 - p)
            glass(c, x, y, 1300, 132, p, col)
            ICONS[k](c, x + 110, y + 66 + (10 if k == 0 else 0), 0.9, col, p)
            text(c, name, x + 230, y + 84, 46, WHITE, p, B, "l")
            vv = val
            if val not in ("?",) and "," in val:
                q = clamp((born) / 1.8) if k else clamp(u / 2.2)
                vv = fmt(count(q, int(val.replace(",", ""))))
            text(c, vv + ("" if val == "?" else " yrs"), x + 1260, y + 88, 58, col, p, B, "r")
    return img, draw

def sc_sun_and_alpha(seg, t, u):
    img = space(t, "gold", 0.8, 0.45)
    pg = eout(u / 3.0)
    sx, px = 330, 330 + 1900 * pg
    sun_disc(img, sx, 640, 120, t)
    glow(img, px, 640, 70, (1, 0.3, 0.2), 0.7 * pg); glow(img, px, 640, 16, (1, 0.75, 0.65), 1.0 * pg)
    def draw(c):
        text(c, "SUN", sx, 840, 40, GOLD, 1, B)
        text(c, "PROXIMA CENTAURI", px, 760, 38, CORAL, pg, B)
        text(c, "red dwarf", px, 806, 30, GREY, pg, N)
        p = clamp(lt(seg, t, 1) / 1.6)
        if p > 0:
            c.set_dash([18, 14]); callout(c, sx + 150, 640, px - 40, 640, p, GREY, 0.8, 3); c.set_dash([])
            text(c, f"{4.24 * eout(p):.2f} light-years", (sx + px) / 2, 600, 64, WHITE, ease(p * 2), B)
        p2 = clamp(lt(seg, t, 2) / 2.2)
        if p2 > 0:
            text(c, fmt(count(p2, 40208000000000)) + " km", (sx + px) / 2, 1010, 82, GOLD, ease(p2 * 3), B, stroke=6)
            text(c, "≈ 40 trillion kilometres", (sx + px) / 2, 1070, 34, GREY, ease((p2 - 0.4) * 3), N)
        p3 = clamp(lt(seg, t, 3) / 2.0)
        if p3 > 0:
            glass(c, 1580, 180, 820, 150, ease(p3 * 3), ICE)
            text(c, "1 km every second →", 1630, 245, 38, WHITE, ease(p3 * 3), N, "l")
            text(c, fmt(count(p3, 1270000)) + " years", 1630, 305, 50, ICE, ease(p3 * 3), B, "l")
    return img, draw

PLANETS = [("Mercury", 0.39), ("Venus", 0.72), ("Earth", 1.0), ("Mars", 1.52), ("Jupiter", 5.2), ("Saturn", 9.54), ("Uranus", 19.2), ("Neptune", 30.1)]
def sc_scale(seg, t, u):
    img = space(t, "teal", 0.5, 0.35)
    # zoom: px per cm — 1 cm big, then 30 cm ruler, then 2.69 km
    z1 = 520.0; z2 = 62.0; z3 = 2050 / 268770.0
    a1, a2, a3 = lt(seg, t, 2), lt(seg, t, 3), lt(seg, t, 4)
    lz = math.log(z1)
    if a1 > 0: lz = math.log(z1) + (math.log(z2) - math.log(z1)) * eio(a1 / 2.5)
    if a2 > 0: lz = math.log(z2) + (math.log(z3) - math.log(z2)) * eio(a2 / 3.2)
    z = math.exp(lz); x0 = 260; y = 700
    sun_disc(img, x0, y, max(10, min(70, z * 0.12)), t)
    pr = x0 + 268770 * z
    if pr < W + 100:
        glow(img, pr, y, 60, (1, 0.3, 0.2), 0.7); glow(img, pr, y, 14, (1, 0.8, 0.7), 1)
    def draw(c):
        intro = clamp(u / 1.2)
        text(c, "SHRINK THE UNIVERSE", W / 2, 260, 60, WHITE, ease(intro * 2) * (1 - ease((a1 - 1) / 1)), B)
        # ruler
        rl = min(W - x0 - 80, 32 * z)
        c.set_source_rgba(1, 1, 1, 0.5); c.set_line_width(3); c.move_to(x0, y + 120); c.line_to(x0 + rl, y + 120); c.stroke()
        step = 1 if z > 200 else (5 if z > 30 else None)
        if step:
            cm = 0
            while cm * z <= rl + 1:
                c.move_to(x0 + cm * z, y + 120); c.line_to(x0 + cm * z, y + (90 if cm % (step * 2) == 0 else 104)); c.stroke()
                if z > 200 or cm % 10 == 0: text(c, f"{cm} cm", x0 + cm * z, y + 170, 28, GREY, 0.8, N)
                cm += step
        for name, au in PLANETS:
            px = x0 + au * z
            if px > W + 50 or (z < 3 and name != "Neptune"): continue
            col = ICE if name == "Earth" else ((0.9, 0.8, 0.6) if name != "Neptune" else (0.45, 0.7, 1.0))
            vis = 1.0 if name in ("Earth", "Neptune") else ease((a1 - 0.8) / 1.0)
            if name == "Earth" or vis > 0:
                c.set_source_rgba(*col, max(vis, 1.0 if name == "Earth" else 0)); c.arc(px, y, 9 if name == "Earth" else 7, 0, 2 * math.pi); c.fill()
                if z > 30 and (vis > 0 or name == "Earth") and (name in ("Earth", "Neptune", "Jupiter", "Saturn") or z > 200):
                    text(c, name, px, y - 40 - (30 if name in ("Mercury", "Mars") else 0), 30, col, vis if name != "Earth" else 1, B)
        pb = ease((lt(seg, t, 1) - 0.4) / 1)
        if z > 200 and pb > 0:
            text(c, "Earth → Sun = 1 cm", x0 + 0.5 * z, y - 160, 54, GOLD, pb, B, stroke=5)
            text(c, "about the width of a fingernail", x0 + 0.5 * z, y - 110, 32, GREY, pb, N)
        if 30 < z < 200 and a1 > 1.2 and a2 < 0:
            text(c, "Neptune: 30 cm — a school ruler", W / 2, 420, 56, (0.55, 0.78, 1.0), ease((a1 - 1.2) / 0.8), B, stroke=5)
        if a2 > 0:
            q = clamp(a2 / 3.4)
            text(c, f"{2.69 * eio(q):.2f} km", W / 2, 470, 120, CORAL, ease(a2 / 0.8), B, stroke=8)
            text(c, "to Proxima Centauri, on the same scale", W / 2, 540, 38, GREY, ease((a2 - 0.5) / 0.8), N)
            if pr < W + 100: text(c, "PROXIMA", pr, y - 50, 32, CORAL, ease((a2 - 2.5) / 0.6), B)
            text(c, "whole solar system", x0 + 40, y + 70, 28, ICE, ease((a2 - 2.0) / 0.8) * (1 - ease((a3 - 1) / 1)), N, "l")
        if a3 > 0:
            text(c, "…and in between: almost nothing", W / 2, 1040, 54, WHITE, ease(a3 / 0.8), B)
    return img, draw

def sc_proxima(seg, t, u):
    src = photo("potw1343a.tif", 604)
    img = blurred_bg(src, t, 0.5)
    img = img * 0.7 + space(t, "red", 0.5, 0.3) * 0.5
    framed(img, src, 820, 690, 840, u, 0.06, 12)
    def draw(c):
        text(c, "Proxima Centauri seen by Hubble", 820, 1170, 34, WHITE, 0.95, B)
        text(c, "ESA/Hubble & NASA", 820, 1215, 26, GREY, 0.8, N)
        items = [(0, 0.4, "Too faint for the naked eye", "even on a perfect night"), (1, 0.2, "Red dwarf", "≈ 1/8 of the Sun's mass")]
        for k, (li, d, h1, h2) in enumerate(items):
            p = ease((lt(seg, t, li) - (2.6 if li == 0 else d)) / 0.7)
            glass(c, 1450, 330 + k * 300, 940, 230, p, CORAL)
            text(c, h1, 1500, 430 + k * 300, 52, WHITE, p, B, "l")
            text(c, h2, 1500, 495 + k * 300, 36, CORAL, p, N, "l")
        p = ease((lt(seg, t, 1) - 1.6) / 1)
        if p > 0:
            # size comparison: Sun vs Proxima (0.15 R_sun)
            c.set_source_rgba(*GOLD, 0.25 * p); c.arc(1700, 1120 - 70, 90, 0, 2 * math.pi); c.fill()
            c.set_source_rgba(*GOLD, p); c.set_line_width(3); c.arc(1700, 1050, 90, 0, 2 * math.pi); c.stroke()
            c.set_source_rgba(*CORAL, p); c.arc(1940, 1127, 13, 0, 2 * math.pi); c.fill()
            text(c, "Sun", 1700, 1060, 30, GOLD, p, B); text(c, "Proxima (size)", 2040, 1137, 28, CORAL, p, N, "l")
    return img, draw

def sc_astronomer(seg, t, u):
    src = photo("astronomer-woman-desert-telescope-alpha-centauri.jpg")
    img = cam(src, 0.5, 0.42, 1.0 + 0.07 * eio(u / 9), 0, -40 * eio(u / 9), 0)
    p = ease((u - 4.6) / 0.8)
    if p > 0:
        al = photo("GSFC_20171208_Archive_e000214.jpg", 1280)
        framed(img, al, 1900, 640, int(900), u - 4.6, 0.05, 6, p)
    def draw(c):
        letterbox(c, 1)
        text(c, "AI-generated image (fictional person)", 70, LB + 56, 26, GREY, 0.75, N, "l")
        if p > 0:
            text(c, "Alpha Centauri A & B · Hubble", 1900, 1000, 34, WHITE, p, B)
            text(c, "ESA/Hubble & NASA", 1900, 1042, 26, GREY, 0.8 * p, N)
    return img, draw

def recap_painter(items, col, haze):
    def sc(seg, t, u):
        img = space(t, haze, 0.6, 0.45)
        def draw(c):
            p0 = ease(u / 0.5)
            tag(c, "RECAP", 220, 250, col, p0)
            n = len(items); wbox = 2120 // n - 40
            for k, (big, small) in enumerate(items):
                p = back((u - 0.25 - 0.45 * k) / 0.6) if u > 0.25 + 0.45 * k else 0
                x = 220 + k * (wbox + 40); glass(c, x, 420, wbox, 460, min(1, p), col)
                size = 110 if len(big) < 9 else (88 if len(big) < 12 else 70)
                text(c, big, x + wbox / 2, 660, size, col, min(1, p), B)
                text(c, small, x + wbox / 2, 760, 40, WHITE, min(1, p), N)
        return img, draw
    return sc

def sc_car(seg, t, u):
    src = photo("GSFC_20171208_Archive_e001386.jpg", 2000)
    img = space(t, "teal", 0.4, 0.3)
    sc = 0.80 * (1 + 0.03 * eio(u / 12)); ang = u * 0.25
    M = cv2.getRotationMatrix2D((1000, 1000), ang, sc); M[0, 2] += -180 - 1000; M[1, 2] += 700 - 1000
    e = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    d = np.sqrt((XX + 180) ** 2 + (YY - 700) ** 2); rr = 1000 * sc * 0.965
    m = np.clip((rr - d) / 3, 0, 1)[..., None]
    img = img * (1 - m) + e * m
    img += (np.exp(-((d - rr) / 18) ** 2) * 0.35)[..., None] * np.array([1.0, 0.75, 0.45], np.float32)
    glow(img, 2380, 690, 70, (1, 0.3, 0.2), 0.7); glow(img, 2380, 690, 14, (1, 0.8, 0.7), 1)
    def draw(c):
        c.set_dash([4, 16]); c.set_source_rgba(1, 1, 1, 0.45); c.set_line_width(4); c.move_to(820, 690); c.line_to(2340, 690); c.stroke(); c.set_dash([])
        text(c, "PROXIMA", 2380, 780, 30, CORAL, 1, B)
        draw_car(c, 860 + 6 * eio(u / 20), 684, 1.4, CORAL, 1)
        tag(c, "100 km/h", 800, 430, CORAL, ease(u / 0.6), 34)
        p = ease((lt(seg, t, 1)) / 0.5)
        for k, s in enumerate(["NO STOPS", "NO SLEEP", "NO TRAFFIC"]):
            pk = ease((lt(seg, t, 1) - 0.55 * k) / 0.4)
            text(c, s, 1300 + k * 400, 470, 44, WHITE, pk * (1 - ease((lt(seg, t, 3) - 0.3) / 0.5)), B)
        ps = lt(seg, t, 2)
        if ps > 0 and lt(seg, t, 3) < 0.3:
            for k in range(5):
                q = ease((ps - 0.15 * k) / 0.4) * (1 - ease((lt(seg, t, 3) - 0.0) / 0.3))
                c.set_source_rgba(*GOLD, 0.9 * q); c.arc(900 + k * 60, 600 - 20 * math.sin(ps * 3 + k), 16, 0, 2 * math.pi); c.fill()
            text(c, "+ snacks", 1300, 610, 50, GOLD, ease(ps / 0.4) * (1 - ease(lt(seg, t, 3) / 0.3)), B, "l")
        p2 = clamp(lt(seg, t, 3) / 2.6)
        if p2 > 0:
            text(c, fmt(count(p2, 46000000)), 1560, 560, 150, CORAL, ease(p2 * 4), B, stroke=8)
            text(c, "YEARS", 1560, 640, 60, WHITE, ease(p2 * 4), B)
        text(c, "Earth: NASA (Blue Marble, Suomi NPP)", W - 70, 90, 26, GREY, 0.8, N, "r")
    return img, draw

def sc_timeline(seg, t, u):
    img = space(t, "teal", 0.4, 0.35)
    def draw(c):
        x0, x1, y = 260, 2300, 760
        p = eout(u / 1.6)
        c.set_source_rgba(1, 1, 1, 0.8); c.set_line_width(6); c.move_to(x0, y); c.line_to(x0 + (x1 - x0) * p, y); c.stroke()
        text(c, "46 million years ago", x0, y + 80, 36, CORAL, ease(u / 0.6), B, "l")
        text(c, "you set off", x0, y + 128, 30, GREY, ease(u / 0.6), N, "l")
        text(c, "today", x1, y + 80, 36, WHITE, ease((u - 1.2) / 0.6), B, "r")
        hx = x1 - (x1 - x0) * 0.3 / 46
        q = ease((u - 1.8) / 0.6)
        c.set_source_rgba(*MINT, q); c.rectangle(hx, y - 22, x1 - hx, 44); c.fill()
        callout(c, hx + 4, y - 30, hx - 260, y - 230, clamp((u - 2.0) / 0.8), MINT, q)
        text(c, "all of Homo sapiens", hx - 270, y - 290, 40, MINT, q, B, "r")
        text(c, "≈ the last 0.3 million years", hx - 270, y - 245, 30, GREY, q, N, "r")
        text(c, "NO HUMANS AT ALL", W / 2 - 200, 470, 74, WHITE, ease((u - 0.3) / 0.6) * 0.95, B, stroke=6)
    return img, draw

def sc_plane(seg, t, u):
    img = space(t, "violet", 1.6, 0.4, 1.0, 0.1)
    def draw(c):
        x = 520 + 30 * math.sin(u * 0.6); y = 640 + 12 * math.sin(u * 0.9)
        for k in range(14):  # speed streaks
            sx = (W - ((u * 900 + k * 260) % (W + 400))); sy = 200 + (k * 97) % 1000
            c.set_source_rgba(1, 1, 1, 0.12); c.set_line_width(2); c.move_to(sx, sy); c.line_to(sx + 220, sy); c.stroke()
        draw_plane(c, x, y, 3.2, (0.9, 0.92, 1.0), 1)
        tag(c, "900 km/h", 300, 330, ICE, ease(u / 0.6), 34)
        p = clamp(lt(seg, t, 1) / 2.2)
        if p > 0:
            text(c, fmt(count(p, 5100000)), 1650, 600, 150, ICE, ease(p * 4), B, stroke=8)
            text(c, "YEARS", 1650, 680, 60, WHITE, ease(p * 4), B)
        p2 = lt(seg, t, 2)
        if p2 > 0:
            text(c, fmt(count(clamp(p2 / 3), 200000)) + " generations", 1650, 820, 62, GOLD, ease(p2 / 0.6), B)
            # grid of tiny passengers filling
            n = int(260 * eout(p2 / 3.5))
            for k in range(n):
                gx = 1100 + (k % 52) * 21; gy = 880 + (k // 52) * 30
                c.set_source_rgba(*GOLD, 0.75); c.arc(gx, gy, 5, 0, 2 * math.pi); c.fill(); c.rectangle(gx - 4, gy + 7, 8, 11); c.fill()
            text(c, "born and buried on board", 1650, 1060, 34, GREY, ease((p2 - 1) / 0.6), N)
    return img, draw

def sc_light(seg, t, u):
    img = space(t, "gold", 0.5, 0.4)
    a1 = lt(seg, t, 1); ph = 0 if a1 < 0 else 1
    # phase 0: Sun -> Earth 8 min; phase 1: Proxima -> Earth 4 y 3 m
    if ph == 0:
        sun_disc(img, 380, 650, 150, t)
        glow(img, 2150, 650, 30, (0.5, 0.75, 1.0), 0.8)
    else:
        glow(img, 2250, 650, 90, (1, 0.3, 0.2), 0.7); glow(img, 2250, 650, 18, (1, 0.8, 0.7), 1)
        glow(img, 330, 650, 34, (0.5, 0.75, 1.0), 0.8)
    def draw(c):
        if ph == 0:
            p = clamp(u / 3.0)
            c.set_source_rgba(*GOLD, 0.8); c.set_line_width(6); c.move_to(560, 650); c.line_to(560 + (2110 - 560) * eio(p), 650); c.stroke()
            glow_c = 560 + (2110 - 560) * eio(p); c.set_source_rgba(1, 1, 0.85, 1); c.arc(glow_c, 650, 12, 0, 2 * math.pi); c.fill()
            text(c, "EARTH", 2150, 740, 34, ICE, 1, B); text(c, "SUN", 380, 870, 36, GOLD, 1, B)
            text(c, f"{8.3 * eio(p):.1f} minutes", W / 2 + 100, 560, 96, GOLD, ease(u / 0.5), B, stroke=6)
        else:
            p = clamp(a1 / 4.0)
            c.set_source_rgba(*CORAL, 0.8); c.set_line_width(6); c.move_to(2200, 650); c.line_to(2200 - (2200 - 380) * eio(p), 650); c.stroke()
            xx = 2200 - (2200 - 380) * eio(p); c.set_source_rgba(1, 0.9, 0.8, 1); c.arc(xx, 650, 12, 0, 2 * math.pi); c.fill()
            text(c, "EARTH", 330, 740, 34, ICE, 1, B); text(c, "PROXIMA", 2250, 790, 34, CORAL, 1, B)
            months = 51 * eio(p)
            text(c, f"{int(months // 12)} years {int(months % 12)} months", W / 2, 560, 96, CORAL, ease(a1 / 0.5), B, stroke=6)
            text(c, "the fastest thing in the universe", W / 2, 470 - 40, 36, GREY, ease(a1 / 0.6), N)
            a2 = lt(seg, t, 2)
            if a2 > 0:
                glass(c, 760, 860, 1040, 170, ease(a2 / 0.6), CORAL)
                text(c, "Every picture of Proxima is", 1280, 930, 42, WHITE, ease(a2 / 0.6), N)
                text(c, "more than 4 years old", 1280, 995, 52, CORAL, ease(a2 / 0.6), B)
    return img, draw

def sc_voyager(seg, t, u):
    a2 = lt(seg, t, 2)
    if a2 < 0:
        src = photo("PIA17462.jpg", int(W * 1.3))
        img = cam(src, 0.62, 0.40, 1.0 + 0.07 * eio(u / 14), 0, -90 * eio(u / 14), 0)
    else:
        src = photo("PIA26353.jpg", 1920)
        img = blurred_bg(src, t, 0.45)
        framed(img, src, W / 2, 690, 1800, a2, 0.05, 10)
    def draw(c):
        if a2 < 0:
            letterbox(c, 1)
            text(c, "Artist's concept · NASA/JPL-Caltech", W - 70, LB + 56, 26, GREY, 0.8, N, "r")
            p = ease((u - 0.8) / 0.8) * (1 - ease((lt(seg, t, 1) - 0.2) / 0.5))
            text(c, "VOYAGER 1", 300, 640, 120, WHITE, p, B, "l", stroke=6)
            text(c, "launched September 1977", 306, 720, 44, GOLD, p, N, "l")
            p1 = lt(seg, t, 1)
            if p1 > 0:
                for k, (nm, d) in enumerate([("JUPITER · 1979", 0.3), ("SATURN · 1980", 1.3), ("… AND BEYOND", 2.4)]):
                    tag(c, nm, 300, 560 + k * 110, GOLD if k < 2 else ICE, ease((p1 - d) / 0.5), 38)
            p3 = lt(seg, t, 3)
        else:
            text(c, "Artist's concept · NASA/JPL-Caltech", W - 70, 90, 26, GREY, 0.8, N, "r")
            p = clamp(a2 / 2.4)
            glass(c, 300, 1040, 1960, 150, ease(a2 / 0.5), ICE)
            text(c, fmt(count(p, 61155)) + " km/h", W / 2, 1140, 84, ICE, ease(a2 / 0.5), B)
            a3 = lt(seg, t, 3)
            if a3 > 0:
                tag(c, "GOLDEN RECORD: sounds & pictures of Earth", 330, 250, GOLD, ease(a3 / 0.6), 40)
    return img, draw

def sc_lightday(seg, t, u):
    img = space(t, "violet", 0.5, 0.4)
    glow(img, 330, 700, 34, (0.5, 0.75, 1.0), 0.9)
    def draw(c):
        text(c, "EARTH", 330, 800, 34, ICE, 1, B)
        draw_probe(c, 2250, 690, 1.6, ICE, 1)
        text(c, "VOYAGER 1", 2260, 800, 34, ICE, 1, B)
        c.set_dash([6, 14]); c.set_source_rgba(1, 1, 1, 0.35); c.set_line_width(3); c.move_to(380, 700); c.line_to(2180, 700); c.stroke(); c.set_dash([])
        text(c, "THE MOST DISTANT HUMAN-MADE OBJECT", W / 2, 330, 58, WHITE, ease(u / 0.6), B)
        a1 = lt(seg, t, 1)
        if a1 > 0:
            tag(c, "18 NOV 2026", W / 2 - 170, 400, GOLD, ease(a1 / 0.5), 38)
            text(c, "1 LIGHT-DAY", W / 2, 640, 110, GOLD, ease((a1 - 0.6) / 0.6), B, stroke=6)
            text(c, "≈ 25.9 billion km", W / 2, 780, 46, GREY, ease((a1 - 1.0) / 0.6), N)
        a2 = lt(seg, t, 2)
        if a2 > 0:
            p = clamp(a2 / 3.4)
            x = 380 + (2180 - 380) * p
            for k in range(4):
                c.set_source_rgba(*MINT, 0.9 - k * 0.2); c.set_line_width(4)
                c.arc(x - k * 30, 700, 22 + k * 10, -0.6, 0.6); c.stroke()
            # clock
            cx, cy = W / 2, 990
            c.set_source_rgba(1, 1, 1, 0.85); c.set_line_width(4); c.arc(cx, cy, 80, 0, 2 * math.pi); c.stroke()
            ang = -math.pi / 2 + 2 * math.pi * p
            c.move_to(cx, cy); c.line_to(cx + 64 * math.cos(ang), cy + 64 * math.sin(ang)); c.stroke()
            text(c, f"{24 * p:.0f} h", cx + 130, cy + 20, 60, MINT, 1, B, "l")
            text(c, "radio signal travel time", cx - 130, cy + 18, 34, GREY, 1, N, "r")
    return img, draw

def sc_lightbar(seg, t, u):
    img = space(t, "red", 0.5, 0.35)
    def draw(c):
        # 1,549 light-days to Proxima = cells
        x0, y0, cols, cw = 230, 330, 86, 24
        n = int(1549 * eout(clamp(u / 3.2)))
        for k in range(n):
            gx = x0 + (k % cols) * cw; gy = y0 + (k // cols) * cw
            if k == 0:
                c.set_source_rgba(*GOLD, 1); c.rectangle(gx, gy, cw - 4, cw - 4); c.fill()
            else:
                c.set_source_rgba(*CORAL, 0.35); c.rectangle(gx, gy, cw - 5, cw - 5); c.fill()
        text(c, "1 square = 1 light-day (Voyager so far)", x0, y0 - 50, 36, GOLD, ease(u / 0.6), B, "l")
        text(c, f"{fmt(n)} light-days to Proxima", x0 + cols * cw, y0 - 50, 36, CORAL, ease(u / 0.6), B, "r")
        a1 = lt(seg, t, 1)
        if a1 > 0:
            glass(c, 620, 900, 1320, 240, ease(a1 / 0.5), ICE)
            text(c, "More than " + fmt(count(clamp(a1 / 2.6), 73000)) + " years", W / 2 + 10, 1010, 86, ICE, ease(a1 / 0.5), B)
            text(c, "at Voyager 1's speed", W / 2, 1080, 38, GREY, ease(a1 / 0.5), N)
        a2 = lt(seg, t, 2)
        if a2 > 0:
            tag(c, "…and it isn't even heading that way", 760, 220, CORAL, ease(a2 / 0.5), 40)
    return img, draw

def sc_parker_launch(seg, t, u):
    src = photo("NHQ201808120017.jpg", 1920)
    img = blurred_bg(src, t, 0.5)
    framed(img, src, W / 2, 700, 1440, u, 0.06, 10)
    def draw(c):
        text(c, "Parker Solar Probe launch · Aug 12, 2018 · NASA/Bill Ingalls", W - 70, 90, 28, GREY, 0.9, N, "r")
        tag(c, "FASTEST HUMAN-MADE OBJECT", 220, 200, GOLD, ease((u - 0.6) / 0.6), 40)
        a1 = lt(seg, t, 1)
        if a1 > 0: tag(c, "MISSION: TOUCH THE SUN", 220, 300, CORAL, ease(a1 / 0.6), 40)
    return img, draw

def sc_parker_orbit(seg, t, u):
    img = space(t, "gold", 0.4, 0.4)
    cx, cy = 820, 720
    sun_disc(img, cx, cy, 150, t)
    def draw(c):
        a, b = 1300, 640   # ellipse with the Sun at the left focus
        fc = math.sqrt(a * a - b * b); ox = cx + fc
        c.set_source_rgba(1, 1, 1, 0.35); c.set_line_width(4)
        for i in range(181):
            th = 2 * math.pi * i / 180; (c.move_to if i == 0 else c.line_to)(ox + a * math.cos(th), cy + b * math.sin(th))
        c.stroke()
        ph = clamp(u / 7.0); ang = math.pi * (0.64 + 0.72 * eio(ph))
        px, py = ox + a * math.cos(ang), cy + b * math.sin(ang)
        for k in range(18):
            a2 = ang - k * 0.012; c.set_source_rgba(*GOLD, 0.9 - k * 0.05)
            c.arc(ox + a * math.cos(a2), cy + b * math.sin(a2), 10 - k * 0.45, 0, 2 * math.pi); c.fill()
        text(c, "PARKER", px, py - 40, 34, GOLD, 1, B)
        p = ease((u - 0.8) / 0.8)
        callout(c, ox - a - 10, cy, 1380, 640, clamp((u - 0.8) / 1.2), CORAL, p)
        text(c, "6.1 million km above the surface", 1420, 640, 58, CORAL, p, B, "l")
        text(c, "Christmas Eve 2024 · closest pass ever", 1420, 700, 36, GREY, p, N, "l")
        a1 = lt(seg, t, 1)
        if a1 > 0:
            glass(c, 1180, 960, 1180, 220, ease(a1 / 0.5), GOLD)
            text(c, fmt(count(clamp(a1 / 2.6), 692000)) + " km/h", 1770, 1090, 100, GOLD, ease(a1 / 0.5), B)
            a2 = lt(seg, t, 2)
            if a2 > 0: text(c, "≈ " + fmt(count(clamp(a2 / 1.6), 190)) + " km every second", 1770, 1150, 40, WHITE, ease(a2 / 0.5), N)
        text(c, "Diagram, not to scale", W - 70, 90, 26, GREY, 0.8, N, "r")
    return img, draw

def sc_istanbul(seg, t, u):
    img = space(t, "teal", 0.4, 0.3)
    def draw(c):
        ix, iy, nx, ny = 2050, 640, 520, 640
        c.set_source_rgba(1, 1, 1, 0.3); c.set_line_width(4)
        c.move_to(ix, iy); c.curve_to(1700, 260, 870, 260, nx, ny); c.stroke()
        for (x, y, nm) in ((ix, iy, "ISTANBUL"), (nx, ny, "NEW YORK")):
            c.set_source_rgba(*GOLD, 1); c.arc(x, y, 14, 0, 2 * math.pi); c.fill(); text(c, nm, x, y + 70, 40, WHITE, 1, B)
        p = clamp(u / 2.4); q = eio(p)
        # cubic bezier point
        def bz(s):
            P = [(ix, iy), (1700, 260), (870, 260), (nx, ny)]
            return tuple((1 - s) ** 3 * P[0][d] + 3 * (1 - s) ** 2 * s * P[1][d] + 3 * (1 - s) * s * s * P[2][d] + s ** 3 * P[3][d] for d in range(2))
        x, y = bz(q); c.set_source_rgba(1, 0.95, 0.7, 1); c.arc(x, y, 12, 0, 2 * math.pi); c.fill()
        text(c, f"≈ {42 * q:.0f} seconds", W / 2 + 15, 520, 96, GOLD, ease(u / 0.5) * (1 - ease((lt(seg, t, 1) - 0.2) / 0.5)), B, stroke=6)
        a1 = lt(seg, t, 1)
        if a1 > 0:
            text(c, fmt(count(clamp(a1 / 2.4), 6600)) + " years", W / 2, 520, 120, GOLD, ease(a1 / 0.5), B, stroke=7)
            text(c, "to Proxima at Parker's top speed", W / 2, 590, 38, GREY, ease(a1 / 0.6), N)
        a2 = lt(seg, t, 2)
        if a2 > 0:
            x0 = 520; sc = 1500 / 6600
            for k, (lab, yrs, col) in enumerate([("Parker to Proxima", 6600, GOLD), ("All of written history", 5000, MINT)]):
                pp = eout(clamp((a2 - 0.3 * k) / 1.0))
                c.set_source_rgba(*col, 0.85); rrect(c, x0, 880 + k * 150, max(8, yrs * sc * pp), 90, 14); c.fill()
                text(c, lab + (" ≈ 5,000 yrs" if k else " ≈ 6,600 yrs"), x0 + 20, 860 + k * 150, 34, col, pp, B, "l")
    return img, draw

def sc_rocket(seg, t, u):
    img = space(t, "violet", 0.5, 0.35)
    def draw(c):
        a1 = lt(seg, t, 1)
        # left: falling toward the Sun vs climbing out
        text(c, "FALLING IN: FAST", 1775, 230, 50, GOLD, ease(u / 0.5), B)
        text(c, "CLIMBING OUT: SLOWS DOWN", 1775, 300, 40, CORAL, ease((u - 1.2) / 0.6), B)
        # rocket with growing tank
        k = 1 + 2.0 * eio(clamp(a1 / 3.0)) if a1 > 0 else 1
        x, yb = 560, 1180; th = 200 * k; tw = 100 + 24 * (k - 1)
        c.set_source_rgba(*CORAL, 0.95); rrect(c, x - tw / 2, yb - th, tw, th, 12); c.fill()
        text(c, "FUEL", x, yb - th / 2 + 14, 36, (0.15, 0.05, 0.05), 1, B, shadow=False)
        c.set_source_rgba(0.85, 0.88, 0.95, 1); c.rectangle(x - 50, yb - th - 140, 100, 140); c.fill()
        c.set_source_rgba(*ICE, 1); c.move_to(x, yb - th - 240); c.line_to(x + 50, yb - th - 140); c.line_to(x - 50, yb - th - 140); c.close_path(); c.fill()
        for sg in (-1, 1):
            c.move_to(x + sg * tw / 2, yb - 80); c.line_to(x + sg * (tw / 2 + 50), yb); c.line_to(x + sg * tw / 2, yb); c.close_path(); c.fill()
        fl = 0.8 + 0.2 * math.sin(u * 30)
        c.set_source_rgba(1, 0.75, 0.3, 0.9); c.move_to(x - 36, yb); c.line_to(x, yb + 110 * fl); c.line_to(x + 36, yb); c.close_path(); c.fill()
        # exponential curve
        if a1 > 0:
            gx, gy, gw, gh = 1250, 1120, 1050, 640
            c.set_source_rgba(1, 1, 1, 0.6); c.set_line_width(3); c.move_to(gx, gy - gh); c.line_to(gx, gy); c.line_to(gx + gw, gy); c.stroke()
            text(c, "speed →", gx + gw, gy + 50, 32, GREY, 1, N, "r"); text(c, "fuel needed", gx - 20, gy - gh - 20, 32, GREY, 1, N, "l")
            p = eout(clamp(a1 / 3.0)); c.set_source_rgba(*CORAL, 1); c.set_line_width(7)
            for i in range(0, int(100 * p) + 1):
                s = i / 100; xx = gx + gw * s; yy = gy - gh * (math.exp(4 * s) - 1) / (math.e ** 4 - 1)
                (c.move_to if i == 0 else c.line_to)(xx, yy)
            c.stroke()
            text(c, "…and the fuel has to be carried too", gx + gw / 2, gy - gh - 70, 44, WHITE, ease((a1 - 1.6) / 0.6), B)
    return img, draw

def sc_engineer(seg, t, u):
    src = photo("engineer-cleanroom-light-sail-chip.jpg")
    img = cam(src, 0.55, 0.45, 1.0 + 0.08 * eio(u / 11), 0, 0, 0)
    def draw(c):
        letterbox(c, 1)
        text(c, "AI-generated image (fictional person)", 70, LB + 56, 26, GREY, 0.75, N, "l")
        a1 = lt(seg, t, 1)
        if a1 > 0:
            tag(c, "BREAKTHROUGH STARSHOT · 2016 proposal", 120, H - LB - 220, GOLD, ease(a1 / 0.6), 40)
        a2 = lt(seg, t, 2)
        if a2 > 0:
            tag(c, "probes of just a few grams", 120, H - LB - 110, MINT, ease(a2 / 0.6), 40)
        if u < 2.5:
            text(c, "NO FUEL?", 300, 560, 120, WHITE, ease((u - 0.3) / 0.5) * (1 - ease((u - 2.2) / 0.3)), B, "l", stroke=7)
    return img, draw

def sc_laser(seg, t, u):
    img = space(t, "red", 0.6, 0.35)
    # Earth limb at the bottom
    ex, ey, er = W / 2, H + 2300, 2650
    d = np.sqrt((XX - ex) ** 2 + (YY - ey) ** 2)
    m = np.clip((er - d) / 3, 0, 1)[..., None]
    earth = np.stack([0.30 + 0 * d, 0.16 + 0 * d, 0.06 + 0 * d], -1)
    img = img * (1 - m) + earth * m
    img += (np.exp(-((d - er) / 22) ** 2) * 0.6)[..., None] * np.array([1.0, 0.7, 0.35], np.float32)
    a0b, a1, a2, a3 = lt(seg, t, 1), lt(seg, t, 2), lt(seg, t, 3), lt(seg, t, 4)
    sy = 760 - (0 if a1 < 0 else 560 * eio(clamp((a1 - 1.0) / 6)))
    def draw(c):
        # sail
        draw_sail(c, W / 2, sy, 2.4, GOLD, 1)
        text(c, "sail: a few metres wide", W / 2 + 170, sy + 10, 34, GOLD, ease(u / 0.6) * (1 - ease((a3 - 0.2) / 0.5)), B, "l")
        if a0b > 0 and a1 < 0.3:
            q = ease(a0b / 0.5) * (1 - ease(a1 / 0.3))
            for k, w in enumerate(["NO ENGINE", "NO FUEL TANK", "JUST A SAIL + A CHIP"]):
                text(c, w, 330, 330 + k * 90, 56, GOLD if k == 2 else WHITE, ease((a0b - 0.6 * k) / 0.4) * q, B, "l", stroke=5)
        if a1 > 0:
            for k in range(-9, 10):
                bx = W / 2 + k * 110; by = ey - math.sqrt(er * er - (k * 110) ** 2)
                p = ease((a1 - 0.2 - abs(k) * 0.04) / 0.5)
                c.set_source_rgba(0.6, 0.85, 1.0, 1); c.rectangle(bx - 14, by - 26, 28, 26); c.fill()
                g = cairo.LinearGradient(bx, by, W / 2, sy + 90); g.add_color_stop_rgba(0, 0.4, 0.8, 1, 0.55 * p); g.add_color_stop_rgba(1, 0.6, 0.9, 1, 0.12 * p)
                c.set_source(g); c.set_line_width(5); c.move_to(bx, by - 26); c.line_to(W / 2 + k * 6, sy + 90); c.stroke()
            text(c, "LASER ARRAY ≈ 100 GW", W / 2, 1360, 48, ICE, ease(a1 / 0.6), B)
        if a2 > 0:
            p = clamp(a2 / 3.4)
            cx, cy = 2120, 520
            c.set_source_rgba(1, 1, 1, 0.25); c.set_line_width(26); c.arc(cx, cy, 190, math.pi * 0.75, math.pi * 2.25); c.stroke()
            c.set_source_rgba(*GOLD, 1); c.arc(cx, cy, 190, math.pi * 0.75, math.pi * (0.75 + 1.5 * eio(p))); c.stroke()
            text(c, f"{20 * eio(p):.0f}%", cx, cy + 30, 110, GOLD, 1, B)
            text(c, "of light speed", cx, cy + 100, 34, WHITE, 1, N)
            text(c, f"in ≈ {4 * eio(p):.1f} min", cx, cy + 280, 52, ICE, 1, B)
        if a3 > 0:
            mx = 300 + 1900 * eio(clamp(a3 / 2.2)); c.set_source_rgba(0.85, 0.85, 0.9, 1)
            text(c, "past the Moon in ≈ 6 s", 420, 360, 54, WHITE, ease(a3 / 0.5), B, "l")
            c.arc(340, 470, 40, 0, 2 * math.pi); c.fill()
    return img, draw

def sc_trip20(seg, t, u):
    img = space(t, "gold", 0.8, 0.45)
    glow(img, 2320, 640, 70, (1, 0.3, 0.2), 0.7); glow(img, 2320, 640, 15, (1, 0.8, 0.7), 1)
    glow(img, 240, 640, 30, (0.5, 0.75, 1.0), 0.9)
    def draw(c):
        x0, x1, y = 240, 2320, 640
        p = eio(clamp(u / 3.0))
        c.set_source_rgba(*GOLD, 0.9); c.set_line_width(6); c.move_to(x0 + 40, y); c.line_to(x0 + 40 + (x1 - x0 - 80) * p, y); c.stroke()
        draw_sail(c, x0 + 40 + (x1 - x0 - 80) * p, y, 0.9, GOLD, 1)
        text(c, f"{20 * p:.0f} years", W / 2, 520, 120, GOLD, ease(u / 0.5), B, stroke=7)
        text(c, "EARTH", x0, y + 90, 32, ICE, 1, B); text(c, "PROXIMA", x1, y + 90, 32, CORAL, 1, B)
        a1 = lt(seg, t, 1)
        if a1 > 0:
            q = eio(clamp(a1 / 2.6)); c.set_source_rgba(*MINT, 0.9); c.set_line_width(4); c.set_dash([14, 10])
            c.move_to(x1 - 40, y + 30); c.line_to(x1 - 40 - (x1 - x0 - 80) * q, y + 30); c.stroke(); c.set_dash([])
            text(c, "+ 4.2 years for the photos to come home", W / 2, 800, 48, MINT, ease(a1 / 0.5), B)
        a2 = lt(seg, t, 2)
        if a2 > 0:
            for k, s in enumerate(["100 GW lasers", "ultra-thin sail", "60,000 g launch"]):
                pk = ease((a2 - 0.6 - 0.8 * k) / 0.5)
                glass(c, 330 + k * 660, 950, 600, 150, pk, CORAL)
                text(c, s, 630 + k * 660, 1040, 44, WHITE, pk, B)
            tag(c, "NOT BUILT YET", W / 2 - 200, 220, CORAL, ease(a2 / 0.5), 44)
    return img, draw

def sc_planet(seg, t, u):
    img = space(t, "red", 0.3, 0.35)
    glow(img, -60, 380, 520, (1, 0.35, 0.18), 0.55); glow(img, 40, 420, 140, (1, 0.7, 0.5), 0.8)
    pr = 470 + 30 * eio(u / 30)
    planet(img, 1480, 760, pr, t)
    def draw(c):
        text(c, "Illustration · not a real photo", W - 70, 90, 26, GREY, 0.8, N, "r")
        a1 = lt(seg, t, 1)
        text(c, "PROXIMA b", 1480, 200, 90, WHITE, ease((a1 - 1.6) / 0.6), B, stroke=5)
        if a1 > 0: tag(c, "FOUND 2016", 1330, 1310, GOLD, ease((a1 - 0.3) / 0.5), 36)
        items = [(2, 0.2, "≥ 1.3×", "Earth's mass"), (2, 2.2, "≈ 11 days", "one year"), (3, 0.3, "closer than", "Mercury to the Sun"), (4, 0.3, "liquid water?", "habitable zone")]
        for k, (li, d, big, small) in enumerate(items):
            p = ease((lt(seg, t, li) - d) / 0.6)
            x = 2060 if k % 2 == 0 else 90; y = 330 + (k // 2) * 360
            if k == 1: x = 2060; y = 690
            if k == 2: x = 90; y = 760
            if k == 3: x = 2060; y = 1050 - 0
            glass(c, x, y if k != 3 else 1040 - 300 + 0, 420, 200, p, CORAL if k != 3 else MINT)
            yy = y if k != 3 else 740
            text(c, big, x + 210, yy + 95, 60, CORAL if k != 3 else MINT, p, B)
            text(c, small, x + 210, yy + 150, 32, WHITE, p, N)
    return img, draw

def sc_flare(seg, t, u):
    img = space(t, "red", 0.3, 0.35)
    fl = math.exp(-((u % 5.5) - 1.2) ** 2 / 0.3)
    glow(img, 150, 650, 560, (1, 0.3, 0.15), 0.55 + 0.6 * fl); glow(img, 150, 650, 200, (1, 0.75, 0.55), 0.9 + 0.6 * fl)
    planet(img, 1900, 700, 260, t, (-1.0, -0.05))
    def draw(c):
        r = ((u % 5.5) - 1.0) * 900
        if r > 0:
            for k in range(3):
                c.set_source_rgba(1, 0.6, 0.4, max(0, 0.5 - r / 4000) - k * 0.1); c.set_line_width(14 - k * 4)
                c.arc(150, 650, r - k * 60, -0.5, 0.5); c.stroke()
        text(c, "FLARE STAR", 420, 300, 70, CORAL, ease(u / 0.5), B, "l", stroke=5)
        text(c, "outbursts can blast the planet with radiation", 420, 370, 38, WHITE, ease((u - 0.4) / 0.5), N, "l")
        a1 = lt(seg, t, 1)
        if a1 > 0:
            for k, s in enumerate(["AIR?", "WATER?", "LIFE?"]):
                text(c, s, 1150 + k * 520, 1180, 90, WHITE, ease((a1 - 0.55 * k) / 0.4), B, stroke=6)
        text(c, "Illustration", W - 70, 90, 26, GREY, 0.8, N, "r")
    return img, draw

def sc_final(seg, t, u):
    img = space(t, "violet", 0.8, 0.45)
    def draw(c):
        for k, (big, small, col, d) in enumerate([("46,000,000", "years by car", CORAL, 0), ("73,000", "years by Voyager", ICE, 1.6), ("≈ 20", "years riding on light", GOLD, 3.4)]):
            p = back((u - d) / 0.6) if u > d else 0
            x = 220 + k * 720; glass(c, x, 440, 680, 420, min(1, p), col)
            text(c, big, x + 340, 680, 104 if k == 0 else 130, col, min(1, p), B)
            text(c, small, x + 340, 770, 40, WHITE, min(1, p), N)
    return img, draw

def sc_question(seg, t, u):
    src = photo("astronaut-saturn-cockpit.jpg", 2560)
    img = cam(src, 0.62, 0.47, 1.0 + 0.05 * eio(u / 8), 0, 0, 0) * 0.55
    def draw(c):
        letterbox(c, 1)
        text(c, "AI-generated image (fictional person)", 70, LB + 56, 26, GREY, 0.75, N, "l")
        p = ease(u / 0.6)
        text(c, "ONE-WAY TRIP TO PROXIMA b?", W / 2, 560, 100, WHITE, p, B, stroke=7)
        for k, (s, col) in enumerate([("YES", MINT), ("NO", CORAL)]):
            pk = back((u - 0.8 - 0.3 * k) / 0.5) if u > 0.8 + 0.3 * k else 0
            x = W / 2 - 420 + k * 440
            rrect(c, x, 700, 400, 170, 40); c.set_source_rgba(*col, 0.25 * min(1, pk)); c.fill_preserve()
            c.set_source_rgba(*col, min(1, pk)); c.set_line_width(5); c.stroke()
            text(c, s, x + 200, 820, 100, col, min(1, pk), B)
        text(c, "Tell me in the comments · Yorumlara yaz", W / 2, 990, 44, GREY, ease((u - 1.5) / 0.6), N)
    return img, draw

def sc_teaser(seg, t, u):
    img = space(t, "violet", 2.0 + 4 * eio(u / 8), 0.55)
    def draw(c):
        p = ease(u / 0.6)
        tag(c, "NEXT ON COSMOS TV", W / 2 - 270, 330, GOLD, p, 40)
        text(c, "How Big Is the Universe, Really?", W / 2, 600, 110, WHITE, p, B, stroke=7)
        text(c, "Evren gerçekte ne kadar büyük?", W / 2, 690, 50, GREY, p, N)
        pk = back((u - 1.6) / 0.5) if u > 1.6 else 0
        bw = 560; x = W / 2 - bw / 2
        rrect(c, x, 820, bw, 140, 70); c.set_source_rgba(0.85, 0.1, 0.12, min(1, pk)); c.fill()
        text(c, "SUBSCRIBE", W / 2, 912, 64, WHITE, min(1, pk), B, shadow=False)
        if u > 3.0:
            q = ease((u - 3.0) / 0.4); c.set_source_rgba(1, 1, 1, q)
            hx, hy = W / 2 + 200 - 30 * eio((u - 3.0) / 0.4), 930
            c.move_to(hx, hy); c.line_to(hx + 30, hy + 80); c.line_to(hx + 44, hy + 50); c.line_to(hx + 80, hy + 70); c.close_path(); c.fill()
    return img, draw

def sc_card(seg, t, u):
    ch = seg["ch"]
    img = space(t * 1.0, ["violet", "teal", "gold", "violet", "gold", "red", "red"][ch], 3.0, 0.6)
    sweep = (u / CARD) * (W + 1400) - 700
    img += (np.exp(-((XX - sweep - (YY - H / 2) * 0.4) / 260) ** 2) * 0.10)[..., None]
    def draw(c):
        letterbox(c, 1)
        p = ease((u - 0.25) / 0.7) * (1 - ease((u - CARD + 0.45) / 0.4))
        text(c, f"CHAPTER {ch}", W / 2, 560, 46, GOLD, p, B)
        en, tr = CHAPTERS[ch]
        sc = 0.96 + 0.04 * eio(u / CARD)
        text(c, en.upper(), W / 2, 720, int(118 * sc), WHITE, p, B, stroke=5)
        text(c, tr, W / 2, 820, 54, GREY, p, N)
        for k in range(1, 7):
            c.set_source_rgba(*(GOLD if k == ch else (1, 1, 1)), (0.95 if k == ch else 0.35) * p)
            c.arc(W / 2 - 200 + (k - 1) * 80, 920, 12 if k == ch else 8, 0, 2 * math.pi); c.fill()
    return img, draw

SCENES = {
    "hook_person": sc_hook_person, "hook_numbers": sc_hook_numbers, "sun_and_alpha": sc_sun_and_alpha, "scale": sc_scale,
    "proxima": sc_proxima, "astronomer": sc_astronomer,
    "recap1": recap_painter([("4.24", "light-years away"), ("40 trillion", "kilometres"), ("2.7 km", "if Earth–Sun = 1 cm")], GOLD, "gold"),
    "car": sc_car, "timeline": sc_timeline, "plane": sc_plane, "light": sc_light,
    "recap2": recap_painter([("46 million", "years by car"), ("5 million", "years by jet"), ("4.2", "years for light")], CORAL, "teal"),
    "voyager": sc_voyager, "lightday": sc_lightday, "lightbar": sc_lightbar,
    "recap3": recap_painter([("1977", "Voyager 1 launched"), ("1 light-day", "reached Nov 2026"), ("73,000+", "years to Proxima")], ICE, "violet"),
    "parker_launch": sc_parker_launch, "parker_orbit": sc_parker_orbit, "istanbul": sc_istanbul, "rocket": sc_rocket,
    "recap4": recap_painter([("692,000", "km/h top speed"), ("≈ 6,600", "years to Proxima"), ("can't", "keep that speed")], GOLD, "gold"),
    "engineer": sc_engineer, "laser": sc_laser, "trip20": sc_trip20,
    "recap5": recap_painter([("few grams", "per probe"), ("20%", "of light speed"), ("≈ 20 yrs", "within a lifetime")], MINT, "teal"),
    "planet": sc_planet, "flare": sc_flare, "final": sc_final, "question": sc_question, "teaser": sc_teaser,
}

def paint(seg, t):
    u = t - seg["a"]
    if seg["kind"] == "card": return sc_card(seg, t, u)
    return SCENES[seg["id"]](seg, t, u)

def overlay(img, draws):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    for d in draws: d(c)
    s.flush()
    buf = np.frombuffer(s.get_data(), np.uint8).reshape(H, W, 4).astype(np.float32) / 255.0
    a = buf[..., 3:4]
    return img * (1 - a) + buf[..., :3]   # premultiplied BGRA

def subs_layer(t):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    for ln in L:
        if ln["start"] - 0.1 <= t <= ln["end"] + 0.25:
            a = ease((t - ln["start"] + 0.1) / 0.2) * (1 - ease((t - ln["end"] - 0.05) / 0.2))
            subtitle(c, ln["tr"], a)
    s.flush()
    return np.frombuffer(s.get_data(), np.uint8).reshape(H, W, 4).astype(np.float32) / 255.0

TR = 0.45
def frame(fi):
    t = fi / FPS
    k = next(i for i, s in enumerate(SEG) if s["a"] <= t < s["b"]) if t >= SEG[0]["a"] else 0
    seg = SEG[k]
    img, draw = paint(seg, t)
    img = overlay(img, [draw])
    # transition into this segment (zoom-through + flash) for the first TR seconds
    if k > 0 and t - seg["a"] < TR:
        p = eio((t - seg["a"]) / TR)
        pimg, pdraw = paint(SEG[k - 1], t)
        pimg = overlay(pimg, [pdraw])
        sc = 1 + 0.06 * p
        M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, sc); pimg = cv2.warpAffine(pimg, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, 0.97 + 0.03 * p); img = cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        img = pimg * (1 - p) + img * p + (math.sin(math.pi * p) * 0.12)
    img = finish(img, t)
    sb = subs_layer(t)
    img = img * (1 - sb[..., 3:4]) + sb[..., :3]
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "stills":
        os.makedirs(os.path.join(HERE, "stills"), exist_ok=True)
        for a in sys.argv[2:]:
            tt = float(a); cv2.imwrite(os.path.join(HERE, "stills", f"s_{tt:06.2f}.jpg"), frame(int(tt * FPS)), [cv2.IMWRITE_JPEG_QUALITY, 88])
            print("still", tt, flush=True)
    elif mode == "segs":
        for s in SEG: print(round(s["a"], 2), round(s["b"], 2), s.get("id", "CARD %d" % s.get("ch", 0)))
    else:
        out = sys.argv[2]; crf = sys.argv[3] if len(sys.argv) > 3 else "15"
        a0 = int(sys.argv[4]) if len(sys.argv) > 4 else 0; a1 = int(sys.argv[5]) if len(sys.argv) > 5 else NF
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-preset", "medium", "-crf", crf, "-tune", "film", "-pix_fmt", "yuv420p", "-g", "60", "-bf", "2",
                               "-movflags", "+faststart", out], stdin=subprocess.PIPE)
        with Pool(2) as pool:
            for i, fr in enumerate(pool.imap(frame, range(a0, a1), chunksize=4)):
                ff.stdin.write(fr.tobytes())
                if i % 300 == 0: print(f"{a0 + i} / {a1}", flush=True)
        ff.stdin.close(); ff.wait(); print("done", out)
