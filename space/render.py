"""Render a Space Facts episode: ray-cast planet (rings, shadows, bump, glow), starfield,
karaoke captions and fact panels, all timed from the narration in WORKDIR/script.json.

    python -m space.render WORKDIR SEG NSEG     -> WORKDIR/segSEG.mp4
    python -m space.render WORKDIR stills 1.5 9 -> WORKDIR/still_*.png
"""
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

from . import exotic
from .bodies import BODIES, MAG_LAT, texture
from .common import FONTS, FPS, H, SS, W, episode, scene_win


def font(n, s): return ImageFont.truetype(str(FONTS / n), int(s * SS))
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, u): return a + (b - a) * u


GOLD = (255, 200, 70); WHITE = (255, 255, 255); BLUE = (120, 200, 255)
COLORS = dict(gold=GOLD, white=WHITE, blue=BLUE, red=(255, 110, 90), orange=(255, 160, 70), green=(120, 230, 150), cyan=(110, 230, 240))
def colr(name, default): return COLORS.get(name, default) if name else default


# ---------------------------------------------------------------- setup
class Ep:
    pass


E = Ep()


def setup(workdir):
    workdir = Path(workdir)
    E.dir = workdir
    E.script = json.loads((workdir / "script.json").read_text(encoding="utf-8"))
    E.ep = episode(E.script["episode"])
    E.dur = E.script["dur"]; E.segs = E.script["segments"]
    E.body = BODIES[E.ep["body"]]
    E.tex, E.grad = texture(E.ep["body"])
    E.TH, E.TW = E.tex.shape[:2]
    E.flat = E.body["flat"]
    # body orientation: tilt the spin axis about y, then yaw about z
    ti, ya = math.radians(E.body.get("tilt", 0)), math.radians(E.body.get("yaw", 0))
    Ry = np.array([[math.cos(ti), 0, math.sin(ti)], [0, 1, 0], [-math.sin(ti), 0, math.cos(ti)]])
    Rz = np.array([[math.cos(ya), -math.sin(ya), 0], [math.sin(ya), math.cos(ya), 0], [0, 0, 1]])
    E.Rb = Rz @ Ry                      # body -> world
    E.rings = ring_profile(E.body["rings"]) if E.body.get("rings") else None
    E.hl = {w.strip(".,?!").lower() for w in E.ep.get("hilite", [])}
    E.lon_off = 0.0
    f = E.ep.get("face")
    if f:   # rotate the texture so a feature faces the camera (lit side) mid-scene
        s, e, _ = scene_win(E.script, f["scene"]); tf = (s + e) / 2
        pos = camera(tf)[0]
        Ob = E.Rb.T @ pos; Sb = E.Rb.T @ SUN
        v = Ob / np.linalg.norm(Ob) * 0.75 + Sb * 0.25
        lon_c = math.degrees(math.atan2(v[1], v[0]))
        E.lon_off = f.get("lon", 0) - lon_c - E.body["spin"] * tf
    E.bg = make_bg()


def ring_profile(kind, nr=6000):
    rng = np.random.default_rng(5)
    rmin, rmax = (1.10, 2.40) if kind == "saturn" else (1.55, 2.10)
    r = np.linspace(rmin, rmax, nr)
    op = np.zeros(nr); col = np.zeros((nr, 3))

    def seg(a, b, o, c, var=0.15, freq=900):
        m = (r >= a) & (r < b)
        wob = 1 + var * np.sin(r[m] * freq + rng.uniform(0, 6)) * np.sin(r[m] * freq * 0.37)
        op[m] = np.clip(o * wob, 0, 1); col[m] = c
    if kind == "saturn":
        seg(1.11, 1.236, 0.04, (150, 140, 130)); seg(1.239, 1.527, 0.12, (160, 142, 122), 0.35, 400)
        seg(1.527, 1.64, 0.75, (214, 194, 160)); seg(1.64, 1.95, 0.95, (232, 214, 178), 0.08, 1300)
        seg(1.95, 2.025, 0.07, (120, 110, 100), 0.4, 300); seg(2.025, 2.27, 0.58, (210, 196, 168), 0.12, 1100)
        m = (r > 2.211) & (r < 2.217); op[m] = 0.04
        m = (r > 2.322) & (r < 2.326); op[m] = 0.35; col[m] = (220, 210, 190)
        op = np.clip(op * (1 + 0.12 * ndimage.gaussian_filter1d(rng.standard_normal(nr), 1.2)), 0, 1)
    else:  # Uranus: faint inner ring group and the brighter, narrow epsilon ring
        seg(1.63, 1.77, 0.10, (140, 150, 160), 0.5, 600)
        seg(1.83, 1.90, 0.08, (140, 150, 160), 0.5, 600)
        seg(1.985, 2.015, 0.55, (170, 178, 186), 0.05, 300)
        op = ndimage.gaussian_filter1d(op, 6)
    return r, op, col


def ring_lookup(r):
    RR, ROP, RCOL = E.rings
    idx = np.clip(((r - RR[0]) / (RR[-1] - RR[0]) * (len(RR) - 1)).astype(np.int64), 0, len(RR) - 1)
    inside = (r >= RR[0]) & (r <= RR[-1])
    return np.where(inside, ROP[idx], 0.0), RCOL[idx]


def make_bg():
    g = np.random.default_rng(9 + E.ep["n"])
    img = np.zeros((H, W, 3), np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    neb = ndimage.gaussian_filter(ndimage.zoom(g.standard_normal((H // 40 + 2, W // 40 + 2)), 40, order=1)[:H, :W], 30)
    neb = neb / (neb.std() + 1e-6) * 0.35
    band = np.exp(-(((yy - 0.25 * xx) - 300) / 520.0) ** 2)
    tint = np.array(E.ep.get("nebula", (22, 18, 40)), np.float32)
    img += (np.clip(neb, 0, None) * band)[..., None] * tint + np.array([3, 4, 10])
    for _ in range(1400):
        x, y = g.integers(1, W - 1), g.integers(1, H - 1); b = g.uniform(40, 255)
        t = np.array([1.0, 0.95, 0.9]) if g.random() < 0.6 else np.array([0.85, 0.9, 1.0])
        img[y, x] = np.maximum(img[y, x], b * t)
        if b > 230:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): img[y + dy, x + dx] = np.maximum(img[y + dy, x + dx], b * 0.35 * t)
    return img


# ---------------------------------------------------------------- camera + planet
SUN = np.array([0.31, -0.85, 0.42]); SUN /= np.linalg.norm(SUN)
CY = 760
XS = (np.arange(W, dtype=np.float32) + 0.5 - W / 2)
YS = (CY - (np.arange(H, dtype=np.float32) + 0.5))
GX, GY = np.meshgrid(XS, YS)


def camera(t):
    b = E.body; u = t / E.dur
    az = math.radians(lerp(-38, 12, smooth(u)))
    el = math.radians(lerp(b["el"][0], b["el"][1], smooth(u)))
    d0, d1 = b["dist"]
    dist = lerp(d0, d1, smooth(u * 1.1))
    if t < 3.0: dist = lerp(d0 * 0.81, d0, smooth(t / 3.0))
    z = E.ep.get("zoom")   # move in close for one scene, then back out
    if z:
        s, e, _ = scene_win(E.script, z["scene"])
        dist = lerp(dist, z["dist"], smooth((t - s + 0.5) / 1.6) * (1 - smooth((t - e) / 1.2)))
    pos = dist * np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    fwd = -pos / np.linalg.norm(pos)
    right = np.cross(fwd, np.array([0, 0, 1.0])); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    roll = math.radians(b.get("roll", 0))
    right, up = right * math.cos(roll) + up * math.sin(roll), up * math.cos(roll) - right * math.sin(roll)
    return pos, fwd, right, up, 1080 * 2.5


def render_scene(t):
    b = E.body
    cam = pos, fwd, right, up, focal = camera(t)
    if b.get("kind"): return exotic.KINDS[b["kind"]](t, cam, GX, GY, E.bg)
    Dw = fwd * focal + right * GX[..., None] + up * GY[..., None]
    Dw /= np.linalg.norm(Dw, axis=-1, keepdims=True)
    RbT = E.Rb.T
    D = Dw @ RbT.T; O = RbT @ pos; S = RbT @ SUN          # everything in the body frame
    sc = np.array([1, 1, 1 / E.flat])
    Os = O * sc; Ds = D * sc
    a = np.sum(Ds * Ds, -1); bb = np.sum(Ds * Os, -1); c = Os @ Os - 1
    disc = bb * bb - a * c
    hit = disc > 0
    tp = np.where(hit, (-bb - np.sqrt(np.maximum(disc, 0))) / a, np.inf)
    pix = focal / np.linalg.norm(O)
    edge_a = np.clip(np.sqrt(np.maximum(disc, 0)) / a * pix * 0.9, 0, 1)
    img = E.bg.copy()
    # closest approach of each ray to the centre (for glows)
    dmin = np.linalg.norm(np.cross(np.broadcast_to(O, D.shape), D), axis=-1)

    P = O + D * np.where(hit, tp, 0)[..., None]
    Psph = P * sc
    nrm = P * np.array([1, 1, 1 / E.flat ** 2]); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True) + 1e-9
    lat = np.degrees(np.arcsin(np.clip(Psph[..., 2], -1, 1)))
    lonr = np.arctan2(Psph[..., 1], Psph[..., 0])
    lon = np.degrees(lonr) + t * b["spin"] + E.lon_off
    u_ = np.clip((((lon + 180) % 360) / 360 * (E.TW - 1)).astype(int), 0, E.TW - 1)
    v_ = np.clip(((90 - lat) / 180 * (E.TH - 1)).astype(int), 0, E.TH - 1)
    col = E.tex[v_, u_]
    view = np.clip(np.sum(nrm * -D, -1), 0, 1)

    if b.get("emissive"):
        mu = view
        pcol = col * (0.42 + 0.58 * mu ** 0.55)[..., None]
        out = np.clip(dmin - 1, 0, None)
        glow = (np.exp(-out * 7) * 0.9 + np.exp(-out * 1.6) * 0.35)[..., None] * np.array(b.get("glow", (255, 160, 60)))
        img = img + np.where(hit[..., None], 0, glow)
    else:
        if E.grad is not None:   # bump shading from the height map
            gu = E.grad[0][v_, u_].astype(np.float32); gv = E.grad[1][v_, u_].astype(np.float32)
            east = np.stack([-np.sin(lonr), np.cos(lonr), np.zeros_like(lonr)], -1)
            latr = np.radians(lat)
            north = np.stack([-np.sin(latr) * np.cos(lonr), -np.sin(latr) * np.sin(lonr), np.cos(latr)], -1)
            k = b.get("bump", 1.0) * 2.5
            nrm = nrm - k * (gu[..., None] * east + gv[..., None] * north)
            nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True) + 1e-9
        ndl = np.clip(np.sum(nrm * S, -1), 0, 1)
        rough = E.grad is not None
        light = 0.04 + (1.1 * ndl if rough else 1.05 * ndl ** 0.9 * (0.55 + 0.45 * view ** 0.4))
        if E.rings is not None:   # ring shadow on the planet
            ts = np.where(abs(S[2]) > 1e-6, -P[..., 2] / S[2], -1)
            Ps = P + S * ts[..., None]
            sop, _ = ring_lookup(np.sqrt(Ps[..., 0] ** 2 + Ps[..., 1] ** 2))
            light *= 1 - 0.88 * np.where(ts > 0, sop, 0)
        pcol = col * light[..., None]
        atmo = b.get("atmo")
        if atmo:
            limb_ndl = np.clip(np.sum(nrm * S, -1) + 0.25, 0, 1)
            pcol += np.array(atmo) * ((1 - view) ** 4 * limb_ndl)[..., None] * 0.6
            out = np.clip(dmin - 1, 0, None)
            # light the halo only on the sun-facing side
            C = O + D * (-(D @ O))[..., None]
            side = np.clip(np.sum(C * S, -1) / (np.linalg.norm(C, axis=-1) + 1e-9) * 1.2 + 0.4, 0, 1)
            halo = np.exp(-out * 45)[..., None] * np.array(atmo) * 0.45 * side[..., None]
            img = img + np.where(hit[..., None], 0, halo)
    hide = quiz_hide(t)
    if hide > 0:   # "guess the planet": a dark silhouette with a thin rim until the reveal
        rim = np.clip(1 - view, 0, 1) ** 3
        pcol = pcol * (1 - 0.97 * hide) + (np.array([120, 170, 255]) * rim[..., None]) * 0.8 * hide
    pa = np.where(hit, edge_a, 0.0)[..., None]
    img = img * (1 - pa) + pcol * pa

    if b.get("beams") or b.get("field"):
        la, lo = math.radians(MAG_LAT), math.radians(-t * b["spin"] - E.lon_off)
        axis = E.Rb @ np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
        if b.get("beams"): img = exotic.beams(img, hit, axis, cam, GX, GY, np.array(b["beams"]))
        if b.get("field"): img = exotic.field_lines(img, axis, t, cam, GX, GY, b["field"])
    if E.ep.get("flare"):    # {"scene", "from"}: a burst when that line starts
        dt = t - scene_win(E.script, E.ep["flare"]["scene"])[2][E.ep["flare"].get("from", 0)]["start"]
        if dt > 0: img = exotic.flare(img, smooth(dt / 0.12) * math.exp(-dt * 0.9), GX, GY, b["glow"])
    if E.ep.get("glass"):    # glass rain: strongest in the listed scenes
        k = max(smooth((t - s + 0.4) / 0.6) * (1 - smooth((t - e) / 0.8)) for s, e, _ in (scene_win(E.script, x) for x in E.ep["glass"]))
        img = exotic.glass_rain(img, t, k)

    if E.rings is not None:
        tr = np.where(np.abs(D[..., 2]) > 1e-6, -O[2] / D[..., 2], -1)
        Pr = O + D * tr[..., None]
        rop, rcol = ring_lookup(np.sqrt(Pr[..., 0] ** 2 + Pr[..., 1] ** 2))
        rop = np.where(tr > 0, rop, 0)
        Prs = Pr * sc; Ss = S * sc
        a2 = Ss @ Ss; b2 = Prs @ Ss; c2 = np.sum(Prs * Prs, -1) - 1
        d2 = b2 * b2 - a2 * c2
        shadowed = (d2 > 0) & ((-b2 - np.sqrt(np.maximum(d2, 0))) / a2 > 0)
        rc = rcol * (1 - 0.95 * hide) * (np.where(shadowed, 0.06, 1.0) * (0.55 + 0.6 * abs(S[2])))[..., None]
        front = (tr > 0) & ((~hit) | (tr < tp))
        ra = np.where(front, rop, 0.0)[..., None]
        img = img * (1 - ra) + rc * ra
    return img


def quiz_hide(t):
    q = E.script.get("quiz")
    return 0.0 if not q else 1 - smooth((t - q["reveal"] + 0.1) / 0.6)


# ---------------------------------------------------------------- overlay
F_CAP = font("InterDisplay-Black.otf", 58)
F_CAP2 = font("InterDisplay-Black.otf", 50)
F_BADGE = font("Inter-Bold.otf", 30)
F_LBL = font("Inter-Bold.otf", 34); F_VAL = font("InterDisplay-Black.otf", 56); F_SM = font("Inter-SemiBold.otf", 28)


def wrap_words(words, fnt, maxw, d):
    lines, cur = [], []
    for w in words:
        test = " ".join(cur + [w])
        if cur and d.textlength(test, font=fnt) > maxw: lines.append(cur); cur = [w]
        else: cur.append(w)
    if cur: lines.append(cur)
    return lines


def is_hl(w):
    k = w.strip(".,?!").lower()
    return k in E.hl or any(ch.isdigit() for ch in k)


def caption(d, t):
    for g in E.segs[1:]:
        if g["scene"] == "end": continue
        s0, e = g["start"], g["start"] + g["dur"]
        if not (s0 - 0.08 <= t <= e + 0.35): continue
        words = g["text"].split()
        frac = clamp((t - s0) / max(g["dur"] - 0.15, 0.1))
        shown = int(math.ceil(frac * len(words) + 1e-6))
        alpha = int(255 * smooth((t - s0 + 0.08) / 0.12) * (1 - smooth((t - e - 0.1) / 0.25)))
        fc, lh = F_CAP, 82
        lines = wrap_words(words, fc, 820 * SS, d)
        if len(lines) > 2:   # keep long lines to two rows, clear of the bottom UI
            fc, lh = F_CAP2, 70
            lines = wrap_words(words, fc, 880 * SS, d)
        y = 1400 * SS - (len(lines) - 1) * lh / 2 * SS
        idx = 0
        for ln in lines:
            total = d.textlength(" ".join(ln), font=fc)
            x = W * SS / 2 - total / 2
            for w in ln:
                idx += 1
                spoken = idx <= shown
                wa = alpha if spoken else int(alpha * 0.45)
                fill = ((GOLD if is_hl(w) else WHITE) if spoken else (220, 225, 235)) + (wa,)
                d.text((x, y), w, font=fc, fill=fill, anchor="lm", stroke_width=6 * SS, stroke_fill=(0, 0, 0, wa))
                x += d.textlength(w + " ", font=fc)
            y += lh * SS


def panel_window(p):
    s, e, ss = scene_win(E.script, p["scene"])
    start = ss[min(p.get("from", 0), len(ss) - 1)]["start"] + p.get("delay", 0)
    return start, e + 0.6, ss


def fmt_val(spec, k=1.0):
    if "text" in spec: return spec["text"]
    v = spec["value"] * k
    return spec.get("fmt", "{:,.0f}").format(v)


def bars_panel(d, t, p):
    s, e, ss = panel_window(p)
    if not (s - 0.1 < t < e + 0.4): return
    a = smooth((t - s) / 0.4) * (1 - smooth((t - e) / 0.4)); A = int(255 * a)
    grow = smooth((t - s - 0.2) / 1.0)
    items = p["items"]
    x0, y0, wbar = 150 * SS, 1130 * SS, 760 * SS
    h = 70 + 80 * len(items)
    d.rounded_rectangle((x0 - 30 * SS, y0 - 70 * SS, x0 + wbar + 30 * SS, y0 + (h - 60) * SS), radius=28 * SS, fill=(6, 10, 24, int(170 * a)))
    d.text((W * SS / 2, y0 - 38 * SS), p["title"], font=F_SM, fill=(200, 210, 230, A), anchor="mm")
    vmax = max(it["value"] for it in items)
    lblw = max(d.textlength(it["label"], font=F_LBL) for it in items) + 24 * SS
    valw = max(d.textlength(fmt_val(it), font=F_VAL) for it in items) + 24 * SS
    full = wbar - lblw - valw
    for i, it in enumerate(items):
        col = colr(it.get("color"), GOLD if i == 0 else BLUE)
        y = y0 + 10 * SS + i * 80 * SS
        d.text((x0, y + 22 * SS), it["label"], font=F_LBL, fill=(255, 255, 255, A), anchor="lm")
        bx = x0 + lblw; bw = full * it["value"] / vmax * grow
        d.rounded_rectangle((bx, y, bx + full, y + 44 * SS), radius=22 * SS, fill=(255, 255, 255, int(30 * a)))
        if bw > 4: d.rounded_rectangle((bx, y, bx + bw, y + 44 * SS), radius=22 * SS, fill=col + (A,))
        d.text((x0 + wbar, y + 22 * SS), fmt_val(it, grow), font=F_VAL, fill=col + (A,), anchor="rm")


def fit_font(d, texts, name, size, maxw):
    f = font(name, size)
    while size > 30 and max(d.textlength(x, font=f) for x in texts) > maxw:
        size -= 2; f = font(name, size)
    return f


def pair_panel(d, t, p):
    s, e, ss = panel_window(p)
    if not (s - 0.1 < t < e + 0.4): return
    a = smooth((t - s) / 0.4) * (1 - smooth((t - e) / 0.4)); A = int(255 * a)
    y0 = 1180 * SS
    d.rounded_rectangle((120 * SS, y0 - 70 * SS, (W - 130) * SS, y0 + 90 * SS), radius=28 * SS, fill=(6, 10, 24, int(170 * a)))
    sides = [("left", 310, GOLD), ("right", 730, BLUE)]
    vals = [fmt_val(p[k]) for k, _, _ in sides if k in p]
    fv = fit_font(d, vals, "InterDisplay-Black.otf", 56, 360 * SS)
    for key, cx, dc in sides:
        spec = p.get(key)
        if not spec: continue
        t_in = ss[min(spec["at"], len(ss) - 1)]["start"] if "at" in spec else s
        k_in = smooth((t - t_in) / 0.5)
        if k_in <= 0: continue
        A2 = int(A * k_in)
        k = 1.0
        if spec.get("count"):
            tc = ss[min(spec.get("count_at", spec.get("at", 0)), len(ss) - 1)]["start"] if ("count_at" in spec or "at" in spec) else s
            k = smooth((t - tc) / 1.1)
        col = colr(spec.get("color"), dc)
        d.text((cx * SS, y0 - 22 * SS), fmt_val(spec, k), font=fv, fill=col + (A2,), anchor="mm")
        d.text((cx * SS, y0 + 38 * SS), spec["label"], font=F_SM, fill=(220, 225, 240, A2), anchor="mm")
    mid = p.get("mid", "vs")
    if mid and "right" in p:
        r = p["right"]
        t_in = ss[min(r["at"], len(ss) - 1)]["start"] if "at" in r else s
        km = smooth((t - t_in) / 0.5)
        if km > 0: d.text((W * SS / 2 - 10 * SS, y0 + 8 * SS), mid, font=F_LBL, fill=(255, 255, 255, int(A * km)), anchor="mm")


def orbits_panel(d, t, p):
    """The solar system drawn to scale inside a black hole's horizon (`ratio` = horizon / Neptune's orbit)."""
    s, e, ss = panel_window(p)
    e -= 0.6
    if not (s < t < e + 0.4): return
    a = smooth((t - s) / 0.5) * (1 - smooth((t - e) / 0.4))
    pos, _, _, _, focal = camera(t)
    rh = focal / np.linalg.norm(pos); cx, cy = W / 2, CY
    def ring(r, col, al, wd): d.ellipse(((cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS), outline=col + (int(255 * a * al),), width=int(wd * SS))
    for k in range(0, 360, 10):
        d.arc(((cx - rh) * SS, (cy - rh) * SS, (cx + rh) * SS, (cy + rh) * SS), k, k + 5, fill=WHITE + (int(170 * a),), width=3 * SS)
    d.text((cx * SS, (cy - rh - 34) * SS), "EVENT HORIZON", font=F_SM, fill=(220, 225, 240, int(255 * a)), anchor="mm")
    rn = rh / p["ratio"]
    for au in (30.07, 19.19, 9.58, 5.20): ring(rn * au / 30.07, BLUE, 1.0, 2.5 if au > 30 else 1.5)
    d.ellipse(((cx - 4) * SS, (cy - 4) * SS, (cx + 4) * SS, (cy + 4) * SS), fill=GOLD + (int(255 * a),))
    d.text((cx * SS, (cy + rn + 36) * SS), p["label"], font=F_SM, fill=BLUE + (int(255 * a),), anchor="mm")


def engulf_panel(d, t, p):
    """Planet orbits to scale on the face of a giant star (`items`: [label, orbit / star radius, line it appears on])."""
    s, e, ss = panel_window(p)
    e += 0.5      # hold the last ring
    if not (s < t < e + 0.4): return
    out = 1 - smooth((t - e) / 0.4)
    pos, _, _, _, focal = camera(t)
    R = focal / math.sqrt(float(pos @ pos) - 1); cx, cy = W / 2, CY
    d.ellipse(((cx - 5) * SS, (cy - 5) * SS, (cx + 5) * SS, (cy + 5) * SS), fill=WHITE + (int(255 * out),))
    for i, (label, k, line) in enumerate(p["items"]):
        n_before = sum(x[2] == line for x in p["items"][:i])      # same line: one after the other
        a = int(255 * out * smooth((t - ss[line]["start"] - 0.2 - 0.6 * n_before) / 0.4)); r = R * k
        for col, wd in (((40, 5, 0), 8), (WHITE, 4)):
            d.ellipse(((cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS), outline=col + (a if wd == 4 else a // 2,), width=wd * SS)
        y = cy - r - 28 if i else cy + R * p["items"][1][1] + 28    # the first label goes below the second ring
        d.text((cx * SS, y * SS), label, font=F_SM, fill=WHITE + (a,), anchor="mm", stroke_width=5 * SS, stroke_fill=(40, 5, 0, a))


def marker_panel(d, t, p):
    """A labelled ring on one spot: `at` = "centre" or [radius, angle] in the galaxy's disk."""
    s, e, ss = panel_window(p)
    if not (s < t < e + 0.4): return
    a = smooth((t - s) / 0.4) * (1 - smooth((t - e) / 0.4)); A = int(255 * a)
    pos, fwd, right, up, focal = camera(t)
    v = (np.zeros(3) if p["at"] == "centre" else exotic.galaxy_spot(t, *p["at"])) - pos
    x = W / 2 + v @ right / (v @ fwd) * focal; y = CY - v @ up / (v @ fwd) * focal
    r = 20 + 5 * math.sin(t * 5) + 40 * (1 - smooth((t - s) / 0.5))
    d.ellipse(((x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS), outline=(0, 0, 0, A // 2), width=9 * SS)
    d.ellipse(((x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS), outline=GOLD + (A,), width=5 * SS)
    d.ellipse(((x - 4) * SS, (y - 4) * SS, (x + 4) * SS, (y + 4) * SS), fill=WHITE + (A,))
    d.text((x * SS, (y - 58) * SS), p["label"], font=F_LBL, fill=GOLD + (A,), anchor="mm", stroke_width=6 * SS, stroke_fill=(0, 0, 0, A))


def hook(d, t):
    hend = E.segs[1]["start"] + (-0.35 if E.ep.get("hook_big") else 0.1)   # big hooks clear before the next caption
    if t > hend + 0.4: return
    a = 1 - smooth((t - hend) / 0.35); A = int(255 * a)          # on screen from the very first frame
    sc = 1 + 0.10 * (1 - smooth(t / 0.45))
    lines = E.ep["hook"]
    if E.ep.get("hook_big"):   # first line is the shocking number: as large as the safe area allows
        y = 1165 * SS
        for i, (txt, c) in enumerate(lines):
            f = fit_font(d, [txt], "InterDisplay-Black.otf", 230 if i == 0 else 96, (860 if i == 0 else 780) * SS)
            f = font("InterDisplay-Black.otf", f.size / SS * (1 + (sc - 1) * 0.5))
            d.text((W * SS / 2, y), txt, font=f, fill=colr(c, WHITE) + (A,), anchor="mm", stroke_width=9 * SS, stroke_fill=(0, 0, 0, A))
            y += (150 if i == 0 else 110) * SS
        return
    f0 = fit_font(d, [x[0] for x in lines], "InterDisplay-Black.otf", 104, 800 * SS)
    size = f0.size / SS * sc
    f = font("InterDisplay-Black.otf", size)
    step = 118 * size / 104
    for i, (txt, c) in enumerate(lines):
        col = colr(c, WHITE) + (A,)
        d.text((W * SS / 2, (1230 * SS + i * step * SS)), txt, font=f, fill=col, anchor="mm", stroke_width=7 * SS, stroke_fill=(0, 0, 0, A))


def end_card(d, t):
    s = scene_win(E.script, "end")[0] - 0.2
    if t < s: return
    a = smooth((t - s) / 0.5); A = int(255 * a)
    y0 = 1210 * SS
    d.rounded_rectangle((100 * SS, y0 - 110 * SS, (W - 120) * SS, y0 + 230 * SS), radius=36 * SS, fill=(6, 10, 24, int(200 * a)), outline=GOLD + (A,), width=3 * SS)
    title = E.ep.get("end_title", "WHICH PLANET NEXT?")
    ft = fit_font(d, [title], "InterDisplay-Black.otf", 66, 780 * SS)
    d.text((W * SS / 2 - 10 * SS, y0 - 40 * SS), title, font=ft, fill=(255, 255, 255, A), anchor="mm")
    opts = E.ep.get("next", ["JUPITER", "MARS", "VENUS", "NEPTUNE"])[:4]
    for i, o in enumerate(opts):
        x = (W * SS / 2 - 10 * SS) + (i - (len(opts) - 1) / 2) * 192 * SS
        k = smooth((t - s - 0.3 - i * 0.12) / 0.3)
        fo = fit_font(d, [o], "Inter-SemiBold.otf", 28, 160 * SS)
        d.rounded_rectangle((x - 92 * SS, y0 + 30 * SS, x + 92 * SS, y0 + 90 * SS), radius=30 * SS,
                            fill=(255, 255, 255, int(28 * a * k)), outline=(255, 255, 255, int(160 * a * k)), width=2 * SS)
        d.text((x, y0 + 60 * SS), o, font=fo, fill=(255, 255, 255, int(A * k)), anchor="mm")
    d.text((W * SS / 2 - 10 * SS, y0 + 160 * SS), "Comment below  ·  Follow ScienceTech2020", font=F_SM, fill=GOLD + (A,), anchor="mm")


def quiz_overlay(d, t):
    q = E.script.get("quiz")
    if not q: return
    t0, ca, n, tr = q["start"], q["count_at"], q["count"], q["reveal"]
    if t < t0 - 0.1 or t > tr + 2.0: return
    a = smooth((t - t0 + 0.1) / 0.3) * (1 - smooth((t - tr) / 0.25)); A = int(255 * a)
    if a > 0:
        f = font("InterDisplay-Black.otf", 100)
        d.text((W * SS / 2, 1230 * SS), "GUESS THE", font=f, fill=WHITE + (A,), anchor="mm", stroke_width=7 * SS, stroke_fill=(0, 0, 0, A))
        d.text((W * SS / 2, 1350 * SS), "PLANET", font=f, fill=GOLD + (A,), anchor="mm", stroke_width=7 * SS, stroke_fill=(0, 0, 0, A))
        k = smooth((t - t0 - 0.4) / 0.3)
        d.text((W * SS / 2, 1470 * SS), "Comment your guess!", font=F_CAP2, fill=(255, 255, 255, int(A * k)), anchor="mm",
               stroke_width=5 * SS, stroke_fill=(0, 0, 0, int(A * k)))
    if ca <= t < tr:
        u = t - ca; dn = n - int(u)
        if dn >= 1:
            fr = u % 1; kc = 0.6 + 0.4 * smooth(fr / 0.2); ac = int(255 * (1 - smooth((fr - 0.75) / 0.25)))
            r = 130 * kc; cx, cy = W / 2, 760
            d.ellipse(((cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS), fill=(6, 10, 24, int(ac * 0.8)), outline=GOLD + (ac,), width=5 * SS)
            d.text((cx * SS, (cy + 4) * SS), str(dn), font=font("InterDisplay-Black.otf", 170 * kc), fill=WHITE + (ac,), anchor="mm")
    if t >= tr:
        ks = 0.7 + 0.3 * smooth((t - tr) / 0.25); al = int(255 * smooth((t - tr) / 0.2) * (1 - smooth((t - tr - 1.6) / 0.4)))
        f = font("InterDisplay-Black.otf", 110 * ks)
        d.text((W * SS / 2, 760 * SS), f"IT'S {q['answer']}!", font=f, fill=GOLD + (al,), anchor="mm", stroke_width=8 * SS, stroke_fill=(0, 0, 0, al))


def badge(d, t):
    A = 255
    q = E.script.get("quiz")
    txt = "GUESS THE PLANET" if q and t < q["reveal"] else "SPACE FACTS"
    tw = d.textlength(txt, font=F_BADGE)
    x0 = W * SS / 2 - tw / 2 - 26 * SS; y0 = 190 * SS
    d.rounded_rectangle((x0, y0, x0 + tw + 52 * SS, y0 + 58 * SS), radius=29 * SS, fill=GOLD + (A,))
    d.text((W * SS / 2, y0 + 29 * SS), txt, font=F_BADGE, fill=(20, 14, 4, A), anchor="mm")
    d.text((W * SS / 2, y0 + 100 * SS), "ScienceTech2020", font=F_SM, fill=(230, 235, 245, int(A * 0.85)), anchor="mm",
           stroke_width=4 * SS if E.body.get("kind") else 0, stroke_fill=(0, 0, 0, 200))   # these fill the frame behind it


GRAD = np.zeros((H, W, 4), np.uint8)
GRAD[..., 3] = (np.clip((np.arange(H) - 1050) / 870, 0, 1) ** 1.3 * 190).astype(np.uint8)[:, None]
GRAD = Image.fromarray(GRAD, "RGBA")


def frame(t):
    img = render_scene(t)
    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")
    base.alpha_composite(GRAD)
    ov = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    badge(d, t); hook(d, t)
    for p in E.ep.get("panels", []):
        dict(bars=bars_panel, orbits=orbits_panel, engulf=engulf_panel, marker=marker_panel).get(p["type"], pair_panel)(d, t, p)
    caption(d, t); quiz_overlay(d, t); end_card(d, t)
    base.alpha_composite(ov.resize((W, H), Image.LANCZOS))
    f = smooth((E.dur - t) / 0.6)   # no fade-in: frame 1 is the full picture (also the cover)
    arr = np.asarray(base.convert("RGB"))
    if f < 0.999: arr = (arr.astype(np.float32) * f).astype(np.uint8)
    return arr


def render_segment(a, b, out):
    tmp = str(out)[:-4] + ".tmp.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for i in range(a, b):
        ff.stdin.write(frame(i / FPS).tobytes())
        if (i - a) % 150 == 0: print(f"  {Path(out).name}: frame {i - a}/{b - a}", flush=True)
    ff.stdin.close()
    if ff.wait() != 0: raise SystemExit("ffmpeg failed")
    os.replace(tmp, out)


if __name__ == "__main__":
    wd = Path(sys.argv[1]); setup(wd)
    if sys.argv[2] == "stills":
        for t in map(float, sys.argv[3:]):
            Image.fromarray(frame(t)).save(wd / f"still_{t:05.1f}.png")
    else:
        seg, nseg = int(sys.argv[2]), int(sys.argv[3])
        N = int(E.dur * FPS)
        render_segment(N * seg // nseg, N * (seg + 1) // nseg, wd / f"seg{seg}.mp4")
