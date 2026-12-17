"""Title, description, hashtags and tags for each Short. Wording rotates by route number so
consecutive uploads don't read the same."""
from .common import words_time

QUESTIONS = [
    "Have you flown this route? 👇",
    "Which route should I animate next? Comment below 👇",
    "Tag someone who flies {o} to {d} 👇",
    "Window seat or aisle on this one? 👇",
    "Who's flying to {d} soon? 👇",
]
GENERIC_TAGS = ["FlightRoute", "FlightPath", "Aviation", "AvGeek", "Travel", "Shorts"]


def _ht(s):
    return "#" + "".join(ch for ch in s.title().replace("'", "") if ch.isalnum())


def build(route, orig, dest, km, minutes, dur_s, estimated, quiz=False):
    o, d = orig["name"], dest["name"]
    oc, dc = route["origin"], route["dest"]
    n = route["n"]
    titles = [
        f"{o} ✈️ {d} in {int(dur_s)} Seconds | {oc} → {dc} Flight Route",
        f"Flying {o} to {d} ✈️ {oc} → {dc} Flight Path",
        f"{o} to {d} Flight ✈️ {km:,} km in {int(dur_s)} Seconds | {oc} → {dc}",
    ]
    title = titles[n % len(titles)]
    if len(title) > 100: title = titles[0][:100]
    q = QUESTIONS[n % len(QUESTIONS)].format(o=o, d=d)
    time_txt = words_time(minutes)
    lines = [
        f"{o} → {d}, animated on a real map ✈️🌍",
        f"{km:,} km non-stop in about {time_txt}.",
    ]
    if dest.get("fact"):
        lines.append(f"Did you know? {dest['fact']}")
    lines.append(q)
    hashtags = []
    for h in [_ht(o), _ht(d), "#" + "".join(ch for ch in (o + "To" + d) if ch.isalnum()), "#" + oc, "#" + dc] + \
             ["#" + t for t in orig["tags"] + dest["tags"] + GENERIC_TAGS]:
        if h.lower() not in [x.lower() for x in hashtags]: hashtags.append(h)
    hashtags = hashtags[:15]
    if quiz:   # keep the answer out of the title and the first lines of the description
        title = f"Guess Where This Flight Lands ✈️ From {o} | {km:,} km Mystery Flight"
        if len(title) > 100: title = f"Guess Where This Flight Lands ✈️ From {o}"
        lines = [f"✈️ A mystery flight from {o}: {km:,} km in about {time_txt}.",
                 "Where does it land? Comment your guess before the end! 👇", "", "",
                 f"Answer: {d} ({route['dest']}).", f"{o} → {d}, animated on a real map 🌍"] + \
                ([f"Did you know? {dest['fact']}"] if dest.get("fact") else [])
        hashtags = ["#GuessTheDestination", "#FlightQuiz"] + hashtags[:13]
    description = "\n".join(lines) + "\n\n" + " ".join(hashtags)
    tags = [o, d, f"{o} to {d}", oc, dc, f"{oc} {dc}", f"{o} {d} flight", "flight route", "flight path",
            "flight animation", "aviation", "avgeek", orig["country"], dest["country"]]
    out, total = [], 0
    for t in dict.fromkeys(tags):
        if total + len(t) + 2 > 450: break
        out.append(t); total += len(t) + 2
    if quiz: out = ["guess the destination", "flight quiz"] + out[:-2]
    return dict(title=title, description=description, tags=out, estimated_time=estimated)
