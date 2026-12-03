"""Render Cycles OptiX character turnaround views & full hero/cameo lineups (pure Blender Python)."""
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language")
sys.path.insert(0, str(ROOT))

import bpy
from mathutils import Vector
from scripts.common.config import CHARACTER_PALETTES, TURNAROUNDS_DIR
from scripts.common.render_utils import configure_cycles_optix, setup_cinematic_compositor, create_aimed_camera, add_area_light
from scripts.common.materials import make_armor_material, make_emissive_material
from scripts.characters.hero_builder import build_character


def setup_studio(accent_rgb=(0.15, 0.55, 1.0)):
    """Create sleek sci-fi studio backdrop with rim lighting & subtle reflective pedestal."""
    scene = configure_cycles_optix(samples=36, res_x=960, res_y=1080, preview_mode=False, use_motion_blur=False)
    setup_cinematic_compositor(scene, glare_threshold=1.15, glare_strength=0.28, glare_size=0.58)

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs['Color'].default_value = (0.015, 0.024, 0.048, 1.0)
        bg.inputs['Strength'].default_value = 0.85

    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=10.0, depth=0.1, location=(0, 0, -0.05))
    floor = bpy.context.active_object
    floor.data.materials.append(make_armor_material("StudioFloor", (0.04, 0.05, 0.09), metallic=0.32, roughness=0.28, coat=0.45))

    bpy.ops.mesh.primitive_torus_add(location=(0, 0, 0.01), major_radius=0.82, minor_radius=0.016, major_segments=64)
    ring = bpy.context.active_object
    ring.data.materials.append(make_emissive_material("PedestalGlow", accent_rgb, strength=5.0))

    add_area_light("Key", (2.6, -2.9, 3.2), (0, 0, 1.05), energy=380, color=(1.0, 0.96, 0.92), size=2.2)
    add_area_light("Fill", (-2.8, -2.2, 2.0), (0, 0, 1.0), energy=160, color=(0.72, 0.86, 1.0), size=2.8)
    add_area_light("Rim", (0.2, 2.8, 2.8), (0, 0, 1.15), energy=450, color=accent_rgb, size=2.2)
    return scene


def render_single_character_views(key):
    """Render 3-angle raw PNGs (3/4 Hero, Face Close-up, Back/Gear) for sheet composition."""
    pal = CHARACTER_PALETTES[key]
    h = pal["height"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = setup_studio(pal["accent"])
    build_character(key, apply_idle=True)

    views = [
        ("hero", (1.35, -3.75, h * 0.56), (0.0, 0.0, h * 0.54), 48.0, (960, 1080)),
        ("face", (0.24, -1.48, h * 0.90), (0.0, -0.02, h * 0.89), 68.0, (960, 540)),
        ("back", (-1.65, 3.45, h * 0.58), (0.0, 0.0, h * 0.54), 48.0, (960, 540)),
    ]
    for vname, loc, tgt, lens, (rx, ry) in views:
        scene.render.resolution_x = rx
        scene.render.resolution_y = ry
        cam = create_aimed_camera(f"Cam_{vname}", loc, tgt, lens=lens, fstop=4.2, use_dof=True)
        scene.camera = cam
        out_p = TURNAROUNDS_DIR / f"_{key}_{vname}.png"
        scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)


def render_full_lineup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = setup_studio((0.25, 0.72, 1.0))
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.cycles.samples = 40

    for o in list(bpy.data.objects):
        if o.name.startswith("PedestalGlow"):
            bpy.data.objects.remove(o, do_unlink=True)

    main_cast = ["c_lang", "rust", "java", "cpp", "python", "csharp", "go_lang", "javascript"]
    spacing = 1.22
    x0 = -spacing * (len(main_cast) - 1) * 0.5
    for i, key in enumerate(main_cast):
        arm, col = build_character(key, apply_idle=True)
        arm.location = Vector((x0 + i * spacing, 0.0, 0.0))

    add_area_light("StageKeyL", (-5.2, -5.5, 4.5), (-2.0, 0, 1.0), energy=680, color=(1.0, 0.96, 0.92), size=4.0)
    add_area_light("StageKeyR", (5.2, -5.5, 4.5), (2.0, 0, 1.0), energy=680, color=(0.90, 0.95, 1.0), size=4.0)
    add_area_light("StageRim", (0.0, 5.2, 3.8), (0.0, 0, 1.1), energy=950, color=(0.30, 0.75, 1.0), size=9.0)

    cam = create_aimed_camera("LineupCam", (0.0, -12.6, 1.55), (0.0, 0.0, 1.05), lens=40.0, fstop=5.6, use_dof=True)
    scene.camera = cam
    out_p = TURNAROUNDS_DIR / "lineup_all_8_heroes.png"
    scene.render.filepath = str(out_p)
    bpy.ops.render.render(write_still=True)
    return out_p


def render_cameos_lineup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = setup_studio((0.95, 0.62, 0.18))
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.cycles.samples = 40

    for o in list(bpy.data.objects):
        if o.name.startswith("PedestalGlow"):
            bpy.data.objects.remove(o, do_unlink=True)

    cameos = [("html", -1.45), ("typescript", 0.0), ("assembly", 1.65)]
    for key, xpos in cameos:
        arm, col = build_character(key, apply_idle=True)
        arm.location = Vector((xpos, 0.0, 0.0))

    add_area_light("CameoKey", (2.5, -4.5, 3.8), (0, 0, 1.1), energy=580, color=(1.0, 0.96, 0.90), size=3.5)
    add_area_light("CameoRim", (0.0, 4.0, 3.2), (0, 0, 1.2), energy=640, color=(1.0, 0.72, 0.25), size=5.0)
    cam = create_aimed_camera("CameoCam", (0.25, -7.4, 1.58), (0.25, 0.0, 1.24), lens=42.0, fstop=4.5, use_dof=True)
    scene.camera = cam
    out_p = TURNAROUNDS_DIR / "lineup_cameos_html_ts_asm.png"
    scene.render.filepath = str(out_p)
    bpy.ops.render.render(write_still=True)
    return out_p


def main():
    TURNAROUNDS_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    print("=== RENDERING FULL 8-HERO LINEUP ===")
    render_full_lineup()
    print(f"Done lineup_all_8_heroes.png ({time.time() - t0:.1f}s)")

    print("=== RENDERING CAMEO LINEUP ===")
    render_cameos_lineup()
    print(f"Done lineup_cameos_html_ts_asm.png ({time.time() - t0:.1f}s)")

    for key in ["python", "cpp", "javascript", "java", "csharp", "rust", "c_lang", "go_lang"]:
        ts = time.time()
        render_single_character_views(key)
        print(f"Rendered 3 views for {key} in {time.time() - ts:.1f}s")

    print(f"ALL RAW TURNAROUND RENDERS COMPLETE in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
