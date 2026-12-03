"""Batch Cycles OptiX render orchestrator, per-scene disk cleanup, FFmpeg assembly & SRT export.

Modes:
  python scripts/pipeline/render_film.py --mode preview_stills
  python scripts/pipeline/render_film.py --mode preview_animatic
  python scripts/pipeline/render_film.py --mode final [--scene scene_01]
"""
import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language")
sys.path.insert(0, str(ROOT))

from scripts.common.config import BLENDER_EXE, SCENES, SCENES_DIR, PREVIEWS_DIR, SCENE_RENDERS_DIR, EXPORTS_DIR, FPS
from scripts.common.hud_builder import export_srt_from_manifest

OPTIX_CACHE = ROOT / ".optix_cache"
WORKER_SCRIPT = ROOT / "scripts" / "pipeline" / "optix_render_worker.py"


def run_blender_worker(blend_path: Path, worker_args: list[str]):
    OPTIX_CACHE.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["OPTIX_CACHE_PATH"] = str(OPTIX_CACHE)
    cmd = [str(BLENDER_EXE), "--background", str(blend_path), "--python", str(WORKER_SCRIPT), "--"] + worker_args
    subprocess.run(cmd, cwd=str(OPTIX_CACHE), env=env, check=True)


def render_preview_stills():
    """Render 1 hero Cycles OptiX keyframe from every scene (11 stills) for fast visual QA."""
    out_dir = PREVIEWS_DIR / "scene_stills"
    out_dir.mkdir(parents=True, exist_ok=True)
    hero_frames = {
        "scene_01": 600,
        "scene_02": 1060,
        "scene_03": 395,
        "scene_04": 495,
        "scene_05": 460,
        "scene_06": 460,
        "scene_07": 680,
        "scene_08": 540,
        "scene_09": 240,
        "scene_10": 360,
        "scene_11": 260,
    }
    t0 = time.time()
    for sk in SCENES:
        bp = SCENES_DIR / f"{sk}.blend"
        if not bp.exists():
            print(f"[SKIP] Missing {bp}")
            continue
        f = hero_frames[sk]
        out_png = out_dir / f"{sk}_f{f:04d}.png"
        ts = time.time()
        run_blender_worker(bp, ["--res-x", "1280", "--res-y", "720", "--samples", "28", "--still-frame", str(f), "--filepath", str(out_png)])
        print(f"[STILL] {out_png.name} in {time.time() - ts:.1f}s")
    print(f"ALL 11 SCENE STILLS RENDERED in {time.time() - t0:.1f}s -> {out_dir}")


def render_scene_mp4(scene_key: str, res_x=1920, res_y=1080, samples=36, frame_step=1, out_dir=SCENE_RENDERS_DIR, resume_frames=True):
    """Render a scene's PNG sequence on RTX OptiX GPU, encode to H.264 MP4, and purge temp PNGs."""
    bp = SCENES_DIR / f"{scene_key}.blend"
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_frames = out_dir / f"_tmp_{scene_key}"
    if not resume_frames and tmp_frames.exists():
        shutil.rmtree(tmp_frames)
    tmp_frames.mkdir(parents=True, exist_ok=True)

    # Remove the very last frame when resuming in case an earlier kill interrupted mid-write
    if resume_frames:
        existing_pngs = sorted(tmp_frames.glob("frame_*.png"))
        if existing_pngs:
            existing_pngs[-1].unlink(missing_ok=True)
            print(f"[RESUME] Keeping {len(list(tmp_frames.glob('frame_*.png')))} already-rendered frames for {scene_key}", flush=True)

    worker_args = [
        "--res-x", str(res_x),
        "--res-y", str(res_y),
        "--samples", str(samples),
        "--frame-step", str(frame_step),
        "--filepath", str(tmp_frames / "frame_"),
    ]
    if resume_frames:
        worker_args.append("--resume")

    t0 = time.time()
    run_blender_worker(bp, worker_args)

    # Encode rendered PNG sequence -> high-bitrate H.264 MP4
    out_mp4 = out_dir / f"{scene_key}.mp4"
    eff_fps = FPS / frame_step
    # Use glob/pattern via concat or start_number
    pngs = sorted(tmp_frames.glob("frame_*.png"))
    if not pngs:
        raise RuntimeError(f"No frames rendered for {scene_key}")

    list_txt = tmp_frames / "frames.txt"
    frame_dur = 1.0 / eff_fps
    list_txt.write_text(
        "\n".join(f"file '{p.as_posix()}'\nduration {frame_dur:.6f}" for p in pngs) + f"\nfile '{pngs[-1].as_posix()}'\n",
        encoding="utf-8",
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_txt),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-crf", "16" if samples >= 32 else "22", "-preset", "medium",
            str(out_mp4),
        ],
        check=True,
    )
    shutil.rmtree(tmp_frames, ignore_errors=True)
    print(f"[SCENE MP4] {out_mp4.name} ({len(pngs)} frames) in {time.time() - t0:.1f}s")
    return out_mp4


def assemble_final_film(scene_dir: Path, out_mp4: Path):
    """Concatenate all 11 scene MP4s + master_mix.wav + subtle cinematic grade & export .srt."""
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    concat_txt = scene_dir / "concat_scenes.txt"
    lines = []
    for sk in SCENES:
        mp4 = scene_dir / f"{sk}.mp4"
        if mp4.exists():
            lines.append(f"file '{mp4.as_posix()}'")
    if not lines:
        raise RuntimeError(f"No scene MP4s found in {scene_dir}")
    concat_txt.write_text("\n".join(lines) + "\n", encoding="utf-8")

    master_wav = ROOT / "audio" / "master_mix.wav"
    cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt)]
    if master_wav.exists():
        cmd += ["-i", str(master_wav), "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "256k", "-shortest"]
    else:
        cmd += ["-an"]

    # Subtle unified cinematic grade (slight contrast + saturation polish)
    cmd += [
        "-vf", "eq=contrast=1.04:saturation=1.08:brightness=0.01",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS), "-crf", "16", "-preset", "slow",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
    srt_path = export_srt_from_manifest()
    print(f"\nFINAL EXPORT COMPLETE:\n  Video: {out_mp4}\n  Subtitles: {srt_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["preview_stills", "preview_animatic", "final"], required=True)
    parser.add_argument("--scene", default=None, help="Optional single scene key (e.g. scene_01)")
    args = parser.parse_args()

    if args.mode == "preview_stills":
        render_preview_stills()
    elif args.mode == "preview_animatic":
        prev_dir = PREVIEWS_DIR / "animatic_scenes"
        keys = [args.scene] if args.scene else list(SCENES.keys())
        for sk in keys:
            render_scene_mp4(sk, res_x=960, res_y=540, samples=12, frame_step=12, out_dir=prev_dir)
        if not args.scene:
            assemble_final_film(prev_dir, PREVIEWS_DIR / "preview_animatic.mp4")
    elif args.mode == "final":
        keys = [args.scene] if args.scene else list(SCENES.keys())
        for sk in keys:
            existing = SCENE_RENDERS_DIR / f"{sk}.mp4"
            if existing.exists() and existing.stat().st_size > 1_000_000:
                print(f"[CACHED FINAL] {existing.name} ({existing.stat().st_size // 1024} KB)")
                continue
            render_scene_mp4(sk, res_x=1920, res_y=1080, samples=36, frame_step=1, out_dir=SCENE_RENDERS_DIR)
        if not args.scene:
            assemble_final_film(SCENE_RENDERS_DIR, EXPORTS_DIR / "The_Greatest_Programming_Language.mp4")


if __name__ == "__main__":
    main()
