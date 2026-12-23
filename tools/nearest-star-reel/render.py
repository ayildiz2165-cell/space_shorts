"""Instagram Reel cut (1080x1920, 30 fps) of the nearest-star long video.
Frame 0 = familiar object (Earth, huge) + the claim at full opacity; one visual per line with slow push-in,
English keyword captions (y~1375) + Turkish box (34 px), loops back to the Earth shot.
usage: python3 render.py stills t1 t2 ... | python3 render.py full OUT.mp4"""
import json, math, sys, os, subprocess
import numpy as np, cv2, cairocffi as cairo
W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
NASA = "/home/claude/work/nasa"
TM = json.load(open(os.path.join(HERE, "timing.json"))); L = TM["lines"]; TOTAL = TM["total"]; NF = int(round(TOTAL * FPS))
GOLD = (1.0, 0.78, 0.22); CORAL = (1.0, 0.55, 0.42); ICE = (0.55, 0.85, 1.0); MINT = (0.35, 1.0, 0.78); WHITE = (1, 1, 1); GREY = (0.75, 0.78, 0.86)
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eio(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x):
    x = clamp(x); c = 1.6; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

_C = {}
def load(name, scale_to_h=None, scale_to_w=None):
    key = (name, scale_to_h, scale_to_w)
    if key not in _C:
        p = f"{NASA}/{name}" if os.path.exists(f"{NASA}/{name}") else f"{REPO}/brand/people/{name}"
        im = cv2.imread(p); h, w = im.shape[:2]
        s = (scale_to_h / h) if scale_to_h else (scale_to_w / w)
        _C[key] = cv2.resize(im, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    return _C[key]
def cam(img, fx, fy, s, ox=0, oy=0):
    h, w = img.shape[:2]; cx, cy = fx * w, fy * h
    M = cv2.getRotationMatrix2D((cx, cy), 0, s); M[0, 2] += W / 2 + ox - cx; M[1, 2] += H / 2 + oy - cy
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (255 * (1 - 0.45 * np.clip(((XX - W / 2) / (W / 2)) ** 2 + ((YY - H / 2) / (H / 2)) ** 2 - 0.35, 0, 1.4) / 1.4)).astype(np.uint8)
rg = np.random.default_rng(5)
GRAIN = [rg.integers(-7, 8, (H, W, 1), dtype=np.int16) for _ in range(8)]
def stars_bg():
    if "bg" not in _C:
        r = np.random.default_rng(2); im = np.zeros((H + 400, W, 3), np.uint8)
        for _ in range(1500):
            x, y = int(r.uniform(0, W)), int(r.uniform(0, H + 400)); b = int(255 * r.uniform(0.2, 1) ** 2)
            cv2.circle(im, (x, y), int(r.choice([1, 1, 1, 2])), (b, b, b), -1, cv2.LINE_AA)
        haze = cv2.resize(r.standard_normal((12, 7)).astype(np.float32), (W, H + 400), interpolation=cv2.INTER_CUBIC)
        haze = np.clip(haze * 30 + 10, 0, 60).astype(np.uint8)
        im = cv2.add(im, cv2.merge([haze, (haze * 0.4).astype(np.uint8), (haze * 0.7).astype(np.uint8)]))
        _C["bg"] = im
    return _C["bg"]
def space(t):
    y = int(200 + 60 * math.sin(t * 0.2)); return stars_bg()[y:y + H].copy()

def visual(i, u, t):
    if i in (0, 5):     # Earth, huge and bright (familiar object first); line 5 pushes back in -> loop
        e = load("GSFC_20171208_Archive_e001386.jpg", scale_to_w=1500)
        s = 1.0 + 0.05 * eio(u / 5) if i == 0 else 1.05 - 0.05 * eio(u / 2.5)
        img = space(t); ee = cam(e, 0.5, 0.5, s, 0, 330)
        m = (cv2.cvtColor(ee, cv2.COLOR_BGR2GRAY) > 12).astype(np.uint8) * 255
        m = cv2.GaussianBlur(m, (0, 0), 1.5)
        img = (img * (1 - m[..., None] / 255) + ee * (m[..., None] / 255)).astype(np.uint8)
        cv2.circle(img, (860, 300), 60, (60, 90, 255), -1, cv2.LINE_AA); img = cv2.GaussianBlur(img, (0, 0), 0) if False else img
        g = np.zeros_like(img); cv2.circle(g, (860, 300), 14, (220, 230, 255), -1, cv2.LINE_AA); cv2.circle(g, (860, 300), 70, (40, 70, 200), -1, cv2.LINE_AA)
        img = cv2.add(img, cv2.GaussianBlur(g, (0, 0), 25))
        return img
    if i == 1:
        v = load("PIA17462.jpg", scale_to_h=2200)
        return cam(v, 0.60, 0.42, 1.0 + 0.06 * eio(u / 4.5))
    if i == 2:
        return space(t)
    if i == 3:
        p = load("NHQ201808120017.jpg", scale_to_h=1920)
        return cam(p, 0.62, 0.5, 1.0 + 0.06 * eio(u / 6))
    if i == 4:
        p = load("engineer-cleanroom-light-sail-chip.jpg", scale_to_h=1920)
        return cam(p, 0.47, 0.5, 1.0 + 0.07 * eio(u / 5))

def font(c, s, b=True):
    c.select_font_face("Montserrat", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if b else cairo.FONT_WEIGHT_NORMAL); c.set_font_size(s)
def text(c, s, x, y, size, rgb=WHITE, a=1.0, b=True, stroke=0):
    if a <= 0.003: return
    font(c, size, b); tw = c.text_extents(s)[4]; c.move_to(x - tw / 2, y); c.text_path(s)
    if stroke:
        c.set_source_rgba(0, 0, 0, 0.85 * a); c.set_line_width(stroke); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgba(*rgb, a); c.fill()
def rr(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2); c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()
def wrap(c, s, size, maxw):
    font(c, size, False); words = s.split(); lines = [""]
    for w in words:
        tt = (lines[-1] + " " + w).strip()
        if c.text_extents(tt)[4] > maxw and lines[-1]: lines.append(w)
        else: lines[-1] = tt
    return lines

BIG = {0: ("73,000", "YEARS", GOLD), 1: ("61,000", "km/h", ICE), 2: ("46,000,000", "YEARS", CORAL), 3: ("≈ 6,600", "YEARS", GOLD), 4: ("≈ 20", "YEARS", MINT), 5: ("NOT BUILT", "YET", CORAL)}
SUB = {0: "to the nearest star", 1: "Voyager 1 · NASA/JPL-Caltech artist's concept", 2: "by car at 100 km/h", 3: "Parker Solar Probe · top speed", 4: "laser-pushed light sails (proposal)", 5: "Would you go? YES / NO"}
def overlay(c, i, u, t):
    # badge
    font(c, 30); s = "SPACE FACT"; tw = c.text_extents(s)[4]
    rr(c, 60, 70, tw + 52, 54, 27); c.set_source_rgba(0.03, 0.05, 0.12, 0.72); c.fill_preserve(); c.set_source_rgba(*GOLD, 1); c.set_line_width(2.5); c.stroke()
    c.arc(84, 97, 7, 0, 2 * math.pi); c.fill(); c.move_to(100, 108); c.show_text(s)
    # hook number: full opacity on frame 0, pop-in on later lines
    big, unit, col = BIG[i]
    p = 1.0 if i == 0 else back(u / 0.35)
    font(c, 170); size = min(190, 170 * 780 / c.text_extents(big)[4])
    c.save(); c.translate(W / 2 - 75, 520); c.scale(max(0.02, min(1.08, p)), max(0.02, min(1.08, p)))
    text(c, big, 0, 0, size, col, 1, True, 12); text(c, unit, 0, 110, 96, WHITE, 1, True, 9); c.restore()
    text(c, SUB[i], W / 2 - 75, 700, 36, WHITE, 1 if i == 0 else ease(u / 0.4), False, 6)
    if i == 0: text(c, "Türkçe altyazılı", W / 2 - 75, 330, 34, GREY, 1, False, 5)
    if i == 2:   # car crawling toward a red star
        x = 140 + 30 * eio(u / 2)
        c.set_source_rgba(1, 1, 1, 0.4); c.set_dash([4, 14]); c.set_line_width(4); c.move_to(200, 1000); c.line_to(820, 1000); c.stroke(); c.set_dash([])
        c.set_source_rgba(*CORAL, 1); c.rectangle(x - 60, 960, 120, 34); c.fill(); c.rectangle(x - 34, 932, 66, 30); c.fill()
        c.set_source_rgba(0.05, 0.06, 0.12, 1); c.arc(x - 34, 996, 14, 0, 6.3); c.fill(); c.arc(x + 34, 996, 14, 0, 6.3); c.fill()
        c.set_source_rgba(1, 0.4, 0.3, 1); c.arc(860, 1000, 18, 0, 6.3); c.fill()
        text(c, "PROXIMA", 860, 1060, 30, CORAL, 1, True, 4)
    if i == 5:
        for k, (s2, cc) in enumerate([("YES", MINT), ("NO", CORAL)]):
            pk = back((u - 0.6 - 0.2 * k) / 0.4) if u > 0.6 + 0.2 * k else 0
            x = W / 2 - 75 - 250 + k * 260
            rr(c, x, 760, 230, 110, 30); c.set_source_rgba(*cc, 0.25 * min(1, pk)); c.fill_preserve(); c.set_source_rgba(*cc, min(1, pk)); c.set_line_width(4); c.stroke()
            text(c, s2, x + 115, 838, 62, cc, min(1, pk))
    # English keyword chunk (1-3 words) at y~1375, switching halfway through the line
    ln = L[i]; d = ln["end"] - ln["start"]; kw = ln["kw"][0 if u < d * 0.45 else 1]
    text(c, kw, W / 2 - 75, 1375, 74, GOLD if kw[0].isdigit() or kw[0] == "≈" else WHITE, 1, True, 9)
    # Turkish subtitle box (34 px, lower contrast), y from 1450, <= 2 lines, clear of bottom 350 px and right 150 px
    lines = wrap(c, ln["tr"], 34, 760)
    bh = 26 + 46 * len(lines); rr(c, 65, 1440, 800, bh, 16); c.set_source_rgba(0, 0, 0.03, 0.55); c.fill()
    for k, l in enumerate(lines): text(c, l, 465, 1440 + 46 + 46 * k, 34, (0.92, 0.93, 0.96), 0.95, False)

def frame(fi):
    t = fi / FPS
    i = 0
    for k, ln in enumerate(L):
        if t >= ln["start"] - (0.0 if k == 0 else 0.06): i = k
    u = t - (L[i]["start"] if i else 0)
    img = visual(i, u, t)
    # quick zoom-through flash into each new line (except frame 0)
    if i > 0 and u < 0.12:
        img = cv2.addWeighted(img, 1.0, np.full_like(img, 255), 0.25 * (1 - u / 0.12), 0)
    # bloom (quarter size) + vignette + grain, uint8
    sm = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    hi = cv2.subtract(sm, np.full_like(sm, 170)); hi = cv2.GaussianBlur(hi, (0, 0), 6)
    img = cv2.add(img, cv2.resize(hi, (W, H)))
    img = cv2.multiply(img, cv2.merge([VIG] * 3), scale=1 / 255)
    img = np.clip(img.astype(np.int16) + GRAIN[fi % 8], 0, 255).astype(np.uint8)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s); overlay(c, i, u, t); s.flush()
    ov = np.frombuffer(s.get_data(), np.uint8).reshape(H, W, 4)
    a = ov[..., 3:4].astype(np.uint16)
    img = ((img.astype(np.uint16) * (255 - a)) // 255 + ov[..., :3]).astype(np.uint8)
    return img

if __name__ == "__main__":
    if sys.argv[1] == "stills":
        os.makedirs(os.path.join(HERE, "stills"), exist_ok=True)
        for a in sys.argv[2:]:
            cv2.imwrite(os.path.join(HERE, "stills", f"r_{float(a):05.2f}.jpg"), frame(int(float(a) * FPS)), [cv2.IMWRITE_JPEG_QUALITY, 88])
    else:
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", sys.argv[2]], stdin=subprocess.PIPE)
        for fi in range(NF): ff.stdin.write(frame(fi).tobytes())
        ff.stdin.close(); ff.wait(); print("done")
