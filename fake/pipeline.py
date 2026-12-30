"""What the scheduled Sounds Fake job runs: make the next episode, optionally upload it,
and record progress in fake_episodes.json.

Environment:
  EPISODE           episode number to make (blank = next 'todo' episode)
  AUTO_UPLOAD       'true' to upload to YouTube; anything else only renders
  PUBLISH_TIME_IST  time the upload goes public, e.g. 19:30 (blank = public immediately)
"""
import datetime as dt
import os
import sys

from shorts.pipeline import IST, in_window, publish_at, summary

from .common import ROOT, load_list as load_episodes, save_list as save_episodes
from .make import make


def main():
    if not in_window({6}, "Sounds Fake"): return 0
    eps = load_episodes()
    want = (os.environ.get("EPISODE") or "").strip()
    today = dt.datetime.now(IST).date().isoformat()
    # the schedule fires several times a day as a backup; only the first run does anything
    if not want and any(today in (e.get("posted_on"), e.get("rendered_on")) for e in eps):
        summary("An episode was already posted today, so this run did nothing."); return 0
    if want:
        n = int(want.lstrip("#"))
    else:
        todo = [e for e in eps if e["status"] == "todo"]
        if not todo:
            summary("All episodes are done. Add new ones to fake_episodes.json."); return 0
        n = todo[0]["n"]
    mp4, meta = make(n, ROOT / "out")
    do_upload = (os.environ.get("AUTO_UPLOAD") or "").strip().lower() == "true"
    lines = [f"## Sounds Fake #{n}: {meta['title']}", "", f"**File:** `{mp4.name}` (download it from this run's Artifacts)", "",
             "**Description**", "", "```", meta["description"], "```"]
    e = next(x for x in eps if x["n"] == n)
    if do_upload:
        from shorts.upload import upload
        when = publish_at()
        vid = upload(mp4, meta, when)
        e.update(status="posted", posted_on=today, video_id=vid)
        e.update(gh_run=os.environ.get("GITHUB_RUN_ID", ""), share_title=meta["title"], share_text=meta["description"])
        if when: e["publish_at"] = when
        lines += ["", f"**Uploaded:** https://youtube.com/shorts/{vid}" + (f" · goes public {when}" if when else "")]
        from shorts.playlists import sync
        sync(eps, "fake", lines)
    else:
        e.update(status="rendered", rendered_on=today)
        lines += ["", "Auto-upload is off, so this video was only rendered. Upload it in YouTube Studio."]
    save_episodes(eps)
    summary("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
