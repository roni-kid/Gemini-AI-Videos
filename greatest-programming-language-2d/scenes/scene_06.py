"""Scene 06: AI Storm (900 frames = 30.0s @ 30fps, 1920x1080).

Choreography:
- 0.0-7.0s (S06.1): Violet storm vortex opens; hostile ai_drone.svg swarm pours down firing red laser
  volleys. C++ uppercuts drone clusters; C# deploys purple holo-shield + csharp_blade.svg slashes;
  Java deflects laser bolts with java_sword.svg.
- 7.0-13.0s (S06.2): Python deploys 6 friendly python_drone.svg units weaving blue-gold intercept grids
  with HUD lock reticles and delivers S06_L01.
- 13.0-18.4s (S06.3): Snap pan to JS; JS fires yellow lightning arcs into a dense drone cluster,
  flipping their visors yellow ('HACKED') so they follow JS; delivers S06_L02.
- 18.0-30.0s (S06.4): All-out climax battle! Drone dogfights, combined energy beams, 3 high-contrast
  B&W impact frames (frames 600, 705, 810), heavy explosions, trauma shake, clearing the storm plateau.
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
    draw_speech_callout,
    get_pose,
    render_character,
    render_scene,
    solve_skeleton,
)
from engine.skeleton import ease_in_out, ease_out_back
from engine.svg_cache import get_svg_surface

SCENE_ID = "scene_06"
TOTAL_FRAMES = 900
DURATION_S = 30.0

_HUD_FONT_CACHE: Dict[int, pygame.font.Font] = {}


def _get_font(size: int) -> pygame.font.Font:
    f = _HUD_FONT_CACHE.get(size)
    if f is None:
        f = pygame.font.SysFont("Consolas", size, bold=True)
        _HUD_FONT_CACHE[size] = f
    return f


def _clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _draw_vortex(surface: pygame.Surface, cx: float, cy: float, ox: float, oy: float, t_s: float, strength: float) -> None:
    """Draw swirling violet AI Storm sky portal pouring drones."""
    if strength <= 0.02:
        return
    sx, sy = int(cx - ox), int(cy - oy)
    for ring_i in range(4):
        rx = int((140 + ring_i * 78) * strength)
        ry = int((38 + ring_i * 18) * strength)
        if rx < 12 or ry < 6:
            continue
        col = (195, 75, 255) if ring_i % 2 == 0 else (255, 65, 110)
        pygame.draw.ellipse(surface, col, (sx - rx, sy - ry, rx * 2, ry * 2), 3)


def _draw_ai_drone(
    surface: pygame.Surface,
    wx: float,
    wy: float,
    size: int,
    ox: float,
    oy: float,
    hacked: bool = False,
    flip_x: bool = False,
    show_tag: bool = False,
) -> None:
    """Draw hostile crimson ai_drone.svg or JS-hacked bright yellow visor drone."""
    sx, sy = int(wx - ox), int(wy - oy)
    if sx < -size or sx > WIDTH + size or sy < -size or sy > HEIGHT + size:
        return
    tint = (255, 223, 35, 185) if hacked else None
    drone = get_svg_surface("ai_drone", size, size, tint=tint, flip_x=flip_x)
    surface.blit(drone, drone.get_rect(center=(sx, sy)))

    if hacked:
        # Flip cyclops visor clearly to bright glowing yellow + optional HACKED tag
        vr = max(4, int(size * 0.11))
        pygame.draw.circle(surface, (255, 232, 48), (sx, sy), vr)
        pygame.draw.circle(surface, (255, 255, 230), (sx, sy), max(2, vr // 2))
        if show_tag:
            f = _get_font(14)
            tag = f.render("HACKED", True, (255, 235, 70))
            pygame.draw.rect(surface, (20, 18, 6), (sx - tag.get_width() // 2 - 4, sy - size // 2 - 16, tag.get_width() + 8, 17), border_radius=3)
            surface.blit(tag, (sx - tag.get_width() // 2, sy - size // 2 - 15))


def _draw_python_drone(
    surface: pygame.Surface,
    wx: float,
    wy: float,
    size: int,
    ox: float,
    oy: float,
    lock_target: Tuple[float, float] | None = None,
) -> None:
    """Draw friendly blue-gold python_drone.svg and optional HUD lock-on reticle."""
    sx, sy = int(wx - ox), int(wy - oy)
    if sx < -size or sx > WIDTH + size or sy < -size or sy > HEIGHT + size:
        return
    drone = get_svg_surface("python_drone", size, size)
    surface.blit(drone, drone.get_rect(center=(sx, sy)))

    if lock_target is not None:
        tx, ty = int(lock_target[0] - ox), int(lock_target[1] - oy)
        if -80 < tx < WIDTH + 80 and -80 < ty < HEIGHT + 80:
            # Intercept targeting line + cyan/yellow lock reticle
            pygame.draw.line(surface, (55, 195, 255), (sx, sy), (tx, ty), 2)
            pygame.draw.circle(surface, (255, 212, 59), (tx, ty), 24, 2)
            pygame.draw.line(surface, (255, 212, 59), (tx - 30, ty), (tx - 16, ty), 2)
            pygame.draw.line(surface, (255, 212, 59), (tx + 16, ty), (tx + 30, ty), 2)
            pygame.draw.line(surface, (255, 212, 59), (tx, ty - 30), (tx, ty - 16), 2)
            pygame.draw.line(surface, (255, 212, 59), (tx, ty + 16), (tx, ty + 30), 2)


def _draw_laser_beam(
    surface: pygame.Surface,
    p0: Tuple[float, float],
    p1: Tuple[float, float],
    ox: float,
    oy: float,
    color: Tuple[int, int, int] = (255, 55, 75),
    width: int = 5,
) -> None:
    x0, y0 = int(p0[0] - ox), int(p0[1] - oy)
    x1, y1 = int(p1[0] - ox), int(p1[1] - oy)
    pygame.draw.line(surface, color, (x0, y0), (x1, y1), width + 4)
    pygame.draw.line(surface, (255, 245, 245), (x0, y0), (x1, y1), max(1, width // 2))


def _draw_csharp_holo_shield(
    surface: pygame.Surface,
    wx: float,
    wy: float,
    ox: float,
    oy: float,
    t_s: float,
    radius: float = 115.0,
) -> None:
    """Draw C#'s purple hexagonal holographic defense shield."""
    sx, sy = int(wx - ox), int(wy - oy)
    sh_surf = pygame.Surface((int(radius * 2 + 16), int(radius * 2 + 16)), pygame.SRCALPHA)
    cx = cy = int(radius + 8)
    pts = []
    for i in range(6):
        a = math.radians(60 * i + 30)
        pts.append((cx + int(math.cos(a) * radius * 0.65), cy + int(math.sin(a) * radius)))
    pygame.draw.polygon(sh_surf, (168, 78, 232, 65), pts)
    pygame.draw.polygon(sh_surf, (220, 150, 255, 230), pts, 4)
    pulse = 0.72 + 0.12 * math.sin(t_s * 12.0)
    inner = [(cx + int((px - cx) * pulse), cy + int((py - cy) * pulse)) for px, py in pts]
    pygame.draw.polygon(sh_surf, (235, 195, 255, 150), inner, 2)
    surface.blit(sh_surf, (sx - cx, sy - cy))


def build_scene_06_renderer():
    bg = BackgroundRenderer(seed=606)
    cam = Camera2D(x=WIDTH * 0.5, y=HEIGHT * 0.5, zoom=1.0)
    vfx = VFXManager(seed=606)
    trails = CharacterTrailBuffer(max_len=8)
    lipsync = LipSyncEngine()
    vfx.enable_binary_rain(count=60, color=(215, 90, 255))

    ground_y = 830.0
    prev_t = -1.0
    fired_events = set()

    def once(tag: str) -> bool:
        if tag in fired_events:
            return False
        fired_events.add(tag)
        return True

    # Pre-seeded swarm of hostile drones in sky & battle zones
    rng = random.Random(606)
    bg_swarm = [
        (rng.uniform(120.0, 2150.0), rng.uniform(70.0, 390.0), rng.choice((34, 42, 52)), rng.uniform(0, math.tau))
        for _ in range(28)
    ]

    def render_frame(frame_idx: int, t_s: float, surface: pygame.Surface) -> None:
        nonlocal prev_t
        raw_dt = (1.0 / FPS) if prev_t < 0 else max(1e-4, t_s - prev_t)
        prev_t = t_s

        # -----------------------------------------------------------------
        # 1. Camera & Audio-Synced Action Beats + 3 B&W Impact Frames
        # -----------------------------------------------------------------
        if t_s < 7.0:
            # S06.1: Vortex opens -> C++ uppercuts drones -> C# holo-shield + blade -> Java deflects
            if t_s < 2.2:
                cam.pan_to(960.0, _lerp(360.0, 520.0, _clamp01(t_s / 2.2)), zoom=0.96)
            elif t_s < 4.7:
                cam.pan_to(720.0, 515.0, zoom=1.18)
            else:
                cam.pan_to(1220.0, 535.0, zoom=1.16)

            if t_s >= 0.2 and once("sky_split"):
                cam.add_trauma(0.55)
                cam.trigger_flash((200, 110, 255), alpha=0.5, decay=4.5)
                vfx.emit_lightning(960.0, 40.0, 740.0, 460.0, color=(210, 110, 255), thickness=4.5, branches=3, life=0.22)
                vfx.emit_lightning(960.0, 40.0, 1220.0, 420.0, color=(255, 85, 165), thickness=4.0, branches=2, life=0.22)
            if t_s >= 3.2 and once("laser_1"):
                vfx.emit_sparks(1260.0, 690.0, count=20, color=(255, 85, 85), speed=520.0)
            if t_s >= 3.8 and once("cpp_uppercut"):
                cam.add_trauma(0.65)
                vfx.emit_explosion(760.0, 480.0, color=(45, 165, 255), scale=1.45)
                vfx.emit_speed_lines(count=22, color=(150, 225, 255), radial=True, center=(760.0, 480.0), life=0.2)
            if t_s >= 4.4 and once("drone_boom_1"):
                cam.add_trauma(0.5)
                vfx.emit_explosion(850.0, 420.0, color=(255, 140, 55), scale=1.25)
            if t_s >= 5.4 and once("cs_java_slash"):
                vfx.emit_sparks(1210.0, 620.0, count=26, color=(210, 125, 255), speed=560.0)
                vfx.emit_shockwave(1210.0, 620.0, color=(195, 110, 255), max_radius=150.0, life=0.28)
                vfx.emit_sparks(1440.0, 670.0, count=22, color=(255, 155, 65), speed=540.0)
            if t_s >= 6.5 and once("laser_2"):
                vfx.emit_sparks(1130.0, 690.0, count=18, color=(235, 175, 255), speed=460.0)

        elif t_s < 13.0:
            # S06.2: Python deploys 6 python_drone.svg units & delivers S06_L01 (10.0-12.5s)
            cam.pan_to(940.0, 520.0, zoom=1.14 if t_s >= 9.6 else 1.05)
            if t_s >= 7.3 and once("python_deploy"):
                vfx.emit_shockwave(940.0, ground_y - 120.0, color=(55, 195, 255), max_radius=190.0, life=0.38)
                vfx.emit_sparks(940.0, ground_y - 120.0, count=30, color=(255, 212, 59), speed=460.0)
            if 8.2 <= t_s <= 12.6 and frame_idx % 8 == 0:
                tx = 660.0 + (frame_idx % 3) * 280.0
                vfx.emit_explosion(tx, 340.0, color=(55, 195, 255), scale=0.85)

        elif t_s < 18.4:
            # S06.3: Snap pan to JS hacking 10 drones -> visors flip yellow -> S06_L02 (15.5-18.2s)
            cam.pan_to(1460.0, 520.0, zoom=1.18 if t_s >= 14.8 else 1.08)
            if t_s >= 13.2 and once("js_hack_arc"):
                cam.add_trauma(0.58)
                vfx.emit_sparks(1460.0, 520.0, count=36, color=(255, 223, 40), speed=620.0)
            if 13.2 <= t_s <= 14.6 and frame_idx % 2 == 0:
                ang = (frame_idx * 0.9) % math.tau
                dx = 1460.0 + math.cos(ang) * 240.0
                dy = 430.0 + math.sin(ang * 1.4) * 110.0
                vfx.emit_lightning(1450.0, ground_y - 125.0, dx, dy, color=(255, 228, 45), thickness=3.4, branches=2, life=0.14)
            if t_s >= 14.0 and once("js_hack_zap"):
                vfx.emit_shockwave(1460.0, 440.0, color=(255, 223, 40), max_radius=260.0, life=0.4)

        else:
            # S06.4: Climax montage (18.0-30.0s) with 3 B&W impact frames!
            if t_s < 22.0:
                cam.pan_to(_lerp(1360.0, 980.0, _clamp01((t_s - 18.0) / 3.5)), 515.0, zoom=1.06 if t_s < 19.6 else 1.24)
            elif t_s < 25.5:
                cam.pan_to(960.0, 505.0, zoom=1.18)
            else:
                cam.pan_to(960.0, 520.0, zoom=_lerp(1.25, 0.96, _clamp01((t_s - 25.5) / 4.2)))

            # 3 B&W Impact Frames across the climax!
            if frame_idx == 600 and once("climax_impact_1"):
                cam.trigger_impact_frame(frames=2, invert=False)
                cam.add_trauma(0.85)
                cam.trigger_flash((120, 225, 255), alpha=0.55, decay=4.5)
                vfx.emit_explosion(860.0, 440.0, color=(45, 175, 255), scale=1.7)
                vfx.emit_speed_lines(count=32, color=(220, 245, 255), radial=True, center=(860.0, 440.0), life=0.24)
            if frame_idx == 705 and once("climax_impact_2"):
                cam.trigger_impact_frame(frames=2, invert=True)
                cam.add_trauma(0.82)
                cam.trigger_flash((255, 210, 75), alpha=0.55, decay=4.5)
                vfx.emit_explosion(1120.0, 410.0, color=(255, 210, 55), scale=1.65)
                vfx.emit_speed_lines(count=30, color=(255, 240, 180), radial=True, center=(1120.0, 410.0), life=0.24)
            if frame_idx == 810 and once("climax_impact_3"):
                cam.trigger_impact_frame(frames=2, invert=False)
                cam.add_trauma(0.92)
                cam.trigger_flash((255, 255, 255), alpha=0.72, decay=3.5)
                vfx.emit_explosion(960.0, 390.0, color=(255, 180, 90), scale=2.0)
                vfx.emit_shockwave(960.0, 390.0, color=(120, 230, 255), max_radius=460.0, life=0.55, thickness=12.0)
                vfx.emit_speed_lines(count=36, color=(255, 250, 220), radial=True, center=(960.0, 390.0), life=0.28)

            if 18.5 <= t_s <= 27.5 and frame_idx % 6 == 0:
                ex = 380.0 + ((frame_idx * 173) % 1180)
                ey = 250.0 + ((frame_idx * 97) % 340)
                vfx.emit_explosion(ex, ey, color=(255, 110, 70), scale=0.9)

        scaled_dt = cam.update(raw_dt, stiffness=8.0)
        vfx.update(scaled_dt)
        cam_off = cam.get_world_offset()
        ox, oy = cam_off

        # -----------------------------------------------------------------
        # 2. Background & Storm Plateau + Vortex
        # -----------------------------------------------------------------
        bg.render(surface, theme="ai_storm" if t_s < 27.5 else "narrow_cliff", time_s=t_s, camera_x=ox)
        vfx.render_background_fx(surface)

        vortex_strength = 1.0 if t_s < 26.5 else max(0.0, 1.0 - (t_s - 26.5) / 2.2)
        _draw_vortex(surface, 960.0, 145.0, ox, oy, t_s, vortex_strength)

        # Distant swarm silhouettes pouring from vortex
        if t_s < 27.2:
            for idx_bg, (bx, by, bsz, bph) in enumerate(bg_swarm):
                drop = (t_s * 32.0 + idx_bg * 15.0) % 240.0
                dx = bx + math.sin(t_s * 2.2 + bph) * 28.0
                dy = by + drop * 0.35
                _draw_ai_drone(surface, dx, dy, bsz, ox, oy, hacked=False)

        # -----------------------------------------------------------------
        # 3. Characters Choreography + LipSync
        # -----------------------------------------------------------------
        char_entries: List[Tuple[str, float, float, int, str, float, float, bool]] = []

        if t_s < 7.0:
            # S06.1: C++ uppercuts, C# holo-shield + blade, Java deflects, Rust guards flank, Python & JS & Go ready
            cpp_y = ground_y - max(0.0, math.sin(_clamp01((t_s - 2.6) / 2.0) * math.pi)) * 220.0
            cpp_act = "punch" if 3.2 <= t_s <= 4.6 else ("jump" if t_s < 3.2 else "land")
            char_entries.append(("cpp", 720.0, cpp_y, 1, cpp_act, (t_s * 2.2) % 1.0, 1.08, True))

            cs_act = "sword_slash" if 5.0 <= t_s <= 6.2 else "block"
            char_entries.append(("csharp", 1170.0, ground_y, 1, cs_act, (t_s * 1.9) % 1.0, 1.04, True))

            j_act = "sword_slash" if 4.8 <= t_s <= 6.8 else "idle"
            char_entries.append(("java", 1410.0, ground_y, -1, j_act, (t_s * 2.0) % 1.0, 1.05, True))

            char_entries.append(("rust", 480.0, ground_y, 1, "block", (t_s * 1.1) % 1.0, 1.05, True))
            char_entries.append(("python", 940.0, ground_y, 1, "idle", (t_s * 1.2) % 1.0, 1.02, False))
            char_entries.append(("javascript", 1590.0, ground_y, -1, "dodge", (t_s * 1.8) % 1.0, 1.0, True))
            char_entries.append(("go", 310.0, ground_y, 1, "sprint_boost" if t_s > 4.0 else "idle", (t_s * 2.6) % 1.0, 1.0, True))
            char_entries.append(("c", 180.0, ground_y, 1, "idle", (t_s * 1.0) % 1.0, 0.98, True))

        elif t_s < 13.0:
            # S06.2: Python deploys 6 friendly drones & delivers S06_L01
            py_act = "talk" if 9.9 <= t_s <= 12.6 else "celebrate"
            char_entries.append(("python", 940.0, ground_y, 1, py_act, (t_s * 1.5) % 1.0, 1.04, True))
            char_entries.append(("cpp", 580.0, ground_y, 1, "punch", (t_s * 2.1) % 1.0, 1.08, True))
            char_entries.append(("csharp", 1250.0, ground_y, 1, "sword_slash", (t_s * 1.8) % 1.0, 1.03, True))
            char_entries.append(("java", 1460.0, ground_y, 1, "block", (t_s * 1.4) % 1.0, 1.04, True))
            char_entries.append(("rust", 390.0, ground_y, 1, "block", (t_s * 1.1) % 1.0, 1.04, True))

        elif t_s < 18.4:
            # S06.3: JS zaps swarm -> visors flip yellow -> S06_L02
            js_act = "talk" if 15.4 <= t_s <= 18.3 else ("punch" if t_s < 14.5 else "celebrate")
            char_entries.append(("javascript", 1450.0, ground_y, -1 if t_s >= 15.3 else 1, js_act, (t_s * 2.1) % 1.0, 1.03, True))
            char_entries.append(("python", 980.0, ground_y, 1, "idle", (t_s * 1.2) % 1.0, 1.02, True))
            char_entries.append(("cpp", 1160.0, ground_y, 1, "idle", (t_s * 1.3) % 1.0, 1.06, True))

        else:
            # S06.4: Synchronized 8-hero climax assault!
            climax_u = _clamp01((t_s - 18.4) / 10.5)
            # Dynamic positions for all 8 heroes
            cpp_jump = ground_y - abs(math.sin(t_s * 2.4)) * 180.0 if t_s < 27.2 else ground_y
            go_x = 280.0 + ((t_s * 420.0) % 1360.0) if t_s < 27.5 else 1560.0
            char_entries.append(("c", 220.0, ground_y, 1, "idle" if t_s > 27.2 else "talk", (t_s * 1.4) % 1.0, 0.98, True))
            char_entries.append(("rust", 420.0, ground_y, 1, "shield_bash" if t_s < 27.0 else "idle", (t_s * 1.8) % 1.0, 1.05, True))
            char_entries.append(("go", go_x, ground_y - (40.0 if t_s < 27.2 else 0.0), 1, "sprint_boost" if t_s < 27.5 else "idle", (t_s * 3.2) % 1.0, 1.0, True))
            char_entries.append(("cpp", 720.0, cpp_jump, 1, "punch" if t_s < 27.2 else "idle", (t_s * 2.8) % 1.0, 1.08, True))
            char_entries.append(("python", 950.0, ground_y, 1, "idle" if t_s > 27.2 else "celebrate", (t_s * 1.5) % 1.0, 1.03, True))
            char_entries.append(("csharp", 1170.0, ground_y, 1, "sword_slash" if t_s < 27.2 else "idle", (t_s * 2.4) % 1.0, 1.03, True))
            char_entries.append(("java", 1380.0, ground_y, 1, "sword_slash" if t_s < 27.2 else "idle", (t_s * 2.3) % 1.0, 1.05, True))
            char_entries.append(("javascript", 1590.0, ground_y, -1, "celebrate" if t_s > 27.2 else "kick", (t_s * 2.2) % 1.0, 1.02, True))
            _ = climax_u

        # Solve & draw characters
        solved_map = {}
        active_callouts: List[Tuple[str, str, float]] = []
        for cid, wx, wy, facing, action, phase, sc, has_wep in char_entries:
            pose = get_pose(action, phase, char_id=cid, intensity=1.10)
            pose.weapon_active = has_wep
            sample = lipsync.sample(cid, t_s, scene_id=SCENE_ID)
            if sample.is_speaking:
                pose.mouth_open = sample.mouth_open
                pose.mouth_shape = sample.mouth_shape
                active_callouts.append((cid, sample.callout_text or sample.text, sample.line_progress))
            skel = solve_skeleton(cid, pose, wx, wy, facing=facing, scale=sc, time_s=t_s)
            solved_map[cid] = skel
            render_character(surface, skel, camera_offset=cam_off, time_s=t_s, trail_buffer=trails, char_key=cid)

        # -----------------------------------------------------------------
        # 4. Active Hero Props, Drone Formations, Lasers & Combined Beams
        # -----------------------------------------------------------------
        # C# purple holo-shield in S06.1 & climax
        if (4.5 <= t_s <= 7.0 or 19.0 <= t_s <= 26.5) and "csharp" in solved_map:
            cs_pos = solved_map["csharp"].offhand_anchor
            _draw_csharp_holo_shield(surface, cs_pos.x + 55.0, cs_pos.y - 25.0, ox, oy, t_s, radius=105.0)

        # Hostile drone targets + red laser volleys
        if t_s < 7.0:
            hostile_pts = [
                (780.0, 440.0), (880.0, 390.0), (1290.0, 440.0), (1470.0, 410.0), (1620.0, 480.0)
            ]
            for idx_d, (hx, hy) in enumerate(hostile_pts):
                bx = hx + math.sin(t_s * 3.0 + idx_d) * 35.0
                by = hy + math.cos(t_s * 2.4 + idx_d) * 24.0
                _draw_ai_drone(surface, bx, by, 76, ox, oy, hacked=False)
                if 2.8 <= t_s <= 6.8 and idx_d >= 2 and int(t_s * 6 + idx_d) % 2 == 0:
                    target_x = 1225.0 if idx_d == 2 else 1410.0
                    _draw_laser_beam(surface, (bx, by), (target_x, ground_y - 125.0), ox, oy, color=(255, 50, 75), width=5)

        # Python's 6 friendly python_drone.svg units (deployed at 7.3s through climax)
        if 7.3 <= t_s <= 27.5:
            deploy_u = ease_out_back(_clamp01((t_s - 7.3) / 0.8))
            enemy_targets = [(580.0, 320.0), (790.0, 280.0), (1020.0, 300.0), (1230.0, 310.0), (1440.0, 330.0), (700.0, 360.0)]
            for idx_p in range(6):
                ang = t_s * 1.9 + idx_p * (math.tau / 6.0)
                base_x = 940.0 + math.cos(ang) * 280.0 * deploy_u
                base_y = 530.0 + math.sin(ang * 1.5) * 95.0 * deploy_u
                tx, ty = enemy_targets[idx_p]
                if t_s < 26.8:
                    _draw_ai_drone(surface, tx + math.sin(t_s * 3.0 + idx_p) * 22.0, ty, 66, ox, oy, hacked=False)
                _draw_python_drone(
                    surface,
                    base_x,
                    base_y,
                    64,
                    ox,
                    oy,
                    lock_target=(tx, ty) if (8.0 <= t_s <= 13.0 or 19.0 <= t_s <= 26.5) else None,
                )

        # JS Hacked Drone Cluster (13.0s through climax!): visors flip from red to yellow + follow JS!
        if 12.8 <= t_s <= 27.5:
            hacked = t_s >= 13.8
            for idx_j in range(8):
                if hacked:
                    # Orbit and follow JS!
                    ang = t_s * 2.3 + idx_j * (math.tau / 8.0)
                    jx = 1480.0 + math.cos(ang) * 195.0 - (140.0 if t_s >= 15.0 else 0.0)
                    jy = 490.0 + math.sin(ang * 1.2) * 85.0
                else:
                    jx = 1320.0 + (idx_j % 4) * 95.0 + math.sin(t_s * 3.2 + idx_j) * 18.0
                    jy = 360.0 + (idx_j // 4) * 95.0
                _draw_ai_drone(
                    surface,
                    jx,
                    jy,
                    68,
                    ox,
                    oy,
                    hacked=hacked,
                    flip_x=hacked,
                    show_tag=(hacked and 13.8 <= t_s <= 18.5 and idx_j % 2 == 0),
                )
                # Hacked drones fire yellow beams at remaining hostile drones during climax!
                if hacked and 19.2 <= t_s <= 26.5 and idx_j % 2 == 0:
                    _draw_laser_beam(surface, (jx, jy), (960.0, 320.0), ox, oy, color=(255, 223, 35), width=4)

        # Climax synchronized energy beams (20.0..27.0s)
        if 19.5 <= t_s <= 27.0:
            beam_specs = [
                ("cpp", (45, 165, 255)),
                ("java", (255, 115, 50)),
                ("csharp", (195, 110, 255)),
                ("c", (72, 238, 142)),
            ]
            for cid_b, bcol in beam_specs:
                if cid_b in solved_map and int(t_s * 8) % 2 == 0:
                    sk = solved_map[cid_b]
                    _draw_laser_beam(surface, sk.r_hand, (960.0, 340.0), ox, oy, color=bcol, width=7)

        # Render foreground VFX + additive bloom
        vfx.render(surface, camera_offset=cam_off)
        apply_bloom(surface, threshold=165, intensity=0.62, blur_sigma=8.0)

        # Apply zoom, trauma shake, flash, and B&W impact frames
        cam.apply_to_frame(surface)

        # -----------------------------------------------------------------
        # 5. Crisp Screen-Space Speech Callouts & HUD tags
        # -----------------------------------------------------------------
        for cid, callout_text, prog in active_callouts:
            if cid in solved_map:
                sx, sy = cam.world_to_screen(*solved_map[cid].head)
                draw_speech_callout(surface, (sx, sy), callout_text, speaker=cid, progress=prog)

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

    # Keyframes: Action eruption (120), C#/Java holo-defense (165), Python 6 drones + S06_L01 (320),
    # JS HACKED yellow drones + S06_L02 (485), Climax B&W impact (600), Climax beam barrage (750)
    keyframes = [120, 165, 320, 485, 600, 750]

    render_fn = build_scene_06_renderer()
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
