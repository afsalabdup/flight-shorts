"""One-time helper to get a YouTube refresh token on your own computer.

Alternative to the OAuth Playground method in README.md.

    pip install google-auth-oauthlib
    python tools/get_token.py path/to/client_secret.json

A browser window opens; sign in with the Google account that owns your YouTube channel
and allow access. The script prints the three values to add as GitHub secrets.
"""
import json
import sys

from google_auth_oauthlib.flow import InstalledAppFlow

# youtube.upload: upload videos.  youtube: manage playlists (and later pin comments).
# Google may show "Google hasn't verified this app": you're the only user, so choose
# Advanced → Go to (app name) → Continue.
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube"]

if len(sys.argv) != 2:
    raise SystemExit("Usage: python tools/get_token.py client_secret.json")
flow = InstalledAppFlow.from_client_secrets_file(sys.argv[1], SCOPES)
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
info = json.load(open(sys.argv[1]))
client = info.get("installed") or info.get("web")
print("\nAdd these as repository secrets (Settings → Secrets and variables → Actions):\n")
print("YT_CLIENT_ID     =", client["client_id"])
print("YT_CLIENT_SECRET =", client["client_secret"])
print("YT_REFRESH_TOKEN =", creds.refresh_token)
