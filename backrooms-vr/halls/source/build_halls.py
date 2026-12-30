"""Builds the north wing hall variations in the current Blender session.

Run inside Blender (Text Editor, or through the Blender MCP):
    exec(compile(open(PATH).read(), PATH, "exec"))
then bake and export with bake_halls.py.

Every coordinate below is a Godot world coordinate (x east, y up, z south), so the
numbers can be compared directly with scenes/levels/main.tscn. G() converts to Blender.
"""
import math

import bpy
from mathutils import Vector

SCENE = "NorthWing"
FLOOR = -0.12      # Floor height of the original level.
HIGH = 2.75        # Ceiling height of the original start corridor.
LOW = 2.55         # Ceiling height of the original rooms.
TILE = 0.718       # Ceiling tile / lamp size used by the original level.
TILE_ORIGIN = (5.281, 4.891)
SEAM_X = (6.8, 11.0)              # Where the new corridor blends into the original bake.
SEAM_GAIN = (1.06, 1.105, 1.35)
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

def make_material(name, color, mottling=0.0, noise_scale=1.5, tiles=False, emission=None, cutoff=None,
                  seam=False):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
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
    if not mottling and not tiles:
        return mat

    geo = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 8
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(geo.outputs["Position"], noise.inputs["Vector"])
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


def make_materials():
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


class Hall:
    def __init__(self, name, x, z, ceiling=LOW, origin_y=FLOOR):
        self.name = name
        self.x0, self.x1 = x
        self.z0, self.z1 = z
        self.ceiling = ceiling
        self.origin = ((x[0] + x[1]) / 2, origin_y, (z[0] + z[1]) / 2)
        self.verts, self.faces, self.mats, self.smooth, self.solid = [], [], [], [], []
        self.lights = []  # Warm point lights used only while baking.

    def poly(self, points, normal, mat, solid=False, smooth=False):
        """Adds one face, flipped if needed so it faces along normal."""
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
             base=True, rail=False, wainscot=False):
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
                self.box_in(w, r0, r1, y0, y0 + 0.07, 0, 0.012, "white", skip="bd")
            if rail and r1 - r0 > 1.2:
                self.box_in(w, r0 + 0.5, r1 - 0.5, y0 + 0.28, y0 + 0.33, 0, 0.012, "wood", skip="b")
        return w

    def portal(self, w, t0, t1, top, depth, floor_mat="carpet", jamb_mat="wall"):
        """Lines a doorway going depth meters behind wall w (away from the room)."""
        self.poly([w.at(t0, FLOOR), w.at(t0, top), w.at(t0, top, -depth), w.at(t0, FLOOR, -depth)],
                  w.dir(1, 0, 0), jamb_mat, True)
        self.poly([w.at(t1, FLOOR), w.at(t1, top), w.at(t1, top, -depth), w.at(t1, FLOOR, -depth)],
                  w.dir(-1, 0, 0), jamb_mat, True)
        self.poly([w.at(t0, top), w.at(t1, top), w.at(t1, top, -depth), w.at(t0, top, -depth)],
                  (0, -1, 0), jamb_mat, True)
        self.poly([w.at(t0, FLOOR), w.at(t1, FLOOR), w.at(t1, FLOOR, -depth), w.at(t0, FLOOR, -depth)],
                  (0, 1, 0), floor_mat, True)

    def casing(self, w, t0, t1, top, mat="wood"):
        self.box_in(w, t0 - 0.08, t0, FLOOR, top + 0.08, 0, 0.045, mat, skip="bd")
        self.box_in(w, t1, t1 + 0.08, FLOOR, top + 0.08, 0, 0.045, mat, skip="bd")
        self.box_in(w, t0, t1, top, top + 0.08, 0, 0.045, mat, skip="blr")

    def door(self, w, center, width=0.92, height=2.08, depth=0.1, hinge_left=True):
        t0, t1, top = center - width / 2, center + width / 2, FLOOR + height
        self.portal(w, t0, t1, top, depth, jamb_mat="wood")
        self.casing(w, t0, t1, top)
        self.poly([w.at(t0, FLOOR, -depth), w.at(t1, FLOOR, -depth), w.at(t1, top, -depth),
                   w.at(t0, top, -depth)], w.dir(0, 0, 1), "door", True)
        for y0, y1 in ((0.18, 0.86), (1.06, 1.90)):
            self.box_in(w, t0 + 0.14, t1 - 0.14, FLOOR + y0, FLOOR + y1, -depth, -depth + 0.015,
                        "door", skip="b")
        k = t1 - 0.075 if hinge_left else t0 + 0.075
        self.box_in(w, k - 0.03, k + 0.03, FLOOR + 0.86, FLOOR + 1.08, -depth, -depth + 0.008,
                    "brass", skip="b")
        self.box_in(w, k - 0.022, k + 0.022, FLOOR + 0.94, FLOOR + 0.985, -depth + 0.008,
                    -depth + 0.06, "brass", skip="b")
        self.box_in(w, center - 0.07, center + 0.07, FLOOR + 1.50, FLOOR + 1.57, -depth + 0.015,
                    -depth + 0.021, "brass", skip="b")

    def lamp(self, x, z, on=True, dim=False):
        """Fluorescent ceiling panel. dim suits narrow halls, where walls are close."""
        x, z = snap(x, z)
        h, y = TILE / 2, self.ceiling
        r = h - 0.045
        for x0, x1, z0, z1 in ((-h, h, -h, -r), (-h, h, r, h), (-h, -r, -r, r), (r, h, -r, r)):
            self.box(x + x0, x + x1, y - 0.02, y, z + z0, z + z1, "white", skip="u")
        self.poly([(x - r, y - 0.006, z - r), (x + r, y - 0.006, z - r), (x + r, y - 0.006, z + r),
                   (x - r, y - 0.006, z + r)], (0, -1, 0),
                  ("lamp_dim" if dim else "lamp_panel") if on else "dead_panel")

    def vent(self, x, z):
        x, z = snap(x, z)
        y = self.ceiling
        self.poly([(x - .32, y - .003, z - .32), (x + .32, y - .003, z - .32),
                   (x + .32, y - .003, z + .32), (x - .32, y - .003, z + .32)], (0, -1, 0), "dark")
        for h in (0.34, 0.255, 0.17, 0.085):
            r = h - 0.068
            for x0, x1, z0, z1 in ((-h, h, -h, -r), (-h, h, r, h), (-h, -r, -r, r), (r, h, -r, r)):
                self.box(x + x0, x + x1, y - 0.025, y, z + z0, z + z1, "white", skip="u")

    def column(self, x, z, size=0.55, mat="wall"):
        s = size / 2
        self.box(x - s, x + s, FLOOR, self.ceiling, z - s, z + s, mat, solid=True, skip="ud")
        b = s + 0.012
        self.box(x - b, x + b, FLOOR, FLOOR + 0.07, z - b, z + b, "white", skip="d")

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
        self.lights.append(tuple(c + n * 0.30))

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

    def text(self, body, w, t, y, d, size, mat):
        """Extruded lettering standing on a wall."""
        curve = bpy.data.curves.new("tmp_text", "FONT")
        curve.body, curve.size, curve.align_x = body, size, "CENTER"
        obj = bpy.data.objects.new("tmp_text", curve)
        bpy.context.scene.collection.objects.link(obj)
        mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        right = -1 if Vector(w.dir(1, 0, 0)).cross(Vector((0, 1, 0))).dot(Vector(w.dir(0, 0, 1))) < 0 else 1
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

        visual = make(self.name, range(len(self.faces)), True)
        for position in self.lights:
            light = bpy.data.lights.new(self.name + "_light", "POINT")
            light.energy, light.color, light.shadow_soft_size = 24.0, (1.0, 0.84, 0.72), 0.06
            obj = bpy.data.objects.new(light.name, light)
            obj.location = G(position)
            collection.objects.link(obj)
        if collision:
            col = make(self.name + "_col-colonly", [i for i, s in enumerate(self.solid) if s], False)
            col.hide_render = True
            col.display_type = "WIRE"
        return visual


# --- Hall variations ---------------------------------------------------------

N, S, E, W = (0, -1), (0, 1), (1, 0), (-1, 0)  # Wall normals, as (x, z).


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
    north = [1.2, 3.6, 8.6, 11.9, 16.2]  # 5.1-6.1 is the way into the service hall.
    service = (5.1, 6.1, FLOOR + 2.1)
    w = h.wall((h.x0, h.z1), (h.x1, h.z1), N, wainscot=True,
               openings=[(c - half, c + half, top) for c in south])
    for i, c in enumerate(south):
        h.door(w, c, hinge_left=i % 2 == 0)
    w = h.wall((h.x0, h.z0), (h.x1, h.z0), S, wainscot=True,
               openings=[(c - half, c + half, top) for c in north] + [service])
    for i, c in enumerate(north):
        h.door(w, c, hinge_left=i % 2 == 1)
    h.casing(w, *service)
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
    h.wall((h.x0, h.z0), (h.x1, h.z0), S, rail=True)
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
         hall_sunken, hall_lobby, hall_service)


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
    materials = make_materials()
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
