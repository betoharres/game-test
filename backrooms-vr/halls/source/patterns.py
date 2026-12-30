"""Painted textures for the lower wing, as sRGB float arrays (rows run bottom to top)."""
import numpy as np


def smooth(lo, hi, v):
    t = np.clip((v - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def fbm(height, width, roughness=1.9, seed=0, stretch=1.0, lowest=1.0):
    """Seamless noise in 0..1. stretch above 1 draws it out horizontally."""
    white = np.random.default_rng(seed).standard_normal((height, width))
    fy = np.fft.fftfreq(height)[:, None] * height
    fx = np.fft.fftfreq(width)[None, :] * height * stretch
    f = np.hypot(fx, fy)
    f[f < lowest] = np.inf
    noise = np.fft.ifft2(np.fft.fft2(white) * f ** -roughness).real
    noise /= noise.std()
    return np.clip(0.5 + noise / 5.0, 0.0, 1.0)


def mix(a, b, t):
    t = np.asarray(t)[..., None]
    return np.asarray(a, dtype=float) * (1.0 - t) + np.asarray(b, dtype=float) * t


def grid(height, width, tall, wide):
    y, x = np.mgrid[0:height, 0:width]
    return (x + 0.5) * wide / width, (y + 0.5) * tall / height


def wrapped(d, period):
    return (d + period / 2) % period - period / 2


def blobs(x, y, wide, tall, circles):
    """Union of circles (x, y, radius) on a repeating tile; positive inside."""
    field = np.full(x.shape, -1.0)
    for cx, cy, r in circles:
        d = np.hypot(wrapped(x - cx, wide), wrapped(y - cy, tall))
        field = np.maximum(field, 1.0 - d / r)
    return field


def cloud_wallpaper():
    """Staggered stenciled clouds, 1.16 x 1.0 m per repeat."""
    n, wide, tall = 1024, 1.16, 1.0
    x, y = grid(n, n, tall, wide)
    big = [(-.155, -.045, .05), (-.09, -.02, .08), (-.02, .03, .10), (.02, .075, .075),
           (.07, .0, .085), (.15, -.04, .055)]
    small = [(-.075, -.02, .05), (-.01, .02, .068), (.03, .035, .05), (.075, -.015, .048)]
    circles = []
    for ox, oy in ((0.28, 0.22), (0.86, 0.72)):
        circles += [(ox + a, oy + b, r) for a, b, r in big]
        circles += [(ox + 0.27 + a, oy + 0.21 + b, r) for a, b, r in small]
    field = blobs(x, y, wide, tall, circles) + (fbm(n, n, 1.1, 3) - 0.5) * 0.75
    stipple = fbm(n, n, 0.4, 4)
    sky = mix((0.36, 0.68, 0.92), (0.45, 0.76, 0.96), fbm(n, n, 1.6, 5))
    paint = mix((0.72, 0.71, 0.67), (0.98, 0.96, 0.90), stipple)
    return mix(sky, paint, smooth(0.02, 0.12, field))


def _mural(seed, horizon):
    """Painted hills under a sky with feathered clouds; covers 21.1 x 2.6 m."""
    h, w, tall, wide = 512, 4096, 2.6, 21.1
    x, y = grid(h, w, tall, wide)
    rng = np.random.default_rng(seed)
    line = horizon + sum(
        a * np.sin(2 * np.pi * (x * k / wide + rng.random()))
        for a, k in ((0.20, 2), (0.10, 5), (0.045, 11), (0.018, 27))
    )
    sky = mix((0.27, 0.60, 0.75), (0.50, 0.76, 0.85), smooth(1.0, 2.5, y + fbm(h, w, 2.0, seed) * 0.5))
    field = np.full(x.shape, -1.0)
    for i in range(13):
        cx, cy = (i + 0.2 + 0.6 * rng.random()) * wide / 13, 1.85 + 0.45 * rng.random()
        slope, length = rng.uniform(0.35, 0.9) * rng.choice((-1, 1)), rng.uniform(0.25, 0.75)
        for k in np.linspace(-1, 1, 9):
            r = 0.10 * (1.15 - abs(k)) * rng.uniform(0.7, 1.3)
            px, py = cx + k * length * 0.5, cy + k * length * 0.5 * slope
            d = np.hypot((x - px) / 0.75, (y - py) / 1.7)
            field = np.maximum(field, 1.0 - d / r)
    field += (fbm(h, w, 1.1, seed + 1) - 0.5) * 0.9
    sky = mix(sky, (0.83, 0.84, 0.78), smooth(0.05, 0.13, field))
    grass = mix((0.02, 0.42, 0.17), (0.07, 0.56, 0.25), fbm(h, w, 1.5, seed + 2, stretch=0.35))
    return mix(sky, grass, smooth(0.012, -0.012, y - line))


def mural_north():
    return _mural(11, 1.18)


def mural_south():
    return _mural(23, 1.38)


def quilt():
    """Pink flowers and green leaves on cream, 0.8 m per repeat."""
    n = 1024
    x, y = grid(n, n, 0.8, 0.8)
    rng = np.random.default_rng(8)
    warp = (fbm(n, n, 1.2, 31) - 0.5)
    cloth = mix((0.80, 0.72, 0.56), (0.90, 0.83, 0.68), fbm(n, n, 0.8, 32))
    leaves, petals, hearts = [], [], []
    for i in range(4):
        for j in range(4):
            cx, cy = (i + 0.5 * (j % 2) + 0.3 * rng.random()) * 0.2, (j + 0.3 * rng.random()) * 0.2
            for a in rng.uniform(0, 2 * np.pi, 5):
                for k in (0.055, 0.075, 0.095):
                    leaves.append((cx + k * np.cos(a), cy + k * np.sin(a), 0.016))
            for a in np.arange(5) * 2 * np.pi / 5 + rng.random():
                petals.append((cx + 0.026 * np.cos(a), cy + 0.026 * np.sin(a), 0.027))
            hearts.append((cx, cy, 0.018))
    out = mix(cloth, (0.40, 0.47, 0.27), smooth(0.0, 0.25, blobs(x, y, 0.8, 0.8, leaves) + warp))
    flower = mix((0.86, 0.52, 0.56), (0.72, 0.27, 0.38), fbm(n, n, 0.9, 33))
    out = mix(out, flower, smooth(0.0, 0.2, blobs(x, y, 0.8, 0.8, petals) + warp * 0.8))
    return mix(out, (0.55, 0.16, 0.26), smooth(0.0, 0.5, blobs(x, y, 0.8, 0.8, hearts)))


def green_carpet():
    n = 1024
    pile = fbm(n, n, 0.75, 41)
    out = mix((0.08, 0.20, 0.13), (0.33, 0.49, 0.32), smooth(0.25, 0.75, pile))
    return mix(out, (0.50, 0.56, 0.37), smooth(0.66, 0.9, fbm(n, n, 0.6, 42)) * 0.7)


def linoleum():
    """Speckled 0.305 m tiles, 2 x 2 per repeat."""
    n = 1024
    x, y = grid(n, n, 0.61, 0.61)
    out = mix((0.60, 0.66, 0.60), (0.79, 0.83, 0.76), smooth(0.3, 0.7, fbm(n, n, 0.45, 51)))
    out = mix(out, (0.45, 0.52, 0.47), smooth(0.70, 0.85, fbm(n, n, 0.5, 52)) * 0.7)
    seam = np.minimum(np.abs(wrapped(x, 0.305)), np.abs(wrapped(y, 0.305)))
    return mix((0.40, 0.46, 0.42), out, smooth(0.001, 0.004, seam))


def dirty_vinyl():
    """Stained bathroom floor, 3 m per repeat."""
    n = 1024
    out = mix((0.55, 0.52, 0.44), (0.74, 0.71, 0.61), smooth(0.25, 0.7, fbm(n, n, 1.5, 61)))
    out = mix(out, (0.36, 0.33, 0.26), smooth(0.66, 0.85, fbm(n, n, 1.1, 62)) * 0.75)
    return mix(out, (0.24, 0.22, 0.18), smooth(0.78, 0.9, fbm(n, n, 0.7, 63)) * 0.8)


def stained_paper():
    """Old damask wallpaper with water stains, 2.4 m per repeat."""
    n = 1024
    x, y = grid(n, n, 2.4, 2.4)
    ring = np.hypot(wrapped(x, 0.24), wrapped(y + 0.12 * (np.floor(x / 0.24 + 0.5) % 2), 0.24))
    damask = np.exp(-((ring - 0.075) / 0.012) ** 2)
    out = mix((0.50, 0.42, 0.31), (0.66, 0.57, 0.43), smooth(0.2, 0.8, fbm(n, n, 1.4, 71)))
    out = mix(out, (0.74, 0.66, 0.52), damask * 0.28)
    out = mix(out, (0.33, 0.33, 0.24), smooth(0.55, 0.85, fbm(n, n, 2.2, 72)) * 0.8)
    return mix(out, (0.27, 0.19, 0.12), smooth(0.66, 0.9, fbm(n, n, 1.7, 73, stretch=3.0)) * 0.7)


def _planks(seed, dark, light, count, gap):
    """Boards running along the image's horizontal axis."""
    n = 1024
    _, y = grid(n, n, count, 1.0)
    board = np.floor(y).astype(int)
    tone = np.random.default_rng(seed).random(count)[board]
    grain = fbm(n, n, 1.0, seed + 1, stretch=14.0)
    out = mix(dark, light, np.clip(0.25 + 0.55 * tone + 1.4 * (grain - 0.5), 0, 1))
    return mix(out * gap, out, smooth(0.0, 0.05, np.abs(wrapped(y, 1.0))))


def dark_planks():
    """Dark hardwood, boards along z when mapped onto a floor (transposed)."""
    return _planks(81, (0.20, 0.09, 0.06), (0.36, 0.18, 0.11), 12, 0.45).transpose(1, 0, 2)


def ceiling_planks():
    return _planks(85, (0.42, 0.29, 0.20), (0.62, 0.46, 0.33), 8, 0.35)


def chevrons():
    """Small printed arrow motif, multiplied over the wall color; 0.3 m per repeat."""
    n = 256
    x, y = grid(n, n, 0.3, 0.3)
    column = np.floor(x / 0.075)
    v = wrapped(y + 0.0375 * (column % 2) - 0.6 * np.abs(wrapped(x - 0.0375, 0.075)), 0.075)
    line = smooth(0.0095, 0.006, np.abs(v)) * smooth(0.034, 0.029, np.abs(wrapped(x - 0.0375, 0.075)))
    return mix((1.0, 1.0, 1.0), (0.78, 0.80, 0.74), line)


def _lattice_noise(p, seed):
    """Value noise of unit-spaced points p with shape (..., 3)."""
    table = np.random.default_rng(seed).random((64, 64, 64), dtype=np.float32)
    cell = np.floor(p).astype(np.int32)
    f = p - cell
    f = f * f * (3.0 - 2.0 * f)
    out = np.zeros(p.shape[:-1], dtype=np.float32)
    for corner in np.ndindex(2, 2, 2):
        weight = np.ones_like(out)
        for a in range(3):
            weight = weight * (f[..., a] if corner[a] else 1.0 - f[..., a])
        i = [(cell[..., a] + corner[a]) & 63 for a in range(3)]
        out += weight * table[i[0], i[1], i[2]]
    return out


def sky_panorama():
    """Cumulus clouds on deep blue, equirectangular as sampled by Blender's environment node."""
    h, w = 1536, 3072
    lat = ((np.arange(h) + 0.5) / h - 0.5) * np.pi
    lon = ((np.arange(w) + 0.5) / w - 0.5) * 2 * np.pi
    lat, lon = np.meshgrid(lat, lon, indexing="ij")
    d = np.stack([np.cos(lat) * np.sin(lon), np.cos(lat) * np.cos(lon), np.sin(lat)], -1).astype(np.float32)

    def density(q):
        total, amplitude, scale = 0.0, 0.5, 2.3
        for octave in range(8):
            n = _lattice_noise(q * scale + 17.3 * octave, 90 + octave)
            if octave > 1:
                n = 1.0 - np.abs(2.0 * n - 1.0)  # Billows give the puffy edges.
            total, amplitude, scale = total + n * amplitude, amplitude * 0.52, scale * 2.05
        return total

    here = density(d)
    toward_sun = density(d + np.array([0.035, 0.0, 0.07], dtype=np.float32))
    cut = np.quantile(here, 0.60)
    cover = smooth(cut, cut + 0.055, here)
    light = np.clip(0.62 + (here - toward_sun) * 4.5 - smooth(cut + 0.05, cut + 0.24, here) * 0.22, 0, 1)
    blue = mix((0.40, 0.66, 0.93), (0.17, 0.47, 0.86), smooth(-0.35, 0.75, lat))
    cloud = mix((0.52, 0.58, 0.67), (1.0, 0.99, 0.96), light)
    return mix(blue, cloud, cover)
