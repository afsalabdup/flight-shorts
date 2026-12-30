"""Put uploaded videos into their series playlist on YouTube.

Needs YT_REFRESH_TOKEN made with the broader "youtube" permission (tools/get_token.py asks for it).
With an upload-only token, YouTube answers "insufficient permissions": the step is skipped with a
note in the run summary and nothing else is affected. Playlists are found by exact title and made
(public) the first time. Each run also catches up up to MAX_PER_RUN older videos of that series
that aren't in the playlist yet, so the back catalogue fills in by itself.

Quota: listing playlists costs 1 unit, adding a video 50 (an upload costs 1,600; the daily quota is 10,000).
"""
import os

# Afsal made the first three by hand (30 Dec 2026): they're matched by the KEYS below (title start,
# ignoring emoji, case and spacing), so renaming them later is fine as long as the start stays the same.
KEYS = {"flights": "flight routes", "space": "space facts", "fake": "sounds fake", "compilations": "flight route compilations"}
PLAYLISTS = {
    "flights": ("Flight Routes ✈️ Animated",
                "Animated flight routes on a real map, with cabin announcements and fun facts about each destination. "
                "New routes every Monday, Wednesday and Friday."),
    "space": ("Space Facts 🪐",
              "Short narrated space facts: guess the planet, the moon or the star before the reveal. "
              "New episodes every Tuesday, Thursday and Saturday."),
    "fake": ("Sounds Fake 🐙",
             "Cartoon facts that sound made up but are 100% true. New episode every Sunday."),
    "compilations": ("Flight Route Compilations ✈️ (Long Videos)",
                     "Several animated flight routes in one longer video, with chapters for every route."),
}
MAX_PER_RUN = 25


def _client():
    if not all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")):
        return None
    from googleapiclient.discovery import build
    from .upload import credentials
    return build("youtube", "v3", credentials=credentials(), cache_discovery=False)


def _norm(t):
    return " ".join("".join(ch for ch in t.lower() if ch.isalnum() or ch == " ").split())


def _playlist_id(yt, series):
    title, desc = PLAYLISTS[series]
    key = KEYS[series]
    others = [k for k in KEYS.values() if k != key and k.startswith(key)]   # "flight routes" vs "flight route compilations"
    req = yt.playlists().list(part="snippet", mine=True, maxResults=50)
    while req is not None:
        resp = req.execute()
        for p in resp.get("items", []):
            t = _norm(p["snippet"]["title"])
            if t.startswith(key) and not any(t.startswith(o) for o in others):
                return p["id"]
        req = yt.playlists().list_next(req, resp)
    p = yt.playlists().insert(part="snippet,status", body={
        "snippet": {"title": title, "description": desc, "defaultLanguage": "en"},
        "status": {"privacyStatus": "public"}}).execute()
    print(f"Created playlist: {title}", flush=True)
    return p["id"]


def _explain(e):
    text = str(e)
    if "insufficientPermissions" in text or "insufficient authentication scopes" in text.lower() or " 403" in text:
        return ("skipped: the YouTube key only has upload permission. Make a new YT_REFRESH_TOKEN with "
                "tools/get_token.py (it now asks for the playlist permission too).")
    return f"skipped after an error: {text[:300]}"


def add(video_ids, series):
    """Add these video IDs to the series playlist. Returns (added_ids, note). Never raises."""
    if not video_ids:
        return [], ""
    try:
        yt = _client()
        if yt is None:
            return [], "skipped: no YouTube secrets in this environment."
        pid = _playlist_id(yt, series)
        have = set()                       # skip videos already in the playlist (added by hand or earlier)
        req = yt.playlistItems().list(part="contentDetails", playlistId=pid, maxResults=50)
        while req is not None:
            resp = req.execute()
            have |= {i["contentDetails"]["videoId"] for i in resp.get("items", [])}
            req = yt.playlistItems().list_next(req, resp)
        done = [v for v in video_ids if v in have]
        for vid in video_ids:
            if vid in have: continue
            yt.playlistItems().insert(part="snippet", body={"snippet": {
                "playlistId": pid, "resourceId": {"kind": "youtube#video", "videoId": vid}}}).execute()
            done.append(vid)
        new = len(done) - len([v for v in video_ids if v in have])
        return done, f"added {new} new video(s) to the {PLAYLISTS[series][0]} playlist ({len(done) - new} were already there)."
    except Exception as e:  # never let playlists break posting
        return (done if "done" in locals() else []), _explain(e)


def sync(items, series, lines=None):
    """Add every posted item of a series that isn't in its playlist yet (oldest first, MAX_PER_RUN at most)
    and mark it with "playlisted": true, so the caller's save keeps track. Writes one line to `lines`."""
    todo = [e for e in items if e.get("video_id") and e.get("status") == "posted" and not e.get("playlisted")]
    todo.sort(key=lambda e: (e.get("posted_on") or "", str(e.get("n"))))
    todo = todo[:MAX_PER_RUN]
    if not todo:
        return
    done, note = add([e["video_id"] for e in todo], series)
    for e in todo:
        if e["video_id"] in done:
            e["playlisted"] = True
    msg = f"**Playlist:** {note}"
    print(msg, flush=True)
    if lines is not None:
        lines += ["", msg]
