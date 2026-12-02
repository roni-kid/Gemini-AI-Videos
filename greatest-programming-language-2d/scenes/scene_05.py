"""Scene 05: Memory Forest (1050 frames = 35.0s @ 30fps, 1920x1080).

Choreography:
- 0.0-11.0s (S05.1): Competitors leap across floating memory_block.svg platforms linked by glowing
  pointer_arrow.svg beams; Go rides a cyan pointer stream, Java slices glitch-vines, Python glides on
  hovering python_drone.svg units while unstable blocks flicker and drop.
- 11.0-17.0s (S05.2): C++ charges onto an unstable crimson block -> dangling pointer snaps ->
  HUD flashes MEM_CORRUPT -> block shatters into jagged red glitch spikes & roaring crimson wave.
- 17.0-28.0s (S05.3): Rust leaps down and slams rust_shield.svg (2-frame B&W impact frame!),
  splitting the crimson shockwave cleanly around both of them, followed by Rust/C++ dialogue
  (S05_L01, S05_L02, S05_L03).
- 28.0-35.0s (S05.4): Rust hops onto a stable allocated block; C++ huffs and dashes onward as violet
  AI Storm clouds and lightning roll in overhead.
"""

from __future__ import annotations

import gc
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

SCENE_ID = "scene_05"
TOTAL_FRAMES = 1050
DURATION_S = 35.0

_MEM_FONT_CACHE: Dict[int, pygame.font.Font] = {}


def _get_font(size: int) -> pygame.font.Font:
    f = _MEM_FONT_CACHE.get(size)
    if f is None:
        f = pygame.font.SysFont("Consolas", size, bold=True)
        _MEM_FONT_CACHE[size] = f
    return f


def _clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _draw_memory_block(
    surface: pygame.Surface,
    cx: float,
    top_y: float,
    w: int,
    h: int,
    ox: float,
    oy: float,
    state: str = "normal",
    label: str = "0x1A00",
    t_s: float = 0.0,
) -> None:
    """Draw a floating SVG memory_block platform with address tag and optional corruption glow."""
    sx = int(cx - w * 0.5 - ox)
    sy = int(top_y - 46 - oy)  # Align top bevel of memory_block.svg near character foot plane top_y
    if sx + w < -80 or sx > WIDTH + 80 or sy + h < -80 or sy > HEIGHT + 80:
        return

    if state == "corrupt":
        tint = (255, 65, 65, 200)
        border_col = (255, 70, 80)
    elif state == "safe":
        tint = (60, 235, 165, 130)
        border_col = (72, 238, 142)
    else:
        tint = None
        border_col = (56, 189, 248)

    blk = get_svg_surface("memory_block", w, h, tint=tint)
    if state == "flicker" and int(t_s * 14) % 3 == 0:
        blk = blk.copy()
        blk.set_alpha(120)
    surface.blit(blk, (sx, sy))

    # Crisp hex address tag
    font = _get_font(16)
    lbl_col = (255, 150, 150) if state == "corrupt" else ((180, 255, 210) if state == "safe" else (186, 230, 253))
    txt = font.render(label, True, lbl_col)
    surface.blit(txt, (int(cx - txt.get_width() * 0.5 - ox), int(top_y + 18 - oy)))

    # Subtle glowing landing rail on top bevel
    pygame.draw.line(
        surface,
        border_col,
        (int(cx - w * 0.36 - ox), int(top_y - oy)),
        (int(cx + w * 0.36 - ox), int(top_y - oy)),
        3,
    )


def _draw_pointer_beam(
    surface: pygame.Surface,
    p0: Tuple[float, float],
    p1: Tuple[float, float],
    ox: float,
    oy: float,
    t_s: float,
    corrupt: bool = False,
    snapped_u: float = 0.0,
) -> None:
    """Draw a glowing pointer_arrow.svg beam linking two memory blocks."""
    x0, y0 = p0[0] - ox, p0[1] - oy
    x1, y1 = p1[0] - ox, p1[1] - oy
    if max(x0, x1) < -120 or min(x0, x1) > WIDTH + 120:
        return

    dx = x1 - x0
    dy = y1 - y0
    dist = math.hypot(dx, dy)
    if dist < 12.0:
        return
    ang_deg = math.degrees(math.atan2(dy, dx))
    col = (255, 72, 72) if corrupt else (16, 225, 155)

    if snapped_u <= 0.01:
        # Continuous glowing pointer beam + animated pulse dot + SVG pointer arrow
        pygame.draw.line(surface, col, (int(x0), int(y0)), (int(x1), int(y1)), 4)
        pygame.draw.line(surface, (235, 255, 245), (int(x0), int(y0)), (int(x1), int(y1)), 1)
        pulse_u = (t_s * 1.4) % 1.0
        px = int(_lerp(x0, x1, pulse_u))
        py = int(_lerp(y0, y1, pulse_u))
        pygame.draw.circle(surface, (255, 255, 240), (px, py), 6)

        arrow_surf = get_svg_surface("pointer_arrow", 120, 60, tint=(255, 80, 80, 210) if corrupt else None)
        rot = pygame.transform.rotate(arrow_surf, -ang_deg)
        mid = (int((x0 + x1) * 0.5), int((y0 + y1) * 0.5))
        surface.blit(rot, rot.get_rect(center=mid))
    else:
        # Snapped dangling pointer retracting back with red static
        retract = max(0.15, 1.0 - snapped_u * 0.7)
        sx1 = x0 + dx * 0.42 * retract
        sy1 = y0 + dy * 0.42 * retract + math.sin(t_s * 32.0) * 14.0
        sx2 = x1 - dx * 0.42 * retract
        sy2 = y1 - dy * 0.42 * retract + math.cos(t_s * 28.0) * 14.0
        pygame.draw.line(surface, (255, 60, 70), (int(x0), int(y0)), (int(sx1), int(sy1)), 4)
        pygame.draw.line(surface, (255, 60, 70), (int(x1), int(y1)), (int(sx2), int(sy2)), 4)


def _draw_corruption_spikes_and_wave(
    surface: pygame.Surface,
    origin_x: float,
    origin_y: float,
    ox: float,
    oy: float,
    t_s: float,
    trap_t: float,
    shield_t: float,
) -> None:
    """Draw jagged red glitch spikes and crimson corruption shockwave deflected by Rust's shield."""
    if t_s < trap_t:
        return
    elapsed = t_s - trap_t
    sx = int(origin_x - ox)
    sy = int(origin_y - oy)

    # Jagged crimson glitch spikes around the corrupted block
    if elapsed < 10.0:
        intensity = min(1.0, elapsed * 3.0) * (1.0 if t_s < shield_t + 1.5 else max(0.0, 1.0 - (t_s - shield_t - 1.5) / 3.0))
        if intensity > 0.05:
            rng = random.Random(505 + int(t_s * 12) % 4)
            for k in range(10):
                ang = math.radians(-165 + k * 36) + rng.uniform(-0.08, 0.08)
                slen = rng.uniform(55.0, 145.0) * intensity
                tip_x = sx + int(math.cos(ang) * slen)
                tip_y = sy + int(math.sin(ang) * slen)
                perp_x = -math.sin(ang) * 12.0
                perp_y = math.cos(ang) * 12.0
                poly = [
                    (sx + int(perp_x), sy + int(perp_y)),
                    (tip_x, tip_y),
                    (sx - int(perp_x), sy - int(perp_y)),
                ]
                pygame.draw.polygon(surface, (140, 14, 30), poly)
                pygame.draw.polygon(surface, (255, 70, 90), poly, 2)

    # Expanding crimson corruption wave BEFORE shield slam (11.2..17.0s)
    if trap_t <= t_s < shield_t:
        wave_u = (t_s - trap_t) / (shield_t - trap_t)
        rad = int(60 + 240 * wave_u)
        wave_surf = pygame.Surface((rad * 2 + 12, rad * 2 + 12), pygame.SRCALPHA)
        pygame.draw.circle(wave_surf, (255, 45, 65, int(110 * (1.0 - wave_u * 0.4))), (rad + 6, rad + 6), rad, 12)
        pygame.draw.circle(wave_surf, (255, 160, 160, 170), (rad + 6, rad + 6), max(10, rad - 18), 3)
        surface.blit(wave_surf, (sx - rad - 6, sy - rad - 6))

    # Deflected split shockwave AFTER Rust slams rust_shield.svg (17.0..19.2s)
    elif shield_t <= t_s <= shield_t + 2.2:
        split_u = (t_s - shield_t) / 2.2
        alpha = int(230 * (1.0 - split_u))
        # Orange hexagonal dome around Rust & C++
        dome_r = int(125 + split_u * 45)
        dome = pygame.Surface((dome_r * 2 + 16, dome_r * 2 + 16), pygame.SRCALPHA)
        pts = []
        for i in range(6):
            a = math.radians(60 * i)
            pts.append((dome_r + 8 + int(math.cos(a) * dome_r), dome_r + 8 + int(math.sin(a) * dome_r)))
        pygame.draw.polygon(dome, (255, 124, 48, int(alpha * 0.25)), pts)
        pygame.draw.polygon(dome, (255, 165, 70, alpha), pts, 4)
        surface.blit(dome, (sx - dome_r - 8, sy - 60 - dome_r - 8))

        # Two split crimson shockwave wings flying harmlessly left & right
        wing_dist = int(130 + split_u * 480)
        for side in (-1, 1):
            wx = sx + side * wing_dist
            pygame.draw.arc(
                surface,
                (255, 75, 95),
                (wx - 70, sy - 140, 140, 190),
                -0.9 if side > 0 else math.pi - 0.9,
                0.9 if side > 0 else math.pi + 0.9,
                6,
            )


def _draw_mem_corrupt_hud(surface: pygame.Surface, progress: float) -> None:
    """Render flashing cyber warning banner 'MEM_CORRUPT // DANGLING POINTER'."""
    if progress <= 0.0 or progress >= 1.0:
        return
    if int(progress * 24) % 2 == 0:
        alpha = 235
    else:
        alpha = 155
    w, h = 620, 62
    box = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(box, (48, 8, 16, int(alpha * 0.9)), (0, 0, w, h), border_radius=8)
    pygame.draw.rect(box, (255, 65, 85, alpha), (0, 0, w, h), 3, border_radius=8)
    f = _get_font(28)
    txt = f.render("! MEM_CORRUPT : NULL POINTER 0xDEAD !", True, (255, 195, 200))
    txt.set_alpha(alpha)
    box.blit(txt, txt.get_rect(center=(w // 2, h // 2)))
    surface.blit(box, ((WIDTH - w) // 2, 54))


def build_scene_05_renderer():
    bg = BackgroundRenderer(seed=505)
    cam = Camera2D(x=540.0, y=540.0, zoom=1.0)
    vfx = VFXManager(seed=505)
    trails = CharacterTrailBuffer(max_len=8)
    lipsync = LipSyncEngine()
    vfx.enable_binary_rain(count=55, color=(60, 240, 165))

    prev_t = -1.0
    fired_events = set()

    def once(tag: str) -> bool:
        if tag in fired_events:
            return False
        fired_events.add(tag)
        return True

    # Floating memory blocks across the Memory Forest
    blocks = [
        {"cx": 260.0, "y": 760.0, "w": 240, "h": 185, "addr": "0x10A0", "state": "normal"},
        {"cx": 610.0, "y": 680.0, "w": 230, "h": 180, "addr": "0x11F4", "state": "normal"},
        {"cx": 960.0, "y": 750.0, "w": 235, "h": 180, "addr": "0x12C8", "state": "normal"},
        {"cx": 1310.0, "y": 640.0, "w": 220, "h": 170, "addr": "0x13E0", "state": "flicker"},
        {"cx": 1680.0, "y": 710.0, "w": 250, "h": 190, "addr": "0x14B8", "state": "normal"},
        {"cx": 2120.0, "y": 770.0, "w": 280, "h": 210, "addr": "0xDEAD", "state": "corrupt"},
        {"cx": 2580.0, "y": 680.0, "w": 250, "h": 190, "addr": "0xSAFE", "state": "safe"},
        {"cx": 2980.0, "y": 620.0, "w": 240, "h": 185, "addr": "0x20FF", "state": "safe"},
    ]
    links = [
        (0, 1),
        (1, 2),
        (2, 3),
        (3, 4),
        (4, 5),  # This pointer snaps at t=11.2s!
        (5, 6),
        (6, 7),
    ]

    trap_t = 11.2
    shield_t = 17.0

    def render_frame(frame_idx: int, t_s: float, surface: pygame.Surface) -> None:
        nonlocal prev_t
        raw_dt = (1.0 / FPS) if prev_t < 0 else max(1e-4, t_s - prev_t)
        prev_t = t_s

        # -----------------------------------------------------------------
        # 1. Camera & Audio-Synced VFX
        # -----------------------------------------------------------------
        if t_s < 11.0:
            # S05.1: Smooth gliding camera across vertical Memory Forest
            cam_x = _lerp(560.0, 1860.0, ease_in_out(_clamp01(t_s / 10.8)))
            cam_y = 530.0 + math.sin(t_s * 0.7) * 24.0
            cam.pan_to(cam_x, cam_y, zoom=0.98)
            if t_s >= 2.0 and once("go_stream"):
                vfx.emit_speed_lines(count=18, color=(0, 235, 255), direction=(-1.0, 0.0), life=0.22)
            if t_s >= 5.2 and once("java_vine_cut"):
                vfx.emit_sparks(1100.0, 560.0, count=22, color=(255, 130, 55), speed=450.0)
        elif t_s < 16.9:
            # S05.2: Tight zoom on C++ on corrupting 0xDEAD block
            cam.pan_to(2120.0, 595.0, zoom=1.22 if t_s > 11.2 else 1.10)
            if t_s >= trap_t and once("mem_corrupt_snap"):
                cam.add_trauma(0.68)
                cam.trigger_flash((255, 50, 70), alpha=0.45, decay=4.5)
                vfx.emit_explosion(2120.0, 760.0, color=(255, 65, 80), scale=1.35)
                vfx.emit_lightning(1800.0, 710.0, 2120.0, 760.0, color=(255, 70, 85), thickness=3.5)
            if 11.3 <= t_s <= 16.8 and frame_idx % 5 == 0:
                vfx.emit_sparks(2120.0, 740.0, count=8, color=(255, 65, 85), speed=380.0, life=0.35)
        elif t_s < 28.2:
            # S05.3: Hero low-angle two-shot of Rust & C++
            cam.pan_to(2105.0, 610.0, zoom=1.26 if t_s < 19.0 else 1.20)
            if t_s >= shield_t and once("rust_shield_slam"):
                cam.trigger_impact_frame(frames=2, invert=False)
                cam.add_trauma(0.84)
                cam.trigger_flash((255, 170, 75), alpha=0.6, decay=4.0)
                vfx.emit_shockwave(2075.0, 725.0, color=(255, 140, 55), max_radius=260.0, life=0.45, thickness=10.0)
                vfx.emit_sparks(2075.0, 725.0, count=52, color=(255, 175, 75), speed=760.0, life=0.55)
                vfx.emit_speed_lines(count=28, color=(255, 220, 160), radial=True, center=(2075.0, 725.0), life=0.24)
        else:
            # S05.4: Wide pullback tilting toward dark AI Storm horizon
            u = _clamp01((t_s - 28.2) / 6.8)
            cam.pan_to(_lerp(2140.0, 2680.0, u), _lerp(590.0, 485.0, u), zoom=_lerp(1.16, 0.94, u))
            if t_s >= 31.5 and once("storm_thunder"):
                cam.trigger_flash((195, 120, 255), alpha=0.35, decay=5.0)
                vfx.emit_lightning(2760.0, 40.0, 2650.0, 420.0, color=(205, 120, 255), thickness=4.2, branches=3, life=0.22)

        scaled_dt = cam.update(raw_dt, stiffness=7.5)
        vfx.update(scaled_dt)
        cam_off = cam.get_world_offset()
        ox, oy = cam_off

        # -----------------------------------------------------------------
        # 2. Background (shifts toward ai_storm mood after 29s)
        # -----------------------------------------------------------------
        bg.render(surface, theme="memory_forest" if t_s < 31.0 else "ai_storm", time_s=t_s, camera_x=ox)
        vfx.render_background_fx(surface)

        # Hanging glitch-vines in foreground/midground
        for vx in (520.0, 1100.0, 1520.0, 1950.0, 2420.0):
            vsx = int(vx - ox)
            if -80 < vsx < WIDTH + 80:
                sway = math.sin(t_s * 2.2 + vx * 0.01) * 14.0
                vcol = (255, 80, 110) if vx == 1100.0 and t_s < 5.5 else (32, 165, 110)
                pygame.draw.lines(
                    surface,
                    vcol,
                    False,
                    [(vsx, 0), (int(vsx + sway * 0.5), int(210 - oy * 0.3)), (int(vsx + sway), int(460 - oy * 0.3))],
                    4,
                )

        # -----------------------------------------------------------------
        # 3. Pointer Beams & Floating Memory Blocks
        # -----------------------------------------------------------------
        for i0, i1 in links:
            b0, b1 = blocks[i0], blocks[i1]
            p0 = (b0["cx"], b0["y"] + 25.0 + math.sin(t_s * 1.6 + i0) * 6.0)
            p1 = (b1["cx"], b1["y"] + 25.0 + math.sin(t_s * 1.6 + i1) * 6.0)
            is_bad = (i0 == 4 and i1 == 5)
            snap_u = _clamp01((t_s - trap_t) / 0.8) if (is_bad and t_s >= trap_t) else 0.0
            _draw_pointer_beam(surface, p0, p1, ox, oy, t_s, corrupt=is_bad and t_s >= 9.5, snapped_u=snap_u)

        for idx_b, blk in enumerate(blocks):
            bob = math.sin(t_s * 1.6 + idx_b) * 6.0
            drop_off = 0.0
            if blk["state"] == "flicker" and t_s > 7.8:
                drop_off = min(280.0, ((t_s - 7.8) ** 2) * 180.0)
            _draw_memory_block(
                surface,
                blk["cx"],
                blk["y"] + bob + drop_off,
                blk["w"],
                blk["h"],
                ox,
                oy,
                state=blk["state"],
                label=blk["addr"],
                t_s=t_s,
            )

        # Corruption spikes & deflected shockwave on 0xDEAD block
        dead_y = blocks[5]["y"] + math.sin(t_s * 1.6 + 5) * 6.0
        _draw_corruption_spikes_and_wave(surface, 2120.0, dead_y, ox, oy, t_s, trap_t, shield_t)

        # -----------------------------------------------------------------
        # 4. Characters Choreography + LipSync
        # -----------------------------------------------------------------
        char_entries: List[Tuple[str, float, float, int, str, float, float, bool]] = []

        # Early forest traversal (0..11s)
        if t_s < 8.5:
            # GO riding fast pointer stream
            u = _clamp01(t_s / 6.2)
            gx = _lerp(240.0, 1740.0, u)
            gy = _lerp(760.0, 660.0, u) - math.sin(u * math.pi * 2.0) * 55.0
            char_entries.append(("go", gx, gy, 1, "sprint_boost", (t_s * 3.0) % 1.0, 1.0, True))

            # JAVA slicing glitch vine around 5.2s
            ju = _clamp01((t_s - 1.0) / 7.2)
            jx = _lerp(220.0, 1680.0, ju)
            jy = 710.0 - abs(math.sin(ju * math.pi * 3.0)) * 120.0
            j_act = "sword_slash" if 4.8 <= t_s <= 5.7 else "jump"
            char_entries.append(("java", jx, jy, 1, j_act, (t_s * 2.1) % 1.0, 1.04, True))

            # PYTHON gliding smoothly on hovering python_drone.svg
            pu = _clamp01((t_s - 0.5) / 7.8)
            px = _lerp(180.0, 1640.0, pu)
            py = 610.0 + math.sin(t_s * 2.4) * 18.0
            char_entries.append(("python", px, py, 1, "idle", (t_s * 1.4) % 1.0, 1.02, True))

        # C++: leaps across blocks (6.5..11.2s) -> lands on 0xDEAD block -> trapped -> rescued by Rust -> huffs off
        if 6.2 <= t_s < 11.2:
            u = (t_s - 6.2) / 5.0
            cx = _lerp(1280.0, 2135.0, ease_in_out(u))
            cy = _lerp(640.0, dead_y, u) - abs(math.sin(u * math.pi * 2.0)) * 115.0
            char_entries.append(("cpp", cx, cy, 1, "run" if u < 0.7 else "jump", (t_s * 2.4) % 1.0, 1.08, True))
        elif 11.2 <= t_s < 17.0:
            char_entries.append(("cpp", 2145.0, dead_y, -1, "crash" if t_s < 12.6 else "dodge", (t_s * 2.0) % 1.0, 1.08, True))
        elif 17.0 <= t_s < 28.4:
            act = "talk" if 24.2 <= t_s <= 26.3 else "idle"
            char_entries.append(("cpp", 2165.0, dead_y, -1, act, (t_s * 1.5) % 1.0, 1.08, True))
        elif t_s >= 28.4:
            u = _clamp01((t_s - 28.4) / 5.8)
            cx = _lerp(2165.0, 2980.0, u)
            cy = _lerp(dead_y, 620.0, u) - abs(math.sin(u * math.pi * 2.0)) * 120.0
            char_entries.append(("cpp", cx, cy, 1, "sprint_boost" if u > 0.35 else "jump", (t_s * 2.6) % 1.0, 1.08, True))

        # RUST: drops from above (16.3..17.0s) -> slams rust_shield.svg (17.0..18.2s) -> dialogue (18.2..28.0s) -> hops to safe block
        if 16.3 <= t_s < 17.0:
            u = (t_s - 16.3) / 0.7
            rx = _lerp(1950.0, 2055.0, u)
            ry = _lerp(260.0, dead_y, u * u)
            char_entries.append(("rust", rx, ry, 1, "shield_bash", u * 0.45, 1.06, True))
        elif 17.0 <= t_s < 18.2:
            u = (t_s - 17.0) / 1.2
            char_entries.append(("rust", 2055.0, dead_y, 1, "shield_bash", 0.45 + u * 0.55, 1.06, True))
        elif 18.2 <= t_s < 28.0:
            is_talking = (20.4 <= t_s <= 23.1) or (26.6 <= t_s <= 27.6)
            act = "talk" if is_talking else "block"
            char_entries.append(("rust", 2055.0, dead_y, 1, act, (t_s * 1.3) % 1.0, 1.06, True))
        elif t_s >= 28.0:
            u = _clamp01((t_s - 28.0) / 5.5)
            rx = _lerp(2055.0, 2600.0, min(1.0, u * 1.3))
            ry = _lerp(dead_y, 680.0, min(1.0, u * 1.3)) - math.sin(min(1.0, u * 1.3) * math.pi) * 145.0
            act = "jump" if u < 0.72 else "idle"
            char_entries.append(("rust", rx, ry, 1, act, (t_s * 1.2) % 1.0, 1.06, True))

        # Solve skeletons, draw extra python drones, and apply LipSync
        solved_map = {}
        active_callouts: List[Tuple[str, str, float]] = []
        for cid, wx, wy, facing, action, phase, sc, has_wep in char_entries:
            pose = get_pose(action, phase, char_id=cid, intensity=1.06)
            pose.weapon_active = has_wep
            if cid == "rust" and t_s >= 28.0:
                pose.shield_active = False
            sample = lipsync.sample(cid, t_s, scene_id=SCENE_ID)
            if sample.is_speaking:
                pose.mouth_open = sample.mouth_open
                pose.mouth_shape = sample.mouth_shape
                active_callouts.append((cid, sample.callout_text or sample.text, sample.line_progress))
            skel = solve_skeleton(cid, pose, wx, wy, facing=facing, scale=sc, time_s=t_s)
            solved_map[cid] = skel
            render_character(surface, skel, camera_offset=cam_off, time_s=t_s, trail_buffer=trails, char_key=cid)

            # Second hovering python drone beside Python during S05.1 glide
            if cid == "python" and t_s < 8.5:
                pd = get_svg_surface("python_drone", 64, 64)
                surface.blit(pd, pd.get_rect(center=(int(wx + 48 - ox), int(wy - 195 + math.cos(t_s * 5.0) * 6 - oy))))

        # Keep S05_L03 ("Clearly.") callout readable for 1.35s even though voice clip is 0.511s
        if 26.7 <= t_s <= 28.05 and not any(c == "rust" for c, _, _ in active_callouts):
            active_callouts.append(("rust", "Clearly.", (t_s - 26.7) / 1.35))

        vfx.render(surface, camera_offset=cam_off)
        apply_bloom(surface, threshold=168, intensity=0.58, blur_sigma=7.5)
        cam.apply_to_frame(surface)
        if frame_idx % 120 == 0:
            gc.collect()

        # -----------------------------------------------------------------
        # 5. Crisp Screen-Space HUD & Speech Callouts
        # -----------------------------------------------------------------
        if 11.2 <= t_s <= 17.0:
            _draw_mem_corrupt_hud(surface, (t_s - 11.2) / 5.8)

        for cid, callout_text, prog in active_callouts:
            if cid in solved_map:
                sx, sy = cam.world_to_screen(*solved_map[cid].head)
                off = (-70.0, -78.0) if cid == "rust" else (65.0, -78.0)
                draw_speech_callout(surface, (sx, sy), callout_text, speaker=cid, progress=prog, offset=off)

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

    # Keyframes: Forest traversal (120), MEM_CORRUPT trap (360), Rust B&W impact (510),
    # Rust deflecting & lecturing S05_L01 (640), C++ S05_L02 (750), Storm horizon transition (960)
    keyframes = [120, 360, 510, 640, 750, 960]

    render_fn = build_scene_05_renderer()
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
