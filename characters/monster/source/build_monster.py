"""Builds, light-bakes, animates and exports the monster.

    blender -b --python characters/monster/source/build_monster.py -- [--samples 512] [--size 2048]

Writes monster.blend here and ../model/monster.gltf. The level has no dynamic lights, so lamp
light and shade are baked into the color texture, like in the halls.
"""
import argparse
import hashlib
import json
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import body  # noqa: E402
import idle  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--samples", type=int, default=512)
parser.add_argument("--size", type=int, default=2048)
parser.add_argument("--out", default=os.path.join(os.path.dirname(HERE), "model"))
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
view = bpy.context.view_layer


def select(*objects):
    view.update()
    for o in view.objects:
        o.select_set(False)
    for o in objects:
        o.select_set(True)
    view.objects.active = objects[0]


def add_object(name, verts, faces, collection=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts.tolist(), [], faces.tolist())
    mesh.update()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    (collection or scene.collection).objects.link(obj)
    return obj


def painted_material():
    mat = bpy.data.materials.new("painted")
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = 0.85
    color = mat.node_tree.nodes.new("ShaderNodeAttribute")
    color.attribute_name = "Col"
    mat.node_tree.links.new(color.outputs["Color"], shader.inputs["Base Color"])
    return mat


def positions(obj):
    out = np.zeros(len(obj.data.vertices) * 3)
    obj.data.vertices.foreach_get("co", out)
    return out.reshape(-1, 3)


# Dense painted parts, and a light copy of each for the game.
painted = painted_material()
baked = bpy.data.materials.new("monster")
baked.use_nodes = True
dense, light, density = [], [], {}
for name, (verts, faces, colors, weights, triangles, texels) in body.parts().items():
    obj = add_object(name + "_dense", verts, faces)
    layer = obj.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    layer.data.foreach_set("color", np.hstack((np.clip(colors, 0, 1), np.ones((len(colors), 1)))).ravel())
    obj.data.materials.append(painted)
    dense.append(obj)
    low = add_object(name, verts, faces)
    if triangles:
        mod = low.modifiers.new("Decimate", "DECIMATE")
        mod.ratio = triangles / (2 * len(faces))
        select(low)
        bpy.ops.object.modifier_apply(modifier=mod.name)
    points = positions(low)
    table = weights(points)
    names = list(table)
    values = np.stack([np.broadcast_to(table[n], len(points)) for n in names], axis=1)
    values[values < np.sort(values, axis=1)[:, [-min(4, len(names))]]] = 0.0  # Four bones per vertex.
    values /= values.sum(axis=1, keepdims=True)
    for column, bone in enumerate(names):
        group = low.vertex_groups.new(name=bone)
        for i in np.flatnonzero(values[:, column] > 0.002):
            group.add([int(i)], float(values[i, column]), "REPLACE")
    part = low.data.attributes.new("part", "INT", "FACE")
    part.data.foreach_set("value", [len(light)] * len(low.data.polygons))
    density[len(light)] = texels
    low.data.materials.append(baked)
    light.append(low)

select(*light)
monster = light[0]
bpy.ops.object.join()
monster.name = monster.data.name = "Monster"
print("TRIANGLES", sum(len(p.vertices) - 2 for p in monster.data.polygons), flush=True)

# One atlas, with more texels where the player looks.
monster.data.uv_layers.new(name="UVMap")
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=np.radians(62), island_margin=0.0)
bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.average_islands_scale()
bpy.ops.object.mode_set(mode="OBJECT")
mesh = monster.data
uv = np.zeros(len(mesh.loops) * 2)
mesh.uv_layers.active.data.foreach_get("uv", uv)
part = np.zeros(len(mesh.polygons), int)
mesh.attributes["part"].data.foreach_get("value", part)
total = np.zeros(len(mesh.polygons), int)
mesh.polygons.foreach_get("loop_total", total)
scale = np.repeat(np.array([density[i] for i in range(len(density))])[part], total)
mesh.uv_layers.active.data.foreach_set("uv", (uv.reshape(-1, 2) * scale[:, None]).ravel())
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=0.0015, shape_method="CONCAVE")
bpy.ops.object.mode_set(mode="OBJECT")
mesh.attributes.remove(mesh.attributes["part"])

# Lit like a hall: a ceiling lamp slightly behind, a weaker one in front, and light from the walls.
# Warm, because the game's ambient light that multiplies this texture is blue.
world = scene.world = bpy.data.worlds.new("dim")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (1.0, 0.80, 0.56, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.52
rig_only = []
for location, energy in (((0.25, -0.75, 2.75), 76), ((-0.5, 1.7, 2.9), 42)):
    lamp = bpy.data.lights.new("lamp", "AREA")
    lamp.size, lamp.energy, lamp.color = 0.72, energy, (1.0, 0.83, 0.62)
    obj = bpy.data.objects.new("lamp", lamp)
    obj.location = location
    obj.rotation_euler = (Vector((0, 0, 1.2)) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(obj)
    rig_only.append(obj)
carpet = add_object("carpet", np.array(((-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0.0))), np.array(((0, 1, 2, 3),)))
carpet_mat = bpy.data.materials.new("carpet")
carpet_mat.use_nodes = True
carpet_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.24, 0.19, 0.09, 1)
carpet.data.materials.append(carpet_mat)
rig_only.append(carpet)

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
settings = scene.render.bake
settings.use_pass_direct = settings.use_pass_indirect = settings.use_pass_diffuse = settings.use_pass_emit = True
settings.use_pass_glossy = settings.use_pass_transmission = False
settings.margin, settings.margin_type = max(4, args.size // 256), "EXTEND"
os.makedirs(os.path.join(args.out, "textures"), exist_ok=True)
image = bpy.data.images.new("monster", args.size, args.size, alpha=False)
target = baked.node_tree.nodes.new("ShaderNodeTexImage")
target.image = image
baked.node_tree.nodes.active = target
select(monster, *dense)
bpy.ops.object.bake(type="COMBINED", use_selected_to_active=True, cage_extrusion=0.006, max_ray_distance=0.016)
path = os.path.join(args.out, "textures", "monster.webp")
image.filepath_raw, image.file_format = path, "WEBP"
image.save(filepath=path, quality=92)
shader = baked.node_tree.nodes["Principled BSDF"]
shader.inputs["Roughness"].default_value, shader.inputs["Metallic"].default_value = 1.0, 0.0
baked.node_tree.links.new(target.outputs["Color"], shader.inputs["Base Color"])
baked.use_backface_culling = True
print("BAKED", flush=True)
for obj in rig_only + dense:
    data = obj.data
    bpy.data.objects.remove(obj)
    (bpy.data.lights if isinstance(data, bpy.types.Light) else bpy.data.meshes).remove(data)

# Skeleton.
armature = bpy.data.objects.new("Rig", bpy.data.armatures.new("Rig"))
scene.collection.objects.link(armature)
select(armature)
bpy.ops.object.mode_set(mode="EDIT")
for name, (parent, start, end) in body.BONES.items():
    bone = armature.data.edit_bones.new(name)
    bone.head, bone.tail = Vector(start), Vector(end)
    bone.parent = armature.data.edit_bones[parent] if parent else None
bpy.ops.object.mode_set(mode="OBJECT")
monster.parent = armature
monster.modifiers.new("Armature", "ARMATURE").object = armature

# Idle, written as one key per frame.
scene.render.fps = idle.FPS
scene.frame_start, scene.frame_end = 0, idle.FRAMES
action = bpy.data.actions.new("idle-loop")
armature.animation_data_create().action = action
rest = {b.name: b.matrix_local.copy() for b in armature.data.bones}
frames = list(idle.poses())
frames.append(frames[0])
last = {}
for f, pose in enumerate(frames):
    world_matrix = {n: Matrix.Translation(Vector(at)) @ (Matrix(r.tolist()) @ rest[n].to_3x3()).to_4x4()
                    for n, (r, at) in pose.items()}
    for name, matrix in world_matrix.items():
        if name == "root":
            continue
        parent = body.BONES[name][0]
        basis = (rest[parent].inverted() @ rest[name]).inverted() @ world_matrix[parent].inverted() @ matrix
        bone = armature.pose.bones[name]
        q = basis.to_quaternion()
        if name in last and q.dot(last[name]) < 0:
            q.negate()
        last[name] = q
        bone.rotation_quaternion = q
        bone.keyframe_insert("rotation_quaternion", frame=f)
        if name == "hips":
            bone.location = basis.to_translation()
            bone.keyframe_insert("location", frame=f)
        elif basis.to_translation().length > 0.004:
            raise ValueError(f"{name} comes loose by {basis.to_translation().length:.3f} m at frame {f}")
scene.frame_set(0)
print("ANIMATED", flush=True)

image.pack()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "monster.blend"), compress=True)
select(armature, monster)
name = os.path.join(args.out, "monster")
bpy.ops.export_scene.gltf(
    filepath=name + ".gltf", export_format="GLTF_SEPARATE", export_texture_dir="textures",
    export_image_format="WEBP", export_image_quality=92, use_selection=True, export_yup=True,
    export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
    export_optimize_animation_size=True, export_influence_nb=4,
)
# Godot only reimports when the .gltf itself changes, so tie it to the geometry buffer.
with open(name + ".bin", "rb") as file:
    digest = hashlib.md5(file.read()).hexdigest()
with open(name + ".gltf") as file:
    data = json.load(file)
data["asset"]["extras"] = {"bin_md5": digest}
with open(name + ".gltf", "w") as file:
    json.dump(data, file, indent=1)
print("DONE", flush=True)
