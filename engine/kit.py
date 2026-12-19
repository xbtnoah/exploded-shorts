"""Object kit: build ANY object in the house style.

Every helper here bakes in the rules from docs/STYLE.md, so an object Claude
writes for a new topic (a router, a fuel pump, a drill bit, a toaster) looks
like it belongs in the same film as everything else.

Typical use inside a template or scene script:

    from engine import kit
    body = kit.rounded_box("Router", (1.6, 1.0, 0.25), (0, 0, 0.125), kit.M.plastic("white"))
    kit.vents(body, face="+z", rows=6, length=0.9)
    kit.antenna_row(body, 4)
    kit.decal(body, "WIFI 7", face="+y")
    kit.cutaway(body, plane="x", keep="-")          # orange-rimmed section
"""
import math

import bpy

from engine.core import box, color, cylinder, mat, smooth

# --------------------------------------------------------------------------- materials


class M:
    """Material presets. Few materials per object: 2-4, never more than 5."""

    @staticmethod
    def plastic(c="white"):
        return mat(f"plastic_{c}", c, rough=0.55)

    @staticmethod
    def painted(c="panel"):
        return mat(f"painted_{c}", c, rough=0.42, metal=0.15)

    @staticmethod
    def steel():
        return mat("steel", "steel", rough=0.32, metal=1.0)

    @staticmethod
    def copper():
        return mat("copper", "copper", rough=0.3, metal=1.0)

    @staticmethod
    def rubber(c="dark"):
        return mat(f"rubber_{c}", c, rough=0.85)

    @staticmethod
    def glass():
        return mat("glass", "white", rough=0.05, alpha=0.25)

    @staticmethod
    def pcb():
        return mat("pcb", "pcb", rough=0.5)

    @staticmethod
    def fluid(kind="oil"):
        c = {"oil": "#3A2414", "fuel": "#F2B43A", "water": "#3BA3FF", "gas": "#BFE3FF"}.get(kind, kind)
        return mat(f"fluid_{kind}", c, rough=0.15, alpha=0.9 if kind == "water" else 1.0)

    @staticmethod
    def glow(c="accent", strength=3.0):
        return mat(f"glow_{c}_{strength}", c, rough=0.4, emit=c, emit_strength=strength)

    @staticmethod
    def cap():
        """The colour of every cut face: the signature section look."""
        return mat("section_cap", "cap", rough=0.5)


# --------------------------------------------------------------------------- shapes

BEVEL = 0.035  # bevel as a share of the smallest dimension: no sharp edges, ever


def rounded_box(name, size, loc=(0, 0, 0), material=None, round_=BEVEL, hollow=None):
    """hollow=wall thickness -> a shell (enclosures, housings, walls), so a
    cutaway shows a thin accent rim and the parts inside, not a solid block."""
    b = box(name, size, loc, material)
    if hollow:
        # solidify FIRST, bevel after: gives a clean shell the cut can slice
        s = b.modifiers.new("wall", "SOLIDIFY")
        s.thickness = hollow
        s.offset = -1
    smooth(b, bevel=min(size) * round_ * 3, segments=3)
    return b


def tube(name, radius, length, loc=(0, 0, 0), axis="z", material=None, wall=0.0):
    rot = {"x": (0, 90, 0), "y": (90, 0, 0), "z": (0, 0, 0)}[axis]
    t = cylinder(name, radius, length, loc, rot, material)
    if wall:
        s = t.modifiers.new("wall", "SOLIDIFY")
        s.thickness = wall
    b = t.modifiers.new("bevel", "BEVEL")
    b.width = min(radius, length) * 0.06
    b.segments = 2
    b.limit_method = "ANGLE"
    return t


def tank(name, radius, height, loc=(0, 0, 0), material=None, wall=0.06):
    """Upright tank with domed ends, hollow so a cutaway shows inside."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=loc, segments=64, ring_count=32)
    t = bpy.context.active_object
    t.name = name
    t.scale = (1, 1, 1)
    # stretch the middle ring: scale verts above/below the equator apart
    for v in t.data.vertices:
        v.co.z += (height / 2 - radius) * (1 if v.co.z > 0 else -1)
    smooth(t)
    s = t.modifiers.new("wall", "SOLIDIFY")
    s.thickness = wall
    if material:
        t.data.materials.append(material)
    return t


def pipe_path(name, points, radius=0.08, material=None):
    """A pipe through 3D points with soft bends (curve with bevel)."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 6
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(points) - 1)
    for p, co in zip(sp.bezier_points, points):
        p.co = co
        p.handle_left_type = p.handle_right_type = "AUTO"
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    cu.materials.append(material or M.steel())
    return o


# --------------------------------------------------------------------------- details
# Detail is modelled, not textured: buttons, screws, vents, panel lines, labels.

def _face_frame(obj, face):
    """Centre and size of a box-like object's face, plus its outward axis."""
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    mn = (min(xs), min(ys), min(zs))
    mx = (max(xs), max(ys), max(zs))
    axis = "xyz".index(face[1])
    sign = 1 if face[0] == "+" else -1
    centre = [(a + b) / 2 for a, b in zip(mn, mx)]
    centre[axis] = mx[axis] if sign > 0 else mn[axis]
    dims = [b - a for a, b in zip(mn, mx)]
    return centre, dims, axis, sign


def screws(obj, face="+z", inset=0.08, r=0.025):
    """Four screw heads near the corners of a face."""
    c, d, ax, sg = _face_frame(obj, face)
    others = [i for i in range(3) if i != ax]
    for a in (-1, 1):
        for b in (-1, 1):
            loc = list(c)
            loc[others[0]] += a * (d[others[0]] / 2 - inset)
            loc[others[1]] += b * (d[others[1]] / 2 - inset)
            loc[ax] += sg * 0.005
            rot = {0: (0, 90, 0), 1: (90, 0, 0), 2: (0, 0, 0)}[ax]
            s = cylinder("screw", r, 0.012, tuple(loc), rot, M.steel(), verts=16)
            s.parent = obj


def vents(obj, face="+z", rows=6, length=0.6, slot=0.035, gap=0.07):
    """A row of dark slots: reads instantly as 'electronics inside'."""
    c, d, ax, sg = _face_frame(obj, face)
    others = [i for i in range(3) if i != ax]
    start = -(rows - 1) * gap / 2
    for i in range(rows):
        size = [0, 0, 0]
        size[ax] = 0.01
        size[others[0]] = length
        size[others[1]] = slot
        loc = list(c)
        loc[others[1]] += start + i * gap
        loc[ax] += sg * 0.004
        v = rounded_box("vent", tuple(size), tuple(loc), M.rubber("dark"), round_=0.2)
        v.parent = obj


def buttons(obj, face="+z", n=3, r=0.04, colours=("accent", "white", "dark")):
    c, d, ax, sg = _face_frame(obj, face)
    others = [i for i in range(3) if i != ax]
    for i in range(n):
        loc = list(c)
        loc[others[0]] += (i - (n - 1) / 2) * r * 3
        loc[ax] += sg * 0.01
        rot = {0: (0, 90, 0), 1: (90, 0, 0), 2: (0, 0, 0)}[ax]
        b = cylinder("button", r, 0.02, tuple(loc), rot, M.plastic(colours[i % len(colours)]), verts=24)
        b.parent = obj


def leds(obj, face="+y", n=4, r=0.015):
    c, d, ax, sg = _face_frame(obj, face)
    others = [i for i in range(3) if i != ax]
    for i in range(n):
        loc = list(c)
        loc[others[0]] += (i - (n - 1) / 2) * r * 5
        loc[ax] += sg * 0.004
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=tuple(loc), segments=12, ring_count=8)
        l = bpy.context.active_object
        l.data.materials.append(M.glow("accent", 4))
        l.parent = obj


def antenna_row(obj, n=4, height=0.9, r=0.035):
    """Router-style antennas along the back (+y) top edge."""
    c, d, ax, sg = _face_frame(obj, "+z")
    for i in range(n):
        x = c[0] + (i - (n - 1) / 2) * d[0] / (n + 0.5)
        a = tube(f"antenna{i}", r, height, (x, c[1] + d[1] * 0.38, c[2] + height / 2), "z", M.plastic("white"))
        a.parent = obj


def decal(obj, text, face="+y", size=0.08, colour="ink", offset=(0, 0)):
    """Small printed text on a surface (model numbers, warnings, brand).
    Real objects are covered in tiny labels; they sell 'this is a real thing'."""
    c, d, ax, sg = _face_frame(obj, face)
    cu = bpy.data.curves.new("decal", "FONT")
    cu.body = text
    cu.size = size
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.extrude = 0.0015
    t = bpy.data.objects.new("decal_" + text[:12], cu)
    bpy.context.scene.collection.objects.link(t)
    others = [i for i in range(3) if i != ax]
    loc = list(c)
    loc[others[0]] += offset[0]
    loc[others[1]] += offset[1]
    loc[ax] += sg * 0.003
    t.location = loc
    # face the text outward
    rot = {("x", 1): (90, 0, 90), ("x", -1): (90, 0, -90), ("y", 1): (90, 0, 180),
           ("y", -1): (90, 0, 0), ("z", 1): (0, 0, 0), ("z", -1): (180, 0, 0)}["xyz"[ax], sg]
    t.rotation_euler = [math.radians(a) for a in rot]
    cu.materials.append(mat(f"decal_{colour}", colour, rough=0.6))
    t.parent = obj
    return t


def badge(obj, face="+y", r=0.12, offset=(0, 0)):
    """Round brand badge in the accent colour (put your logo here)."""
    c, d, ax, sg = _face_frame(obj, face)
    others = [i for i in range(3) if i != ax]
    loc = list(c)
    loc[others[0]] += offset[0]
    loc[others[1]] += offset[1]
    loc[ax] += sg * 0.006
    rot = {0: (0, 90, 0), 1: (90, 0, 0), 2: (0, 0, 0)}[ax]
    b = cylinder("badge", r, 0.01, tuple(loc), rot, M.glow("accent", 0.6), verts=48)
    b.parent = obj
    return b


# --------------------------------------------------------------------------- section cut

def _solver(mod):
    # Manifold (Blender 4.5+) cuts hollow, bevelled shells reliably; Exact
    # silently gives up on them. Older Blender: fall back to the fast solver.
    for name in ("EXACT",):
        try:
            mod.solver = name
            return
        except TypeError:
            continue

def cutaway(obj, plane="x", keep="-", at=0.0, animate=None, also=(), skip=("antenna",)):
    """Slice an object open. The cut faces get the section-cap colour, which is
    THE signature of this style: every cut edge glows accent-orange/teal.

    plane: axis the cut is perpendicular to. keep: which side stays ("-" or "+").
    animate: (t0, t1) seconds -> the cut sweeps in over that time.
    also: other objects to cut with the same plane (parts that cross the cut).
    skip: name prefixes of children that stay whole (antennas stick out of the cut).
    """
    from engine.core import sec
    size = 200.0
    sign = 1 if keep == "-" else -1
    loc = [0, 0, 0]
    i = "xyz".index(plane)
    loc[i] = at + sign * size / 2
    cutter = box(f"cutter_{obj.name}", (size, size, size), tuple(loc), M.cap())
    cutter.hide_render = True
    cutter.display_type = "WIRE"
    m = obj.modifiers.new("cut", "BOOLEAN")
    m.operation = "DIFFERENCE"
    m.object = cutter
    _solver(m)
    try:
        m.material_mode = "TRANSFER"  # cut faces take the cutter's (cap) material
    except AttributeError:
        pass
    # details parented to the object (decals, LEDs, vents) are cut with it,
    # otherwise they would float in the air where the half was removed
    for ch in list(obj.children) + list(also):
        if any(ch.name.startswith(p) for p in skip):
            continue
        if ch.type in ("MESH", "FONT", "CURVE") and ch.type == "MESH":
            cm = ch.modifiers.new("cut", "BOOLEAN")
            cm.operation = "DIFFERENCE"
            cm.object = cutter
            _solver(cm)
            try:
                cm.material_mode = "TRANSFER"
            except AttributeError:
                pass
        elif ch.type in ("FONT", "CURVE"):
            ch.hide_render = (ch.matrix_world.translation["xyz".index(plane)] - at) * sign > 0
    if animate:
        start = list(cutter.location)
        start[i] += sign * size  # starts outside the object: nothing cut
        cutter.location = start
        cutter.keyframe_insert("location", frame=sec(animate[0]))
        cutter.location = loc
        cutter.keyframe_insert("location", frame=sec(animate[1]))
    return cutter


# --------------------------------------------------------------------------- effects

def wave_shells(origin, n=5, r_max=6.0, t0=0.0, period=1.2, seconds=6.0, colour="wave"):
    """Signal / sound / radio: translucent spherical shells that grow out of a
    source and fade, looping. Thin bright rim, mostly see-through."""
    from engine.core import sec
    shells = []
    m = bpy.data.materials.new("wave")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.08
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = color(colour)
    em.inputs["Strength"].default_value = 4.0
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    rim = nt.nodes.new("ShaderNodeMapRange")
    rim.inputs["From Min"].default_value = 0.88
    rim.inputs["To Min"].default_value = 0.0  # barely-there body...
    rim.inputs["To Max"].default_value = 1.0    # ...bright thin rim at the edge
    nt.links.new(lw.outputs["Facing"], rim.inputs["Value"])
    nt.links.new(rim.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    try:
        m.surface_render_method = "BLENDED"
    except AttributeError:
        m.blend_method = "BLEND"
    for k in range(n):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=origin, segments=48, ring_count=24)
        s = bpy.context.active_object
        s.name = f"wave{k}"
        for p in s.data.polygons:
            p.use_smooth = True
        s.data.materials.append(m)
        s.visible_shadow = False
        # each shell: born small, grows to r_max over n*period, then restarts
        life = n * period
        t = t0 + k * period
        while t < seconds + life:
            s.scale = (0.05,) * 3
            s.keyframe_insert("scale", frame=sec(max(0, t)))
            s.scale = (r_max,) * 3
            s.keyframe_insert("scale", frame=sec(max(0, t + life)) - 1)
            t += life
        shells.append(s)
    return shells


def particles_along(name, points, count=40, radius=0.03, colour="accent", seconds=6.0, speed=0.25):
    """Flow: glowing dots travelling along a path (fuel in a pipe, electrons in a
    wire, packets in a cable). speed = path lengths per second."""
    from engine.core import sec
    cu = bpy.data.curves.new(name + "_path", "CURVE")
    cu.dimensions = "3D"
    sp = cu.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for p, co in zip(sp.points, points):
        p.co = (*co, 1)
    path = bpy.data.objects.new(name + "_path", cu)
    bpy.context.scene.collection.objects.link(path)
    cu.use_path = True
    cu.path_duration = 100
    m = M.glow(colour, 4)
    dots = []
    for i in range(count):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, segments=12, ring_count=8)
        d = bpy.context.active_object
        d.name = f"{name}_dot{i}"
        d.data.materials.append(m)
        c = d.constraints.new("FOLLOW_PATH")
        c.target = path
        c.use_fixed_location = True
        # one lap takes 1/speed seconds; dots are spread evenly along the path
        lap = 1.0 / max(speed, 1e-3)
        t_start = -(i / count) * lap
        c.offset_factor = 0.0
        c.keyframe_insert("offset_factor", frame=round(t_start * bpy.context.scene.render.fps) + 1)
        c.offset_factor = 1.0
        c.keyframe_insert("offset_factor", frame=round((t_start + lap) * bpy.context.scene.render.fps) + 1)
        from engine.core import loop_linear
        loop_linear(d)
        dots.append(d)
    return path, dots


def wave_field(origin, wavelength=0.8, speed=1.1, width=0.022, strength=4.0, reach=9.0,
               colour="wave", skip=("wave", "cutter", "glow", "ui", "winglass")):
    """THE signal look of the reference: thin bright rings that sweep over every
    surface (table, floor, sofa, walls) as the wave passes, like light ripples.

    Patches every material already in the scene, so call it LAST in build().
    origin: the transmitter. wavelength: metres between rings. speed: m/s.
    """
    fps = bpy.context.scene.render.fps
    ng = bpy.data.node_groups.new("WaveField", "ShaderNodeTree")
    ng.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader")
    ng.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    N, L = ng.nodes, ng.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    geo = N.new("ShaderNodeNewGeometry")
    org = N.new("ShaderNodeCombineXYZ")
    for i, v in enumerate(origin):
        org.inputs[i].default_value = v
    dist = N.new("ShaderNodeVectorMath")
    dist.operation = "DISTANCE"
    L.new(geo.outputs["Position"], dist.inputs[0])
    L.new(org.outputs[0], dist.inputs[1])
    tm = N.new("ShaderNodeValue")
    tm.name = "time"
    fc = tm.outputs[0].driver_add("default_value")
    fc.driver.type = "SCRIPTED"
    fc.driver.expression = f"frame/{fps}"

    def math(op, a, b=None, clamp=False):
        n = N.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        for k, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[k].default_value = x
            else:
                L.new(x, n.inputs[k])
        return n.outputs[0]

    front = math("MULTIPLY", tm.outputs[0], speed)             # how far the first ring got
    phase = math("DIVIDE", math("SUBTRACT", front, dist.outputs["Value"]), wavelength)
    fr = math("FRACT", phase)
    band = N.new("ShaderNodeMapRange")                        # 1 right at the ring, 0 behind it
    band.interpolation_type = "SMOOTHSTEP"
    band.inputs["From Min"].default_value = 0.0
    band.inputs["From Max"].default_value = width / wavelength
    band.inputs["To Min"].default_value = 1.0
    band.inputs["To Max"].default_value = 0.0
    L.new(fr, band.inputs["Value"])
    reached = math("GREATER_THAN", phase, 0.0)                # no rings ahead of the front
    fade = N.new("ShaderNodeMapRange")
    fade.inputs["From Min"].default_value = 0.0
    fade.inputs["From Max"].default_value = reach
    fade.inputs["To Min"].default_value = 1.0
    fade.inputs["To Max"].default_value = 0.0
    L.new(dist.outputs["Value"], fade.inputs["Value"])
    amt = math("MULTIPLY", math("MULTIPLY", band.outputs["Result"], reached), fade.outputs["Result"])
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = color(colour)
    L.new(math("MULTIPLY", amt, strength), em.inputs["Strength"])
    add = N.new("ShaderNodeAddShader")
    L.new(gi.outputs[0], add.inputs[0])
    L.new(em.outputs[0], add.inputs[1])
    L.new(add.outputs[0], go.inputs[0])

    for m in bpy.data.materials:
        if not m.use_nodes or any(m.name.startswith(k) for k in skip):
            continue
        out = next((n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if not out or not out.inputs["Surface"].links:
            continue
        src = out.inputs["Surface"].links[0].from_socket
        g = m.node_tree.nodes.new("ShaderNodeGroup")
        g.node_tree = ng
        m.node_tree.links.new(src, g.inputs[0])
        m.node_tree.links.new(g.outputs[0], out.inputs["Surface"])
    return ng
