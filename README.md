# Flight Shorts

Makes vertical flight-route Shorts (map animation, cabin announcements, engine sound) and posts them to YouTube on a schedule with GitHub Actions. No computer of yours needs to be on.

Each run:

1. Picks the next route marked `todo` in `routes.json` (or the route number you give it).
2. Renders the video. Routes between India and the Gulf use the flat regional map (24 s); everything else uses the 3D globe (30 s), including a North Pole moment when the route crosses it.
3. Makes the soundtrack: captain and crew announcements (Piper neural voices), chimes, engines, touchdown.
4. Writes the title, description, hashtags and tags.
5. Uploads to YouTube, scheduled to go public at 7:30 PM IST, if auto-upload is on. Otherwise the video waits in the run's **Artifacts** for you to download.
6. Marks the route done in `routes.json`.

The flight schedule is Monday, Wednesday and Friday (Space Facts runs Tuesday, Thursday and Saturday; see below). GitHub can start scheduled runs late or skip them when busy, so each workflow is scheduled three times a day, two hours apart. The first run that starts does the work and the others stop at once, and the video always goes public at 7:30 PM IST. To change the days or times, edit the `cron` lines in the workflow files.

---

## One-time setup

### 1. Google Cloud project (about 15 minutes)

1. Go to [console.cloud.google.com](https://console.cloud.google.com), sign in with the Google account that owns your YouTube channel, and create a project (for example "Flight Shorts").
2. **APIs & Services → Library**: search for **YouTube Data API v3** and click **Enable**.
3. **Google Auth Platform → Branding / Audience** (called "OAuth consent screen" in older menus):
   - User type: **External**. App name: Flight Shorts. Add your email as the support and developer contact.
   - **Data access → Add scopes**: add `https://www.googleapis.com/auth/youtube.upload`.
   - **Audience → Publish app**, so the status reads **In production**. This step matters: while the app is in *Testing*, Google's login tokens expire after 7 days and uploads would stop.
4. **Clients → Create client**:
   - Type: **Web application**.
   - Authorized redirect URI: `https://developers.google.com/oauthplayground`
   - Save, and copy the **Client ID** and **Client secret**.

### 2. Get a refresh token (about 5 minutes, no software needed)

Do this *after* the app shows **In production**.

1. Open [developers.google.com/oauthplayground](https://developers.google.com/oauthplayground).
2. Click the ⚙️ gear (top right), tick **Use your own OAuth credentials**, and paste your Client ID and Client secret.
3. In **Step 1**, type `https://www.googleapis.com/auth/youtube.upload` into the box and click **Authorize APIs**.
4. Sign in with your channel's Google account. Google warns that the app isn't verified; that's expected for your own private app. Click **Advanced → Go to Flight Shorts (unsafe)**, then **Allow**. If your channel is a Brand Account, pick the channel when asked.
5. In **Step 2**, click **Exchange authorization code for tokens** and copy the **Refresh token**.

(If you prefer, `tools/get_token.py` does the same on your laptop with a *Desktop app* client.)

### 3. Add the secrets to this repo

**Settings → Secrets and variables → Actions → New repository secret**, three times:

| Secret | Value |
|---|---|
| `YT_CLIENT_ID` | the Client ID |
| `YT_CLIENT_SECRET` | the Client secret |
| `YT_REFRESH_TOKEN` | the refresh token |

Then, on the **Variables** tab of the same page:

| Variable | Value | Meaning |
|---|---|---|
| `AUTO_UPLOAD` | `false` for now | `true` uploads to YouTube; `false` only renders |
| `PUBLISH_TIME_IST` | `19:30` | when uploads go public (blank = immediately) |

### 4. Ask YouTube to audit the project

Videos uploaded through a new, unaudited API project are locked to **private**. Submit the free [YouTube API Services Audit and Quota Extension Form](https://support.google.com/youtube/contact/yt_api_form). Describe it plainly: an internal tool that uploads your own original animated videos to your own channel, about three uploads a week, with no other users. Approval can take a few weeks.

**Until approval:** keep `AUTO_UPLOAD` set to `false`. The job still renders each video on schedule, and you download it from the run and upload it in YouTube Studio.
**After approval:** set `AUTO_UPLOAD` to `true`. From then on it posts by itself.

You can test the upload before approval: run the workflow by hand with *upload* set to `true`. The video arrives on your channel as private, which confirms the login works.

---

## Everyday use

- **Run now:** **Actions → Post flight Short → Run workflow**. Leave *route* blank for the next one, or type a number such as `14`.
- **Get the video:** open the finished run. The title and description are on the summary page, and the video is under **Artifacts** (a zip).
- **Pause:** **Actions → Post flight Short → ⋯ → Disable workflow**.
- **See what's done:** `routes.json` records `status` (`todo` / `rendered` / `posted`), dates and YouTube video IDs.

## Sounds Fake, But It's Real (Sunday)

The **Post Sounds Fake Short** workflow (`.github/workflows/post-fake.yml`) posts a 35–40 second 2D cartoon every Sunday, going public at 7:30 PM IST. Each episode explains one surprising, verified fact with original cartoon characters, a narrator plus character voices (Kokoro), a ukulele-style soundtrack and comic sound effects, all made in code (Cairo).

- Episodes are listed in `fake_episodes.json` (title, description, tags, status) and drawn by a module in `fake/episodes/` (the script lines, the scenes and the sound-effect cues).
- Shared pieces: `fake/toon.py` (drawing kit, underwater set, octopus and fish characters), `fake/voice.py`, `fake/audio.py`, `fake/render.py`.
- Preview one locally: `python -m fake.make 2` (needs `pip install pycairo` and the Fredoka font from `fonts/` installed).

## Facebook Page and Instagram

The **Share to Facebook and Instagram** workflow (`.github/workflows/share-meta.yml`) runs at about 7:33 PM IST every day, with backups at 8:03 PM and 8:43 PM. It takes the video that went up on YouTube that day (flight or Space Facts) and posts it as a Reel to the Facebook Page and the Instagram account, using the same title and description with `#shorts` removed, and also adds it as a Story on both (set the repository variable `META_STORIES` to `false` to turn Stories off). Instagram only allows Stories through the API for Business accounts. Each video is shared once only.

It needs three repository secrets:

| Secret | What it is |
|---|---|
| `META_PAGE_ID` | the Facebook Page's ID |
| `META_IG_USER_ID` | the Instagram professional account's ID (linked to that Page) |
| `META_PAGE_TOKEN` | a long-lived Page access token with pages_show_list, pages_read_engagement, pages_manage_posts, instagram_basic and instagram_content_publish |

Until those are set, the workflow just reports that there's nothing to do.

## Automatic comment replies (Instagram, Facebook, YouTube)

`shorts/replies.py` answers new comments on our own recent posts with **fixed reply templates** (free, no AI service), run by the workflow **Reply to comments** (`.github/workflows/*reply-comments.yml`, every 20 minutes, 7:30 AM to 1:10 AM IST). Simple word rules sort each comment:

- **Reply:** quiz guesses (right or wrong, the reply names the answer: planet, destination, or Real / Fake), answers to "What would you do?" posts, short friendly or emoji comments. The wording rotates through about 12 templates per kind (`TEMPLATES` in the file; edit freely) and avoids the last 40 replies sent.
- **First comment:** once a quiz or "What would you do?" video is public, the bot posts the question (never the answer) as our own first comment on Instagram, Facebook and YouTube (`FIRST` in the file). None of the APIs can pin a comment, so pin it by hand if you want. Turn off with the variable `REPLY_FIRST_COMMENT` = `false`.
- **Left for Afsal** ("For Afsal to answer" in each run's summary): religious, political or negative words, questions, long comments, comments in Malayalam or other scripts that aren't a clear quiz guess, anything unclear.
- **Ignored:** spam, links, "check my profile", crypto, phone numbers.
- **Draft mode:** until the repository variable `REPLY_MODE` is `live`, nothing is posted and each run's summary only lists what it would post.
- **Limits per platform:** 15 replies a run, 80 a day (YouTube 40, since each YouTube reply uses 50 of the 10,000 daily API units shared with uploads), only comments from the last 48 hours on posts from the last 21 days, never twice on one comment. Facebook and YouTube use the posts recorded in the queue files; Instagram lists the account's recent posts.
- **Secrets, per platform** (a platform without its secrets is skipped): Instagram `META_IG_USER_ID` + `META_PAGE_TOKEN` (with `instagram_manage_comments`); Facebook `META_PAGE_ID` + `META_PAGE_TOKEN` (with `pages_manage_engagement` and `pages_read_user_content`); YouTube `YT_CLIENT_ID`, `YT_CLIENT_SECRET` and `YT_COMMENTS_REFRESH_TOKEN` (a separate refresh token with the `youtube.force-ssl` scope, so the upload token is never touched). `REPLY_PLATFORMS` (default `instagram,facebook,youtube`) can switch one off.
- **Memory between runs:** `.reply-state/state.json` in the Actions cache (comment ids and our own replies only).
- Test without posting: `python -m shorts.replies check`.

## What changes from video to video

So the series doesn't look mass-produced, each route gets (`shorts/variety.py`):

- a different opening hook line (six styles, rotating),
- a "Did you know?" card about the destination (the `fact` field in `airports.json`, also added to the description),
- a different captain and crew voice pairing and captain greeting,
- one of three chime styles, and a deeper engine sound on long-haul routes.

All on-screen text sits clear of the YouTube Shorts / Instagram Reels / Facebook Reels buttons and caption area. The voices are public-domain Piper models (John, Norman, Bryce, Cori, Kristin), so they're fine on a monetised channel.

## Adding or fixing routes

- Airports are in `airports.json` (display name, coordinates, country, hashtags, and a `fact` shown when it's the destination).
- Routes are in `routes.json`. Set `flight_min` to the real scheduled flight time in minutes. If it is `null`, the time is estimated from distance: the video is still made, but it is **not uploaded automatically** (the run summary says so) until you set `flight_min`. To allow estimates anyway, add the variable `ALLOW_ESTIMATED_TIMES` = `true`.
- To make a route again, set its `status` back to `todo`, or run the workflow with its number.

> **Scheduled runs need the repo owner as the last editor of each workflow file.** GitHub runs a `schedule` on behalf of whoever last changed that workflow file, and silently skips it if that account isn't a member of the repo. If a workflow file is changed by someone else (or a bot), open it on GitHub, make a tiny edit (for example the `# owner:` line at the top) and commit it from the owner account.

## Space Facts series (Tuesday, Thursday, Saturday)

A second workflow, **Post Space Facts Short** (`.github/workflows/post-space.yml`), posts a 30–40 second planet video on Tuesday, Thursday and Saturday, also going public at 7:30 PM IST. It uses the same YouTube secrets and the same `AUTO_UPLOAD` and `PUBLISH_TIME_IST` variables.

Each run:

1. Picks the next episode marked `todo` in `space_episodes.json` (or the number you give it).
2. Records the narration: a blend of two deep male Kokoro voices, short lines with pauses, no room echo.
3. Makes the soundtrack: an original synthesized choir on a slow chord progression, space ambience, whooshes and pings, with the music ducked under the voice.
4. Renders the planet (rings and shadows for Saturn and Uranus, cratered relief for rocky worlds, a glowing Sun), karaoke captions and fact panels. All text stays clear of the YouTube Shorts, Instagram Reels and Facebook Reels buttons.
5. Uploads it in the **Science & Technology** category and marks the episode done.

Episodes are in `space_episodes.json`. Each one has:

- `body`: any name in `BODIES` in `space/bodies.py`: the planets, moon, sun, five other moons and dwarf planets, `black_hole`, `neutron_star`.
- `hook`: the opening title lines. Add `"hook_big": true` to print the first line (the shocking number) as large as fits, from the very first frame.
- `zoom` (optional): `{"scene": ..., "dist": ...}` moves the camera in for one scene.
- `lines`: `[scene, spoken text, caption (null = same as spoken), pause after, speed]`. Write numbers out in words in the spoken text and as digits in the caption.
- `panels`: the fact graphics for each scene. `bars` compares values; `pair` shows two big numbers or words side by side; `orbits` draws the solar system to scale inside a black hole.
- `title`, `description`, `tags`.

To preview one on your computer: `python -m space.make 3` writes `out/space_03_<name>.mp4`.

The first run downloads the Kokoro voice model (about 340 MB) from GitHub. The runner cache keeps it after that.

## Running on your own computer

```bash
pip install -r requirements.txt          # plus ffmpeg on your PATH
python -m shorts.make_video 14            # writes out/14_delhi_to_dubai.mp4 (+ .json, .txt)
python -m shorts.make_video 14 --stills 2 12 23   # preview frames only
```

The first run builds the map, globe texture and voice files into `.cache/` (about a minute, roughly 4 GB of memory).

## Costs and limits

- **GitHub Actions:** private repos get 2,000 free minutes a month. A map video takes about 8 minutes and a globe video about 20, so three a week stays well inside that.
- **YouTube API:** the default quota covers 100 uploads a day.
- **Fonts:** Inter (SIL Open Font License), included in `fonts/`.
