"""Scene 08: The Final Climb (frames 0..1349, 45.0s @ 30fps, 1920x1080)."""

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
    PoseState,
    SolvedSkeleton,
    VFXManager,
    apply_bloom,
    draw_speech_callout,
    ease_in_out,
    get_character_spec,
    get_pose,
    render_character,
    render_scene,
    solve_skeleton,
)
from engine.svg_cache import get_svg_surface

SCENE_ID = "scene_08"
TOTAL_FRAMES = 1350
DURATION_S = 45.0


def _lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * max(0.0, min(1.0, u))


def _clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def _draw_summit_beacon(surface: pygame.Surface, t_s: float, intensity: float = 1.0) -> None:
    """Draw the golden summit beacon glowing overhead in the raging storm."""
    bx, by = int(WIDTH * 0.72), 86
    if t_s >= 37.5:
        u = _clamp01((t_s - 37.5) / 3.0)
        bx = int(_lerp(WIDTH * 0.72, WIDTH * 0.50, u))
        by = int(_lerp(86.0, 210.0, u))

    glow = pygame.Surface((560, 560), pygame.SRCALPHA)
    pulse = 0.85 + 0.15 * math.sin(t_s * 4.5)
    cx, cy = 280, 280
    for rad, a in ((255, 22), (175, 50), (105, 100), (48, 185)):
        pygame.draw.circle(glow, (255, 215, 90, int(a * intensity * pulse)), (cx, cy), rad)
    # Beacon shaft of light piercing the storm clouds
    ray_pts = [(cx - 28, cy), (cx + 28, cy), (cx + 165, 560), (cx - 165, 560)]
    pygame.draw.polygon(glow, (255, 225, 120, int(30 * intensity)), ray_pts)
    surface.blit(glow, (bx - cx, by - cy))


def _draw_storm_clouds_and_rain(
    surface: pygame.Surface,
    t_s: float,
    storm_alpha: float,
    slow_mo_factor: float = 1.0,
) -> None:
    """Draw dramatic lightning-lit storm clouds and wind-blown diagonal rain."""
    if storm_alpha <= 0.02:
        return
    cloud_surf = pygame.Surface((WIDTH, 340), pygame.SRCALPHA)
    flash = 0.0
    if 26.8 <= t_s < 37.5:
        # Big slow-mo cloud lightning illuminates storm banks
        for lt in (28.5, 31.2, 34.0, 36.2):
            dt = abs(t_s - lt)
            if dt < 0.45:
                flash = max(flash, 1.0 - dt / 0.45)
    elif 19.6 <= t_s < 23.8:
        flash = 0.55 + 0.35 * abs(math.sin(t_s * 24.0))

    base_col = (
        int(18 + 95 * flash),
        int(20 + 88 * flash),
        int(38 + 125 * flash),
    )
    for i in range(9):
        cx = int(((i * 260 - t_s * 36 * slow_mo_factor) % (WIDTH + 400)) - 200)
        cy = 35 + (i % 3) * 44
        cw = 360 + (i % 2) * 110
        ch = 115 + (i % 3) * 28
        pygame.draw.ellipse(cloud_surf, (*base_col, int(175 * storm_alpha)), (cx, cy, cw, ch))
        if flash > 0.1:
            pygame.draw.ellipse(
                cloud_surf,
                (225, 235, 255, int(65 * flash * storm_alpha)),
                (cx + 24, cy + 16, cw - 48, ch // 2),
            )
    surface.blit(cloud_surf, (0, 0))

    # Wind-lashed rain streaks (visibly slowed during slow-mo!)
    rain_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    rng = random.Random(808)
    speed_mul = 0.25 if slow_mo_factor < 0.5 else 1.0
    for i in range(85):
        rx = (rng.randint(0, WIDTH) + int(t_s * 420 * speed_mul)) % WIDTH
        ry = (rng.randint(0, HEIGHT) + int(t_s * 1250 * speed_mul)) % HEIGHT
        rlen = 22 if slow_mo_factor < 0.5 else 42
        pygame.draw.line(rain_surf, (165, 210, 255, int(105 * storm_alpha)), (rx, ry), (rx - 14, ry + rlen), 1)
    surface.blit(rain_surf, (0, 0))


def _draw_climb_environment(
    surface: pygame.Surface,
    cam_off: Tuple[float, float],
    t_s: float,
) -> None:
    """Draw vertical cliff wall, ascending stone ledges, crumbling ruins, and summit plateau."""
    ox, oy = cam_off

    if t_s < 13.5:
        # S08.1: Vertical cliff wall (right), mid boulder ledge (left-center), Python holo-pads
        # Vertical obsidian wall on right for Go's wall sprint (x=1360..1950)
        wx = int(1360 - ox)
        wall_pts = [(wx, 180), (WIDTH + 200, 120), (WIDTH + 200, HEIGHT + 100), (wx - 65, HEIGHT + 100)]
        pygame.draw.polygon(surface, (18, 22, 42), wall_pts)
        pygame.draw.line(surface, (0, 210, 240), (wx, 180), (wx - 65, HEIGHT + 100), 4)
        for ry in range(240, HEIGHT, 110):
            pygame.draw.line(surface, (60, 130, 180), (wx + 24, ry), (wx + 120, ry - 24), 2)

        # Lower-left cliff shelf for C++ & squad (y=750)
        lx1 = int(960 - ox)
        sy = int(750 - oy)
        pygame.draw.polygon(surface, (20, 26, 48), [(-100, sy), (lx1, sy), (lx1 - 40, HEIGHT + 80), (-100, HEIGHT + 80)])
        pygame.draw.line(surface, (120, 195, 255), (-100, sy), (lx1, sy), 4)

        # Upper spur for Go's shout at 11.0s (x=1220..1500, y=420)
        ux0, ux1, uy = int(1180 - ox), int(1460 - ox), int(420 - oy)
        pygame.draw.polygon(surface, (24, 30, 56), [(ux0, uy), (ux1, uy), (ux1 - 20, uy + 55), (ux0 + 18, uy + 45)])
        pygame.draw.line(surface, (0, 225, 255), (ux0, uy), (ux1, uy), 3)

        # Python's holographic stepping pads spawning from t=8.6s..13.5s
        if t_s >= 8.4:
            pads = [
                (640, 685, 8.5),
                (820, 610, 9.1),
                (995, 535, 9.7),
                (1140, 465, 10.3),
            ]
            for px, py, spawn_t in pads:
                u = _clamp01((t_s - spawn_t) / 0.35)
                if u > 0.01:
                    sx, sy_p = int(px - ox), int(py - oy)
                    pw = int(130 * u)
                    pad_s = pygame.Surface((pw + 16, 28), pygame.SRCALPHA)
                    pygame.draw.rect(pad_s, (55, 165, 240, 135), (8, 6, pw, 14), border_radius=5)
                    pygame.draw.rect(pad_s, (255, 215, 70, 235), (8, 6, pw, 14), 2, border_radius=5)
                    surface.blit(pad_s, (sx - (pw + 16) // 2, sy_p - 6))

    elif t_s < 26.8:
        # S08.2: Upper storm ridge (y=685) with jagged central rock spire for Rust
        ry = int(685 - oy)
        ridge_pts = [
            (-100, ry + 30),
            (int(420 - ox), ry),
            (int(880 - ox), ry - 26),
            (int(1080 - ox), ry - 26),
            (int(1560 - ox), ry + 12),
            (WIDTH + 200, ry + 50),
            (WIDTH + 200, HEIGHT + 120),
            (-100, HEIGHT + 120),
        ]
        pygame.draw.polygon(surface, (18, 20, 38), ridge_pts)
        pygame.draw.lines(surface, (135, 205, 255), False, ridge_pts[:6], 4)

    elif t_s < 37.5:
        # S08.3: Floating crumbling ruins drifting below the slow-mo 8-hero leap!
        ruins = [
            (260, 760, 190, 48, 0.4),
            (580, 670, 210, 52, -0.3),
            (930, 590, 230, 56, 0.5),
            (1310, 520, 200, 48, -0.4),
            (1640, 460, 220, 54, 0.3),
        ]
        drift = (t_s - 26.8) * 14.0
        for rx, ry, rw, rh, rate in ruins:
            sx = int(rx - ox - drift * 0.6)
            sy = int(ry - oy + drift * rate * 2.5)
            pts = [(sx, sy), (sx + rw, sy - 10), (sx + rw - 24, sy + rh), (sx + 18, sy + rh + 8)]
            pygame.draw.polygon(surface, (24, 28, 52), pts)
            pygame.draw.line(surface, (150, 215, 255), (sx, sy), (sx + rw, sy - 10), 3)
            # Crumbling floating pebble chunks
            for k in range(3):
                px = sx + 30 + k * 65
                py = sy + rh + 14 + int(math.sin(t_s * 3.0 + k) * 6 + drift * 0.9)
                pygame.draw.rect(surface, (42, 48, 82), (px, py, 14, 10))

    else:
        # S08.4: Golden Summit Plateau (y=790)
        sy = int(790 - oy)
        plat_pts = [
            (-100, sy + 24),
            (int(260 - ox), sy),
            (int(1660 - ox), sy),
            (WIDTH + 200, sy + 24),
            (WIDTH + 200, HEIGHT + 100),
            (-100, HEIGHT + 100),
        ]
        pygame.draw.polygon(surface, (28, 26, 48), plat_pts)
        pygame.draw.lines(surface, (255, 212, 85), False, plat_pts[:4], 5)
        # Golden circuit inlays on summit stone
        for tx in range(320, 1620, 180):
            sx = int(tx - ox)
            pygame.draw.line(surface, (255, 220, 110), (sx, sy + 16), (sx + 90, sy + 16), 2)


def _draw_falling_boulders_and_debris(
    surface: pygame.Surface,
    cam_off: Tuple[float, float],
    t_s: float,
) -> None:
    """Draw falling circuit boulders smashed by C++ (4.5..9.0s) and debris slashed by Java (14..24s)."""
    ox, oy = cam_off
    # C++ boulder #1 (hits at t=5.85s) & boulder #2 (hits at t=7.55s)
    for hit_t, bx_w in ((5.85, 815.0), (7.55, 845.0)):
        start_t = hit_t - 1.15
        if start_t <= t_s <= hit_t + 0.05:
            u = _clamp01((t_s - start_t) / (hit_t - start_t))
            bx = int(bx_w - ox + (1.0 - u) * 90)
            by = int(_lerp(-80.0, 585.0, u * u) - oy)
            pts = [(bx - 48, by - 36), (bx + 18, by - 54), (bx + 54, by - 10), (bx + 36, by + 44), (bx - 28, by + 48), (bx - 56, by + 4)]
            pygame.draw.polygon(surface, (36, 44, 72), pts)
            pygame.draw.polygon(surface, (110, 195, 255), pts, 3)
            pygame.draw.line(surface, (70, 175, 255), (bx - 20, by - 20), (bx + 16, by + 18), 2)

    # Java deflecting flying shrapnel during storm (14.0..23.5s)
    if 14.0 <= t_s <= 23.5:
        for idx, (st, sx0, sy0, vx, vy) in enumerate([
            (14.5, 1680.0, 390.0, -520.0, 180.0),
            (16.3, 1740.0, 440.0, -560.0, 150.0),
            (20.0, 1700.0, 360.0, -540.0, 210.0),
            (22.3, 1760.0, 420.0, -580.0, 170.0),
        ]):
            dt = t_s - st
            if 0.0 <= dt <= 0.72:
                px = int(sx0 + vx * dt - ox)
                py = int(sy0 + vy * dt - oy)
                pts = [(px - 18, py - 12), (px + 16, py - 18), (px + 20, py + 12), (px - 12, py + 16)]
                pygame.draw.polygon(surface, (52, 42, 66), pts)
                pygame.draw.polygon(surface, (255, 145, 70), pts, 2)


def _draw_rust_lightning_tank(
    surface: pygame.Surface,
    rust_skel: SolvedSkeleton,
    cam_off: Tuple[float, float],
    t_s: float,
) -> None:
    """Draw the colossal jagged golden-white lightning bolt & Rust's hex shield dome (19.6..23.8s)."""
    if not (19.2 <= t_s <= 23.9):
        return
    ox, oy = cam_off
    sh_x = rust_skel.offhand_anchor.x - ox + rust_skel.facing * 14.0
    sh_y = rust_skel.offhand_anchor.y - oy - 24.0

    # Telegraph beam 19.2..19.6s
    if t_s < 19.6:
        u = (t_s - 19.2) / 0.4
        beam = pygame.Surface((60, int(sh_y) + 20), pygame.SRCALPHA)
        pygame.draw.line(beam, (255, 225, 110, int(140 * u)), (30, 0), (30, int(sh_y)), int(4 + 12 * u))
        surface.blit(beam, (int(sh_x - 30), 0))
        return

    # Full colossal bolt hitting shield dome (19.6..23.8s)
    intensity = 1.0 if t_s < 23.2 else max(0.0, (23.9 - t_s) / 0.7)
    rng = random.Random(int(t_s * 30))
    pts = []
    segs = 10
    for i in range(segs + 1):
        u = i / segs
        jx = 0.0 if i in (0, segs) else rng.uniform(-42.0, 42.0)
        pts.append((int(sh_x + jx), int(u * (sh_y - 36))))

    bolt_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    pygame.draw.lines(bolt_surf, (255, 200, 60, int(130 * intensity)), False, pts, 30)
    pygame.draw.lines(bolt_surf, (255, 238, 150, int(225 * intensity)), False, pts, 14)
    pygame.draw.lines(bolt_surf, (255, 255, 250, int(255 * intensity)), False, pts, 5)

    # Massive protective hexagonal energy dome radiating around Rust & teammates
    dome_r = 165
    hex_pts = []
    for k in range(6):
        ang = math.radians(60 * k)
        hex_pts.append((int(sh_x + math.cos(ang) * dome_r), int(sh_y + 28 + math.sin(ang) * dome_r * 0.78)))
    pygame.draw.polygon(bolt_surf, (255, 125, 45, int(65 * intensity)), hex_pts)
    pygame.draw.polygon(bolt_surf, (255, 185, 95, int(235 * intensity)), hex_pts, 4)
    pygame.draw.circle(bolt_surf, (255, 245, 210, int(210 * intensity)), (int(sh_x), int(sh_y - 34)), 24)
    surface.blit(bolt_surf, (0, 0))


def _draw_slowmo_ribbons(
    surface: pygame.Surface,
    solved_map: Dict[str, SolvedSkeleton],
    cam_off: Tuple[float, float],
    t_s: float,
) -> None:
    """Draw 8 glowing trailing ribbons behind the heroes during the 0.35x slow-mo leap."""
    if not (26.8 <= t_s <= 37.6):
        return
    ox, oy = cam_off
    ribbon_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    for idx, (cid, skel) in enumerate(solved_map.items()):
        spec = get_character_spec(cid)
        tx = skel.torso[0] - ox
        ty = skel.torso[1] - oy
        pts = []
        for k in range(10):
            u = k / 9.0
            px = int(tx - u * 165.0)
            py = int(ty + u * 85.0 + math.sin(u * 6.0 + t_s * 3.0 + idx) * 8.0)
            pts.append((px, py))
        pygame.draw.lines(ribbon_surf, (*spec.glow_color, 130), False, pts, 9)
        pygame.draw.lines(ribbon_surf, (255, 255, 255, 175), False, pts, 3)
    surface.blit(ribbon_surf, (0, 0))


def build_renderer():
    bg = BackgroundRenderer(seed=808)
    cam = Camera2D(x=WIDTH * 0.5, y=HEIGHT * 0.5, zoom=1.0)
    vfx = VFXManager(seed=888)
    trails = CharacterTrailBuffer(max_len=10)
    lipsync = LipSyncEngine()

    prev_t = -1.0

    def render_frame(frame_idx: int, t_s: float, surface: pygame.Surface) -> None:
        nonlocal prev_t
        raw_dt = (1.0 / FPS) if prev_t < 0 else max(1e-4, t_s - prev_t)
        prev_t = t_s

        # --- 1. Camera, time_scale, and frame-exact VFX choreography ---
        if t_s < 4.5:
            # S08.1a: Track Go sprinting vertical wall!
            u = _clamp01(t_s / 4.5)
            cam.pan_to(_lerp(1060.0, 1180.0, u), _lerp(560.0, 460.0, u), zoom=_lerp(1.02, 1.12, u))
            if frame_idx % 2 == 0:
                gy_go = _lerp(740.0, 260.0, u)
                vfx.emit_sparks(1345.0, gy_go, count=6, color=(40, 230, 255), speed=340.0)
        elif t_s < 9.0:
            # S08.1b: Dramatic follow on C++ smashing falling boulders
            cam.pan_to(820.0, 560.0, zoom=1.15)
        elif t_s < 13.5:
            # S08.1c: Python stepping pads & Go pointing at summit beacon
            u = _clamp01((t_s - 9.0) / 4.5)
            cam.pan_to(_lerp(880.0, 1080.0, u), _lerp(560.0, 490.0, u), zoom=_lerp(1.06, 1.14, u))
        elif t_s < 19.2:
            # S08.2a: Storm ridge ascent & Java deflecting debris
            cam.pan_to(980.0, 520.0, zoom=1.08)
        elif t_s < 26.8:
            # S08.2b: Rust tanks colossal lightning bolt!
            cam.pan_to(960.0, 510.0, zoom=1.16 if t_s < 23.8 else 1.22)
        elif t_s < 37.5:
            # S08.3: SLOW-MO (time_scale 0.35) synchronized 8-hero leap across crumbling ruins!
            cam.set_time_scale(0.35, immediate=(frame_idx == 804))
            u = _clamp01((t_s - 26.8) / 10.7)
            if t_s >= 35.5:
                # Close-in hero framing on Java's rallying cry
                cam.pan_to(1020.0, 445.0, zoom=1.24)
            else:
                cam.pan_to(_lerp(880.0, 1030.0, u), _lerp(520.0, 460.0, u), zoom=_lerp(1.03, 1.16, u))
        else:
            # S08.4: Snap back to normal speed -> B&W impact landing -> Summit plateau pullback
            cam.set_time_scale(1.0, immediate=True)
            if t_s < 39.2:
                cam.pan_to(960.0, 580.0, zoom=1.14)
            else:
                u = ease_in_out(_clamp01((t_s - 39.2) / 5.2))
                cam.pan_to(960.0, _lerp(580.0, 520.0, u), zoom=_lerp(1.14, 1.0, u))

        # Triggered VFX beats
        if frame_idx in (175, 226):  # t=5.83s & 7.53s: C++ smashes falling boulders!
            bx = 815.0 if frame_idx == 175 else 845.0
            cam.trigger_impact_frame(frames=1, invert=False)
            cam.add_trauma(0.68)
            vfx.emit_explosion(bx, 585.0, color=(70, 185, 255), scale=1.45)
            vfx.emit_sparks(bx, 585.0, count=36, color=(150, 225, 255), speed=680.0)
        elif frame_idx in (455, 510, 622, 690):  # Java deflects flying debris
            cam.add_trauma(0.32)
            vfx.emit_sparks(1210.0, 565.0, count=24, color=(255, 145, 55), speed=580.0)
            vfx.emit_shockwave(1210.0, 565.0, color=(255, 165, 65), max_radius=120.0, life=0.22)
        elif frame_idx == 588:  # t=19.60s: Giant lightning strike hits Rust's shield!
            cam.trigger_impact_frame(frames=2, invert=False)
            cam.add_trauma(0.90)
            cam.trigger_flash((255, 240, 175), alpha=0.82, decay=4.0)
            vfx.emit_explosion(960.0, 515.0, color=(255, 185, 70), scale=1.7)
            vfx.emit_shockwave(960.0, 515.0, color=(255, 130, 55), max_radius=270.0, life=0.38, thickness=9.0)
        elif 592 <= frame_idx <= 712 and frame_idx % 3 == 0:
            cam.add_trauma(0.16)
            vfx.emit_sparks(960.0, 510.0, count=14, color=(255, 210, 85), speed=620.0)
        elif frame_idx in (855, 936, 1020):  # Slow-mo cloud lightning flashes
            vfx.emit_lightning(340.0 + (frame_idx % 3) * 480.0, 10.0, 480.0 + (frame_idx % 3) * 420.0, 320.0, color=(190, 230, 255), thickness=4.0, branches=3, life=0.45)
        elif frame_idx == 1128:  # t=37.60s: All 8 land on Summit Plateau! B&W Impact Frame!
            cam.trigger_impact_frame(frames=3, invert=False)
            cam.add_trauma(0.92)
            cam.trigger_flash((255, 236, 170), alpha=0.86, decay=3.5)
            for lx in range(360, 1620, 180):
                vfx.emit_dust(float(lx), 790.0, count=8, color=(225, 200, 145), spread=120.0)
            vfx.emit_shockwave(960.0, 770.0, color=(255, 212, 75), max_radius=440.0, life=0.48, thickness=10.0)

        scaled_dt = cam.update(raw_dt, stiffness=7.5)
        vfx.update(scaled_dt)
        cam_off = cam.get_world_offset()

        # --- 2. Background, Beacon, Storm, Terrain ---
        theme = "stormy_ascent" if t_s < 37.6 else "golden_summit"
        bg.render(surface, theme=theme, time_s=t_s, camera_x=cam_off[0] + t_s * 35.0)
        storm_alpha = 1.0 if t_s < 37.5 else max(0.0, 1.0 - (t_s - 37.5) / 3.5)
        _draw_summit_beacon(surface, t_s, intensity=1.0 if t_s < 37.5 else 1.25)
        _draw_storm_clouds_and_rain(surface, t_s, storm_alpha, slow_mo_factor=cam.time_scale)
        _draw_climb_environment(surface, cam_off, t_s)
        _draw_falling_boulders_and_debris(surface, cam_off, t_s)

        # --- 3. Character states & choreography ---
        char_states: List[Tuple[str, float, float, int, PoseState, float]] = []

        if t_s < 13.5:
            # S08.1: Go vertical wall sprint; C++ smashes boulders; Python spawns stepping pads
            # Go sprints up vertical cliff wall (0..4.5s), then perches at upper spur (1290, 420)
            if t_s < 4.5:
                u = t_s / 4.5
                go_x = 1335.0
                go_y = _lerp(770.0, 265.0, u)
                go_pose = get_pose("sprint_boost", (t_s * 3.6) % 1.0, "go")
                go_pose.torso_angle = -42.0  # Steep vertical wall-run tilt
                go_pose.head_angle = 12.0
            else:
                go_x = 1315.0
                go_y = 420.0
                go_samp = lipsync.sample("go", t_s, scene_id=SCENE_ID)
                go_pose = get_pose("talk" if go_samp.is_speaking else "idle", (t_s * 1.4) % 1.0, "go")
                if go_samp.is_speaking:
                    go_pose.mouth_open = go_samp.mouth_open
                    go_pose.mouth_shape = go_samp.mouth_shape
                    go_pose.r_shoulder_angle = 138.0  # Pointing up to summit beacon!
                    go_pose.r_elbow_angle = 10.0

            # C++ stands on lower shelf (x=760, y=750) smashing boulders at 5.85s & 7.55s
            cpp_y = 750.0
            if 5.3 <= t_s < 6.4:
                cpp_pose = get_pose("punch", (t_s - 5.3) / 1.1, "cpp", intensity=1.15)
                cpp_pose.r_shoulder_angle = 135.0
            elif 7.0 <= t_s < 8.1:
                cpp_pose = get_pose("punch", (t_s - 7.0) / 1.1, "cpp", intensity=1.15)
                cpp_pose.r_shoulder_angle = 135.0
            else:
                cpp_pose = get_pose("idle", (t_s * 1.2) % 1.0, "cpp")

            # Python hops up stepping pads (8.6..12.8s)
            if t_s < 8.4:
                py_x, py_y = 510.0, 750.0
                py_pose = get_pose("talk" if t_s > 7.5 else "idle", (t_s * 1.4) % 1.0, "python")
            else:
                u = _clamp01((t_s - 8.4) / 3.8)
                py_x = _lerp(510.0, 1140.0, u)
                py_y = _lerp(750.0, 465.0, u) - abs(math.sin(u * math.pi * 4.0)) * 55.0
                py_pose = get_pose("jump", (u * 4.0) % 1.0, "python")

            # Other 5 follow behind across lower shelf -> pads
            followers = [
                ("c", 230.0, 750.0, 0.97),
                ("rust", 340.0, 750.0, 1.04),
                ("javascript", 425.0, 750.0, 1.0),
                ("java", 605.0, 750.0, 1.04),
                ("csharp", 685.0, 750.0, 1.02),
            ]
            for idx, (cid, bx, by, sc) in enumerate(followers):
                if t_s >= 9.2 + idx * 0.25:
                    u = _clamp01((t_s - (9.2 + idx * 0.25)) / 3.2)
                    cx = _lerp(bx, 640.0 + idx * 95.0, u)
                    cy = _lerp(by, 685.0 - idx * 45.0, u) - abs(math.sin(u * math.pi * 3.0)) * 42.0
                    pose = get_pose("jump", (u * 3.0) % 1.0, cid)
                else:
                    cx, cy = bx, by
                    pose = get_pose("idle", (t_s + idx * 0.2) % 1.0, cid)
                char_states.append((cid, cx, cy, 1, pose, sc))

            char_states.extend([
                ("cpp", 775.0, cpp_y, 1, cpp_pose, 1.06),
                ("python", py_x, py_y, 1, py_pose, 1.02),
                ("go", go_x, go_y, -1 if t_s >= 4.5 else 1, go_pose, 1.0),
            ])

        elif t_s < 26.8:
            # S08.2: Upper storm ridge — Java slashes debris, Rust jumps ahead & tanks massive lightning!
            ridge_y = 685.0
            # Squad huddled defensively behind Rust (x=520..880), Java on flank (x=1145), Rust jumps to spire (x=960, y=658)
            rust_y = 658.0
            if 18.5 <= t_s < 19.6:
                u = (t_s - 18.5) / 1.1
                rust_x = _lerp(810.0, 960.0, u)
                rust_y = _lerp(ridge_y, 658.0, u) - math.sin(u * math.pi) * 90.0
                rust_pose = get_pose("jump", u, "rust")
            elif t_s < 26.0:
                rust_x = 960.0 if t_s >= 18.5 else 810.0
                rust_y = 658.0 if t_s >= 18.5 else ridge_y
                rust_samp = lipsync.sample("rust", t_s, scene_id=SCENE_ID)
                rust_pose = get_pose("block", (t_s * 2.0) % 1.0, "rust", intensity=1.15)
                rust_pose.l_shoulder_angle = 112.0  # Hold shield high against overhead lightning!
                rust_pose.l_elbow_angle = 26.0
                if rust_samp.is_speaking:
                    rust_pose.mouth_open = rust_samp.mouth_open
                    rust_pose.mouth_shape = rust_samp.mouth_shape
            else:
                rust_x, rust_y = 960.0, 658.0
                rust_pose = get_pose("jump", (t_s - 26.0) / 0.8 * 0.25, "rust")

            # Java slashing shrapnel on right flank (x=1145)
            java_x, java_y = 1145.0, ridge_y
            java_pose = get_pose("idle", t_s % 1.0, "java")
            for st in (14.8, 16.6, 20.3, 22.6):
                if st <= t_s < st + 0.85:
                    java_pose = get_pose("sword_slash", (t_s - st) / 0.85, "java", intensity=1.12)
                    break
            if t_s >= 26.0:
                java_pose = get_pose("jump", (t_s - 26.0) / 0.8 * 0.25, "java")

            squad = [
                ("c", 470.0, ridge_y, 0.97),
                ("python", 575.0, ridge_y, 1.02),
                ("javascript", 675.0, ridge_y, 1.0),
                ("csharp", 770.0, ridge_y, 1.02),
                ("cpp", 865.0, ridge_y, 1.06),
                ("go", 1265.0, ridge_y, 1.0),
            ]
            for idx, (cid, sx, sy, sc) in enumerate(squad):
                if t_s >= 26.0:
                    pose = get_pose("jump", (t_s - 26.0) / 0.8 * 0.25, cid)
                elif 19.6 <= t_s < 23.8:
                    pose = get_pose("dodge", 0.35, cid)  # Brace against shockwave
                    pose.eye_expr = "determined"
                else:
                    pose = get_pose("idle", (t_s + idx * 0.2) % 1.0, cid)
                char_states.append((cid, sx, sy, 1, pose, sc))
            char_states.append(("rust", rust_x, rust_y, 1, rust_pose, 1.05))
            char_states.append(("java", java_x, java_y, 1, java_pose, 1.04))

        elif t_s < 37.5:
            # S08.3: Dramatic 0.35x SLOW-MO synchronized 8-hero leap across crumbling ruins!
            u = _clamp01((t_s - 26.8) / 10.7)
            arc_y = -math.sin(u * math.pi) * 235.0
            # Airborne V-formation sweeping diagonally upward & right
            formation = [
                ("java", 1040.0, 520.0, "sword_slash", 0.35, 1.06),
                ("cpp", 910.0, 480.0, "punch", 0.34, 1.07),
                ("go", 1135.0, 565.0, "sprint_boost", 0.5, 1.01),
                ("rust", 785.0, 525.0, "shield_bash", 0.38, 1.05),
                ("csharp", 895.0, 595.0, "jump", 0.55, 1.03),
                ("python", 745.0, 625.0, "jump", 0.58, 1.02),
                ("javascript", 620.0, 575.0, "jump", 0.62, 1.0),
                ("c", 585.0, 665.0, "jump", 0.52, 0.98),
            ]
            java_samp = lipsync.sample("java", t_s, scene_id=SCENE_ID)
            for idx, (cid, fx, fy, act, p_phase, sc) in enumerate(formation):
                wx = fx + (u - 0.5) * 140.0
                wy = fy + arc_y + math.sin(t_s * 1.6 + idx) * 6.0
                pose = get_pose(act, p_phase, cid, intensity=1.08)
                pose.eye_expr = "determined"
                pose.cape_flutter = 1.35
                if cid == "java" and java_samp.is_speaking:
                    pose.mouth_open = java_samp.mouth_open
                    pose.mouth_shape = java_samp.mouth_shape
                char_states.append((cid, wx, wy, 1, pose, sc))

        else:
            # S08.4: Snap back to normal speed -> B&W impact frame -> all 8 land together on Summit Plateau!
            land_u = _clamp01((t_s - 37.5) / 0.85)
            summit_y = 790.0
            lineup = [
                ("c", 380.0, 0.98),
                ("rust", 535.0, 1.04),
                ("javascript", 690.0, 1.0),
                ("python", 845.0, 1.03),
                ("cpp", 1010.0, 1.07),
                ("java", 1170.0, 1.05),
                ("csharp", 1325.0, 1.02),
                ("go", 1475.0, 1.01),
            ]
            for idx, (cid, sx, sc) in enumerate(lineup):
                if land_u < 1.0:
                    wy = _lerp(640.0, summit_y, land_u)
                    pose = get_pose("land", land_u, cid, intensity=1.1)
                else:
                    wy = summit_y
                    pose = get_pose("idle", ((t_s - 38.35) * 0.8 + idx * 0.15) % 1.0, cid)
                    pose.eye_expr = "determined" if cid != "c" else "elder"
                char_states.append((cid, sx, wy, 1 if sx < 960 else -1, pose, sc))

        # --- 4. Solve & render characters + special effects ---
        solved_map: Dict[str, SolvedSkeleton] = {}
        for cid, wx, wy, facing, pose, sc in char_states:
            solved_map[cid] = solve_skeleton(cid, pose, wx, wy, facing=facing, scale=sc, time_s=t_s)

        _draw_slowmo_ribbons(surface, solved_map, cam_off, t_s)

        for cid, _, _, _, _, _ in char_states:
            skel = solved_map[cid]
            use_trail = (cid == "go" and t_s < 13.5) or (26.8 <= t_s < 37.5)
            render_character(
                surface,
                skel,
                camera_offset=cam_off,
                time_s=t_s,
                trail_buffer=trails if use_trail else None,
                char_key=cid,
            )

        if "rust" in solved_map:
            _draw_rust_lightning_tank(surface, solved_map["rust"], cam_off, t_s)

        # --- 5. VFX, Bloom, Camera ---
        vfx.render(surface, camera_offset=cam_off)
        apply_bloom(surface, threshold=165, intensity=0.60, blur_sigma=7.5)
        cam.apply_to_frame(surface)

        # --- 6. Lip-synced Speech Callouts ---
        for role, sample in lipsync.active_scene_lines(SCENE_ID, t_s):
            if role in solved_map:
                hx, hy = cam.world_to_screen(*solved_map[role].head)
                draw_speech_callout(
                    surface,
                    (hx, hy),
                    sample.callout_text,
                    speaker=role,
                    speaker_label=sample.speaker_label,
                    progress=sample.line_progress,
                    offset=(-30.0, -82.0) if role == "go" else (10.0, -82.0),
                )

        if frame_idx % 60 == 0:
            gc.collect()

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

    # Keyframes: Go wall sprint (75), C++ boulder smash (177), Rust tanks lightning (605), Slow-mo leap + Java cry (1092), Landing impact (1128), Summit pose (1260)
    keyframes = [75, 177, 605, 1092, 1128, 1260]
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
