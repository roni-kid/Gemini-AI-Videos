"""Modular 3D environment builders for The Realm of Code & Mount Algorithm (Blender 5.3 Cycles OptiX)."""
import bpy
import bmesh
import math
import random
from mathutils import Vector, Euler

from scripts.common.materials import (
    make_armor_material,
    make_emissive_material,
    make_hologram_material,
    make_matte_material,
)


def _new_col(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def _link(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def setup_realm_world(scene, mood="twilight"):
    """Configure atmospheric Realm of Code sky lighting & subtle volumetric haze."""
    world = bpy.data.worlds.new(f"RealmWorld_{mood}")
    scene.world = world
    nt = world.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputWorld")
    out.location = (500, 0)

    bg = nodes.new("ShaderNodeBackground")
    bg.location = (180, 120)

    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-550, 120)
    sep = nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-350, 120)
    links.new(tex_coord.outputs["Generated"], sep.inputs["Vector"])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-100, 120)

    palettes = {
        "night_legend": ((0.006, 0.012, 0.032, 1), (0.02, 0.08, 0.18, 1), 1.0),
        "twilight":     ((0.015, 0.025, 0.065, 1), (0.08, 0.16, 0.34, 1), 1.15),
        "speed_day":    ((0.04, 0.12, 0.28, 1),    (0.18, 0.42, 0.72, 1), 1.35),
        "memory_fog":   ((0.008, 0.035, 0.038, 1), (0.02, 0.14, 0.12, 1), 0.95),
        "ai_storm":     ((0.012, 0.010, 0.028, 1), (0.06, 0.04, 0.14, 1), 0.90),
        "final_climb":  ((0.014, 0.018, 0.045, 1), (0.20, 0.12, 0.06, 1), 1.10),
        "golden_summit":((0.08, 0.05, 0.14, 1),    (0.85, 0.56, 0.16, 1), 1.45),
    }
    c_low, c_high, strength = palettes.get(mood, palettes["twilight"])
    ramp.color_ramp.elements[0].position = 0.05
    ramp.color_ramp.elements[0].color = c_low
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = c_high
    links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world


def build_mount_algorithm_peak(col=None, seed=42):
    """Build colossal terraced Mount Algorithm with glowing binary rivers, ruins & floating islands."""
    col = col or _new_col("Env_MountAlgorithm")
    rng = random.Random(seed)

    mat_rock = make_armor_material("MountRock", (0.10, 0.12, 0.18), metallic=0.18, roughness=0.72, coat=0.05, bump_strength=0.18)
    mat_cyan = make_emissive_material("BinaryRiverCyan", (0.12, 0.86, 1.0), strength=6.5)
    mat_gold = make_emissive_material("SummitGoldGlow", (1.0, 0.78, 0.18), strength=8.0)
    mat_cloud = make_matte_material("CloudDeck", (0.65, 0.74, 0.88), roughness=0.92)

    # Displaced terraced mountain mesh
    mesh = bpy.data.meshes.new("MountAlgorithmMesh")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=48, radius1=95.0, radius2=9.5, depth=130.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=4, use_grid_fill=True)
    for v in bm.verts:
        # Shift base to Z=0, summit to Z=130
        v.co.z += 65.0
        r = math.hypot(v.co.x, v.co.y)
        if v.co.z < 126.0 and r > 6.0:
            ang = math.atan2(v.co.y, v.co.x)
            ridge = math.sin(ang * 7.0 + v.co.z * 0.06) * 4.5 + math.cos(ang * 13.0) * 2.2
            step = math.sin(v.co.z * 0.35) * 1.4
            v.co.x += (v.co.x / r) * (ridge + step)
            v.co.y += (v.co.y / r) * (ridge + step)
    bm.to_mesh(mesh)
    bm.free()

    mtn = bpy.data.objects.new("MountAlgorithm", mesh)
    col.objects.link(mtn)
    mtn.data.materials.append(mat_rock)
    for p in mtn.data.polygons:
        p.use_smooth = False  # crisp faceted sci-fi cliff aesthetic

    # Glowing binary river spirals ascending Mount Algorithm
    for r_i in range(3):
        pts = []
        base_ang = r_i * (2.0 * math.pi / 3.0)
        for k in range(36):
            t = k / 35.0
            z = 4.0 + t * 122.0
            rad = (90.0 * (1.0 - t) + 10.5 * t) * 0.98
            ang = base_ang + t * 4.2
            pts.append((math.cos(ang) * rad, math.sin(ang) * rad, z))
        curve_data = bpy.data.curves.new(f"BinaryRiver_{r_i}", type='CURVE')
        curve_data.dimensions = '3D'
        curve_data.bevel_depth = 0.75
        spline = curve_data.splines.new('POLY')
        spline.points.add(len(pts) - 1)
        for idx, (x, y, z) in enumerate(pts):
            spline.points[idx].co = (x, y, z, 1.0)
        riv = bpy.data.objects.new(f"BinaryRiver_{r_i}", curve_data)
        riv.data.materials.append(mat_cyan if r_i < 2 else mat_gold)
        col.objects.link(riv)

    # Floating source-code islands & cloud puffs orbiting Mount Algorithm
    for i in range(14):
        ang = rng.uniform(0, 2 * math.pi)
        dist = rng.uniform(35.0, 95.0)
        z = rng.uniform(22.0, 118.0)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rng.uniform(3.0, 7.5), location=(math.cos(ang) * dist, math.sin(ang) * dist, z))
        isl = bpy.context.active_object
        isl.name = f"FloatingIsland_{i}"
        isl.scale = (1.4, 1.2, 0.45)
        isl.data.materials.append(mat_rock)
        _link(isl, col)

        bpy.ops.mesh.primitive_torus_add(location=(math.cos(ang) * dist, math.sin(ang) * dist, z + 1.8), major_radius=4.0, minor_radius=0.18)
        ring = bpy.context.active_object
        ring.name = f"IslandHoloRing_{i}"
        ring.data.materials.append(mat_cyan)
        _link(ring, col)

    # Stylized volumetric-look cloud sea ring around mid-mountain
    for i in range(28):
        ang = (i / 28.0) * 2.0 * math.pi + rng.uniform(-0.1, 0.1)
        dist = rng.uniform(52.0, 110.0)
        z = rng.uniform(30.0, 56.0)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=rng.uniform(10.0, 20.0), location=(math.cos(ang) * dist, math.sin(ang) * dist, z))
        cl = bpy.context.active_object
        cl.name = f"CloudPuff_{i}"
        cl.scale = (1.8, 1.4, 0.38)
        cl.data.materials.append(mat_cloud)
        for p in cl.data.polygons:
            p.use_smooth = True
        _link(cl, col)

    return col


def build_golden_crown(location=(0, 0, 134.0), scale=1.0, col=None):
    """Build the legendary engraved Golden Crown floating above Mount Algorithm's summit."""
    col = col or _new_col("Prop_GoldenCrown")
    mat_gold = make_armor_material("LegendaryGold", (1.0, 0.78, 0.18), metallic=0.96, roughness=0.14, coat=0.7)
    mat_glow = make_emissive_material("CrownGlow", (1.0, 0.86, 0.30), strength=9.0)

    root = bpy.data.objects.new("GoldenCrown_Root", None)
    root.location = Vector(location)
    root.scale = (scale, scale, scale)
    col.objects.link(root)

    bpy.ops.mesh.primitive_torus_add(location=(0, 0, 0), major_radius=1.2, minor_radius=0.18, major_segments=48)
    band = bpy.context.active_object
    band.name = "Crown_Band"
    band.data.materials.append(mat_gold)
    band.parent = root
    _link(band, col)

    for i in range(8):
        ang = i * (2.0 * math.pi / 8.0)
        px, py = math.cos(ang) * 1.15, math.sin(ang) * 1.15
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.22, radius2=0.03, depth=0.95, location=(px, py, 0.55))
        spire = bpy.context.active_object
        spire.name = f"Crown_Spire_{i}"
        spire.data.materials.append(mat_gold)
        spire.parent = root
        _link(spire, col)

        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.10, location=(px, py, 1.08))
        gem = bpy.context.active_object
        gem.name = f"Crown_Gem_{i}"
        gem.data.materials.append(mat_glow)
        gem.parent = root
        _link(gem, col)

    # Radiant halo beneath crown
    bpy.ops.mesh.primitive_torus_add(location=(0, 0, -0.35), major_radius=1.75, minor_radius=0.04, major_segments=64)
    halo = bpy.context.active_object
    halo.name = "Crown_Halo"
    halo.data.materials.append(mat_glow)
    halo.parent = root
    _link(halo, col)
    return root


def build_base_arena(col=None):
    """Build the Base Arena & 40m Mechanical Execution Gate for Scenes 2 & 3."""
    col = col or _new_col("Env_BaseArena")
    mat_floor = make_armor_material("ArenaBasalt", (0.07, 0.08, 0.12), metallic=0.28, roughness=0.35, coat=0.35)
    mat_gate = make_armor_material("GateSteel", (0.14, 0.18, 0.26), metallic=0.82, roughness=0.28)
    mat_cyan = make_emissive_material("ArenaCyan", (0.12, 0.85, 1.0), strength=6.0)
    mat_amber = make_emissive_material("ArenaAmber", (1.0, 0.58, 0.12), strength=5.5)

    # Grand circular starting arena platform
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=24.0, depth=1.0, location=(0, 0, -0.5))
    fl = bpy.context.active_object
    fl.name = "Arena_Floor"
    fl.data.materials.append(mat_floor)
    _link(fl, col)

    # Glowing starting line & concentric circuit rings
    for r in (6.0, 12.0, 18.0):
        bpy.ops.mesh.primitive_torus_add(location=(0, 0, 0.02), major_radius=r, minor_radius=0.06, major_segments=64)
        rg = bpy.context.active_object
        rg.name = f"Arena_Ring_{int(r)}"
        rg.data.materials.append(mat_cyan)
        _link(rg, col)

    # Massive Mechanical Execution Gate at Y = 16.0 (animated left/right doors!)
    for side, sign in [("L", -1.0), ("R", 1.0)]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sign * 8.5, 16.0, 9.0))
        pillar = bpy.context.active_object
        pillar.name = f"Gate_Pillar_{side}"
        pillar.scale = (3.0, 3.0, 18.0)
        pillar.data.materials.append(mat_gate)
        _link(pillar, col)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sign * 3.5, 16.0, 7.5))
        door = bpy.context.active_object
        door.name = f"Gate_Door_{side}"
        door.scale = (6.8, 1.2, 15.0)
        door.data.materials.append(mat_gate)
        _link(door, col)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sign * 6.9, 15.3, 7.5))
        strip = bpy.context.active_object
        strip.name = f"Gate_Glow_{side}"
        strip.scale = (0.35, 0.2, 14.0)
        strip.data.materials.append(mat_amber)
        _link(strip, col)

    # Overhead arch beam
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 16.0, 18.5))
    arch = bpy.context.active_object
    arch.name = "Gate_Arch"
    arch.scale = (22.0, 3.6, 3.2)
    arch.data.materials.append(mat_gate)
    _link(arch, col)

    return col


def build_memory_forest(col=None, seed=99):
    """Build Scene 5 Memory Forest: towering glowing RAM monoliths, pointer lasers & NULL traps."""
    col = col or _new_col("Env_MemoryForest")
    rng = random.Random(seed)
    mat_ground = make_armor_material("MemFloor", (0.05, 0.08, 0.09), metallic=0.25, roughness=0.38)
    mat_ram = make_hologram_material("MemBlockRAM", (0.12, 0.92, 0.72), strength=2.6, alpha=0.32)
    mat_ptr = make_emissive_material("PointerLaser", (0.15, 0.88, 1.0), strength=7.0)
    mat_err = make_emissive_material("SegfaultRed", (1.0, 0.12, 0.16), strength=9.0)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 18.0, -0.5))
    fl = bpy.context.active_object
    fl.name = "MemoryForest_Path"
    fl.scale = (18.0, 52.0, 1.0)
    fl.data.materials.append(mat_ground)
    _link(fl, col)

    # Towering translucent RAM monolith pillars flanking the trail
    for i in range(24):
        side = -1 if i % 2 == 0 else 1
        x = side * rng.uniform(5.0, 15.0)
        y = rng.uniform(-4.0, 42.0)
        h = rng.uniform(6.0, 18.0)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, h * 0.5))
        pil = bpy.context.active_object
        pil.name = f"RAM_Pillar_{i}"
        pil.scale = (rng.uniform(1.2, 2.6), rng.uniform(1.2, 2.6), h)
        pil.data.materials.append(mat_ram if i % 4 != 0 else mat_err)
        _link(pil, col)

    # Crisscrossing glowing pointer beams
    for i in range(10):
        y = 3.0 + i * 3.8
        z = rng.uniform(0.9, 3.6)
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.05, depth=14.0, location=(0, y, z))
        beam = bpy.context.active_object
        beam.name = f"PointerBeam_{i}"
        beam.rotation_euler = Euler((0, math.radians(90), math.radians(rng.uniform(-20, 20))), 'XYZ')
        beam.data.materials.append(mat_ptr if i % 3 != 0 else mat_err)
        _link(beam, col)

    return col
