"""Flat Mercator base map (Arabian Peninsula to the Bay of Bengal), built once and cached."""
import math

import numpy as np
from PIL import Image, ImageDraw

from .common import CACHE

PPD = 70.0
LON0, LON1 = 28.0, 96.0
LAT0, LAT1 = -14.0, 50.0
BASE_PATH = CACHE / "base.png"


def merc(lat):
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


Y_TOP = merc(LAT1)
BW = int((LON1 - LON0) * PPD)
BH = int((Y_TOP - merc(LAT0)) * PPD)


def to_px(lat, lon):
    return (lon - LON0) * PPD, (Y_TOP - merc(lat)) * PPD


def covers(lat, lon, margin=2.0):
    return LON0 + margin <= lon <= LON1 - margin and LAT0 + margin <= lat <= LAT1 - margin


def build(force=False):
    if BASE_PATH.exists() and not force:
        return BASE_PATH
    from global_land_mask import globe
    from scipy import ndimage

    W, H = BW, BH
    xs = LON0 + (np.arange(W) + 0.5) / PPD
    ym = Y_TOP - (np.arange(H) + 0.5) / PPD
    lats = np.degrees(2 * np.arctan(np.exp(np.radians(ym))) - np.pi / 2)
    LON, LAT = np.meshgrid(xs, lats)
    land = globe.is_land(LAT, LON)
    LON = LON.astype(np.float32); LAT = LAT.astype(np.float32)
    # the land mask treats the Caspian Sea as land
    casp = [(46.9, 49.2), (46.6, 53.0), (45.3, 53.2), (44.6, 51.3), (42.9, 52.6), (41.4, 52.9), (40.0, 53.0),
            (38.9, 53.9), (37.3, 53.9), (36.6, 52.0), (36.9, 50.3), (38.4, 48.9), (40.0, 49.4), (41.0, 49.2),
            (42.5, 47.8), (43.6, 47.5), (44.5, 47.0), (45.6, 47.5)]
    cm = Image.new("L", (W, H), 0)
    ImageDraw.Draw(cm).polygon([to_px(a, b) for a, b in casp], fill=255)
    land &= ~(np.asarray(cm) > 0)

    rng = np.random.default_rng(7)

    def noise(scale, amp):
        n = rng.standard_normal((H // scale + 2, W // scale + 2))
        n = ndimage.zoom(n, scale, order=3)[:H, :W]
        return (n * amp).astype(np.float32)

    dsea = ndimage.distance_transform_edt(~land) / PPD
    shelf = np.exp(-dsea / 0.35)
    deep = np.array([8, 26, 52], np.float32); mid = np.array([14, 52, 92], np.float32); shallow = np.array([28, 96, 132], np.float32)
    t = np.clip(dsea / 6, 0, 1)[..., None]
    ocean = mid * (1 - t) + deep * t
    ocean = ocean * (1 - 0.6 * shelf[..., None]) + shallow * 0.6 * shelf[..., None]
    ocean += noise(40, 2.5)[..., None]
    del dsea, shelf, t

    sand = np.array([196, 168, 120], np.float32); dry = np.array([150, 132, 92], np.float32)
    green = np.array([62, 104, 56], np.float32); olive = np.array([104, 118, 72], np.float32)
    wet = np.clip((LON - 69) / 5, 0, 1) * np.clip((29 - LAT) / 7, 0, 1)
    wet = np.clip(wet + 0.35 * np.clip((LON - 84) / 4, 0, 1), 0, 1)
    wet = ndimage.gaussian_filter(wet, 160)
    n1 = ndimage.gaussian_filter(noise(60, 1.6), 25); n1 = n1 / (np.abs(n1).max() + 1e-6); n2 = noise(12, 0.35)
    aridmix = np.clip(0.55 + 0.45 * n1, 0, 1)[..., None]
    arid = sand * aridmix + dry * (1 - aridmix)
    lush = green * aridmix + olive * (1 - aridmix)
    w = np.clip(wet * 1.3 + 0.15 * n1, 0, 1)[..., None]
    landc = arid * (1 - w) + lush * w + n2[..., None] * 3
    del arid, lush, w, wet
    dland = ndimage.distance_transform_edt(land) / PPD
    landc *= (1 - 0.10 * np.clip(dland / 4, 0, 1))[..., None]

    img = np.where(land[..., None], landc, ocean)
    edge = land ^ ndimage.binary_erosion(land, iterations=1)
    img[edge] = img[edge] * 0.55 + np.array([235, 225, 200]) * 0.45
    for lon in range(30, int(LON1) + 1, 5):
        x = int((lon - LON0) * PPD)
        if 0 <= x < W: img[:, x] = img[:, x] * 0.85 + 255 * 0.15
    for lat in range(-10, int(LAT1), 5):
        y = int(to_px(lat, 50)[1])
        if 0 <= y < H: img[y, :] = img[y, :] * 0.85 + 255 * 0.15
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(BASE_PATH)
    return BASE_PATH


if __name__ == "__main__":
    print(build(force=True))
