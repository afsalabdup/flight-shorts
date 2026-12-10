"""Episode: Honey found in ancient Egyptian tombs was still safe to eat."""
import math
import random

import cairo

from ..toon import (INK, H, W, clamp, ease_out_back, ellipse, eye, brow, mouth, fill_stroke, hexc, lerp, pulse, rounded,
                    smooth, sweat, text, text_width, label)

LINES = [
    ("hook",  "N", "Archaeologists found honey in ancient Egyptian tombs.", None, 0.3, 1.0),
    ("hook",  "N", "Thousands of years old... and still safe to eat.", None, 0.35, 0.97),
    ("hook",  "E", "Can I try some?", None, 0.55, 1.0),
    ("why",   "N", "Honey barely has any water in it.", None, 0.3, 1.0),
    ("why",   "N", "So when germs land on it, honey pulls the water right out of them.", None, 0.35, 1.0),
    ("why",   "N", "It's also acidic, and bees add an enzyme that makes hydrogen peroxide.", None, 0.6, 1.0),
    ("twist", "N", "So if you keep a jar sealed, it can last for thousands of years.", None, 0.35, 1.0),
    ("twist", "M", "Hey! That's my honey!", None, 0.6, 1.0),
    ("end",   "N", "Honey: the snack that outlasted the pharaohs.", None, 0.5, 0.97),
    ("end",   "N", "Follow for more facts that sound fake, but are actually real!", None, 0.0, 1.03),
]
VOICES = {"E": ("am_puck", 1.25), "M": ([("bm_george", 0.6), ("am_onyx", 0.4)], 0.92)}
WHO_COLORS = {"E": "#ffb36b", "M": "#e9e2c9"}
HILITE = ["honey", "tombs.", "thousands", "safe", "eat.", "water", "germs", "acidic,", "enzyme", "hydrogen", "peroxide.",
          "sealed,", "honey!", "pharaohs.", "fake,", "real!"]
HOOK = [("THOUSANDS OF YEARS OLD", "#ffffff"), ("...AND STILL EDIBLE?!", "#ffe066")]
HOOK_UNTIL = 1.8
S = None
T_WHY = T_TWIST = T_END = 0
HONEY = hexc("#ffb81c"); HONEY_D = hexc("#e08a00"); FUR = hexc("#f4a65a"); FUR_D = hexc("#d9823a")
SAND = hexc("#e9c27d"); STONE = hexc("#c99a5b"); STONE_D = hexc("#9c6f3c")


def setup(script):
    global S, T_WHY, T_TWIST, T_END
    S = script; T_WHY, T_TWIST, T_END = S.st(3) - 0.35, S.st(6) - 0.35, S.st(8) - 0.35


def transitions(S): return [S.st(3) - 0.35, S.st(6) - 0.35, S.st(8) - 0.35]


def blink(t, seed): return pulse((t + seed * 1.37) % 3.7, 3.45, 0.22)


# ---------------------------------------------------------------- sets
_r = random.Random(4)
GLYPHS = [(_r.uniform(60, W - 60), _r.uniform(330, 1150), _r.choice("eyebirdwavesunreed"), _r.uniform(0.7, 1.2)) for _ in range(22)]
DUST = [(_r.uniform(0, W), _r.uniform(0, 1400), _r.uniform(2, 5), _r.uniform(0, 6)) for _ in range(50)]


def glyph(c, x, y, kind, s, a):
    c.save(); c.translate(x, y); c.scale(s, s); c.set_source_rgba(*STONE_D[:3], a); c.set_line_width(6); c.set_line_cap(cairo.LINE_CAP_ROUND)
    if kind == "e":     # eye
        c.move_to(-30, 0); c.curve_to(-10, -18, 10, -18, 30, 0); c.curve_to(10, 18, -10, 18, -30, 0); c.stroke()
        ellipse(c, 0, 0, 7, 7); c.fill()
    elif kind == "b":   # bird
        ellipse(c, 0, 0, 18, 12); c.stroke(); c.move_to(14, -6); c.line_to(28, -14); c.stroke(); c.move_to(-4, 12); c.line_to(-8, 30); c.stroke()
    elif kind == "w":   # waves
        for k in range(2):
            c.move_to(-30, k * 16)
            for i in range(6): c.line_to(-30 + (i + 1) * 10, k * 16 + (-6 if i % 2 == 0 else 6))
            c.stroke()
    elif kind == "s":   # sun disc
        ellipse(c, 0, 0, 18, 18); c.stroke(); c.move_to(-30, 22); c.line_to(30, 22); c.stroke()
    else:               # reed
        c.move_to(0, 30); c.line_to(0, -25); c.stroke(); ellipse(c, 0, -30, 8, 12); c.stroke()
    c.restore()


def tomb(c, t, light=1.0):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *hexc("#7a4f2a")[:3]); g.add_color_stop_rgb(0.6, *hexc("#b98447")[:3]); g.add_color_stop_rgb(1, *hexc("#5e3b1e")[:3])
    c.set_source(g); c.paint()
    # stone blocks
    c.set_source_rgba(*STONE_D[:3], 0.45); c.set_line_width(4)
    for row in range(14):
        y = 280 + row * 80
        c.move_to(0, y); c.line_to(W, y); c.stroke()
        off = 0 if row % 2 else 90
        for x in range(off, W, 180):
            c.move_to(x, y); c.line_to(x, y + 80); c.stroke()
    for (x, y, k, s) in GLYPHS: glyph(c, x, y, k, s, 0.55)
    # floor
    c.move_to(0, 1290); c.curve_to(400, 1270, 700, 1300, W, 1280); c.line_to(W, H); c.line_to(0, H); c.close_path()
    g2 = cairo.LinearGradient(0, 1280, 0, H); g2.add_color_stop_rgb(0, *SAND[:3]); g2.add_color_stop_rgb(1, *hexc("#c9a160")[:3])
    c.set_source(g2); c.fill_preserve(); c.set_source_rgba(*INK, 1); c.set_line_width(6); c.stroke()
    # torch glow + flicker
    fl = 0.85 + 0.15 * math.sin(t * 13) * math.sin(t * 7.3)
    rg = cairo.RadialGradient(540, 760, 50, 540, 760, 900)
    rg.add_color_stop_rgba(0, 1, 0.85, 0.5, 0.35 * fl * light); rg.add_color_stop_rgba(1, 0.1, 0.05, 0.0, 0.55)
    c.set_source(rg); c.paint()
    for (x, y, r, ph) in DUST:
        ellipse(c, (x + t * 8) % W, (y + math.sin(t + ph) * 20) % 1400, r, r); c.set_source_rgba(1, 0.9, 0.6, 0.35); c.fill()


def honey_world(c, t):
    g = cairo.RadialGradient(540, 760, 80, 540, 760, 1300)
    g.add_color_stop_rgb(0, *hexc("#ffd75e")[:3]); g.add_color_stop_rgb(1, *hexc("#e69200")[:3])
    c.set_source(g); c.paint()
    r = random.Random(9)
    for i in range(30):   # slow golden bubbles
        x = r.uniform(0, W); y = (r.uniform(0, H) - t * r.uniform(10, 30)) % H; rad = r.uniform(8, 30)
        ellipse(c, x, y, rad, rad); c.set_source_rgba(1, 1, 0.85, 0.25); c.fill_preserve(); c.set_source_rgba(1, 1, 1, 0.5); c.set_line_width(2); c.stroke()
    for i in range(7):    # honeycomb hexes in the background
        cx, cy = 140 + (i % 4) * 280 + (140 if i >= 4 else 0), 380 + (i // 4) * 900
        c.save(); c.translate(cx, cy)
        for k in range(6):
            a = math.pi / 3 * k; c.line_to(110 * math.cos(a), 110 * math.sin(a))
        c.close_path(); c.set_source_rgba(1, 0.95, 0.7, 0.18); c.set_line_width(10); c.stroke(); c.restore()


# ---------------------------------------------------------------- characters
def explorer(c, x, y, s, t, st):
    """Round hamster explorer with a pith helmet and a flashlight."""
    c.save(); c.translate(x, y); c.scale(s, s)
    jump = st.get("jump", 0); c.translate(0, -jump * 160)
    # feet
    for fx in (-55, 55):
        ellipse(c, fx, 150, 44, 22); fill_stroke(c, FUR_D, 6)
    # body
    ellipse(c, 0, 40, 150, 140)
    g = cairo.LinearGradient(0, -100, 0, 180); g.add_color_stop_rgb(0, *FUR[:3]); g.add_color_stop_rgb(1, *FUR_D[:3])
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(*INK, 1); c.set_line_width(7); c.stroke()
    ellipse(c, 0, 75, 92, 82); fill_stroke(c, hexc("#ffe2bf"), 0)
    # ears
    for ex in (-95, 95):
        ellipse(c, ex, -85, 32, 30); fill_stroke(c, FUR, 6); ellipse(c, ex, -85, 16, 15); fill_stroke(c, hexc("#ff9fb0"), 0)
    # explorer vest strap
    c.move_to(-110, -20); c.line_to(90, 150); c.set_source_rgba(*hexc("#6b4b2a")[:3], 1); c.set_line_width(18); c.stroke()
    # face
    look = st.get("look", (0, 0)); ek = st.get("eye_k", 1.0)
    eye(c, -45, -10, 34, look, st.get("blink", 0), FUR, ek); eye(c, 45, -10, 34, look, st.get("blink", 0), FUR, ek)
    ba = st.get("brows", 0); brow(c, -46, -62, 40, ba, st.get("brow_lift", 0)); brow(c, 46, -62, 40, -ba, st.get("brow_lift", 0))
    ellipse(c, 0, 30, 14, 10); fill_stroke(c, hexc("#ff7a8a"), 4)
    mouth(c, 0, 52, 40, st.get("mouth", "smile"), st.get("open", 0))
    ellipse(c, -88, 35, 20, 11); c.set_source_rgba(1, 0.5, 0.55, 0.5); c.fill()
    ellipse(c, 88, 35, 20, 11); c.set_source_rgba(1, 0.5, 0.55, 0.5); c.fill()
    # arm holding item
    arm = st.get("arm", 0.0)
    c.save(); c.translate(120, 50); c.rotate(-0.6 - arm)
    rounded(c, 0, -22, 90, 44, 22); fill_stroke(c, FUR, 6)
    if st.get("spoon"):
        c.move_to(90, 0); c.line_to(150, -10); c.set_source_rgba(0.85, 0.85, 0.9, 1); c.set_line_width(10); c.stroke()
        ellipse(c, 165, -12, 22, 14); fill_stroke(c, HONEY, 5)
    c.restore()
    # pith helmet
    hat = st.get("hat_off", 0)
    c.save(); c.translate(0, -120 - hat * 260); c.rotate(hat * 1.2)
    ellipse(c, 0, 18, 150, 30); fill_stroke(c, hexc("#e8d7a8"), 6)
    c.move_to(-100, 18); c.curve_to(-100, -95, 100, -95, 100, 18); c.close_path(); fill_stroke(c, hexc("#f2e3b8"), 6)
    c.move_to(-98, 2); c.line_to(98, 2); c.set_source_rgba(*hexc("#7a5a32")[:3], 1); c.set_line_width(14); c.stroke()
    c.restore()
    if st.get("sweat"):
        sweat(c, -150, -40 + (t * 60) % 30, 16)
    c.restore()


def jar(c, x, y, s, glow=0.0, open_=0.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    if glow > 0:
        rg = cairo.RadialGradient(0, 0, 20, 0, 0, 320); rg.add_color_stop_rgba(0, 1, 0.85, 0.3, 0.6 * glow); rg.add_color_stop_rgba(1, 1, 0.8, 0.2, 0)
        c.set_source(rg); c.arc(0, 0, 320, 0, 2 * math.pi); c.fill()
    c.move_to(-90, -80); c.curve_to(-140, -20, -130, 120, -80, 140); c.line_to(80, 140); c.curve_to(130, 120, 140, -20, 90, -80); c.close_path()
    fill_stroke(c, hexc("#d9a066"), 7)                              # clay pot
    c.save(); c.move_to(-90, -80); c.curve_to(-140, -20, -130, 120, -80, 140); c.line_to(80, 140); c.curve_to(130, 120, 140, -20, 90, -80); c.close_path(); c.clip()
    c.rectangle(-150, -10, 300, 40); c.set_source_rgba(*hexc("#8c5a2b")[:3], 0.8); c.fill()
    for k in range(5):
        ellipse(c, -80 + k * 40, 10, 8, 8); c.set_source_rgba(*hexc("#f2d3a2")[:3], 1); c.fill()
    c.restore()
    rounded(c, -95, -110, 190, 34, 12); fill_stroke(c, hexc("#b77d45"), 6)   # rim
    if open_ > 0:
        ellipse(c, 0, -95, 85, 16); fill_stroke(c, HONEY, 5)
        c.save(); c.translate(130 * open_, -150 - 60 * open_); c.rotate(0.8 * open_)
        ellipse(c, 0, 0, 100, 22); fill_stroke(c, hexc("#a86f3b"), 6); c.restore()
    else:
        ellipse(c, 0, -112, 100, 22); fill_stroke(c, hexc("#a86f3b"), 6)
    c.restore()


def mummy(c, x, y, s, t, st):
    c.save(); c.translate(x, y); c.scale(s, s)
    rise = st.get("rise", 0)
    # sarcophagus
    rounded(c, -190, -40, 380, 260, 40); fill_stroke(c, hexc("#2f6fb3"), 7)
    for k in range(6):
        c.move_to(-170, -10 + k * 40); c.line_to(170, -10 + k * 40); c.set_source_rgba(*hexc("#f5c542")[:3], 0.9); c.set_line_width(8); c.stroke()
    # mummy body rising out
    c.save(); c.rectangle(-300, -900, 600, 900 - 30); c.clip()
    c.translate(0, 120 - 330 * rise)
    rounded(c, -110, -150, 220, 280, 100); fill_stroke(c, hexc("#efe8d2"), 7)
    for k in range(9):
        y0 = -130 + k * 30
        c.move_to(-105, y0 + (8 if k % 2 else 0)); c.line_to(105, y0 + (0 if k % 2 else 10)); c.set_source_rgba(*hexc("#c9bf9d")[:3], 1); c.set_line_width(5); c.stroke()
    c.rectangle(-80, -60, 160, 50); c.set_source_rgba(0.12, 0.08, 0.06, 1); c.fill()   # eye slot
    look = st.get("look", (0, 0))
    eye(c, -35, -35, 24, look, 0, None, st.get("eye_k", 1.0)); eye(c, 35, -35, 24, look, 0, None, st.get("eye_k", 1.0))
    ba = st.get("brows", 0.35); brow(c, -36, -70, 34, ba); brow(c, 36, -70, 34, -ba)
    mouth(c, 0, 40, 46, st.get("mouth", "frown"), st.get("open", 0))
    # arm pointing
    c.save(); c.translate(100, 30); c.rotate(-0.3 - 0.5 * st.get("point", 0))
    rounded(c, 0, -20, 150, 40, 20); fill_stroke(c, hexc("#efe8d2"), 6); c.restore()
    c.restore()
    c.restore()


def germ(c, x, y, s, t, dry=0.0, seed=0):
    c.save(); c.translate(x, y); c.scale(s * (1 - 0.45 * dry), s * (1 - 0.45 * dry))
    n = 12; c.new_path()
    for k in range(n * 2 + 1):
        a = math.pi * k / n + t * 0.8 + seed
        r = (70 if k % 2 == 0 else 52) + 6 * math.sin(t * 5 + k + seed) - 10 * dry * (k % 3 == 0)
        c.line_to(r * math.cos(a), r * math.sin(a))
    c.close_path()
    col = (lerp(0.45, 0.62, dry), lerp(0.85, 0.62, dry), lerp(0.35, 0.4, dry), 1)
    fill_stroke(c, col, 6)
    eye(c, -18, -6, 16 * (1 + 0.3 * dry), (0, 0.2), 0, None); eye(c, 18, -6, 16 * (1 + 0.3 * dry), (0, 0.2), 0, None)
    mouth(c, 0, 26, 22, "wavy" if dry > 0.3 else "grin")
    if dry > 0.2:
        for k in range(3):
            sweat(c, -60 + k * 60, -90 - (t * 120 + k * 30) % 80, 10, clamp(dry * 1.5))
    c.restore()


def bee(c, x, y, s, t):
    c.save(); c.translate(x + math.sin(t * 3) * 30, y + math.sin(t * 5) * 20); c.scale(s, s)
    for side in (-1, 1):
        c.save(); c.rotate(side * (0.4 + 0.25 * math.sin(t * 60)))
        ellipse(c, side * 20, -55, 30, 45); fill_stroke(c, (0.9, 0.97, 1, 0.8), 4); c.restore()
    ellipse(c, 0, 0, 70, 55); fill_stroke(c, hexc("#ffd23f"), 6)
    c.save(); ellipse(c, 0, 0, 70, 55); c.clip()
    for k in (-25, 15): c.rectangle(k, -60, 18, 120); c.set_source_rgba(*INK, 1); c.fill()
    c.restore(); ellipse(c, 0, 0, 70, 55); c.set_source_rgba(*INK, 1); c.set_line_width(6); c.stroke()
    eye(c, 42, -10, 16, (0.5, 0), 0, None); mouth(c, 52, 18, 18, "smile")
    c.move_to(-70, 0); c.line_to(-90, 0); c.set_source_rgba(*INK, 1); c.set_line_width(6); c.stroke()
    c.restore()


# ---------------------------------------------------------------- scenes
def scene_hook(c, t):
    tomb(c, t)
    o = smooth((t - S.st(0) - 0.6) / 0.5)
    jar(c, 690, 1080, 1.0, glow=smooth((t - S.word(1, 3)) / 0.5), open_=o)
    e_open = S.talking("E", t)
    st = dict(look=(0.6, 0.2), blink=blink(t, 1), mouth="grin" if t > S.st(1) else "smile", open=e_open,
              eye_k=1 + 0.25 * smooth((t - S.word(1, 3)) / 0.3), brows=-0.1, arm=0.3 * pulse(t, S.st(2), 0.8), spoon=t > S.st(2))
    explorer(c, 320, 1060, 1.05, t, st)
    k = smooth((t - S.word(1, 2)) / 0.4)
    if k > 0:
        rounded(c, 520, 420, 420, 170, 34); fill_stroke(c, hexc("#fff4d6"), 6, alpha=k)
        text(c, "THOUSANDS", 730, 475, 50, hexc("#c26a00"), alpha=k); text(c, "of years old", 730, 535, 42, INK, alpha=k)
    for i in range(6):   # sparkles over the jar
        u = (t * 0.8 + i / 6) % 1
        if t > S.word(1, 3):
            sx, sy = 690 + 140 * math.cos(i * 1.1 + t), 900 - 160 * u
            c.save(); c.translate(sx, sy); c.rotate(t * 2 + i)
            for _ in range(4): c.move_to(0, 0); c.line_to(0, 20 * (1 - u)); c.rotate(math.pi / 2)
            c.set_source_rgba(1, 1, 0.8, 1 - u); c.set_line_width(5); c.stroke(); c.restore()


def scene_why(c, t):
    honey_world(c, t)
    t1, t2 = S.st(4), S.st(5)
    # water meter
    a = smooth((t - S.st(3) - 0.2) / 0.4)
    rounded(c, 110, 300, 400, 150, 30); fill_stroke(c, hexc("#fff6dd"), 6, alpha=a)
    text(c, "WATER IN HONEY", 310, 345, 34, INK, alpha=a)
    rounded(c, 140, 380, 340, 40, 20); fill_stroke(c, (1, 1, 1, 1), 4, alpha=a)
    fillw = 340 * 0.18 * smooth((t - S.st(3) - 0.5) / 0.8)
    if fillw > 4: rounded(c, 140, 380, fillw, 40, 20); fill_stroke(c, hexc("#4aa8ff"), 0, alpha=a)
    text(c, "~17%", 440, 400, 32, hexc("#2a78d6"), anchor="mm", alpha=a)
    # germs land and dry out
    for i, (gx, delay) in enumerate(((270, 0.0), (540, 0.25), (810, 0.5))):
        land = smooth((t - t1 - delay) / 0.5)
        if land <= 0: continue
        gy = lerp(300, 900 + 40 * (i % 2), land)
        dry = smooth((t - t1 - 1.6 - delay) / 1.2)
        germ(c, gx, gy, 0.95, t, dry, i)
    # acidity + bee + H2O2
    k = smooth((t - t2) / 0.4)
    if k > 0:
        bee(c, 300, 1150, 1.0 * ease_out_back((t - t2) / 0.5), t)
        rounded(c, 560, 1080, 360, 70, 35); fill_stroke(c, hexc("#ffe0e0"), 5, alpha=k)
        text(c, "ACIDIC · pH ~4", 740, 1115, 36, INK, alpha=k)
        k2 = smooth((t - S.word(5, 8)) / 0.4)
        rounded(c, 560, 1170, 360, 70, 35); fill_stroke(c, hexc("#dff4ff"), 5, alpha=k2)
        text(c, "HYDROGEN PEROXIDE", 740, 1205, 30, hexc("#1b6fd1"), alpha=k2)


def scene_twist(c, t):
    tomb(c, t, 0.9)
    tm = S.st(7)
    rise = smooth((t - tm + 0.6) / 0.6)
    mummy(c, 780, 1080, 0.95, t, dict(rise=rise, open=S.talking("M", t), mouth="open" if S.talking("M", t) > 0.1 else "frown",
                                       point=smooth((t - tm) / 0.4), look=(-0.7, 0), eye_k=1.1))
    jump = pulse(t, tm, 0.55)
    st = dict(look=(0.7, 0) if t < tm - 0.5 else (0.8, -0.2), blink=blink(t, 1), mouth="shock" if t > tm else "grin",
              eye_k=1 + 0.6 * smooth((t - tm) / 0.2), brows=-0.3 * smooth((t - tm) / 0.2), brow_lift=25 * smooth((t - tm) / 0.2),
              jump=jump, hat_off=smooth((t - tm) / 0.5) * (1 - smooth((t - tm - 1.2) / 0.5)), spoon=True,
              arm=0.6 * smooth((t - S.st(6) - 0.5) / 0.6), sweat=t > tm)
    jar(c, 520, 1150, 0.7, open_=1)
    explorer(c, 280, 1060, 1.0, t, st)
    k = smooth((t - S.word(6, 6)) / 0.4) * (1 - smooth((t - tm + 0.4) / 0.3))
    if k > 0:
        rounded(c, 140, 380, 800, 120, 40); fill_stroke(c, hexc("#fff4d6"), 6, alpha=k)
        text(c, "SEALED JAR = LASTS FOR AGES", 540, 440, 42, hexc("#c26a00"), alpha=k)
    if t > tm:
        text(c, "!!", 300, 700 - 160 * jump, 120, hexc("#ffe066"), stroke=12, alpha=1 - smooth((t - tm - 1.5) / 0.3))


def scene_end(c, t):
    tomb(c, t)
    # mummy and explorer sharing honey toast
    mummy(c, 760, 1110, 0.85, t, dict(rise=1, mouth="grin", look=(-0.6, 0.1), brows=-0.1))
    explorer(c, 300, 1070, 0.95, t, dict(look=(0.6, 0), blink=blink(t, 1), mouth="grin", spoon=True, arm=0.2))
    rounded(c, 470, 1000, 150, 110, 30); fill_stroke(c, hexc("#e9a856"), 6)       # toast
    rounded(c, 485, 1015, 120, 80, 24); fill_stroke(c, HONEY, 0)
    bee(c, 540, 560, 0.9, t)


def draw(c, t, S_):
    if t < T_WHY: scene_hook(c, t)
    elif t < T_TWIST: scene_why(c, t)
    elif t < T_END: scene_twist(c, t)
    else: scene_end(c, t)


def sfx(S, k):
    k.put(k.creak(1.0), S.st(0) + 0.4, 0.25)                     # lid scraping open
    k.put(k.sparkle(), S.word(1, 3), 0.25)
    k.put(k.pop(800), S.word(1, 2), 0.3)
    k.put(k.boing(300, 600, 0.3), S.st(2) - 0.1, 0.2)
    k.put(k.slide(900, 1300, 0.6), S.st(3) + 0.5, 0.12)          # meter fills
    for i, d in enumerate((0.0, 0.25, 0.5)):
        k.put(k.slide(1200, 500, 0.4), S.st(4) + d, 0.15)        # germs fall
        k.put(k.slide(700, 200, 0.6), S.st(4) + 1.6 + d, 0.12)   # and shrivel
    k.put(k.buzz(1.6), S.st(5), 0.12)
    k.put(k.ding(1400), S.word(5, 8), 0.2)
    k.put(k.pop(900), S.word(6, 6), 0.3)
    k.put(k.creak(0.8), S.st(7) - 0.6, 0.3)
    k.put(k.boing(200, 800, 0.5), S.st(7), 0.35)
    k.put(k.sparkle(), S.st(8) + 0.2, 0.2)
    k.put(k.ding(1568), S.st(9) - 0.1, 0.2)
