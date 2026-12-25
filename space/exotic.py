"""Objects and effects that aren't lit balls: a black hole with a light-bending accretion disk, a
spiral galaxy, the cosmic web, a neutron star's beams, a magnetar's field and flare, glass rain.
Lengths are in units of the object's own radius.

The hole is traced with the real light-path equation for a non-spinning black hole,
u'' = 1.5 u^2 - u (u = 1/r). Every path stays in one plane, so a single table of u(impact parameter,
angle) per frame serves all pixels.
"""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

R_IN, R_OUT = 3.0, 9.5            # disk edges: 3 horizon radii is the last stable orbit
NPHI, NB = 760, 2400
DISK_R, DISK_A = 256, 1536        # noise texture size (radius, angle)


def _paths(D, bmax):
    """u along each light path leaving a camera at distance D, and the angle where it escapes."""
    b = np.linspace(1e-3, bmax, NB); h = 3 * np.pi / (NPHI - 1)
    u = np.full(NB, 1 / D); w = np.sqrt(np.maximum(1 / b ** 2 - u ** 2 * (1 - u), 0))
    tab = np.empty((NB, NPHI), np.float32); esc = np.full(NB, np.nan); done = np.zeros(NB, bool)
    acc = lambda x: 1.5 * x * x - x
    for i in range(NPHI):
        tab[:, i] = u
        k1u, k1w = w, acc(u)
        k2u, k2w = w + h / 2 * k1w, acc(u + h / 2 * k1u)
        k3u, k3w = w + h / 2 * k2w, acc(u + h / 2 * k2u)
        k4u, k4w = w + h * k3w, acc(u + h * k3u)
        un = u + h / 6 * (k1u + 2 * k2u + 2 * k3u + k4u); wn = w + h / 6 * (k1w + 2 * k2w + 2 * k3w + k4w)
        out = (un <= 0) & ~done
        esc[out] = (i + u[out] / (u[out] - un[out])) * h
        done |= (un <= 0) | (un >= 1)                     # escaped, or crossed the horizon
        u = np.where(done, np.where(un >= 1, 9.0, np.where(u > 1, u, -1.0)), un); w = np.where(done, 0, wn)
    return tab, esc


def _disk_noise(rng):
    out = np.zeros((DISK_R, DISK_A))
    for cr, ca, a in ((32, 192, 0.5), (12, 128, 0.8), (5, 96, 0.7), (3, 32, 0.35)):    # streaks stretched along the orbit
        n = rng.standard_normal((DISK_R // cr + 2, DISK_A // ca))
        n = ndimage.zoom(np.pad(n, ((0, 0), (3, 3)), mode="wrap"), (cr, ca), order=3, mode="grid-constant", grid_mode=True)
        out += a * n[:DISK_R, 3 * ca:3 * ca + DISK_A]
    return (out / out.std()).astype(np.float32)


_noise_tex = None


def _streaks(r, az, t):
    """Orbiting gas: inner rings turn faster. Two copies fade in and out so the shear never winds up."""
    global _noise_tex
    if _noise_tex is None: _noise_tex = _disk_noise(np.random.default_rng(87))
    ri = np.clip((r - R_IN) / (R_OUT - R_IN) * (DISK_R - 1), 0, DISK_R - 1)
    omega = 1.1 * (r / R_IN) ** -1.5; period = 9.0
    out = 0
    for k in (0.0, 0.5):
        ph = (t / period + k) % 1
        a = ((az - omega * (ph - 0.5) * period + k * 4) / (2 * np.pi) % 1) * DISK_A
        out = out + (1 - abs(2 * ph - 1)) * ndimage.map_coordinates(_noise_tex, (ri, a), order=1, mode="grid-wrap")
    return out


def black_hole(t, cam, gx, gy, bg):
    """Full frame (float RGB) of the hole, its disk, and the starfield bent around it."""
    pos, fwd, right, up, focal = cam
    H, W = gx.shape
    D = float(np.linalg.norm(pos)); p = pos / D
    rho = np.hypot(gx, gy) + 1e-6; th = np.arctan(rho / focal)
    b = D * np.sin(th) / np.sqrt(1 - 1 / D)
    bmax = float(b.max()) * 1.001
    tab, esc = _paths(D, bmax)
    bi = b / bmax * (NB - 1)
    cs, sn = gx / rho, gy / rho
    et = right * cs[..., None] + up * sn[..., None]       # sideways direction of each ray

    # stars: follow each path out to where the light really came from
    phi_out = np.interp(bi.ravel(), np.arange(NB), np.where(np.isnan(esc), 99, esc)).reshape(b.shape)
    seen = phi_out < 2 * np.pi
    ang = np.clip(np.pi - phi_out, -1.2, 1.2); rs = focal * np.tan(ang)
    sx, sy = cs * rs + W / 2 - 0.5, (gy[0, 0] + 0) - sn * rs
    img = np.stack([ndimage.map_coordinates(bg[..., c], (sy, sx), order=1, mode="mirror") for c in range(3)], -1)
    img *= (seen * np.clip((ang + 0.35) / 0.3, 0, 1))[..., None]     # stars squeezed against the edge would only flicker

    # disk: paths meet its plane at phi0, and phi0 + pi (the thin inner ring); later
    # crossings are thinner than a pixel and would shimmer
    phi0 = np.arctan2(-p[2], et[..., 2]) % np.pi
    lam = -b * (p[0] * et[..., 1] - p[1] * et[..., 0])       # the light's spin about the disk axis
    clear = np.ones_like(b, np.float32); glow = np.zeros(b.shape + (3,), np.float32)
    for k in range(2):
        ph = phi0 + k * np.pi
        u = ndimage.map_coordinates(tab, (bi, ph / (3 * np.pi) * (NPHI - 1)), order=1, mode="nearest")
        m = (u > 1 / R_OUT) & (u < 1 / R_IN) & (clear > 0.01)
        if not m.any(): continue
        r = 1 / u[m]; c, s = np.cos(ph[m]), np.sin(ph[m]); e = et[m]
        az = np.arctan2(p[1] * c + e[:, 1] * s, p[0] * c + e[:, 0] * s)
        n = _streaks(r, az, t)
        g = np.sqrt(1 - 1.5 / r) / (1 - np.sqrt(0.5 / r ** 3) * lam[m])     # Doppler + gravity: one side brighter
        edge = np.clip((r - R_IN) / 0.25, 0, 1) * np.clip((R_OUT - r) / 4.0, 0, 1) ** 1.2
        heat = (R_IN / r) ** 1.1 * np.clip(g, 0.3, 1.6) ** 2.2 * np.exp(0.42 * n)
        col = np.stack([255 * np.clip(heat * 2.6, 0, 1.25), 175 * np.clip(heat * 1.7, 0, 1.4), 110 * np.clip(heat * 1.25 - 0.12, 0, 1.9)], -1)
        op = np.clip(edge * (0.85 + 0.2 * n), 0, 1)
        glow[m] += col * (clear[m] * op)[:, None]
        clear[m] *= 1 - 0.9 * op
    img = img * clear[..., None] + glow
    small = glow[::4, ::4]
    bloom = sum(w * ndimage.gaussian_filter(small, (s, s, 0)) for s, w in ((5, 0.22), (28, 0.28)))
    bloom = np.stack([ndimage.zoom(bloom[..., c], 4, order=1)[:H, :W] for c in range(3)], -1)
    return img + bloom


def beams(img, hit, axis, cam, gx, gy, color):
    """Two glowing cones along `axis` (world space); the star hides the far one's root."""
    pos, fwd, right, up, focal = cam
    pix = focal / np.linalg.norm(pos)
    for sgn in (1, -1):
        a = axis * sgn
        ax, ay, toward = a @ right, a @ up, -(a @ fwd)
        ln = max(np.hypot(ax, ay), 1e-3); ux, uy = ax / ln, ay / ln
        s = (gx * ux + gy * uy) / pix; q = np.abs(gy * ux - gx * uy) / pix       # along and across, in star radii
        start = 0.75 * ln
        w = 0.05 + 0.13 * np.clip(s, 0, None)
        i = (np.exp(-(q / w) ** 2) * 0.75 + np.exp(-(q / (w * 0.3)) ** 2) * 0.5) * np.clip((s - start) / 0.25, 0, 1)
        i *= np.exp(-np.clip(s - 1, 0, None) * 0.28) * (0.55 + 0.45 * np.clip(toward + 0.5, 0, 1.4))
        if toward < 0: i = np.where(hit, 0, i)
        img = img + i[..., None] * color
    return img


# ---------------------------------------------------------------- magnetar field, glass rain
def _glow_lines(shape, segs, color, blur=5):
    """Additive layer of soft glowing lines. segs: (x0, y0, x1, y1, brightness 0-1, width)."""
    H, W = shape
    im = Image.new("L", (W, H)); d = ImageDraw.Draw(im)
    for x0, y0, x1, y1, v, wd in segs: d.line((x0, y0, x1, y1), fill=int(255 * min(v, 1)), width=wd)
    a = np.asarray(im, np.float32) / 255
    q = ndimage.zoom(ndimage.gaussian_filter(a[::4, ::4], blur), 4, order=1)[:H, :W]
    return (ndimage.gaussian_filter(a, 0.8) * 0.9 + q * 1.5)[..., None] * np.asarray(color, np.float32)


def field_lines(img, axis, t, cam, gx, gy, color):
    """Dipole field loops, r = L sin^2(angle from the magnetic axis), with pulses running along them."""
    pos, fwd, right, up, focal = cam
    H, W = gx.shape; cy = gy[0, 0] + 0.5; D = np.linalg.norm(pos); rad = focal / np.sqrt(D * D - 1)
    e1 = np.cross(axis, [0.0, 0.0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(axis, e1)
    segs = []
    for L in (1.45, 2.0, 2.9):
        th0 = np.arcsin(np.sqrt(1 / L)); th = np.linspace(th0, np.pi - th0, 64); r = L * np.sin(th) ** 2
        for k in range(8):
            a = 2 * np.pi * (k + 0.25 * L) / 8
            P = (r * np.cos(th))[:, None] * axis + (r * np.sin(th))[:, None] * (np.cos(a) * e1 + np.sin(a) * e2)
            v = P - pos; z = v @ fwd; x = v @ right / z * focal; y = v @ up / z * focal
            hidden = (np.hypot(x, y) < rad) & (z > D - 1 / D)
            pulse = 0.35 + 0.65 * (0.5 + 0.5 * np.cos(6 * th - 5 * t + k)) ** 3
            for i in range(63):
                if hidden[i] or hidden[i + 1]: continue
                segs.append((x[i] + W / 2, cy - y[i], x[i + 1] + W / 2, cy - y[i + 1], pulse[i] * (1.0 if z[i] < D else 0.6), 4 if z[i] < D else 3))
    return img + _glow_lines((H, W), segs, color)


def flare(img, k, gx, gy, color):
    """A giant flare: k is 0 (off) to 1 (peak)."""
    r = np.hypot(gx, gy)
    return img + (k * (260 * np.exp(-r / 260) + 90 * np.exp(-r / 900)))[..., None] * (np.asarray(color) / 255 * 0.5 + 0.5)


_shards = np.random.default_rng(189).random((420, 5))


def glass_rain(img, t, k):
    """Molten glass blown sideways across the view. k is the strength, 0 to 1."""
    H, W = img.shape[:2]; segs = []
    for x, y, s, l, b in _shards[:int(420 * (0.25 + 0.75 * k))]:
        depth = 0.35 + 0.65 * s ** 2; sp = 2600 * depth; ln = (60 + 240 * l) * depth
        px = (x * (W + 700) + sp * t) % (W + 700) - 350; py = y * H + 0.06 * (px - W / 2)
        segs.append((px - ln, py - 0.06 * ln, px, py, (0.25 + 0.75 * b) * (0.45 + 0.55 * k), 1 + int(3 * depth)))
    return img + _glow_lines((H, W), segs, (190, 225, 255), 3)


# ---------------------------------------------------------------- spiral galaxy (radius 1)
GAL = 2048
_galaxy = None


def _galaxy_map():
    """Top-down light map of a barred spiral: old yellow disk, blue arms, pink nebulae, dark dust lanes."""
    rng = np.random.default_rng(100)
    ax = (np.arange(GAL) + 0.5) / GAL * 2.3 - 1.15
    x, y = np.meshgrid(ax, ax); r = np.hypot(x, y) + 1e-6; az = np.arctan2(y, x)

    def noise(c, s=1.0):
        n = GAL // c + 3
        z = ndimage.zoom(ndimage.gaussian_filter(rng.standard_normal((n, n)), s), c, order=1)[:GAL, :GAL]
        return z / z.std()
    n1, n2, n3 = noise(96), noise(24), noise(8)
    cloud = n1 * 0.4 + n2 * 0.5 + n3 * 0.35
    wind = az - np.log(np.maximum(r, 0.05) / 0.2) / np.tan(np.radians(13.5)) + 0.18 * n1
    arm = lambda off, w: np.exp((np.cos(2 * (wind - off)) - 1) / w) + 0.65 * np.exp((np.cos(2 * (wind - off) - np.pi) - 1) / w)
    edge = np.clip((1.05 - r - 0.03 * n1) / 0.35, 0, 1) ** 1.5; inner = np.clip((r - 0.16) / 0.12, 0, 1)
    disk = np.exp(-r / 0.30) * edge
    arms = (arm(0.0, 0.26) * np.exp(0.6 * cloud) + 0.10 * np.exp(0.9 * cloud)) * np.exp(-r / 0.55) * edge * inner
    dust = np.clip(arm(0.22, 0.05) * inner * np.exp(0.5 * cloud - 0.2), 0, 1.6) * np.clip((1 - r) * 2, 0, 1)
    bar = np.exp(-((x * 0.9 + y * 0.43) / 0.20) ** 2 - ((-x * 0.43 + y * 0.9) / 0.07) ** 2)
    out = disk[..., None] * np.array([190, 160, 125]) + arms[..., None] * np.array([120, 155, 235]) + bar[..., None] * np.array([190, 150, 95])
    pink = arm(0.08, 0.05) * inner * edge * np.clip(n2 * 0.6 + n3 * 0.8 - 1.5, 0, 2)
    out += pink[..., None] * np.array([170, 60, 100])
    out *= np.exp(-dust[..., None] * np.array([0.75, 0.95, 1.15]))
    n = 150000                                       # individual stars, mostly in the arms
    rr = rng.exponential(0.42, n); a = rng.uniform(-np.pi, np.pi, n)
    px, py = ((np.stack([rr * np.cos(a), rr * np.sin(a)]) + 1.15) / 2.3 * GAL).astype(int)
    ok = (px >= 0) & (px < GAL) & (py >= 0) & (py < GAL); px, py = px[ok], py[ok]
    keep = rng.random(len(px)) < 0.12 + arms[py, px] * 1.6; px, py = px[keep], py[keep]
    b = rng.pareto(2.2, len(px)) * 34 * edge[py, px]
    tint = np.where((rng.random(len(px)) < 0.6)[:, None], [0.8, 0.9, 1.1], [1.1, 0.95, 0.75])
    np.add.at(out, (py, px), np.minimum(b, 260)[:, None] * tint)
    return ndimage.gaussian_filter(out, (0.6, 0.6, 0)).astype(np.float32)


def galaxy_spot(t, r, a0):
    a = a0 - 0.035 * t
    return np.array([r * np.cos(a), r * np.sin(a), 0.0])


def galaxy(t, cam, gx, gy, bg):
    global _galaxy
    if _galaxy is None: _galaxy = _galaxy_map()
    pos, fwd, right, up, focal = cam
    H, W = gx.shape; D = np.linalg.norm(pos)
    d = fwd * focal + right * gx[..., None] + up * gy[..., None]
    img = bg * 0.8; c, s = np.cos(0.035 * t), np.sin(0.035 * t)
    for z, w in ((-0.012, 0.3), (0.0, 0.45), (0.012, 0.3)):       # a few layers give the disk some thickness
        k = (z - pos[2]) / d[..., 2]
        x, y = pos[0] + k * d[..., 0], pos[1] + k * d[..., 1]
        m = (k > 0) & (x * x + y * y < 1.2)
        u, v = x[m] * c - y[m] * s, x[m] * s + y[m] * c
        co = ((v + 1.15) / 2.3 * GAL - 0.5, (u + 1.15) / 2.3 * GAL - 0.5)
        for ch in range(3): img[..., ch][m] += w * 1.5 * ndimage.map_coordinates(_galaxy[..., ch], co, order=1, mode="nearest")
    px = focal / D; tilt = abs(pos[2]) / D                        # round glowing bulge, slightly flattened
    q = np.hypot(gx, gy / (0.62 + 0.38 * tilt)) / px
    img += (130 * np.exp(-q / 0.05) + 50 * np.exp(-q / 0.14))[..., None] * np.array([1.0, 0.84, 0.6])
    small = np.clip(img[::4, ::4] - 60, 0, None)
    bloom = ndimage.gaussian_filter(small, (9, 9, 0)) * 0.3
    return img + np.stack([ndimage.zoom(bloom[..., k], 4, order=1)[:H, :W] for k in range(3)], -1)


# ---------------------------------------------------------------- the cosmic web (observable universe, radius 1)
_web = None


def _web_points():
    """Galaxies strung along filaments between clusters, inside a unit sphere."""
    rng = np.random.default_rng(92)
    nodes = rng.uniform(-1.05, 1.05, (900, 3)); nodes = nodes[np.linalg.norm(nodes, axis=1) < 1.05]
    dist = np.linalg.norm(nodes[:, None] - nodes[None], axis=-1); near = np.argsort(dist, axis=1)[:, 1:5]
    P, B = [], []
    for i in range(len(nodes)):
        for j in near[i]:
            n = int(260 * rng.uniform(0.3, 1.4)); u = rng.beta(0.6, 0.6, n)[:, None]
            bend = rng.normal(0, 0.03, 3) * 4 * u * (1 - u)
            P.append(nodes[i] * (1 - u) + nodes[j] * u + bend + rng.normal(0, 0.008, (n, 3))); B.append(rng.pareto(2.5, n) + 0.25)
        n = int(rng.pareto(1.6) * 60) + 20; n = min(n, 700)
        P.append(nodes[i] + rng.standard_t(3, (n, 3)) * 0.010); B.append(rng.pareto(2.2, n) + 0.4)
    P = np.concatenate(P); B = np.concatenate(B); ok = np.linalg.norm(P, axis=1) < 1
    P, B = P[ok], np.minimum(B[ok], 9)
    warm = rng.random(len(P)); near_c = np.linalg.norm(P, axis=1)[:, None]
    col = np.where(warm[:, None] < 0.3, [255, 165, 90], [105, 120, 255]) * (1 - 0.35 * near_c) + np.array([190, 40, 170]) * 0.35 * near_c
    return P, (col * B[:, None]).astype(np.float32)


def universe(t, cam, gx, gy, bg):
    global _web
    if _web is None: _web = _web_points()
    P, C = _web; pos, fwd, right, up, focal = cam
    H, W = gx.shape; cy = gy[0, 0]; D = np.linalg.norm(pos)
    a = 0.07 * t; R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    v = P @ R.T - pos; z = v @ fwd; ok = z > 0.15; v, z, C = v[ok], z[ok], C[ok]
    x = v @ right / z * focal + W / 2 - 0.5; y = cy - v @ up / z * focal
    dim = np.clip((D + 1 - z) / 2, 0.12, 1.2) ** 1.3 * 0.48 + 0.04
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - x0, y - y0
    img = np.zeros((H * W, 3), np.float32)
    for dx, wx in ((0, 1 - fx), (1, fx)):
        for dy, wy in ((0, 1 - fy), (1, fy)):
            xi, yi = x0 + dx, y0 + dy; m = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
            idx = yi[m] * W + xi[m]; w = (wx * wy * dim)[m]
            for c in range(3): img[:, c] += np.bincount(idx, w * C[m, c], minlength=H * W).astype(np.float32)
    img = img.reshape(H, W, 3)
    small = img.reshape(H // 4, 4, W // 4, 4, 3).mean((1, 3))
    bloom = sum(w * ndimage.gaussian_filter(small, (s, s, 0)) for s, w in ((1.2, 1.1), (7, 1.0)))
    img = np.stack([ndimage.zoom(bloom[..., c], 4, order=1)[:H, :W] for c in range(3)], -1) + img * 0.55
    img = 255 * (1 - np.exp(-img / 150))
    q = np.hypot(gx, gy) / (focal / np.sqrt(max(D * D - 1, 0.05)))            # the edge of what we can see
    rim = np.where(q < 1, np.exp(-(1 - q) / 0.05), np.exp(-(q - 1) / 0.02)) * np.clip((D - 1.5) / 2, 0, 1)
    return img + rim[..., None] * np.array([90, 70, 170]) + bg * (0.25 * (q > 1))[..., None]


KINDS = dict(hole=black_hole, galaxy=galaxy, web=universe)
