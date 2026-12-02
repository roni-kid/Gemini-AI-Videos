"""SVG vector asset loader and raster cache for Pygame-CE.

Converts SVG files under ``assets/svg/`` into crisp RGBA ``PIL.Image`` and
``pygame.Surface`` objects via CairoSVG with in-memory scale/mip, tint,
opacity, and flip caching. Safe to use in headless multiprocessing workers
where no Pygame display window is initialized.
"""

from __future__ import annotations

import io
import re
import threading
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path
from typing import Optional, Tuple

import cairosvg
import numpy as np
import pygame
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SVG_DIR = PROJECT_ROOT / "assets" / "svg"

# Convenient aliases so callers can pass language/short names or exact filenames
SVG_ALIASES: dict[str, str] = {
    "py": "python",
    "c++": "cpp",
    "js": "javascript",
    "c#": "csharp",
    "cs": "csharp",
    "c": "c_lang",
    "go": "go_lang",
    "asm": "assembly",
    "collab_crown": "crown_collab",
    "collaboration_crown": "crown_collab",
    "crown_collaboration": "crown_collab",
    "mountain": "mountain_silhouette",
    "gate": "mechanical_gate",
    "scoreboard": "scoreboard_frame",
    "pointer": "pointer_arrow",
}

_LOCK = threading.RLock()
_SVG_BYTES_CACHE: dict[str, bytes] = {}
_SVG_SIZE_CACHE: dict[str, Tuple[int, int]] = {}
_PIL_BASE_CACHE: dict[Tuple[str, int, int, str], Image.Image] = {}
_SURFACE_CACHE: dict[
    Tuple[str, int, int, Optional[Tuple[int, int, int, int]], Optional[int], bool, bool, str],
    pygame.Surface,
] = {}


def _canonical_name(name: str) -> str:
    """Normalize an asset name or path into a canonical SVG stem."""
    clean = name.strip().replace("\\", "/")
    if clean.lower().endswith(".svg"):
        clean = clean[:-4]
    if "/" in clean:
        clean = clean.rsplit("/", 1)[-1]
    key = clean.lower()
    return SVG_ALIASES.get(key, clean)


def resolve_svg_path(name: str) -> Path:
    """Return the resolved Path to an SVG file in ``assets/svg/``."""
    canonical = _canonical_name(name)
    direct = SVG_DIR / f"{canonical}.svg"
    if direct.is_file():
        return direct
    # Case-insensitive fallback scan
    target = f"{canonical.lower()}.svg"
    if SVG_DIR.is_dir():
        for p in SVG_DIR.rglob("*.svg"):
            if p.name.lower() == target:
                return p
    raise FileNotFoundError(f"SVG asset '{name}' (resolved '{canonical}.svg') not found in {SVG_DIR}")


def list_available_svgs() -> list[str]:
    """Return sorted list of canonical SVG asset names in ``assets/svg/``."""
    if not SVG_DIR.is_dir():
        return []
    return sorted(p.stem for p in SVG_DIR.glob("*.svg"))


@lru_cache(maxsize=256)
def _parse_svg_dimensions(svg_bytes: bytes) -> Tuple[int, int]:
    """Extract natural (width, height) from SVG viewBox or width/height attrs."""
    try:
        root = ET.fromstring(svg_bytes)
        vb = root.attrib.get("viewBox")
        if vb:
            parts = [float(x) for x in re.split(r"[\s,]+", vb.strip()) if x]
            if len(parts) == 4 and parts[2] > 0 and parts[3] > 0:
                return max(1, int(round(parts[2]))), max(1, int(round(parts[3])))
        w_raw = root.attrib.get("width", "")
        h_raw = root.attrib.get("height", "")
        w_m = re.match(r"^\s*([0-9]+(?:\.[0-9]+)?)", w_raw)
        h_m = re.match(r"^\s*([0-9]+(?:\.[0-9]+)?)", h_raw)
        if w_m and h_m:
            return max(1, int(round(float(w_m.group(1))))), max(1, int(round(float(h_m.group(1)))))
    except Exception:
        pass
    return 256, 256


def _load_svg_bytes(canonical: str) -> Tuple[bytes, Tuple[int, int]]:
    """Read and cache raw SVG bytes plus natural dimensions."""
    with _LOCK:
        if canonical in _SVG_BYTES_CACHE:
            return _SVG_BYTES_CACHE[canonical], _SVG_SIZE_CACHE[canonical]
    path = resolve_svg_path(canonical)
    data = path.read_bytes()
    dims = _parse_svg_dimensions(data)
    with _LOCK:
        _SVG_BYTES_CACHE[canonical] = data
        _SVG_SIZE_CACHE[canonical] = dims
    return data, dims


def get_svg_natural_size(name: str) -> Tuple[int, int]:
    """Return the natural (width, height) from the SVG's viewBox/attributes."""
    canonical = _canonical_name(name)
    _, dims = _load_svg_bytes(canonical)
    return dims


def _compute_target_size(
    nat_w: int,
    nat_h: int,
    width: Optional[int],
    height: Optional[int],
) -> Tuple[int, int]:
    if width is None and height is None:
        return nat_w, nat_h
    if width is not None and height is not None:
        return max(1, int(width)), max(1, int(height))
    if width is not None:
        w = max(1, int(width))
        h = max(1, int(round(w * (nat_h / max(1, nat_w)))))
        return w, h
    h = max(1, int(height))  # type: ignore[arg-type]
    w = max(1, int(round(h * (nat_w / max(1, nat_h)))))
    return w, h


def _rasterize_pil(canonical: str, target_w: int, target_h: int, fit_mode: str = "contain") -> Image.Image:
    """Rasterize SVG to an RGBA PIL.Image of exact size ``(target_w, target_h)``."""
    cache_key = (canonical, target_w, target_h, fit_mode)
    with _LOCK:
        cached = _PIL_BASE_CACHE.get(cache_key)
        if cached is not None:
            return cached

    svg_bytes, (nat_w, nat_h) = _load_svg_bytes(canonical)

    if fit_mode == "stretch":
        # Render cleanly at high res preserving aspect, then resample to requested box
        scale = max(target_w / max(1, nat_w), target_h / max(1, nat_h), 1.0)
        hi_w = max(1, int(round(nat_w * scale)))
        hi_h = max(1, int(round(nat_h * scale)))
        png_bytes = cairosvg.svg2png(bytestring=svg_bytes, output_width=hi_w, output_height=hi_h)
        img = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
        if img.size != (target_w, target_h):
            img = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
    else:
        # "contain" (default): preserve aspect ratio inside (target_w, target_h) with centered transparent padding
        # Mip-aware supersampling for tiny targets (<64px) yields cleaner anti-aliased edges
        supersample = 2 if min(target_w, target_h) < 64 else 1
        png_bytes = cairosvg.svg2png(
            bytestring=svg_bytes,
            output_width=target_w * supersample,
            output_height=target_h * supersample,
        )
        img = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
        if supersample > 1 or img.size != (target_w, target_h):
            img = img.resize((target_w, target_h), Image.Resampling.LANCZOS)

    with _LOCK:
        _PIL_BASE_CACHE[cache_key] = img
    return img


def _normalize_tint(
    tint: Optional[Tuple[int, ...]],
) -> Optional[Tuple[int, int, int, int]]:
    if tint is None:
        return None
    if len(tint) == 3:
        return (int(tint[0]), int(tint[1]), int(tint[2]), 255)
    if len(tint) == 4:
        return (int(tint[0]), int(tint[1]), int(tint[2]), int(tint[3]))
    raise ValueError(f"tint must be an (R, G, B) or (R, G, B, strength) tuple, got {tint!r}")


def _apply_effects(
    img: Image.Image,
    tint: Optional[Tuple[int, int, int, int]],
    alpha: Optional[int],
    flip_x: bool,
    flip_y: bool,
) -> Image.Image:
    out = img
    if flip_x:
        out = out.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if flip_y:
        out = out.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    if tint is not None or alpha is not None:
        arr = np.array(out, dtype=np.float32)
        if tint is not None:
            tr, tg, tb, strength = tint
            blend = max(0.0, min(1.0, strength / 255.0))
            tint_rgb = np.array([tr / 255.0, tg / 255.0, tb / 255.0], dtype=np.float32)
            tinted = arr[..., :3] * tint_rgb
            arr[..., :3] = arr[..., :3] * (1.0 - blend) + tinted * blend
        if alpha is not None:
            a_scale = max(0.0, min(1.0, alpha / 255.0))
            arr[..., 3] *= a_scale
        out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGBA")
    return out


def get_svg_pil(
    name: str,
    width: Optional[int] = None,
    height: Optional[int] = None,
    *,
    tint: Optional[Tuple[int, ...]] = None,
    alpha: Optional[int] = None,
    flip_x: bool = False,
    flip_y: bool = False,
    fit_mode: str = "contain",
) -> Image.Image:
    """Return a cached RGBA ``PIL.Image`` for the named SVG asset."""
    canonical = _canonical_name(name)
    _, (nat_w, nat_h) = _load_svg_bytes(canonical)
    target_w, target_h = _compute_target_size(nat_w, nat_h, width, height)
    base = _rasterize_pil(canonical, target_w, target_h, fit_mode=fit_mode)
    norm_tint = _normalize_tint(tint)
    if norm_tint is None and alpha is None and not flip_x and not flip_y:
        return base
    return _apply_effects(base, norm_tint, alpha, flip_x, flip_y)


def _pil_to_pygame_surface(img: Image.Image) -> pygame.Surface:
    """Convert an RGBA PIL Image to an alpha-ready Pygame Surface."""
    raw = img.tobytes("raw", "RGBA")
    surf = pygame.image.frombuffer(raw, img.size, "RGBA")
    # convert_alpha requires an initialized display surface; fall back safely when headless
    if pygame.display.get_init() and pygame.display.get_surface() is not None:
        return surf.convert_alpha()
    return surf.copy()


def get_svg_surface(
    name: str,
    width: Optional[int] = None,
    height: Optional[int] = None,
    *,
    tint: Optional[Tuple[int, ...]] = None,
    alpha: Optional[int] = None,
    flip_x: bool = False,
    flip_y: bool = False,
    fit_mode: str = "contain",
) -> pygame.Surface:
    """Return a cached RGBA ``pygame.Surface`` for an SVG asset.

    Args:
        name: SVG filename stem (e.g. ``"python"``, ``"cpp_gauntlet"``, ``"crown"``)
              or alias (``"c"``, ``"go"``, ``"js"``, ``"py"``, ``"cs"``, ``"asm"``).
        width: Desired pixel width. If omitted while ``height`` is given, scaled
               proportionally from the SVG viewBox aspect ratio.
        height: Desired pixel height. If omitted while ``width`` is given, scaled
                proportionally. If both omitted, uses native viewBox dimensions.
        tint: Optional ``(R, G, B)`` or ``(R, G, B, strength)`` tint color.
        alpha: Optional global opacity multiplier ``0..255``.
        flip_x: Horizontally mirror the rasterized asset.
        flip_y: Vertically mirror the rasterized asset.
        fit_mode: ``"contain"`` (default, aspect-preserving with transparent padding)
                  or ``"stretch"``.
    """
    canonical = _canonical_name(name)
    _, (nat_w, nat_h) = _load_svg_bytes(canonical)
    target_w, target_h = _compute_target_size(nat_w, nat_h, width, height)
    norm_tint = _normalize_tint(tint)
    norm_alpha = None if alpha is None else max(0, min(255, int(alpha)))

    cache_key = (
        canonical,
        target_w,
        target_h,
        norm_tint,
        norm_alpha,
        bool(flip_x),
        bool(flip_y),
        fit_mode,
    )
    with _LOCK:
        cached = _SURFACE_CACHE.get(cache_key)
        if cached is not None:
            return cached

    pil_img = get_svg_pil(
        canonical,
        target_w,
        target_h,
        tint=norm_tint,
        alpha=norm_alpha,
        flip_x=flip_x,
        flip_y=flip_y,
        fit_mode=fit_mode,
    )
    surf = _pil_to_pygame_surface(pil_img)
    with _LOCK:
        _SURFACE_CACHE[cache_key] = surf
    return surf


def preload_all_svgs(default_size: Optional[int] = None) -> list[str]:
    """Preload and rasterize all SVGs in ``assets/svg/`` into the surface cache."""
    names = list_available_svgs()
    for name in names:
        if default_size is not None:
            get_svg_surface(name, default_size, default_size)
        else:
            get_svg_surface(name)
    return names


def clear_cache() -> None:
    """Clear all in-memory SVG byte, PIL, and Pygame Surface caches."""
    with _LOCK:
        _SVG_BYTES_CACHE.clear()
        _SVG_SIZE_CACHE.clear()
        _PIL_BASE_CACHE.clear()
        _SURFACE_CACHE.clear()
