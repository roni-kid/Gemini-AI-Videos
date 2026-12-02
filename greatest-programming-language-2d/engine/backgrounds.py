"""Multi-layer parallax Mount Algorithm dark digital-fantasy world backgrounds."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import pygame

from engine.config import HEIGHT, RGB, WIDTH

try:
    from engine.svg_cache import get_svg_surface as _get_svg_surface
except Exception:
    _get_svg_surface = None


THEME_NAMES = (
    "intro_mountain",
    "arena_gate",
    "speed_trial",
    "memory_forest",
    "ai_storm",
    "narrow_cliff",
    "stormy_ascent",
    "golden_summit",
    "credits",
    "post_credit",
)


@dataclass
class _ThemePalette:
    sky_top: RGB
    sky_bot: RGB
    horizon_glow: RGB
    far_ridge: RGB
    mid_ridge: RGB
    near_ground: RGB
    circuit_accent: RGB
    star_alpha: int = 180
    storm_intensity: float = 0.0
    golden_beacon: bool = False


_PALETTES: Dict[str, _ThemePalette] = {
    "intro_mountain": _ThemePalette(
        sky_top=(6, 10, 26),
        sky_bot=(18, 32, 72),
        horizon_glow=(55, 130, 240),
        far_ridge=(14, 22, 48),
        mid_ridge=(20, 32, 68),
        near_ground=(12, 18, 36),
        circuit_accent=(70, 190, 255),
        star_alpha=215,
        golden_beacon=True,
    ),
    "arena_gate": _ThemePalette(
        sky_top=(8, 12, 28),
        sky_bot=(22, 38, 82),
        horizon_glow=(64, 165, 255),
        far_ridge=(16, 24, 52),
        mid_ridge=(24, 34, 66),
        near_ground=(16, 22, 40),
        circuit_accent=(56, 210, 255),
        star_alpha=180,
    ),
    "speed_trial": _ThemePalette(
        sky_top=(7, 16, 36),
        sky_bot=(16, 48, 88),
        horizon_glow=(40, 215, 235),
        far_ridge=(14, 30, 60),
        mid_ridge=(20, 44, 78),
        near_ground=(14, 26, 48),
        circuit_accent=(0, 225, 255),
        star_alpha=150,
    ),
    "memory_forest": _ThemePalette(
        sky_top=(8, 14, 24),
        sky_bot=(14, 42, 46),
        horizon_glow=(46, 204, 130),
        far_ridge=(12, 26, 36),
        mid_ridge=(16, 38, 44),
        near_ground=(10, 22, 28),
        circuit_accent=(60, 240, 160),
        star_alpha=130,
    ),
    "ai_storm": _ThemePalette(
        sky_top=(14, 8, 28),
        sky_bot=(38, 16, 62),
        horizon_glow=(215, 65, 165),
        far_ridge=(22, 14, 42),
        mid_ridge=(32, 18, 56),
        near_ground=(16, 12, 30),
        circuit_accent=(255, 85, 160),
        star_alpha=110,
        storm_intensity=0.7,
    ),
    "narrow_cliff": _ThemePalette(
        sky_top=(10, 14, 30),
        sky_bot=(28, 34, 68),
        horizon_glow=(255, 145, 70),
        far_ridge=(18, 22, 46),
        mid_ridge=(26, 30, 58),
        near_ground=(16, 18, 34),
        circuit_accent=(255, 160, 64),
        star_alpha=170,
        storm_intensity=0.35,
    ),
    "stormy_ascent": _ThemePalette(
        sky_top=(8, 10, 22),
        sky_bot=(32, 28, 64),
        horizon_glow=(120, 180, 255),
        far_ridge=(16, 18, 38),
        mid_ridge=(24, 26, 50),
        near_ground=(12, 14, 28),
        circuit_accent=(135, 210, 255),
        star_alpha=90,
        storm_intensity=1.0,
        golden_beacon=True,
    ),
    "golden_summit": _ThemePalette(
        sky_top=(14, 18, 46),
        sky_bot=(58, 44, 72),
        horizon_glow=(255, 200, 75),
        far_ridge=(26, 26, 56),
        mid_ridge=(38, 34, 68),
        near_ground=(24, 24, 44),
        circuit_accent=(255, 212, 75),
        star_alpha=200,
        golden_beacon=True,
    ),
    "credits": _ThemePalette(
        sky_top=(4, 6, 16),
        sky_bot=(14, 22, 48),
        horizon_glow=(80, 150, 240),
        far_ridge=(10, 14, 32),
        mid_ridge=(14, 20, 42),
        near_ground=(8, 12, 24),
        circuit_accent=(90, 180, 255),
        star_alpha=230,
    ),
    "post_credit": _ThemePalette(
        sky_top=(3, 4, 10),
        sky_bot=(12, 14, 24),
        horizon_glow=(215, 175, 70),
        far_ridge=(8, 10, 20),
        mid_ridge=(12, 14, 26),
        near_ground=(6, 8, 14),
        circuit_accent=(230, 188, 76),
        star_alpha=180,
    ),
}


class BackgroundRenderer:
    """Renders cached parallax dark digital-fantasy layers + dynamic clouds, stars, and props."""

    def __init__(self, seed: int = 101) -> None:
        self._rng = random.Random(seed)
        self._sky_cache: Dict[str, pygame.Surface] = {}
        self._cloud_cache: Dict[str, pygame.Surface] = {}
        self._ridge_cache: Dict[Tuple[str, int], pygame.Surface] = {}
        self._stars: List[Tuple[int, int, int, float]] = [
            (self._rng.randint(0, WIDTH - 1), self._rng.randint(0, int(HEIGHT * 0.65)), self._rng.choice((1, 1, 2, 2, 3)), self._rng.uniform(0, math.tau))
            for _ in range(130)
        ]
        self._clouds: List[Tuple[float, float, float, float]] = [
            (self._rng.uniform(0, WIDTH), self._rng.uniform(70, 420), self._rng.uniform(180, 380), self._rng.uniform(12.0, 32.0))
            for _ in range(10)
        ]

    def _get_sky(self, theme: str) -> pygame.Surface:
        if theme in self._sky_cache:
            return self._sky_cache[theme]
        pal = _PALETTES.get(theme, _PALETTES["intro_mountain"])
        surf = pygame.Surface((WIDTH, HEIGHT))
        for y in range(HEIGHT):
            t = y / (HEIGHT - 1)
            if t < 0.72:
                u = t / 0.72
                col = tuple(int(pal.sky_top[i] + (pal.sky_bot[i] - pal.sky_top[i]) * u) for i in range(3))
            else:
                u = (t - 0.72) / 0.28
                col = tuple(int(pal.sky_bot[i] + (pal.horizon_glow[i] * 0.45 - pal.sky_bot[i]) * u) for i in range(3))
            pygame.draw.line(surf, col, (0, y), (WIDTH, y))

        # Subtle horizon radial bloom band
        glow = pygame.Surface((WIDTH, 360), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (*pal.horizon_glow, 52), (WIDTH // 2 - 780, 40, 1560, 320))
        surf.blit(glow, (0, HEIGHT - 420))
        self._sky_cache[theme] = surf
        return surf

    def _get_ridge_layer(self, theme: str, layer_idx: int) -> pygame.Surface:
        """Build a seamlessly tileable 1920x1080 mountain/circuit silhouette layer."""
        key = (theme, layer_idx)
        if key in self._ridge_cache:
            return self._ridge_cache[key]
        pal = _PALETTES.get(theme, _PALETTES["intro_mountain"])
        surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        rng = random.Random(hash((theme, layer_idx)) & 0xFFFFFFFF)

        if layer_idx == 0:
            # Far Mount Algorithm peaks
            base_y = int(HEIGHT * 0.72)
            pts = [(0, HEIGHT)]
            steps = 24
            for i in range(steps + 1):
                x = int(i * WIDTH / steps)
                # Center Mount Algorithm spire
                peak_boost = math.exp(-(((i / steps) - 0.5) ** 2) / 0.025) * 320
                jag = rng.uniform(-45, 55) if 0 < i < steps else 0.0
                pts.append((x, int(base_y - peak_boost + jag)))
            pts.append((WIDTH, HEIGHT))
            pygame.draw.polygon(surf, (*pal.far_ridge, 255), pts)

            # Digital circuit lines running up the mountain face
            for k in range(8):
                cx = int(WIDTH * (0.28 + k * 0.062))
                cy_top = int(HEIGHT * (0.42 + abs(k - 3.5) * 0.06))
                pygame.draw.line(surf, (*pal.circuit_accent, 75), (cx, HEIGHT), (cx, cy_top), 2)
                pygame.draw.circle(surf, (*pal.circuit_accent, 130), (cx, cy_top), 4)

            if pal.golden_beacon:
                peak_x, peak_y = WIDTH // 2, int(base_y - 320)
                pygame.draw.circle(surf, (255, 220, 90, 90), (peak_x, peak_y - 24), 48)
                pygame.draw.circle(surf, (255, 238, 150, 180), (peak_x, peak_y - 24), 16)
                if _get_svg_surface is not None:
                    try:
                        crown = _get_svg_surface("crown", 42, 42)
                        surf.blit(crown, crown.get_rect(center=(peak_x, peak_y - 28)))
                    except Exception:
                        pass

        elif layer_idx == 1:
            # Midground ruins / pillars / memory blocks / floating platforms
            base_y = int(HEIGHT * 0.80)
            pts = [(0, HEIGHT)]
            steps = 18
            for i in range(steps + 1):
                x = int(i * WIDTH / steps)
                h_off = rng.uniform(-70, 35) if 0 < i < steps else 0.0
                pts.append((x, int(base_y + h_off)))
            pts.append((WIDTH, HEIGHT))
            pygame.draw.polygon(surf, (*pal.mid_ridge, 255), pts)

            # Theme-specific mid props
            if theme in ("arena_gate", "narrow_cliff"):
                for px in (240, 1680):
                    pygame.draw.rect(surf, (*pal.mid_ridge, 240), (px - 36, 360, 72, 490), border_radius=4)
                    pygame.draw.line(surf, (*pal.circuit_accent, 140), (px, 380), (px, 820), 3)
            elif theme == "memory_forest":
                for tx in range(180, WIDTH, 310):
                    th = rng.randint(240, 420)
                    ty = HEIGHT - 180 - th
                    pygame.draw.rect(surf, (16, 46, 48, 220), (tx - 16, ty, 32, th))
                    pygame.draw.rect(surf, (*pal.circuit_accent, 120), (tx - 44, ty - 26, 88, 36), border_radius=6)
                    pygame.draw.rect(surf, (*pal.circuit_accent, 210), (tx - 44, ty - 26, 88, 36), 2, border_radius=6)
            elif theme == "speed_trial":
                for fx in range(160, WIDTH, 360):
                    fy = rng.randint(430, 640)
                    pygame.draw.rect(surf, (18, 42, 74, 220), (fx, fy, 170, 22), border_radius=6)
                    pygame.draw.rect(surf, (*pal.circuit_accent, 190), (fx, fy, 170, 22), 2, border_radius=6)

        else:
            # Ground / arena deck / glowing digital floor grid
            ground_y = int(HEIGHT * 0.805)
            pygame.draw.rect(surf, (*pal.near_ground, 255), (0, ground_y, WIDTH, HEIGHT - ground_y))
            pygame.draw.line(surf, (*pal.circuit_accent, 220), (0, ground_y), (WIDTH, ground_y), 3)
            # Perspective grid lines
            for gx in range(-400, WIDTH + 400, 140):
                dx = (gx - WIDTH * 0.5) * 1.85 + WIDTH * 0.5
                pygame.draw.line(surf, (*pal.circuit_accent, 55), (gx, ground_y), (int(dx), HEIGHT), 2)
            for gy in (ground_y + 38, ground_y + 92, ground_y + 160):
                pygame.draw.line(surf, (*pal.circuit_accent, 45), (0, gy), (WIDTH, gy), 1)

        self._ridge_cache[key] = surf
        return surf

    def _blit_tiled(self, target: pygame.Surface, layer: pygame.Surface, offset_x: float) -> None:
        ox = int(offset_x) % WIDTH
        target.blit(layer, (-ox, 0))
        if ox != 0:
            target.blit(layer, (WIDTH - ox, 0))

    def render(
        self,
        surface: pygame.Surface,
        theme: str = "intro_mountain",
        time_s: float = 0.0,
        camera_x: float = 0.0,
        ground_y: int = int(HEIGHT * 0.805),
    ) -> None:
        """Render the complete multi-layer parallax background onto surface."""
        t = theme if theme in _PALETTES else "intro_mountain"
        pal = _PALETTES[t]

        # 1. Sky gradient
        surface.blit(self._get_sky(t), (0, 0))

        # 2. Twinkling starfield
        for sx, sy, rad, phase in self._stars:
            tw = 0.55 + 0.45 * math.sin(time_s * 2.4 + phase)
            px = (sx - int(camera_x * 0.04)) % WIDTH
            c = int(pal.star_alpha * tw)
            col = (min(255, c + 40), min(255, c + 45), min(255, c + 65))
            pygame.draw.circle(surface, col, (px, sy), rad)

        # 3. Drifting atmospheric clouds (cached per theme)
        cloud_surf = self._cloud_cache.get(t)
        if cloud_surf is None:
            cloud_surf = pygame.Surface((WIDTH, 500), pygame.SRCALPHA)
            for cx, cy, cw, _ in self._clouds:
                pygame.draw.ellipse(cloud_surf, (*pal.horizon_glow, 22), (int(cx) % WIDTH, int(cy), int(cw), int(cw * 0.24)))
            self._cloud_cache[t] = cloud_surf
        cloud_ox = int(time_s * 18.0 - camera_x * 0.08) % WIDTH
        surface.blit(cloud_surf, (-cloud_ox, 0))
        if cloud_ox != 0:
            surface.blit(cloud_surf, (WIDTH - cloud_ox, 0))

        # 4. Far mountain parallax (0.18x)
        self._blit_tiled(surface, self._get_ridge_layer(t, 0), camera_x * 0.18)

        # 5. Midground parallax (0.42x)
        self._blit_tiled(surface, self._get_ridge_layer(t, 1), camera_x * 0.42)

        # 6. Storm rain / distant lightning if storm_intensity > 0
        if pal.storm_intensity > 0.05:
            rain_count = int(48 * pal.storm_intensity)
            for i in range(rain_count):
                rx = int((i * 173 + time_s * 540) % WIDTH)
                ry = int((i * 97 + time_s * 1120) % HEIGHT)
                pygame.draw.line(surface, (140, 195, 255), (rx, ry), (rx - 14, ry + 34), 1)
            # Periodic distant lightning flash
            if math.sin(time_s * 5.7) > 0.94:
                lx = int((math.sin(time_s * 13.0) * 0.4 + 0.5) * WIDTH)
                pygame.draw.lines(
                    surface,
                    (190, 230, 255),
                    False,
                    [(lx, 0), (lx + 24, 150), (lx - 18, 300), (lx + 12, 460)],
                    3,
                )

        # 7. Ground deck (1.0x parallax)
        self._blit_tiled(surface, self._get_ridge_layer(t, 2), camera_x)
        _ = ground_y
