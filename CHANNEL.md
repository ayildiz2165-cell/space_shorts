# Cosmos & Code — Channel Playbook

This file drives every scheduled production run. Read it fully before making a video.

## Channel
- Brand: **Cosmos & Code** — space wonders & AI skills. (YouTube display name: "CosmosAndCode".)
- Narration language: **English**. On-screen subtitles: **Turkish** (every video, every line). Shorts also keep big English keyword captions above the Turkish line.
- YouTube account (Windsor.ai, connector `youtube`): `231619`. Channel: https://www.youtube.com/channel/UCCJb4P4MoM8EObGZZrTBFig
- Owner: Ayhan (writes in Turkish; report to him in Turkish).
- Brand assets: `brand/` (profile, banner, sample thumbnails). Palette: deep navy background, gold (#FFC738) for space, cyan/mint (#40D9FF / #4DFFBF) for AI.

## Publishing setting
- **privacy_status: public**  (Ayhan approved public publishing on 2026-12-20.)
- Windsor plan limit: **1 YouTube upload per day** (resets midnight Pacific = 11:00 Istanbul). Never try a second upload the same day.

## Weekly schedule (one upload per day)
| Day | Format | Series |
|---|---|---|
| Mon | Long video | AI Skills |
| Tue | Short | Space |
| Wed | Long video | Space |
| Thu | Short | AI Skills |
| Fri | Long video | AI Skills |
| Sat | Short | Space |
| Sun | Short | AI Skills |

## Series rules
### Space
- Settled astronomy only; verify every number with a web search. No news, no speculation as fact.
### AI Skills (education)
- Original, practical value: explain one concept or one technique per video with animated diagrams (e.g. how RAG works, how LLMs predict tokens, prompt patterns that actually work, embeddings, agents, evaluating AI answers, AI for spreadsheets/reports).
- Show concrete example prompts and outputs as on-screen text cards you write yourself. No screen recordings of third-party apps, no logos, no "top 10 tools" lists copied from elsewhere (YouTube treats rehashed tutorials as inauthentic).
- Facts about specific products/models change fast: verify with web search, prefer timeless concepts.
- Never cover health, finance or legal advice.

## Formats
### Short
- 1080x1920, 30 fps, 28–45 s, one idea, hook in the first 2 seconds.
- Script 6–9 short lines (~90–110 words). Last line = "Follow for a new video every day."
- Visuals: procedural cairo animation (start from `tools/short01/`), animated diagram per line, top badge ("SPACE FACT" gold or "AI SKILL" mint), English keyword captions at y≈1375 (key numbers/terms highlighted), Turkish subtitle box from y≈1450 (39 px, ≤2 lines). Nothing in the bottom 350 px or right 150 px.
- Title ≤ 60 chars + emoji + `#shorts`. Category 28. made_for_kids false. Description: English hook + one Turkish line + hashtags incl. Turkish ones (#uzay #yapayzeka #bilim).

### Long video
- 1920x1080, 30 fps, 6–9 minutes, 5–7 chapters with title cards, animated diagrams per chapter.
- Script ~900–1300 words. Turkish subtitles bottom-center (full sentences, ≤2 lines, dark box) — no English captions.
- Description: English summary, Turkish summary, chapter timestamps, hashtags.

## Thumbnails (long videos)
- Always make one with `python3 tools/thumb.py videos/<slug>.png --series space|ai --l1 ".." --l2 ".." [--badge ..] [--visual planet|blackhole|sun|brain|chip] [--hue 0..1]`. See `brand/samples/`.
- 2 lines, max 4 words total, English, curiosity gap ("TOO WEIRD", "NOBODY TELLS YOU"), number if possible. Vary hue/visual every time.
- Look at the PNG before uploading. Set it with `youtube_update_video_thumbnail` (channel is phone-verified).
- Titles: curiosity + keyword, ≤ 65 chars, e.g. "7 Planets Too Weird to Be Real", "How AI Reads Your Files (RAG Explained Simply)".

## Quality bar
- Every video must look and sound different from the last: vary palette, layout, diagram types, music key. Never reuse a template unchanged (YouTube judges the channel as a whole).
- Before rendering, draw stills at the busiest moments (incl. the longest Turkish line) and look at them. Fix overflow/overlap.
- Audio: Kokoro TTS (`am_michael`, speed ~1.08) + soft generated pad music ~-20 dB under voice, loudnorm I=-14.

## Pipeline
1. Kokoro model: `curl -sSL -o kokoro.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx` and `voices-v1.0.bin` from the same release; `pip install --break-system-packages kokoro-onnx soundfile cairocffi`.
2. Write the English narration and the Turkish subtitle for each line, then tts.py / render.py / music.py for this video, render, mix.
3. Save to `videos/YYYY-MM-DD-slug.mp4` (< 95 MB), scripts to `tools/<slug>/`, append to the log, commit, push to `main`.
4. Upload with Windsor `youtube_upload_video`, video_url = `https://raw.githubusercontent.com/ayildiz2165-cell/space_shorts/main/videos/<file>`, privacy per the setting above.
5. Add the video to its series playlist with Windsor `youtube_add_video_to_playlist`: Space → `PLZHizmwtwtOk` ("Space Facts"), AI Skills → `PLdIjECFRZ4mc` ("AI Skills").
6. Add the YouTube URL to the log, commit, push.

## Topic log (never repeat a topic)
| Date | Format | Series | Topic | YouTube |
|---|---|---|---|---|
| 2026-12-20 | Short | Space | A day on Venus is longer than its year (English captions only) | https://www.youtube.com/watch?v=Xcb5IHjt4PA |
| 2026-12-20 | Short | Space | Same, re-rendered with Turkish subtitles — file `videos/2026-12-20-venus-day-longer-than-year-tr.mp4`, NOT uploaded (daily limit) | — |
