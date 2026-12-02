"""End-to-end build pipeline: audio synthesis/mix -> all 13 scenes -> final film assembly."""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

AUDIO_SCRIPTS: List[Path] = [
    ROOT / "scripts" / "audio" / "synth_sfx.py",
    ROOT / "scripts" / "audio" / "generate_voices.py",
    ROOT / "scripts" / "audio" / "lipsync_analyzer.py",
    ROOT / "scripts" / "audio" / "mix_audio.py",
]

ALL_SCENES: List[str] = [
    "scene_01",
    "scene_02",
    "scene_03",
    "scene_04",
    "scene_05",
    "scene_06",
    "scene_07",
    "scene_08",
    "scene_09",
    "scene_10",
    "scene_11",
    "credits",
    "post_credit",
]


def _run_py(script_path: Path) -> None:
    if not script_path.is_file():
        raise FileNotFoundError(f"Script not found: {script_path}")
    print(f"\n=== Running {script_path.relative_to(ROOT)} ===", flush=True)
    t0 = time.perf_counter()
    subprocess.run([sys.executable, str(script_path)], cwd=str(ROOT), check=True)
    print(f"=== Finished {script_path.name} in {time.perf_counter() - t0:.2f}s ===", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="End-to-end render pipeline for THE GREATEST PROGRAMMING LANGUAGE OF ALL TIME.")
    parser.add_argument("--skip-audio", action="store_true", help="Skip audio synthesis, lip-sync, and mixing")
    parser.add_argument("--audio-only", action="store_true", help="Run only audio pipeline scripts")
    parser.add_argument("--assemble-only", action="store_true", help="Skip audio and scene rendering; only assemble final MP4")
    parser.add_argument("--scenes", nargs="+", default=None, help="Specific scene IDs to render (e.g. scene_01 scene_04)")
    args = parser.parse_args()

    t_start = time.perf_counter()

    if not args.skip_audio and not args.assemble_only:
        for script in AUDIO_SCRIPTS:
            _run_py(script)
        if args.audio_only:
            print(f"\nAudio pipeline completed in {time.perf_counter() - t_start:.2f}s")
            return

    if not args.assemble_only:
        targets = args.scenes if args.scenes else ALL_SCENES
        for sid in targets:
            _run_py(ROOT / "scenes" / f"{sid}.py")

    _run_py(ROOT / "scripts" / "assemble_film.py")
    print(f"\nFull pipeline completed in {time.perf_counter() - t_start:.2f}s")


if __name__ == "__main__":
    main()
