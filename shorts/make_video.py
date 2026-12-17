"""Make one finished Short (video + cabin audio + captions) for a route number.

    python -m shorts.make_video 10
    python -m shorts.make_video 10 --stills 2 12 23     # preview frames only
"""
import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import audio, basemap, captions
from .common import ROOT, cruise_ft, estimate_minutes, gc_km, load_airports, load_routes


def route_config(n):
    routes = {r["n"]: r for r in load_routes()}
    if n not in routes: raise SystemExit(f"Route #{n} is not in routes.json")
    r = routes[n]
    ap = load_airports()
    o, d = ap[r["origin"]], ap[r["dest"]]
    km = round(gc_km((o["lat"], o["lon"]), (d["lat"], d["lon"])))
    estimated = not r.get("flight_min")
    minutes = r.get("flight_min") or estimate_minutes(km)
    flat = basemap.covers(o["lat"], o["lon"]) and basemap.covers(d["lat"], d["lon"]) and km < 4600
    cfg = dict(orig=dict(o, code=r["origin"]), dest=dict(d, code=r["dest"]), dist_km=km, flight_min=minutes,
               cruise_ft=cruise_ft(km), subtitle=r["subtitle"], n=n, fact=d.get("fact"),
               quiz=bool(r.get("quiz")) and flat)   # "guess the destination" (flat-map routes only)
    return r, cfg, ("flat" if flat else "globe"), estimated


def slug(r, cfg):
    def s(x): return "".join(ch if ch.isalnum() else "_" for ch in x.lower()).strip("_")
    return f"{r['n']:02d}_{s(cfg['orig']['name'])}_to_{s(cfg['dest']['name'])}"


def make(n, out_dir="out", stills=None):
    r, cfg, kind, estimated = route_config(n)
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    name = slug(r, cfg)
    print(f"Route #{n}: {cfg['orig']['name']} → {cfg['dest']['name']} · {cfg['dist_km']:,} km · "
          f"{cfg['flight_min']} min{' (estimated)' if estimated else ''} · {kind} view", flush=True)
    if kind == "flat":
        from . import render_flat as rend
        pole_t = None
    else:
        from . import render_globe as rend
        pole_t = rend.route_geometry(cfg["orig"], cfg["dest"])["t_pole"]
    if stills:
        rend.render(cfg, str(out_dir / name), stills=stills)
        return None
    meta = captions.build(r, cfg["orig"], cfg["dest"], cfg["dist_km"], cfg["flight_min"], rend.DUR, estimated, quiz=cfg["quiz"])
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        print("Rendering video…", flush=True)
        rend.render(cfg, str(td / "video.mp4"))
        print("Building cabin audio…", flush=True)
        wav = audio.build(cfg, kind, td / "audio", pole_t)
        mp4 = out_dir / f"{name}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(td / "video.mp4"), "-i", str(wav), "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
                        "-shortest", "-movflags", "+faststart", str(td / "final.mp4")], check=True)
        shutil.move(str(td / "final.mp4"), mp4)
    meta.update(route=n, file=mp4.name, kind=kind, dist_km=cfg["dist_km"], flight_min=cfg["flight_min"])
    (out_dir / f"{name}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    (out_dir / f"{name}.txt").write_text(f"TITLE\n{meta['title']}\n\nDESCRIPTION\n{meta['description']}\n", encoding="utf-8")
    print(f"Done: {mp4}", flush=True)
    return mp4, meta


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("route", type=int)
    ap.add_argument("--out", default=str(ROOT / "out"))
    ap.add_argument("--stills", type=float, nargs="*")
    a = ap.parse_args()
    make(a.route, a.out, a.stills)
