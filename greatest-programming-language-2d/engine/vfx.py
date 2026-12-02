"""Particle VFX system (sparks, lightning, binary rain, explosions, speed lines) + bloom pass."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import cv2
import numpy as np
import pygame

from engine.config import HEIGHT, RGB, WIDTH


@dataclass
class SparkParticle:
    x: float
    y: float
    vx: float
    vy: float
    color: RGB
    life: float
    max_life: float
    size: float = 3.0
    gravity: float = 420.0
    drag: float = 0.96


@dataclass
class DustParticle:
    x: float
    y: float
    vx: float
    vy: float
    color: RGB
    life: float
    max_life: float
    radius: float = 12.0
    grow: float = 28.0


@dataclass
class ShockwaveRing:
    x: float
    y: float
    color: RGB
    life: float
    max_life: float
    start_radius: float = 10.0
    max_radius: float = 190.0
    thickness: float = 6.0


@dataclass
class LightningArc:
    points: List[Tuple[float, float]]
    color: RGB
    life: float
    max_life: float
    thickness: float = 3.0


@dataclass
class BinaryDrop:
    x: float
    y: float
    speed: float
    glyph: str
    color: RGB
    alpha: int
    size: int


@dataclass
class SpeedLine:
    x: float
    y: float
    dx: float
    dy: float
    length: float
    thickness: int
    color: RGB
    life: float
    max_life: float


@dataclass
class PortalEffect:
    x: float
    y: float
    color: RGB
    radius: float
    life: float
    max_life: float
    spin: float = 0.0


class VFXManager:
    """High-speed 2D particle, lightning, portal, speed-line, and bloom manager."""

    def __init__(self, seed: int = 42) -> None:
        self._rng = random.Random(seed)
        self.sparks: List[SparkParticle] = []
        self.dust: List[DustParticle] = []
        self.rings: List[ShockwaveRing] = []
        self.arcs: List[LightningArc] = []
        self.speed_lines: List[SpeedLine] = []
        self.portals: List[PortalEffect] = []
        self.binary_drops: List[BinaryDrop] = []
        self._binary_font_cache: dict[int, pygame.font.Font] = {}
        self._binary_glyph_cache: dict[Tuple[str, RGB, int], pygame.Surface] = {}

    def clear(self) -> None:
        self.sparks.clear()
        self.dust.clear()
        self.rings.clear()
        self.arcs.clear()
        self.speed_lines.clear()
        self.portals.clear()
        self.binary_drops.clear()

    def enable_binary_rain(
        self,
        count: int = 55,
        color: RGB = (50, 220, 150),
        width: int = WIDTH,
        height: int = HEIGHT,
    ) -> None:
        """Populate ambient drifting 0/1 binary glyphs."""
        self.binary_drops.clear()
        for _ in range(count):
            self.binary_drops.append(
                BinaryDrop(
                    x=self._rng.uniform(0, width),
                    y=self._rng.uniform(0, height),
                    speed=self._rng.uniform(55.0, 160.0),
                    glyph=self._rng.choice(("0", "1")),
                    color=color,
                    alpha=self._rng.randint(38, 125),
                    size=self._rng.choice((14, 18, 22)),
                )
            )

    def emit_sparks(
        self,
        x: float,
        y: float,
        count: int = 20,
        color: RGB = (255, 200, 90),
        speed: float = 480.0,
        spread_deg: float = 360.0,
        angle_deg: float = 0.0,
        life: float = 0.42,
        gravity: float = 420.0,
        size: float = 3.2,
    ) -> None:
        half = math.radians(spread_deg * 0.5)
        base = math.radians(angle_deg)
        for _ in range(count):
            ang = base + self._rng.uniform(-half, half)
            spd = speed * self._rng.uniform(0.35, 1.15)
            max_l = life * self._rng.uniform(0.65, 1.25)
            self.sparks.append(
                SparkParticle(
                    x=x,
                    y=y,
                    vx=math.cos(ang) * spd,
                    vy=math.sin(ang) * spd,
                    color=color,
                    life=max_l,
                    max_life=max_l,
                    size=size * self._rng.uniform(0.7, 1.3),
                    gravity=gravity,
                )
            )

    def emit_dust(
        self,
        x: float,
        y: float,
        count: int = 10,
        color: RGB = (140, 156, 180),
        dir_x: float = 0.0,
        spread: float = 130.0,
        life: float = 0.48,
    ) -> None:
        for _ in range(count):
            vx = dir_x * self._rng.uniform(40, 140) + self._rng.uniform(-spread, spread)
            vy = self._rng.uniform(-75.0, -12.0)
            max_l = life * self._rng.uniform(0.7, 1.25)
            self.dust.append(
                DustParticle(
                    x=x + self._rng.uniform(-14, 14),
                    y=y + self._rng.uniform(-6, 4),
                    vx=vx,
                    vy=vy,
                    color=color,
                    life=max_l,
                    max_life=max_l,
                    radius=self._rng.uniform(9.0, 18.0),
                    grow=self._rng.uniform(22.0, 40.0),
                )
            )

    def emit_shockwave(
        self,
        x: float,
        y: float,
        color: RGB = (90, 195, 255),
        max_radius: float = 180.0,
        life: float = 0.34,
        thickness: float = 7.0,
    ) -> None:
        self.rings.append(
            ShockwaveRing(
                x=x,
                y=y,
                color=color,
                life=life,
                max_life=life,
                start_radius=12.0,
                max_radius=max_radius,
                thickness=thickness,
            )
        )

    def emit_explosion(
        self,
        x: float,
        y: float,
        color: RGB = (255, 145, 50),
        scale: float = 1.0,
    ) -> None:
        self.emit_shockwave(x, y, color=color, max_radius=190.0 * scale, life=0.38, thickness=8.5 * scale)
        self.emit_shockwave(x, y, color=(255, 245, 210), max_radius=110.0 * scale, life=0.22, thickness=5.0 * scale)
        self.emit_sparks(x, y, count=int(32 * scale), color=color, speed=620.0 * scale, life=0.52, size=3.8 * scale)
        self.emit_sparks(x, y, count=int(14 * scale), color=(255, 250, 220), speed=420.0 * scale, life=0.3, size=2.6 * scale)
        self.emit_dust(x, y, count=int(12 * scale), color=(110, 115, 130), spread=180.0 * scale, life=0.58)

    def _subdivide_bolt(
        self,
        p0: Tuple[float, float],
        p1: Tuple[float, float],
        jitter: float,
        depth: int,
    ) -> List[Tuple[float, float]]:
        if depth <= 0:
            return [p0, p1]
        mx = (p0[0] + p1[0]) * 0.5
        my = (p0[1] + p1[1]) * 0.5
        dx = p1[0] - p0[0]
        dy = p1[1] - p0[1]
        dist = math.hypot(dx, dy) + 1e-4
        nx, ny = -dy / dist, dx / dist
        off = self._rng.uniform(-jitter, jitter)
        mid = (mx + nx * off, my + ny * off)
        left = self._subdivide_bolt(p0, mid, jitter * 0.55, depth - 1)
        right = self._subdivide_bolt(mid, p1, jitter * 0.55, depth - 1)
        return left[:-1] + right

    def emit_lightning(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        color: RGB = (255, 220, 60),
        thickness: float = 3.2,
        branches: int = 2,
        life: float = 0.14,
    ) -> None:
        dist = math.hypot(x1 - x0, y1 - y0)
        pts = self._subdivide_bolt((x0, y0), (x1, y1), max(12.0, dist * 0.16), depth=4)
        self.arcs.append(LightningArc(points=pts, color=color, life=life, max_life=life, thickness=thickness))
        for _ in range(branches):
            if len(pts) < 4:
                break
            anchor = pts[self._rng.randint(1, len(pts) - 2)]
            ang = math.atan2(y1 - y0, x1 - x0) + self._rng.uniform(-0.9, 0.9)
            blen = dist * self._rng.uniform(0.22, 0.45)
            end = (anchor[0] + math.cos(ang) * blen, anchor[1] + math.sin(ang) * blen)
            bpts = self._subdivide_bolt(anchor, end, max(8.0, blen * 0.18), depth=3)
            self.arcs.append(
                LightningArc(points=bpts, color=color, life=life * 0.85, max_life=life * 0.85, thickness=thickness * 0.65)
            )

    def emit_portal(
        self,
        x: float,
        y: float,
        color: RGB = (70, 200, 255),
        radius: float = 82.0,
        life: float = 0.85,
    ) -> None:
        self.portals.append(PortalEffect(x=x, y=y, color=color, radius=radius, life=life, max_life=life))

    def emit_speed_lines(
        self,
        count: int = 22,
        color: RGB = (190, 235, 255),
        radial: bool = False,
        center: Tuple[float, float] = (WIDTH * 0.5, HEIGHT * 0.5),
        direction: Tuple[float, float] = (-1.0, 0.0),
        life: float = 0.16,
    ) -> None:
        for _ in range(count):
            if radial:
                ang = self._rng.uniform(0, math.tau)
                r0 = self._rng.uniform(280, 620)
                x = center[0] + math.cos(ang) * r0
                y = center[1] + math.sin(ang) * r0
                dx, dy = math.cos(ang), math.sin(ang)
                length = self._rng.uniform(120, 280)
            else:
                x = self._rng.uniform(0, WIDTH)
                y = self._rng.uniform(40, HEIGHT - 40)
                mag = math.hypot(direction[0], direction[1]) or 1.0
                dx, dy = direction[0] / mag, direction[1] / mag
                length = self._rng.uniform(140, 360)
            self.speed_lines.append(
                SpeedLine(
                    x=x,
                    y=y,
                    dx=dx,
                    dy=dy,
                    length=length,
                    thickness=self._rng.randint(2, 5),
                    color=color,
                    life=life,
                    max_life=life,
                )
            )

    def update(self, dt: float) -> None:
        """Advance all active particles and effects."""
        if dt <= 0.0:
            return

        # Sparks
        alive_sparks: List[SparkParticle] = []
        drag_pow = math.pow(0.95, dt * 30.0)
        for p in self.sparks:
            p.life -= dt
            if p.life <= 0.0:
                continue
            p.vy += p.gravity * dt
            p.vx *= drag_pow
            p.vy *= drag_pow
            p.x += p.vx * dt
            p.y += p.vy * dt
            alive_sparks.append(p)
        self.sparks = alive_sparks

        # Dust
        alive_dust: List[DustParticle] = []
        for d in self.dust:
            d.life -= dt
            if d.life <= 0.0:
                continue
            d.x += d.vx * dt
            d.y += d.vy * dt
            d.vx *= drag_pow
            d.radius += d.grow * dt
            alive_dust.append(d)
        self.dust = alive_dust

        # Shockwave rings
        self.rings = [r for r in self.rings if (setattr(r, "life", r.life - dt) or True) and r.life > 0.0]
        # Lightning arcs
        self.arcs = [a for a in self.arcs if (setattr(a, "life", a.life - dt) or True) and a.life > 0.0]
        # Speed lines
        self.speed_lines = [s for s in self.speed_lines if (setattr(s, "life", s.life - dt) or True) and s.life > 0.0]
        # Portals
        alive_portals: List[PortalEffect] = []
        for pt in self.portals:
            pt.life -= dt
            if pt.life > 0.0:
                pt.spin += dt * 6.0
                alive_portals.append(pt)
        self.portals = alive_portals

        # Binary rain
        for b in self.binary_drops:
            b.y += b.speed * dt
            if b.y > HEIGHT + 24:
                b.y = -20.0
                b.x = self._rng.uniform(0, WIDTH)

    def _get_binary_glyph(self, glyph: str, color: RGB, size: int) -> pygame.Surface:
        key = (glyph, color, size)
        surf = self._binary_glyph_cache.get(key)
        if surf is None:
            font = self._binary_font_cache.get(size)
            if font is None:
                font = pygame.font.SysFont("Consolas", size, bold=True)
                self._binary_font_cache[size] = font
            surf = font.render(glyph, True, color)
            self._binary_glyph_cache[key] = surf
        return surf

    def render_background_fx(self, surface: pygame.Surface) -> None:
        """Render ambient binary rain behind characters."""
        for b in self.binary_drops:
            g_surf = self._get_binary_glyph(b.glyph, b.color, b.size).copy()
            g_surf.set_alpha(b.alpha)
            surface.blit(g_surf, (int(b.x), int(b.y)))

    def render(self, surface: pygame.Surface, camera_offset: Tuple[float, float] = (0.0, 0.0)) -> None:
        """Render active portals, dust, shockwaves, sparks, lightning, and speed lines."""
        ox, oy = camera_offset
        w, h = surface.get_size()

        # Overlay scratch surface for alpha shapes only when needed
        has_alpha_fx = bool(self.dust or self.rings or self.portals or self.speed_lines)
        if has_alpha_fx:
            fx_surf = pygame.Surface((w, h), pygame.SRCALPHA)
            # Dust puffs
            for d in self.dust:
                u = max(0.0, d.life / d.max_life)
                a = int(125 * u)
                pygame.draw.circle(fx_surf, (*d.color, a), (int(d.x - ox), int(d.y - oy)), max(2, int(d.radius)))

            # Portals
            for pt in self.portals:
                u = max(0.0, min(1.0, pt.life / pt.max_life))
                pop = math.sin(min(1.0, (1.0 - u) * 5.0) * math.pi * 0.5) * min(1.0, u * 4.0)
                rx = max(6, int(pt.radius * 0.45 * pop))
                ry = max(10, int(pt.radius * pop))
                px = int(pt.x - ox)
                py = int(pt.y - oy)
                rect = pygame.Rect(px - rx, py - ry, rx * 2, ry * 2)
                pygame.draw.ellipse(fx_surf, (*pt.color, int(85 * u)), rect)
                pygame.draw.ellipse(fx_surf, (235, 250, 255, int(220 * u)), rect, max(2, int(4 * pop)))
                inner = rect.inflate(-max(4, rx // 2), -max(6, ry // 2))
                if inner.width > 4 and inner.height > 4:
                    pygame.draw.ellipse(fx_surf, (*pt.color, int(190 * u)), inner, 3)

            # Shockwave rings
            for r in self.rings:
                p = 1.0 - max(0.0, r.life / r.max_life)
                rad = int(r.start_radius + (r.max_radius - r.start_radius) * (1.0 - (1.0 - p) ** 2))
                a = int(230 * (1.0 - p))
                thick = max(1, int(r.thickness * (1.0 - p * 0.6)))
                pygame.draw.circle(fx_surf, (*r.color, a), (int(r.x - ox), int(r.y - oy)), max(2, rad), thick)

            # Speed lines
            for s in self.speed_lines:
                u = max(0.0, s.life / s.max_life)
                a = int(170 * u)
                p0 = (int(s.x), int(s.y))
                p1 = (int(s.x + s.dx * s.length), int(s.y + s.dy * s.length))
                pygame.draw.line(fx_surf, (*s.color, a), p0, p1, s.thickness)

            surface.blit(fx_surf, (0, 0))

        # Sparks (drawn directly on surface with bright cores + streaks)
        for p in self.sparks:
            u = max(0.0, p.life / p.max_life)
            x1 = int(p.x - ox)
            y1 = int(p.y - oy)
            x0 = int(x1 - p.vx * 0.028)
            y0 = int(y1 - p.vy * 0.028)
            col = tuple(min(255, int(c * (0.4 + 0.8 * u))) for c in p.color)
            pygame.draw.line(surface, col, (x0, y0), (x1, y1), max(1, int(p.size * u + 1)))
            if u > 0.35:
                pygame.draw.circle(surface, (255, 250, 235), (x1, y1), max(1, int(p.size * 0.65)))

        # Lightning arcs (outer colored stroke + crisp white core)
        for arc in self.arcs:
            if len(arc.points) < 2:
                continue
            u = max(0.0, arc.life / arc.max_life)
            pts = [(int(px - ox), int(py - oy)) for px, py in arc.points]
            glow_col = tuple(min(255, int(c * u)) for c in arc.color)
            pygame.draw.lines(surface, glow_col, False, pts, max(2, int(arc.thickness * 2.4)))
            core_col = (min(255, int(255 * u)), min(255, int(252 * u)), min(255, int(240 * u)))
            pygame.draw.lines(surface, core_col, False, pts, max(1, int(arc.thickness * 0.9)))


def apply_bloom(
    surface: pygame.Surface,
    threshold: int = 175,
    intensity: float = 0.58,
    blur_sigma: float = 7.5,
) -> None:
    """Fast additive NumPy/OpenCV bright-pass bloom pass over the full frame."""
    if intensity <= 0.01:
        return
    arr = pygame.surfarray.pixels3d(surface)  # shape (W, H, 3), uint8
    w, h = arr.shape[0], arr.shape[1]

    # Downsample 4x (480x270) for blazing fast C++ Gaussian blur
    small = cv2.resize(arr, (h // 4, w // 4), interpolation=cv2.INTER_AREA)

    # Extract pixels brighter than threshold in any channel
    max_ch = np.max(small, axis=2)
    mask = (max_ch > threshold).astype(np.float32)
    # Soft ramp above threshold
    strength = np.clip((max_ch.astype(np.float32) - threshold) / max(1.0, 255.0 - threshold), 0.0, 1.0)
    bright = (small.astype(np.float32) * (mask * (0.35 + 0.65 * strength))[:, :, None]).astype(np.uint8)

    # Multi-scale glow blur
    blurred = cv2.GaussianBlur(bright, (0, 0), sigmaX=blur_sigma, sigmaY=blur_sigma)
    bloom_full = cv2.resize(blurred, (h, w), interpolation=cv2.INTER_LINEAR)

    if abs(intensity - 1.0) > 1e-2:
        bloom_full = np.clip(bloom_full.astype(np.float32) * intensity, 0, 255).astype(np.uint8)

    # Saturated additive blend in-place
    arr[:] = cv2.add(arr, bloom_full)
    del arr
