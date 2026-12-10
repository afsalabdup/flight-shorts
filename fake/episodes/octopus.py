"""Episode: An octopus has three hearts (and blue blood, and its body heart stops when it swims)."""
import math

import cairo

from ..toon import (INK, OCTO, H, W, Sea, clamp, doctor_fish, drop, ease_out_back, ellipse, fill_stroke, heart_path, hexc,
                    label, lerp, octopus, pulse, rounded, smooth, text, text_width)

LINES = [
    ("hook",  "N", "Did you know an octopus has three hearts?", None, 0.35, 1.0),
    ("hook",  "D", "Wait... three?!", None, 0.55, 1.0),
    ("fact",  "N", "Two of them pump blood through the gills.", None, 0.3, 1.0),
    ("fact",  "N", "The third one pumps it around the whole body.", None, 0.6, 1.0),
    ("blue",  "N", "And that blood? It's blue.", None, 0.4, 0.97),
    ("blue",  "N", "Octopuses use copper to carry oxygen, not iron like us.", None, 0.3, 1.0),
    ("blue",  "N", "It works better in cold water, with very little oxygen.", None, 0.6, 1.0),
    ("twist", "N", "Now here's the funny part.", None, 0.3, 1.0),
    ("twist", "N", "When an octopus swims, its body heart stops beating.", None, 0.45, 0.97),
    ("twist", "O", "Huff... I hate cardio.", None, 0.35, 0.95),
    ("twist", "N", "So most octopuses would rather crawl.", None, 0.6, 1.0),
    ("end",   "N", "Three hearts... and still hates cardio.", None, 0.5, 0.97),
    ("end",   "N", "Follow for more facts that sound fake, but are actually real!", None, 0.0, 1.03),
]
VOICES = {"D": ([("bm_george", 0.7), ("bm_lewis", 0.3)], 1.12), "O": ("am_puck", 1.22)}
WHO_COLORS = {"D": "#ffb02e", "O": "#ff7eb0"}
HILITE = ["three", "hearts?", "three?!", "gills.", "whole", "body.", "blue.", "copper", "iron", "cold", "swims,", "stops",
          "cardio.", "crawl.", "hearts...", "fake,", "real!"]
sea = Sea()
HOOK = [("AN OCTOPUS HAS", "#ffffff"), ("3 HEARTS?!", "#ffe066")]
HOOK_UNTIL = 1.6
S = None
T_FACT = T_BLUE = T_TWIST = T_END = 0


def setup(script):
    global S, T_FACT, T_BLUE, T_TWIST, T_END
    S = script
    T_FACT, T_BLUE, T_TWIST, T_END = S.st(2) - 0.35, S.st(4) - 0.35, S.st(7) - 0.35, S.st(11) - 0.35


def transitions(S): return [S.st(2) - 0.35, S.st(4) - 0.35, S.st(7) - 0.35, S.st(11) - 0.35]


def blink(t, seed):
    u = (t + seed * 1.37) % 3.7
    return pulse(u, 3.45, 0.22)


# ---------------------------------------------------------------- scenes
def scene_hook(c, t):
    sea.draw(c, t)
    beats = [0.35, 0.75, 1.15]
    hit = max((pulse(t, b, 0.25) for b in beats), default=0)
    shock = smooth((t - S.st(1)) / 0.15)
    # octopus on the right, doctor on the left listening
    o_st = dict(look=(-0.6, 0.1), blink=blink(t, 1), mouth="smile", brows=0.1,
                squash=(1 + 0.04 * hit, 1 - 0.04 * hit))
    if t > S.word(0, 5): o_st.update(mouth="grin")
    octopus(c, 730, 900, 1.12, t, o_st)
    d_open = S.talking("D", t)
    d_st = dict(look=(0.8, 0.1), blink=blink(t, 2) if shock < 0.5 else 0, fin=0.25 + 0.1 * hit,
                eye_k=1 + 0.55 * shock, brows=-0.25 * shock, brow_lift=30 * shock,
                mouth="shock" if shock > 0.5 and d_open < 0.1 else "smile", open=d_open)
    dx = 300 - 40 * shock + math.sin(t * 50) * 6 * pulse(t, S.st(1), 0.6)
    doctor_fish(c, dx, 900 - 70 * pulse(t, S.st(1), 0.5), 1.05, t, d_st)
    # stethoscope tube from doctor's fin to the octopus
    c.move_to(dx + 125, 945); c.curve_to(dx + 210, 1070, 520, 1050, 575, 945)
    c.set_source_rgba(*INK, 1); c.set_line_width(9); c.stroke()
    ellipse(c, 580, 940, 24, 24); fill_stroke(c, hexc("#c9d6e3"), 6)
    # thump hearts popping out, numbered
    for i, b in enumerate(beats):
        u = (t - b) / 1.6
        if 0 <= u <= 1:
            a = 1 - smooth((u - 0.6) / 0.4)
            hx, hy = 600 + i * 120, 640 - 120 * smooth(u)
            heart_path(c, hx, hy, 46 * ease_out_back(min(1, u * 4))); fill_stroke(c, hexc("#ff4d6d"), 5, alpha=a)
            text(c, "THUMP", hx, hy - 75, 34, (1, 1, 1, 1), stroke=8, alpha=a)
    # counting hearts during the narrator line
    for i in range(3):
        tt = S.word(0, 6) + i * 0.22
        k = ease_out_back((t - tt) / 0.35)
        if t > tt and t < T_FACT:
            heart_path(c, 340 + i * 200, 420, 70 * k); fill_stroke(c, hexc("#ff4d6d"), 7)
            text(c, str(i + 1), 340 + i * 200, 390, 54 * k, (1, 1, 1, 1), stroke=6)
    if shock > 0:
        a = shock * (1 - smooth((t - S.st(1) - 1.4) / 0.3))
        text(c, "?!", dx + 150, 600 - 30 * pulse(t, S.st(1), 0.4), 120, hexc("#ffe066"), stroke=12, alpha=a)


def xray_organs(t, phase_t):
    def draw(c):
        beat = lambda off: 1 + 0.16 * max(0, math.sin((t * 1.6 + off) * 2 * math.pi)) ** 6
        # vessels with flowing blue blood
        paths = [((-95, 40), (-60, -60), (0, -120)), ((95, 40), (60, -60), (0, -120))]
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        for (a, b, e) in paths:
            c.move_to(*a); c.curve_to(*b, *b, *e); c.set_source_rgba(0.2, 0.45, 1, 0.8); c.set_line_width(16); c.stroke()
        for (a, b, e) in paths:
            for k in range(5):
                u = ((t * 0.6 + k / 5) % 1)
                x = (1 - u) ** 2 * a[0] + 2 * (1 - u) * u * b[0] + u * u * e[0]
                y = (1 - u) ** 2 * a[1] + 2 * (1 - u) * u * b[1] + u * u * e[1]
                ellipse(c, x, y, 9, 9); c.set_source_rgba(0.75, 0.9, 1, 1); c.fill()
        # gills
        for gx in (-120, 120):
            for k in range(4):
                ellipse(c, gx + (k - 1.5) * 9 * (1 if gx > 0 else -1), 70 + k * 4, 10, 28); c.set_source_rgba(1, 0.5, 0.7, 0.9); c.fill()
        a2 = smooth((t - phase_t[0]) / 0.3); a3 = smooth((t - phase_t[1]) / 0.3)
        for gx, off in ((-95, 0.0), (95, 0.1)):
            s = 34 * beat(off) * ease_out_back(a2)
            if a2 > 0: heart_path(c, gx, 50, s); fill_stroke(c, hexc("#4d7cff"), 5)
        s = 52 * beat(0.25) * ease_out_back(a3)
        if a3 > 0: heart_path(c, 0, -110, s); fill_stroke(c, hexc("#3a5bff"), 6)
    return draw


def scene_fact(c, t):
    sea.draw(c, t, dark=0.25)
    u = smooth((t - T_FACT) / 0.8)
    z = lerp(1.0, 1.45, u)
    c.save(); c.translate(540, 820); c.scale(z, z); c.translate(-540, -820)
    o_st = dict(look=(0.2, -0.5), blink=blink(t, 1), mouth="o" if t < S.st(3) else "smile", brows=-0.15,
                xray=True, xray_draw=xray_organs(t, (S.st(2) + 0.6, S.st(3) + 0.9)))
    octopus(c, 540, 800, 0.95, t, o_st)
    c.restore()
    # labels (screen space)
    a1 = smooth((t - S.st(2) - 0.7) / 0.3); a2 = smooth((t - S.st(3) - 1.0) / 0.3)
    label(c, "GILL HEART", 250, 1130, 540 - 95 * 1.37, 800 + 50 * 1.37, a1, 40)
    label(c, "GILL HEART", 760, 1180, 540 + 95 * 1.37, 800 + 50 * 1.37, a1 * smooth((t - S.st(2) - 0.9) / 0.3), 40)
    label(c, "BODY HEART", 540, 430, 540, 800 - 110 * 1.37 - 20, a2, 44, hexc("#9be7ff"))
    # X-RAY tag
    rounded(c, 90, 300, 210, 70, 20); fill_stroke(c, hexc("#1d2b53"), 5, ink=(0.6, 0.9, 1))
    text(c, "X-RAY", 195, 335, 40, (0.6, 0.95, 1, 1))


def scene_blue(c, t):
    sea.draw(c, t)
    t0 = S.st(4); t1 = S.st(5); t2 = S.st(6)
    k_blue = ease_out_back((t - t0 - 0.1) / 0.5)
    k_red = ease_out_back((t - t1 - 0.2) / 0.5)
    cold = smooth((t - t2) / 0.6)
    bx = lerp(540, 760, smooth((t - t1) / 0.6))
    if k_red > 0:
        drop(c, 310, 860, 1.15 * k_red, hexc("#ff4d5e"), t,
             dict(look=(0.5, 0), mouth="wavy" if cold > 0.5 else "smile", shiver=cold, brows=0.3 * cold, blink=blink(t, 3)))
        rounded(c, 170, 1100, 280, 80, 40); fill_stroke(c, hexc("#ffd6da"), 5, alpha=k_red)
        text(c, "IRON · Fe", 310, 1140, 40, INK, alpha=min(1, k_red))
        text(c, "HUMANS", 310, 590, 40, (1, 1, 1, 1), stroke=8, alpha=min(1, k_red))
    if k_blue > 0:
        drop(c, bx, 860, 1.15 * k_blue, hexc("#3d7bff"), t,
             dict(look=(-0.4, -0.1), mouth="grin" if cold > 0.5 else "smile", brows=-0.1, blink=blink(t, 4)))
        if t > t1:
            a = smooth((t - t1 - 0.3) / 0.3)
            rounded(c, bx - 160, 1100, 320, 80, 40); fill_stroke(c, hexc("#cfe0ff"), 5, alpha=a)
            text(c, "COPPER · Cu", bx, 1140, 40, INK, alpha=a)
            text(c, "OCTOPUS", bx, 590, 40, (1, 1, 1, 1), stroke=8, alpha=a)
        else:
            text(c, "BLUE?!", 540, 560, 96 * min(1, k_blue), hexc("#9be7ff"), stroke=12)
    if cold > 0:
        # snowflakes + thermometer
        for i in range(14):
            x = (i * 97 + 40) % W; y = (t * 80 + i * 137) % 1200 + 250
            c.save(); c.translate(x, y); c.rotate(t + i)
            for k in range(3):
                c.move_to(-12, 0); c.line_to(12, 0); c.rotate(math.pi / 3)
            c.set_source_rgba(1, 1, 1, 0.8 * cold); c.set_line_width(4); c.stroke(); c.restore()
        rounded(c, 120, 300, 420, 76, 38); fill_stroke(c, hexc("#e8f6ff"), 5, alpha=cold)
        text(c, "COLD · LOW OXYGEN", 330, 338, 38, INK, alpha=cold)
        if cold > 0.5:
            for ix in (300, 350):
                c.move_to(ix, 700); c.line_to(ix + 8, 730); c.line_to(ix + 16, 700); c.close_path()
                fill_stroke(c, hexc("#d8f3ff"), 3)


def ecg(c, x, y, w, h, t, flat):
    rounded(c, x, y, w, h, 24); fill_stroke(c, hexc("#0e1b33"), 6, ink=(0.4, 0.95, 0.6))
    text(c, "BODY HEART", x + 24, y + 34, 30, (0.55, 1, 0.7, 1), anchor="lm")
    c.move_to(x + 20, y + h * 0.62)
    for i in range(0, w - 40, 4):
        u = (i / 120 - t * 1.4) % 1
        spike = 0 if flat else (-h * 0.42 if 0.46 < u < 0.5 else (h * 0.18 if 0.5 < u < 0.53 else 0))
        c.line_to(x + 20 + i, y + h * 0.62 + spike)
    c.set_source_rgba(0.4, 1, 0.55, 1); c.set_line_width(5); c.stroke()
    if flat:
        text(c, "PAUSED", x + w - 24, y + 34, 32, (1, 0.45, 0.45, 1), anchor="rm")


def scene_twist(c, t):
    sea.draw(c, t)
    t_swim = S.st(8) - 0.2; t_huff = S.st(9); t_crawl = S.st(10)
    swim = smooth((t - t_swim) / 0.4) * (1 - smooth((t - t_huff + 0.1) / 0.4))
    flop = smooth((t - t_huff) / 0.5)
    crawl = smooth((t - t_crawl) / 0.4)
    # position
    if t < t_huff:
        x = 540 + 90 * math.sin((t - t_swim) * 2.2) * swim
        y = 900 - 260 * swim - 25 * math.sin(t * 9) * swim
    else:
        x = lerp(540, 540, flop); y = lerp(640, 1000, flop) if crawl < 0.01 else 1000
    if crawl > 0:
        x = lerp(540, 330, crawl) + (t - t_crawl) * 70
    o_open = S.talking("O", t)
    tired = smooth((t - S.st(8) - 1.2) / 0.5) * (1 - crawl)
    st = dict(look=(0, -0.6 if swim > 0.5 else 0.3), blink=blink(t, 1), swim=swim, tired=tired,
              mouth="open" if tired > 0.5 and o_open < 0.1 else ("grin" if crawl > 0.5 else "smile"), open=o_open,
              brows=0.35 * tired, squash=(1 + 0.12 * swim * math.sin(t * 9), 1 - 0.12 * swim * math.sin(t * 9)), crawl=crawl > 0)
    if t > t_huff and crawl < 0.5:
        st["squash"] = (1 + 0.25 * pulse(t, t_huff + 0.4, 0.4), 1 - 0.25 * pulse(t, t_huff + 0.4, 0.4))
        st["eye_k"] = 0.85
    octopus(c, x, y, 0.9, t, st)
    # swim speed lines
    if swim > 0.2:
        for i in range(6):
            yy = y + 260 + i * 40 + (t * 400) % 40
            c.move_to(x - 120 + i * 45, yy); c.line_to(x - 120 + i * 45, yy + 70)
            c.set_source_rgba(1, 1, 1, 0.5 * swim); c.set_line_width(5); c.stroke()
    # heart monitor top-left
    flat = S.word(8, 6) < t < t_crawl + 0.3
    ecg(c, 90, 290, 520, 150, t, flat)
    if crawl > 0:
        text(c, "CRAWL > SWIM", 540, 560, 64, hexc("#ffe066"), stroke=10, alpha=crawl)


def scene_end(c, t):
    sea.draw(c, t)
    k = smooth((t - T_END) / 0.5)
    # octopus lounging on a rock with a drink, doctor shaking head
    ellipse(c, 720, 1210, 230, 85); fill_stroke(c, hexc("#5b87a8"), 6)
    o_st = dict(look=(-0.3, 0), blink=blink(t, 1), mouth="grin", brows=-0.1, squash=(1.05, 0.95))
    octopus(c, 720, 960, 0.95, t, o_st)
    # tiny drink with straw
    c.save(); c.translate(900, 930); c.rotate(-0.15)
    rounded(c, -28, -40, 56, 80, 10); fill_stroke(c, hexc("#ffe066"), 5)
    c.move_to(8, -40); c.line_to(22, -88); c.set_source_rgba(*INK, 1); c.set_line_width(6); c.stroke(); c.restore()
    shake = math.sin(t * 7) * 0.12
    d_st = dict(look=(0.7, 0.2), blink=blink(t, 2), mouth="frown", brows=0.2)
    c.save(); c.translate(290, 900); c.rotate(shake); c.translate(-290, -900)
    doctor_fish(c, 280, 900, 0.95, t, d_st); c.restore()


def draw(c, t, S):
    if t < T_FACT: scene_hook(c, t)
    elif t < T_BLUE: scene_fact(c, t)
    elif t < T_TWIST: scene_blue(c, t)
    elif t < T_END: scene_twist(c, t)
    else: scene_end(c, t)


def sfx(S, k):
    for b in (0.35, 0.75, 1.15): k.put(k.thump(), b, 0.9)
    for i in range(3): k.put(k.pop(700 + i * 200), S.word(0, 6) + i * 0.22, 0.35)
    k.put(k.boing(180, 700, 0.55), S.st(1) - 0.05, 0.35)
    k.put(k.ding(1320), S.st(2) + 0.7, 0.18); k.put(k.ding(1480), S.st(2) + 0.9, 0.18); k.put(k.ding(1760), S.st(3) + 1.0, 0.2)
    for j in range(10): k.put(k.thump(), S.st(2) + j * 0.62, 0.25)
    k.put(k.slide(400, 1100, 0.35), S.st(4) + 0.1, 0.18)
    k.put(k.pop(1000), S.st(5) + 0.2, 0.3)
    k.put(k.shiver(1.6), S.st(6) + 0.2, 0.15)
    k.put(k.whoosh(0.8), S.st(8) - 0.2, 0.3)
    for j in range(4): k.put(k.beep(0.08), S.st(8) - 0.2 + j * 0.5, 0.06)
    k.put(k.beep(1.6), S.word(8, 6), 0.07)
    k.put(k.slide(500, 120, 0.7), S.st(9) + 0.1, 0.22)
    k.put(k.thump(), S.st(9) + 0.55, 0.8)
    k.put(k.boing(300, 500, 0.3), S.st(10) + 0.2, 0.2)
    k.put(k.slide(700, 350, 0.25), S.st(11) + 0.3, 0.15)
    k.put(k.ding(1568), S.st(12) - 0.1, 0.2)
