"""Automatic replies to new comments on our own posts on Instagram, Facebook and YouTube, from fixed reply
templates (free: no AI service), plus a first quiz comment on each new quiz video.

    python -m shorts.replies run     -> reply to new comments (or only draft them, see REPLY_MODE)
    python -m shorts.replies check   -> check which platforms are set up and can read comments; posts nothing

How it works, every run (the workflow runs it every 20 to 30 minutes):
1. Collects recent posts (REPLY_MEDIA_DAYS, default 21 days): Instagram posts with comments, and the Facebook
   Reels and YouTube Shorts recorded in the queue files.
2. Picks the top-level comments that are new: not ours, not hidden, younger than REPLY_MAX_AGE_HOURS
   (default 48), not answered by us already, and not handled in an earlier run.
3. Sorts each comment with simple word rules (see classify()):
   - ignore: spam, links, "check my profile", crypto ...
   - owner (left for Afsal, listed in the run summary): religious, political or negative words, questions,
     long comments, comments in other scripts (Malayalam, Arabic ...) that aren't a clear quiz guess.
   - reply: a quiz guess (right or wrong, the reply names the answer), an answer to a "What would you do?"
     post, or a short friendly / emoji comment.
4. Picks a reply template for that kind, avoiding the last 40 replies sent, so the wording keeps changing.
5. First comment: once a quiz or "What would you do?" video is public, posts the question as our own first
   comment on each platform (without the answer). None of the three APIs can pin a comment; pin it by hand if wanted.
6. In REPLY_MODE=live the replies are posted, a few seconds apart. In any other mode (the default, "draft")
   nothing is posted: the drafts are only written to the run summary so they can be checked first.

A platform is used only when its secrets are set:
- Instagram: META_IG_USER_ID, META_PAGE_TOKEN (with instagram_manage_comments)
- Facebook: META_PAGE_ID, META_PAGE_TOKEN (with pages_manage_engagement and pages_read_user_content)
- YouTube: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_COMMENTS_REFRESH_TOKEN (a refresh token with the youtube.force-ssl
  scope; kept apart from YT_REFRESH_TOKEN so uploads are never affected)
REPLY_PLATFORMS (default "instagram,facebook,youtube") can switch one off.

Safety limits: per platform at most REPLY_MAX_PER_RUN replies a run (default 15) and REPLY_MAX_PER_DAY a day
(default 80; YouTube REPLY_MAX_YT_PER_DAY, default 40, because each YouTube reply costs 50 of the 10,000 daily
API units shared with uploads). A comment is never answered twice.

State (which comments were handled, the last replies) lives in REPLY_STATE (default .reply-state/state.json),
kept between runs by the workflow's cache. It holds comment ids and our own replies only, never names or
comment text.

Optional: REPLY_MODE, REPLY_PLATFORMS, REPLY_MAX_PER_RUN, REPLY_MAX_PER_DAY, REPLY_MAX_YT_PER_DAY,
REPLY_MAX_AGE_HOURS, REPLY_MEDIA_DAYS, REPLY_STATE, REPLY_FIRST_COMMENT (default true)."""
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
MAX_YT_PER_DAY = _env_int("REPLY_MAX_YT_PER_DAY", 40)
MEDIA_DAYS = _env_int("REPLY_MEDIA_DAYS", 21)
PLATFORMS = [p.strip().lower() for p in (os.environ.get("REPLY_PLATFORMS") or "instagram,facebook,youtube").split(",")]
FIRST_COMMENT = (os.environ.get("REPLY_FIRST_COMMENT") or "true").strip().lower() != "false"
STATE = Path(os.environ.get("REPLY_STATE") or ROOT / ".reply-state" / "state.json")

# Both repos carry the same file; whichever queue files exist are used.
LISTS = ["routes.json", "space_episodes.json", "fake_episodes.json", "episodes.json"]


def summary(text):
    print(text, flush=True)
    p = os.environ.get("GITHUB_STEP_SUMMARY")
    if p:
        with open(p, "a", encoding="utf-8") as f: f.write(text + "\n")


def _ts(s):
    """Graph API times look like 2026-12-17T14:05:09+0000, YouTube's like 2026-12-17T14:05:09Z."""
    s = s.replace("Z", "+00:00")
    if re.search(r"[+-]\d{4}$", s): s = s[:-2] + ":" + s[-2:]
    return dt.datetime.fromisoformat(s)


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

# Our own first comment on a new quiz video. Never give the answer here. {a} and {b} are the two choices.
FIRST = {
    "planet": ["🪐 Which planet is it? Drop your guess before the reveal! 👇",
               "Guess the planet! 🤔 Comment your answer, no peeking at the end 👇"],
    "route": ["✈️ Where does this flight land? Comment your guess before the reveal! 👇",
              "Guess the destination! 🌍 Drop your answer below 👇"],
    "realfake": ["Real or fake? 🤔 Comment your answer before the reveal! 👇",
                 "Is it REAL or FAKE? Vote in the comments 👇"],
    "choice": ["What would you do? 🅰️ {a} or 🅱️ {b}? Comment A or B 👇",
               "Your choice: 🅰️ {a} or 🅱️ {b}? Tell us below 👇"],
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
    st["days"] = dict(sorted(st["days"].items())[-30:])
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
        return {"type": "guess", "first": "planet", "answer": ans.title(), "right": [ans],
                "wrong": [p for p in PLANETS if p != ans]}
    if q is True and item.get("dest"):                              # flights: guess the destination
        ap = _airports()
        right = _names(item["dest"], ap)
        wrong = set().union(*(_names(c, ap) for c in ap if c != item["dest"])) - right
        if item.get("origin"): wrong -= _names(item["origin"], ap)
        name = ap.get(item["dest"], {}).get("name") or item["dest"]
        return {"type": "guess", "first": "route", "answer": name, "right": sorted(right), "wrong": sorted(wrong)}
    mod = item.get("module")
    if mod:
        qz = _module_constant(mod, "QUIZ")
        if qz and qz.get("answer"):                                # Sounds Fake: real or fake?
            return {"type": "realfake", "first": "realfake", "answer": qz["answer"].strip().title()}
        ch = _module_constant(mod, "CHOICE")
        if ch:                                                      # Stickonomics: what would you do?
            nice = lambda s: ". ".join(x.capitalize() for x in (s or "").strip().rstrip(".!").split(". "))
            return {"type": "choice", "first": "choice", "a": nice(ch.get("a")), "b": nice(ch.get("b"))}
    return None


# ---------------------------------------------------------------- platforms
# Each platform gives the same small interface:
#   posts()            -> [(post_id, queue item or None, link)]
#   comments(post_id)  -> [{"id", "text", "ts", "mine", "answered"}] (top-level comments only)
#   reply(comment_id, text) and comment(post_id, text) (our own top-level comment)


class Instagram:
    name, key, title = "instagram", "", "Instagram"

    def __init__(self):
        self.ig, self.token = os.environ.get("META_IG_USER_ID"), os.environ.get("META_PAGE_TOKEN")
        self.ok = bool(self.ig and self.token)
        self.me = None

    def _get(self, path, **params):
        return _req(f"{GRAPH}/{path}?{urllib.parse.urlencode(params)}", self.token)

    def whoami(self):
        if self.me is None: self.me = self._get(self.ig, fields="username").get("username", "").lower()
        return f"@{self.me}"

    def posts(self, items):
        self.whoami()
        since = dt.datetime.now(UTC) - dt.timedelta(days=MEDIA_DAYS)
        r = self._get(f"{self.ig}/media", fields="id,timestamp,permalink,comments_count", limit=30)
        by_id = {str(i.get("ig_media_id")): i for i in items if i.get("ig_media_id")}
        fresh = dt.datetime.now(UTC) - dt.timedelta(days=2)   # new posts may still need their first comment
        return [(m["id"], by_id.get(m["id"]), m.get("permalink", m["id"])) for m in r.get("data", [])
                if _ts(m["timestamp"]) >= since and (m.get("comments_count") or _ts(m["timestamp"]) >= fresh)]

    def comments(self, post_id):
        r = self._get(f"{post_id}/comments", fields="id,text,username,timestamp,hidden,replies{id,username}", limit=50)
        raw = list(r.get("data", []))
        for _ in range(5):   # follow paging, up to 300 comments a post
            nxt = r.get("paging", {}).get("next")
            if not nxt: break
            r = _req(nxt, self.token); raw += r.get("data", [])
        return [{"id": c["id"], "text": c.get("text", ""), "ts": _ts(c["timestamp"]), "hidden": c.get("hidden"),
                 "mine": (c.get("username") or "").lower() == self.me,
                 "answered": any((x.get("username") or "").lower() == self.me for x in c.get("replies", {}).get("data", []))}
                for c in raw]

    def reply(self, cid, text): _req(f"{GRAPH}/{cid}/replies", self.token, data={"message": text})
    def comment(self, post_id, text): _req(f"{GRAPH}/{post_id}/comments", self.token, data={"message": text})


class Facebook:
    name, key, title = "facebook", "fb:", "Facebook"

    def __init__(self):
        self.page, self.token = os.environ.get("META_PAGE_ID"), os.environ.get("META_PAGE_TOKEN")
        self.ok = bool(self.page and self.token)

    def whoami(self):
        r = _req(f"{GRAPH}/{self.page}?fields=name", self.token)
        return r.get("name", self.page)

    def posts(self, items):
        return [(str(i["fb_video_id"]), i, f"https://www.facebook.com/{i['fb_video_id']}")
                for i in items if i.get("fb_video_id") and _recent(i)]

    def comments(self, post_id):
        q = urllib.parse.urlencode({"fields": "id,message,from{id},created_time,is_hidden,comments.limit(25){from{id}}",
                                    "filter": "toplevel", "limit": 100})
        r = _req(f"{GRAPH}/{post_id}/comments?{q}", self.token)
        return [{"id": c["id"], "text": c.get("message", ""), "ts": _ts(c["created_time"]), "hidden": c.get("is_hidden"),
                 "mine": (c.get("from") or {}).get("id") == self.page,
                 "answered": any((x.get("from") or {}).get("id") == self.page for x in c.get("comments", {}).get("data", []))}
                for c in r.get("data", [])]

    def reply(self, cid, text): _req(f"{GRAPH}/{cid}/comments", self.token, data={"message": text})
    def comment(self, post_id, text): _req(f"{GRAPH}/{post_id}/comments", self.token, data={"message": text})


class YouTubeError(MetaError):
    pass


class YouTube:
    name, key, title = "youtube", "yt:", "YouTube"
    API = "https://www.googleapis.com/youtube/v3"

    def __init__(self):
        self.cid, self.secret = os.environ.get("YT_CLIENT_ID"), os.environ.get("YT_CLIENT_SECRET")
        self.refresh = os.environ.get("YT_COMMENTS_REFRESH_TOKEN")
        self.ok = bool(self.cid and self.secret and self.refresh)
        self.access, self.me = None, None

    def _call(self, path, params=None, body=None):
        import urllib.error, urllib.request
        if self.access is None:
            data = urllib.parse.urlencode({"client_id": self.cid, "client_secret": self.secret,
                                           "refresh_token": self.refresh, "grant_type": "refresh_token"}).encode()
            try:
                with urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", data=data), timeout=60) as r:
                    self.access = json.loads(r.read())["access_token"]
            except urllib.error.HTTPError as e:
                raise YouTubeError(f"YouTube sign-in failed: HTTP {e.code} {e.read().decode(errors='replace')[:200]}") from None
        url = f"{self.API}/{path}?{urllib.parse.urlencode(params or {})}"
        h = {"Authorization": f"Bearer {self.access}"}
        data = None
        if body is not None:
            data = json.dumps(body).encode(); h["Content-Type"] = "application/json"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=60) as r:
                return json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            raise YouTubeError(f"YouTube {path}: HTTP {e.code} {e.read().decode(errors='replace')[:300]}") from None

    def whoami(self):
        if self.me is None:
            ch = self._call("channels", {"part": "id,snippet", "mine": "true"}).get("items", [{}])[0]
            self.me, self.channel_title = ch.get("id"), ch.get("snippet", {}).get("title", "?")
        return self.channel_title

    def posts(self, items):
        self.whoami()
        now = dt.datetime.now(UTC)
        return [(i["video_id"], i, f"https://youtube.com/shorts/{i['video_id']}") for i in items
                if i.get("video_id") and _recent(i) and (not i.get("publish_at") or _ts(i["publish_at"]) <= now)]

    def comments(self, post_id):
        try:
            r = self._call("commentThreads", {"part": "snippet,replies", "videoId": post_id, "maxResults": 100,
                                              "order": "time", "textFormat": "plainText"})
        except YouTubeError as e:
            if "commentsDisabled" in str(e) or "videoNotFound" in str(e): return []
            raise
        out = []
        for t in r.get("items", []):
            top = t["snippet"]["topLevelComment"]["snippet"]
            author = lambda s: (s.get("authorChannelId") or {}).get("value")
            out.append({"id": t["id"], "text": top.get("textOriginal") or top.get("textDisplay", ""),
                        "ts": _ts(top["publishedAt"]), "hidden": False, "mine": author(top) == self.me,
                        "answered": any(author(c["snippet"]) == self.me for c in t.get("replies", {}).get("comments", []))})
        return out

    def reply(self, cid, text):
        self._call("comments", {"part": "snippet"}, {"snippet": {"parentId": cid, "textOriginal": text}})

    def comment(self, post_id, text):
        self._call("commentThreads", {"part": "snippet"},
                   {"snippet": {"videoId": post_id, "topLevelComment": {"snippet": {"textOriginal": text}}}})


def _recent(item):
    day = item.get("posted_on") or item.get("shared_on")
    if not day: return False
    try: d = dt.date.fromisoformat(day[:10])
    except ValueError: return False
    return d >= dt.datetime.now(IST).date() - dt.timedelta(days=MEDIA_DAYS)


def platforms():
    return [p() for p in (Instagram, Facebook, YouTube) if p.name in PLATFORMS]


def all_items():
    out = []
    for name in LISTS:
        p = ROOT / name
        if p.exists(): out += json.loads(p.read_text(encoding="utf-8"))
    return out


# ---------------------------------------------------------------- jobs

def check():
    bad = 0
    for p in platforms():
        if not p.ok:
            summary(f"➖ {p.title}: not set up (secrets missing), skipped."); continue
        try:
            who = p.whoami()
            posts = p.posts(all_items())
            for post_id, _, _ in posts[:1]:
                p.comments(post_id)
            summary(f"✅ {p.title} {who}: can read comments ({len(posts)} recent posts).")
        except MetaError as e:
            bad += 1
            hint = {"instagram": "the token needs instagram_manage_comments",
                    "facebook": "the token needs pages_manage_engagement and pages_read_user_content",
                    "youtube": "YT_COMMENTS_REFRESH_TOKEN needs the youtube.force-ssl scope"}[p.name]
            summary(f"❌ {p.title}: {e}\n\nProbably {hint}.")
    summary(f"Mode: **{MODE}** ({'replies are posted' if LIVE else 'drafts only, nothing is posted'}).")
    return 1 if bad else 0


def run_platform(p, items, st, now):
    stamp = now.isoformat()
    today = now.astimezone(IST).date().isoformat()
    day_key = today + (f":{p.name}" if p.key else "")
    cap = MAX_YT_PER_DAY if p.name == "youtube" else MAX_PER_DAY
    budget = min(MAX_PER_RUN, cap - st["days"].get(day_key, 0))
    recent = list(st["recent"])   # drafts only count within this run, so going live can reuse them
    too_old = now - dt.timedelta(hours=MAX_AGE_H)
    lines, owner_lines, n_sent, n_ign, left = [], [], 0, 0, 0

    for post_id, item, link in p.posts(items):
        quiz = post_quiz(item)
        cs = p.comments(post_id)

        # our own first comment with the question, once the quiz video is public
        fk = f"first:{p.key}{post_id}"
        if FIRST_COMMENT and quiz and quiz.get("first") and fk not in st["seen"] and item and \
                (item.get("posted_on") or "") >= (now.astimezone(IST).date() - dt.timedelta(days=2)).isoformat():
            if any(c["mine"] for c in cs):
                st["seen"][fk] = {"a": "first", "t": stamp}
            else:
                text = random.choice(FIRST[quiz["first"]]).format(a=quiz.get("a", "A"), b=quiz.get("b", "B"))
                if LIVE:
                    try:
                        p.comment(post_id, text); st["seen"][fk] = {"a": "first", "t": stamp}
                        lines.append(f"- First comment on {link}: **{text}**")
                    except MetaError as e:
                        print(f"{p.title} first comment failed: {e}", flush=True)
                else:
                    lines.append(f"- First comment on {link} (draft): **{text}**")

        for c in sorted(cs, key=lambda c: c["ts"]):
            if c["mine"] or c.get("hidden") or c["ts"] < too_old: continue
            k = p.key + c["id"]
            prev = st["seen"].get(k)
            if prev and (prev["a"] != "draft" or not LIVE): continue
            if c["answered"]:
                st["seen"][k] = {"a": "reply", "t": stamp}; continue

            kind, why = classify(c["text"], quiz)
            if kind == "ignore":
                st["seen"][k] = {"a": "ignore", "t": stamp}; n_ign += 1; continue
            if kind == "owner":
                st["seen"][k] = {"a": "owner", "t": stamp}
                owner_lines.append(f"- “{_short(c['text'], 60)}” ({why}) on {link}")
                continue
            if budget <= 0:
                left += 1; continue
            reply = pick(kind, quiz, recent)
            if LIVE:
                try:
                    p.reply(c["id"], reply)
                except MetaError as e:
                    print(f"{p.title} reply failed: {e}", flush=True); continue
                st["seen"][k] = {"a": "reply", "t": stamp}
                st["days"][day_key] = st["days"].get(day_key, 0) + 1
                st["recent"].append(reply)
                time.sleep(random.uniform(6, 15))   # don't fire replies in a burst
            else:
                st["seen"][k] = {"a": "draft", "t": stamp}
            recent.append(reply); budget -= 1; n_sent += 1
            lines.append(f"- “{_short(c['text'], 70)}” ({why}) → **{reply}**")

    if not (lines or owner_lines or n_ign or left):
        return None
    verb = "posted" if LIVE else "drafted"
    out = [f"### {p.title}", f"{n_sent} replies {verb}, {len(owner_lines)} left for Afsal, {n_ign} ignored as spam.", "", *lines]
    if owner_lines: out += ["", "**For Afsal to answer**", *owner_lines]
    if left: out += ["", f"_{left} more wait for the next run (limits: {MAX_PER_RUN} a run, {cap} a day)._"]
    return "\n".join(out)


def run():
    st = load_state()
    now = dt.datetime.now(UTC)
    items = all_items()
    parts, failed = [], 0
    for p in platforms():
        if not p.ok: continue
        try:
            part = run_platform(p, items, st, now)
            if part: parts.append(part)
        except MetaError as e:
            failed += 1
            parts.append(f"### {p.title}\n❌ {e}")
    save_state(st)
    if parts:
        summary(f"## Comment replies ({'live' if LIVE else 'DRAFT, nothing posted'})\n\n" + "\n\n".join(parts))
    else:
        print("No new comments.")
    return 1 if failed else 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    sys.exit({"run": run, "check": check}[cmd]())
