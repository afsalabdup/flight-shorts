"""Shared helpers: paths, data files, geometry, time formatting."""
import json
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = Path(os.environ.get("SHORTS_CACHE", ROOT / ".cache"))
FONTS = ROOT / "fonts"
CACHE.mkdir(parents=True, exist_ok=True)

W, H, FPS = 1080, 1920, 30
SS = 2  # overlay supersampling


def load_airports():
    return json.loads((ROOT / "airports.json").read_text(encoding="utf-8"))


def load_routes():
    return json.loads((ROOT / "routes.json").read_text(encoding="utf-8"))


def save_routes(routes):
    (ROOT / "routes.json").write_text(json.dumps(routes, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def gc_km(a, b):
    p1, l1, p2, l2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin((l2 - l1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def estimate_minutes(km):
    """Rough block time when no schedule has been checked: taxi/climb allowance + cruise."""
    speed = 780 if km < 6000 else 840
    return int(round((30 + km / speed * 60) / 5) * 5)


def fmt_hm(m):
    m = int(round(m))
    return f"{m // 60}h {m % 60:02d}m"


def words_time(m):
    """'about 4h 10m' style for captions: '4 hours 10 minutes'."""
    h, mm = divmod(int(round(m)), 60)
    parts = []
    if h: parts.append(f"{h} hour" + ("s" if h != 1 else ""))
    if mm: parts.append(f"{mm} minutes")
    return " ".join(parts) or "under an hour"


_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def num_words(n):
    if n < 20: return _ONES[n]
    t, o = divmod(n, 10)
    return _TENS[t] + ("" if o == 0 else " " + _ONES[o])


def spoken_time(m):
    """Flight time as the captain would say it."""
    h, mm = divmod(int(round(m)), 60)
    hs = "" if h == 0 else ("one hour" if h == 1 else f"{num_words(h)} hours")
    ms = "" if mm == 0 else f"{num_words(mm)} minutes"
    if hs and ms: return f"{hs} and {ms}"
    return hs or ms


def spoken_feet(ft):
    return f"{num_words(ft // 1000)} thousand"


def cruise_ft(km):
    if km < 900: return 31000
    if km < 5000: return 37000
    return 39000
