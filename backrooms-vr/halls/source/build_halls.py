"""Builds every light-baked hall in the current Blender session.

Run inside Blender (Text Editor, or through the Blender MCP):
    exec(compile(open(PATH).read(), PATH, "exec"))
then bake and export with bake_halls.py.

This file holds the north wing; lower_wing.py holds the areas reached through the bathroom.
Coordinates are Godot world coordinates, see hall_kit.py.
"""
import importlib
import math
import os
import sys

import bpy
from mathutils import Vector

# exec() does not set __file__, but the compiled code knows its path.
sys.path.insert(0, os.path.dirname(os.path.abspath((lambda: 0).__code__.co_filename)))
import patterns  # noqa: E402
import hall_kit  # noqa: E402
import lower_wing  # noqa: E402

for module in (patterns, hall_kit, lower_wing):  # Pick up edits in a running Blender session.
    importlib.reload(module)
from hall_kit import E, FLOOR, HIGH, LOW, N, S, W, Hall, make_materials  # noqa: E402

SCENE = "NorthWing"


# --- Hall variations ---------------------------------------------------------

def hall_threshold():
    """Continues the original start corridor through its former dead end.

    Starts 7 cm early and sits 2 mm proud of the original walls to cover their dark edge texels
    (the Backrooms node in main.tscn is offset by -7 mm in z).
    """
    h = Hall("hall_threshold", (6.70, 13.98), (3.474, 7.063), HIGH)
    h.floor(h.x0, h.x1, h.z0, h.z1, mat="carpet_seam")
    h.ceil(h.x0, h.x1, h.z0, h.z1, mat="ceiling_seam")
    h.wall((h.x0, h.z0), (h.x1, h.z0), S, mat="wall_seam")
    h.wall((h.x0, h.z1), (h.x1, h.z1), N, mat="wall_seam", rail=True)
    h.lamp(11.4, 5.25)
    h.vent(8.5, 5.25)
    return h


def hall_pillars():
    """Wide hall broken up by a grid of columns, with several dead lamps."""
    h = Hall("hall_pillars", (13.98, 28.38), (-1.92, 12.48), HIGH)
    h.floor(h.x0, h.x1, h.z0, h.z1)
    h.ceil(h.x0, h.x1, h.z0, h.z1)
    h.wall((h.x0, h.z0), (h.x0, h.z1), E, openings=[(3.474 - h.z0, 7.063 - h.z0, HIGH)])
    h.wall((h.x1, h.z0), (h.x1, h.z1), W, rail=True)
    h.wall((h.x0, h.z1), (h.x1, h.z1), N, rail=True)
    h.wall((h.x0, h.z0), (h.x1, h.z0), S, openings=[(24.4 - h.x0, 27.0 - h.x0, LOW)])
    for i in range(1, 4):
        for j in range(1, 4):
            h.column(h.x0 + 3.6 * i, h.z0 + 3.6 * j)
    lit = {(0, 1), (0, 3), (1, 2), (2, 0), (2, 3), (3, 1)}
    dead = {(1, 0), (3, 3), (2, 2)}
    for i, j in lit | dead:
        h.lamp(h.x0 + 1.8 + 3.6 * i, h.z0 + 1.8 + 3.6 * j, (i, j) in lit)
    h.vent(h.x0 + 5.4, h.z0 + 5.4)
    h.vent(h.x0 + 12.6, h.z0 + 9.0)
    return h


def hall_curve():
    """Quarter-circle bend: the far end is never visible from the near end."""
    cx, cz, r1, r2 = 19.5, -1.92, 4.9, 7.5
    h = Hall("hall_curve", (cx, cx + r2), (cz - r2, cz), LOW)
    seg = 24
    dirs = [(math.cos(math.radians(90 * i / seg)), -math.sin(math.radians(90 * i / seg)))
            for i in range(seg + 1)]

    def strip(lo, hi, normal, mat, solid, smooth):
        """lo/hi: (radius, y). Shares vertices so curved surfaces shade smoothly."""
        start = len(h.verts)
        for dx, dz in dirs:
            h.verts.extend([(cx + dx * r, y, cz + dz * r) for r, y in (lo, hi)])
        for i in range(seg):
            f = tuple(start + k for k in (2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
            p = [Vector(h.verts[k]) for k in f]
            if (p[1] - p[0]).cross(p[2] - p[0]).dot(Vector(normal(dirs[i]))) < 0:
                f = f[::-1]
            h.faces.append(f)
            h.mats.append(mat)
            h.smooth.append(smooth)
            h.solid.append(solid)

    up, down = (lambda d: (0, 1, 0)), (lambda d: (0, -1, 0))
    out, inn = (lambda d: (d[0], 0, d[1])), (lambda d: (-d[0], 0, -d[1]))
    strip((r1, FLOOR), (r2, FLOOR), up, "carpet", True, False)
    strip((r1, LOW), (r2, LOW), down, "ceiling", True, False)
    strip((r2, FLOOR), (r2, LOW), inn, "wall", True, True)
    strip((r1, FLOOR), (r1, LOW), out, "wall", True, True)
    for r, side, n in ((r2, -1, inn), (r1, 1, out)):
        strip((r + side * .012, FLOOR), (r + side * .012, FLOOR + .07), n, "white", False, True)
        strip((r, FLOOR + .07), (r + side * .012, FLOOR + .07), up, "white", False, False)
        strip((r + side * .015, FLOOR + .28), (r + side * .015, FLOOR + .33), n, "wood", False, True)
        strip((r, FLOOR + .33), (r + side * .015, FLOOR + .33), up, "wood", False, False)
        strip((r, FLOOR + .28), (r + side * .015, FLOOR + .28), down, "wood", False, False)
    for angle, on in ((14, True), (45, False), (76, True)):
        a = math.radians(angle)
        h.lamp(cx + 6.2 * math.cos(a), cz - 6.2 * math.sin(a), on, dim=True)
    return h


def hall_doors():
    """Hotel-style corridor: wood wainscot and rows of shut, numbered doors."""
    h = Hall("hall_doors", (1.5, 19.5), (-9.42, -6.82), LOW)
    h.floor(h.x0, h.x1, h.z0, h.z1)
    h.ceil(h.x0, h.x1, h.z0, h.z1)
    half, top = 0.46, FLOOR + 2.08
    south = [2.0, 5.3, 8.6, 11.9, 15.2]
    north = [1.2, 3.6, 8.6, 16.2]  # 5.1-6.1 is the way into the service hall.
    service = (5.1, 6.1, FLOOR + 2.1)
    bathroom = (11.9 - half, 11.9 + half, top)  # The one door that stands open.
    w = h.wall((h.x0, h.z1), (h.x1, h.z1), N, wainscot=True,
               openings=[(c - half, c + half, top) for c in south])
    for i, c in enumerate(south):
        h.door(w, c, hinge_left=i % 2 == 0)
    w = h.wall((h.x0, h.z0), (h.x1, h.z0), S, wainscot=True,
               openings=[(c - half, c + half, top) for c in north] + [service, bathroom])
    for i, c in enumerate(north):
        h.door(w, c, hinge_left=i % 2 == 1)
    h.casing(w, *service)
    h.casing(w, *bathroom)
    h.portal(w, *bathroom, 0.2, jamb_mat="wood")
    for x, on in ((17.6, True), (13.3, True), (9.0, False), (4.7, True)):
        h.lamp(x, -8.12, on, dim=True)
    h.vent(11.1, -8.12)
    return h


def hall_arches():
    """Colonnade of arches echoing the arcade at the far end of the original level."""
    h = Hall("hall_arches", (-12.9, 1.5), (-10.12, -6.12), LOW)
    h.floor(h.x0, h.x1, h.z0, h.z1)
    h.ceil(h.x0, h.x1, h.z0, h.z1)
    h.wall((h.x0, h.z1), (h.x1, h.z1), N)
    h.wall((h.x0, h.z0), (h.x1, h.z0), S)
    h.wall((h.x1, h.z0), (h.x1, h.z1), W, openings=[(-9.42 - h.z0, -6.82 - h.z0, LOW)])
    for k in range(5):
        h.arch(h.x1 - 1.44 - 2.88 * k, 0.36, 1.3, 1.25, 1.1)
    for k, on in enumerate((True, True, False, True)):
        h.lamp(h.x1 - 2.88 * (k + 1), -8.12, on)
    return h


def hall_baffles():
    """Staggered partitions force a slalom and leave a blind corner at every turn."""
    h = Hall("hall_baffles", (-28.7, -12.9), (-10.72, -5.52), LOW)
    h.floor(h.x0, h.x1, h.z0, h.z1)
    h.ceil(h.x0, h.x1, h.z0, h.z1)
    exit_t = (-27.3 - h.x0, -26.3 - h.x0, FLOOR + 2.1)
    h.wall((h.x0, h.z1), (h.x1, h.z1), N, rail=True)
    w = h.wall((h.x0, h.z0), (h.x1, h.z0), S, openings=[exit_t], rail=True)
    h.casing(w, *exit_t)
    h.wall((h.x1, h.z0), (h.x1, h.z1), W, openings=[(-10.12 - h.z0, -6.12 - h.z0, LOW)])
    h.wall((h.x0, h.z0), (h.x0, h.z1), E, openings=[(-10.0 - h.z0, -6.4 - h.z0, LOW)])
    reach, half = 3.4, 0.11
    for x, from_south, top in ((-15.7, True, LOW), (-18.7, False, LOW), (-21.7, True, LOW),
                               (-24.7, False, FLOOR + 1.15)):
        z0, z1 = (h.z1 - reach, h.z1) if from_south else (h.z0, h.z0 + reach)
        hidden = "f" if from_south else "b"
        h.box(x - half, x + half, FLOOR, top, z0, z1, "wall", solid=True, skip="d" + hidden)
        b = half + 0.012
        zb = (z0 - .012, z1) if from_south else (z0, z1 + .012)
        h.box(x - b, x + b, FLOOR, FLOOR + 0.07, *zb, "white", skip="d" + hidden)
        if top < LOW:
            c = half + 0.04
            h.box(x - c, x + c, top, top + 0.04, z0, z1 + 0.04, "wood", solid=True, skip=hidden)
    for x, z, on in ((-14.3, -8.6, True), (-17.2, -7.6, True), (-20.2, -8.6, False),
                     (-23.2, -7.6, True), (-26.8, -8.1, True)):
        h.lamp(x, z, on)
    h.vent(-20.2, -7.4)
    return h


def hall_sunken():
    """Ramps down into a dim, taller trough and back up again."""
    h = Hall("hall_sunken", (-43.1, -28.7), (-10.0, -6.4), LOW)
    drop = FLOOR - 0.62
    profile = [(h.x0, FLOOR), (h.x0 + 1.4, FLOOR), (h.x0 + 5.0, drop), (h.x1 - 5.0, drop),
               (h.x1 - 1.4, FLOOR), (h.x1, FLOOR)]
    for (xa, ya), (xb, yb) in zip(profile, profile[1:]):
        h.poly([(xa, ya, h.z0), (xb, yb, h.z0), (xb, yb, h.z1), (xa, ya, h.z1)], (0, 1, 0),
               "carpet", True)
        for z, nz in ((h.z0, 1), (h.z1, -1)):
            h.poly([(xa, ya, z), (xb, yb, z), (xb, LOW, z), (xa, LOW, z)], (0, 0, nz), "wall", True)
            f = z + nz * 0.012
            h.poly([(xa, ya, f), (xb, yb, f), (xb, yb + .07, f), (xa, ya + .07, f)], (0, 0, nz), "white")
            h.poly([(xa, ya + .07, z), (xb, yb + .07, z), (xb, yb + .07, f), (xa, ya + .07, f)],
                   (0, 1, 0), "white")
            # Wooden handrail following the ramps.
            r = z + nz * 0.075
            h.tube((xa, ya + 0.92, r), (xb, yb + 0.92, r), 0.024, "wood", 10, caps=True)
            m = ((xa + xb) / 2, (ya + yb) / 2 + 0.92)
            h.tube((m[0], m[1] - 0.03, z), (m[0], m[1] - 0.03, r), 0.012, "metal", 8)
    h.ceil(h.x0, h.x1, h.z0, h.z1)
    for x, on in ((-30.6, True), (-35.9, True), (-41.4, False)):
        h.lamp(x, -8.2, on)
    h.vent(-33.2, -8.2)
    return h


def hall_lobby():
    """Vestibule behind the original exit doors; closes the loop back into the level."""
    h = Hall("hall_lobby", (-53.3, -43.1), (-11.2, -5.6), LOW)
    h.floor(h.x0, h.x1, h.z0, h.z1)
    h.ceil(h.x0, h.x1, h.z0, h.z1)
    h.wall((h.x1, h.z0), (h.x1, h.z1), W, openings=[(-10.0 - h.z0, -6.4 - h.z0, LOW)])
    h.wall((h.x0, h.z0), (h.x0, h.z1), E, rail=True)
    sky = (-51.4 - h.x0, -50.4 - h.x0, FLOOR + 2.1)  # Passage from the top of the sky stairs.
    w = h.wall((h.x0, h.z0), (h.x1, h.z0), S, openings=[sky], rail=True)
    h.casing(w, *sky)
    door = (-50.67 - h.x0, -48.65 - h.x0, 2.14)
    w = h.wall((h.x0, h.z1), (h.x1, h.z1), N, openings=[door])
    h.portal(w, *door, 1.03)  # Reaches the frame of the original exit doors.
    h.casing(w, *door)
    c = (door[0] + door[1]) / 2
    h.box_in(w, c - 0.24, c + 0.24, 2.27, 2.47, 0, 0.05, "dark", skip="b")
    h.text("EXIT", w, c, 2.315, 0.053, 0.16, "exit_red")
    h.column(-46.4, -8.2, 0.5)
    for z in (-10.2, -8.6):  # Two waiting benches against the west wall.
        h.box(h.x0 + 0.06, h.x0 + 0.5, FLOOR + 0.40, FLOOR + 0.46, z - 0.7, z + 0.7, "wood", solid=True)
        for o in (-0.55, 0.55):
            h.box(h.x0 + 0.1, h.x0 + 0.46, FLOOR, FLOOR + 0.40, z + o - 0.03, z + o + 0.03, "wood",
                  solid=True, skip="ud")
    for x, z, on in ((-50.6, -8.9, True), (-44.8, -9.6, True), (-47.0, -6.6, False)):
        h.lamp(x, z, on)
    return h


def hall_service():
    """Cramped maintenance passage: a dark bypass with a duct that must be crouched under."""
    top = 2.25
    h = Hall("hall_service", (-27.45, 7.75), (-18.3, -9.42), top)
    door, head = 0.2, FLOOR + 2.1  # Thickness and head height of the end doorways.
    a, b = -9.42 - door, -10.72 - door
    outline = [
        (7.75, a), (7.75, -15.3), (-8.0, -15.3), (-8.0, -18.3), (-27.45, -18.3), (-27.45, b),
        (-26.15, b), (-26.15, -17.0), (-9.3, -17.0), (-9.3, -14.0), (6.45, -14.0), (6.45, a),
    ]
    normals = [W, S, W, S, E, N, W, N, E, N, E, N]
    for i, normal in enumerate(normals):
        p, q = outline[i], outline[(i + 1) % len(outline)]
        if i in (5, 11):
            w = h.wall(p, q, normal, mat="plaster", base=False, openings=[(0.15, 1.15, head)])
            h.portal(w, 0.15, 1.15, head, door, floor_mat="concrete", jamb_mat="wood")
        else:
            h.wall(p, q, normal, mat="plaster", base=False)
    for r in ((6.45, 7.75, -15.3, a), (-9.3, 6.45, -15.3, -14.0), (-9.3, -8.0, -18.3, -15.3),
              (-26.15, -9.3, -18.3, -17.0), (-27.45, -26.15, -18.3, b)):
        h.floor(*r, mat="concrete")
        h.ceil(*r, mat="plaster")
    # Duct crossing the passage: 1.35 m of clearance, so standing players are stopped.
    h.box(-18.3, -16.2, FLOOR + 1.35, top, -18.3, -17.0, "metal", solid=True, skip="ufb")
    for x in (-18.32, -17.27, -16.24):
        h.box(x, x + 0.06, FLOOR + 1.32, top, -18.29, -17.01, "metal", skip="u")
    # Pipe runs along the outer walls, broken where the duct crosses.
    for off, y, r, mat in ((0.13, 2.05, 0.055, "metal"), (0.10, 1.90, 0.03, "rust")):
        runs = [
            ((7.75 - off, a), (7.75 - off, -15.3 + off)),
            ((7.75 - off, -15.3 + off), (-8.0 - off, -15.3 + off)),
            ((-8.0 - off, -15.3 + off), (-8.0 - off, -18.3 + off)),
            ((-8.0 - off, -18.3 + off), (-16.2, -18.3 + off)),
            ((-18.3, -18.3 + off), (-27.45 + off, -18.3 + off)),
            ((-27.45 + off, -18.3 + off), (-27.45 + off, b)),
        ]
        for (x0, z0), (x1, z1) in runs:
            h.tube((x0, y, z0), (x1, y, z1), r, mat, 12)
            length = math.hypot(x1 - x0, z1 - z0)
            for k in range(1, int(length / 2.4) + 1):
                c = Vector((x0, y, z0)).lerp(Vector((x1, y, z1)), k * 2.4 / length)
                d = Vector((x1 - x0, 0, z1 - z0)).normalized() * 0.03
                h.tube(c - d, c + d, r + 0.014, mat, 12, caps=True)
    # One bulb on each side of the duct keeps the crouch obstacle readable.
    for x, z in ((7.1, -12.0), (1.4, -14.65), (-5.2, -14.65), (-8.65, -17.3), (-14.4, -17.65),
                 (-20.6, -17.65), (-26.8, -13.2)):
        h.bulb(x, top, z, (0, -1, 0))
    return h


HALLS = (hall_threshold, hall_pillars, hall_curve, hall_doors, hall_arches, hall_baffles,
         hall_sunken, hall_lobby, hall_service) + lower_wing.HALLS


def context():
    """Stand-ins for the original rooms at both seams so light carries across. Never exported."""
    c = Hall("context_corridor", (-9.0, 6.772), (3.472, 7.065), HIGH)
    c.floor(c.x0, c.x1, c.z0, c.z1)
    c.ceil(c.x0, c.x1, c.z0, c.z1)
    c.wall((c.x0, c.z0), (c.x1, c.z0), S)
    c.wall((c.x0, c.z1), (c.x1, c.z1), N)
    c.wall((c.x0, c.z0), (c.x0, c.z1), E)
    for x in (5.64, -0.40, -5.70):
        c.lamp(x, 5.25)
    r = Hall("context_exit_room", (-54.99, -42.0), (-5.1, 6.0), LOW)
    r.floor(r.x0, r.x1, -4.38, r.z1)
    r.ceil(r.x0, r.x1, -4.38, r.z1)
    door = (-50.67 - r.x0, -48.65 - r.x0, 2.14)
    r.wall((r.x0, -4.38), (r.x1, -4.38), S, openings=[door])
    r.wall((r.x0, r.z1), (r.x1, r.z1), N)
    r.wall((r.x0, -4.38), (r.x0, r.z1), E)
    r.wall((r.x1, -4.38), (r.x1, r.z1), W)
    for x, z in ((-51.86, -0.67), (-48.08, -0.67), (-51.86, 3.11), (-48.08, 3.11), (-43.55, 3.11)):
        r.lamp(x, z)
    return c, r


def unwrap(objects):
    """One non-overlapping UV atlas per hall; lamp panels are collapsed out of it."""
    view = bpy.context.view_layer
    for obj in objects:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        view.objects.active = obj
        obj.data.uv_layers.new(name="UVMap")
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0)
        bpy.ops.object.mode_set(mode="OBJECT")
        uv = obj.data.uv_layers.active.data
        for p in obj.data.polygons:
            if obj.data.materials[p.material_index].name.startswith("NW_lamp"):
                for loop in p.loop_indices:
                    uv[loop].uv = (0.0, 0.0)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=0.003,
                                shape_method="AABB")
        bpy.ops.object.mode_set(mode="OBJECT")


def build():
    old = bpy.data.scenes.get(SCENE)
    scene = bpy.data.scenes.new(SCENE + "_new")
    bpy.context.window.scene = scene
    if old:
        for obj in list(old.objects):
            bpy.data.objects.remove(obj)
        bpy.data.scenes.remove(old)
    bpy.data.orphans_purge(do_recursive=True)
    scene.name = SCENE
    scene.world = bpy.data.worlds.new("NW_black")
    scene.world.color = (0, 0, 0)
    materials = make_materials(lower_wing.MATERIALS)
    groups = {}
    for name in ("Halls", "Context"):
        groups[name] = bpy.data.collections.new("NW_" + name)
        scene.collection.children.link(groups[name])
    halls = [make().to_objects(groups["Halls"], materials) for make in HALLS]
    for c in context():
        c.to_objects(groups["Context"], materials, collision=False)
    unwrap(halls)
    return halls


halls = build()
result = {o.name: {"faces": len(o.data.polygons), "size": [round(v, 2) for v in o.dimensions]} for o in halls}
