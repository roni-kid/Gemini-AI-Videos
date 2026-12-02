"""Scene 11: Finale (frames 0..449, 15.0s @ 30fps, 1920x1080)."""

from __future__ import annotations

import gc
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
    LipSyncEngine,
    VFXManager,
    apply_bloom,
    draw_subtitle_bar,
    draw_title_overlay,
    get_character_spec,
    get_pose,
    render_character,
    render_scene,
    solve_skeleton,
)
from engine.skeleton import ease_in_out, ease_out_back
from engine.svg_cache import get_svg_surface

SCENE_ID = "scene_11"
TOTAL_FRAMES = 450
DURATION_S = 15.0

SHOULDER_ORDER: List[Tuple[str, float, int]] = [
    ("c", -3.5, 1),
    ("rust", -2.5, 1),
    ("cpp", -1.5, 1),
    ("python", -0.5, 1),
    ("java", 0.5, -1),
    ("csharp", 1.5, -1),
    ("javascript", 2.5, -1),
    ("go", 3.5, -1),
]


def _draw_epic_mountain_pullback(
    surface: pygame.Surface,
    pull_u: float,
    t_s: float,
) -> Tuple[float, float, float]:
    """Draw full-bleed wide Mount Algorithm pullback. Returns (peak_x, summit_y, hero_scale)."""
    # Smooth pullback: hero_scale 1.04 -> 0.30, summit_y rises from 0.80*H -> 0.45*H
    u = ease_in_out(pull_u)
    hero_scale = 1.04 - 0.74 * u
    summit_y = HEIGHT * (0.805 - 0.355 * u)
    peak_x = WIDTH * 0.5

    # Sweeping distant mountain ridges below summit
    far_base = int(summit_y + 130 * (0.2 + 0.8 * u))
    far_pts = [
        (0, HEIGHT),
        (0, int(far_base + 110)),
        (int(WIDTH * 0.18), int(far_base + 20)),
        (int(WIDTH * 0.36), int(far_base + 55)),
        (int(WIDTH * 0.50), int(summit_y + 24)),
        (int(WIDTH * 0.66), int(far_base + 48)),
        (int(WIDTH * 0.84), int(far_base + 12)),
        (WIDTH, int(far_base + 95)),
        (WIDTH, HEIGHT),
    ]
    pygame.draw.polygon(surface, (18, 22, 46), far_pts)

    # Main Mount Algorithm central massif expanding downward as camera pulls back
    plateau_half_w = 520.0 * hero_scale + 90.0
    slope_half_w = plateau_half_w + 580.0 * (0.35 + 0.85 * u)
    mtn_pts = [
        (int(peak_x - slope_half_w), HEIGHT),
        (int(peak_x - plateau_half_w * 1.15), int(summit_y + 16)),
        (int(peak_x - plateau_half_w), int(summit_y)),
        (int(peak_x + plateau_half_w), int(summit_y)),
        (int(peak_x + plateau_half_w * 1.15), int(summit_y + 16)),
        (int(peak_x + slope_half_w), HEIGHT),
    ]
    pygame.draw.polygon(surface, (24, 28, 56), mtn_pts)
    pygame.draw.lines(surface, (255, 212, 85), False, mtn_pts[1:-1], 3)

    # Illuminated circuit veins flowing down Mount Algorithm
    vein_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    for k in range(-4, 5):
        vx_top = peak_x + k * plateau_half_w * 0.21
        vx_bot = peak_x + k * slope_half_w * 0.22
        vy_mid = (summit_y + HEIGHT) * 0.52
        vx_mid = (vx_top + vx_bot) * 0.5 + (18 if k % 2 == 0 else -18)
        pulse = int(95 + 75 * math.sin(t_s * 2.5 - abs(k) * 0.6))
        col = (255, 215, 95, pulse) if abs(k) <= 1 else (70, 195, 255, pulse)
        pygame.draw.lines(
            vein_surf,
            col,
            False,
            [(int(vx_top), int(summit_y + 4)), (int(vx_mid), int(vy_mid)), (int(vx_bot), HEIGHT)],
            2,
        )
        pygame.draw.circle(vein_surf, col, (int(vx_mid), int(vy_mid)), 4)
    surface.blit(vein_surf, (0, 0))

    # Overlay subtle mountain_silhouette.svg watermark in far background at wide pullback
    if u > 0.25:
        mtn_svg = get_svg_surface("mountain_silhouette", 1100, 550, alpha=int(75 * min(1.0, (u - 0.25) / 0.5)))
        surface.blit(mtn_svg, mtn_svg.get_rect(midbottom=(WIDTH // 2, HEIGHT)))

    return (peak_x, summit_y, hero_scale)


def _draw_emblem_ring_reveal(surface: pygame.Surface, prog: float, t_s: float) -> None:
    """Draw the 8-emblem interlocking ring logo reveal beneath the final subtitle."""
    if prog <= 0.02:
        return
    pop = ease_out_back(min(1.0, prog * 1.4))
    alpha = min(1.0, prog * 2.2)
    cx, cy = WIDTH // 2, int(HEIGHT * 0.72)
    ring_r = 128.0 * (0.75 + 0.25 * pop)

    ring_surf = pygame.Surface((460, 460), pygame.SRCALPHA)
    rc = 230
    pygame.draw.circle(ring_surf, (255, 215, 90, int(130 * alpha)), (rc, rc), int(ring_r), 3)
    pygame.draw.circle(ring_surf, (80, 200, 255, int(90 * alpha)), (rc, rc), int(ring_r * 0.74), 2)

    # Interlocking colored arcs
    for idx, cid in enumerate(MAIN_CAST_IDS):
        spec = get_character_spec(cid)
        ang = idx * (math.tau / 8.0) - math.pi * 0.5 + t_s * 0.28
        ex = int(rc + math.cos(ang) * ring_r)
        ey = int(rc + math.sin(ang) * ring_r)
        pygame.draw.line(ring_surf, (*spec.glow_color, int(120 * alpha)), (rc, rc), (ex, ey), 2)
        pygame.draw.circle(ring_surf, (*spec.glow_color, int(220 * alpha)), (ex, ey), 26, 2)
        emb = get_svg_surface(spec.emblem_name, 38, 38, alpha=int(255 * alpha))
        ring_surf.blit(emb, emb.get_rect(center=(ex, ey)))

    collab = get_svg_surface("crown_collab", 84, 84, alpha=int(255 * alpha))
    ring_surf.blit(collab, collab.get_rect(center=(rc, rc)))
    surface.blit(ring_surf, ring_surf.get_rect(center=(cx, cy)))


def build_renderer():
    bg = BackgroundRenderer(seed=1111)
    vfx = VFXManager(seed=1122)
    lipsync = LipSyncEngine()
    rng = random.Random(1133)
    stars = [
        (rng.randint(0, WIDTH - 1), rng.randint(0, int(HEIGHT * 0.85)), rng.choice((1, 1, 2, 2, 3)), rng.uniform(0, math.tau))
        for _ in range(170)
    ]
    prev_t = -1.0

    def render_frame(frame_idx: int, t_s: float, surface: pygame.Surface) -> None:
        nonlocal prev_t
        if frame_idx > 0 and frame_idx % 45 == 0:
            gc.collect()
        raw_dt = (1.0 / FPS) if prev_t < 0 else max(1e-4, t_s - prev_t)
        prev_t = t_s
        vfx.update(raw_dt)

        if frame_idx < 340:
            # S11.1: Wide Mountain Pullback (0..330) + crossfade to obsidian card (315..340)
            pull_u = min(1.0, frame_idx / 330.0)
            bg.render(surface, theme="credits", time_s=t_s, camera_x=0.0)
            # Clean golden twilight horizon glow without duplicate background crown
            sky_glow = pygame.Surface((WIDTH, 380), pygame.SRCALPHA)
            pygame.draw.ellipse(sky_glow, (255, 195, 75, 58), (WIDTH // 2 - 820, 30, 1640, 310))
            surface.blit(sky_glow, (0, HEIGHT - 450))
            peak_x, summit_y, hero_scale = _draw_epic_mountain_pullback(surface, pull_u, t_s)

            # Collab crown glowing peacefully above the 8 heroes
            cw = max(36, int(136 * hero_scale))
            collab = get_svg_surface("crown_collab", cw, cw)
            surface.blit(collab, collab.get_rect(center=(int(peak_x), int(summit_y - 250 * hero_scale + math.sin(t_s * 2.0) * 6 * hero_scale))))

            # All 8 shoulder-to-shoulder
            spacing = 108.0 * hero_scale
            for cid, slot, facing in SHOULDER_ORDER:
                wx = peak_x + slot * spacing
                pose = get_pose("idle", (t_s * 0.75 + abs(slot) * 0.1) % 1.0, char_id=cid, intensity=0.55)
                pose.head_angle = -6.0
                pose.eye_expr = "elder" if cid == "c" else "happy"
                pose.mouth_shape = "smile"
                skel = solve_skeleton(cid, pose, wx, summit_y, facing=facing, scale=hero_scale, time_s=t_s)
                render_character(surface, skel, time_s=t_s)

            if frame_idx % 5 == 0 and frame_idx < 310:
                vfx.emit_sparks(
                    x=peak_x + ((frame_idx * 47) % 500) - 250,
                    y=summit_y - 40,
                    count=1,
                    color=(255, 220, 110),
                    speed=30.0,
                    spread_deg=50.0,
                    angle_deg=-90.0,
                    life=2.0,
                    gravity=-18.0,
                    size=2.2,
                )
            vfx.render(surface)
            apply_bloom(surface, threshold=168, intensity=0.55, blur_sigma=7.5)

            if frame_idx >= 312:
                fade_a = min(1.0, (frame_idx - 312) / 28.0)
                ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                ov.fill((6, 9, 19, int(255 * fade_a)))
                surface.blit(ov, (0, 0))

            # Narrator subtitle bar
            nar_ls = lipsync.sample("narrator", t_s, scene_id=SCENE_ID)
            if nar_ls.is_speaking and frame_idx < 336:
                draw_subtitle_bar(
                    surface,
                    nar_ls.callout_text,
                    speaker_label="NARRATOR",
                    accent_color=(226, 232, 240),
                    alpha=1.0,
                )
        else:
            # S11.2: Obsidian Title Card & 8-emblem ring logo reveal (frames 340..449)
            u_card = (frame_idx - 340) / 110.0
            surface.fill((6, 9, 19))
            for sx, sy, rad, ph in stars:
                tw = 0.5 + 0.5 * math.sin(t_s * 2.2 + ph)
                c = int(185 * tw)
                pygame.draw.circle(surface, (c + 30, c + 38, min(255, c + 60)), (sx, sy), rad)

            title_a = min(1.0, (frame_idx - 340) / 22.0)
            sub_a = min(1.0, max(0.0, (frame_idx - 358) / 24.0))
            draw_title_overlay(
                surface,
                "THE GREATEST PROGRAMMING LANGUAGE OF ALL TIME?",
                subtitle="THE ONE THAT GETS THE JOB DONE." if sub_a > 0.05 else "",
                alpha=title_a,
                accent=(255, 214, 72),
                y_center=int(HEIGHT * 0.34),
            )
            ring_prog = max(0.0, (frame_idx - 365) / 55.0)
            _draw_emblem_ring_reveal(surface, ring_prog, t_s)
            apply_bloom(surface, threshold=172, intensity=0.52, blur_sigma=7.0)

            # Gentle fade out on final 10 frames into Credits
            if frame_idx >= 440:
                fa = (frame_idx - 440) / 10.0
                ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                ov.fill((0, 0, 0, int(255 * fa)))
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

    # Keyframes: S11.1 group summit, wide pullback, S11.2 title card + 8-emblem ring
    keyframes = [75, 240, 395, 425]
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
