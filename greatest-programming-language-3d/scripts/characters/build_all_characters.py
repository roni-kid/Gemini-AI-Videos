"""Build and save all 8 main competitors + 3 cameo 3D character rigs as individual .blend files."""
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language")
sys.path.insert(0, str(ROOT))

import bpy
from scripts.common.config import CHARACTER_PALETTES, CHARACTERS_DIR
from scripts.characters.hero_builder import build_character


def main():
    CHARACTERS_DIR.mkdir(parents=True, exist_ok=True)
    for key in CHARACTER_PALETTES:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        arm_obj, col = build_character(key, apply_idle=True)
        out_path = CHARACTERS_DIR / f"{key}.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(out_path))
        mesh_count = sum(1 for o in col.objects if o.type == 'MESH')
        bone_count = len(arm_obj.data.bones)
        mouth = next((o for o in col.objects if o.name.endswith("_Mouth")), None)
        sk_count = len(mouth.data.shape_keys.key_blocks) if (mouth and mouth.data.shape_keys) else 0
        print(f"[BUILT] {key:12s} -> {out_path.name:18s} | {mesh_count:2d} meshes | {bone_count} bones | {sk_count} lip-sync shape keys")


if __name__ == "__main__":
    main()
