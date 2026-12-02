"""End Credits (frames 0..299, 10.0s @ 30fps, 1920x1080)."""

from __future__ import annotations

import math
import random
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pygame

from engine import (
    AUDIO_DIR,
    FPS,
    HEIGHT,
    MAIN_CAST_IDS,
    PREVIEWS_DIR,
    SCENES_RENDER_DIR,
    WIDTH,
    BackgroundRenderer,
    VFXManager,
    apply_bloom,
    ensure_pygame_initialized,
    get_character_spec,
    render_scene,
)
from engine.svg_cache import get_svg_surface

SCENE_ID = "credits"
TOTAL_FRAMES = 300
DURATION_S = 10.0

# Credit lines: (style, text) where style is 'title', 'section', 'row', 'small', 'spacer'
CREDIT_ROWS: List[Tuple[str, str]] = [
    ("title", "THE GREATEST PROGRAMMING LANGUAGE OF ALL TIME"),
    ("small", "2D Stickman Action-Comedy Edition"),
    ("spacer", ""),
    ("section", "CAST & COMPETITORS"),
    ("row", "PYTHON  —  The Versatile Architect"),
    ("row", "C++  —  The Performance Titan"),
    ("row", "JAVASCRIPT  —  The Web Trickster"),
    ("row", "JAVA  —  The Enterprise Knight"),
    ("row", "C#  —  The Tactical Duelist"),
    ("row", "RUST  —  The Memory Guardian"),
    ("row", "C  —  The Ancient Origin"),
    ("row", "GO  —  The Goroutine Sprinter"),
    ("row", "NARRATOR & ANNOUNCER  —  Arena Broadcast AI"),
    ("spacer", ""),
    ("section", "PRODUCTION & ANIMATION"),
    ("row", "2D Vector Engine  —  Pygame-CE + Cairo + OpenCV + FFmpeg"),
    ("row", "Voice Synthesis  —  Fish Audio API + Per-Role DSP"),
    ("row", "Supplemental SFX  —  Procedural Python Synthesis (Original)"),
    ("spacer", ""),
    ("section", "MUSIC ATTRIBUTIONS (CC BY 4.0)"),
    ("small", "Kevin MacLeod (incompetech.com) — Licensed under Creative Commons: By Attribution 4.0"),
    ("small", '"Epic Unease"  |  "The Complex"  |  "Exciting Trailer"  |  "Undaunted"'),
    ("small", '"Crossing the Chasm"  |  "Volatile Reaction"  |  "All This"  |  "Heroic Age"'),
    ("small", '"Touching Moments Two - Higher"  |  "Impact Moderato"'),
    ("small", "http://creativecommons.org/licenses/by/4.0/"),
    ("spacer", ""),
    ("section", "SOUND EFFECTS (CC0 1.0 PUBLIC DOMAIN)"),
    ("small", "100 CC0 SFX, 100 CC0 SFX #2, 100 CC0 Metal & Wood SFX — rubberduck (opengameart.org)"),
    ("small", "63 Digital Sound Effects (Lasers, Portals, Shields) — Kenney / OGA CC0"),
    ("spacer", ""),
    ("title", "THANK YOU FOR WATCHING"),
]


def _render_credits_sheet() -> pygame.Surface:
    """Pre-render the entire scrolling credits column onto one crisp transparent surface."""
    f_title = pygame.font.SysFont("Segoe UI", 44, bold=True)
    f_sec = pygame.font.SysFont("Consolas", 26, bold=True)
    f_row = pygame.font.SysFont("Segoe UI", 28, bold=False)
    f_small = pygame.font.SysFont("Consolas", 20, bold=False)

    line_heights = {
        "title": 64,
        "section": 46,
        "row": 40,
        "small": 32,
        "spacer": 28,
    }
    total_h = sum(line_heights[s] for s, _ in CREDIT_ROWS) + 80
    sheet = pygame.Surface((WIDTH, total_h), pygame.SRCALPHA)

    y = 40
    for style, text in CREDIT_ROWS:
        if style == "spacer":
            y += line_heights[style]
            continue
        if style == "title":
            s = f_title.render(text, True, (255, 218, 90))
        elif style == "section":
            s = f_sec.render(text, True, (90, 210, 255))
            pygame.draw.line(sheet, (90, 210, 255, 130), (WIDTH // 2 - 220, y + 34), (WIDTH // 2 + 220, y + 34), 2)
        elif style == "row":
            s = f_row.render(text, True, (240, 246, 255))
        else:
            s = f_small.render(text, True, (186, 204, 228))
        sheet.blit(s, s.get_rect(center=(WIDTH // 2, y + line_heights[style] // 2)))
        y += line_heights[style]

    return sheet


def build_renderer():
    ensure_pygame_initialized()
    bg = BackgroundRenderer(seed=1201)
    vfx = VFXManager(seed=1202)
    vfx.enable_binary_rain(count=36, color=(70, 175, 255))
    rng = random.Random(1203)
    stars = [
        (rng.randint(0, WIDTH - 1), rng.randint(0, HEIGHT - 1), rng.choice((1, 1, 2, 2)), rng.uniform(0, math.tau))
        for _ in range(140)
    ]
    sheet = _render_credits_sheet()
    sheet_h = sheet.get_height()
    prev_t = -1.0

    def render_frame(frame_idx: int, t_s: float, surface: pygame.Surface) -> None:
        nonlocal prev_t
        raw_dt = (1.0 / FPS) if prev_t < 0 else max(1e-4, t_s - prev_t)
        prev_t = t_s
        vfx.update(raw_dt)

        bg.render(surface, theme="credits", time_s=t_s, camera_x=t_s * 10.0)
        for sx, sy, rad, ph in stars:
            tw = 0.45 + 0.55 * math.sin(t_s * 2.1 + ph)
            c = int(175 * tw)
            pygame.draw.circle(surface, (c + 25, c + 35, min(255, c + 60)), (sx, sy), rad)
        vfx.render_background_fx(surface)

        # Subtle floating emblem silhouettes along left/right margins
        for idx, cid in enumerate(MAIN_CAST_IDS):
            spec = get_character_spec(cid)
            side_x = 150 if idx % 2 == 0 else WIDTH - 150
            lane_y = ((idx * 210 - t_s * 55.0) % (HEIGHT + 160)) - 80
            emb = get_svg_surface(spec.emblem_name, 56, 56, alpha=70)
            surface.blit(emb, emb.get_rect(center=(side_x, int(lane_y))))

        # Smooth upward scroll from bottom into view and cleanly through
        u = frame_idx / max(1, TOTAL_FRAMES - 1)
        start_y = HEIGHT - 120
        end_y = -sheet_h + HEIGHT * 0.48
        scroll_y = int(start_y + (end_y - start_y) * u)
        surface.blit(sheet, (0, scroll_y))

        # Top/bottom soft vignette masks
        top_mask = pygame.Surface((WIDTH, 110), pygame.SRCALPHA)
        for row in range(110):
            a = int(230 * (1.0 - row / 110.0))
            pygame.draw.line(top_mask, (4, 6, 16, a), (0, row), (WIDTH, row))
        surface.blit(top_mask, (0, 0))

        bot_mask = pygame.Surface((WIDTH, 110), pygame.SRCALPHA)
        for row in range(110):
            a = int(230 * (row / 110.0))
            pygame.draw.line(bot_mask, (4, 6, 16, a), (0, row), (WIDTH, row))
        surface.blit(bot_mask, (0, HEIGHT - 110))

        apply_bloom(surface, threshold=176, intensity=0.45, blur_sigma=6.5)

        # Fade in at start (0..15) and fade to black at end (275..300)
        fade_a = 0.0
        if frame_idx < 15:
            fade_a = 1.0 - frame_idx / 15.0
        elif frame_idx >= 275:
            fade_a = (frame_idx - 275) / 25.0
        if fade_a > 0.01:
            ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            ov.fill((0, 0, 0, int(255 * min(1.0, fade_a))))
            surface.blit(ov, (0, 0))

    return render_frame


def mux_audio(video_mp4: Path, audio_wav: Path, output_mp4: Path, duration_s: float) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-i",
        str(video_mp4),
        "-i",
        str(audio_wav),
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-t",
        f"{duration_s:.3f}",
        "-movflags",
        "+faststart",
        str(output_mp4),
    ]
    res = subprocess.run(cmd, capture_output=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg mux failed: {res.stderr.decode('utf-8', errors='replace')}")


def main() -> None:
    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    SCENES_RENDER_DIR.mkdir(parents=True, exist_ok=True)

    raw_mp4 = SCENES_RENDER_DIR / f"{SCENE_ID}_video.mp4"
    final_mp4 = SCENES_RENDER_DIR / f"{SCENE_ID}.mp4"
    audio_wav = AUDIO_DIR / "scenes" / f"{SCENE_ID}.wav"

    keyframes = [55, 145, 225]
    stats = render_scene(
        render_frame_fn=build_renderer(),
        total_frames=TOTAL_FRAMES,
        output_mp4=raw_mp4,
        fps=FPS,
        width=WIDTH,
        height=HEIGHT,
        keyframe_indices=keyframes,
        keyframe_dir=PREVIEWS_DIR,
        keyframe_prefix=SCENE_ID,
        crf=18,
        preset="medium",
    )
    mux_audio(raw_mp4, audio_wav, final_mp4, DURATION_S)
    raw_mp4.unlink(missing_ok=True)
    print(f"{SCENE_ID} complete: {final_mp4} ({stats['frames']} frames in {stats['elapsed_s']:.1f}s)")


if __name__ == "__main__":
    main()
