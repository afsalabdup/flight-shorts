"""Automatic replies to new comments on our own Instagram posts, from fixed reply templates (free: no AI service).

    python -m shorts.replies run     -> reply to new comments (or only draft them, see REPLY_MODE)
    python -m shorts.replies check   -> check the token can read comments; posts nothing

How it works, every run (the workflow runs it every 20 to 30 minutes):
1. Lists our recent Instagram posts (REPLY_MEDIA_DAYS, default 21 days) that have comments.
2. Picks the top-level comments that are new: not ours, not hidden, younger than REPLY_MAX_AGE_HOURS
   (default 48), not answered by us already, and not handled in an earlier run.
3. Sorts each comment with simple word rules (see classify()):
   - ignore: spam, links, "check my profile", crypto ...
   - owner (left for Afsal, listed in the run summary): religious, political or negative words, questions,
     long comments, comments in other scripts (Malayalam, Arabic ...) that aren't a clear quiz guess.
   - reply: a quiz guess (right or wrong, the reply names the answer), an answer to a "What would you do?"
     post, or a short friendly / emoji comment.
4. Picks a reply template for that kind, avoiding the last 40 replies sent, so the wording keeps changing.
5. In REPLY_MODE=live the replies are posted, a few seconds apart. In any other mode (the default, "draft")
   nothing is posted: the drafts are only written to the run summary so they can be checked first.

Safety limits: at most REPLY_MAX_PER_RUN replies a run (default 15) and REPLY_MAX_PER_DAY a day (default 80),
and a comment is never answered twice (the bot also looks at the thread for an earlier reply from our account).

State (which comments were handled, the last replies) lives in REPLY_STATE (default .reply-state/state.json),
kept between runs by the workflow's cache. It holds comment ids and our own replies only, never names or
comment text.

Environment: META_IG_USER_ID, META_PAGE_TOKEN (needs instagram_manage_comments).
Optional: REPLY_MODE, REPLY_MAX_PER_RUN, REPLY_MAX_PER_DAY, REPLY_MAX_AGE_HOURS, REPLY_MEDIA_DAYS, REPLY_STATE."""
import ast
import datetime as dt
import json
import os
import random
import re
import sys
import time
import urllib.parse
from pathlib import Path

from .meta import GRAPH, MetaError, _req

ROOT = Path(__file__).resolve().parent.parent
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
UTC = dt.timezone.utc


def _env_int(name, default):
    try: return int(os.environ.get(name) or default)
    except ValueError: return default


MODE = (os.environ.get("REPLY_MODE") or "draft").strip().lower()
LIVE = MODE == "live"
MAX_PER_RUN = _env_int("REPLY_MAX_PER_RUN", 15)
MAX_PER_DAY = _env_int("REPLY_MAX_PER_DAY", 80)
MAX_AGE_H = _env_int("REPLY_MAX_AGE_HOURS", 48)
MEDIA_DAYS = _env_int("REPLY_MEDIA_DAYS", 21)
STATE = Path(os.environ.get("REPLY_STATE") or ROOT / ".reply-state" / "state.json")

# Both repos carry the same file; whichever queue files exist are used.
LISTS = ["routes.json", "space_episodes.json", "fake_episodes.json", "episodes.json"]


def summary(text):
    print(text, flush=True)
    p = os.environ.get("GITHUB_STEP_SUMMARY")
    if p:
        with open(p, "a", encoding="utf-8") as f: f.write(text + "\n")


def _ts(s):
    """Graph API times look like 2026-12-17T14:05:09+0000."""
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%S%z")


def _short(s, n=80):
    s = " ".join((s or "").split())
    return s if len(s) <= n else s[:n - 1] + "…"


# ---------------------------------------------------------------- reply templates
# {a} is the quiz answer. Add or change lines freely; keep them short and friendly.

TEMPLATES = {
    "right": [
        "Spot on, it's {a}! 🎉", "Yes! {a} it is 👏", "Nailed it! {a} 🙌", "Correct, {a}! Sharp eyes 👀",
        "You got it, {a}! 🔥", "{a}, exactly right! 😎", "Bingo! It's {a} 🎯", "Right answer, {a}! 💯",
        "{a}! Well done 👏", "That's it, {a}! 🙌", "Perfect, it's {a} ✅", "Boom, {a}! Too easy for you 😄",
    ],
    "wrong": [
        "So close! It's actually {a} 😄", "Good guess! The answer is {a} 🙂", "Nice try! It's {a} 👀",
        "Not quite, it's {a}! Next one's yours 💪", "Ooh, close! It's {a} 😊", "Almost! The answer is {a} 🙌",
        "Good one, but it's {a} 😄", "Tricky one! It's {a} 🙂", "Nope, it's {a}! Try the next one 😉",
        "Great guess, but it's {a} 👀",
    ],
    "choice": [
        "Love that answer! 🙌", "Great choice! 😊", "Respect! 💯", "That's a solid pick 👏",
        "Thanks for sharing what you'd do! 🙂", "Interesting choice! 🤔", "Fair point! 😄", "Love it 🙌",
        "Good thinking! 👏", "Same here, honestly 😄", "That's the spirit! 💪", "Well said! 🙂",
    ],
    "thanks": [
        "Thank you! 😊", "Glad you liked it! 🙌", "Thanks a lot! 🙏", "Appreciate it! 😄", "Thank you so much! 💙",
        "So glad you enjoyed it! 🙂", "Thanks! More coming soon 🙌", "That means a lot! 😊", "Cheers! 🙌",
        "Thanks for watching! 😄", "Happy you liked it! 💙", "🙌😊", "🙏😊",
    ],
}

# ---------------------------------------------------------------- word rules

SPAM = re.compile(
    r"https?://|www\.|\.(com|in|net|link|ly)\b|@\w+.*@\w+|\b(dm|inbox)\b|check (out )?my|my (page|profile|channel)|"
    r"follow (me|back)|f4f|l4l|sub4sub|promot|collab|crypto|bitcoin|forex|invest(ment)? (plan|scheme)|earn \$?\d|"
    r"whatsapp|telegram|giveaway|onlyfans|\b\d{10}\b", re.I)
OWNER = re.compile(
    r"\b(allah|god|gods|haram|halal|islam\w*|muslim|quran|qur'?an|hadith|prophet|namaz|salah|dua|insha\w*|masha\w*|"
    r"subhan\w*|bible|jesus|christ\w*|hindu\w*|temple|mosque|masjid|church|religio\w*|bjp|congress|modi|rahul|cpm|"
    r"politic\w*|israel|palestin\w*|gaza|"
    r"wrong|incorrect|mistake|not true|misleading|bad|worst|boring|hate|stupid|nonsense|idiot|scam|cringe|"
    r"liar|useless|waste|unfollow|dislike|ai generated|copied|stolen|copyright|report)\b", re.I)
POSITIVE = re.compile(
    r"\b(nice|good|great|super|awesome|amazing|wow|cool|love|loved|beautiful|wonderful|interesting|informative|"
    r"thanks?|thank you|thx|best|brilliant|excellent|fantastic|mind ?blown|omg|woah|whoa|adipoli|kidu|polichu|"
    r"pwoli|mass|kollam|nalla|bahut|badhiya|mast|zabardast|keep it up|well done|perfect)\b", re.I)
REAL_WORDS = re.compile(r"\b(real|true|fact|sathyam|sheri|correct)\b", re.I)
FAKE_WORDS = re.compile(r"\b(fake|false|myth|lie|nunna|kallam)\b", re.I)
PLANETS = ["mercury", "venus", "earth", "mars", "jupiter", "saturn", "uranus", "neptune", "pluto", "moon", "sun"]
EMOJI_ONLY = re.compile(r"^[\W\d_]+$", re.U)
OTHER_SCRIPT = re.compile(r"[\u0900-\u0dff\u0600-\u06ff\u0400-\u04ff\u4e00-\u9fff]")


def _has(word, text):
    return re.search(rf"(?<![a-z]){re.escape(word.lower())}(?![a-z])", text.lower()) is not None


def classify(text, quiz):
    """Returns (kind, why). kind is a TEMPLATES key, 'owner' or 'ignore'."""
    t = " ".join((text or "").split())
    if not t: return "ignore", "empty"
    if SPAM.search(t): return "ignore", "spam or link"
    if quiz and quiz["type"] == "realfake":
        # "fake" and "not real" are answers here, not complaints
        if re.search(r"\bnot real\b", t, re.I): t2 = re.sub(r"\bnot real\b", "fake", t, flags=re.I)
        else: t2 = t
        real, fake = bool(REAL_WORDS.search(t2)), bool(FAKE_WORDS.search(t2))
        if (real != fake) and not OWNER.search(t2) and len(t2.split()) <= 10:
            said = "Real" if real else "Fake"
            return ("right", "right guess") if said == quiz["answer"] else ("wrong", "wrong guess")
    if OWNER.search(t): return "owner", "sensitive or negative words"
    if len(t) > 140: return "owner", "long comment"

    if quiz and quiz["type"] == "guess" and len(t.split()) <= 8 and not (t.count("?") and len(t.split()) > 4):
        right = any(_has(w, t) for w in quiz["right"])
        wrong = any(_has(w, t) for w in quiz["wrong"])
        if right and not wrong: return "right", "right guess"
        if wrong and not right: return "wrong", "wrong guess"

    if "?" in t and not EMOJI_ONLY.match(t): return "owner", "a question"
    if OTHER_SCRIPT.search(t): return "owner", "not in English letters"
    if quiz and quiz["type"] == "choice" and len(t.split()) <= 25: return "choice", "answered the choice"
    if EMOJI_ONLY.match(t): return "thanks", "emoji"
    if POSITIVE.search(t) and len(t.split()) <= 12: return "thanks", "friendly comment"
    return "owner", "not sure how to answer"


def pick(kind, quiz, recent):
    answer = (quiz or {}).get("answer", "")
    options = [x.format(a=answer) for x in TEMPLATES[kind]]
    fresh = [x for x in options if x not in recent[-40:]] or options
    return random.choice(fresh)


# ---------------------------------------------------------------- state

def load_state():
    try: st = json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError): st = {}
    st.setdefault("seen", {}); st.setdefault("recent", []); st.setdefault("days", {})
    return st


def save_state(st):
    cutoff = (dt.datetime.now(UTC) - dt.timedelta(days=45)).isoformat()
    st["seen"] = {k: v for k, v in st["seen"].items() if v.get("t", "") >= cutoff}
    st["recent"] = st["recent"][-40:]
    st["days"] = dict(sorted(st["days"].items())[-10:])
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- what each post asks

def _module_constant(module, name):
    """Read a dict constant such as QUIZ or CHOICE from an episode file without importing it."""
    for pkg in ("fake", "stick"):
        p = ROOT / pkg / "episodes" / f"{module}.py"
        if not p.exists(): continue
        for node in ast.parse(p.read_text(encoding="utf-8")).body:
            if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
                try:
                    if isinstance(node.value, ast.Call):   # dict(a=1, ...)
                        return {k.arg: ast.literal_eval(k.value) for k in node.value.keywords}
                    return ast.literal_eval(node.value)
                except ValueError:
                    return None
    return None


def queue_items():
    """Our own queue entries, keyed by their Instagram media id."""
    out = {}
    for name in LISTS:
        p = ROOT / name
        if not p.exists(): continue
        for item in json.loads(p.read_text(encoding="utf-8")):
            if item.get("ig_media_id"): out[str(item["ig_media_id"])] = item
    return out


def _airports():
    try: return json.loads((ROOT / "airports.json").read_text(encoding="utf-8"))
    except (OSError, ValueError): return {}


def _names(code, ap):
    a = ap.get(code, {})
    return {n for n in [code, a.get("name"), a.get("display"), *a.get("tags", [])] if n}


def post_quiz(item):
    """What the post asks, if anything: a guess (with right and wrong words), real-or-fake, or a choice."""
    if not item: return None
    q = item.get("quiz")
    if isinstance(q, dict) and q.get("answer"):                   # Space: guess the planet
        ans = q["answer"].strip().lower()
        return {"type": "guess", "answer": ans.title(), "right": [ans], "wrong": [p for p in PLANETS if p != ans]}
    if q is True and item.get("dest"):                              # flights: guess the destination
        ap = _airports()
        right = _names(item["dest"], ap)
        wrong = set().union(*(_names(c, ap) for c in ap if c != item["dest"])) - right
        if item.get("origin"): wrong -= _names(item["origin"], ap)
        name = ap.get(item["dest"], {}).get("name") or item["dest"]
        return {"type": "guess", "answer": name, "right": sorted(right), "wrong": sorted(wrong)}
    mod = item.get("module")
    if mod:
        qz = _module_constant(mod, "QUIZ")
        if qz and qz.get("answer"):                                # Sounds Fake: real or fake?
            return {"type": "realfake", "answer": qz["answer"].strip().title()}
        if _module_constant(mod, "CHOICE"):                         # Stickonomics: what would you do?
            return {"type": "choice"}
    return None


# ---------------------------------------------------------------- Instagram

def _get(path, token, **params):
    return _req(f"{GRAPH}/{path}?{urllib.parse.urlencode(params)}", token)


def own_username(ig, token):
    return _get(ig, token, fields="username").get("username", "")


def recent_media(ig, token):
    since = dt.datetime.now(UTC) - dt.timedelta(days=MEDIA_DAYS)
    r = _get(f"{ig}/media", token, fields="id,caption,timestamp,permalink,comments_count", limit=30)
    return [m for m in r.get("data", []) if m.get("comments_count") and _ts(m["timestamp"]) >= since]


def comments(media_id, token):
    r = _get(f"{media_id}/comments", token, fields="id,text,username,timestamp,hidden,replies{id,username}", limit=50)
    out = list(r.get("data", []))
    for _ in range(5):   # follow paging, up to 300 comments a post
        nxt = r.get("paging", {}).get("next")
        if not nxt: break
        r = _req(nxt, token); out += r.get("data", [])
    return out


def post_reply(comment_id, token, message):
    return _req(f"{GRAPH}/{comment_id}/replies", token, data={"message": message})["id"]


# ---------------------------------------------------------------- jobs

def check():
    ig, token = os.environ.get("META_IG_USER_ID"), os.environ.get("META_PAGE_TOKEN")
    if not (ig and token):
        summary("META_IG_USER_ID / META_PAGE_TOKEN are not set."); return 1
    try:
        name = own_username(ig, token)
        media = recent_media(ig, token)
        for m in media[:1]:
            comments(m["id"], token)   # needs instagram_manage_comments
        summary(f"✅ Instagram @{name}: can read comments ({len(media)} recent posts with comments).")
    except MetaError as e:
        summary(f"❌ Instagram comments: {e}\n\nThe token probably lacks instagram_manage_comments.")
        return 1
    summary(f"Mode: **{MODE}** ({'replies are posted' if LIVE else 'drafts only, nothing is posted'}).")
    return 0


def run():
    ig, token = os.environ.get("META_IG_USER_ID"), os.environ.get("META_PAGE_TOKEN")
    if not (ig and token):
        summary("Comment replies: META_IG_USER_ID / META_PAGE_TOKEN not set; nothing to do.")
        return 0

    st = load_state()
    now = dt.datetime.now(UTC)
    stamp = now.isoformat()
    today = now.astimezone(IST).date().isoformat()
    me = own_username(ig, token).lower()
    items = queue_items()
    too_old = now - dt.timedelta(hours=MAX_AGE_H)
    budget = min(MAX_PER_RUN, MAX_PER_DAY - st["days"].get(today, 0))
    recent = list(st["recent"])   # drafts only count within this run, so going live can reuse them

    lines, owner_lines, n_sent, n_ign, left = [], [], 0, 0, 0
    for m in recent_media(ig, token):
        quiz = post_quiz(items.get(str(m["id"])))
        for c in sorted(comments(m["id"], token), key=lambda c: c["timestamp"]):
            if (c.get("username") or "").lower() == me or c.get("hidden"): continue
            if _ts(c["timestamp"]) < too_old: continue
            prev = st["seen"].get(c["id"])
            if prev and (prev["a"] != "draft" or not LIVE): continue
            if any((r.get("username") or "").lower() == me for r in c.get("replies", {}).get("data", [])):
                st["seen"][c["id"]] = {"a": "reply", "t": stamp}; continue

            kind, why = classify(c.get("text"), quiz)
            if kind == "ignore":
                st["seen"][c["id"]] = {"a": "ignore", "t": stamp}; n_ign += 1; continue
            if kind == "owner":
                st["seen"][c["id"]] = {"a": "owner", "t": stamp}
                owner_lines.append(f"- “{_short(c.get('text'), 60)}” ({why}) on {m.get('permalink', m['id'])}")
                continue
            if budget <= 0:
                left += 1; continue
            reply = pick(kind, quiz, recent)
            if LIVE:
                try:
                    post_reply(c["id"], token, reply)
                except MetaError as e:
                    print(f"Reply failed: {e}", flush=True); continue
                st["seen"][c["id"]] = {"a": "reply", "t": stamp}
                st["days"][today] = st["days"].get(today, 0) + 1
                st["recent"].append(reply)
                time.sleep(random.uniform(6, 15))   # don't fire replies in a burst
            else:
                st["seen"][c["id"]] = {"a": "draft", "t": stamp}
            recent.append(reply); budget -= 1; n_sent += 1
            lines.append(f"- “{_short(c.get('text'), 70)}” ({why}) → **{reply}**")

    if not (lines or owner_lines or n_ign or left):
        save_state(st); print("No new comments."); return 0
    head = f"## Instagram comment replies ({'live' if LIVE else 'DRAFT, nothing posted'})"
    verb = "posted" if LIVE else "drafted"
    out = [head, f"{n_sent} replies {verb}, {len(owner_lines)} left for Afsal, {n_ign} ignored as spam.", "", *lines]
    if owner_lines: out += ["", "### For Afsal to answer", *owner_lines]
    if left: out += ["", f"_{left} more wait for the next run (limits: {MAX_PER_RUN} a run, {MAX_PER_DAY} a day)._"]
    summary("\n".join(out))
    save_state(st)
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    sys.exit({"run": run, "check": check}[cmd]())
