"""2D cinematic camera with tracking, zoom, trauma shake, slow-mo, and impact frames."""

from __future__ import annotations

import math
from typing import Optional, Tuple

import cv2
import numpy as np
import pygame

from engine.config import HEIGHT, RGB, WIDTH


class Camera2D:
    """2D cinematic camera supporting smooth follow, zoom, trauma shake, slow-mo, and impact frames."""

    def __init__(
        self,
        x: float = WIDTH * 0.5,
        y: float = HEIGHT * 0.5,
        zoom: float = 1.0,
        width: int = WIDTH,
        height: int = HEIGHT,
    ) -> None:
        self.width = width
        self.height = height
        self.x = float(x)
        self.y = float(y)
        self.target_x = float(x)
        self.target_y = float(y)
        self.zoom = float(zoom)
        self.target_zoom = float(zoom)

        self.trauma: float = 0.0
        self.trauma_decay: float = 1.85
        self.max_shake_px: float = 28.0
        self._shake_dx: float = 0.0
        self._shake_dy: float = 0.0
        self._shake_phase: float = 0.0

        self.time_scale: float = 1.0
        self.target_time_scale: float = 1.0

        self.impact_frames_left: int = 0
        self.impact_invert: bool = False

        self.fade_alpha: float = 0.0
        self.fade_color: RGB = (0, 0, 0)
        self.flash_alpha: float = 0.0
        self.flash_color: RGB = (255, 255, 255)
        self.flash_decay: float = 4.5

    def follow(self, wx: float, wy: float, dt: float, stiffness: float = 7.0) -> None:
        """Set tracking target and smoothly move camera toward it."""
        self.target_x = float(wx)
        self.target_y = float(wy)
        alpha = 1.0 - math.exp(-max(0.0, stiffness) * max(0.0, dt))
        self.x += (self.target_x - self.x) * alpha
        self.y += (self.target_y - self.y) * alpha

    def pan_to(self, wx: float, wy: float, zoom: Optional[float] = None, immediate: bool = False) -> None:
        self.target_x = float(wx)
        self.target_y = float(wy)
        if zoom is not None:
            self.target_zoom = max(0.5, min(3.5, float(zoom)))
        if immediate:
            self.x = self.target_x
            self.y = self.target_y
            self.zoom = self.target_zoom

    def set_zoom(self, zoom: float, immediate: bool = False) -> None:
        self.target_zoom = max(0.5, min(3.5, float(zoom)))
        if immediate:
            self.zoom = self.target_zoom

    def set_time_scale(self, scale: float, immediate: bool = False) -> None:
        self.target_time_scale = max(0.05, min(2.0, float(scale)))
        if immediate:
            self.time_scale = self.target_time_scale

    def add_trauma(self, amount: float) -> None:
        self.trauma = min(1.0, self.trauma + max(0.0, float(amount)))

    def trigger_impact_frame(self, frames: int = 2, invert: bool = False) -> None:
        self.impact_frames_left = max(self.impact_frames_left, int(frames))
        self.impact_invert = invert

    def trigger_flash(self, color: RGB = (255, 255, 255), alpha: float = 0.85, decay: float = 5.0) -> None:
        self.flash_color = color
        self.flash_alpha = max(self.flash_alpha, max(0.0, min(1.0, alpha)))
        self.flash_decay = max(0.5, float(decay))

    def set_fade(self, alpha: float, color: RGB = (0, 0, 0)) -> None:
        self.fade_alpha = max(0.0, min(1.0, float(alpha)))
        self.fade_color = color

    def update(self, dt: float, stiffness: float = 7.0) -> float:
        """Advance camera smoothing, trauma shake, time_scale, and flash; returns scaled dt."""
        alpha = 1.0 - math.exp(-stiffness * max(0.0, dt))
        self.x += (self.target_x - self.x) * alpha
        self.y += (self.target_y - self.y) * alpha
        self.zoom += (self.target_zoom - self.zoom) * alpha
        self.time_scale += (self.target_time_scale - self.time_scale) * min(1.0, alpha * 1.4)

        self._shake_phase += dt * 48.0
        if self.trauma > 0.0:
            shake = (self.trauma ** 2) * self.max_shake_px
            self._shake_dx = math.sin(self._shake_phase * 1.73) * shake
            self._shake_dy = math.cos(self._shake_phase * 2.31) * shake
            self.trauma = max(0.0, self.trauma - self.trauma_decay * dt)
        else:
            self._shake_dx = 0.0
            self._shake_dy = 0.0

        if self.flash_alpha > 0.0:
            self.flash_alpha = max(0.0, self.flash_alpha - self.flash_decay * dt)

        return dt * self.time_scale

    def get_world_offset(self) -> Tuple[float, float]:
        """Top-left world coordinate offset (before zoom crop) for world-space drawing."""
        return (
            self.x - self.width * 0.5 + self._shake_dx,
            self.y - self.height * 0.5 + self._shake_dy,
        )

    def world_to_screen(self, wx: float, wy: float) -> Tuple[float, float]:
        """Map world coordinates (wx, wy) to final 1920x1080 screen coordinates."""
        ox, oy = self.get_world_offset()
        # Local position on unzoomed 1920x1080 buffer
        lx = wx - ox
        ly = wy - oy
        # Apply zoom around screen center (width/2, height/2)
        cx = self.width * 0.5
        cy = self.height * 0.5
        sx = (lx - cx) * self.zoom + cx
        sy = (ly - cy) * self.zoom + cy
        return (sx, sy)

    def _apply_zoom(self, surface: pygame.Surface) -> None:
        arr = pygame.surfarray.pixels3d(surface)  # (W, H, 3)
        w, h = self.width, self.height
        if self.zoom > 1.0:
            cw = max(64, int(round(w / self.zoom)))
            ch = max(36, int(round(h / self.zoom)))
            x0 = max(0, min(w - cw, (w - cw) // 2))
            y0 = max(0, min(h - ch, (h - ch) // 2))
            cropped = arr[x0 : x0 + cw, y0 : y0 + ch]
            zoomed = cv2.resize(cropped, (h, w), interpolation=cv2.INTER_LINEAR)
            arr[:] = zoomed
            del cropped, zoomed
        else:
            # Wide zoom out (< 1.0): scale down onto dark letterbox/edge-extended canvas
            sw = max(64, int(round(w * self.zoom)))
            sh = max(36, int(round(h * self.zoom)))
            scaled = cv2.resize(arr, (sh, sw), interpolation=cv2.INTER_AREA)
            bg_col = np.array([8, 12, 22], dtype=np.uint8)
            out = np.empty_like(arr)
            out[:, :] = bg_col
            px = (w - sw) // 2
            py = (h - sh) // 2
            out[px : px + sw, py : py + sh] = scaled
            arr[:] = out
            del scaled, out
        del arr

    def _apply_impact_bw(self, surface: pygame.Surface) -> None:
        arr = pygame.surfarray.pixels3d(surface)
        lum = (
            arr[:, :, 0].astype(np.uint16) * 77
            + arr[:, :, 1].astype(np.uint16) * 150
            + arr[:, :, 2].astype(np.uint16) * 29
        ) >> 8
        bw = np.where(lum > 88, 255, 8).astype(np.uint8)
        if self.impact_invert:
            bw = 255 - bw
        arr[:, :, 0] = bw
        arr[:, :, 1] = bw
        arr[:, :, 2] = bw
        del lum, bw, arr

    def apply_to_frame(self, surface: pygame.Surface) -> None:
        """Apply camera zoom crop, B&W high-contrast impact frame, flash, and fade in-place."""
        # 1. Zoom (crop & resize via OpenCV for crisp speed)
        if abs(self.zoom - 1.0) > 1e-3:
            self._apply_zoom(surface)

        # 2. B&W high-contrast Alan Becker impact frame!
        if self.impact_frames_left > 0:
            self._apply_impact_bw(surface)
            self.impact_frames_left -= 1
            if self.impact_frames_left > 0:
                self.impact_invert = not self.impact_invert

        # 3. Flash overlay
        if self.flash_alpha > 0.01:
            overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            overlay.fill((*self.flash_color, int(self.flash_alpha * 255)))
            surface.blit(overlay, (0, 0))

        # 4. Fade overlay
        if self.fade_alpha > 0.01:
            overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            overlay.fill((*self.fade_color, int(self.fade_alpha * 255)))
            surface.blit(overlay, (0, 0))
