# Cosmos & Code — Channel Playbook

This file drives every scheduled production run. Read it fully before making a video.

## Channel
- Brand: **Cosmos & Code** — space wonders & AI skills. (YouTube display name: "CosmosAndCode".)
- Narration language: **English**. On-screen subtitles: **Turkish** (every video, every line). Shorts also keep big English keyword captions above the Turkish line.
- **YouTube account (Windsor.ai, connector `youtube`): `242267`.** Channel: https://www.youtube.com/channel/UC4uaES0J5-PDlKVVRmzr5Cg (display name "Cosmos TV" since 2026-12-21, formerly "Video Arena TV"; 4,500 subscribers, 1.69M lifetime views; moved here 2026-12-21). Always pass `accounts: ["242267"]` to get_data and `account: "242267"` to every write.
- Retired channel (do NOT upload): account `231619`, https://www.youtube.com/channel/UCCJb4P4MoM8EObGZZrTBFig (first 3 videos live there). Account `242257` is an empty duplicate — ignore.
- Instagram account (Windsor.ai, connector `instagram`): `17841463785247888` (@cosmosandcode, Creator). Connected 2026-12-20; Ayhan asked for every Short to be shared there as a Reel.
- Owner: Ayhan (writes in Turkish; report to him in Turkish).
- Brand assets: `brand/` (profile, banner, sample thumbnails). Palette: deep navy background, gold (#FFC738) for space, cyan/mint (#40D9FF / #4DFFBF) for AI.

## Publishing setting
- **privacy_status: public**  (Ayhan approved public publishing on 2026-12-20.)
- Windsor plan limit: **1 YouTube upload per day** (resets midnight Pacific = 11:00 Istanbul). Never try a second upload the same day.

## LANGUAGE SWITCH (Ayhan, 2026-12-21 22:13) — overrides every older language rule below
- Target: **Turkish narration + English on-screen subtitles.** Titles and descriptions lead in Turkish (keep a short English line + English tags so search still finds us); label "English subtitles" instead of "Türkçe Altyazılı".
- STATUS: **waiting for a Turkish voice engine** (Kokoro has no Turkish). Until Ayhan picks one and it is set up here, keep producing with English narration + Turkish subtitles exactly as before.

## Weekly schedule (one upload per day) — changed by Ayhan 2026-12-21 21:40: SPACE ONLY
| Day | Format | Series |
|---|---|---|
| Mon | Long video | Space |
| Tue | Short | Space |
| Wed | Long video | Space |
| Thu | Short | Space |
| Fri | Long video | Space |
| Sat | Short | Space |
| Sun | Short | Space |
**The AI Skills series is discontinued (Ayhan, 2026-12-21). Every video — Shorts and long — is Space.** Ignore any AI Skills rules, topic ideas or playlist below; they are kept only as history.

## AI-generated people (Ayhan, 2026-12-21)
Every video should feature people created by AI (fictional only): e.g. an astronaut looking at Saturn, an astronomer under the Milky Way, a scientist at a screen, a viewer reacting. Use 1–3 shots per Short and 4–8 per long video, as hero/b-roll images with 2.5D motion (slow push-in, parallax), matched to the narration.
- Generate with Gamma `generate_image` (type "photo"; sizePreset "story" for Shorts, "banner" for long videos), download the returned `cdn.gamma.app` URL. Prompt: photorealistic, cinematic light, 85 mm, shallow depth of field, "fictional person", "no text, no logos".
- Never depict a real or famous person, never a real astronaut's name/likeness, no agency logos/patches. People must not appear to say something they didn't (no lip-synced fake speech); the narrator stays an off-screen voice.
- Description must include: "Visuals include AI-generated imagery." Ayhan will tick YouTube's "Altered or synthetic content" box in Studio when the people look photorealistic (the upload API can't set it).
- STATUS (2026-12-21 16:10): `cdn.gamma.app` download WORKS (tested, 1536x2752 JPG). Credits are the limit: ~220 left after the test (70 per image ≈ 3 images). Spend at most 1 new image per Short and 2 per long video; reuse images in `brand/people/` (save every new one there with a descriptive name) when they fit. If Gamma reports insufficient credits, produce without new people, reuse a stock one if it fits, and tell Ayhan in the final message.
- SECOND SOURCE — Canva (free plan, ~20 AI uses/month, shared with other Canva AI): 1) `generate-image` (prompt as above, aspectRatio PORTRAIT_9_16 or LANDSCAPE_16_9) → MEDIA id; 2) `create-design` with brief "A single full-bleed page that shows only the referenced photo, edge to edge, no text, no other elements", format "Instagram Story" (Shorts) or "YouTube Thumbnail"/"Presentation (16:9)" (long), references [MEDIA id]; 3) `export-design` jpg quality 92 at 1080x1920 / 1920x1080; 4) curl the returned `export-download.canva.com` URL. Look at the result: if Canva added anything besides the photo, crop or discard. STATUS (2026-12-21 16:14): WORKS — export-download.canva.com allowed and tested (clean full-bleed 1080x1920, nothing added by Canva).
- Budget per week: alternate sources (Gamma first while credits last, then Canva). Max 1 new image per Short, 2 per long video; reuse `brand/people/` otherwise.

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

### Daily metrics log (YouTube lifetime; IG = Instagram)
| Date (run) | Subs | Channel views | Venus Short | AI Short | IG followers | Notes |
|---|---|---|---|---|---|---|
| 2026-12-20 | 1 | ~1,500 | ~1,059 | ~455 | — | day 1 |
| 2026-12-21 | 3 | 1,960 (video counters: 2,167) | 1,245 / 17 likes | 922 / 8 likes | 1 (Venus Reel 136 views, 74 % skip) | 0 comments on YT and IG |

### Active learnings (newest first; max 15, merge or retire old ones)
_Last review: 2026-12-21 (day 2; n = 2 Shorts, 0 long videos — still hypotheses until ≥ 5 videos per series)._
1. **(2026-12-21) Shorts get a second wave on day 2 — never judge a Short before 48 h.** AI Short (c8u1V7H9zbc) went 455 → 922 views (+467) in a day while Venus went 1,059 → 1,245 (+186). The "Space beats AI 2.3×" read from day 1 is retired: lifetime gap is now 1.35×. Keep both series at equal weight.
2. **(2026-12-21) Instagram skip rate is our fastest retention signal — use it.** Venus Reel: 136 views, **74 % skip rate**, avg watch 6.7 s of 34 s. Same diagnosis as YouTube's 52 % viewed: the first second loses people. Check `media_reel_skip_rate` for every Reel the day after posting; target ≤ 50 %.
3. **(2026-12-21) Frame 0 must pass the "mute + 2-second thumb test"** (YouTube Studio: viewed 52 % / swiped 48 %, target ≥ 70 %). Hook text ≤ 6 words, huge, high contrast, on a bright/saturated close-up that is already moving at frame 0. No dark empty starfields, no fade-ins, no title cards.
4. **(2026-12-21) Subscriber conversion is the real gap: 3 subs from ~2,200 views (0.14 %).** Shorts alone won't hit 500 subs. Every long video must target a searched keyword in the title, and every Short should name a series ("Space Paradox #3", "AI Explained #2") so viewers see a reason to subscribe. Long videos end by pointing to a related video.
5. **(2026-12-21) Zero comments on 2,167 views — add comment bait to every video.** Put one mildly debatable claim in the script, and end each description with a direct question in English + Turkish ("Did you know this? / Biliyor muydun?"). Ayhan can pin it in Studio (the API can't pin).
6. **(2026-12-21) Like rate benchmark: Venus 1.4 %, AI 0.9 %.** Target ≥ 3 %. Payoffs that make viewers say "wait, what?" earn likes; plain explanations don't.
7. **(2026-12-21) Windsor YouTube quota can be empty before 11:00 Istanbul.** The 10:37 run got "quota used up" until the midnight-Pacific reset (11:00 Istanbul). Run analytics after 11:05 Istanbul, don't use `force_refresh` unless needed, and remember uploads + title edits + replies draw from the same quota.
8. **Windsor analytics lag 2–3 days.** Retention/traffic/country/comment tables were still empty on day 2; only `video_view_count` / `video_like_count` (Data - Video table) are live. Use those for day-over-day and judge retention only on videos ≥ 3 days old.
9. **Counter-intuitive "X is longer/bigger than Y" paradox hooks work** for both series ("A day on Venus is longer than its year", "AI would rather guess than say I don't know"). State the paradox in the title AND the first spoken line.
10. **Shorts are 22–30 s with a seamless loop and no CTA** (both 31–34 s Shorts with CTA endings stalled after the seed test). Apply the "Shorts distribution rules" section strictly.
11. **Never label a video "Türkçe Altyazılı" unless the uploaded file really has Turkish subtitles.** The live Venus Short (Xcb5IHjt4PA) has English captions only. QA step: check a still with the Turkish box before upload.
12. **Use timely, settled-astronomy hooks with a calendar reason to watch now** — upcoming: Venus greatest elongation (Jan 3), Quadrantids peak (Jan 4, ~03:25 UTC), annular eclipse (Feb 6), Jupiter opposition (Feb 11), Mars opposition (Feb 19). Publish 1–3 days before the event. Verify dates before scripting.

### Experiments queue
- **Running:** baseline = Venus Short (paradox hook, 34 s, CTA ending) vs AI Short (paradox hook, 31 s). Re-check retention + traffic source + country on 2026-12-23 (first day Windsor analytics should be filled).
- **Next Short:** bright, saturated frame 0 + ≤ 6-word hook + 22–28 s + loop. Compare YouTube viewed-vs-swiped and Instagram skip rate against the baseline (52 % / 74 %).
- **Next long video:** keyword title ("How X really works") vs number list — first two long videos, one of each. Track subscribers_gained per 1,000 views vs Shorts (Shorts baseline: ~1.4 subs / 1,000 views).
- Series labels in Short titles ("Space Paradox #N") vs none — does subscriber conversion rise?
- Description question (EN + TR) on every video; compare comment rate to the 0-comment baseline.
- Test hook styles: paradox vs shocking number vs "what if" (log the style per video in the topic log, e.g. "[hook: number]").
- Test Space vs AI Skills on views/subscriber — decide series weighting after 2 weeks (day 2: AI catching up, keep equal).

### Topic ideas (high-potential, not yet in the topic log)
- [Space · Short · timely early Jan] Earth is closest to the Sun in January — so why is it winter? (perihelion ~Jan 3)
- [Space · Short · timely Jan 3–4] The Quadrantids: a meteor shower from a "dead" comet/asteroid, with a peak only a few hours long (2027 peak ~03:25 UTC Jan 4, best from Europe/W. Asia — good for Turkey).
- [Space · Short · timely ~Jan 3] The brightest "star" before sunrise isn't a star — it's Venus at greatest western elongation.
- [Space · Long · timely before Feb 6] Ring of fire: why the Moon sometimes can't cover the Sun (annular vs total eclipse, Feb 6 2027 path).
- [Space · Short · timely before Feb 19] Mars is at opposition, yet looks smaller than in 2020 — why (eccentric orbit; farthest opposition of the century — verify).
- [Space · Long] 7 planets too weird to be real (diamond rain, glass rain, a planet hotter than some stars…).
- [Space · Short] Neutron star: one teaspoon weighs about as much as a mountain.
- [Space · Short] Sunlight you see is ~8 minutes old — but the energy is thousands of years old.
- [Space · Short] You could cross a supermassive black hole's edge without noticing — but a small one would shred you (spaghettification paradox).
- [Space · Short] If the Sun were a basketball, Earth would be a peppercorn ~26 m away (scale comparison; verify numbers).
- [AI · Short] AI can't count the r's in "strawberry" — here's why (tokens).
- [AI · Long] How ChatGPT-style models actually predict the next word (tokens explained simply).
- [AI · Long] How AI reads your files: RAG explained simply.
- [AI · Long] AI agents explained: what really happens when an AI "uses tools" (trending: agents doing real work).
- [AI · Long] Why AI "forgets" the start of a long chat (context windows explained).
- [AI · Short] How AI "sees" a photo: it cuts the image into tiny squares (multimodal / image patches).
- [AI · Short] A tiny AI can beat a giant one — at one job (small vs large models; trending).
- [AI · Short] One prompt trick: give the AI an example of the answer you want (few-shot), before/after cards.

## Thumbnails (long videos) — every long video gets its own designed cover (Ayhan, 2026-12-21 — non-negotiable)
Ayhan wants the cover itself to spark curiosity: a **custom-designed thumbnail made for that one video**, never a frame from the video and never the generic template alone. Plan it as part of the video, not as an afterthought.
1. **Plan the cover at the script stage.** Before writing narration, write down the thumbnail concept next to the title: (a) the one surprising claim/number, (b) one big visual metaphor that shows it (e.g. RAG → a 300-page stack where an AI eye lights up ONE snippet), (c) what the viewer must wonder ("how can it skip 99% and still answer?"). Title and cover must complement each other, not repeat the same words.
2. **Draw it with a per-video script** `tools/<slug>/cover.py` (cairo, 1280×720; Space: may use a Blender/NASA hero image as the base). Reference: `tools/rag-explained/cover.py`. `tools/thumb.py` is only a fallback starting point.
3. **Design rules:** max 4 words in 2 lines (huge, thick black outline, left side), ideally a shocking number ("99%", "1 TEASPOON = A MOUNTAIN"); ONE big focal object on the right with a glow; one red circle/arrow on the key detail; strong contrast between bright subject and dark background; series tag top-left; nothing important in the bottom-right 220×90 px (duration stamp). New palette/composition every video.
4. **Make 2 variants** (different text or composition), put them side by side together with 320×180 downscaled copies, and pick the one that is still readable and intriguing at 320 px. Note the losing variant's text in the topic log for later A/B ideas.
5. Save as `videos/<slug>-cover.png` (< 2 MB), commit with the video, and set it with `youtube_update_video_thumbnail` (raw URL) right after the upload.
6. **Blocker (2026-12-21):** YouTube refuses custom thumbnails for this channel ("doesn't have permissions to upload and set custom video thumbnails"). Custom thumbnails need *intermediate features* = phone verification by the primary channel owner: YouTube Studio → Settings → Channel → Feature eligibility → Intermediate features → Verify phone number (or youtube.com/verify). Until Studio shows "Enabled" for custom thumbnails: still make the cover, try the API once, and if refused send Ayhan a push notification with the raw cover URL so he can upload it in Studio (Content → video → Thumbnail → Upload file).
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
5. Add the video to its series playlist with Windsor `youtube_add_video_to_playlist` on account 242267. Playlist ids on the new channel: PENDING — Ayhan is creating "Space Facts" and "AI Skills"; until ids are listed here, find them with get_data fields playlist_id, playlist_title (accounts ["242267"], last_30dT) and skip this step if none exist.
6. **Shorts only — cross-post to Instagram as a Reel** with Windsor `instagram_create_video_post` (account `17841463785247888`, same raw GitHub video_url, `share_to_feed: true`, `is_ai_generated: true` because the narration is AI TTS). Caption: English hook + emoji, one Turkish line, `🇹🇷 Türkçe altyazılı · English narration`, `Follow @cosmosandcode for a new space & AI video every day.`, then 8–10 hashtags (no #shorts; use #reels + topic tags + #uzay/#yapayzeka #bilim #türkçealtyazılı). Only post files that really have Turkish subtitles. Long videos are not cross-posted.
7. Add the YouTube URL (and Instagram media id) to the log, commit, push.

## Topic log
Note: rows before 2026-12-22 were published on the retired channel 231619. (never repeat a topic)
| Date | Format | Series | Topic | YouTube |
|---|---|---|---|---|
| 2026-12-20 | Short | Space | A day on Venus is longer than its year (English captions only) | https://www.youtube.com/watch?v=Xcb5IHjt4PA |
| 2026-12-20 | Short | Space | Same, re-rendered with Turkish subtitles — file `videos/2026-12-20-venus-day-longer-than-year-tr.mp4`, NOT uploaded to YouTube (daily limit); posted to Instagram as Reel (media 18082970360773809) | — |
| 2026-12-20 | Short | AI Skills | Why AI guesses instead of saying "I don't know" (next-word prediction + accuracy-only grading; fix prompt) [hook: paradox] — file `videos/2026-12-20-why-ai-guesses.mp4`; Instagram Reel media 18508411573108203 | https://www.youtube.com/watch?v=c8u1V7H9zbc |
| 2026-12-21 | Long (6:14) | AI Skills | How AI really reads your files — RAG explained simply (chunk → embed → retrieve → generate; split-table failure; 4 tips) [hook: paradox "Your AI never read your file"; title: keyword "How X really works"] — file `videos/2026-12-21-rag-explained.mp4`; playlist AI Skills ✓; bespoke cover `videos/2026-12-21-rag-explained-cover.png` ("IT SKIPPED 99%"; loser: "AI NEVER READ IT") — API refused (channel lacks custom-thumbnail permission), Ayhan uploads in Studio | https://www.youtube.com/watch?v=oi1cpGZsXvk |
| 2026-12-21 | Short (Reel only) | AI Skills | "AI finds what Ctrl+F can't" — meaning search / embeddings, cut-down of the RAG long video (AI Explained #2) [hook: contrast] — file `videos/2026-12-21-ai-finds-what-ctrlf-cant.mp4`; Instagram Reel media 18122688887008703; NOT on YouTube (Ayhan chose Instagram only) | — |
