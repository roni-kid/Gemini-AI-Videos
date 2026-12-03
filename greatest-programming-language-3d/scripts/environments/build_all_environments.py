"""Build and save all 7 modular 3D environment sets (.blend) and rebuild polished java.blend."""
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language")
sys.path.insert(0, str(ROOT))

import bpy
from scripts.common.config import ENVIRONMENTS_DIR, CHARACTERS_DIR
from scripts.characters.hero_builder import build_character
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
)


def save_env(name, mood, builder_fn):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_realm_world(bpy.context.scene, mood=mood)
    builder_fn()
    out = ENVIRONMENTS_DIR / f"{name}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    print(f"[ENV BUILT] {out.name:24s} | objects={len(bpy.data.objects)}")


def main():
    ENVIRONMENTS_DIR.mkdir(parents=True, exist_ok=True)

    # Rebuild polished java.blend (tightened sword crossguard-blade fit)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_character("java", apply_idle=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(CHARACTERS_DIR / "java.blend"))
    print("[CHAR POLISHED] java.blend")

    save_env("mount_algorithm", "night_legend", lambda: (build_mount_algorithm_peak(), build_golden_crown((0, 0, 134.0), scale=2.2)))
    save_env("base_arena",      "twilight",     build_base_arena)
    save_env("speed_trial",     "speed_day",    build_speed_trial_chasm)
    save_env("memory_forest",   "memory_fog",   build_memory_forest)
    save_env("ai_storm",        "ai_storm",     build_ai_storm_ridge)
    save_env("titan_gate",      "final_climb",  build_titan_gate_pass)
    save_env("golden_summit",   "golden_summit",lambda: (build_golden_summit(), build_golden_crown((0, 0, 3.2), scale=0.85)))

    print("ALL 7 ENVIRONMENTS BUILT & SAVED!")


if __name__ == "__main__":
    main()
