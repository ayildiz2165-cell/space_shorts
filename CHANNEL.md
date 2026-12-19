# Space Shorts — Channel Playbook

This file drives every scheduled production run. Read it fully before making a video.

## Channel
- Niche: mind-blowing space & astronomy facts, English, global audience.
- YouTube account (Windsor.ai, connector `youtube`): `231619`
- Owner: Ayhan (writes in Turkish; report to him in Turkish).

## Publishing setting
- **privacy_status: unlisted**  ← Ayhan approves the style first. Switch to `public` only when he says so.

## Formats
### Daily Short (every day)
- 1080x1920, 30 fps, 28–45 s, one fact, hook in the first 2 seconds.
- Script: 6–9 short lines, ~90–110 words. Line 1 = the hook claim. Last line = "Follow for a new space fact every day."
- Visuals: procedural cairo animation (see `tools/short01/`), animated counters/diagrams per line, big word-chunk captions at y≈1420 with key numbers highlighted gold, "SPACE FACT" badge on top. Keep text out of the bottom 350 px and right 150 px.
- Title: ≤ 60 chars + emoji + `#shorts`. Category 28 (Science & Technology). made_for_kids false.

### Long video (Tuesday & Friday)
- 1920x1080, 30 fps, 6–9 minutes, one theme explored as 5–7 chapters (e.g. "7 Planets Weirder Than You Think").
- Script ~900–1300 words, chapter title cards, animated diagrams per chapter, burnt-in captions bottom-center, chapters listed with timestamps in the description.
- Also produce a 1280x720 thumbnail (big 3–4 word text, one bold visual) and set it with `youtube_update_video_thumbnail` (needs verified channel; skip silently if refused).

## Quality bar
- Facts must be settled astronomy; double-check every number with a web search before scripting. No news, no speculation presented as fact, no health/finance.
- Every video must look and sound different from the last: vary palette, layout, diagram types, music key. Never reuse a template unchanged (YouTube "inauthentic content" policy judges the channel as a whole).
- Before rendering, draw stills at the busiest moments and look at them. Fix overflow/overlap.
- Audio: Kokoro TTS (`am_michael`, speed ~1.08) + soft generated pad music at ~-20 dB under voice, loudnorm I=-14.

## Pipeline
1. Kokoro model: `curl -sSL -o kokoro.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx` and `voices-v1.0.bin` from the same release; `pip install --break-system-packages kokoro-onnx soundfile cairocffi`.
2. Write tts.py / render.py / music.py for this video (start from `tools/short01/`), render, mix.
3. Save to `videos/YYYY-MM-DD-slug.mp4` (< 95 MB), copy the scripts to `tools/<slug>/`, append the topic to the log below, commit, push to `main`.
4. Upload with Windsor `youtube_upload_video`, video_url = `https://raw.githubusercontent.com/ayildiz2165-cell/space_shorts/main/videos/<file>`, privacy per the setting above.
5. Append the YouTube URL to the log, commit, push.

## Topic log (never repeat a topic)
| Date | Format | Topic | YouTube |
|---|---|---|---|
| 2026-12-20 | Short | A day on Venus is longer than its year | https://www.youtube.com/watch?v=Xcb5IHjt4PA |
