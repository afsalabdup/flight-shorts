"""Episode: wombats poop cubes."""
import math
import random

from ..toon import (INK, W, brow, card, clamp, ease_out_back, ellipse, eye, fill_stroke, ground, hexc, lerp, mouth, pulse,
                    rounded, smooth, sweat, text, vgrad)

LINES = [
    ("hook",  "N", "Wombats poop cubes.", None, 0.25, 0.97),
    ("hook",  "N", "Real, actual cubes. Up to a hundred of them, every day.", "Real, actual cubes. Up to 100 of them, every day.", 0.35, 1.0),
    ("hook",  "M", "Do you mind?!", None, 0.6, 1.0),
    ("why",   "N", "It's real! The secret is in the last part of the gut, where the poop dries out.", None, 0.3, 1.0),
    ("why",   "N", "The gut wall has stiff parts and stretchy parts, so it squeezes unevenly.", None, 0.3, 1.0),
    ("why",   "N", "Squeeze after squeeze, that makes flat sides and corners.", None, 0.6, 1.0),
    ("twist", "N", "Wombats leave the cubes on rocks and logs, as messages for each other.", None, 0.35, 1.0),
    ("twist", "M", "This one says: keep out!", None, 0.7, 1.0),
    ("end",   "N", "And flat sides may help too. Round ones would just roll away!", None, 0.5, 1.0),
    ("end",   "N", "Follow for more facts that sound fake, but are actually real!", None, 0.0, 1.03),
]
VOICES = {"M": ([("am_puck", 0.6), ("bm_george", 0.4)], 1.12)}
WHO_COLORS = {"M": "#ffc48a"}
HILITE = ["cubes.", "cubes", "real!", "gut,", "dries", "stiff", "stretchy", "flat", "corners.", "messages", "out!", "round", "roll", "away!", "fake,"]
HOOK = [("THIS ANIMAL", "#ffffff"), ("POOPS CUBES?!", "#ffe066")]
HOOK_UNTIL = 1.9
S = None
T_WHY = T_TWIST = T_END = 0
FUR = hexc("#a98467"); FUR_D = hexc("#8a6850"); FUR_L = hexc("#d4b79c"); POO = hexc("#7a4e2d"); POO_L = hexc("#9c6b43"); POO_D = hexc("#5c3820")


def setup(script):
    global S, T_WHY, T_TWIST, T_END
    S = script; T_WHY, T_TWIST, T_END = S.st(3) - 0.35, S.st(6) - 0.35, S.st(8) - 0.35


def transitions(S): return [S.st(3) - 0.35, S.st(6) - 0.35, S.st(8) - 0.35]


def blink(t, seed): return pulse((t + seed * 1.37) % 3.7, 3.45, 0.22)


# ---------------------------------------------------------------- set and characters
def bush(c, t):
    """Australian bush at dusk: gum trees, warm sky."""
    vgrad(c, [(0, "#ff9e6d"), (0.4, "#ffd29a"), (0.7, "#ffe9c4"), (1, "#ffe9c4")])
    ellipse(c, 800, 640, 120, 120); c.set_source_rgba(1, 0.96, 0.75, 0.9); c.fill()
    c.move_to(0, 1130); c.curve_to(200, 1010, 420, 1060, 560, 1100); c.curve_to(760, 1020, 960, 1060, W, 1110); c.line_to(W, 1400); c.line_to(0, 1400); c.close_path()
    c.set_source_rgba(*hexc("#c98a5e")[:3], 0.7); c.fill()
    for x, h, s in ((90, 560, 1.0), (985, 640, 1.1)):
        c.move_to(x - 24 * s, 1290); c.curve_to(x - 10, 1100, x - 20, 900, x - 8, 1290 - h); c.line_to(x + 12, 1290 - h); c.curve_to(x + 14, 900, x + 12, 1100, x + 28 * s, 1290); c.close_path()
        fill_stroke(c, hexc("#efe3d3"), 6)
        for k, (dx, dy, r) in enumerate(((-70, 20, 74), (70, 0, 84), (0, -70, 92))):
            ellipse(c, x + dx * s + 5 * math.sin(t * 1.2 + k), 1290 - h + dy, r * s, r * 0.62 * s); fill_stroke(c, hexc(("#7fa86a", "#8fb878", "#9cc684")[k]), 6)
    ground(c, 1270, "#e0a765", "#b87540")
    r = random.Random(4)
    for _ in range(18):
        x, y = r.uniform(20, W - 20), r.uniform(1330, 1880)
        for a in (-0.5, 0, 0.5): c.move_to(x, y); c.line_to(x + 26 * math.sin(a), y - 34 * math.cos(a))
        c.set_source_rgba(*hexc("#8d9a4e")[:3], 0.9); c.set_line_width(7); c.set_line_cap(1); c.stroke()


def cube(c, x, y, s, rot=0.0, face=False, t=0.0):
    c.save(); c.translate(x, y); c.rotate(rot); d = s * 0.42
    c.set_line_join(1)
    for pts, col in (([(-s, -s), (-s + d, -s - d), (s + d, -s - d), (s, -s)], POO_L), ([(s, -s), (s + d, -s - d), (s + d, s - d), (s, s)], POO_D)):
        for p in pts: c.line_to(*p)
        c.close_path(); fill_stroke(c, col, max(3, s * 0.12))
    rounded(c, -s, -s, 2 * s, 2 * s, s * 0.16); fill_stroke(c, POO, max(3, s * 0.12))
    if face:
        eye(c, -s * 0.36, -s * 0.15, s * 0.27, (0, 0), blink(t, 3), POO); eye(c, s * 0.36, -s * 0.15, s * 0.27, (0, 0), blink(t, 3), POO)
        mouth(c, 0, s * 0.42, s * 0.6, "grin")
    c.restore()


def wombat(c, x, y, s, t, st):
    c.save(); c.translate(x, y); sx, sy = st.get("squash", (1, 1)); c.scale(s * sx, s * sy)
    c.translate(st.get("strain", 0) * 4 * math.sin(t * 55), 0)
    for fx in (-90, 90): ellipse(c, fx, 172, 58, 30); fill_stroke(c, FUR_D, 7)
    ellipse(c, 0, 60, 190, 135); fill_stroke(c, FUR, 7)
    ellipse(c, 0, 100, 112, 80); fill_stroke(c, FUR_L, 0)
    arm = st.get("arm", 0)
    for d in (-1, 1):
        c.save(); c.translate(d * 150, 50); c.scale(d, 1); c.rotate(0.9 - 1.6 * arm * (d > 0)); rounded(c, -10, -26, 112, 52, 26); fill_stroke(c, FUR_D, 6); c.restore()
    for d in (-1, 1):
        ellipse(c, d * 98, -172, 40, 46); fill_stroke(c, FUR, 7); ellipse(c, d * 98, -166, 20, 25); fill_stroke(c, hexc("#f2b8a8"), 0)
    ellipse(c, 0, -75, 158, 124); fill_stroke(c, FUR, 7)
    ellipse(c, 0, -28, 84, 62); fill_stroke(c, FUR_L, 0)
    look = st.get("look", (0, 0)); ek = st.get("eye_k", 1)
    for d in (-1, 1): eye(c, d * 72, -98, 36, look, st.get("blink", 0), FUR, ek)
    b = st.get("brows", 0); brow(c, -72, -152, 44, b, st.get("lift", 0)); brow(c, 72, -152, 44, -b, st.get("lift", 0))
    rounded(c, -42, -72, 84, 50, 24); fill_stroke(c, hexc("#4a3040"), 5); ellipse(c, -12, -60, 14, 6); c.set_source_rgba(1, 1, 1, 0.5); c.fill()
    for d in (-1, 1): ellipse(c, d * 118, -48, 24, 13); c.set_source_rgba(1, 0.42, 0.42, 0.45 + 0.4 * st.get("blush", 0)); c.fill()
    mouth(c, 0, -4, 46, st.get("mouth", "smile"), st.get("open", 0))
    if st.get("blush", 0) > 0.5: sweat(c, 165, -150 + (t * 60) % 36, 16)
    c.restore()


def rock(c, x, y, s):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-190, 130); c.curve_to(-210, 20, -150, -20, -120, -28); c.line_to(120, -28); c.curve_to(170, -10, 215, 40, 190, 130); c.close_path()
    fill_stroke(c, hexc("#a7a3b5"), 7); c.move_to(-120, 20); c.line_to(-60, 50); c.move_to(70, 30); c.line_to(120, 70)
    c.set_source_rgba(*hexc("#807c93")[:3], 1); c.set_line_width(8); c.stroke(); c.restore()


# ---------------------------------------------------------------- scenes
def scene_hook(c, t):
    bush(c, t)
    t1, t2 = S.word(1, 3), S.st(2)
    shy = smooth((t - t2) / 0.15); sp = S.talking("M", t)
    slots = [(i * 74, 0) for i in range(6)] + [(37 + i * 74, 1) for i in range(5)] + [(74 + i * 74, 2) for i in range(4)] + [(111 + i * 74, 3) for i in range(3)] + [(148 + i * 74, 4) for i in range(2)]
    for i, (dx, row) in enumerate(slots):   # one cube at the start, then a pile
        td = -1 if i == 2 else t1 + 0.09 * i; u = clamp((t - td) / 0.35)
        if u > 0: cube(c, 560 + dx, lerp(500, 1235 - row * 66, u * u), 30, (1 - u) * 2)
    plop = pulse(t, t1, 2.0)
    wombat(c, 310, 1085, 0.98, t, dict(blink=0 if shy else blink(t, 1), look=(0.8, 0.5) if not shy else (0, 0), strain=plop * (1 - shy), brows=0.35 * shy or -0.1,
           eye_k=1 + 0.25 * shy, mouth="wavy" if plop > 0.1 or shy else "smile", open=sp, blush=max(plop, shy), squash=(1 + 0.03 * plop, 1 - 0.04 * plop)))
    card(c, 600, 480, [("100 CUBES", 76, "#b3541e"), ("a day", 48, INK)], smooth((t - S.word(1, 5)) / 0.35))


def gut(c, t, dry, squeeze, cubed):
    """Cutaway of the last stretch of gut with lumps moving along it; the lumps turn from round to cubic."""
    y = 850; X0, X1 = -40, W + 40; n = 60; R = 190
    def wall(x, sg): return y + sg * (R - squeeze * 46 * max(0, math.sin(x / 110 - t * 5)) - 8 * math.sin(x / 60 + t))
    top = [(X0 + (X1 - X0) * i / n, wall(X0 + (X1 - X0) * i / n, -1)) for i in range(n + 1)]
    bot = [(px, wall(px, 1)) for px, _ in reversed(top)]
    for p in top + bot: c.line_to(*p)
    c.close_path(); fill_stroke(c, hexc("#ffc3c9"), 0)
    for i in range(-1, 5):
        x = (i * 290 + t * 60) % (6 * 290) - 200; s = 92 * (1 - 0.12 * dry)
        rr = lerp(s, s * 0.14, cubed)
        rounded(c, x - s, y - s, 2 * s, 2 * s, rr); fill_stroke(c, tuple(lerp(POO_L[k], POO[k], dry) for k in range(3)) + (1,), 7)
        eye(c, x - 32, y - 14, 24, (0, 0), blink(t, i + 2), POO, 1 + 0.25 * squeeze * (1 - cubed)); eye(c, x + 32, y - 14, 24, (0, 0), blink(t, i + 2), POO, 1 + 0.25 * squeeze * (1 - cubed))
        mouth(c, x, y + 34, 40, "grin" if cubed > 0.6 else ("wavy" if squeeze > 0.2 else "smile"))
        if 0 < dry < 1:
            for k in range(3): sweat(c, x - 60 + 60 * k, y - 110 - (t * 90 + 25 * k) % 70, 12)
    return top, bot


def scene_why(c, t):
    vgrad(c, [(0, "#8e2f55"), (0.5, "#c9506f"), (1, "#7a2549")])
    r = random.Random(6)
    for i in range(16): ellipse(c, r.uniform(0, W), r.uniform(250, 1900), r.uniform(40, 120), r.uniform(30, 80)); c.set_source_rgba(1, 0.6, 0.7, 0.10); c.fill()
    t4, t5 = S.st(4), S.st(5)
    dry = smooth((t - S.word(3, 12)) / 1.4); sq = smooth((t - S.word(4, 8)) / 0.5); cb = smooth((t - t5) / 2.2)
    top, bot = gut(c, t, dry, sq, cb)
    k = smooth((t - S.word(4, 3)) / 0.4); k2 = smooth((t - S.word(4, 6)) / 0.4)
    for pts, in ((top,), (bot,)):   # wall in alternating stiff (dark) and stretchy (light) bands
        for p in pts: c.line_to(*p)
        c.set_line_cap(0); c.set_source_rgba(*INK, 1); c.set_line_width(52); c.stroke()
        for p in pts: c.line_to(*p)
        c.set_source_rgba(*hexc("#ff8fa3")[:3], 1); c.set_line_width(38); c.stroke()
        if k > 0:
            for j in range(0, len(pts) - 5, 10):
                for p in pts[j:j + 6]: c.line_to(*p)
                c.set_source_rgba(*hexc("#b5179e")[:3], k); c.set_line_width(38); c.stroke()
    card(c, 540, 450, [("LAST PART OF THE GUT", 46, INK), ("drying out...", 44, "#b3541e")], smooth((t - S.word(3, 6)) / 0.4) * (1 - smooth((t - t4 + 0.2) / 0.25)))
    a = 1 - smooth((t - t5 + 0.2) / 0.25)
    card(c, 310, 470, [("STIFF", 60, "#b5179e")], k * a, w=330); card(c, 740, 470, [("STRETCHY", 60, "#e8476a")], k2 * a, w=390)
    card(c, 540, 450, [("FLAT SIDES + CORNERS", 58, "#b3541e")], smooth((t - S.word(5, 5)) / 0.35))


def scene_twist(c, t):
    bush(c, t)
    tk = S.st(7); sp = S.talking("M", t)
    rock(c, 720, 1150, 1.0)
    for i, (dx, dy) in enumerate(((-70, 0), (10, 0), (-30, -74))):   # stack them one by one
        u = clamp((t - S.word(6, 2 + 2 * i)) / 0.35)
        if u > 0: cube(c, 720 + dx, lerp(700, 1085 + dy, u * u), 34, 0, False, t)
    ang = smooth((t - tk + 0.1) / 0.3)
    wombat(c, 300, 1085, 0.95, t, dict(blink=blink(t, 1), look=(0.8, 0.2) if not ang else (0, 0), brows=0.35 * ang, arm=ang, open=sp, mouth="smile" if not ang else "frown"))
    k = smooth((t - tk) / 0.3)
    if k > 0:   # what the message says
        kk = ease_out_back(k); c.save(); c.translate(720, 640); c.scale(kk, kk); c.rotate(-0.04 + 0.03 * math.sin(t * 9))
        c.move_to(-40, 80); c.line_to(-10, 210); c.line_to(50, 80); c.close_path(); fill_stroke(c, hexc("#ffffff"), 7)
        rounded(c, -215, -110, 430, 200, 60); fill_stroke(c, hexc("#ffffff"), 7); c.rectangle(-36, 70, 80, 16); c.set_source_rgba(1, 1, 1, 1); c.fill()
        text(c, "KEEP OUT!", 0, -8, 78, hexc("#e03131")); c.restore()


def scene_end(c, t):
    bush(c, t)
    rock(c, 560, 1080, 1.15)
    tr = S.word(8, 6); u = clamp((t - tr) / 1.3)
    cube(c, 505, 1006, 40, 0, True, t)
    x = lerp(620, 1200, u ** 1.3); y = 1006 + (210 * smooth((x - 720) / 110) if x > 720 else 0); ro = (x - 620) / 42
    c.save(); c.translate(x, y); c.rotate(ro); ellipse(c, 0, 0, 42, 42); fill_stroke(c, POO_L, 5)
    eye(c, -14, -8, 13, (0, 0)); eye(c, 14, -8, 13, (0, 0)); mouth(c, 0, 12, 22, "shock" if u > 0 else "smile"); c.restore()
    wombat(c, 240, 1100, 0.8, t, dict(blink=blink(t, 1), look=(0.9, 0.1), mouth="grin" if u < 0.5 else "smile", eye_k=1 + 0.2 * pulse(t, tr, 1.2)))
    if u > 0: text(c, "bye!", min(x, 860), y - 95, 62, (1, 1, 1, 1), stroke=11, alpha=(1 - u))


def draw(c, t, S_):
    if t < T_WHY: scene_hook(c, t)
    elif t < T_TWIST: scene_why(c, t)
    elif t < T_END: scene_twist(c, t)
    else: scene_end(c, t)


def sfx(S, k):
    k.put(k.pop(500), 0.4, 0.3)
    for i in range(20): k.put(k.pop(380 + 24 * i), S.word(1, 3) + 0.09 * i + 0.33, 0.24)
    k.put(k.boing(240, 620, 0.35), S.st(2) - 0.08, 0.3)
    k.put(k.bubbles(1.0), S.word(3, 6), 0.2); k.put(k.slide(900, 400, 0.9), S.word(3, 12), 0.1)
    k.put(k.pop(500), S.word(4, 3), 0.3); k.put(k.pop(900), S.word(4, 6), 0.3)
    for i in range(4): k.put(k.creak(0.4), S.word(4, 8) + 0.75 * i, 0.16)
    k.put(k.ding(1400), S.word(5, 5), 0.25)
    for i in range(3): k.put(k.pop(500 + 120 * i), S.word(6, 2 + 2 * i) + 0.33, 0.35)
    k.put(k.boing(150, 420, 0.4), S.st(7) - 0.05, 0.3)
    tr = S.word(8, 6)
    k.put(k.slide(900, 260, 1.1), tr, 0.2); k.put(k.thump(), tr + 0.55, 0.5)
    k.put(k.ding(1568), S.st(9) - 0.1, 0.2)
