"""Build and save all 11 animated editable Blender scene files (Scene_01.blend .. Scene_11.blend)."""
import sys
import math
from pathlib import Path

ROOT = Path(r"C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language")
sys.path.insert(0, str(ROOT))

import bpy
from mathutils import Vector, Euler

from scripts.common.config import SCENES, SCENES_DIR, CHARACTER_PALETTES
from scripts.common.render_utils import add_area_light
from scripts.common.rig_utils import apply_run_cycle, keyframe_pose, set_interpolation_bezier
from scripts.common.hud_builder import create_3d_hud_callout
from scripts.environments.mount_algorithm import (
    setup_realm_world,
    build_mount_algorithm_peak,
    build_golden_crown,
    build_base_arena,
    build_memory_forest,
)
from scripts.environments.obstacle_sets import (
    build_speed_trial_chasm,
    build_ai_storm_ridge,
    build_titan_gate_pass,
    build_golden_summit,
    spawn_ai_drone,
)
from scripts.scenes.scene_base import (
    init_scene,
    animate_camera_track,
    animate_object_path,
    spawn_hero,
    animate_breathing_and_gestures,
    apply_scene_lipsync,
)


def _save(scene_key):
    SCENES_DIR.mkdir(parents=True, exist_ok=True)
    out = SCENES_DIR / f"{scene_key}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    print(f"[SCENE SAVED] {out.name:18s} | frames={bpy.context.scene.frame_end:4d} | objs={len(bpy.data.objects)}")


def build_scene_01():
    """Scene 1: The Legend (0:00-0:30 | 720 frames) - Sweeping Mount Algorithm & Golden Crown reveal."""
    scene, meta = init_scene("scene_01", samples=36)
    setup_realm_world(scene, "night_legend")
    build_mount_algorithm_peak()
    crown = build_golden_crown((0, 0, 134.5), scale=2.6)

    # Rotate & float the legendary Golden Crown
    animate_object_path(
        crown,
        keyframes_loc=[(1, (0, 0, 134.0)), (360, (0, 0, 135.8)), (720, (0, 0, 134.2))],
        keyframes_rot_deg=[(1, (0, 0, 0)), (720, (0, 0, 240))],
    )

    # Floating 3D golden title card cleanly above the crown
    title = create_3d_hud_callout(
        "TitleLegend",
        "THE GREATEST PROGRAMMING LANGUAGE",
        "OF ALL TIME  //  MOUNT ALGORITHM",
        location=(0, -14.0, 141.5),
        accent_rgb=(1.0, 0.80, 0.20),
        scale=3.0,
    )
    animate_object_path(title, keyframes_scale=[(1, (0.01, 0.01, 0.01)), (520, (0.01, 0.01, 0.01)), (560, (3.2, 3.2, 3.2)), (720, (3.2, 3.2, 3.2))])

    # Dramatic lighting on peak & crown
    add_area_light("SummitSun", (60, -90, 180), (0, 0, 100), energy=180000, color=(1.0, 0.88, 0.65), size=40)
    add_area_light("CyanRim", (-80, 70, 120), (0, 0, 90), energy=120000, color=(0.20, 0.78, 1.0), size=35)

    # Sweeping helicopter fly-in from clouds up to the golden crown!
    animate_camera_track(
        "Cam_S01",
        [
            (1,   (0.0, -185.0, 42.0),  (0.0, 0.0, 72.0)),
            (220, (48.0, -135.0, 78.0), (0.0, 0.0, 105.0)),
            (460, (18.0, -48.0, 132.0), (0.0, 0.0, 134.5)),
            (620, (-12.0, -34.0, 136.5),(0.0, 0.0, 135.5)),
            (720, (0.0, -30.0, 137.0),  (0.0, 0.0, 136.5)),
        ],
        lens=32.0,
        fstop=5.6,
    )
    _save("scene_01")


def build_scene_02():
    """Scene 2: The Arrival (0:30-1:15 | 1080 frames) - All 8 heroes + Assembly, TypeScript & HTML cameos."""
    scene, meta = init_scene("scene_02", samples=36)
    setup_realm_world(scene, "twilight")
    build_base_arena()

    add_area_light("ArenaKey", (10, -14, 14), (0, 0, 1.5), energy=5500, color=(1.0, 0.94, 0.86), size=8)
    add_area_light("ArenaRim", (0, 16, 12), (0, 0, 2.0), energy=4800, color=(0.22, 0.78, 1.0), size=14)

    # Place all 8 heroes + 3 cameos in dramatic semi-circle
    layout = {
        "assembly":   (-9.5,  5.5, -28),
        "cpp":        (-2.2,  0.0, -10),
        "python":     ( 0.8, -0.4,  10),
        "java":       (-5.2,  1.2, -20),
        "javascript": ( 3.4,  0.2,  18),
        "go_lang":    ( 5.4,  1.0,  22),
        "typescript": ( 4.4, -2.0,  28),
        "rust":       (-3.8,  2.8, -14),
        "csharp":     ( 2.2,  2.8,  14),
        "c_lang":     (-6.8,  2.6, -24),
        "html":       ( 0.0, -4.5,   0),
    }
    char_cols = {}
    arms = {}
    for k, (x, y, yaw) in layout.items():
        arm, col = spawn_hero(k, (x, y, 0.0), rot_z_deg=yaw)
        arms[k] = arm
        char_cols[k] = col
        animate_breathing_and_gestures(arm, 1, meta["frames"], phase_offset=hash(k) % 48)

    # C++ superhero drop-in landing at f100-130
    animate_object_path(arms["cpp"], keyframes_loc=[(1, (-2.2, 0.0, 12.0)), (105, (-2.2, 0.0, 12.0)), (122, (-2.2, 0.0, 0.0))])
    # HTML enthusiastic sprint onto starting line at f900, then slump away at f1010!
    animate_object_path(arms["html"], keyframes_loc=[(1, (0.0, -14.0, 0.0)), (890, (0.0, -14.0, 0.0)), (930, (0.0, -3.2, 0.0)), (1010, (0.0, -3.2, 0.0)), (1075, (-9.0, -9.0, 0.0))])

    # Stylized 3D Nameplate HUDs
    create_3d_hud_callout("HUD_CPP", "C++", "-O3 ZERO-COST ABSTRACTIONS", (-2.2, 0.2, 2.7), CHARACTER_PALETTES["cpp"]["accent"], scale=0.72)
    create_3d_hud_callout("HUD_PY", "PYTHON", "import victory", (0.8, -0.2, 2.5), CHARACTER_PALETTES["python"]["accent"], scale=0.72)
    create_3d_hud_callout("HUD_JAVA", "JAVA", "JVM WARMUP: 88%...", (-5.2, 1.4, 2.7), CHARACTER_PALETTES["java"]["accent"], scale=0.72)
    create_3d_hud_callout("HUD_JS", "JAVASCRIPT", "[object Object]", (3.4, 0.4, 2.5), CHARACTER_PALETTES["javascript"]["accent"], scale=0.72)
    create_3d_hud_callout("HUD_RUST", "RUST", "BORROW CHECKER: ACTIVE", (-3.8, 3.0, 2.7), CHARACTER_PALETTES["rust"]["accent"], scale=0.72)

    apply_scene_lipsync("scene_02", char_cols)

    # Dynamic multi-beat camera gliding across all arrivals & comedic cameos
    animate_camera_track(
        "Cam_S02",
        [
            (1,    (-10.0, -4.0, 3.2), (-9.5, 5.5, 1.8)),   # Assembly monolith
            (120,  (-3.5, -5.5, 1.5),  (-2.2, 0.0, 1.2)),   # C++ impact
            (260,  ( 1.8, -4.8, 1.6),  ( 0.8, -0.4, 1.2)),  # Python portal banter
            (400,  (-6.2, -4.2, 1.8),  (-5.2, 1.2, 1.3)),   # Java JVM warmup
            (560,  ( 5.2, -5.0, 1.6),  ( 4.2, 0.2, 1.1)),   # JS + Go + TypeScript chaos
            (740,  (-2.0, -4.0, 1.7),  (-3.8, 2.8, 1.3)),   # Rust, C#, C
            (920,  ( 1.5, -8.5, 1.5),  ( 0.0, -3.0, 1.0)),  # HTML cameo
            (1080, ( 0.0, -13.5, 3.2), ( 0.0, 2.0, 1.4)),   # Full 8-hero standoff
        ],
        lens=40.0,
        fstop=4.0,
    )
    _save("scene_02")


def build_scene_03():
    """Scene 3: The Announcement (1:15-1:35 | 480 frames) - Holographic countdown & Execution Gate launch."""
    scene, meta = init_scene("scene_03", samples=36)
    setup_realm_world(scene, "twilight")
    build_base_arena()

    add_area_light("GateKey", (0, -8, 16), (0, 14, 6), energy=6500, color=(0.85, 0.94, 1.0), size=10)
    add_area_light("GateBack", (0, 24, 10), (0, 12, 4), energy=9000, color=(1.0, 0.72, 0.22), size=12)

    # Animate massive Execution Gate doors grinding open (f160 -> f290)
    door_l = bpy.data.objects.get("Gate_Door_L")
    door_r = bpy.data.objects.get("Gate_Door_R")
    if door_l and door_r:
        animate_object_path(door_l, keyframes_loc=[(1, (-3.5, 16.0, 7.5)), (160, (-3.5, 16.0, 7.5)), (290, (-9.2, 16.0, 7.5))])
        animate_object_path(door_r, keyframes_loc=[(1, ( 3.5, 16.0, 7.5)), (160, ( 3.5, 16.0, 7.5)), (290, ( 9.2, 16.0, 7.5))])

    # Giant sky holographic EXECUTE! announcement
    banner = create_3d_hud_callout("SkyCountdown", "3... 2... 1... EXECUTE!", "REACH THE SUMMIT // CLAIM THE CROWN", (0, 14.0, 13.5), (0.15, 0.90, 1.0), scale=2.2)
    animate_object_path(banner, keyframes_scale=[(1, (1.8, 1.8, 1.8)), (320, (2.2, 2.2, 2.2)), (385, (2.8, 2.8, 2.8))])

    # All 8 competitors lined up facing the Execution Gate (+Y -> rot_z=180) and blasting forward at f385!
    cast = ["c_lang", "rust", "java", "cpp", "python", "csharp", "go_lang", "javascript"]
    for i, k in enumerate(cast):
        x = (i - 3.5) * 1.45
        arm, _ = spawn_hero(k, (x, 2.0, 0.0), rot_z_deg=180.0)
        apply_run_cycle(arm, 385, 480, stride_frames=12, intensity=1.15)
        speed = 26.0 if k == "go_lang" else (22.0 if k in ("cpp", "javascript") else 18.0)
        animate_object_path(arm, keyframes_loc=[(1, (x, 2.0, 0.0)), (385, (x, 2.0, 0.0)), (480, (x, 2.0 + speed, 0.0))])

    animate_camera_track(
        "Cam_S03",
        [
            (1,   (0.0, -7.0, 2.0),  (0.0, 14.0, 12.0)),
            (180, (6.5, -5.0, 3.2),  (0.0, 15.0, 7.0)),
            (360, (-5.5, -3.5, 1.6), (0.0, 4.0, 1.4)),
            (480, (0.0, 14.0, 3.5),  (0.0, 24.0, 1.5)),
        ],
        lens=34.0,
        fstop=4.0,
    )
    _save("scene_03")


def build_scene_04():
    """Scene 4: The Speed Trial (1:35-2:05 | 720 frames) - Go clones, C++ smash, Python GIL, JS node_modules."""
    scene, meta = init_scene("scene_04", samples=36)
    setup_realm_world(scene, "speed_day")
    build_speed_trial_chasm()

    add_area_light("SunDay", (25, -20, 35), (0, 18, 0), energy=18000, color=(1.0, 0.96, 0.88), size=14)
    add_area_light("SkyFill", (-20, 10, 20), (0, 18, 0), energy=6000, color=(0.55, 0.82, 1.0), size=18)

    char_cols = {}
    # Go sprinting ahead with twin speed clones
    go_arm, char_cols["go_lang"] = spawn_hero("go_lang", (0.0, -2.0, 0.0), rot_z_deg=180.0, apply_idle=False)
    apply_run_cycle(go_arm, 1, 720, stride_frames=10, intensity=1.25)
    animate_object_path(go_arm, keyframes_loc=[(1, (0, -2, 0)), (260, (1.5, 22, 0.6)), (720, (0, 42, 0))])

    # C++ charging straight through the Firewall Boulder
    cpp_arm, char_cols["cpp"] = spawn_hero("cpp", (-1.5, -4.0, 0.0), rot_z_deg=180.0, apply_idle=False)
    apply_run_cycle(cpp_arm, 1, 720, stride_frames=14, intensity=1.15)
    animate_object_path(cpp_arm, keyframes_loc=[(1, (-1.5, -4, 0)), (280, (-1.5, 14, 0)), (720, (-1.5, 39, 0))])
    boulder = bpy.data.objects.get("Firewall_Boulder")
    if boulder:
        animate_object_path(boulder, keyframes_loc=[(1, (-1.5, 15, 2)), (285, (-1.5, 15, 2)), (330, (-14.0, 24.0, 9.0))], keyframes_rot_deg=[(285, (0, 0, 0)), (330, (180, 120, 90))])

    # Python with GIL LOCK gag
    py_arm, char_cols["python"] = spawn_hero("python", (2.2, -3.0, 0.0), rot_z_deg=180.0, apply_idle=False)
    apply_run_cycle(py_arm, 1, 720, stride_frames=14, intensity=1.0)
    animate_object_path(py_arm, keyframes_loc=[(1, (2.2, -3, 0)), (380, (2.5, 18, 1.5)), (410, (2.5, 18, 1.5)), (720, (2.0, 40, 0))])
    create_3d_hud_callout("GIL_Lock", "GIL LOCK: 0.4s", "import staircase_shortcut", (2.5, 18.0, 4.0), CHARACTER_PALETTES["python"]["accent"], scale=0.85)

    # JavaScript + colossal node_modules (492 GB) cube drop!
    js_arm, char_cols["javascript"] = spawn_hero("javascript", (3.2, -1.0, 0.0), rot_z_deg=180.0, apply_idle=False)
    apply_run_cycle(js_arm, 1, 720, stride_frames=12, intensity=1.2)
    animate_object_path(js_arm, keyframes_loc=[(1, (3.2, -1, 0)), (480, (3.2, 23, 0.4)), (530, (3.2, 30, 5.5)), (600, (3.2, 38, 0.0))])
    nm_cube = bpy.data.objects.get("Prop_NodeModules_Cube")
    if nm_cube:
        animate_object_path(nm_cube, keyframes_loc=[(1, (3.2, 24, 18)), (470, (3.2, 24, 18)), (505, (3.2, 24, 1.7)), (560, (3.2, 24, -12))])
    create_3d_hud_callout("NodeModules", "node_modules", "492 GB // FATAL GRAVITY", (3.2, 24.0, 5.5), CHARACTER_PALETTES["javascript"]["accent"], scale=1.0)

    # C watching calmly from below
    c_arm, char_cols["c_lang"] = spawn_hero("c_lang", (-5.5, 32.0, 0.0), rot_z_deg=-25.0)
    animate_breathing_and_gestures(c_arm, 1, 720)
    apply_scene_lipsync("scene_04", char_cols)

    animate_camera_track(
        "Cam_S04",
        [
            (1,   (6.5, -8.0, 4.0),  (0.0, 4.0, 1.5)),
            (220, (8.0, 10.0, 4.5),  (-1.0, 15.0, 1.8)),
            (420, (9.0, 18.0, 4.2),  (2.5, 20.0, 2.2)),
            (540, (10.5, 26.0, 5.0), (3.2, 26.0, 3.0)),
            (720, (-1.0, 26.0, 2.5), (-5.5, 32.0, 1.4)),
        ],
        lens=36.0,
        fstop=4.5,
    )
    _save("scene_04")


def build_scene_05():
    """Scene 5: The Memory Forest (2:05-2:40 | 840 frames) - C++ SEGFAULT trap & Rust Borrow Checker shield."""
    scene, meta = init_scene("scene_05", samples=36)
    setup_realm_world(scene, "memory_fog")
    build_memory_forest()

    add_area_light("ForestKey", (8, -4, 12), (0, 14, 2), energy=4200, color=(0.45, 1.0, 0.82), size=10)
    add_area_light("SegfaultRedLight", (-2, 14, 6), (-1, 14, 1), energy=3600, color=(1.0, 0.14, 0.16), size=6)

    char_cols = {}
    cpp_arm, char_cols["cpp"] = spawn_hero("cpp", (-1.2, 10.0, 0.0), rot_z_deg=180.0)
    py_arm, char_cols["python"] = spawn_hero("python", (2.4, 8.0, 0.0), rot_z_deg=165.0)
    rust_arm, char_cols["rust"] = spawn_hero("rust", (0.2, 2.0, 0.0), rot_z_deg=180.0, apply_idle=False)

    apply_run_cycle(rust_arm, 220, 720, stride_frames=18, intensity=0.65)
    animate_object_path(rust_arm, keyframes_loc=[(1, (0.2, 2.0, 0.0)), (220, (0.2, 2.0, 0.0)), (720, (0.2, 24.0, 0.0))])
    animate_breathing_and_gestures(cpp_arm, 1, 840)
    animate_breathing_and_gestures(py_arm, 1, 840)

    create_3d_hud_callout("SegfaultHUD", "SEGMENTATION FAULT", "(core dumped) // 0xDEADBEEF", (-1.2, 12.0, 3.2), (1.0, 0.14, 0.18), scale=1.05)
    create_3d_hud_callout("BorrowHUD", "BORROW CHECKER: OK", "ZERO UNDEFINED BEHAVIOR", (0.2, 16.0, 3.0), CHARACTER_PALETTES["rust"]["accent"], scale=0.95)
    apply_scene_lipsync("scene_05", char_cols)

    animate_camera_track(
        "Cam_S05",
        [
            (1,   (0.0, -3.0, 3.2),  (0.0, 12.0, 2.0)),
            (220, (-5.0, 6.0, 2.0),  (-1.2, 10.5, 1.5)),
            (460, (4.8, 12.0, 2.0),  (0.2, 14.0, 1.4)),
            (700, (-3.5, 16.0, 1.8), (0.0, 19.0, 1.4)),
            (840, (2.5, 22.0, 2.2),  (0.2, 24.0, 1.5)),
        ],
        lens=38.0,
        fstop=3.5,
    )
    _save("scene_05")


def build_scene_06():
    """Scene 6: The AI Storm (2:40-3:10 | 720 frames) - Drone swarm battle & JS eval() hijack."""
    scene, meta = init_scene("scene_06", samples=36)
    setup_realm_world(scene, "ai_storm")
    build_ai_storm_ridge()

    add_area_light("StormFlash", (12, 6, 18), (0, 12, 2), energy=8500, color=(0.55, 0.78, 1.0), size=12)
    add_area_light("BattleRim", (-12, 24, 10), (0, 10, 2), energy=5500, color=(0.82, 0.35, 1.0), size=10)

    char_cols = {}
    py_arm, char_cols["python"] = spawn_hero("python", (0.0, 8.0, 0.0), rot_z_deg=180.0)
    cpp_arm, char_cols["cpp"] = spawn_hero("cpp", (-3.2, 9.5, 0.0), rot_z_deg=165.0)
    cs_arm, char_cols["csharp"] = spawn_hero("csharp", (3.2, 9.0, 0.0), rot_z_deg=-165.0)
    js_arm, char_cols["javascript"] = spawn_hero("javascript", (1.2, 13.0, 0.0), rot_z_deg=180.0)

    # Hijacked yellow NaN drones following JS!
    for idx in range(4):
        d = spawn_ai_drone(f"JS_HijackedDrone_{idx}", (1.2 + (idx - 1.5) * 1.1, 15.0, 3.2 + (idx % 2) * 0.6), hostile=False)
        animate_object_path(d, keyframes_loc=[(1, (1.2 + (idx - 1.5) * 1.1, 15.0, 3.2)), (720, (1.2 + (idx - 1.5) * 1.1, 22.0, 3.8))])

    create_3d_hud_callout("EvalHijack", "eval(drone_ai)", "WARNING: NaN SWARM ACTIVE", (1.2, 14.5, 4.5), CHARACTER_PALETTES["javascript"]["accent"], scale=0.95)
    for arm in (py_arm, cpp_arm, cs_arm, js_arm):
        animate_breathing_and_gestures(arm, 1, 720)
    apply_scene_lipsync("scene_06", char_cols)

    animate_camera_track(
        "Cam_S06",
        [
            (1,   (0.0, 0.0, 2.5),   (0.0, 14.0, 5.5)),
            (220, (7.5, 4.0, 2.8),   (2.5, 9.5, 1.6)),
            (460, (-6.0, 5.0, 2.2),  (0.0, 8.5, 1.6)),
            (720, (6.0, 9.0, 3.2),   (1.2, 14.0, 2.5)),
        ],
        lens=36.0,
        fstop=4.0,
    )
    _save("scene_06")


def build_scene_07():
    """Scene 7: The Betrayal & Alliance (3:10-3:45 | 840 frames) - Rust saves Python & 8-hero Titan Gate breach."""
    scene, meta = init_scene("scene_07", samples=36)
    setup_realm_world(scene, "final_climb")
    build_titan_gate_pass()

    add_area_light("PassKey", (10, 6, 14), (0, 20, 3), energy=6500, color=(1.0, 0.85, 0.68), size=10)
    add_area_light("SummitBehindGate", (0, 34, 8), (0, 22, 4), energy=14000, color=(1.0, 0.78, 0.25), size=12)

    char_cols = {}
    cast = ["c_lang", "rust", "java", "cpp", "python", "csharp", "go_lang", "javascript"]
    for i, k in enumerate(cast):
        x = (i - 3.5) * 1.4
        arm, col = spawn_hero(k, (x, 19.5, 0.0), rot_z_deg=180.0)
        char_cols[k] = col
        animate_breathing_and_gestures(arm, 1, 840, phase_offset=i * 11)

    # Animate Titan Gate blasting open at f640 -> f780!
    dl = bpy.data.objects.get("TitanDoor_L")
    dr = bpy.data.objects.get("TitanDoor_R")
    seal = bpy.data.objects.get("TitanGate_QuantumSeal")
    if dl and dr:
        animate_object_path(dl, keyframes_loc=[(1, (-3.2, 26, 6.5)), (640, (-3.2, 26, 6.5)), (760, (-9.8, 26, 6.5))])
        animate_object_path(dr, keyframes_loc=[(1, ( 3.2, 26, 6.5)), (640, ( 3.2, 26, 6.5)), (760, ( 9.8, 26, 6.5))])
    if seal:
        animate_object_path(seal, keyframes_scale=[(1, (1, 1, 1)), (635, (1, 1, 1)), (665, (0.01, 0.01, 0.01))])

    create_3d_hud_callout("JSBridgeHUD", "bridge_final_v2_REAL.js", "STATUS: CRUMBLING", (0.0, 11.0, 2.4), CHARACTER_PALETTES["javascript"]["accent"], scale=0.85)
    apply_scene_lipsync("scene_07", char_cols)

    animate_camera_track(
        "Cam_S07",
        [
            (1,   (6.0, 2.0, 3.2),   (0.0, 11.0, 1.2)),
            (280, (-5.5, 13.0, 2.2), (0.0, 19.5, 1.5)),
            (540, (5.5, 14.5, 2.4),  (0.0, 23.0, 3.5)),
            (840, (0.0, 12.0, 3.2),  (0.0, 27.0, 5.0)),
        ],
        lens=36.0,
        fstop=4.0,
    )
    _save("scene_07")


def build_scene_08():
    """Scene 8: The Final Climb (3:45-4:30 | 1080 frames) - Epic lightning storm sprint to the summit."""
    scene, meta = init_scene("scene_08", samples=36)
    setup_realm_world(scene, "final_climb")
    build_speed_trial_chasm()
    add_area_light("ClimbGoldHorizon", (0, 60, 22), (0, 20, 4), energy=22000, color=(1.0, 0.78, 0.28), size=20)
    add_area_light("ClimbStormBlue", (-20, 10, 25), (0, 20, 2), energy=9000, color=(0.25, 0.65, 1.0), size=14)

    cast = ["go_lang", "cpp", "python", "java", "rust", "csharp", "javascript", "c_lang"]
    for i, k in enumerate(cast):
        x = (i - 3.5) * 1.55
        arm, _ = spawn_hero(k, (x, -2.0, 0.0), rot_z_deg=180.0, apply_idle=False)
        apply_run_cycle(arm, 1, 1080, stride_frames=12, intensity=1.2)
        animate_object_path(arm, keyframes_loc=[(1, (x, -2.0, 0.0)), (1080, (x * 0.7, 42.0, 2.0))])

    animate_camera_track(
        "Cam_S08",
        [
            (1,    (9.0, -8.0, 5.0),   (0.0, 4.0, 1.5)),
            (360,  (-9.0, 12.0, 4.2),  (0.0, 16.0, 1.8)),
            (720,  (8.5, 28.0, 3.8),   (0.0, 30.0, 2.0)),
            (1080, (0.0, 32.0, 5.5),   (0.0, 48.0, 4.0)),
        ],
        lens=32.0,
        fstop=4.0,
    )
    _save("scene_08")


def build_scene_09():
    """Scene 9: The Summit (4:30-5:00 | 720 frames) - All 8 arrive around the Golden Crown; single-word answers."""
    scene, meta = init_scene("scene_09", samples=36)
    setup_realm_world(scene, "golden_summit")
    build_golden_summit()
    crown = build_golden_crown((0, 0, 3.3), scale=0.95)
    animate_object_path(crown, keyframes_rot_deg=[(1, (0, 0, 0)), (720, (0, 0, 180))])

    add_area_light("SummitKey", (10, -12, 14), (0, 0, 2), energy=7500, color=(1.0, 0.90, 0.68), size=12)
    add_area_light("CrownTopLight", (0, 0, 12), (0, 0, 2), energy=6000, color=(1.0, 0.82, 0.30), size=6)

    cast = ["cpp", "python", "rust", "java", "javascript", "go_lang", "c_lang", "csharp"]
    char_cols = {}
    for i, k in enumerate(cast):
        ang = (i / 8.0) * 2.0 * math.pi - math.pi * 0.5
        r = 5.4
        x, y = math.cos(ang) * r, math.sin(ang) * r
        yaw_deg = math.degrees(math.atan2(-x, -y))
        arm, col = spawn_hero(k, (x, y, 0.0), rot_z_deg=yaw_deg)
        char_cols[k] = col
        animate_breathing_and_gestures(arm, 1, 720, phase_offset=i * 15)

    apply_scene_lipsync("scene_09", char_cols)

    # Sweeping circular orbit around the crown & competitors
    animate_camera_track(
        "Cam_S09",
        [
            (1,   (0.0, -13.0, 3.8),  (0.0, 0.0, 2.2)),
            (240, (11.5, -6.5, 2.8),  (0.0, 0.0, 2.5)),
            (480, (7.0, 9.5, 2.4),    (0.0, 0.0, 2.2)),
            (720, (-9.5, -7.5, 2.6),  (0.0, 0.0, 3.0)),
        ],
        lens=42.0,
        fstop=3.5,
    )
    _save("scene_09")


def build_scene_10():
    """Scene 10: The Twist (5:00-5:30 | 720 frames) - Holographic revelation & 8 radiant flashback spheres."""
    scene, meta = init_scene("scene_10", samples=36)
    setup_realm_world(scene, "golden_summit")
    build_golden_summit()
    crown = build_golden_crown((0, 0, 4.2), scale=1.1)
    animate_object_path(crown, keyframes_rot_deg=[(1, (0, 0, 0)), (720, (0, 0, 360))], keyframes_scale=[(1, (1.1, 1.1, 1.1)), (560, (1.1, 1.1, 1.1)), (720, (1.8, 1.8, 1.8))])

    add_area_light("CelestialKey", (0, -14, 18), (0, 0, 3), energy=9500, color=(1.0, 0.92, 0.72), size=16)

    # Massive holographic inscription in the sky
    create_3d_hud_callout(
        "TwistInscription",
        "THERE IS NO SINGLE GREATEST PROGRAMMING LANGUAGE",
        "GREATNESS IS DETERMINED BY WHAT YOU CAN CREATE",
        location=(0.0, 5.5, 7.6),
        accent_rgb=(1.0, 0.84, 0.25),
        scale=1.65,
    )

    # 8 heroes standing in semi-circle gazing up + 8 colored flashback orbs orbiting overhead
    cast = ["c_lang", "rust", "java", "cpp", "python", "csharp", "go_lang", "javascript"]
    for i, k in enumerate(cast):
        ang = math.radians(-140 + i * (100.0 / 7.0))
        x, y = math.cos(ang) * 6.0, math.sin(ang) * 6.0
        arm, _ = spawn_hero(k, (x, y, 0.0), rot_z_deg=math.degrees(math.atan2(-x, -y)))
        animate_breathing_and_gestures(arm, 1, 720, phase_offset=i * 12)

        # Glowing domain sphere representing each language's contribution
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=0.65, location=(x * 1.15, y * 1.15, 4.4))
        orb = bpy.context.active_object
        orb.name = f"FlashbackOrb_{k}"
        from scripts.common.materials import make_emissive_material
        orb.data.materials.append(make_emissive_material(f"OrbMat_{k}", CHARACTER_PALETTES[k]["accent"], strength=7.0))
        animate_object_path(orb, keyframes_loc=[(1, (x * 1.15, y * 1.15, 3.8)), (360, (x * 1.15, y * 1.15, 5.2)), (720, (0.0, 0.0, 4.2))])

    animate_camera_track(
        "Cam_S10",
        [
            (1,   (0.0, -11.5, 2.2), (0.0, 2.0, 6.2)),
            (360, (8.5, -10.5, 3.4), (0.0, 0.0, 4.8)),
            (720, (0.0, -14.5, 4.0), (0.0, 0.0, 4.2)),
        ],
        lens=36.0,
        fstop=4.0,
    )
    _save("scene_10")


def build_scene_11():
    """Scene 11: The Final Shot (5:30-5:45 | 360 frames) - All heroes united + grand cosmic pullback & final title."""
    scene, meta = init_scene("scene_11", samples=40)
    setup_realm_world(scene, "golden_summit")
    build_golden_summit()
    crown = build_golden_crown((0, 0, 5.2), scale=1.35)
    animate_object_path(crown, keyframes_rot_deg=[(1, (0, 0, 0)), (360, (0, 0, 120))])

    add_area_light("FinaleSun", (12, -16, 18), (0, 0, 2), energy=11000, color=(1.0, 0.90, 0.68), size=16)
    add_area_light("FinaleRim", (0, 18, 12), (0, 0, 2), energy=9000, color=(0.35, 0.80, 1.0), size=16)

    # All 8 heroes side-by-side + HTML & TypeScript cheering right behind!
    cast = ["c_lang", "rust", "java", "cpp", "python", "csharp", "go_lang", "javascript"]
    for i, k in enumerate(cast):
        x = (i - 3.5) * 1.35
        arm, _ = spawn_hero(k, (x, -1.5, 0.0), rot_z_deg=0.0)
        animate_breathing_and_gestures(arm, 1, 360, phase_offset=i * 10)
    spawn_hero("html", (-2.4, 2.0, 0.0), rot_z_deg=0.0)
    spawn_hero("typescript", (2.4, 2.0, 0.0), rot_z_deg=0.0)

    final_title = create_3d_hud_callout(
        "FinalTitle",
        "THE GREATEST PROGRAMMING LANGUAGE OF ALL TIME?",
        "THE ONE THAT GETS THE JOB DONE.",
        location=(0.0, -4.0, 8.8),
        accent_rgb=(1.0, 0.82, 0.22),
        scale=1.9,
    )
    animate_object_path(final_title, keyframes_scale=[(1, (0.01, 0.01, 0.01)), (160, (0.01, 0.01, 0.01)), (210, (1.9, 1.9, 1.9)), (360, (1.9, 1.9, 1.9))])

    # Sweeping cosmic pullback!
    animate_camera_track(
        "Cam_S11",
        [
            (1,   (0.0, -10.5, 2.4),  (0.0, 0.0, 1.8)),
            (180, (0.0, -18.5, 5.5),  (0.0, 0.0, 4.2)),
            (360, (0.0, -32.0, 11.0), (0.0, 0.0, 6.0)),
        ],
        lens=35.0,
        fstop=5.6,
    )
    _save("scene_11")


def main():
    builders = [
        build_scene_01, build_scene_02, build_scene_03, build_scene_04,
        build_scene_05, build_scene_06, build_scene_07, build_scene_08,
        build_scene_09, build_scene_10, build_scene_11,
    ]
    for fn in builders:
        fn()
    print("\nALL 11 ANIMATED SCENES (8,280 FRAMES @ 24FPS) BUILT & SAVED!")


if __name__ == "__main__":
    main()
