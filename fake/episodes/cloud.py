"""Episode: an ordinary fluffy cloud weighs about 500,000 kg."""
import math
import random

from ..toon import (H, INK, W, brow, card, clamp, ease_out_back, ellipse, eye, fill_stroke, ground, hexc, lerp, mouth, pulse,
                    puffs, smooth, text, vgrad)

LINES = [
    ("hook",  "N", "This fluffy cloud weighs five hundred thousand kilos.", "This fluffy cloud weighs 500,000 kilos.", 0.25, 1.0),
    ("hook",  "N", "That's about a hundred elephants, floating over your head.", "That's about 100 elephants, floating over your head.", 0.35, 1.0),
    ("hook",  "C", "Excuse me? I'm just fluffy!", None, 0.55, 1.0),
    ("why",   "N", "It's real! A cloud is made of tiny drops of water.", None, 0.3, 1.0),
    ("why",   "N", "There's only half a gram in each cubic meter.", None, 0.3, 1.0),
    ("why",   "N", "But a cloud one kilometer wide, deep, and tall, is a billion cubic meters!", "But a cloud 1 kilometer wide, deep, and tall is a billion cubic meters!", 0.6, 1.0),
    ("twist", "N", "So why doesn't it fall? The drops are so tiny, a light breeze holds them up.", None, 0.35, 1.0),
    ("twist", "E", "So I can float too?", None, 2.5, 1.0),
    ("end",   "N", "But when the drops join together, they get too heavy. And then... it rains!", None, 0.5, 1.0),
    ("end",   "N", "Follow for more facts that sound fake, but are actually real!", None, 0.0, 1.03),
]
VOICES = {"C": ("af_bella", 1.22), "E": ([("am_onyx", 0.5), ("am_puck", 0.5)], 0.95)}
WHO_COLORS = {"C": "#bfe9ff", "E": "#d9d2ff"}
HILITE = ["kilos.", "elephants,", "fluffy!", "real!", "tiny", "half", "gram", "billion", "fall?", "breeze", "float", "heavy.", "rains!", "fake,"]
HOOK = [("THIS CLOUD WEIGHS", "#ffffff"), ("500,000 KILOS?!", "#ffe066")]
HOOK_UNTIL = 2.4
S = None
T_WHY = T_TWIST = T_END = 0
GREY = hexc("#a9b0cc"); GREY_D = hexc("#8790b3"); PINK = hexc("#f7a8c0")
WHITE = hexc("#ffffff"); STORM = hexc("#8fa0bd")


def setup(script):
    global S, T_WHY, T_TWIST, T_END
    S = script; T_WHY, T_TWIST, T_END = S.st(3) - 0.35, S.st(6) - 0.35, S.st(8) - 0.35


def transitions(S): return [S.st(3) - 0.35, S.st(6) - 0.35, S.st(8) - 0.35]


def blink(t, seed): return pulse((t + seed * 1.37) % 3.7, 3.45, 0.22)


# ---------------------------------------------------------------- set and characters
def meadow(c, t, storm=0.0):
    vgrad(c, [(0, "#46b4f5"), (0.7, "#c5ecff"), (1, "#c5ecff")])
    for i in range(4):   # far little clouds
        x = (i * 330 + t * 14) % (W + 360) - 180; y = 640 + (i % 3) * 130
        for dx, r in ((0, 34), (40, 46), (86, 32)): ellipse(c, x + dx, y, r, r * 0.65); c.set_source_rgba(1, 1, 1, 0.55); c.fill()
    if storm: c.set_source_rgba(0.2, 0.25, 0.4, 0.45 * storm); c.paint()
    ellipse(c, 200, 1330, 420, 170); fill_stroke(c, hexc("#7fcf6a"), 6)
    ellipse(c, 880, 1340, 460, 150); fill_stroke(c, hexc("#74c561"), 6)
    ground(c, 1270, "#8ddc6f", "#4da84a")
    r = random.Random(8)
    for _ in range(16):
        x, y = r.uniform(40, W - 40), r.uniform(1480, 1880)
        for k in range(5):
            a = k * 2 * math.pi / 5; ellipse(c, x + 11 * math.cos(a), y + 11 * math.sin(a), 8, 8); c.set_source_rgba(1, 1, 1, 0.9); c.fill()
        ellipse(c, x, y, 6, 6); c.set_source_rgba(1, 0.8, 0.2, 1); c.fill()


BLOBS = [(-190, 30, 110, 85), (190, 30, 115, 85), (-90, -60, 125, 115), (70, -80, 140, 125), (0, 45, 220, 85)]


def cloud(c, x, y, s, t, st):
    c.save(); c.translate(x, y + math.sin(t * 1.7) * 10); c.scale(s, s)
    dk = st.get("dark", 0); col = tuple(lerp(WHITE[i], STORM[i], dk) for i in range(3)) + (1,)
    puffs(c, [(bx + math.sin(t * 1.3 + i) * 5, by, rx, ry) for i, (bx, by, rx, ry) in enumerate(BLOBS)], col)
    for bx, by, r in ((-120, -110, 40), (40, -150, 46)): ellipse(c, bx, by, r, r * 0.5); c.set_source_rgba(1, 1, 1, 0.7); c.fill()
    look = st.get("look", (0, 0)); ek = st.get("eye_k", 1)
    eye(c, -58, -10, 42, look, st.get("blink", 0), col, ek); eye(c, 58, -10, 42, look, st.get("blink", 0), col, ek)
    b = st.get("brows", 0); brow(c, -60, -70, 50, b, st.get("lift", 0)); brow(c, 60, -70, 50, -b, st.get("lift", 0))
    for ex in (-120, 120): ellipse(c, ex, 38, 26, 14); c.set_source_rgba(1, 0.5, 0.62, 0.5); c.fill()
    mouth(c, 0, 50, 54, st.get("mouth", "smile"), st.get("open", 0))
    c.restore()


def elephant(c, x, y, s, t, st):
    c.save(); c.translate(x, y); c.rotate(st.get("rot", 0)); sx, sy = st.get("squash", (1, 1)); c.scale(s * sx, s * sy)
    for fx in (-85, 85):                                                        # legs
        c.rectangle(fx - 42, 90, 84, 110); fill_stroke(c, GREY_D, 7)
        for k in (-22, 0, 22): ellipse(c, fx + k, 192, 10, 8); fill_stroke(c, WHITE, 3)
    ellipse(c, 0, 50, 165, 125); fill_stroke(c, GREY, 7)
    ellipse(c, 0, 85, 95, 72); fill_stroke(c, hexc("#c6cbe0"), 0)
    flap = st.get("flap", 0) * math.sin(t * 22) * 0.35 + 0.06 * math.sin(t * 2.2)
    for d in (-1, 1):                                                           # ears
        c.save(); c.translate(d * 90, -110); c.scale(d, 1); c.rotate(-flap)
        ellipse(c, 65, 0, 92, 105); fill_stroke(c, GREY, 7); ellipse(c, 65, 4, 58, 70); fill_stroke(c, PINK, 0); c.restore()
    ellipse(c, 0, -110, 122, 112); fill_stroke(c, GREY, 7)
    look = st.get("look", (0, 0)); ek = st.get("eye_k", 1)
    eye(c, -48, -128, 32, look, st.get("blink", 0), GREY, ek); eye(c, 48, -128, 32, look, st.get("blink", 0), GREY, ek)
    b = st.get("brows", 0); brow(c, -48, -178, 40, b); brow(c, 48, -178, 40, -b)
    mouth(c, 44, -48, 40, st.get("mouth", "smile"), st.get("open", 0))
    lift = st.get("trunk", 0); wig = math.sin(t * 3) * 8                         # trunk
    def trunk(): c.move_to(-6, -90); c.curve_to(lerp(-10, -50, lift), lerp(-10, 10, lift), lerp(-30, -190, lift), lerp(40, 10, lift), lerp(-60, -185, lift) + wig, lerp(50, -130, lift))
    c.set_line_cap(1)
    trunk(); c.set_source_rgba(*INK, 1); c.set_line_width(62); c.stroke()
    trunk(); c.set_source_rgba(*GREY[:3], 1); c.set_line_width(48); c.stroke()
    c.restore()


def mini_elephant(c, x, y, s):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.rectangle(-20, 8, 12, 22); fill_stroke(c, GREY_D, 3); c.rectangle(8, 8, 12, 22); fill_stroke(c, GREY_D, 3)
    ellipse(c, 0, 0, 30, 21); fill_stroke(c, GREY, 3.5)
    c.move_to(38, -4); c.curve_to(50, 4, 48, 18, 44, 24); c.set_source_rgba(*INK, 1); c.set_line_width(13); c.stroke()
    c.move_to(38, -4); c.curve_to(50, 4, 48, 18, 44, 24); c.set_source_rgba(*GREY[:3], 1); c.set_line_width(7); c.stroke()
    ellipse(c, 28, -12, 18, 17); fill_stroke(c, GREY, 3.5); ellipse(c, 18, -12, 11, 14); fill_stroke(c, PINK, 3)
    ellipse(c, 34, -15, 3, 3.5); c.set_source_rgba(*INK, 1); c.fill()
    c.restore()


def droplet(c, x, y, s, a=1.0):
    c.move_to(x, y - s * 1.4); c.curve_to(x + s * 0.5, y - s * 0.5, x + s, y, x + s, y + s * 0.3)
    c.curve_to(x + s, y + s * 1.2, x - s, y + s * 1.2, x - s, y + s * 0.3); c.curve_to(x - s, y, x - s * 0.5, y - s * 0.5, x, y - s * 1.4)
    fill_stroke(c, hexc("#4aa8ff"), max(2, s * 0.18), alpha=a)


# ---------------------------------------------------------------- scenes
def scene_hook(c, t):
    meadow(c, t)
    t1, t2 = S.word(1, 2), S.st(2)
    shock = smooth((t - t2) / 0.15); sp = S.talking("C", t)
    up = smooth((t - S.st(1)) / 0.5)
    cloud(c, 540, lerp(850, 640, up), lerp(1.22, 0.98, up), t, dict(blink=blink(t, 1), look=(0, 0.6 * up * (1 - shock)), eye_k=1 + 0.3 * shock, brows=-0.2 * shock,
          lift=18 * shock, open=sp, mouth="o" if shock and sp < 0.1 else "smile"))
    if t > t1:   # 10 x 10 herd: exactly one hundred
        for i in range(100):
            k = ease_out_back((t - t1 - 0.012 * i) / 0.3)
            if k > 0: mini_elephant(c, 112 + (i % 10) * 88 + 40 * (i // 10 % 2), 880 + (i // 10) * 46, 0.72 * k)


def scene_why(c, t):
    vgrad(c, [(0, "#2f8fe0"), (1, "#a7dcff")])
    t4, t5 = S.st(4), S.st(5)
    r = random.Random(3); out = smooth((t - t5) / 0.6)
    for i in range(70):   # drifting tiny drops
        x = (r.uniform(0, W) + math.sin(t * 0.8 + i) * 24) % W; y = (r.uniform(300, 1880) - t * r.uniform(4, 16)) % H
        droplet(c, x, y, r.uniform(5, 13), 0.75 * (1 - 0.6 * out))
    z = 1 - smooth((t - t4 + 0.35) / 0.3)
    if z > 0.01: cloud(c, 540, 850, z, t, dict(blink=blink(t, 1), mouth="grin"))
    k = smooth((t - t4 + 0.05) / 0.4)
    if k > 0:   # one cubic metre, then the 1 km cube
        s = 210 * ease_out_back(k); cx, cy = 540, 900
        d = s * 0.55
        c.set_line_join(1)
        for pts, sh in (([(-s, -s), (s, -s), (s, s), (-s, s)], 0.20), ([(-s, -s), (-s + d, -s - d), (s + d, -s - d), (s, -s)], 0.32), ([(s, -s), (s + d, -s - d), (s + d, s - d), (s, s)], 0.12)):
            for p in pts: c.line_to(cx + p[0] - d / 2, cy + p[1] + d / 2)
            c.close_path(); c.set_source_rgba(1, 1, 1, sh + 0.45 * out); c.fill_preserve(); c.set_source_rgba(*INK, 1); c.set_line_width(7); c.stroke()
        if out < 0.5:
            droplet(c, cx - d / 2, cy + d / 2 + 10, 34 * ease_out_back((t - t4 - 0.4) / 0.4) + 0.01)
        else:
            cloud(c, cx - d / 2, cy + d / 2, 0.62 * ease_out_back((out - 0.5) * 2) + 0.01, t, dict(blink=blink(t, 1), mouth="grin"))
        lab = "1 meter" if out < 0.5 else "1 kilometer"
        text(c, lab, cx - d / 2, cy + s + d / 2 + 50, 50, (1, 1, 1, 1), stroke=10, alpha=k)
        card(c, 540, 430, [("HALF A GRAM", 60, "#1b6fd1"), ("in each cubic meter", 42, INK)], k * (1 - smooth((t - t5 + 0.1) / 0.3)))
    card(c, 540, 430, [("0.5 g × 1,000,000,000", 54, INK), ("= 500,000 kg", 76, "#d9480f")], smooth((t - S.word(5, 9)) / 0.4))


def scene_twist(c, t):
    meadow(c, t)
    te = S.st(7); tj = S.en(7) + 0.1
    for i in range(6):   # breeze lines pushing up
        u = (t * 0.55 + i / 6) % 1; x = 220 + i * 128; y = 1180 - 520 * u
        c.move_to(x, y + 90); c.curve_to(x + 26, y + 60, x - 26, y + 30, x, y); c.line_to(x - 16, y + 20); c.move_to(x, y); c.line_to(x + 18, y + 18)
        c.set_source_rgba(1, 1, 1, 0.85 * math.sin(math.pi * u)); c.set_line_width(9); c.set_line_cap(1); c.stroke()
    ej = clamp((t - tj) / 0.9); hop = math.sin(math.pi * ej) if t > tj else 0; landed = t > tj + 0.9
    cloud(c, 560, 610, 1.0, t, dict(blink=blink(t, 1), look=(0, 0.8) if t > te - 0.3 else (0, 0), mouth="shock" if landed else "smile", eye_k=1.25 if landed else 1))
    ek = smooth((t - te + 0.7) / 0.5); sq = pulse(t, tj + 0.88, 0.3)
    shake = 14 * math.sin(t * 70) * pulse(t, tj + 0.9, 0.4)
    if ek > 0:
        elephant(c, lerp(-250, 470, ek), 1130 - 190 * hop + shake + 60 * sq, 0.9, t, dict(look=(0.2, -0.8) if not landed else (0, 0), blink=blink(t, 2), flap=1 if t > tj - 0.2 and not landed else 0,
                 open=S.talking("E", t), mouth="grin" if not landed else "wavy", brows=-0.15 if not landed else -0.35, trunk=smooth((t - te) / 0.3) * (not landed), squash=(1 + 0.25 * sq, 1 - 0.3 * sq)))
    if landed:
        for d in (-1, 1):
            u = clamp((t - tj - 0.9) / 0.6); puffs(c, [(470 + d * (170 + 130 * u), 1310, 50, 36), (470 + d * (220 + 150 * u), 1290, 38, 30)], hexc("#e9f7d8"), 5, 1 - u + 0.001)
        text(c, "THUD!", 800, 1010, 96, hexc("#ffe066"), stroke=14, alpha=1 - smooth((t - tj - 1.4) / 0.3))


def scene_end(c, t):
    tr = S.word(8, 12); wet = smooth((t - tr) / 0.5); dk = smooth((t - S.st(8)) / 1.8)
    meadow(c, t, dk)
    m = smooth((t - S.word(8, 3)) / 1.0) * (1 - smooth((t - tr + 0.1) / 0.2))   # drops joining
    if t < tr:
        for i in range(8):
            a = i * math.pi / 4; q = 230 * (1 - m) + 6; droplet(c, 540 + q * math.cos(a), 880 + q * 0.5 * math.sin(a), 17, 1)
        if m > 0.7: droplet(c, 540, 880, 60 * smooth((m - 0.7) / 0.3) + 0.01)
    if wet > 0:
        r = random.Random(2)
        for i in range(60):
            x = r.uniform(200, 880); u = (t * r.uniform(1.1, 1.6) + r.random()) % 1; droplet(c, x, 700 + 620 * u, 13, wet)
    cloud(c, 540, 600, 1.15, t, dict(dark=dk, blink=blink(t, 1), mouth="frown" if t < tr else "grin", brows=0.2 * (t < tr), look=(0, 0.5)))
    elephant(c, 540, 1130, 0.62, t, dict(look=(0, -0.7), blink=blink(t, 2), mouth="grin", trunk=wet, brows=-0.15))


def draw(c, t, S_):
    if t < T_WHY: scene_hook(c, t)
    elif t < T_TWIST: scene_why(c, t)
    elif t < T_END: scene_twist(c, t)
    else: scene_end(c, t)


def sfx(S, k):
    k.put(k.boing(180, 420, 0.5), 0.35, 0.25)
    for i in range(14): k.put(k.pop(600 + 50 * i), S.word(1, 2) + 0.09 * i, 0.16)
    k.put(k.boing(300, 700, 0.35), S.st(2) - 0.08, 0.25)
    k.put(k.bubbles(0.8), S.st(3) + 0.8, 0.25)
    k.put(k.pop(900), S.st(4), 0.3); k.put(k.slide(300, 1200, 0.6), S.st(5), 0.14); k.put(k.ding(1400), S.word(5, 9), 0.25)
    k.put(k.whoosh(1.2), S.st(6) + 0.4, 0.2)
    tj = S.en(7) + 0.1
    k.put(k.slide(300, 1100, 0.45), tj, 0.2); k.put(k.slide(1100, 250, 0.42), tj + 0.46, 0.2)
    k.put(k.thump(), tj + 0.9, 1.0); k.put(k.boing(160, 90, 0.4), tj + 0.95, 0.25)
    k.put(k.bubbles(0.8), S.word(8, 3), 0.2); k.put(k.thunder(1.2), S.word(8, 12) - 0.1, 0.18); k.put(k.rain(4.5), S.word(8, 12), 0.22)
    k.put(k.ding(1568), S.st(9) - 0.1, 0.2)
