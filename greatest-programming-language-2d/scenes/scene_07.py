"""Scene 07: Betrayal & Alliance (frames 0..1049, 35.0s @ 30fps, 1920x1080)."""

from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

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
    PoseState,
    SolvedSkeleton,
    VFXManager,
    apply_bloom,
    draw_speech_callout,
    ease_in_out,
    ease_out_back,
    get_character_spec,
    get_pose,
    lerp_pose,
    render_character,
    render_scene,
    solve_skeleton,
)
from engine.svg_cache import get_svg_surface

SCENE_ID = "scene_07"
TOTAL_FRAMES = 1050
DURATION_S = 35.0

GROUND_Y = int(HEIGHT * 0.78)
CHASM_L = 1520.0
CHASM_R = 1880.0
GATE_WORLD_X = 2940.0
GATE_W = 640
GATE_H = 512

# Normalized socket coords inside mechanical_gate.svg (viewBox 400x320)
GATE_SOCKETS: Dict[str, Tuple[float, float]] = {
    "python": (72.0 / 400.0, 116.0 / 320.0),
    "cpp": (102.0 / 400.0, 76.0 / 320.0),
    "javascript": (144.0 / 400.0, 40.0 / 320.0),
    "java": (182.0 / 400.0, 36.0 / 320.0),
    "csharp": (218.0 / 400.0, 36.0 / 320.0),
    "rust": (256.0 / 400.0, 40.0 / 320.0),
    "c": (298.0 / 400.0, 76.0 / 320.0),
    "go": (328.0 / 400.0, 116.0 / 320.0),
}


def _lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * max(0.0, min(1.0, u))


def _clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def _draw_cliff_terrain(surface: pygame.Surface, cam_off: Tuple[float, float], t_s: float) -> None:
    """Draw the razor-cliff path, bottomless digital chasm, and gate stone plaza."""
    ox, oy = cam_off
    gy = int(GROUND_Y - oy)
    cl = int(CHASM_L - ox)
    cr = int(CHASM_R - ox)

    # 1. Carve the bottomless chasm across CHASM_L..CHASM_R over the background deck
    if cr > -100 and cl < WIDTH + 100:
        x0 = max(0, cl)
        x1 = min(WIDTH, cr)
        if x1 > x0:
            abyss = pygame.Surface((x1 - x0, HEIGHT - gy + 180), pygame.SRCALPHA)
            ah = abyss.get_height()
            for row in range(0, ah, 4):
                u = row / max(1, ah)
                r = int(4 + 14 * u)
                g = int(6 + 10 * u)
                b = int(14 + 26 * u)
                pygame.draw.line(abyss, (r, g, b, 248), (0, row), (x1 - x0, row), 4)
            # Subtle vertical digital abyss streams
            for k in range(5):
                sx = int((k + 0.5) * (x1 - x0) / 5)
                pulse = 0.4 + 0.6 * abs(math.sin(t_s * 2.2 + k * 1.1))
                pygame.draw.line(abyss, (255, 130, 50, int(45 * pulse)), (sx, 20), (sx, ah), 2)
            surface.blit(abyss, (x0, gy))

    # 2. Left razor-cliff stone ledge (world -200 .. CHASM_L)
    l_start = max(-100, int(-200 - ox))
    l_end = min(WIDTH + 100, cl)
    if l_end > l_start:
        pts = [
            (l_start, gy),
            (l_end, gy),
            (l_end - 18, gy + 55),
            (l_end - 6, gy + 130),
            (l_end - 28, gy + 240),
            (l_end - 12, HEIGHT + 80),
            (l_start, HEIGHT + 80),
        ]
        pygame.draw.polygon(surface, (18, 22, 38), pts)
        pygame.draw.line(surface, (255, 165, 70), (l_start, gy), (l_end, gy), 4)
        pygame.draw.line(surface, (120, 145, 195), (l_end, gy), (l_end - 18, gy + 55), 3)
        pygame.draw.line(surface, (90, 110, 155), (l_end - 18, gy + 55), (l_end - 6, gy + 130), 2)

    # 3. Right cliff ledge & gate plaza (world CHASM_R .. 3800)
    r_start = max(-100, cr)
    r_end = min(WIDTH + 100, int(3800 - ox))
    if r_end > r_start:
        pts = [
            (r_start, gy),
            (r_end, gy),
            (r_end, HEIGHT + 80),
            (r_start + 14, HEIGHT + 80),
            (r_start + 28, gy + 220),
            (r_start + 8, gy + 115),
            (r_start + 22, gy + 45),
        ]
        pygame.draw.polygon(surface, (18, 22, 38), pts)
        pygame.draw.line(surface, (255, 165, 70), (r_start, gy), (r_end, gy), 4)
        pygame.draw.line(surface, (120, 145, 195), (r_start, gy), (r_start + 22, gy + 45), 3)

        # Stone circuit trim tiles along cliff top
        for tx in range(int(CHASM_R + 40), 3400, 120):
            sx = int(tx - ox)
            if -80 < sx < WIDTH + 80:
                pygame.draw.line(surface, (255, 180, 90), (sx, gy + 8), (sx + 68, gy + 8), 2)


def _draw_js_temp_bridge(
    surface: pygame.Surface,
    cam_off: Tuple[float, float],
    t_s: float,
) -> None:
    """Draw JS's shaky temporary yellow holographic bridge (5.2s..7.6s) + collapse."""
    if t_s < 5.2 or t_s > 8.6:
        return
    ox, oy = cam_off
    x0 = CHASM_L - ox
    x1 = CHASM_R - ox
    gy = GROUND_Y - oy
    span = x1 - x0

    if t_s < 7.45:
        build_u = _clamp01((t_s - 5.2) / 0.55)
        flicker = 1.0
        unstable = t_s >= 6.85
        if unstable:
            flicker = 0.25 if (int(t_s * 28) % 3 == 0) else 0.92
        jitter_y = math.sin(t_s * 42.0) * (4.5 if unstable else 1.8)

        num_planks = 9
        cur_planks = max(1, int(math.ceil(num_planks * build_u)))
        plank_w = span / num_planks
        bridge_surf = pygame.Surface((int(span) + 40, 80), pygame.SRCALPHA)
        for i in range(cur_planks):
            if unstable and i in (3, 4, 5) and (int(t_s * 22 + i) % 2 == 0):
                continue
            px = int(20 + i * plank_w + 3)
            py = int(26 + jitter_y * math.sin(i * 1.3 + t_s * 18.0))
            pw = max(10, int(plank_w - 6))
            col = (255, 95, 65) if (unstable and i % 2 == 1) else (255, 223, 35)
            pygame.draw.rect(bridge_surf, (*col, int(115 * flicker)), (px, py, pw, 14), border_radius=3)
            pygame.draw.rect(bridge_surf, (255, 248, 175, int(235 * flicker)), (px, py, pw, 14), 2, border_radius=3)
        surface.blit(bridge_surf, (int(x0 - 20), int(gy - 28)))

        # Glitchy warning label when failing
        if unstable:
            font = pygame.font.SysFont("Consolas", 20, bold=True)
            txt = font.render("BRIDGE: UNDEFINED", True, (255, 220, 60) if int(t_s * 18) % 2 == 0 else (255, 85, 70))
            surface.blit(txt, (int((x0 + x1) * 0.5 - txt.get_width() * 0.5), int(gy - 58)))
    else:
        # Falling shattered yellow plank shards (7.45s..8.6s)
        dt_fall = t_s - 7.45
        alpha = max(0, int(230 * (1.0 - dt_fall / 1.15)))
        if alpha > 5:
            frag_surf = pygame.Surface((int(span) + 60, 340), pygame.SRCALPHA)
            for i in range(9):
                fx = int(30 + (i + 0.5) * (span / 9) + (i - 4) * 18 * dt_fall)
                fy = int(16 + 380 * (dt_fall ** 2) + (i % 3) * 18 * dt_fall)
                if fy < 320:
                    pygame.draw.rect(frag_surf, (255, 220, 50, alpha), (fx - 14, fy - 4, 28, 9), border_radius=2)
            surface.blit(frag_surf, (int(x0 - 30), int(gy - 12)))


def _draw_mechanical_gate(
    surface: pygame.Surface,
    cam_off: Tuple[float, float],
    t_s: float,
    charge_levels: Dict[str, float],
) -> Tuple[float, float]:
    """Render colossal mechanical_gate.svg, pulsing lock sockets, and 30.0s split-open breach."""
    ox, oy = cam_off
    gx = int(GATE_WORLD_X - ox)
    gy = int(GROUND_Y - GATE_H - oy + 16)
    center_world = (GATE_WORLD_X + GATE_W * 0.5, GROUND_Y - GATE_H * 0.45)

    gate_surf = get_svg_surface("mechanical_gate", GATE_W, GATE_H)
    open_u = 0.0
    if t_s >= 30.05:
        open_u = ease_in_out(_clamp01((t_s - 30.05) / 2.1))

    # Golden summit breach glow behind doors when opening
    if open_u > 0.01:
        gap_w = int(open_u * 380)
        portal_rect = pygame.Rect(gx + GATE_W // 2 - gap_w // 2, gy + 54, max(8, gap_w), GATE_H - 68)
        glow_surf = pygame.Surface((GATE_W + 180, GATE_H + 80), pygame.SRCALPHA)
        g_cx = glow_surf.get_width() // 2
        g_cy = glow_surf.get_height() // 2 + 20
        for rad, a in ((270, int(90 * open_u)), (185, int(155 * open_u)), (110, int(235 * open_u))):
            pygame.draw.ellipse(glow_surf, (255, 228, 125, a), (g_cx - rad, g_cy - rad, rad * 2, rad * 2))
        surface.blit(glow_surf, (gx - 90, gy - 40))
        pygame.draw.rect(surface, (255, 246, 200), portal_rect, border_radius=12)

    if open_u <= 0.005:
        surface.blit(gate_surf, (gx, gy))
    else:
        # Split gate blast doors left/right along central seal while keeping outer arch frame feel
        half_w = GATE_W // 2
        slide = int(open_u * 215)
        left_half = gate_surf.subsurface((0, 0, half_w, GATE_H))
        right_half = gate_surf.subsurface((half_w, 0, GATE_W - half_w, GATE_H))
        surface.blit(left_half, (gx - slide, gy))
        surface.blit(right_half, (gx + half_w + slide, gy))

    # Pulsing glow rings on all 8 lock sockets
    for cid, (nx, ny) in GATE_SOCKETS.items():
        lvl = charge_levels.get(cid, 0.0)
        if lvl > 0.02 or t_s >= 12.5:
            sx = int(gx + nx * GATE_W - (int(open_u * 215) if nx < 0.5 else -int(open_u * 215)))
            sy = int(gy + ny * GATE_H)
            spec = get_character_spec(cid)
            pulse = 0.45 + 0.55 * abs(math.sin(t_s * 5.0 + nx * 10.0))
            base_a = int((70 + 180 * lvl) * pulse)
            rad = int(11 + 13 * lvl)
            ring_s = pygame.Surface((rad * 2 + 8, rad * 2 + 8), pygame.SRCALPHA)
            pygame.draw.circle(ring_s, (*spec.glow_color, min(255, base_a)), (rad + 4, rad + 4), rad)
            pygame.draw.circle(ring_s, (255, 255, 255, min(255, int(190 * lvl + 50))), (rad + 4, rad + 4), max(3, rad // 2))
            surface.blit(ring_s, (sx - rad - 4, sy - rad - 4))

    return center_world


def _draw_energy_beam(
    surface: pygame.Surface,
    p0: Tuple[float, float],
    p1: Tuple[float, float],
    color: Tuple[int, int, int],
    intensity: float,
    t_s: float,
) -> None:
    """Draw a glowing multi-layered anime energy beam from hero to gate lock."""
    if intensity <= 0.02:
        return
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    dist = math.hypot(dx, dy) + 1e-4
    nx, ny = -dy / dist, dx / dist

    pts = []
    segs = 14
    for i in range(segs + 1):
        u = i / segs
        wobble = math.sin(u * 12.0 - t_s * 24.0) * (6.0 * intensity) * math.sin(u * math.pi)
        pts.append((int(p0[0] + dx * u + nx * wobble), int(p0[1] + dy * u + ny * wobble)))

    beam_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    pygame.draw.lines(beam_surf, (*color, int(125 * intensity)), False, pts, max(6, int(22 * intensity)))
    pygame.draw.lines(beam_surf, (*color, int(220 * intensity)), False, pts, max(3, int(11 * intensity)))
    pygame.draw.lines(beam_surf, (255, 252, 240, int(245 * intensity)), False, pts, max(2, int(4 * intensity)))
    surface.blit(beam_surf, (0, 0))


def build_renderer():
    bg = BackgroundRenderer(seed=707)
    cam = Camera2D(x=740.0, y=HEIGHT * 0.52, zoom=1.0)
    vfx = VFXManager(seed=777)
    trails = CharacterTrailBuffer(max_len=8)
    lipsync = LipSyncEngine()
    vfx.enable_binary_rain(count=42, color=(255, 168, 72))

    prev_t = -1.0

    def render_frame(frame_idx: int, t_s: float, surface: pygame.Surface) -> None:
        nonlocal prev_t
        raw_dt = (1.0 / FPS) if prev_t < 0 else max(1e-4, t_s - prev_t)
        prev_t = t_s

        # --- 1. Camera choreography & frame-exact VFX triggers ---
        if t_s < 8.0:
            # S07.1: Narrow cliff tracking shot
            cam_x = _lerp(720.0, 1610.0, _clamp01(t_s / 7.2))
            cam_y = HEIGHT * 0.51
            zoom = 1.04 if t_s < 5.0 else _lerp(1.04, 1.09, (t_s - 5.0) / 3.0)
            cam.pan_to(cam_x, cam_y, zoom=zoom)
        elif t_s < 12.2:
            # S07.2a: Dramatic tilt down over chasm during JS fall & Rust rescue
            u = _clamp01((t_s - 8.0) / 1.4)
            cam.pan_to(_lerp(1640.0, 1785.0, u), _lerp(HEIGHT * 0.51, GROUND_Y - 120.0, u), zoom=1.20)
        elif t_s < 14.5:
            # S07.2b: Pan right & pull wide to reveal colossal sealed mechanical_gate
            u = ease_in_out((t_s - 12.2) / 2.3)
            cam.pan_to(_lerp(1785.0, 2610.0, u), _lerp(GROUND_Y - 120.0, HEIGHT * 0.48, u), zoom=_lerp(1.20, 1.0, u))
        elif t_s < 25.0:
            # S07.3: Medium group shot during reluctant truce dialogue
            if t_s < 19.3:
                cam.pan_to(2520.0, HEIGHT * 0.55, zoom=1.16)
            elif t_s < 22.6:
                cam.pan_to(2580.0, HEIGHT * 0.55, zoom=1.20)
            else:
                cam.pan_to(2540.0, HEIGHT * 0.54, zoom=1.14)
        else:
            # S07.4: Wide shot for 8-color energy surge -> gate blasts open
            if t_s < 30.0:
                cam.pan_to(2625.0, HEIGHT * 0.49, zoom=1.0)
            else:
                u = ease_in_out((t_s - 30.0) / 4.5)
                cam.pan_to(_lerp(2625.0, 2900.0, u), HEIGHT * 0.49, zoom=_lerp(1.0, 1.12, u))

        # Triggered VFX beats
        if frame_idx == 46:  # t=1.53s: C++ elbows past Python
            cam.add_trauma(0.42)
            vfx.emit_sparks(820.0, GROUND_Y - 115.0, count=22, color=(80, 185, 255), speed=520.0)
            vfx.emit_dust(810.0, GROUND_Y, count=10, dir_x=-1.0)
        elif frame_idx == 108:  # t=3.60s: Java parries Go's speed dash
            cam.trigger_impact_frame(frames=1, invert=False)
            cam.add_trauma(0.62)
            vfx.emit_shockwave(1170.0, GROUND_Y - 108.0, color=(255, 165, 60), max_radius=170.0, life=0.28)
            vfx.emit_sparks(1170.0, GROUND_Y - 108.0, count=36, color=(120, 235, 255), speed=680.0)
            vfx.emit_sparks(1170.0, GROUND_Y - 108.0, count=20, color=(255, 140, 50), speed=560.0)
        elif frame_idx == 223:  # t=7.43s: JS bridge collapses!
            cam.add_trauma(0.48)
            vfx.emit_explosion(1700.0, GROUND_Y - 10.0, color=(255, 220, 45), scale=0.9)
        elif frame_idx == 282:  # t=9.40s: Rust dives and catches JS!
            cam.add_trauma(0.45)
            vfx.emit_dust(1865.0, GROUND_Y, count=14, color=(155, 165, 185), dir_x=-1.0)
            vfx.emit_sparks(1785.0, GROUND_Y + 75.0, count=24, color=(255, 150, 60), speed=450.0)
            vfx.emit_shockwave(1785.0, GROUND_Y + 75.0, color=(255, 140, 60), max_radius=120.0, life=0.26)
        elif frame_idx == 592:  # t=19.73s: C++ flares gauntlets during truce line
            vfx.emit_sparks(2605.0, GROUND_Y - 100.0, count=20, color=(65, 180, 255), speed=380.0)
            vfx.emit_shockwave(2605.0, GROUND_Y - 100.0, color=(65, 180, 255), max_radius=110.0, life=0.24)
        elif 820 <= frame_idx < 900 and frame_idx % 4 == 0:  # 8-color energy surge buildup
            cam.add_trauma(0.14)
            vfx.emit_sparks(GATE_WORLD_X + GATE_W * 0.5, GROUND_Y - GATE_H * 0.45, count=14, color=(255, 225, 110), speed=640.0)
            vfx.emit_speed_lines(count=12, color=(255, 235, 160), radial=True, center=(1260.0, 480.0), life=0.18)
        elif frame_idx == 900:  # t=30.0s: Gate breach B&W IMPACT FRAME!
            cam.trigger_impact_frame(frames=3, invert=False)
            cam.add_trauma(0.95)
            cam.trigger_flash((255, 244, 200), alpha=0.88, decay=3.2)
            gx_c = GATE_WORLD_X + GATE_W * 0.5
            gy_c = GROUND_Y - GATE_H * 0.45
            vfx.emit_explosion(gx_c, gy_c, color=(255, 210, 80), scale=2.1)
            vfx.emit_shockwave(gx_c, gy_c, color=(120, 230, 255), max_radius=340.0, life=0.45, thickness=11.0)
            vfx.emit_speed_lines(count=36, color=(255, 245, 200), radial=True, center=(1260.0, 480.0), life=0.28)

        # Ambient JS electricity crackles
        if frame_idx % 8 == 0 and t_s < 30.0:
            vfx.emit_lightning(1670.0 if t_s < 8.0 else 2355.0, GROUND_Y - 140.0, 1710.0 if t_s < 8.0 else 2390.0, GROUND_Y - 70.0, color=(255, 225, 45), thickness=1.8, branches=1, life=0.12)

        scaled_dt = cam.update(raw_dt, stiffness=7.5)
        vfx.update(scaled_dt)
        cam_off = cam.get_world_offset()

        # --- 2. Background & world terrain ---
        bg.render(surface, theme="narrow_cliff", time_s=t_s, camera_x=cam_off[0])
        vfx.render_background_fx(surface)
        _draw_cliff_terrain(surface, cam_off, t_s)
        _draw_js_temp_bridge(surface, cam_off, t_s)

        # Charge levels per character during S07.4
        order = ("c", "python", "csharp", "rust", "java", "cpp", "javascript", "go")
        charge_levels: Dict[str, float] = {}
        for idx, cid in enumerate(order):
            if 25.0 <= t_s < 30.2:
                start_t = 25.15 + idx * 0.22
                charge_levels[cid] = _clamp01((t_s - start_t) / 0.55)
            else:
                charge_levels[cid] = 0.0

        gate_center_world = _draw_mechanical_gate(surface, cam_off, t_s, charge_levels)

        # --- 3. Solve character poses & positions ---
        char_states: List[Tuple[str, float, float, int, PoseState, float]] = []

        if t_s < 8.0:
            # S07.1: Narrow cliff crossing & betrayals
            # C++ elbows past Python (0.0..2.7s), then dashes right
            if t_s < 1.3:
                py_x = _lerp(560.0, 815.0, t_s / 1.3)
                py_pose = get_pose("run", (t_s * 2.2) % 1.0, "python")
            elif t_s < 2.2:
                u = (t_s - 1.3) / 0.9
                py_x = _lerp(815.0, 770.0, math.sin(u * math.pi) * 0.6)
                py_pose = get_pose("dodge", u, "python")
                py_pose.eye_expr = "shocked" if u < 0.5 else "angry"
            else:
                u = _clamp01((t_s - 2.2) / 4.8)
                py_x = _lerp(815.0, 2140.0, u)
                py_pose = get_pose("run" if u < 0.98 else "idle", (t_s * 2.3) % 1.0, "python")

            if t_s < 1.25:
                cpp_x = _lerp(340.0, 760.0, t_s / 1.25)
                cpp_pose = get_pose("run", (t_s * 2.4) % 1.0, "cpp")
            elif t_s < 1.9:
                u = (t_s - 1.25) / 0.65
                cpp_x = _lerp(760.0, 960.0, u)
                cpp_pose = get_pose("punch", u, "cpp", intensity=1.1)
            else:
                u = _clamp01((t_s - 1.9) / 5.1)
                cpp_x = _lerp(960.0, 2240.0, u)
                cpp_pose = get_pose("run" if u < 0.98 else "idle", (t_s * 2.3) % 1.0, "cpp")

            # Go sprints at t=2.4..3.6, parried by Java at x=1140, then crosses bridge at t=5.9..7.1
            if t_s < 2.4:
                go_x = _lerp(240.0, 560.0, t_s / 2.4)
                go_pose = get_pose("run", (t_s * 2.4) % 1.0, "go")
            elif t_s < 3.6:
                u = (t_s - 2.4) / 1.2
                go_x = _lerp(560.0, 1125.0, ease_in_out(u))
                go_pose = get_pose("sprint_boost", (t_s * 3.2) % 1.0, "go")
            elif t_s < 4.5:
                u = (t_s - 3.6) / 0.9
                go_x = _lerp(1125.0, 1020.0, math.sin(u * math.pi * 0.7))
                go_pose = get_pose("dodge", u, "go")
                go_pose.eye_expr = "shocked"
            else:
                u = _clamp01((t_s - 4.5) / 2.8)
                go_x = _lerp(1035.0, 2320.0, u)
                go_pose = get_pose("sprint_boost" if u < 0.9 else "idle", (t_s * 3.0) % 1.0, "go")

            # Java moves forward and parries Go at t=3.2..4.2
            if t_s < 3.15:
                java_x = _lerp(720.0, 1185.0, t_s / 3.15)
                java_f = 1
                java_pose = get_pose("run", (t_s * 2.0) % 1.0, "java")
            elif t_s < 4.25:
                u = (t_s - 3.15) / 1.1
                java_x = 1185.0
                java_f = -1
                java_pose = get_pose("sword_slash", u, "java", intensity=1.1)
            else:
                u = _clamp01((t_s - 4.25) / 3.1)
                java_x = _lerp(1185.0, 2190.0, u)
                java_f = 1
                java_pose = get_pose("run" if u < 0.95 else "idle", (t_s * 2.1) % 1.0, "java")

            # C & C# & Rust steadily cross onto/near the ledge
            c_x = _lerp(280.0, 1980.0, _clamp01((t_s - 0.5) / 6.7))
            c_pose = get_pose("walk" if t_s < 7.2 else "idle", (t_s * 1.4) % 1.0, "c")

            cs_x = _lerp(420.0, 2060.0, _clamp01((t_s - 0.3) / 6.7))
            cs_pose = get_pose("run" if t_s < 7.0 else "idle", (t_s * 2.1) % 1.0, "csharp")

            rust_x = _lerp(180.0, 1465.0, _clamp01(t_s / 7.1))
            rust_pose = get_pose("run" if t_s < 7.1 else "idle", (t_s * 1.9) % 1.0, "rust")
            rust_f = 1

            # JS sprints to edge, creates bridge at 5.2s, walks onto middle at 6.3s, falls at 7.45s
            if t_s < 5.2:
                js_x = _lerp(480.0, 1490.0, _clamp01(t_s / 5.1))
                js_y = float(GROUND_Y)
                js_pose = get_pose("run", (t_s * 2.5) % 1.0, "javascript")
            elif t_s < 6.0:
                js_x = 1490.0
                js_y = float(GROUND_Y)
                js_pose = get_pose("punch", (t_s - 5.2) / 0.8, "javascript")
            elif t_s < 7.45:
                js_x = _lerp(1490.0, 1705.0, _clamp01((t_s - 6.0) / 1.1))
                js_y = float(GROUND_Y)
                js_pose = get_pose("celebrate" if t_s > 6.9 else "walk", (t_s * 2.0) % 1.0, "javascript")
                if t_s > 7.1:
                    js_pose.eye_expr = "shocked"
            else:
                u = (t_s - 7.45) / 0.55
                js_x = _lerp(1705.0, 1735.0, u)
                js_y = GROUND_Y + 95.0 * (u ** 1.6)
                js_pose = get_pose("fall", (t_s * 2.2) % 1.0, "javascript")

            char_states = [
                ("c", c_x, float(GROUND_Y), 1, c_pose, 0.97),
                ("rust", rust_x, float(GROUND_Y), rust_f, rust_pose, 1.04),
                ("csharp", cs_x, float(GROUND_Y), 1, cs_pose, 1.02),
                ("python", py_x, float(GROUND_Y), 1, py_pose, 1.02),
                ("cpp", cpp_x, float(GROUND_Y), 1, cpp_pose, 1.06),
                ("java", java_x, float(GROUND_Y), java_f, java_pose, 1.04),
                ("go", go_x, float(GROUND_Y), 1, go_pose, 1.0),
                ("javascript", js_x, js_y, 1, js_pose, 1.0),
            ]

        elif t_s < 14.5:
            # S07.2: JS falls, Rust dives & catches him, group reaches mechanical gate
            if t_s < 9.4:
                u = (t_s - 8.0) / 1.4
                js_x = _lerp(1735.0, 1812.0, u)
                js_y = _lerp(GROUND_Y + 55.0, GROUND_Y + 125.0, ease_in_out(u))
                js_pose = get_pose("fall", (t_s * 2.6) % 1.0, "javascript")
            elif t_s < 11.2:
                u = ease_in_out((t_s - 9.4) / 1.8)
                js_x = _lerp(1812.0, 1965.0, u)
                js_y = _lerp(GROUND_Y + 125.0, float(GROUND_Y), u) - math.sin(u * math.pi) * 65.0
                js_pose = get_pose("fall" if u < 0.72 else "land", min(1.0, u * 1.1), "javascript")
            elif t_s < 12.2:
                js_x = 1965.0
                js_y = float(GROUND_Y)
                js_pose = get_pose("land", 0.5 + 0.5 * ((t_s - 11.2) / 1.0), "javascript")
            else:
                u = _clamp01((t_s - 12.2) / 2.2)
                js_x = _lerp(1965.0, 2350.0, u)
                js_y = float(GROUND_Y)
                js_pose = get_pose("run" if u < 0.92 else "idle", (t_s * 2.1) % 1.0, "javascript")

            # Rust leaps across chasm edge to right lip (8.0..8.6), dives & catches (8.6..11.0), then jogs to gate
            if t_s < 8.65:
                u = (t_s - 8.0) / 0.65
                rust_x = _lerp(1465.0, 1895.0, u)
                rust_y = float(GROUND_Y) - math.sin(u * math.pi) * 95.0
                rust_f = 1 if u < 0.85 else -1
                rust_pose = get_pose("jump", 0.35 + u * 0.55, "rust")
            elif t_s < 11.1:
                rust_x = 1892.0
                rust_y = float(GROUND_Y)
                rust_f = -1
                # Custom prone rescue / brace pose reaching over cliff lip
                reach_u = _clamp01((t_s - 8.65) / 0.75)
                pull_u = _clamp01((t_s - 9.4) / 1.4)
                rust_pose = PoseState(
                    pelvis_offset_y=_lerp(22.0, 14.0, pull_u),
                    torso_angle=_lerp(42.0, 18.0, pull_u),
                    head_angle=-12.0,
                    r_shoulder_angle=_lerp(110.0, 62.0, pull_u) * reach_u,
                    r_elbow_angle=16.0,
                    l_shoulder_angle=44.0,
                    l_elbow_angle=72.0,
                    r_hip_angle=34.0,
                    r_knee_angle=-62.0,
                    l_hip_angle=-32.0,
                    l_knee_angle=-36.0,
                    eye_expr="determined",
                    brow_angle=-14.0,
                    shield_active=True,
                )
            else:
                u = _clamp01((t_s - 11.1) / 3.2)
                rust_x = _lerp(1892.0, 2255.0, u)
                rust_y = float(GROUND_Y)
                rust_f = 1
                rust_pose = get_pose("run" if u < 0.92 else "idle", (t_s * 1.9) % 1.0, "rust")

            # Other 6 heroes arrive and gather before mechanical_gate (x=2160..2820)
            targets = [
                ("c", 1980.0, 2160.0, "walk", 0.97),
                ("csharp", 2060.0, 2450.0, "run", 1.02),
                ("python", 2140.0, 2555.0, "run", 1.02),
                ("java", 2190.0, 2665.0, "run", 1.04),
                ("cpp", 2240.0, 2765.0, "run", 1.06),
                ("go", 2320.0, 2860.0, "run", 1.0),
            ]
            u_g = _clamp01((t_s - 11.6) / 2.7)
            for cid, x0, x1, act, sc in targets:
                cx = _lerp(x0, x1, u_g)
                pose = get_pose(act if u_g < 0.94 else "idle", (t_s * 1.8) % 1.0, cid)
                char_states.append((cid, cx, float(GROUND_Y), 1, pose, sc))
            char_states.append(("rust", rust_x, rust_y, rust_f, rust_pose, 1.04))
            char_states.append(("javascript", js_x, js_y, 1, js_pose, 1.0))

        elif t_s < 25.0:
            # S07.3: Truce dialogue before the gate
            lineup = [
                ("c", 2160.0, 1, 0.97),
                ("rust", 2255.0, 1, 1.04),
                ("javascript", 2350.0, 1, 1.0),
                ("csharp", 2450.0, 1, 1.02),
                ("python", 2555.0, 1, 1.02),
                ("java", 2665.0, -1 if 19.3 <= t_s <= 23.8 else 1, 1.04),
                ("cpp", 2765.0, -1 if 19.2 <= t_s <= 24.0 else 1, 1.06),
                ("go", 2860.0, -1 if 19.4 <= t_s <= 23.8 else 1, 1.0),
            ]
            py_sample = lipsync.sample("python", t_s, scene_id=SCENE_ID)
            cpp_sample = lipsync.sample("cpp", t_s, scene_id=SCENE_ID)

            for cid, cx, facing, sc in lineup:
                if cid == "python" and py_sample.is_speaking:
                    pose = get_pose("talk", (t_s * 1.4) % 1.0, cid)
                    pose.mouth_open = py_sample.mouth_open
                    pose.mouth_shape = py_sample.mouth_shape
                    if t_s >= 22.8:
                        pose.eye_expr = "smug"
                elif cid == "cpp" and cpp_sample.is_speaking:
                    pose = get_pose("talk", (t_s * 1.5) % 1.0, cid)
                    pose.mouth_open = cpp_sample.mouth_open
                    pose.mouth_shape = cpp_sample.mouth_shape
                    pose.eye_expr = "angry"
                    pose.brow_angle = -16.0
                elif cid == "cpp" and 22.3 <= t_s < 24.5:
                    pose = get_pose("idle", t_s % 1.0, cid)
                    pose.eye_expr = "angry"
                    pose.mouth_shape = "grit"
                elif cid == "javascript" and t_s < 16.0:
                    pose = get_pose("idle", t_s % 1.0, cid)
                    pose.eye_expr = "happy"
                else:
                    pose = get_pose("idle", (t_s * 0.8 + cx * 0.002) % 1.0, cid)
                char_states.append((cid, cx, float(GROUND_Y), facing, pose, sc))

        else:
            # S07.4: 8-color combined energy surge (25.0..30.0) -> Gate blasts open & dash through (30.0..35.0)
            surge_positions = [
                ("c", 2130.0, 0.97),
                ("rust", 2235.0, 1.04),
                ("javascript", 2340.0, 1.0),
                ("csharp", 2445.0, 1.02),
                ("python", 2550.0, 1.02),
                ("java", 2655.0, 1.04),
                ("cpp", 2755.0, 1.06),
                ("go", 2855.0, 1.0),
            ]
            for idx, (cid, sx, sc) in enumerate(surge_positions):
                if t_s < 30.2:
                    lvl = charge_levels.get(cid, 0.0)
                    if lvl > 0.05:
                        # Channeling power stance aiming right/up toward the gate
                        base = get_pose("punch" if cid in ("cpp", "javascript", "go") else "sword_slash", 0.48, cid)
                        if cid == "rust":
                            base = get_pose("shield_bash", 0.45, cid)
                        elif cid == "c":
                            base = get_pose("talk", 0.25, cid)
                            base.r_shoulder_angle = 112.0
                            base.r_elbow_angle = 12.0
                            base.weapon_angle_offset = -25.0
                        base.eye_expr = "angry" if lvl > 0.6 else "determined"
                        base.mouth_shape = "wide" if lvl > 0.7 else "grit"
                        base.mouth_open = 0.5 * lvl
                        pose = base
                    else:
                        pose = get_pose("idle", t_s % 1.0, cid)
                    cx = sx
                else:
                    # Gate is open! Heroes dash/sprint forward through the golden breach!
                    u = _clamp01((t_s - 30.6 - idx * 0.08) / 3.8)
                    cx = _lerp(sx, GATE_WORLD_X + 350.0 + idx * 14.0, ease_in_out(u))
                    act = "sprint_boost" if cid == "go" else ("run" if u > 0.05 else "celebrate")
                    pose = get_pose(act, (t_s * 2.5 + idx * 0.2) % 1.0, cid)
                    pose.eye_expr = "determined"
                char_states.append((cid, cx, float(GROUND_Y), 1, pose, sc))

        # --- 4. Solve skeletons & render characters ---
        solved_map: Dict[str, SolvedSkeleton] = {}
        for cid, wx, wy, facing, pose, sc in char_states:
            skel = solve_skeleton(cid, pose, wx, wy, facing=facing, scale=sc, time_s=t_s)
            solved_map[cid] = skel

        # Draw 8-color converging energy beams during S07.4 behind/into gate
        if 25.0 <= t_s < 30.2:
            for cid, skel in solved_map.items():
                lvl = charge_levels.get(cid, 0.0)
                if lvl > 0.04:
                    spec = get_character_spec(cid)
                    nx, ny = GATE_SOCKETS[cid]
                    sock_wx = GATE_WORLD_X + nx * GATE_W
                    sock_wy = GROUND_Y - GATE_H + 16 + ny * GATE_H
                    p0 = (skel.weapon_anchor.x - cam_off[0], skel.weapon_anchor.y - cam_off[1])
                    if cid == "rust":
                        p0 = (skel.offhand_anchor.x - cam_off[0], skel.offhand_anchor.y - cam_off[1])
                    elif cid == "javascript":
                        p0 = (skel.r_hand[0] - cam_off[0], skel.r_hand[1] - cam_off[1])
                    p1 = (sock_wx - cam_off[0], sock_wy - cam_off[1])
                    p_core = (gate_center_world[0] - cam_off[0], gate_center_world[1] - cam_off[1])
                    _draw_energy_beam(surface, p0, p1, spec.glow_color, lvl, t_s)
                    if lvl > 0.45:
                        _draw_energy_beam(surface, p1, p_core, spec.glow_color, lvl * 0.85, t_s)

        for cid, _, _, _, _, _ in char_states:
            skel = solved_map[cid]
            render_character(
                surface,
                skel,
                camera_offset=cam_off,
                time_s=t_s,
                trail_buffer=trails if cid in ("go", "cpp", "javascript") else None,
                char_key=cid,
            )

        # --- 5. Foreground VFX + Bloom + Camera ---
        vfx.render(surface, camera_offset=cam_off)
        apply_bloom(surface, threshold=168, intensity=0.58, blur_sigma=7.5)
        cam.apply_to_frame(surface)

        # --- 6. Screen-space Lip-synced Speech Callouts ---
        for role, sample in lipsync.active_scene_lines(SCENE_ID, t_s):
            if role in solved_map:
                hx, hy = cam.world_to_screen(*solved_map[role].head)
                off = (-40.0, -82.0) if role == "python" else (30.0, -82.0)
                draw_speech_callout(
                    surface,
                    (hx, hy),
                    sample.callout_text,
                    speaker=role,
                    speaker_label=sample.speaker_label,
                    progress=sample.line_progress,
                    offset=off,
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

    # Keyframes: Java parry (108), Rust catches JS (282), Python truce callout (505), 8-beam surge (870), Gate breach impact (900), Open gate dash (960)
    keyframes = [108, 282, 505, 870, 900, 960]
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
