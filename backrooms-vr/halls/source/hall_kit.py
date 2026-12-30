"""Shared materials and geometry builder for the baked halls. Used by build_halls.py.

Every coordinate is a Godot world coordinate (x east, y up, z south), so the numbers can be
compared directly with scenes/levels/main.tscn. G() converts to Blender.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import patterns

FLOOR = -0.12      # Floor height of the original level.
HIGH = 2.75        # Ceiling height of the original start corridor.
LOW = 2.55         # Ceiling height of the original rooms.
TILE = 0.718       # Ceiling tile / lamp size used by the original level.
TILE_ORIGIN = (5.281, 4.891)
SEAM_X = (6.8, 11.0)              # Where the new corridor blends into the original bake.
SEAM_GAIN = (1.06, 1.105, 1.35)
# Lamp tint that Godot's cool ambient light turns back into white, so albedos under it are
# the colors seen in game. The original level's lamps are bluer, see make_materials().
NEUTRAL = (1.0, 0.83, 0.67)
MAX_SPAN = 14.5    # Longer surfaces are split so they pack well in the baked atlas.


def G(p):
    return Vector((p[0], -p[2], p[1]))


def snap(x, z):
    """Center of the ceiling tile nearest to x, z."""
    return tuple(
        o + (math.floor((v - o) / TILE) + 0.5) * TILE for v, o in zip((x, z), TILE_ORIGIN)
    )


def spans(a, b, limit=MAX_SPAN):
    n = max(1, math.ceil(abs(b - a) / limit - 1e-6))
    return [(a + (b - a) * i / n, a + (b - a) * (i + 1) / n) for i in range(n)]


# --- Materials ---------------------------------------------------------------

def pattern_image(name):
    """Packed image painted by the patterns.py function of that name."""
    image = bpy.data.images.get("NW_" + name)
    if image is None:
        pixels = getattr(patterns, name)()
        height, width = pixels.shape[:2]
        image = bpy.data.images.new("NW_" + name, width, height, alpha=False)
        rgba = patterns.np.ones((height, width, 4), dtype="float32")
        rgba[..., :3] = pixels
        image.pixels.foreach_set(rgba.ravel())
        image.pack()
    return image


def make_material(name, color, mottling=0.0, noise_scale=1.5, tiles=False, emission=None, cutoff=None,
                  seam=False, image=None, size=(1.0, 1.0), origin=(0.0, 0.0, 0.0), stretch=(1.0, 1.0, 1.0),
                  eye=None):
    """image names a function in patterns.py. It is box-projected at size meters per repeat,
    or with eye wrapped around that point as a self-lit panorama. stretch scales the noise."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if eye is not None:
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        view = nt.nodes.new("ShaderNodeVectorMath")
        view.operation = "SUBTRACT"
        view.inputs[1].default_value = G(eye)
        nt.links.new(geo.outputs["Position"], view.inputs[0])
        panorama = nt.nodes.new("ShaderNodeTexEnvironment")
        panorama.image = pattern_image(image)
        nt.links.new(view.outputs[0], panorama.inputs[0])
        shader = nt.nodes.new("ShaderNodeEmission")
        shader.inputs["Strength"].default_value = emission
        nt.links.new(panorama.outputs[0], shader.inputs["Color"])
        nt.links.new(shader.outputs[0], out.inputs[0])
        return mat
    if emission is not None:
        shader = nt.nodes.new("ShaderNodeEmission")
        shader.inputs["Color"].default_value = (*color, 1)
        shader.inputs["Strength"].default_value = emission
        nt.links.new(shader.outputs[0], out.inputs[0])
        if cutoff:
            # Recessed fixture: fades out towards grazing angles so upper walls stay dark.
            geo = nt.nodes.new("ShaderNodeNewGeometry")
            facing = nt.nodes.new("ShaderNodeVectorMath")
            facing.operation = "DOT_PRODUCT"
            nt.links.new(geo.outputs["Normal"], facing.inputs[0])
            nt.links.new(geo.outputs["Incoming"], facing.inputs[1])
            fade = nt.nodes.new("ShaderNodeMapRange")
            fade.interpolation_type = "SMOOTHSTEP"
            fade.inputs["From Min"].default_value = cutoff[0]
            fade.inputs["From Max"].default_value = cutoff[1]
            fade.inputs["To Max"].default_value = emission
            nt.links.new(facing.outputs["Value"], fade.inputs["Value"])
            nt.links.new(fade.outputs[0], shader.inputs["Strength"])
        return mat
    shader = nt.nodes.new("ShaderNodeBsdfDiffuse")
    nt.links.new(shader.outputs[0], out.inputs[0])
    shader.inputs["Color"].default_value = (*color, 1)
    mat.diffuse_color = (*color, 1)
    if not mottling and not tiles and not image:
        return mat

    geo = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 8
    noise.inputs["Roughness"].default_value = 0.65
    squash = nt.nodes.new("ShaderNodeVectorMath")
    squash.operation = "MULTIPLY"
    squash.inputs[1].default_value = (stretch[0], stretch[2], stretch[1])
    nt.links.new(geo.outputs["Position"], squash.inputs[0])
    nt.links.new(squash.outputs[0], noise.inputs["Vector"])
    remap = nt.nodes.new("ShaderNodeMapRange")
    remap.inputs["From Min"].default_value = 0.3
    remap.inputs["From Max"].default_value = 0.7
    remap.inputs["To Min"].default_value = 1.0 - mottling
    remap.inputs["To Max"].default_value = 1.0
    nt.links.new(noise.outputs[0], remap.inputs["Value"])
    factor = remap.outputs[0]

    if tiles:
        split = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Position"], split.inputs[0])
        for axis, origin in (("X", TILE_ORIGIN[0]), ("Y", -TILE_ORIGIN[1])):
            offset = nt.nodes.new("ShaderNodeMath")
            offset.operation = "SUBTRACT"
            offset.inputs[1].default_value = origin
            nt.links.new(split.outputs[axis], offset.inputs[0])
            # Distance to the nearest tile edge.
            edge = nt.nodes.new("ShaderNodeMath")
            edge.operation = "PINGPONG"
            edge.inputs[1].default_value = TILE / 2
            nt.links.new(offset.outputs[0], edge.inputs[0])
            line = nt.nodes.new("ShaderNodeMapRange")
            line.inputs["From Min"].default_value = 0.008
            line.inputs["From Max"].default_value = 0.016
            line.inputs["To Min"].default_value = 0.72
            line.inputs["To Max"].default_value = 1.0
            nt.links.new(edge.outputs[0], line.inputs["Value"])
            mul = nt.nodes.new("ShaderNodeMath")
            mul.operation = "MULTIPLY"
            nt.links.new(factor, mul.inputs[0])
            nt.links.new(line.outputs[0], mul.inputs[1])
            factor = mul.outputs[0]

    scale = nt.nodes.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    scale.inputs[0].default_value = color
    nt.links.new(factor, scale.inputs["Scale"])
    color_out = scale.outputs[0]

    if image:
        shift = nt.nodes.new("ShaderNodeVectorMath")
        shift.operation = "SUBTRACT"
        shift.inputs[1].default_value = G(origin)
        nt.links.new(geo.outputs["Position"], shift.inputs[0])
        fit = nt.nodes.new("ShaderNodeVectorMath")
        fit.operation = "DIVIDE"
        fit.inputs[1].default_value = (size[0], size[0], size[1])
        nt.links.new(shift.outputs[0], fit.inputs[0])
        paint = nt.nodes.new("ShaderNodeTexImage")
        paint.image = pattern_image(image)
        paint.projection = "BOX"
        nt.links.new(fit.outputs[0], paint.inputs[0])
        tint = nt.nodes.new("ShaderNodeVectorMath")
        tint.operation = "MULTIPLY"
        nt.links.new(color_out, tint.inputs[0])
        nt.links.new(paint.outputs["Color"], tint.inputs[1])
        color_out = tint.outputs[0]

    if seam:
        # The original corridor was baked with light bouncing off its former end wall.
        # Match that tone where the new hall starts and fade it out over a few meters.
        split = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Position"], split.inputs[0])
        fade = nt.nodes.new("ShaderNodeMapRange")
        fade.interpolation_type = "SMOOTHSTEP"
        fade.inputs["From Min"].default_value, fade.inputs["From Max"].default_value = SEAM_X
        fade.inputs["To Min"].default_value, fade.inputs["To Max"].default_value = 1.0, 0.0
        nt.links.new(split.outputs["X"], fade.inputs["Value"])
        gain = nt.nodes.new("ShaderNodeVectorMath")
        gain.operation = "MULTIPLY_ADD"
        gain.inputs[1].default_value = [g - 1.0 for g in SEAM_GAIN]
        gain.inputs[2].default_value = (1.0, 1.0, 1.0)
        nt.links.new(fade.outputs[0], gain.inputs[0])
        blend = nt.nodes.new("ShaderNodeVectorMath")
        blend.operation = "MULTIPLY"
        nt.links.new(color_out, blend.inputs[0])
        nt.links.new(gain.outputs[0], blend.inputs[1])
        color_out = blend.outputs[0]

    nt.links.new(color_out, shader.inputs["Color"])
    return mat


def make_materials(extra=()):
    # Wall, carpet, ceiling and lamp values were fitted against the original level's baked
    # textures (about 5/255 RMS); the other albedos assume the same cool lamp color.
    specs = {
        "wall": dict(color=(0.88, 0.74, 0.203), mottling=0.10, noise_scale=0.9),
        "carpet": dict(color=(0.567, 0.368, 0.070), mottling=0.16, noise_scale=1.6),
        "ceiling": dict(color=(0.863, 0.815, 0.482), mottling=0.06, noise_scale=2.0, tiles=True),
        "plaster": dict(color=(0.58, 0.47, 0.17), mottling=0.35, noise_scale=1.3),
        "concrete": dict(color=(0.42, 0.35, 0.16), mottling=0.35, noise_scale=1.8),
        "white": dict(color=(0.86, 0.76, 0.32)),
        "wood": dict(color=(0.46, 0.24, 0.05), mottling=0.25, noise_scale=6.0),
        "door": dict(color=(0.52, 0.35, 0.09), mottling=0.20, noise_scale=4.0),
        "metal": dict(color=(0.42, 0.38, 0.17), mottling=0.25, noise_scale=3.0),
        "rust": dict(color=(0.36, 0.17, 0.04), mottling=0.45, noise_scale=5.0),
        "dark": dict(color=(0.03, 0.025, 0.015)),
        "brass": dict(color=(0.62, 0.46, 0.10)),
        "dead_panel": dict(color=(0.42, 0.40, 0.20), mottling=0.3, noise_scale=4.0),
        "lamp_panel": dict(color=(0.382, 0.483, 1.0), emission=118.0, cutoff=(0.12, 0.60)),
        "lamp_dim": dict(color=(0.382, 0.483, 1.0), emission=72.0, cutoff=(0.12, 0.60)),
        "bulb": dict(color=(1.0, 0.78, 0.42), emission=1.0),
        "exit_red": dict(color=(1.0, 0.03, 0.02), emission=1.0),
    }
    for name in ("wall", "carpet", "ceiling"):
        specs[name + "_seam"] = dict(specs[name], seam=True)
    specs.update(extra)
    return {name: make_material("NW_" + name, **spec) for name, spec in specs.items()}


# --- Geometry builder --------------------------------------------------------

class Wall:
    """Local frame of a wall: t runs from a to b, d points into the room."""

    def __init__(self, a, b, normal):
        self.a, self.n = a, normal
        self.length = math.hypot(b[0] - a[0], b[1] - a[1])
        self.u = ((b[0] - a[0]) / self.length, (b[1] - a[1]) / self.length)

    def at(self, t, y, d=0.0):
        return (
            self.a[0] + self.u[0] * t + self.n[0] * d,
            y,
            self.a[1] + self.u[1] * t + self.n[1] * d,
        )

    def dir(self, t, y, d):
        return (self.u[0] * t + self.n[0] * d, y, self.u[1] * t + self.n[1] * d)


class Frame:
    """Freely rotated counterpart of Wall: t, y and d run along the frame's own x, y and z."""

    def __init__(self, origin, yaw=0.0, pitch=0.0, roll=0.0):
        self.origin = Vector(origin)
        self.basis = (Matrix.Rotation(math.radians(yaw), 3, "Y")
                      @ Matrix.Rotation(math.radians(pitch), 3, "X")
                      @ Matrix.Rotation(math.radians(roll), 3, "Z"))

    def at(self, t, y, d=0.0):
        return tuple(self.origin + self.basis @ Vector((t, y, d)))

    def dir(self, t, y, d):
        return tuple(self.basis @ Vector((t, y, d)))


class Hall:
    def __init__(self, name, x, z, ceiling=LOW, origin_y=FLOOR):
        self.name = name
        self.x0, self.x1 = x
        self.z0, self.z1 = z
        self.ceiling = ceiling
        self.origin = ((x[0] + x[1]) / 2, origin_y, (z[0] + z[1]) / 2)
        self.verts, self.faces, self.mats, self.smooth, self.solid = [], [], [], [], []
        self.lights = []  # Point lights used only while baking.

    def poly(self, points, normal, mat, solid=False, smooth=False):
        """Adds one face, flipped if needed so it faces along normal. mat None: collision only."""
        n = Vector((0, 0, 0))
        for i, p in enumerate(points):
            q = points[(i + 1) % len(points)]
            n += Vector(p).cross(Vector(q))
        if n.dot(Vector(normal)) < 0:
            points = points[::-1]
        start = len(self.verts)
        self.verts.extend(points)
        self.faces.append(tuple(range(start, start + len(points))))
        self.mats.append(mat)
        self.smooth.append(smooth)
        self.solid.append(solid)

    def mesh(self, frame, verts, faces, mat, smooth=True):
        """Adds a connected mesh given in frame coordinates, wound counterclockwise."""
        start = len(self.verts)
        self.verts.extend(frame.at(*v) for v in verts)
        for f in faces:
            self.faces.append(tuple(start + i for i in f))
            self.mats.append(mat)
            self.smooth.append(smooth)
            self.solid.append(False)

    def cushion(self, frame, center, size, radius, mat, segments=3):
        """Box with rounded edges."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector(v.co[i] * size[i] for i in range(3))
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(radius, min(size) * 0.49),
                        segments=segments, profile=0.5, affect="EDGES")
        bm.verts.index_update()
        self.mesh(frame, [tuple(v.co + Vector(center)) for v in bm.verts],
                  [[v.index for v in f.verts] for f in bm.faces], mat)
        bm.free()

    def lathe(self, frame, profile, mat, segments=20, squash=(1.0, 1.0), ripple=(0, 0.0)):
        """Revolves (radius, y) points around the frame's y axis; upward runs face outwards."""
        verts, faces = [], []
        for r, y in profile:
            for i in range(segments):
                a = 2 * math.pi * i / segments
                k = r * (1.0 + ripple[1] * math.cos(ripple[0] * a))
                verts.append((k * math.cos(a) * squash[0], y, k * math.sin(a) * squash[1]))
        for p in range(len(profile) - 1):
            for i in range(segments):
                j = (i + 1) % segments
                a, b = p * segments, (p + 1) * segments
                if profile[p][0] < 1e-5:
                    faces.append((a, b + i, b + j))
                elif profile[p + 1][0] < 1e-5:
                    faces.append((a + i, b, a + j))
                else:
                    faces.append((a + i, b + i, b + j, a + j))
        self.mesh(frame, verts, faces, mat)

    def stairs(self, frame, risers, rise, run, width, tread, riser, nosing=None):
        """Steps going down along +t from the frame origin, walkable through a hidden ramp."""
        for i in range(risers):
            y0, y1, t = -(i + 1) * rise, -i * rise, i * run
            self.poly([frame.at(t, y0, 0), frame.at(t, y0, width), frame.at(t, y1, width),
                       frame.at(t, y1, 0)], frame.dir(1, 0, 0), riser)
            if i < risers - 1:
                self.poly([frame.at(t, y0, 0), frame.at(t + run, y0, 0),
                           frame.at(t + run, y0, width), frame.at(t, y0, width)],
                          (0, 1, 0), tread)
            if nosing:
                self.box_in(frame, t - 0.03, t + 0.022, y1 - 0.03, y1 + 0.002, 0, width, nosing)
        self.poly([frame.at(0, 0, 0), frame.at(risers * run, -risers * rise, 0),
                   frame.at(risers * run, -risers * rise, width), frame.at(0, 0, width)],
                  (0, 1, 0), None, True)

    def ladder(self, foot, top, across, width, mat, radius=0.02, spacing=0.3, first=0.3):
        """Two rails from foot to top (center points) with rungs; across is the rung direction."""
        foot, top, side = Vector(foot), Vector(top), Vector(across).normalized() * (width / 2)
        for s in (-1, 1):
            self.tube(foot + side * s, top + side * s, radius, mat, 8, caps=True)
        length, d = (top - foot).length, first
        while d < length - 0.08:
            c = foot.lerp(top, d / length)
            self.tube(c - side, c + side, radius * 0.8, mat, 8)
            d += spacing

    def light(self, x, y, z, energy, color=NEUTRAL, radius=0.08):
        """Invisible helper light that only exists in the bake."""
        self.lights.append(((x, y, z), energy, color, radius))

    def slab(self, x0, x1, z0, z1, y, up, mat, solid=True):
        for xa, xb in spans(x0, x1):
            for za, zb in spans(z0, z1):
                self.poly(
                    [(xa, y, za), (xb, y, za), (xb, y, zb), (xa, y, zb)],
                    (0, 1 if up else -1, 0), mat, solid,
                )

    def floor(self, *rect, y=FLOOR, mat="carpet"):
        self.slab(*rect, y, True, mat)

    def ceil(self, *rect, y=None, mat="ceiling"):
        self.slab(*rect, self.ceiling if y is None else y, False, mat)

    def box_in(self, w, t0, t1, y0, y1, d0, d1, mat, solid=False, skip=""):
        """Box in a wall frame. skip: b(ack) f(ront) l(ow t) r(high t) u(p) d(own)."""
        def face(key, pts, n):
            if key not in skip:
                self.poly([w.at(*p) for p in pts], w.dir(*n), mat, solid)
        for ta, tb in spans(t0, t1):
            face("f", [(ta, y0, d1), (tb, y0, d1), (tb, y1, d1), (ta, y1, d1)], (0, 0, 1))
            face("b", [(ta, y0, d0), (tb, y0, d0), (tb, y1, d0), (ta, y1, d0)], (0, 0, -1))
            face("u", [(ta, y1, d0), (tb, y1, d0), (tb, y1, d1), (ta, y1, d1)], (0, 1, 0))
            face("d", [(ta, y0, d0), (tb, y0, d0), (tb, y0, d1), (ta, y0, d1)], (0, -1, 0))
        face("l", [(t0, y0, d0), (t0, y1, d0), (t0, y1, d1), (t0, y0, d1)], (-1, 0, 0))
        face("r", [(t1, y0, d0), (t1, y1, d0), (t1, y1, d1), (t1, y0, d1)], (1, 0, 0))

    def box(self, x0, x1, y0, y1, z0, z1, mat, solid=False, skip=""):
        """World-aligned box; f/b are +z/-z, l/r are -x/+x."""
        self.box_in(Wall((x0, 0), (x1, 0), (0, 1)), 0, x1 - x0, y0, y1, z0, z1, mat, solid, skip)

    def wall(self, a, b, normal, y0=FLOOR, y1=None, openings=(), mat="wall",
             base=True, rail=False, wainscot=False, trim="white"):
        """Single-sided wall with floor-standing openings [(t0, t1, top)]."""
        y1 = self.ceiling if y1 is None else y1
        w = Wall(a, b, normal)
        t = 0.0
        solid_runs = []
        for o0, o1, top in sorted(openings):
            if o0 > t + 1e-4:
                solid_runs.append((t, o0))
            if top < y1 - 1e-4:
                self.poly([w.at(o0, top), w.at(o1, top), w.at(o1, y1), w.at(o0, y1)],
                          w.dir(0, 0, 1), mat, True)
            t = o1
        if t < w.length - 1e-4:
            solid_runs.append((t, w.length))
        for r0, r1 in solid_runs:
            for ta, tb in spans(r0, r1):
                self.poly([w.at(ta, y0), w.at(tb, y0), w.at(tb, y1), w.at(ta, y1)],
                          w.dir(0, 0, 1), mat, True)
            if wainscot:
                self.box_in(w, r0, r1, y0, y0 + 0.92, 0, 0.015, "wood", skip="bdu")
                self.box_in(w, r0, r1, y0 + 0.92, y0 + 0.98, 0, 0.04, "wood", skip="b")
                self.box_in(w, r0, r1, y0, y0 + 0.12, 0.015, 0.03, "wood", skip="bd")
                count = max(1, round((r1 - r0) / 0.7))
                for i in range(count + 1):
                    c = r0 + 0.035 + (r1 - r0 - 0.07) * i / count
                    self.box_in(w, c - 0.035, c + 0.035, y0 + 0.12, y0 + 0.92, 0.015, 0.028,
                                "wood", skip="bud")
            elif base:
                self.box_in(w, r0, r1, y0, y0 + 0.07, 0, 0.012, trim, skip="bd")
            if rail and r1 - r0 > 1.2:
                self.box_in(w, r0 + 0.5, r1 - 0.5, y0 + 0.28, y0 + 0.33, 0, 0.012, "wood", skip="b")
        return w

    def portal(self, w, t0, t1, top, depth, floor_mat="carpet", jamb_mat="wall", floor=FLOOR):
        """Lines a doorway going depth meters behind wall w (away from the room)."""
        self.poly([w.at(t0, floor), w.at(t0, top), w.at(t0, top, -depth), w.at(t0, floor, -depth)],
                  w.dir(1, 0, 0), jamb_mat, True)
        self.poly([w.at(t1, floor), w.at(t1, top), w.at(t1, top, -depth), w.at(t1, floor, -depth)],
                  w.dir(-1, 0, 0), jamb_mat, True)
        self.poly([w.at(t0, top), w.at(t1, top), w.at(t1, top, -depth), w.at(t0, top, -depth)],
                  (0, -1, 0), jamb_mat, True)
        self.poly([w.at(t0, floor), w.at(t1, floor), w.at(t1, floor, -depth), w.at(t0, floor, -depth)],
                  (0, 1, 0), floor_mat, True)

    def casing(self, w, t0, t1, top, mat="wood", floor=FLOOR):
        self.box_in(w, t0 - 0.08, t0, floor, top + 0.08, 0, 0.045, mat, skip="bd")
        self.box_in(w, t1, t1 + 0.08, floor, top + 0.08, 0, 0.045, mat, skip="bd")
        self.box_in(w, t0, t1, top, top + 0.08, 0, 0.045, mat, skip="blr")

    def door(self, w, center, width=0.92, height=2.08, depth=0.1, hinge_left=True,
             trim="wood", leaf="door", knob="brass", panels=True, floor=FLOOR):
        t0, t1, top = center - width / 2, center + width / 2, floor + height
        self.portal(w, t0, t1, top, depth, jamb_mat=trim, floor=floor)
        self.casing(w, t0, t1, top, trim, floor)
        self.poly([w.at(t0, floor, -depth), w.at(t1, floor, -depth), w.at(t1, top, -depth),
                   w.at(t0, top, -depth)], w.dir(0, 0, 1), leaf, True)
        k = t1 - 0.075 if hinge_left else t0 + 0.075
        if panels:
            for y0, y1 in ((0.18, 0.86), (1.06, 1.90)):
                self.box_in(w, t0 + 0.14, t1 - 0.14, floor + y0, floor + y1, -depth, -depth + 0.015,
                            leaf, skip="b")
            self.box_in(w, center - 0.07, center + 0.07, floor + 1.50, floor + 1.57, -depth + 0.015,
                        -depth + 0.021, knob, skip="b")
            self.box_in(w, k - 0.03, k + 0.03, floor + 0.86, floor + 1.08, -depth, -depth + 0.008,
                        knob, skip="b")
        self.box_in(w, k - 0.022, k + 0.022, floor + 0.94, floor + 0.985, -depth + 0.008 * panels,
                    -depth + 0.06, knob, skip="b")

    def lamp(self, x, z, on=True, dim=False, mat=None, y=None):
        """Fluorescent ceiling panel. dim suits narrow halls, where walls are close."""
        x, z = snap(x, z)
        h, y = TILE / 2, self.ceiling if y is None else y
        r = h - 0.045
        for x0, x1, z0, z1 in ((-h, h, -h, -r), (-h, h, r, h), (-h, -r, -r, r), (r, h, -r, r)):
            self.box(x + x0, x + x1, y - 0.02, y, z + z0, z + z1, "trim" if mat else "white", skip="u")
        self.poly([(x - r, y - 0.006, z - r), (x + r, y - 0.006, z - r), (x + r, y - 0.006, z + r),
                   (x - r, y - 0.006, z + r)], (0, -1, 0),
                  (mat or ("lamp_dim" if dim else "lamp_panel")) if on else "dead_panel")

    def vent(self, x, z):
        x, z = snap(x, z)
        y = self.ceiling
        self.poly([(x - .32, y - .003, z - .32), (x + .32, y - .003, z - .32),
                   (x + .32, y - .003, z + .32), (x - .32, y - .003, z + .32)], (0, -1, 0), "dark")
        for h in (0.34, 0.255, 0.17, 0.085):
            r = h - 0.068
            for x0, x1, z0, z1 in ((-h, h, -h, -r), (-h, h, r, h), (-h, -r, -r, r), (r, h, -r, r)):
                self.box(x + x0, x + x1, y - 0.025, y, z + z0, z + z1, "white", skip="u")

    def column(self, x, z, size=0.55, mat="wall", floor=FLOOR):
        s = size / 2
        self.box(x - s, x + s, floor, self.ceiling, z - s, z + s, mat, solid=True, skip="ud")
        b = s + 0.012
        self.box(x - b, x + b, floor, floor + 0.07, z - b, z + b, "white", skip="d")

    def tube(self, p, q, radius, mat, segments=12, caps=False):
        p, q = Vector(p), Vector(q)
        axis = (q - p).normalized()
        side = axis.cross(Vector((0, 1, 0)))
        side = side.normalized() if side.length > 1e-3 else Vector((1, 0, 0))
        up = side.cross(axis)
        ring = [side * math.cos(a) + up * math.sin(a)
                for a in (2 * math.pi * i / segments for i in range(segments))]
        n = max(1, math.ceil((q - p).length / MAX_SPAN))
        for s in range(n):
            a, b = p.lerp(q, s / n), p.lerp(q, (s + 1) / n)
            start = len(self.verts)
            for r in ring:
                self.verts.extend([tuple(a + r * radius), tuple(b + r * radius)])
            for i in range(segments):
                j = (i + 1) % segments
                self.faces.append(tuple(start + k for k in (2 * i, 2 * i + 1, 2 * j + 1, 2 * j)))
                face = [Vector(self.verts[k]) for k in self.faces[-1]]
                normal = (face[1] - face[0]).cross(face[2] - face[0])
                if normal.dot(ring[i] + ring[j]) < 0:
                    self.faces[-1] = self.faces[-1][::-1]
                self.mats.append(mat)
                self.smooth.append(True)
                self.solid.append(False)
        if caps:
            for c, d in ((p, -axis), (q, axis)):
                self.poly([tuple(c + r * radius) for r in ring], d, mat)

    def bulb(self, x, y, z, normal):
        """Small caged service light mounted on a surface."""
        n = Vector(normal)
        c = Vector((x, y, z))
        self.tube(c, c + n * 0.03, 0.10, "metal", 14, caps=True)
        self.tube(c + n * 0.03, c + n * 0.11, 0.065, "bulb", 14, caps=True)
        self.light(*(c + n * 0.30), 24.0, (1.0, 0.84, 0.72), 0.06)

    def arch(self, x, thickness, half_width, spring, rise, segments=20):
        """Partition across the hall (perpendicular to x) with an elliptical arch opening."""
        zc = (self.z0 + self.z1) / 2
        xa, xb = x - thickness / 2, x + thickness / 2
        y1 = self.ceiling
        curve = [(zc - half_width * math.cos(math.pi * i / segments),
                  FLOOR + spring + rise * math.sin(math.pi * i / segments))
                 for i in range(segments + 1)]
        for fx, nx in ((xa, -1), (xb, 1)):
            for z0, z1 in ((self.z0, zc - half_width), (zc + half_width, self.z1)):
                self.poly([(fx, FLOOR, z0), (fx, FLOOR, z1), (fx, y1, z1), (fx, y1, z0)],
                          (nx, 0, 0), "wall", True)
                w = Wall((fx, z0), (fx, z1), (nx, 0))
                self.box_in(w, 0, z1 - z0, FLOOR, FLOOR + 0.07, 0, 0.012, "white", skip="bd")
            for (z0, h0), (z1, h1) in zip(curve, curve[1:]):
                self.poly([(fx, h0, z0), (fx, h1, z1), (fx, y1, z1), (fx, y1, z0)],
                          (nx, 0, 0), "wall", True)
        for z, nz in ((zc - half_width, 1), (zc + half_width, -1)):
            w = Wall((xa, z), (xb, z), (0, nz))
            self.poly([w.at(0, FLOOR), w.at(thickness, FLOOR), w.at(thickness, FLOOR + spring),
                       w.at(0, FLOOR + spring)], (0, 0, nz), "wall", True)
            self.box_in(w, 0, thickness, FLOOR, FLOOR + 0.07, 0, 0.012, "white", skip="bd")
        start = len(self.verts)
        for z, y in curve:
            self.verts.extend([(xa, y, z), (xb, y, z)])
        for i in range(segments):
            k = start + 2 * i
            pts = [Vector(self.verts[j]) for j in (k, k + 1, k + 3, k + 2)]
            down = Vector((0, FLOOR + spring - 0.5, zc)) - (pts[0] + pts[2]) / 2
            down.x = 0
            f = (k, k + 1, k + 3, k + 2)
            if (pts[1] - pts[0]).cross(pts[2] - pts[0]).dot(down) < 0:
                f = f[::-1]
            self.faces.append(f)
            self.mats.append("wall")
            self.smooth.append(True)
            self.solid.append(True)

    def text(self, body, w, t, y, d, size, mat, mirror=False):
        """Flat lettering standing on a wall."""
        curve = bpy.data.curves.new("tmp_text", "FONT")
        curve.body, curve.size, curve.align_x = body, size, "CENTER"
        obj = bpy.data.objects.new("tmp_text", curve)
        bpy.context.scene.collection.objects.link(obj)
        mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        right = -1 if Vector(w.dir(1, 0, 0)).cross(Vector((0, 1, 0))).dot(Vector(w.dir(0, 0, 1))) < 0 else 1
        right = -right if mirror else right
        for p in mesh.polygons:
            pts = [w.at(t + right * mesh.vertices[i].co.x, y + mesh.vertices[i].co.y, d)
                   for i in p.vertices]
            self.poly(pts, w.dir(0, 0, 1), mat)
        bpy.data.objects.remove(obj)
        bpy.data.curves.remove(curve)

    def to_objects(self, collection, materials, collision=True):
        origin = G(self.origin)

        def make(name, keep, with_materials):
            used, index = [], {}
            for f in keep:
                for v in self.faces[f]:
                    if v not in index:
                        index[v] = len(used)
                        used.append(G(self.verts[v]) - origin)
            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata(used, [], [[index[v] for v in self.faces[f]] for f in keep])
            if with_materials:
                names = sorted({self.mats[f] for f in keep})
                for n in names:
                    mesh.materials.append(materials[n])
                for p, f in zip(mesh.polygons, keep):
                    p.material_index = names.index(self.mats[f])
                    p.use_smooth = self.smooth[f]
            mesh.validate()
            obj = bpy.data.objects.new(name, mesh)
            obj.location = origin
            collection.objects.link(obj)
            return obj

        visual = make(self.name, [i for i, m in enumerate(self.mats) if m], True)
        for position, energy, color, radius in self.lights:
            light = bpy.data.lights.new(self.name + "_light", "POINT")
            light.energy, light.color, light.shadow_soft_size = energy, color, radius
            obj = bpy.data.objects.new(light.name, light)
            obj.location = G(position)
            collection.objects.link(obj)
        if collision:
            col = make(self.name + "_col-colonly", [i for i, s in enumerate(self.solid) if s], False)
            col.hide_render = True
            col.display_type = "WIRE"
        return visual


N, S, E, W = (0, -1), (0, 1), (1, 0), (-1, 0)  # Wall normals, as (x, z).
