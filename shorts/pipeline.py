"""What the scheduled GitHub job runs: make the next route's Short, optionally upload it,
and record progress in routes.json.

Environment:
  ROUTE             route number to make (blank = next 'todo' route in the list;
                    "weekly" = make the long-form compilation, see shorts/compilation.py)
  AUTO_UPLOAD       'true' to upload to YouTube; anything else only renders
  PUBLISH_TIME_IST  time the upload goes public, e.g. 19:30 (blank = public immediately)
"""
import datetime as dt
import os
import sys

from .common import ROOT, load_routes, save_routes
from .make_video import make

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def summary(text):
    print(text)
    p = os.environ.get("GITHUB_STEP_SUMMARY")
    if p:
        with open(p, "a", encoding="utf-8") as f: f.write(text + "\n")


def in_window(days, label):
    """GitHub sometimes starts scheduled runs hours late. A late run that lands on the wrong day or
    after the publish time does nothing. Manual runs (workflow_dispatch) always go ahead."""
    # Only a run that names a specific route/episode skips this check. Timer-started runs
    # (cron-job.org uses workflow_dispatch) and "Test run" clicks are checked like scheduled ones.
    if (os.environ.get("ROUTE") or os.environ.get("EPISODE") or "").strip():
        return True
    now = dt.datetime.now(IST)
    names = "Mon Tue Wed Thu Fri Sat Sun".split()
    ok_day = now.weekday() in days
    ok_time = dt.time(10, 30) <= now.time() <= dt.time(19, 0)
    if ok_day and ok_time:
        return True
    summary(f"This {label} run started ({names[now.weekday()]} {now:%H:%M} IST), outside its slot "
            f"({'/'.join(names[d] for d in days)} 10:30-19:00 IST), so it did nothing.")
    return False


def publish_at():
    hhmm = (os.environ.get("PUBLISH_TIME_IST") or "").strip()
    if not hhmm: return None
    h, m = map(int, hhmm.split(":"))
    now = dt.datetime.now(IST)
    when = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if when - now < dt.timedelta(minutes=20): return None  # too late today: go public now
    return when.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    if (os.environ.get("ROUTE") or "").strip().lower() in ("weekly", "compilation"):
        from .compilation import main as weekly   # Sunday long-form compilation (route = weekly)
        return weekly()
    if not in_window({0, 2, 4}, "flight"): return 0
    routes = load_routes()
    want = (os.environ.get("ROUTE") or "").strip()
    today = dt.datetime.now(IST).date().isoformat()
    # the schedule fires several times a day as a backup; only the first run does anything
    if not want and any(today in (r.get("posted_on"), r.get("rendered_on")) for r in routes):
        summary("A route was already done today, so this run did nothing."); return 0
    if want:
        n = int(want.lstrip("#"))
    else:
        todo = [r for r in routes if r["status"] == "todo"]
        if not todo:
            summary("All routes are done. Add new ones to routes.json."); return 0
        n = todo[0]["n"]
    res = make(n, ROOT / "out")
    mp4, meta = res
    today = dt.datetime.now(IST).date().isoformat()
    do_upload = (os.environ.get("AUTO_UPLOAD") or "").strip().lower() == "true"
    lines = [f"## #{n}: {meta['title']}", "", f"**File:** `{mp4.name}` (download it from this run's Artifacts)", "",
             "**Description**", "", "```", meta["description"], "```"]
    if meta["estimated_time"]:
        lines += ["", f"> ⚠️ Flight time ({meta['flight_min']} min) is estimated from distance. "
                      "Check it and set `flight_min` for this route in routes.json if it's off."]
    r = next(x for x in routes if x["n"] == n)
    allow_est = (os.environ.get("ALLOW_ESTIMATED_TIMES") or "").strip().lower() == "true"
    if do_upload and meta["estimated_time"] and not allow_est:
        do_upload = False
        lines += ["", "Not uploaded automatically because the flight time is an estimate. "
                      "Check it, then upload this file yourself or fix `flight_min` and re-run this route."]
    if do_upload:
        from .upload import upload
        when = publish_at()
        vid = upload(mp4, meta, when)
        r.update(status="posted", posted_on=today, video_id=vid)
        r.update(gh_run=os.environ.get("GITHUB_RUN_ID", ""), share_title=meta["title"], share_text=meta["description"])
        if when: r["publish_at"] = when
        lines += ["", f"**Uploaded:** https://youtube.com/shorts/{vid}" + (f" · goes public {when}" if when else "")]
        from .playlists import sync
        sync(routes, "flights", lines)
    else:
        r.update(status="rendered", rendered_on=today)
        lines += ["", "Auto-upload is off, so this video was only rendered. Upload it in YouTube Studio."]
    save_routes(routes)
    summary("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
