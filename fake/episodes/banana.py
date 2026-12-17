"""Episode: Bananas are a tiny bit radioactive (and so are you)."""
import math
import random

import cairo

from ..toon import (INK, H, W, brow, clamp, ease_out_back, ellipse, eye, fill_stroke, hexc, lerp, mouth, pulse, rounded,
                    smooth, sweat, text, text_width)

LINES = [
    ("hook",  "N", "Bananas are a tiny bit radioactive.", None, 0.3, 1.0),
    ("hook",  "B", "Excuse me?!", None, 0.55, 1.0),
    ("why",   "N", "It's real! They're packed with potassium.", None, 0.3, 1.0),
    ("why",   "N", "And a tiny part of natural potassium is radioactive potassium-forty.", "And a tiny part of natural potassium is radioactive potassium-40.", 0.35, 0.98),
    ("why",   "N", "But the amount is so small, it's completely harmless.", None, 0.3, 1.0),
    ("why",   "N", "Scientists even joke about a banana equivalent dose.", None, 0.6, 1.0),
    ("twist", "N", "Here's the twist.", None, 0.25, 1.0),
    ("twist", "N", "Your body has potassium-forty too. So you're a little radioactive as well.", "Your body has potassium-40 too. So you're a little radioactive as well.", 0.35, 1.0),
    ("twist", "P", "Wait... me too?!", None, 0.6, 1.0),
    ("end",   "N", "So relax, and enjoy your banana.", None, 0.5, 0.97),
    ("end",   "N", "Did you guess right? Tell us in the comments, and follow for more!", None, 0.0, 1.03),
]
QUIZ = dict(after=1, answer="REAL")   # "Real or fake?" + countdown after "Excuse me?!"
VOICES = {"B": ("am_puck", 1.3), "P": ([("bm_lewis", 0.6), ("bm_george", 0.4)], 1.1)}
WHO_COLORS = {"B": "#ffe14d", "P": "#b9a6ff"}
HILITE = ["real!", "radioactive.", "excuse", "me?!", "potassium.", "potassium-40.", "potassium-40", "radioactive", "harmless.",
          "banana", "equivalent", "dose.", "twist.", "too.", "too?!", "relax,", "banana.", "fake,", "real!"]
HOOK = [("BANANAS ARE", "#ffffff"), ("RADIOACTIVE?!", "#ffe066")]
HOOK_UNTIL = 1.3
S = None
T_WHY = T_TWIST = T_END = 0
YEL = hexc("#ffe14d"); YEL_D = hexc("#f2b705"); OWL = hexc("#8e7cc3"); OWL_D = hexc("#6b5aa6")


def setup(script):
    global S, T_WHY, T_TWIST, T_END
    S = script; T_WHY, T_TWIST, T_END = S.st(2) - 0.35, S.st(6) - 0.35, S.st(9) - 0.35


def transitions(S): return [S.st(2) - 0.35, S.st(6) - 0.35, S.st(9) - 0.35]


def blink(t, seed): return pulse((t + seed * 1.37) % 3.7, 3.45, 0.22)


_r = random.Random(2)
FLASKS = [(120 + i * 170, _r.choice(["#7be0a0", "#ff8fb1", "#7cc7ff", "#ffd36b"]), _r.uniform(0.7, 1.1)) for i in range(6)]


def lab(c, t):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *hexc("#dff3ff")[:3]); g.add_color_stop_rgb(1, *hexc("#b9dcf3")[:3])
    c.set_source(g); c.paint()
    c.set_source_rgba(1, 1, 1, 0.55); c.set_line_width(3)
    for x in range(0, W, 90):
        c.move_to(x, 260); c.line_to(x, 1250); c.stroke()
    for y in range(260, 1250, 90):
        c.move_to(0, y); c.line_to(W, y); c.stroke()
    # shelf with bubbling flasks
    rounded(c, 60, 520, 960, 26, 10); fill_stroke(c, hexc("#a8865b"), 5)
    for (x, col, s) in FLASKS:
        c.save(); c.translate(x, 520); c.scale(s, s)
        c.move_to(-14, -110); c.line_to(-14, -70); c.line_to(-50, 0); c.line_to(50, 0); c.line_to(14, -70); c.line_to(14, -110); c.close_path()
        fill_stroke(c, (1, 1, 1, 0.7), 5)
        c.move_to(-34, -28); c.line_to(-50, 0); c.line_to(50, 0); c.line_to(34, -28); c.close_path(); fill_stroke(c, hexc(col), 0)
        for k in range(3):
            u = (t * 0.9 + k / 3 + x) % 1
            ellipse(c, math.sin(u * 6 + k) * 6, -30 - 90 * u, 6 * (1 - u) + 2, 6 * (1 - u) + 2); c.set_source_rgba(*hexc(col)[:3], 1 - u); c.fill()
        c.restore()
    # bench
    c.rectangle(0, 1250, W, H - 1250); c.set_source_rgba(*hexc("#8fb3cc")[:3], 1); c.fill()
    c.rectangle(0, 1250, W, 40); fill_stroke(c, hexc("#e8eef2"), 6)


def banana(c, x, y, s, t, st):
    c.save(); c.translate(x, y); c.scale(s, s)
    sh = st.get("shake", 0); c.translate(math.sin(t * 50) * 8 * sh, 0); c.rotate(st.get("tilt", 0))
    c.move_to(-40, -230); c.curve_to(60, -200, 150, -60, 120, 120); c.curve_to(100, 210, 20, 250, -40, 240)
    c.curve_to(30, 160, 40, -40, -40, -200); c.close_path()
    g = cairo.LinearGradient(-40, -230, 120, 240); g.add_color_stop_rgb(0, *YEL[:3]); g.add_color_stop_rgb(1, *YEL_D[:3])
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(*INK, 1); c.set_line_width(7); c.stroke()
    rounded(c, -58, -258, 34, 40, 10); fill_stroke(c, hexc("#7a5a2b"), 5)        # stem
    ellipse(c, -38, 238, 12, 8); c.set_source_rgba(0.35, 0.25, 0.1, 1); c.fill()
    look = st.get("look", (0, 0)); ek = st.get("eye_k", 1.0)
    eye(c, 30, -40, 30, look, st.get("blink", 0), YEL, ek); eye(c, 95, -30, 26, look, st.get("blink", 0), YEL, ek)
    ba = st.get("brows", 0); brow(c, 30, -88 * (1 + 0.1 * (ek - 1)), 36, ba, st.get("brow_lift", 0)); brow(c, 96, -76 * (1 + 0.1 * (ek - 1)), 32, -ba, st.get("brow_lift", 0))
    mouth(c, 70, 40, 40, st.get("mouth", "smile"), st.get("open", 0))
    if st.get("sweat"): sweat(c, -20, -120 + (t * 60) % 30, 15)
    if st.get("glow", 0) > 0:
        a = st["glow"]
        for k in range(5):
            ang = t * 0.8 + k * 1.3; px, py = 60 + 55 * math.cos(ang), 60 + 120 * math.sin(ang * 1.3)
            ellipse(c, px, py, 12, 12); fill_stroke(c, hexc("#7dff7a"), 3, alpha=a)
    c.restore()


def owl(c, x, y, s, t, st):
    """Professor owl in a lab coat with goggles."""
    c.save(); c.translate(x, y); c.scale(s, s)
    fluff = st.get("fluff", 0)
    for fx in (-50, 50):
        c.move_to(fx - 25, 210); c.line_to(fx, 180); c.line_to(fx + 25, 210); fill_stroke(c, hexc("#ffb02e"), 5)
    # body + coat
    ellipse(c, 0, 40, 165 + 20 * fluff, 175 + 15 * fluff)
    g = cairo.LinearGradient(0, -140, 0, 210); g.add_color_stop_rgb(0, *OWL[:3]); g.add_color_stop_rgb(1, *OWL_D[:3])
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(*INK, 1); c.set_line_width(7); c.stroke()
    c.save(); ellipse(c, 0, 40, 165 + 20 * fluff, 175 + 15 * fluff); c.clip()
    c.move_to(-170, 220); c.line_to(-170, 40); c.curve_to(-120, 60, -40, 70, -20, 220); c.close_path(); fill_stroke(c, (1, 1, 1, 1), 6)
    c.move_to(170, 220); c.line_to(170, 40); c.curve_to(120, 60, 40, 70, 20, 220); c.close_path(); fill_stroke(c, (1, 1, 1, 1), 6)
    c.restore()
    ellipse(c, 0, 90, 70, 80); fill_stroke(c, hexc("#d7cdf5"), 0)
    # ear tufts
    for side in (-1, 1):
        c.move_to(side * 90, -110); c.line_to(side * 140, -200 - 20 * fluff); c.line_to(side * 40, -140); fill_stroke(c, OWL, 6)
    # wing holding the counter
    c.save(); c.translate(150, 40); c.rotate(-0.4 - st.get("wing", 0))
    c.move_to(0, -40); c.curve_to(80, -30, 110, 40, 60, 90); c.curve_to(30, 60, 10, 20, 0, -40); fill_stroke(c, OWL_D, 6); c.restore()
    # goggles + eyes
    look = st.get("look", (0, 0)); ek = st.get("eye_k", 1.0)
    for ex in (-55, 55):
        ellipse(c, ex, -40, 62 * ek, 62 * ek); fill_stroke(c, hexc("#ffcf5a"), 7)
        eye(c, ex, -40, 45, look, st.get("blink", 0), hexc("#ffcf5a"), ek)
    c.move_to(-120, -45); c.line_to(-160, -50); c.move_to(120, -45); c.line_to(160, -50); c.set_source_rgba(*INK, 1); c.set_line_width(8); c.stroke()
    ba = st.get("brows", 0); brow(c, -55, -118 * (1 + 0.15 * (ek - 1)), 50, ba, st.get("brow_lift", 0)); brow(c, 55, -118 * (1 + 0.15 * (ek - 1)), 50, -ba, st.get("brow_lift", 0))
    # beak / mouth
    o = st.get("open", 0)
    c.move_to(-22, 10); c.line_to(22, 10); c.line_to(0, 46 + 30 * o); c.close_path(); fill_stroke(c, hexc("#ffb02e"), 5)
    if st.get("sweat"): sweat(c, -170, -60 + (t * 60) % 30, 16)
    c.restore()


def counter(c, x, y, s, t, level, clicking, flip=False):
    c.save(); c.translate(x, y); c.scale(-s if flip else s, s)
    rounded(c, -110, -80, 220, 160, 26); fill_stroke(c, hexc("#ffd23f"), 7)
    rounded(c, -85, -60, 170, 80, 14); fill_stroke(c, (1, 1, 1, 1), 5)
    c.arc(0, 15, 64, math.pi * 1.15, math.pi * 1.85); c.set_source_rgba(*INK, 1); c.set_line_width(4); c.stroke()
    ang = math.pi * (1.2 + 0.6 * level + 0.03 * math.sin(t * 40) * clicking)
    c.move_to(0, 15); c.line_to(60 * math.cos(ang), 15 + 60 * math.sin(ang)); c.set_source_rgba(0.9, 0.2, 0.2, 1); c.set_line_width(5); c.stroke()
    ellipse(c, -50, 52, 10, 10); fill_stroke(c, hexc("#ff4d5e"), 3)
    # probe wand on a cable
    c.move_to(110, 0); c.curve_to(180, 10, 200, -60, 250, -40); c.set_source_rgba(*INK, 1); c.set_line_width(7); c.stroke()
    rounded(c, 240, -60, 90, 40, 18); fill_stroke(c, hexc("#c9d6e3"), 5)
    if clicking:
        for k in range(3):
            u = (t * 3 + k / 3) % 1
            c.arc(340, -40, 20 + 50 * u, -0.6, 0.6); c.set_source_rgba(0.2, 0.8, 0.3, 1 - u); c.set_line_width(5); c.stroke()
    c.restore()
    if clicking:
        text(c, "click", x + (-260 if flip else 260), y - 120 - 12 * math.sin(t * 20), 34, hexc("#2fbf71"), stroke=7)


def scene_hook(c, t):
    lab(c, t)
    shock = smooth((t - S.st(1)) / 0.15)
    clicking = S.word(0, 4) < t < S.st(2) - 0.2
    owl(c, 300, 960, 0.95, t, dict(look=(0.7, 0.2), blink=blink(t, 1), wing=0.2))
    counter(c, 380, 1110, 0.8, t, 0.55 if clicking else 0.1, clicking)
    b_open = S.talking("B", t)
    banana(c, 790, 990, 1.0, t, dict(look=(-0.7, 0.2), blink=0 if shock else blink(t, 3), eye_k=1 + 0.5 * shock,
                                     brows=-0.3 * shock, brow_lift=25 * shock, mouth="shock" if shock and b_open < 0.1 else "smile",
                                     open=b_open, shake=shock * (1 - smooth((t - S.st(1) - 1.0) / 0.3)), sweat=shock > 0.5))
    k = smooth((t - S.word(0, 4)) / 0.3)
    if k > 0:
        c.save(); c.translate(540, 400); c.scale(ease_out_back((t - S.word(0, 4)) / 0.4), 1)
        rounded(c, -330, -60, 660, 120, 40); fill_stroke(c, hexc("#ffe14d"), 6)
        text(c, "RADIOACTIVE?!", 0, 0, 56, INK); c.restore()


def atom(c, x, y, r, col, label_=None, a=1.0):
    ellipse(c, x, y, r, r); fill_stroke(c, col, 4, alpha=a)
    if label_: text(c, label_, x, y, r * 0.8, INK, alpha=a)


def scene_why(c, t):
    lab(c, t)
    t0, t1, t2, t3 = S.st(2), S.st(3), S.st(4), S.st(5)
    banana(c, 300, 960, 0.95, t, dict(look=(0.6, -0.3), blink=blink(t, 3), mouth="smile" if t < t2 else "grin",
                                      glow=smooth((t - t1 - 1.2) / 0.4)))
    # potassium tile
    k = ease_out_back((t - t0 - 0.2) / 0.5)
    if k > 0:
        c.save(); c.translate(760, 760); c.scale(k, k)
        rounded(c, -140, -150, 280, 300, 30); fill_stroke(c, hexc("#ffffff"), 7)
        text(c, "19", -110, -115, 36, (0.4, 0.4, 0.5, 1), anchor="lm")
        text(c, "K", 0, -10, 150, hexc("#7a3cff")); text(c, "Potassium", 0, 100, 40, INK)
        c.restore()
    # 1 in ~10,000 potassium atoms is K-40
    a = smooth((t - t1 - 0.8) / 0.4) * (1 - smooth((t - t2 + 0.2) / 0.3))
    if a > 0:
        for i in range(24):
            gx, gy = 620 + (i % 6) * 60, 1010 + (i // 6) * 60
            atom(c, gx, gy, 22, hexc("#7dff7a") if i == 17 else hexc("#d9ccff"), "40" if i == 17 else None, a)
        text(c, "a tiny fraction is K-40", 770, 960, 34, INK, alpha=a)
    a2 = smooth((t - t2 - 0.3) / 0.4) * (1 - smooth((t - t3 + 0.2) / 0.3))
    if a2 > 0:
        rounded(c, 590, 1030, 360, 110, 40); fill_stroke(c, hexc("#c9f7d4"), 6, alpha=a2)
        text(c, "HARMLESS!", 770, 1085, 52, hexc("#1f8a4c"), alpha=a2)
    a3 = smooth((t - t3 - 0.3) / 0.4)
    if a3 > 0:
        rounded(c, 560, 1010, 420, 170, 36); fill_stroke(c, hexc("#fff3b0"), 6, alpha=a3)
        text(c, "BANANA", 770, 1060, 46, INK, alpha=a3); text(c, "EQUIVALENT DOSE", 770, 1120, 40, hexc("#b37400"), alpha=a3)


def scene_twist(c, t):
    lab(c, t)
    tp = S.st(8)
    point = smooth((t - S.st(7)) / 0.5)
    clicking = S.word(7, 7) < t < S.st(9) - 0.5
    shock = smooth((t - tp) / 0.15)
    p_open = S.talking("P", t)
    owl(c, 300, 960, 0.95, t, dict(look=(0.6, 0.1) if not shock else (0.2, 0.6), blink=0 if shock else blink(t, 1),
                                   eye_k=1 + 0.45 * shock, brows=-0.25 * shock, brow_lift=20 * shock, fluff=pulse(t, tp, 0.8),
                                   open=p_open, sweat=shock > 0.5))
    banana(c, 800, 990, 0.95, t, dict(look=(-0.7, 0.1), blink=blink(t, 3), mouth="grin", brows=0.15, tilt=-0.08))
    counter(c, 700, 1120, 0.75 * point if point > 0.05 else 0.05, t, 0.5 if clicking else 0.1, clicking, flip=True)
    if t > tp:
        text(c, "?!", 300, 600 - 30 * pulse(t, tp, 0.4), 120, hexc("#ffe066"), stroke=12)
    k = smooth((t - S.word(7, 9)) / 0.4)
    if k > 0:
        rounded(c, 170, 380, 740, 110, 40); fill_stroke(c, hexc("#c9f7d4"), 6, alpha=k)
        text(c, "YOU'RE RADIOACTIVE TOO", 540, 435, 46, hexc("#1f8a4c"), alpha=k)


def scene_end(c, t):
    lab(c, t)
    owl(c, 300, 960, 0.9, t, dict(look=(0.6, 0.1), blink=blink(t, 1), open=0.2))
    banana(c, 780, 990, 0.95, t, dict(look=(-0.6, 0.1), blink=blink(t, 3), mouth="grin", brows=-0.1, tilt=0.05 * math.sin(t * 3)))
    # little peeled banana snack in the owl's wing
    c.save(); c.translate(470, 980); c.rotate(-0.3)
    c.move_to(-14, 30); c.curve_to(-20, -40, 20, -40, 14, 30); c.close_path(); fill_stroke(c, hexc("#fff3c4"), 4)
    for sgn in (-1, 1):
        c.move_to(0, 30); c.curve_to(sgn * 30, 40, sgn * 40, 70, sgn * 30, 90); c.line_to(0, 60); c.close_path(); fill_stroke(c, YEL, 4)
    c.restore()


def draw(c, t, S_):
    if t < T_WHY: scene_hook(c, t)
    elif t < T_TWIST: scene_why(c, t)
    elif t < T_END: scene_twist(c, t)
    else: scene_end(c, t)


def sfx(S, k):
    k.put(k.clicks(S.st(2) - 0.2 - S.word(0, 4), 16), S.word(0, 4), 0.35)
    k.put(k.boing(200, 760, 0.5), S.st(1) - 0.05, 0.35)
    k.put(k.pop(800), S.st(2) + 0.2, 0.3)
    k.put(k.sparkle(), S.st(3) + 0.8, 0.2)
    k.put(k.ding(1500), S.st(4) + 0.3, 0.2)
    k.put(k.slide(500, 900, 0.3), S.st(5) + 0.3, 0.15)
    k.put(k.whoosh(0.5), S.st(7), 0.25)
    k.put(k.clicks(S.st(9) - 0.5 - S.word(7, 7), 18), S.word(7, 7), 0.35)
    k.put(k.boing(250, 820, 0.5), S.st(8) - 0.05, 0.35)
    k.put(k.sparkle(), S.st(9) + 0.2, 0.2)
    k.put(k.ding(1568), S.st(10) - 0.1, 0.2)
