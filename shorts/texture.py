"""Equirectangular Earth texture for the 3D globe view, built once and cached."""
import numpy as np

from .common import CACHE

TW, TH = 6000, 3000  # 0.06 degrees per pixel
TEX_PATH = CACHE / "earth.npy"


def build(force=False):
    if TEX_PATH.exists() and not force:
        return TEX_PATH
    from global_land_mask import globe
    from scipy import ndimage

    rng = np.random.default_rng(12)

    def lowres_noise(h, w, sy, sx, sigma):
        n = rng.standard_normal((h // sy + 2, w // sx + 2)).astype(np.float32)
        n = ndimage.gaussian_filter(n, sigma, mode="wrap")
        n = ndimage.zoom(n, (sy, sx), order=1)[:h, :w]
        return n / (np.abs(n).max() + 1e-6)

    lats = (90 - (np.arange(TH) + 0.5) * 180 / TH).astype(np.float32)
    lons = (-180 + (np.arange(TW) + 0.5) * 360 / TW).astype(np.float32)
    land = np.zeros((TH, TW), bool)
    for r0 in range(0, TH, 250):
        LA, LO = np.meshgrid(lats[r0:r0 + 250], lons, indexing="ij")
        land[r0:r0 + 250] = globe.is_land(LA, LO)

    LAT = np.broadcast_to(lats[:, None], (TH, TW))
    LON = np.broadcast_to(lons[None, :], (TH, TW))
    alat = np.abs(LAT)

    near = ndimage.gaussian_filter(land.astype(np.float32), 6, mode="wrap")
    deep = np.array([10, 30, 62], np.float32); mid = np.array([16, 56, 100], np.float32); shallow = np.array([34, 104, 140], np.float32)
    s = np.clip(near * 3, 0, 1)[..., None]
    ocean = deep * (1 - s) + mid * s
    sh = np.clip(near * 6 - 1.2, 0, 1)[..., None] * (1 - land[..., None])
    ocean = ocean * (1 - 0.6 * sh) + shallow * 0.6 * sh
    ocean = ocean * (0.92 + 0.08 * (1 - alat[..., None] / 90))
    ocean += lowres_noise(TH, TW, 30, 30, 2)[..., None] * 3
    del s, sh, near

    n1 = lowres_noise(TH, TW, 25, 25, 3)
    n2 = lowres_noise(TH, TW, 8, 8, 2)
    forest = np.array([46, 86, 44], np.float32); jungle = np.array([34, 92, 40], np.float32)
    grass = np.array([108, 122, 66], np.float32); desert = np.array([196, 168, 118], np.float32)
    steppe = np.array([150, 138, 92], np.float32); tundra = np.array([128, 124, 102], np.float32)
    taiga = np.array([52, 76, 52], np.float32); ice = np.array([236, 242, 246], np.float32)
    la = alat + n1 * 6
    w_jungle = np.clip(1 - np.abs(la - 0) / 19, 0, 1)
    w_desert = np.clip(1 - np.abs(la - 25) / 12, 0, 1) * np.clip(0.6 + n1 * 0.8, 0, 1)
    w_grass = np.clip(1 - np.abs(la - 38) / 10, 0, 1)
    w_forest = np.clip(1 - np.abs(la - 50) / 9, 0, 1)
    w_taiga = np.clip(1 - np.abs(la - 60) / 7, 0, 1)
    w_tundra = np.clip(1 - np.abs(la - 70) / 6, 0, 1)
    asia_steppe = ndimage.gaussian_filter(((LON > 55) & (LON < 120) & (LAT > 35) & (LAT < 52)).astype(np.float32), 40)
    green_reg = (((LON > 98) & (LON < 125) & (LAT > 15) & (LAT < 36)) |
                 ((LON > -97) & (LON < -64) & (LAT > 25) & (LAT < 48)) |
                 ((LON > 72) & (LON < 98) & (LAT > 6) & (LAT < 26)) |
                 ((LON > 140) & (LON < 154) & (LAT < -24) & (LAT > -39)) |
                 ((LON > 166) & (LAT < -34)) |
                 ((LON > -10) & (LON < 30) & (LAT > 43) & (LAT < 60))).astype(np.float32)
    green_reg = ndimage.gaussian_filter(green_reg, 30)
    w_desert = w_desert * (1 - green_reg); w_forest = w_forest + green_reg * 1.5
    use = np.stack([w_jungle, w_desert * (1 - asia_steppe), w_grass, w_forest, w_taiga, w_tundra, asia_steppe * 1.2], -1) + 1e-4
    use /= use.sum(-1, keepdims=True)
    cols = np.stack([jungle, desert, grass, forest, taiga, tundra, steppe])
    landc = np.einsum("hwk,kc->hwc", use, cols).astype(np.float32)
    del use
    landc *= (0.9 + 0.12 * n2)[..., None]
    icew = np.clip((la - 74) / 5, 0, 1)
    greenland = ((LON > -60) & (LON < -15) & (LAT > 59)).astype(np.float32)
    icew = np.maximum(icew, ndimage.gaussian_filter(greenland, 6) * np.clip((LAT - 60) / 4, 0, 1))
    icew = np.maximum(icew, np.clip((-LAT - 62) / 3, 0, 1))
    landc = landc * (1 - icew[..., None]) + ice * icew[..., None]
    coast = land & ~ndimage.binary_erosion(land, iterations=2)
    landc[coast] = landc[coast] * 0.8 + np.array([230, 220, 190]) * 0.2

    img = np.where(land[..., None], landc, ocean)
    seaice = np.clip((LAT - 80 - n1 * 3) / 4, 0, 1) * (~land)
    img = img * (1 - 0.85 * seaice[..., None]) + np.array([214, 228, 238]) * 0.85 * seaice[..., None]
    np.save(TEX_PATH, np.clip(img, 0, 255).astype(np.uint8))
    return TEX_PATH


if __name__ == "__main__":
    print(build(force=True))
