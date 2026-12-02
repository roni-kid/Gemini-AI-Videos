"""Scene 03: The Race Begins (1:15 - 1:35, 600 frames @ 30fps, 1920x1080)."""

from __future__ import annotations

import gc
import math
import os
import random
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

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
    CharacterTrailBuffer,
    LipSyncEngine,
    VFXManager,
    apply_bloom,
    draw_countdown,
    draw_subtitle_bar,
    ease_in_out,
    ease_out_back,
    ensure_pygame_initialized,
    get_character_spec,
    get_pose,
    render_character,
    render_scene,
    solve_skeleton,
)
from engine.svg_cache import get_svg_surface

SCENE_ID = "scene_03"
DURATION_S = 20.0
TOTAL_FRAMES = 600  # 20.0s @ 30fps

LINEUP_ORDER = ("c", "rust", "java", "python", "cpp", "csharp", "javascript", "go")
LINEUP_X: Dict[str, float] = {
    "c": 310.0,
    "rust": 495.0,
    "java": 680.0,
    "python": 865.0,
    "cpp": 1050.0,
    "csharp": 1235.0,
    "javascript": 1420.0,
    "go": 1605.0,
}


def _clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


_SB_FONTS: Dict[int, pygame.font.Font] = {}


def _sb_font(size: int) -> pygame.font.Font:
    f = _SB_FONTS.get(size)
    if f is None:
        f = pygame.font.SysFont("Consolas", size, bold=True)
        _SB_FONTS[size] = f
    return f


def _draw_giant_sky_scoreboard(
    surface: pygame.Surface,
    scoreboard_svg: pygame.Surface,
    emblems: Dict[str, pygame.Surface],
    cx: float,
    cy: float,
    deploy_u: float,
    t_s: float,
    alpha: float = 1.0,
) -> None:
    """Render the monumental holographic sky scoreboard above the starting gate."""
    if deploy_u <= 0.02 or alpha <= 0.02:
        return
    w, h = 1120, 520
    scale_y = ease_out_back(min(1.0, deploy_u * 1.4))
    panel = pygame.Surface((w, h), pygame.SRCALPHA)

    # Dark holographic backing + SVG frame
    pygame.draw.rect(panel, (6, 14, 30, int(215 * alpha)), (22, 22, w - 44, h - 44), border_radius=16)
    panel.blit(scoreboard_svg, (0, 0))

    # Holographic horizontal scanlines
    for sy in range(28, h - 28, 10):
        pygame.draw.line(panel, (70, 210, 255, int(18 * alpha)), (28, sy), (w - 28, sy), 1)
    scan_bar = int(32 + ((t_s * 240) % (h - 76)))
    pygame.draw.rect(panel, (90, 230, 255, int(28 * alpha)), (28, scan_bar, w - 56, 12))

    # Header
    title_f = _sb_font(28)
    sub_f = _sb_font(18)
    row_f = _sb_font(22)

    hdr = title_f.render("MOUNT ALGORITHM // SUMMIT TELEMETRY", True, (130, 235, 255))
    sub = sub_f.render("COMPETITORS: 08   |   STATUS: STANDBY   |   ELEVATION: 0%", True, (255, 216, 75))
    panel.blit(hdr, hdr.get_rect(center=(w // 2, 54)))
    panel.blit(sub, sub.get_rect(center=(w // 2, 86)))
    pygame.draw.line(panel, (75, 205, 255, 160), (58, 106), (w - 58, 106), 2)

    # Two columns of 4 competitors showing emblem, name, 0% ELEVATION bar
    col_w = 480
    for idx, cid in enumerate(LINEUP_ORDER):
        spec = get_character_spec(cid)
        col = idx // 4
        row = idx % 4
        rx = 64 + col * 525
        ry = 128 + row * 84

        pygame.draw.rect(panel, (12, 22, 46, 210), (rx, ry, col_w, 68), border_radius=10)
        pygame.draw.rect(panel, (*spec.glow_color, 210), (rx, ry, col_w, 68), 2, border_radius=10)

        emb = emblems.get(cid)
        if emb is not None:
            panel.blit(emb, (rx + 14, ry + 11))

        nm = row_f.render(spec.display_name, True, (244, 248, 255))
        panel.blit(nm, (rx + 74, ry + 10))

        # 0% elevation bar
        bx, by, bw, bh = rx + 74, ry + 40, 240, 14
        pygame.draw.rect(panel, (22, 34, 58, 230), (bx, by, bw, bh), border_radius=6)
        pygame.draw.rect(panel, (*spec.glow_color, 220), (bx, by, 8, bh), border_radius=4)

        pct = sub_f.render("0% ELEVATION", True, spec.glow_color)
        panel.blit(pct, (bx + bw + 14, ry + 36))

    if abs(scale_y - 1.0) > 0.01:
        nh = max(12, int(h * scale_y))
        panel = pygame.transform.smoothscale(panel, (w, nh))

    # Holographic projection beams from bottom gate pillars
    beam = pygame.Surface((w + 120, 240), pygame.SRCALPHA)
    pygame.draw.polygon(
        beam,
        (60, 210, 255, int(34 * alpha)),
        [(160, 240), (w - 40, 240), (w + 60, 0), (60, 0)],
    )
    surface.blit(beam, beam.get_rect(midtop=(int(cx), int(cy + h * 0.35))))
    surface.blit(panel, panel.get_rect(center=(int(cx), int(cy))))


def _draw_starting_gate(
    surface: pygame.Surface,
    gate_svg: pygame.Surface,
    cx: float,
    ground_y: int,
    open_u: float,
    lock_u: float,
    t_s: float,
) -> None:
    """Draw colossal mechanical gate with hydraulic locks and rising leaf."""
    # Neon canyon tunnel glow revealed behind the rising gate
    tunnel_w, tunnel_h = 740, 520
    if open_u > 0.01:
        tun = pygame.Surface((tunnel_w, tunnel_h), pygame.SRCALPHA)
        pygame.draw.rect(tun, (8, 28, 56, 240), (0, 0, tunnel_w, tunnel_h), border_radius=18)
        # Depth perspective rings receding into Mount Algorithm canyon
        for k in range(5):
            inset = 40 + k * 58
            pulse = int(140 + 70 * math.sin(t_s * 5.0 - k * 0.9))
            pygame.draw.rect(
                tun,
                (45, 215, 255, pulse),
                (inset, inset * 0.65, tunnel_w - inset * 2, tunnel_h - inset * 0.65),
                3,
                border_radius=12,
            )
        surface.blit(tun, tun.get_rect(midbottom=(int(cx), ground_y + 4)))

    # Rising mechanical gate leaf
    lift_px = ease_in_out(open_u) * 430.0
    gate_rect = gate_svg.get_rect(midbottom=(int(cx), int(ground_y + 12 - lift_px)))
    surface.blit(gate_svg, gate_rect)

    # Outer heavy obsidian frame pillars (never rise)
    for side in (-1, 1):
        px = int(cx + side * 435)
        pygame.draw.rect(surface, (18, 26, 48), (px - 38, ground_y - 540, 76, 550), border_radius=6)
        pygame.draw.rect(surface, (65, 195, 255), (px - 38, ground_y - 540, 76, 550), 2, border_radius=6)

        # Hydraulic lock bolts that disengage outward when lock_u -> 1
        bolt_off = ease_in_out(lock_u) * 85.0
        bx = int(cx + side * (365 + bolt_off))
        by = ground_y - 165
        bolt_col = (255, 195, 55) if lock_u < 0.8 else (60, 245, 150)
        pygame.draw.rect(surface, (36, 46, 72), (bx - 42, by - 16, 84, 32), border_radius=6)
        pygame.draw.rect(surface, bolt_col, (bx - 42, by - 16, 84, 32), 3, border_radius=6)


def build_scene_03_renderer():
    ensure_pygame_initialized()
    rng = random.Random(303)
    bg = BackgroundRenderer(seed=303)
    cam = Camera2D(x=WIDTH * 0.5, y=HEIGHT * 0.48, zoom=1.0)
    vfx = VFXManager(seed=303)
    trails = CharacterTrailBuffer(max_len=10)
    lipsync = LipSyncEngine()

    vfx.enable_binary_rain(count=46, color=(65, 215, 255))
    scoreboard_svg = get_svg_surface("scoreboard_frame", 1120, 520, alpha=235)
    gate_svg = get_svg_surface("mechanical_gate", 820, 656)
    emblems: Dict[str, pygame.Surface] = {}
    for cid in LINEUP_ORDER:
        spec = get_character_spec(cid)
        emblems[cid] = get_svg_surface(spec.emblem_name, 46, 46)

    ground_y = int(HEIGHT * 0.805)
    triggered: set[str] = set()
    prev_t = -1.0

    def trigger_once(key: str) -> bool:
        if key in triggered:
            return False
        triggered.add(key)
        return True

    def render_frame(frame_idx: int, t_s: float, surface: pygame.Surface) -> None:
        nonlocal prev_t
        if frame_idx > 0 and frame_idx % 90 == 0:
            gc.collect()
        raw_dt = (1.0 / FPS) if prev_t < 0 else max(1e-4, t_s - prev_t)
        prev_t = t_s

        # ------------------------------------------------------------------
        # Camera & Beat Choreography (S03.1 -> S03.2 -> S03.3)
        # ------------------------------------------------------------------
        # S03.1 (0.0-10.2s): Tilt up to giant sky scoreboard while Announcer speaks S03_L01
        # S03.2 (10.2-16.6s): Gate locks disengage & gate rises; quick cuts on C++, Python, Go, JS; countdown 3..2..1..EXECUTE!
        # S03.3 (16.6-20.0s): BOOM! All 8 launch simultaneously in 8-color streaks!
        if t_s < 10.2:
            if t_s < 2.2:
                u = ease_in_out(t_s / 2.2)
                cam.pan_to(WIDTH * 0.5, _lerp(HEIGHT * 0.52, HEIGHT * 0.42, u), zoom=1.0)
            else:
                cam.pan_to(WIDTH * 0.5, HEIGHT * 0.43, zoom=1.0)
        elif t_s < 11.4:
            # Gate lock disengage & rise
            cam.pan_to(WIDTH * 0.5, HEIGHT * 0.49, zoom=1.06)
            if t_s >= 10.25 and trigger_once("gate_unlock"):
                cam.add_trauma(0.42)
                for sx in (WIDTH * 0.5 - 365, WIDTH * 0.5 + 365):
                    vfx.emit_sparks(sx, ground_y - 165, count=24, color=(255, 200, 75), speed=440.0)
                    vfx.emit_dust(sx, ground_y - 120, count=10, color=(150, 175, 210), spread=120.0)
            if 10.6 <= t_s <= 12.6 and frame_idx % 4 == 0:
                vfx.emit_dust(WIDTH * 0.5 + rng.uniform(-340, 340), ground_y, count=4, color=(120, 145, 180), spread=95.0)
        elif t_s < 12.2:
            # Quick cut: C++ close-up
            cam.pan_to(LINEUP_X["cpp"], ground_y - 120, zoom=1.45, immediate=(t_s < 11.45))
        elif t_s < 13.0:
            # Quick cut: Python close-up
            cam.pan_to(LINEUP_X["python"], ground_y - 120, zoom=1.45, immediate=(t_s < 12.25))
        elif t_s < 14.13:
            # Countdown "3": Go sprinter crouch
            cam.pan_to(LINEUP_X["go"] - 80, ground_y - 115, zoom=1.35, immediate=(t_s < 13.05))
            if trigger_once("cd_3"):
                cam.add_trauma(0.25)
                vfx.emit_sparks(LINEUP_X["go"] - 25, ground_y - 18, count=14, color=(40, 228, 255), speed=300.0)
        elif t_s < 15.13:
            # Countdown "2": JS electric bounce
            cam.pan_to(LINEUP_X["javascript"], ground_y - 115, zoom=1.35, immediate=(t_s < 14.18))
            if trigger_once("cd_2"):
                cam.add_trauma(0.25)
                vfx.emit_lightning(LINEUP_X["javascript"] - 40, ground_y - 170, LINEUP_X["javascript"] + 40, ground_y - 25, color=(255, 223, 40), thickness=3.0)
        elif t_s < 16.27:
            # Countdown "1": Wide coiled line-up
            cam.pan_to(WIDTH * 0.5, HEIGHT * 0.51, zoom=1.02, immediate=(t_s < 15.18))
            if trigger_once("cd_1"):
                cam.add_trauma(0.32)
        elif t_s < 16.65:
            # "EXECUTE!" anticipation pulse
            cam.pan_to(WIDTH * 0.5, HEIGHT * 0.50, zoom=1.08)
            if trigger_once("cd_exec"):
                cam.add_trauma(0.55)
                vfx.emit_shockwave(WIDTH * 0.5, HEIGHT * 0.45, color=(60, 230, 255), max_radius=460.0, life=0.35, thickness=8.0)
        else:
            # S03.3: Simultaneous 8-color sonic launch tracked by camera!
            lt = t_s - 16.65
            pack_shift = (lt ** 1.2) * 780.0
            cam.pan_to(WIDTH * 0.5 + pack_shift, HEIGHT * 0.50, zoom=1.02)
            if trigger_once("race_boom"):
                cam.trigger_impact_frame(frames=2, invert=False)
                cam.add_trauma(0.82)
                cam.trigger_flash(color=(210, 245, 255), alpha=0.55, decay=4.5)
                vfx.emit_speed_lines(count=42, color=(190, 240, 255), radial=True, center=(WIDTH * 0.5, ground_y - 90), life=0.28)
                for cid in LINEUP_ORDER:
                    spec = get_character_spec(cid)
                    lx = LINEUP_X[cid]
                    vfx.emit_shockwave(lx, ground_y - 45, color=spec.glow_color, max_radius=185.0, life=0.36, thickness=6.5)
                    vfx.emit_sparks(lx, ground_y - 35, count=18, color=spec.glow_color, speed=580.0, life=0.45)
                    vfx.emit_dust(lx, ground_y, count=8, color=(160, 180, 210), dir_x=-1.0, spread=120.0)
            if frame_idx % 2 == 0:
                vfx.emit_speed_lines(count=14, color=(160, 232, 255), direction=(-1.0, 0.0), life=0.16)

        scaled_dt = cam.update(raw_dt, stiffness=7.5)
        vfx.update(scaled_dt)
        cam_off = cam.get_world_offset()

        # 1. Background
        bg.render(surface, theme="arena_gate", time_s=t_s, camera_x=cam_off[0])
        vfx.render_background_fx(surface)

        # 2. Giant mechanical starting gate
        lock_u = _clamp01((t_s - 10.2) / 0.8)
        gate_open_u = _clamp01((t_s - 10.7) / 2.8)
        _draw_starting_gate(surface, gate_svg, WIDTH * 0.5 - cam_off[0] * 0.75, ground_y, gate_open_u, lock_u, t_s)

        # 3. Giant sky holographic scoreboard (S03.1 -> fades out as gate opens)
        if t_s < 11.4:
            sb_deploy = _clamp01((t_s - 0.3) / 1.0)
            sb_alpha = 1.0 - _clamp01((t_s - 10.4) / 0.9)
            _draw_giant_sky_scoreboard(
                surface,
                scoreboard_svg,
                emblems,
                WIDTH * 0.5 - cam_off[0] * 0.45,
                275.0 - cam_off[1] * 0.25,
                sb_deploy,
                t_s,
                alpha=sb_alpha,
            )

        # 4. Eight Competitors on the Starting Line / Launching!
        for idx, cid in enumerate(LINEUP_ORDER):
            base_x = LINEUP_X[cid]
            wy = float(ground_y)
            sc = 1.05 if cid in ("cpp", "java", "rust") else 1.0

            if t_s < 13.0:
                wx = base_x
                if cid == "cpp" and 11.4 <= t_s < 12.2:
                    action, phase = "punch", 0.22
                elif cid == "python" and 12.2 <= t_s < 13.0:
                    action, phase = "talk", (t_s * 1.4) % 1.0
                elif cid == "rust":
                    action, phase = "block", 0.5
                else:
                    action, phase = "idle", (t_s * 0.8 + idx * 0.1) % 1.0
            elif t_s < 16.65:
                wx = base_x
                if cid == "go":
                    action, phase = "jump", 0.23  # Grounded deep sprinter crouch anticipation!
                elif cid == "javascript":
                    action, phase = "jump", 0.16 + 0.08 * abs(math.sin(t_s * 11.0))
                elif cid == "rust":
                    action, phase = "shield_bash", 0.18
                elif cid in ("java", "csharp"):
                    action, phase = "sword_slash", 0.16
                else:
                    action, phase = "jump", 0.20  # Deep crouch anticipation!
            else:
                # Launch! All 8 burst forward in 8-color phalanx tracked by camera
                lt = t_s - 16.65
                speed_mul = {"go": 1.12, "cpp": 1.07, "csharp": 1.03, "java": 1.00, "python": 0.97, "javascript": 1.05, "rust": 0.93, "c": 0.90}[cid]
                wx = base_x + (lt ** 1.2) * 780.0 * speed_mul
                wy = float(ground_y) - math.sin(min(1.0, lt * 1.8) * math.pi) * (34.0 if cid != "go" else 14.0)
                action = "sprint_boost" if cid in ("go", "cpp", "javascript") else "run"
                phase = (t_s * 3.4 + idx * 0.15) % 1.0

                # Continuous 8-color energy ribbon trail behind each hero (drawn in staggered Y offsets so all 8 colors shine!)
                spec = get_character_spec(cid)
                trail_len = min(520.0, lt * 580.0 * speed_mul)
                tx0 = int(wx - cam_off[0] - trail_len)
                tx1 = int(wx - cam_off[0])
                ty_mid = int(wy - 86 - (idx % 3) * 14 - cam_off[1])
                streak = pygame.Surface((WIDTH, 40), pygame.SRCALPHA)
                pygame.draw.line(streak, (*spec.glow_color, 135), (tx0, 20), (tx1, 20), 14)
                pygame.draw.line(streak, (*spec.secondary_color, 215), (tx0 + int(trail_len * 0.35), 20), (tx1, 20), 6)
                surface.blit(streak, (0, ty_mid - 20))

            pose = get_pose(action, phase, char_id=cid, intensity=1.1)
            skel = solve_skeleton(cid, pose, wx, wy, facing=1, scale=sc, time_s=t_s)
            render_character(
                surface,
                skel,
                camera_offset=cam_off,
                time_s=t_s,
                trail_buffer=trails,
                char_key=cid,
            )

        vfx.render(surface, camera_offset=cam_off)
        apply_bloom(surface, threshold=165, intensity=0.60, blur_sigma=7.5)
        cam.apply_to_frame(surface)

        # 5. Giant HUD Countdown Overlay (3... 2... 1... EXECUTE!) synced to S03_L02
        if 13.0 <= t_s < 14.12:
            draw_countdown(surface, "3", progress=(t_s - 13.0) / 1.12, color=(56, 220, 255))
        elif 14.12 <= t_s < 15.12:
            draw_countdown(surface, "2", progress=(t_s - 14.12) / 1.00, color=(255, 215, 64))
        elif 15.12 <= t_s < 16.27:
            draw_countdown(surface, "1", progress=(t_s - 15.12) / 1.15, color=(255, 115, 50))
        elif 16.27 <= t_s < 17.65:
            draw_countdown(surface, "EXECUTE!", progress=(t_s - 16.27) / 1.38, color=(80, 255, 175))

        # 6. Announcer Subtitles synced to LipSyncEngine
        active = lipsync.active_scene_lines(SCENE_ID, t_s)
        for role, sample in active:
            if role == "announcer":
                fade_in_l = min(1.0, sample.line_progress * 8.0)
                fade_out_l = min(1.0, (1.0 - sample.line_progress) * 8.0)
                draw_subtitle_bar(
                    surface,
                    sample.callout_text or sample.text,
                    speaker_label="ANNOUNCER",
                    accent_color=(250, 204, 21),
                    alpha=min(fade_in_l, fade_out_l),
                )

    return render_frame


def main() -> None:
    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    SCENES_RENDER_DIR.mkdir(parents=True, exist_ok=True)

    raw_mp4 = SCENES_RENDER_DIR / "scene_03_raw.mp4"
    final_mp4 = SCENES_RENDER_DIR / "scene_03.mp4"
    audio_wav = AUDIO_DIR / "scenes" / "scene_03.wav"
    keyframes = [110, 325, 420, 496, 545]

    render_fn = build_scene_03_renderer()
    stats = render_scene(
        render_frame_fn=render_fn,
        total_frames=TOTAL_FRAMES,
        output_mp4=raw_mp4,
        fps=FPS,
        width=WIDTH,
        height=HEIGHT,
        audio_path=None,
        keyframe_indices=keyframes,
        keyframe_dir=PREVIEWS_DIR,
        keyframe_prefix="scene_03",
        crf=18,
        preset="medium",
    )

    if audio_wav.is_file():
        cmd = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(raw_mp4),
            "-i",
            str(audio_wav),
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-t",
            f"{DURATION_S:.3f}",
            "-movflags",
            "+faststart",
            str(final_mp4),
        ]
        subprocess.run(cmd, check=True)
        raw_mp4.unlink(missing_ok=True)
    else:
        raw_mp4.replace(final_mp4)

    print("Scene 03 render complete:")
    for k, v in stats.items():
        print(f"  {k}: {v}")
    print(f"  final_mp4: {final_mp4}")


if __name__ == "__main__":
    main()
