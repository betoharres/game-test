"""Bakes how much of each surface's light comes from chosen ceiling lamps, so Godot can dim them.

    blender -b backrooms-vr/halls/source/halls.blend --python backrooms-vr/halls/source/lamp_shares.py \\
        [-- --samples 384 --size 1024]

The level's own textures are not touched. For every affected surface this writes a map to
../lamp_shares/ and an entry in ../lamp_shares/lamp_shares.tres (see scripts/world/level_lamps.gd).
A map holds sqrt(1 - share of the light): red for all dead lamps together, green and blue for the
two flickering lamps that matter most there. Rerun it after rebaking halls or editing the lists.
"""
import argparse
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from hall_kit import G  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--samples", type=int, default=384)
parser.add_argument("--size", type=int, default=1024)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
OUT = os.path.join(os.path.dirname(HERE), "lamp_shares")
RES = "res://backrooms-vr/halls/lamp_shares/"

# Lamps by x/z in the game; the nearest panel is used.
DEAD = [
    (25.74, -3.37),                                       # HallCurve
    (-14.46, -8.39), (-17.34, -7.67), (-26.67, -8.39),    # HallBaffles
    (-35.25, 12.78), (-33.03, 12.78), (-30.82, 12.78),    # Southern hall of the original level
    (-26.40, 12.78), (-24.19, 12.78), (-21.98, 12.78),
]
FAILING = [(20.72, -7.67), (-23.08, -7.67), (-28.61, 12.78)]  # Mostly off: one per dark hall.
FLICKERING = [
    (22.87, 0.22), (15.69, 10.99), (4.92, -8.39), (-4.41, -8.39), (-36.00, -8.39), (-44.62, -9.83),
    (5.64, -22.03), (-18.77, -33.52), (-38.88, -29.93), (-5.69, 5.26), (-24.19, -0.70), (-48.08, 7.64),
]
REACH = 16.0        # Lamps farther than this from a surface's bounds are not tried.
MIN_SHARE = 0.01    # Average share below which a lamp is ignored on a surface.
NODES = {}          # Blender object -> path in main.tscn.
for wing, prefix in (("NorthWing", "hall_"), ("LowerWing", "lower_")):
    for o in bpy.data.collections["NW_Halls"].objects:
        if o.type == "MESH" and o.name.startswith(prefix) and not o.name.endswith("-colonly"):
            NODES[o.name] = "%s/%s/%s" % (wing, "".join(w.title() for w in o.name.split("_")), o.name)
# These light themselves, or belong to the real-time lamps (relight_hall.py).
for name in ("hall_service", "lower_sky"):
    NODES.pop(name)

scene = bpy.data.scenes["NorthWing"]
bpy.context.window.scene = scene
view = bpy.context.view_layer

# The original level replaces its stand-ins. Its materials are the ones fitted against it.
bpy.ops.wm.obj_import(filepath=os.path.join(HERE, "..", "..", "source", "Backrooms_Bake.obj"))
level = list(bpy.context.selected_objects)
for o in scene.objects:
    if o.name.startswith("context_"):
        o.hide_render = True
materials = bpy.data.materials
round_lamp = materials.new("round_lamp")
round_lamp.use_nodes = True
round_lamp.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (0.38, 0.48, 1.0, 1.0)
round_lamp.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 40.0
STAND_INS = (("Wall_", "NW_wall"), ("Moquette_", "NW_carpet"), ("Ceiling_Lamp", "NW_white"), ("Ceiling_", "NW_ceiling"),
             ("Traslucent", "NW_lamp_panel"), ("Exit_Door", "NW_wood"), ("Wood", "NW_wood"))
surfaces = {}  # Object -> its material names in the game's mesh.
for o in level:
    surfaces[o.name] = [m.name for m in o.data.materials]
    for i, m in enumerate(surfaces[o.name]):
        stand_in = next((new for old, new in STAND_INS if m.startswith(old)), "NW_white")
        o.data.materials[i] = round_lamp if m == "Translucent" else materials[stand_in]

# Give every lamp panel its own material, so each can be switched on alone.
lamps = []  # (x, y, z, material, object name)
for o in [o for o in scene.objects if o.type == "MESH" and not o.hide_render]:
    lit = {i for i, m in enumerate(o.data.materials) if m and m.name.startswith("NW_lamp_")}
    for p in [p for p in o.data.polygons if p.material_index in lit]:
        c = o.matrix_world @ p.center
        x, y, z = c.x, c.z, -c.y
        lamp = next((l for l in lamps if math.dist(l[:3], (x, y, z)) < 0.5), None)
        if lamp is None:
            lamp = (x, y, z, o.data.materials[p.material_index].copy(), o.name)
            lamps.append(lamp)
        if lamp[3].name not in o.data.materials:
            o.data.materials.append(lamp[3])
        p.material_index = o.data.materials.find(lamp[3].name)


def find(spots):
    found = []
    for x, z in spots:
        lamp = min(lamps, key=lambda l: math.hypot(l[0] - x, l[2] - z))
        assert math.hypot(lamp[0] - x, lamp[2] - z) < 0.4, (x, z)
        found.append(lamp)
    return found


dead, failing, flickering = find(DEAD), find(FAILING), find(FLICKERING)
moving = failing + flickering

scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
    try:
        prefs.compute_device_type = kind
    except TypeError:
        continue
    prefs.get_devices()
    if any(d.type == kind for d in prefs.devices):
        for d in prefs.devices:
            d.use = d.type == kind
        scene.cycles.device = "GPU"
        break
scene.cycles.samples = args.samples
scene.cycles.use_adaptive_sampling = False
scene.cycles.max_bounces = scene.cycles.diffuse_bounces = 16
scene.cycles.sample_clamp_indirect = 4.0
settings = scene.render.bake
settings.use_pass_glossy = settings.use_pass_transmission = False
settings.use_pass_direct = settings.use_pass_indirect = settings.use_pass_diffuse = settings.use_pass_emit = True
settings.margin_type = "EXTEND"

# Every light in the scene as (socket, strength), or (object, None).
sockets = {}
for m in materials:
    for node in m.node_tree.nodes if m.node_tree else ():
        if node.type == "EMISSION":
            link = node.inputs["Strength"].links
            socket = link[0].from_node.inputs["To Max"] if link else node.inputs["Strength"]
            sockets[socket] = (socket.default_value, m)
        elif node.type == "BSDF_PRINCIPLED" and node.inputs["Emission Strength"].default_value:
            socket = node.inputs["Emission Strength"]
            sockets[socket] = (socket.default_value, m)
background = scene.world.node_tree.nodes["Background"].inputs["Strength"]
background_strength = background.default_value
point_lights = [o for o in scene.objects if o.type == "LIGHT"]


def switch(on=None):
    """Only the given lamps, or everything."""
    names = None if on is None else {l[3].name for l in on}
    for socket, (strength, m) in sockets.items():
        socket.default_value = strength if names is None or m.name in names else 0.0
    background.default_value = background_strength if on is None else 0.0
    for o in point_lights:
        o.hide_render = on is not None


def bake(o, size):
    """Brightness of every texel."""
    image = bpy.data.images.new("share", size, size, alpha=False, float_buffer=True)
    for slot in o.material_slots:
        nodes = slot.material.node_tree.nodes
        node = nodes.get("BakeTarget") or nodes.new("ShaderNodeTexImage")
        node.name = "BakeTarget"
        node.image = image
        nodes.active = node
    settings.margin = max(3, size // 170)
    bpy.ops.object.bake(type="COMBINED")
    pixels = np.empty(size * size * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    return pixels.reshape(-1, 4)[:, :3].sum(axis=1)


def distance(lamp, o):
    corners = np.array([o.matrix_world @ v.co for v in o.data.vertices])
    p = np.array(G(lamp[:3]))
    return np.linalg.norm(p - np.clip(p, corners.min(axis=0), corners.max(axis=0)))


os.makedirs(OUT, exist_ok=True)
for name in os.listdir(OUT):
    if name.endswith(".webp"):
        os.remove(os.path.join(OUT, name))
entries = []
for o in [bpy.data.objects[n] for n in NODES] + level:
    near_dead = [l for l in dead if distance(l, o) < REACH]
    near = [l for l in moving if distance(l, o) < REACH]
    if not near_dead and not near:
        continue
    own = o in level
    big = not own or surfaces[o.name][0].startswith(("Wall_", "Moquette_", "Ceiling_")) and "Lamp" not in surfaces[o.name][0]
    size = args.size if big else 256
    for other in view.objects:
        other.select_set(other == o)
    view.objects.active = o
    switch()
    total = bake(o, size)
    used = total > 1e-5
    if not used.any():
        continue

    def share(on):
        switch(on)
        return np.where(used, np.clip(bake(o, size) / np.maximum(total, 1e-5), 0.0, 1.0), 0.0)

    channels, names = [np.zeros(size * size)] * 3, [-1, -1]
    if near_dead:
        channels[0] = share(near_dead)
    # Judged by the strongest area, so a lamp at the end of a long hall still counts.
    ranked = []
    for lamp in near:
        s = share([lamp])
        weight = np.sort(s[used])[-max(1, used.sum() // 20):].mean()
        if weight > 0.05 and s[used].mean() > MIN_SHARE * 0.25:
            ranked.append((weight, moving.index(lamp), s))
    ranked.sort(key=lambda r: -r[0])
    for k, (_, index, s) in enumerate(ranked[:2]):
        channels[k + 1], names[k] = s, index
    if channels[0][used].mean() < MIN_SHARE * 0.25 and names[0] < 0:
        continue
    keep = np.sqrt(1.0 - np.stack(channels, axis=1))
    rgba = np.ones((size * size, 4), dtype=np.float32)
    rgba[:, :3] = keep
    base = o.name if not own else surfaces[o.name][0].lower()
    image = bpy.data.images.new(base, size, size, alpha=False)
    image.pixels.foreach_set(rgba.ravel())
    path = os.path.join(OUT, base + ".webp")
    image.filepath_raw, image.file_format = path, "WEBP"
    image.save(filepath=path, quality=95)
    for surface in surfaces[o.name] if own else [""]:
        entries.append(("Backrooms" if own else NODES[o.name], surface, base, names))
    print("SHARES", base, "dead %.2f" % channels[0][used].mean(),
          [(i, round(float(w), 2)) for w, i, _ in ranked], flush=True)

maps = sorted({e[2] for e in entries})


def spots(group):
    return "PackedVector3Array(%s)" % ", ".join("%.3f, %.3f, %.3f" % l[:3] for l in group)


with open(os.path.join(OUT, "lamp_shares.tres"), "w") as f:
    f.write('[gd_resource type="Resource" script_class="LampShares" format=3]\n\n')
    f.write('[ext_resource type="Script" path="res://scripts/world/lamp_shares.gd" id="script"]\n')
    for name in maps:
        f.write('[ext_resource type="Texture2D" path="%s%s.webp" id="%s"]\n' % (RES, name, name))
    f.write('\n[resource]\nscript = ExtResource("script")\n')
    f.write("dead_lamps = %s\nfailing_lamps = %s\nflickering_lamps = %s\n" % (spots(dead), spots(failing), spots(flickering)))
    f.write("meshes = PackedStringArray(%s)\n" % ", ".join('"%s"' % e[0] for e in entries))
    f.write("surfaces = PackedStringArray(%s)\n" % ", ".join('"%s"' % e[1] for e in entries))
    f.write("lamps = PackedInt32Array(%s)\n" % ", ".join("%d, %d" % tuple(e[3]) for e in entries))
    f.write("maps = Array[Texture2D]([%s])\n" % ", ".join('ExtResource("%s")' % e[2] for e in entries))
print("DONE", len(maps), "maps", flush=True)
