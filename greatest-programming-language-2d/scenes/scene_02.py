"""Scene 02: The Challengers Arrive (0:30 - 1:15, 1350 frames @ 30fps, 1920x1080)."""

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
    draw_intro_badge,
    draw_speech_callout,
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

SCENE_ID = "scene_02"
DURATION_S = 45.0
TOTAL_FRAMES = 1350  # 45.0s @ 30fps

PAD_X: Dict[str, float] = {
    "c": 195.0,
    "java": 405.0,
    "python": 615.0,
    "cpp": 835.0,
    "javascript": 1055.0,
    "go": 1265.0,
    "csharp": 1475.0,
    "rust": 1690.0,
}

# Arrival times (scene-local seconds)
ARRIVAL_T: Dict[str, float] = {
    "cpp": 0.3,
    "python": 5.8,
    "java": 10.6,
    "javascript": 15.3,
    "go": 20.2,
    "csharp": 24.7,
    "rust": 29.5,
    "c": 33.3,
}


def _clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _draw_landing_pads(
    surface: pygame.Surface,
    t_s: float,
    ground_y: int,
    cam_off: Tuple[float, float],
) -> None:
    """Draw 8 glowing cyber-obsidian landing pads along the courtyard floor."""
    pad_surf = pygame.Surface((WIDTH, 160), pygame.SRCALPHA)
    py = 42
    for cid, px in PAD_X.items():
        spec = get_character_spec(cid)
        arrived = t_s >= ARRIVAL_T[cid]
        pulse = 0.65 + 0.35 * math.sin(t_s * 3.2 + px * 0.01)
        sx = int(px - cam_off[0])
        col = spec.glow_color if arrived else (70, 110, 155)
        alpha_ring = int((195 if arrived else 85) * pulse)
        rect = pygame.Rect(sx - 68, py - 14, 136, 28)
        pygame.draw.ellipse(pad_surf, (12, 18, 34, 210), rect)
        pygame.draw.ellipse(pad_surf, (*col, alpha_ring), rect, 3)
        inner = rect.inflate(-32, -10)
        pygame.draw.ellipse(pad_surf, (*col, int(alpha_ring * 0.55)), inner, 2)
    surface.blit(pad_surf, (0, ground_y - py))


def _draw_holo_wrist_code(surface: pygame.Surface, x: float, y: float, alpha: float) -> None:
    """Python's floating holographic code window."""
    if alpha <= 0.05:
        return
    w, h = 112, 64
    card = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(card, (12, 28, 52, int(205 * alpha)), (0, 0, w, h), border_radius=8)
    pygame.draw.rect(card, (90, 215, 255, int(235 * alpha)), (0, 0, w, h), 2, border_radius=8)
    for idx, (lw, col) in enumerate(((72, (255, 212, 59)), (52, (90, 220, 255)), (84, (140, 245, 190)), (44, (255, 212, 59)))):
        pygame.draw.line(card, (*col, int(230 * alpha)), (12, 14 + idx * 12), (12 + lw, 14 + idx * 12), 3)
    surface.blit(card, (int(x), int(y)))


def _draw_csharp_holo_platform(surface: pygame.Surface, cx: float, cy: float, alpha: float, t_s: float) -> None:
    """Sleek purple hexagonal holographic platform for C#'s entrance."""
    if alpha <= 0.02:
        return
    surf = pygame.Surface((220, 70), pygame.SRCALPHA)
    pts = [(28, 18), (192, 18), (212, 35), (192, 52), (28, 52), (8, 35)]
    pygame.draw.polygon(surf, (48, 18, 78, int(190 * alpha)), pts)
    pygame.draw.polygon(surf, (205, 125, 255, int(245 * alpha)), pts, 3)
    # Scanlines
    scan_x = int(20 + ((t_s * 140) % 175))
    pygame.draw.line(surf, (240, 200, 255, int(180 * alpha)), (scan_x, 20), (scan_x, 50), 2)
    surface.blit(surf, surf.get_rect(center=(int(cx), int(cy))))


def _draw_c_rune_circle(surface: pygame.Surface, cx: float, cy: float, progress: float, t_s: float) -> None:
    """Ancient emerald rune transport circle for C."""
    if progress <= 0.01 or progress >= 1.0:
        return
    fade = min(1.0, progress * 3.5) * min(1.0, (1.0 - progress) * 3.0)
    surf = pygame.Surface((260, 260), pygame.SRCALPHA)
    h = 130
    pygame.draw.ellipse(surf, (0, 210, 105, int(55 * fade)), (20, 175, 220, 56))
    pygame.draw.ellipse(surf, (90, 255, 165, int(230 * fade)), (20, 175, 220, 56), 3)
    # Rising vertical energy curtain + orbiting rune diamonds
    curtain_h = int(170 * fade)
    pygame.draw.rect(surf, (46, 204, 113, int(35 * fade)), (46, 200 - curtain_h, 168, curtain_h))
    for k in range(6):
        ang = t_s * 2.8 + k * (math.tau / 6.0)
        rx = int(h + math.cos(ang) * 86)
        ry = int(198 - (progress * 140 + k * 22) % 150 + math.sin(ang) * 14)
        pts = [(rx, ry - 8), (rx + 7, ry), (rx, ry + 8), (rx - 7, ry)]
        pygame.draw.polygon(surf, (148, 255, 190, int(235 * fade)), pts)
    surface.blit(surf, surf.get_rect(center=(int(cx), int(cy - 90))))


def build_scene_02_renderer():
    ensure_pygame_initialized()
    rng = random.Random(202)
    bg = BackgroundRenderer(seed=202)
    cam = Camera2D(x=WIDTH * 0.5, y=HEIGHT * 0.5, zoom=1.0)
    vfx = VFXManager(seed=202)
    trails = CharacterTrailBuffer(max_len=8)
    lipsync = LipSyncEngine()

    vfx.enable_binary_rain(count=42, color=(55, 195, 240))
    gate_bg_surf = get_svg_surface("mechanical_gate", 520, 416, alpha=145)
    ground_y = int(HEIGHT * 0.805)

    # Track one-shot VFX triggers by key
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
        # Camera choreography & one-shot VFX triggers across S02.1 .. S02.9
        # ------------------------------------------------------------------
        fade_alpha = 0.0
        if t_s < 0.6:
            fade_alpha = 1.0 - _clamp01(t_s / 0.6)

        if t_s < 5.8:
            # S02.1: C++ meteor drop
            cam.pan_to(WIDTH * 0.50 if t_s < 1.2 else PAD_X["cpp"] + 60, HEIGHT * 0.51, zoom=1.02 if t_s < 1.2 else 1.22)
            if t_s >= 1.2 and trigger_once("cpp_land"):
                cam.add_trauma(0.68)
                cam.trigger_impact_frame(frames=2, invert=False)
                vfx.emit_shockwave(PAD_X["cpp"], ground_y - 12, color=(45, 165, 255), max_radius=280.0, life=0.45, thickness=9.0)
                vfx.emit_shockwave(PAD_X["cpp"], ground_y - 12, color=(190, 240, 255), max_radius=170.0, life=0.30, thickness=5.0)
                vfx.emit_dust(PAD_X["cpp"], ground_y, count=18, color=(130, 155, 190), spread=220.0, life=0.65)
                vfx.emit_sparks(PAD_X["cpp"], ground_y - 30, count=28, color=(90, 200, 255), speed=580.0)
            if 1.6 <= t_s <= 2.2 and frame_idx % 5 == 0:
                vfx.emit_sparks(PAD_X["cpp"] + 15, ground_y - 105, count=5, color=(120, 225, 255), speed=240.0, life=0.28)

        elif t_s < 10.6:
            # S02.2: Python portal entrance + banter with C++
            cam.pan_to((PAD_X["python"] + PAD_X["cpp"]) * 0.5, HEIGHT * 0.52, zoom=1.20)
            if t_s >= 5.8 and trigger_once("py_portal"):
                vfx.emit_portal(PAD_X["python"] - 18, ground_y - 115, color=(65, 195, 255), radius=94.0, life=1.7)
                vfx.emit_portal(PAD_X["python"] - 18, ground_y - 115, color=(255, 212, 59), radius=68.0, life=1.35)
                vfx.emit_sparks(PAD_X["python"] - 18, ground_y - 115, count=22, color=(255, 218, 82), speed=320.0, life=0.55)

        elif t_s < 15.3:
            # S02.3: Java fiery sword drop
            cam.pan_to(PAD_X["java"] + 70, HEIGHT * 0.52, zoom=1.22)
            if t_s >= 11.4 and trigger_once("java_land"):
                cam.add_trauma(0.45)
                vfx.emit_shockwave(PAD_X["java"], ground_y - 10, color=(255, 115, 45), max_radius=220.0, life=0.40, thickness=8.0)
                vfx.emit_sparks(PAD_X["java"], ground_y - 24, count=30, color=(255, 158, 44), speed=520.0, life=0.55)
                vfx.emit_dust(PAD_X["java"], ground_y, count=12, color=(150, 110, 95), spread=170.0)

        elif t_s < 20.2:
            # S02.4: JavaScript electrical explosion + glitch clones
            cam.pan_to(PAD_X["javascript"] + 30, HEIGHT * 0.52, zoom=1.22)
            if t_s >= 15.5 and trigger_once("js_boom"):
                cam.add_trauma(0.52)
                cam.trigger_impact_frame(frames=1, invert=False)
                vfx.emit_explosion(PAD_X["javascript"], ground_y - 80, color=(255, 205, 35), scale=1.45)
                vfx.emit_lightning(PAD_X["javascript"] - 95, ground_y - 210, PAD_X["javascript"] + 85, ground_y - 20, color=(255, 230, 55), thickness=3.8, branches=3, life=0.25)
            if 16.2 <= t_s <= 19.8 and frame_idx % 6 == 0:
                vfx.emit_lightning(
                    PAD_X["javascript"] + rng.uniform(-50, 50),
                    ground_y - 170,
                    PAD_X["javascript"] + rng.uniform(-60, 60),
                    ground_y - 40,
                    color=(255, 224, 48),
                    thickness=2.2,
                    branches=1,
                    life=0.14,
                )

        elif t_s < 24.7:
            # S02.5: Go whip-pan cyan sprint streak + JS dialogue
            cam.pan_to((PAD_X["javascript"] + PAD_X["go"]) * 0.5, HEIGHT * 0.52, zoom=1.22)
            if 20.2 <= t_s < 21.05:
                if frame_idx % 2 == 0:
                    vfx.emit_speed_lines(count=12, color=(60, 232, 255), direction=(-1.0, 0.0), life=0.16)
                    vfx.emit_sparks(PAD_X["go"] - (21.0 - t_s) * 900, ground_y - 45, count=6, color=(0, 220, 255), speed=320.0, life=0.26)
            if t_s >= 21.05 and trigger_once("go_skid"):
                cam.add_trauma(0.28)
                vfx.emit_dust(PAD_X["go"], ground_y, count=14, color=(130, 235, 255), dir_x=1.0, spread=110.0, life=0.45)
                vfx.emit_shockwave(PAD_X["go"], ground_y - 14, color=(0, 215, 255), max_radius=130.0, life=0.28, thickness=5.0)

        elif t_s < 29.5:
            # S02.6: C# holographic platform descent
            cam.pan_to(PAD_X["csharp"] - 60, HEIGHT * 0.51, zoom=1.20)
            if t_s >= 25.0 and trigger_once("cs_holo"):
                vfx.emit_sparks(PAD_X["csharp"], ground_y - 140, count=20, color=(195, 110, 255), speed=260.0, gravity=120.0, life=0.6)
            if t_s >= 26.2 and trigger_once("cs_blade"):
                vfx.emit_shockwave(PAD_X["csharp"], ground_y - 110, color=(195, 110, 255), max_radius=145.0, life=0.30, thickness=5.0)

        elif t_s < 33.3:
            # S02.7: Rust smoke + shield slam
            cam.pan_to(PAD_X["rust"] - 110, HEIGHT * 0.52, zoom=1.22)
            if 29.5 <= t_s < 30.8 and frame_idx % 2 == 0:
                vfx.emit_dust(PAD_X["rust"] + rng.uniform(-55, 55), ground_y - rng.uniform(0, 65), count=5, color=(115, 108, 104), spread=120.0, life=0.75)
            if t_s >= 30.65 and trigger_once("rust_slam"):
                cam.add_trauma(0.45)
                vfx.emit_shockwave(PAD_X["rust"], ground_y - 20, color=(255, 128, 60), max_radius=210.0, life=0.38, thickness=8.0)
                vfx.emit_sparks(PAD_X["rust"], ground_y - 40, count=26, color=(255, 155, 70), speed=460.0, life=0.45)

        elif t_s < 38.2:
            # S02.8: C ancient emerald rune transport
            cam.pan_to(PAD_X["c"] + 155, HEIGHT * 0.52, zoom=1.22)
            if 33.4 <= t_s <= 35.1 and frame_idx % 4 == 0:
                vfx.emit_sparks(
                    PAD_X["c"] + rng.uniform(-48, 48),
                    ground_y - 10,
                    count=4,
                    color=(72, 238, 142),
                    speed=160.0,
                    gravity=-180.0,
                    life=0.65,
                )

        else:
            # S02.9: Wide line-up pan -> Go sprinter crouch -> tilt up toward Starting Gate
            if t_s < 40.0:
                u = ease_in_out((t_s - 38.2) / 1.8)
                cam.pan_to(_lerp(WIDTH * 0.42, WIDTH * 0.52, u), HEIGHT * 0.50, zoom=1.0)
            elif t_s < 42.6:
                cam.pan_to(PAD_X["go"] - 40, HEIGHT * 0.53, zoom=1.28)
                if frame_idx % 4 == 0:
                    vfx.emit_sparks(PAD_X["go"] - 25, ground_y - 20, count=4, color=(40, 228, 255), speed=260.0, life=0.25)
            else:
                u = ease_in_out((t_s - 42.6) / 2.4)
                cam.pan_to(_lerp(PAD_X["go"] - 40, WIDTH * 0.5, u), _lerp(HEIGHT * 0.53, HEIGHT * 0.41, u), zoom=_lerp(1.28, 1.02, u))

        scaled_dt = cam.update(raw_dt, stiffness=6.5)
        vfx.update(scaled_dt)
        cam_off = cam.get_world_offset()

        # ------------------------------------------------------------------
        # Background + Distant Starting Gate Silhouette + 8 Pads
        # ------------------------------------------------------------------
        bg.render(surface, theme="arena_gate", time_s=t_s, camera_x=cam_off[0])
        vfx.render_background_fx(surface)

        # Towering distant mechanical starting gate silhouette at arena horizon
        gate_rect = gate_bg_surf.get_rect(midbottom=(int(WIDTH * 0.5 - cam_off[0] * 0.45), ground_y + 16))
        surface.blit(gate_bg_surf, gate_rect)
        _draw_landing_pads(surface, t_s, ground_y, cam_off)

        # ------------------------------------------------------------------
        # Character Pose & Position Solver for all 8 competitors
        # ------------------------------------------------------------------
        chars_to_draw: List[Tuple[str, object, float]] = []
        solved_map: Dict[str, object] = {}

        # Active dialogue lip-sync lookup for scene_02
        active_lines = dict(lipsync.active_scene_lines(SCENE_ID, t_s))

        # 1. C++ (arrives 0.3s, drops 0.3->1.2s, lands 1.2->2.0s)
        if t_s >= ARRIVAL_T["cpp"]:
            wx = PAD_X["cpp"]
            wy = float(ground_y)
            if t_s < 1.2:
                u = (t_s - 0.3) / 0.9
                wy = _lerp(-180.0, float(ground_y), u * u)
                action, phase = "fall", u
            elif t_s < 2.1:
                action, phase = "land", (t_s - 1.2) / 0.9
            elif "cpp" in active_lines:
                action, phase = "talk", (t_s * 1.4) % 1.0
            elif 39.2 <= t_s:
                action, phase = "punch" if 42.5 <= t_s <= 43.3 else "idle", ((t_s - 42.5) / 0.8 if 42.5 <= t_s <= 43.3 else t_s % 1.0)
            else:
                action, phase = "idle", (t_s * 0.8) % 1.0
            facing = -1 if 6.0 <= t_s <= 10.6 else 1
            pose = get_pose(action, phase, char_id="cpp", intensity=1.08)
            if "cpp" in active_lines:
                ls = active_lines["cpp"]
                pose.mouth_open = ls.mouth_open
                pose.mouth_shape = ls.mouth_shape
            skel = solve_skeleton("cpp", pose, wx, wy, facing=facing, scale=1.06, time_s=t_s)
            solved_map["cpp"] = skel
            chars_to_draw.append(("cpp", skel, 1.0))

        # 2. Python (arrives 5.8s via portal, steps out 5.9->7.1s)
        if t_s >= ARRIVAL_T["python"]:
            wx = PAD_X["python"]
            wy = float(ground_y)
            alpha_p = _clamp01((t_s - 5.9) / 0.5)
            if t_s < 7.2:
                wx = _lerp(PAD_X["python"] - 26, PAD_X["python"], ease_in_out(_clamp01((t_s - 5.9) / 1.1)))
                action, phase = "portal_step", _clamp01((t_s - 5.9) / 1.3)
            elif "python" in active_lines:
                action, phase = "talk", (t_s * 1.35) % 1.0
            else:
                action, phase = "idle", (t_s * 0.7) % 1.0
            pose = get_pose(action, phase, char_id="python", intensity=1.02)
            if "python" in active_lines:
                ls = active_lines["python"]
                pose.mouth_open = ls.mouth_open
                pose.mouth_shape = ls.mouth_shape
            skel = solve_skeleton("python", pose, wx, wy, facing=1, scale=1.02, time_s=t_s)
            solved_map["python"] = skel
            chars_to_draw.append(("python", skel, alpha_p))

        # 3. Java (arrives 10.6s fiery drop -> 11.4s sword slam)
        if t_s >= ARRIVAL_T["java"]:
            wx = PAD_X["java"]
            wy = float(ground_y)
            if t_s < 11.4:
                u = (t_s - 10.6) / 0.8
                wy = _lerp(-220.0, float(ground_y), u * u)
                action, phase = "jump", 0.55
            elif t_s < 12.4:
                action, phase = "sword_slash", (t_s - 11.4) / 1.0
            elif "java" in active_lines:
                action, phase = "talk", (t_s * 1.2) % 1.0
            else:
                action, phase = "idle", (t_s * 0.65) % 1.0
            pose = get_pose(action, phase, char_id="java", intensity=1.05)
            if "java" in active_lines:
                ls = active_lines["java"]
                pose.mouth_open = ls.mouth_open
                pose.mouth_shape = ls.mouth_shape
            skel = solve_skeleton("java", pose, wx, wy, facing=1, scale=1.04, time_s=t_s)
            solved_map["java"] = skel
            chars_to_draw.append(("java", skel, 1.0))

        # 4. JavaScript (arrives 15.5s via electrical explosion + 2 glitch clones)
        if t_s >= 15.5:
            wx = PAD_X["javascript"]
            wy = float(ground_y)
            if t_s < 16.5:
                u = (t_s - 15.5) / 1.0
                wy = float(ground_y) - math.sin(u * math.pi) * 90.0
                action, phase = "crash", u
            elif t_s < 17.2:
                action, phase = "land", (t_s - 16.5) / 0.7
            elif "javascript" in active_lines:
                action, phase = "talk", (t_s * 1.8) % 1.0
            else:
                action, phase = "idle", (t_s * 1.1) % 1.0
            js_facing = 1 if 21.0 <= t_s <= 25.0 else (1 if t_s >= 38.0 else -1)
            pose = get_pose(action, phase, char_id="javascript", intensity=1.08)
            if "javascript" in active_lines:
                ls = active_lines["javascript"]
                pose.mouth_open = ls.mouth_open
                pose.mouth_shape = ls.mouth_shape
            skel = solve_skeleton("javascript", pose, wx, wy, facing=js_facing, scale=1.0, time_s=t_s)
            solved_map["javascript"] = skel
            chars_to_draw.append(("javascript", skel, 1.0))

            # Glitch clones pop in and out during S02.4 (16.3s - 17.8s)
            if 16.3 <= t_s <= 17.8:
                glitch_a = 0.48 * math.sin(_clamp01((t_s - 16.3) / 1.5) * math.pi)
                if glitch_a > 0.05:
                    for off_x, g_act in ((-76.0, "celebrate"), (78.0, "dodge")):
                        jit = math.sin(t_s * 55.0 + off_x) * 6.0
                        gp = get_pose(g_act, (t_s * 1.7) % 1.0, char_id="javascript")
                        g_skel = solve_skeleton("javascript", gp, wx + off_x + jit, float(ground_y), facing=1, scale=0.96, time_s=t_s)
                        chars_to_draw.append(("javascript_glitch", g_skel, glitch_a))

        # 5. Go (zips around perimeter 20.2->21.05s, skids beside JS)
        if t_s >= ARRIVAL_T["go"]:
            wy = float(ground_y)
            if t_s < 21.05:
                u = (t_s - 20.2) / 0.85
                # Zip from far left across to PAD_X["go"] + 160 then whip back to PAD_X["go"]
                if u < 0.65:
                    wx = _lerp(-140.0, PAD_X["go"] + 210.0, ease_in_out(u / 0.65))
                    facing_go = 1
                else:
                    wx = _lerp(PAD_X["go"] + 210.0, PAD_X["go"], ease_out_back((u - 0.65) / 0.35))
                    facing_go = -1
                action, phase = "sprint_boost", (t_s * 3.6) % 1.0
            elif "go" in active_lines:
                wx = PAD_X["go"]
                facing_go = -1 if t_s < 25.0 else 1
                action, phase = "sprint_boost" if t_s >= 40.0 else "talk", (t_s * 1.7) % 1.0
            elif t_s >= 39.8:
                wx = PAD_X["go"]
                facing_go = 1
                action, phase = "sprint_boost", 0.25 + 0.1 * math.sin(t_s * 6.0)
            else:
                wx = PAD_X["go"]
                facing_go = -1 if t_s < 25.5 else 1
                action, phase = "idle", (t_s * 0.9) % 1.0
            pose = get_pose(action, phase, char_id="go", intensity=1.05)
            if "go" in active_lines:
                ls = active_lines["go"]
                pose.mouth_open = ls.mouth_open
                pose.mouth_shape = ls.mouth_shape
            skel = solve_skeleton("go", pose, wx, wy, facing=facing_go, scale=1.0, time_s=t_s)
            solved_map["go"] = skel
            chars_to_draw.append(("go", skel, 1.0))

        # 6. C# (materializes on holo platform at 24.7s, steps down 25.1->26.4s)
        if t_s >= ARRIVAL_T["csharp"]:
            wx = PAD_X["csharp"]
            if t_s < 25.9:
                u = ease_in_out(_clamp01((t_s - 24.9) / 1.0))
                plat_y = _lerp(ground_y - 145.0, float(ground_y), u)
                _draw_csharp_holo_platform(surface, wx - cam_off[0], plat_y - cam_off[1], alpha=min(1.0, (t_s - 24.7) * 3.0), t_s=t_s)
                wy = plat_y
                action, phase = "idle" if t_s < 25.2 else "walk", (t_s * 1.2) % 1.0
                alpha_cs = _clamp01((t_s - 24.7) / 0.45)
            elif t_s < 26.8:
                wy = float(ground_y)
                action, phase = "sword_slash", (t_s - 25.9) / 0.9
                alpha_cs = 1.0
            elif "csharp" in active_lines:
                wy = float(ground_y)
                action, phase = "talk", (t_s * 1.3) % 1.0
                alpha_cs = 1.0
            else:
                wy = float(ground_y)
                action, phase = "idle", (t_s * 0.8) % 1.0
                alpha_cs = 1.0
            pose = get_pose(action, phase, char_id="csharp", intensity=1.03)
            if "csharp" in active_lines:
                ls = active_lines["csharp"]
                pose.mouth_open = ls.mouth_open
                pose.mouth_shape = ls.mouth_shape
            skel = solve_skeleton("csharp", pose, wx, wy, facing=-1, scale=1.02, time_s=t_s)
            solved_map["csharp"] = skel
            chars_to_draw.append(("csharp", skel, alpha_cs))

        # 7. Rust (emerges from smoke 29.9s, slams shield at 30.65s)
        if t_s >= 29.9:
            wx = PAD_X["rust"]
            wy = float(ground_y)
            alpha_r = _clamp01((t_s - 29.9) / 0.6)
            if t_s < 30.65:
                action, phase = "shield_bash", (t_s - 29.9) / 0.75
            elif t_s < 31.6:
                action, phase = "block", 0.5
            elif "rust" in active_lines:
                action, phase = "talk", (t_s * 1.1) % 1.0
            else:
                action, phase = "block" if t_s >= 41.5 else "idle", (t_s * 0.7) % 1.0
            pose = get_pose(action, phase, char_id="rust", intensity=1.05)
            if "rust" in active_lines:
                ls = active_lines["rust"]
                pose.mouth_open = ls.mouth_open
                pose.mouth_shape = ls.mouth_shape
            skel = solve_skeleton("rust", pose, wx, wy, facing=-1, scale=1.04, time_s=t_s)
            solved_map["rust"] = skel
            chars_to_draw.append(("rust", skel, alpha_r))

        # 8. C (ancient emerald rune transport 33.3s -> 35.1s)
        if t_s >= ARRIVAL_T["c"]:
            wx = PAD_X["c"]
            wy = float(ground_y)
            if t_s < 35.4:
                _draw_c_rune_circle(surface, wx - cam_off[0], ground_y - cam_off[1], (t_s - 33.3) / 2.1, t_s)
            alpha_c = _clamp01((t_s - 33.9) / 0.9)
            if t_s < 35.4:
                action, phase = "walk", (t_s * 0.9) % 1.0
            elif "c_lang" in active_lines:
                action, phase = "talk", (t_s * 1.1) % 1.0
            else:
                action, phase = "idle", (t_s * 0.5) % 1.0
            pose = get_pose(action, phase, char_id="c", intensity=1.0)
            if "c_lang" in active_lines:
                ls = active_lines["c_lang"]
                pose.mouth_open = ls.mouth_open
                pose.mouth_shape = ls.mouth_shape
            if alpha_c > 0.02:
                skel = solve_skeleton("c", pose, wx, wy, facing=1, scale=0.98, time_s=t_s)
                solved_map["c_lang"] = skel
                chars_to_draw.append(("c", skel, alpha_c))

        # Render all active characters
        for key, skel, calpha in chars_to_draw:
            use_trail = trails if key in ("go", "cpp", "java") else None
            render_character(
                surface,
                skel,
                camera_offset=cam_off,
                time_s=t_s,
                alpha=calpha,
                trail_buffer=use_trail,
                char_key=key,
            )

        # Python holographic wrist window during his entrance
        if 6.7 <= t_s <= 10.6 and "python" in solved_map:
            py_sk = solved_map["python"]
            hw_a = min(1.0, (t_s - 6.7) * 3.0) * min(1.0, (10.6 - t_s) * 2.5)
            _draw_holo_wrist_code(surface, py_sk.r_hand[0] - cam_off[0] + 14, py_sk.r_hand[1] - cam_off[1] - 72, hw_a)

        vfx.render(surface, camera_offset=cam_off)
        apply_bloom(surface, threshold=168, intensity=0.58, blur_sigma=7.5)
        cam.apply_to_frame(surface)

        if fade_alpha > 0.01:
            fd = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            fd.fill((0, 0, 0, int(fade_alpha * 255)))
            surface.blit(fd, (0, 0))

        # ------------------------------------------------------------------
        # Screen-space Intro Nameplates & Lip-Synced Speech Callouts
        # ------------------------------------------------------------------
        intro_windows = [
            ("cpp", 1.3, 4.3),
            ("python", 6.2, 9.2),
            ("java", 11.5, 14.4),
            ("javascript", 16.2, 19.2),
            ("go", 21.1, 23.7),
            ("csharp", 25.7, 28.6),
            ("rust", 30.7, 33.2),
            ("c", 34.8, 37.7),
        ]
        for cid, t0, t1 in intro_windows:
            if t0 <= t_s <= t1:
                draw_intro_badge(surface, cid, pos=(72, 74), progress=(t_s - t0) / (t1 - t0))

        # Speech callouts anchored above active speaker's head
        for role, sample in active_lines.items():
            sk = solved_map.get(role)
            if sk is not None:
                hx, hy = cam.world_to_screen(*sk.head)
                draw_speech_callout(
                    surface,
                    (hx, hy),
                    sample.callout_text or sample.text,
                    speaker=role,
                    speaker_label=sample.speaker_label,
                    progress=sample.line_progress,
                )

    return render_frame


def main() -> None:
    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    SCENES_RENDER_DIR.mkdir(parents=True, exist_ok=True)

    raw_mp4 = SCENES_RENDER_DIR / "scene_02_raw.mp4"
    final_mp4 = SCENES_RENDER_DIR / "scene_02.mp4"
    audio_wav = AUDIO_DIR / "scenes" / "scene_02.wav"
    keyframes = [105, 255, 405, 555, 670, 830, 965, 1110, 1235]

    render_fn = build_scene_02_renderer()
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
        keyframe_prefix="scene_02",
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

    print("Scene 02 render complete:")
    for k, v in stats.items():
        print(f"  {k}: {v}")
    print(f"  final_mp4: {final_mp4}")


if __name__ == "__main__":
    main()
