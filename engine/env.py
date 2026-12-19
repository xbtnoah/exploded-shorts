"""Environments: the small world around the hero object (docs/STYLE.md, rule 6).

All procedural: no downloads, renders anywhere. Each function builds a setting
centred on the origin and returns nothing important; call it first in a scene.

    from engine import env
    env.seabed()            # sand ripples, rocks, weeds, water surface above
    env.room()              # floor, two walls, window, sofa, lamp, plant
    env.street()            # road, pavements, buildings with windows, cars
    env.studio()            # clean gradient backdrop (product shots)
"""
import math
import random

import bpy

from engine.core import box, color, cylinder, empty, mat, smooth, sun, world
from engine import kit
from engine.kit import M


def _seeded(seed):
    return random.Random(seed)


# --------------------------------------------------------------------------- materials

def _sand_material():
    """Sand with long soft ripples and dark pits, like the reference sea floor."""
    m = bpy.data.materials.new("sand_ripples")
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Roughness"].default_value = 0.95
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.inputs["Scale"].default_value = 0.9
    wave.inputs["Distortion"].default_value = 6.0
    wave.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = color("sand_dark")
    ramp.color_ramp.elements[1].color = color("sand")
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    # pits: voronoi cells, only the smallest distances go dark
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 3.5
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    pit = nt.nodes.new("ShaderNodeMapRange")
    pit.inputs["From Min"].default_value = 0.0
    pit.inputs["From Max"].default_value = 0.07
    pit.inputs["To Min"].default_value = 0.45
    pit.inputs["To Max"].default_value = 1.0
    nt.links.new(vor.outputs["Distance"], pit.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    nt.links.new(ramp.outputs["Color"], mul.inputs[6])
    nt.links.new(pit.outputs["Result"], mul.inputs[7])
    nt.links.new(mul.outputs[2], p.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    m.diffuse_color = color("sand")
    return m


def _water_surface_material():
    m = bpy.data.materials.new("water_surface")
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = color("water")
    p.inputs["Roughness"].default_value = 0.15
    p.inputs["Alpha"].default_value = 0.55
    try:
        m.surface_render_method = "BLENDED"
    except AttributeError:
        m.blend_method = "BLEND"
    m.diffuse_color = color("water")[:3] + (0.5,)
    return m


# --------------------------------------------------------------------------- settings

def studio():
    world()
    sun((50, 0, 35), 3.0)
    g = box("Floor", (80, 80, 0.02), (0, 0, -0.01), mat("studio_floor", "ground", 0.8))
    return g


def seabed(size=60, depth=14, seed=3, weeds=60, rocks=90, haze=False):
    """Sea floor scene. The camera usually sits just above the sand."""
    world("water", "ocean", 0.8)
    sun((40, 0, 30), 2.2)
    rnd = _seeded(seed)
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Seabed"
    floor.data.materials.append(_sand_material())
    # gentle dunes
    sub = floor.modifiers.new("sub", "SUBSURF")
    sub.subdivision_type = "SIMPLE"
    sub.levels = sub.render_levels = 5
    tex = bpy.data.textures.new("dunes", "CLOUDS")
    tex.noise_scale = 6.0
    disp = floor.modifiers.new("dunes", "DISPLACE")
    disp.texture = tex
    disp.strength = 0.35
    for p in floor.data.polygons:
        p.use_smooth = True

    rock_m = mat("rock", "#8C8A83", 0.9)
    for i in range(rocks):
        x, y = rnd.uniform(-size / 2.5, size / 2.5), rnd.uniform(-size / 2.5, size / 2.5)
        if abs(y) < 1.2 and abs(x) < 8:      # keep the middle lane clear
            continue
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rnd.uniform(0.05, 0.35),
                                              location=(x, y, 0.02))
        r = bpy.context.active_object
        r.scale = (1, rnd.uniform(0.6, 1.2), rnd.uniform(0.35, 0.6))
        r.rotation_euler = (0, 0, rnd.uniform(0, 6.3))
        r.data.materials.append(rock_m)
    weed_cols = ["#3E8E5A", "#C2457A", "#7A4CC2", "#D8833A"]
    for i in range(weeds):
        x, y = rnd.uniform(-size / 3, size / 3), rnd.uniform(-size / 3, size / 3)
        if abs(y) < 1.5 and abs(x) < 8:
            continue
        h = rnd.uniform(0.3, 1.2)
        wm = mat(f"weed{i % 4}", weed_cols[i % 4], 0.7)
        for k in range(rnd.randint(2, 4)):
            bpy.ops.mesh.primitive_cone_add(radius1=0.03, radius2=0.005, depth=h,
                                            location=(x + rnd.uniform(-0.1, 0.1), y + rnd.uniform(-0.1, 0.1), h / 2))
            w = bpy.context.active_object
            w.rotation_euler = (rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), 0)
            w.data.materials.append(wm)
    # water surface far above: catches light, gives the "underwater" read
    bpy.ops.mesh.primitive_plane_add(size=size * 2, location=(0, 0, depth))
    surf = bpy.context.active_object
    surf.name = "WaterSurface"
    surf.data.materials.append(_water_surface_material())
    surf.visible_shadow = False
    # depth haze (slow in Cycles on CPU; looks great on a GPU)
    vol = bpy.context.scene.world.node_tree
    if haze:
        out = [n for n in vol.nodes if n.type == "OUTPUT_WORLD"][0]
        sc = vol.nodes.new("ShaderNodeVolumeScatter")
        sc.inputs["Density"].default_value = 0.012
        sc.inputs["Color"].default_value = color("water")
        vol.links.new(sc.outputs[0], out.inputs["Volume"])
    return floor


def room(seed=5, width=9.0, depth=7.0, height=3.2, window=True, mood="evening"):
    """Living-room corner: the camera looks into the corner from the open sides.
    Walls are cut open (doll's-house style) with the section-cap rim on top.
    mood "evening" (default, like the reference): dark blue night outside, warm
    lamps inside, strong contrast. mood "day": bright and flat."""
    evening = mood == "evening"
    if evening:
        world("#0E1626", "#05070C", 0.35)
        sun((60, 0, -30), 0.25)
    else:
        world("sky_top", "wall", 0.6)
        sun((60, 0, -30), 2.0)
    rnd = _seeded(seed)
    wall_m = M.painted("wall")
    box("Floor", (width, depth, 0.1), (0, 0, -0.05), mat("floor", "floor", 0.6))
    # planks
    for i in range(int(width / 0.35)):
        x = -width / 2 + i * 0.35
        box("plank_gap", (0.01, depth, 0.002), (x, 0, 0.001), mat("gap", "#7E5A3A", 0.7))
    back = kit.rounded_box("Back wall", (width, 0.2, height), (0, depth / 2, height / 2), wall_m)
    left = kit.rounded_box("Left wall", (0.2, depth, height), (-width / 2, 0, height / 2), wall_m)
    for w in (back, left):
        box("wall_cap", (w.dimensions.x + 0.01, w.dimensions.y + 0.01, 0.03),
            (w.location.x, w.location.y, height + 0.01), M.cap())
    if window:
        sky = "#27406B" if evening else "sky_top"
        box("Window", (2.2, 0.22, 1.4), (1.5, depth / 2, 1.8), mat("winglass", sky, 0.1, emit=sky, emit_strength=1.2))
        for k in range(1, 3):
            box("Window bar", (0.04, 0.26, 1.4), (1.5 - 1.1 + k * 0.733, depth / 2, 1.8), M.plastic("white"))
        box("Window frame", (2.4, 0.24, 0.08), (1.5, depth / 2 - 0.01, 1.1), M.plastic("white"))
    # sofa
    sofa_m = M.painted("panel")
    kit.rounded_box("Sofa seat", (2.8, 1.0, 0.45), (-1.6, 2.2, 0.35), sofa_m)
    kit.rounded_box("Sofa back", (2.8, 0.25, 0.7), (-1.6, 2.75, 0.8), sofa_m)
    for sx in (-3.05, -0.15):
        kit.rounded_box("Sofa arm", (0.25, 1.0, 0.6), (sx, 2.2, 0.45), sofa_m)
    kit.rounded_box("Cushion", (0.5, 0.2, 0.45), (-0.6, 2.5, 0.75), M.plastic("accent2"))
    # rug, lamp, plant, frame
    box("Rug", (3.2, 2.2, 0.02), (-1.2, 0.6, 0.01), mat("rug", "#C9B79C", 0.9))
    kit.tube("Lamp pole", 0.025, 1.6, (-3.6, 2.9, 0.8), "z", M.painted("dark"))
    bpy.ops.mesh.primitive_cone_add(radius1=0.32, radius2=0.2, depth=0.4, location=(-3.6, 2.9, 1.75))
    shade = bpy.context.active_object
    shade.data.materials.append(mat("shade", "#F3E3C2", 0.6, emit="#FFD9A0", emit_strength=1.5))
    lamp = bpy.data.lights.new("LampLight", "POINT")
    lamp.energy = 260 if evening else 120
    lamp.color = (1.0, 0.82, 0.6)
    lo = bpy.data.objects.new("LampLight", lamp)
    lo.location = (-3.6, 2.9, 1.6)
    bpy.context.scene.collection.objects.link(lo)
    kit.tube("Pot", 0.22, 0.4, (3.6, 2.9, 0.2), "z", M.plastic("white"))
    for k in range(7):
        bpy.ops.mesh.primitive_cone_add(radius1=0.06, radius2=0.0, depth=rnd.uniform(0.6, 1.0),
                                        location=(3.6 + rnd.uniform(-0.1, 0.1), 2.9 + rnd.uniform(-0.1, 0.1), 0.75))
        leaf = bpy.context.active_object
        leaf.rotation_euler = (rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35), 0)
        leaf.data.materials.append(mat("leaf", "#3E8E5A", 0.7))
    box("Frame", (0.6, 0.04, 0.8), (3.4, depth / 2 - 0.12, 2.0), mat("pic", "#5DA9E9", 0.5))
    # bookshelf full of books: the single detail that makes a room read as "lived in"
    sx, sy = -width / 2 + 0.35, -0.6
    shelf_m = M.painted("wood")
    for k in range(5):
        box("Shelf", (0.4, 1.6, 0.04), (sx, sy, 0.3 + k * 0.5), shelf_m)
    for yy in (sy - 0.8, sy + 0.8):
        box("Shelf side", (0.4, 0.04, 2.3), (sx, yy, 1.15), shelf_m)
    book_cols = ["#B83B3B", "#2F5D8C", "#D9A441", "#3E7D5A", "#E8E2D0", "#6B4E8F", "#1F2A38"]
    for k in range(4):
        y = sy - 0.75
        while y < sy + 0.7:
            w = rnd.uniform(0.04, 0.09)
            h = rnd.uniform(0.28, 0.42)
            box("Book", (0.28, w, h), (sx + 0.02, y + w / 2, 0.32 + k * 0.5 + h / 2),
                mat("book%d" % rnd.randrange(len(book_cols)), rnd.choice(book_cols), 0.7))
            y += w + 0.005
    # TV on the back wall
    kit.rounded_box("TV", (1.8, 0.06, 1.0), (-1.6, depth / 2 - 0.14, 2.0), M.painted("dark"))
    box("TV screen", (1.7, 0.01, 0.92), (-1.6, depth / 2 - 0.175, 2.0),
                    mat("ui_tv", "#1B3A5C", 0.2, emit="#3A6EA5", emit_strength=0.6 if evening else 0.2))
    # warm ceiling bounce so the room isn't black outside the lamp's reach
    if evening:
        fill = bpy.data.lights.new("RoomFill", "AREA")
        fill.energy = 220
        fill.size = 5
        fill.color = (1.0, 0.78, 0.55)
        fo = bpy.data.objects.new("RoomFill", fill)
        fo.location = (0, 0, height + 1.5)
        bpy.context.scene.collection.objects.link(fo)
    return back


def street(seed=7, length=40, buildings=10, cars=6):
    """A simple city street: road with markings, pavements, blocky buildings
    with lit windows, parked cars. Good behind phones, cables, cell towers."""
    world()
    sun((50, 0, 30), 3.0)
    rnd = _seeded(seed)
    box("Road", (length, 7, 0.02), (0, 0, 0.0), mat("asphalt", "#3A3F47", 0.85))
    for x in range(-int(length / 2), int(length / 2), 3):
        box("marking", (1.5, 0.15, 0.005), (x, 0, 0.012), mat("mark", "#F2C230", 0.6))
    for sy in (-1, 1):
        box("Pavement", (length, 3, 0.15), (0, sy * 5, 0.07), mat("pave", "#C9CDD3", 0.8))
    cols = ["#E9E2D6", "#D9B99B", "#B7C9D9", "#C9D9B7", "#E0C1C1"]
    x = -length / 2
    while x < length / 2:
        w = rnd.uniform(3, 6)
        h = rnd.uniform(5, 14)
        b = kit.rounded_box("Building", (w - 0.3, 5, h), (x + w / 2, 9.5, h / 2), mat(f"bld{len(cols)}", rnd.choice(cols), 0.8))
        win = mat("win", "#2B3E55", 0.2, emit="#FFD9A0", emit_strength=0.0)
        for fy in range(1, int(h / 1.6)):
            for fx in range(int((w - 0.6) / 1.1)):
                box("window", (0.6, 0.02, 0.8),
                    (x + 0.6 + fx * 1.1, 6.98, fy * 1.6), win)
        x += w
    car_cols = ["#D64545", "#3B6FD6", "#F2F2F2", "#2E2E2E", "#2E9E6B"]
    for i in range(cars):
        cx = -length / 2 + 3 + i * (length - 6) / max(1, cars - 1)
        cy = rnd.choice((-2.2, 2.2))
        if abs(cx) < 7:          # keep the middle free for the hero object and the camera
            continue
        cm = M.painted(car_cols[i % len(car_cols)])
        kit.rounded_box("Car body", (3.8, 1.7, 0.7), (cx, cy, 0.6), cm)
        kit.rounded_box("Car cabin", (2.0, 1.5, 0.55), (cx - 0.2, cy, 1.2), mat("carglass", "#2B3E55", 0.15))
        for wx in (-1.2, 1.2):
            for wy in (-0.8, 0.8):
                kit.tube("wheel", 0.36, 0.25, (cx + wx, cy + wy, 0.36), "y", M.rubber())
    return None


def globe_extras(earth_obj, radius, clouds=True, seed=11):
    """Clouds floating just above the globe surface (reference look)."""
    if not clouds:
        return
    rnd = _seeded(seed)
    cm = mat("cloud", "white", 0.9, alpha=0.6)
    pivot = earth_obj.parent
    for i in range(70):
        lat = rnd.uniform(-60, 70)
        lon = rnd.uniform(-180, 180)
        la, lo = math.radians(lat), math.radians(lon)
        r = radius * 1.012
        loc = (r * math.cos(la) * math.cos(lo), r * math.cos(la) * math.sin(lo), r * math.sin(la))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rnd.uniform(0.03, 0.07), location=loc)
        c = bpy.context.active_object
        c.scale = (rnd.uniform(1.5, 3.5), rnd.uniform(0.6, 1.2), 0.12)
        # flatten against the surface: point local Z along the surface normal
        from mathutils import Vector
        c.rotation_euler = Vector(loc).normalized().to_track_quat("Z", "Y").to_euler()
        c.data.materials.append(cm)
        c.visible_shadow = False
        if pivot:
            c.parent = pivot
