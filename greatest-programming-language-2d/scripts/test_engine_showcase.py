"""6-second 1080p30 engine showcase test clip + 4 keyframe PNGs."""

from __future__ import annotations

import math
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pygame

from engine import (
    FPS,
    HEIGHT,
    PREVIEWS_DIR,
    WIDTH,
    BackgroundRenderer,
    Camera2D,
    CharacterTrailBuffer,
    VFXManager,
    apply_bloom,
    draw_intro_badge,
    draw_scoreboard,
    draw_speech_callout,
    get_character_spec,
    get_pose,
    render_character,
    render_scene,
    solve_skeleton,
)


def build_showcase_renderer():
    bg = BackgroundRenderer(seed=77)
    cam = Camera2D()
    vfx = VFXManager(seed=99)
    trails = CharacterTrailBuffer(max_len=7)
    vfx.enable_binary_rain(count=55, color=(60, 225, 165))

    ground_y = int(HEIGHT * 0.805)
    prev_t = -1.0

    def render_frame(frame_idx: int, t_s: float, surface: pygame.Surface) -> None:
        nonlocal prev_t
        raw_dt = (1.0 / FPS) if prev_t < 0 else max(1e-4, t_s - prev_t)
        prev_t = t_s

        # Choreography across 3 dynamic 2-second beats (0..6s = 180 frames)
        # Beat 1 (0.0-2.0s): All 8 dash / portal-step across Mount Algorithm
        # Beat 2 (2.0-4.0s): Clash! C++ punches Rust's shield, Java vs C# sword slash, B&W impact frame
        # Beat 3 (4.0-6.0s): Aftermath banter with speech callouts, JS chaos, Go thruster hover
        if t_s < 2.0:
            cam.pan_to(WIDTH * 0.5 + t_s * 60.0, HEIGHT * 0.5, zoom=1.0)
            if frame_idx == 2:
                vfx.emit_portal(340.0 + t_s * 60.0, ground_y - 105.0, color=(70, 200, 255), radius=88.0, life=1.1)
            if frame_idx % 4 == 0:
                vfx.emit_speed_lines(count=8, color=(120, 225, 255), direction=(-1.0, 0.0), life=0.18)
                vfx.emit_dust(640.0 + t_s * 90.0, ground_y, count=3, dir_x=-1.0)
        elif t_s < 4.0:
            cam.pan_to(WIDTH * 0.52, HEIGHT * 0.52, zoom=1.22)
            # Trigger clash impact at frame 84 (2.80s)
            if frame_idx == 84:
                cam.trigger_impact_frame(frames=2, invert=False)
                cam.add_trauma(0.85)
                vfx.emit_explosion(955.0, ground_y - 115.0, color=(80, 195, 255), scale=1.35)
                vfx.emit_sparks(955.0, ground_y - 115.0, count=42, color=(255, 190, 75), speed=720.0)
                vfx.emit_lightning(955.0, ground_y - 115.0, 720.0, ground_y - 180.0, color=(255, 220, 65), thickness=3.6)
                vfx.emit_speed_lines(count=26, color=(255, 235, 180), radial=True, center=(955.0, ground_y - 115.0), life=0.22)
            elif frame_idx == 90:
                vfx.emit_sparks(1180.0, ground_y - 125.0, count=24, color=(200, 120, 255), speed=580.0)
                vfx.emit_shockwave(1180.0, ground_y - 125.0, color=(255, 140, 60), max_radius=150.0, life=0.28)
        else:
            cam.pan_to(WIDTH * 0.5, HEIGHT * 0.5, zoom=1.04)

        scaled_dt = cam.update(raw_dt, stiffness=7.5)
        vfx.update(scaled_dt)

        # JS occasional lightning crackle
        if frame_idx % 7 == 0:
            js_x = 560.0 if t_s < 2.0 else (460.0 if t_s < 4.0 else 470.0)
            vfx.emit_lightning(js_x - 28, ground_y - 150, js_x + 32, ground_y - 60, color=(255, 223, 40), thickness=2.2, branches=1, life=0.14)

        cam_off = cam.get_world_offset()
        theme = "arena_gate" if t_s < 2.2 else ("ai_storm" if t_s < 4.2 else "golden_summit")
        bg.render(surface, theme=theme, time_s=t_s, camera_x=cam_off[0] + t_s * 90.0)
        vfx.render_background_fx(surface)

        # Build poses & positions for all 8 characters
        chars_to_draw = []
        if t_s < 2.0:
            # All 8 in dynamic race/entrance formation
            specs = [
                ("c", 180.0 + t_s * 35.0, ground_y, 1, "walk", (t_s * 1.4) % 1.0, 0.96),
                ("python", 340.0 + t_s * 55.0, ground_y, 1, "portal_step" if t_s < 0.9 else "run", min(1.0, t_s / 0.9) if t_s < 0.9 else (t_s * 2.1) % 1.0, 1.02),
                ("javascript", 540.0 + t_s * 65.0, ground_y, 1, "run", (t_s * 2.5) % 1.0, 1.0),
                ("rust", 740.0 + t_s * 50.0, ground_y, 1, "run", (t_s * 1.9) % 1.0, 1.03),
                ("java", 950.0 + t_s * 62.0, ground_y, 1, "run", (t_s * 2.1) % 1.0, 1.04),
                ("csharp", 1150.0 + t_s * 64.0, ground_y, 1, "run", (t_s * 2.2) % 1.0, 1.02),
                ("cpp", 1360.0 + t_s * 72.0, ground_y, 1, "run", (t_s * 2.3) % 1.0, 1.06),
                ("go", 1590.0 + t_s * 95.0, ground_y, 1, "sprint_boost", (t_s * 3.0) % 1.0, 1.0),
            ]
        elif t_s < 4.0:
            u = (t_s - 2.0) / 2.0
            clash_phase = min(1.0, max(0.0, (t_s - 2.45) / 0.7))
            slash_phase = min(1.0, max(0.0, (t_s - 2.65) / 0.7))
            specs = [
                ("c", 260.0, ground_y, 1, "idle", t_s % 1.0, 0.98),
                ("javascript", 460.0, ground_y, 1, "dodge", (t_s * 1.3) % 1.0, 1.0),
                ("python", 660.0, ground_y, 1, "talk", (t_s * 1.5) % 1.0, 1.02),
                ("cpp", 870.0 + math.sin(clash_phase * math.pi) * 48.0, ground_y, 1, "punch", clash_phase, 1.08),
                ("rust", 1020.0, ground_y, -1, "shield_bash", clash_phase, 1.05),
                ("java", 1165.0, ground_y, 1, "sword_slash", slash_phase, 1.05),
                ("csharp", 1340.0, ground_y, -1, "sword_slash", slash_phase, 1.03),
                ("go", 1580.0, ground_y, -1, "kick", clash_phase, 1.0),
            ]
        else:
            specs = [
                ("c", 220.0, ground_y, 1, "idle", t_s % 1.0, 1.0),
                ("javascript", 440.0, ground_y, 1, "celebrate", (t_s * 1.1) % 1.0, 1.0),
                ("python", 670.0, ground_y, 1, "talk", (t_s * 1.4) % 1.0, 1.04),
                ("cpp", 890.0, ground_y, 1, "idle", t_s % 1.0, 1.06),
                ("rust", 1110.0, ground_y, -1, "talk", (t_s * 1.2) % 1.0, 1.05),
                ("java", 1310.0, ground_y, -1, "idle", t_s % 1.0, 1.04),
                ("csharp", 1500.0, ground_y, -1, "idle", t_s % 1.0, 1.02),
                ("go", 1690.0, ground_y, -1, "sprint_boost" if t_s < 4.7 else "idle", (t_s * 2.0) % 1.0, 1.0),
            ]

        solved_map = {}
        for cid, wx, wy, facing, action, phase, sc in specs:
            pose = get_pose(action, phase, char_id=cid, intensity=1.05)
            # Subtle mouth sync during callouts
            if t_s >= 2.9 and cid == "cpp" and t_s < 4.0:
                pose.mouth_shape = "wide"
                pose.mouth_open = 0.55 + 0.3 * abs(math.sin(t_s * 14.0))
            elif t_s >= 4.1 and cid in ("python", "rust"):
                pose.mouth_shape = "open"
                pose.mouth_open = 0.4 + 0.35 * abs(math.sin(t_s * 13.0))
            skel = solve_skeleton(cid, pose, wx + cam_off[0], wy, facing=facing, scale=sc, time_s=t_s)
            solved_map[cid] = skel
            chars_to_draw.append((cid, skel))

        for cid, skel in chars_to_draw:
            render_character(surface, skel, camera_offset=cam_off, time_s=t_s, trail_buffer=trails, char_key=cid)

        vfx.render(surface, camera_offset=cam_off)

        # Additive bloom over characters, weapons, eyes, sparks, and lightning
        apply_bloom(surface, threshold=168, intensity=0.58, blur_sigma=7.5)

        # Camera zoom, trauma shake, and B&W impact frame
        cam.apply_to_frame(surface)

        # Crisp HUD & speech callouts rendered in final screen space (after zoom/impact)
        if t_s < 2.0:
            standings = [
                ("go", 0.88 + t_s * 0.04),
                ("cpp", 0.79 + t_s * 0.03),
                ("csharp", 0.72),
                ("java", 0.67),
                ("rust", 0.61),
                ("javascript", 0.54),
                ("python", 0.48 + t_s * 0.04),
                ("c", 0.36),
            ]
            draw_scoreboard(surface, standings)
            draw_intro_badge(surface, "python", pos=(72, 74), progress=min(1.0, t_s / 1.8))
        elif 2.9 <= t_s < 4.0:
            hx, hy = cam.world_to_screen(*solved_map["cpp"].head)
            draw_speech_callout(
                surface,
                (hx, hy),
                "Move aside. Some of us actually care about performance.",
                speaker="cpp",
                progress=(t_s - 2.9) / 1.1,
            )
        elif t_s >= 4.1:
            px, py = cam.world_to_screen(*solved_map["python"].head)
            rx, ry = cam.world_to_screen(*solved_map["rust"].head)
            draw_speech_callout(
                surface,
                (px, py),
                "Relax. There's probably a library for that.",
                speaker="python",
                progress=min(1.0, (t_s - 4.1) / 1.8),
            )
            draw_speech_callout(
                surface,
                (rx, ry),
                "Safety isn't optional.",
                speaker="rust",
                progress=min(1.0, (t_s - 4.35) / 1.6),
            )

    return render_frame


def main() -> None:
    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    out_mp4 = PREVIEWS_DIR / "engine_showcase.mp4"
    keyframes = [28, 84, 92, 148]  # 4 keyframes covering formation, impact frame, clash+callout, group banter

    render_fn = build_showcase_renderer()
    stats = render_scene(
        render_frame_fn=render_fn,
        total_frames=180,
        output_mp4=out_mp4,
        fps=FPS,
        width=WIDTH,
        height=HEIGHT,
        keyframe_indices=keyframes,
        keyframe_dir=PREVIEWS_DIR,
        keyframe_prefix="showcase",
        crf=18,
        preset="medium",
    )

    # Copy keyframe 3 (vibrant clash + callout + bloom) as engine_showcase.png
    best_kf = PREVIEWS_DIR / "showcase_00092.png"
    canonical_png = PREVIEWS_DIR / "engine_showcase.png"
    if best_kf.is_file():
        shutil.copy2(best_kf, canonical_png)

    print("Showcase render complete:")
    for k, v in stats.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
