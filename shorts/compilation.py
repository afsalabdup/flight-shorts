"""Weekly long-form compilation of flight routes, for watch hours (Shorts watch time doesn't count for YPP).

Started by the "Post flight Short" workflow with route = weekly (a Sunday cron-job.org timer):
  1. picks up to TARGET posted routes that haven't been in a compilation yet: this week's first, then the
     oldest ones, and waits (does nothing) until at least MIN_CLIPS are available;
  2. re-renders each route (same code as the Short) and puts the vertical video in the middle of a
     16:9 frame on a blurred copy of itself, with the route's details on the left and the series on the right;
  3. adds an intro card, a short "next route" card before each route and an end card (5 s+ for end screens);
  4. uploads it as a normal (long-form) video with chapters, goes public at PUBLISH_TIME (IST),
     adds it to the compilations playlist and marks the routes in routes.json.

Local preview without uploading:   python -m shorts.compilation --dry-run [--routes 16 17 18 19 20]
"""
import argparse
import datetime as dt
import json
import os
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .common import ROOT, fmt_hm, load_routes, save_routes

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
W, H = 1920, 1080
TARGET, MIN_CLIPS = 6, 5
PUBLISH_TIME = "18:00"          # Sundays: before the 19:30 cartoon Short
NEXT_CARD, INTRO, OUTRO = 2.0, 4.0, 7.0
FONTS = ROOT / "fonts"
GOLD, WHITE, SOFT = (255, 196, 61), (255, 255, 255), (200, 212, 235)
NAVY_TOP, NAVY_BOT = (9, 18, 44), (28, 48, 92)


# ---------- choosing routes
def pick(routes, today, only=None):
    if only:
        chosen = [r for r in routes if r["n"] in only]
        return sorted(chosen, key=lambda r: only.index(r["n"]))
    posted = [r for r in routes if r.get("status") == "posted" and r.get("video_id") and not r.get("compilation_video")]
    def age(r): return (today - dt.date.fromisoformat(r["posted_on"])).days
    week = [r for r in posted if r.get("posted_on") and age(r) <= 7]
    older = sorted([r for r in posted if r not in week], key=lambda r: r.get("posted_on") or "")
    chosen = (week + older[:max(0, TARGET - len(week))])[:TARGET]
    return sorted(chosen, key=lambda r: r.get("posted_on") or "")


# ---------- images
def font(name, size): return ImageFont.truetype(str(FONTS / name), size)


def fit(draw, text, name, size, max_w):
    while size > 20:
        f = font(name, size)
        if draw.textlength(text, font=f) <= max_w: return f
        size -= 2
    return font(name, size)


def shadow_text(img, xy, text, f, fill, anchor="la", blur=6):
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((xy[0] + 3, xy[1] + 4), text, font=f, fill=(0, 0, 0, 200), anchor=anchor)
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
    ImageDraw.Draw(img).text(xy, text, font=f, fill=fill, anchor=anchor)


def gradient():
    img = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * k) for a, b in zip(NAVY_TOP, NAVY_BOT)) + (255,))
    # faint dotted "route" arcs for texture
    for i in range(7):
        x0, x1 = 120 + i * 260, 420 + i * 260
        for t in range(0, 101, 4):
            u = t / 100; x = x0 + (x1 - x0) * u; y = 1075 - 150 * 4 * u * (1 - u) - i * 6
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 255, 255, 22))
    return img


def card_intro(path, items, n):
    img = gradient(); d = ImageDraw.Draw(img)
    shadow_text(img, (W // 2, 170), "FLIGHT ROUTES", font("InterDisplay-Black.otf", 120), WHITE, "mm")
    shadow_text(img, (W // 2, 285), f"{n} ROUTES IN ONE VIDEO", font("Inter-Bold.otf", 56), GOLD, "mm")
    shadow_text(img, (W // 2, 360), "animated on a real map, with cabin announcements", font("Inter-SemiBold.otf", 38), SOFT, "mm")
    cols = 2 if len(items) > 3 else 1
    per = (len(items) + cols - 1) // cols
    for i, it in enumerate(items):
        c, rI = divmod(i, per)
        x = W // 2 + (0 if cols == 1 else (-430 if c == 0 else 430))
        y = 500 + rI * 105
        f = fit(d, f"{it['from']} → {it['to']}", "Inter-Bold.otf", 50, 760)
        shadow_text(img, (x, y), f"{it['from']} → {it['to']}", f, WHITE, "mm")
    img.convert("RGB").save(path)


def card_next(path, it, i, n):
    img = gradient(); d = ImageDraw.Draw(img)
    shadow_text(img, (W // 2, 360), f"ROUTE {i} OF {n}", font("Inter-Bold.otf", 54), GOLD, "mm")
    f = fit(d, f"{it['from']} → {it['to']}", "InterDisplay-Black.otf", 120, 1700)
    shadow_text(img, (W // 2, 520), f"{it['from']} → {it['to']}", f, WHITE, "mm")
    shadow_text(img, (W // 2, 660), f"{it['km']:,} km  ·  {it['time']}", font("Inter-SemiBold.otf", 52), SOFT, "mm")
    img.convert("RGB").save(path)


def card_outro(path):
    img = gradient()
    shadow_text(img, (W // 2, 330), "Which route should we animate next?", font("InterDisplay-Black.otf", 84), WHITE, "mm")
    shadow_text(img, (W // 2, 440), "Tell us in the comments", font("Inter-Bold.otf", 54), GOLD, "mm")
    shadow_text(img, (W // 2, 600), "New flight routes every Mon · Wed · Fri", font("Inter-SemiBold.otf", 46), SOFT, "mm")
    shadow_text(img, (W // 2, 680), "Subscribe to ScienceTech2020", font("Inter-SemiBold.otf", 46), SOFT, "mm")
    img.convert("RGB").save(path)


def side_panel(path, it, i, n):
    """Transparent 16:9 overlay: route details left of the centred vertical video, series info right."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    left_c, right_c, col_w = 328, W - 328, 560
    shadow_text(img, (left_c, 300), f"ROUTE {i} OF {n}", font("Inter-Bold.otf", 40), GOLD, "mm")
    shadow_text(img, (left_c, 410), it["from"].upper(), fit(d, it["from"].upper(), "InterDisplay-Black.otf", 92, col_w), WHITE, "mm")
    shadow_text(img, (left_c, 495), "↓", font("Inter-Bold.otf", 64), GOLD, "mm")
    shadow_text(img, (left_c, 585), it["to"].upper(), fit(d, it["to"].upper(), "InterDisplay-Black.otf", 92, col_w), WHITE, "mm")
    shadow_text(img, (left_c, 710), f"{it['km']:,} km", font("Inter-Bold.otf", 52), SOFT, "mm")
    shadow_text(img, (left_c, 780), it["time"], font("Inter-Bold.otf", 52), SOFT, "mm")
    shadow_text(img, (right_c, 420), "ScienceTech2020", font("Inter-Bold.otf", 46), WHITE, "mm")
    shadow_text(img, (right_c, 500), "Flight routes on a real map", font("Inter-SemiBold.otf", 34), SOFT, "mm")
    shadow_text(img, (right_c, 620), "New routes", font("Inter-SemiBold.otf", 34), GOLD, "mm")
    shadow_text(img, (right_c, 670), "Mon · Wed · Fri", font("Inter-Bold.otf", 44), GOLD, "mm")
    img.save(path)


# ---------- video
def run(cmd): subprocess.run(cmd, check=True)


def probe(path, entry):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", entry,
                          "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True, check=True).stdout.split()
    return out[0]


def duration(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1",
                                 str(path)], capture_output=True, text=True, check=True).stdout.strip())


def enc(fps):
    return ["-r", fps, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-g", "60",
            "-video_track_timescale", "90000", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]


def still_segment(png, secs, out, fps):
    # quiet cabin-hum bed so the cards aren't dead silent
    run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", fps, "-i", str(png),
         "-f", "lavfi", "-i", f"anoisesrc=color=brown:amplitude=0.05:sample_rate=48000,lowpass=f=400,volume=0.5,aformat=channel_layouts=stereo",
         "-t", f"{secs}", "-vf", f"fade=t=in:st=0:d=0.3,fade=t=out:st={secs - 0.3}:d=0.3,format=yuv420p",
         "-af", f"afade=t=in:d=0.3,afade=t=out:st={secs - 0.3}:d=0.3", *enc(fps), "-shortest", str(out)])


def clip_segment(clip, panel, out, fps):
    fc = ("[0:v]split=2[a][b];"
          "[a]scale=480:270:force_original_aspect_ratio=increase,crop=480:270,boxblur=10:2,"
          f"scale={W}:{H},eq=brightness=-0.20:saturation=0.85[bg];"
          f"[b]scale=-2:{H}[fg];[bg][fg]overlay=(W-w)/2:0[v0];"
          f"[v0][1:v]overlay=0:0:shortest=1,format=yuv420p[v]")
    run(["ffmpeg", "-v", "error", "-y", "-i", str(clip), "-loop", "1", "-framerate", fps, "-i", str(panel),
         "-filter_complex", fc, "-map", "[v]", "-map", "0:a", "-t", f"{duration(clip):.3f}", *enc(fps), str(out)])


def stamp(s):
    s = int(s); return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def build(routes_chosen, out_dir, render):
    """render(n, dir) -> (mp4, meta). Returns (mp4, meta_for_upload)."""
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    from .make_video import route_config
    with tempfile.TemporaryDirectory() as td:
        td = Path(td); items = []
        for r in routes_chosen:
            _, cfg, _, _ = route_config(r["n"])
            mp4, meta = render(r["n"], td / "clips")
            items.append(dict(n=r["n"], clip=mp4, km=cfg["dist_km"], time=fmt_hm(cfg["flight_min"]),
                              **{"from": cfg["orig"]["name"], "to": cfg["dest"]["name"]}))
        fps = probe(items[0]["clip"], "stream=r_frame_rate")
        n = len(items); segs = []; chapters = []; t = 0.0
        card_intro(td / "intro.png", items, n); still_segment(td / "intro.png", INTRO, td / "s00.mp4", fps)
        segs.append(td / "s00.mp4"); t += duration(td / "s00.mp4")
        for i, it in enumerate(items, 1):
            label = f"{it['from']} → {it['to']} · {it['km']:,} km · {it['time']}"
            if i > 1:
                card_next(td / f"next{i}.png", it, i, n); still_segment(td / f"next{i}.png", NEXT_CARD, td / f"s{i:02d}a.mp4", fps)
                chapters.append((t, label)); segs.append(td / f"s{i:02d}a.mp4"); t += duration(segs[-1])
            else:
                chapters.append((0.0, label))       # first chapter starts at 0:00 and includes the intro
            side_panel(td / f"panel{i}.png", it, i, n); clip_segment(it["clip"], td / f"panel{i}.png", td / f"s{i:02d}b.mp4", fps)
            segs.append(td / f"s{i:02d}b.mp4"); t += duration(segs[-1])
        card_outro(td / "outro.png"); still_segment(td / "outro.png", OUTRO, td / "s99.mp4", fps); segs.append(td / "s99.mp4")
        (td / "list.txt").write_text("".join(f"file '{p}'\n" for p in segs))
        today = dt.datetime.now(IST).date().isoformat()
        mp4 = out_dir / f"compilation_{today}.mp4"
        run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(td / "list.txt"), "-c", "copy",
             "-movflags", "+faststart", str(mp4)])
    pairs = [f"{it['from']} to {it['to']}" for it in items]
    title = f"{n} Flight Routes Animated on a Real Map ✈️ {pairs[0]}, {pairs[1]} & More"
    if len(title) > 100: title = f"{n} Flight Routes Animated on a Real Map ✈️ {pairs[0]} & More"
    if len(title) > 100: title = f"{n} Flight Routes Animated on a Real Map ✈️"
    desc = "\n".join(
        [f"{n} flight routes from ScienceTech2020 in one video, animated on a real map with cabin announcements "
         "and a fun fact about every destination.", "", "Chapters"]
        + [f"{stamp(s)} {lab}" for s, lab in chapters]
        + ["", "New flight Shorts every Monday, Wednesday and Friday. Which route should we animate next? "
               "Tell us in the comments 👇", "", "#aviation #flightroutes #avgeek #travel #flights"])
    tags = ["flight routes", "flight path", "aviation", "avgeek", "flight animation", "travel", "flights compilation"] + \
           [p.lower() for p in pairs][:8]
    meta = dict(title=title, description=desc, tags=tags, category="19", routes=[it["n"] for it in items],
                duration_s=round(duration(mp4), 1))
    (out_dir / f"{mp4.stem}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    (out_dir / f"{mp4.stem}.txt").write_text(f"TITLE\n{title}\n\nDESCRIPTION\n{desc}\n", encoding="utf-8")
    return mp4, meta


def publish_at(today_hhmm=PUBLISH_TIME):
    h, m = map(int, today_hhmm.split(":"))
    now = dt.datetime.now(IST)
    when = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if when - now < dt.timedelta(minutes=20): return None
    return when.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main(only=None, dry_run=False):
    from .pipeline import summary
    from .make_video import make
    routes = load_routes()
    today = dt.datetime.now(IST).date()
    last = max((r.get("compilation_on") or "" for r in routes), default="")
    if not only and last and (today - dt.date.fromisoformat(last)).days < 6:
        summary(f"A compilation was already made on {last}, so this run did nothing."); return 0
    chosen = pick(routes, today, only)
    if len(chosen) < (1 if only else MIN_CLIPS):
        summary(f"Only {len(chosen)} new route(s) since the last compilation; waiting until there are {MIN_CLIPS}."); return 0
    print("Compilation routes:", [r["n"] for r in chosen], flush=True)
    mp4, meta = build(chosen, ROOT / "out", lambda n, d: make(n, d))
    lines = [f"## Weekly compilation: {meta['title']}", "", f"**Length:** {stamp(meta['duration_s'])} · routes "
             + ", ".join(f"#{n}" for n in meta["routes"]), "", f"**File:** `{mp4.name}` (in this run's Artifacts)",
             "", "**Description**", "", "```", meta["description"], "```"]
    do_upload = not dry_run and (os.environ.get("AUTO_UPLOAD") or "").strip().lower() == "true"
    if do_upload:
        from .upload import upload
        from .playlists import add
        when = publish_at()
        vid = upload(mp4, meta, when)
        for r in routes:
            if r["n"] in meta["routes"]:
                r.update(compilation_video=vid, compilation_on=today.isoformat())
        save_routes(routes)
        _, note = add([vid], "compilations")
        lines += ["", f"**Uploaded:** https://youtu.be/{vid}" + (f" · goes public {when}" if when else ""),
                  "", f"**Playlist:** {note}"]
    else:
        lines += ["", "Not uploaded (auto-upload is off or this was a dry run)."]
    summary("\n".join(lines))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--routes", type=int, nargs="*")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    raise SystemExit(main(a.routes, a.dry_run))
