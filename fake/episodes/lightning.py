"""Episode: lightning heats the air to about 30,000 C, around five times hotter than the surface of the Sun."""
import math
import random

from ..toon import (H, INK, W, brow, card, clamp, ease_out_back, ellipse, eye, fill_stroke, ground, hexc, lerp, mouth, pulse,
                    puffs, rounded, smooth, text, vgrad)

LINES = [
    ("hook",  "N", "Lightning can be five times hotter than the surface of the Sun.", "Lightning can be 5 times hotter than the surface of the Sun.", 0.25, 1.0),
    ("hook",  "N", "It can heat the air to about thirty thousand degrees Celsius!", "It can heat the air to about 30,000 degrees Celsius!", 0.35, 1.0),
    ("hook",  "U", "Hey! Being hot is MY job!", None, 0.6, 1.0),
    ("why",   "N", "It's real! The Sun's surface is only about five and a half thousand degrees.", "It's real! The Sun's surface is only about 5,500 degrees.", 0.35, 1.0),
    ("why",   "N", "A lightning bolt pushes a huge burst of electricity through a thin path of air.", None, 0.3, 1.0),
    ("why",   "N", "That air heats up so fast that it blasts outward. And that... is thunder!", None, 0.7, 1.0),
    ("twist", "N", "So count the seconds from flash to boom. Every three is about one kilometer.", "So count the seconds from flash to boom. Every 3 is about 1 kilometer.", 0.7, 1.0),
    ("twist", "K", "One... Nope! I'm going inside!", None, 0.7, 1.0),
    ("end",   "N", "But deep in its core, the Sun hits fifteen million degrees. So the Sun still wins!", "But deep in its core, the Sun hits 15 million degrees. So the Sun still wins!", 0.5, 1.0),
    ("end",   "N", "Follow for more facts that sound fake, but are actually real!", None, 0.0, 1.03),
]
VOICES = {"U": ([("am_onyx", 0.5), ("am_puck", 0.5)], 1.05), "K": ("af_bella", 1.25)}
WHO_COLORS = {"U": "#ffc04d", "K": "#ffb3d1"}
HILITE = ["lightning", "hotter", "times", "degrees", "thousand", "million", "my", "job!", "real!", "electricity", "blasts", "thunder!", "seconds", "kilometer.", "nope!", "core,", "wins!", "fake,"]
HOOK = [("5x HOTTER THAN", "#ffffff"), ("THE SUN'S SURFACE?!", "#ffe066")]
HOOK_UNTIL = 2.6
S = None
T_WHY = T_TWIST = T_END = 0
BOLT = hexc("#ffe14d"); SUNC = hexc("#ffb327"); CAT = hexc("#ff9f5a"); CAT_D = hexc("#e27c35")


def setup(script):
    global S, T_WHY, T_TWIST, T_END
    S = script; T_WHY, T_TWIST, T_END = S.st(3) - 0.35, S.st(6) - 0.35, S.st(8) - 0.35


def transitions(S): return [S.st(3) - 0.35, S.st(6) - 0.35, S.st(8) - 0.35]


def blink(t, seed): return pulse((t + seed * 1.37) % 3.7, 3.45, 0.22)


# ---------------------------------------------------------------- set and characters
_r = random.Random(11)
RAIN = [(_r.uniform(-100, W + 100), _r.random(), _r.uniform(0.9, 1.4)) for _ in range(70)]
CLOUDS = [(x, _r.uniform(250, 330), _r.uniform(130, 200), _r.uniform(70, 110)) for x in range(-40, W + 120, 120)]


def storm(c, t, rain=True, hill=True):
    vgrad(c, [(0, "#1d2350"), (0.6, "#4a4f94"), (1, "#4a4f94")])
    puffs(c, [(x + 10 * math.sin(t * 0.7 + i), y - 60, rx, ry) for i, (x, y, rx, ry) in enumerate(CLOUDS)], hexc("#5b628f"), 6)
    c.rectangle(0, 0, W, 250); c.set_source_rgba(*hexc("#5b628f")[:3], 1); c.fill()
    if hill:
        ellipse(c, 850, 1330, 480, 170); fill_stroke(c, hexc("#2f5f57"), 6); ground(c, 1270, "#3f7f63", "#1f4a43")
    if rain:
        for x, p, v in RAIN:
            y = ((p + t * v) % 1) * (H + 100) - 50; c.move_to(x - y * 0.08, y); c.line_to(x - y * 0.08 - 6, y + 50)
        c.set_source_rgba(0.75, 0.88, 1, 0.45); c.set_line_width(5); c.set_line_cap(1); c.stroke()


PTS = [(40, -210), (-105, 25), (-15, 25), (-50, 215), (110, -45), (15, -45), (85, -210)]


def bolt(c, x, y, s, t, st):
    """Zippy lightning-bolt character."""
    c.save(); c.translate(x + 3 * math.sin(t * 40), y + 8 * math.sin(t * 3)); c.rotate(0.05 * math.sin(t * 5)); c.scale(s, s)
    c.set_line_join(1)
    for w, a in ((110, 0.10), (72, 0.13), (40, 0.2)):   # glow
        for p in PTS: c.line_to(*p)
        c.close_path(); c.set_source_rgba(1, 0.95, 0.5, a * (0.8 + 0.2 * math.sin(t * 25))); c.set_line_width(w); c.stroke()
    for p in PTS: c.line_to(*p)
    c.close_path(); fill_stroke(c, BOLT, 9)
    look = st.get("look", (0, 0)); ek = st.get("eye_k", 1)
    eye(c, -12, -70, 34, look, st.get("blink", 0), BOLT, ek); eye(c, 58, -76, 34, look, st.get("blink", 0), BOLT, ek)
    b = st.get("brows", 0.15); brow(c, -14, -124, 42, b); brow(c, 60, -130, 42, -b)
    mouth(c, 18, -18, 44, st.get("mouth", "grin"), st.get("open", 0))
    c.restore()


def sun(c, x, y, s, t, st):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.save(); c.rotate(t * 0.35)
    for i in range(12):
        c.save(); c.rotate(i * math.pi / 6); L = 232 + 12 * math.sin(t * 5 + i)
        c.move_to(-34, -160); c.line_to(0, -L); c.line_to(34, -160); c.close_path(); fill_stroke(c, hexc("#ff8c1a"), 6); c.restore()
    c.restore()
    ellipse(c, 0, 0, 165, 165); fill_stroke(c, SUNC, 8)
    ellipse(c, -55, -95, 50, 24); c.set_source_rgba(1, 1, 1, 0.4); c.fill()
    if st.get("core", 0) > 0:   # cutaway: glowing core
        g = st["core"] * (1 + 0.05 * math.sin(t * 9))
        for r, col in ((120, "#ffd84d"), (88, "#fff19c"), (54, "#ffffff")): ellipse(c, 0, 0, r * g + 0.01, r * g + 0.01); fill_stroke(c, hexc(col), 0)
    look = st.get("look", (0, 0)); ek = st.get("eye_k", 1)
    eye(c, -54, -22, 40, look, st.get("blink", 0), SUNC, ek); eye(c, 54, -22, 40, look, st.get("blink", 0), SUNC, ek)
    b = st.get("brows", 0); brow(c, -56, -82, 50, b); brow(c, 56, -82, 50, -b)
    for d in (-1, 1): ellipse(c, d * 108, 28, 24, 14); c.set_source_rgba(1, 0.3, 0.2, 0.4); c.fill()
    mouth(c, 0, 46, 56, st.get("mouth", "smile"), st.get("open", 0))
    c.restore()


def cat(c, x, y, s, t, st):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(110, 120); c.curve_to(220, 110, 210, 0, 170 + 14 * math.sin(t * 4), -30); c.set_line_cap(1)
    p = c.copy_path(); c.set_source_rgba(*INK, 1); c.set_line_width(46); c.stroke(); c.append_path(p); c.set_source_rgba(*CAT_D[:3], 1); c.set_line_width(32); c.stroke()
    ellipse(c, 0, 80, 125, 110); fill_stroke(c, CAT, 7); ellipse(c, 0, 105, 70, 70); fill_stroke(c, hexc("#ffe3c7"), 0)
    for d in (-1, 1):
        ellipse(c, d * 55, 180, 42, 22); fill_stroke(c, CAT, 6)
        c.move_to(d * 122, -90); c.line_to(d * 112, -215); c.line_to(d * 32, -160); c.close_path(); fill_stroke(c, CAT, 7)
        c.move_to(d * 104, -120); c.line_to(d * 100, -184); c.line_to(d * 54, -150); c.close_path(); fill_stroke(c, hexc("#ffb3c1"), 0)
    ellipse(c, 0, -65, 140, 115); fill_stroke(c, CAT, 7)
    for dx in (-28, 0, 28): c.move_to(dx, -172); c.line_to(dx * 0.8, -136)
    c.set_source_rgba(*CAT_D[:3], 1); c.set_line_width(12); c.stroke()
    look = st.get("look", (0, 0)); ek = st.get("eye_k", 1)
    eye(c, -52, -70, 36, look, st.get("blink", 0), CAT, ek); eye(c, 52, -70, 36, look, st.get("blink", 0), CAT, ek)
    b = st.get("brows", 0); brow(c, -52, -126, 40, b); brow(c, 52, -126, 40, -b)
    c.move_to(-11, -34); c.line_to(11, -34); c.line_to(0, -22); c.close_path(); fill_stroke(c, hexc("#ff6f91"), 4)
    for d in (-1, 1):
        for dy in (-8, 8): c.move_to(d * 84, -24 + dy); c.line_to(d * 160, -30 + dy * 2.4)
    c.set_source_rgba(*INK, 0.8); c.set_line_width(5); c.stroke()
    mouth(c, 0, -8, 36, st.get("mouth", "smile"), st.get("open", 0))
    c.restore()


def strike(c, x, y0, y1, t, seed, a, width=26):
    """A jagged lightning channel from the clouds to the ground."""
    if a <= 0: return
    r = random.Random(seed); pts = [(x, y0)]; n = 9
    for i in range(1, n): pts.append((x + r.uniform(-70, 70), lerp(y0, y1, i / n)))
    pts.append((x, y1)); c.set_line_join(1); c.set_line_cap(1)
    for w, col, al in ((width * 3.2, "#fff3a0", 0.25), (width, "#ffe14d", 1), (width * 0.45, "#ffffff", 1)):
        for p in pts: c.line_to(*p)
        c.set_source_rgba(*hexc(col)[:3], al * a); c.set_line_width(w); c.stroke()


def flash(c, a):
    if a > 0: c.set_source_rgba(1, 1, 0.92, 0.55 * a); c.paint()


# ---------------------------------------------------------------- scenes
def scene_hook(c, t):
    storm(c, t); t2 = S.st(2)
    inn = smooth((t - t2 + 0.3) / 0.4); sp = S.talking("U", t)
    bolt(c, lerp(540, 330, inn), 900, lerp(1.45, 1.1, inn), t, dict(blink=blink(t, 1), look=(0.8, 0) if inn > 0.5 else (0, 0), mouth="grin"))
    if inn > 0: sun(c, lerp(1400, 780, ease_out_back(inn)), 900, 0.92, t, dict(look=(-0.8, 0), brows=0.35, open=sp, mouth="frown"))
    card(c, 540, 470, [("30,000 °C", 100, "#d9480f")], smooth((t - S.word(1, 7)) / 0.3))
    flash(c, pulse(t, S.word(1, 7) - 0.05, 0.3))


def scene_why(c, t):
    t3, t4, t5 = S.st(3), S.st(4), S.st(5)
    if t < t4 - 0.15:   # bars to scale: 5,500 vs 30,000
        vgrad(c, [(0, "#2a2f6b"), (1, "#5a4a9c")]); base = 1250; full = 640
        for x, v, col, tm, lab in ((310, 5500, "#ff9f1c", S.word(3, 6), "5,500 °C"), (760, 30000, "#ffe14d", t3 + 0.2, "30,000 °C")):
            g = smooth((t - tm) / 0.7); h = full * v / 30000 * g
            if h > 30: rounded(c, x - 105, base - h, 210, h, 26); fill_stroke(c, hexc(col), 7)
            text(c, lab, x, base + 48, 52, (1, 1, 1, 1), stroke=10, alpha=smooth((t - tm) / 0.3))
        g = smooth((t - S.word(3, 6)) / 0.7)
        sun(c, 310, base - full * 5500 / 30000 * g - 165, 0.62, t, dict(brows=-0.25, mouth="frown", look=(0.7, -0.7), blink=blink(t, 2)))
        g = smooth((t - t3 - 0.2) / 0.7); bolt(c, 750, base - full * g - 130, 0.62, t, dict(blink=blink(t, 1), look=(-0.6, 0.6)))
        text(c, "SURFACE", 310, base - 58, 38, INK, alpha=smooth((t - S.word(3, 6) - 0.5) / 0.3))
        return
    storm(c, t, rain=False)
    a = smooth((t - t4 - 0.2) / 0.15); boom = S.word(5, 8)
    e = clamp((t - boom) / 1.6)
    if t > boom:   # shock rings
        for k in range(3):
            u = clamp((t - boom - 0.22 * k) / 1.1)
            if 0 < u < 1: ellipse(c, 540, 850, 60 + 620 * u, 60 + 620 * u); c.set_source_rgba(1, 1, 1, 0.8 * (1 - u)); c.set_line_width(26 * (1 - u) + 4); c.stroke()
    hot = smooth((t - t5) / 1.2)
    if hot > 0:   # air around the channel heating up
        for w, col in ((190, "#ff5b2e"), (120, "#ff9f1c")):
            c.move_to(540, 330); c.line_to(540, 1275); c.set_source_rgba(*hexc(col)[:3], 0.35 * hot * (1 - 0.7 * e)); c.set_line_width(w * hot * (1 + e)); c.set_line_cap(1); c.stroke()
    strike(c, 540, 300, 1285, t, int(t * 14), a * (0.75 + 0.25 * math.sin(t * 60)))
    flash(c, pulse(t, t4 + 0.15, 0.4)); flash(c, pulse(t, boom, 0.35))
    card(c, 790, 640, [("electricity", 44, INK)], smooth((t - S.word(4, 7)) / 0.3) * (1 - smooth((t - t5 + 0.1) / 0.3)), fill="#e2e8ff")
    card(c, 270, 900, [("thin path", 44, INK), ("of air", 44, INK)], smooth((t - S.word(4, 11)) / 0.3) * (1 - smooth((t - t5 + 0.1) / 0.3)), fill="#e2e8ff")
    if t > boom:
        kk = ease_out_back((t - boom) / 0.35); sh = 10 * math.sin(t * 70) * (1 - e); c.save(); c.translate(540 + sh, 700); c.scale(kk, kk); c.rotate(-0.08)
        text(c, "BOOM!", 0, 0, 230, hexc("#ffe066"), stroke=26); c.restore()


def scene_twist(c, t):
    storm(c, t); t6, tk = S.st(6), S.st(7)
    fl = t6 + 1.0; run = clamp((t - S.word(7, 1)) / 1.3); sp = S.talking("K", t)
    # house the cat runs into
    c.move_to(610, 850); c.line_to(800, 690); c.line_to(990, 850); c.close_path(); fill_stroke(c, hexc("#c9485b"), 7)
    c.rectangle(640, 850, 320, 420); fill_stroke(c, hexc("#ffe8c2"), 7)
    rounded(c, 715, 1010, 170, 260, 16); fill_stroke(c, hexc("#6b3f2a") if run < 0.95 else hexc("#ffcf5c"), 7)
    a = pulse(t, fl, 0.5); strike(c, 200, 300, 1150, t, 5, 1 if 0 < t - fl < 0.35 else 0, 18); flash(c, a)
    scared = smooth((t - S.word(7, 1)) / 0.15); u = smooth(run)
    if run < 1:
        cat(c, lerp(300, 800, u), 1110 - 60 * abs(math.sin(run * 14)) * (0 < run < 1), lerp(0.95, 0.55, u), t, dict(blink=0 if scared else blink(t, 1), look=(0, -0.5) if t < tk else (0.5, 0),
            eye_k=1 + 0.35 * scared, mouth="smile" if not scared else "shock", open=sp, brows=-0.3 * scared))
    else:
        cat(c, 800, 1175, 0.5, t, dict(eye_k=1.3, mouth="wavy", brows=-0.3, look=(-0.6, -0.4)))
    # count-up: 3 seconds = 1 km
    n = clamp((t - S.word(6, 8)) / 1.5) * 3
    k = smooth((t - S.word(6, 2)) / 0.3)
    card(c, 540, 480, [("FLASH ... BOOM", 58, INK)] if n <= 0 else [(f"{max(1, math.ceil(n))} second{'s' if n > 1 else ''}", 72, "#1b6fd1"), ("= about 1 km away" if n >= 3 else "...", 50, INK)], k, w=600)


def scene_end(c, t):
    vgrad(c, [(0, "#1b1440"), (1, "#5a2a6b")]); r = random.Random(7)
    for i in range(60): ellipse(c, r.uniform(0, W), r.uniform(0, 1880), 3, 3); c.set_source_rgba(1, 1, 1, 0.4 + 0.4 * math.sin(t * 2 + i)); c.fill()
    core = smooth((t - S.word(8, 1)) / 0.7); win = smooth((t - S.word(8, 12)) / 0.3)
    sun(c, 440, 850, 1.45, t, dict(core=core, blink=blink(t, 2), brows=0.15 * (1 - win), mouth="grin", look=(0.5 * (1 - win), 0.2)))
    bolt(c, 880, 1030, 0.62, t, dict(blink=blink(t, 1), look=(-0.8, -0.3), brows=-0.3, mouth="wavy" if core > 0.5 else "grin"))
    card(c, 540, 400, [("CORE: 15,000,000 °C", 66, "#d9480f")], smooth((t - S.word(8, 8)) / 0.35))
    if win > 0:   # crown
        c.save(); c.translate(440, 850 - 250 - 60 * (1 - ease_out_back(win))); c.scale(1.3, 1.3)
        for p in ((-80, 40), (-95, -50), (-42, -5), (0, -72), (42, -5), (95, -50), (80, 40)): c.line_to(*p)
        c.close_path(); fill_stroke(c, hexc("#ffe066"), 6, alpha=win); c.restore()


def draw(c, t, S_):
    if t < T_WHY: scene_hook(c, t)
    elif t < T_TWIST: scene_why(c, t)
    elif t < T_END: scene_twist(c, t)
    else: scene_end(c, t)


def sfx(S, k):
    k.put(k.thunder(1.6), 0.0, 0.3); k.put(k.rain(S.st(3)), 0.0, 0.05)
    k.put(k.thunder(1.4), S.word(1, 7) - 0.05, 0.22); k.put(k.boing(200, 520, 0.4), S.st(2) - 0.3, 0.3)
    k.put(k.slide(300, 1300, 0.7), S.st(3) + 0.2, 0.13); k.put(k.slide(300, 480, 0.5), S.word(3, 6), 0.13)
    k.put(k.buzz(2.4, 120), S.st(4) + 0.2, 0.16); k.put(k.pop(900), S.word(4, 7), 0.25); k.put(k.pop(700), S.word(4, 11), 0.25)
    k.put(k.slide(200, 900, 1.2), S.st(5), 0.1); k.put(k.thunder(2.4), S.word(5, 8), 0.7)
    k.put(k.clicks(0.3, 60), S.st(6) + 1.0, 0.3)
    for i in range(3): k.put(k.beep(0.06, 1000 + 150 * i), S.word(6, 8) + 0.5 * i, 0.2)
    k.put(k.thunder(2.0), S.word(7, 1) - 0.15, 0.4); k.put(k.slide(500, 1400, 0.9), S.word(7, 1) + 0.2, 0.15)
    k.put(k.whoosh(0.7), S.word(8, 1), 0.25); k.put(k.sparkle(), S.word(8, 12), 0.35)
    k.put(k.ding(1568), S.st(9) - 0.1, 0.2)
