"""The idle: feet planted, body swaying from side to side with the head lolling after it.

POSES was measured every third of a second from references/monster/monster.mp4 (4.2 s to 20.5 s),
in video pixels relative to the middle of the feet, positive towards the monster's left.
"""
import numpy as np

from body import ANKLE, BONES, ELBOW, HIP, KNEE, SHOULDER, SIDES, WRIST, smooth

FPS = 30
FRAMES = 500
PIXEL = 2.05 / 520  # Meters per video pixel.
STEP = 0.19         # How far the right foot is dragged outwards halfway through.

POSES = np.array([  # hips x, shoulders x, head tilt (degrees, positive to the monster's right)
    (-12, -9, 18), (-8, 2, 25), (-1, 5, 10), (10, 19, 28), (13, 41, 3), (10, 29, 3), (9, 29, 0),
    (0, 26, 0), (6, 11, 0), (13, 2, 48), (12, -6, 58), (7, -14, 50), (9, -15, 36), (9, -20, 30),
    (13, -5, 25), (22, 24, 15), (29, 47, 5), (29, 57, -3), (28, 63, -8), (18, 64, -9), (20, 66, -5),
    (25, 24, 22), (22, 24, 30), (21, 40, 12), (18, 73, 3), (14, 78, -6), (20, 86, -10), (23, 85, -10),
    (24, 62, -8), (25, 55, -6), (21, 52, -4), (16, 46, -3), (15, 42, -4), (12, 40, 0), (11, 36, 5),
    (8, 14, 10), (8, 9, 11), (7, 0, 23), (4, -7, 35), (-2, -9, 6), (3, -11, 22), (18, 16, 10),
    (26, 36, 6), (23, 48, 5), (21, 47, 8), (24, 60, 2), (24, 58, 0), (12, 32, 2), (6, 21, 5), (2, 14, 8),
], float)
# Head turn in degrees, positive to the monster's right, as (pose index, value).
TURN = ((0, 10), (4, 0), (7, 6), (8, 58), (9, 30), (11, 22), (13, 14), (15, 0), (18, -10), (21, 18), (23, 5),
        (26, -15), (31, -3), (37, 14), (39, 62), (40, 34), (41, 44), (43, 10), (46, -6), (49, 6))
# Bursts of trembling, seen as motion blur in the video: (pose index, strength).
TREMORS = ((4.0, 0.8), (10.5, 0.7), (18.5, 1.0), (24.0, 0.8), (26.5, 0.6), (38.0, 0.7), (44.5, 0.5))


def periodic(values):
    """One value per frame from evenly spaced keys, looping smoothly (Catmull-Rom)."""
    n = len(values)
    u = np.arange(FRAMES) * n / FRAMES
    i, t = u.astype(int), u % 1.0
    p = [values[(i + k) % n] for k in (-1, 0, 1, 2)]
    return 0.5 * (2 * p[1] + (p[2] - p[0]) * t + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * t ** 2
                  + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * t ** 3)


def blur(values, frames):
    """Periodic gaussian smoothing."""
    k = np.fft.rfftfreq(len(values))
    return np.fft.irfft(np.fft.rfft(values) * np.exp(-2 * (np.pi * k * frames) ** 2), len(values))


def turn_curve():
    keys = np.interp(np.arange(len(POSES)), *zip(*TURN), period=None)
    return blur(periodic(keys), 3)


def pendulum(target, rate, damping, push=0.0):
    """Angle of a damped pendulum chasing a looping target, run until it loops too."""
    push = np.broadcast_to(push, target.shape)
    w, dt, sub = 2 * np.pi * rate, 1.0 / FPS, 4
    a, v = target[0], 0.0
    out = np.zeros(FRAMES)
    for lap in range(5):
        for i in range(FRAMES):
            out[i] = a
            for _ in range(sub):
                v += (w * w * (target[i] - a) - 2 * damping * w * v + push[i]) * dt / sub
                a += v * dt / sub
    return out


def rx(a):
    c, s = np.cos(a), np.sin(a)
    return np.array(((1, 0, 0), (0, c, -s), (0, s, c)))


def ry(a):
    c, s = np.cos(a), np.sin(a)
    return np.array(((c, 0, s), (0, 1, 0), (-s, 0, c)))


def rz(a):
    c, s = np.cos(a), np.sin(a)
    return np.array(((c, -s, 0), (s, c, 0), (0, 0, 1)))


def swing(a, b):
    """Smallest rotation taking direction a to direction b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), a.dot(b)
    k = np.array(((0, -v[2], v[1]), (v[2], 0, -v[0]), (-v[1], v[0], 0)))
    return np.eye(3) + k + k @ k / (1.0 + c)


def poses():
    """Yields, per frame, bone name -> (world rotation relative to rest, world head position)."""
    seconds = np.arange(FRAMES) / FPS
    loop = 2 * np.pi * np.arange(FRAMES) / FRAMES
    index = np.arange(FRAMES) * len(POSES) / FRAMES
    foot = STEP * smooth(13.0, 15.2, index) * smooth(41.6, 39.4, index)
    drag = np.maximum(np.exp(-((index - 14.1) / 0.75) ** 2), np.exp(-((index - 40.5) / 0.75) ** 2))
    lean = -blur(periodic(POSES[:, 1]), 4) * PIXEL
    hips = -blur(periodic(POSES[:, 0]), 6) * PIXEL * 0.75 + lean * 0.16 + 0.03 + foot * 0.42
    shoulders = lean * 1.05 + 0.04 + foot * 0.42
    tilt = np.radians(blur(periodic(POSES[:, 2]), 2.5))
    turn = np.radians(turn_curve())
    tremor = sum(s * np.exp(-((index - c) / 1.0) ** 2) for c, s in TREMORS)
    shake = tremor * np.sin(loop * 150) * 0.045
    nod = tremor * np.sin(loop * 117 + 1.0) * 0.035
    breath = np.sin(loop * 5)
    hunch = np.radians(5.0) + np.radians(1.2) * breath + np.radians(3.0) * np.sin(loop * 2 + 0.8)
    droop = np.radians(9.0) + 0.42 * np.abs(tilt) + np.radians(5.0) * np.sin(loop * 3 + 2.0)

    spine_rest = {n: np.array(BONES[n][1], float) for n in BONES}
    lengths = {"spine": 0.18, "ribs": 0.18, "chest": 0.15}
    share = {"spine": 0.45, "ribs": 0.95, "chest": 1.35}
    pelvis = blur((shoulders - hips) / 0.65 * 0.22, 2)
    # Sideways bend that puts the shoulders where the video has them.
    bend = np.zeros(FRAMES)
    for _ in range(12):
        reach = 0.12 * np.sin(pelvis) + sum(lengths[n] * np.sin(pelvis + share[n] * bend) for n in lengths)
        bend += ((shoulders - hips) - reach) / 0.45
    sway = np.gradient(np.gradient(np.concatenate((shoulders[-3:], shoulders, shoulders[:3])), 1 / FPS), 1 / FPS)[3:-3]
    hem_target = blur((hips - foot * 0.5) / 0.94, 1)
    hem = pendulum(hem_target * 0.8, 0.55, 0.22)

    # Arms: hang plumb, swing late, and rest against the dress on the low side.
    lean = pelvis + share["chest"] * bend
    arms = {}
    for side, s in SIDES.items():
        joint_x = hips + 0.12 * np.sin(pelvis) + sum(lengths[n] * np.sin(pelvis + share[n] * bend) for n in lengths) + s * 0.172 * np.cos(lean)
        body_x = hips + s * 0.245 + np.where(s > 0, foot * 0.25, 0)
        rest = np.arctan2(s * (body_x - joint_x), 0.62)
        hang = pendulum(np.radians(4.0) * s * np.ones(FRAMES), 0.62, 0.20, push=-sway * 1.15)
        upper = s * (rest + np.logaddexp(0, (s * hang - rest) * 26) / 26)
        fore = pendulum(upper * 0.55 + hang * 0.45, 1.3, 0.35)
        fore = s * np.maximum(s * fore, rest - np.radians(4))
        palm = pendulum(fore, 1.8, 0.30)
        arms[side] = (blur(upper, 2), blur(fore, 2), blur(palm, 1.5))

    for f in range(FRAMES):
        pose = {"root": (np.eye(3), np.zeros(3))}
        rest = spine_rest
        turn_body = rz(-0.10 * turn[f])
        rot = ry(pelvis[f]) @ rz(-0.04 * turn[f])
        # Sink just enough for both feet to reach the floor.
        feet = {side: ANKLE * (s, 1, 1) + ((foot[f], 0.0, 0.012 * drag[f]) if side == "R" else (0, 0, 0)) for side, s in SIDES.items()}
        reach = np.linalg.norm(HIP - KNEE) + np.linalg.norm(KNEE - ANKLE) - 0.0012
        z = 1.02 - 0.004 * (1 + breath[f] * 0.5)
        for side, s in SIDES.items():
            joint = rot @ (HIP * (s, 1, 1) - rest["hips"])
            flat = (hips[f] + joint[0] - feet[side][0]) ** 2 + (joint[1] - feet[side][1]) ** 2
            z = min(z, feet[side][2] + np.sqrt(reach ** 2 - flat) - joint[2])
        pose["hips"] = (rot, np.array((hips[f], 0.0, z)))

        def child(name, rotation):
            parent = BONES[name][0]
            r, at = pose[parent]
            pose[name] = (rotation, at + r @ (rest[name] - rest[parent]))

        for i, name in enumerate(lengths):
            child(name, ry(pelvis[f] + share[name] * bend[f]) @ rx(-hunch[f] * (0.6, 1.3, 1.8)[i]) @ (turn_body if i == 2 else np.eye(3)))
        low = lean[f]
        child("neck", ry(low * 0.45 + tilt[f] * 0.55) @ rz(-0.35 * turn[f]) @ rx(-hunch[f] * 1.3 - droop[f] * 0.35))
        skull = ry(tilt[f] + shake[f] * 0.6) @ rz(-turn[f] + shake[f]) @ rx(-droop[f] - nod[f])
        child("head", skull)
        gape = np.radians(2.0 + 3.0 * np.sin(loop[f] * 4 + 1.0) + 40.0 * tremor[f] * 0.12 * (1 + np.sin(loop[f] * 90)))
        child("jaw", skull @ rx(-gape))
        child("hem", ry(hem[f]) @ rx(np.radians(1.2) * np.sin(loop[f] * 4)))

        for side, s in SIDES.items():
            m = np.array((s, 1, 1))
            upper, fore, palm = (a[f] for a in arms[side])
            late = 0.03 * np.sin(loop[f] * 3 + s)
            aim = np.array((np.sin(upper), 0.02 + late, -np.cos(upper)))
            child("upper_arm." + side, swing((ELBOW - SHOULDER) * m, aim))
            aim = np.array((np.sin(fore), 0.20 + late, -np.cos(fore)))
            child("forearm." + side, swing((WRIST - ELBOW) * m, aim))
            aim = np.array((np.sin(palm), 0.10 + late * 1.5, -np.cos(palm)))
            wrist = swing((WRIST - ELBOW) * m, aim)
            child("hand." + side, wrist)
            curl = 0.10 + 0.07 * np.sin(loop[f] * 7 + 2 * s) + 0.16 * tremor[f] * (1 + np.sin(loop[f] * 66 + s))
            across = np.array((s * 1.0, 0.35, 0.0)) / np.hypot(1.0, 0.35)
            k = np.array(((0, -across[2], across[1]), (across[2], 0, -across[0]), (-across[1], across[0], 0)))
            child("fingers." + side, wrist @ (np.eye(3) + np.sin(s * curl) * k + (1 - np.cos(curl)) * k @ k))
            # Leg: two bones reaching for the planted ankle, knee forward.
            joint = pose["hips"][1] + rot @ (HIP * m - rest["hips"])
            to = feet[side] - joint
            a, b, c = np.linalg.norm(HIP - KNEE), np.linalg.norm(KNEE - ANKLE), np.linalg.norm(to)
            along = (a * a - b * b + c * c) / (2 * c)
            out = np.sqrt(max(a * a - along * along, 0.0))
            fwd = np.array((0.08 * s, 1.0, 0.0))
            fwd -= to * fwd.dot(to) / (c * c)
            knee = joint + to / c * along + fwd / np.linalg.norm(fwd) * out
            pose["thigh." + side] = (swing((KNEE - HIP) * m, knee - joint), joint)
            pose["shin." + side] = (swing((ANKLE - KNEE) * m, feet[side] - knee), knee)
            lift = rx(-0.16 * drag[f]) if side == "R" else np.eye(3)
            pose["foot." + side] = (lift, feet[side])
        yield pose
