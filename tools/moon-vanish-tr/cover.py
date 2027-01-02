"""Cover for "Ay Bir Gece Kaybolsaydı Ne Olurdu?" (1280x720). Concept: the real Moon (NASA LRO) dissolving into dust on the right,
huge Turkish claim on the left, red ring on the vanishing edge. Variant A "AY YOK OLDU" / B "AY'SIZ BİR GECE"."""
import sys, math, numpy as np, cv2, cairocffi as cairo
W, H = 1280, 720; NASA = "/tmp/claude-0/work/nasa"
def moon_layer(size=600, cx=900, cy=380, seed=3):
    im = cv2.imread(f"{NASA}/GSFC_20171208_Archive_e000868.jpg"); h, w = im.shape[:2]
    g = cv2.cvtColor(cv2.resize(im, (400, 400)), cv2.COLOR_BGR2GRAY); ys, xs = np.where(g > 18); s = w / 400
    cr = im[int(ys.min() * s):int(ys.max() * s), int(xs.min() * s):int(xs.max() * s)]
    m = cv2.resize(cr, (size, size), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    bg = np.zeros((H, W, 3), np.float32)
    rng = np.random.default_rng(seed)
    for x, y, b in zip(rng.uniform(0, W, 900), rng.uniform(0, H, 900), rng.uniform(0.2, 1, 900) ** 3):
        cv2.circle(bg, (int(x), int(y)), 1, (b, b, b), -1, cv2.LINE_AA)
    yy, xx = np.mgrid[0:H, 0:W]
    bg += np.stack([0.10 * np.exp(-((xx - 900) ** 2 + (yy - 380) ** 2) / 2e5)] * 3, -1) * np.array([1.0, 0.7, 0.5])
    bg += np.array([0.09, 0.04, 0.02])
    # solid part: left of a ragged dissolve line
    x0 = cx - size // 2; y0 = cy - size // 2
    ly, lx = np.mgrid[0:size, 0:size]
    noise = cv2.resize(rng.standard_normal((12, 12)).astype(np.float32), (size, size), interpolation=cv2.INTER_CUBIC) * 40
    edge = size * 0.52 + noise
    solid = (lx < edge).astype(np.float32)
    inside = ((lx - size / 2) ** 2 + (ly - size / 2) ** 2 < (size / 2) ** 2).astype(np.float32)
    a = solid * inside
    roi = bg[y0:y0 + size, x0:x0 + size]
    bg[y0:y0 + size, x0:x0 + size] = roi * (1 - a[..., None]) + m * a[..., None]
    # dust: particles sampled from the dissolved part, drifting right/outward
    pts = np.argwhere((inside > 0) & (solid == 0))
    sel = pts[rng.choice(len(pts), 3200, replace=False)]
    for py, px in sel:
        col = m[py, px] * (0.95 - 0.5 * min(1.0, (px - edge[py, px]) / size * 2)); d = (px - edge[py, px]) / size
        dx = d * rng.uniform(120, 620); dy = rng.normal(0, 30) * d * 3
        r = max(1, int(3 * (1 - d) * rng.uniform(0.4, 1.2)))
        cv2.circle(bg, (int(x0 + px + dx), int(y0 + py + dy)), r, tuple(float(c) for c in col), -1, cv2.LINE_AA)
    bg = bg + cv2.GaussianBlur(bg, (0, 0), 6) * 0.35
    return (np.clip(bg, 0, 1) * 255).astype(np.uint8)
def draw(variant, out):
    base = moon_layer()
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    # vignette left for text
    g = cairo.LinearGradient(0, 0, 700, 0); g.add_color_stop_rgba(0, 0, 0, 0, 0.75); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.set_source(g); c.rectangle(0, 0, W, H); c.fill()
    c.select_font_face("Montserrat", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    lines = [("AY", (1, 1, 1)), ("YOK OLDU", (1.0, 0.8, 0.25))] if variant == "A" else [("AY'SIZ", (1, 1, 1)), ("BİR GECE", (1.0, 0.8, 0.25))]
    sizes = [190, 112] if variant == "A" else [150, 120]
    y = 290 if variant == "A" else 300
    for (s, col), sz in zip(lines, sizes):
        c.set_font_size(sz); c.move_to(48, y); c.text_path(s)
        c.set_source_rgba(0, 0, 0, 1); c.set_line_width(16); c.stroke_preserve(); c.set_source_rgba(*col, 1); c.fill(); y += sz * 1.02
    # small tag top-left
    c.set_font_size(30); c.set_source_rgba(1, 0.33, 0.28, 1)
    tw = c.text_extents("BU GECE 21:00")[4]
    c.new_path(); c.rectangle(48, 60, tw + 36, 52); c.fill(); c.set_source_rgba(1, 1, 1, 1); c.move_to(66, 97); c.show_text("BU GECE 21:00")
    # red ring on the dissolving edge + arrow
    c.new_path(); c.set_source_rgba(0.95, 0.15, 0.12, 1); c.set_line_width(9); c.arc(1010, 330, 120, 0, 2 * math.pi); c.stroke()
    c.set_line_width(10); c.move_to(1110, 560); c.line_to(1060, 450); c.stroke()
    c.move_to(1060, 450); c.line_to(1045, 490); c.move_to(1060, 450); c.line_to(1093, 475); c.stroke()
    a = np.ndarray((H, W, 4), np.uint8, surf.get_data()); al = a[..., 3:4].astype(np.float32) / 255
    outim = (base.astype(np.float32) * (1 - al) + a[..., :3].astype(np.float32)).clip(0, 255).astype(np.uint8)
    cv2.imwrite(out, outim)
if __name__ == "__main__":
    draw("A", sys.argv[1]); draw("B", sys.argv[2])
