"""The lower wing: ten connected areas modelled after the images in references/.

    hall_doors -> bathroom (hatch) -> stairwell -> 1 ladder -> 2 bedroom -> 3 stop -> 4 mural
    -> 5 clouds -> 6 balloons -> 7 dip -> 8 sky -> hall_lobby

Built by build_halls.py. Floors step down from the original level (FLOOR) to DEEP, climb back
to UPPER through the ladder, fall to DEEP again at the dip and return to FLOOR up the sky stairs.
Ladder climb zones and balloons are Godot nodes in scenes/levels/lower_wing.tscn.
"""
import math

from hall_kit import FLOOR, NEUTRAL, E, Frame, Hall, N, S, W, Wall

LANDING = FLOOR - 2.5
DEEP = LANDING - 2.16
UPPER = DEEP + 3.0
DOOR = 2.05  # Doorway height.
CRAWL = 1.25  # Height of the crawl tunnel: crouching players only.
SKY_EYE = (-49.5, DEEP + 3.4, -18.6)  # The panorama is projected from the middle of the room.

GLOW = (1.0, 0.72, 0.42)

MATERIALS = {
    "lamp_neutral": dict(color=NEUTRAL, emission=46.0, cutoff=(0.12, 0.60)),
    "lamp_bright": dict(color=NEUTRAL, emission=95.0, cutoff=(0.12, 0.60)),
    # Bathroom
    "bath_wall": dict(color=(0.60, 0.59, 0.52), mottling=0.14, noise_scale=1.1),
    "bath_floor": dict(color=(1.0, 1.0, 1.0), image="dirty_vinyl", size=(3.0, 3.0)),
    "oak": dict(color=(0.42, 0.18, 0.055), mottling=0.45, noise_scale=7.0, stretch=(1.0, 0.12, 1.0)),
    "oak_dark": dict(color=(0.16, 0.055, 0.02), mottling=0.35, noise_scale=6.0),
    "raw_wood": dict(color=(0.40, 0.28, 0.14), mottling=0.45, noise_scale=9.0, stretch=(1.0, 0.15, 1.0)),
    "counter": dict(color=(0.62, 0.57, 0.45), mottling=0.08, noise_scale=8.0),
    "porcelain": dict(color=(0.78, 0.77, 0.70)),
    "mirror": dict(color=(0.20, 0.21, 0.18), mottling=0.55, noise_scale=1.6),
    "metal_dark": dict(color=(0.10, 0.10, 0.08), mottling=0.25, noise_scale=6.0),
    "chrome": dict(color=(0.33, 0.33, 0.31)),
    "plate": dict(color=(0.60, 0.56, 0.44)),
    # Stairwell
    "stair_paper": dict(color=(1.0, 1.0, 1.0), image="stained_paper", size=(2.4, 2.4)),
    "stair_ceiling": dict(color=(1.0, 0.92, 0.85), mottling=0.5, noise_scale=2.2, image="ceiling_planks",
                          size=(1.3, 1.3)),
    "stair_wood": dict(color=(0.58, 0.21, 0.055), mottling=0.45, noise_scale=5.0, stretch=(0.25, 1.0, 1.0)),
    "stair_worn": dict(color=(0.70, 0.29, 0.085), mottling=0.5, noise_scale=9.0),
    # Bedroom
    "cream": dict(color=(0.70, 0.60, 0.40), mottling=0.12, noise_scale=1.0),
    "cream_ceiling": dict(color=(0.60, 0.52, 0.36), mottling=0.12, noise_scale=1.4),
    "green_carpet": dict(color=(1.0, 1.0, 1.0), image="green_carpet", size=(1.6, 1.6)),
    "quilt": dict(color=(1.0, 1.0, 1.0), image="quilt", size=(0.95, 0.95)),
    "gilt": dict(color=(0.72, 0.47, 0.13)),
    "petal": dict(color=(0.85, 0.72, 0.48)),
    "petal_glow": dict(color=(1.0, 0.70, 0.36), emission=0.95),
    "dome_glow": dict(color=NEUTRAL, emission=1.0),
    # Stop room
    "peach": dict(color=(0.80, 0.52, 0.25), mottling=0.12, noise_scale=0.9),
    "sand": dict(color=(0.46, 0.355, 0.22), mottling=0.22, noise_scale=1.5),
    "tile_ceiling": dict(color=(0.74, 0.69, 0.56), mottling=0.06, noise_scale=2.0, tiles=True),
    "sign_red": dict(color=(0.62, 0.025, 0.03), mottling=0.15, noise_scale=6.0),
    "sign_white": dict(color=(0.80, 0.78, 0.70)),
    "galvanized": dict(color=(0.36, 0.36, 0.33), mottling=0.2, noise_scale=6.0),
    # Mural corridor
    "mural_north": dict(color=(1.0, 1.0, 1.0), image="mural_north", size=(21.1, 2.6),
                        origin=(-29.3, UPPER, 0.0)),
    "mural_south": dict(color=(1.0, 1.0, 1.0), image="mural_south", size=(21.1, 2.6),
                        origin=(-29.3, UPPER, 0.0)),
    "teal_ceiling": dict(color=(0.42, 0.62, 0.62), mottling=0.06, noise_scale=2.0, tiles=True),
    "linoleum": dict(color=(1.0, 1.0, 1.0), image="linoleum", size=(0.61, 0.61), mottling=0.12),
    "rubber": dict(color=(0.022, 0.024, 0.022)),
    # Cloud room
    "cloud_paper": dict(color=(1.0, 1.0, 1.0), image="cloud_wallpaper", size=(1.16, 1.0),
                        origin=(-31.65, UPPER, -27.95)),
    "popcorn": dict(color=(0.52, 0.49, 0.42), mottling=0.30, noise_scale=26.0),
    "olive_carpet": dict(color=(0.30, 0.27, 0.075), mottling=0.22, noise_scale=3.0),
    "linen": dict(color=(0.62, 0.55, 0.42), mottling=0.10, noise_scale=5.0),
    "upholstery": dict(color=(0.21, 0.18, 0.11), mottling=0.25, noise_scale=30.0),
    "shade": dict(color=(0.74, 0.70, 0.60)),
    # Balloon hallway
    "ochre": dict(color=(0.60, 0.33, 0.035), mottling=0.15, noise_scale=1.0),
    "trim": dict(color=(0.66, 0.63, 0.55)),
    "hardwood": dict(color=(2.2, 2.1, 2.0), image="dark_planks", size=(1.1, 1.1)),
    # Dip room (lit by the original level's bluer lamps)
    "chevron_wall": dict(color=(0.93, 0.80, 0.26), mottling=0.12, noise_scale=0.8, image="chevrons",
                         size=(0.30, 0.30)),
    "sign_yellow": dict(color=(1.0, 0.62, 0.02), mottling=0.12, noise_scale=6.0),
    "sign_green": dict(color=(0.05, 0.11, 0.035)),
    # Sky room
    "sky": dict(color=(1.0, 1.0, 1.0), image="sky_panorama", eye=SKY_EYE, emission=1.0),
    "sky_lit": dict(color=(1.0, 1.0, 1.0), image="sky_panorama", eye=SKY_EYE, emission=1.22),
    "sky_edge": dict(color=(0.93, 0.95, 1.0), emission=1.0),
    "void": dict(color=(0.004, 0.004, 0.005)),
}


def pierced_wall(h, a, b, normal, y0, y1, hole, mat, base=True):
    """Wall with one hole that does not reach the floor: (t0, t1, bottom, top)."""
    w = Wall(a, b, normal)
    t0, t1, bottom, top = hole
    h.wall(a, w.at(t0, 0)[::2], normal, y0, y1, mat=mat, base=base)
    h.wall(w.at(t1, 0)[::2], b, normal, y0, y1, mat=mat, base=base)
    h.wall(w.at(t0, 0)[::2], w.at(t1, 0)[::2], normal, y0, bottom, mat=mat, base=base)
    h.wall(w.at(t0, 0)[::2], w.at(t1, 0)[::2], normal, top, y1, mat=mat, base=False)
    return w


def plate(h, w, t, y, slots=2, mat="plate", dark="dark"):
    """Outlet or switch plate."""
    h.box_in(w, t - 0.038, t + 0.038, y - 0.06, y + 0.06, 0, 0.007, mat, skip="b")
    for i in range(slots):
        c = y + (i - (slots - 1) / 2) * 0.05
        h.box_in(w, t - 0.013, t + 0.013, c - 0.012, c + 0.012, 0.007, 0.009, dark, skip="b")


def lower_bathroom():
    """Abandoned bathroom with an open hatch in the floor."""
    h = Hall("lower_bathroom", (11.6, 15.0), (-13.6, -9.62), FLOOR + 2.45)
    hx0, hx1, hz0, hz1 = 13.0, 14.0, -12.1, -11.1
    for r in ((h.x0, hx0, h.z0, h.z1), (hx1, h.x1, h.z0, h.z1), (hx0, hx1, h.z0, hz0), (hx0, hx1, hz1, h.z1)):
        h.floor(*r, mat="bath_floor")
    h.ceil(h.x0, h.x1, h.z0, h.z1, mat="bath_wall")
    north = h.wall((h.x0, h.z0), (h.x1, h.z0), S, mat="bath_wall", trim="oak_dark")
    west = h.wall((h.x0, h.z0), (h.x0, h.z1), E, mat="bath_wall", trim="oak_dark")
    h.wall((h.x1, h.z0), (h.x1, h.z1), W, mat="bath_wall", trim="oak_dark")
    door = (13.4 - 0.46 - h.x0, 13.4 + 0.46 - h.x0, FLOOR + 2.08)
    south = h.wall((h.x0, h.z1), (h.x1, h.z1), N, mat="bath_wall", trim="oak_dark", openings=[door])
    h.casing(south, *door, mat="oak")
    # Door leaf, folded flat against the wall so it does not fence off the hatch.
    h.box(11.98, 12.86, FLOOR + 0.01, FLOOR + 2.06, -9.72, -9.68, "oak", solid=True)
    h.lathe(Frame((12.06, FLOOR + 0.98, -9.72), pitch=-90), [(0.028, 0.0), (0.026, 0.008), (0.011, 0.012), (0.011, 0.03),
                                                             (0.027, 0.042), (0.027, 0.058), (0.0, 0.066)], "brass", 16)

    # Hatch: lined with rough lumber, the ladder rails sticking out of it.
    under = FLOOR - 0.30
    for a, b, n in (((hx0, hz0), (hx1, hz0), S), ((hx0, hz1), (hx1, hz1), N),
                    ((hx0, hz0), (hx0, hz1), E), ((hx1, hz0), (hx1, hz1), W)):
        h.wall(a, b, n, under, FLOOR, mat="raw_wood", base=False)
    for x0, x1, z0, z1 in ((hx0 - .05, hx1 + .05, hz0 - .05, hz0), (hx0 - .05, hx1 + .05, hz1, hz1 + .05),
                           (hx0 - .05, hx0, hz0, hz1), (hx1, hx1 + .05, hz0, hz1)):
        h.box(x0, x1, FLOOR, FLOOR + 0.014, z0, z1, "raw_wood", skip="d")
    # Hatch lid leaning against the east wall.
    lid = Frame((14.60, FLOOR, -11.35), yaw=-90, pitch=-17)
    h.box_in(lid, -0.50, 0.50, 0.0, 1.05, -0.02, 0.02, "counter", solid=True)
    for t0, t1, y0, y1 in ((-0.50, -0.45, 0, 1.05), (0.45, 0.50, 0, 1.05), (-0.45, 0.45, 0, 0.05),
                           (-0.45, 0.45, 1.0, 1.05)):
        h.box_in(lid, t0, t1, y0, y1, -0.024, 0.026, "oak_dark")
    h.box_in(lid, -0.09, 0.09, 0.82, 0.86, 0.02, 0.023, "dark", skip="b")

    # Vanity.
    v0, v1, top = 0.35, 1.75, FLOOR + 0.80
    h.box_in(north, v0, v1, FLOOR + 0.09, top - 0.04, 0, 0.50, "oak", solid=True, skip="bu")
    h.box_in(north, v0 + 0.03, v1 - 0.03, FLOOR, FLOOR + 0.09, 0, 0.44, "oak_dark", skip="bu")
    h.box_in(north, v0 - 0.03, v1 + 0.03, top - 0.04, top, 0, 0.55, "counter", solid=True, skip="b")
    h.box_in(north, v0 - 0.03, v1 + 0.03, top, top + 0.10, 0, 0.025, "counter", skip="b")
    third = (v1 - v0) / 3
    for i in range(3):
        a, b = v0 + third * i + 0.025, v0 + third * (i + 1) - 0.025
        h.box_in(north, a, b, FLOOR + 0.60, FLOOR + 0.73, 0.50, 0.518, "oak", skip="b")
        h.box_in(north, a, b, FLOOR + 0.13, FLOOR + 0.57, 0.50, 0.518, "oak", skip="b")
        h.box_in(north, a + 0.055, b - 0.055, FLOOR + 0.185, FLOOR + 0.515, 0.518, 0.522, "oak_dark", skip="b")
        h.box_in(north, a + 0.065, b - 0.065, FLOOR + 0.195, FLOOR + 0.505, 0.522, 0.528, "oak", skip="b")
    basin = Frame(north.at((v0 + v1) / 2, top, 0.29))
    h.lathe(basin, [(0.235, 0.0), (0.228, 0.010), (0.20, 0.008), (0.17, 0.004), (0.0, 0.002)],
            "porcelain", 28, squash=(1.0, 0.72))
    h.lathe(basin, [(0.165, 0.0045), (0.10, 0.0042), (0.0, 0.004)], "plate", 24, squash=(1.0, 0.72))
    h.lathe(basin, [(0.02, 0.006), (0.0, 0.007)], "dark", 12)
    c = (v0 + v1) / 2
    h.tube(north.at(c - 0.07, top + 0.02, 0.08), north.at(c + 0.07, top + 0.02, 0.08), 0.018, "chrome", 10, True)
    h.tube(north.at(c, top + 0.02, 0.08), north.at(c, top + 0.09, 0.10), 0.013, "chrome", 10)
    h.tube(north.at(c, top + 0.09, 0.09), north.at(c, top + 0.075, 0.20), 0.011, "chrome", 10, True)
    for s in (-0.07, 0.07):
        h.tube(north.at(c + s, top + 0.02, 0.08), north.at(c + s, top + 0.06, 0.08), 0.016, "chrome", 10, True)
    # Toilet roll on the side of the vanity.
    h.tube(north.at(v1, FLOOR + 0.60, 0.36), north.at(v1 + 0.10, FLOOR + 0.60, 0.36), 0.052, "porcelain", 16, True)

    # Three-door mirror cabinet and the dead light bar over it.
    m0, m1, y0, y1 = 0.42, 1.52, FLOOR + 1.22, FLOOR + 1.95
    h.box_in(north, m0, m1, y0, y1, 0, 0.11, "oak", skip="b")
    for i in range(3):
        a, b = m0 + (m1 - m0) * i / 3, m0 + (m1 - m0) * (i + 1) / 3
        h.box_in(north, a + (0.035 if i == 0 else 0.006), b - (0.035 if i == 2 else 0.006), y0 + 0.045,
                 y1 - 0.045, 0.11, 0.114, "mirror", skip="b")
    h.box_in(north, m0 - 0.02, m1 + 0.02, FLOOR + 2.07, FLOOR + 2.20, 0, 0.06, "oak_dark", skip="b")
    for i in range(4):
        t = m0 + 0.16 + (m1 - m0 - 0.32) * i / 3
        h.tube(north.at(t, FLOOR + 2.135, 0.06), north.at(t, FLOOR + 2.135, 0.09), 0.032, "dark", 12, True)
    plate(h, north, 1.98, FLOOR + 1.18)

    # Toilet.
    t = 2.78
    pan = Frame(north.at(t, FLOOR, 0.42))
    h.lathe(pan, [(0.125, 0.0), (0.118, 0.05), (0.10, 0.16), (0.115, 0.24), (0.165, 0.33), (0.185, 0.385),
                  (0.192, 0.39), (0.192, 0.415), (0.182, 0.42), (0.135, 0.418), (0.125, 0.40), (0.10, 0.30),
                  (0.0, 0.26)], "porcelain", 28, squash=(1.0, 1.28))
    h.lathe(pan, [(0.095, 0.292), (0.0, 0.290)], "dark", 20, squash=(1.0, 1.28))
    h.cushion(Frame(north.at(t, 0, 0.0)), (0, FLOOR + 0.58, 0.11), (0.44, 0.34, 0.18), 0.03, "porcelain")
    h.cushion(Frame(north.at(t, 0, 0.0)), (0, FLOOR + 0.765, 0.11), (0.47, 0.035, 0.20), 0.012, "porcelain")
    lid = Frame(north.at(t, FLOOR + 0.63, 0.235), pitch=-12 + 90)
    h.lathe(lid, [(0.0, -0.01), (0.18, -0.01), (0.19, 0.0), (0.18, 0.012), (0.0, 0.014)][::1], "porcelain",
            28, squash=(1.0, 1.22))
    h.box_in(north, t - 0.24, t + 0.24, FLOOR, FLOOR + 0.80, 0, 0.66, None, solid=True, skip="bd")

    # Towel bar on the west wall.
    for z in (0.72, 1.24):
        h.box_in(west, z - 0.03, z + 0.03, FLOOR + 1.22, FLOOR + 1.32, 0, 0.075, "oak_dark", skip="b")
    h.tube(west.at(0.72, FLOOR + 1.27, 0.055), west.at(1.24, FLOOR + 1.27, 0.055), 0.011, "oak_dark", 10)
    # Light falls in from the doorway side, leaving the ceiling and corners dark.
    h.light(13.6, FLOOR + 1.55, -10.3, 62.0, radius=0.25)
    return h


def lower_stairwell():
    """Ladder shaft under the hatch, then a cramped wooden staircase turning at the bottom."""
    h = Hall("lower_stairwell", (12.95, 14.05), (-16.45, -11.05), DEEP + 2.2, origin_y=DEEP)
    head, top_z, foot_z = FLOOR - 0.30, -12.2, -15.32
    risers = 12
    rise, run = (LANDING - DEEP) / risers, (top_z - foot_z) / risers
    slope = (LANDING - DEEP) / (top_z - foot_z)
    h.floor(h.x0, h.x1, top_z, h.z1, y=LANDING, mat="stair_wood")
    h.floor(h.x0, h.x1, h.z0, foot_z + run, y=DEEP, mat="stair_wood")
    h.stairs(Frame((h.x0, LANDING, top_z), yaw=90), risers, rise, run, h.x1 - h.x0,
             "stair_wood", "stair_wood", "stair_worn")

    def side(x, n, mat, lower, upper, d=0.0, solid=False):
        """Wall band following landing, slope and foot; lower and upper map floor height to y."""
        profile = [(h.z1, LANDING), (top_z, LANDING), (foot_z, DEEP), (h.z0, DEEP)]
        for (za, ya), (zb, yb) in zip(profile, profile[1:]):
            h.poly([(x + n * d, lower(ya), za), (x + n * d, lower(yb), zb),
                    (x + n * d, upper(yb), zb), (x + n * d, upper(ya), za)], (n, 0, 0), mat, solid)

    lift = head - LANDING  # Headroom, constant along the slope.
    side(h.x1, -1, "stair_paper", lambda y: y - 0.2, lambda y: y + lift, solid=True)
    # The west wall stops at the doorway in the foot of the stairs.
    w = h.wall((h.x0, foot_z), (h.x0, h.z0), E, DEEP, DEEP + lift, mat="stair_paper", base=False,
               openings=[(0.0, 1.0, DEEP + DOOR)])
    h.portal(w, 0.0, 1.0, DEEP + DOOR, 0.25, floor_mat="stair_wood", jamb_mat="oak_dark", floor=DEEP)
    for (za, ya), (zb, yb) in (((h.z1, LANDING), (top_z, LANDING)), ((top_z, LANDING), (foot_z, DEEP))):
        h.poly([(h.x0, ya - 0.2, za), (h.x0, yb - 0.2, zb), (h.x0, yb + lift, zb), (h.x0, ya + lift, za)],
               (1, 0, 0), "stair_paper", True)
        x = h.x0 + 0.014
        h.poly([(x, ya - 0.2, za), (x, yb - 0.2, zb), (x, yb + 0.17, zb), (x, ya + 0.17, za)],
               (1, 0, 0), "oak_dark")
        h.poly([(h.x0, ya + 0.17, za), (h.x0, yb + 0.17, zb), (x, yb + 0.17, zb), (x, ya + 0.17, za)],
               (0, 1, 0), "oak_dark")
    side(h.x1, -1, "oak_dark", lambda y: y - 0.2, lambda y: y + 0.17, 0.014)
    h.wall((h.x0, h.z1), (h.x1, h.z1), N, LANDING, head, mat="stair_paper", trim="oak_dark")
    back = h.wall((h.x0, h.z0), (h.x1, h.z0), S, DEEP, DEEP + lift, mat="stair_paper", base=False)
    h.box_in(back, 0, 1.1, DEEP, DEEP + 0.72, 0, 0.015, "stair_wood", skip="bd")
    h.box_in(back, 0, 1.1, DEEP + 0.72, DEEP + 0.77, 0, 0.03, "oak_dark", skip="b")
    # Plank ceiling: ring around the hatch, then parallel to the stairs.
    for r in ((h.x0, 13.0, -12.1, h.z1), (14.0, h.x1, -12.1, h.z1), (13.0, 14.0, -11.1, h.z1),
              (h.x0, h.x1, top_z, -12.1)):
        h.ceil(*r, y=head, mat="stair_ceiling")
    h.poly([(h.x0, head, top_z), (h.x1, head, top_z), (h.x1, DEEP + lift, foot_z), (h.x0, DEEP + lift, foot_z)],
           (0, -1, 0), "stair_ceiling", True)
    h.ceil(h.x0, h.x1, h.z0, foot_z, y=DEEP + lift, mat="stair_ceiling")
    # Handrail on the east wall with a painted board under it.
    for y0, y1, d, mat in ((0.80, 0.88, 0.012, "trim"),):
        h.poly([(h.x1 - d, LANDING + y0, top_z), (h.x1 - d, DEEP + y0, foot_z), (h.x1 - d, DEEP + y1, foot_z),
                (h.x1 - d, LANDING + y1, top_z)], (-1, 0, 0), mat)
    h.tube((h.x1 - 0.05, LANDING + 0.93, top_z + 0.1), (h.x1 - 0.05, DEEP + 0.93, foot_z), 0.022, "oak_dark", 10, True)
    # Ladder from the landing up through the hatch.
    h.ladder((13.10, LANDING, -11.6), (13.03, FLOOR + 0.62, -11.6), (0, 0, 1), 0.46, "raw_wood", 0.028)
    for y, z, energy in ((head - 0.75, -11.75, 26.0), (head - 1.25, -13.0, 22.0), (DEEP + 1.75, -15.75, 20.0)):
        h.light(13.5, y, z, energy, GLOW, 0.12)
    return h


def lower_ladder():
    """Reference 1: tall empty hall; the only way on is a ladder to a square hole in the wall."""
    h = Hall("lower_ladder", (3.2, 12.7), (-23.9, -15.4), DEEP + 5.2, origin_y=DEEP)
    h.floor(h.x0, h.x1, h.z0, h.z1, y=DEEP)
    h.ceil(h.x0, h.x1, h.z0, h.z1)
    h.wall((h.x0, h.z0), (h.x1, h.z0), S, DEEP)
    h.wall((h.x0, h.z1), (h.x1, h.z1), N, DEEP)
    h.wall((h.x1, h.z0), (h.x1, h.z1), W, DEEP, openings=[(-16.32 - h.z0, -15.42 - h.z0, DEEP + DOOR)])
    w = pierced_wall(h, (h.x0, h.z0), (h.x0, h.z1), E, DEEP, h.ceiling,
                     (-20.25 - h.z0, -19.0 - h.z0, UPPER, UPPER + CRAWL), "wall")
    h.portal(w, -20.25 - h.z0, -19.0 - h.z0, UPPER + CRAWL, 3.4, floor_mat="wall", floor=UPPER)
    h.ladder((h.x0 + 0.42, DEEP, -19.62), (h.x0 + 0.04, UPPER + 0.26, -19.62), (0, 0, 1), 0.44,
             "metal_dark", 0.018, 0.31, 0.36)
    h.lamp(9.3, -18.0)
    h.lamp(5.7, -22.3)
    h.lamp(10.7, -22.3, False)
    h.vent(6.2, -17.0)
    return h


def lower_bedroom():
    """Reference 2: attic bedroom under a sloped ceiling."""
    h = Hall("lower_bedroom", (-5.0, -0.2), (-21.7, -18.7), UPPER + 2.4, origin_y=UPPER)
    knee, bend = UPPER + 1.25, -3.3
    h.floor(h.x0, h.x1, h.z0, h.z1, y=UPPER, mat="green_carpet")
    h.ceil(bend, h.x1, h.z0, h.z1, mat="cream_ceiling")
    h.poly([(h.x0, knee, h.z0), (h.x0, knee, h.z1), (bend, h.ceiling, h.z1), (bend, h.ceiling, h.z0)],
           (0.5, -1, 0), "cream_ceiling", True)
    h.wall((h.x0, h.z0), (h.x0, h.z1), E, UPPER, knee, mat="cream", trim="oak")
    hole = (-20.25 - h.z0, -19.0 - h.z0, UPPER + CRAWL)
    east = h.wall((h.x1, h.z0), (h.x1, h.z1), W, UPPER, mat="cream", trim="oak", openings=[hole])
    h.casing(east, *hole, mat="oak", floor=UPPER)
    door = (-1.9 - bend, -1.0 - bend, UPPER + DOOR)
    north = h.wall((bend, h.z0), (h.x1, h.z0), S, UPPER, mat="cream", trim="oak", openings=[door])
    h.casing(north, *door, mat="oak", floor=UPPER)
    h.portal(north, *door, 0.2, floor_mat="green_carpet", jamb_mat="oak", floor=UPPER)
    south = h.wall((bend, h.z1), (h.x1, h.z1), N, UPPER, mat="cream", trim="oak")
    for z, nz in ((h.z0, 1), (h.z1, -1)):  # Side walls under the slope.
        h.poly([(h.x0, UPPER, z), (bend, UPPER, z), (bend, h.ceiling, z), (h.x0, knee, z)], (0, 0, nz), "cream", True)
        h.box_in(Wall((h.x0, z), (bend, z), (0, nz)), 0, bend - h.x0, UPPER, UPPER + 0.07, 0, 0.012, "oak", skip="bd")
    plate(h, north, 0.55, UPPER + 1.15, 1)
    plate(h, north, 0.75, UPPER + 0.35)
    # Bed, made up with a floral quilt that hangs to the floor.
    at = Frame((0, UPPER, 0))
    h.cushion(at, (-3.93, 0.26, -19.45), (2.06, 0.56, 1.42), 0.09, "quilt", 4)
    h.cushion(at, (-4.55, 0.56, -19.45), (0.55, 0.16, 1.15), 0.075, "quilt", 4)
    h.box(-4.96, -2.90, UPPER, UPPER + 0.54, -20.16, -18.74, None, solid=True, skip="d")
    # Chandelier with glass flowers.
    c = Frame((-2.35, h.ceiling, -20.45))
    h.lathe(c, [(0.0, -0.05), (0.05, -0.045), (0.07, -0.02), (0.075, 0.0)], "gilt", 20)
    h.tube(c.at(0, -0.04), c.at(0, -0.50), 0.010, "gilt", 8)
    for k in range(6):
        a = math.radians(60 * k + 15)
        d = (math.cos(a), math.sin(a))
        ribs = [(0.03, -0.24), (0.10, -0.28), (0.125, -0.36), (0.10, -0.44), (0.02, -0.49)]
        for (r0, y0), (r1, y1) in zip(ribs, ribs[1:]):
            h.tube(c.at(d[0] * r0, y0, d[1] * r0), c.at(d[0] * r1, y1, d[1] * r1), 0.006, "gilt", 6)
        a += math.radians(30)
        d = (math.cos(a), math.sin(a))
        h.tube(c.at(0, -0.20, 0), c.at(d[0] * 0.17, -0.15, d[1] * 0.17), 0.008, "gilt", 8)
        flower = Frame(c.at(d[0] * 0.20, -0.17, d[1] * 0.20), yaw=-math.degrees(a) + 90, pitch=38)
        h.lathe(flower, [(0.125, -0.085), (0.095, -0.045), (0.055, -0.005), (0.018, 0.025)], "petal", 30,
                ripple=(5, 0.13))
        h.lathe(flower, [(0.016, 0.02), (0.052, -0.012), (0.090, -0.052), (0.12, -0.088)][::1], "petal_glow", 30,
                ripple=(5, 0.13))
    h.lathe(c, [(0.0, -0.545), (0.02, -0.53), (0.035, -0.50), (0.015, -0.48)], "gilt", 14)
    h.light(-2.35, h.ceiling - 0.62, -20.45, 58.0, (1.0, 0.74, 0.50), 0.12)
    h.light(-1.1, UPPER + 1.5, -21.2, 22.0, NEUTRAL, 0.3)
    return h


def lower_stop():
    """Reference 3: lit room opening onto a dark one with a reversed stop sign in it."""
    h = Hall("lower_stop", (-8.0, 2.9), (-34.5, -21.9), UPPER + 2.6, origin_y=UPPER)
    split0, split1, dark_top = -27.15, -26.8, UPPER + 2.95
    ox0, ox1, head = -5.6, -0.3, UPPER + 2.15
    h.floor(h.x0, h.x1, h.z0, h.z1, y=UPPER, mat="sand")
    h.ceil(h.x0, h.x1, split1, h.z1, mat="tile_ceiling")
    h.ceil(h.x0, h.x1, h.z0, split0, y=dark_top, mat="peach")
    kw = dict(mat="peach", trim="peach")
    for x, n in ((h.x1, W), (h.x0, E)):
        h.wall((x, split1), (x, h.z1), n, UPPER, **kw)
    h.wall((h.x1, h.z0), (h.x1, split0), W, UPPER, dark_top, **kw)
    h.wall((h.x0, h.z0), (h.x0, split0), E, UPPER, dark_top, **kw,
           openings=[(-34.15 - h.z0, -32.65 - h.z0, UPPER + 2.2)])
    door = (-1.9 - h.x0, -1.0 - h.x0, UPPER + DOOR)
    south = h.wall((h.x0, h.z1), (h.x1, h.z1), N, UPPER, openings=[door], **kw)
    h.casing(south, *door, mat="oak", floor=UPPER)
    back = h.wall((h.x0, h.z0), (h.x1, h.z0), S, UPPER, dark_top, **kw)
    opening = [(ox0 - h.x0, ox1 - h.x0, head)]
    front = h.wall((h.x0, split1), (h.x1, split1), S, UPPER, openings=opening, **kw)
    h.wall((h.x0, split0), (h.x1, split0), N, UPPER, dark_top, openings=opening, **kw)
    h.portal(front, *opening[0], split1 - split0, floor_mat="sand", jamb_mat="peach", floor=UPPER)
    # Panel joints and a small black recess in the far wall.
    for x in (-5.2, -3.4, -1.0, 1.0):
        h.box_in(back, x - h.x0 - 0.012, x - h.x0 + 0.012, UPPER + 0.07, dark_top, 0, 0.006, "sand", skip="bud")
    h.box_in(back, -2.15 - h.x0, -1.55 - h.x0, UPPER + 0.02, UPPER + 0.50, 0, 0.01, "dark", skip="b")
    # Low partitions.
    for x0, x1, z, top in ((h.x0, -3.9, -30.3, 1.22), (-7.2, -5.0, -29.2, 0.62)):
        h.box(x0, x1, UPPER, UPPER + top, z - 0.14, z + 0.14, "peach", solid=True, skip="d")
        h.box(x0, x1 + 0.03, UPPER + top, UPPER + top + 0.035, z - 0.17, z + 0.17, "oak", solid=True, skip="d")
    # Stop sign, lettered in reverse.
    sign = Frame((-2.55, UPPER, -28.7), yaw=4, roll=1.5)
    h.tube(sign.at(0, 0, -0.035), sign.at(0, 2.02, -0.035), 0.026, "galvanized", 10, True)
    h.lathe(sign, [(0.10, 0.0), (0.09, 0.02), (0.0, 0.025)], "galvanized", 16)

    def octagon(radius):
        return [(radius * math.cos(math.radians(22.5 + 45 * i)), 1.72 + radius * math.sin(math.radians(22.5 + 45 * i)))
                for i in range(8)]

    for radius, d, mat in ((0.36, 0.0, "sign_white"), (0.335, 0.002, "sign_red")):
        h.poly([sign.at(x, y, d) for x, y in octagon(radius)], sign.dir(0, 0, 1), mat)
    h.poly([sign.at(x, y, -0.004) for x, y in octagon(0.36)], sign.dir(0, 0, -1), "galvanized")
    h.text("STOP", sign, 0, 1.62, 0.004, 0.27, "sign_white", mirror=True)
    h.box(-2.60, -2.50, UPPER, UPPER + 2.0, -28.79, -28.69, None, solid=True, skip="ud")
    for x, on in ((-5.4, True), (-1.8, True), (1.1, True)):
        h.lamp(x, -24.4, on, mat="lamp_bright")
    h.vent(-6.6, -23.6)
    h.light(-2.0, UPPER + 1.8, -27.4, 7.0, radius=0.2)
    return h


def lower_mural():
    """Reference 4: long narrow corridor painted with hills and sky."""
    h = Hall("lower_mural", (-29.3, -8.2), (-34.15, -32.65), UPPER + 2.6, origin_y=UPPER)
    h.floor(h.x0, h.x1, h.z0, h.z1, y=UPPER, mat="linoleum")
    h.ceil(h.x0, h.x1, h.z0, h.z1, mat="teal_ceiling")
    h.wall((h.x0, h.z0), (h.x1, h.z0), S, UPPER, mat="mural_north", trim="rubber")
    door = (-28.6 - h.x0, -27.7 - h.x0, UPPER + DOOR)
    south = h.wall((h.x0, h.z1), (h.x1, h.z1), N, UPPER, mat="mural_south", trim="rubber", openings=[door])
    h.casing(south, *door, mat="trim", floor=UPPER)
    h.portal(south, *door, 0.2, floor_mat="linoleum", jamb_mat="trim", floor=UPPER)
    h.wall((h.x0, h.z0), (h.x0, h.z1), E, UPPER, mat="mural_south", trim="rubber")
    end = h.wall((h.x1, h.z0), (h.x1, h.z1), W, UPPER, mat="mural_north",
                 openings=[(0, h.z1 - h.z0, UPPER + 2.2)])
    h.portal(end, 0, h.z1 - h.z0, UPPER + 2.2, -0.2, floor_mat="linoleum", jamb_mat="trim", floor=UPPER)
    for x in (-10.4, -14.7, -19.0, -23.3, -27.6):
        h.lamp(x, -33.4, mat="lamp_neutral")
    # Emergency light.
    h.box_in(south, 17.6, 17.9, UPPER + 2.08, UPPER + 2.22, 0, 0.09, "plate", skip="b")
    for t in (17.66, 17.84):
        h.box_in(south, t - 0.035, t + 0.035, UPPER + 2.22, UPPER + 2.29, 0.02, 0.08, "porcelain", skip="d")
    return h


def lower_clouds():
    """Reference 5: sitting room papered with clouds, curtains drawn over a black window."""
    h = Hall("lower_clouds", (-31.65, -27.15), (-32.45, -27.95), UPPER + 2.5, origin_y=UPPER)
    kw = dict(mat="cloud_paper", base=False)
    h.floor(h.x0, h.x1, h.z0, h.z1, y=UPPER, mat="olive_carpet")
    h.ceil(h.x0, h.x1, h.z0, h.z1, mat="popcorn")
    entry = (-28.6 - h.x0, -27.7 - h.x0, UPPER + DOOR)
    north = h.wall((h.x0, h.z0), (h.x1, h.z0), S, UPPER, openings=[entry], **kw)
    h.casing(north, *entry, mat="trim", floor=UPPER)
    way = (-31.9 - h.z0, -31.0 - h.z0, UPPER + DOOR)
    west = h.wall((h.x0, h.z0), (h.x0, h.z1), E, UPPER, openings=[way], **kw)
    h.casing(west, *way, mat="trim", floor=UPPER)
    h.portal(west, *way, 0.2, floor_mat="hardwood", jamb_mat="trim", floor=UPPER)
    h.wall((h.x1, h.z0), (h.x1, h.z1), W, UPPER, **kw)
    south = h.wall((h.x0, h.z1), (h.x1, h.z1), N, UPPER, **kw)
    # Window behind the curtains.
    c = 2.75
    h.box_in(south, c - 0.62, c + 0.62, UPPER + 0.82, UPPER + 1.98, 0, 0.025, "trim", skip="b")
    h.box_in(south, c - 0.55, c + 0.55, UPPER + 0.89, UPPER + 1.91, 0.025, 0.028, "dark", skip="b")
    h.box_in(south, c - 0.55, c + 0.55, UPPER + 1.38, UPPER + 1.42, 0.028, 0.04, "trim", skip="b")
    rod = UPPER + 2.08
    h.tube(south.at(c - 1.02, rod, 0.10), south.at(c + 1.02, rod, 0.10), 0.013, "brass", 10)
    for s in (-1, 1):
        h.lathe(Frame(south.at(c + 1.04 * s, rod, 0.10)), [(0.0, -0.03), (0.022, -0.02), (0.03, 0.0),
                                                           (0.022, 0.02), (0.0, 0.03)], "brass", 12)
        h.box_in(south, c + 0.95 * s - 0.012, c + 0.95 * s + 0.012, rod - 0.012, rod + 0.012, 0, 0.1, "brass", skip="b")
    for t0, t1, hem, phase in ((c - 0.97, c - 0.05, 0.66, 0.4), (c + 0.03, c + 0.97, 0.60, 2.0)):
        columns, rows = 72, 7
        verts = []
        for j in range(rows + 1):
            v = j / rows
            for i in range(columns + 1):
                u = i / columns
                fold = math.sin(u * 2 * math.pi * 8.5 + phase + 0.5 * v) + 0.35 * math.sin(u * 2 * math.pi * 3.7 + phase)
                sway = 0.012 * math.sin(3.0 * v + phase)
                verts.append(south.at(t0 + (t1 - t0) * u + sway, rod + 0.03 - v * (rod + 0.03 - UPPER - hem),
                                      0.10 + (0.013 + 0.018 * v) * fold))
        k = columns + 1
        faces = [(j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i)
                 for j in range(rows) for i in range(columns)]
        h.mesh(Frame((0, 0, 0)), verts, faces, "linen")
    # Wing chair in the corner.
    chair = Frame((-30.78, UPPER, -28.72), yaw=148)
    for center, size, radius in (
        ((0, 0.27, 0.02), (0.60, 0.20, 0.60), 0.03),
        ((0, 0.415, 0.05), (0.54, 0.14, 0.60), 0.05),
        ((0.34, 0.40, 0.02), (0.13, 0.42, 0.66), 0.05),
        ((-0.34, 0.40, 0.02), (0.13, 0.42, 0.66), 0.05),
    ):
        h.cushion(chair, center, size, radius, "upholstery")
    back = Frame(chair.at(0, 0.34, -0.26), yaw=148, pitch=-9)
    h.cushion(back, (0, 0.36, -0.04), (0.64, 0.80, 0.15), 0.05, "upholstery")
    h.cushion(back, (0, 0.30, 0.05), (0.52, 0.42, 0.10), 0.045, "upholstery")
    h.cushion(back, (0, 0.61, 0.05), (0.52, 0.24, 0.12), 0.05, "upholstery")
    for s in (-1, 1):
        h.cushion(back, (0.32 * s, 0.46, 0.06), (0.08, 0.52, 0.22), 0.035, "upholstery")
        for d in (0.26, -0.24):
            h.tube(chair.at(0.26 * s, 0.19, d), chair.at(0.28 * s, 0.0, d * 1.08), 0.02, "oak_dark", 8, True)
    h.box_in(chair, -0.40, 0.40, 0, 1.05, -0.40, 0.36, None, solid=True, skip="d")
    # Floor lamp.
    lamp = Frame((-31.30, UPPER, -28.30))
    h.lathe(lamp, [(0.14, 0.0), (0.14, 0.018), (0.03, 0.035), (0.012, 0.05), (0.012, 1.42)], "metal_dark", 20)
    h.lathe(lamp, [(0.185, 1.38), (0.115, 1.68)], "shade", 28)
    h.lathe(lamp, [(0.113, 1.68), (0.183, 1.38)], "shade", 28)
    # Ceiling dome.
    h.lathe(Frame((-29.4, h.ceiling, -30.4)), [(0.0, -0.10), (0.09, -0.09), (0.15, -0.055), (0.17, 0.0)],
            "dome_glow", 28)
    h.light(-29.4, UPPER + 1.35, -30.4, 88.0, NEUTRAL, 0.35)
    return h


def lower_balloons():
    """Reference 6: domestic hallway with every door shut but one. Balloons are Godot nodes."""
    h = Hall("lower_balloons", (-33.2, -31.85), (-32.4, -23.9), UPPER + 2.45, origin_y=UPPER)
    kw = dict(mat="ochre", trim="trim")
    flat = dict(trim="trim", leaf="trim", knob="dark", panels=False, floor=UPPER, height=DOOR)
    h.floor(h.x0, h.x1, h.z0, h.z1, y=UPPER, mat="hardwood")
    h.ceil(h.x0, h.x1, h.z0, h.z1, mat="popcorn")
    top = UPPER + DOOR

    def gap(center):
        return (center - 0.45, center + 0.45, top)

    entry = gap(-31.45 - h.z0)
    shut_east, shut_west = -27.3 - h.z0, -28.6 - h.z0
    way = gap(-24.85 - h.z0)
    east = h.wall((h.x1, h.z0), (h.x1, h.z1), W, UPPER, openings=[entry, gap(shut_east)], **kw)
    west = h.wall((h.x0, h.z0), (h.x0, h.z1), E, UPPER, openings=[gap(shut_west), way], **kw)
    middle = (h.x1 - h.x0) / 2
    south = h.wall((h.x0, h.z1), (h.x1, h.z1), N, UPPER, openings=[gap(middle)], **kw)
    h.wall((h.x0, h.z0), (h.x1, h.z0), S, UPPER, **kw)
    h.casing(east, *entry, mat="trim", floor=UPPER)
    h.casing(west, *way, mat="trim", floor=UPPER)
    h.portal(west, *way, 0.2, floor_mat="hardwood", jamb_mat="trim", floor=UPPER)
    h.door(east, shut_east, 0.9, **flat)
    h.door(west, shut_west, 0.9, **flat)
    h.door(south, middle, 0.9, **flat)
    plate(h, west, 5.6, UPPER + 0.95, 2, "brass")
    plate(h, east, 2.9, UPPER + 1.15, 1, "trim")
    # Attic hatch.
    x0, x1, z0, z1 = -32.85, -32.2, -27.6, -26.3
    for r in ((x0, x1, z0 - .05, z0), (x0, x1, z1, z1 + .05), (x0 - .05, x0, z0 - .05, z1 + .05),
              (x1, x1 + .05, z0 - .05, z1 + .05)):
        h.box(r[0], r[1], h.ceiling - 0.02, h.ceiling, r[2], r[3], "trim", skip="u")
    # Waste bin beside the first door.
    can = Frame((-32.08, UPPER, -30.62))
    h.lathe(can, [(0.0, 0.0), (0.10, 0.0), (0.13, 0.33), (0.138, 0.335), (0.125, 0.335), (0.095, 0.02), (0.0, 0.015)],
            "trim", 20)
    h.light(-32.5, UPPER + 1.9, -30.6, 22.0, (1.0, 0.76, 0.55), 0.15)
    h.light(-32.5, UPPER + 2.1, -26.0, 16.0, (1.0, 0.76, 0.55), 0.15)
    return h


def lower_dip():
    """Reference 7: the carpet drops away behind a warning sign; the way out is at the bottom."""
    h = Hall("lower_dip", (-47.2, -33.4), (-33.5, -23.6), UPPER + 2.6, origin_y=UPPER)
    edge, strip, ramp, high = -41.2, -32.1, -44.9, UPPER + 4.0
    kw = dict(mat="chevron_wall")
    h.floor(edge, h.x1, h.z0, h.z1, y=UPPER)
    h.floor(h.x0, edge, h.z0, strip, y=UPPER)
    h.ceil(edge, h.x1, h.z0, h.z1)
    h.ceil(h.x0, edge, h.z0, h.z1, y=high)
    h.wall((edge, h.z0), (edge, h.z1), W, h.ceiling, high, base=False, **kw)
    way = (-25.3 - h.z0, -24.4 - h.z0, UPPER + DOOR)
    h.casing(h.wall((h.x1, h.z0), (h.x1, h.z1), W, UPPER, openings=[way], **kw), *way, floor=UPPER)
    h.wall((edge, h.z0), (h.x1, h.z0), S, UPPER, **kw)
    h.wall((h.x0, h.z0), (edge, h.z0), S, UPPER, high, **kw)
    h.wall((edge, h.z1), (h.x1, h.z1), N, UPPER, rail=True, **kw)
    # Pit, with a ramp down along the west wall.
    h.floor(h.x0, edge, strip, h.z1, y=DEEP)
    h.wall((edge, strip), (edge, h.z1), W, DEEP, UPPER, **kw)
    h.wall((ramp, strip), (edge, strip), S, DEEP, UPPER, **kw)
    foot = -25.1
    h.poly([(h.x0, UPPER, strip), (ramp, UPPER, strip), (ramp, DEEP, foot), (h.x0, DEEP, foot)], (0, 1, 0),
           "carpet", True)
    h.poly([(ramp, DEEP, strip), (ramp, DEEP, foot), (ramp, UPPER, strip)], (1, 0, 0), "chevron_wall", True)
    low = (-46.7 - h.x0, -44.7 - h.x0, DEEP + 2.1)
    south = h.wall((h.x0, h.z1), (edge, h.z1), N, DEEP, high, openings=[low], **kw)
    h.portal(south, *low, 0.4, jamb_mat="chevron_wall", floor=DEEP)
    # Dark opening high in the west wall.
    hole = (-30.4 - h.z0, -28.6 - h.z0, UPPER + 1.95, UPPER + 3.05)
    west = pierced_wall(h, (h.x0, h.z0), (h.x0, h.z1), E, DEEP, high, hole, "chevron_wall")
    h.portal(west, hole[0], hole[1], hole[3], 1.4, floor_mat="chevron_wall", jamb_mat="chevron_wall", floor=hole[2])
    h.poly([west.at(hole[0], hole[2], -1.4), west.at(hole[1], hole[2], -1.4), west.at(hole[1], hole[3], -1.4),
            west.at(hole[0], hole[3], -1.4)], (1, 0, 0), "dark", True)
    for x, z in ((-36.4, -26.9), (-36.4, -30.5), (-40.0, -31.2)):
        h.column(x, z, 0.6, "chevron_wall", UPPER)
    # Warning sign, planted crookedly in the carpet just short of the edge.
    sign = Frame((edge + 0.3, UPPER, -27.9), yaw=78, roll=-13)
    h.tube(sign.at(0, -0.05, -0.03), sign.at(0, 1.62, -0.03), 0.024, "sign_green", 10, True)
    r = 0.36
    for radius, d, mat in ((r, 0.0, "dark"), (r - 0.012, 0.002, "sign_yellow"), (r - 0.034, 0.003, "dark"),
                           (r - 0.044, 0.004, "sign_yellow")):
        h.poly([sign.at(x * radius, 1.55 + y * radius, d) for x, y in ((0, -1), (1, 0), (0, 1), (-1, 0))],
               sign.dir(0, 0, 1), mat)
    h.poly([sign.at(x * r, 1.55 + y * r, -0.004) for x, y in ((0, -1), (1, 0), (0, 1), (-1, 0))],
           sign.dir(0, 0, -1), "galvanized")
    h.text("DIP", sign, 0, 1.475, 0.006, 0.22, "dark")
    for x, z, on in ((-35.2, -25.2, True), (-39.0, -26.6, True), (-38.6, -30.2, True), (-34.8, -31.6, False)):
        h.lamp(x, z, on)
    h.lamp(-43.2, -30.8, y=high)
    h.lamp(-43.2, -26.0, y=high)
    h.vent(-37.2, -28.6)
    h.vent(-40.4, -24.6)
    return h


def lower_sky():
    """Reference 8: a room painted as open sky, with stairs to a black doorway."""
    h = Hall("lower_sky", (-57.0, -42.0), (-23.2, -13.2), DEEP + 9.0, origin_y=DEEP)
    kw = dict(mat="sky", base=False)
    h.floor(h.x0, h.x1, h.z0, h.z1, y=DEEP, mat="sky")
    h.ceil(h.x0, h.x1, h.z0, h.z1, mat="sky")
    h.wall((h.x0, h.z0), (h.x1, h.z0), S, DEEP, openings=[(-46.7 - h.x0, -44.7 - h.x0, DEEP + 2.1)], **kw)
    h.wall((h.x0, h.z0), (h.x0, h.z1), E, DEEP, **kw)
    h.wall((h.x1, h.z0), (h.x1, h.z1), W, DEEP, **kw)
    door = (-51.4 - h.x0, -50.4 - h.x0, FLOOR, FLOOR + 2.1)
    south = pierced_wall(h, (h.x0, h.z1), (h.x1, h.z1), N, DEEP, h.ceiling, door, "sky", base=False)
    h.portal(south, door[0], door[1], door[3], 2.0, floor_mat="void", jamb_mat="void", floor=FLOOR)
    h.box_in(south, door[0] - 0.05, door[0], door[2], door[3] + 0.05, 0, 0.02, "sky_edge", skip="bd")
    h.box_in(south, door[1], door[1] + 0.05, door[2], door[3] + 0.05, 0, 0.02, "sky_edge", skip="bd")
    # Landing and stairs, carrying the same sky so only their edges show.
    width, risers, run = 1.2, 24, 0.30
    x0, x1, z = -51.6, -50.2, h.z1 - width
    rise = (FLOOR - DEEP) / risers
    h.floor(x0, x1, z, h.z1, y=FLOOR, mat="sky_lit")
    h.stairs(Frame((x1, FLOOR, z)), risers, rise, run, width, "sky_lit", "sky", "sky_edge")
    h.box_in(Wall((x0, z), (x1, z), N), -0.0, x1 - x0, FLOOR - 0.03, FLOOR + 0.002, 0, 0.022, "sky_edge")
    h.poly([(x0, DEEP, z), (x1, DEEP, z), (x1, FLOOR, z), (x0, FLOOR, z)], (0, 0, -1), "sky", True)
    h.poly([(x0, DEEP, z), (x0, DEEP, h.z1), (x0, FLOOR, h.z1), (x0, FLOOR, z)], (-1, 0, 0), "sky", True)
    for i in range(risers - 1):
        x, y = x1 + run * i, FLOOR - rise * (i + 1)
        h.poly([(x, DEEP, z), (x + run, DEEP, z), (x + run, y, z), (x, y, z)], (0, 0, -1), "sky")
        h.box(x, x + 0.022, y, y + rise, z - 0.006, z, "sky_edge", skip="b")
        h.box(x, x + run, y - 0.022, y, z - 0.006, z, "sky_edge", skip="b")
    h.poly([(x1, DEEP, z), (x1 + risers * run, DEEP, z), (x1, FLOOR, z)], (0, 0, -1), None, True)
    # Bright seams in the corners of the painted room.
    for x, n in ((h.x0, 1), (h.x1, -1)):
        for zc in (h.z0, h.z1):
            s = 1 if zc == h.z0 else -1
            h.box(min(x, x + n * .02), max(x, x + n * .02), DEEP, h.ceiling, min(zc, zc + s * .02),
                  max(zc, zc + s * .02), "sky_edge", skip="ud")
    return h


HALLS = (lower_bathroom, lower_stairwell, lower_ladder, lower_bedroom, lower_stop, lower_mural,
         lower_clouds, lower_balloons, lower_dip, lower_sky)
