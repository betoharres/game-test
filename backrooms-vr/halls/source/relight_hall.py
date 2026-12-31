"""Bakes a hall for real-time lamps: the chosen lights are left for Godot to cast.

    blender -b backrooms-vr/halls/source/halls.blend --python backrooms-vr/halls/source/relight_hall.py \\
        -- hall_service hall_service_light.002 hall_service_light.003 [--samples 1024] [--size 2048]

Writes three textures next to the hall's own, which stays as it is:
<hall>_static.webp  the usual bake minus the direct light of the chosen lights (bounces stay)
<hall>_albedo.webp  unlit surface colors, for Godot's lights to shine on
<hall>_bounce.webp  sqrt(1 - share of _static that bounced off each light), so it dims with them:
                    green for the first light, blue for the second
"""
import argparse
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
parser = argparse.ArgumentParser()
parser.add_argument("hall")
parser.add_argument("lights", nargs="+", help="one or two")
parser.add_argument("--samples", type=int, default=1024)
parser.add_argument("--size", type=int, default=2048)
parser.add_argument("--out", default=os.path.join(os.path.dirname(HERE), "textures"))
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])

scene = bpy.data.scenes["NorthWing"]
bpy.context.window.scene = scene
view = bpy.context.view_layer
hall = bpy.data.objects[args.hall]
chosen = [bpy.data.objects[name] for name in args.lights]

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
scene.cycles.use_adaptive_sampling = False
scene.cycles.max_bounces = scene.cycles.diffuse_bounces = 16
scene.cycles.sample_clamp_indirect = 4.0
settings = scene.render.bake
settings.margin, settings.margin_type = max(4, args.size // 170), "EXTEND"
settings.use_pass_glossy = settings.use_pass_transmission = False
settings.use_pass_diffuse = settings.use_pass_emit = True

for o in view.objects:
    o.select_set(o == hall)
view.objects.active = hall


def bake(kind, samples, direct, indirect, color=True):
    """Linear RGB pixels."""
    image = bpy.data.images.new("relight", args.size, args.size, alpha=False, float_buffer=True)
    for slot in hall.material_slots:
        nodes = slot.material.node_tree.nodes
        node = nodes.get("BakeTarget") or nodes.new("ShaderNodeTexImage")
        node.name = "BakeTarget"
        node.image = image
        nodes.active = node
    scene.cycles.samples = samples
    settings.use_pass_direct, settings.use_pass_indirect, settings.use_pass_color = direct, indirect, color
    bpy.ops.object.bake(type=kind)
    pixels = np.empty(args.size * args.size * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    return pixels.reshape(-1, 4)[:, :3]


def save(name, linear, srgb=True):
    c = np.clip(linear, 0.0, 1.0)
    rgba = np.ones((len(c), 4), dtype=np.float32)
    rgba[:, :3] = np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055) if srgb else c
    image = bpy.data.images.new(name, args.size, args.size, alpha=False)
    image.pixels.foreach_set(rgba.ravel())
    path = os.path.join(args.out, name + ".webp")
    image.filepath_raw, image.file_format = path, "WEBP"
    image.save(filepath=path, quality=90 if srgb else 95)


full = bake("COMBINED", args.samples, True, True)
save(args.hall + "_albedo", bake("DIFFUSE", 64, False, False))

# Only the chosen lights from here on.
for o in scene.objects:
    if o.type == "LIGHT":
        o.hide_render = o not in chosen
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0
for material in bpy.data.materials:
    for node in material.node_tree.nodes if material.node_tree else ():
        if node.type == "EMISSION":
            for link in list(node.inputs["Strength"].links):
                material.node_tree.links.remove(link)
            node.inputs["Strength"].default_value = 0.0
direct = bake("DIFFUSE", max(64, args.samples // 4), True, False)
static = np.maximum(full - direct, 0.0)
save(args.hall + "_static", static)
keep = np.ones_like(static)
for channel, light in enumerate(chosen, 1):
    for o in chosen:
        o.hide_render = o != light
    bounce = bake("DIFFUSE", args.samples // 2, False, True).sum(axis=1)
    keep[:, channel] = np.sqrt(1.0 - np.clip(bounce / np.maximum(static.sum(axis=1), 1e-5), 0.0, 1.0))
save(args.hall + "_bounce", keep, srgb=False)
for light in chosen:
    x, y, z = light.location
    print("LIGHT", light.name, "position", [round(v, 4) for v in (x, z, -y)], "energy", light.data.energy,
          "color", [round(v, 4) for v in light.data.color], "radius", round(light.data.shadow_soft_size, 3))
print("DONE full %.4f direct %.4f" % (full.mean(), direct.mean()), flush=True)
