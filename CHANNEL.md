# Cosmos & Code — Channel Playbook

This file drives every scheduled production run. Read it fully before making a video.

## Channel
- Brand: **Cosmos & Code** — space wonders & AI skills. (YouTube display name: "CosmosAndCode".)
- Narration language: **English**. On-screen subtitles: **Turkish** (every video, every line). Shorts also keep big English keyword captions above the Turkish line.
- **YouTube account (Windsor.ai, connector `youtube`): `242267`.** Channel: https://www.youtube.com/channel/UC4uaES0J5-PDlKVVRmzr5Cg (display name "Cosmos TV" since 2026-12-21, formerly "Video Arena TV"; 4,500 subscribers inherited from an old Survivor TV channel; moved here 2026-12-21. Ayhan removed all old Survivor videos himself (confirmed 2026-12-22), so the channel starts from 0 public videos; Windsor on 2026-12-22: view_count 2,886, video_count 0, last-30-day views ~1–20/day, 100 % Türkiye). Always pass `accounts: ["242267"]` to get_data and `account: "242267"` to every write.
- Retired channel (do NOT upload): account `231619`, https://www.youtube.com/channel/UCCJb4P4MoM8EObGZZrTBFig (first 3 videos live there). Account `242257` is an empty duplicate — ignore.
- Instagram account (Windsor.ai, connector `instagram`): `17841463785247888` — handle **@cosmostvzyx** (display name "Cosmos Tv", Creator; confirmed by Ayhan + Windsor 2026-12-25 — the old "@cosmosandcode" in captions was WRONG and sent viewers to another account; never write @cosmosandcode). Connected 2026-12-20; Ayhan asked for every Short to be shared there as a Reel.
- Owner: Ayhan (writes in Turkish; report to him in Turkish).
- Brand assets: `brand/` (profile, banner, sample thumbnails). Palette: deep navy background, gold (#FFC738) for space, cyan/mint (#40D9FF / #4DFFBF) for AI.

## Publishing setting
- **privacy_status: public**  (Ayhan approved public publishing on 2026-12-20.)
- Windsor plan limit: **1 YouTube upload per day** (resets midnight Pacific = 11:00 Istanbul). Never try a second upload the same day.

## Weekly schedule (one upload per day) — changed by Ayhan 2026-12-23: MORE SHORTS (5 Shorts + 2 long), SPACE ONLY
Reason: almost all views come from the Shorts feed; long videos get ~0 browse traffic until search builds up.
| Day | Format | Series |
|---|---|---|
| Mon | Short | Space |
| Tue | Short | Space |
| Wed | Long video (+ Instagram Reel cut) | Space |
| Thu | Short | Space |
| Fri | Short | Space |
| Sat | Long video (+ Instagram Reel cut) | Space |
| Sun | **Short — Turkish narration test** (see below) | Space |
Scheduled tasks: Shorts run Sun/Mon/Tue/Thu/Fri 14:47, long videos Wed/Sat 13:23 (Istanbul).

### Turkish-narration Short test (every Sunday, from 2026-12-27; Ayhan 2026-12-23)
- Goal: the 4,500 inherited subscribers are Turkish — test whether a Turkish voice wins their click and watch time. Compare 48 h views, viewed-vs-swiped, SUBSCRIBER traffic and Türkiye share with the English Shorts of the same week.
- Format: same Shorts rules, but narration in **Turkish**, big **Turkish** keyword captions, Turkish title (≤ 45 chars + emoji + ` #shorts`), description first line Turkish, then one English line. Tags include "uzay", "bilim", "türkçe".
- **Subtitles = ENGLISH on EVERY Sunday Turkish Short (Ayhan, 2026-12-26; confirmed for all future Sundays):** the subtitle box under the captions shows the English translation of every Turkish line (same box position and size rules), NOT Turkish. Big keyword captions stay Turkish. Description first line: `🇹🇷 Türkçe anlatım · English subtitles`. Only post to Instagram with these English subtitles.
- Voice: Kokoro has NO Turkish voice. Use Piper (`pip install --break-system-packages piper-tts`); the only Turkish Piper voice is **`tr_TR-dfki-medium`** (`https://huggingface.co/rhasspy/piper-voices/resolve/main/tr/tr_TR/dfki/medium/tr_TR-dfki-medium.onnx` + `.onnx.json`; synthesize with `python3 -m piper -m tr_TR-dfki-medium.onnx -f out.wav`). STATUS (2026-12-23 18:17): WORKS — Ayhan allowed huggingface.co + the CDN; model downloaded (63 MB) and tested (clear Turkish male voice). Download it fresh in each run (sandbox is reset). If the download ever fails again, fall back to the Turkish-first version (English `am_michael` voice, Turkish title, captions and description) and say so in the final message.

**The AI Skills series is discontinued (Ayhan, 2026-12-21). Every video — Shorts and long — is Space.** Ignore any AI Skills rules, topic ideas or playlist below; they are kept only as history.

## AI-generated people (Ayhan, 2026-12-21)
Every video should feature people created by AI (fictional only): e.g. an astronaut looking at Saturn, an astronomer under the Milky Way, a scientist at a screen, a viewer reacting. Use 1–3 shots per Short and 4–8 per long video, as hero/b-roll images with 2.5D motion (slow push-in, parallax), matched to the narration.
- Generate with Gamma `generate_image` (type "photo"; sizePreset "story" for Shorts, "banner" for long videos), download the returned `cdn.gamma.app` URL. Prompt: photorealistic, cinematic light, 85 mm, shallow depth of field, "fictional person", "no text, no logos".
- Never depict a real or famous person, never a real astronaut's name/likeness, no agency logos/patches. People must not appear to say something they didn't (no lip-synced fake speech); the narrator stays an off-screen voice.
- Description must include: "Visuals include AI-generated imagery." Ayhan will tick YouTube's "Altered or synthetic content" box in Studio when the people look photorealistic (the upload API can't set it).
- STATUS (2026-12-21 16:10): `cdn.gamma.app` download WORKS (tested, 1536x2752 JPG). Canva used 2026-12-24 (helmet-off Short), so Gamma is next. Credits (2026-12-23): 80 left after 2 images for the nearest-star video (70 per image ≈ 1 image left — switch to Canva next). Spend at most 1 new image per Short and 2 per long video; reuse images in `brand/people/` (save every new one there with a descriptive name) when they fit. UPDATE 2026-12-25: Gamma now has only 10 credits (1 image used for the cant-walk Short) — use Canva next. If Gamma reports insufficient credits, produce without new people, reuse a stock one if it fits, and tell Ayhan in the final message.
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
- Title: hook ≤ 60 chars + emoji + ` #shorts` — **English only, no "Türkçe Altyazılı" in the title** (Ayhan 2026-12-24: mixed-language titles confuse YouTube's audience targeting; the Turkish label lives in description line 1). Category 28. made_for_kids false. Description: first line `🇹🇷 Türkçe altyazılı · English narration`, then English hook, one Turkish line, hashtags incl. #türkçealtyazılı #uzay #yapayzeka #bilim. Tags include "türkçe altyazılı" and "turkish subtitles".

### Long video
- 1920x1080, 30 fps, 6–9 minutes, 5–7 chapters with title cards, animated diagrams per chapter.
- Script ~900–1300 words. Turkish subtitles bottom-center (full sentences, ≤2 lines, dark box) — no English captions.
- Title: English only, ≤ 65 chars, searched keyword first — **no "Türkçe Altyazılı" in the title** (Ayhan 2026-12-24). Description: first line `🇹🇷 Türkçe altyazılı · English narration`, English summary, Turkish summary, chapter timestamps, hashtags incl. #türkçealtyazılı; tags include "türkçe altyazılı" and "turkish subtitles".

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

## Documentary & HD upgrade (2026-12-22, applies to every video)
- **Resolution trick:** render long videos at **2560×1440** (not 1080p). YouTube serves 1440p+ uploads with its better codecs (VP9/AV1) at every playback size, so even 1080p viewers see a much sharper, less blocky image. Draw/compose natively at 1440p (scale Blender/NASA stills up only from sources ≥ 2560 px wide; never upscale small images). Shorts stay 1080×1920.
- **Master encode:** x264 `-preset medium -crf 15 -tune film -pix_fmt yuv420p -g 60 -bf 2 -movflags +faststart`, AAC 320 kb/s 48 kHz. Keep the file < 95 MB; if over, raise CRF by 1 at a time (never below 1440p).
- **Documentary grammar (long videos):** cold open with the most striking image and no music for 3–5 s; chapters open on a wide establishing shot, then move closer; slow camera only (push-in ≤ 8 %/10 s, gentle parallax with 2–3 depth layers, no fast zooms); hold key images 6–10 s while the narration breathes; 2.39:1 letterbox bars on the cinematic hero sequences (not on diagrams); one-second silent beat before every big reveal; music swells into chapter cards and ducks under voice.
- **Image priority:** 1) real NASA/ESA/Webb imagery, 2) Blender hero renders, 3) AI-generated people (human moments: an astronomer looking up, an astronaut reacting), 4) procedural diagrams for explanation only.
- **Narrator voice:** Ayhan picked **`am_onyx`** (deep US documentary voice) on 2026-12-22 — use it for long videos at speed ~0.95, lang "en-us". Shorts keep `am_michael` (faster, brighter) unless analytics say otherwise.
- **ESA/Hubble/Webb imagery (CC BY 4.0, credit "ESA/Webb" or "ESA/Hubble" + listed authors in the description):** STATUS (2026-12-22 18:40): WORKS — all four hosts allowed and tested (e.g. `https://cdn.esawebb.org/archives/images/large/weic2216a.jpg`). Image sizes: `/archives/images/large/<id>.jpg` (~1200–2000 px), `/archives/images/publicationjpg/<id>.jpg` or `/archives/images/original/<id>.tif` for full resolution — use the full-resolution file for 1440p hero shots. Find ids on `https://esawebb.org/images/` and `https://esahubble.org/images/` (each image page lists credit and licence).

## Time budget (2026-12-23 — the first 1440p long video took > 3 h; never again)
The sandbox has 2 CPU cores and no GPU. A long-video run must finish in **≤ 90 min total** (Shorts ≤ 30 min). Plan the render before starting it:
- Estimate first: render 30 frames of the busiest scene, time it, multiply. If the full render would take > 40 min, simplify before rendering (fewer layers, more held stills, cheaper effects) — never start a render you can't finish.
- Blender: max 4 stills per long video (2 per Short), ≤ 32 samples, denoiser on; no Blender animation sequences in long videos.
- Per-frame work in OpenCV on uint8 (warpAffine for push-ins/parallax, addWeighted, LUT for the grade); glow/bloom at quarter size; grain from a pre-generated loop of 30 noise frames; static layers drawn once. No numpy float math or PIL filters per frame.
- Render scenes as separate files with 2 parallel ffmpeg/encode processes; `-preset medium` only for the final concat-free master encode of each scene.
- Commit the script and a progress note to the repo every ~30 min (`render-log.md`), so a stalled run can be diagnosed.
- If the run is at 75 min without a finished master, ship a shorter, simpler cut (≥ 6 min) rather than nothing, and say so in the final message.

## Growth targets (ambitious; review weekly)
| By | Subscribers | Monthly views | Other |
|---|---|---|---|
| End of month 1 (2027-01-20) | **at least +500 net new over the 4,500 inherited base → ≥ 5,000** (confirmed by Ayhan 2026-12-22; +500 is the minimum, aim higher) | 50,000 | Avg. Shorts viewed-vs-swiped ≥ 70 %, long-video avg. view % ≥ 40 % |
| End of month 3 (2027-03-20) | **+3,000 net new → ≥ 7,500** (Ayhan 2026-12-22) | 300,000 | ≥ 1 video over 100k views |
| End of month 5 (2027-05-20) | **+10,000 net new → ≥ 14,500** (Ayhan 2026-12-22) | 1,000,000 | YouTube Partner Program eligible (1,000 subs + 4,000 watch hours or 10M Shorts views in 90 days) |

## Analytics & learnings
A daily analytics run reads Windsor `youtube` data (fields: video, video_title, published_at, views via video_view_count, average_view_duration, average_view_percentage, likes, comments, shares, subscribers_gained, engaged_views, traffic_source, country) **and Windsor `instagram` data for account `17841463785247888` (per-Reel plays/views, likes, comments, shares, saves, follower count; call get_fields first; reply to genuine Instagram comments too)**, compares YouTube vs Instagram per video, and writes conclusions here. **Production runs must apply every active learning below.**

### Daily metrics log (YouTube lifetime; IG = Instagram)
| Date (run) | Subs | Channel views | Venus Short | AI Short | IG followers | Notes |
|---|---|---|---|---|---|---|
| 2026-12-20 | 1 | ~1,500 | ~1,059 | ~455 | — | day 1 |
| 2026-12-21 | 3 | 1,960 (video counters: 2,167) | 1,245 / 17 likes | 922 / 8 likes | 1 (Venus Reel 136 views, 74 % skip) | 0 comments on YT and IG |
| 2026-12-22 | **242267: 4,500** (old 231619: 3) | **242267: 2,886, 0 public videos** (231619: 2,173) | 1,246 / 17 (+1, stalled) | 947 / 8 (+25) | — (not pulled) | RAG long video: 5 views / 2 likes after 1 day. New channel: 0 subs gained in 30 days, 3 lost; no uploads yet; 0 comments |
| 2026-12-23 | 242267: 4,500 (public count is rounded to 3 digits — real change hidden) | 3,088 (+202) · 1 video | (old) 1,249 / 17 | (old) 949 / 8 | 3 | **Neutron-star Short (JZiyFRaE1dA) after ~23 h: 203 views, 4 likes (2.0 %), 0 comments, 0 shares known.** IG Reel: skip 83.7 %, avg watch 3.5 s (Venus Reel: 72.6 %, 6.8 s). Analytics tables (retention, traffic, country, subs gained/lost) only reach 2026-12-20 → no per-video retention yet. RAG long video (old channel) 5 views total |
| 2026-12-24 | 242267: 4,500 (rounded; subs-gained rows only to 12-21: 0/0) | 3,112 (+24) · 2 videos | — | — | 3 | **Neutron Short 253 views (+50 in 24 h after the retitle — no revival), 4 likes (1.6 %), 0 comments. Nearest-star long video: 9 views / 2 likes after ~22 h (search-slow, as expected). IG Reels: nearest-star cut skip 59 % / avg 6.5 s = best of 4 Reels (neutron 84 % / 3.5 s, Venus 73 % / 6.7 s).** Video/traffic/country analytics still end at 12-21 (before our uploads); 30-day country: 100 % Türkiye (24 views). 0 comments on YT + IG → nothing to reply to. Old channel 231619: Venus 1,248, AI 951, RAG 10 |
| 2026-12-25 | 242267: 4,500 (rounded; subs rows now reach 12-22: **+2 / −1**, both +2 from the neutron Short) | **3,230 (+118)** · 3 videos | — | — | 5 (+2) | **Helmet Short (0zDGGH-5FpI) after ~23 h: 71 views (neutron had 203 at the same age), 4 likes (5.6 % = best like rate ever), 2 comments (both by @Cosmos-n7v = channel-side YES/NO prompts, not viewers).** Helmet IG Reel: avg watch **20.7 s of 26.5 s (~78 %)**, 4 shares, 3 saves, skip 60 % — but reach only 16. Neutron 258 (+5, done): AVP 64.5 %, engaged 66/204 (32 %), 91 % SHORTS feed, 98 % non-subscribers, 2 subs gained (≈10 / 1,000 views). Nearest-star long 15 (+6). **First non-Türkiye country rows: US 25, India 23 views (14 d)** — the audience is starting to shift to space viewers. Analytics tables now end at 12-22 (3-day lag). No viewer comments on YT or IG → no replies
| 2026-12-26 | 242267: 4,500 (rounded; subs rows now reach 12-23: 12-22 +2/−1, 12-23 0/0) | **3,254 (+24)** · 4 videos | — | — | 5 (+0) | **Can't-stand Short (OTEhz-DTFMI) after ~20 h: 9 views, 2 likes = worst launch so far (neutron 203, helmet 71 at the same age); its IG Reel skip 87.7 % (worst ever), avg 4.7 s of 24.4 s, but reach 57 (Trial Reel works: helmet reached 18).** Nearest-star long: 31 (+16, best mover), AVP **44.4 %** (target 40 % ✓), avg 2:47, traffic YT_CHANNEL/SUBSCRIBER/NO_LINK. Helmet 75 (+4), IG avg 19.0 s, 4 shares/3 saves. Neutron 259 (done), AVP 63.2 %, engaged 83/256 (32 %), 227 of 256 views from SHORTS feed. Country (14 d): US 25, India 23 (Türkiye below threshold). Only comments = our own 2 YES/NO prompts → no replies |
| 2026-12-27 | 242267: 4,500 (rounded; subs rows now reach 12-24: +1/0 → net +2 since the move: 12-22 +2/−1, 12-24 +1) | **3,279 (+25)** · 5 videos | — | — | 5 (+0) | **Universe long (fWsJz0WPplw) after ~24 h: 17 views / 2 likes = best long-video day 1 (nearest-star had 9).** Nearest-star 34 (+3, slowing), 14-d AVP now **36.7 %** (below the 40 % target; was 44.4 % on fewer views), traffic SUBSCRIBER 5 / EXT_URL 2 / NOTIFICATION 2. Helmet 76 (+1): AVP **138 %** (rewatch loop works) but only 42 SHORTS-feed views; 10 EXT_URL views (IG/links). Neutron 259 (done): AVP 63.8 %, engaged 85/258 (33 %), 3 shares. Can't-stand 9 (+0, dead). **Country (14 d): US 25, India 23, Türkiye 20** (Türkiye back above threshold). IG: universe Reel 127 views / reach 102 in < 1 day as a normal Reel, skip 79 %, avg 6.8 s; helmet Reel avg 18.5 s. No viewer comments on YT or IG → no replies. No video metadata changed (nothing old enough/clearly fixable) |

### Active learnings (newest first; max 15, merge or retire old ones)
_Last review: 2026-12-27 (day 8, first weekly review; 5 videos on 242267 — 3 Shorts, 2 long. Still hypotheses until ≥ 5 videos per format.)_
1. **(2026-12-27) Long videos now start faster than Shorts: universe 17 views on day 1 vs nearest-star 9, can't-stand Short 9.** Search-phrase "big question" titles + a teaser chain work. Keep 2 long videos/week; the black-hole video (Wed) must be teased in the universe video's end screen/description and pinned comment so the chain compounds.
2. **(2026-12-27) Long-video retention is slipping: nearest-star AVP 44 % → 36.7 % as views grew (target 40 %).** Fix in every long video: payoff promise in the first 15 s, a numbered "list" structure in the title or first line ("3 things…"), chapter mini-recaps, and cut any chapter intro longer than 8 s. Check universe AVP on 12-29.
3. **(2026-12-26) Frame 0 must look unmistakably like SPACE.** Earth-bound chair shot → 9 views + 89.7 % IG skip (worst ever). Frame 0 = black sky + a glowing space object or an astronaut IN space, bright on dark, moving in the first 0.5 s; Earth-bound human shots only after second 3.
4. **(2026-12-27) Helmet Short proves the loop works (AVP 138 % = viewers rewatch) but reach died at 42 feed views → the swipe at frame 0, not the story, is the bottleneck.** Spend 80 % of Short effort on frame 0 + line 1; keep the loop/story-clock format.
5. **(2026-12-26) Day-1 Short views falling 203 → 71 → 9.** If today's Turkish Short AND the next English Short both get < 50 views in 24 h, run the radical-template test (experiments) and ask Ayhan to check Studio "viewed vs swiped" + Checks.
6. **(2026-12-27) The audience shift is real but tiny: 14-day country rows US 25 / India 23 / Türkiye 20 views; 98 % of Short views from the SHORTS feed or non-subscribers, ≤ 5 SUBSCRIBER views per video.** The 4,500 Survivor subscribers are effectively zero; plan as a new channel. Keep English titles; the Sunday Turkish-voice Short is the only test aimed at them.
7. **(2026-12-25/26) "What happens to YOUR body" astronaut topics hold viewers** (helmet IG avg 18.5–21 s of 26.5 s, 4 shares, 3 saves; YT AVP 138 %). Keep the pillar, but with an astronaut IN space at frame 0.
8. **(2026-12-25) Frame 0 = ONE familiar space object + ONE number, ≤ 4 words, no question mark.** Best IG hook still Earth + "73,000 YEARS" (skip 57 %); text-heavy/abstract frames ("94% UNREACHABLE" on a deep field) skip 79 %.
9. **(2026-12-27) Instagram normal Reels reach ~100 people anyway** (Venus 126, neutron 106, nearest-star 105, universe 102 normal; helmet 18 was the outlier). Keep trying trial_params, but don't expect it to change reach; IG skip rate ≤ 60 % is the real frame-0 test.
10. **(2026-12-25) Subscriber conversion ≈ 10 per 1,000 Short views (neutron 2 subs / 258 views); long videos 0 subs so far.** Views are the bottleneck; +500 subs needs ~50,000 views.
11. **(2026-12-24/27) Far behind month-1 pace: ~395 lifetime views in 6 days (~65/day) vs ~1,600/day needed.** Only a breakout Short (> 10k) closes it: every Short = a "send-this-to-a-friend" claim (biggest / coldest / your body / a dated event).
12. **(2026-12-23) First 3 words, frame 0 and the title start with a FAMILIAR thing or "you"** + the impossible verb (≤ 45 chars before the emoji, English only). No jargon in line 1. Mum test: understood without sound in 1 s?
13. **(2026-12-22/24) Loops: the last line is a half-sentence the first line completes** (Venus 108 %, helmet 138 % AVP). Retitling a stalled Short does not revive it (neutron +50 then flat): retitle only long videos, only after 7 days.
14. **Timely, settled hooks 1–3 days before the event:** perihelion Jan 3 (~147.1 M km), Venus morning star Jan 3, Quadrantids peak night Jan 3–4, Wolf supermoon Jan 22, annular eclipse Feb 6, Mars opposition Feb 19, penumbral lunar eclipse Feb 20, total solar eclipse Aug 2 2027 (up to 6 min 23 s; partial from Türkiye), asteroid 1999 AN10 Aug 6–7 2027. **Next slot: the Jan 1–2 Shorts must be perihelion/Quadrantids.**
15. **Comments + Windsor ops:** zero genuine viewer comments on 9 videos (only our own YES/NO prompts) → put the binary question ON SCREEN in the last 2 s with a mildly debatable claim; like-rate target ≥ 3 %. Windsor: run after 11:05 Istanbul; counters live-ish (cache, no on-demand refresh on this plan); analytics tables lag ~3 days; country rows only above a privacy threshold; public sub count rounded → use subscribers_gained/lost_channel.

### Experiments queue
- **NEW (2026-12-27): Long-video teaser chain** — universe → black hole (Wed 12-30): measure black-hole day-1 views vs universe 17 / nearest-star 9, and how many views come from YT_CHANNEL/related (end-screen + description link + pinned comment to the previous video).
- **NEW (2026-12-27): Long-video retention fix** — black-hole video uses a numbered structure ("3 ways to die / 1 way to survive") + 15-s payoff promise; target AVP ≥ 40 % (nearest-star 36.7 %).
- **Running (from 2026-12-26): Space-spectacle frame 0.** Next 3 English Shorts open on a bright space object or astronaut in space, moving from frame 0, + one number, no "?". Baselines at 24 h: neutron 203, helmet 71, can't-stand 9. Success = ≥ 300 views in 24 h and IG skip ≤ 60 %.
- **Running: Sunday Turkish-narration Short (first 2026-12-27)** vs the week's English Shorts: 24/48 h views, SUBSCRIBER traffic, Türkiye share, IG skip. Read on 12-28 and 12-29.
- **Armed: Radical-template fallback** — triggers if today's Turkish Short and the next English Short each get < 50 views/24 h: full-screen NASA image + one number, no Turkish box, no badge.
- **Running: Timely-event Shorts (Jan 1–3): perihelion "closest to the Sun in winter" / Quadrantids** vs evergreen — 48 h views + YT_SEARCH share.
- **Running: Astronaut-life pillar** (helmet ✓ retention, can't-stand ✗ frame 0) — next one ("+5 cm taller" or "drinking recycled pee") with an astronaut IN space at frame 0.
- **Running: IG pre-test of frame 0** — 6 Reels; best skip 57 % (nearest-star), target ≤ 50 %.
- **Running: "Scientists just found" discovery Short** (Gaia DR4 closest black hole or Chandra record black-hole pair, ship by ~Jan 1) vs evergreen.
- **Eclipse-of-the-century series** (Short "7 months to go", long in spring, countdown Shorts in July).
- **Binary comment question ON SCREEN + pinned** vs caption-only (0 genuine viewer comments on 9 videos).
- Series label in Short titles ("Space Paradox #N") — subs per 1,000 views (baseline ~10).
- **Closed (2026-12-27): first uploads on 242267** — neutron 259 / AVP 64 % / 2 subs; helmet 76 / AVP 138 %; can't-stand 9; nearest-star 34 / AVP 37 %; universe 17 on day 1. These are the baselines.

### Curiosity playbook (researched 2026-12-23 at Ayhan's request — apply to EVERY video)
Research: question lists people actually ask (Live Science "top 3 questions people ask an astrophysicist", Wired "most-searched space questions" via astronauts, Space.com AMAs, Astronomy magazine "40 cosmic questions", Turkish "uzay hakkında merak edilenler" pages) + view data of similar channels (What If, Kurzgesagt, AstroKobi, Mysteries of the Universe, Spaceflightpedia). YouTube comment pages themselves can't be read from the sandbox; re-do this research monthly.
**What people ask most (ranked):** 1) black holes — "what happens if I fall in?", are they dangerous to Earth; 2) aliens — "are we alone? where is everybody?"; 3) the universe's edge — "does space ever end? what's outside? how big/old is it?"; 4) the Sun/Earth's fate — "will the Sun explode?"; 5) astronaut life — helmet off in space, why they can't walk after landing, pay, toilets; 6) wormholes / interstellar travel; 7) planet oddities (Venus spins backwards, Saturn's rings vanish, Uranus on its side); 8) is Pluto a planet / the Moon drifting away.
**What gets the most views:** "What if YOU…" survival/doom POV (What If: 11–16 M per video), extreme size comparisons (Kurzgesagt "largest star/black hole": 33–35 M), superlatives (AstroKobi "The Fastest Star Ever Discovered": 3.1 M Short), "Scientists just found…" real discoveries (1–2 M), "Something strange is happening on X" mystery framing (0.9–8.5 M), simple "Why astronauts…" questions (Mysteries: 485 k top Short). Low: "How much would you weigh on other planets?" (92 k, lowest in AstroKobi's sample) — avoid textbook questions.
**Rules:**
1. Every topic must answer a question people already ask (list above) OR be a superlative/size/doom POV. If you can't phrase the topic as a question a 14-year-old would ask a friend, pick another.
2. Title formulas (rotate): "What If You…", "What Happens If…", "Something Strange Is Happening on/inside X", "The Fastest/Largest/Oldest X Ever Found", "Why Astronauts…", "Scientists Just Found…" (ONLY for a real discovery ≤ 30 days old, verified).
3. Open the curiosity gap with the question in the first 2 s, answer it only at the end (Shorts: last 3 s; long: last chapter). Second person ("you") and one scale comparison with a familiar object in every video.
4. Prefer a surprising twist answer ("the Sun can't explode — it'll do something worse") over a plain fact.
5. Long videos: search-phrase titles from the question list (e.g. "What Happens If You Fall Into a Black Hole?"); 1 long video per question cluster, then 3–5 Shorts that feed it.
6. Binary comment question at the end tied to the topic ("Would you jump in? YES/NO").

### Priority backlog (use in this order; verify every number before production)
Long videos (Wed/Sat):
- ~~How Big Is the Universe, Really? / Does space ever end?~~ (done 2026-12-26)
- [NEXT — teased at the end of the universe-size video] What Happens If You Fall Into a Black Hole? (small vs supermassive, spaghettification, time freezing for observers)
- Where Are All the Aliens? The Fermi Paradox in 7 Minutes
- The Largest Star in the Universe — Size Comparison (Earth → Sun → Betelgeuse → largest known stars; check current record holder)
- What If the Sun Exploded Tomorrow? (twist: it can't — red giant in ~5 billion years; 8-minute delay)
- What If You Spent One Day on Every Planet?
Shorts (Sun–Fri):
- ~~What happens if you take your helmet off in space?~~ (done 2026-12-24)
- ~~Why astronauts can't walk after landing~~ (done 2026-12-25)
- The fastest star ever found (check current record, e.g. S-stars near Sgr A*)
- How much do NASA astronauts get paid? (verify current NASA pay grade) — comment bait "would you go for that?"
- Can a telescope see the flags on the Moon? (no — but LRO sees the landing sites)
- Saturn's rings are disappearing (ring-plane crossing 2025; rings are temporary, ~100s of Myr — verify)
- Uranus is tipped on its side: 42 years of daylight (already in ideas — merge)
- What's left of your house in 7 billion years? (Sun as red giant)
- Black holes aren't vacuum cleaners: if the Sun became a black hole, Earth's orbit wouldn't change
- ~~[Sunday TR-voice test 2026-12-27] Ay her yıl 3,8 cm uzaklaşıyor — tırnağın kadar hızlı~~ (done 2026-12-27)

### Content pillars (Ayhan, 2026-12-23) — rotate so no pillar runs twice in a row
1. **Big questions** (black holes, aliens, edge of the universe) — the curiosity playbook above.
2. **Space & money / riches** (new): treasure, precious metals and gems in space, what space things cost. Max ~1 in 4 videos. Rules: be honest about hype numbers (say "the famous $10-quadrillion figure is a fantasy price — here's why"), never give investment/crypto/financial advice, never promise anyone will get rich, no "buy this" calls.
3. **The future & the end of Earth** (new): how and when Earth/Sun/galaxy/universe end, what Earth looks like in the far future. Science-based, no fear-mongering: always give the real timescale ("in about 1 billion years…") and end on wonder, not panic. "You are alive to see…" only for real, dated events.
4. **Second Earths** (new): Earth-like planets, habitable zones, could we live there.
5. **Astronaut life & space tech** (helmets, toilets, pay, landing).
Always research first (every run): before picking a topic, do 2–3 web searches for what people currently ask/watch on that pillar (question lists, similar channels' top videos, Turkish searches), and prefer the topic with the clearest real question. Log the pillar in the topic log.

### Pillar backlog (leads found 2026-12-23 — verify every number before production)
Space & money:
- [Short] The asteroid "worth $10,000 quadrillion" — 16 Psyche (NASA's Psyche probe arrives 2029; the price is a fantasy: mining it would crash metal prices) — comment bait "Would you mine it?"
- [Short] All the gold on Earth was made by colliding dead stars (kilonova GW170817, 2017, made several Earth-masses of heavy elements incl. gold — check the gold figure)
- [Short] It rains diamonds inside Neptune and Uranus (lab experiments; verify)
- [Short] NASA's $23 million space toilet (UWMS, 2020; also flies on Artemis)
- [Short] A dead star that's a giant diamond — white dwarf BPM 37093 "Lucy" (crystallised carbon core; verify)
- [Short] A Moon rock is worth more than gold — why you legally can't buy one (verify)
- [Long] The Richest Places in the Universe (Psyche, diamond rain, gold factories, platinum asteroids) — honest "what's it really worth" framing
- [Long] How Much Does Space Really Cost? (ISS, JWST, a spacesuit, a ticket to space — verify current figures)
Future & end of Earth:
- [Short] Earth's oceans will boil away in about 1 billion years — the Sun is slowly brightening (verify timescale)
- [Short] The Milky Way may NOT crash into Andromeda after all — ~50/50 chance in the next 10 billion years (Hubble + Gaia study, 2025; ESA heic2508)
- [Short] What Earth will look like in 250 million years — a new supercontinent (verify name/timescale)
- [Long] How Will the Earth End? (Sun brightening → red giant → white dwarf; timescales; can we escape?)
- [Long] The Last Day of the Universe (heat death, Big Rip, Big Crunch — clearly labelled as possibilities)
Second Earths:
- [Long] Is There Another Earth Out There? (Kepler-452b, TRAPPIST-1, how many Earth-size habitable-zone planets the Milky Way may hold — verify estimate)
- [Short] The planet where a year is shorter than your work day (ultra-short-period exoplanets; verify)
- [Short] TRAPPIST-1: seven Earth-size planets around one star (verify how many in the habitable zone)

### Topic ideas (high-potential, not yet in the topic log)
_New 2026-12-27 (weekly review; trend check: Starship double catch Dec 22, Chandra record black-hole pair, pristine galaxy — verify every number with a primary source before production):_
- [Space · Short · superlative] "The coldest place in the universe is colder than empty space" — Boomerang Nebula ≈ 1 K (−272 °C) vs 2.7 K background (verify). Frame 0: glowing bow-tie nebula + "−272 °C". Comment bait: "Colder than your freezer by 250 °C 🥶".
- [Space · Short · your body] "Astronauts drink their own pee — and it's cleaner than tap water" — ISS water system recovers ~98 % (NASA 2023; verify). Frame 0: astronaut in the ISS holding a floating water ball + "98 % RECYCLED". Comment bait: "Would you drink it? YES/NO".
- [Space · Short · familiar object] "Sunsets on Mars are BLUE" — Curiosity/Perseverance photos, fine dust scatters blue light near the Sun (verify). Frame 0: the real blue Martian sunset photo (NASA) + "BLUE SUNSET". Pure visual scroll-stopper.
- [Space · Short · doom-but-safe] "Betelgeuse will explode — and you could see it in daylight" (red supergiant ~550–700 ly; supernova within ~100,000 years, as bright as a half Moon for weeks; verify). Frame 0: Orion with a glowing red shoulder + "VISIBLE IN DAYLIGHT".
- [Space · Short · familiar object] "This dot is you" — Voyager 1 Pale Blue Dot, Feb 14 1990, ~6 billion km, Earth = 0.12 pixel (verify). Frame 0: the real photo with a circle + "0.12 PIXEL". Loop back to "this dot…".
- [Space · Long · search "what if the moon disappeared"] What If the Moon Disappeared Tonight? (tides shrink to ~⅓, nights darker, Earth's tilt wobbles over millions of years, day length; verify) — big "what if" search term; feeder Shorts: Moon drifting 3.8 cm/yr, footprints.
- [Space · Long · search "what would you see on other planets"] What the Sky Looks Like From Every Planet (blue Mars sunset, Saturn's rings from Saturn, two-sun-ish Venus haze, Pluto noon — real NASA images + clearly labelled simulations). Evergreen, very visual cover.
- [Space · Short · discovery ≤ 30 days] "SpaceX caught BOTH halves of the biggest rocket ever" (Starship flight Dec 22 2026, upper stage caught after 14 orbits; verify with Spaceflight Now) — only if shipped by ~Jan 3; use own Blender/diagram visuals, no SpaceX footage/logos. Merge with the "Why catching a rocket changes everything" long idea.

_New 2026-12-26 (trend research: late-Dec 2026 space news round-ups; verify every number with a primary source before production):_
- [Space · Short · timely Dec 31] "The ISS crew gets 16 sunrises a day — so they can celebrate New Year 16 times" (~92-min orbit; verify count). Frame 0: Earth's glowing limb from orbit + "16 SUNRISES". Comment bait: "Which time zone counts? 🤔".
- [Space · Short · your body] "In space you grow up to 5 cm taller" — the spine stretches without gravity, shrinks back on landing (NASA; verify 3 % / ~5 cm). Frame 0: an astronaut floating in the ISS beside a tape measure + "+5 CM". Astronaut pillar, astronaut IN space at frame 0.
- [Space · Short · discovery ≤ 30 days] Two supermassive black holes in the tightest pair ever confirmed at that age of the universe (Chandra, Dec 2026 — find the paper, separation and when they merge). Frame 0: two glowing cores almost touching + one number. Title "Two Monster Black Holes Are About to Collide".
- [Space · Short · discovery ≤ 30 days] A "pristine" galaxy whose stars are almost pure hydrogen and helium — a glimpse of the first stars (Wired, Dec 2026; verify the object and metal fraction). Frame 0: a galaxy with "0 % METAL"-style claim if the data supports it.
- [Space · Short · big question] "Jupiter has no ground — you'd fall forever" (gas → liquid metallic hydrogen, crushing pressure; verify depths/pressures). Frame 0: Jupiter filling the screen + "NO GROUND". Comment bait: "Would you jump? YES/NO".
- [Space · Long · search "what happens to your body in space"] What Space Does to Your Body in One Year (taller spine, bone loss, blood shift, eyes changing shape (SANS), inner ear, DNA/telomeres from the NASA Twins Study — verify each) — pillar hub for the helmet/can't-stand/taller Shorts; astronaut-in-space cover.
- [Space · Short · Turkish-voice test candidate] "Uzayda boyun 5 cm uzar" — Turkish version of the taller-in-space idea, if the Dec 27 test works.
- [Space · Long · search "starship explained"] Why Catching a Rocket Changes Everything (explain reusability, chopsticks, cost per kg — evergreen engineering, NOT news; use only free-licence or own visuals; verify figures). Space-tech pillar.

_New 2026-12-25 (trend research: NatGeo/Patch 2027 sky guides, 2026 discovery round-ups; verify every number with a primary source before production):_
- [Space · Short · timely, pillar: big events] "The longest solar eclipse of your life is 7 months away" — total eclipse Aug 2 2027, up to 6 min 23 s of totality (Luxor), not beaten until 2114; partial from Türkiye. Frame 0: the Sun with a black disc + "6 MIN 23 SEC". Comment bait: "Will you travel to see it? YES/NO".
- [Space · Long · search "solar eclipse 2027"] Solar Eclipse of the Century: August 2, 2027 — where to see it, why it lasts so long (Moon near perigee, Earth near aphelion, path near the equator — verify), what you'll see in Türkiye. Evergreen search through August.
- [Space · Short · timely, pillar: future/doom-but-safe] "An asteroid half a mile wide will pass as close as the Moon" — 1999 AN10, Aug 6–7 2027, the largest this close since 1918 per Patch (verify size + distance with JPL CNEOS). Twist: zero impact risk, visible in binoculars. Frame 0: Moon + asteroid + "AS CLOSE AS THE MOON".
- [Space · Short] The only green star ever found — white dwarf WD J1330+6435 (Warwick, Oct 2026; sodium absorbs the red/orange/yellow light — verify). Frame 0: a green dot among white stars + "A GREEN STAR". Comment bait: "Did you know stars can't be green? 👀".
- [Space · Short · second Earths] A planet survived its star's death — WD 1856 b, Jupiter-size, circles a dead star every 34 hours, ~80 ly away; JWST found methane (verify). Frame 0: a tiny white dot next to a huge planet + "34-HOUR YEAR".
- [Space · Short] Saturn has a hexagon on top — and now a 10-sided pattern at the bottom (Hubble "southern decagon", Science Advances 2026, one side > 10,000 miles — verify). Frame 0: Saturn + "10 SIDES".
- [Space · Short · mystery framing] "A planet disappeared" — hot Jupiter TOI-2535 b stopped transiting because an unseen neighbour tilted its orbit (verify with the paper). Title formula "Something strange is happening around TOI-2535".
- [Space · Short · superlative] One galaxy, THREE supermassive black holes — JWST, J0148-4214, Aug 2026 (verify). Frame 0: three glowing cores + "3 MONSTERS, 1 GALAXY".
- [Space · Short] One photo, 300 million stars — the Roman Space Telescope's first image of the Milky Way's core (Dec 2026; verify count and that it's Roman, not Webb). Frame 0: grain of sand on a fingertip vs the image.
_New 2026-12-24 (trend research: Gaia DR4 release Dec 2 2026, 2026 year-end discovery lists; verify every number before production):_
- [Space · Short · discovery, ship by ~Jan 1] "A black hole is hiding 650 light-years from you" — the closest black hole known, found in Gaia DR4 (Dec 2 2026; BH21, paired with a white dwarf). Frame 0: Earth + a dark circle + "650 LIGHT-YEARS". Comment bait: "Should we worry? YES/NO" (answer: no — explain why).
- [Space · Short · discovery] A black hole 37 times heavier than the Sun is sleeping in our galaxy — Gaia DR4's heaviest dormant black hole; it doesn't glow, so it was invisible until Gaia saw its companion star wobble. Frame 0: the Sun ×37.
- [Space · Long · search "closest black hole to earth"] How Close Is the Nearest Black Hole? (Gaia BH1–BH3 → DR4's 23 new ones, why "dormant" ones are invisible, what would happen if one came close) — feeder for the two Shorts above; Big-questions pillar.
- [Space · Short · timely Dec 31–Jan 1] "In 2027 you'll travel ~940 million km — without leaving your couch" (Earth's orbit ≈ 940 M km at ~107,000 km/h; verify). Frame 0: a person on a sofa + Earth.
- [Space · Short] Gaia mapped 2.8 billion stars — and that's only about 1–2 % of the Milky Way (verify 100–400 billion estimate). Frame 0: a handful of sand.
- [Space · Short · second Earths] A rocky planet 48 light-years away is leaking its air into space (helium escaping from LHS 1140 b, 2026; verify). Comment bait: "Could we still live there? YES/NO".
- [Space · Short] Dust from asteroid Bennu holds building blocks of life — sugars and phosphates, brought to Earth by OSIRIS-REx (verify what was and wasn't found; ATP itself was not).
- [Space · Short · familiar object] Every black-hole crash stretches you by less than a proton's width (gravitational waves; LIGO-Virgo-KAGRA ~490 detections by 2026; verify). Frame 0: a ruler on your arm.
- [Space · Long · search "biggest space discoveries 2026"] The 7 Biggest Space Discoveries of 2026 (Gaia black holes, LHS 1140 b atmosphere, Bennu organics, JWST early black hole, 490 gravitational waves…) — year-end search spike, publish by Dec 30/Jan 2.
_New 2026-12-23 (familiar-object-first hooks; verify every number):_
- [Space · Short · hook "your body"] Your body is made of dead stars — the calcium in your bones and iron in your blood were forged in stars/supernovae. Frame 0: a glowing hand. Comment bait: "So are you a star? 👍/👎".
- [Space · Short] The Moon is drifting away ~3.8 cm a year — about as fast as your fingernails grow. Frame 0: fingernail + Moon.
- [Space · Short] The footprints on the Moon could last millions of years — no wind, no rain (verify ranges). Frame 0: boot print, huge.
- [Space · Short] Olympus Mons is ~2.5× taller than Everest — and so wide you couldn't see its top from the base (verify). Pairs with Everest imagery we already licensed.
- [Space · Short] On Uranus one pole gets ~42 years of nonstop daylight, then 42 years of night (98° tilt; verify). Frame 0: Earth tipped on its side.
- [Space · Short] Space is silent — but a black hole in the Perseus cluster "hums" a B-flat ~57 octaves below middle C (NASA sonification, Chandra; verify). Comment bait: "Would you listen?".
- [Space · Long · search "what if earth stopped spinning"] What If Earth Stopped Spinning? (1,670 km/h at the equator, oceans migrate to the poles, 6-month days) — high-volume "what if" search.
- [Space · Long · search "how long to travel to the nearest star"] How Long Would It Take to Reach the Nearest Star? (car, jet, Voyager ~75,000 yr, light sail) — scale cues every chapter; feeder Short "Voyager would need 75,000 years".
- [Space · Short] The biggest reservoir of water we know floats around a quasar 12 billion light-years away — ~140 trillion times Earth's oceans (APM 08279+5255; verify).
_New 2026-12-22 (space only):_
- [Space · Short · timely Jan 22] The only supermoon of 2027 — why the Moon looks up to ~14 % bigger (perigee vs apogee; verify %).
- [Space · Long · search "how big is the universe"] How Big Is the Universe, Really? Zoom out from Earth to the observable edge (93 billion ly; verify) — scale cues every chapter.
- [Space · Long · search "what is inside a black hole"] What's Actually Inside a Black Hole? (event horizon, singularity, time freezing for an outside observer) — paired with the spaghettification Short.
- [Space · Short] Mars opposition Feb 19 is the farthest this century — Mars will look tiny (eccentric orbit; ~101 M km).
- [Space · Short] Saturn would float in a bathtub — if one were big enough (density < water; verify 0.69 g/cm³).
- [Space · Short] It rains iron on WASP-76b (paradox: a planet where it rains metal at night; verify).
- [Space · Short] There are more stars in the universe than grains of sand on all Earth's beaches (verify estimates; comment bait: "do you believe it?").
- [Space · Short] You'd be younger on the ISS: astronauts age slightly slower (time dilation, ~0.005 s per 6 months; verify).
- [Space · Long] What Would Happen If the Sun Disappeared? (8-minute delay, darkness, cooling, orbits) — strong "what if" search term.
_Earlier (still open):_
- [Space · Short · timely early Jan] Earth is closest to the Sun in January — so why is it winter? (perihelion Jan 3)
- [Space · Short · timely Jan 3–4] The Quadrantids: a meteor shower from a "dead" comet/asteroid, peak only a few hours long (~03:25 UTC Jan 4, good for Turkey).
- [Space · Short · timely ~Jan 3] The brightest "star" before sunrise isn't a star — it's Venus at greatest western elongation.
- [Space · Long · timely before Feb 6] Ring of fire: why the Moon sometimes can't cover the Sun (annular eclipse Feb 6 2027).
- [Space · Long] 7 planets too weird to be real (diamond rain, glass rain, a planet hotter than some stars…).
- [Space · Short] Sunlight you see is ~8 minutes old — but the energy is thousands of years old.
- [Space · Short] You could cross a supermassive black hole's edge without noticing — a small one would shred you (spaghettification).
- [Space · Short] If the Sun were a basketball, Earth would be a peppercorn ~26 m away (verify numbers).
- (AI Skills ideas removed 2026-12-22 — series discontinued.)

## Tag rules (2026-12-24)
15–20 tags per video, in this order: 1) the exact search phrase people type ("what happens if you take your helmet off in space"), 2) the main subject and close variants (neutron star, pulsar, magnetar), 3) related searched questions, 4) broad niche tags (space facts, astronomy, universe, space, science), 5) `shorts` for Shorts, `cosmos tv`, then 2–3 Turkish tags (uzay, bilim, + the subject in Turkish). No "turkish subtitles"/"türkçe altyazılı" tags (they tell YouTube nothing about the topic). Tags help little; title, cover and the first 2 seconds matter far more.

## Thumbnails (long videos) — every long video gets its own designed cover (Ayhan, 2026-12-21 — non-negotiable)
Ayhan wants the cover itself to spark curiosity: a **custom-designed thumbnail made for that one video**, never a frame from the video and never the generic template alone. Plan it as part of the video, not as an afterthought.
1. **Plan the cover at the script stage.** Before writing narration, write down the thumbnail concept next to the title: (a) the one surprising claim/number, (b) one big visual metaphor that shows it (e.g. RAG → a 300-page stack where an AI eye lights up ONE snippet), (c) what the viewer must wonder ("how can it skip 99% and still answer?"). Title and cover must complement each other, not repeat the same words.
2. **Draw it with a per-video script** `tools/<slug>/cover.py` (cairo, 1280×720; Space: may use a Blender/NASA hero image as the base). Reference: `tools/rag-explained/cover.py`. `tools/thumb.py` is only a fallback starting point.
3. **Design rules:** max 4 words in 2 lines (huge, thick black outline, left side), ideally a shocking number ("99%", "1 TEASPOON = A MOUNTAIN"); ONE big focal object on the right with a glow; one red circle/arrow on the key detail; strong contrast between bright subject and dark background; series tag top-left; nothing important in the bottom-right 220×90 px (duration stamp). New palette/composition every video.
4. **Make 2 variants** (different text or composition), put them side by side together with 320×180 downscaled copies, and pick the one that is still readable and intriguing at 320 px. Note the losing variant's text in the topic log for later A/B ideas.
5. Save as `videos/<slug>-cover.png` (< 2 MB), commit with the video, and set it with `youtube_update_video_thumbnail` (raw URL) right after the upload.
6. **UPDATE 2026-12-23: custom thumbnails now WORK via `youtube_update_video_thumbnail` (nearest-star video).** Old blocker (2026-12-21): YouTube refuses custom thumbnails for this channel ("doesn't have permissions to upload and set custom video thumbnails"). Custom thumbnails need *intermediate features* = phone verification by the primary channel owner: YouTube Studio → Settings → Channel → Feature eligibility → Intermediate features → Verify phone number (or youtube.com/verify). Until Studio shows "Enabled" for custom thumbnails: still make the cover, try the API once, and if refused send Ayhan a push notification with the raw cover URL so he can upload it in Studio (Content → video → Thumbnail → Upload file).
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
5. Add the video to the playlist **"Space" `PLevQnATrItAY`** (account 242267) with `youtube_add_video_to_playlist`. **Shorts too get a custom thumbnail** (YouTube allows Shorts thumbnails since 2026): export frame 0 (`ffmpeg -ss 0.05 -i <mp4> -frames:v 1 -q:v 3 videos/thumbs/<slug>-short-thumb.jpg`, must be < 2 MB), commit, push, then `youtube_update_video_thumbnail` with its raw URL. Frame 0 already follows the hook rules, so it is the best Shorts cover.
6. **Shorts only — cross-post to Instagram as a Reel** with Windsor `instagram_create_video_post` (account `17841463785247888`, same raw GitHub video_url, `share_to_feed: true`, `is_ai_generated: true` because the narration is AI TTS, and **`trial_params: {"graduation_strategy": "SS_PERFORMANCE"}`** = Trial Reel shown first to NON-followers and auto-shared to followers if it performs (Ayhan 2026-12-25: with 5 followers, normal Reels reached only ~20 people). If the API refuses trial_params (e.g. trial cap), post once more without it and note that in the topic log). Caption: English hook + emoji, one Turkish line, `🇹🇷 Türkçe altyazılı · English narration`, `Follow @cosmostvzyx for a new space video every day.`, then 8–10 hashtags (no #shorts; use #reels + topic tags + #uzay/#yapayzeka #bilim #türkçealtyazılı). Only post files that really have Turkish subtitles.
6b. **Long videos — Instagram Reel cut (Ayhan, 2026-12-23):** every long video also gets a separate vertical Reel cut for Instagram (not uploaded to YouTube, so it doesn't use the daily upload): 1080×1920, 22–30 s, new short narration (`am_michael` 1.15) built from the video's strongest numbers, all Shorts rules (familiar object at frame 0, claim at full opacity, Turkish subtitle box, seamless loop, binary YES/NO question on screen). Reuse the long video's images; draw in uint8 OpenCV + cairo (renders in ~1 min). Encode with a bitrate (`-b:v 7M`), not CRF — the sandbox can force CRF 15 (a 23 s Reel came out at 204 MB). Save as `videos/<date>-<slug>-reel.mp4`, scripts in `tools/<slug>-reel/`, and post with `instagram_create_video_post` exactly like a Short (Trial Reel, @cosmostvzyx). Caption: hook, one Turkish line, `🇹🇷 Türkçe altyazılı · English narration`, "Full video on YouTube: Cosmos TV" + the YouTube link, 8–10 hashtags.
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
| 2026-12-22 | Short (29 s) | Space | One teaspoon of neutron star = Mount Everest (crushed core, 1.4 Suns in ~20 km, atoms → neutrons, 716 spins/s, "not even a real star?" comment bait) [hook: shocking comparison; first upload on 242267] — file `videos/2026-12-22-neutron-star-teaspoon-everest.mp4`; AI person ✓ (Gamma, `brand/people/astrophysicist-woman-teaspoon-glow.jpg`, Ayhan: tick "Altered or synthetic content" in Studio); NASA PIA21085 + STS-58 + iss074e0003055; playlist skipped (none on 242267 yet); Instagram Reel media 18109609397454843; 2026-12-23 retitled (was "1 Teaspoon of This Star Weighs as Much as Everest") to familiar-first "This Teaspoon Weighs as Much as Mount Everest 🤯" after 203 views / 84 % IG skip on day 1 | https://www.youtube.com/watch?v=JZiyFRaE1dA |
| 2026-12-23 | Long (6:22, 1440p) | Space | How long would it take to reach the nearest star? (Proxima 4.24 ly / 40 trillion km, 1 AU = 1 cm → 2.7 km; car 46 Myr, jet 5 Myr, light 4 y 3 m; Voyager 1 one light-day Nov 18 2026, >73,000 yr; Parker 692,000 km/h → ~6,600 yr; Starshot 20 % c → ~20 yr; Proxima b; binary comment question "one-way trip? yes/no") [hook: shocking number "73,000 years"; title: search phrase] — file `videos/2026-12-23-nearest-star.mp4` (85.5 MB, 2-pass 1.5 Mb/s); AI people ✓ (2 new Gamma: `brand/people/astronomer-woman-desert-telescope-alpha-centauri.jpg`, `engineer-cleanroom-light-sail-chip.jpg`; reused astronaut-saturn-cockpit — Ayhan: tick "Altered or synthetic content"); NASA PIA17462, PIA26353, Blue Marble 2012, NHQ201808120017 + ESA/Hubble potw1343a, Alpha Cen A&B; cover "73,000 YEARS" + circled red star (loser: "ONLY 20 YEARS?") — thumbnail API ✓ WORKED; playlist Space ✓; render took ~2 h (too slow — see Time budget) | https://www.youtube.com/watch?v=p2dxJ5nh4jc |
| 2026-12-23 | Reel only (23 s) | Space | Instagram cut of the nearest-star long video: "73,000 YEARS" on Earth at frame 0 → Voyager 61,000 km/h → car 46 M → Parker 6,600 → laser sails 20 → "not built yet" loop + YES/NO [hook: shocking number, familiar-first] — file `videos/2026-12-23-nearest-star-reel.mp4`; Instagram Reel media 18139096468790632; not on YouTube | — |
| 2026-12-24 | Short (26.5 s) | Space | What happens if you take your helmet off in space? — ~15 s of consciousness (countdown "story clock" ring on screen), won't explode (skin holds), won't freeze instantly, don't hold your breath (lungs tear), 1960s NASA suit-leak test: last memory = spit boiling on the tongue, air back within ~90 s → likely live; loop "…that's why astronauts never—" → "Take off your helmet…"; on-screen YES/NO "Could you stay calm 15 s?" [pillar: astronaut life; hook: familiar object (helmet) + number "HELMET OFF? 15 SECONDS"; title: "Take Your Helmet Off in Space: 15 Seconds 😱"] — file `videos/2026-12-24-helmet-off-15-seconds.mp4`; AI person ✓ (Canva, `brand/people/astronaut-woman-airlock-holding-helmet.jpg` — Ayhan: tick "Altered or synthetic content" in Studio); NASA iss059e002710, iss038e020281, iss053e079613, S99-00157; playlist Space ✓; Instagram Reel media 18657024721058684 | https://www.youtube.com/watch?v=0zDGGH-5FpI |
| 2026-12-25 | Short (24.4 s) | Space | Why astronauts can't walk after landing — bones lose up to 1.5 %/month (CSA: 6 months ≈ 20 years of bone loss on Earth for 50+), blood volume ~-15 % → pools in the legs → faint (NASA OI brief), real reason = inner ear stopped feeling gravity / brain forgot which way is down; 'BODY STATUS' HUD (bone/blood/balance bars draining) as story device; warm steppe grade + D-Lydian pad (visibly different from the cold helmet Short); loop "…carried to a chair, because—" → "Six months in space, and you can't even stand up"; on-screen YES/NO "Would you do 6 months?" [pillar: astronaut life (2nd of the streak); hook: familiar person in a chair + number, no "?" — "6 MONTHS / CAN'T STAND"; title: "6 Months in Space and You Can't Stand Up 😵"] — file `videos/2026-12-25-why-astronauts-cant-walk-after-landing.mp4`; AI person ✓ (Gamma, `brand/people/astronaut-man-landing-chair-steppe-blanket.jpg` — Ayhan: tick "Altered or synthetic content" in Studio); NASA iss040e074772, NHQ201810040060 (Bill Ingalls); playlist Space ✓; frame-0 thumbnail ✓; Instagram Reel media 18115120916629105 | https://www.youtube.com/watch?v=OTEhz-DTFMI |
| 2026-12-26 | Long (6:36, 1440p) | Space | How big is the universe, really? (and does space ever end?) — grain of sand → Webb deep field (thousands of galaxies), light as ruler (Earth 12,742 km, ×7.5/s, Moon 1.3 ls, Sun 8 lmin, Proxima 4.24 ly, Voyager >70,000 yr / 1 light-day after ~49 yr), Milky Way 100,000 ly & 100–400 bn stars, solar system = coin → Milky Way ≈ 2,600 km > Türkiye, Hubble 1920s, Andromeda 2.5 Mly (collision ~50/50), Laniakea ~500 Mly / 100,000 galaxies, few hundred bn–2 tn galaxies, 13.8 Gyr vs 46 bn ly radius (balloon/ant), ~93 bn ly sphere, CMB 380,000 yr / 2.7 K, everyone's own bubble, flat to ~0.25 %, ≥250× (Vardanyan 2011), twist: 18 bn ly reach limit = 94 % of galaxies unreachable, 160 bn stars/yr slip away; answer: no one knows — infinite or finite-without-edge, no "outside"; YES/NO on screen; teaser black-hole video [pillar: big questions; hook: grain of sand; title: search phrase] — file `videos/2026-12-26-how-big-is-the-universe.mp4` (74 MB, single-pass 1.65 Mb/s, render ~20 min in 2 parts); AI person ✓ (1 new Canva: `brand/people/stargazer-man-hilltop-milky-way.jpg`; reused astronomer-woman-desert-telescope — Ayhan: tick "Altered or synthetic content"); NASA webb_first_deep_field, Blue Marble 2012, PIA10748, PIA04921, Hubble XDF, PIA16873; cover "93 BILLION LIGHT-YEARS" + circled "YOU" in Webb field (loser: "94% GONE FOREVER") — thumbnail ✓; playlist Space ✓. Note: working WAVs were accidentally pushed in commit c19d7ba (removed in ff935c5; .gitignore added) | https://www.youtube.com/watch?v=fWsJz0WPplw |
| 2026-12-26 | Reel only (22.5 s) | Space | Instagram cut of the universe-size video: Webb deep field + "94% UNREACHABLE" at frame 0 → grain of sand → 93 billion ly → space stretches → 18 billion ly limit → 160 billion stars/year "So—" loop + YES/NO — file `videos/2026-12-26-how-big-is-the-universe-reel.mp4`; Instagram Reel media 18104718242432641 (Trial Reel refused: too few followers → normal Reel); not on YouTube | — |
| 2026-12-27 | Short (24.5 s) — **Sunday Turkish-narration test #1** | Space | Ay her yıl 3,8 cm uzaklaşıyor (Moon drifts 3.8 cm/yr ≈ fingernail growth; Apollo mirrors + lasers; ~2 m farther since 1969 (extrapolation); 1.4 bn yr ago Moon closer, day ≈ 18 h; will it leave? No — Sun becomes a red giant first (~5 bn yr); loop "Ama o güne kadar, her yıl—" → "Ay, her yıl senden 3,8 santim kaçıyor"; on-screen EVET/HAYIR "Ay olmasa yaşar mıydık?") [pillar: big questions/familiar object; hook: Moon + "AY KAÇIYOR / 3,8 CM / YIL"; title: "Ay Her Yıl Bizden Kaçıyor: 3,8 cm 🌙 #shorts"] — Piper tr_TR-dfki-medium (length-scale 0.85) WORKED; Turkish captions + ENGLISH subtitle box; moonlit silver-blue grade + green-laser accent, E-minor bell pad; file `videos/2026-12-27-moon-drifting-away-tr.mp4` (28 MB, render 2m41s); AI person ✓ (Canva, `brand/people/astronomer-woman-observatory-green-laser-moon.jpg` — Ayhan: tick "Altered or synthetic content" in Studio); NASA GSFC_20171208_Archive_e000868 (LRO full Moon), Blue Marble 2012 (e001386), as14-67-09386 (Apollo 14 LRRR); playlist Space ✓; frame-0 thumbnail ✓; Instagram Reel media 18124095890081855 (Trial Reel refused: too few followers → normal Reel) | https://www.youtube.com/watch?v=mYJ--EQxRU8 |
