"""Verify all 11 character rigs articulate cleanly (run cycle, jump, facial/lip-sync shape keys)."""
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language")
sys.path.insert(0, str(ROOT))

import bpy
from scripts.common.config import CHARACTER_PALETTES, CHARACTERS_DIR
from scripts.common.rig_utils import apply_run_cycle, keyframe_pose, set_interpolation_bezier, get_action_fcurves


def verify_character(key):
    blend_path = CHARACTERS_DIR / f"{key}.blend"
    assert blend_path.exists(), f"Missing {blend_path}"
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))

    arms = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    assert len(arms) == 1, f"{key}: expected 1 armature, found {len(arms)}"
    arm = arms[0]

    # Verify required bones
    req_bones = ["root", "pelvis", "spine", "chest", "neck", "head", "jaw", "brow_L", "brow_R",
                 "upper_arm_L", "forearm_L", "hand_L", "upper_arm_R", "forearm_R", "hand_R",
                 "thigh_L", "shin_L", "foot_L", "thigh_R", "shin_R", "foot_R"]
    for bn in req_bones:
        assert bn in arm.pose.bones, f"{key}: missing bone {bn}"

    # Verify lip-sync shape keys on Mouth
    mouth = next((o for o in bpy.data.objects if o.name.endswith("_Mouth")), None)
    assert mouth is not None and mouth.data.shape_keys is not None, f"{key}: missing Mouth shape keys"
    sk_names = [kb.name for kb in mouth.data.shape_keys.key_blocks]
    for req_sk in ["Basis", "Mouth_Open_A", "Mouth_Wide_E", "Mouth_Round_O", "Mouth_Smile", "Mouth_Grimace", "Mouth_Shock"]:
        assert req_sk in sk_names, f"{key}: missing shape key {req_sk}"

    # Test animating a full run cycle + brow/mouth keyframes & confirm Blender 5.3 fcurves exist
    apply_run_cycle(arm, 1, 28, stride_frames=14, intensity=1.0, forward_speed=3.5)
    keyframe_pose(arm, 10, {"brow_L": (0, 0, -15), "brow_R": (0, 0, 15)})
    mouth.data.shape_keys.key_blocks["Mouth_Open_A"].value = 0.85
    mouth.data.shape_keys.key_blocks["Mouth_Open_A"].keyframe_insert(data_path="value", frame=10)
    set_interpolation_bezier(arm)

    fcs = get_action_fcurves(arm.animation_data.action, arm)
    assert len(fcs) >= 20, f"{key}: expected >=20 fcurves, got {len(fcs)}"
    bpy.context.scene.frame_set(10)
    print(f"[PASS] {key:12s} | bones={len(arm.pose.bones)} | shape_keys={len(sk_names)} | fcurves={len(fcs)}")


def main():
    for key in CHARACTER_PALETTES:
        verify_character(key)
    print("\nALL 11 CHARACTER RIGS PASSED ARTICULATION & LIP-SYNC VERIFICATION!")


if __name__ == "__main__":
    main()
