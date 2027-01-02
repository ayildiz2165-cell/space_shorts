"""Instagram Reel cut of "Ay Bir Gece Kaybolsaydı Ne Olurdu?" — 1080x1920, Turkish voice, Turkish keyword captions, English subtitle box,
gold "TAMAMI YOUTUBE'DA ▶" pill (or "TAM VİDEO BAĞLANTIDA ▼" with --yt), EVET/HAYIR question, seamless loop (last frame = frame 0)."""
import json, math, os, sys, subprocess, numpy as np, cv2, cairocffi as cairo
W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", "..")); NASA = "/tmp/claude-0/work/nasa"
sys.path.insert(0, os.path.join(REPO, "tools", "anim")); from cine import Globe
TM = json.load(open(os.path.join(HERE, "timing.json"))); L = TM["lines"]; TOTAL = TM["total"]; NF = int(round(TOTAL * FPS))
YT = "--yt" in sys.argv
F = "Montserrat"; B, N = cairo.FONT_WEIGHT_BOLD, cairo.FONT_WEIGHT_NORMAL
GOLD = (1.0, 0.78, 0.22); RED = (1.0, 0.3, 0.25); WHITE = (1, 1, 1); MINT = (0.35, 1.0, 0.78); MOONC = (0.82, 0.88, 1.0); ICE = (0.55, 0.85, 1.0)
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eio(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)
_C = {}
def disc(name, size):
    key = (name, size)
    if key not in _C:
        im = cv2.imread(f"{NASA}/{name}"); h, w = im.shape[:2]
        g = cv2.cvtColor(cv2.resize(im, (400, int(400 * h / w))), cv2.COLOR_BGR2GRAY); ys, xs = np.where(g > 18); s = w / 400
        cr = im[int(ys.min() * s):int(ys.max() * s), int(xs.min() * s):int(xs.max() * s)]
        _C[key] = cv2.resize(cr, (size, int(cr.shape[0] * size / cr.shape[1])), interpolation=cv2.INTER_AREA)
    return _C[key]
def put(fr, name, cx, cy, size, a=1.0, ang=0.0):
    if a <= 0.01: return fr
    d = disc(name, int(size))
    if ang: d = cv2.warpAffine(d, cv2.getRotationMatrix2D((d.shape[1] / 2, d.shape[0] / 2), ang, 1), (d.shape[1], d.shape[0]))
    h, w = d.shape[:2]; x0, y0 = int(cx - w / 2), int(cy - h / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    s = d[ya - y0:yb - y0, xa - x0:xb - x0]
    if a < 1: s = cv2.convertScaleAbs(s, alpha=a)
    m = cv2.GaussianBlur((cv2.cvtColor(s, cv2.COLOR_BGR2GRAY) > 10 * a).astype(np.uint8) * 255, (5, 5), 0); m3 = cv2.merge([m] * 3)
    fr[ya:yb, xa:xb] = cv2.add(cv2.multiply(fr[ya:yb, xa:xb], 255 - m3, scale=1 / 255), cv2.multiply(s, m3, scale=1 / 255)); return fr
def stars():
    if "st" not in _C:
        r = np.random.default_rng(4); im = np.zeros((H + 200, W), np.uint8)
        for x, y, b in zip(r.uniform(0, W, 1800), r.uniform(0, H + 200, 1800), r.uniform(0.2, 1, 1800) ** 2.5):
            cv2.circle(im, (int(x), int(y)), 1 if b < 0.6 else 2, int(255 * b), -1, cv2.LINE_AA)
        im = cv2.GaussianBlur(im, (0, 0), 0.7); yy = np.linspace(0, 1, H + 200)[:, None]
        base = np.stack([30 + 25 * (1 - yy), 14 + 10 * (1 - yy), 6 + 4 * (1 - yy)], -1) * np.ones((1, W, 1))
        _C["st"] = cv2.add(base.astype(np.uint8), cv2.merge([im] * 3))
    return _C["st"]
def space(T): o = int(T * 6) % 200; return stars()[o:o + H].copy()
def glow(fr, x, y, r, col, a):
    R = int(r * 3); yy, xx = np.mgrid[-R:R, -R:R]; g = np.exp(-(xx ** 2 + yy ** 2) / (r * r))[..., None] * np.array(col[::-1]) * 255 * a
    x0, y0 = int(x - R), int(y - R); xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + 2 * R), min(H, y0 + 2 * R)
    fr[ya:yb, xa:xb] = cv2.add(fr[ya:yb, xa:xb], np.clip(g[ya - y0:yb - y0, xa - x0:xb - x0], 0, 255).astype(np.uint8))
MOON = "GSFC_20171208_Archive_e000868.jpg"; EARTH = "GSFC_20171208_Archive_e001386.jpg"
GL = None
def font(c, s, w=B): c.select_font_face(F, 0, w); c.set_font_size(s)
def text(c, s, x, y, size, rgb=WHITE, a=1.0, w=B, stroke=10):
    if a <= 0.01: return
    font(c, size, w); wd = c.text_extents(s)[4]; x0 = x - wd / 2
    if stroke: c.move_to(x0, y); c.text_path(s); c.set_source_rgba(0, 0, 0, 0.9 * a); c.set_line_width(stroke); c.stroke()
    c.set_source_rgba(*rgb, a); c.move_to(x0, y); c.show_text(s)
def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()
def pill(c, s, cx, y, col, size, a=1.0):
    if a <= 0.01: return
    font(c, size); w = c.text_extents(s)[4] + 50; rrect(c, cx - w / 2, y, w, size + 30, (size + 30) / 2)
    c.set_source_rgba(*col, 0.95 * a); c.fill(); c.set_source_rgba(0.04, 0.05, 0.12, a); c.move_to(cx - w / 2 + 25, y + size + 7); c.show_text(s)
def wrap(c, s, size, maxw):
    font(c, size); out = [""]
    for wd in s.split():
        t2 = (out[-1] + " " + wd).strip()
        if c.text_extents(t2)[4] > maxw and out[-1]: out.append(wd)
        else: out[-1] = t2
    return out
CRED = {"moon": "Moon: NASA/GSFC/ASU (LRO)", "light": "NASA (Blue Marble, LRO) · not to scale", "tide": "NASA (Blue Marble) · bulge exaggerated",
        "ecl": "Eclipse 2017: NASA/Carla Thomas", "axis": "Globe: NASA Blue Marble textures", "back": "Moon: NASA/GSFC/ASU (LRO)"}
def frame(fi):
    global GL
    T = fi / FPS; k = 0
    for i, ln in enumerate(L):
        if T >= ln["start"] - 0.05: k = i
    ln = L[k]; sc = ln["scene"]; lt = T - ln["start"]
    u = (L[k + 1]["start"] if k + 1 < len(L) else TOTAL) - ln["start"]; p = clamp(lt / max(u, 0.1))
    fr = space(T)
    if sc in ("moon", "back"):
        a = 1.0
        if sc == "moon": a = 1 - eio((lt - (u - 0.6)) / 0.5)          # vanishes at the end of line 1
        else: a = eio(p * 1.6)                                        # comes back -> identical to frame 0 at the loop
        s = 900 + 30 * (1 - p if sc == "back" else 0) * 0
        glow(fr, W / 2, 860, 380, (0.55, 0.62, 0.8), 0.35 * a)
        fr = put(fr, MOON, W / 2, 860, 860, a)
    elif sc == "light":
        fr = put(fr, EARTH, W / 2, 1060, 420); fr = put(fr, MOON, W / 2, 470, 130, 0.35)
    elif sc == "tide":
        fr = put(fr, EARTH, W / 2, 860, 560, 1.0, -3 * lt)
    elif sc == "ecl":
        if "ecl" not in _C:
            im = cv2.imread(f"{NASA}/AFRC2017-0233-005.jpg"); h, w = im.shape[:2]; s = H * 0.75 / h
            im = cv2.resize(im, (int(w * s), int(h * s))); cx = im.shape[1] // 2; _C["ecl"] = im[:, cx - W // 2: cx + W // 2]
        e = _C["ecl"]; a = 1 - eio((p - 0.55) / 0.35); y0 = 860 - e.shape[0] // 2
        fr[y0:y0 + e.shape[0]] = cv2.max(fr[y0:y0 + e.shape[0]], cv2.convertScaleAbs(e, alpha=a))
    elif sc == "axis":
        if GL is None: GL = Globe("earth", spin=0.3)
        tilt = 23.4 + 14 * math.sin(lt * 1.6) * eio(p * 2)
        fr = GL.draw(fr, T, W / 2, 860, 360, roll=-tilt)
    if k > 0 and lt < 0.1: fr = cv2.add(fr, np.full_like(fr, int(45 * (1 - lt / 0.1))))
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    if sc == "light":
        c.set_source_rgba(*MOONC, 0.5); c.set_line_width(3); c.set_dash([10, 10]); c.move_to(W / 2, 560); c.line_to(W / 2, 830); c.stroke(); c.set_dash([])
        for j in range(3):
            ph = (lt / 1.3 + j / 3) % 1; c.set_source_rgba(1, 0.97, 0.85, 0.95); c.arc(W / 2, 560 + ph * 270, 9, 0, 2 * math.pi); c.fill()
    if sc == "tide":
        amp = 0.22 - 0.15 * eio((p - 0.35) / 0.4)
        c.new_path(); c.save(); c.translate(W / 2, 860); c.scale(1 + amp, 1 - amp * 0.35); c.arc(0, 0, 295, 0, 2 * math.pi); c.restore()
        c.set_source_rgba(*ICE, 0.2); c.fill_preserve(); c.set_source_rgba(*ICE, 0.85); c.set_line_width(4); c.stroke()
    if sc == "axis":
        tilt = 23.4 + 14 * math.sin(lt * 1.6) * eio(p * 2); th = math.radians(tilt)
        c.set_source_rgba(*GOLD, 0.9); c.set_line_width(5); c.set_dash([14, 10])
        c.move_to(W / 2 - math.sin(th) * 470, 860 + math.cos(th) * 470); c.line_to(W / 2 + math.sin(th) * 470, 860 - math.cos(th) * 470); c.stroke(); c.set_dash([])
    pill(c, "AY SERİSİ · BELGESEL", W / 2, 150, MOONC, 34)
    pill(c, "TAM VİDEO BAĞLANTIDA ▼" if YT else "TAMAMI YOUTUBE'DA ▶", W / 2, 230, GOLD, 30, 1.0 if T >= 1.0 else 0.0)
    # frame-0 headline (also fades back in for the loop)
    ha = 1.0 if k == 0 else (eio((T - (TOTAL - 1.2)) / 0.9) if k == len(L) - 1 else 0.0)
    text(c, "AY YOK OLSA", W / 2, 480, 112, WHITE, ha, B, 14)
    qa = (1.0 if k == 4 else (1 - eio((T - (TOTAL - 2.2)) / 0.8)) if k == len(L) - 1 else 0.0)
    if qa > 0.01:
        text(c, "Ay'sız bir dünyada yaşar mıydın?", W / 2, 420, 46, WHITE, qa, B, 8)
        for (lb, col, x) in (("EVET", MINT, W / 2 - 190), ("HAYIR", RED, W / 2 + 190)):
            rrect(c, x - 160, 450, 320, 110, 24); c.set_source_rgba(0.03, 0.05, 0.12, 0.75 * qa); c.fill_preserve(); c.set_source_rgba(*col, 0.9 * qa); c.set_line_width(4); c.stroke()
            text(c, lb, x, 527, 60, col, qa, B, 0)
    pop = 1 + 0.08 * math.sin(math.pi * clamp(lt / 0.25)) if k > 0 else 1
    capa = 1.0
    if k == len(L) - 1: capa = 1 - eio((T - (TOTAL - 1.2)) / 0.5) * 0   # keep
    cap = L[0]["cap"] if (k == len(L) - 1 and T > TOTAL - 0.7) else ln["cap"]
    font(c, 116); cs = min(116, int(116 * 800 / max(1, c.text_extents(cap)[4])))
    c.save(); c.translate(W / 2, 1320); c.scale(pop, pop); text(c, cap, 0, 0, cs, GOLD, capa, B, 14); c.restore()
    sl = wrap(c, ln["en"], 36, 860); lh = 48; h = lh * len(sl) + 26; y0 = 1400
    w = max(c.text_extents(s)[4] for s in sl) + 50
    rrect(c, W / 2 - w / 2, y0, w, h, 16); c.set_source_rgba(0, 0, 0, 0.6); c.fill()
    for j, s in enumerate(sl): text(c, s, W / 2, y0 + 13 + lh * (j + 1) - 12, 36, (1, 0.97, 0.9), 1, B, 0)
    font(c, 20, N); c.set_source_rgba(0.8, 0.8, 0.85, 0.6); c.move_to(60, 110); c.show_text(CRED[sc])
    a = np.ndarray((H, W, 4), np.uint8, surf.get_data()); al = cv2.merge([255 - a[..., 3]] * 3)
    return cv2.add(cv2.multiply(fr, al, scale=1 / 255), a[..., :3])
if __name__ == "__main__":
    if sys.argv[1] == "stills":
        for s in [x for x in sys.argv[2:] if not x.startswith("--")]: cv2.imwrite(f"/tmp/claude-0/work/reel_{s}.jpg", frame(min(NF - 1, int(float(s) * FPS))))
    else:
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "fast", "-b:v", "7M", "-maxrate", "9M", "-bufsize", "14M", "-pix_fmt", "yuv420p", sys.argv[2]], stdin=subprocess.PIPE)
        for fi in range(NF): p.stdin.write(frame(fi).tobytes())
        p.stdin.close(); p.wait()
