# Channel trailer for non-subscribers (Turkish voice, English subtitles), 1920x1080 30 fps.
# Scenes = one per narration line; NASA stills + brand/people with 2.5D push-in, film finish, cairo text.
# run from tools/channel-trailer-tr with a symlink: ln -s ../../brand brand
# usage: python3 render.py <img_dir> <out.mp4>
import json, math, subprocess, sys, numpy as np, cv2, cairocffi as cairo
IMG = sys.argv[1]; OUT = sys.argv[2]
W, H, FPS = 1920, 1080, 30
T = json.load(open("timing.json")); L = T["lines"]; TOTAL = T["total"]; N = int(TOTAL * FPS)
GOLD = (1.0, 0.78, 0.22); WHITE = (1, 1, 1); CYAN = (0.25, 0.85, 1.0); RED = (0.93, 0.16, 0.14)
rng = np.random.default_rng(7)
BW, BH = int(W * 1.12), int(H * 1.12)

def cover(im, w, h, fx=0.5, fy=0.5):
    ih, iw = im.shape[:2]; s = max(w / iw, h / ih)
    im = cv2.resize(im, (int(iw * s + 1), int(ih * s + 1)), interpolation=cv2.INTER_AREA)
    ih, iw = im.shape[:2]; x = int((iw - w) * fx); y = int((ih - h) * fy)
    return im[y:y + h, x:x + w].copy()

def starfield(w, h, seed):
    r = np.random.default_rng(seed); bg = np.zeros((h, w, 3), np.uint8)
    bg[:] = (22, 10, 6)
    for _ in range(2600):
        x, y = r.integers(0, w), r.integers(0, h); b = int(r.choice([60, 90, 130, 200, 255], p=[.4, .3, .15, .1, .05]))
        cv2.circle(bg, (int(x), int(y)), 1 if b < 200 else 2, (b, b, min(255, b + 20)), -1, cv2.LINE_AA)
    haze = cv2.GaussianBlur((r.random((h // 8, w // 8)) * 255).astype(np.uint8), (0, 0), 6)
    haze = cv2.resize(haze, (w, h))
    bg = cv2.add(bg, cv2.merge([(haze * 0.18).astype(np.uint8), (haze * 0.08).astype(np.uint8), (haze * 0.05).astype(np.uint8)]))
    return bg

def disc_on_stars(path, size, cx, cy, seed, crop=None):
    bg = starfield(BW, BH, seed); im = cv2.imread(path)
    if crop: im = im[crop[1]:crop[3], crop[0]:crop[2]]
    im = cv2.resize(im, (size, size), interpolation=cv2.INTER_AREA)
    m = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); m = (m > 12).astype(np.float32)
    m = cv2.GaussianBlur(m, (0, 0), 2)[..., None]
    x0, y0 = cx - size // 2, cy - size // 2
    roi = bg[y0:y0 + size, x0:x0 + size].astype(np.float32)
    bg[y0:y0 + size, x0:x0 + size] = (roi * (1 - m) + im * m).astype(np.uint8)
    return bg

P = "brand/people/"
BASES = [
    disc_on_stars(f"{IMG}/GSFC_20171208_Archive_e000868.jpg", 900, int(BW * 0.75), BH // 2, 1),
    cover(cv2.imread(f"{IMG}/PIA21085.jpg")[:1900, :3500], BW, BH, 0.62, 0.5),
    disc_on_stars(f"{IMG}/GSFC_20171208_Archive_e001939.jpg", 900, int(BW * 0.75), BH // 2, 2),
    cover(cv2.imread(f"{IMG}/PIA17462.jpg"), BW, BH, 0.55, 0.45),
    cover(cv2.imread(f"{IMG}/webb_first_deep_field.png"), BW, BH, 0.5, 0.5),
    cover(cv2.imread(f"{IMG}/PIA16695.jpg"), BW, BH, 0.7, 0.55),
    cover(cv2.imread(P + "astronomer-woman-desert-telescope-alpha-centauri.jpg"), BW, BH, 0.5, 0.4),
    cover(cv2.imread(P + "stargazer-man-hilltop-milky-way.jpg"), BW, BH, 0.5, 0.5),
    disc_on_stars(f"{IMG}/GSFC_20171208_Archive_e000868.jpg", 720, int(BW * 0.79), int(BH * 0.47), 3),
]
LABEL = {1: "Sanatçı çizimi · Artist's concept", 3: "Sanatçı çizimi · Artist's concept", 5: "Sanatçı çizimi · Artist's concept",
         4: "NASA/ESA/CSA Webb", 0: "NASA LRO", 2: "NASA LRO", 8: "NASA LRO", 6: "AI-generated", 7: "AI-generated"}
# camera: (zoom start, zoom end, pan dx, pan dy) in fraction of overscan
CAM = [(1.00, 1.05, 0.3, 0), (1.02, 1.08, -0.4, 0.1), (1.00, 1.05, 0.2, 0), (1.03, 1.09, 0.5, -0.2), (1.00, 1.10, 0, 0),
       (1.02, 1.08, -0.3, 0.2), (1.00, 1.06, 0.3, 0), (1.04, 1.00, -0.2, 0), (1.00, 1.04, 0, 0)]

def sc_start(i): return 0.0 if i == 0 else L[i]["start"] - 0.15
def sc_end(i): return TOTAL if i == len(L) - 1 else L[i + 1]["start"] - 0.15
def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def back(x):
    x = min(1, max(0, x)); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def bg_frame(i, t):
    u = (t - sc_start(i)) / max(0.1, sc_end(i) - sc_start(i)); u = ease(u)
    z0, z1, px, py = CAM[i]; z = z0 + (z1 - z0) * u
    s = z * W / BW * (BW / W)  # zoom relative to output
    cx = BW / 2 + px * (BW - W) / 2 * (u - 0.5) * 2 * 0.5; cy = BH / 2 + py * (BH - H) / 2 * (u - 0.5)
    M = np.float32([[z, 0, W / 2 - z * cx], [0, z, H / 2 - z * cy]])
    return cv2.warpAffine(BASES[i], M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

# film finish
yy, xx = np.mgrid[0:H, 0:W]; d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
VIG = np.clip(1.05 - 0.38 * d ** 2, 0.45, 1).astype(np.float32)[..., None]
GRAIN = [(rng.standard_normal((H // 2, W // 2)) * 6).astype(np.int16) for _ in range(24)]
LUT = np.arange(256, dtype=np.float32)
lut_b = np.clip(LUT * 1.04 + 4, 0, 255).astype(np.uint8); lut_g = np.clip(LUT * 1.0, 0, 255).astype(np.uint8)
lut_r = np.clip(LUT * 0.98, 0, 255).astype(np.uint8)

def finish(f, k):
    f = cv2.merge([cv2.LUT(f[..., 0], lut_b), cv2.LUT(f[..., 1], lut_g), cv2.LUT(f[..., 2], lut_r)])
    small = cv2.resize(f, (W // 4, H // 4)); hi = cv2.threshold(small, 235, 255, cv2.THRESH_TOZERO)[1]
    bloom = cv2.resize(cv2.GaussianBlur(hi, (0, 0), 8), (W, H)); f = cv2.addWeighted(f, 1, bloom, 0.18, 0)
    f = (f.astype(np.float32) * VIG)
    g = cv2.resize(GRAIN[k % 24], (W, H), interpolation=cv2.INTER_NEAREST).astype(np.float32)[..., None]
    return np.clip(f + g, 0, 255).astype(np.uint8)

# ---------- cairo text ----------
def font(c, size, bold=True):
    c.select_font_face("Montserrat", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)

def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def big(c, s, x, y, size, col, a, maxw=900, sc=1.0):
    font(c, size); e = c.text_extents(s)
    if e[4] > maxw: size *= maxw / e[4]; font(c, size); e = c.text_extents(s)
    c.save(); c.translate(x, y); c.scale(sc, sc)
    c.move_to(0, 0); c.text_path(s)
    c.set_source_rgba(0, 0, 0, 0.85 * a); c.set_line_width(size * 0.16); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgba(*col, a); c.fill(); c.restore()

def stamp(c, x, y, a, pop=1.0):
    c.save(); c.translate(x, y); c.rotate(math.radians(-6)); c.scale(pop, pop)
    font(c, 100); s = "YANLIŞ"; e = c.text_extents(s); tw = e[4]
    ic = 84; padl, gap, padr = 30, 24, 40; bh = 136; bw = padl + ic + gap + tw + padr; x0 = -bw / 2
    rrect(c, x0 + 8, -bh / 2 + 10, bw, bh, 22); c.set_source_rgba(0, 0, 0, 0.45 * a); c.fill()
    rrect(c, x0, -bh / 2, bw, bh, 22)
    g = cairo.LinearGradient(0, -bh / 2, 0, bh / 2)
    g.add_color_stop_rgba(0, 0.93, 0.16, 0.14, a); g.add_color_stop_rgba(1, 0.70, 0.04, 0.05, a)
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(1, 1, 1, 0.95 * a); c.set_line_width(7); c.stroke()
    cx = x0 + padl + ic / 2; c.arc(cx, 0, ic / 2, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, a); c.fill()
    c.set_source_rgba(0.8, 0.06, 0.06, a); c.set_line_width(12); c.set_line_cap(cairo.LINE_CAP_ROUND); dd = ic * 0.22
    c.move_to(cx - dd, -dd); c.line_to(cx + dd, dd); c.move_to(cx + dd, -dd); c.line_to(cx - dd, dd); c.stroke()
    c.move_to(x0 + padl + ic + gap - e[0], -(e[1] + e[3] / 2)); c.text_path(s)
    c.set_source_rgba(0, 0, 0, 0.35 * a); c.set_line_width(6); c.stroke_preserve(); c.set_source_rgba(1, 1, 1, a); c.fill()
    c.restore()

def pill(c, s, x, y, size, fill, txt, a):
    font(c, size); e = c.text_extents(s); pw, ph = e[4] + size * 1.2, size * 1.7
    rrect(c, x, y, pw, ph, ph / 2); c.set_source_rgba(*fill, a); c.fill()
    c.move_to(x + size * 0.6 - e[0], y + ph / 2 - (e[1] + e[3] / 2)); c.set_source_rgba(*txt, a); c.show_text(s)
    return pw

def wrap(c, s, maxw):
    words = s.split(); lines = [""]
    for w in words:
        tst = (lines[-1] + " " + w).strip()
        if c.text_extents(tst)[4] > maxw and lines[-1]: lines.append(w)
        else: lines[-1] = tst
    return lines

def subtitle(c, t):
    for l in L:
        if l["start"] - 0.05 <= t <= l["end"] + 0.25:
            en = l["en"]; parts = [en]
            if len(en) > 95:  # long line: show sentence halves
                k = en.find(". ") + 1; parts = [en[:k], en[k + 1:]] if k > 0 else [en]
            if len(parts) == 2:
                mid = l["start"] + (l["end"] - l["start"]) * len(parts[0]) / len(en)
                en = parts[0] if t < mid else parts[1]
            font(c, 38, False); lines = wrap(c, en, 1300)[:2]
            lh = 50; bh = lh * len(lines) + 26; ww = max(c.text_extents(x)[4] for x in lines) + 56
            y0 = H - 70 - bh
            rrect(c, W / 2 - ww / 2, y0, ww, bh, 14); c.set_source_rgba(0, 0, 0, 0.62); c.fill()
            for j, x in enumerate(lines):
                e = c.text_extents(x); c.move_to(W / 2 - e[4] / 2 - e[0], y0 + 13 + lh * j + 37); c.set_source_rgba(1, 1, 1, 0.96); c.show_text(x)
            return

def text_layer(t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    i = max(k for k in range(len(L)) if sc_start(k) <= t) if t > 0 else 0
    l = L[i]; dur = l["end"] - l["start"]; lt = t - l["start"]
    a_out = 1 - ease((t - (sc_end(i) - 0.2)) / 0.2) if i < len(L) - 1 else 1
    # left legibility gradient
    g = cairo.LinearGradient(0, 0, 1100, 0); g.add_color_stop_rgba(0, 0, 0, 0, 0.55); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.rectangle(0, 0, 1100, H); c.set_source(g); c.fill()
    # badge (no channel name until the Turkish rename)
    pill(c, "UZAY · TÜRKÇE", 110, 70, 26, GOLD, (0.05, 0.06, 0.12), 0.95)
    if i in LABEL:
        font(c, 20, False); e = c.text_extents(LABEL[i]); c.move_to(W - 60 - e[4], 92); c.set_source_rgba(1, 1, 1, 0.6); c.show_text(LABEL[i])
    cap = l["cap"]
    def ap(f):  # appearance of chunk at fraction f of the line
        if i == 0 and t < l["end"]: return 1.0, 1.0  # frame 0 fully composed
        x = (lt - f * dur) / 0.18; return ease(x) * a_out, back(x)
    x0, y1 = 120, 470
    if i == 2:
        a, p = ap(0.0); big(c, "AY'IN", x0, 400, 120, WHITE, a, sc=0.9 + 0.1 * p); big(c, "KARANLIK YÜZÜ", x0, 540, 120, (0.75, 0.8, 0.9), a, 760, 0.9 + 0.1 * p)
        a2, p2 = ap(0.45);
        if a2 > 0: stamp(c, 470, 690, a2, 0.6 + 0.4 * p2)
    elif i == 4:
        a, p = ap(0.0); big(c, "UZAYIN EN", x0, 400, 110, WHITE, a); big(c, "ŞAŞIRTICI GERÇEKLERİ", x0, 520, 110, GOLD, a, 1000)
        a2, p2 = ap(0.58)
        if a2 > 0:
            xx = x0
            for s, col in [("TÜRKÇE", CYAN), ("KISA", CYAN), ("DOĞRULANMIŞ", (0.3, 1, 0.75))]:
                xx += pill(c, s, xx, 580, 34, (0.05, 0.08, 0.16), col, a2 * 0.95) + 18
    elif i == 5:
        a, p = ap(0.0); big(c, "KARA DELİKLER", x0, 430, 112, WHITE, a, 940); a2, p2 = ap(0.0)
        big(c, "EVRENİN SONU", x0, 550, 112, GOLD, a2, 940)
        chips = [("DOĞRU BİLİNEN YANLIŞLAR", 0.0), ("AY SERİSİ", 0.25), ("UZAY VE PARA", 0.5), ("DÜNYA'NIN GELECEĞİ", 0.7)]
        xx, yy = x0, 610
        for s, f in chips:
            a3, p3 = ap(f)
            if a3 > 0:
                font(c, 28); wpx = c.text_extents(s)[4] + 34
                if xx + wpx > 1180: xx, yy = x0, yy + 66
                pill(c, s, xx, yy, 28, (0.9, 0.15, 0.13) if f == 0 else (0.05, 0.08, 0.16), WHITE, a3); xx += wpx + 16
    elif i == 6:
        a, p = ap(0.0); big(c, "HAFTADA 5 SHORTS", x0, 440, 104, WHITE, a, 1000)
        a2, p2 = ap(0.5); big(c, "ÇARŞAMBA: BELGESEL", x0, 560, 104, GOLD, a2, 1000)
    elif i == 8:
        a, p = ap(0.0); big(c, "EVRENİ MERAK EDİYORSAN", x0, 400, 84, WHITE, a, 1000); big(c, "DOĞRU YERDESİN", x0, 520, 120, GOLD, a, 1000)
        a2, p2 = ap(0.72)
        if a2 > 0:
            c.save(); c.translate(x0, 590); s = 0.7 + 0.3 * p2; c.scale(s, s)
            pill(c, "▶  ABONE OL", 0, 0, 52, (0.86, 0.1, 0.1), WHITE, a2); c.restore()
    else:
        a, p = ap(0.0); big(c, cap[0], x0, 430 if len(cap) > 1 else 500, 120, WHITE, a, 780 if i == 0 else 960, 0.9 + 0.1 * p)
        if len(cap) > 1:
            a2, p2 = ap(0.45); big(c, cap[1], x0, 580, 150, GOLD, a2, 780 if i == 0 else 960, 0.85 + 0.15 * p2)
    subtitle(c, t)
    arr = np.ndarray((H, W, 4), np.uint8, surf.get_data()).copy()
    return arr

ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-c:v", "libx264", "-preset", "medium", "-b:v", "12M", "-maxrate", "16M", "-bufsize", "24M", "-pix_fmt", "yuv420p", "-g", "60", OUT], stdin=subprocess.PIPE)
import os
KS = [int(x) for x in os.environ["ONLY"].split(",")] if os.environ.get("ONLY") else range(N)
for k in KS:
    t = k / FPS
    i = max(j for j in range(len(L)) if sc_start(j) <= t) if t > 0 else 0
    f = bg_frame(i, t)
    if i + 1 < len(L) and t > sc_end(i) - 0.35:  # crossfade into the next scene
        w = ease((t - (sc_end(i) - 0.35)) / 0.35); f = cv2.addWeighted(f, 1 - w, bg_frame(i + 1, t), w, 0)
    f = finish(f, k)
    tl = text_layer(t); al = tl[..., 3:4].astype(np.float32) / 255
    f = (f.astype(np.float32) * (1 - al) + tl[..., :3].astype(np.float32)).clip(0, 255).astype(np.uint8)
    if k in (0, int(L[2]["start"] * FPS) + 30, int(L[4]["start"] * FPS) + 150, int(L[5]["start"] * FPS) + 80, int(L[8]["start"] * FPS) + 100):
        cv2.imwrite(f"qa_{k:04d}.jpg", f)
    ff.stdin.write(f.tobytes())
    if k % 150 == 0: print(k, N, flush=True)
ff.stdin.close(); ff.wait()
