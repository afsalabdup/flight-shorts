"""Things that change from route to route so the series doesn't feel templated:
opening hook line, a 'Did you know?' card about the destination, voices, greeting, chime
and engine character. Also the shared bottom HUD, laid out clear of the Shorts/Reels buttons."""
import math

from PIL import ImageFont

from .common import FONTS, SS, W, fmt_hm

GOLD = (255, 205, 90)


def font(name, size): return ImageFont.truetype(str(FONTS / name), int(size * SS))
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)


# Layout (px, 1080x1920). Text stays above y=1540 (caption/username area), below y=150 (top bar),
# and left of x=940 between y=900 and 1540 (like/comment/share buttons).
TITLE_Y, SUBLINE_Y = 230, 305
HOOK_Y = 470
FACT_Y = 520
HUD_Y, BAR_Y = 1365, 1462
END_FLAT_Y = 1175


def hook_lines(cfg, dur_s):
    if cfg.get("quiz"): return ("GUESS WHERE", "THIS FLIGHT LANDS")
    o, d = cfg["orig"]["display"], cfg["dest"]["display"]
    hm = fmt_hm(cfg["flight_min"]).upper().replace(" ", "")
    km = f"{cfg['dist_km']:,} KM"
    opts = [
        (f"{hm} IN THE AIR", f"IN {int(dur_s)} SECONDS"),
        (km, "NON-STOP"),
        ("THIS IS HOW YOU", f"FLY TO {d}"),
        ("EVER FLOWN", "THIS ROUTE?"),
        (f"{d}-BOUND", "BUCKLE UP"),
        (f"{o} TO {d}", "FROM ABOVE"),
    ]
    return opts[(cfg["n"] * 5) % len(opts)]


def draw_hook(d, t, cfg, dur_s, end=2.9):
    if t > end + 0.4: return
    a = 1 - smooth((t - end) / 0.35)          # visible from the first frame
    if a <= 0: return
    A = int(255 * a)
    k = 1 + 0.10 * (1 - smooth(t / 0.45))
    l1, l2 = hook_lines(cfg, dur_s)
    size = 76
    f = font("InterDisplay-Black.otf", size)
    while size > 40 and max(d.textlength(l1, font=f), d.textlength(l2, font=f)) > 900 * SS:
        size -= 2; f = font("InterDisplay-Black.otf", size)
    f = font("InterDisplay-Black.otf", size * k)
    for i, (txt, col) in enumerate(((l1, (255, 255, 255)), (l2, GOLD))):
        d.text((W * SS / 2, (HOOK_Y + i * size * 1.12) * SS), txt, font=f, fill=col + (A,), anchor="mm",
               stroke_width=6 * SS, stroke_fill=(0, 0, 0, int(A * 0.85)))


def fact_window(cruise_from, cruise_to, busy=None, want=5.6):
    """Longest gap in the cruise period that avoids the 'busy' interval (e.g. the North Pole badge)."""
    gaps = [(cruise_from, cruise_to)]
    if busy:
        b0, b1 = busy
        gaps = [(cruise_from, min(cruise_to, b0)), (max(cruise_from, b1), cruise_to)]
    a, b = max(gaps, key=lambda g: g[1] - g[0])
    if b - a < 3.5: return None
    mid = (a + b) / 2; h = min(want, b - a) / 2
    return mid - h, mid + h


def _wrap(d, text, fnt, maxw):
    lines, cur = [], ""
    for w in text.split():
        test = (cur + " " + w).strip()
        if cur and d.textlength(test, font=fnt) > maxw: lines.append(cur); cur = w
        else: cur = test
    if cur: lines.append(cur)
    return lines


def draw_quiz_card(d, t, window):
    """In 'guess the destination' routes the fact card (it names the city) becomes the question."""
    if not window: return
    s, e = window
    if not (s - 0.1 < t < e + 0.5): return
    a = smooth((t - s) / 0.45) * (1 - smooth((t - e) / 0.45)); A = int(255 * a)
    if a <= 0: return
    y0 = (FACT_Y - 95) * SS + (1 - smooth((t - s) / 0.45)) * 24 * SS
    d.rounded_rectangle((110 * SS, y0, (W - 110) * SS, y0 + 190 * SS), radius=30 * SS,
                        fill=(10, 18, 32, int(205 * a)), outline=GOLD + (int(A * 0.9),), width=3 * SS)
    d.text((W * SS / 2, y0 + 62 * SS), "WHERE ARE WE LANDING?", font=font("InterDisplay-Black.otf", 52), fill=GOLD + (A,), anchor="mm")
    d.text((W * SS / 2, y0 + 136 * SS), "Comment your guess before touchdown!", font=font("Inter-SemiBold.otf", 38),
           fill=(255, 255, 255, A), anchor="mm")


def draw_countdown(d, t, at, n=3):
    if not (at <= t < at + n): return
    u = t - at; k = n - int(u); fr = u % 1
    kc = 0.6 + 0.4 * smooth(fr / 0.2); ac = int(255 * (1 - smooth((fr - 0.75) / 0.25)))
    r = 100 * kc; cx, cy = W / 2, FACT_Y
    d.ellipse(((cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS), fill=(10, 18, 32, int(ac * 0.85)), outline=GOLD + (ac,), width=5 * SS)
    d.text((cx * SS, (cy + 4) * SS), str(k), font=font("InterDisplay-Black.otf", 130 * kc), fill=(255, 255, 255, ac), anchor="mm")


def draw_reveal(d, t, at, name):
    if not (at <= t < at + 2.6): return
    ks = 0.7 + 0.3 * smooth((t - at) / 0.25); al = int(255 * smooth((t - at) / 0.2) * (1 - smooth((t - at - 2.2) / 0.4)))
    size = 104
    while size > 50 and d.textlength(f"IT'S {name}!", font=font("InterDisplay-Black.otf", size)) > 960 * SS: size -= 4
    d.text((W * SS / 2, FACT_Y * SS), f"IT'S {name}!", font=font("InterDisplay-Black.otf", size * ks), fill=GOLD + (al,), anchor="mm",
           stroke_width=8 * SS, stroke_fill=(0, 0, 0, al))


def draw_fact(d, t, cfg, window):
    fact = cfg.get("fact")
    if not fact or not window: return
    s, e = window
    if not (s - 0.1 < t < e + 0.5): return
    a = smooth((t - s) / 0.45) * (1 - smooth((t - e) / 0.45))
    if a <= 0: return
    A = int(255 * a)
    fk = font("Inter-Bold.otf", 26); ft = font("Inter-SemiBold.otf", 38)
    lines = _wrap(d, fact, ft, 760 * SS)
    lh = 50
    h = 74 + lh * len(lines) + 26
    y0 = (FACT_Y - h / 2) * SS + (1 - smooth((t - s) / 0.45)) * 24 * SS
    d.rounded_rectangle((110 * SS, y0, (W - 110) * SS, y0 + h * SS), radius=30 * SS,
                        fill=(10, 18, 32, int(205 * a)), outline=GOLD + (int(A * 0.9),), width=3 * SS)
    d.text((W * SS / 2, y0 + 44 * SS), f"DID YOU KNOW?  ·  {cfg['dest']['display']}", font=fk, fill=GOLD + (A,), anchor="mm")
    for i, ln in enumerate(lines):
        d.text((W * SS / 2, y0 + (88 + i * lh) * SS), ln, font=ft, fill=(255, 255, 255, A), anchor="mm")


def draw_hud(d, f_key, f_val, vals, p, o_code, d_code, status):
    centers = (260, 540, 820)
    for cx, (k, v) in zip(centers, vals):
        d.text((cx * SS, (HUD_Y - 40) * SS), k, font=f_key, fill=GOLD + (240,), anchor="mm", stroke_width=4 * SS, stroke_fill=(0, 0, 0, 170))
        d.text((cx * SS, (HUD_Y + 14) * SS), v, font=f_val, fill=(255, 255, 255, 255), anchor="mm", stroke_width=5 * SS, stroke_fill=(0, 0, 0, 190))
    bx0, bx1, by = 170 * SS, 910 * SS, BAR_Y * SS
    d.rounded_rectangle((bx0, by - 4 * SS, bx1, by + 4 * SS), radius=4 * SS, fill=(255, 255, 255, 60))
    d.rounded_rectangle((bx0, by - 4 * SS, bx0 + (bx1 - bx0) * p, by + 4 * SS), radius=4 * SS, fill=GOLD + (255,))
    px = bx0 + (bx1 - bx0) * p
    d.ellipse((px - 9 * SS, by - 9 * SS, px + 9 * SS, by + 9 * SS), fill=(255, 255, 255, 255))
    d.text((bx0, by + 38 * SS), o_code, font=f_key, fill=(255, 255, 255, 200), anchor="lm", stroke_width=4 * SS, stroke_fill=(0, 0, 0, 170))
    d.text((bx1, by + 38 * SS), d_code, font=f_key, fill=(255, 255, 255, 200), anchor="rm", stroke_width=4 * SS, stroke_fill=(0, 0, 0, 170))
    d.text((W * SS / 2, by + 38 * SS), status, font=f_key, fill=(255, 255, 255, 230), anchor="mm", stroke_width=4 * SS, stroke_fill=(0, 0, 0, 170))


# ---------------------------------------------------------------- audio variety
# Only public-domain voices (LibriVox-trained Piper models), so monetised videos are fine.
CAPTAINS = ["en/en_US/john/medium/en_US-john-medium", "en/en_US/norman/medium/en_US-norman-medium",
            "en/en_US/bryce/medium/en_US-bryce-medium"]
CREW = ["en/en_GB/cori/high/en_GB-cori-high", "en/en_US/kristin/medium/en_US-kristin-medium"]


def voices_for(n):
    return {"captain": CAPTAINS[n % len(CAPTAINS)], "crew": CREW[(n // len(CAPTAINS)) % len(CREW)]}


def greeting(cfg):
    opts = ["Good evening ladies and gentlemen", "Good afternoon ladies and gentlemen", "Hello everyone",
            "Welcome aboard, ladies and gentlemen"]
    return opts[cfg["n"] % len(opts)]


def chime_style(n): return n % 3          # 0 = classic two-tone, 1 = single ding, 2 = three-tone
def engine_style(cfg): return "wide" if cfg["dist_km"] > 5000 else "narrow"


def bottom_grad():
    """Dark band behind the HUD: ramps in from y=1040 and is near-solid from y~1290 down."""
    import numpy as np
    from PIL import Image
    h = 860
    y = np.arange(h) + (1920 - h)
    # a soft shade, not a solid band: Meta treats solid bars at the top/bottom as a "bordered" video
    a = np.clip((y - 1120) / 420, 0, 1) ** 1.4 * 150
    g = np.zeros((h * SS, W * SS, 4), np.uint8)
    g[..., 3] = np.repeat(a, SS)[:, None].astype(np.uint8); g[..., :3] = (4, 10, 22)
    return Image.fromarray(g, "RGBA")
