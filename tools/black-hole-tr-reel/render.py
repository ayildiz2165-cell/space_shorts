"""Instagram Reel cut of "Kara Deliğe Düşersen Ne Olur?" — 1080x1920, Turkish voice, Turkish keyword captions,
English subtitle box, gold "TAMAMI YOUTUBE'DA ▶" pill, EVET/HAYIR question, seamless loop. uint8 OpenCV + cairo."""
import json, math, os, sys, subprocess, numpy as np, cv2, cairocffi as cairo
W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__)); NASA = "/tmp/claude-0/work/nasa"
TM = json.load(open(os.path.join(HERE, "timing.json"))); L = TM["lines"]; TOTAL = TM["total"]; NF = int(TOTAL * FPS)
F = "Montserrat"; B, N = cairo.FONT_WEIGHT_BOLD, cairo.FONT_WEIGHT_NORMAL
GOLD = (1.0, 0.78, 0.22); RED = (1.0, 0.3, 0.25); WHITE = (1, 1, 1); MINT = (0.35, 1.0, 0.78); ORANGE = (1, 0.55, 0.18)
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eio(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)
_C = {}
def src(name):
    if name not in _C:
        p = "/tmp/claude-0/work/bh_hero.png" if name == "bh" else f"{NASA}/{name}"
        im = cv2.imread(p); h, w = im.shape[:2]; s = max(W * 1.15 / w, H * 1.15 / h)
        _C[name] = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    return _C[name]
def cam(im, fx, fy, s, ang=0.0):
    h, w = im.shape[:2]; cx, cy = fx * w, fy * h
    M = cv2.getRotationMatrix2D((cx, cy), ang, s); M[0, 2] += W / 2 - cx; M[1, 2] += H / 2 - cy
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR)
SC = {"open": ("bh", 0.5, 0.5, 1.0, 1.10), "spag": ("PIA22355.jpg", 0.3, 0.6, 1.0, 1.12), "sgra": ("PIA12348.jpg", 0.62, 0.55, 1.0, 1.2),
      "zoom": ("bh", 0.5, 0.5, 1.4, 2.3), "frozen": ("PIA16695.jpg", 0.5, 0.6, 1.05, 1.15), "inside": ("bh", 0.5, 0.5, 2.6, 3.6)}
GR = [cv2.merge([((np.random.default_rng(k).standard_normal((H // 2, W // 2)) * 7) + 128).clip(0, 255).astype(np.uint8)] * 3) for k in range(6)]
GR = [cv2.resize(g, (W, H), interpolation=cv2.INTER_NEAREST) for g in GR]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r2 = ((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2
VIG = cv2.merge([(255 * (1 - 0.45 * np.clip(r2 - 0.3, 0, 1.6) / 1.6)).astype(np.uint8)] * 3); del yy, xx, r2
def font(c, s, w=B): c.select_font_face(F, 0, w); c.set_font_size(s)
def text(c, s, x, y, size, rgb=WHITE, a=1.0, w=B, stroke=10):
    font(c, size, w); wd = c.text_extents(s)[4]; x0 = x - wd / 2
    if stroke: c.move_to(x0, y); c.text_path(s); c.set_source_rgba(0, 0, 0, 0.9 * a); c.set_line_width(stroke); c.stroke()
    c.set_source_rgba(*rgb, a); c.move_to(x0, y); c.show_text(s)
def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()
def pill(c, s, cx, y, col, size, a=1.0):
    font(c, size); w = c.text_extents(s)[4] + 50; rrect(c, cx - w / 2, y, w, size + 30, (size + 30) / 2)
    c.set_source_rgba(*col, 0.95 * a); c.fill(); c.set_source_rgba(0.04, 0.05, 0.12, a); c.move_to(cx - w / 2 + 25, y + size + 7); c.show_text(s)
def wrap(c, s, size, maxw):
    font(c, size); out = [""]
    for wd in s.split():
        t2 = (out[-1] + " " + wd).strip()
        if c.text_extents(t2)[4] > maxw and out[-1]: out.append(wd)
        else: out[-1] = t2
    return out
def frame(fi):
    T = fi / FPS; k = 0
    for i, ln in enumerate(L):
        if T >= ln["start"] - 0.05: k = i
    ln = L[k]; nm, fx, fy, s0, s1 = SC[ln["scene"]]
    u = (L[k + 1]["start"] if k + 1 < len(L) else TOTAL) - ln["start"]; p = clamp((T - ln["start"]) / max(u, 0.1))
    fr = cam(src(nm), fx, fy, s0 + (s1 - s0) * eio(p) if nm == "bh" else s0 + (s1 - s0) * p, 4 * p if nm == "bh" else 0)
    if ln["scene"] in ("inside",): fr = cv2.convertScaleAbs(fr, alpha=1 - 0.4 * p)
    lt = T - ln["start"]
    if k > 0 and lt < 0.12:      # flash cut
        fr = cv2.add(fr, np.full_like(fr, int(60 * (1 - lt / 0.12))))
    fr = cv2.multiply(fr, VIG, scale=1 / 255); g = GR[fi % 6]; fr = cv2.addWeighted(fr, 1, g, 0.12, -0.12 * 128)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    pill(c, "KARA DELİK · BELGESEL", W / 2, 150, ORANGE, 34)
    pill(c, "TAMAMI YOUTUBE'DA ▶", W / 2, 230, GOLD, 30, 1.0 if T >= 1.0 else 0.0)
    # big Turkish keyword caption (frame 0 already at full opacity)
    pop = 1 + 0.08 * math.sin(math.pi * clamp(lt / 0.25)) if k > 0 else 1
    lines = wrap(c, ln["cap"], 120, 880)
    for j, s in enumerate(lines):
        y = 1300 - 70 * (len(lines) - 1) + j * 135
        c.save(); c.translate(W / 2, y); c.scale(pop, pop); text(c, s, 0, 0, 120 if len(lines) == 1 else 104, GOLD if j == 0 else WHITE, 1, B, 14); c.restore()
    if k >= 4:   # EVET / HAYIR question
        a = 1.0
        text(c, "Dev kara deliğe atlar mıydın?", W / 2, 560, 50, WHITE, a, B, 8)
        for (lb, col, x) in (("EVET", MINT, W / 2 - 200), ("HAYIR", RED, W / 2 + 200)):
            rrect(c, x - 170, 600, 340, 120, 24); c.set_source_rgba(0.03, 0.05, 0.12, 0.75); c.fill_preserve(); c.set_source_rgba(*col, 0.9); c.set_line_width(4); c.stroke()
            text(c, lb, x, 685, 64, col, 1, B, 0)
    # English subtitle box
    sl = wrap(c, ln["en"], 36, 860); lh = 48; h = lh * len(sl) + 26; y0 = 1430
    w = max(c.text_extents(s)[4] for s in sl) + 50
    rrect(c, W / 2 - w / 2, y0, w, h, 16); c.set_source_rgba(0, 0, 0, 0.6); c.fill()
    for j, s in enumerate(sl): text(c, s, W / 2, y0 + 13 + lh * (j + 1) - 12, 36, (1, 0.97, 0.9), 1, B, 0)
    font(c, 20, N); c.set_source_rgba(0.8, 0.8, 0.85, 0.6); c.move_to(60, 110)
    c.show_text({"bh": "Illustration", "PIA22355.jpg": "NASA/JPL-Caltech (concept)", "PIA12348.jpg": "NASA/JPL-Caltech/ESA/CXC/STScI", "PIA16695.jpg": "NASA/JPL-Caltech (concept)"}[nm])
    a = np.ndarray((H, W, 4), np.uint8, surf.get_data()); al = cv2.merge([255 - a[..., 3]] * 3)
    return cv2.add(cv2.multiply(fr, al, scale=1 / 255), a[..., :3])
if __name__ == "__main__":
    if sys.argv[1] == "stills":
        for s in sys.argv[2:]: cv2.imwrite(f"/tmp/claude-0/work/reel_{s}.jpg", frame(int(float(s) * FPS)))
    else:
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "fast", "-b:v", "7M", "-maxrate", "9M", "-bufsize", "14M", "-pix_fmt", "yuv420p", sys.argv[2]], stdin=subprocess.PIPE)
        for fi in range(NF): p.stdin.write(frame(fi).tobytes())
        p.stdin.close(); p.wait()
