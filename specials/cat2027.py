"""New Year Short: a lazy cartoon cat crosses the 2026 | 2027 line on the sofa, drags its blanket over,
and flops down exactly the same. "2027: a new me!!"   1080x1920, 30 fps.

    python3 cat2027.py stills 0 2.5 5 7 9 10.5 12     -> PNGs in out/
    python3 cat2027.py video                          -> out/cat_2027_new_me.mp4
"""
import math, os, subprocess, sys
import numpy as np
import cairocffi as cairo

W, H, FPS, DUR = 1080, 1920, 30, 12.6
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
LINE_X = 540
CAT_S = 1.2

INK = (0.20, 0.14, 0.11)
CREAM = (0.95, 0.90, 0.81)
CREAM_SH = (0.86, 0.78, 0.66)
POINT = (0.29, 0.20, 0.16)
PINK = (0.93, 0.62, 0.66)
EYE = (0.42, 0.74, 0.95)
RED = (0.83, 0.12, 0.29)
LILAC = (0.80, 0.71, 0.78)
LILAC_D = (0.67, 0.57, 0.66)


# ---------- helpers
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, k): return a + (b - a) * k
def seg(t, t0, t1): return ease((t - t0) / (t1 - t0))


def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path()


def ellipse(c, x, y, rx, ry, ang=0.0):
    c.save(); c.translate(x, y); c.rotate(math.radians(ang)); c.scale(rx, ry)
    c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()


def fill_stroke(c, rgb, lw=5, ink=INK):
    c.set_source_rgb(*rgb); c.fill_preserve(); c.set_source_rgb(*ink); c.set_line_width(lw); c.stroke()


# ---------- background (drawn once)
def background():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    g = cairo.LinearGradient(0, 0, 0, 1100); g.add_color_stop_rgb(0, .86, .84, .80); g.add_color_stop_rgb(1, .78, .75, .70)
    c.set_source(g); c.paint()
    rng0 = np.random.default_rng(5)
    # big window: night sky, far hills and buildings, mullions, sheer curtains
    wx, wy, ww, wh = 40, 120, 1000, 800
    g = cairo.LinearGradient(0, wy, 0, wy + wh); g.add_color_stop_rgb(0, .07, .09, .22); g.add_color_stop_rgb(.7, .20, .20, .40); g.add_color_stop_rgb(1, .42, .32, .45)
    c.rectangle(wx, wy, ww, wh); c.set_source(g); c.fill()
    for i in range(70):
        c.arc(wx + rng0.uniform(0, ww), wy + rng0.uniform(0, 420), rng0.uniform(1, 2.6), 0, 2 * math.pi); c.set_source_rgba(1, 1, .9, rng0.uniform(.3, .9)); c.fill()
    c.set_source_rgba(.10, .10, .20, .9); c.move_to(wx, wy + 520)
    for i in range(11): c.line_to(wx + i * 100, wy + 470 + 40 * math.sin(i * 1.3))
    c.line_to(wx + ww, wy + wh); c.line_to(wx, wy + wh); c.close_path(); c.fill()
    rng = np.random.default_rng(3)
    for i in range(14):
        bx = wx + i * 75 + rng.uniform(-10, 10); bh = rng.uniform(80, 220); bw = rng.uniform(50, 80)
        c.rectangle(bx, wy + wh - bh, bw, bh); c.set_source_rgba(.13, .13, .22, 1); c.fill()
        for wy2 in np.arange(wy + wh - bh + 12, wy + wh - 10, 22):
            for wx2 in np.arange(bx + 8, bx + bw - 10, 16):
                if rng.random() < .45: c.rectangle(wx2, wy2, 8, 10); c.set_source_rgba(1, .85, .45, .85); c.fill()
    c.set_source_rgb(.93, .93, .92)
    for x in (wx, wx + 330, wx + 665, wx + ww - 14): c.rectangle(x, wy, 14, wh); c.fill()
    c.rectangle(wx, wy + 300, ww, 12); c.fill()
    for i in range(0, W, 26):        # sheer curtain folds
        c.rectangle(i, 90, 13, 860); c.set_source_rgba(1, 1, 1, .10 + .06 * math.sin(i * .07)); c.fill()
    c.rectangle(0, 80, W, 22); c.set_source_rgb(.55, .52, .48); c.fill()
    # wall below window
    c.rectangle(0, 940, W, 200); c.set_source_rgb(.80, .77, .72); c.fill()
    # sofa: back, seat, front
    rrect(c, -60, 820, W + 120, 300, 70); fill_stroke(c, (.78, .62, .16), 6)
    for x in (-40, 360, 740):
        rrect(c, x, 850, 400, 230, 60); c.set_source_rgba(1, .9, .5, .10); c.fill()
    rrect(c, -60, 1060, W + 120, 210, 50); fill_stroke(c, (.84, .68, .20), 6)
    c.rectangle(-10, 1245, W + 20, 190); fill_stroke(c, (.68, .52, .10), 6)
    c.move_to(540, 1070); c.line_to(540, 1250); c.set_source_rgba(0, 0, 0, .15); c.set_line_width(4); c.stroke()
    # floor + coffee table (rounded white top in front)
    c.rectangle(0, 1430, W, H - 1430); c.set_source_rgb(.62, .50, .40); c.fill()
    for y in range(1460, H, 70): c.rectangle(0, y, W, 3); c.set_source_rgba(0, 0, 0, .10); c.fill()
    ellipse(c, 540, 1900, 760, 300); c.set_source_rgba(0, 0, 0, .18); c.fill()
    ellipse(c, 540, 1860, 740, 290); fill_stroke(c, (.96, .95, .93), 6)
    return s


# ---------- cat poses (offsets from body centre, cat faces right)
LOUNGE = dict(rx=155, ry=74, ang=-8, hx=150, hy=-92, hr=78, ht=-8,
              legs=[(85, -35, 92, -165), (-95, 0, -165, -60), (115, -25, 145, -150), (-70, 22, -145, 8)],
              tail=[(-150, 20), (-205, 55), (-195, 115), (-135, 122)])
SIT = dict(rx=118, ry=86, ang=-35, hx=95, hy=-150, hr=78, ht=0,
           legs=[(60, 10, 72, 122), (-60, 30, -25, 112), (90, 10, 108, 122), (-38, 42, 5, 116)],
           tail=[(-105, 40), (-175, 90), (-125, 135), (-55, 125)])
WALK = dict(rx=165, ry=66, ang=0, hx=185, hy=-55, hr=74, ht=6,
            legs=[(110, 25, 112, 116), (-115, 25, -118, 116), (135, 25, 140, 116), (-90, 25, -88, 116)],
            tail=[(-160, -5), (-225, -60), (-235, -140), (-190, -172)])


def mix_pose(a, b, k):
    out = {}
    for key, va in a.items():
        vb = b[key]
        if key == "legs": out[key] = [tuple(lerp(p, q, k) for p, q in zip(la, lb)) for la, lb in zip(va, vb)]
        elif key == "tail": out[key] = [(lerp(p[0], q[0], k), lerp(p[1], q[1], k)) for p, q in zip(va, vb)]
        else: out[key] = lerp(va, vb, k)
    return out


def leg(c, x0, y0, x1, y1, far):
    mx, my = lerp(x0, x1, .55), lerp(y0, y1, .55)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for lw, col in ((40, INK), (32, CREAM_SH if far else CREAM)):
        c.move_to(x0, y0); c.line_to(mx, my); c.set_source_rgb(*col); c.set_line_width(lw); c.stroke()
    for lw, col in ((40, INK), (32, POINT)):
        c.move_to(mx, my); c.line_to(x1, y1); c.set_source_rgb(*col); c.set_line_width(lw); c.stroke()


def draw_cat(c, cx, cy, P, eye=1.0, look=(0, 0), yawn=0.0, smile=0.0, ear=0.0, wag=0.0):
    c.save(); c.translate(cx, cy); c.scale(CAT_S, CAT_S)
    L = P["legs"]
    leg(c, *L[0], True); leg(c, *L[1], True)
    # tail (dark), wagging tip
    t = P["tail"]; tw = 25 * math.sin(wag)
    c.move_to(*t[0]); c.curve_to(t[1][0], t[1][1], t[2][0] + tw, t[2][1], t[3][0] + tw * 1.4, t[3][1])
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_source_rgb(*INK); c.set_line_width(34); c.stroke_preserve(); c.set_source_rgb(*POINT); c.set_line_width(26); c.stroke()
    # body with soft back shading
    ellipse(c, 0, 0, P["rx"], P["ry"], P["ang"])
    g = cairo.LinearGradient(0, -P["ry"], 0, P["ry"]); g.add_color_stop_rgb(0, *CREAM_SH); g.add_color_stop_rgb(.55, *CREAM); g.add_color_stop_rgb(1, *CREAM)
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(5); c.stroke()
    leg(c, *L[2], False); leg(c, *L[3], False)
    # head
    hx, hy, r = P["hx"], P["hy"], P["hr"]
    c.save(); c.translate(hx, hy); c.rotate(math.radians(P["ht"]))
    for sx in (-1, 1):                       # ears
        tip = (sx * r * .62, -r * (1.25 + .12 * ear))
        c.move_to(sx * r * .15, -r * .78); c.line_to(*tip); c.line_to(sx * r * .92, -r * .30); c.close_path()
        fill_stroke(c, POINT, 5)
        c.move_to(sx * r * .30, -r * .72); c.line_to(tip[0] * .9, tip[1] * .82); c.line_to(sx * r * .78, -r * .38); c.close_path()
        c.set_source_rgb(*PINK); c.fill()
    ellipse(c, 0, 0, r * 1.05, r * .95); fill_stroke(c, CREAM, 5)
    ellipse(c, 0, 0, r * 1.05, r * .95); c.save(); c.clip()   # Siamese mask
    g = cairo.RadialGradient(0, r * .25, 0, 0, r * .25, r * .95)
    g.add_color_stop_rgba(0, *POINT, 1); g.add_color_stop_rgba(.55, *POINT, .85); g.add_color_stop_rgba(1, *POINT, 0)
    c.set_source(g); c.paint(); c.restore()
    for sx in (-1, 1):                       # eyes
        ex, ey = sx * r * .40, -r * .08
        ellipse(c, ex, ey, r * .23, r * .24 * max(eye, .06)); fill_stroke(c, EYE if eye > .15 else POINT, 4)
        if eye > .15:
            ellipse(c, ex + look[0], ey + look[1], r * .07, r * .17 * eye); c.set_source_rgb(.05, .05, .08); c.fill()
            c.arc(ex + look[0] + 5, ey + look[1] - r * .08 * eye, 5, 0, 2 * math.pi); c.set_source_rgb(1, 1, 1); c.fill()
            if eye < .9:                     # sleepy lid
                c.rectangle(ex - r * .3, ey - r * .3, r * .6, r * .3 * (1 - eye) + 2); c.set_source_rgb(*POINT); c.fill()
    c.move_to(-9, r * .22); c.line_to(9, r * .22); c.line_to(0, r * .33); c.close_path(); c.set_source_rgb(.95, .55, .6); c.fill()
    if yawn > .02:
        ellipse(c, 0, r * .50, r * .20, r * .26 * yawn); fill_stroke(c, (.55, .12, .2), 4)
        ellipse(c, 0, r * .58 + r * .08 * yawn, r * .12, r * .08 * yawn); c.set_source_rgb(.95, .55, .6); c.fill()
    else:
        c.set_source_rgb(.98, .93, .88); c.set_line_width(4)
        c.move_to(0, r * .33); c.curve_to(-6, r * (.45 + .06 * smile), -22, r * (.45 + .04 * smile), -28, r * (.36 - .04 * smile)); c.stroke()
        c.move_to(0, r * .33); c.curve_to(6, r * (.45 + .06 * smile), 22, r * (.45 + .04 * smile), 28, r * (.36 - .04 * smile)); c.stroke()
    c.set_source_rgba(1, 1, 1, .85); c.set_line_width(2.5)
    for sx in (-1, 1):
        for k in (-1, 0, 1):
            c.move_to(sx * r * .45, r * (.32 + k * .07)); c.line_to(sx * r * 1.35, r * (.28 + k * .16)); c.stroke()
    c.restore(); c.restore()


# ---------- blanket
def draw_blanket(c, x, y, rx, ry, rot, wob, phase):
    rx, ry = rx * 1.28, ry * 1.28
    pts = []
    for i in range(14):
        a = 2 * math.pi * i / 14
        k = 1 + .10 * math.sin(3 * a + 1) + .06 * math.sin(5 * a) + wob * math.sin(4 * a + phase)
        pts.append((x + rx * k * math.cos(a), y + ry * k * math.sin(a) * (0.75 if math.sin(a) > 0 else 1.0)))
    c.save(); c.translate(x, y); c.rotate(math.radians(rot)); c.translate(-x, -y)
    n = len(pts)
    c.move_to(*[(a + b) / 2 for a, b in zip(pts[0], pts[1])])
    for i in range(1, n + 1):
        p, q = pts[i % n], pts[(i + 1) % n]
        c.curve_to(p[0], p[1], p[0], p[1], (p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    c.close_path(); path = c.copy_path()
    g = cairo.LinearGradient(0, y - ry, 0, y + ry); g.add_color_stop_rgb(0, .86, .78, .84); g.add_color_stop_rgb(1, *LILAC)
    c.set_source(g); c.fill_preserve(); c.save(); c.clip()
    c.set_source_rgba(*LILAC_D, .7); c.set_line_width(3); c.set_dash([10, 8])   # quilt stitching
    for k in range(-12, 13):
        c.move_to(x + k * 45 - 300, y - 300); c.line_to(x + k * 45 + 300, y + 300); c.stroke()
        c.move_to(x + k * 45 + 300, y - 300); c.line_to(x + k * 45 - 300, y + 300); c.stroke()
    c.set_dash([]); c.restore()
    c.new_path(); c.append_path(path); c.set_source_rgb(*INK); c.set_line_width(5); c.stroke()
    c.restore()


# ---------- overlay: split line, year labels, caption, Zzz
def outlined(c, txt, x, y, size, fill, family="Inter Display Black", stroke=12, weight=cairo.FONT_WEIGHT_NORMAL, alpha=1.0, scale=1.0):
    c.save(); c.select_font_face(family, cairo.FONT_SLANT_NORMAL, weight); c.set_font_size(size * scale)
    xb, yb, ew, eh, _, _ = c.text_extents(txt); c.move_to(x - ew / 2 - xb, y - eh / 2 - yb)
    c.text_path(txt); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_source_rgba(1, 1, 1, alpha); c.set_line_width(stroke); c.stroke_preserve()
    c.set_source_rgba(*fill, alpha); c.fill(); c.restore()


def overlay(c, t):
    c.set_source_rgba(0, 0, 0, .25); c.rectangle(LINE_X - 4, 330, 12, 1330); c.fill()
    c.set_source_rgb(1, 1, 1); c.rectangle(LINE_X - 5, 330, 10, 1330); c.fill()
    c.set_source_rgb(*INK)
    for y in range(345, 1650, 46): c.rectangle(LINE_X - 2, y, 4, 16); c.fill()
    pulse = 1 + .08 * math.sin(math.pi * clamp((t - 2.3) / .5)) if 2.3 < t < 2.8 else 1
    outlined(c, "2026", 290, 262, 118, RED)
    outlined(c, "2027", 790, 252, 118, RED, scale=pulse)
    if t > 9.9:                                    # caption pop-in
        k = clamp((t - 9.9) / .35); s = 1 + .25 * math.sin(math.pi * k) * (1 - k) + (0 if k >= 1 else -.4 * (1 - k))
        c.save(); c.translate(540, 560); c.scale(max(s, .01), max(s, .01))
        rrect(c, -330, -62, 660, 124, 40); c.set_source_rgba(1, 1, 1, .92); c.fill()
        outlined(c, "2027: a new me!!", 0, 0, 76, INK, family="Fredoka", stroke=0, weight=cairo.FONT_WEIGHT_BOLD)
        c.restore()
    if t > 11.6:                                   # Zzz
        for i in range(3):
            tt = (t - 11.6 - i * .4)
            if tt < 0: continue
            a = clamp(1 - tt / 1.8)
            outlined(c, "z", 900 + 30 * tt + i * 10, 900 - 70 * tt - i * 30, 44 + i * 14, (.35, .45, .8),
                     family="Fredoka", stroke=6, weight=cairo.FONT_WEIGHT_BOLD, alpha=a)


# ---------- fireworks (only on the 2027 side of the window)
BURSTS = [(5.55, 800, 360, (1.0, .80, .25)), (5.85, 640, 470, (1.0, .40, .60)), (6.25, 930, 300, (.45, .85, 1.0)),
          (6.9, 730, 400, (1.0, .80, .25)), (7.6, 880, 480, (.70, 1.0, .55)), (8.4, 660, 330, (1.0, .40, .60)),
          (9.3, 820, 420, (.45, .85, 1.0)), (10.4, 700, 300, (1.0, .80, .25)), (11.4, 900, 380, (1.0, .40, .60))]


def fireworks(c, t):
    c.save(); c.rectangle(LINE_X + 8, 120, 1040 - LINE_X - 8, 700); c.clip()
    for t0, x, y, col in BURSTS:
        age = t - t0
        if age < -0.45 or age > 1.6: continue
        if age < 0:                                   # rising rocket
            k = (age + .45) / .45; c.arc(x, lerp(820, y, k), 5, 0, 2 * math.pi); c.set_source_rgba(1, .95, .8, .9); c.fill(); continue
        if age < .12:                                 # flash
            c.arc(x, y, 90, 0, 2 * math.pi); c.set_source_rgba(1, 1, .9, .35 * (1 - age / .12)); c.fill()
        r = 175 * (1 - math.exp(-age * 4.5)); a = clamp(1 - age / 1.6) ** 1.3; drop = 40 * age * age
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(26):
            th = 2 * math.pi * i / 26 + t0
            x1, y1 = x + r * math.cos(th), y + r * math.sin(th) + drop
            x0, y0 = x + r * .72 * math.cos(th), y + r * .72 * math.sin(th) + drop * .8
            c.move_to(x0, y0); c.line_to(x1, y1); c.set_source_rgba(*col, a * .9); c.set_line_width(6); c.stroke()
            c.arc(x1, y1, 4.5, 0, 2 * math.pi); c.set_source_rgba(1, 1, .95, a); c.fill()
    c.restore()


# ---------- timeline
def state(t):
    """Cat and blanket parameters at time t."""
    walk_k = seg(t, 3.5, 4.1)
    if t < 2.9:
        P, cx, cy = LOUNGE, 255, 1110
    elif t < 3.5:
        k = seg(t, 2.9, 3.5); P = mix_pose(LOUNGE, SIT, k); cx, cy = lerp(255, 270, k), lerp(1110, 1020, k)
    elif t < 4.1:
        P = mix_pose(SIT, WALK, walk_k); cx, cy = lerp(270, 290, walk_k), lerp(1020, 1030, walk_k)
    elif t < 6.4:
        k = (t - 4.1) / 2.3; cx = lerp(290, 690, k); cy = 1030 - 6 * abs(math.sin(t * 11.5))
        P = dict(WALK); ph = t * 11.5
        P["legs"] = [(x0, y0, x1 + 26 * math.sin(ph + o), y1 - 10 * max(0, math.sin(ph + o)))
                     for (x0, y0, x1, y1), o in zip(WALK["legs"], (0, math.pi, math.pi, 0))]
    elif t < 7.6:
        k = seg(t, 6.4, 7.6); P = mix_pose(WALK, LOUNGE, k); cx, cy = lerp(690, 690, k), lerp(1030, 1110, k)
    else:
        P, cx, cy = LOUNGE, 690, 1110
    breathe = 1 + .015 * math.sin(t * 3.2)
    P = dict(P); P["ry"] = P["ry"] * breathe
    if t < 2.9:          # lazy paw kneading in 2026
        P["legs"] = list(P["legs"]); x0, y0, x1, y1 = P["legs"][2]; P["legs"][2] = (x0, y0, x1, y1 + 10 * math.sin(t * 5))
    # face
    look = (0, 0); eye = 1.0; ear = 0; smile = 0; yawn = 0
    if 2.2 < t < 6.5: look = (lerp(0, 8, seg(t, 2.2, 2.5)), -2); ear = seg(t, 2.2, 2.5)
    if t < 2.2: eye = .75
    if 8.6 < t < 10.1: eye = lerp(1, .6, seg(t, 8.6, 9.2)); smile = seg(t, 8.6, 9.2)
    if t >= 10.1:
        yawn = math.sin(math.pi * clamp((t - 10.85) / 1.1)) if t > 10.85 else 0; eye = lerp(.6, 0, seg(t, 10.85, 11.3))
        smile = 1
    # blanket: heap on 2027, wiggles while the cat burrows, then flattens over its back half
    if t < 6.2: bx, by, brx, bry, brot, wob = 810, 1110, 175, 112, 0, 0
    elif t < 7.8: bx, by, brx, bry, brot, wob = 810, 1110, 175, 112, 4 * math.sin(t * 13), .07
    else:
        k = seg(t, 7.8, 8.6); bx, by, brx, bry = lerp(810, 590, k), lerp(1110, 1150, k), lerp(175, 205, k), lerp(112, 88, k)
        brot, wob = lerp(0, -4, k), .05 * (1 - k)
    return dict(P=P, cx=cx, cy=cy, eye=eye, look=look, ear=ear, smile=smile, yawn=yawn,
                wag=t * (6 if 7.6 < t < 9 else 2.5), blanket=(bx, by, brx, bry, brot, wob, t * 13))


def frame(c, bg, t):
    c.set_source_surface(bg, 0, 0); c.paint()
    fireworks(c, t)
    s = state(t)
    ellipse(c, s["cx"], 1215, 240, 26); c.set_source_rgba(0, 0, 0, .10); c.fill()      # soft shadow on the seat
    draw_cat(c, s["cx"], s["cy"], s["P"], eye=s["eye"], look=s["look"], yawn=s["yawn"], smile=s["smile"], ear=s["ear"], wag=s["wag"])
    draw_blanket(c, *s["blanket"])
    overlay(c, t)


# ---------- sound (no music: room tone, paws, blanket rustle, meows, pops)
def soundtrack(path):
    SR = 48000; N = int(SR * DUR); L = np.zeros(N); R = np.zeros(N); rng = np.random.default_rng(11)
    from scipy import signal

    def put(x, at, g=1.0, pan=0.0):
        a = int(at * SR); x = x[:N - a]; L[a:a + len(x)] += x * g * (1 - max(0, pan)); R[a:a + len(x)] += x * g * (1 + min(0, pan))

    def bp(x, lo, hi): b, a = signal.butter(2, [lo / (SR / 2), hi / (SR / 2)], "band"); return signal.lfilter(b, a, x)

    def meow(at, f0, f1, f2, d, g, pan):
        n = int(d * SR); tt = np.arange(n) / SR; k = tt / d
        f = np.where(k < .4, lerp(f0, f1, k / .4), lerp(f1, f2, (k - .4) / .6))
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = sum(np.sin(ph * h) / h ** 1.2 for h in range(1, 12))
        x = bp(x, 500, 1800) * 1.4 + bp(x, 2200, 3600) * .6
        env = np.minimum(1, k / .08) * np.minimum(1, (1 - k) / .3)
        put(x * env / np.abs(x).max(), at, g, pan)

    def thud(at, g, pan):
        n = int(.12 * SR); tt = np.arange(n) / SR
        x = bp(rng.normal(size=n), 80, 600) * np.exp(-tt * 45); put(x / np.abs(x).max(), at, g, pan)

    def rustle(at, d, g, pan):
        n = int(d * SR); tt = np.arange(n) / SR
        x = bp(rng.normal(size=n), 1500, 7000) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 3.3 * tt))) * np.minimum(1, np.minimum(tt / .1, (d - tt) / .2))
        put(x / np.abs(x).max(), at, g, pan)

    def pop(at, f, g):
        n = int(.1 * SR); tt = np.arange(n) / SR
        put(np.sin(2 * np.pi * np.cumsum(f * (1 + 2 * np.exp(-tt * 60))) / SR) * np.exp(-tt * 40), at, g)

    def chime(at, f, g):
        n = int(1.2 * SR); tt = np.arange(n) / SR
        put((np.sin(2 * np.pi * f * tt) + .4 * np.sin(2 * np.pi * 2.76 * f * tt)) * np.exp(-tt * 4), at, g)

    # --- "Happy New Year!" vocals (Kokoro TTS, Apache-2.0): countdown, crowd shout, choir pad
    from kokoro_onnx import Kokoro
    from scipy.signal import resample_poly
    kk = Kokoro(os.path.expanduser("/home/claude/tts/kokoro-v1.0.onnx"), "/home/claude/tts/voices-v1.0.bin")

    def say(text, voice, speed=1.0, rate=1.0):
        a, sr = kk.create(text, voice=voice, speed=speed, lang="en-us")
        a = resample_poly(a, 2, 1)                   # 24k -> 48k
        if rate != 1.0: a = resample_poly(a, 100, int(100 * rate))   # pitch/speed shift (chipmunk-ish up)
        i = np.where(np.abs(a) > .02)[0]; a = a[max(0, i[0] - 200):i[-1] + 2000] if len(i) else a
        return a / (np.abs(a).max() + 1e-9)

    crowd = [("af_heart", 1.0), ("am_michael", .97), ("af_bella", 1.04), ("am_adam", 1.0), ("bf_emma", 1.06),
             ("am_puck", .98), ("af_nicole", 1.02), ("bm_george", .96), ("af_sky", 1.08), ("am_liam", 1.01)]
    for word, at in (("Three!", 4.25), ("Two!", 4.75), ("One!", 5.25)):
        for j, (v, r) in enumerate(crowd[:5]):
            put(say(word, v, 1.05, r), at + rng.uniform(0, .05), .16, -.6 + .3 * j)
    for j, (v, r) in enumerate(crowd):              # the big group shout as the cat crosses into 2027
        put(say("Happy New Year!", v, 1.1, r), 5.5 + rng.uniform(0, .07), .17, -.8 + .18 * j)
    for j, (v, r) in enumerate(crowd[::2]):         # an echo of it from far away while the cat settles
        put(bp(say("Happy New Year!", v, 1.0, r), 300, 3000), 8.2 + rng.uniform(0, .1), .07, .5 - .25 * j)
    put(say("Happy New Year!", "af_heart", .95, 1.12), 9.95, .45, .1)   # sweet single voice with the caption

    def cheer(at, d, g):
        n = int(d * SR); tt = np.arange(n) / SR
        x = bp(rng.normal(size=n), 400, 4000) * np.minimum(1, tt / .15) * np.exp(-tt * 1.4)
        x += bp(rng.normal(size=n), 2000, 6000) * .4 * np.abs(np.sin(2 * np.pi * 9 * tt)) * np.exp(-tt * 2)
        put(x / np.abs(x).max(), at, g)

    def boom(at, g, pan):
        n = int(1.4 * SR); tt = np.arange(n) / SR
        x = bp(rng.normal(size=n), 40, 300) * np.exp(-tt * 5) + bp(rng.normal(size=n), 2000, 8000) * (rng.random(n) > .985) * np.exp(-tt * 2) * 3
        put(x / np.abs(x).max(), at, g, pan)

    def horn(at, g):
        n = int(.7 * SR); tt = np.arange(n) / SR; f = 420 + 60 * tt
        ph = 2 * np.pi * np.cumsum(f) / SR; x = sum(np.sign(np.sin(ph * h)) / h for h in (1, 2, 3))
        put(bp(x, 300, 3000) * np.minimum(1, tt / .03) * np.minimum(1, (.7 - tt) / .1), at, g, .3)

    cheer(5.5, 3.0, .35); horn(5.65, .18); horn(6.1, .12)
    for t0, x, _, _ in BURSTS: boom(t0, .30, (x - 540) / 600)

    def note(m): return 440 * 2 ** ((m - 69) / 12)

    def choir_voice(f0, n, seed):
        g = np.random.default_rng(seed); tt = np.arange(n) / SR
        ph = 2 * np.pi * np.cumsum(f0 * (1 + .005 * np.sin(2 * np.pi * 5.2 * tt + g.uniform(0, 6)))) / SR
        x = sum(np.sin(h * ph + g.uniform(0, 6)) / h ** 1.15 for h in range(1, int(4000 // f0) + 1))
        return sum(bp(x, f / 1.12, f * 1.12) * 10 ** (gdb / 20) for f, gdb in ((730, 0), (1090, -5), (2440, -14)))

    choir = np.zeros(N)                             # warm "aah" choir: C - F - G - C under the celebration
    for ci, chord in enumerate([[60, 64, 67, 72], [60, 65, 69, 72], [59, 62, 67, 74], [60, 64, 67, 76]]):
        st = 5.4 + ci * 1.8; n = int(2.6 * SR); tt = np.arange(n) / SR
        seg = sum(choir_voice(note(m) * (1 + d), n, 10 * ci + j) for j, m in enumerate(chord) for d in (-.005, .005))
        env = np.minimum(tt / .5, 1) * np.clip((2.6 - tt) / .8, 0, 1)
        a = int(st * SR); e = min(N, a + n); choir[a:e] += (seg * env)[:e - a]
    ir = rng.normal(size=int(2.5 * SR)) * np.exp(-np.arange(int(2.5 * SR)) / SR * 2.8)
    choir = signal.fftconvolve(choir, ir)[:N] * .04 + choir * .5
    tN = np.arange(N) / SR; fade = np.clip((tN - 5.3) / .6, 0, 1) * np.clip((DUR - tN) / 1.2, 0, 1)
    choir = choir / (np.abs(choir).max() + 1e-9) * fade
    L += choir * .16; R += np.roll(choir, 900) * .16

    room = bp(rng.normal(size=N), 60, 400) * .015 + bp(rng.normal(size=N), 2000, 6000) * .002
    L += room; R += room
    meow(0.35, 520, 640, 560, .30, .35, -.4)              # sleepy little "mrr"
    chime(2.3, 1568, .22)                                  # "!" — 2027 catches its eye
    meow(2.45, 600, 820, 700, .42, .45, -.3)               # "mrrp?"
    for i, st in enumerate(np.arange(4.15, 6.35, .272)):  # soft paws on the cushion
        thud(st, .30, -.4 + .8 * i / 8)
    chime(5.25, 2093, .12); chime(5.29, 2637, .08)         # crossing into 2027
    rustle(6.2, 1.8, .40, .3); rustle(7.8, .9, .25, .1)    # burrowing in the blanket
    thud(7.55, .45, .2)                                    # flop
    pop(9.9, 900, .45); chime(10.0, 1319, .18)             # caption
    meow(10.9, 760, 560, 300, 1.0, .35, .25)              # big yawn
    out = np.stack([L, R], 1); out /= max(1e-6, np.abs(out).max()) / 0.85
    import soundfile as sf
    sf.write(path, out.astype(np.float32), SR)


def main():
    os.makedirs(OUT, exist_ok=True); bg = background()
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    if sys.argv[1] == "stills":
        for ts in sys.argv[2:]:
            frame(c, bg, float(ts)); surf.write_to_png(os.path.join(OUT, f"still_{float(ts):05.2f}.png"))
        return
    wav = os.path.join(OUT, "audio.wav"); soundtrack(wav)
    mp4 = os.path.join(OUT, "cat_2027_new_me.mp4")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)):
        frame(c, bg, i / FPS); surf.flush(); ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close(); ff.wait(); print(mp4)


if __name__ == "__main__":
    main()
