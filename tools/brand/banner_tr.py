"""Turkish channel-name banners (2560x1440; desktop strip y 508-931, all-device safe area 1546x423 centred).
Real NASA Moon (LRO, GSFC e000868) + Earth (Blue Marble, GSFC e001386), warm-gold/navy brand palette.
usage: NASA=<dir with near.jpg, earth.jpg> python3 banner_tr.py"""
import os, math, numpy as np, cv2, cairocffi as cairo
W, H = 2560, 1440
NASA = os.environ["NASA"]; OUT = os.path.join(os.path.dirname(__file__), "..", "..", "brand")
GOLD = (1.0, 0.78, 0.22); WHITE = (1, 1, 1); SOFT = (0.82, 0.86, 0.95)
rng = np.random.default_rng(4)

def background():
    img = np.zeros((H, W, 3), np.float32); img[:] = (0.07, 0.035, 0.02)   # deep navy (BGR)
    acc = np.zeros((90, 160), np.float32)
    for k, sz in enumerate([3, 6, 12, 24]):
        n = rng.standard_normal((sz, sz * 2)).astype(np.float32)
        acc += cv2.resize(n, (160, 90), interpolation=cv2.INTER_CUBIC) / (k + 1)
    acc = np.clip((acc - acc.mean()) / acc.std() * 0.5 + 0.15, 0, 1) ** 1.8
    neb = cv2.resize(acc, (W, H), interpolation=cv2.INTER_CUBIC)[..., None]
    xs = np.linspace(0, 1, W)[None, :, None]
    img += neb * (np.array([0.45, 0.18, 0.30]) * (1 - xs) + np.array([0.15, 0.25, 0.45]) * xs) * 0.35
    for n, s, b in [(2600, 1, 0.7), (500, 2, 0.9), (80, 3, 1.0)]:
        for x, y, br in zip(rng.integers(0, W, n), rng.integers(0, H, n), rng.uniform(0.3, b, n)):
            cv2.circle(img, (int(x), int(y)), s, (br, br, br), -1, cv2.LINE_AA)
    return img

def paste(img, path, cx, cy, R, x, y, r, sun_dx=-1.0):
    src = cv2.imread(path).astype(np.float32) / 255
    s = r / R; M = np.float32([[s, 0, x - cx * s], [0, s, y - cy * s]])
    lay = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_AREA)
    YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt((XX - x) ** 2 + (YY - y) ** 2)
    m = np.clip(r - d, 0, 1.5) / 1.5
    sh = np.clip(0.75 + 0.9 * ((XX - x) * sun_dx) / r, 0.12, 1.0)      # soft terminator
    glow = np.exp(-((d - r) / (r * 0.12)) ** 2) * (d > r) * 0.35
    img += glow[..., None] * np.array([1.0, 0.75, 0.45]) if path.endswith("earth.jpg") else glow[..., None] * 0.5
    img[:] = img * (1 - m[..., None]) + lay * (m * sh)[..., None]

def finish(img):
    hi = np.clip(img - 0.7, 0, None); img = img + cv2.GaussianBlur(hi, (0, 0), 25) * 0.8
    YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
    v = 1 - 0.35 * np.clip(((XX - W / 2) / (W / 2)) ** 2 + ((YY - H / 2) / (H / 2)) ** 2 - 0.3, 0, 1)
    return (np.clip(img * v[..., None], 0, 1) * 255).astype(np.uint8)

def text(c, s, x, y, size, rgb, w=cairo.FONT_WEIGHT_BOLD, spacing=0, a=1.0):
    c.select_font_face("Montserrat", cairo.FONT_SLANT_NORMAL, w); c.set_font_size(size)
    widths = [c.text_extents(ch)[4] for ch in s]; tw = sum(widths) + spacing * (len(s) - 1)
    xx = x - tw / 2
    for ch, wd in zip(s, widths):
        c.move_to(xx, y); c.text_path(ch); xx += wd + spacing
    c.set_source_rgba(0, 0, 0, 0.55 * a); c.set_line_width(size * 0.08); c.stroke_preserve()
    c.set_source_rgba(*rgb, a); c.fill()
    return tw

def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def pill(c, s, y):
    c.select_font_face("Montserrat", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(34)
    tw = c.text_extents(s)[4]; w = tw + 90
    rrect(c, W / 2 - w / 2, y - 38, w, 76, 38); c.set_source_rgba(*GOLD, 1); c.fill()
    c.move_to(W / 2 - tw / 2, y + 12); c.set_source_rgba(0.04, 0.05, 0.12, 1); c.show_text(s)

def build(name, draw_title):
    img = background()
    paste(img, f"{NASA}/near.jpg", 1621, 1621, 1375, 360, 720, 205, sun_dx=1.0)
    paste(img, f"{NASA}/earth.jpg", 638, 638, 551, 2215, 720, 225, sun_dx=-1.0)
    base = finish(img)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    draw_title(c)
    text(c, "UZAYIN SIRLARI  ·  DOĞRU BİLİNEN YANLIŞLAR  ·  TÜRKÇE", W / 2, 810, 40, SOFT, cairo.FONT_WEIGHT_NORMAL, 2)
    pill(c, "HER GÜN YENİ SHORT  ·  ÇARŞAMBA & CUMARTESİ UZUN VİDEO", 885)
    surf.flush()
    ov = np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4).astype(np.float32) / 255
    out = base.astype(np.float32) / 255 * (1 - ov[..., 3:4]) + ov[..., :3]
    out = (np.clip(out, 0, 1) * 255).astype(np.uint8)
    cv2.imwrite(os.path.join(OUT, name), out, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    return out

def title_a(c):   # UZAY BİLİMİ + TR badge
    tw = text(c, "UZAY BİLİMİ", W / 2 - 95, 720, 170, WHITE, spacing=4)
    x = W / 2 - 95 + tw / 2 + 40
    rrect(c, x, 575, 190, 160, 26); c.set_source_rgba(*GOLD, 1); c.fill()
    c.select_font_face("Montserrat", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(120)
    e = c.text_extents("TR"); c.move_to(x + 95 - e[4] / 2 - e[0], 707); c.set_source_rgba(0.04, 0.05, 0.12, 1); c.show_text("TR")

def title_b(c):   # UZAY MERAKI / TÜRKİYE
    text(c, "UZAY MERAKI", W / 2, 680, 158, WHITE, spacing=4)
    tw = text(c, "TÜRKİYE", W / 2, 750, 56, GOLD, spacing=22)
    c.set_source_rgba(*GOLD, 0.9); c.set_line_width(4)
    for sgn in (-1, 1):
        x0 = W / 2 + sgn * (tw / 2 + 30); c.move_to(x0, 731); c.line_to(x0 + sgn * 150, 731); c.stroke()

a = build("banner_uzay_bilimi_tr_2560x1440.png", title_a)
b = build("banner_uzay_meraki_turkiye_2560x1440.png", title_b)
