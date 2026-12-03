"""Reusable Blender 5.3 skeletal rig, pose, expression, and animation helpers."""
import bpy
import math
from mathutils import Vector, Euler


def get_action_fcurves(action, obj):
    """Blender 5.3-safe helper to retrieve fcurves from a layered Action (or legacy Action)."""
    if action is None:
        return []
    if hasattr(action, "fcurves"):
        return list(action.fcurves)
    # Blender 5.x layered Action API
    slot = None
    if obj and obj.animation_data and hasattr(obj.animation_data, "action_slot"):
        slot = obj.animation_data.action_slot
    if slot is None and len(action.slots) > 0:
        slot = action.slots[0]
    if slot is None:
        return []
    fcurves = []
    for layer in action.layers:
        for strip in layer.strips:
            if hasattr(strip, "channelbag"):
                bag = strip.channelbag(slot)
                if bag is not None:
                    fcurves.extend(bag.fcurves)
    return fcurves


def set_interpolation_bezier(obj):
    """Ensure smooth Bezier interpolation on all animation curves (Blender 5.3 compatible)."""
    if not obj.animation_data or not obj.animation_data.action:
        return
    for fc in get_action_fcurves(obj.animation_data.action, obj):
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.handle_left_type = 'AUTO_CLAMPED'
            kp.handle_right_type = 'AUTO_CLAMPED'


def create_humanoid_armature(name, height=1.82, shoulder_w=0.22, hip_w=0.11, collection=None):
    """Create a clean, consistent 25-bone articulated humanoid rig facing -Y (standard Blender front)."""
    s = height / 1.82  # scale factor relative to standard 1.82m hero
    arm_data = bpy.data.armatures.new(f"{name}_Armature")
    arm_data.display_type = 'OCTAHEDRAL'
    arm_obj = bpy.data.objects.new(f"{name}_Rig", arm_data)
    (collection or bpy.context.scene.collection).objects.link(arm_obj)

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_data.edit_bones

    def add_bone(bname, head, tail, parent=None, use_connect=False):
        b = eb.new(bname)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent is not None:
            b.parent = eb[parent]
            b.use_connect = use_connect
        return b

    # Key heights (scaled by s)
    z_foot = 0.0
    z_ankle = 0.09 * s
    z_knee = 0.49 * s
    z_hip = 0.92 * s
    z_waist = 1.07 * s
    z_chest = 1.38 * s
    z_neck = 1.48 * s
    z_head = 1.56 * s
    z_crown = 1.82 * s

    sw = shoulder_w * s
    hw = hip_w * s

    # Root & Spine
    add_bone("root", (0, 0, 0), (0, 0.25 * s, 0))
    add_bone("pelvis", (0, 0, z_hip), (0, 0, z_waist), "root")
    add_bone("spine", (0, 0, z_waist), (0, 0, z_chest), "pelvis", True)
    add_bone("chest", (0, 0, z_chest), (0, 0, z_neck), "spine", True)
    add_bone("neck", (0, 0, z_neck), (0, 0, z_head), "chest", True)
    add_bone("head", (0, 0, z_head), (0, 0, z_crown), "neck", True)
    # Jaw & brow control bones for direct expressive animation
    add_bone("jaw", (0, -0.02 * s, z_head + 0.04 * s), (0, -0.10 * s, z_head + 0.01 * s), "head")
    add_bone("brow_L", (0.045 * s, -0.10 * s, z_head + 0.16 * s), (0.075 * s, -0.10 * s, z_head + 0.16 * s), "head")
    add_bone("brow_R", (-0.045 * s, -0.10 * s, z_head + 0.16 * s), (-0.075 * s, -0.10 * s, z_head + 0.16 * s), "head")

    # Arms & Legs (L = +X, R = -X when facing -Y)
    for side, sign in [("L", 1.0), ("R", -1.0)]:
        add_bone(f"clavicle_{side}", (0.04 * sign * s, 0, z_chest + 0.03 * s), (sw * sign, 0, z_chest + 0.04 * s), "chest")
        add_bone(f"upper_arm_{side}", (sw * sign, 0, z_chest + 0.02 * s), ((sw + 0.04 * s) * sign, 0.02 * s, z_waist + 0.07 * s), f"clavicle_{side}")
        add_bone(f"forearm_{side}", ((sw + 0.04 * s) * sign, 0.02 * s, z_waist + 0.07 * s), ((sw + 0.06 * s) * sign, -0.03 * s, z_hip - 0.04 * s), f"upper_arm_{side}", True)
        add_bone(f"hand_{side}", ((sw + 0.06 * s) * sign, -0.03 * s, z_hip - 0.04 * s), ((sw + 0.07 * s) * sign, -0.05 * s, z_hip - 0.16 * s), f"forearm_{side}", True)

        add_bone(f"thigh_{side}", (hw * sign, 0, z_hip), (hw * sign, -0.02 * s, z_knee), "pelvis")
        add_bone(f"shin_{side}", (hw * sign, -0.02 * s, z_knee), (hw * sign, 0.01 * s, z_ankle), f"thigh_{side}", True)
        add_bone(f"foot_{side}", (hw * sign, 0.01 * s, z_ankle), (hw * sign, -0.15 * s, z_foot + 0.02 * s), f"shin_{side}", True)

    bpy.ops.object.mode_set(mode='OBJECT')

    # Use XYZ Euler rotation on all pose bones for intuitive animation scripting
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'XYZ'

    return arm_obj


def parent_to_bone(obj, arm_obj, bone_name):
    """Rigidly parent a mesh object to a specific bone while preserving its world transform."""
    bpy.context.view_layer.update()
    world_mat = obj.matrix_world.copy()
    obj.parent = arm_obj
    obj.parent_type = 'BONE'
    obj.parent_bone = bone_name
    bpy.context.view_layer.update()
    obj.matrix_world = world_mat
    bpy.context.view_layer.update()


def reset_pose(arm_obj):
    """Reset all pose bones to rest transform."""
    for pb in arm_obj.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)


def keyframe_pose(arm_obj, frame, bone_rotations=None, bone_locations=None):
    """Apply and keyframe bone rotations (degrees) and locations at a given frame."""
    if bone_rotations:
        for bname, deg_xyz in bone_rotations.items():
            pb = arm_obj.pose.bones.get(bname)
            if pb:
                pb.rotation_euler = Euler(
                    (math.radians(deg_xyz[0]), math.radians(deg_xyz[1]), math.radians(deg_xyz[2])),
                    'XYZ',
                )
                pb.keyframe_insert(data_path="rotation_euler", frame=frame)
    if bone_locations:
        for bname, loc_xyz in bone_locations.items():
            pb = arm_obj.pose.bones.get(bname)
            if pb:
                pb.location = Vector(loc_xyz)
                pb.keyframe_insert(data_path="location", frame=frame)


def apply_run_cycle(arm_obj, start_frame, end_frame, stride_frames=14, intensity=1.0, forward_speed=0.0):
    """Apply a snappy athletic run/sprint cycle to a humanoid rig."""
    f = start_frame
    step = max(2, stride_frames // 4)
    phase = 0
    while f <= end_frame:
        p = phase % 4
        # Contact L, Passing L, Contact R, Passing R
        if p == 0:
            rots = {
                "pelvis": (8 * intensity, 0, 10 * intensity),
                "spine": (10 * intensity, 0, -8 * intensity),
                "chest": (6 * intensity, 0, -10 * intensity),
                "head": (-14 * intensity, 0, 6 * intensity),
                "thigh_L": (-48 * intensity, 0, 0),
                "shin_L": (18 * intensity, 0, 0),
                "foot_L": (-10 * intensity, 0, 0),
                "thigh_R": (36 * intensity, 0, 0),
                "shin_R": (58 * intensity, 0, 0),
                "foot_R": (15 * intensity, 0, 0),
                "upper_arm_L": (34 * intensity, 0, 10),
                "forearm_L": (-65 * intensity, 0, 0),
                "upper_arm_R": (-42 * intensity, 0, -10),
                "forearm_R": (-78 * intensity, 0, 0),
            }
            locs = {"pelvis": (0, 0, -0.05 * intensity)}
        elif p == 1:
            rots = {
                "pelvis": (6 * intensity, 0, 0),
                "spine": (8 * intensity, 0, 0),
                "chest": (5 * intensity, 0, 0),
                "head": (-10 * intensity, 0, 0),
                "thigh_L": (-8 * intensity, 0, 0),
                "shin_L": (10 * intensity, 0, 0),
                "foot_L": (0, 0, 0),
                "thigh_R": (-16 * intensity, 0, 0),
                "shin_R": (88 * intensity, 0, 0),
                "foot_R": (18 * intensity, 0, 0),
                "upper_arm_L": (0, 0, 12),
                "forearm_L": (-60 * intensity, 0, 0),
                "upper_arm_R": (0, 0, -12),
                "forearm_R": (-60 * intensity, 0, 0),
            }
            locs = {"pelvis": (0, 0, 0.06 * intensity)}
        elif p == 2:
            rots = {
                "pelvis": (8 * intensity, 0, -10 * intensity),
                "spine": (10 * intensity, 0, 8 * intensity),
                "chest": (6 * intensity, 0, 10 * intensity),
                "head": (-14 * intensity, 0, -6 * intensity),
                "thigh_R": (-48 * intensity, 0, 0),
                "shin_R": (18 * intensity, 0, 0),
                "foot_R": (-10 * intensity, 0, 0),
                "thigh_L": (36 * intensity, 0, 0),
                "shin_L": (58 * intensity, 0, 0),
                "foot_L": (15 * intensity, 0, 0),
                "upper_arm_R": (34 * intensity, 0, -10),
                "forearm_R": (-65 * intensity, 0, 0),
                "upper_arm_L": (-42 * intensity, 0, 10),
                "forearm_L": (-78 * intensity, 0, 0),
            }
            locs = {"pelvis": (0, 0, -0.05 * intensity)}
        else:
            rots = {
                "pelvis": (6 * intensity, 0, 0),
                "spine": (8 * intensity, 0, 0),
                "chest": (5 * intensity, 0, 0),
                "head": (-10 * intensity, 0, 0),
                "thigh_R": (-8 * intensity, 0, 0),
                "shin_R": (10 * intensity, 0, 0),
                "foot_R": (0, 0, 0),
                "thigh_L": (-16 * intensity, 0, 0),
                "shin_L": (88 * intensity, 0, 0),
                "foot_L": (18 * intensity, 0, 0),
                "upper_arm_R": (0, 0, -12),
                "forearm_R": (-60 * intensity, 0, 0),
                "upper_arm_L": (0, 0, 12),
                "forearm_L": (-60 * intensity, 0, 0),
            }
            locs = {"pelvis": (0, 0, 0.06 * intensity)}

        keyframe_pose(arm_obj, f, rots, locs)
        if forward_speed != 0.0:
            dt = (f - start_frame) / 24.0
            arm_obj.location.y = -forward_speed * dt
            arm_obj.keyframe_insert(data_path="location", frame=f)
        f += step
        phase += 1

    set_interpolation_bezier(arm_obj)


def apply_hero_idle_pose(arm_obj, frame=1, stance="confident"):
    """Apply an expressive, grounded athletic heroic pose (feet wide apart in local bone Z-splay)."""
    reset_pose(arm_obj)
    if stance == "confident":  # Python / C# / TypeScript
        rots = {
            "pelvis": (0, 0, -8),
            "spine": (0, 0, 4),
            "chest": (-3, 0, 6),
            "head": (-2, 4, -8),
            "upper_arm_L": (8, 0, -14),
            "forearm_L": (-34, 0, 8),
            "upper_arm_R": (-6, 0, 14),
            "forearm_R": (-24, 0, -8),
            "thigh_L": (-6, 0, -10),
            "shin_L": (8, 0, 4),
            "thigh_R": (5, 0, 10),
            "shin_R": (6, 0, -4),
        }
    elif stance == "power":  # C++ / Rust / Assembly
        rots = {
            "pelvis": (3, 0, -8),
            "spine": (4, 0, 5),
            "chest": (4, 0, 6),
            "head": (-5, 0, -8),
            "upper_arm_L": (-14, 0, -18),
            "forearm_L": (-48, 0, 12),
            "upper_arm_R": (10, 0, 18),
            "forearm_R": (-38, 0, -12),
            "thigh_L": (-10, 0, -14),
            "shin_L": (14, 0, 6),
            "thigh_R": (8, 0, 14),
            "shin_R": (10, 0, -6),
        }
    elif stance == "chaotic":  # JavaScript / HTML
        rots = {
            "pelvis": (-3, 3, 10),
            "spine": (4, -4, -6),
            "chest": (4, -3, -6),
            "head": (-3, 6, 8),
            "upper_arm_L": (-26, 0, -22),
            "forearm_L": (-58, 0, 14),
            "upper_arm_R": (16, 0, 24),
            "forearm_R": (-48, 0, -14),
            "thigh_L": (-10, 0, -14),
            "shin_L": (16, 0, 6),
            "thigh_R": (8, 0, 14),
            "shin_R": (12, 0, -6),
        }
    elif stance == "speed":  # Go
        rots = {
            "pelvis": (8, 0, -10),
            "spine": (8, 0, 6),
            "chest": (6, 0, 6),
            "head": (-14, 0, -8),
            "upper_arm_L": (-22, 0, -16),
            "forearm_L": (-56, 0, 6),
            "upper_arm_R": (24, 0, 16),
            "forearm_R": (-42, 0, -6),
            "thigh_L": (-16, 0, -12),
            "shin_L": (20, 0, 5),
            "thigh_R": (12, 0, 12),
            "shin_R": (16, 0, -5),
        }
    elif stance == "elder":  # C
        rots = {
            "pelvis": (3, 0, -5),
            "spine": (5, 0, 3),
            "chest": (3, 0, 4),
            "head": (-6, 0, -5),
            "upper_arm_L": (6, 0, -10),
            "forearm_L": (-26, 0, 6),
            "upper_arm_R": (-24, 0, 14),
            "forearm_R": (-50, 0, -8),
            "thigh_L": (-5, 0, -9),
            "shin_L": (8, 0, 3),
            "thigh_R": (5, 0, 9),
            "shin_R": (7, 0, -3),
        }
    else:  # knight / Java
        rots = {
            "pelvis": (0, 0, -6),
            "spine": (-2, 0, 3),
            "chest": (-2, 0, 5),
            "head": (2, 0, -5),
            "upper_arm_L": (6, 0, -14),
            "forearm_L": (-34, 0, 8),
            "upper_arm_R": (-14, 0, 16),
            "forearm_R": (-42, 0, -8),
            "thigh_L": (-5, 0, -11),
            "shin_L": (6, 0, 4),
            "thigh_R": (5, 0, 11),
            "shin_R": (5, 0, -4),
        }
    keyframe_pose(arm_obj, frame, rots)
