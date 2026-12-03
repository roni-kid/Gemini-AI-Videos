"""Shared scene assembly, camera animation, lip-sync injection, and character acting helpers."""
import json
import math
from pathlib import Path
import bpy
from mathutils import Vector, Euler

from scripts.common.config import SCENES, FPS, VOICEOVERS_DIR, DOCS_DIR
from scripts.common.render_utils import configure_cycles_optix, setup_cinematic_compositor, add_area_light
from scripts.common.rig_utils import apply_run_cycle, apply_hero_idle_pose, keyframe_pose, set_interpolation_bezier
from scripts.characters.hero_builder import build_character


def init_scene(scene_key, samples=36):
    """Start a clean Blender 5.3 Cycles OptiX scene configured to the exact storyboard frame range."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    meta = SCENES[scene_key]
    scene = configure_cycles_optix(samples=samples, res_x=1920, res_y=1080, fps=FPS, use_motion_blur=True)
    setup_cinematic_compositor(scene, glare_threshold=1.15, glare_strength=0.32, glare_size=0.62)
    scene.frame_start = 1
    scene.frame_end = meta["frames"]
    scene.frame_current = 1
    return scene, meta


def animate_camera_track(name, keyframes, lens=42.0, fstop=4.0):
    """Create a smoothly animated camera tracking a moving 3D target empty.

    keyframes: list of (frame, cam_loc_xyz, target_loc_xyz)
    """
    tgt = bpy.data.objects.new(f"{name}_Target", None)
    tgt.empty_display_type = 'PLAIN_AXES'
    bpy.context.scene.collection.objects.link(tgt)

    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.clip_start = 0.05
    cam_data.clip_end = 5000.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = tgt
    cam_data.dof.aperture_fstop = fstop

    cam_obj = bpy.data.objects.new(name, cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)

    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = tgt
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

    for frame, cam_loc, tgt_loc in keyframes:
        cam_obj.location = Vector(cam_loc)
        cam_obj.keyframe_insert(data_path="location", frame=frame)
        tgt.location = Vector(tgt_loc)
        tgt.keyframe_insert(data_path="location", frame=frame)

    set_interpolation_bezier(cam_obj)
    set_interpolation_bezier(tgt)
    bpy.context.scene.camera = cam_obj
    return cam_obj, tgt


def animate_object_path(obj, keyframes_loc=None, keyframes_rot_deg=None, keyframes_scale=None):
    """Keyframe location, rotation (degrees), and scale with smooth Bezier easing."""
    if keyframes_loc:
        for f, loc in keyframes_loc:
            obj.location = Vector(loc)
            obj.keyframe_insert(data_path="location", frame=f)
    if keyframes_rot_deg:
        for f, rot in keyframes_rot_deg:
            obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot), 'XYZ')
            obj.keyframe_insert(data_path="rotation_euler", frame=f)
    if keyframes_scale:
        for f, sc in keyframes_scale:
            obj.scale = Vector(sc)
            obj.keyframe_insert(data_path="scale", frame=f)
    set_interpolation_bezier(obj)


def spawn_hero(key, location=(0, 0, 0), rot_z_deg=0.0, apply_idle=True):
    """Build a hero in the current scene at a given world location and yaw."""
    arm, col = build_character(key, apply_idle=apply_idle)
    arm.location = Vector(location)
    arm.rotation_euler = Euler((0, 0, math.radians(rot_z_deg)), 'XYZ')
    return arm, col


def animate_breathing_and_gestures(arm, start_f, end_f, phase_offset=0):
    """Add subtle living idle breathing, head micro-turns, and weight shift so nobody ever looks frozen."""
    step = 24
    for f in range(start_f, end_f + 1, step):
        t = (f + phase_offset) / 24.0
        breath = math.sin(t * 2.2) * 2.5
        head_yaw = math.sin(t * 0.9) * 6.0
        keyframe_pose(arm, f, {
            "chest": (-2 + breath, 0, 4),
            "head": (-2 - breath * 0.6, 2, head_yaw),
        })
    set_interpolation_bezier(arm)


def apply_scene_lipsync(scene_key, char_cols):
    """Apply automated audio-driven lip-sync shape keys (or lively talking fallback if VO not yet generated)."""
    manifest_p = DOCS_DIR / "voice_casting_manifest.json"
    curves_p = VOICEOVERS_DIR / "lipsync_curves.json"
    if not manifest_p.exists():
        return
    manifest = json.loads(manifest_p.read_text(encoding="utf-8"))
    curves = json.loads(curves_p.read_text(encoding="utf-8")) if curves_p.exists() else {}
    scene_start_s = SCENES[scene_key]["start_s"]

    for line in manifest["lines"]:
        if line["scene"] != scene_key:
            continue
        role = line["role"]
        if role not in char_cols:
            continue
        col = char_cols[role]
        mouth = next((o for o in col.objects if o.name.endswith("_Mouth")), None)
        if not mouth or not mouth.data.shape_keys:
            continue
        kbs = mouth.data.shape_keys.key_blocks
        local_start_f = max(1, int(round((line["start_s"] - scene_start_s) * FPS)))
        clip_key = f"{line['id']}_{role}"

        if clip_key in curves:
            frames = curves[clip_key]["frames"]
            for idx, v in enumerate(frames):
                f = local_start_f + idx
                for sk_n, val in [("Mouth_Open_A", v["A"]), ("Mouth_Wide_E", v["E"]), ("Mouth_Round_O", v["O"])]:
                    if sk_n in kbs:
                        kbs[sk_n].value = val
                        kbs[sk_n].keyframe_insert(data_path="value", frame=f)
        else:
            # Clean procedural syllable cadence fallback before Fish Audio VO is generated
            dur_f = max(24, int(len(line["text"]) / 14.0 * FPS))
            for idx in range(0, dur_f, 3):
                f = local_start_f + idx
                open_v = 0.72 if (idx % 6 == 0) else 0.12
                kbs["Mouth_Open_A"].value = open_v
                kbs["Mouth_Open_A"].keyframe_insert(data_path="value", frame=f)
            kbs["Mouth_Open_A"].value = 0.0
            kbs["Mouth_Open_A"].keyframe_insert(data_path="value", frame=local_start_f + dur_f + 2)
