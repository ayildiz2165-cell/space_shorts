"""Turn an Instagram Reel cut into the YouTube Shorts version for Ayhan's manual upload:
covers the "TAMAMI YOUTUBE'DA" pill (y=230, h=60) with an opaque wider "TAM VİDEO BAĞLANTIDA" pill. Audio is copied.
usage: python3 tools/yt_short_pill.py in-reel.mp4 out-yt-short.mp4 [start_second]
New videos: better to render the YouTube version directly with this pill text."""
import sys, math, subprocess, tempfile, os
import cairocffi as cairo
src, out = sys.argv[1:3]; t0 = sys.argv[3] if len(sys.argv) > 3 else "1.0"
TXT = "TAM VİDEO BAĞLANTIDA"; S = 30
s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1080, 1920); c = cairo.Context(s)
c.select_font_face("Montserrat", 0, cairo.FONT_WEIGHT_BOLD); c.set_font_size(S)
tw = c.text_extents(TXT)[4]; tri = 24; w = max(tw + 14 + tri + 50, 480); h = S + 34; x = 540 - w / 2; y = 228; r = h / 2
c.arc(x + w - r, y + r, r, -math.pi / 2, math.pi / 2); c.arc(x + r, y + r, r, math.pi / 2, 1.5 * math.pi); c.close_path()
c.set_source_rgba(1.0, 0.78, 0.22, 1); c.fill()
c.set_source_rgba(0.04, 0.05, 0.12, 1); tx = 540 - (tw + 14 + tri) / 2; c.move_to(tx, y + 43); c.show_text(TXT)
ax = tx + tw + 14; c.move_to(ax, y + 23); c.line_to(ax + tri, y + 23); c.line_to(ax + tri / 2, y + 43); c.close_path(); c.fill()
png = os.path.join(tempfile.mkdtemp(), "pill.png"); s.write_to_png(png)
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-i", png, "-filter_complex", f"[0:v][1:v]overlay=0:0:enable='gte(t,{t0})'",
                "-c:v", "libx264", "-preset", "medium", "-b:v", "9M", "-maxrate", "12M", "-bufsize", "18M", "-pix_fmt", "yuv420p",
                "-c:a", "copy", "-movflags", "+faststart", out], check=True)
