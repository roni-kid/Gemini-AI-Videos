"""Scene 09: The Summit (frames 0..899, 30.0s @ 30fps, 1920x1080)."""

from __future__ import annotations

import gc
import math
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pygame

from engine import (
    AUDIO_DIR,
    FPS,
    HEIGHT,
    PREVIEWS_DIR,
    SCENES_RENDER_DIR,
    WIDTH,
    BackgroundRenderer,
    Camera2D,
    LipSyncEngine,
    VFXManager,
    apply_bloom,
    draw_speech_callout,
    draw_subtitle_bar,
    get_character_spec,
    get_pose,
    render_character,
    render_scene,
    solve_skeleton,
)
from engine.svg_cache import get_svg_surface

SCENE_ID = "scene_09"
TOTAL_FRAMES = 900
DURATION_S = 30.0

# 8 rapid portrait cuts: (char_id, start_frame, end_frame, answer_text, facing, eye_expr, mouth_default)
CUT_SPECS: List[Tuple[str, int, int, str, int, str, str]] = [
    ("cpp", 252, 318, "Performance.", 1, "angry", "grit"),
    ("python", 318, 387, "Versatility.", -1, "smug", "smile"),
    ("rust", 387, 453, "Safety.", 1, "stoic", "neutral"),
    ("java", 453, 522, "Reliability.", -1, "determined", "neutral"),
    ("javascript", 522, 585, "Reach.", 1, "happy", "smile"),
    ("go", 585, 654, "Simplicity.", -1, "determined", "neutral"),
    ("c", 654, 720, "Control.", 1, "elder", "neutral"),
    ("csharp", 720, 785, "Power and productivity.", -1, "smug", "smirk"),
]

# Wide summit semicircle positions around center pedestal (960, ground_y)
SUMMIT_LINEUP: List[Tuple[str, float, int, float]] = [
    ("c", 235.0, 1, 0.98),
    ("rust", 405.0, 1, 1.03),
    ("cpp", 585.0, 1, 1.06),
    ("python", 755.0, 1, 1.02),
    ("java", 1165.0, -1, 1.04),
    ("csharp", 1335.0, -1, 1.02),
    ("javascript", 1515.0, -1, 1.00),
    ("go", 1685.0, -1, 1.00),
]


def _draw_pedestal_and_crown(
    surface: pygame.Surface,
    cx: float,
    ground_y: float,
    t_s: float,
    crown_lift: float = 0.0,
    crown_scale: float = 1.0,
    glow_boost: float = 0.0,
) -> Tuple[float, float]:
    """Draw the golden summit pedestal and hovering crown. Returns crown center (x, y)."""
    ped_w, ped_h = 210, 86
    px = int(cx - ped_w * 0.5)
    py = int(ground_y - ped_h)

    # Tiered ancient stone & gold circuit pedestal
    base_rect = pygame.Rect(px - 30, int(ground_y - 24), ped_w + 60, 24)
    mid_rect = pygame.Rect(px, py + 24, ped_w, ped_h - 24)
    top_rect = pygame.Rect(px - 14, py, ped_w + 28, 26)

    for rect, fill, border in (
        (base_rect, (22, 24, 44), (180, 145, 60)),
        (mid_rect, (28, 30, 54), (220, 175, 70)),
        (top_rect, (38, 36, 62), (255, 215, 90)),
    ):
        pygame.draw.rect(surface, fill, rect, border_radius=5)
        pygame.draw.rect(surface, border, rect, 2, border_radius=5)

    # Pedestal glowing circuit runes
    for k in (-1, 0, 1):
        rx = int(cx + k * 48)
        pygame.draw.line(surface, (255, 215, 85), (rx, py + 28), (rx, int(ground_y - 26)), 2)
        pygame.draw.circle(surface, (255, 235, 140), (rx, py + 48), 4)

    # Vertical golden energy shaft above pedestal
    crown_x = cx
    crown_y = py - 95.0 - crown_lift + math.sin(t_s * 2.4) * 9.0
    shaft_surf = pygame.Surface((260, 260), pygame.SRCALPHA)
    shaft_alpha = int(min(220, 55 + 140 * glow_boost))
    pygame.draw.ellipse(shaft_surf, (255, 215, 90, shaft_alpha // 2), (25, 25, 210, 210))
    pygame.draw.ellipse(shaft_surf, (255, 240, 165, shaft_alpha), (65, 65, 130, 130))
    surface.blit(shaft_surf, (int(crown_x - 130), int(crown_y - 130)))

    # Floating crown.svg
    cw = max(32, int(136 * crown_scale))
    ch = max(28, int(116 * crown_scale))
    crown_surf = get_svg_surface("crown", cw, ch)
    surface.blit(crown_surf, crown_surf.get_rect(center=(int(crown_x), int(crown_y))))
    return (crown_x, crown_y)


def _draw_portrait_hud(
    surface: pygame.Surface,
    char_id: str,
    local_prog: float,
    answer_text: str,
    emblem_pulse: float,
) -> None:
    """Draw dramatic Alan-Becker/cyber portrait frame, glowing emblem & speech callout."""
    spec = get_character_spec(char_id)
    accent = spec.glow_color

    # Angled speed-line backdrop vignette behind portrait
    bar_h = 110
    top_bar = pygame.Surface((WIDTH, bar_h), pygame.SRCALPHA)
    top_bar.fill((4, 7, 16, 215))
    pygame.draw.line(top_bar, (*accent, 220), (0, bar_h - 3), (WIDTH, bar_h - 3), 3)
    surface.blit(top_bar, (0, 0))

    bot_bar = pygame.Surface((WIDTH, bar_h), pygame.SRCALPHA)
    bot_bar.fill((4, 7, 16, 215))
    pygame.draw.line(bot_bar, (*accent, 220), (0, 2), (WIDTH, 2), 3)
    surface.blit(bot_bar, (0, HEIGHT - bar_h))

    # Crisp corner brackets + character tag on top-left
    font_big = pygame.font.SysFont("Segoe UI", 42, bold=True)
    font_tag = pygame.font.SysFont("Consolas", 20, bold=True)
    name_surf = font_big.render(spec.display_name, True, (248, 252, 255))
    tag_surf = font_tag.render(f"// {spec.badge_title}", True, accent)
    surface.blit(name_surf, (132, 22))
    surface.blit(tag_surf, (134, 68))

    # Glowing chest emblem inset on top-left
    emb_sz = int(68 * (1.0 + 0.14 * emblem_pulse))
    emb = get_svg_surface(spec.emblem_name, emb_sz, emb_sz)
    pygame.draw.circle(surface, (*accent, 140), (76, 54), 38, 2)
    surface.blit(emb, emb.get_rect(center=(76, 54)))

    # Comic/HUD speech callout anchored beside close-up face
    speaker_x = WIDTH * 0.62 if spec.id in ("cpp", "rust", "javascript", "c") else WIDTH * 0.38
    draw_speech_callout(
        surface,
        (speaker_x, HEIGHT * 0.44),
        answer_text,
        speaker=char_id,
        progress=min(0.86, max(0.08, local_u_val := local_prog * 0.92)),
        max_width=460,
        offset=(180.0 if speaker_x > WIDTH * 0.5 else -180.0, -70.0),
    )


def build_renderer():
    bg = BackgroundRenderer(seed=909)
    cam = Camera2D()
    vfx = VFXManager(seed=919)
    lipsync = LipSyncEngine()
    ground_y = int(HEIGHT * 0.805)
    prev_t = -1.0

    # Pre-seed golden summit dust motes
    for i in range(28):
        vfx.emit_sparks(
            x=(i * 71) % WIDTH,
            y=ground_y - ((i * 53) % 480),
            count=1,
            color=(255, 222, 110),
            speed=24.0,
            life=2.5,
            gravity=-18.0,
            size=2.4,
        )

    def render_frame(frame_idx: int, t_s: float, surface: pygame.Surface) -> None:
        nonlocal prev_t
        if frame_idx > 0 and frame_idx % 60 == 0:
            gc.collect()
        raw_dt = (1.0 / FPS) if prev_t < 0 else max(1e-4, t_s - prev_t)
        prev_t = t_s

        # Determine active shot:
        # S09.1: 0..252 (serene wide shot, storm clears, Announcer asks question at 4.0s)
        # S09.2: 252..785 (8 crisp rapid close-up portrait cuts)
        # S09.3: 785..900 (crane up centering crown, 8 beams converge, blinding golden pulse)
        active_cut = None
        for spec_tuple in CUT_SPECS:
            if spec_tuple[1] <= frame_idx < spec_tuple[2]:
                active_cut = spec_tuple
                break

        # Gentle golden ambient motes
        if frame_idx % 4 == 0:
            vfx.emit_sparks(
                x=(frame_idx * 137) % WIDTH,
                y=ground_y - 20,
                count=1,
                color=(255, 218, 105),
                speed=35.0,
                spread_deg=50.0,
                angle_deg=-90.0,
                life=2.2,
                gravity=-22.0,
                size=2.5,
            )

        if active_cut is not None:
            cid, f0, f1, ans_txt, facing, eye_expr, mouth_def = active_cut
            cut_len = max(1, f1 - f0)
            local_u = (frame_idx - f0) / cut_len
            if frame_idx == f0:
                spec_c = get_character_spec(cid)
                vfx.emit_shockwave(WIDTH * 0.5, HEIGHT * 0.50, color=spec_c.glow_color, max_radius=420.0, life=0.28, thickness=6.0)
                cam.add_trauma(0.28)
                cam.pan_to(WIDTH * 0.5, HEIGHT * 0.5, zoom=1.03, immediate=True)
            else:
                cam.pan_to(WIDTH * 0.5, HEIGHT * 0.5, zoom=1.08)

            scaled_dt = cam.update(raw_dt, stiffness=6.0)
            vfx.update(scaled_dt)
            cam_off = cam.get_world_offset()

            # Dark dramatic portrait background tinted by character glow (no duplicate crown)
            spec_c = get_character_spec(cid)
            bg.render(surface, theme="credits", time_s=t_s, camera_x=frame_idx * 2.0)
            tint = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            tint.fill((spec_c.core_color[0] // 2, spec_c.core_color[1] // 2, spec_c.core_color[2] // 2 + 12, 165))
            surface.blit(tint, (0, 0))

            # Radial spotlight + speed aura behind close-up hero
            emblem_pulse = 0.5 + 0.5 * math.sin(local_u * math.pi * 2.0)
            spot = pygame.Surface((920, 920), pygame.SRCALPHA)
            pygame.draw.circle(spot, (*spec_c.glow_color, int(38 + 30 * emblem_pulse)), (460, 460), 420)
            pygame.draw.circle(spot, (*spec_c.primary_color, int(45 + 35 * emblem_pulse)), (460, 460), 270)
            surface.blit(spot, spot.get_rect(center=(WIDTH // 2, int(HEIGHT * 0.52))))

            # Render giant close-up bust (scale ~2.15) showing glowing eyes + full chest emblem cleanly above lower bar
            ls = lipsync.sample(cid, t_s, scene_id=SCENE_ID)
            pose = get_pose("idle", (t_s * 1.1) % 1.0, char_id=cid, intensity=0.7)
            pose.eye_expr = eye_expr
            pose.torso_angle = 3.0
            pose.head_angle = -2.0
            if eye_expr in ("angry", "determined"):
                pose.brow_angle = -13.0 * facing
            elif eye_expr == "stoic":
                pose.brow_angle = -6.0 * facing
            if ls.is_speaking:
                pose.mouth_open = ls.mouth_open
                pose.mouth_shape = ls.mouth_shape
            else:
                pose.mouth_shape = mouth_def
                pose.mouth_open = 0.0

            portrait_x = WIDTH * 0.48 if facing > 0 else WIDTH * 0.52
            portrait_ground_y = HEIGHT * 0.99
            skel = solve_skeleton(cid, pose, portrait_x + cam_off[0], portrait_ground_y, facing=facing, scale=2.15, time_s=t_s)
            render_character(surface, skel, camera_offset=cam_off, time_s=t_s, draw_weapon=False)

            # Extra glowing chest emblem ring highlight
            ex = int(skel.emblem_anchor.x - cam_off[0])
            ey = int(skel.emblem_anchor.y - cam_off[1])
            pygame.draw.circle(surface, (*spec_c.glow_color, 180), (ex, ey), int(48 + 10 * emblem_pulse), 3)

            vfx.render(surface, camera_offset=cam_off)
            apply_bloom(surface, threshold=160, intensity=0.62, blur_sigma=8.0)
            cam.apply_to_frame(surface)

            _draw_portrait_hud(surface, cid, local_u, ans_txt, emblem_pulse)
            return

        # Wide Summit (S09.1 or S09.3)
        is_finale_beams = frame_idx >= 785
        beam_u = max(0.0, min(1.0, (frame_idx - 785) / 115.0)) if is_finale_beams else 0.0

        if not is_finale_beams:
            # S09.1: calm wide shot, storm dissipating in first 2 seconds
            cam.pan_to(WIDTH * 0.5, HEIGHT * 0.5, zoom=1.02 + 0.03 * min(1.0, frame_idx / 252.0))
        else:
            # S09.3: crane upward centering crown
            cam.pan_to(WIDTH * 0.5, HEIGHT * (0.5 - 0.08 * beam_u), zoom=1.05 + 0.14 * beam_u)
            if frame_idx in (788, 835, 875):
                vfx.emit_shockwave(WIDTH * 0.5, ground_y - 185.0 - 30.0 * beam_u, color=(255, 224, 110), max_radius=540.0, life=0.55, thickness=8.0)
            if frame_idx >= 870:
                # Blinding golden pulse crescendo into Scene 10
                pulse_a = min(0.95, ((frame_idx - 870) / 30.0) ** 1.4)
                cam.set_fade(pulse_a, color=(255, 240, 195))

        scaled_dt = cam.update(raw_dt, stiffness=4.5)
        vfx.update(scaled_dt)
        cam_off = cam.get_world_offset()

        # Background clears from storm into starlit golden summit (use 'credits' + golden horizon glow to avoid duplicate tiny crown)
        bg.render(surface, theme="credits", time_s=t_s, camera_x=cam_off[0])
        sky_glow = pygame.Surface((WIDTH, 380), pygame.SRCALPHA)
        pygame.draw.ellipse(sky_glow, (255, 195, 75, 62), (WIDTH // 2 - 820, 30, 1640, 310))
        surface.blit(sky_glow, (0, HEIGHT - 450))
        if frame_idx < 75:
            haze = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            haze.fill((28, 34, 62, int(115 * (1.0 - frame_idx / 75.0))))
            surface.blit(haze, (0, 0))

        vfx.render_background_fx(surface)

        crown_cx, crown_cy = _draw_pedestal_and_crown(
            surface,
            WIDTH * 0.5 - cam_off[0],
            ground_y - cam_off[1],
            t_s,
            crown_lift=34.0 * beam_u,
            crown_scale=1.0 + 0.25 * beam_u,
            glow_boost=beam_u,
        )

        # Solve & draw all 8 characters around pedestal
        solved_list = []
        for cid, wx, facing, sc in SUMMIT_LINEUP:
            if not is_finale_beams:
                # Catching breath / looking toward crown
                breath_phase = (t_s * 0.85 + wx * 0.002) % 1.0
                pose = get_pose("idle", breath_phase, char_id=cid, intensity=0.9)
                pose.head_angle = -6.0
                pose.eye_expr = "determined" if cid in ("cpp", "rust", "java") else ("elder" if cid == "c" else "normal")
            else:
                # Resonance stance: arms slightly raised, channeling emblem beams into crown
                pose = get_pose("idle", (t_s * 1.2) % 1.0, char_id=cid, intensity=0.6)
                pose.head_angle = -10.0
                pose.torso_angle = 4.0
                pose.r_shoulder_angle = 48.0 + 18.0 * beam_u
                pose.r_elbow_angle = 24.0
                pose.l_shoulder_angle = 32.0 + 14.0 * beam_u
                pose.l_elbow_angle = 24.0
                pose.eye_expr = "determined" if cid != "c" else "elder"

            skel = solve_skeleton(cid, pose, wx, ground_y, facing=facing, scale=sc, time_s=t_s)
            solved_list.append((cid, skel))

        for _, skel in solved_list:
            render_character(surface, skel, camera_offset=cam_off, time_s=t_s)

        # Draw 8 colored convergence beams from chest emblems to Crown in S09.3
        if is_finale_beams:
            beam_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            for idx, (cid, skel) in enumerate(solved_list):
                spec_c = get_character_spec(cid)
                sx = skel.emblem_anchor.x - cam_off[0]
                sy = skel.emblem_anchor.y - cam_off[1]
                # Beam extends smoothly from emblem to crown during first 0.25 of beam_u
                ext = min(1.0, beam_u / 0.28)
                tx = sx + (crown_cx - sx) * ext
                ty = sy + (crown_cy - sy) * ext
                wiggle = math.sin(t_s * 16.0 + idx * 1.1) * 5.0 * ext
                mid_x = (sx + tx) * 0.5
                mid_y = (sy + ty) * 0.5 - 24.0 * ext + wiggle
                pts = [(int(sx), int(sy)), (int(mid_x), int(mid_y)), (int(tx), int(ty))]
                pygame.draw.lines(beam_surf, (*spec_c.glow_color, int(110 + 110 * beam_u)), False, pts, int(12 + 8 * beam_u))
                pygame.draw.lines(beam_surf, (255, 250, 235, int(160 + 85 * beam_u)), False, pts, int(4 + 3 * beam_u))
            surface.blit(beam_surf, (0, 0))

        vfx.render(surface, camera_offset=cam_off)
        apply_bloom(surface, threshold=164, intensity=0.58 + 0.25 * beam_u, blur_sigma=8.0)
        cam.apply_to_frame(surface)

        # Announcer subtitle during S09.1
        if not is_finale_beams:
            ann_ls = lipsync.sample("announcer", t_s, scene_id=SCENE_ID)
            if ann_ls.is_speaking:
                draw_subtitle_bar(
                    surface,
                    ann_ls.callout_text,
                    speaker_label="ANNOUNCER",
                    accent_color=(250, 204, 21),
                    alpha=1.0,
                )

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

    # Keyframes: S09.1 wide + announcer, S09.2 C++ & Python & Rust portraits, S09.3 8 beams converging
    keyframes = [150, 285, 350, 415, 845]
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
