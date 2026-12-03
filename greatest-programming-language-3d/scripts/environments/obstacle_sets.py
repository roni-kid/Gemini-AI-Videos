"""Additional 3D obstacle & climax environment sets: Speed Trial, AI Storm, Titan Gate, Final Climb & Summit."""
import bpy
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


def build_speed_trial_chasm(col=None):
    """Scene 4: Shifting aerial platforms, collapsing bridge, firewall boulder & node_modules 492GB cube."""
    col = col or _new_col("Env_SpeedTrial")
    mat_steel = make_armor_material("TrialSteel", (0.14, 0.19, 0.28), metallic=0.80, roughness=0.28)
    mat_cyan = make_emissive_material("TrialCyan", (0.12, 0.88, 1.0), strength=6.0)
    mat_warn = make_emissive_material("TrialAmber", (1.0, 0.62, 0.12), strength=6.5)
    mat_boulder = make_armor_material("FirewallStone", (0.16, 0.24, 0.42), metallic=0.55, roughness=0.45)

    # Start & end cliff decks
    for name, y in [("StartDeck", -6.0), ("EndDeck", 42.0)]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, y, -1.0))
        d = bpy.context.active_object
        d.name = name
        d.scale = (16.0, 12.0, 2.0)
        d.data.materials.append(mat_steel)
        _link(d, col)

    # 8 floating shifting platforms across the chasm
    for i in range(8):
        x = math.sin(i * 1.1) * 3.8
        y = 3.0 + i * 4.5
        z = math.cos(i * 0.8) * 0.6
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, z - 0.35))
        p = bpy.context.active_object
        p.name = f"FloatingPlatform_{i}"
        p.scale = (4.6, 3.2, 0.7)
        p.data.materials.append(mat_steel)
        _link(p, col)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, z + 0.02))
        trim = bpy.context.active_object
        trim.name = f"PlatformTrim_{i}"
        trim.scale = (4.7, 3.3, 0.08)
        trim.data.materials.append(mat_cyan if i % 2 == 0 else mat_warn)
        _link(trim, col)

    # Massive Firewall Boulder for C++ to shatter
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=2.4, location=(-1.5, 15.0, 2.0))
    boulder = bpy.context.active_object
    boulder.name = "Firewall_Boulder"
    boulder.data.materials.append(mat_boulder)
    _link(boulder, col)

    # Colossal comedy prop: node_modules (492 GB) cube for JavaScript's slapstick catapult!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(3.2, 24.0, 9.0))
    nm = bpy.context.active_object
    nm.name = "Prop_NodeModules_Cube"
    nm.scale = (3.4, 3.4, 3.4)
    nm.data.materials.append(make_armor_material("NodeModulesMat", (0.95, 0.78, 0.10), metallic=0.65, roughness=0.30))
    _link(nm, col)

    return col


def spawn_ai_drone(name, location, hostile=True, col=None):
    """Spawn a sleek spherical AI Drone (hostile crimson-obsidian or hijacked yellow NaN drone)."""
    col = col or bpy.context.scene.collection
    root = bpy.data.objects.new(name, None)
    root.location = Vector(location)
    col.objects.link(root)

    body_col = (0.06, 0.07, 0.10) if hostile else (0.96, 0.80, 0.12)
    eye_col = (1.0, 0.12, 0.14) if hostile else (1.0, 0.92, 0.25)
    mat_b = make_armor_material(f"DroneBody_{'H' if hostile else 'JS'}", body_col, metallic=0.85, roughness=0.22)
    mat_e = make_emissive_material(f"DroneEye_{'H' if hostile else 'JS'}", eye_col, strength=9.0)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.42, location=(0, 0, 0))
    b = bpy.context.active_object
    b.name = f"{name}_Body"
    b.data.materials.append(mat_b)
    b.parent = root
    _link(b, col)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.18, location=(0, -0.36, 0))
    e = bpy.context.active_object
    e.name = f"{name}_Eye"
    e.data.materials.append(mat_e)
    e.parent = root
    _link(e, col)

    bpy.ops.mesh.primitive_torus_add(location=(0, 0, 0), major_radius=0.62, minor_radius=0.04, major_segments=24)
    r = bpy.context.active_object
    r.name = f"{name}_Ring"
    r.data.materials.append(mat_e)
    r.parent = root
    _link(r, col)
    return root


def build_ai_storm_ridge(col=None, seed=66):
    """Scene 6: Stormy upper ridge with lightning arcs and a swarm of hostile AI Drones."""
    col = col or _new_col("Env_AIStorm")
    rng = random.Random(seed)
    mat_ridge = make_armor_material("StormBasalt", (0.08, 0.09, 0.14), metallic=0.25, roughness=0.60)
    mat_bolt = make_emissive_material("StormLightning", (0.45, 0.78, 1.0), strength=14.0)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 12.0, -1.0))
    fl = bpy.context.active_object
    fl.name = "StormRidge_Deck"
    fl.scale = (20.0, 44.0, 2.0)
    fl.data.materials.append(mat_ridge)
    _link(fl, col)

    # 18 hostile AI Drones in dramatic attack formation
    for i in range(18):
        x = rng.uniform(-9.0, 9.0)
        y = rng.uniform(6.0, 26.0)
        z = rng.uniform(2.8, 9.5)
        spawn_ai_drone(f"HostileDrone_{i}", (x, y, z), hostile=True, col=col)

    # Jagged storm lightning bolts in the background
    for i in range(4):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.12, depth=26.0, location=(-14 + i * 9.5, 34.0, 14.0))
        bolt = bpy.context.active_object
        bolt.name = f"LightningBolt_{i}"
        bolt.rotation_euler = Euler((0, math.radians(rng.uniform(-14, 14)), 0), 'XYZ')
        bolt.data.materials.append(mat_bolt)
        _link(bolt, col)

    return col


def build_titan_gate_pass(col=None):
    """Scene 7: Narrow abyssal ridge, JS's glitchy prototype bridge & colossal Mechanical Titan Gate."""
    col = col or _new_col("Env_TitanGate")
    mat_rock = make_armor_material("PassBasalt", (0.09, 0.10, 0.15), metallic=0.28, roughness=0.55)
    mat_gate = make_armor_material("TitanSteel", (0.16, 0.18, 0.24), metallic=0.88, roughness=0.24)
    mat_lock = make_emissive_material("QuantumLock", (1.0, 0.25, 0.18), strength=8.0)
    mat_js_bridge = make_hologram_material("JS_GlitchBridge", (1.0, 0.85, 0.15), strength=4.0, alpha=0.45)

    # Narrow ridge leading to chasm + upper Titan Gate terrace
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.0, -1.0))
    r1 = bpy.context.active_object
    r1.name = "NarrowRidge_South"
    r1.scale = (5.0, 14.0, 2.0)
    r1.data.materials.append(mat_rock)
    _link(r1, col)

    # JS's flickering temporary bridge
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 11.0, -0.15))
    br = bpy.context.active_object
    br.name = "JS_PrototypeBridge"
    br.scale = (4.2, 8.0, 0.3)
    br.data.materials.append(mat_js_bridge)
    _link(br, col)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 22.0, -1.0))
    r2 = bpy.context.active_object
    r2.name = "TitanGate_Terrace"
    r2.scale = (14.0, 14.0, 2.0)
    r2.data.materials.append(mat_rock)
    _link(r2, col)

    # Colossal Titan Gate with Left/Right armored doors & glowing quantum lock seal
    for side, sign in [("L", -1.0), ("R", 1.0)]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sign * 3.2, 26.0, 6.5))
        door = bpy.context.active_object
        door.name = f"TitanDoor_{side}"
        door.scale = (6.2, 1.8, 13.0)
        door.data.materials.append(mat_gate)
        _link(door, col)

    bpy.ops.mesh.primitive_torus_add(location=(0, 24.9, 6.0), major_radius=2.6, minor_radius=0.22, major_segments=32)
    seal = bpy.context.active_object
    seal.name = "TitanGate_QuantumSeal"
    seal.rotation_euler = Euler((math.radians(90), 0, 0), 'XYZ')
    seal.data.materials.append(mat_lock)
    _link(seal, col)

    return col


def build_golden_summit(col=None):
    """Scenes 8-11: Breathtaking circular Golden Summit sanctuary with 8 beacon pillars & crown altar."""
    col = col or _new_col("Env_GoldenSummit")
    mat_marble = make_armor_material("SummitObsidian", (0.09, 0.08, 0.12), metallic=0.35, roughness=0.22, coat=0.6)
    mat_gold = make_armor_material("SummitGold", (1.0, 0.78, 0.18), metallic=0.95, roughness=0.16, coat=0.6)
    mat_glow = make_emissive_material("SummitBeam", (1.0, 0.85, 0.30), strength=8.0)

    # Grand circular summit deck
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=16.0, depth=1.6, location=(0, 0, -0.8))
    deck = bpy.context.active_object
    deck.name = "Summit_Deck"
    deck.data.materials.append(mat_marble)
    _link(deck, col)

    # Concentric golden inlay rings
    for r in (4.5, 9.5, 15.2):
        bpy.ops.mesh.primitive_torus_add(location=(0, 0, 0.03), major_radius=r, minor_radius=0.10, major_segments=64)
        rg = bpy.context.active_object
        rg.name = f"Summit_GoldRing_{int(r)}"
        rg.data.materials.append(mat_glow if r < 6 else mat_gold)
        _link(rg, col)

    # Central elevated Crown Altar
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=2.4, depth=0.7, location=(0, 0, 0.35))
    altar = bpy.context.active_object
    altar.name = "Summit_CrownAltar"
    altar.data.materials.append(mat_gold)
    _link(altar, col)

    # 8 radial sanctuary monolith pillars around the rim (offset 22.5 deg so center camera view is clear!)
    for i in range(8):
        ang = (i + 0.5) * (2.0 * math.pi / 8.0)
        x, y = math.cos(ang) * 13.8, math.sin(ang) * 13.8
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.65, depth=7.5, location=(x, y, 3.75))
        pil = bpy.context.active_object
        pil.name = f"Summit_Pillar_{i}"
        pil.data.materials.append(mat_marble)
        _link(pil, col)

        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.45, location=(x, y, 7.9))
        orb = bpy.context.active_object
        orb.name = f"Summit_Orb_{i}"
        orb.data.materials.append(mat_glow)
        _link(orb, col)

    return col
