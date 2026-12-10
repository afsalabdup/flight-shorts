"""Post a vertical video as a Reel to a Facebook Page and to an Instagram professional account
through Meta's Graph API (direct "resumable" upload, so the file doesn't need a public URL).

Needs a long-lived Page access token with pages_show_list, pages_read_engagement,
pages_manage_posts, instagram_basic and instagram_content_publish.
The token is only ever sent in request headers/bodies and is never printed."""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "v25.0"
GRAPH = f"https://graph.facebook.com/{API}"


class MetaError(RuntimeError):
    pass


def _req(url, token, data=None, headers=None, body=None, method=None):
    h = {"Authorization": f"OAuth {token}"}
    h.update(headers or {})
    if data is not None:
        body = urllib.parse.urlencode(data).encode()
        h["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=body, headers=h, method=method or ("POST" if body is not None else "GET"))
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        raw = e.read().decode(errors="replace")
        try:
            j = json.loads(raw)
            err = j.get("error") or j.get("debug_info") or j
            msg = f"HTTP {e.code} {err.get('type', '')} {err.get('code', '')}: {err.get('message', '') or raw[:300]}"
        except Exception:
            msg = f"HTTP {e.code}: {raw[:300]}"
        raise MetaError(f"{url.split('?')[0].replace(token, '***')} -> {msg}") from None


def _upload(url, token, mp4):
    data = Path(mp4).read_bytes()
    r = _req(url, token, body=data, headers={"offset": "0", "file_size": str(len(data)),
                                              "Content-Type": "application/octet-stream"})
    if not r.get("success", True):
        raise MetaError(f"upload failed: {r}")


def facebook_reel(page_id, token, mp4, description):
    start = _req(f"{GRAPH}/{page_id}/video_reels", token, data={"upload_phase": "start"})
    vid = start["video_id"]
    _upload(f"https://rupload.facebook.com/video-upload/{API}/{vid}", token, mp4)
    _req(f"{GRAPH}/{page_id}/video_reels", token,
         data={"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED", "description": description})
    # wait for processing so failures show up in the run log
    for _ in range(60):
        st = _req(f"{GRAPH}/{vid}?fields=status", token).get("status", {})
        if st.get("video_status") in ("ready", "published") or st.get("publishing_phase", {}).get("status") == "complete":
            break
        err = st.get("processing_phase", {}).get("error")
        if err: raise MetaError(f"Facebook processing failed: {err.get('message')}")
        time.sleep(10)
    return vid


def _instagram_reel(ig_user_id, token, mp4, caption):
    c = _req(f"{GRAPH}/{ig_user_id}/media", token,
             data={"media_type": "REELS", "upload_type": "resumable", "caption": caption,
                   # cover frame: 1.5 s in, where the title/hook is on screen (frame 0 is a fade from black)
                   "thumb_offset": str(int(float(os.environ.get("IG_COVER_SECONDS", "1.5")) * 1000))})
    cid = c["id"]
    _upload(f"https://rupload.facebook.com/ig-api-upload/{API}/{cid}", token, mp4)
    for _ in range(90):   # Instagram has to process the video before it can be published
        st = _req(f"{GRAPH}/{cid}?fields=status_code,status", token)
        code = st.get("status_code")
        if code == "FINISHED": break
        if code in ("ERROR", "EXPIRED"): raise MetaError(f"Instagram processing failed: {st.get('status')}")
        time.sleep(10)
    else:
        raise MetaError("Instagram took too long to process the video")
    return _req(f"{GRAPH}/{ig_user_id}/media_publish", token, data={"creation_id": cid})["id"]


def facebook_story(page_id, token, mp4):
    start = _req(f"{GRAPH}/{page_id}/video_stories", token, data={"upload_phase": "start"})
    vid = start["video_id"]
    _upload(start.get("upload_url") or f"https://rupload.facebook.com/video-upload/{API}/{vid}", token, mp4)
    r = _req(f"{GRAPH}/{page_id}/video_stories", token, data={"upload_phase": "finish", "video_id": vid})
    return r.get("post_id") or vid


def _instagram_story(ig_user_id, token, mp4):
    """Instagram only allows Stories through the API for Business accounts (not Creator)."""
    c = _req(f"{GRAPH}/{ig_user_id}/media", token, data={"media_type": "STORIES", "upload_type": "resumable"})
    cid = c["id"]
    _upload(f"https://rupload.facebook.com/ig-api-upload/{API}/{cid}", token, mp4)
    for _ in range(90):
        st = _req(f"{GRAPH}/{cid}?fields=status_code,status", token)
        code = st.get("status_code")
        if code == "FINISHED": break
        if code in ("ERROR", "EXPIRED"): raise MetaError(f"Instagram story processing failed: {st.get('status')}")
        time.sleep(10)
    else:
        raise MetaError("Instagram took too long to process the story")
    return _req(f"{GRAPH}/{ig_user_id}/media_publish", token, data={"creation_id": cid})["id"]


def _retry(fn, *a, tries=3):
    """Instagram's upload server sometimes answers 'ProcessingFailedError' at random; a fresh try usually works."""
    for k in range(tries):
        try:
            return fn(*a)
        except MetaError as e:
            if k == tries - 1 or "ProcessingFailed" not in str(e) and "processing failed" not in str(e).lower():
                raise
            print(f"  Instagram hiccup ({e}); retrying in 30 s", flush=True)
            time.sleep(30)


def instagram_reel(ig_user_id, token, mp4, caption): return _retry(_instagram_reel, ig_user_id, token, mp4, caption)
def instagram_story(ig_user_id, token, mp4): return _retry(_instagram_story, ig_user_id, token, mp4)
