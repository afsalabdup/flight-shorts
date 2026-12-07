"""30-second vertical flight animation on a 3D globe, for long-haul and out-of-region routes.

The camera follows the plane with its direction of travel pointing up, which keeps polar
crossings smooth. Frames are rendered in parallel worker processes and joined losslessly.
"""
import math
import os
import subprocess
import tempfile
from multiprocessing import get_context

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import texture
from .common import FONTS, FPS, H, SS, W, fmt_hm

DUR = 30.0
T_TO, T_LAND, T_END = 3.0, 25.0, 27.0
CY = 1000
GOLD = (255, 205, 90)
LABELS = [("INDIA", 22, 79), ("CHINA", 34, 100), ("MONGOLIA", 46.5, 103), ("RUSSIA", 62, 96),
          ("KAZAKHSTAN", 48, 67), ("ARCTIC OCEAN", 80, 150), ("GREENLAND", 73, -40), ("CANADA", 58, -96),
          ("UNITED STATES", 38.5, -95), ("ATLANTIC OCEAN", 30, -40), ("PACIFIC OCEAN", 15, 170),
          ("INDIAN OCEAN", -15, 80), ("AUSTRALIA", -25, 134), ("AFRICA", 5, 20), ("SAUDI ARABIA", 23.5, 45),
          ("IRAN", 32, 54), ("TURKEY", 39, 35), ("EGYPT", 26, 30), ("GERMANY", 51, 10), ("FRANCE", 46.5, 2.5),
          ("PAKISTAN", 29, 69), ("THAILAND", 15.5, 101), ("VIETNAM", 14.5, 108.3), ("MALAYSIA", 4.2, 101.8),
          ("INDONESIA", -2, 115), ("PHILIPPINES", 12.5, 122), ("JAPAN", 37, 139), ("BAY OF BENGAL", 15, 88),
          ("ARABIAN SEA", 15, 63.5), ("SOUTH CHINA SEA", 13, 114), ("TASMAN SEA", -38, 160)]


def font(n, s): return ImageFont.truetype(str(FONTS / n), int(s * SS))
def clamp(x, a=0, b=1): return max(a, min(b, x))
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)
def ease_io(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def lerp(a, b, u): return a + (b - a) * u


def vec(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    return np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])


def plane_sprite(size):
    s = size * SS * 4
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx = s / 2
    def P(pts): return [(cx + x * s / 2, s / 2 + y * s / 2) for x, y in pts]
    body = [(0, -0.95), (0.07, -0.85), (0.08, 0.6), (0.04, 0.9), (-0.04, 0.9), (-0.08, 0.6), (-0.07, -0.85)]
    wing = [(0.06, -0.15), (0.92, 0.22), (0.92, 0.32), (0.06, 0.12), (-0.06, 0.12), (-0.92, 0.32), (-0.92, 0.22), (-0.06, -0.15)]
    tail = [(0.04, 0.62), (0.36, 0.84), (0.36, 0.92), (0.03, 0.82), (-0.03, 0.82), (-0.36, 0.92), (-0.36, 0.84), (-0.04, 0.62)]
    eng = [[(0.30, 0.0), (0.38, 0.0), (0.38, 0.17), (0.30, 0.17)], [(-0.30, 0.0), (-0.38, 0.0), (-0.38, 0.17), (-0.30, 0.17)]]
    for poly in (wing, tail, body): d.polygon(P(poly), fill=(250, 250, 252, 255))
    for e in eng: d.polygon(P(e), fill=(200, 205, 215, 255))
    d.polygon(P([(0, -0.95), (0.07, -0.85), (-0.07, -0.85)]), fill=(225, 60, 50, 255))
    d.polygon(P([(0.03, 0.66), (0.0, 0.9), (-0.03, 0.66)]), fill=(225, 60, 50, 255))
    return im.resize((size * SS, size * SS), Image.LANCZOS)


def route_geometry(orig, dest):
    """Great-circle data shared by the renderer and the audio timeline."""
    v1, v2 = vec(orig["lat"], orig["lon"]), vec(dest["lat"], dest["lon"])
    om = math.acos(np.clip(v1 @ v2, -1, 1))
    ps = np.linspace(0, 1, 2001)
    pts = np.array([(math.sin((1 - p) * om) * v1 + math.sin(p * om) * v2) / math.sin(om) for p in ps])
    pole_deg = math.degrees(math.acos(np.clip(pts[:, 2].max(), -1, 1)))
    p_pole = float(ps[int(np.argmax(pts[:, 2]))])
    pole = pole_deg < 7 and 0.08 < p_pole < 0.92
    t_pole = T_TO + math.acos(1 - 2 * p_pole) / math.pi * (T_LAND - T_TO) if pole else None
    return dict(om=om, pole=pole, t_pole=t_pole)


class GlobeScene:
    def __init__(self, cfg):
        self.cfg = cfg
        self.tex = np.load(texture.build())
        self.TH, self.TW, _ = self.tex.shape
        O, D = cfg["orig"], cfg["dest"]
        self.V1, self.V2 = vec(O["lat"], O["lon"]), vec(D["lat"], D["lon"])
        geo = route_geometry(O, D)
        self.OM = geo["om"]; self.pole = geo["pole"]; self.t_pole = geo["t_pole"]
        n = np.cross(self.V1, self.V2); self.NRM = n / np.linalg.norm(n)
        self.PATH = np.array([self.path(p) for p in np.linspace(0, 1, 1400)])
        self.R_CITY = 3000.0
        self.R_OUT = float(np.clip(1000 / self.OM, 440, 2700))
        self.R_FINAL = float(np.clip(950 / self.OM, 420, 2700))
        self.bg = self._make_bg()
        yy, xx = np.mgrid[0:H, 0:W]
        vr = np.sqrt(((xx - W / 2) / (W * 0.8)) ** 2 + ((yy - H / 2) / (H * 0.72)) ** 2)
        self.vig = (np.clip(1.22 - vr * 0.7, 0, 1).astype(np.float32)[..., None]) ** 0.7
        self.plane = plane_sprite(84)
        sh = self.plane.split()[3].point(lambda a: a * 0.5)
        self.plane_shadow = Image.merge("RGBA", (Image.new("L", self.plane.size, 0),) * 3 + (sh,)).filter(ImageFilter.GaussianBlur(3 * SS))
        self.topg = self._vgrad(380 * SS, True, 210); self.botg = self._vgrad(420 * SS, False, 230)
        self.f_sub = font("Inter-SemiBold.otf", 31); self.f_city = font("Inter-Bold.otf", 40)
        self.f_code = font("Inter-SemiBold.otf", 26); self.f_label = font("Inter-SemiBold.otf", 27)
        self.f_hudk = font("Inter-SemiBold.otf", 22); self.f_hudv = font("InterDisplay-Black.otf", 46)
        d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
        self.title = f"{O['display']}  →  {D['display']}"
        fs = 80
        while fs > 46 and d0.textlength(self.title, font=font("InterDisplay-Black.otf", fs)) > 1000 * SS: fs -= 2
        self.f_title = font("InterDisplay-Black.otf", fs)
        self.end_title = f"WELCOME TO {D['display']}"
        es = 56
        while es > 38 and d0.textlength(self.end_title, font=font("InterDisplay-Black.otf", es)) > 820 * SS: es -= 2
        self.f_end = font("InterDisplay-Black.otf", es)
        self.subline = f"{O['code']}  –  {D['code']}   ·   {cfg['subtitle']}"
        ss = 31
        while ss > 20 and self._spaced_width(d0, self.subline, font("Inter-SemiBold.otf", ss), 0.1) > 1000 * SS: ss -= 1
        self.f_subline = font("Inter-SemiBold.otf", ss)

    # ---------- geometry ----------
    def path(self, p):
        return (math.sin((1 - p) * self.OM) * self.V1 + math.sin(p * self.OM) * self.V2) / math.sin(self.OM)

    def tangent(self, P):
        t = np.cross(self.NRM, P); return t / np.linalg.norm(t)

    @staticmethod
    def progress(t): return ease_io((t - T_TO) / (T_LAND - T_TO))

    def camera(self, t):
        p = self.progress(t)
        lc, lo, lf = math.log(self.R_CITY), math.log(self.R_OUT), math.log(self.R_FINAL)
        if t < T_TO:
            return 0.0, math.exp(lerp(math.log(self.R_CITY * 1.15), lc, smooth(t / T_TO)))
        if t < T_LAND:
            u = (t - T_TO) / (T_LAND - T_TO)
            w = smooth(u / 0.28) * (1 - smooth((u - 0.74) / 0.26))
            return p, math.exp(lerp(lc, lo, w))
        if t < T_END:
            return 1.0, math.exp(lerp(lc, math.log(self.R_CITY * 1.1), smooth((t - T_LAND) / (T_END - T_LAND))))
        e = smooth((t - T_END) / 2.3)
        return lerp(1.0, 0.5, e), math.exp(lerp(math.log(self.R_CITY * 1.1), lf, e))

    def basis(self, c):
        C = self.path(c); T = self.tangent(C); E = np.cross(T, C)
        return C, T, E

    # ---------- drawing ----------
    @staticmethod
    def _vgrad(h, top, maxa):
        a = np.linspace(1, 0, h) if top else np.linspace(0, 1, h)
        g = np.zeros((h, W * SS, 4), np.uint8); g[..., 3] = (a[:, None] ** 1.4 * maxa).astype(np.uint8); g[..., :3] = (4, 8, 18)
        return Image.fromarray(g, "RGBA")

    @staticmethod
    def _make_bg():
        rng = np.random.default_rng(3)
        yy = np.linspace(0, 1, H)[:, None, None]
        img = (np.array([6, 10, 22]) * (1 - yy) + np.array([10, 16, 32]) * yy) * np.ones((1, W, 1))
        xs = rng.integers(1, W - 1, 900); ys = rng.integers(1, H - 1, 900); b = rng.uniform(60, 255, 900)
        for x, y, v in zip(xs, ys, b):
            img[y, x] = np.maximum(img[y, x], v * np.array([0.9, 0.95, 1.0]))
            if v > 220:
                img[y - 1:y + 2, x] = np.maximum(img[y - 1:y + 2, x], v * 0.4)
                img[y, x - 1:x + 2] = np.maximum(img[y, x - 1:x + 2], v * 0.4)
        return img.astype(np.float32)

    def render_globe(self, frame, C, T, E, R):
        m = R * 1.12 + 40
        x0, x1 = int(max(0, W / 2 - m)), int(min(W, W / 2 + m))
        y0, y1 = int(max(0, CY - m)), int(min(H, CY + m))
        if x1 <= x0 or y1 <= y0: return
        xs = (np.arange(x0, x1, dtype=np.float32) + 0.5 - W / 2) / R
        ys = (CY - (np.arange(y0, y1, dtype=np.float32) + 0.5)) / R
        X, Y = np.meshgrid(xs, ys)
        rho = np.sqrt(X * X + Y * Y)
        box = frame[y0:y1, x0:x1]
        glow = np.where(rho >= 1, np.exp(-(rho - 1) * R / (14 + R * 0.035)), 0).astype(np.float32)
        box += glow[..., None] * np.array([70, 140, 255], np.float32) * 0.55
        inside = rho < 1 + 1.0 / R
        if not inside.any(): return
        Xi, Yi = X[inside], Y[inside]
        Zi = np.sqrt(np.clip(1 - Xi * Xi - Yi * Yi, 0, 1))
        wx = Xi * E[0] + Yi * T[0] + Zi * C[0]
        wy = Xi * E[1] + Yi * T[1] + Zi * C[1]
        wz = Xi * E[2] + Yi * T[2] + Zi * C[2]
        lat = np.degrees(np.arcsin(np.clip(wz, -1, 1))); lon = np.degrees(np.arctan2(wy, wx))
        u = (lon + 180) / 360 * self.TW - 0.5; v = (90 - lat) / 180 * self.TH - 0.5
        i0 = np.floor(u).astype(np.int64); j0 = np.floor(v).astype(np.int64)
        fu = (u - i0)[:, None].astype(np.float32); fv = (v - j0)[:, None].astype(np.float32)
        i0 %= self.TW; i1 = (i0 + 1) % self.TW; j0 = np.clip(j0, 0, self.TH - 1); j1 = np.clip(j0 + 1, 0, self.TH - 1)
        tx = self.tex
        c = (tx[j0, i0] * (1 - fu) + tx[j0, i1] * fu) * (1 - fv) + (tx[j1, i0] * (1 - fu) + tx[j1, i1] * fu) * fv
        shade = (0.62 + 0.38 * Zi ** 0.55)[:, None]
        rim = ((1 - Zi) ** 3)[:, None]
        c = c * shade * (1 - 0.45 * rim) + np.array([90, 150, 255], np.float32) * 0.45 * rim
        a = np.clip((1 - rho[inside]) * R + 0.5, 0, 1)[:, None]
        box[inside] = box[inside] * (1 - a) + c * a

    @staticmethod
    def _spaced_width(d, text, fnt, spacing):
        return sum(d.textlength(ch, font=fnt) for ch in text) + fnt.size * spacing * (len(text) - 1)

    def spaced(self, d, xy, text, fnt, fill, spacing=0.3):
        widths = [d.textlength(ch, font=fnt) for ch in text]; sp = fnt.size * spacing
        x = xy[0] - (sum(widths) + sp * (len(text) - 1)) / 2
        for ch, w in zip(text, widths):
            d.text((x, xy[1]), ch, font=fnt, fill=fill, anchor="lm"); x += w + sp

    def pill(self, d, cx, cy, text, sub):
        tw = d.textlength(text, font=self.f_city); sw = d.textlength(sub, font=self.f_code)
        pw = tw + sw + 70 * SS; ph = 66 * SS
        cx = min(max(cx, pw / 2 + 24 * SS), W * SS - pw / 2 - 24 * SS)
        x0 = cx - pw / 2; y0 = cy - ph / 2
        d.rounded_rectangle((x0, y0, x0 + pw, y0 + ph), radius=ph / 2, fill=(10, 18, 32, 205),
                            outline=(255, 255, 255, 70), width=2 * SS)
        d.text((x0 + 28 * SS, cy), text, font=self.f_city, fill=(255, 255, 255, 255), anchor="lm")
        d.text((x0 + 42 * SS + tw, cy + 2 * SS), sub, font=self.f_code, fill=GOLD + (255,), anchor="lm")

    def altitude(self, t):
        cr = self.cfg["cruise_ft"]
        if t < T_TO: return 0
        if t < T_TO + 4: return cr * smooth((t - T_TO) / 4)
        if t < T_LAND - 5: return cr
        if t < T_LAND: return cr * smooth((T_LAND - t) / 5)
        return 0

    @staticmethod
    def status(t):
        if t < T_TO: return "BOARDING"
        if t < T_TO + 4: return "CLIMBING"
        if t < T_LAND - 5: return "CRUISING"
        if t < T_LAND: return "DESCENDING"
        return "LANDED"

    def frame(self, t):
        cfg = self.cfg; O, D = cfg["orig"], cfg["dest"]
        c, R = self.camera(t)
        C, T, E = self.basis(c)
        img = self.bg.copy()
        self.render_globe(img, C, T, E, R)
        img *= self.vig
        base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")
        ov = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)

        def S(v):
            return (W / 2 + (v @ E) * R) * SS, (CY - (v @ T) * R) * SS, v @ C

        cities = []
        boxes = []
        for city, off in ((O, 1), (D, -1)):
            x, y, z = S(vec(city["lat"], city["lon"]))
            if z < 0.1 or not (-100 * SS < x < (W + 100) * SS and -100 * SS < y < (H + 100) * SS): continue
            cities.append((x, y, city, off))
            boxes.append((x - 200 * SS, y + off * 72 * SS - 40 * SS, x + 200 * SS, y + off * 72 * SS + 40 * SS))

        la = clamp((2300 - R) / 900) * 0.55
        if la > 0.02:
            for name, lat, lon in LABELS:
                x, y, z = S(vec(lat, lon))
                if z <= 0.25: continue
                wdt = self._spaced_width(d, name, self.f_label, 0.3)
                bb = (x - wdt / 2, y - 20 * SS, x + wdt / 2, y + 20 * SS)
                if bb[0] < 10 * SS or bb[2] > (W - 10) * SS or bb[1] < 0 or bb[3] > H * SS: continue
                if any(not (bb[2] < b[0] or bb[0] > b[2] or bb[3] < b[1] or bb[1] > b[3]) for b in boxes): continue
                boxes.append(bb)
                self.spaced(d, (x, y), name, self.f_label, (255, 255, 255, int(255 * la * clamp((z - 0.25) / 0.2))))

        if self.pole:
            x, y, z = S(np.array([0, 0, 1.0]))
            if z > 0.15:
                a = int(255 * clamp((z - 0.15) / 0.2) * clamp((3000 - R) / 900))
                if a > 4:
                    d.ellipse((x - 9 * SS, y - 9 * SS, x + 9 * SS, y + 9 * SS), fill=(255, 255, 255, a))
                    d.ellipse((x - 22 * SS, y - 22 * SS, x + 22 * SS, y + 22 * SS), outline=(255, 255, 255, a // 2), width=2 * SS)
                    d.text((x + 34 * SS, y), "NORTH POLE", font=self.f_label, fill=(255, 255, 255, a), anchor="lm")

        p = self.progress(t)
        pts = [S(v) for v in self.PATH]
        lw = int(max(3, min(6, 4 * (R / 1200) ** 0.3))) * SS
        nfl = int(p * (len(pts) - 1))

        def runs(seq):
            cur = []
            for q in seq:
                if q[2] > 0.02: cur.append((q[0], q[1]))
                elif cur: yield cur; cur = []
            if cur: yield cur
        for run in runs(pts[nfl:]):
            for i in range(0, len(run) - 1, 12):
                seg = run[i:i + 7]
                if len(seg) > 1: d.line(seg, fill=(255, 255, 255, 120), width=max(SS * 2, lw // 2))
        pp = S(self.path(p))
        for run in runs(pts[:nfl + 1] + [pp]):
            if len(run) > 1:
                d.line(run, fill=(255, 190, 60, 90), width=lw * 3, joint="curve")
                d.line(run, fill=(255, 210, 100, 255), width=lw, joint="curve")

        for x, y, city, off in cities:
            pulse = (t * 0.8) % 1.0; r = (14 + 46 * pulse) * SS
            d.ellipse((x - r, y - r, x + r, y + r), outline=GOLD + (int(200 * (1 - pulse)),), width=3 * SS)
            d.ellipse((x - 13 * SS, y - 13 * SS, x + 13 * SS, y + 13 * SS), fill=GOLD + (255,), outline=(255, 255, 255, 255), width=4 * SS)
            self.pill(d, x, y + off * 72 * SS, city["display"], city["code"])

        if pp[2] > 0:
            q2 = S(self.path(min(p + 0.003, 1.0))) if p < 0.997 else S(self.path(1.0))
            q1 = S(self.path(max(p - 0.003, 0.0))) if p >= 0.997 else pp
            moved = abs(q2[0] - q1[0]) + abs(q2[1] - q1[1]) > 1e-3
            hd = math.atan2(q2[1] - q1[1], q2[0] - q1[0]) if moved else -math.pi / 2
            ang = -math.degrees(hd) - 90
            af = clamp((t - T_TO) / 3) * clamp((T_LAND - t) / 3)
            sc = 0.85 + 0.25 * af
            ps = self.plane.rotate(ang, resample=Image.BICUBIC, expand=True)
            sh = self.plane_shadow.rotate(ang, resample=Image.BICUBIC, expand=True)
            ps = ps.resize((int(ps.width * sc), int(ps.height * sc)), Image.LANCZOS)
            sh = sh.resize((int(sh.width * sc), int(sh.height * sc)), Image.LANCZOS)
            so = (8 + 30 * af) * SS
            ov.alpha_composite(sh, (int(pp[0] - sh.width / 2 + so), int(pp[1] - sh.height / 2 + so)))
            ov.alpha_composite(ps, (int(pp[0] - ps.width / 2), int(pp[1] - ps.height / 2)))

        ov.alpha_composite(self.topg, (0, 0))
        ta = int(255 * smooth(t / 0.8))
        d.text((W * SS / 2, 150 * SS), self.title, font=self.f_title, fill=(255, 255, 255, ta), anchor="mm")
        self.spaced(d, (W * SS / 2, 226 * SS), self.subline, self.f_subline, GOLD + (ta,), spacing=0.1)

        if self.pole:
            b0, b1 = self.t_pole - 1.2, self.t_pole + 1.8
            if b0 - 0.1 < t < b1 + 0.4:
                ba = smooth((t - b0) / 0.35) * (1 - smooth((t - b1) / 0.4))
                k = clamp((t - b0) / 0.35)
                fb = font("InterDisplay-Black.otf", 40 * (1 + 0.15 * math.sin(math.pi * k) * (1 - k)))
                txt = "FLYING OVER THE NORTH POLE"
                tw = d.textlength(txt, font=fb); y = 380 * SS
                d.rounded_rectangle((W * SS / 2 - tw / 2 - 34 * SS, y - 42 * SS, W * SS / 2 + tw / 2 + 34 * SS, y + 42 * SS),
                                    radius=42 * SS, fill=GOLD + (int(235 * ba),))
                d.text((W * SS / 2, y), txt, font=fb, fill=(20, 16, 6, int(255 * ba)), anchor="mm")

        ov.alpha_composite(self.botg, (0, (H - 420) * SS))
        vals = [("DISTANCE", f"{cfg['dist_km'] * p:,.0f} km"), ("ALTITUDE", f"{self.altitude(t):,.0f} ft"),
                ("FLIGHT TIME", fmt_hm(cfg["flight_min"] * p))]
        hy = 1690 * SS; colw = W * SS / 3
        for i, (k, v) in enumerate(vals):
            cx = colw * (i + 0.5)
            d.text((cx, hy - 40 * SS), k, font=self.f_hudk, fill=GOLD + (230,), anchor="mm")
            d.text((cx, hy + 14 * SS), v, font=self.f_hudv, fill=(255, 255, 255, 255), anchor="mm")
        bx0, bx1, by = 90 * SS, (W - 90) * SS, 1800 * SS
        d.rounded_rectangle((bx0, by - 4 * SS, bx1, by + 4 * SS), radius=4 * SS, fill=(255, 255, 255, 60))
        d.rounded_rectangle((bx0, by - 4 * SS, bx0 + (bx1 - bx0) * p, by + 4 * SS), radius=4 * SS, fill=GOLD + (255,))
        px_ = bx0 + (bx1 - bx0) * p
        d.ellipse((px_ - 9 * SS, by - 9 * SS, px_ + 9 * SS, by + 9 * SS), fill=(255, 255, 255, 255))
        d.text((bx0, by + 40 * SS), O["code"], font=self.f_hudk, fill=(255, 255, 255, 200), anchor="lm")
        d.text((bx1, by + 40 * SS), D["code"], font=self.f_hudk, fill=(255, 255, 255, 200), anchor="rm")
        d.text((W * SS / 2, by + 40 * SS), self.status(t), font=self.f_hudk, fill=(255, 255, 255, 230), anchor="mm")

        if t > T_END + 0.8:
            ea = int(255 * smooth((t - T_END - 0.8) / 0.6))
            cy = 400 * SS
            d.rounded_rectangle((90 * SS, cy - 82 * SS, (W - 90) * SS, cy + 82 * SS), radius=40 * SS,
                                fill=(10, 18, 32, int(215 * ea / 255)), outline=GOLD + (ea,), width=3 * SS)
            d.text((W * SS / 2, cy - 20 * SS), self.end_title, font=self.f_end, fill=(255, 255, 255, ea), anchor="mm")
            d.text((W * SS / 2, cy + 44 * SS), f"{cfg['dist_km']:,} km  ·  about {fmt_hm(cfg['flight_min'])}",
                   font=self.f_sub, fill=GOLD + (ea,), anchor="mm")

        ov = ov.resize((W, H), Image.LANCZOS)
        base.alpha_composite(ov)
        f = smooth(t / 0.5) * smooth((DUR - t) / 0.6)
        arr = np.asarray(base.convert("RGB"))
        if f < 0.999: arr = (arr.astype(np.float32) * f).astype(np.uint8)
        return arr


def _render_segment(args):
    cfg, a, b, out = args
    scene = GlobeScene(cfg)
    tmp = out[:-4] + ".tmp.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                           "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for i in range(a, b):
        ff.stdin.write(scene.frame(i / FPS).tobytes())
        if (i - a) % 120 == 0: print(f"  segment {a}-{b}: frame {i - a}/{b - a}", flush=True)
    ff.stdin.close()
    if ff.wait() != 0: raise RuntimeError("ffmpeg failed")
    os.replace(tmp, out)
    return out


def render(cfg, out_path, stills=None, workers=None):
    texture.build()
    if stills:
        scene = GlobeScene(cfg)
        for t in stills:
            Image.fromarray(scene.frame(t)).save(f"{out_path}_{t:05.1f}.png")
        return
    n = int(DUR * FPS)
    k = max(1, min(workers or os.cpu_count() or 1, 4))
    with tempfile.TemporaryDirectory() as td:
        jobs = [(cfg, n * i // k, n * (i + 1) // k, os.path.join(td, f"seg{i}.mp4")) for i in range(k)]
        with get_context("fork").Pool(k) as pool:
            segs = pool.map(_render_segment, jobs)
        lst = os.path.join(td, "list.txt")
        with open(lst, "w") as f:
            f.writelines(f"file '{s}'\n" for s in segs)
        tmp = str(out_path)[:-4] + ".tmp.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", tmp], check=True)
        os.replace(tmp, out_path)
