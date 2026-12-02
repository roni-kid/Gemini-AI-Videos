"""Scene 01: Prologue — Mount Algorithm (0:00 - 0:30, 900 frames @ 30fps, 1920x1080)."""

from __future__ import annotations

import math
import os
import random
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple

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
    Camera2D,
    LipSyncEngine,
    VFXManager,
    apply_bloom,
    draw_subtitle_bar,
    draw_title_overlay,
    ease_in_out,
    ease_out_back,
    ensure_pygame_initialized,
    render_scene,
)
from engine.svg_cache import get_svg_surface

SCENE_ID = "scene_01"
DURATION_S = 30.0
TOTAL_FRAMES = 900  # 30.0s @ 30fps


def _clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _draw_vertical_sky(surface: pygame.Surface, top_col: Tuple[int, int, int], bot_col: Tuple[int, int, int]) -> None:
    """Fast gradient sky fill."""
    h = surface.get_height()
    w = surface.get_width()
    strip = pygame.Surface((1, h))
    for y in range(h):
        u = y / max(1, h - 1)
        c = (
            int(_lerp(top_col[0], bot_col[0], u)),
            int(_lerp(top_col[1], bot_col[1], u)),
            int(_lerp(top_col[2], bot_col[2], u)),
        )
        strip.set_at((0, y), c)
    scaled = pygame.transform.scale(strip, (w, h))
    surface.blit(scaled, (0, 0))


def build_scene_01_renderer():
    ensure_pygame_initialized()
    rng = random.Random(101)
    cam = Camera2D(x=WIDTH * 0.5, y=HEIGHT * 0.5, zoom=1.0)
    vfx = VFXManager(seed=101)
    lipsync = LipSyncEngine()

    # Pre-generate twinkling stars
    stars: List[Tuple[int, int, int, float, Tuple[int, int, int]]] = [
        (
            rng.randint(0, WIDTH - 1),
            rng.randint(0, int(HEIGHT * 0.85)),
            rng.choice((1, 1, 2, 2, 3)),
            rng.uniform(0.0, math.tau),
            rng.choice(((180, 235, 255), (255, 230, 165), (220, 235, 255))),
        )
        for _ in range(180)
    ]

    # Pre-generate upward-drifting binary glyphs (S01.1: binary digits drift upward)
    font_bin_sm = pygame.font.SysFont("Consolas", 16, bold=True)
    font_bin_lg = pygame.font.SysFont("Consolas", 22, bold=True)
    glyph_cache: dict[Tuple[str, Tuple[int, int, int], int], pygame.Surface] = {}
    for ch in ("0", "1"):
        for col in ((60, 225, 210), (255, 210, 90), (110, 195, 255)):
            for sz, fnt in ((16, font_bin_sm), (22, font_bin_lg)):
                glyph_cache[(ch, col, sz)] = fnt.render(ch, True, col)

    binary_motes = [
        {
            "x": rng.uniform(30, WIDTH - 30),
            "y": rng.uniform(0, HEIGHT),
            "vy": rng.uniform(38.0, 95.0),
            "ch": rng.choice(("0", "1")),
            "col": rng.choice(((60, 225, 210), (60, 225, 210), (255, 210, 90), (110, 195, 255))),
            "sz": rng.choice((16, 22)),
            "alpha": rng.randint(55, 165),
            "phase": rng.uniform(0.0, math.tau),
        }
        for _ in range(95)
    ]

    # Volumetric clouds
    clouds = [
        {
            "x": rng.uniform(-200, WIDTH + 200),
            "y": rng.uniform(140, 820),
            "w": rng.uniform(360, 740),
            "h": rng.uniform(68, 130),
            "spd": rng.uniform(14.0, 34.0),
            "col": rng.choice(((24, 48, 92, 48), (36, 62, 112, 42), (65, 58, 95, 36))),
        }
        for _ in range(18)
    ]

    # Golden circuit traces rising up Mount Algorithm ridges
    circuit_paths: List[List[Tuple[float, float]]] = [
        [(310, 1020), (380, 900), (380, 810), (490, 720), (490, 620), (620, 520)],
        [(540, 1040), (610, 930), (700, 850), (700, 740), (810, 640), (860, 520), (930, 440)],
        [(960, 1050), (960, 920), (920, 840), (920, 700), (960, 610), (960, 450), (960, 360)],
        [(1380, 1040), (1290, 920), (1210, 830), (1210, 710), (1100, 620), (1040, 500), (990, 430)],
        [(1610, 1020), (1530, 890), (1440, 800), (1440, 690), (1320, 600)],
        [(760, 1040), (760, 960), (840, 890), (840, 790), (905, 720)],
        [(1150, 1040), (1150, 950), (1080, 875), (1080, 760), (1015, 695)],
    ]

    # Floating ancient stone ruins & platforms for S01.3 climb
    floating_ruins = [
        {"x": 280.0, "base_y": 280.0, "w": 220, "h": 48, "depth": 0.72, "rune": "0x7F"},
        {"x": 1460.0, "base_y": 190.0, "w": 250, "h": 54, "depth": 0.85, "rune": "MOV"},
        {"x": 470.0, "base_y": -60.0, "w": 190, "h": 42, "depth": 0.65, "rune": "JMP"},
        {"x": 1240.0, "base_y": -140.0, "w": 230, "h": 50, "depth": 0.90, "rune": "EXEC"},
        {"x": 320.0, "base_y": -360.0, "w": 260, "h": 58, "depth": 0.82, "rune": "SYS"},
        {"x": 1390.0, "base_y": -440.0, "w": 210, "h": 46, "depth": 0.74, "rune": "INIT"},
        {"x": 850.0, "base_y": -250.0, "w": 170, "h": 38, "depth": 0.55, "rune": "ROOT"},
    ]

    # Pre-cache static sky & SVG elements
    sky_void = pygame.Surface((WIDTH, HEIGHT))
    _draw_vertical_sky(sky_void, (2, 4, 10), (7, 14, 34))
    sky_mountain = pygame.Surface((WIDTH, HEIGHT))
    _draw_vertical_sky(sky_mountain, (5, 9, 24), (18, 34, 74))
    sky_summit = pygame.Surface((WIDTH, HEIGHT))
    _draw_vertical_sky(sky_summit, (8, 12, 34), (42, 34, 68))

    mtn_far = get_svg_surface("mountain_silhouette", 1920, 960, alpha=210)
    mtn_mid = get_svg_surface("mountain_silhouette", 1620, 810, tint=(24, 42, 86, 200), alpha=235)
    crown_surf = get_svg_surface("crown", 168, 144)
    mem_ruin_surf = get_svg_surface("memory_block", 128, 100, alpha=205)
    rune_font = pygame.font.SysFont("Consolas", 18, bold=True)

    prev_t = -1.0
    title_slammed = False

    def render_frame(frame_idx: int, t_s: float, surface: pygame.Surface) -> None:
        nonlocal prev_t, title_slammed
        raw_dt = (1.0 / FPS) if prev_t < 0 else max(1e-4, t_s - prev_t)
        prev_t = t_s

        # Update upward binary motes
        for m in binary_motes:
            m["y"] -= m["vy"] * raw_dt
            if m["y"] < -30:
                m["y"] = HEIGHT + 24
                m["x"] = rng.uniform(30, WIDTH - 30)

        # Camera choreography across 4 shots
        # S01.1 (0-5s): Dark void fade in (0-1.8s), subtle push-in
        # S01.2 (5-11s): Parallax crane pan right-to-up revealing Mount Algorithm silhouettes & golden circuits
        # S01.3 (11-20s): Sweeping upward crane climb past floating platforms & ancient circuit ruins (zoom 1.0 -> 1.15)
        # S01.4 (20-30s): Crest onto Summit Pedestal & Golden Crown; title slams in @ 24.0s
        fade_alpha = 0.0
        if t_s < 5.0:
            u = _clamp01(t_s / 5.0)
            cam.pan_to(WIDTH * 0.5, HEIGHT * 0.5, zoom=1.0 + 0.04 * u)
            fade_alpha = 1.0 - ease_in_out(_clamp01(t_s / 1.8))
            if frame_idx % 8 == 0 and t_s > 0.8:
                vfx.emit_sparks(
                    rng.uniform(220, WIDTH - 220),
                    rng.uniform(200, HEIGHT - 150),
                    count=2,
                    color=(70, 220, 255),
                    speed=45.0,
                    gravity=-35.0,
                    life=1.2,
                    size=2.2,
                )
        elif t_s < 11.0:
            u = ease_in_out((t_s - 5.0) / 6.0)
            cam.pan_to(WIDTH * (0.44 + 0.06 * u), HEIGHT * (0.54 - 0.05 * u), zoom=1.04 - 0.04 * u)
            if frame_idx % 10 == 0:
                vfx.emit_sparks(
                    rng.uniform(420, 1500),
                    rng.uniform(480, 920),
                    count=3,
                    color=(255, 210, 80),
                    speed=65.0,
                    gravity=-40.0,
                    life=1.0,
                    size=2.4,
                )
        elif t_s < 20.0:
            u = ease_in_out((t_s - 11.0) / 9.0)
            cam.pan_to(WIDTH * 0.5, HEIGHT * (0.50 - 0.04 * u), zoom=1.0 + 0.15 * u)
            if frame_idx % 6 == 0:
                vfx.emit_sparks(
                    rng.uniform(280, WIDTH - 280),
                    HEIGHT - 40,
                    count=2,
                    color=(85, 215, 255) if frame_idx % 12 == 0 else (255, 215, 95),
                    speed=80.0,
                    gravity=-65.0,
                    life=1.3,
                    size=2.5,
                )
        else:
            u = ease_in_out(_clamp01((t_s - 20.0) / 4.0))
            zoom_target = 1.16 - 0.06 * _clamp01((t_s - 24.0) / 5.5)
            cam.pan_to(WIDTH * 0.5, HEIGHT * 0.49, zoom=zoom_target)

            # Crown aura sparks & occasional lightning
            crown_cx, crown_cy = WIDTH * 0.5, HEIGHT * 0.34 + math.sin(t_s * 2.5) * 9.0
            if frame_idx % 3 == 0:
                vfx.emit_sparks(
                    crown_cx + rng.uniform(-55, 55),
                    crown_cy + rng.uniform(-30, 30),
                    count=3,
                    color=(255, 218, 82),
                    speed=110.0,
                    gravity=-55.0,
                    life=0.85,
                    size=2.6,
                )
            if frame_idx % 18 == 0:
                ang = rng.uniform(0, math.tau)
                vfx.emit_lightning(
                    crown_cx,
                    crown_cy,
                    crown_cx + math.cos(ang) * 145,
                    crown_cy + math.sin(ang) * 110,
                    color=(255, 224, 96),
                    thickness=2.4,
                    branches=1,
                    life=0.16,
                )

            # Title slam @ 24.0s (frame 720)
            if t_s >= 24.0 and not title_slammed:
                title_slammed = True
                cam.add_trauma(0.58)
                vfx.emit_shockwave(WIDTH * 0.5, HEIGHT * 0.48, color=(255, 215, 85), max_radius=540.0, life=0.55, thickness=9.0)
                vfx.emit_shockwave(WIDTH * 0.5, HEIGHT * 0.48, color=(90, 215, 255), max_radius=360.0, life=0.40, thickness=5.0)
                vfx.emit_sparks(WIDTH * 0.5, HEIGHT * 0.48, count=48, color=(255, 215, 90), speed=640.0, gravity=120.0, life=0.8, size=3.4)
                vfx.emit_speed_lines(count=28, color=(255, 226, 130), radial=True, center=(WIDTH * 0.5, HEIGHT * 0.48), life=0.25)

            # Subtle end fade in last 0.35s for clean transition to Scene 2
            if t_s >= 29.65:
                fade_alpha = _clamp01((t_s - 29.65) / 0.35)

        scaled_dt = cam.update(raw_dt, stiffness=5.5)
        vfx.update(scaled_dt)
        cam_off = cam.get_world_offset()

        # 1. Sky background cross-fade across narrative beats
        if t_s < 4.5:
            surface.blit(sky_void, (0, 0))
        elif t_s < 20.0:
            surface.blit(sky_mountain, (0, 0))
            if t_s < 7.0:
                blend_a = int(255 * (1.0 - _clamp01((t_s - 4.5) / 2.5)))
                if blend_a > 2:
                    s_copy = sky_void.copy()
                    s_copy.set_alpha(blend_a)
                    surface.blit(s_copy, (0, 0))
        else:
            surface.blit(sky_summit, (0, 0))
            if t_s < 22.5:
                blend_a = int(255 * (1.0 - _clamp01((t_s - 20.0) / 2.5)))
                if blend_a > 2:
                    s_copy = sky_mountain.copy()
                    s_copy.set_alpha(blend_a)
                    surface.blit(s_copy, (0, 0))

        # 2. Twinkling starfield
        star_vis = _clamp01((t_s - 0.5) / 2.0)
        if star_vis > 0.01:
            climb_y = max(0.0, (t_s - 10.0) * 14.0)
            for sx, sy, rad, ph, scol in stars:
                tw = max(0.0, min(1.0, 0.55 + 0.45 * math.sin(t_s * 2.3 + ph)))
                c = tuple(max(0, min(255, int(ch * tw * star_vis))) for ch in scol)
                py = int((sy + climb_y * 0.15) % (HEIGHT * 0.88))
                px = int((sx - (cam_off[0] * 0.05)) % WIDTH)
                pygame.draw.circle(surface, c, (px, py), rad)

        # 3. Upward drifting binary streams
        bin_vis = _clamp01((t_s - 0.8) / 2.0) * (1.0 - 0.45 * _clamp01((t_s - 20.0) / 4.0))
        if bin_vis > 0.02:
            for m in binary_motes:
                gs = glyph_cache[(m["ch"], m["col"], m["sz"])].copy()
                gs.set_alpha(int(m["alpha"] * bin_vis))
                gx = int((m["x"] - cam_off[0] * 0.12) % WIDTH)
                surface.blit(gs, (gx, int(m["y"])))

        # 4. S01.2 + S01.3: Mount Algorithm silhouettes & glowing golden circuit trace
        if 4.0 <= t_s < 23.0:
            mtn_alpha = _clamp01((t_s - 4.0) / 2.2) * (1.0 - _clamp01((t_s - 19.5) / 3.0))
            climb_offset = max(0.0, (t_s - 11.0) * 72.0)
            if mtn_alpha > 0.02:
                # Far mountain SVG
                mf = mtn_far.copy()
                mf.set_alpha(int(215 * mtn_alpha))
                surface.blit(mf, (int(-cam_off[0] * 0.18), int(210 + climb_offset * 0.38 - cam_off[1] * 0.2)))

                # Mid mountain SVG
                mm = mtn_mid.copy()
                mm.set_alpha(int(235 * mtn_alpha))
                surface.blit(mm, (int(150 - cam_off[0] * 0.35), int(350 + climb_offset * 0.62 - cam_off[1] * 0.35)))

                # Golden circuit filaments tracing upward over the mountain
                trace_prog = _clamp01((t_s - 5.2) / 5.0)
                if trace_prog > 0.01:
                    circ_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                    for path in circuit_paths:
                        total_segs = len(path) - 1
                        f_segs = trace_prog * total_segs
                        for si in range(total_segs):
                            if f_segs <= si:
                                break
                            seg_u = min(1.0, f_segs - si)
                            p0 = (path[si][0] - cam_off[0] * 0.28, path[si][1] + climb_offset * 0.55)
                            p1_full = (path[si + 1][0] - cam_off[0] * 0.28, path[si + 1][1] + climb_offset * 0.55)
                            p1 = (_lerp(p0[0], p1_full[0], seg_u), _lerp(p0[1], p1_full[1], seg_u))
                            pygame.draw.line(circ_surf, (255, 200, 72, int(80 * mtn_alpha)), p0, p1, 7)
                            pygame.draw.line(circ_surf, (255, 232, 140, int(220 * mtn_alpha)), p0, p1, 2)
                            pygame.draw.circle(circ_surf, (255, 236, 165, int(210 * mtn_alpha)), (int(p1[0]), int(p1[1])), 4)
                    surface.blit(circ_surf, (0, 0))

        # 5. Volumetric digital clouds
        cloud_vis = _clamp01((t_s - 4.2) / 2.0)
        if cloud_vis > 0.02:
            cloud_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            climb_c = max(0.0, (t_s - 11.0) * 32.0)
            for cl in clouds:
                cx = (cl["x"] + t_s * cl["spd"] - cam_off[0] * 0.25) % (WIDTH + 500) - 250
                cy = (cl["y"] + climb_c * 0.35) % (HEIGHT + 160) - 80
                col = cl["col"]
                pygame.draw.ellipse(
                    cloud_surf,
                    (col[0], col[1], col[2], int(col[3] * cloud_vis)),
                    (int(cx), int(cy), int(cl["w"]), int(cl["h"])),
                )
            surface.blit(cloud_surf, (0, 0))

        # 6. S01.3: Floating stone platforms & ancient circuit ruins during climb
        if 10.5 <= t_s <= 22.5:
            ruin_vis = _clamp01((t_s - 10.5) / 1.5) * (1.0 - _clamp01((t_s - 20.5) / 2.0))
            climb_scroll = (t_s - 11.0) * 115.0
            if ruin_vis > 0.02:
                ruin_layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                for rf in floating_ruins:
                    rx = int(rf["x"] - cam_off[0] * rf["depth"])
                    ry = int(rf["base_y"] + climb_scroll * rf["depth"] + math.sin(t_s * 1.4 + rf["x"]) * 8.0)
                    rw, rh = int(rf["w"]), int(rf["h"])
                    if -140 < ry < HEIGHT + 140:
                        # Stone platform body + glowing circuit rim
                        pygame.draw.rect(ruin_layer, (18, 28, 52, int(230 * ruin_vis)), (rx, ry, rw, rh), border_radius=8)
                        pygame.draw.rect(ruin_layer, (70, 200, 255, int(190 * ruin_vis)), (rx, ry, rw, rh), 2, border_radius=8)
                        pygame.draw.line(
                            ruin_layer,
                            (255, 212, 85, int(210 * ruin_vis)),
                            (rx + 18, ry + rh // 2),
                            (rx + rw - 18, ry + rh // 2),
                            2,
                        )
                        # Perched ancient memory ruin block
                        mb = mem_ruin_surf.copy()
                        mb.set_alpha(int(200 * ruin_vis))
                        ruin_layer.blit(mb, (rx + rw // 2 - 64, ry - 86))
                        # Floating rune text
                        rt = rune_font.render(rf["rune"], True, (110, 235, 255))
                        rt.set_alpha(int(200 * ruin_vis))
                        ruin_layer.blit(rt, (rx + 16, ry - 26))
                surface.blit(ruin_layer, (0, 0))

        # 7. S01.4: Summit Pedestal + Floating Golden Crown (19.0s -> 30.0s)
        if t_s >= 19.0:
            summit_u = ease_in_out(_clamp01((t_s - 19.0) / 2.8))
            ped_y_offset = (1.0 - summit_u) * 260.0
            cx = WIDTH * 0.5 - cam_off[0] * 0.9
            ped_top_y = HEIGHT * 0.62 + ped_y_offset - cam_off[1] * 0.9

            # Radiant vertical summit beacon column behind crown
            beam_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            beam_w = int(280 + 40 * math.sin(t_s * 3.0))
            pygame.draw.rect(
                beam_surf,
                (255, 215, 95, int(26 * summit_u)),
                (int(cx - beam_w * 0.5), 0, beam_w, int(ped_top_y)),
            )
            pygame.draw.rect(
                beam_surf,
                (255, 240, 170, int(44 * summit_u)),
                (int(cx - 70), 0, 140, int(ped_top_y)),
            )
            surface.blit(beam_surf, (0, 0))

            # Summit peak stone plateau & tiered altar
            plat_pts = [
                (cx - 640, HEIGHT + 60),
                (cx - 430, ped_top_y + 90),
                (cx - 210, ped_top_y + 24),
                (cx + 210, ped_top_y + 24),
                (cx + 430, ped_top_y + 90),
                (cx + 640, HEIGHT + 60),
            ]
            pygame.draw.polygon(surface, (16, 22, 42), plat_pts)
            pygame.draw.lines(surface, (255, 208, 86), False, plat_pts[1:-1], 3)

            # Altar tiers
            pygame.draw.rect(surface, (22, 30, 56), (int(cx - 170), int(ped_top_y), 340, 34), border_radius=6)
            pygame.draw.rect(surface, (255, 212, 85), (int(cx - 170), int(ped_top_y), 340, 34), 2, border_radius=6)
            pygame.draw.rect(surface, (28, 38, 70), (int(cx - 115), int(ped_top_y - 26), 230, 28), border_radius=6)
            pygame.draw.rect(surface, (90, 215, 255), (int(cx - 115), int(ped_top_y - 26), 230, 28), 2, border_radius=6)

            # Concentric rotating energy rings around floating crown
            crown_x = cx
            crown_y = ped_top_y - 175 + math.sin(t_s * 2.5) * 9.0
            halo_surf = pygame.Surface((460, 460), pygame.SRCALPHA)
            h_cx, h_cy = 230, 230
            for rad, alpha_r, spd_r, col_r in (
                (150, 75, 0.9, (255, 212, 75)),
                (118, 120, -1.4, (90, 220, 255)),
                (86, 165, 2.0, (255, 235, 145)),
            ):
                pygame.draw.circle(halo_surf, (*col_r, int(alpha_r * summit_u)), (h_cx, h_cy), rad, 2)
                # Orbiting energy nodes
                for k in range(3):
                    a = t_s * spd_r + k * (math.tau / 3.0)
                    nx = int(h_cx + math.cos(a) * rad)
                    ny = int(h_cy + math.sin(a) * rad)
                    pygame.draw.circle(halo_surf, (*col_r, int(230 * summit_u)), (nx, ny), 5)
            surface.blit(halo_surf, halo_surf.get_rect(center=(int(crown_x), int(crown_y))))

            # Floating Golden Crown SVG
            cs = crown_surf.copy()
            cs.set_alpha(int(255 * summit_u))
            surface.blit(cs, cs.get_rect(center=(int(crown_x), int(crown_y))))

        # 8. VFX particles & bright-pass bloom
        vfx.render(surface, camera_offset=cam_off)
        apply_bloom(surface, threshold=160, intensity=0.62, blur_sigma=8.0)

        # 9. Camera zoom / trauma shake / flash / fade
        cam.apply_to_frame(surface)

        if 24.0 <= t_s < 24.3:
            flash_a = int(110 * (1.0 - (t_s - 24.0) / 0.3))
            if flash_a > 1:
                fl = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                fl.fill((255, 225, 130, flash_a))
                surface.blit(fl, (0, 0))

        if fade_alpha > 0.01:
            fd = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            fd.fill((0, 0, 0, int(fade_alpha * 255)))
            surface.blit(fd, (0, 0))

        # 10. Screen-space HUD: Title Card (S01.4 @ 24.0s+) & Narrator Subtitles
        if t_s >= 24.0:
            t_prog = _clamp01((t_s - 24.0) / 0.55)
            slam_alpha = ease_out_back(t_prog)
            # Subtle golden scrim behind title for high readability
            scrim = pygame.Surface((WIDTH, 280), pygame.SRCALPHA)
            scrim.fill((6, 10, 22, int(135 * min(1.0, t_prog * 2.0))))
            surface.blit(scrim, (0, int(HEIGHT * 0.50)))
            draw_title_overlay(
                surface,
                "THE GREATEST PROGRAMMING LANGUAGE OF ALL TIME",
                subtitle="EIGHT CHALLENGERS  •  ONE MOUNTAIN  •  ONE CROWN",
                alpha=min(1.0, slam_alpha) * (1.0 - _clamp01((t_s - 29.6) / 0.4)),
                accent=(255, 214, 72),
                y_center=int(HEIGHT * 0.64),
            )

        # Narrator subtitles synced to voice_manifest / lipsync
        active = lipsync.active_scene_lines(SCENE_ID, t_s)
        for role, sample in active:
            if role == "narrator":
                fade_in_l = min(1.0, sample.line_progress * 6.0)
                fade_out_l = min(1.0, (1.0 - sample.line_progress) * 6.0)
                draw_subtitle_bar(
                    surface,
                    sample.callout_text or sample.text,
                    speaker_label="NARRATOR",
                    accent_color=(210, 228, 250),
                    alpha=min(fade_in_l, fade_out_l),
                )

    return render_frame


def main() -> None:
    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    SCENES_RENDER_DIR.mkdir(parents=True, exist_ok=True)

    raw_mp4 = SCENES_RENDER_DIR / "scene_01_raw.mp4"
    final_mp4 = SCENES_RENDER_DIR / "scene_01.mp4"
    audio_wav = AUDIO_DIR / "scenes" / "scene_01.wav"
    keyframes = [90, 240, 450, 735, 860]

    render_fn = build_scene_01_renderer()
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
        keyframe_prefix="scene_01",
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

    print("Scene 01 render complete:")
    for k, v in stats.items():
        print(f"  {k}: {v}")
    print(f"  final_mp4: {final_mp4}")


if __name__ == "__main__":
    main()
