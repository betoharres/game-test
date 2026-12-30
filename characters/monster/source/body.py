"""The monster's parts as distance fields, with their colors and skin weights.

Meters, z up, facing +y, so the monster's right side is +x. Every part function returns
(vertices, quads, colors); weights are functions of position so any mesh density can use them.
"""
import numpy as np

from sdf import (along, capsule, ellipsoid, grid, intersect, smooth, sphere, subtract, surface,
                 union, waves)

HEAD = np.array((0.0, 0.016, 1.885))   # Middle of the head.
SHOULDER = np.array((0.172, -0.010, 1.640))
ELBOW = np.array((0.305, -0.022, 1.318))
WRIST = np.array((0.402, 0.018, 1.030))
HIP = np.array((0.090, 0.0, 1.020))
KNEE = np.array((0.092, 0.026, 0.545))
ANKLE = np.array((0.095, -0.020, 0.085))
SIDES = {"R": 1.0, "L": -1.0}

# Rest pose bones: name -> (parent, head, tail).
BONES = {
    "root": (None, (0, 0, 0), (0, 0.2, 0)),
    "hips": ("root", (0, 0, 1.02), (0, 0, 1.14)),
    "spine": ("hips", (0, 0, 1.14), (0, 0, 1.32)),
    "ribs": ("spine", (0, 0, 1.32), (0, 0, 1.50)),
    "chest": ("ribs", (0, 0, 1.50), (0, -0.02, 1.70)),
    "neck": ("chest", (0, -0.022, 1.68), (0, -0.010, 1.800)),
    "head": ("neck", (0, -0.010, 1.800), (0, 0.0, 2.01)),
    "jaw": ("head", (0, 0.014, 1.840), (0, 0.079, 1.760)),
    "hem": ("hips", (0, 0, 0.95), (0, 0, 0.25)),
}
for _side, _s in SIDES.items():
    _m = np.array((_s, 1, 1))
    _hand = WRIST + (WRIST - ELBOW) / np.linalg.norm(WRIST - ELBOW) * 0.095
    BONES.update({
        "upper_arm." + _side: ("chest", SHOULDER * _m, ELBOW * _m),
        "forearm." + _side: ("upper_arm." + _side, ELBOW * _m, WRIST * _m),
        "hand." + _side: ("forearm." + _side, WRIST * _m, _hand * _m),
        "fingers." + _side: ("hand." + _side, _hand * _m, (2 * _hand - WRIST) * _m),
        "thigh." + _side: ("hips", HIP * _m, KNEE * _m),
        "shin." + _side: ("thigh." + _side, KNEE * _m, ANKLE * _m),
        "foot." + _side: ("shin." + _side, ANKLE * _m, (0.10 * _s, 0.12, 0.03)),
    })


def mix(a, b, t):
    t = np.asarray(t)[..., None]
    return np.asarray(a) * (1.0 - t) + np.asarray(b) * t


# ---------------------------------------------------------------------------- head and neck

SKIN = (0.262, 0.236, 0.182)
SKIN_DEAD = (0.150, 0.128, 0.112)
SKIN_RAW = (0.150, 0.045, 0.032)
SOOT = (0.018, 0.013, 0.012)
MOUTH = (0.0, 0.090, -0.082)


def head_field(p):
    m = [np.abs(p[0]), p[1], p[2]]  # Symmetric features.
    d = ellipsoid(p, (0, -0.016, 0.036), (0.072, 0.094, 0.086))
    d = union(d, ellipsoid(p, (0, 0.034, -0.030), (0.054, 0.056, 0.082)), 0.030)
    # Jaw, hanging open and pulled to one side.
    jaw = union(capsule(m, (0.055, 0.000, -0.040), (0.047, 0.012, -0.092), 0.013, 0.012),
                capsule(m, (0.047, 0.012, -0.092), (0.010, 0.074, -0.134), 0.013, 0.015), 0.010)
    d = union(d, jaw, 0.022)
    d = union(d, ellipsoid(p, (0.002, 0.070, -0.133), (0.022, 0.018, 0.016)), 0.014)
    d = union(d, ellipsoid(m, (0.050, 0.050, -0.022), (0.019, 0.022, 0.012)), 0.016)   # Cheekbones.
    d = union(d, capsule(m, (0.047, 0.064, 0.024), (0.013, 0.082, 0.019), 0.010, 0.009), 0.014)  # Brow.
    d = subtract(d, ellipsoid(m, (0.058, 0.052, -0.068), (0.020, 0.034, 0.034)), 0.026)  # Cheeks.
    d = subtract(d, ellipsoid(m, (0.082, 0.040, 0.030), (0.018, 0.034, 0.034)), 0.030)   # Temples.
    # Nose: thin bridge, slightly bent.
    bend = [p[0] - 0.05 * np.clip(0.02 - p[2], 0, 0.06), p[1], p[2]]
    d = union(d, capsule(bend, (0, 0.084, 0.014), (0, 0.108, -0.030), 0.0058, 0.0085), 0.011)
    d = union(d, ellipsoid([np.abs(bend[0]), p[1], p[2]], (0.0105, 0.096, -0.035), (0.0065, 0.011, 0.0065)), 0.006)
    d = subtract(d, ellipsoid([np.abs(bend[0]), p[1], p[2]], (0.0062, 0.101, -0.042), (0.0034, 0.0065, 0.006)), 0.002)
    # Sunken sockets, the left one larger.
    left = np.where(p[0] < 0, 1.14, 1.0)
    socket = ellipsoid([m[0] / left, m[1], m[2] / left], (0.0310, 0.092, -0.001), (0.0195, 0.026, 0.0165))
    d = subtract(d, socket, 0.012)
    ball = sphere(m, (0.0305, 0.0665, -0.002), 0.0150)
    lid = sphere(m, (0.0305, 0.0660, -0.002), 0.0172)
    gap = np.abs((p[2] + 0.004) + 0.16 * (m[0] - 0.03)) - np.where(p[0] < 0, 0.0072, 0.0048)
    d = union(d, intersect(lid, -gap, 0.0015), 0.004)
    d = np.minimum(d, ball)
    # Mouth: torn wide and stretched down, with a dark throat behind the teeth.
    hole = ellipsoid(p, MOUTH, (0.0250 , 0.040, 0.0270))
    hole = union(hole, capsule(m, (0.018, 0.078, -0.074), (0.034, 0.066, -0.070), 0.006, 0.0025), 0.008)
    d = d - 0.0042 * np.exp(-((hole - 0.0045) / 0.0045) ** 2) * (p[1] > 0.03)  # Lips.
    d = subtract(d, hole, 0.004)
    d = subtract(d, ellipsoid(p, (0, 0.045, -0.082), (0.020, 0.045, 0.026)), 0.004)
    rng = np.random.default_rng(5)
    for row, count, reach in ((1, 9, 0.0165), (-1, 8, 0.0150)):
        for i in range(count):
            a = (i / (count - 1) - 0.5) * 2.1
            x, y = 0.0215 * np.sin(a), 0.052 + 0.0245 * np.cos(a)
            root = (x, y - 0.002, MOUTH[2] + row * 0.0270)
            length = reach * rng.uniform(0.45, 1.0)
            tip = (x * 0.96 + rng.uniform(-0.0012, 0.0012), y, root[2] - row * length)
            if rng.random() > 0.12:
                d = np.minimum(d, capsule(p, root, tip, 0.0029, rng.uniform(0.0010, 0.0021)))
    # Ears.
    ear = ellipsoid(m, (0.074, -0.010, -0.012), (0.0085, 0.019, 0.030))
    ear = subtract(ear, ellipsoid(m, (0.083, -0.004, -0.010), (0.007, 0.011, 0.019)), 0.004)
    d = union(d, ear, 0.006)
    # Wasted neck with standing tendons, and the top of the chest inside the collar.
    neck = capsule(p, (0, -0.026, -0.060), (0, -0.036, -0.250), 0.041, 0.044)
    neck = union(neck, capsule(m, (0.052, -0.022, -0.062), (0.013, 0.022, -0.236), 0.0085, 0.0075), 0.010)
    neck = union(neck, capsule(p, (0, 0.012, -0.125), (0, 0.006, -0.235), 0.0120, 0.0100), 0.010)
    neck = union(neck, ellipsoid(p, (0, -0.026, -0.305), (0.112, 0.062, 0.098)), 0.030)
    neck = union(neck, capsule(m, (0.013, 0.016, -0.226), (0.080, -0.012, -0.222), 0.0075, 0.0070), 0.010)
    neck = subtract(neck, ellipsoid(p, (0, 0.018, -0.212), (0.011, 0.014, 0.013)), 0.012)
    d = union(d, neck, 0.018)
    # Skin sagging over bone.
    fold = waves(p, 0.05, 11) * 0.0012 + waves([p[0], p[1], p[2] * 1.8], 0.026, 12) * 0.0004
    return d + fold


def hair_mask(v):
    """Where hair grows (0..1), in head coordinates: patchy, thinning at the temples."""
    x, y, z = v.T
    line = 0.062 - 0.030 * smooth(0.020, 0.062, np.abs(x)) - 1.05 * np.clip(0.055 - y, 0, 0.2)
    line = np.maximum(line, -0.062)
    patch = waves(v.T, 0.075, 31)
    return smooth(-0.012, 0.016, z - line) * smooth(-1.15, -0.85, patch)


def head():
    step = 0.0015
    low, high = (-0.130, -0.125, -0.330), (0.130, 0.130, 0.150)
    p = grid(low, high, step)
    d = np.broadcast_to(head_field(p), [a.size for a in p]).copy()
    d[:, :, 0] = 1.0  # Close the bottom, inside the dress.
    v, f = surface(d, low, step)
    x, y, z = v.T
    mx = np.abs(x)
    tone = waves(v.T, 0.045, 21)
    c = mix(SKIN, SKIN_DEAD, np.clip(0.35 + 0.45 * tone, 0, 1))
    veins = smooth(0.90, 1.0, 1.0 - np.abs(waves(v.T, 0.055, 22)))
    c = mix(c, (0.085, 0.070, 0.090), 0.42 * veins * smooth(-0.35, 0.0, tone + 0.2))
    pores = waves(v.T, 0.006, 23)
    c = c * (1.0 + 0.10 * pores[:, None])
    # Bruised hollows around the eyes, and dried black running down from them.
    eye = np.sqrt(((mx - 0.031) / 0.027) ** 2 + ((z + 0.003) / 0.024) ** 2) + (y < 0.03) * 9.0
    c = mix(c, (0.055, 0.030, 0.034), 0.92 * smooth(1.45, 0.65, eye))
    run = smooth(0.0085, 0.002, np.abs(mx - 0.030 - 0.004 * np.sin(z * 90))) * smooth(-0.100, -0.012, z)
    c = mix(c, (0.035, 0.016, 0.015), 0.75 * run * (z < -0.004) * (y > 0.04) * smooth(-0.6, 0.4, waves(v.T, 0.02, 24)))
    ball = np.sqrt((mx - 0.0305) ** 2 + (y - 0.0665) ** 2 + (z + 0.002) ** 2)
    is_ball = (ball < 0.01535) & (y > 0.066)
    look = np.sqrt((mx - 0.0305) ** 2 + (z + 0.004) ** 2)
    white = mix((0.52, 0.47, 0.36), (0.32, 0.10, 0.07), smooth(0.004, 0.010, look) * 0.8)
    white = mix(white, (0.02, 0.02, 0.02), smooth(0.0032, 0.0024, look))
    white = np.where((x < 0)[:, None], mix((0.31, 0.30, 0.26), (0.15, 0.07, 0.06), smooth(0.003, 0.010, look)), white)
    c = np.where(is_ball[:, None], white, c)
    # Mouth.
    lip = np.sqrt((x / 0.034) ** 2 + ((z - MOUTH[2]) / 0.035) ** 2)
    c = mix(c, SKIN_RAW, 0.9 * smooth(1.25, 0.85, lip) * (y > 0.035))
    inner = (lip < 0.95) & (y < 0.0795) & (y > 0.0)
    c = np.where(inner[:, None], (0.030, 0.008, 0.007), c)
    teeth = inner & (y > 0.055) & (np.hypot(x / 0.0245, (y - 0.052) / 0.0275) > 0.86) & (np.abs(z - MOUTH[2]) > 0.006)
    c = np.where(teeth[:, None], np.array((0.250, 0.195, 0.095)) * (1 + 0.25 * waves(v.T, 0.008, 25)[:, None]), c)
    drip = smooth(0.030, 0.006, np.abs(x - 0.004)) * smooth(-0.330, -0.118, z) * (z < -0.108) * (y > 0.0)
    c = mix(c, (0.070, 0.016, 0.012), 0.85 * drip * smooth(-0.5, 0.3, waves([x * 3, y, z * 0.7], 0.03, 26)))
    c = mix(c, SOOT, 0.88 * hair_mask(v))
    return v + HEAD, f, c


def hair(head_vertices, head_quads, seed=3, strands=950, segments=5):
    """Short matted curls: thin three-sided tubes rooted in the scalp."""
    rng = np.random.default_rng(seed)
    v = head_vertices - HEAD
    a, b, c = (v[head_quads[:, i]] for i in (0, 1, 2))
    normal = np.cross(b - a, c - a)
    normal /= np.linalg.norm(normal, axis=1)[:, None] + 1e-12
    keep = np.flatnonzero(hair_mask(a) > rng.random(len(a)) + 0.05)
    keep = keep[np.linalg.norm((a[keep] - (0, -0.016, 0.036)) / (0.072, 0.094, 0.086), axis=1) > 0.97]
    verts, faces, colors = [], [], []
    clumps = a[rng.choice(keep, 46)]
    clump_turn = rng.normal(size=(46, 3))
    for root in rng.choice(keep, strands, replace=False):
        p, n = a[root].copy(), normal[root]
        clump = np.argmin(np.linalg.norm(clumps - p, axis=1))
        turn = clump_turn[clump] + rng.normal(size=3) * 0.55
        turn /= np.linalg.norm(turn)
        length = rng.uniform(0.028, 0.056) * (1.4 if rng.random() < 0.12 else 1.0)
        length *= 0.75 + 0.6 * smooth(0.06, -0.05, p[2])
        direction = n * 0.55 + turn * 0.75
        curl = rng.uniform(1.0, 2.1) * rng.choice((-1, 1))
        width = rng.uniform(0.0013, 0.0024)
        start = len(verts)
        for i in range(segments):
            t = i / (segments - 1)
            direction = direction + np.cross(turn, direction) * curl * 0.62 + np.array((0, 0, -0.42))
            direction /= np.linalg.norm(direction)
            if i:
                p = p + direction * length / (segments - 1)
            q = (p - (0, -0.016, 0.036)) / (0.077, 0.099, 0.091)  # Keep off the skull.
            r = np.linalg.norm(q)
            if r < 1.0 and i:
                p = (0, -0.016, 0.036) + q / r * (0.077, 0.099, 0.091)
            side = np.cross(direction, (0.3, 0.5, 0.8))
            side /= np.linalg.norm(side)
            up = np.cross(side, direction)
            shade = np.array((0.050, 0.037, 0.029)) * rng.uniform(0.6, 1.5) * (0.7 + 0.7 * t)
            for k in range(3):
                angle = 2.0944 * k
                verts.append(p + (side * np.cos(angle) + up * np.sin(angle)) * width * (1.0 - 0.82 * t))
                colors.append(shade)
        for i in range(segments - 1):
            for k in range(3):
                r0, r1 = start + 3 * i, start + 3 * (i + 1)
                faces.append((r0 + k, r0 + (k + 1) % 3, r1 + (k + 1) % 3, r1 + k))
    return np.array(verts) + HEAD, np.array(faces), np.array(colors)


# ---------------------------------------------------------------------------- hands and feet

FINGERS = (  # base x (thumb side is +), base z, length, curl
    (0.030, -0.088, 0.098, 0.30), (0.010, -0.094, 0.112, 0.22),
    (-0.010, -0.092, 0.106, 0.36), (-0.029, -0.084, 0.086, 0.50))


def hand(side):
    """Built hanging down -z with the thumb towards +x and the palm towards +y, then placed."""
    step = 0.0018
    low, high = (-0.060, -0.045, -0.235), (0.085, 0.085, 0.075)
    p = grid(low, high, step)
    d = capsule([p[0], p[1] * 1.15, p[2]], (0, 0, 0.09), (0, 0, 0.0), 0.0225, 0.0190)
    palm = ellipsoid(p, (0, 0, -0.050), (0.041, 0.0145, 0.058))
    d = union(d, palm, 0.020)
    nails = []
    bend = 1.0 if side == "R" else 1.35  # The left hand is more clenched.
    for x, z, length, curl in FINGERS:
        a, angle = np.array((x, 0.0, z)), 0.10
        d = union(d, capsule(p, (x * 0.45, -0.007, -0.012), (x, -0.0045, z), 0.0050, 0.0070), 0.007)  # Tendons.
        for part, radius in ((0.46, 0.0078), (0.30, 0.0068), (0.24, 0.0058)):
            b = a + np.array((x * 0.10, np.sin(angle), -np.cos(angle))) * length * part
            d = union(d, capsule(p, a, b, radius * 0.92, radius * 0.78), 0.003)
            d = union(d, sphere(p, a, radius * 1.10), 0.004)  # Knuckles.
            a, angle = b, angle + curl * bend
        nails.append(a)
        claw = a + np.array((0, np.sin(angle), -np.cos(angle))) * 0.017
        d = union(d, capsule([p[0], p[1], p[2]], a, claw, 0.0046, 0.0016), 0.0015)
    thumb = [np.array(q) for q in ((0.022, 0.004, -0.018), (0.047, 0.018, -0.058), (0.056, 0.026, -0.090), (0.055, 0.032, -0.116))]
    for a, b, r in zip(thumb, thumb[1:], (0.0110, 0.0085, 0.0070)):
        d = union(d, capsule(p, a, b, r, r * 0.8), 0.006)
    nails.append(thumb[-1])
    d = union(d, capsule(p, thumb[-1], thumb[-1] + (0, 0.004, -0.014), 0.0048, 0.0018), 0.0015)
    d = d + waves(p, 0.018, 41) * 0.0005
    v, f = surface(np.broadcast_to(d, [a.size for a in p]), low, step)
    c = mix(SKIN, SKIN_DEAD, np.clip(0.4 + 0.45 * waves(v.T, 0.04, 42), 0, 1))
    tip = np.min([np.linalg.norm(v - n, axis=1) for n in nails], axis=0)
    c = mix(c, (0.040, 0.022, 0.018), 0.9 * smooth(0.050, 0.008, tip))
    c = mix(c, (0.075, 0.060, 0.070), 0.5 * smooth(0.88, 1.0, 1 - np.abs(waves(v.T, 0.035, 43))))
    # Palm faces the body, thumb forward.
    s = SIDES[side]
    axis = (WRIST - ELBOW) / np.linalg.norm(WRIST - ELBOW)
    z = -axis * (s, 1, 1)
    forward = np.array((s * -0.35, 1.0, 0.0))  # Turned in a little, so the backs show from the front.
    forward -= z * forward.dot(z)
    forward /= np.linalg.norm(forward)
    inward = np.cross(z, forward) * (1 if s > 0 else -1)
    basis = np.stack((forward, inward, z), axis=1)
    if np.linalg.det(basis) < 0:
        f = f[:, ::-1]
    return v @ basis.T + WRIST * (s, 1, 1), f, c


def leg(side):
    """Shin and bare foot; everything above the knee stays inside the dress."""
    step = 0.0025
    low, high = (-0.075, -0.105, 0.0), (0.090, 0.190, 0.620)
    p = grid(low, (high[0], high[1], high[2]), step)
    ankle, knee = np.array((0, ANKLE[1], ANKLE[2])), np.array((-0.003, KNEE[1], KNEE[2]))
    d = capsule(p, ankle, knee + (0, 0, 0.12), 0.0275, 0.052)
    d = union(d, ellipsoid(p, (0, -0.012, 0.385), (0.038, 0.044, 0.130)), 0.030)
    d = union(d, capsule(p, (0, 0.010, 0.12), (0, 0.042, 0.50), 0.014, 0.018), 0.018)  # Shin bone.
    d = union(d, sphere(p, (0.026, -0.022, 0.085), 0.0125), 0.012)
    d = union(d, sphere(p, (-0.026, -0.014, 0.094), 0.0125), 0.012)
    d = union(d, capsule(p, (0, -0.050, 0.05), (0, -0.040, 0.20), 0.0105, 0.010), 0.014)  # Heel cord.
    foot = ellipsoid(p, (0, -0.050, 0.030), (0.030, 0.036, 0.033))
    foot = union(foot, capsule([p[0], p[1], p[2] * 1.25], (0, -0.030, 0.060), (0.002, 0.095, 0.034), 0.030, 0.026), 0.022)
    foot = union(foot, ellipsoid(p, (0.002, 0.092, 0.020), (0.043, 0.036, 0.020)), 0.016)
    for i in range(5):
        x = -0.031 + 0.0165 * i
        size = 0.0112 if i == 0 else 0.0082 - 0.0004 * i
        base, tip = 0.112 - 0.0055 * i, 0.152 - 0.0095 * i
        foot = union(foot, capsule(p, (x * 0.8, 0.045, 0.040), (x, base, 0.024), 0.0045, 0.0055), 0.008)
        foot = union(foot, capsule(p, (x, base, 0.020), (x * 1.06, tip, size + 0.001), size * 0.95, size), 0.0035)
    d = union(d, foot, 0.022)
    d = intersect(d, 0.0015 - p[2], 0.004)  # Flat on the ground.
    d = np.maximum(d, p[2] - 0.60) + waves(p, 0.03, 51) * 0.0007
    d = np.broadcast_to(d, [a.size for a in p]).copy()
    d[:, :, 0] = 1.0
    v, f = surface(d, low, step)
    c = mix(SKIN, SKIN_DEAD, np.clip(0.45 + 0.5 * waves(v.T, 0.06, 52), 0, 1))
    c = mix(c, (0.080, 0.062, 0.072), 0.5 * smooth(0.88, 1.0, 1 - np.abs(waves(v.T, 0.05, 53))))
    c = mix(c, (0.045, 0.034, 0.026), 0.85 * smooth(0.10, 0.0, v[:, 2] + 0.03 * waves(v.T, 0.05, 54)))
    s = SIDES[side]
    turn = 0.24 if side == "R" else 0.10  # Toes out.
    x, y = v[:, 0].copy(), v[:, 1] - ANKLE[1]
    v[:, 0] = x * np.cos(turn) + y * np.sin(turn)
    v[:, 1] = y * np.cos(turn) - x * np.sin(turn) + ANKLE[1]
    v = (v + (ANKLE[0], 0, 0)) * (s, 1, 1)
    return v, f if s > 0 else f[:, ::-1], c


# ---------------------------------------------------------------------------- dress

CLOTH = (0.118, 0.112, 0.098)
Z = (0.20, 0.30, 0.50, 0.80, 1.00, 1.14, 1.28, 1.42, 1.54, 1.62, 1.67, 1.71, 1.76)
WIDTH = (0.232, 0.226, 0.212, 0.196, 0.186, 0.163, 0.154, 0.160, 0.158, 0.140, 0.105, 0.072, 0.060)
DEPTH = (0.172, 0.168, 0.158, 0.146, 0.136, 0.116, 0.108, 0.112, 0.104, 0.092, 0.076, 0.062, 0.055)


def smooth_table(z, values):
    """Monotone-ish cubic through a (Z, values) table."""
    z = np.clip(z, Z[0], Z[-1])
    slope = np.gradient(values, Z)
    i = np.clip(np.searchsorted(Z, z) - 1, 0, len(Z) - 2)
    zs, vs = np.array(Z), np.array(values)
    h = zs[i + 1] - zs[i]
    t = (z - zs[i]) / h
    return ((1 + 2 * t) * (1 - t) ** 2 * vs[i] + t * (1 - t) ** 2 * h * slope[i]
            + t * t * (3 - 2 * t) * vs[i + 1] + t * t * (t - 1) * h * slope[i + 1])


def torso_field(p, folds=True):
    a, b = smooth_table(p[2], WIDTH), smooth_table(p[2], DEPTH)
    back = -0.012 - 0.018 * smooth(1.30, 1.62, p[2])
    x, y = p[0], p[1] - back
    k0 = np.sqrt((x / a) ** 2 + (y / b) ** 2) + 1e-6
    k1 = np.sqrt((x / a ** 2) ** 2 + (y / b ** 2) ** 2) + 1e-6
    d = k0 * (k0 - 1.0) / k1
    if not folds:
        return d
    th = np.arctan2(y / b, x / a)
    drop = smooth(1.12, 0.35, p[2])
    drift = 0.55 * np.sin(p[2] * 5.1 + 0.6) + 0.35 * np.sin(p[2] * 9.7 + th)
    pleat = np.sin(9 * th + drift * 1.6) + 0.75 * np.sin(14 * th - drift * 2.3 + 1.9) + 0.45 * np.sin(23 * th + drift * 3 + 4.0)
    pleat = np.sign(pleat) * np.abs(pleat) ** 0.85
    d = d - drop * 0.0145 * pleat
    # Cloth pulled tight from the shoulders, gathered loosely at the waist.
    top = smooth(1.05, 1.20, p[2]) * smooth(1.68, 1.58, p[2])
    pull = (np.sin(21 * th + 7.0 * np.sin(p[2] * 7.0 + 1.0 + th) + 9 * p[2]) + np.sin(13 * th - 17 * p[2])) * 0.6
    pull = pull * (0.35 + 0.65 * smooth(-0.5, 0.6, waves(p, 0.16, 63)))
    d = d - top * 0.0036 * pull
    slack = np.exp(-((p[2] - 1.12 - 0.025 * np.sin(2 * th + 0.7)) / 0.050) ** 2)
    d = d - slack * (0.010 + 0.0030 * np.sin(p[2] * 150 + 5 * np.sin(3 * th) + 3 * np.sin(7 * th + 1)) + 0.0045 * np.sin(11 * th + 1.0 + 20 * p[2]))
    return d


def sleeve_field(p, s):
    m = np.array((s, 1, 1))
    a, b, c = SHOULDER * m, ELBOW * m, WRIST * m
    t1, t2 = along(p, a, b), along(p, b, c)
    upper = capsule(p, a, b, 0.0600, 0.0500)
    lower = capsule(p, b, c, 0.0500, 0.0560)
    ripple = np.sin(t1 * 23 + 60 * p[1]) * 0.0024 * smooth(0.25, 0.9, t1)
    crease = np.sin(t2 * 27 + 95 * p[1] + 1.0 + 60 * p[0]) * 0.6 + np.sin(t2 * 17 - 120 * p[1] + s) * 0.5
    bunch = crease * 0.0036 * smooth(0.0, 0.25, t2) + 0.006 * np.sin(t2 * 3.1416) ** 2
    pinch = 0.011 * np.exp(-((t2 - 0.86) / 0.045) ** 2)  # Gathered above a loose cuff.
    d = union(upper - ripple, lower - bunch + pinch, 0.020)
    end = along(p, b, c, clamp=False)
    length = np.linalg.norm(c - b)
    cut = (end - 1.02) * length + 0.004 * np.sin(p[0] * 150) + 0.004 * np.sin(p[1] * 130 + 1)
    core = capsule(p, b + (c - b) * 0.72, c + (c - b) * 0.2, 0.030, 0.0460)
    d = np.maximum(d, cut)
    return subtract(d, np.maximum(core, (0.74 - end) * length), 0.004)


def hem_height(th):
    """Ragged hem, riding up in front between the legs."""
    return (0.262 + 0.030 * np.exp(-((th - 1.75) / 0.55) ** 2) + 0.012 * np.sin(2 * th + 0.4) + 0.009 * np.sin(5 * th)
            + 0.006 * np.sin(13 * th + 2) + 0.004 * np.sin(31 * th)
            + 0.075 * np.exp(-((th - 0.62) / 0.045) ** 2) + 0.050 * np.exp(-((th + 2.2) / 0.05) ** 2)
            + 0.045 * np.exp(-((th - 2.62) / 0.035) ** 2))


def dress():
    step = 0.0040
    low, high = (-0.490, -0.215, 0.215), (0.490, 0.215, 1.770)
    p = grid(low, high, step)
    d = torso_field(p)
    # Shoulders: cloth lying on bone.
    m = [np.abs(p[0]), p[1], p[2]]
    d = union(d, capsule(m, (0.02, -0.024, 1.655), (0.150, -0.014, 1.640), 0.050, 0.052), 0.030)
    for s in SIDES.values():
        d = union(d, sleeve_field(p, s), 0.022)
    d = d + waves(p, 0.11, 61) * 0.0030 + waves(p, 0.035, 62) * 0.0008
    # Hollow skirt, neck hole and collar.
    th = np.arctan2(p[1] / 0.17, p[0] / 0.23)
    inside = np.maximum(torso_field(p) + 0.013, p[2] - 0.78)
    d = subtract(d, inside, 0.003)
    d = np.maximum(d, (hem_height(th) - p[2]) * 0.8)
    hole = capsule(p, (0, -0.030, 1.690), (0, -0.018, 1.86), 0.058, 0.070)
    hole = union(hole, ellipsoid(p, (0, 0.030, 1.690), (0.030, 0.050, 0.036)), 0.018)
    collar = np.maximum(np.maximum(np.abs(hole - 0.002) - 0.0060, d - 0.0045), p[2] - 1.722)
    d = union(np.maximum(d, p[2] - 1.716), collar, 0.005)
    d = subtract(d, hole - 0.001, 0.003)
    v, f = surface(np.broadcast_to(d, [a.size for a in p]), low, step)
    x, y, z = v.T
    fray = waves(v.T, 0.16, 71)
    c = mix(CLOTH, (0.066, 0.058, 0.046), np.clip(0.40 + 0.55 * fray, 0, 1))
    c = c * (1.0 + 0.16 * waves([x * 5, y * 5, z * 0.5], 0.05, 72)[:, None])  # Streaks along the fall.
    edge = np.abs(waves(v.T, 0.23, 73))
    c = mix(c, (0.040, 0.030, 0.020), 0.30 * smooth(0.22, 0.0, edge) * smooth(1.5, 0.6, z))  # Tide marks.
    c = mix(c, (0.034, 0.018, 0.013), 0.90 * smooth(0.62, 0.24, z + 0.09 * waves([x, y, z * 0.35], 0.09, 74)))
    # Old blood: down the chest from the mouth, and soaked through the front of the skirt.
    bib = smooth(0.075, 0.015, np.abs(x + 0.01 * np.sin(z * 30)) + 0.018 * waves([x * 2, y, z * 0.4], 0.05, 75))
    c = mix(c, (0.034, 0.012, 0.009), 0.85 * bib * (y > 0) * smooth(1.16, 1.62, z))
    soak = np.sqrt((x / 0.125) ** 2 + ((z - 0.86) / 0.25) ** 2) + 0.24 * waves([x, y, z * 0.5], 0.08, 76)
    c = mix(c, (0.034, 0.011, 0.008), 0.88 * smooth(1.10, 0.45, soak) * (y > 0))
    cuff = np.min([np.linalg.norm(v - WRIST * (s, 1, 1), axis=1) for s in SIDES.values()], axis=0)
    c = mix(c, (0.040, 0.020, 0.015), 0.8 * smooth(0.11, 0.02, cuff + 0.02 * fray))
    return v, f, c


# ---------------------------------------------------------------------------- skin weights


def spine_weights(z):
    marks = (("hips", 1.08), ("spine", 1.23), ("ribs", 1.40), ("chest", 1.56))
    out, rest = {}, np.ones_like(z)
    for (name, a), (_, b) in zip(marks, marks[1:]):
        t = smooth(a, b, z)
        out[name] = rest * (1 - t)
        rest = rest * t
    out["chest"] = rest
    return out


def dress_weights(v):
    x, y, z = v.T
    w = spine_weights(z)
    low = smooth(1.08, 0.60, z)
    side = smooth(-0.13, 0.13, x)
    hem = 0.38 * smooth(0.95, 0.40, z)
    shin = smooth(0.72, 0.38, z)
    torso = {k: a * (1 - low) for k, a in w.items()}
    torso["hem"] = low * hem
    for name, share in (("R", side), ("L", 1 - side)):
        torso["thigh." + name] = low * (1 - hem) * share * (1 - shin)
        torso["shin." + name] = low * (1 - hem) * share * shin
    body = torso_field(v.T, folds=False)
    for name, s in SIDES.items():
        m = np.array((s, 1, 1))
        a, b, c = SHOULDER * m, ELBOW * m, WRIST * m
        limb = np.minimum(capsule(v.T, a, b, 0.055), capsule(v.T, b, c, 0.055))
        arm = smooth(-0.030, 0.035, body - limb) * smooth(-0.10, 0.22, along(v.T, a, b, False)) * (x * s > 0)
        fore = smooth(-0.16, 0.16, along(v.T, b, c, False) - 0.02)
        torso = {k: q * (1 - arm) for k, q in torso.items()}
        torso["upper_arm." + name] = arm * (1 - fore)
        torso["forearm." + name] = arm * fore
    return torso


def head_weights(v):
    x, y, z = v.T
    up = smooth(1.730, 1.815, z + 0.9 * np.maximum(y - 0.016, 0))
    on_neck = smooth(1.650, 1.705, z)
    jaw = smooth(-0.004, 0.010, HEAD[2] + MOUTH[2] - 0.004 - z) * smooth(0.0, 0.045, y - 0.016)
    jaw = jaw * smooth(1.725, 1.760, z + 0.4 * np.maximum(y - 0.016, 0))
    return {"head": up * (1 - jaw), "jaw": up * jaw, "neck": (1 - up) * on_neck, "chest": (1 - up) * (1 - on_neck)}


def hair_weights(v):
    return {"head": np.ones(len(v))}


def hand_weights(side):
    def weights(v):
        s = np.array((SIDES[side], 1, 1))
        axis = (WRIST - ELBOW) / np.linalg.norm(WRIST - ELBOW)
        t = (v * s - WRIST) @ axis
        fore, tips = smooth(0.012, -0.030, t), smooth(0.080, 0.110, t)
        return {"forearm." + side: fore, "hand." + side: (1 - fore) * (1 - tips), "fingers." + side: tips}
    return weights


def leg_weights(side):
    def weights(v):
        foot = smooth(0.125, 0.065, v[:, 2])
        return {"shin." + side: 1 - foot, "foot." + side: foot}
    return weights


def parts():
    """name -> (vertices, quads, colors, weight function, low-poly triangles, texel density)."""
    head_v, head_f, head_c = head()
    out = {"head": (head_v, head_f, head_c, head_weights, 9000, 2.3),
           "hair": (*hair(head_v, head_f), hair_weights, None, 0.8),
           "dress": (*dress(), dress_weights, 12000, 1.0)}
    for side in SIDES:
        out["hand." + side] = (*hand(side), hand_weights(side), 2600, 1.4)
        out["leg." + side] = (*leg(side), leg_weights(side), 1800, 1.1)
    return out
