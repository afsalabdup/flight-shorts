# Flight Shorts / ScienceTech2020: project notes

Hand-over notes for continuing this project in a new chat. Last updated **30 Dec 2026**.

- **Owner:** Afsal (GitHub `afsalabdup`)
- **YouTube channel:** **ScienceTech2020**
- **Facebook Page:** **Daily Videos**
- **Instagram:** **@daily_video5** (Business account)
- **Repository:** https://github.com/afsalabdup/flight-shorts (public, branch `main`)
- **Docs site:** https://afsalabdup.github.io/flight-shorts (privacy and terms pages for Google and Meta)

---

## 1. What it does

Three automated series of vertical Shorts (1080×1920, 30 fps, about 24–40 s). Each one is rendered in GitHub Actions, uploaded to YouTube to go public at **7:30 PM IST**, then shared to the Facebook Page and Instagram as a **Reel and a Story** at about 7:35 PM.

| Day (IST) | Series | Code | Queue file |
|---|---|---|---|
| Mon / Wed / Fri | ✈️ Flight routes: animated map or globe with cabin audio | `shorts/` | `routes.json` (+ `airports.json`) |
| Tue / Thu / Sat | 🪐 Space Facts: ray-cast planets, narrated facts, choir music | `space/` | `space_episodes.json` |
| Sun | 🐙 "Sounds Fake, But It's Real": 2D cartoon explaining one surprising fact | `fake/` | `fake_episodes.json` |

Each queue entry has `status` (`todo` → `posted`, or `rendered` when upload is off) plus `posted_on`, `video_id`, `publish_at`, `gh_run`, `share_title`, `share_text`, `fb_video_id`, `ig_media_id`, `fb_story_id`, `ig_story_id`, `story_tries` and `shared_on`. The bot commits progress back to the repo.

---

## 2. Architecture

```
cron-job.org (exact timers, workflow_dispatch via GitHub API)
   └─> GitHub Actions workflows (+ GitHub's own cron as backup)
         post-short.yml  -> python -m shorts.pipeline   (flights)
         post-space.yml  -> python -m space.pipeline    (space)
         post-fake.yml   -> python -m fake.pipeline     (cartoons)
             render video -> upload to YouTube (publishAt 19:30 IST) -> save .mp4 as run artifact -> commit queue JSON
         share-meta.yml  -> python -m shorts.social     (daily ~19:35)
             find today's posted item (or yesterday's, if sharing failed) -> download that run's artifact
             -> Facebook Reel + Story, Instagram Reel + Story -> commit IDs
```

### Timers (cron-job.org, time zone Asia/Kolkata)

Each timer sends `POST https://api.github.com/repos/afsalabdup/flight-shorts/actions/workflows/<file>/dispatches` with body `{"ref":"main"}` and these headers:
- `Authorization: Bearer <fine-grained PAT>`
- `Accept: application/vnd.github+json`
- `X-GitHub-Api-Version: 2022-11-28`
- `Content-Type: application/json`

| Timer | Schedule (IST) |
|---|---|
| Flights | Mon / Wed / Fri 12:00 |
| Space Facts | Tue / Thu / Sat 12:00 |
| Sounds Fake | Sun 12:00 |
| Share to FB/Insta | daily 19:35 |
| Weekly compilation | Sun 12:15 · `post-short.yml` with body `{"ref":"main","inputs":{"route":"weekly"}}` (added 30 Dec 2026, if Afsal has set it up) |

The PAT is fine-grained, limited to this repo, with **Actions: Read and write** only. It **expires 8 Dec 2027**.

### GitHub cron backups (UTC)

| Workflow | Cron (UTC) | IST |
|---|---|---|
| Flights | `17 6,8,10 * * 1,3,5` | 11:47, 1:47, 3:47 PM |
| Space | `47 6,8,10 * * 2,4,6` | 12:17, 2:17, 4:17 PM |
| Cartoons | `17 7,9,11 * * 0` | 12:47, 2:47, 4:47 PM |
| Share | `3 14`, `33 14`, `13 15` daily | 7:33, 8:03, 8:43 PM |

### Safety guards (in code)

- **Once per day:** each series pipeline posts at most once per day, based on `posted_on` or `rendered_on` matching today in IST.
- **Run window:** `shorts.pipeline.in_window(days)` lets a run act only on its own IST weekdays, between 10:30 and 19:00. This applies to scheduled, timer and test runs alike. Only a run that names a specific item (the `ROUTE` or `EPISODE` input) skips the check.
- **Share timing:** the share job skips any item whose YouTube `publish_at` is still in the future.
- **One video per share run:** the share job shares one item per run. It prefers today's video, then catches up on yesterday's.
- **Story retries:** a failed Story is retried on later runs, up to 3 tries (`story_tries`).
- **Instagram upload retries:** uploads that fail with `ProcessingFailedError` are retried 3 times, 30 s apart.
- **Estimated flight times:** a flight with `flight_min: null` (an estimated time) is **not uploaded** unless `ALLOW_ESTIMATED_TIMES=true`.

### Secrets and variables (GitHub → Settings → Secrets and variables → Actions)

- **Secrets:**
  - `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`: Google OAuth. Until 30 Dec 2026 the token had only `youtube.upload`; `tools/get_token.py` now also asks for `youtube` (playlists, later pinned comments). `shorts/upload.py` no longer passes scopes when refreshing, so whatever the token allows is used. The consent screen is in production and the audit form has been submitted.
  - `META_PAGE_ID`, `META_IG_USER_ID`, `META_PAGE_TOKEN`: a long-lived Page token from the Meta app **"Daily Videos Poster"**, which was switched to **Live (Published) on 14 Dec 2026**. Before that, posts were visible only to app admins.
    - App ID `1913392046485987`. Display name was mistyped "Daily Videos Poste"; corrected to "Daily Videos Poster" on 14 Dec (only shows in the developer dashboard).
    - App settings → Basic: privacy URL `…/flight-shorts/privacy.html`, terms URL `…/flight-shorts/terms.html`, data deletion instructions URL = the privacy page, category set, 1024 px "Daily Videos" icon uploaded.
    - Live mode works without App Review because the token's user is the app admin posting to their own Page and Instagram account. Permissions: `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `instagram_basic`, `instagram_content_publish`, `business_management`.
- **Variables:**
  - `AUTO_UPLOAD=true`
  - Optional: `PUBLISH_TIME_IST` (default 19:30), `SYNTHETIC_MEDIA` (default false), `META_STORIES` (default true), `ALLOW_ESTIMATED_TIMES`.
- **Never** paste tokens into chat. They go only into GitHub Secrets or cron-job.org headers.

### Instagram comment replies (from 17 Dec 2026)

- `shorts/replies.py` + workflow `reply-comments.yml` (every 20 min, 7:30 AM to 1:10 AM IST; Afsal adds the workflow file himself). Replies to new comments on @daily_video5 with rotating fixed templates (free; Afsal chose no paid Claude API on 17 Dec): right / wrong quiz guesses name the answer, "What would you do?" answers and friendly comments get thanks. Word rules leave religious / political / negative words, questions, long or non-English-script comments for Afsal ("For Afsal to answer" in the run summary) and ignore spam.
- Needs `META_PAGE_TOKEN` regenerated with `instagram_manage_comments` added (7 permissions; tick both Pages and both IG accounts). No other secret.
- Variable `REPLY_MODE`: `draft` (default, posts nothing, only lists drafts) or `live`. Limits: 15 a run, 80 a day, comments under 48 h old on posts under 21 days old. State (comment ids only) in the Actions cache under `.reply-state/`.
- Same code in stickonomics (`stick/replies.py`).

### One-off specials (from 17 Dec 2026)

- A special is an item in `fake_episodes.json` with `"special": true`, `"status": "special"`, `"mp4": "specials/<file>.mp4"` (stored in the repo), `posted_on` = the day to share, `publish_at` = earliest share time (UTC), and `share_title` / `share_text`.
- It goes to **Facebook and Instagram only** (no YouTube). `gh_run` just points at a recent run that still has an artifact (30-day retention), because `share-meta.yml` always downloads one; `social.post` then uses the repo `mp4` instead.
- The share job's normal runs (19:33–20:43 IST) skip it while `publish_at` is in the future, so it needs a **one-off cron-job.org run of the Share workflow after `publish_at`**. If that fails, the next day's 19:35 run catches it up.
- **Current special:** #900 "2027: a new me!!" cat Reel (`specials/cat_2027_new_me.mp4`, made by `specials/cat2027.py`): **31 Dec 2026 at 9 PM IST** (`publish_at` 20:55 IST) on Daily Videos + @daily_video5. Needs the one-off cron-job.org timer at 21:00 IST on 31 Dec.

### Playlists (from 30 Dec 2026)

- `shorts/playlists.py`: after each upload, the flight / Space / Sounds Fake pipeline adds the new video and up to 25 older ones of that series (`"playlisted": true` marks done) to its playlist: "Flight Routes ✈️ Animated", "Space Facts 🪐", "Sounds Fake 🐙" (Afsal made these by hand on 30 Dec with all earlier videos in them). Compilations go to "Flight Route Compilations ✈️ (Long Videos)". Playlists are matched by how the title starts (ignoring emoji and case; see `KEYS`), or created (public) the first time. Videos already in a playlist are skipped, so nothing is added twice.
- Needs a `YT_REFRESH_TOKEN` with the `youtube` scope. With the old upload-only token the step is skipped with a note in the run summary; uploads are never affected.

### Weekly long-form compilation (from 30 Dec 2026)

- Why: Shorts watch time doesn't count toward YPP watch hours; long-form (16:9) videos do. New YPP entry bar from 1 Feb 2027: 8,000 watch hours (365 days) or 20M Shorts views (90 days).
- `shorts/compilation.py`, started by `post-short.yml` with input `route = weekly` (Sunday cron-job.org timer). It picks up to 6 posted routes without `compilation_video` (this week's first, then the oldest) and **waits until at least 5 exist**, so once the back catalogue is used up it runs about every other week. It re-renders each route, centres the vertical video on a blurred copy in 1920×1080, with route details left and series info right, plus intro (4 s), "next route" cards (2 s), and an end card (7 s, room for end screens). Chapters go in the description (first chapter at 0:00 includes the intro).
- Uploads as a normal video, public at 18:00 IST (before the 19:30 cartoon Short), category Travel, then adds it to the compilations playlist and sets `compilation_video` / `compilation_on` on the routes. Guard: one compilation per 6 days. Not shared to Facebook/Instagram.
- Preview locally: `python -m shorts.compilation --dry-run --routes 16 17 18 19 20`.
- Next idea (not built): 10–20 min horizontal "relaxing flight" videos (slow map crossing, cabin hum) for watch time.

### Global routes and queue order (from 30 Dec 2026)

- Afsal wanted more routes outside India. Added #37–46 ("World records & famous routes"), all with real flight times and sources in `routes.json`: JFK→SIN (world's longest), LHR→PER, LAX→SYD, DXB→AKL, LHR→JFK, CJU→GMP (world's busiest), HND→HNL, SYD→SCL, HKG→TPE. New airports: PER, LAX, CJU, GMP, HND, HNL, SCL, HKG, TPE (with facts).
- The queue order in `routes.json` is the posting order (the first `todo` goes next). It now mixes about 2 international routes per domestic one: COK→MLE, DXB→LHR, BOM→GOI, JFK→SIN, COK→SIN, MAA→IXZ, LHR→JFK, …
- **Westray → Papa Westray (world's shortest flight, 2.8 km) was tried and dropped:** the map can't zoom that far, so the islands render as blurry blobs and the plane barely moves. It would need a dedicated close-up renderer.

---

## 3. Code map

**Flights (`shorts/`)**

| File | Role |
|---|---|
| `common.py` | Paths, fonts, IST, time and feet helpers |
| `basemap.py` | Flat Mercator basemap (LON 28–96, LAT −14–50), coastlines, Caspian fix |
| `texture.py` | Earth texture for the globe |
| `render_flat.py` | 24 s flat-map renderer (short and medium routes) |
| `render_globe.py` | 30 s orthographic globe with track-up camera (long-haul and polar), parallel segments, pole detection |
| `variety.py` | Per-route hook line, "Did you know?" destination card, HUD layout clear of the platform buttons, voice, greeting and chime rotation, engine style, soft bottom shade |
| `audio.py` | Synthesized cabin ambience (engine hum by aircraft size, air, chimes), Piper announcements, mix |
| `captions.py` | Title, description and tags (including the destination fact) |
| `make_video.py` | Builds one route: `python -m shorts.make_video N --out DIR [--stills t…]` |
| `upload.py` | YouTube Data API v3 `videos.insert` (resumable), publishAt, category from meta (19 Travel, 28 Science and Tech, 27 Education) |
| `pipeline.py` | Flight job entry; also holds the shared `in_window`, `publish_at` and `summary` helpers |
| `meta.py` | Graph API v25.0: Facebook Reels (`/video_reels`), Facebook Stories (`/video_stories`), Instagram Reels and Stories (resumable upload via `rupload.facebook.com`, `thumb_offset` cover at 0.4 s) |
| `social.py` | Share-job logic (`find`, `post`, `check`); imports nothing heavy |

**Space (`space/`)**

| File | Role |
|---|---|
| `bodies.py` | Procedural textures and settings for saturn, jupiter, neptune, uranus, venus, mars, mercury, moon and sun: bands, Great Red Spot, craters with bump maps, maria, sunspots, rings |
| `render.py` | Ray-cast oblate planet, ring profile with mutual shadows, atmosphere halo, emissive Sun, starfield and nebula, karaoke captions, `bars` and `pair` panels, hook, end card. Feature-facing camera via the episode's `face` field |
| `exotic.py` | Black hole (light paths traced around it, orbiting disk, bent starfield) the neutron star's beams, magnetar field and flare, glass rain, spiral galaxy, cosmic web |
| `narrate.py` | Kokoro ONNX voice: blend of 0.6 `am_michael` + 0.4 `am_onyx`, short lines with pauses; downloads the model to `.cache/space/kokoro` |
| `audio.py` | Synthesized choir ("aah/ooh" formants, one of 4 chord progressions per episode), shimmer, whooshes, pings, dry voice EQ, ducking |
| `make.py`, `pipeline.py`, `common.py` | Episode build and job entry |

**Cartoons (`fake/`)**

| File | Role |
|---|---|
| `toon.py` | Cairo vector kit: eyes, brows, mouths, sweat, octopus "Ollie", fish "Dr. Finn", drops, sea set, bubble wipe, labels. Font: Fredoka (OFL) |
| `episodes/*.py` | One module per episode: `LINES`, `VOICES`, `WHO_COLORS`, `HILITE`, `HOOK`, `HOOK_UNTIL`, `setup`, `transitions`, `draw`, `sfx`. Current modules: octopus, honey (hamster explorer, mummy, germs, bee), banana (owl professor, Geiger counter), cleopatra (queen, astronaut, timeline), cloud (cloud, elephant), wombat (wombat, gut cutaway), lightning (bolt, Sun, cat), shark (shark, tree, dinosaur) |
| `voice.py` | Kokoro narrator `af_heart`; character voices are pitched up by resampling |
| `audio.py` | Karplus-Strong ukulele strums, bass, shaker, glockenspiel, and a sound-effects kit (thump, boing, pop, whoosh, slide, ding, beep, bubbles, buzz, clicks, creak, sparkle) |
| `render.py` | Badge, opening hook title, pop-in captions, follow card, bubble transitions, opening punch-in zoom |
| `make.py`, `pipeline.py`, `common.py` | Episode build and job entry |

**Other**
- `tools/get_token.py`: one-time local OAuth to get the YouTube refresh token.
- `docs/`: GitHub Pages site (home, privacy, terms).

---

## 4. Libraries and versions

- **Python 3.13** (CI uses `actions/setup-python@v5`), on `ubuntu-latest` runners.
- **Actions used:** `actions/checkout@v4`, `actions/cache@v4`, `actions/upload-artifact@v4`, `actions/download-artifact@v4`.
- **Local environment at time of writing:** Python 3.13, ffmpeg 6.1.1.
- **ffmpeg:** installed from apt in CI.

| Library | `requirements.txt` | Tested locally |
|---|---|---|
| numpy | `>=2.0` | 2.5.3 |
| scipy | `>=1.13` | 1.18.1 |
| pillow | `>=10.0` | 13.0 |
| global-land-mask | `==1.0.0` | — |
| piper-tts | `==1.9.0` | 1.9.0 |
| kokoro-onnx | `==0.6.1` | 0.6.1 (onnxruntime 1.29.0) |
| soundfile | `>=0.12` | 0.14.0 |
| google-api-python-client | `>=2.100` | 2.203.0 |
| google-auth | `>=2.20` | — |
| pycairo | not in requirements | 1.29.2 |

- **pycairo** is installed only in `post-fake.yml`, together with apt `libcairo2-dev`, `pkg-config` and `fontconfig`. Fonts are copied to `~/.local/share/fonts` there.
- **Models and APIs:**
  - Kokoro v1.0 ONNX (`kokoro-v1.0.onnx`, `voices-v1.0.bin`) from the GitHub release `thewh1teagle/kokoro-onnx` `model-files-v1.0`, Apache-2.0.
  - Piper voices from `rhasspy/piper-voices` on Hugging Face, public domain: captains John, Norman and Bryce; crew Cori and Kristin.
  - YouTube Data API v3 and Meta Graph API **v25.0**.
- **Fonts:** Inter / Inter Display (OFL) and Fredoka (OFL), in `fonts/`.

---

## 5. Decisions and why

- **GitHub Actions plus cron-job.org.** Actions is free and unlimited on a public repo. GitHub's own cron turned out unreliable: hours late or skipped. cron-job.org gives exact times, and GitHub's cron stays as a backup behind the guards.
- **Public repo.** Free GitHub Pages hosting for the privacy and terms pages that Google and Meta require, plus unlimited Actions minutes. Secrets stay encrypted.
  - Option if needed: make the repo private and move `docs/` to an `afsalabdup.github.io` repo, which keeps the same URL.
- **The owner must be the last editor of workflow files.** GitHub runs `schedule` events on behalf of whoever last modified the workflow file. Edits pushed by Claude showed up as user "claude", so schedules silently never ran.
  - **Rule:** Claude should not edit `.github/workflows/*.yml`. If one must change, Afsal re-saves it on GitHub with a tiny edit (the `# owner: afsalabdup` line).
- **Upload early, publish at 7:30 PM.** This absorbs runner delays and gives one consistent posting time.
- **Facebook and Instagram are shared only after the YouTube video is public.** That keeps the three platforms in sync. Instagram's API can't schedule, which is why this is an evening job.
- **Public-domain voices only.** The original Piper voices (Ryan, CC BY-NC; Jenny, unclear licence) are a problem on a monetised channel. Kokoro is Apache-2.0.
- **Synthesized music and sound** (choir, ukulele, cabin noise). No copyright claims, and every episode varies.
- **Variety against YouTube's "inauthentic / mass-produced content" rule.** Each flight gets a rotating hook, a destination fact, voice pairing, chime and engine sound. Space varies the planet, chords and panels. Each cartoon is its own story.
- **Strong first second.** No fade from black; the hook text is on frame 1; voice starts within 0.15–0.5 s; an opening sound hit. Flights open with a spoken crew line: "Welcome aboard! X to Y, in just N seconds. Buckle up!". Cartoons open with a punch-in zoom. Frame 1 also becomes the cover.
- **Native-looking Meta captions (from 14 Dec).** `social.clean_caption` drops `#shorts`, `#ScienceTech2020`, airport-code tags and the "| XXX → YYY Flight Route" title padding, and keeps at most 5 hashtags. YouTube captions are unchanged.
- **No dark top or bottom bands in flight videos.** Meta flagged the old solid bands as a "bordered layout", which limits reach. The video now uses soft shades and outlined HUD text.
- **Safe zones for Shorts, Reels and Facebook Reels.**
  - Bottom ~380 px: keep text above y=1540.
  - Right ~140 px between y 900 and 1540: keep text left of x=940.
  - Top ~150 px.
- **Estimated flight times block uploads.** This keeps the channel accurate. #18 was changed to DEL→JED because the DEL–MED nonstop ended.
- **No extra daily series.** 7 a week is enough. Grow the best series based on "Viewed vs. swiped away".
- **Channel name stays ScienceTech2020.** A specific niche is better for recommendations. The broad "Daily Videos" name stays on Facebook and Instagram.
- **Cartoons drawn in code (2D vector, Cairo), not with AI video.** Free, fully automatic and consistent. The alternative, AI-generated 3D clips, was discussed but not adopted.

---

## 6. Known issues and gotchas

- **Meta security checks cancel the Page token.** When Facebook asks for a login confirmation, the token stops working (OAuthException 190).
  - **Fix:** Graph API Explorer → app *Daily Videos Poster* → **Get User Access Token** with the 6 permissions → tick Daily Videos and daily_video5 → ⓘ → **Extend Access Token** → `me/accounts?fields=id,name,access_token,instagram_business_account` → update `META_PAGE_TOKEN`.
  - If the pop-up loops, use the token already in the box, or choose "Edit settings".
- **Instagram uploads randomly fail** with `ProcessingFailedError`. The job now retries, but occasionally a manual re-run of the share job is still needed.
- **The share job posts one video per run.** If two videos go out the same day (as happened 10 Dec), the extra ones need extra runs: GitHub backups or a manual run.
- **Meta app published (Live) on 14 Dec 2026.** In Development mode, API posts were visible only to app admins, which explains the near-zero Facebook views from 8–13 Dec (Instagram had a few views, so its low numbers are more likely the new-account slow start). Posts from 8–13 Dec became visible after the switch but won't get the first-day recommendation push; that week's Stories have expired.
  - **To check:** a non-admin account (friend's phone) should see the Reels from 14 Dec on. Compare Reel views (not Story views; Stories only reach followers) after 3–4 days.
  - **Still to fill if empty:** the data deletion URL box (it showed empty after publishing).
- **YouTube scope is upload-only.** The app can't edit videos after upload, such as their publish time or thumbnail. That would need the `youtube` scope and re-consent.
- **YouTube auto-picks Short thumbnails.** Custom thumbnails aren't supported for Shorts through the API; frame 1 now carries the hook.
- **Old posts:**
  - Flight videos #1–9, #13 and #36 use the old non-commercial Ryan voice. Turn off ads on them after monetisation.
  - Saturn, Venus and some old flight videos have black-first-frame covers. Fix by hand in the Instagram app (Edit → Edit cover).
  - The honey cartoon (posted 13 Dec) has a weak opening: the title doesn't name honey and the jar starts closed.
- **Posted out of order once** (8–10 Dec): Venus on 9 Dec, Octopus and Kozhikode→Riyadh on 10 Dec. This was caused by late GitHub runs and cron-job.org "Test run" clicks. Both are now prevented by `in_window`.
- **Globe renderer:**
  - City pills can overlap the progress bar near the bottom.
  - There's a white sparkle artifact at the North Pole ice.
- **Space panels and end card:** they sit close to the right-hand button zone; within tolerance.
- **Installing Kokoro:** the `kokoro` pip package fails (spacy build). Use `kokoro-onnx` and the release model files.
- **Glyphs:** Fredoka lacks some symbols (☢ ✓ ₂ ≈). Use words or "~".
- **Running "Test run" on cron-job.org:** only the **Share to FB/Insta** timer is always safe to test.
- **Renewals:**
  - GitHub PAT (cron-job.org): expires **8 Dec 2027**. Renew the token and update the 4 cron-job.org headers.
  - Meta Page token: no fixed expiry, but it's cancelled by password changes or security checks.

---

## 7. Queue status (13 Dec 2026)

- **Flights:**
  - 36 routes in total; 14 posted (#1–13 and #36).
  - Next: #14 DEL→DXB (Mon 14 Dec), #15 HYD→JED, #16 BLR→DXB, #17 LKO→DXB, #18 DEL→JED (Wed 23 Dec).
  - **#19–35 have `flight_min: null` (estimated times), so from Fri 25 Dec flights are rendered but not uploaded** until their times are verified.
- **Space:**
  - Posted: #1 Saturn, #2 Venus, #3 Jupiter.
  - Queued: #4 Mars (12 Dec), #5 Neptune, #6 Uranus, #7 Mercury, #8 Moon, #9 Sun (Thu 24 Dec).
  - **Empty from Sat 26 Dec.**
- **Cartoons:**
  - Posted: #1 Octopus (10 Dec), #2 Honey (13 Dec), #3 Banana (20 Dec).
  - Queued: #4 Cleopatra (27 Dec), #5 Cloud (3 Jan), #6 Wombat (10 Jan), #7 Lightning (17 Jan), #8 Shark (24 Jan).
  - **Empty from Sun 31 Jan.**

---

## 8. Pending work

1. **Verify real flight times for routes #19–35** and fill `flight_min`. Afsal said he would ask when ready.
2. **Next Space Facts batch, from 26 Dec.** Ideas: a Milky Way galaxy renderer (a warped disc that "flaps"; the galaxy moves about 600 km/s), Andromeda collision, Sgr A* black hole, a 230-million-year galactic orbit, Titan, Europa.
   - Every fact must be checked; use "about" for numbers that vary.
3. **Next cartoon batch, from 31 Jan.**
   - Each episode needs its own module and characters.
   - The hook must name the subject, and the key object must be visible on frame 1.
4. **Analytics review after 1–2 weeks:** "Viewed vs. swiped away", average view duration and subscribers per series. Then double down on the best series.
5. **Loop-friendly endings**, so the last frame flows back into the first.
5a. **Flight cover / frame-1 fix and interactive formats (proposed 13 Dec, awaiting Afsal's go-ahead).**
   - Cover problem (seen on a still of #14): frame 1 is zoomed in on the origin, so the map is empty texture with no visible route or destination; HUD shows "0 km / 0 ft / 0h 00m"; the hook ("DUBAI-BOUND / BUCKLE UP") is a statement, not a question.
   - Fix: frame 1 = zoomed-out view of the whole route, final stats, and a question hook.
   - Rotating "guess" formats to drive comments, with the answer revealed in the video: how many countries the flight crosses (countries light up one by one), guess the flight time (clock hidden until landing), where is this flight going (destination hidden until the last ~3 s), which country takes longest to fly over.
   - Country formats need a public-domain country-boundary dataset in the renderer. The bot can't post or pin an answer comment: the YouTube scope is upload-only.
   - Model: a flight video Afsal posted about a year earlier, titled along the lines of "Can you guess how many countries this flight goes through".
5b. **Space end card says "Follow ScienceTech2020"**, which looks odd on the Daily Videos Facebook/Instagram accounts. Option: a neutral "Follow for more" (needs a re-render).
5c. **Grow Facebook/Instagram by hand:** share the best Reels (Saturn, Octopus, Kochi flights) to personal Facebook, WhatsApp status and aviation / Kerala travel groups.
6. Optional:
   - Set a Facebook Reel cover (only if the covers look black).
7. **Channel housekeeping (Afsal):**
   - Create one playlist per series.
   - Channel description, for example: "Science, space and technology in 60 seconds… new Short every day at 7:30 PM IST".
8. **Ideas parked:**
   - Food ASMR (Malabar cuisine), hydraulic press, cartoon "road chaos" (better on a second channel or Page).
   - The AI-3D cartoon workflow: Claude writes the scripts and clip prompts; Afsal makes the clips in a video generator; the automation adds voice and music.

---

## 9. How to work on it in a new chat

- Clone the repo; it's public.
- **Preview locally:**
  - `python -m shorts.make_video 14 --out out` (`--stills 1 8 15` for frames only)
  - `python -m space.make 4`
  - `python -m fake.make 3` (needs pycairo and Fredoka installed)
- **Pushing commits:** add the session's attribution lines.
- **Workflow files:** don't edit them; if one must change, ask Afsal to re-save it.
- **Manual GitHub runs:**
  - `post-short.yml` with input `route` and `upload`.
  - `post-space.yml` / `post-fake.yml` with input `episode` and `upload`.
  - `share-meta.yml` with `check_only=true` to test the Meta keys without posting.
- **Render-only test:** set `upload=false`, then reset the item's `status` to `todo` in its JSON and remove `rendered_on`.
