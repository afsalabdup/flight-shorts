"""Evening job: share today's YouTube upload (flight or Space Facts) to the Facebook Page and
Instagram account at the same time it goes public on YouTube.

    python -m shorts.social find     -> prints the GitHub run id whose artifact holds today's video
    python -m shorts.social post DIR -> posts the .mp4 in DIR and records it in the JSON lists

Environment: META_PAGE_ID, META_IG_USER_ID, META_PAGE_TOKEN (GitHub secrets)."""
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def summary(text):
    print(text)
    p = os.environ.get("GITHUB_STEP_SUMMARY")
    if p:
        with open(p, "a", encoding="utf-8") as f: f.write(text + "\n")

LISTS = [ROOT / "routes.json", ROOT / "space_episodes.json", ROOT / "fake_episodes.json"]


def _load(p): return json.loads(p.read_text(encoding="utf-8"))
def _save(p, data): p.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def todays_item():
    """Today's video first; otherwise catch up on yesterday's if sharing it failed."""
    now = dt.datetime.now(IST).date()
    for day in (now.isoformat(), (now - dt.timedelta(days=1)).isoformat()):
        hit = _pending(day)
        if hit[0]: return hit
    return None, None, None


def _pending(today):
    for p in LISTS:
        if not p.exists(): continue
        data = _load(p)
        for item in data:
            if item.get("posted_on") != today or not item.get("gh_run"): continue
            pub = item.get("publish_at")
            if pub and dt.datetime.now(dt.timezone.utc) < dt.datetime.strptime(pub, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc):
                continue   # not public on YouTube yet
            stories = (os.environ.get("META_STORIES") or "true").strip().lower() != "false"
            missing_story = stories and not (item.get("fb_story_id") and item.get("ig_story_id")) and item.get("story_tries", 0) < 3
            if not item.get("shared_on") or missing_story:
                return p, data, item
    return None, None, None


META_MAX_TAGS = 5          # Instagram recommends 3-5 specific hashtags
META_DROP_TAGS = {"#shorts", "#sciencetech2020"}   # YouTube-only: the Meta accounts are "Daily Videos"


def _meta_tags(tags):
    """Keep the most specific tags: drop YouTube-only ones and 3-letter airport codes (#COK)."""
    keep = []
    for t in tags:
        if t.lower() in META_DROP_TAGS or re.fullmatch(r"#[A-Z]{3}", t): continue
        if t.lower() not in [k.lower() for k in keep]: keep.append(t)
    return keep[:META_MAX_TAGS]


def clean_caption(title, description):
    """Native-looking caption for Facebook and Instagram: no #shorts, no YouTube channel tag,
    no '| COK → DMM Flight Route' title padding, and at most 5 specific hashtags."""
    t = re.sub(r"(?<!\w)#\w+", "", title).strip()
    t = t.split(" | ")[0].strip()
    d = description.strip()
    tags = re.findall(r"(?<!\w)#\w+", d)
    d = re.sub(r"(?<!\w)#\w+", "", d)
    d = "\n".join(line.rstrip() for line in d.splitlines()).strip()
    d = re.sub(r"\n{3,}", "\n\n", d)
    if t and t.lower() not in d.lower():
        d = f"{t}\n\n{d}"
    keep = _meta_tags(tags)
    if keep:
        d = f"{d}\n\n{' '.join(keep)}"
    return d.strip()


def check():
    """Confirm the Meta secrets work without posting anything."""
    from .meta import GRAPH, _req
    page, ig, token = (os.environ.get(k, "").strip() for k in ("META_PAGE_ID", "META_IG_USER_ID", "META_PAGE_TOKEN"))
    missing = [k for k, v in (("META_PAGE_ID", page), ("META_IG_USER_ID", ig), ("META_PAGE_TOKEN", token)) if not v]
    if missing:
        summary("Missing secrets: " + ", ".join(missing)); return 1
    lines = ["## Facebook / Instagram check"]
    ok = True
    try:
        me = _req(f"{GRAPH}/me?fields=id,name", token)
        same = me.get("id") == page
        lines.append(f"- Token belongs to Page **{me.get('name')}** ({'matches META_PAGE_ID ✅' if same else 'does NOT match META_PAGE_ID ❌'})")
        ok &= same
    except Exception as e:
        lines.append(f"- Page token: failed ❌ {e}"); ok = False
    try:
        u = _req(f"{GRAPH}/{ig}?fields=username", token)
        lines.append(f"- Instagram account: **@{u.get('username')}** ✅")
    except Exception as e:
        lines.append(f"- Instagram: failed ❌ {e}"); ok = False
    try:
        perms = _req(f"{GRAPH}/{page}?fields=name,tasks", token)
        lines.append(f"- Page roles for this token: {', '.join(perms.get('tasks', [])) or 'unknown'}")
    except Exception:
        pass
    summary("\n".join(lines))
    return 0 if ok else 1


def main():
    cmd = sys.argv[1]
    if cmd == "check":
        return check()
    p, data, item = todays_item()
    if cmd == "find":
        print(item["gh_run"] if item else "")
        return 0
    if not item:
        summary("Nothing to share right now (no video went up on YouTube today, or it's already shared)."); return 0
    page, ig, token = (os.environ.get(k, "").strip() for k in ("META_PAGE_ID", "META_IG_USER_ID", "META_PAGE_TOKEN"))
    if not (page and token):
        summary("Facebook/Instagram secrets aren't set yet, so nothing was shared."); return 0
    from .meta import facebook_reel, instagram_reel
    # A one-off special (item has "mp4") is stored in the repo; its gh_run only points at an older run so the
    # workflow's download step has an artifact to fetch (the workflow file itself must not be edited).
    mp4 = (ROOT / item["mp4"]) if item.get("mp4") else next(Path(sys.argv[2]).rglob("*.mp4"))
    cap = clean_caption(item.get("share_title", ""), item.get("share_text", ""))
    lines = [f"## Shared: {item.get('share_title', mp4.name)}"]
    errors = []
    if not item.get("fb_video_id"):
        try:
            item["fb_video_id"] = facebook_reel(page, token, mp4, cap); lines.append("- Facebook Page: posted ✅")
        except Exception as e:
            errors.append(f"Facebook: {e}"); lines.append(f"- Facebook Page: failed ❌ {e}")
    if ig and not item.get("ig_media_id"):
        try:
            item["ig_media_id"] = instagram_reel(ig, token, mp4, cap); lines.append("- Instagram: posted ✅")
        except Exception as e:
            errors.append(f"Instagram: {e}"); lines.append(f"- Instagram: failed ❌ {e}")
    # Stories too (unless META_STORIES is set to false). A failed story never blocks the Reels.
    if (os.environ.get("META_STORIES") or "true").strip().lower() != "false":
        from .meta import facebook_story, instagram_story
        if not item.get("fb_story_id"):
            try:
                item["fb_story_id"] = facebook_story(page, token, mp4); lines.append("- Facebook story: posted ✅")
            except Exception as e:
                lines.append(f"- Facebook story: failed ❌ {e}")
        item["story_tries"] = item.get("story_tries", 0) + 1
        if ig and not item.get("ig_story_id"):
            try:
                item["ig_story_id"] = instagram_story(ig, token, mp4); lines.append("- Instagram story: posted ✅")
            except Exception as e:
                lines.append(f"- Instagram story: failed ❌ {e} (Instagram only allows API stories for Business accounts)")
    if item.get("fb_video_id") and (item.get("ig_media_id") or not ig):
        item["shared_on"] = dt.datetime.now(IST).date().isoformat()
    _save(p, data)
    summary("\n".join(lines))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
