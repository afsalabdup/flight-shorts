"""Upload a finished Short to YouTube with the Data API.

Needs three environment variables (stored as GitHub repository secrets):
  YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN

    python -m shorts.upload out/10_kochi_to_kuwait.mp4 [--publish-at 2026-12-09T14:00:00Z]
"""
import argparse
import json
import os
import time
from pathlib import Path

# The refresh token decides what the bot may do. Don't pass scopes when refreshing: asking for just
# youtube.upload would narrow a token that also allows playlists, and asking for more than it has fails.
SCOPES = None


def credentials():
    from google.oauth2.credentials import Credentials
    missing = [k for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN") if not os.environ.get(k)]
    if missing:
        raise SystemExit("Missing secrets: " + ", ".join(missing) + ". Add them under Settings → Secrets and variables → Actions.")
    return Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], token_uri="https://oauth2.googleapis.com/token",
                       client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"])


def upload(mp4, meta, publish_at=None):
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    yt = build("youtube", "v3", credentials=credentials(), cache_discovery=False)
    status = {"selfDeclaredMadeForKids": False,
              "containsSyntheticMedia": os.environ.get("SYNTHETIC_MEDIA", "false").lower() == "true"}
    if publish_at:
        status.update(privacyStatus="private", publishAt=publish_at)
    else:
        status.update(privacyStatus=os.environ.get("PRIVACY", "public"))
    body = {"snippet": {"title": meta["title"], "description": meta["description"], "tags": meta["tags"],
                        "categoryId": meta.get("category", "19"), "defaultLanguage": "en", "defaultAudioLanguage": "en"},
            "status": status}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(mp4), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True))
    resp = None
    for attempt in range(1, 30):
        try:
            _, resp = req.next_chunk()
            if resp is not None: break
        except Exception as e:  # transient network/5xx errors: back off and resume
            if attempt >= 6: raise
            print(f"  upload retry {attempt}: {e}", flush=True); time.sleep(5 * attempt)
    vid = resp["id"]
    print(f"Uploaded: https://youtube.com/shorts/{vid}", flush=True)
    return vid


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mp4")
    ap.add_argument("--publish-at")
    a = ap.parse_args()
    mp4 = Path(a.mp4)
    upload(mp4, json.loads(mp4.with_suffix(".json").read_text(encoding="utf-8")), a.publish_at)
