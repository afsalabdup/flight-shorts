"""Flat-vector cartoon kit (Cairo): characters, props, underwater set, captions."""
import math
import random

import cairo

W, H = 1080, 1920
INK = (0.13, 0.09, 0.22)
FONT = "Fredoka"


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, u): return a + (b - a) * u
def ease_out_back(x, k=1.70158):
    x = clamp(x); x -= 1
    return 1 + (k + 1) * x ** 3 + k * x ** 2
def pulse(t, t0, dur=0.35):
    """0 -> 1 -> 0 bump starting at t0."""
    u = (t - t0) / dur
    return math.sin(math.pi * u) if 0 <= u <= 1 else 0.0
def hexc(h, a=1.0):
    h = h.lstrip("#"); return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


def fill_stroke(c, color, lw=7, ink=INK, alpha=1.0):
    c.set_source_rgba(*color[:3], (color[3] if len(color) > 3 else 1) * alpha); c.fill_preserve()
    if lw:
        c.set_source_rgba(*ink, alpha); c.set_line_width(lw); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    else:
        c.new_path()


def ellipse(c, x, y, rx, ry):
    c.save(); c.translate(x, y); c.scale(rx, ry); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()


def rounded(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()


def heart_path(c, x, y, s):
    c.move_to(x, y + 0.35 * s)
    c.curve_to(x - 1.1 * s, y - 0.35 * s, x - 0.45 * s, y - 1.05 * s, x, y - 0.5 * s)
    c.curve_to(x + 0.45 * s, y - 1.05 * s, x + 1.1 * s, y - 0.35 * s, x, y + 0.35 * s)
    c.close_path()


def text(c, s, x, y, size, color=(1, 1, 1, 1), weight=cairo.FONT_WEIGHT_BOLD, anchor="mm", stroke=0, stroke_col=INK, alpha=1.0):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, weight); c.set_font_size(size)
    xb, yb, tw, th, xa, ya = c.text_extents(s)
    fe = c.font_extents()
    ox = {"l": 0, "m": -tw / 2 - xb, "r": -tw - xb}[anchor[0]]
    oy = {"t": fe[0], "m": (fe[0] - fe[1]) / 2, "b": 0}[anchor[1]]
    c.move_to(x + ox, y + oy); c.text_path(s)
    if stroke:
        c.set_source_rgba(*stroke_col, alpha); c.set_line_width(stroke); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgba(*color[:3], (color[3] if len(color) > 3 else 1) * alpha); c.fill()
    return tw


def text_width(c, s, size, weight=cairo.FONT_WEIGHT_BOLD):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, weight); c.set_font_size(size)
    return c.text_extents(s)[4]


# ---------------------------------------------------------------- face parts
def eye(c, x, y, r, look=(0, 0), blink=0.0, lid_col=None, size_k=1.0, pupil_k=0.48):
    r *= size_k
    ellipse(c, x, y, r * 0.9, r); fill_stroke(c, (1, 1, 1, 1), 6)
    px, py = x + look[0] * r * 0.38, y + look[1] * r * 0.38
    ellipse(c, px, py, r * pupil_k, r * pupil_k * 1.08); c.set_source_rgba(*INK, 1); c.fill()
    ellipse(c, px + r * 0.17, py - r * 0.2, r * 0.15, r * 0.15); c.set_source_rgba(1, 1, 1, 1); c.fill()
    ellipse(c, px - r * 0.12, py + r * 0.18, r * 0.06, r * 0.06); c.set_source_rgba(1, 1, 1, 0.9); c.fill()
    if blink > 0.02 and lid_col:
        c.save(); ellipse(c, x, y, r * 0.9, r); c.clip()
        c.rectangle(x - r, y - r - 2, 2 * r, 2 * r * blink + 2); c.set_source_rgba(*lid_col[:3], 1); c.fill()
        c.restore()
        if blink > 0.5:
            c.move_to(x - r * 0.85, y - r + 2 * r * blink); c.line_to(x + r * 0.85, y - r + 2 * r * blink)
            c.set_source_rgba(*INK, 1); c.set_line_width(6); c.stroke()
        ellipse(c, x, y, r * 0.9, r); c.set_source_rgba(*INK, 1); c.set_line_width(6); c.stroke()


def brow(c, x, y, w, angle, lift=0):
    c.save(); c.translate(x, y - lift); c.rotate(angle)
    c.move_to(-w / 2, 0); c.curve_to(-w / 4, -w * 0.18, w / 4, -w * 0.18, w / 2, 0)
    c.set_source_rgba(*INK, 1); c.set_line_width(11); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke(); c.restore()


def mouth(c, x, y, w, shape="smile", open_=0.0):
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    if open_ > 0.08 or shape in ("o", "open", "shock"):
        o = max(open_, {"o": 0.5, "open": 0.6, "shock": 1.0}.get(shape, 0))
        rx = w * (0.32 if shape == "o" else 0.42 + 0.1 * o); ry = w * (0.12 + 0.36 * o)
        c.save(); ellipse(c, x, y + ry * 0.4, rx, ry); fill_stroke(c, hexc("#5a1236"), 6)
        ellipse(c, x, y + ry * 0.4, rx, ry); c.clip()
        ellipse(c, x, y + ry * 1.25, rx * 0.75, ry * 0.6); c.set_source_rgba(*hexc("#ff6f91")[:3], 1); c.fill()
        c.rectangle(x - rx, y + ry * 0.4 - ry - 2, 2 * rx, ry * 0.32); c.set_source_rgba(1, 1, 1, 1); c.fill()   # teeth
        c.restore()
    elif shape == "frown":
        c.move_to(x - w / 2, y + w * 0.18); c.curve_to(x - w / 4, y - w * 0.1, x + w / 4, y - w * 0.1, x + w / 2, y + w * 0.18)
        c.set_source_rgba(*INK, 1); c.set_line_width(8); c.stroke()
    elif shape == "wavy":
        c.move_to(x - w / 2, y)
        for i in range(1, 5):
            c.line_to(x - w / 2 + w * i / 4, y + (8 if i % 2 else -8))
        c.set_source_rgba(*INK, 1); c.set_line_width(7); c.stroke()
    else:  # smile / grin
        big = shape == "grin"
        c.move_to(x - w / 2, y); c.curve_to(x - w / 4, y + w * (0.45 if big else 0.32), x + w / 4, y + w * (0.45 if big else 0.32), x + w / 2, y)
        if big:
            c.close_path(); fill_stroke(c, hexc("#5a1236"), 7)
        else:
            c.set_source_rgba(*INK, 1); c.set_line_width(8); c.stroke()


def sweat(c, x, y, s, a=1.0):
    c.move_to(x, y - s); c.curve_to(x + s * 0.9, y + s * 0.1, x + s * 0.6, y + s, x, y + s)
    c.curve_to(x - s * 0.6, y + s, x - s * 0.9, y + s * 0.1, x, y - s)
    fill_stroke(c, (0.62, 0.86, 1, 1), 4, alpha=a)


# ---------------------------------------------------------------- characters
OCTO = hexc("#ff7eb0"); OCTO_D = hexc("#e2558f"); OCTO_L = hexc("#ffb3d1")


def tentacle(c, bx, by, ang, length, width, t, phase, curl=1.0, col=OCTO, suckers=True, wave=1.0):
    pts = []; n = 22
    a = ang
    x, y = bx, by
    for i in range(n + 1):
        u = i / n
        pts.append((x, y, u))
        a += (math.sin(t * 3.2 + phase + u * 4.0) * 0.16 * wave + curl * 0.10 * u) * (1 if ang > math.pi / 2 else -1)
        x += math.cos(a) * length / n; y += math.sin(a) * length / n
    left, right = [], []
    for i, (x, y, u) in enumerate(pts):
        x2, y2, _ = pts[min(i + 1, n)]; x1, y1, _ = pts[max(i - 1, 0)]
        dx, dy = x2 - x1, y2 - y1; L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L; w = width * (1 - u * 0.82) / 2
        left.append((x + nx * w, y + ny * w)); right.append((x - nx * w, y - ny * w))
    c.move_to(*left[0])
    for p in left[1:]: c.line_to(*p)
    for p in reversed(right): c.line_to(*p)
    c.close_path(); fill_stroke(c, col, 6)
    if suckers:
        for i in range(3, n - 2, 3):
            x, y = right[i]; r = width * (1 - i / n * 0.8) * 0.16
            ellipse(c, x, y, r, r); fill_stroke(c, OCTO_L, 3)


def octopus(c, x, y, s, t, st):
    """st: look, blink, mouth, open, brows (angle), squash (sx, sy), xray, swim (0..1), tired, color, arms_up"""
    c.save(); c.translate(x, y); c.scale(s, s)
    sx, sy = st.get("squash", (1, 1)); c.scale(sx, sy)
    alpha = 0.35 if st.get("xray") else 1.0
    col = st.get("color", OCTO)
    swim = st.get("swim", 0.0)
    # tentacles behind
    base_y = 110
    for i in range(8):
        frac = (i + 0.5) / 8
        ang = math.radians(lerp(160, 20, frac)) if swim < 0.5 else math.radians(lerp(100, 80, frac))
        ang = lerp(math.radians(lerp(160, 20, frac)), math.radians(lerp(104, 76, frac)), smooth(swim))
        length = lerp(250, 300, abs(frac - 0.5) * 2) * (1 + 0.25 * swim)
        if st.get("crawl"):
            ang += math.sin(t * 9 + i * 1.3) * 0.25
        c.save()
        if alpha < 1: c.push_group()
        tentacle(c, lerp(-110, 110, frac) * 0.9, base_y, ang, length, 64, t, i * 0.9, curl=lerp(1.6, 0.3, swim),
                 col=col, wave=1.0 + 1.5 * swim)
        if alpha < 1: c.pop_group_to_source(); c.paint_with_alpha(alpha)
        c.restore()
    # mantle / head
    if alpha < 1: c.push_group()
    c.move_to(-150, 90)
    c.curve_to(-190, -60, -120, -230, 0, -235)
    c.curve_to(120, -230, 190, -60, 150, 90)
    c.curve_to(90, 150, -90, 150, -150, 90); c.close_path()
    grad = cairo.LinearGradient(0, -235, 0, 140)
    grad.add_color_stop_rgba(0, *col[:3], 1); grad.add_color_stop_rgba(1, *OCTO_D[:3], 1)
    c.set_source(grad); c.fill_preserve(); c.set_source_rgba(*INK, 1); c.set_line_width(7); c.stroke()
    for px, py, r in ((-70, -150, 16), (60, -175, 11), (95, -110, 13), (-105, -70, 9)):
        ellipse(c, px, py, r, r); c.set_source_rgba(*OCTO_D[:3], 0.8); c.fill()
    ellipse(c, -60, -190, 38, 18); c.set_source_rgba(1, 1, 1, 0.35); c.fill()   # shine
    if alpha < 1: c.pop_group_to_source(); c.paint_with_alpha(alpha)
    if st.get("xray"):
        st.get("xray_draw", lambda c: None)(c)
    # face
    look = st.get("look", (0, 0)); blink = st.get("blink", 0)
    ek = st.get("eye_k", 1.0)
    eye(c, -58, -10, 52, look, blink, col, ek); eye(c, 58, -10, 52, look, blink, col, ek)
    ba = st.get("brows", 0.0); lift = st.get("brow_lift", 0)
    brow(c, -60, -82, 60, ba, lift); brow(c, 60, -82, 60, -ba, lift)
    ellipse(c, -112, 40, 24, 13); c.set_source_rgba(1, 0.45, 0.6, 0.55); c.fill()
    ellipse(c, 112, 40, 24, 13); c.set_source_rgba(1, 0.45, 0.6, 0.55); c.fill()
    mouth(c, 0, 62, 54, st.get("mouth", "smile"), st.get("open", 0))
    if st.get("tired", 0) > 0:
        a = st["tired"]
        sweat(c, -150, -120 + (t * 60) % 40, 16, a); sweat(c, 165, -60 + (t * 70 + 20) % 40, 13, a)
    c.restore()


FISH = hexc("#ffb02e"); FISH_D = hexc("#f07c1b")


def doctor_fish(c, x, y, s, t, st):
    c.save(); c.translate(x, y); c.scale(s, s)
    flip = st.get("flip", 1); c.scale(flip, 1)
    bob = math.sin(t * 2.4) * 6; c.translate(0, bob)
    # tail
    wag = math.sin(t * 6) * 0.18
    c.save(); c.translate(-160, 0); c.rotate(wag)
    c.move_to(0, 0); c.curve_to(-60, -40, -110, -110, -120, -100); c.curve_to(-100, -40, -100, 40, -120, 100)
    c.curve_to(-110, 110, -60, 40, 0, 0); fill_stroke(c, FISH_D, 7); c.restore()
    # top fin
    c.move_to(-80, -105); c.curve_to(-40, -190, 40, -175, 60, -112); fill_stroke(c, FISH_D, 7)
    # body
    ellipse(c, 0, 0, 185, 128)
    grad = cairo.LinearGradient(0, -128, 0, 128); grad.add_color_stop_rgba(0, *hexc("#ffd166")[:3], 1); grad.add_color_stop_rgba(1, *FISH[:3], 1)
    c.set_source(grad); c.fill_preserve(); c.set_source_rgba(*INK, 1); c.set_line_width(7); c.stroke()
    # stripes
    for sx_ in (-70, -20):
        c.save(); ellipse(c, 0, 0, 185, 128); c.clip()
        c.move_to(sx_, -130); c.curve_to(sx_ + 25, -40, sx_ + 25, 40, sx_, 130); c.set_source_rgba(1, 1, 1, 0.9); c.set_line_width(22); c.stroke(); c.restore()
    # doctor collar + badge
    c.save(); ellipse(c, 0, 0, 185, 128); c.clip()
    c.move_to(-130, 128); c.curve_to(-120, 40, -60, 20, 0, 40); c.curve_to(30, 60, 50, 110, 55, 140); c.line_to(-140, 140); c.close_path()
    fill_stroke(c, (1, 1, 1, 1), 6); c.restore()
    rounded(c, -95, 70, 40, 40, 8); fill_stroke(c, (1, 1, 1, 1), 4)
    c.rectangle(-81, 76, 12, 28); c.rectangle(-89, 84, 28, 12); c.set_source_rgba(0.93, 0.25, 0.3, 1); c.fill()
    # side fin (holds stethoscope)
    fa = st.get("fin", 0.0)
    c.save(); c.translate(20, 40); c.rotate(-0.4 - fa)
    c.move_to(0, 0); c.curve_to(30, 40, 90, 50, 110, 20); c.curve_to(80, -10, 30, -15, 0, 0); fill_stroke(c, FISH_D, 6); c.restore()
    # head mirror
    ellipse(c, 70, -118, 34, 34); fill_stroke(c, hexc("#d9e7f2"), 6); ellipse(c, 70, -118, 13, 13); fill_stroke(c, hexc("#9fb4c6"), 4)
    c.move_to(40, -112); c.line_to(-60, -100); c.set_source_rgba(*INK, 1); c.set_line_width(6); c.stroke()
    # eyes + glasses
    look = st.get("look", (0.6, 0)); blink = st.get("blink", 0); ek = st.get("eye_k", 1.0)
    eye(c, 50, -30, 40, look, blink, FISH, ek); eye(c, 125, -28, 34, look, blink, FISH, ek)
    c.set_source_rgba(*INK, 1); c.set_line_width(6)
    ellipse(c, 50, -30, 52 * ek, 52 * ek); c.stroke(); ellipse(c, 125, -28, 44 * ek, 44 * ek); c.stroke()
    c.move_to(50 + 52 * ek, -32); c.line_to(125 - 44 * ek, -32); c.stroke()
    ba = st.get("brows", 0.0); lift = st.get("brow_lift", 0)
    brow(c, 50, -96 * (1 if ek < 1.3 else 1.15), 48, ba, lift); brow(c, 125, -86 * (1 if ek < 1.3 else 1.15), 42, -ba, lift)
    mouth(c, 135, 52, 48, st.get("mouth", "smile"), st.get("open", 0))
    c.restore()


def drop(c, x, y, s, col, t, st):
    c.save(); c.translate(x, y + math.sin(t * 3 + x) * 8); c.scale(s, s)
    sh = st.get("shiver", 0)
    if sh: c.translate(math.sin(t * 60) * 6 * sh, 0)
    sx, sy = st.get("squash", (1, 1)); c.scale(sx, sy)
    c.move_to(0, -170); c.curve_to(60, -80, 120, -10, 120, 50); c.curve_to(120, 120, 65, 165, 0, 165)
    c.curve_to(-65, 165, -120, 120, -120, 50); c.curve_to(-120, -10, -60, -80, 0, -170); c.close_path()
    fill_stroke(c, col, 7)
    ellipse(c, -55, 10, 18, 34); c.set_source_rgba(1, 1, 1, 0.45); c.fill()
    look = st.get("look", (0, 0))
    eye(c, -35, 40, 30, look, st.get("blink", 0), col); eye(c, 35, 40, 30, look, st.get("blink", 0), col)
    ba = st.get("brows", 0.0); brow(c, -36, -5, 34, ba); brow(c, 36, -5, 34, -ba)
    mouth(c, 0, 100, 40, st.get("mouth", "smile"), st.get("open", 0))
    c.restore()


# ---------------------------------------------------------------- set
class Sea:
    def __init__(self, seed=3):
        r = random.Random(seed)
        self.bubbles = [(r.uniform(0, W), r.uniform(0, H), r.uniform(5, 22), r.uniform(40, 110), r.uniform(0, 6)) for _ in range(46)]
        self.weeds = [(r.uniform(-40, W + 40), r.uniform(1270, 1360), r.uniform(220, 420), r.choice(["#2fbf71", "#24a35f", "#5ad48a"]), r.uniform(0, 6)) for _ in range(9)]
        self.rocks = [(r.uniform(0, W), r.uniform(1290, 1340), r.uniform(60, 140)) for _ in range(5)]
        self.shells = [(r.uniform(40, W - 40), r.uniform(1480, 1880), r.uniform(10, 22), r.random()) for _ in range(26)]
        self.fish = [(r.uniform(0, W), r.uniform(320, 1100), r.uniform(20, 38), r.uniform(25, 60), r.choice([-1, 1])) for _ in range(6)]

    def draw(self, c, t, cam=(0, 0, 1), sand=True, dark=0.0):
        g = cairo.LinearGradient(0, 0, 0, H)
        g.add_color_stop_rgb(0, *hexc("#6be0ff")[:3]); g.add_color_stop_rgb(0.55, *hexc("#2a9bd8")[:3]); g.add_color_stop_rgb(1, *hexc("#1b5fa8")[:3])
        c.set_source(g); c.paint()
        # light rays
        for i in range(6):
            x0 = 120 + i * 190 + math.sin(t * 0.5 + i) * 40
            c.move_to(x0 - 40, -20); c.line_to(x0 + 40, -20); c.line_to(x0 + 260, 1300); c.line_to(x0 + 60, 1300); c.close_path()
            c.set_source_rgba(1, 1, 1, 0.06 + 0.03 * math.sin(t + i)); c.fill()
        # background fish silhouettes
        for (fx, fy, fs, sp, d) in self.fish:
            x = (fx + d * sp * t) % (W + 200) - 100
            c.save(); c.translate(x, fy + math.sin(t + fx) * 10); c.scale(d, 1)
            ellipse(c, 0, 0, fs, fs * 0.55); c.move_to(-fs * 0.8, 0); c.line_to(-fs * 1.5, -fs * 0.5); c.line_to(-fs * 1.5, fs * 0.5); c.close_path()
            c.set_source_rgba(0.1, 0.35, 0.6, 0.35); c.fill(); c.restore()
        if sand:
            for (rx, ry, rs) in self.rocks:
                ellipse(c, rx, ry, rs, rs * 0.7); fill_stroke(c, hexc("#3d6e93"), 0)
            for (wx, wy, wh, wc, ph) in self.weeds:
                n = 14
                c.move_to(wx, wy)
                pts = []
                for i in range(n + 1):
                    u = i / n
                    pts.append((wx + math.sin(t * 1.6 + ph + u * 3) * 30 * u, wy - wh * u))
                left = [(px - 16 * (1 - pts.index((px, py)) / n * 0.7), py) for px, py in pts]
                right = [(px + 16 * (1 - pts.index((px, py)) / n * 0.7), py) for px, py in pts]
                c.move_to(*left[0])
                for p in left[1:]: c.line_to(*p)
                for p in reversed(right): c.line_to(*p)
                c.close_path(); fill_stroke(c, hexc(wc), 5)
            c.move_to(0, 1330); c.curve_to(300, 1290, 700, 1360, W, 1310); c.line_to(W, H); c.line_to(0, H); c.close_path()
            g2 = cairo.LinearGradient(0, 1300, 0, H); g2.add_color_stop_rgb(0, *hexc("#ffe29a")[:3]); g2.add_color_stop_rgb(1, *hexc("#f2c46d")[:3])
            c.set_source(g2); c.fill_preserve(); c.set_source_rgba(*INK, 1); c.set_line_width(6); c.stroke()
            for (sx_, sy_, ss, k) in self.shells:
                if k < 0.5:
                    ellipse(c, sx_, sy_, ss, ss * 0.6); fill_stroke(c, hexc("#e8a95b"), 0)
                else:
                    c.move_to(sx_ - ss, sy_); c.curve_to(sx_ - ss, sy_ - ss * 1.4, sx_ + ss, sy_ - ss * 1.4, sx_ + ss, sy_); c.close_path()
                    fill_stroke(c, hexc("#ff9fb8"), 3)
        for (bx, by, br, sp, ph) in self.bubbles:
            y = (by - t * sp) % (H + 60) - 30; x = bx + math.sin(t * 1.5 + ph) * 12
            ellipse(c, x, y, br, br); c.set_source_rgba(1, 1, 1, 0.18); c.fill_preserve()
            c.set_source_rgba(1, 1, 1, 0.55); c.set_line_width(2.5); c.stroke()
            ellipse(c, x - br * 0.35, y - br * 0.35, br * 0.25, br * 0.25); c.set_source_rgba(1, 1, 1, 0.8); c.fill()
        if dark:
            c.set_source_rgba(0.02, 0.05, 0.15, dark); c.paint()


def bubble_wipe(c, u, seed=1):
    """Transition: bubbles grow to cover the frame (u 0->1->0 handled by caller)."""
    if u <= 0: return
    r = random.Random(seed)
    for _ in range(38):
        x, y = r.uniform(-50, W + 50), r.uniform(-50, H + 50)
        rad = u * r.uniform(180, 340)
        ellipse(c, x, y, rad, rad); c.set_source_rgba(*hexc("#bff1ff")[:3], 1); c.fill_preserve()
        c.set_source_rgba(1, 1, 1, 1); c.set_line_width(5); c.stroke()


def label(c, s, x, y, tx, ty, a=1.0, size=40, col=hexc("#ffe066")):
    """Callout with an arrow from (x,y) text to target (tx,ty)."""
    if a <= 0: return
    c.move_to(x, y); c.line_to(tx, ty)
    c.set_source_rgba(1, 1, 1, a); c.set_line_width(5); c.set_dash([10, 8]); c.stroke(); c.set_dash([])
    ellipse(c, tx, ty, 9, 9); c.set_source_rgba(1, 1, 1, a); c.fill()
    w = text_width(c, s, size) + 40
    rounded(c, x - w / 2, y - size * 0.8, w, size * 1.6, size * 0.8); fill_stroke(c, col, 5, alpha=a)
    text(c, s, x, y, size, INK, alpha=a)


def card(c, x, y, lines, a=1.0, w=None, fill="#fff4d6"):
    """Rounded fact card centred on (x, y).  lines: [(text, size, colour)]"""
    if a <= 0: return
    w = w or max(text_width(c, s, z) for s, z, _ in lines) + 70
    h = sum(z * 1.25 for _, z, _ in lines) + 36
    k = 0.8 + 0.2 * ease_out_back(a)
    c.save(); c.translate(x, y); c.scale(k, k)
    rounded(c, -w / 2, -h / 2, w, h, 34); fill_stroke(c, hexc(fill), 6, alpha=min(1, a))
    yy = -h / 2 + 18
    for s, z, col in lines:
        text(c, s, 0, yy + z * 0.62, z, hexc(col) if isinstance(col, str) else col, alpha=min(1, a)); yy += z * 1.25
    c.restore()


def puffs(c, blobs, col, lw=7, alpha=1.0):
    """One outlined shape made of overlapping ellipses [(x, y, rx, ry)]: clouds, treetops, smoke."""
    if alpha < 1: c.push_group()
    c.set_source_rgba(*INK, 1)
    for x, y, rx, ry in blobs: ellipse(c, x, y, rx + lw, ry + lw); c.fill()
    c.set_source_rgba(*col[:3], 1)
    for x, y, rx, ry in blobs: ellipse(c, x, y, rx, ry); c.fill()
    if alpha < 1: c.pop_group_to_source(); c.paint_with_alpha(alpha)


def vgrad(c, stops, y0=0, y1=H):
    """Fill the frame with a vertical gradient: stops [(offset, '#hex')]."""
    g = cairo.LinearGradient(0, y0, 0, y1)
    for o, h in stops: g.add_color_stop_rgb(o, *hexc(h)[:3])
    c.set_source(g); c.paint()


def ground(c, y, top, bottom, bump=30):
    c.move_to(-20, y); c.curve_to(300, y - bump, 700, y + bump, W + 20, y - bump * 0.4); c.line_to(W + 20, H + 20); c.line_to(-20, H + 20); c.close_path()
    g = cairo.LinearGradient(0, y, 0, H); g.add_color_stop_rgb(0, *hexc(top)[:3]); g.add_color_stop_rgb(1, *hexc(bottom)[:3])
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(*INK, 1); c.set_line_width(6); c.stroke()
