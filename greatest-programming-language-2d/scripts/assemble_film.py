"""Assemble the 13 rendered scene MP4s and master_mix.wav into the final 1080p30 film."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SCENES_DIR = ROOT / "renders" / "scenes"
PREVIEWS_DIR = ROOT / "renders" / "previews"
AUDIO_MASTER = ROOT / "audio" / "master_mix.wav"
EXPORTS_DIR = ROOT / "exports"
FINAL_MP4 = EXPORTS_DIR / "The_Greatest_Programming_Language.mp4"
FINAL_SRT = EXPORTS_DIR / "The_Greatest_Programming_Language.srt"

SCENE_ORDER: List[Tuple[str, int, float]] = [
    ("scene_01", 900, 30.0),
    ("scene_02", 1350, 45.0),
    ("scene_03", 600, 20.0),
    ("scene_04", 900, 30.0),
    ("scene_05", 1050, 35.0),
    ("scene_06", 900, 30.0),
    ("scene_07", 1050, 35.0),
    ("scene_08", 1350, 45.0),
    ("scene_09", 900, 30.0),
    ("scene_10", 900, 30.0),
    ("scene_11", 450, 15.0),
    ("credits", 300, 10.0),
    ("post_credit", 240, 8.0),
]

SPOT_CHECK_TIMESTAMPS: List[Tuple[str, str]] = [
    ("01_prologue", "00:00:25.000"),
    ("02_entrances", "00:00:55.000"),
    ("04_speed_trial", "00:01:48.000"),
    ("06_ai_storm", "00:02:55.000"),
    ("09_summit", "00:04:45.000"),
    ("13_post_credit", "00:05:59.800"),
]


def _ffprobe_json(path: Path) -> dict:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "stream=index,codec_type,codec_name,width,height,pix_fmt,sample_aspect_ratio,r_frame_rate,avg_frame_rate,time_base,nb_frames,sample_rate,channels,duration",
        "-show_entries",
        "format=duration,size,bit_rate",
        "-of",
        "json",
        str(path),
    ]
    out = subprocess.check_output(cmd, text=True)
    return json.loads(out)


def clean_temp_scene_files(scenes_dir: Path = SCENES_DIR) -> List[Path]:
    """Remove leftover temporary *_raw.mp4 or *_video.mp4 files if present."""
    removed: List[Path] = []
    for pattern in ("*_raw.mp4", "*_video.mp4", "*.tmp.mp4"):
        for p in scenes_dir.glob(pattern):
            p.unlink()
            removed.append(p)
    return removed


def verify_scene_inputs() -> List[Path]:
    """Verify all 13 scene MP4s match 1920x1080, 30fps, yuv420p, and exact frame counts."""
    paths: List[Path] = []
    for scene_id, exp_frames, exp_dur in SCENE_ORDER:
        mp4 = SCENES_DIR / f"{scene_id}.mp4"
        if not mp4.is_file():
            raise FileNotFoundError(f"Missing scene MP4: {mp4}")
        info = _ffprobe_json(mp4)
        v_streams = [s for s in info.get("streams", []) if s.get("codec_type") == "video"]
        if not v_streams:
            raise RuntimeError(f"No video stream in {mp4}")
        vs = v_streams[0]
        w, h = int(vs["width"]), int(vs["height"])
        pix = vs.get("pix_fmt")
        fps_str = vs.get("r_frame_rate")
        nb_frames = int(vs.get("nb_frames", 0))
        dur = float(info["format"]["duration"])
        if (w, h) != (1920, 1080) or pix != "yuv420p" or fps_str != "30/1":
            raise RuntimeError(f"Stream mismatch in {mp4}: {w}x{h} {pix} {fps_str}")
        if nb_frames != exp_frames or abs(dur - exp_dur) > 0.05:
            raise RuntimeError(f"Duration/frame mismatch in {mp4}: {nb_frames}f ({dur:.3f}s) != {exp_frames}f ({exp_dur:.3f}s)")
        paths.append(mp4)
    return paths


def assemble_final_film(output_mp4: Path = FINAL_MP4, master_wav: Path = AUDIO_MASTER) -> dict:
    """Concatenate all 13 scene video streams and mux seamless master_mix.wav."""
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)

    removed = clean_temp_scene_files(SCENES_DIR)
    scene_paths = verify_scene_inputs()
    if not master_wav.is_file():
        raise FileNotFoundError(f"Missing master audio WAV: {master_wav}")

    with tempfile.TemporaryDirectory(prefix="gpl2d_final_") as tmp:
        concat_txt = Path(tmp) / "scenes_concat.txt"
        concat_txt.write_text(
            "\n".join(f"file '{p.as_posix()}'" for p in scene_paths),
            encoding="utf-8",
        )

        # Concatenate scene video streams (copy) and mux seamless 48kHz stereo master_mix.wav -> AAC 192kbps
        cmd = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_txt),
            "-i",
            str(master_wav),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-movflags",
            "+faststart",
            str(output_mp4),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"Final assembly FFmpeg failed: {res.stderr}")

    info = _ffprobe_json(output_mp4)
    loudness = measure_loudness(output_mp4)
    spot_pngs = extract_spot_check_frames(output_mp4)
    srt_status = verify_srt(FINAL_SRT)

    return {
        "output_mp4": str(output_mp4),
        "removed_temp_files": [str(p) for p in removed],
        "ffprobe": info,
        "loudness": loudness,
        "spot_check_pngs": [str(p) for p in spot_pngs],
        "srt": srt_status,
    }


def measure_loudness(media_path: Path) -> dict:
    """Measure integrated LUFS, true peak, and max volume via FFmpeg ebur128 + volumedetect."""
    cmd_e = ["ffmpeg", "-hide_banner", "-nostats", "-i", str(media_path), "-filter_complex", "ebur128=peak=true", "-f", "null", "-"]
    res_e = subprocess.run(cmd_e, capture_output=True, text=True)
    cmd_v = ["ffmpeg", "-hide_banner", "-nostats", "-i", str(media_path), "-af", "volumedetect", "-f", "null", "-"]
    res_v = subprocess.run(cmd_v, capture_output=True, text=True)

    integrated_lufs = None
    lra = None
    true_peak_dbfs = None
    mean_vol = None
    max_vol = None

    m_i = re.findall(r"I:\s*([-\d.]+)\s*LUFS", res_e.stderr)
    if m_i:
        integrated_lufs = float(m_i[-1])
    m_lra = re.findall(r"LRA:\s*([-\d.]+)\s*LU", res_e.stderr)
    if m_lra:
        lra = float(m_lra[-1])
    m_tp = re.findall(r"Peak:\s*([-\d.]+)\s*dBFS", res_e.stderr)
    if m_tp:
        true_peak_dbfs = float(m_tp[-1])

    m_mean = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", res_v.stderr)
    if m_mean:
        mean_vol = float(m_mean.group(1))
    m_max = re.search(r"max_volume:\s*([-\d.]+)\s*dB", res_v.stderr)
    if m_max:
        max_vol = float(m_max.group(1))

    return {
        "integrated_lufs": integrated_lufs,
        "lra_lu": lra,
        "true_peak_dbfs": true_peak_dbfs,
        "mean_volume_db": mean_vol,
        "max_volume_db": max_vol,
    }


def extract_spot_check_frames(video_path: Path, out_dir: Path = PREVIEWS_DIR) -> List[Path]:
    """Extract 6 spot-check frames across act boundaries into renders/previews/final_check_*.png."""
    out_dir.mkdir(parents=True, exist_ok=True)
    out_paths: List[Path] = []
    for tag, ts in SPOT_CHECK_TIMESTAMPS:
        out_png = out_dir / f"final_check_{tag}.png"
        cmd = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-ss",
            ts,
            "-i",
            str(video_path),
            "-frames:v",
            "1",
            str(out_png),
        ]
        subprocess.run(cmd, check=True)
        out_paths.append(out_png)
    return out_paths


def verify_srt(srt_path: Path = FINAL_SRT, max_duration_s: float = 363.0) -> dict:
    """Verify SRT subtitle file exists and timestamps stay within total runtime."""
    if not srt_path.is_file():
        return {"exists": False, "blocks": 0}
    text = srt_path.read_text(encoding="utf-8")
    ts_matches = re.findall(r"(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})", text)
    max_end = 0.0
    for m in ts_matches:
        end_s = int(m[4]) * 3600 + int(m[5]) * 60 + int(m[6]) + int(m[7]) / 1000.0
        max_end = max(max_end, end_s)
    return {
        "exists": True,
        "blocks": len(ts_matches),
        "max_end_s": max_end,
        "within_runtime": max_end <= max_duration_s + 0.05,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Assemble final 1080p30 film with master audio.")
    parser.add_argument("--output", type=Path, default=FINAL_MP4, help="Output MP4 path")
    parser.add_argument("--audio", type=Path, default=AUDIO_MASTER, help="Master mix WAV path")
    args = parser.parse_args()

    result = assemble_final_film(output_mp4=args.output, master_wav=args.audio)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
