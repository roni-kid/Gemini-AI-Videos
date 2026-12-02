"""Scene 04: Speed Trial (900 frames = 30.0s @ 30fps, 1920x1080).

Choreography:
- 0.0-5.0s (S04.1): Go blitzes across collapsing tiles with cyan afterimage trail; tiles shatter behind him.
- 4.0-8.5s (S04.2): Swinging obsidian pendulum blocks path; C++ punches straight through it (2-frame B&W impact!)
  and delivers S04_L01 while Java and C# leap past flying shards.
- 8.5-14.5s (S04.3): Wide digital chasm; Python scans floating code fragments, unfolds glowing holographic
  sky-bridge, jogs calmly across, and delivers S04_L02.
- 14.5-21.5s (S04.4): JS triggers red warning rune trap -> explosion launches him spinning -> accidental
  mid-air glitch portal bounces him off a swinging hammer onto the far ledge; delivers S04_L03.
- 21.5-30.0s (S04.5): Java leaps chasm, C# wall-runs holo steps, C vaults calmly across moving bridge with
  c_staff.svg and delivers S04_L04 before transitioning toward Memory Forest.
"""

from __future__ import annotations

import math
import random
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
    CharacterTrailBuffer,
    LipSyncEngine,
    VFXManager,
    apply_bloom,
    draw_scoreboard,
    draw_speech_callout,
    get_character_spec,
    get_pose,
    render_character,
    render_scene,
    solve_skeleton,
)
from engine.skeleton import AnchorTransform, ease_in_out, ease_out_back
from engine.svg_cache import get_svg_surface

SCENE_ID = "scene_04"
TOTAL_FRAMES = 900
DURATION_S = 30.0


def _clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


_CODE_SNIPPET_CACHE: Dict[int, List[pygame.Surface]] = {}


def _get_code_surfaces() -> List[pygame.Surface]:
    cached = _CODE_SNIPPET_CACHE.get(1)
    if cached is not None:
        return cached
    code_snippets = (
        ("go func()", (0, 220, 255)),
        ("O(1)", (90, 195, 255)),
        ("import bridge", (255, 212, 59)),
        ("undefined!", (247, 223, 30)),
        ("malloc()", (72, 238, 142)),
        ("while(1)", (195, 110, 255)),
        ("0x7FFF", (255, 140, 60)),
        ("async =>", (255, 220, 90)),
    )
    font = pygame.font.SysFont("Consolas", 18, bold=True)
    surfs = []
    for label, col in code_snippets:
        s = font.render(label, True, col)
        s.set_alpha(125)
        surfs.append(s)
    _CODE_SNIPPET_CACHE[1] = surfs
    return surfs


def _draw_chasm_environment(
    surface: pygame.Surface,
    ox: float,
    oy: float,
    t_s: float,
    ground_y: float,
) -> None:
    """Draw deep digital chasm glow, depth pillars, and drifting floating code fragments."""
    # Deep abyss haze at bottom of screen
    abyss_y = int(ground_y + 35 - oy)
    if abyss_y < HEIGHT:
        haze = pygame.Surface((WIDTH, max(1, HEIGHT - max(0, abyss_y))), pygame.SRCALPHA)
        for row in range(0, haze.get_height(), 4):
            u = row / max(1, haze.get_height())
            a = int(30 + 135 * u)
            pygame.draw.line(haze, (4, 16, 36, a), (0, row), (WIDTH, row), 4)
        surface.blit(haze, (0, max(0, abyss_y)))

    # Floating code fragments in mid-air across the obstacle course
    surfs = _get_code_surfaces()
    for i in range(18):
        wx = 260.0 + i * 225.0 + math.sin(t_s * 0.7 + i) * 18.0
        wy = 220.0 + (i % 5) * 95.0 + math.cos(t_s * 1.3 + i * 1.4) * 16.0
        sx = int(wx - ox)
        sy = int(wy - oy)
        if -160 < sx < WIDTH + 160 and -40 < sy < HEIGHT + 40:
            surface.blit(surfs[i % len(surfs)], (sx, sy))


def _draw_platform(
    surface: pygame.Surface,
    x: float,
    y: float,
    w: float,
    h: float,
    ox: float,
    oy: float,
    accent: Tuple[int, int, int] = (40, 215, 245),
    fill: Tuple[int, int, int] = (14, 28, 52),
    alpha: int = 245,
    cracks: float = 0.0,
) -> None:
    """Draw a sleek cyber-obsidian platform slab with glowing top rail."""
    sx = int(x - ox)
    sy = int(y - oy)
    if sx + w < -60 or sx > WIDTH + 60:
        return
    surf = pygame.Surface((int(w) + 8, int(h) + 8), pygame.SRCALPHA)
    pygame.draw.rect(surf, (*fill, alpha), (4, 4, int(w), int(h)), border_radius=6)
    pygame.draw.rect(surf, (*accent, alpha), (4, 4, int(w), int(h)), 2, border_radius=6)
    pygame.draw.line(surf, (215, 250, 255, alpha), (8, 6), (int(w), 6), 3)
    if cracks > 0.05:
        cx = int(w * 0.5)
        pygame.draw.lines(
            surf,
            (255, 130, 60, min(255, int(255 * cracks))),
            False,
            [(cx - 12, 4), (cx - 2, int(h * 0.45)), (cx + 10, int(h * 0.72)), (cx + 4, int(h) + 3)],
            3,
        )
    surface.blit(surf, (sx - 4, sy - 4))


def _draw_pendulum(
    surface: pygame.Surface,
    pivot_x: float,
    pivot_y: float,
    arm_len: float,
    angle_deg: float,
    ox: float,
    oy: float,
    radius: float = 78.0,
    shattered_u: float = 0.0,
    accent: Tuple[int, int, int] = (255, 95, 75),
) -> Tuple[float, float]:
    """Draw giant swinging obsidian pendulum; returns bob world (x, y)."""
    rad = math.radians(angle_deg)
    bx = pivot_x + math.sin(rad) * arm_len
    by = pivot_y + math.cos(rad) * arm_len
    psx, psy = int(pivot_x - ox), int(pivot_y - oy)
    bsx, bsy = int(bx - ox), int(by - oy)

    # Anchor mount & steel chain
    pygame.draw.circle(surface, (42, 54, 78), (psx, psy), 14)
    pygame.draw.circle(surface, (110, 220, 255), (psx, psy), 14, 2)
    pygame.draw.line(surface, (90, 115, 145), (psx, psy), (bsx, bsy), 7)
    pygame.draw.line(surface, (190, 230, 255), (psx, psy), (bsx, bsy), 2)

    if shattered_u <= 0.01:
        # Intact obsidian spiked pendulum disc
        pygame.draw.circle(surface, (16, 20, 32), (bsx, bsy), int(radius))
        pygame.draw.circle(surface, accent, (bsx, bsy), int(radius), 4)
        pygame.draw.circle(surface, (45, 58, 86), (bsx, bsy), int(radius * 0.62), 2)
        for k in range(8):
            a = math.radians(k * 45 + angle_deg * 0.6)
            p1 = (bsx + int(math.cos(a) * (radius - 2)), bsy + int(math.sin(a) * (radius - 2)))
            p2 = (bsx + int(math.cos(a) * (radius + 16)), bsy + int(math.sin(a) * (radius + 16)))
            pygame.draw.line(surface, accent, p1, p2, 4)
        pygame.draw.circle(surface, (255, 190, 120), (bsx, bsy), 14)
    elif shattered_u < 1.0:
        # Flying obsidian shards scattering outward
        rng = random.Random(404)
        for k in range(16):
            ang = rng.uniform(0, math.tau)
            spd = rng.uniform(240.0, 760.0)
            sx = bsx + int(math.cos(ang) * spd * shattered_u)
            sy = bsy + int(math.sin(ang) * spd * shattered_u + 380.0 * (shattered_u ** 2))
            sz = int(rng.uniform(10, 24) * (1.0 - shattered_u * 0.5))
            poly = [
                (sx, sy - sz),
                (sx + sz, sy + int(sz * 0.4)),
                (sx - int(sz * 0.7), sy + sz),
            ]
            pygame.draw.polygon(surface, (24, 30, 48), poly)
            pygame.draw.polygon(surface, (90, 205, 255), poly, 2)

    return bx, by


def build_scene_04_renderer():
    bg = BackgroundRenderer(seed=404)
    cam = Camera2D(x=WIDTH * 0.5, y=HEIGHT * 0.5, zoom=1.0)
    vfx = VFXManager(seed=404)
    trails = CharacterTrailBuffer(max_len=8)
    lipsync = LipSyncEngine()
    vfx.enable_binary_rain(count=50, color=(40, 220, 245))

    ground_y = 820.0
    prev_t = -1.0

    # Collapsing tiles state (4 tiles after starting ledge)
    tiles = [
        {"x": 450.0, "w": 135.0, "drop_t": 0.95},
        {"x": 620.0, "w": 135.0, "drop_t": 1.65},
        {"x": 790.0, "w": 135.0, "drop_t": 2.35},
        {"x": 960.0, "w": 135.0, "drop_t": 3.05},
    ]

    fired_events = set()

    def once(tag: str) -> bool:
        if tag in fired_events:
            return False
        fired_events.add(tag)
        return True

    def render_frame(frame_idx: int, t_s: float, surface: pygame.Surface) -> None:
        nonlocal prev_t
        raw_dt = (1.0 / FPS) if prev_t < 0 else max(1e-4, t_s - prev_t)
        prev_t = t_s

        # -----------------------------------------------------------------
        # 1. Camera choreography & audio-synced VFX triggers
        # -----------------------------------------------------------------
        if t_s < 4.0:
            # S04.1: Follow Go sprinting across collapsing tiles
            go_x_cam = _lerp(360.0, 1280.0, ease_in_out(_clamp01(t_s / 3.8)))
            cam.pan_to(go_x_cam, HEIGHT * 0.52, zoom=0.96)
            if once("go_dash") and t_s >= 0.4:
                vfx.emit_speed_lines(count=20, color=(40, 235, 255), direction=(-1.0, 0.0), life=0.22)
            if frame_idx % 3 == 0:
                gx = _lerp(240.0, 1480.0, _clamp01(t_s / 3.8))
                vfx.emit_sparks(gx - 35.0, ground_y - 16.0, count=4, color=(0, 235, 255), speed=260.0, life=0.25)
            for idx_t, tile in enumerate(tiles):
                if t_s >= tile["drop_t"] and once(f"tile_break_{idx_t}"):
                    vfx.emit_dust(tile["x"] + 65.0, ground_y, count=10, color=(90, 150, 200))
                    vfx.emit_sparks(tile["x"] + 65.0, ground_y, count=14, color=(80, 220, 255), speed=340.0)

        elif t_s < 8.6:
            # S04.2: C++ winds up and punches straight through swinging pendulum @ 4.8s
            cam.pan_to(1460.0, HEIGHT * 0.50, zoom=1.18 if 4.3 <= t_s <= 6.2 else 1.04)
            if t_s >= 4.80 and once("pendulum_smash"):
                cam.trigger_impact_frame(frames=2, invert=False)
                cam.add_trauma(0.78)
                cam.trigger_flash((120, 215, 255), alpha=0.55, decay=4.5)
                vfx.emit_explosion(1490.0, ground_y - 115.0, color=(45, 165, 255), scale=1.55)
                vfx.emit_sparks(1490.0, ground_y - 115.0, count=48, color=(180, 240, 255), speed=780.0, life=0.55)
                vfx.emit_speed_lines(count=28, color=(210, 245, 255), radial=True, center=(1490.0, ground_y - 115.0), life=0.24)

        elif t_s < 14.5:
            # S04.3: Python scans chasm & unfolds glowing sky-bridge
            py_cam = _lerp(1820.0, 2320.0, ease_in_out(_clamp01((t_s - 8.6) / 5.4)))
            cam.pan_to(py_cam, HEIGHT * 0.51, zoom=1.08)
            if t_s >= 9.0 and once("python_scan"):
                vfx.emit_sparks(1830.0, ground_y - 110.0, count=18, color=(255, 212, 59), speed=280.0, life=0.45)
            if t_s >= 10.0 and once("python_bridge"):
                vfx.emit_shockwave(1920.0, ground_y, color=(55, 195, 255), max_radius=210.0, life=0.4)
                vfx.emit_sparks(2120.0, ground_y, count=26, color=(255, 212, 59), speed=360.0, life=0.5)

        elif t_s < 21.5:
            # S04.4: JS hits red trap @ 14.6s -> portal @ 16.4s -> hammer bounce @ 17.5s
            if t_s < 16.2:
                js_cam_x = _lerp(2580.0, 2860.0, _clamp01((t_s - 14.5) / 1.7))
                js_cam_y = HEIGHT * 0.44 if t_s > 14.7 else HEIGHT * 0.51
                cam.pan_to(js_cam_x, js_cam_y, zoom=1.14)
            elif t_s < 18.6:
                js_cam_x = _lerp(2860.0, 3290.0, _clamp01((t_s - 16.2) / 2.4))
                cam.pan_to(js_cam_x, HEIGHT * 0.46, zoom=1.08)
            else:
                cam.pan_to(3280.0, HEIGHT * 0.50, zoom=1.16)

            if t_s >= 14.60 and once("js_trap_boom"):
                cam.add_trauma(0.68)
                cam.trigger_flash((255, 90, 50), alpha=0.45, decay=5.0)
                vfx.emit_explosion(2650.0, ground_y - 12.0, color=(255, 95, 45), scale=1.3)
                vfx.emit_lightning(2650.0, ground_y - 20.0, 2680.0, ground_y - 220.0, color=(255, 223, 30), thickness=3.4)
            if t_s >= 16.40 and once("js_portal"):
                vfx.emit_portal(2830.0, 400.0, color=(247, 223, 30), radius=96.0, life=1.05)
                vfx.emit_portal(2940.0, 445.0, color=(40, 225, 255), radius=86.0, life=0.95)
                vfx.emit_sparks(2830.0, 400.0, count=24, color=(255, 225, 70), speed=450.0)
            if t_s >= 17.50 and once("js_hammer_boing"):
                cam.add_trauma(0.45)
                vfx.emit_shockwave(3040.0, 540.0, color=(255, 215, 50), max_radius=160.0, life=0.32)
                vfx.emit_sparks(3040.0, 540.0, count=26, color=(255, 190, 60), speed=520.0)

        else:
            # S04.5: C vaults calmly across moving bridge using c_staff.svg
            c_cam = _lerp(3180.0, 3580.0, ease_in_out(_clamp01((t_s - 21.5) / 6.0)))
            cam.pan_to(c_cam, HEIGHT * 0.50, zoom=1.04 if t_s < 24.2 else 1.12)
            if t_s >= 22.5 and once("c_vault"):
                vfx.emit_shockwave(3180.0, ground_y - 40.0, color=(46, 225, 130), max_radius=145.0, life=0.36)
                vfx.emit_sparks(3180.0, ground_y - 40.0, count=20, color=(148, 245, 182), speed=380.0)

        scaled_dt = cam.update(raw_dt, stiffness=7.5)
        vfx.update(scaled_dt)
        cam_off = cam.get_world_offset()
        ox, oy = cam_off

        # -----------------------------------------------------------------
        # 2. Background & Chasm Environment
        # -----------------------------------------------------------------
        bg.render(surface, theme="speed_trial", time_s=t_s, camera_x=ox)
        vfx.render_background_fx(surface)
        _draw_chasm_environment(surface, ox, oy, t_s, ground_y)

        # -----------------------------------------------------------------
        # 3. Obstacle Course Geometry (Platforms, Bridges, Pendulums, Trap)
        # -----------------------------------------------------------------
        # Zone 1 start deck
        _draw_platform(surface, -120.0, ground_y, 540.0, 90.0, ox, oy, accent=(40, 225, 255))

        # Collapsing tiles
        for tile in tiles:
            dt_drop = t_s - tile["drop_t"]
            if dt_drop < 0.0:
                crack = max(0.0, 1.0 + dt_drop * 1.6)
                _draw_platform(surface, tile["x"], ground_y, tile["w"], 30.0, ox, oy, accent=(40, 225, 255), cracks=crack)
            elif dt_drop < 1.3:
                drop_y = ground_y + 480.0 * (dt_drop ** 2)
                _draw_platform(surface, tile["x"], drop_y, tile["w"], 30.0, ox, oy, accent=(255, 120, 50), cracks=1.0, alpha=max(20, int(245 * (1.0 - dt_drop / 1.3))))

        # Zone 2 pendulum deck
        _draw_platform(surface, 1140.0, ground_y, 720.0, 90.0, ox, oy, accent=(65, 175, 255))

        # Giant swinging obsidian pendulum (punched by C++ at 4.8s)
        pend_angle = math.sin(t_s * 2.15) * 26.0 if t_s < 4.8 else 4.0
        shatter_u = _clamp01((t_s - 4.8) / 0.85) if t_s >= 4.8 else 0.0
        _draw_pendulum(surface, 1500.0, 70.0, 625.0, pend_angle, ox, oy, radius=84.0, shattered_u=shatter_u)

        # Zone 3 chasm: Python's holographic sky-bridge (1860..2460)
        if t_s >= 9.0:
            if t_s < 10.0:
                # Scanning wireframe trajectory arcs
                scan_u = (t_s - 9.0) / 1.0
                pts = []
                for k in range(13):
                    u = k / 12.0
                    px = _lerp(1840.0, 2460.0, u) - ox
                    py = ground_y - math.sin(u * math.pi) * 140.0 * scan_u - oy
                    pts.append((int(px), int(py)))
                if len(pts) >= 2:
                    pygame.draw.lines(surface, (255, 212, 59), False, pts, 3)
            else:
                grow_u = ease_out_back(_clamp01((t_s - 10.0) / 0.65))
                bw = 600.0 * min(1.0, grow_u)
                _draw_platform(surface, 1860.0, ground_y, bw, 22.0, ox, oy, accent=(255, 212, 59), fill=(26, 62, 108), alpha=225)
                # Glowing library module glyphs under bridge
                if grow_u > 0.5:
                    for bx in range(1910, 1860 + int(bw), 110):
                        pygame.draw.circle(surface, (255, 212, 59), (int(bx - ox), int(ground_y + 11 - oy)), 5)

        # Zone 4 trap ledge (2460..2780)
        _draw_platform(surface, 2460.0, ground_y, 320.0, 90.0, ox, oy, accent=(247, 223, 30))
        # Red warning rune pad at x=2620..2680
        trap_col = (255, 55, 55) if int(t_s * 8) % 2 == 0 or t_s >= 14.6 else (180, 30, 40)
        pygame.draw.rect(surface, trap_col, (int(2620 - ox), int(ground_y - 8 - oy), 68, 10), border_radius=3)

        # Second swinging hammer over chasm (pivot x=3040)
        ham_angle = math.sin(t_s * 2.6 + 0.8) * 32.0
        _draw_pendulum(surface, 3040.0, 95.0, 455.0, ham_angle, ox, oy, radius=64.0, accent=(255, 190, 60))

        # C# holographic wall-run steps (shown around 20.5-25.5s)
        if 19.5 <= t_s <= 26.5:
            for step_i in range(3):
                step_x = 2830.0 + step_i * 145.0
                step_y = ground_y - 70.0 - step_i * 25.0
                _draw_platform(surface, step_x, step_y, 110.0, 16.0, ox, oy, accent=(195, 110, 255), fill=(48, 22, 76), alpha=210)

        # Zone 5 falling block for C vault (x=3120) + oscillating moving bridge (x=3350..3660) + final deck
        c_block_y = ground_y + (max(0.0, t_s - 22.7) ** 2) * 280.0
        if c_block_y < HEIGHT + 120:
            _draw_platform(surface, 3070.0, c_block_y, 110.0, 32.0, ox, oy, accent=(72, 238, 142))

        bridge_dy = math.sin(t_s * 2.2) * 36.0
        bridge_y = ground_y - 18.0 + bridge_dy
        _draw_platform(surface, 3330.0, bridge_y, 330.0, 28.0, ox, oy, accent=(72, 238, 142), fill=(18, 48, 42))
        _draw_platform(surface, 3720.0, ground_y, 640.0, 90.0, ox, oy, accent=(60, 240, 160))

        # -----------------------------------------------------------------
        # 4. Characters Choreography + LipSync
        # -----------------------------------------------------------------
        solved_map = {}
        char_entries: List[Tuple[str, float, float, int, str, float, float, bool]] = []

        # GO: rockets ahead across tiles -> zips deep ahead
        if t_s < 4.5:
            go_x = _lerp(220.0, 1680.0, _clamp01(t_s / 4.2))
            char_entries.append(("go", go_x, ground_y, 1, "sprint_boost", (t_s * 3.2) % 1.0, 1.0, True))
        elif t_s > 26.5:
            go_x = _lerp(3780.0, 4120.0, _clamp01((t_s - 26.5) / 3.5))
            char_entries.append(("go", go_x, ground_y, 1, "sprint_boost", (t_s * 3.2) % 1.0, 1.0, True))

        # C++: sprints up, punches pendulum @ 4.8s, speaks S04_L01 (5.0-8.4s), then charges ahead
        if t_s < 4.2:
            cpp_x = _lerp(120.0, 1360.0, _clamp01(t_s / 4.2))
            char_entries.append(("cpp", cpp_x, ground_y, 1, "run", (t_s * 2.4) % 1.0, 1.08, True))
        elif t_s < 5.15:
            punch_p = _clamp01((t_s - 4.2) / 0.95)
            cpp_x = 1360.0 + ease_in_out(min(1.0, punch_p * 1.4)) * 75.0
            char_entries.append(("cpp", cpp_x, ground_y, 1, "punch", punch_p, 1.10, True))
        elif t_s < 8.6:
            char_entries.append(("cpp", 1435.0, ground_y, 1, "talk", (t_s * 1.6) % 1.0, 1.08, True))
        elif t_s < 14.0:
            cpp_x = _lerp(1435.0, 2650.0, _clamp01((t_s - 8.6) / 4.2))
            char_entries.append(("cpp", cpp_x, ground_y, 1, "run", (t_s * 2.5) % 1.0, 1.08, True))

        # JAVA & C#: leap past pendulum rubble (5.5-8.6s) and cross chasm later (20.5-27.0s)
        if 5.2 <= t_s < 9.2:
            u = (t_s - 5.2) / 3.5
            jx = _lerp(1190.0, 1980.0, _clamp01(u))
            jy = ground_y - abs(math.sin(u * math.pi * 2.0)) * 115.0
            char_entries.append(("java", jx, jy, 1, "jump" if u < 0.75 else "run", (u * 1.8) % 1.0, 1.04, True))
            cx = _lerp(1130.0, 1890.0, _clamp01(u))
            cy = ground_y - abs(math.sin((u + 0.15) * math.pi * 2.0)) * 95.0
            char_entries.append(("csharp", cx, cy, 1, "dodge" if 0.35 < u < 0.65 else "run", (u * 2.0) % 1.0, 1.02, True))
        elif 19.8 <= t_s <= 26.8:
            u = (t_s - 19.8) / 6.5
            jx = _lerp(2720.0, 3850.0, _clamp01(u))
            jy = ground_y - max(0.0, math.sin(_clamp01((u - 0.1) / 0.45) * math.pi)) * 185.0
            char_entries.append(("java", jx, jy, 1, "jump" if 0.1 < u < 0.55 else "run", (u * 2.4) % 1.0, 1.04, True))
            cs_x = _lerp(2760.0, 3780.0, _clamp01(u))
            cs_y = ground_y - max(0.0, math.sin(_clamp01((u - 0.05) / 0.5) * math.pi)) * 125.0
            char_entries.append(("csharp", cs_x, cs_y, 1, "sprint_boost" if 0.15 < u < 0.6 else "run", (u * 2.6) % 1.0, 1.02, True))

        # PYTHON: arrives at chasm (8.3s), scans (9-10s), unfolds bridge, jogs across delivering S04_L02 (11.5-14.1s)
        if 7.5 <= t_s < 15.0:
            if t_s < 8.7:
                px = _lerp(1520.0, 1810.0, _clamp01((t_s - 7.5) / 1.2))
                char_entries.append(("python", px, ground_y, 1, "run", (t_s * 2.1) % 1.0, 1.02, False))
            elif t_s < 10.65:
                char_entries.append(("python", 1810.0, ground_y, 1, "idle", (t_s * 1.2) % 1.0, 1.02, True))
            else:
                px = _lerp(1810.0, 2480.0, _clamp01((t_s - 10.65) / 3.8))
                act = "talk" if 11.4 <= t_s <= 14.3 else "walk"
                char_entries.append(("python", px, ground_y, 1, act, (t_s * 1.6) % 1.0, 1.02, True))

        # JAVASCRIPT: runs onto trap (13.6-14.6s) -> blasted upward (14.6-16.4s) -> portal -> hammer bounce -> ledge (18.4s) -> S04_L03
        if 13.4 <= t_s <= 22.8:
            if t_s < 14.6:
                jsx = _lerp(2350.0, 2650.0, _clamp01((t_s - 13.4) / 1.2))
                char_entries.append(("javascript", jsx, ground_y, 1, "run", (t_s * 2.8) % 1.0, 1.0, True))
            elif t_s < 16.4:
                u = (t_s - 14.6) / 1.8
                jsx = _lerp(2650.0, 2830.0, u)
                jsy = ground_y - math.sin(u * math.pi * 0.72) * 440.0
                char_entries.append(("javascript", jsx, jsy, 1, "crash", (t_s * 2.5) % 1.0, 1.0, True))
            elif t_s < 17.5:
                u = (t_s - 16.4) / 1.1
                jsx = _lerp(2930.0, 3040.0, u)
                jsy = _lerp(445.0, 540.0, u)
                char_entries.append(("javascript", jsx, jsy, 1, "fall", (t_s * 3.0) % 1.0, 1.0, True))
            elif t_s < 18.6:
                u = (t_s - 17.5) / 1.1
                jsx = _lerp(3040.0, 3360.0, u)
                jsy = _lerp(540.0, bridge_y, u) - math.sin(u * math.pi) * 210.0
                char_entries.append(("javascript", jsx, jsy, 1, "jump", min(1.0, 0.35 + u * 0.65), 1.0, True))
            elif t_s < 21.4:
                char_entries.append(("javascript", 3360.0, bridge_y, -1, "talk" if t_s >= 18.9 else "land", _clamp01((t_s - 18.6) * 1.5) % 1.0, 1.0, True))
            else:
                jsx = _lerp(3360.0, 3920.0, _clamp01((t_s - 21.4) / 1.4))
                char_entries.append(("javascript", jsx, ground_y, 1, "run", (t_s * 2.6) % 1.0, 1.0, True))

        # C: walks onto block (21.2-22.5s) -> staff vault arc (22.5-23.9s) -> lands calmly on moving bridge -> S04_L04
        if t_s >= 21.0:
            if t_s < 22.5:
                cx = _lerp(2920.0, 3125.0, _clamp01((t_s - 21.0) / 1.5))
                char_entries.append(("c", cx, ground_y, 1, "walk", (t_s * 1.3) % 1.0, 0.98, True))
            elif t_s < 24.0:
                u = (t_s - 22.5) / 1.5
                cx = _lerp(3125.0, 3490.0, ease_in_out(u))
                cy = _lerp(ground_y, bridge_y, u) - math.sin(u * math.pi) * 220.0
                char_entries.append(("c", cx, cy, 1, "jump", 0.35 + u * 0.55, 0.98, True))
            elif t_s < 28.4:
                act = "talk" if 24.4 <= t_s <= 28.0 else "idle"
                char_entries.append(("c", 3490.0, bridge_y, 1, act, (t_s * 1.1) % 1.0, 0.98, True))
            else:
                cx = _lerp(3490.0, 3860.0, _clamp01((t_s - 28.4) / 1.6))
                char_entries.append(("c", cx, ground_y, 1, "walk", (t_s * 1.4) % 1.0, 0.98, True))

        # Solve skeletons + apply lip-sync
        active_callouts: List[Tuple[str, str, float]] = []
        for cid, wx, wy, facing, action, phase, sc, has_wep in char_entries:
            pose = get_pose(action, phase, char_id=cid, intensity=1.06)
            pose.weapon_active = has_wep
            sample = lipsync.sample(cid, t_s, scene_id=SCENE_ID)
            if sample.is_speaking:
                pose.mouth_open = sample.mouth_open
                pose.mouth_shape = sample.mouth_shape
                active_callouts.append((cid, sample.callout_text or sample.text, sample.line_progress))
            skel = solve_skeleton(cid, pose, wx, wy, facing=facing, scale=sc, time_s=t_s)
            solved_map[cid] = skel
            render_character(surface, skel, camera_offset=cam_off, time_s=t_s, trail_buffer=trails, char_key=cid)

        # Render foreground VFX + additive bloom
        vfx.render(surface, camera_offset=cam_off)
        apply_bloom(surface, threshold=168, intensity=0.56, blur_sigma=7.5)

        # Apply zoom, trauma shake, flash, and B&W impact frame
        cam.apply_to_frame(surface)

        # -----------------------------------------------------------------
        # 5. Crisp Screen-Space HUD & Speech Callouts
        # -----------------------------------------------------------------
        if t_s < 3.6:
            standings = [
                ("go", 0.34 + t_s * 0.03),
                ("cpp", 0.29 + t_s * 0.02),
                ("java", 0.25 + t_s * 0.015),
                ("csharp", 0.24 + t_s * 0.015),
                ("python", 0.22 + t_s * 0.01),
                ("rust", 0.20 + t_s * 0.01),
                ("javascript", 0.19 + t_s * 0.01),
                ("c", 0.16 + t_s * 0.01),
            ]
            draw_scoreboard(surface, standings, title="SPEED TRIAL — ELEVATION TELEMETRY", alpha=min(0.92, (3.6 - t_s) * 1.5))

        for cid, callout_text, prog in active_callouts:
            if cid in solved_map:
                sx, sy = cam.world_to_screen(*solved_map[cid].head)
                draw_speech_callout(surface, (sx, sy), callout_text, speaker=cid, progress=prog)

        # Subtle comedic "TRAP!" warning indicator above JS when trap triggers
        if 14.5 <= t_s <= 15.8 and "javascript" in solved_map:
            sx, sy = cam.world_to_screen(*solved_map["javascript"].head)
            draw_speech_callout(surface, (sx, sy - 20), "TRAP TRIGGERED!", speaker=(255, 70, 70), speaker_label="ALERT", progress=(t_s - 14.5) / 1.3)

    return render_frame


def mux_audio(video_only: Path, audio_wav: Path, final_mp4: Path, duration_s: float) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-i",
        str(video_only),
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
        str(final_mp4),
    ]
    res = subprocess.run(cmd, capture_output=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg mux failed for {SCENE_ID}: {res.stderr.decode('utf-8', errors='replace')}")


def main() -> None:
    SCENES_RENDER_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)

    raw_mp4 = SCENES_RENDER_DIR / f"{SCENE_ID}_video.mp4"
    out_mp4 = SCENES_RENDER_DIR / f"{SCENE_ID}.mp4"
    audio_wav = AUDIO_DIR / "scenes" / f"{SCENE_ID}.wav"

    # Keyframes: Go collapsing tiles (60), C++ B&W impact (144), C++ callout (185),
    # Python sky-bridge + callout (365), JS portal/bounce (500), C staff vault + callout (775)
    keyframes = [60, 144, 185, 365, 500, 775]

    render_fn = build_scene_04_renderer()
    stats = render_scene(
        render_frame_fn=render_fn,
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

    mux_audio(raw_mp4, audio_wav, out_mp4, DURATION_S)
    raw_mp4.unlink(missing_ok=True)

    print(f"{SCENE_ID} render complete -> {out_mp4}")
    for k, v in stats.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
