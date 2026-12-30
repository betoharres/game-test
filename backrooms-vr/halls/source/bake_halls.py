"""Light-bakes every hall and exports it as glTF for Godot.

    blender -b backrooms-vr/halls/source/halls.blend \
        --python backrooms-vr/halls/source/bake_halls.py -- [--samples 1024] [--size 2048] [--only hall_curve]

Bakes combined diffuse lighting into one WebP per hall, matching how the original level is
textured, then writes <hall>.gltf/.bin next to textures/<hall>.webp. The .blend is not modified.
"""
import argparse
import hashlib
import json
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
parser = argparse.ArgumentParser()
parser.add_argument("--samples", type=int, default=1024)
parser.add_argument("--size", type=int, default=2048)
parser.add_argument("--only", nargs="*")
parser.add_argument("--out", default=os.path.dirname(HERE))
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

UNLIT = {"lower_sky"}  # Exported to ignore Godot's ambient light: the painting is the light.
SCALE = {"lower_sky": 2}  # Texture size multiplier for halls with far more surface.

scene = bpy.data.scenes["NorthWing"]
bpy.context.window.scene = scene
view = bpy.context.view_layer


def use_gpu():
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        devices = [d for d in prefs.devices if d.type == kind]
        if devices:
            for d in prefs.devices:
                d.use = d.type == kind
            return "GPU"
    return "CPU"


scene.render.engine = "CYCLES"
scene.cycles.device = use_gpu()
scene.cycles.samples = args.samples
scene.cycles.use_adaptive_sampling = False
scene.cycles.max_bounces = 16
scene.cycles.diffuse_bounces = 16
scene.cycles.sample_clamp_indirect = 4.0
bake = scene.render.bake
bake.use_pass_direct = bake.use_pass_indirect = True
bake.use_pass_diffuse = bake.use_pass_emit = True
bake.use_pass_glossy = bake.use_pass_transmission = False
bake.margin = max(4, args.size // 170)
bake.margin_type = "EXTEND"

halls = [o for o in bpy.data.collections["NW_Halls"].objects
         if o.type == "MESH" and not o.name.endswith("-colonly")]
if args.only:
    halls = [o for o in halls if o.name in args.only]
os.makedirs(os.path.join(args.out, "textures"), exist_ok=True)


def lamp_material():
    """Flat panel color taken from the original level's baked lamp texture."""
    mat = bpy.data.materials.new("hall_lamp_panel")
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (0.70, 0.70, 0.70, 1)
    shader.inputs["Roughness"].default_value = 1.0
    return mat


def baked_material(name, image):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    shader = nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = 1.0
    shader.inputs["Metallic"].default_value = 0.0
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    mat.node_tree.links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    return mat


def select(*objects):
    for o in view.objects:
        o.select_set(False)
    for o in objects:
        o.hide_set(False)
        o.select_set(True)
    view.objects.active = objects[0]


# Bake every hall before touching materials: each one lights its neighbours.
images = {}
for hall in halls:
    size = args.size * SCALE.get(hall.name, 1)
    image = bpy.data.images.new(hall.name, size, size, alpha=False)
    for slot in hall.material_slots:
        nodes = slot.material.node_tree.nodes
        node = nodes.get("BakeTarget") or nodes.new("ShaderNodeTexImage")
        node.name = "BakeTarget"
        node.image = image
        nodes.active = node
    select(hall)
    bpy.ops.object.bake(type="COMBINED")
    path = os.path.join(args.out, "textures", hall.name + ".webp")
    scene.render.image_settings.file_format = "WEBP"
    image.filepath_raw = path
    image.file_format = "WEBP"
    image.save(filepath=path, quality=90)
    images[hall.name] = image
    print("BAKED", hall.name, flush=True)

lamp = lamp_material()
for hall in halls:
    mesh = hall.data
    lit = {i for i, m in enumerate(mesh.materials) if m.name.startswith("NW_lamp")}
    flags = [1 if p.material_index in lit else 0 for p in mesh.polygons]
    mesh.materials.clear()
    mesh.materials.append(baked_material(hall.name, images[hall.name]))
    if any(flags):
        mesh.materials.append(lamp)
    mesh.polygons.foreach_set("material_index", flags)
    collider = bpy.data.objects[hall.name + "_col-colonly"]
    # Exported at the origin; scenes/levels/north_wing.tscn places each hall.
    print("ORIGIN", hall.name, [round(v, 4) for v in (hall.location.x, hall.location.z, -hall.location.y)])
    hall.location = collider.location = (0, 0, 0)
    select(hall, collider)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(args.out, hall.name + ".gltf"),
        export_format="GLTF_SEPARATE",
        export_texture_dir="textures",
        export_image_format="WEBP",
        export_image_quality=90,
        use_selection=True,
        export_yup=True,
        export_animations=False,
    )
    # Godot only reimports when the .gltf itself changes, so tie it to the geometry buffer.
    path = os.path.join(args.out, hall.name)
    with open(path + ".bin", "rb") as f:
        digest = hashlib.md5(f.read()).hexdigest()
    with open(path + ".gltf") as f:
        data = json.load(f)
    data["asset"]["extras"] = {"bin_md5": digest}
    if hall.name in UNLIT:
        for material in data["materials"]:
            material.setdefault("extensions", {})["KHR_materials_unlit"] = {}
        data["extensionsUsed"] = sorted({*data.get("extensionsUsed", []), "KHR_materials_unlit"})
    with open(path + ".gltf", "w") as f:
        json.dump(data, f, indent=1)
print("DONE")
