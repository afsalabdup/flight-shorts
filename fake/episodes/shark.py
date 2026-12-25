"""Episode: the shark family is older than trees (oldest shark-like scales ~450 million years, first true trees ~385)."""
import math
import random

from ..toon import (INK, W, Sea, brow, card, ease_out_back, ellipse, eye, fill_stroke, ground, hexc, lerp, mouth, pulse,
                    puffs, rounded, smooth, text, vgrad)

LINES = [
    ("hook",  "N", "Sharks are older than trees.", None, 0.25, 0.97),
    ("hook",  "N", "Not one really old tree. All trees. Ever.", None, 0.35, 0.97),
    ("hook",  "H", "Wait... how old am I?", None, 0.6, 1.0),
    ("why",   "N", "It's real! The oldest shark-like scales are about four hundred and fifty million years old.", "It's real! The oldest shark-like scales are about 450 million years old.", 0.3, 1.0),
    ("why",   "N", "The first true trees? About three hundred and eighty-five million.", "The first true trees? About 385 million.", 0.3, 1.0),
    ("why",   "N", "And the first dinosaurs? Only about two hundred and thirty million!", "And the first dinosaurs? Only about 230 million!", 0.6, 1.0),
    ("twist", "N", "The shark family has even survived all five big mass extinctions.", None, 0.35, 1.0),
    ("twist", "R", "Respect, grandpa!", None, 0.7, 1.0),
    ("end",   "N", "So next time you see a tree, remember: sharks were here first.", None, 0.5, 0.98),
    ("end",   "N", "Follow for more facts that sound fake, but are actually real!", None, 0.0, 1.03),
]
VOICES = {"H": ([("am_puck", 0.7), ("am_onyx", 0.3)], 1.08), "R": ([("bm_george", 0.7), ("am_onyx", 0.3)], 0.9)}
WHO_COLORS = {"H": "#a8dcff", "R": "#b7f0a0"}
HILITE = ["sharks", "older", "trees.", "ever.", "real!", "million", "million.", "million!", "dinosaurs?", "trees?", "scales", "five", "extinctions.", "grandpa!", "first.", "fake,"]
HOOK = [("SHARKS ARE OLDER", "#ffffff"), ("THAN TREES?!", "#ffe066")]
HOOK_UNTIL = 2.0
S = None
T_WHY = T_TWIST = T_END = 0
SEA = Sea(5)
SK = hexc("#6f9fc4"); SK_D = hexc("#4d7ba3"); BELLY = hexc("#eef6fb"); LEAF = hexc("#6cc25a"); BARK = hexc("#a87345"); DINO = hexc("#8fce5a"); DINO_D = hexc("#65a83a")


def setup(script):
    global S, T_WHY, T_TWIST, T_END
    S = script; T_WHY, T_TWIST, T_END = S.st(3) - 0.35, S.st(6) - 0.35, S.st(8) - 0.35


def transitions(S): return [S.st(3) - 0.35, S.st(6) - 0.35, S.st(8) - 0.35]


def blink(t, seed): return pulse((t + seed * 1.37) % 3.7, 3.45, 0.22)


# ---------------------------------------------------------------- characters
def shark(c, x, y, s, t, st):
    """Friendly shark facing right (flip=-1 to face left)."""
    c.save(); c.translate(x, y + 10 * math.sin(t * 2)); c.scale(s * st.get("flip", 1), s); c.rotate(st.get("rot", 0))
    wag = 0.16 * math.sin(t * 6)
    c.save(); c.translate(-215, 0); c.rotate(wag)                                   # tail
    c.move_to(20, -26); c.curve_to(-40, -40, -90, -110, -125, -150); c.curve_to(-105, -70, -85, -20, -70, 0); c.curve_to(-85, 25, -95, 60, -100, 95)
    c.curve_to(-60, 70, -30, 30, 20, 26); c.close_path(); fill_stroke(c, SK_D, 7); c.restore()
    c.move_to(-50, -105); c.curve_to(-40, -170, -60, -215, -85, -235); c.curve_to(0, -225, 60, -170, 75, -105); c.close_path(); fill_stroke(c, SK_D, 7)
    def body(): c.move_to(-235, 0); c.curve_to(-150, -120, 60, -170, 235, -25); c.curve_to(250, -8, 245, 12, 225, 22); c.curve_to(90, 150, -130, 120, -235, 0); c.close_path()
    body(); fill_stroke(c, SK, 0)
    c.save(); body(); c.clip(); c.move_to(-240, 20); c.curve_to(-60, 60, 90, 50, 260, 10); c.line_to(260, 200); c.line_to(-240, 200); c.close_path(); c.set_source_rgba(*BELLY[:3], 1); c.fill(); c.restore()
    body(); c.set_source_rgba(*INK, 1); c.set_line_width(7); c.stroke()
    for k in range(3): c.move_to(-10 - 24 * k, -30); c.curve_to(-24 - 24 * k, -10, -24 - 24 * k, 12, -10 - 24 * k, 32)
    c.set_source_rgba(*INK, 0.8); c.set_line_width(6); c.set_line_cap(1); c.stroke()
    c.save(); c.translate(-40, 78); c.rotate(0.25 * math.sin(t * 3) + st.get("fin", 0)); c.move_to(-10, -10); c.curve_to(-20, 60, -70, 110, -95, 120); c.curve_to(-10, 125, 50, 70, 60, 0); c.close_path(); fill_stroke(c, SK_D, 7); c.restore()
    look = st.get("look", (0.3, 0)); ek = st.get("eye_k", 1)
    eye(c, 62, -52, 34, look, st.get("blink", 0), SK, ek); eye(c, 134, -44, 30, look, st.get("blink", 0), SK, ek)
    b = st.get("brows", 0); brow(c, 60, -104, 42, b, st.get("lift", 0)); brow(c, 136, -92, 36, -b, st.get("lift", 0))
    o = st.get("open", 0)
    mouth(c, 128, 30, 74, st.get("mouth", "grin"), o)
    if o < 0.1 and st.get("mouth", "grin") == "grin":
        for k in range(4): c.move_to(100 + 14 * k, 32); c.line_to(107 + 14 * k, 44); c.line_to(114 + 14 * k, 32); c.close_path()
        c.set_source_rgba(1, 1, 1, 1); c.fill()
    if st.get("beard"):                                                              # grandpa beard, glasses and cane
        puffs(c, [(100, 92, 30, 28), (140, 86, 34, 32), (176, 70, 26, 24), (138, 120, 26, 28)], hexc("#ffffff"), 6)
        c.set_source_rgba(*INK, 1); c.set_line_width(7); ellipse(c, 62, -52, 44, 44); c.stroke(); ellipse(c, 134, -44, 39, 39); c.stroke()
    c.restore()


def tree(c, x, y, s, t, st):
    c.save(); c.translate(x, y); c.scale(s, s); c.rotate(0.02 * math.sin(t * 1.6) + st.get("bow", 0))
    for d in (-1, 1):   # branch arms
        c.save(); c.translate(d * 44, -20); c.scale(d, 1); c.rotate(-0.5 - 0.5 * st.get("arm", 0)); rounded(c, 0, -15, 110, 30, 15); fill_stroke(c, BARK, 6)
        puffs(c, [(116, 0, 26, 22)], LEAF, 5); c.restore()
    c.move_to(-62, 190); c.curve_to(-48, 90, -52, 0, -46, -120); c.line_to(46, -120); c.curve_to(52, 0, 48, 90, 62, 190); c.close_path(); fill_stroke(c, BARK, 7)
    puffs(c, [(-95, -190, 88, 78), (95, -190, 88, 78), (0, -255, 112, 96), (0, -165, 110, 66)], LEAF)
    for px, py in ((-90, -220), (60, -270), (110, -190), (-20, -300)): ellipse(c, px, py, 24, 13); c.set_source_rgba(1, 1, 0.8, 0.35); c.fill()
    look = st.get("look", (0, 0)); ek = st.get("eye_k", 1)
    eye(c, -34, -180, 30, look, st.get("blink", 0), LEAF, ek); eye(c, 34, -180, 30, look, st.get("blink", 0), LEAF, ek)
    b = st.get("brows", 0); brow(c, -34, -226, 36, b); brow(c, 34, -226, 36, -b)
    mouth(c, 0, -134, 38, st.get("mouth", "smile"), st.get("open", 0))
    c.restore()


def dino(c, x, y, s, t, st):
    """Small upright dinosaur, facing left."""
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(40, 60); c.curve_to(110, 110, 170, 90, 200, 30 + 12 * math.sin(t * 4)); c.curve_to(150, 60, 110, 20, 70, -20); c.close_path(); fill_stroke(c, DINO, 7)
    for fx in (-28, 38): rounded(c, fx - 24, 90, 46, 80, 18); fill_stroke(c, DINO_D, 6)
    ellipse(c, 5, 40, 86, 96); fill_stroke(c, DINO, 7); ellipse(c, -18, 56, 48, 64); fill_stroke(c, hexc("#e6f5c4"), 0)
    c.save(); c.translate(-60, 26); c.rotate(0.5 + 0.2 * math.sin(t * 5)); rounded(c, -48, -10, 50, 22, 11); fill_stroke(c, DINO, 5); c.restore()
    rounded(c, -135, -140, 200, 130, 56); fill_stroke(c, DINO, 7)
    eye(c, -50, -92, 28, st.get("look", (-0.4, 0)), st.get("blink", 0), DINO, st.get("eye_k", 1)); eye(c, 8, -92, 28, st.get("look", (-0.4, 0)), st.get("blink", 0), DINO, st.get("eye_k", 1))
    mouth(c, -70, -42, 50, st.get("mouth", "grin"), st.get("open", 0))
    c.restore()


def forest(c, t):
    vgrad(c, [(0, "#74cdf5"), (0.7, "#dff6ff"), (1, "#dff6ff")])
    for i, x in enumerate((60, 260, 460, 660, 860, 1040)):
        rounded(c, x - 12, 1040, 24, 260, 8); c.set_source_rgba(*hexc("#8fae8a")[:3], 1); c.fill()
        ellipse(c, x, 1010 - 30 * (i % 2), 110, 120); c.set_source_rgba(*hexc("#a9d6a0")[:3], 1); c.fill()
    ground(c, 1270, "#8ddc6f", "#4da84a")


# ---------------------------------------------------------------- scenes
def scene_hook(c, t):
    SEA.draw(c, t)
    t1, t2 = S.word(1, 5), S.st(2); sh = smooth((t - t2) / 0.15); sp = S.talking("H", t)
    k = smooth((t - S.st(1)) / 0.4)
    shark(c, lerp(560, 400, k), lerp(900, 1010, k), lerp(1.35, 1.0, k), t, dict(blink=0 if sh else blink(t, 1), eye_k=1 + 0.35 * sh, brows=-0.25 * sh, lift=16 * sh, open=sp, mouth="o" if sh and sp < 0.1 else "grin", look=(0.2, -0.3 * k)))
    if k > 0:   # a thought bubble with one tree, then a whole forest of them, crossed out
        bx, by = 640, 590
        puffs(c, [(bx - 190, by, 130 * k, 110 * k), (bx + 170, by, 140 * k, 110 * k), (bx, by - 40, 220 * k, 130 * k), (bx, by + 50, 220 * k, 110 * k)], hexc("#ffffff"), 7)
        for dx, dy, r in ((-60, 215, 26), (-90, 275, 16)): ellipse(c, bx + dx, by + dy, r * k, r * k); fill_stroke(c, (1, 1, 1, 1), 6)
        tree(c, bx, by + 55, 0.46 * k, t, dict(blink=blink(t, 2)))
        for i, (dx, dy, s) in enumerate(((-150, 40, 0.36), (150, 40, 0.36), (-235, 60, 0.26), (238, 60, 0.26))):
            u = ease_out_back((t - t1 - 0.12 * i) / 0.3)
            if u > 0: tree(c, bx + dx, by + dy, s * u, t + i, dict(blink=blink(t, 3 + i)))


ROWS = [(450, "SHARK FAMILY", "450 million", "#8fd0ff", 3, 6), (385, "TREES", "385 million", "#8ee07a", 4, 3), (230, "DINOSAURS", "230 million", "#ffd166", 5, 3)]


def scene_why(c, t):
    vgrad(c, [(0, "#14314f"), (0.6, "#2b6a86"), (1, "#d9b26f")])
    r = random.Random(3)
    for i in range(7):   # rock layers
        y = 420 + i * 220; c.move_to(0, y); c.curve_to(300, y - 30, 700, y + 40, W, y); c.set_source_rgba(1, 1, 1, 0.10); c.set_line_width(6); c.stroke()
    for i in range(14):
        x, y = r.uniform(40, W - 40), r.uniform(1500, 1880)
        for k in range(3): ellipse(c, x, y, 30 - 9 * k, 30 - 9 * k); c.set_source_rgba(1, 1, 1, 0.22); c.set_line_width(5); c.stroke()
    X0, L = 80, 860      # bar length is to scale: 450 million years = L
    for i, (my, name, lab, col, li, wi) in enumerate(ROWS):
        ts = S.st(li); k = smooth((t - ts + 0.05) / 0.4)
        if k <= 0: continue
        y = 640 + i * 265; g = smooth((t - S.word(li, wi)) / 0.9); w = L * my / 450 * g
        rounded(c, X0, y, max(70, w), 74, 37); fill_stroke(c, hexc(col), 6, alpha=k)
        text(c, name, X0 + 6, y - 40, 50, (1, 1, 1, 1), stroke=9, anchor="lm", alpha=k)
        if g > 0.6: text(c, lab, X0 + 34, y + 38, 44, INK, anchor="lm", alpha=smooth((g - 0.6) / 0.3))
        px = X0 + max((690, 400, 420)[i], w)   # icons start clear of the name
        if i == 0: shark(c, px - 150, y - 95, 0.52 * k, t, dict(blink=blink(t, 1), beard=g > 0.9))
        elif i == 1: tree(c, min(px, 860), y - 62, 0.40 * k, t, dict(blink=blink(t, 2), mouth="smile"))
        else: dino(c, px + 55, y - 20, 0.62 * k, t, dict(blink=blink(t, 3)))
    text(c, "HOW LONG AGO?", 540, 330, 60, hexc("#ffe066"), stroke=11, alpha=smooth((t - S.st(3)) / 0.4))


def scene_twist(c, t):
    SEA.draw(c, t, dark=0.25)
    tr = S.st(7); sp = S.talking("R", t)
    n = 5; hit = [S.word(6, 5) + i * 0.42 for i in range(n)]
    dodge = sum(pulse(t, h - 0.1, 0.34) for h in hit)
    for i, h in enumerate(hit):   # five extinctions, five near misses
        u = (t - h + 0.5) / 0.7
        if 0 < u < 1:
            x, y = lerp(1000, 120 + 90 * (i % 2), u), lerp(250, 1350, u)
            c.move_to(x + 20, y - 24); c.line_to(x + 190, y - 235); c.set_source_rgba(1, 0.6, 0.15, 0.7); c.set_line_width(62); c.set_line_cap(1); c.stroke()
            ellipse(c, x, y, 52, 48); fill_stroke(c, hexc("#8a5a44"), 7); ellipse(c, x - 14, y + 8, 13, 11); c.set_source_rgba(0, 0, 0, 0.25); c.fill()
        k = ease_out_back((t - h - 0.1) / 0.3)
        if k > 0:
            c.save(); c.translate(240 + i * 150, 430); c.scale(k, k); ellipse(c, 0, 0, 60, 60); fill_stroke(c, hexc("#ffe066"), 7)
            c.move_to(-26, 2); c.line_to(-6, 24); c.line_to(30, -22); c.set_source_rgba(*hexc("#2b8a3e")[:3], 1); c.set_line_width(15); c.set_line_cap(1); c.stroke(); c.restore()
    text(c, "MASS EXTINCTIONS SURVIVED", 540, 535, 50, (1, 1, 1, 1), stroke=11, alpha=smooth((t - hit[0]) / 0.3))
    k = smooth((t - tr + 0.5) / 0.4)
    shark(c, lerp(520, 370, k), 960 - 110 * dodge, lerp(1.1, 0.95, k), t, dict(beard=True, blink=blink(t, 1), rot=-0.18 * dodge, eye_k=1 + 0.25 * (dodge > 0.2), mouth="grin"))
    if k > 0: tree(c, lerp(1300, 830, k), 1130, 0.85, t, dict(open=sp, look=(-0.8, 0.1), bow=-0.16 * pulse(t, tr, 1.3), arm=0.6, blink=blink(t, 2), brows=-0.15))


def scene_end(c, t):
    forest(c, t); wave = smooth((t - S.word(8, 8)) / 0.3)
    tree(c, 790, 1100, 1.0, t, dict(look=(-0.8, 0), blink=blink(t, 2), arm=0.3 + 0.3 * math.sin(t * 6) * wave, mouth="grin"))
    # shark leaning out of a pond
    ellipse(c, 330, 1270, 300, 62); fill_stroke(c, hexc("#4db4e6"), 7)
    c.save(); c.rectangle(0, 0, W, 1275); c.clip(); shark(c, 330, 1130, 0.95, t, dict(beard=True, rot=-0.42, blink=blink(t, 1), mouth="grin", look=(0.5, 0.2))); c.restore()
    c.save(); c.rectangle(0, 1272, W, 80); c.clip(); ellipse(c, 330, 1270, 300, 62); fill_stroke(c, hexc("#4db4e6"), 7); c.restore()
    for i in range(3): ellipse(c, 330, 1282, 150 + 40 * i + 8 * math.sin(t * 3 + i), 14 + 9 * i); c.set_source_rgba(1, 1, 1, 0.45); c.set_line_width(4); c.stroke()
    card(c, 540, 460, [("SHARKS WERE", 62, INK), ("HERE FIRST", 84, "#1b6fd1")], smooth((t - S.word(8, 8)) / 0.35))


def draw(c, t, S_):
    if t < T_WHY: scene_hook(c, t)
    elif t < T_TWIST: scene_why(c, t)
    elif t < T_END: scene_twist(c, t)
    else: scene_end(c, t)


def sfx(S, k):
    k.put(k.bubbles(1.2), 0.1, 0.25); k.put(k.pop(700), S.st(1) + 0.05, 0.3)
    for i in range(4): k.put(k.pop(700 + 120 * i), S.word(1, 5) + 0.12 * i, 0.28)
    k.put(k.boing(220, 760, 0.5), S.st(2) - 0.05, 0.3)
    for li, wi, f in ((3, 6, 1100), (4, 3, 950), (5, 3, 700)):
        k.put(k.pop(800), S.st(li), 0.25); k.put(k.slide(300, f, 0.9), S.word(li, wi), 0.13); k.put(k.ding(1320), S.word(li, wi) + 0.9, 0.15)
    for i in range(5):
        h = S.word(6, 5) + i * 0.42; k.put(k.whoosh(0.5), h - 0.3, 0.3); k.put(k.ding(1050 + 130 * i), h + 0.1, 0.2)
    k.put(k.creak(0.8), S.st(7) - 0.5, 0.18)
    k.put(k.bubbles(0.8), S.st(8), 0.2); k.put(k.sparkle(), S.word(8, 8), 0.3)
    k.put(k.ding(1568), S.st(9) - 0.1, 0.2)
