"""Procedural textures and look settings for each body.

Every texture is an equirectangular map (rows = latitude 90..-90, cols = longitude -180..180).
Rocky bodies also get a height map that the renderer uses for bump shading.
Textures are cached in .cache/space/ so they're only built once per runner cache.
"""
import numpy as np
from scipy import ndimage

from .common import CACHE

TW, TH = 2048, 1024
TEX_VERSION = 4


def _grid():
    lat = np.linspace(90, -90, TH)[:, None] * np.ones((1, TW))
    lon = np.linspace(-180, 180, TW)[None, :] * np.ones((TH, 1))
    return lat, lon


def _noise(rng, cell, sigma=1.2):
    """Smooth value noise, wraps in longitude. cell = feature size in px."""
    h, w = TH // cell + 3, TW // cell + 3
    n = ndimage.gaussian_filter(rng.standard_normal((h, w)), sigma, mode="wrap")
    n = ndimage.zoom(n, cell, order=3)[:TH, :TW]
    return n / (n.std() + 1e-9)


def _fbm(rng, cells=(128, 64, 32, 16, 8, 4), gain=0.55):
    out = np.zeros((TH, TW)); a = 1.0; tot = 0
    for c in cells:
        out += a * _noise(rng, c); tot += a; a *= gain
    return out / tot


def _mix(a, b, f):
    f = np.clip(f, 0, 1)[..., None]
    return np.asarray(a, np.float32) * (1 - f) + np.asarray(b, np.float32) * f


def _spot(lat, lon, lat0, lon0, a_deg, b_deg):
    """Soft elliptical mask on the map (a = half-width in lon degrees, b = half-height in lat)."""
    dl = (lon - lon0 + 180) % 360 - 180
    r = np.sqrt((dl / a_deg) ** 2 + ((lat - lat0) / b_deg) ** 2)
    return r


def _craters(rng, lat, lon, count, rmin, rmax, depth=1.0):
    """Height map of bowl craters with raised rims, built on the sphere (no pole stretching)."""
    hgt = np.zeros((TH, TW), np.float32)
    phi = np.radians(lat); lam = np.radians(lon)
    cp, sp = np.cos(phi), np.sin(phi)
    for _ in range(count):
        r = rmin * (rmax / rmin) ** (rng.random() ** 2.2)          # many small, few big
        la0 = np.degrees(np.arcsin(rng.uniform(-1, 1))); lo0 = rng.uniform(-180, 180)
        rd = np.radians(r)
        # bounding box in pixel space
        y0 = int((90 - min(90, la0 + r * 2.2)) / 180 * (TH - 1)); y1 = int((90 - max(-90, la0 - r * 2.2)) / 180 * (TH - 1)) + 1
        wlon = min(180, r * 2.2 / max(np.cos(np.radians(la0)), 0.05))
        xs = np.arange(TW) if wlon >= 180 else (np.arange(int((lo0 - wlon + 180) / 360 * TW), int((lo0 + wlon + 180) / 360 * TW) + 1) % TW)
        ys = np.arange(max(0, y0), min(TH, y1))
        P, L = np.ix_(ys, xs)
        c = sp[P, 0] * np.sin(np.radians(la0)) + cp[P, 0] * np.cos(np.radians(la0)) * np.cos(lam[0, L] - np.radians(lo0))
        d = np.arccos(np.clip(c, -1, 1)) / rd                          # distance in crater radii
        bowl = np.where(d < 1, (d ** 2 - 1) * 0.9, 0)
        rim = 0.35 * np.exp(-((d - 1.0) / 0.18) ** 2)
        ej = np.where(d > 1, 0.12 * np.exp(-(d - 1) * 2.5), 0)
        hgt[P, L] += (bowl + rim + ej) * depth * (r / rmax) ** 0.6
    return hgt


# ---------------------------------------------------------------- gas giants
def tex_saturn(rng):
    lat, lon = _grid()
    n = _noise(rng, 16, 1.5); n2 = _noise(rng, 4, 1.0)
    lw = lat + n * 0.9 + n2 * 0.25
    prof = (0.55 * np.sin(np.radians(lw) * 18) + 0.3 * np.sin(np.radians(lw) * 41 + 1.3) + 0.15 * np.sin(np.radians(lw) * 77 + 0.4))
    col = _mix((196, 160, 112), (238, 222, 182), 0.5 + 0.5 * prof)
    col = _mix(col, (246, 234, 200), 0.35 * np.exp(-(lat / 12) ** 2))
    col = _mix(col, (150, 160, 168), 0.55 * np.clip((np.abs(lat) - 55) / 25, 0, 1))
    col += n2[..., None] * 4
    return col, None


def tex_jupiter(rng):
    lat, lon = _grid()
    n = _noise(rng, 32, 1.5); n2 = _noise(rng, 8, 1.0); n3 = _noise(rng, 4, 0.8)
    # swirly band edges: warp latitude by longitude-stretched noise
    lw = lat + n * 1.6 + n2 * 0.6 + n3 * 0.25
    # belts (dark) and zones (light), roughly at the real latitudes
    belts = [(-7, 6, 1.0), (14, 7, 1.0), (-28, 4, 0.6), (26, 4, 0.55), (-38, 3, 0.4), (36, 3, 0.4), (48, 4, 0.3), (-48, 4, 0.3)]
    dark = np.zeros_like(lat)
    for c, w, s in belts: dark += s * np.exp(-((lw - c) / w) ** 2)
    dark = np.clip(dark, 0, 1)
    col = _mix((236, 226, 208), (176, 112, 72), dark * 0.95)
    col = _mix(col, (214, 170, 120), 0.35 * np.exp(-(lw / 4) ** 2))           # equatorial zone tint
    col = _mix(col, (160, 150, 150), 0.5 * np.clip((np.abs(lat) - 55) / 25, 0, 1))
    col += (n2 * 7 + n3 * 4)[..., None]
    # Great Red Spot (centred on lon 0) with a pale collar
    r = _spot(lat + n3 * 0.4, lon + n2 * 0.6, -22, 0, 14, 7)
    col = _mix(col, (240, 228, 210), 0.8 * np.exp(-((r - 1.25) / 0.25) ** 2))
    col = _mix(col, (205, 82, 48), np.clip((1.05 - r) * 3, 0, 1) * (0.9 + 0.1 * np.cos(r * 9)))
    # a few white ovals
    for la, lo in ((-34, 60), (-34, 120), (-34, -80)):
        col = _mix(col, (245, 240, 230), np.clip((1 - _spot(lat, lon, la, lo, 3.2, 2.0)) * 2.5, 0, 1))
    return col, None


def tex_neptune(rng):
    lat, lon = _grid()
    n = _noise(rng, 32, 1.5); n2 = _noise(rng, 8, 1.0)
    lw = lat + n * 2.0
    prof = 0.5 * np.sin(np.radians(lw) * 9) + 0.3 * np.sin(np.radians(lw) * 23 + 0.7)
    col = _mix((40, 72, 180), (78, 122, 222), 0.5 + 0.45 * prof)
    col = _mix(col, (30, 52, 140), 0.35 * np.clip((np.abs(lat) - 50) / 30, 0, 1))
    col += n2[..., None] * np.array([3, 4, 6])
    # Great Dark Spot (Voyager era) + bright companion clouds and streaks
    r = _spot(lat, lon + n2, -20, 0, 12, 6)
    col = _mix(col, (22, 36, 100), np.clip((1.05 - r) * 3, 0, 1))
    col = _mix(col, (235, 240, 255), np.clip((1 - _spot(lat, lon, -26, 10, 6, 1.2)) * 2, 0, 1) * 0.9)
    for la, lo, a in ((-42, 80, 20), (25, -60, 26), (-55, -120, 18), (38, 140, 16)):
        m = np.clip((1 - _spot(lat + n2 * 0.6, lon, la, lo, a, 1.0)) * 1.6, 0, 1)
        col = _mix(col, (220, 232, 255), m * 0.75)
    return col, None


def tex_uranus(rng):
    lat, lon = _grid()
    n = _noise(rng, 64, 2.0); n2 = _noise(rng, 16, 1.0)
    prof = 0.5 * np.sin(np.radians(lat + n * 1.5) * 12)
    col = _mix((150, 206, 214), (182, 226, 230), 0.5 + 0.35 * prof)
    col = _mix(col, (205, 236, 236), 0.4 * np.clip((lat - 50) / 35, 0, 1))      # bright polar cap
    col += n2[..., None] * 1.5
    return col, None


def tex_venus(rng):
    lat, lon = _grid()
    n = _noise(rng, 64, 2.0); n2 = _noise(rng, 16, 1.2); n3 = _noise(rng, 6, 1.0)
    # sideways "Y/V" cloud pattern: bands warped by a chevron in longitude
    chev = np.abs(lat) * 0.5 + 18 * np.cos(np.radians(lon) * 1.0)
    prof = np.sin(np.radians(chev + n * 6 + n2 * 2) * 6)
    col = _mix((190, 148, 86), (246, 226, 176), 0.55 + 0.45 * prof)
    col += (n3 * 4 + n2 * 5)[..., None]
    return col, None


# ---------------------------------------------------------------- rocky bodies
def tex_mars(rng):
    lat, lon = _grid()
    f = _fbm(rng); f2 = _fbm(rng, (64, 32, 16, 8))
    col = _mix((196, 108, 62), (226, 152, 98), 0.5 + 0.35 * f2)
    big = _noise(rng, 96, 1.5)
    south = np.clip((-lat - 5) / 30, 0, 1) * 0.5
    col = _mix(col, (112, 64, 46), np.clip((big * 0.7 + f * 0.5 + south - 0.25) * 1.4, 0, 1) * 0.8)      # dark albedo regions
    # Valles Marineris-ish scar
    r = _spot(lat, lon + f * 3, -8, -70, 35, 2.2)
    col = _mix(col, (120, 60, 40), np.clip((1 - r) * 2, 0, 1) * 0.7)
    cap = np.clip((np.abs(lat) - 76 - f * 3) / 4, 0, 1)
    col = _mix(col, (244, 240, 236), cap)
    hgt = _craters(rng, lat, lon, 140, 0.5, 6.0, 0.5) + f * 0.8
    # Olympus Mons + Tharsis bulge
    rr = _spot(lat, lon, 18, -45, 9, 9)
    hgt += 2.2 * np.exp(-rr ** 2 * 2.5) - 0.8 * np.exp(-((rr - 0.32) / 0.08) ** 2)
    hgt[(rr < 0.12)] -= 0.4
    return col, hgt


def tex_mercury(rng):
    lat, lon = _grid()
    f = _fbm(rng)
    col = _mix((128, 120, 112), (176, 168, 158), 0.5 + 0.3 * f)
    hgt = _craters(rng, lat, lon, 1400, 0.25, 9.0, 0.8)
    rays = np.clip(_craters(rng, lat, lon, 25, 1.0, 3.0, 1.0), 0, None)
    col = _mix(col, (215, 210, 200), np.clip(rays * 1.5, 0, 0.6))
    return col, hgt + f * 0.3


def tex_moon(rng):
    lat, lon = _grid()
    f = _fbm(rng); big = _noise(rng, 128, 1.5)
    col = _mix((150, 148, 144), (198, 196, 190), 0.5 + 0.3 * f)
    # dark maria at roughly their real near-side positions (lat, lon, half-width, half-height)
    maria = np.zeros_like(lat)
    for la, lo, a, b in ((33, -16, 16, 11), (28, 17, 9, 8), (8, 31, 11, 9), (17, 59, 6, 5), (-8, 51, 7, 8), (-21, -17, 10, 7),
                         (15, -55, 18, 22), (-24, -39, 6, 5), (-13, 35, 6, 5), (0, -20, 8, 6), (-35, 62, 4, 3)):
        r = _spot(lat + big * 3, lon + big * 3, la, lo, a, b)
        maria = np.maximum(maria, np.clip((1.15 - r) * 2.5, 0, 1))
    maria *= 0.8 + 0.2 * np.clip(f + 0.5, 0, 1)
    col = _mix(col, (82, 82, 86), maria * 0.85)
    hgt = _craters(rng, lat, lon, 1100, 0.25, 8.0, 0.8) * (1 - 0.7 * maria)
    # Tycho-like bright ray crater
    r = _spot(lat, lon, -43, -11, 2.0, 1.5)
    col = _mix(col, (230, 228, 222), np.clip(1.4 - r, 0, 1) * 0.8)
    return col, hgt + f * 0.25


def tex_sun(rng):
    lat, lon = _grid()
    g = _noise(rng, 3, 0.7) * 0.6 + _noise(rng, 6, 0.8) * 0.4                   # granulation
    act = _noise(rng, 48, 1.5)
    col = _mix((255, 150, 40), (255, 224, 140), 0.55 + 0.18 * g + 0.1 * act)
    for la, lo, s in ((14, 20, 2.2), (17, 30, 1.4), (-12, -40, 1.8), (-15, -32, 1.1), (22, 110, 1.6)):
        r = _spot(lat, lon, la, lo, s * 1.3, s)
        col = _mix(col, (205, 100, 30), np.clip((1.9 - r) * 1.2, 0, 1) * 0.7)   # penumbra
        col = _mix(col, (70, 25, 5), np.clip((1.0 - r) * 3, 0, 1))              # umbra
    return col * 1.25, None


# ---------------------------------------------------------------- moons and dwarf planets
def _cracks(rng, n, width, cell=96):
    """Thin winding lines (0..1), from the zero crossings of smooth noise fields."""
    out = np.zeros((TH, TW))
    for _ in range(n):
        out = np.maximum(out, np.exp(-(_noise(rng, cell, 1.4) / width) ** 2))
    return out


def tex_titan(rng):
    lat, lon = _grid()
    f = _fbm(rng, cells=(256, 128, 64, 32)); big = _noise(rng, 192, 1.5)
    col = _mix((196, 128, 52), (226, 168, 88), 0.55 + 0.25 * f)
    dunes = np.clip(1.2 - np.abs(lat) / 25, 0, 1) * np.clip(0.4 + 0.5 * big, 0, 1)   # dark equatorial dune seas
    col = _mix(col, (150, 92, 40), dunes * 0.55)
    lakes = np.clip((lat - 62) / 8, 0, 1) * np.clip(big + 0.2, 0, 1)                 # methane lakes near the north pole
    col = _mix(col, (70, 52, 40), lakes * 0.8)
    return col, None


def tex_europa(rng):
    lat, lon = _grid()
    f = _fbm(rng); big = _noise(rng, 128, 1.5)
    col = _mix((214, 204, 186), (236, 230, 218), 0.5 + 0.3 * f)
    col = _mix(col, (176, 140, 110), np.clip(0.3 * big + 0.1, 0, 0.35))              # mottled chaos terrain
    lines = _cracks(rng, 5, 0.03, 384) * 0.9 + _cracks(rng, 8, 0.022, 256) * 0.75 + _cracks(rng, 6, 0.02, 192) * 0.6
    col = _mix(col, (138, 78, 48), np.clip(lines, 0, 1) * 0.85)
    return col, lines * 0.3 + f * 0.05


def tex_io(rng):
    lat, lon = _grid()
    f = _fbm(rng); big = _noise(rng, 96, 1.5)
    col = _mix((214, 190, 80), (236, 222, 140), 0.5 + 0.3 * f)
    col = _mix(col, (196, 128, 56), np.clip(0.4 * big, 0, 0.6))                        # orange sulfur plains
    col = _mix(col, (238, 236, 220), np.clip(-0.5 * big - 0.2, 0, 0.5))               # pale frost patches
    for _ in range(60):                                                                 # volcanoes: black vents, red rings
        la = np.degrees(np.arcsin(rng.uniform(-0.9, 0.9))); lo = rng.uniform(-180, 180); s = rng.uniform(1.5, 5)
        r = _spot(lat, lon, la, lo, s / max(np.cos(np.radians(la)), 0.2), s)
        col = _mix(col, (178, 64, 30), np.clip((2.4 - r) * 0.8, 0, 1) * 0.5)
        col = _mix(col, (34, 24, 18), np.clip((1.0 - r) * 3, 0, 1))
    return col, f * 0.15


def tex_enceladus(rng):
    lat, lon = _grid()
    f = _fbm(rng)
    col = _mix((226, 232, 238), (252, 252, 255), 0.5 + 0.3 * f)
    north = np.clip((lat + 10) / 40, 0, 1)                                              # old cratered north, smooth south
    hgt = _craters(rng, lat, lon, 700, 0.3, 6.0, 0.7) * north
    # the four parallel "tiger stripes" across the south pole, drawn in a polar view (degrees from the pole)
    rho = 90 + lat; px = rho * np.cos(np.radians(lon)); py = rho * np.sin(np.radians(lon))
    wob = 0.8 * np.sin(px * 0.35)
    stripes = np.zeros_like(lat)
    for k in range(4):
        stripes = np.maximum(stripes, np.exp(-((py - (k - 1.5) * 5.0 - wob) / 0.6) ** 2) * np.clip((13 - np.abs(px)) / 2, 0, 1))
    col = _mix(col, (120, 170, 210), stripes * 0.8)
    return col * 1.05, hgt + f * 0.15


def tex_pluto(rng):
    lat, lon = _grid()
    f = _fbm(rng); big = _noise(rng, 128, 1.5)
    col = _mix((176, 150, 124), (214, 194, 170), 0.5 + 0.3 * f)
    dark = np.clip((1.2 - _spot(lat + big * 4, lon + big * 6, -10, -90, 85, 15)) * 2, 0, 1)   # dark reddish belt
    col = _mix(col, (98, 52, 34), dark * 0.85)
    # bright heart (Tombaugh Regio), from the heart curve (x²+y²-1)³ - x²y³ <= 0 in map degrees
    x = ((lon + big * 1.5 + 180) % 360 - 180 - 2) / 30; y = (lat + big * 1.5 - 12) / 30 * 1.15
    h = (x ** 2 + y ** 2 - 1) ** 3 - x ** 2 * y ** 3
    heart = 1.0 + np.clip(h * 6, -0.6, 1.0)         # < 1 inside, so the masks below keep their old form
    col = _mix(col, (246, 238, 226), np.clip((1.1 - heart) * 3, 0, 1) * 0.95)
    hgt = _craters(rng, lat, lon, 300, 0.4, 5.0, 0.5) * (1 - np.clip((1.1 - heart) * 3, 0, 1))
    return col, hgt + f * 0.2


def tex_neutron(rng):
    lat, lon = _grid()
    f = _fbm(rng, cells=(64, 32, 16, 8, 4)); big = _noise(rng, 128, 1.5)
    col = _mix((110, 175, 285), (225, 250, 300), 0.5 + 0.35 * f + 0.15 * big)
    col = _mix(col, (250, 262, 290), _cracks(rng, 6, 0.03, 128) * 0.35)
    w = np.clip((np.abs(lon) - 140) / 35, 0, 1)[..., None]                        # hide the seam where the map's ends meet
    col = col * (1 - w) + np.roll(col, TW // 2, axis=1) * w
    phi, lam = np.radians(lat), np.radians(lon); m = np.radians(MAG_LAT)
    c = np.abs(np.sin(phi) * np.sin(m) + np.cos(phi) * np.cos(m) * np.cos(lam))   # 1 at both magnetic poles
    return col + np.exp(-(1 - c) / 0.03)[..., None] * np.array([160, 150, 120]), None


def _hide_seam(col, lon):
    w = np.clip((np.abs(lon) - 140) / 35, 0, 1)[..., None]
    return col * (1 - w) + np.roll(col, TW // 2, axis=1) * w


def tex_magnetar(rng):
    col, _ = tex_neutron(rng)
    return col @ np.array([[0.55, 0.05, 0.40], [0.35, 0.30, 0.45], [0.20, 0.15, 0.55]]), None      # violet-pink version


def tex_giant(rng):
    lat, lon = _grid()
    big, mid, fine = _noise(rng, 128, 1.0), _noise(rng, 48, 0.9), _fbm(rng, (32, 16, 8, 4))
    cell = 0.55 + 0.20 * big + 0.20 * mid + 0.24 * fine                                 # huge boiling cells
    col = _mix((190, 34, 8), (330, 130, 36), cell)
    col = _mix(col, (400, 285, 140), np.clip((cell - 0.70) * 1.8, 0, 1))
    return _hide_seam(col, lon), None


def tex_glass(rng):
    lat, lon = _grid()
    n, n2, n3 = _noise(rng, 64, 1.5), _noise(rng, 16, 1.0), _noise(rng, 6, 0.8)
    lw = lat + n * 2.2 + n2 * 0.7
    prof = 0.5 * np.sin(np.radians(lw) * 14) + 0.3 * np.sin(np.radians(lw) * 33 + 0.7) + 0.2 * np.sin(np.radians(lw) * 71)
    col = _mix((8, 34, 120), (40, 110, 225), 0.5 + 0.5 * prof)
    col = _mix(col, (190, 225, 255), np.clip(prof + 0.25 * n2 - 0.62, 0, 1) * 1.5)      # bright glassy cloud streaks
    return _hide_seam(col + n3[..., None] * 4, lon), None


def tex_none(rng):   # drawn entirely by space/exotic.py
    return np.zeros((2, 2, 3)), None


# ---------------------------------------------------------------- body settings
MAG_LAT = 50   # neutron star: latitude of the magnetic pole its beam leaves from
# flat: polar/equatorial radius. tilt: axis tilt toward the camera's side (deg).
# yaw: turns the tilted axis around the vertical (deg). emissive: glows instead of being lit.
# glow: halo colour of an emissive body. beams: colour of a neutron star's two beams.
# field: colour of a magnetar's field lines. kind: drawn whole by space/exotic.py (hole, galaxy, web); dist is in its radii.
# rings: None | "saturn" | "uranus". spin: texture deg/s. dist: camera distance (start, end) in radii.
BODIES = {
    "saturn":  dict(tex=tex_saturn,  flat=0.902, rings="saturn", tilt=0,   spin=4.0, dist=(8.6, 10.2), roll=-12, el=(24, 15)),
    "jupiter": dict(tex=tex_jupiter, flat=0.935, rings=None,     tilt=3,   spin=5.0, dist=(6.0, 6.8),  roll=-6,  el=(8, 3), atmo=(120, 140, 170)),
    "neptune": dict(tex=tex_neptune, flat=0.983, rings=None,     tilt=28,  spin=4.0, dist=(6.0, 6.8),  roll=-8,  el=(8, 3), atmo=(110, 150, 255)),
    "uranus":  dict(tex=tex_uranus,  flat=0.977, rings="uranus", tilt=98,  yaw=50, spin=3.0, dist=(8.5, 9.8),  roll=0,   el=(10, 6), atmo=(160, 220, 230)),
    "venus":   dict(tex=tex_venus,   flat=1.0,   rings=None,     tilt=0,   spin=-2.5, dist=(6.0, 6.8),  roll=-5,  el=(10, 6), atmo=(255, 230, 170)),
    "mars":    dict(tex=tex_mars,    flat=0.994, rings=None,     tilt=25,  spin=4.0, dist=(6.0, 6.8),  roll=-6,  el=(10, 5), atmo=(230, 150, 110), bump=1.2),
    "mercury": dict(tex=tex_mercury, flat=1.0,   rings=None,     tilt=0,   spin=2.5, dist=(6.0, 6.8),  roll=-5,  el=(8, 4),  bump=1.6),
    "moon":    dict(tex=tex_moon,    flat=1.0,   rings=None,     tilt=7,   spin=0.0, dist=(6.0, 6.8),  roll=-5,  el=(8, 4),  bump=1.4),
    "sun":     dict(tex=tex_sun,     flat=1.0,   rings=None,     tilt=7,   spin=2.0, dist=(6.8, 7.6),  roll=0,   el=(8, 4),  emissive=True),
    "titan":     dict(tex=tex_titan,     flat=1.0, rings=None, tilt=0,  spin=3.0, dist=(6.0, 6.8), roll=-5, el=(8, 4), atmo=(240, 170, 80)),
    "europa":    dict(tex=tex_europa,    flat=1.0, rings=None, tilt=0,  spin=3.0, dist=(6.0, 6.8), roll=-5, el=(8, 4), bump=0.8),
    "io":        dict(tex=tex_io,        flat=1.0, rings=None, tilt=0,  spin=3.0, dist=(6.0, 6.8), roll=-5, el=(8, 4), bump=0.6),
    "enceladus": dict(tex=tex_enceladus, flat=1.0, rings=None, tilt=-80, spin=2.5, dist=(6.0, 6.8), roll=-5, el=(8, 4), bump=1.2),
    "pluto":     dict(tex=tex_pluto,     flat=1.0, rings=None, tilt=0,  spin=2.0, dist=(6.0, 6.8), roll=-5, el=(8, 4), bump=1.0),
    "neutron_star": dict(tex=tex_neutron, flat=1.0, rings=None, tilt=8, spin=-100.0, dist=(8.6, 9.6), roll=-8, el=(12, 6), emissive=True,
                         glow=(90, 150, 255), beams=(150, 200, 255)),
    "black_hole":   dict(tex=tex_none, flat=1.0, rings=None, spin=0.0, dist=(25, 29), roll=-10, el=(13, 7), kind="hole"),
    "giant_star": dict(tex=tex_giant, flat=1.0, rings=None, tilt=5, spin=1.5, dist=(5.6, 6.9), roll=0, el=(8, 4), emissive=True, glow=(255, 85, 30)),
    "glass_planet": dict(tex=tex_glass, flat=0.99, rings=None, tilt=4, spin=9.0, dist=(6.0, 6.8), roll=-6, el=(8, 4), atmo=(90, 150, 255)),
    "magnetar":   dict(tex=tex_magnetar, flat=1.0, rings=None, tilt=8, spin=-45.0, dist=(11.5, 13), roll=-8, el=(14, 7), emissive=True,
                       glow=(205, 80, 255), field=(200, 110, 255)),
    "milky_way":  dict(tex=tex_none, flat=1.0, rings=None, spin=0.0, dist=(4.7, 5.3), roll=-14, el=(64, 36), kind="galaxy"),
    "universe":   dict(tex=tex_none, flat=1.0, rings=None, spin=0.0, dist=(5.3, 6.0), roll=0, el=(12, 4), kind="web"),
}


def texture(name):
    """(albedo float32 HxWx3, height-gradient (gu, gv) or None), cached on disk."""
    p = CACHE / f"tex_{name}_v{TEX_VERSION}.npz"
    if p.exists():
        z = np.load(p)
        return z["col"].astype(np.float32), ((z["gu"], z["gv"]) if "gu" in z else None)
    rng = np.random.default_rng(sum(map(ord, name)) * 7919)
    col, hgt = BODIES[name]["tex"](rng)
    col = np.clip(col, 0, 400).astype(np.float16)
    out = dict(col=col)
    if hgt is not None:
        hgt = ndimage.gaussian_filter(hgt, 0.8)
        gv, gu = np.gradient(hgt)            # per-pixel gradients (rows = -lat, cols = lon)
        out.update(gu=gu.astype(np.float16), gv=(-gv).astype(np.float16))
    np.savez_compressed(p, **out)
    return texture(name)
