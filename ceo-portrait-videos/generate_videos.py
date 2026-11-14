"""
Programmatic Talking-Head Video Generator for CEO Portraits
===========================================================
Creates 5 synchronized 30fps MP4 talking-head videos (SpaceX, Meta, Google,
Anthropic, OpenAI — excluding NVIDIA/Jensen Huang) using the existing procedural
SVG portrait generators, Windows WinRT speech synthesis + Rubberband audio
shaping, spectral lip-sync extraction, blinking eyelids, subtle head/glow motion,
and FFmpeg H.264/AAC encoding.
"""

from __future__ import annotations

import importlib.util
import io
import math
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

import cairosvg
import cv2
import numpy as np
from PIL import Image, ImageFilter

from tts_audio import VoiceConfig, extract_viseme_track, generate_ceo_speech_wav, prepare_custom_audio_wav


SCRATCH_ROOT = Path(__file__).resolve().parent.parent
VIDEO_OUT_DIR = Path(__file__).resolve().parent
AUDIO_DIR = VIDEO_OUT_DIR / "audio"
CUSTOM_AUDIO_DIR = VIDEO_OUT_DIR / "custom_audio"

FRAME_W = 1000
FRAME_H = 1250
FPS = 30


@dataclass(frozen=True)
class CeoVideoSpec:
    name: str
    company: str
    folder: str
    slug: str
    body_fn: str
    voice: VoiceConfig
    grain_seed: int


CEO_SPECS: list[CeoVideoSpec] = [
    CeoVideoSpec(
        name="Elon Musk",
        company="SpaceX",
        folder="spacex-ceo-portrait",
        slug="elon_musk_spacex",
        body_fn="build_jacket_and_body_svg",
        voice=VoiceConfig(winrt_voice="Microsoft Mark", rate=0.94, pitch=0.92, preserve_formant=False),
        grain_seed=2026,
    ),
    CeoVideoSpec(
        name="Mark Zuckerberg",
        company="Meta",
        folder="meta-ceo-portrait",
        slug="mark_zuckerberg_meta",
        body_fn="build_outfit_and_body_svg",
        voice=VoiceConfig(winrt_voice="Microsoft Mark", rate=0.99, pitch=1.05, preserve_formant=True),
        grain_seed=2027,
    ),
    CeoVideoSpec(
        name="Sundar Pichai",
        company="Google",
        folder="google-ceo-portrait",
        slug="sundar_pichai_google",
        body_fn="build_suit_and_body_svg",
        voice=VoiceConfig(winrt_voice="Microsoft David", rate=0.93, pitch=0.97, preserve_formant=True),
        grain_seed=2028,
    ),
    CeoVideoSpec(
        name="Dario Amodei",
        company="Anthropic",
        folder="anthropic-ceo-portrait",
        slug="dario_amodei_anthropic",
        body_fn="build_outfit_and_body_svg",
        voice=VoiceConfig(winrt_voice="Microsoft David", rate=0.96, pitch=0.93, preserve_formant=False),
        grain_seed=2030,
    ),
    CeoVideoSpec(
        name="Sam Altman",
        company="OpenAI",
        folder="openai-ceo-portrait",
        slug="sam_altman_openai",
        body_fn="build_outfit_and_body_svg",
        voice=VoiceConfig(winrt_voice="Microsoft Mark", rate=0.98, pitch=1.00, preserve_formant=True),
        grain_seed=2031,
    ),
]


def load_portrait_module(script_path: Path, mod_name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(mod_name, script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load {script_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rasterize_svg_rgba(svg_text: str, w: int = FRAME_W, h: int = FRAME_H) -> Image.Image:
    png_bytes = cairosvg.svg2png(
        bytestring=svg_text.encode("utf-8"),
        output_width=w,
        output_height=h,
    )
    return Image.open(io.BytesIO(png_bytes)).convert("RGBA")


def to_premul_rgb_f32(img: Image.Image) -> np.ndarray:
    arr = np.asarray(img, dtype=np.float32) / 255.0
    return arr[..., :3] * arr[..., 3:4]


def to_rgba_f32(img: Image.Image) -> np.ndarray:
    return np.asarray(img, dtype=np.float32) / 255.0


def screen_f32(base_rgb: np.ndarray, glow_premul_rgb: np.ndarray, strength: float = 1.0) -> np.ndarray:
    g = np.clip(glow_premul_rgb * strength, 0.0, 1.0)
    return 1.0 - (1.0 - base_rgb) * (1.0 - g)


def alpha_over_f32(base_rgb: np.ndarray, fg_rgba: np.ndarray) -> np.ndarray:
    alpha = fg_rgba[..., 3:4]
    return base_rgb * (1.0 - alpha) + fg_rgba[..., :3] * alpha


def build_vignette_mask(w: int = FRAME_W, h: int = FRAME_H) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w]
    nx = (xx - w * 0.5) / (w * 0.5)
    ny = (yy - h * 0.45) / (h * 0.55)
    dist = np.sqrt(nx * nx + ny * ny)
    vignette = 1.0 - 0.30 * np.clip((dist - 0.58) / 0.85, 0.0, 1.0) ** 1.6
    return vignette[..., None].astype(np.float32)


def compute_blink_curve(n_frames: int, fps: int, duration: float) -> np.ndarray:
    """Place two natural asymmetric blinks along the clip duration."""
    curve = np.zeros(n_frames, dtype=np.float32)
    blink_times = [min(duration * 0.34, 1.55), duration * 0.78]
    close_d = 0.085
    hold_d = 0.028
    open_d = 0.135

    for i in range(n_frames):
        t = i / float(fps)
        val = 0.0
        for bt in blink_times:
            dt = t - bt
            if 0.0 <= dt < close_d:
                p = dt / close_d
                val = max(val, 0.5 * (1.0 - math.cos(math.pi * p)))
            elif close_d <= dt < close_d + hold_d:
                val = max(val, 1.0)
            elif close_d + hold_d <= dt < close_d + hold_d + open_d:
                p = (dt - close_d - hold_d) / open_d
                val = max(val, 0.5 * (1.0 + math.cos(math.pi * p)))
        curve[i] = val
    return curve


def warp_layer(rgba: np.ndarray, dx: float, dy: float, angle_deg: float, pivot: tuple[float, float]) -> np.ndarray:
    mat = cv2.getRotationMatrix2D(pivot, angle_deg, 1.0)
    mat[0, 2] += dx
    mat[1, 2] += dy
    return cv2.warpAffine(
        rgba,
        mat,
        (FRAME_W, FRAME_H),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(0.0, 0.0, 0.0, 0.0),
    )


def find_custom_audio(spec: CeoVideoSpec) -> Path | None:
    """Locate a custom audio clip matching slug regardless of hyphens, underscores, or casing."""
    if not CUSTOM_AUDIO_DIR.exists():
        return None
    target_norm = spec.slug.lower().replace("-", "_").replace(" ", "_")
    for p in sorted(CUSTOM_AUDIO_DIR.iterdir()):
        if not p.is_file():
            continue
        stem_norm = p.stem.lower().replace("-", "_").replace(" ", "_")
        if stem_norm == target_norm:
            return p
    return None


def render_ceo_video(spec: CeoVideoSpec, vignette_mask: np.ndarray, use_custom_audio: bool = False) -> Path:
    local_portrait_dir = VIDEO_OUT_DIR / "portraits" / spec.folder
    portrait_dir = local_portrait_dir if local_portrait_dir.exists() else (SCRATCH_ROOT / spec.folder)
    script_path = portrait_dir / "generate_portrait.py"
    out_mp4 = VIDEO_OUT_DIR / f"{spec.slug}.mp4"
    wav_path = AUDIO_DIR / f"{spec.slug}.wav"

    custom_file = find_custom_audio(spec) if use_custom_audio else None
    if custom_file is not None:
        print(f"[{spec.name} | {spec.company}] Using custom audio: {custom_file.name}...", flush=True)
        duration = prepare_custom_audio_wav(custom_file, wav_path)
    else:
        print(f"[{spec.name} | {spec.company}] Synthesizing audio...", flush=True)
        duration = generate_ceo_speech_wav(spec.name, spec.company, spec.voice, wav_path)
    mouth_open, mouth_wide, _ = extract_viseme_track(wav_path, fps=FPS)
    n_frames = len(mouth_open)
    blinks = compute_blink_curve(n_frames, FPS, duration)

    # Low-pass smoothed speech activity drives subtle natural head nod motion
    speech_slow = np.zeros_like(mouth_open)
    s_prev = 0.0
    for i in range(n_frames):
        s_prev = s_prev + 0.14 * (float(mouth_open[i]) - s_prev)
        speech_slow[i] = s_prev

    print(f"[{spec.name} | {spec.company}] Loading SVG layers ({n_frames} frames, {duration:.2f}s)...", flush=True)
    mod = load_portrait_module(script_path, f"portrait_{spec.slug}")
    body_builder = getattr(mod, spec.body_fn)

    scale = FRAME_W / float(mod.SVG_W)  # 1.0 at 1000x1250
    blur_bg = max(1.0, 18.0 * scale * (FRAME_W / float(mod.OUT_W)))
    blur_glow = max(1.0, 68.0 * (FRAME_W / float(mod.OUT_W)))
    blur_rim = max(1.0, 14.0 * (FRAME_W / float(mod.OUT_W)))

    bg_img = rasterize_svg_rgba(mod.build_background_svg())
    bg_bloom = bg_img.filter(ImageFilter.GaussianBlur(radius=blur_bg))
    glow_soft = rasterize_svg_rgba(mod.build_glow_svg()).filter(ImageFilter.GaussianBlur(radius=blur_glow))
    body_rgba = to_rgba_f32(rasterize_svg_rgba(body_builder()))
    rim_img = rasterize_svg_rgba(mod.build_rim_and_overlay_svg())
    rim_bloom_premul = to_premul_rgb_f32(rim_img.filter(ImageFilter.GaussianBlur(radius=blur_rim)))
    rim_rgba = to_rgba_f32(rim_img)
    edge_rgba = to_rgba_f32(rasterize_svg_rgba(mod.build_edge_fade_svg()))

    bg_base_rgb = screen_f32(to_premul_rgb_f32(bg_img), to_premul_rgb_f32(bg_bloom), strength=0.22)
    glow_premul = to_premul_rgb_f32(glow_soft)

    rng = np.random.default_rng(spec.grain_seed)
    static_grain = rng.normal(0.0, 0.0045, size=(FRAME_H, FRAME_W, 1)).astype(np.float32)

    head_cache: dict[tuple[int, int, int], np.ndarray] = {}

    import tempfile

    with tempfile.NamedTemporaryFile(mode="w+", suffix=".log", delete=False, encoding="utf-8") as log_f:
        ffmpeg_log_path = Path(log_f.name)

    ffmpeg_cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "warning",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{FRAME_W}x{FRAME_H}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-i",
        str(wav_path),
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-shortest",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]

    log_handle = open(ffmpeg_log_path, "wb")
    proc = subprocess.Popen(
        ffmpeg_cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=log_handle,
    )
    assert proc.stdin is not None

    try:
        for i in range(n_frames):
            t = i / float(FPS)
            b_val = float(blinks[i])
            o_val = float(mouth_open[i])
            w_val = float(mouth_wide[i])

            # Quantize facial pose parameters cleanly to reuse identical rest/neutral SVG frames
            key = (round(b_val * 40), round(o_val * 45), round(w_val * 24))
            head_rgba = head_cache.get(key)
            if head_rgba is None:
                head_svg = mod.build_head_and_face_svg(
                    blink=key[0] / 40.0,
                    mouth_open=key[1] / 45.0,
                    mouth_wide=key[2] / 24.0,
                )
                head_rgba = to_rgba_f32(rasterize_svg_rgba(head_svg))
                head_cache[key] = head_rgba

            # Ambient backdrop glow pulse + subtle natural breathing & speech nod
            glow_strength = 0.88 + 0.14 * math.sin(2.0 * math.pi * t / 2.2)
            body_dy = 1.4 * math.sin(2.0 * math.pi * t / 2.8)
            nod = float(speech_slow[i])
            head_dx = 0.9 * math.sin(2.0 * math.pi * t / 3.8)
            head_dy = body_dy + 1.4 * nod
            head_rot = 0.30 * math.sin(2.0 * math.pi * t / 3.4) + 0.35 * nod

            frame = screen_f32(bg_base_rgb, glow_premul, strength=glow_strength)
            body_warped = warp_layer(body_rgba, dx=0.0, dy=body_dy, angle_deg=0.0, pivot=(500.0, 900.0))
            head_warped = warp_layer(head_rgba, dx=head_dx, dy=head_dy, angle_deg=head_rot, pivot=(500.0, 545.0))
            rim_warped = warp_layer(rim_rgba, dx=0.0, dy=body_dy, angle_deg=0.0, pivot=(500.0, 900.0))

            frame = alpha_over_f32(frame, body_warped)
            frame = alpha_over_f32(frame, head_warped)
            frame = screen_f32(frame, rim_bloom_premul, strength=0.56)
            frame = alpha_over_f32(frame, rim_warped)
            frame = alpha_over_f32(frame, edge_rgba)

            frame *= vignette_mask
            frame = np.clip(frame + static_grain, 0.0, 1.0)
            proc.stdin.write((frame * 255.0).astype(np.uint8).tobytes())
            if (i + 1) % 30 == 0 or (i + 1) == n_frames:
                print(f"[{spec.name}] frame {i + 1}/{n_frames}", flush=True)

        proc.stdin.close()
        ret = proc.wait()
        log_handle.close()
        stderr_out = ffmpeg_log_path.read_text(encoding="utf-8", errors="replace")
        ffmpeg_log_path.unlink(missing_ok=True)
        if ret != 0:
            raise RuntimeError(f"FFmpeg failed for {spec.slug} (exit {ret}):\n{stderr_out}")
    except Exception:
        proc.kill()
        log_handle.close()
        ffmpeg_log_path.unlink(missing_ok=True)
        raise

    print(f"[{spec.name} | {spec.company}] Saved -> {out_mp4} (unique SVG head poses: {len(head_cache)})", flush=True)
    return out_mp4


def main(selected: set[str] | None = None, use_custom_audio: bool = False) -> None:
    vignette_mask = build_vignette_mask()
    specs = [s for s in CEO_SPECS if selected is None or s.slug in selected]
    for spec in specs:
        render_ceo_video(spec, vignette_mask, use_custom_audio=use_custom_audio)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Render talking-head CEO portrait videos.")
    parser.add_argument("slugs", nargs="*", help="Optional CEO slugs to render.")
    parser.add_argument(
        "--custom-audio",
        action="store_true",
        help="Use audio clips placed in custom_audio/<slug>.<ext> instead of TTS.",
    )
    args = parser.parse_args()
    chosen = set(args.slugs) if args.slugs else None
    main(chosen, use_custom_audio=args.custom_audio)
