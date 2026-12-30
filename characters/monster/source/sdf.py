"""Signed distance shapes evaluated on numpy grids, and a mesher for them."""
import numpy as np


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def union(a, b, k=0.0):
    if k <= 0.0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b + (a - b) * h - k * h * (1.0 - h)


def intersect(a, b, k=0.0):
    return -union(-a, -b, k)


def subtract(a, b, k=0.0):
    return -union(-a, b, k)


def sphere(p, c, r):
    return np.sqrt((p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 + (p[2] - c[2]) ** 2) - r


def ellipsoid(p, c, r):
    q = [(p[i] - c[i]) / r[i] for i in range(3)]
    k0 = np.sqrt(q[0] ** 2 + q[1] ** 2 + q[2] ** 2)
    k1 = np.sqrt((q[0] / r[0]) ** 2 + (q[1] / r[1]) ** 2 + (q[2] / r[2]) ** 2) + 1e-6
    return k0 * (k0 - 1.0) / k1


def capsule(p, a, b, ra, rb=None):
    """Capsule whose radius runs from ra to rb."""
    rb = ra if rb is None else rb
    t = along(p, a, b)
    d = [p[i] - a[i] - (b[i] - a[i]) * t for i in range(3)]
    return np.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2) - (ra + (rb - ra) * t)


def along(p, a, b, clamp=True):
    """Position of the closest point on segment a-b, from 0 to 1."""
    ab = [b[i] - a[i] for i in range(3)]
    t = sum((p[i] - a[i]) * ab[i] for i in range(3)) / sum(c * c for c in ab)
    return np.clip(t, 0.0, 1.0) if clamp else t


def waves(p, scale, seed, count=10):
    """Cheap smooth noise in about -1..1: a sum of randomly oriented waves of the given size."""
    rng = np.random.default_rng(seed)
    total = 0.0
    for _ in range(count):
        k = rng.normal(size=3)
        k *= rng.uniform(0.6, 1.5) * 2.0 * np.pi / (scale * np.linalg.norm(k))
        total = total + np.sin(p[0] * k[0] + p[1] * k[1] + p[2] * k[2] + rng.uniform(0, 6.283))
    return total / np.sqrt(count * 0.5) * 0.6


def grid(low, high, step):
    axes = [np.arange(low[i], high[i] + step, step, dtype=np.float32) for i in range(3)]
    return [axes[0][:, None, None], axes[1][None, :, None], axes[2][None, None, :]]


def surface(field, low, step):
    """Naive surface nets: returns vertices and outward facing quads of the zero level."""
    s = field < 0.0
    corner = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    n = field.shape

    def at(a, c):
        return a[c[0]:n[0] - 1 + c[0], c[1]:n[1] - 1 + c[1], c[2]:n[2] - 1 + c[2]]

    count = sum(at(s, c).astype(np.int8) for c in corner)
    active = (count > 0) & (count < 8)
    index = np.full(active.shape, -1, np.int64)
    cells = np.argwhere(active)
    index[active] = np.arange(len(cells))
    values = {c: at(field, c)[active] for c in corner}
    total, hits = np.zeros((len(cells), 3)), np.zeros(len(cells))
    for a in corner:
        for axis in range(3):
            if a[axis]:
                continue
            b = tuple(1 if i == axis else a[i] for i in range(3))
            va, vb = values[a], values[b]
            cross = (va < 0) != (vb < 0)
            t = np.where(cross, va / np.where(cross, va - vb, 1.0), 0.0)
            point = np.tile(np.array(a, float), (len(cells), 1))
            point[:, axis] += t
            total += point * cross[:, None]
            hits += cross
    verts = (cells + total / hits[:, None]) * step + np.array(low)
    quads = []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        lo = [slice(None)] * 3
        hi = [slice(None)] * 3
        lo[axis], hi[axis] = slice(None, -1), slice(1, None)
        for other in (u, v):
            lo[other] = hi[other] = slice(1, -1)
        a, b = s[tuple(lo)], s[tuple(hi)]
        for inside_first in (True, False):
            edge = np.argwhere((a != b) & (a == inside_first))
            ring = []
            for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                cell = edge.copy()
                cell[:, u] += du
                cell[:, v] += dv
                ring.append(index[cell[:, 0], cell[:, 1], cell[:, 2]])
            quads.append(np.stack(ring if inside_first else ring[::-1], axis=1))
    return verts, np.concatenate(quads)
