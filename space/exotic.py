"""Objects that aren't lit balls: a black hole with a light-bending accretion disk, and the
lighthouse beams of a neutron star. Lengths are in horizon radii (hole) or star radii (beams).

The hole is traced with the real light-path equation for a non-spinning black hole,
u'' = 1.5 u^2 - u (u = 1/r). Every path stays in one plane, so a single table of u(impact parameter,
angle) per frame serves all pixels.
"""
import numpy as np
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
