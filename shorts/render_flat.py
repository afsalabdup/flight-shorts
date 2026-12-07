"""24-second vertical flight animation on the flat regional map (India, Gulf, Arabian Sea)."""
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import basemap
from .basemap import to_px
from .common import FONTS, FPS, H, SS, W, fmt_hm

DUR = 24.0
T_TAKEOFF, T_LAND = 3.0, 19.0
GOLD = (255, 205, 90)

LABELS = [("INDIA", 21.5, 78.5), ("ARABIAN SEA", 15.0, 63.5), ("SAUDI ARABIA", 23.0, 46.5), ("IRAN", 30.0, 56.0),
          ("PAKISTAN", 28.5, 67.5), ("OMAN", 20.5, 56.8), ("BAY OF BENGAL", 15.0, 88.0), ("RED SEA", 19.6, 38.6),
          ("YEMEN", 15.6, 47.0), ("UAE", 23.4, 54.3), ("QATAR", 25.0, 51.15), ("NEPAL", 28.4, 84.0),
          ("SRI LANKA", 7.6, 80.7), ("MALDIVES", 3.2, 73.3), ("AFGHANISTAN", 33.8, 66.0), ("IRAQ", 32.5, 43.5)]


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), int(size * SS))


def clamp(x, a=0, b=1): return max(a, min(b, x))
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)
def ease_io(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def lerp(a, b, t): return a + (b - a) * t


def gc_points(a, b, n=600):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    v1 = np.array([math.cos(la1) * math.cos(lo1), math.cos(la1) * math.sin(lo1), math.sin(la1)])
    v2 = np.array([math.cos(la2) * math.cos(lo2), math.cos(la2) * math.sin(lo2), math.sin(la2)])
    om = math.acos(np.clip(np.dot(v1, v2), -1, 1))
    pts = []
    for t in np.linspace(0, 1, n):
        v = (math.sin((1 - t) * om) * v1 + math.sin(t * om) * v2) / math.sin(om)
        pts.append((math.degrees(math.asin(v[2])), math.degrees(math.atan2(v[1], v[0]))))
    return pts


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


def vgrad(h, top, maxa):
    a = np.linspace(1, 0, h) if top else np.linspace(0, 1, h)
    g = np.zeros((h, W * SS, 4), np.uint8); g[..., 3] = (a[:, None] ** 1.4 * maxa).astype(np.uint8); g[..., :3] = (4, 10, 22)
    return Image.fromarray(g, "RGBA")


class FlatScene:
    def __init__(self, cfg):
        self.cfg = cfg
        self.base = Image.open(basemap.build()).convert("RGB")
        o, d = cfg["orig"], cfg["dest"]
        self.O = (o["lat"], o["lon"]); self.D = (d["lat"], d["lon"])
        self.path_px = np.array([to_px(la, lo) for la, lo in gc_points(self.O, self.D)])
        self.o_px = np.array(to_px(*self.O)); self.d_px = np.array(to_px(*self.D))
        self.mid_px = (self.o_px + self.d_px) / 2
        span = np.abs(self.o_px - self.d_px)
        self.end_z = min(1.3, 1080 * 0.8 / max(span[0], 1), 1920 * 0.36 / max(span[1], 1))
        self.mid_z = max(0.95, min(2.2, 1920 * 0.5 / max(span[1], 1), 1080 * 0.6 / max(span[0], 1)))
        # the origin pill sits below its marker unless the route heads south, then above
        self.o_off = 1 if self.d_px[1] <= self.o_px[1] else -1
        self.plane = plane_sprite(84)
        sh = self.plane.split()[3].point(lambda a: a * 0.45)
        self.plane_shadow = Image.merge("RGBA", (Image.new("L", self.plane.size, 0),) * 3 + (sh,)).filter(ImageFilter.GaussianBlur(3 * SS))
        yy, xx = np.mgrid[0:H, 0:W]
        vr = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.70)) ** 2)
        self.vignette = Image.fromarray((255 * np.clip(1.25 - vr * 0.75, 0, 1) ** 0.6).astype(np.uint8))
        self.topg = vgrad(380 * SS, True, 210); self.botg = vgrad(420 * SS, False, 230)
        self.f_sub = font("Inter-SemiBold.otf", 34); self.f_city = font("Inter-Bold.otf", 40)
        self.f_code = font("Inter-SemiBold.otf", 26); self.f_label = font("Inter-SemiBold.otf", 30)
        self.f_hudk = font("Inter-SemiBold.otf", 22); self.f_hudv = font("InterDisplay-Black.otf", 46)
        d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
        self.title = f"{o['display']}  →  {d['display']}"
        fs = 84
        while fs > 48 and d0.textlength(self.title, font=font("InterDisplay-Black.otf", fs)) > 1000 * SS: fs -= 2
        self.f_title = font("InterDisplay-Black.otf", fs)
        self.end_title = f"WELCOME TO {d['display']}"
        es = 64
        while es > 40 and d0.textlength(self.end_title, font=font("InterDisplay-Black.otf", es)) > 780 * SS: es -= 2
        self.f_end = font("InterDisplay-Black.otf", es)
        self.subline = f"{o['code']}  –  {d['code']}   ·   {cfg['subtitle']}"
        ss = 34
        while ss > 22 and self._spaced_width(d0, self.subline, font("Inter-SemiBold.otf", ss), 0.12) > 1000 * SS: ss -= 1
        self.f_subline = font("Inter-SemiBold.otf", ss)

    # ---------- motion ----------
    def path_at(self, p):
        p = min(max(p, 0), 1)
        f = p * (len(self.path_px) - 1); i = int(f); i2 = min(i + 1, len(self.path_px) - 1); t = f - i
        return self.path_px[i] * (1 - t) + self.path_px[i2] * t

    def heading_at(self, p):
        a = self.path_at(max(p - 0.004, 0)); b = self.path_at(min(p + 0.004, 1))
        return math.atan2(b[1] - a[1], b[0] - a[0])

    @staticmethod
    def progress(t):
        return ease_io((t - T_TAKEOFF) / (T_LAND - T_TAKEOFF))

    def camera(self, t):
        p = self.progress(t)
        if t < T_TAKEOFF:
            return self.o_px, lerp(2.6, 2.2, smooth(t / T_TAKEOFF))
        if t < T_LAND:
            u = (t - T_TAKEOFF) / (T_LAND - T_TAKEOFF)
            z = 2.2 - (2.2 - self.mid_z) * math.sin(math.pi * u) ** 1.2
            z = lerp(z, 2.0, smooth((u - 0.8) / 0.2))
            return self.path_at(p) + np.array([0, 60]) * (1 - math.sin(math.pi * u)), z
        if t < 21.0:
            return self.d_px, lerp(2.0, 2.3, smooth((t - T_LAND) / 2))
        u = smooth((t - 21.0) / 2.2)
        return self.d_px * (1 - u) + (self.mid_px + np.array([0, 260])) * u, lerp(2.3, self.end_z, u)

    # ---------- drawing helpers ----------
    @staticmethod
    def _spaced_width(d, text, fnt, spacing):
        return sum(d.textlength(ch, font=fnt) for ch in text) + fnt.size * spacing * (len(text) - 1)

    def spaced(self, d, xy, text, fnt, fill, spacing=0.18):
        widths = [d.textlength(ch, font=fnt) for ch in text]
        sp = fnt.size * spacing
        x = xy[0] - (sum(widths) + sp * (len(text) - 1)) / 2
        for ch, w in zip(text, widths):
            d.text((x, xy[1]), ch, font=fnt, fill=fill, anchor="lm"); x += w + sp

    def pill(self, d, cx, cy, text, sub):
        tw = d.textlength(text, font=self.f_city); sw = d.textlength(sub, font=self.f_code)
        pw = tw + sw + 70 * SS; ph = 66 * SS
        cx = min(max(cx, pw / 2 + 24 * SS), W * SS - pw / 2 - 24 * SS)
        x0 = cx - pw / 2; y0 = cy - ph / 2
        d.rounded_rectangle((x0, y0, x0 + pw, y0 + ph), radius=ph / 2, fill=(10, 18, 32, 200),
                            outline=(255, 255, 255, 70), width=2 * SS)
        d.text((x0 + 28 * SS, cy), text, font=self.f_city, fill=(255, 255, 255, 255), anchor="lm")
        d.text((x0 + 42 * SS + tw, cy + 2 * SS), sub, font=self.f_code, fill=(255, 196, 64, 255), anchor="lm")
        return (x0, y0, x0 + pw, y0 + ph)

    # ---------- frame ----------
    def frame(self, t):
        cfg = self.cfg
        c, z = self.camera(t)
        sx = 1 / z
        x0 = c[0] - W / 2 * sx; y0 = c[1] - H / 2 * sx
        img = self.base.transform((W, H), Image.AFFINE, (sx, 0, x0, 0, sx, y0), resample=Image.BILINEAR, fillcolor=(8, 26, 52))
        img = Image.composite(img, Image.new("RGB", (W, H), (4, 10, 20)), self.vignette)

        def S(pt): return ((pt[0] - x0) * z * SS, (pt[1] - y0) * z * SS)

        ov = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        p = self.progress(t)

        # city markers first so labels can avoid them
        boxes = []
        city_draws = []
        for pt, city, off in ((self.o_px, cfg["orig"], self.o_off), (self.d_px, cfg["dest"], -self.o_off)):
            sp = S(pt)
            if not (-60 * SS < sp[0] < (W + 60) * SS and -60 * SS < sp[1] < (H + 60) * SS): continue
            city_draws.append((sp, city, off))
            boxes.append((sp[0] - 200 * SS, sp[1] + off * 72 * SS - 40 * SS, sp[0] + 200 * SS, sp[1] + off * 72 * SS + 40 * SS))

        la = int(255 * clamp((2.3 - z) / 0.9) * 0.45)
        if la > 4:
            for name, lat, lon in LABELS:
                px = S(to_px(lat, lon))
                wdt = self._spaced_width(d, name, self.f_label, 0.35)
                bb = (px[0] - wdt / 2, px[1] - 20 * SS, px[0] + wdt / 2, px[1] + 20 * SS)
                if bb[0] < 10 * SS or bb[2] > (W - 10) * SS or bb[1] < 0 or bb[3] > H * SS: continue
                if any(not (bb[2] < b[0] or bb[0] > b[2] or bb[3] < b[1] or bb[1] > b[3]) for b in boxes): continue
                boxes.append(bb)
                self.spaced(d, px, name, self.f_label, (255, 255, 255, la), spacing=0.35)

        route = [S(q) for q in self.path_px]
        lw = max(3, int(4 * min(z, 1.6))) * SS
        for i in range(0, len(route) - 1, 14):
            d.line(route[i:i + 8], fill=(255, 255, 255, 110), width=lw // 2 + SS)
        n = int(p * (len(route) - 1))
        if n > 1:
            trail = route[:n + 1] + [S(self.path_at(p))]
            d.line(trail, fill=(255, 190, 60, 90), width=lw * 3, joint="curve")
            d.line(trail, fill=GOLD + (255,), width=lw, joint="curve")

        for sp, city, off in city_draws:
            pulse = (t * 0.8) % 1.0; r = (14 + 46 * pulse) * SS
            d.ellipse((sp[0] - r, sp[1] - r, sp[0] + r, sp[1] + r), outline=GOLD + (int(200 * (1 - pulse)),), width=3 * SS)
            d.ellipse((sp[0] - 13 * SS, sp[1] - 13 * SS, sp[0] + 13 * SS, sp[1] + 13 * SS), fill=GOLD + (255,),
                      outline=(255, 255, 255, 255), width=4 * SS)
            self.pill(d, sp[0], sp[1] + off * 72 * SS, city["display"], city["code"])

        pp = S(self.path_at(p))
        hd = self.heading_at(0.001 if t < T_TAKEOFF else p)
        ang = -math.degrees(hd) - 90
        alt_f = clamp(p / 0.12) * clamp((1 - p) / 0.15)
        sc = 0.85 + 0.25 * alt_f
        ps = self.plane.rotate(ang, resample=Image.BICUBIC, expand=True)
        sh = self.plane_shadow.rotate(ang, resample=Image.BICUBIC, expand=True)
        ps = ps.resize((int(ps.width * sc), int(ps.height * sc)), Image.LANCZOS)
        sh = sh.resize((int(sh.width * sc), int(sh.height * sc)), Image.LANCZOS)
        so = (8 + 30 * alt_f) * SS
        ov.alpha_composite(sh, (int(pp[0] - sh.width / 2 + so), int(pp[1] - sh.height / 2 + so)))
        ov.alpha_composite(ps, (int(pp[0] - ps.width / 2), int(pp[1] - ps.height / 2)))

        ta = int(255 * smooth(t / 0.8))
        ov.alpha_composite(self.topg, (0, 0))
        d.text((W * SS / 2, 150 * SS), self.title, font=self.f_title, fill=(255, 255, 255, ta), anchor="mm")
        self.spaced(d, (W * SS / 2, 228 * SS), self.subline, self.f_subline, GOLD + (ta,), spacing=0.12)

        ov.alpha_composite(self.botg, (0, (H - 420) * SS))
        cruise = cfg["cruise_ft"]
        if p < 0.12: alt = cruise * smooth(p / 0.12)
        elif p > 0.85: alt = cruise * smooth((1 - p) / 0.15)
        else: alt = cruise
        if t < T_TAKEOFF: status = "BOARDING"
        elif p < 0.12: status = "CLIMBING"
        elif p < 0.85: status = "CRUISING"
        elif t < T_LAND: status = "DESCENDING"
        else: status = "LANDED"
        vals = [("DISTANCE", f"{cfg['dist_km'] * p:,.0f} km"), ("ALTITUDE", f"{alt:,.0f} ft"),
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
        d.text((bx0, by + 40 * SS), cfg["orig"]["code"], font=self.f_hudk, fill=(255, 255, 255, 200), anchor="lm")
        d.text((bx1, by + 40 * SS), cfg["dest"]["code"], font=self.f_hudk, fill=(255, 255, 255, 200), anchor="rm")
        d.text((W * SS / 2, by + 40 * SS), status, font=self.f_hudk, fill=(255, 255, 255, 230), anchor="mm")

        if t > 21.6:
            ea = int(255 * smooth((t - 21.6) / 0.6))
            cy = 1440 * SS
            d.rounded_rectangle((120 * SS, cy - 80 * SS, (W - 120) * SS, cy + 80 * SS), radius=40 * SS,
                                fill=(10, 18, 32, int(210 * ea / 255)), outline=GOLD + (ea,), width=3 * SS)
            d.text((W * SS / 2, cy - 18 * SS), self.end_title, font=self.f_end, fill=(255, 255, 255, ea), anchor="mm")
            d.text((W * SS / 2, cy + 46 * SS), f"{cfg['dist_km']:,} km  ·  about {fmt_hm(cfg['flight_min'])}",
                   font=self.f_sub, fill=GOLD + (ea,), anchor="mm")

        ov = ov.resize((W, H), Image.LANCZOS)
        img = img.convert("RGBA"); img.alpha_composite(ov)
        fade = smooth(t / 0.5) * smooth((DUR - t) / 0.6)
        arr = np.asarray(img.convert("RGB"))
        if fade < 0.999: arr = (arr.astype(np.float32) * fade).astype(np.uint8)
        return arr


def render(cfg, out_path, stills=None):
    scene = FlatScene(cfg)
    if stills:
        for t in stills:
            Image.fromarray(scene.frame(t)).save(f"{out_path}_{t:05.1f}.png")
        return
    tmp = str(out_path)[:-4] + ".tmp.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                           "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    n = int(DUR * FPS)
    for i in range(n):
        ff.stdin.write(scene.frame(i / FPS).tobytes())
        if i % 120 == 0: print(f"  frame {i}/{n}", flush=True)
    ff.stdin.close()
    if ff.wait() != 0: raise RuntimeError("ffmpeg failed")
    os.replace(tmp, out_path)
