"""Shared paths and helpers for the Space Facts series."""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = Path(os.environ.get("SHORTS_CACHE", ROOT / ".cache")) / "space"
FONTS = ROOT / "fonts"
EPISODES = ROOT / "space_episodes.json"
CACHE.mkdir(parents=True, exist_ok=True)

W, H, FPS = 1080, 1920, 30
SS = 2  # overlay supersampling


def load_episodes():
    return json.loads(EPISODES.read_text(encoding="utf-8"))


def save_episodes(eps):
    EPISODES.write_text(json.dumps(eps, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def episode(n):
    return next(e for e in load_episodes() if e["n"] == n)


def scene_order(script):
    out = []
    for g in script["segments"]:
        if g["scene"] not in out: out.append(g["scene"])
    return out


def scene_win(script, name):
    ss = [g for g in script["segments"] if g["scene"] == name]
    return ss[0]["start"], ss[-1]["start"] + ss[-1]["dur"], ss


def panel_events(ep, script):
    """Times (s) when panel elements appear: used for sound pings."""
    ev = []
    for p in ep.get("panels", []):
        _, _, ss = scene_win(script, p["scene"])
        ev.append(ss[min(p.get("from", 0), len(ss) - 1)]["start"])
        for side in ("left", "right"):
            s = p.get(side) or {}
            if "at" in s: ev.append(ss[min(s["at"], len(ss) - 1)]["start"])
    return sorted(set(ev))
