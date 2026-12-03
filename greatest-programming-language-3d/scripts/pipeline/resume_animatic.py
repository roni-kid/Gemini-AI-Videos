import sys
from pathlib import Path
sys.path.insert(0, r'C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language')
from scripts.common.config import SCENES, PREVIEWS_DIR
from scripts.pipeline.render_film import render_scene_mp4, assemble_final_film

prev_dir = PREVIEWS_DIR / "animatic_scenes"
for sk in SCENES:
    mp4 = prev_dir / f"{sk}.mp4"
    if mp4.exists() and mp4.stat().st_size > 100000:
        print(f"[CACHED] {mp4.name}")
    else:
        render_scene_mp4(sk, res_x=960, res_y=540, samples=12, frame_step=12, out_dir=prev_dir)

assemble_final_film(prev_dir, PREVIEWS_DIR / "preview_animatic.mp4")
