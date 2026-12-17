"""Episode: Cleopatra lived closer in time to the Moon landing than to the building of the Great Pyramid."""
import math
import random

import cairo

from ..toon import (INK, H, W, brow, clamp, ease_out_back, ellipse, eye, fill_stroke, hexc, lerp, mouth, pulse, rounded,
                    smooth, sweat, text, text_width)

LINES = [
    ("hook",  "N", "Cleopatra lived closer to the Moon landing...", None, 0.2, 1.0),
    ("hook",  "N", "than to the building of the Great Pyramid.", None, 0.35, 0.97),
    ("hook",  "Q", "Wait, really?!", None, 0.55, 1.0),
    ("why",   "N", "It's real! The Great Pyramid was built around twenty-five sixty BC.", "It's real! The Great Pyramid was built around 2560 BC.", 0.35, 1.0),
    ("why",   "N", "Cleopatra lived about two and a half thousand years later.", None, 0.35, 1.0),
    ("why",   "N", "And from Cleopatra to the Moon landing? Only about two thousand years.", None, 0.6, 1.0),
    ("twist", "N", "So to Cleopatra, the pyramids were already ancient history.", None, 0.35, 1.0),
    ("twist", "Q", "Ugh, these ruins are so old!", None, 0.6, 1.0),
    ("end",   "N", "Ancient Egypt lasted a really, really long time.", None, 0.5, 0.97),
    ("end",   "N", "Did you guess right? Tell us in the comments, and follow for more!", None, 0.0, 1.03),
]
QUIZ = dict(after=2, answer="REAL")   # "Real or fake?" + countdown after "Wait, really?!"
VOICES = {"Q": ([("af_bella", 0.6), ("af_nicole", 0.4)], 1.12), "A": ("am_puck", 1.2)}
WHO_COLORS = {"Q": "#7fd4ff"}
HILITE = ["real!", "cleopatra", "moon", "landing...", "great", "pyramid.", "really?!", "2560", "bc.", "half", "thousand", "two",
          "years.", "ancient", "history.", "old!", "long", "time.", "fake,", "real!"]
HOOK = [("CLEOPATRA vs", "#ffffff"), ("THE MOON LANDING?!", "#ffe066")]
HOOK_UNTIL = 1.3
S = None
T_WHY = T_TWIST = T_END = 0
SKIN = hexc("#c98b5e"); HAIR = hexc("#1f1a2e"); GOLD = hexc("#ffcc33"); TEAL = hexc("#2bb3c0")


def setup(script):
    global S, T_WHY, T_TWIST, T_END
    S = script; T_WHY, T_TWIST, T_END = S.st(3) - 0.35, S.st(6) - 0.35, S.st(8) - 0.35


def transitions(S): return [S.st(3) - 0.35, S.st(6) - 0.35, S.st(8) - 0.35]


def blink(t, seed): return pulse((t + seed * 1.37) % 3.7, 3.45, 0.22)


_r = random.Random(5)
STARS = [(_r.uniform(0, W), _r.uniform(0, 1250), _r.uniform(1.5, 4), _r.uniform(0, 6)) for _ in range(90)]


def desert(c, t):
    g = cairo.LinearGradient(0, 0, 0, 1300)
    g.add_color_stop_rgb(0, *hexc("#5ec8ff")[:3]); g.add_color_stop_rgb(1, *hexc("#ffd9a0")[:3])
    c.set_source(g); c.paint()
    ellipse(c, 860, 420, 90, 90); fill_stroke(c, hexc("#fff1a8"), 0)
    for i in range(3):   # drifting clouds
        x = (i * 400 + t * 20) % (W + 300) - 150; y = 330 + i * 90
        for dx, r in ((0, 40), (45, 52), (95, 38)):
            ellipse(c, x + dx, y, r, r * 0.7); c.set_source_rgba(1, 1, 1, 0.85); c.fill()
    # pyramids
    for (px, base, h, col) in ((280, 1220, 420, "#e8b866"), (700, 1240, 300, "#dca85a"), (930, 1230, 200, "#d29d52")):
        c.move_to(px - h * 1.05, base); c.line_to(px, base - h); c.line_to(px + h * 1.05, base); c.close_path(); fill_stroke(c, hexc(col), 6)
        c.move_to(px, base - h); c.line_to(px + h * 0.25, base); c.line_to(px + h * 1.05, base); c.close_path()
        c.set_source_rgba(0, 0, 0, 0.12); c.fill()
    c.move_to(0, 1220); c.curve_to(300, 1180, 700, 1260, W, 1200); c.line_to(W, H); c.line_to(0, H); c.close_path()
    g2 = cairo.LinearGradient(0, 1200, 0, H); g2.add_color_stop_rgb(0, *hexc("#ffd88a")[:3]); g2.add_color_stop_rgb(1, *hexc("#e9b45e")[:3])
    c.set_source(g2); c.fill_preserve(); c.set_source_rgba(*INK, 1); c.set_line_width(6); c.stroke()


def space(c, t):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *hexc("#0b1030")[:3]); g.add_color_stop_rgb(1, *hexc("#28206b")[:3])
    c.set_source(g); c.paint()
    for (x, y, r, ph) in STARS:
        ellipse(c, x, y, r, r); c.set_source_rgba(1, 1, 1, 0.5 + 0.5 * math.sin(t * 2 + ph)); c.fill()
    ellipse(c, 830, 420, 120, 120); fill_stroke(c, hexc("#4aa3ff"), 6)          # Earth
    for (dx, dy, r) in ((-30, -20, 40), (40, 30, 30), (-10, 60, 22)):
        ellipse(c, 830 + dx, 420 + dy, r, r * 0.7); c.set_source_rgba(*hexc("#5bd98a")[:3], 1); c.fill()
    c.move_to(0, 1230); c.curve_to(300, 1190, 700, 1260, W, 1210); c.line_to(W, H); c.line_to(0, H); c.close_path()
    fill_stroke(c, hexc("#c8c8d6"), 6)
    for (cx, cy, r) in ((180, 1400, 60), (620, 1330, 40), (880, 1500, 70), (400, 1700, 50)):
        ellipse(c, cx, cy, r, r * 0.4); fill_stroke(c, hexc("#a9a9bd"), 4)


def queen(c, x, y, s, t, st):
    """A cartoon Egyptian queen: black bob with bangs, gold headband, teal-and-gold collar."""
    c.save(); c.translate(x, y); c.scale(s, s)
    # dress
    c.move_to(-120, 80); c.curve_to(-150, 220, -140, 330, -110, 360); c.line_to(110, 360); c.curve_to(140, 330, 150, 220, 120, 80); c.close_path()
    fill_stroke(c, (1, 1, 1, 1), 7)
    ellipse(c, 0, 90, 150, 60); fill_stroke(c, TEAL, 6)                           # collar
    for k in range(9):
        a = math.pi * (0.1 + 0.8 * k / 8); ellipse(c, -150 * math.cos(a) * 0.8, 90 + 40 * math.sin(a), 12, 12); fill_stroke(c, GOLD, 3)
    # arm (selfie or wave)
    arm = st.get("arm", 0)
    c.save(); c.translate(110, 120); c.rotate(-1.0 - arm)
    rounded(c, 0, -18, 140, 36, 18); fill_stroke(c, SKIN, 6)
    if st.get("camera"):
        rounded(c, 130, -40, 70, 80, 12); fill_stroke(c, hexc("#33384d"), 5); ellipse(c, 165, 0, 18, 18); fill_stroke(c, hexc("#9fd8ff"), 3)
    c.restore()
    # hair back
    c.move_to(-150, 60); c.curve_to(-175, -120, -110, -230, 0, -232); c.curve_to(110, -230, 175, -120, 150, 60); c.close_path()
    fill_stroke(c, HAIR, 7)
    # face
    ellipse(c, 0, -60, 115, 125); fill_stroke(c, SKIN, 7)
    # bangs
    c.move_to(-118, -90); c.curve_to(-110, -190, 110, -190, 118, -90); c.line_to(118, -120); c.curve_to(80, -110, -80, -110, -118, -120)
    c.close_path(); fill_stroke(c, HAIR, 6)
    c.move_to(-118, -115); c.curve_to(-60, -100, 60, -100, 118, -115); c.set_source_rgba(*GOLD[:3], 1); c.set_line_width(14); c.stroke()  # headband
    ellipse(c, 0, -112, 16, 16); fill_stroke(c, TEAL, 4)
    look = st.get("look", (0, 0)); ek = st.get("eye_k", 1.0)
    for ex in (-45, 45):
        eye(c, ex, -55, 30, look, st.get("blink", 0), SKIN, ek)
        c.move_to(ex + (30 if ex > 0 else -30), -55); c.line_to(ex + (55 if ex > 0 else -55), -65)   # winged liner
        c.set_source_rgba(*INK, 1); c.set_line_width(6); c.stroke()
    ba = st.get("brows", 0); brow(c, -45, -98, 38, ba, st.get("brow_lift", 0)); brow(c, 45, -98, 38, -ba, st.get("brow_lift", 0))
    mouth(c, 0, 10, 38, st.get("mouth", "smile"), st.get("open", 0))
    ellipse(c, -78, -10, 18, 10); c.set_source_rgba(1, 0.45, 0.5, 0.45); c.fill()
    ellipse(c, 78, -10, 18, 10); c.set_source_rgba(1, 0.45, 0.5, 0.45); c.fill()
    c.restore()


def astronaut(c, x, y, s, t, st):
    c.save(); c.translate(x, y + math.sin(t * 1.8) * 10); c.scale(s, s)
    rounded(c, -110, 40, 220, 260, 70); fill_stroke(c, hexc("#f4f6fb"), 7)
    rounded(c, -60, 110, 120, 70, 14); fill_stroke(c, hexc("#d3d9e6"), 5)
    for k, col in enumerate(("#ff4d5e", "#4aa3ff", "#ffd23f")):
        ellipse(c, -30 + k * 30, 145, 10, 10); fill_stroke(c, hexc(col), 3)
    c.save(); c.translate(-110, 80); c.rotate(0.6 + st.get("wave", 0) * math.sin(t * 8))
    rounded(c, -130, -26, 130, 52, 26); fill_stroke(c, hexc("#f4f6fb"), 6); c.restore()
    ellipse(c, 0, -40, 125, 115); fill_stroke(c, hexc("#f4f6fb"), 7)
    ellipse(c, 0, -35, 95, 80)
    g = cairo.LinearGradient(-90, -110, 90, 40); g.add_color_stop_rgb(0, *hexc("#2b3a7a")[:3]); g.add_color_stop_rgb(1, *hexc("#0e1636")[:3])
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(*INK, 1); c.set_line_width(6); c.stroke()
    eye(c, -32, -38, 24, st.get("look", (0, 0)), st.get("blink", 0), None); eye(c, 32, -38, 24, st.get("look", (0, 0)), st.get("blink", 0), None)
    mouth(c, 0, 5, 30, st.get("mouth", "smile"))
    c.move_to(-50, -90); c.curve_to(-30, -100, 0, -100, 20, -95); c.set_source_rgba(1, 1, 1, 0.6); c.set_line_width(8); c.stroke()
    c.restore()


def mini_pyramid(c, x, y, s):
    c.move_to(x - 60 * s, y + 40 * s); c.line_to(x, y - 50 * s); c.line_to(x + 60 * s, y + 40 * s); c.close_path(); fill_stroke(c, hexc("#e8b866"), 5)


def mini_rocket(c, x, y, s):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(0, -60); c.curve_to(30, -30, 30, 30, 22, 50); c.line_to(-22, 50); c.curve_to(-30, 30, -30, -30, 0, -60); fill_stroke(c, hexc("#f4f6fb"), 5)
    ellipse(c, 0, -10, 12, 12); fill_stroke(c, hexc("#4aa3ff"), 4)
    c.move_to(-22, 30); c.line_to(-40, 60); c.line_to(-20, 50); fill_stroke(c, hexc("#ff4d5e"), 4)
    c.move_to(22, 30); c.line_to(40, 60); c.line_to(20, 50); fill_stroke(c, hexc("#ff4d5e"), 4)
    c.restore()


def mini_queen(c, x, y, s):
    ellipse(c, x, y, 42 * s, 46 * s); fill_stroke(c, HAIR, 5)
    ellipse(c, x, y + 6 * s, 30 * s, 34 * s); fill_stroke(c, SKIN, 4)
    c.move_to(x - 30 * s, y - 10 * s); c.line_to(x + 30 * s, y - 10 * s); c.set_source_rgba(*GOLD[:3], 1); c.set_line_width(7 * s); c.stroke()


def scene_hook(c, t):
    split = smooth((t - S.st(0) - 0.3) / 0.6)
    # left half desert, right half space
    c.save(); c.rectangle(0, 0, W / 2 + 4, H); c.clip(); desert(c, t); c.restore()
    c.save(); c.rectangle(W / 2, 0, W / 2, H); c.clip(); space(c, t); c.restore()
    c.move_to(W / 2, 0); c.line_to(W / 2, H); c.set_source_rgba(*INK, 1); c.set_line_width(8); c.stroke()
    shock = smooth((t - S.st(2)) / 0.15)
    q_open = S.talking("Q", t)
    queen(c, lerp(540, 290, split), 960, 0.95, t, dict(look=(0.7, 0) if split > 0.5 else (0, 0.3), blink=0 if shock else blink(t, 1),
                                                       eye_k=1 + 0.45 * shock, brows=-0.25 * shock, brow_lift=20 * shock,
                                                       mouth="shock" if shock and q_open < 0.1 else "smile", open=q_open))
    a = smooth((t - S.word(0, 5)) / 0.4)
    if a > 0:
        astronaut(c, 800, 960, 0.85 * ease_out_back((t - S.word(0, 5)) / 0.5), t, dict(look=(-0.7, 0), wave=1.0, blink=blink(t, 2)))
    k = smooth((t - S.word(1, 6)) / 0.4)
    if k > 0:
        rounded(c, 100, 380, 360, 90, 40); fill_stroke(c, hexc("#fff4d6"), 6, alpha=k)
        text(c, "GREAT PYRAMID", 280, 425, 38, hexc("#b36b00"), alpha=k)
    if a > 0:
        rounded(c, 620, 380, 360, 90, 40); fill_stroke(c, hexc("#e2e8ff"), 6, alpha=a)
        text(c, "MOON LANDING", 800, 425, 38, hexc("#2b3a7a"), alpha=a)


def scene_why(c, t):
    desert(c, t)
    c.set_source_rgba(0.05, 0.05, 0.15, 0.35); c.paint()
    t0, t1, t2 = S.st(3), S.st(4), S.st(5)
    # timeline: 2560 BC ..... 30 BC ..... 1969 AD, to scale (4529 years over 820 px)
    X0, X1 = 130, 950; Y = 820
    def xpos(year): return X0 + (year + 2560) / (1969 + 2560) * (X1 - X0)
    grow = smooth((t - t0) / 1.0)
    c.move_to(X0, Y); c.line_to(lerp(X0, X1, grow), Y); c.set_source_rgba(1, 1, 1, 1); c.set_line_width(14); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    marks = [(-2560, "2560 BC", "PYRAMID", t0 + 0.2, mini_pyramid), (-30, "30 BC", "CLEOPATRA", t1 + 0.2, mini_queen), (1969, "1969 AD", "MOON", t2 + 1.0, mini_rocket)]
    for yr, lab, name, tm, icon in marks:
        k = ease_out_back((t - tm) / 0.5)
        if k <= 0: continue
        x = xpos(yr)
        ellipse(c, x, Y, 18 * k, 18 * k); fill_stroke(c, GOLD, 5)
        icon(c, x, Y - 120, k)
        text(c, name, x, Y - 210, 34, (1, 1, 1, 1), stroke=8, alpha=min(1, k))
        text(c, lab, x, Y + 60, 36, hexc("#ffe066"), stroke=8, alpha=min(1, k))
    # gap brackets
    for (a_, b_, txt, tm, col, yy) in ((-2560, -30, "~2,500 YEARS", t1 + 0.9, "#ff9f43", Y + 140), (-30, 1969, "~2,000 YEARS", t2 + 1.6, "#54a0ff", Y + 260)):
        k = smooth((t - tm) / 0.6)
        if k <= 0: continue
        xa, xb = xpos(a_), lerp(xpos(a_), xpos(b_), k)
        c.move_to(xa, yy - 30); c.line_to(xa, yy); c.line_to(xb, yy); c.line_to(xb, yy - 30)
        c.set_source_rgba(*hexc(col)[:3], 1); c.set_line_width(10); c.stroke()
        rounded(c, (xa + xb) / 2 - 150, yy + 20, 300, 64, 32); fill_stroke(c, hexc(col), 5, alpha=k)
        text(c, txt, (xa + xb) / 2, yy + 52, 34, (1, 1, 1, 1), alpha=k)


def scene_twist(c, t):
    desert(c, t)
    tq = S.st(7)
    q_open = S.talking("Q", t)
    flash = pulse(t, tq + 1.2, 0.25)
    queen(c, 330, 1000, 0.95, t, dict(look=(0.7, -0.2), blink=blink(t, 1), arm=0.4 + 0.2 * smooth((t - S.st(6)) / 0.5), camera=True,
                                      mouth="frown" if t > tq and q_open < 0.1 else "smile", open=q_open, brows=0.25 * smooth((t - tq) / 0.3)))
    k = smooth((t - S.word(6, 6)) / 0.4)
    if k > 0:
        rounded(c, 520, 380, 440, 150, 40); fill_stroke(c, hexc("#fff4d6"), 6, alpha=k)
        text(c, "ALREADY", 740, 430, 44, INK, alpha=k); text(c, "ANCIENT!", 740, 490, 52, hexc("#b36b00"), alpha=k)
    if flash > 0:
        c.set_source_rgba(1, 1, 1, 0.8 * flash); c.paint()
    if t > tq + 1.3:
        a = smooth((t - tq - 1.3) / 0.3)
        c.save(); c.translate(760, 860); c.rotate(0.08)
        rounded(c, -150, -170, 300, 340, 14); fill_stroke(c, (1, 1, 1, 1), 6, alpha=a)
        c.save(); c.rectangle(-130, -150, 260, 240); c.clip(); c.translate(-760 * 0.3, -860 * 0.3)
        c.scale(0.3, 0.3); desert(c, t); c.restore()
        text(c, "SO OLD", 0, 130, 40, INK, alpha=a); c.restore()


def scene_end(c, t):
    space(c, t)
    queen(c, 320, 980, 0.9, t, dict(look=(0.6, 0), blink=blink(t, 1), mouth="grin", arm=0.9 + 0.3 * math.sin(t * 6)))
    astronaut(c, 780, 980, 0.85, t, dict(look=(-0.6, 0), wave=1.0, blink=blink(t, 2), mouth="smile"))
    mini_pyramid(c, 540, 1180, 0.9)


def draw(c, t, S_):
    if t < T_WHY: scene_hook(c, t)
    elif t < T_TWIST: scene_why(c, t)
    elif t < T_END: scene_twist(c, t)
    else: scene_end(c, t)


def sfx(S, k):
    k.put(k.whoosh(0.6), S.st(0) + 0.3, 0.25)
    k.put(k.pop(900), S.word(0, 5), 0.3)
    k.put(k.pop(700), S.word(1, 6), 0.3)
    k.put(k.boing(220, 760, 0.5), S.st(2) - 0.05, 0.35)
    k.put(k.slide(400, 900, 1.0), S.st(3), 0.12)
    for tm in (S.st(3) + 0.2, S.st(4) + 0.2, S.st(5) + 1.0): k.put(k.ding(1320), tm, 0.2)
    k.put(k.slide(500, 1000, 0.6), S.st(4) + 0.9, 0.12); k.put(k.slide(500, 900, 0.6), S.st(5) + 1.6, 0.12)
    k.put(k.pop(900), S.word(6, 6), 0.3)
    k.put(k.clicks(0.08, 60), S.st(7) + 1.2, 0.6)            # camera shutter
    k.put(k.sparkle(), S.st(8) + 0.2, 0.2)
    k.put(k.ding(1568), S.st(9) - 0.1, 0.2)
