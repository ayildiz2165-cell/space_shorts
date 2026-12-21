# Cosmos & Code — Channel Playbook

This file drives every scheduled production run. Read it fully before making a video.

## Channel
- Brand: **Cosmos & Code** — space wonders & AI skills. (YouTube display name: "CosmosAndCode".)
- Narration language: **English**. On-screen subtitles: **Turkish** (every video, every line). Shorts also keep big English keyword captions above the Turkish line.
- YouTube account (Windsor.ai, connector `youtube`): `231619`. Channel: https://www.youtube.com/channel/UCCJb4P4MoM8EObGZZrTBFig
- Instagram account (Windsor.ai, connector `instagram`): `17841463785247888` (@cosmosandcode, Creator). Connected 2026-12-20; Ayhan asked for every Short to be shared there as a Reel.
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
- Script 5–7 short lines (~60–85 words, 22–30 s). NO "follow/subscribe" line at the end — the last line must flow back into the first line so the Short loops (see "Shorts distribution rules").
- Visuals: procedural cairo animation (reuse drawing helpers from `tools/short01/`, but NOT its fade-in opening or CTA ending — those break the Shorts distribution rules), animated diagram per line, top badge ("SPACE FACT" gold or "AI SKILL" mint), English keyword captions at y≈1375 (key numbers/terms highlighted), Turkish subtitle box from y≈1450 (39 px, ≤2 lines). Nothing in the bottom 350 px or right 150 px.
- Title: hook ≤ 55 chars + emoji + ` | Türkçe Altyazılı #shorts`. Category 28. made_for_kids false. Description: first line `🇹🇷 Türkçe altyazılı · English narration`, then English hook, one Turkish line, hashtags incl. #türkçealtyazılı #uzay #yapayzeka #bilim. Tags include "türkçe altyazılı" and "turkish subtitles".

### Long video
- 1920x1080, 30 fps, 6–9 minutes, 5–7 chapters with title cards, animated diagrams per chapter.
- Script ~900–1300 words. Turkish subtitles bottom-center (full sentences, ≤2 lines, dark box) — no English captions.
- Title ends with ` | Türkçe Altyazılı` (keep the hook part ≤ 65 chars). Description: first line `🇹🇷 Türkçe altyazılı · English narration`, English summary, Turkish summary, chapter timestamps, hashtags incl. #türkçealtyazılı; tags include "türkçe altyazılı" and "turkish subtitles".

## Professional production standard (non-negotiable)
Ayhan expects top-tier, professional videos. Every video must meet all of these:
- **Hook (0–2 s):** open on the most surprising claim/visual, no intro, no logo sting. Long videos: state the payoff in the first 15 s and open a loop ("…and number 1 breaks physics").
- **Retention rhythm:** something changes on screen every 2–4 s (new diagram element, zoom/pan, counter, color shift). Long videos: a pattern interrupt every 20–40 s, a mini-recap at each chapter end.
- **Motion design:** eased motion only (no linear pops), consistent 2-font system (Montserrat Bold + Regular), safe margins, consistent brand palette; diagrams labeled clearly; every number animated.
- **Sound design:** add subtle generated whoosh on scene changes and soft "pop" on key numbers (numpy synthesis, ≤ -18 dB), music ducked under voice, no clipping, loudnorm -14 LUFS.
- **Narration:** short sentences, conversational, second person ("you"), one idea per sentence, no filler. Read it once aloud in your head: cut anything that doesn't add.
- **Ending:** Shorts loop back to the hook visually when possible; long videos end with a teaser for a related video and a subscribe line (no long outro).
- **QA before upload:** check stills at the busiest moments and longest Turkish line, check audio levels (max ≤ -1 dB), watch the first and last 5 s of the final file. If anything looks amateur, fix it before uploading.

## Cinematic visual standard (Ayhan, 2026-12-20 — non-negotiable)
Ayhan wants visuals that are much more professional, eye-catching and **realistic**. Flat 2D vector diagrams alone are no longer enough. Every video must have:
1. **Realistic 3D hero shots for Space.** Render planets/stars/black holes in Blender (`pip install --break-system-packages bpy`, tested 5.3.1; start from `tools/blender/planet_template.py`). Use Cycles CPU, AgX "Punchy", a Principled BSDF with layered noise/wave textures (craters, bands, clouds), a volumetric or Fresnel atmosphere rim, a sun lamp at a grazing angle (terminator visible), and a real starfield (not a black void). Cost on this machine is ~18 s per 540×960 frame at 24 samples, so don't render full animations. Render **3–6 high-res stills or short ≤ 48-frame sequences** at full 1080×1920 and animate them in compositing (step 2).
2. **2.5D camera motion on every shot.** Slow eased push-in/pull-out (3–8 %), parallax between ≥ 3 depth layers (far stars, nebula haze, subject, foreground particles), rotation of the planet texture, and a light sweep. Nothing on screen is ever static.
3. **Film finish on every frame.** Subtle bloom/glow on bright areas, a vignette, fine film grain (animated, 2–3 %), light chromatic aberration at the edges, a color grade (teal shadows, warm highlights for Space; navy and cyan for AI), and motion blur on fast moves (blend 2–3 subframes).
4. **Realistic scale cues.** Show sizes and distances with Earth or a human-made object in frame, true colors, and labelled callout lines that draw on with easing.
5. **AI Skills look premium too.** Use glassmorphism cards (blurred translucent panels, soft shadows), glowing node graphs with particles flowing along the edges, typewriter-animated prompts and outputs, depth of field behind the active card, and a gentle 3D tilt/parallax on the cards. No flat clip-art.
6. **Transitions.** Use match cuts, whip pans with motion blur, zoom-through, or light-leak flashes synced to whooshes. Never hard-cut between unrelated layouts.
7. **Real NASA imagery (enabled 2026-12-20).** NASA images are public domain. They are the first choice for Space hero shots, finished with the same 2.5D motion and film finish. Access from the sandbox (all allowed 2026-12-20): to search, use `https://images-api.nasa.gov/search?q=<terms>&media_type=image|video` (JSON; `collection.items[].data[0].nasa_id`). To get the files, list them at `https://images-assets.nasa.gov/image/<NASA_ID>/collection.json` (use `/video/` for videos), then download `~orig.jpg` / `~large.jpg` or the mp4. Read the title/description at `.../metadata.json`. NASA video clips and visualizations (b-roll for long videos) are also available from the Scientific Visualization Studio, which now lives at `https://science.nasa.gov/svs/` (old svs.gsfc.nasa.gov links redirect there). Always check `metadata.json` to confirm that the image really shows what the narration says, and whether it is a photo, an artist's concept or a simulation. Label concepts/simulations on screen ("Artist's concept" / "Simulation"). Add "Images: NASA/JPL-Caltech" (or the credited center) to the description. Never imply that NASA endorses the channel.
8. **QA for "wow".** Before the final render, look at 4 stills (frame 0, busiest, mid, last). Each must look like it came from a professional science channel. If any frame looks flat, cheap or empty, improve it before uploading. Check the render time budget early: render 1 test still per scene first.

## Shorts distribution rules (why views stall after a few hours — MUST follow)
Every Short is first shown to a small seed audience; YouTube widens distribution only if that group watches instead of swiping and watches to the end (often rewatching). If not, the Short stops getting impressions — that is the "views in the first hours, then flat" pattern. Our first two Shorts stalled at ~1,000 and ~450 views. Fixes, applied to every Short from now on:
1. **Frame 0 is the thumbnail.** The very first frame must already be fully composed: the hook claim in huge text (≤ 6 words) on the main visual, at full opacity. No fade-ins, no title cards, no logo, no empty starfield. Scroll-stopping contrast.
2. **Payoff before 1.5 s.** The first spoken words state the surprising claim ("A day on Venus lasts longer than its year."). No "Did you know", no setup.
3. **22–30 s total.** Speech speed ~1.15, gaps ≤ 0.15 s, no silent tail. Cut any line that doesn't raise curiosity or pay it off.
4. **Seamless loop.** The last line and last frame lead straight back into the first (e.g. end on "…and that's why on Venus—" cutting to the opening line), so viewers rewatch without noticing. Never end with a CTA or outro.
5. **Open a curiosity gap in line 1 and close it only in the last 3 seconds.**
6. **Visual change every 1.5–2 s** (zoom, new element, number tick, color flash). Captions: English keyword chunks 1–3 words; Turkish subtitle box stays, but smaller (34 px) and lower contrast so it doesn't compete with the hook.
7. **Comment bait without asking:** include one mildly debatable or surprising detail viewers want to react to.
8. **Consistency:** stay in the two series; the seed audience gets better as YouTube learns who our viewers are.
9. Views also come in later from long videos (search + suggested). Long-video titles must contain a searched keyword, and every long video ends by pointing to a related video.

## Growth targets (ambitious; review weekly)
| By | Subscribers | Monthly views | Other |
|---|---|---|---|
| End of month 1 (2027-01-20) | 500 | 50,000 | Avg. Shorts viewed-vs-swiped ≥ 70 %, long-video avg. view % ≥ 40 % |
| End of month 3 (2027-03-20) | 3,000 | 300,000 | ≥ 1 video over 100k views |
| End of month 5 (2027-05-20) | 10,000 | 1,000,000 | YouTube Partner Program eligible (1,000 subs + 4,000 watch hours or 10M Shorts views in 90 days) |

## Analytics & learnings
A daily analytics run reads Windsor `youtube` data (fields: video, video_title, published_at, views via video_view_count, average_view_duration, average_view_percentage, likes, comments, shares, subscribers_gained, engaged_views, traffic_source, country) **and Windsor `instagram` data for account `17841463785247888` (per-Reel plays/views, likes, comments, shares, saves, follower count; call get_fields first; reply to genuine Instagram comments too)**, compares YouTube vs Instagram per video, and writes conclusions here. **Production runs must apply every active learning below.**

### Active learnings (newest first; max 15, merge or retire old ones)
- **(2026-12-21) Measured: viewed 52 % / swiped 48 % (YouTube Studio, reported by Ayhan).** Target ≥ 70 %. Confirms the opening is the bottleneck, not the topic: half the seed audience leaves before the first word lands. Every Short's frame 0 must pass the "mute + 2-second thumb test": hook text ≤ 6 words, huge, high-contrast, on a striking close-up visual, already moving at frame 0. Prefer bright/saturated first frames over dark starfields.
0. **(2026-12-20 evening) Both Shorts stalled after the seed test** (Venus ~1,059 views, AI ~455). Diagnosis: slow first frame (fade-in title), 31–34 s with a CTA ending that kills the loop. Apply the "Shorts distribution rules" section strictly. Space Shorts outperform AI Shorts so far (~2.3×) — make AI Shorts more visual and paradox-driven ("AI can't count the letters in strawberry — here's why").
_Last review: 2026-12-20 (day 1, n = 1 video — treat as hypotheses until ≥ 5 videos per series)._
1. **Windsor analytics lag 2–3 days.** Per-video retention/traffic/country/comments came back empty on day 1; only `video_view_count` / `video_like_count` (Data - Video table) are live. Daily runs: use those for "today vs yesterday" and judge retention only on videos ≥ 3 days old.
2. **Counter-intuitive "X is longer/bigger than Y" fact hooks work for Space Shorts.** "A Day on Venus Is Longer Than Its Year 🤯" got 488 views + 12 likes (2.5 % like rate, healthy) in ~11 h with 1 subscriber — the feed tested it. Keep Space Shorts as one paradox stated in the title AND in the first spoken line.
3. **Never label a video "Türkçe Altyazılı" unless the uploaded file really has Turkish subtitles.** The live Venus Short (Xcb5IHjt4PA) has English captions only. Mismatched labels hurt trust and the Turkish audience's retention. QA step: check a still with the Turkish box before upload.
4. **Keep Shorts ≈ 30–35 s.** The 34 s Venus Short is the baseline; don't go longer until retention data shows ≥ 70 % viewed-vs-swiped.
5. **Use timely, settled-astronomy hooks** (solstice, perihelion, meteor showers): evergreen facts with a calendar reason to watch now.

### Experiments queue
- **Running:** baseline = Venus Short (paradox hook, 34 s). Re-check its retention + traffic source on 2026-12-23.
- Test hook styles: question vs. shocking number vs. "you've been lied to" framing (log the style per video in the topic log's Topic column, e.g. "[hook: number]").
- Test Shorts length: ~30 s vs. ~45 s (after 3 Shorts at ~30 s).
- Test title formats on long videos: number list vs. "How X really works" (first two long videos: one of each).
- Test Space vs. AI Skills Shorts on views/subscriber — decide series weighting after 2 weeks.
- Pin a comment with a question on every video (e.g. "Did you know this? 🇹🇷 Biliyor muydun?") to seed comments; compare comment rate.

### Topic ideas (high-potential, not yet in the topic log)
- [Space · Short · timely 21 Dec] Winter solstice: the shortest day isn't the day with the latest sunrise (equation of time).
- [Space · Short · timely early Jan] Earth is closest to the Sun in January — so why is it winter? (perihelion ~Jan 3)
- [Space · Short · timely Jan 3–4] The Quadrantids: the meteor shower from a "dead" comet/asteroid, with a peak only a few hours long.
- [Space · Long] 7 planets too weird to be real (diamond rain, glass rain, a planet hotter than some stars…).
- [Space · Short] Neutron star: one teaspoon weighs about as much as a mountain.
- [Space · Short] Sunlight you see is ~8 minutes old — but the energy is thousands of years old.
- [AI · Long] How ChatGPT-style models actually predict the next word (tokens explained simply).
- [AI · Long] How AI reads your files: RAG explained simply.
- [AI · Short] One prompt trick: give the AI an example of the answer you want (few-shot), before/after cards.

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
6. **Shorts only — cross-post to Instagram as a Reel** with Windsor `instagram_create_video_post` (account `17841463785247888`, same raw GitHub video_url, `share_to_feed: true`, `is_ai_generated: true` because the narration is AI TTS). Caption: English hook + emoji, one Turkish line, `🇹🇷 Türkçe altyazılı · English narration`, `Follow @cosmosandcode for a new space & AI video every day.`, then 8–10 hashtags (no #shorts; use #reels + topic tags + #uzay/#yapayzeka #bilim #türkçealtyazılı). Only post files that really have Turkish subtitles. Long videos are not cross-posted.
7. Add the YouTube URL (and Instagram media id) to the log, commit, push.

## Topic log (never repeat a topic)
| Date | Format | Series | Topic | YouTube |
|---|---|---|---|---|
| 2026-12-20 | Short | Space | A day on Venus is longer than its year (English captions only) | https://www.youtube.com/watch?v=Xcb5IHjt4PA |
| 2026-12-20 | Short | Space | Same, re-rendered with Turkish subtitles — file `videos/2026-12-20-venus-day-longer-than-year-tr.mp4`, NOT uploaded to YouTube (daily limit); posted to Instagram as Reel (media 18082970360773809) | — |
| 2026-12-20 | Short | AI Skills | Why AI guesses instead of saying "I don't know" (next-word prediction + accuracy-only grading; fix prompt) [hook: paradox] — file `videos/2026-12-20-why-ai-guesses.mp4`; Instagram Reel media 18508411573108203 | https://www.youtube.com/watch?v=c8u1V7H9zbc |
