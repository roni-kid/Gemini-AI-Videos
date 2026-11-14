"""
Programmatic Portrait Generator: Elon Musk (CEO of SpaceX)
==========================================================
Generates a high-resolution (1400x1750) stylized editorial portrait of
SpaceX CEO Elon Musk entirely from Python code using layered procedural
SVG geometry, CairoSVG rasterization, and Pillow/NumPy optical compositing.
"""

from __future__ import annotations

import io
import math
import random
from pathlib import Path

import cairosvg
import numpy as np
from PIL import Image, ImageFilter


# Canvas & SVG Coordinate Space (4:5 editorial portrait)
SVG_W = 1000
SVG_H = 1250
OUT_W = 1400
OUT_H = 1750

ORBITAL_CYAN = "#38BDF8"
MARS_AMBER = "#F97316"
LAUNCH_GOLD = "#FDBA74"


def svg_wrap(body: str, defs: str = "", w: int = SVG_W, h: int = SVG_H) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
        f"<defs>{defs}</defs>"
        f"{body}</svg>"
    )


def rasterize_svg(svg_text: str, out_w: int = OUT_W, out_h: int = OUT_H) -> Image.Image:
    png_bytes = cairosvg.svg2png(
        bytestring=svg_text.encode("utf-8"),
        output_width=out_w,
        output_height=out_h,
    )
    return Image.open(io.BytesIO(png_bytes)).convert("RGBA")


def build_background_svg() -> str:
    defs = """
    <radialGradient id="cosmosBg" cx="50%" cy="38%" r="76%">
      <stop offset="0%" stop-color="#10203A"/>
      <stop offset="42%" stop-color="#08101E"/>
      <stop offset="78%" stop-color="#04070E"/>
      <stop offset="100%" stop-color="#020307"/>
    </radialGradient>
    <radialGradient id="marsGlobe" cx="35%" cy="32%" r="68%">
      <stop offset="0%" stop-color="#FB923C"/>
      <stop offset="35%" stop-color="#C2410C"/>
      <stop offset="72%" stop-color="#581C0C"/>
      <stop offset="100%" stop-color="#180805"/>
    </radialGradient>
    <radialGradient id="marsAtmos" cx="32%" cy="32%" r="65%">
      <stop offset="65%" stop-color="#FB923C" stop-opacity="0"/>
      <stop offset="90%" stop-color="#FDBA74" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="earthLimb" x1="0" y1="0" x2="1" y2="0.4">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0"/>
      <stop offset="48%" stop-color="#38BDF8" stop-opacity="0.42"/>
      <stop offset="75%" stop-color="#0284C7" stop-opacity="0.20"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="orbitArcGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#7DD3FC" stop-opacity="0.52"/>
      <stop offset="55%" stop-color="#38BDF8" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#FB923C" stop-opacity="0.40"/>
    </linearGradient>
    <linearGradient id="starshipMetal" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#E2E8F0"/>
      <stop offset="48%" stop-color="#94A3B8"/>
      <stop offset="54%" stop-color="#1E293B"/>
      <stop offset="100%" stop-color="#0B1120"/>
    </linearGradient>
    <linearGradient id="plumeGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FFFBEB"/>
      <stop offset="28%" stop-color="#FDBA74"/>
      <stop offset="65%" stop-color="#EA580C" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="#7C2D12" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="marsClip">
      <circle cx="820" cy="215" r="88"/>
    </clipPath>
    """

    parts: list[str] = [
        f'<rect width="{SVG_W}" height="{SVG_H}" fill="url(#cosmosBg)"/>',
    ]

    # Deep starfield
    rng = random.Random(2026)
    stars: list[str] = []
    for _ in range(135):
        sx = rng.uniform(12, SVG_W - 12)
        sy = rng.uniform(12, 920)
        sr = rng.uniform(0.5, 1.8)
        op = rng.uniform(0.18, 0.85)
        col = rng.choice(["#FFFFFF", "#E0F2FE", "#BAE6FD", "#FFEDD5"])
        stars.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{sr:.1f}" fill="{col}" fill-opacity="{op:.2f}"/>')
    parts.append(f'<g>{"".join(stars)}</g>')

    # Mars in upper-right cosmic background
    parts.append('<circle cx="820" cy="215" r="88" fill="url(#marsGlobe)"/>')
    mars_bands = (
        '<g clip-path="url(#marsClip)" opacity="0.28">'
        '<path d="M 720 185 Q 815 168 920 198 L 920 218 Q 815 192 720 212 Z" fill="#7C2D12"/>'
        '<path d="M 720 236 Q 825 220 920 248 L 920 264 Q 825 240 720 258 Z" fill="#431407"/>'
        '<ellipse cx="786" cy="196" rx="18" ry="10" fill="#FED7AA" fill-opacity="0.32"/>'
        '</g>'
    )
    parts.append(mars_bands)
    parts.append('<circle cx="820" cy="215" r="92" fill="url(#marsAtmos)"/>')

    # Orbital telemetry arcs behind portrait
    cx, cy = 500, 390
    for r, sw, op, dash in [
        (345, 1.3, 0.24, "14 8"),
        (382, 2.0, 0.28, "88 18 22 18"),
        (438, 1.0, 0.14, "4 12"),
    ]:
        parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" '
            f'stroke="url(#orbitArcGrad)" stroke-width="{sw}" stroke-opacity="{op}" '
            f'stroke-dasharray="{dash}"/>'
        )
    parts.append(
        '<ellipse cx="505" cy="430" rx="540" ry="175" transform="rotate(-18 505 430)" '
        'fill="none" stroke="url(#orbitArcGrad)" stroke-width="1.5" stroke-opacity="0.34"/>'
    )

    # Subtle curved planetary limb horizon
    parts.append(
        '<path d="M -60 760 Q 500 570 1060 760" fill="none" stroke="url(#earthLimb)" stroke-width="18"/>'
    )

    # Distant Starship + Super Heavy launching on left background (curved ogive nose & heat-shield contrast)
    parts.append(
        '<g transform="translate(132, 395) rotate(-5)">'
        '<path d="M -8 186 L 8 186 L 26 365 C 12 395, -12 395, -26 365 Z" fill="url(#plumeGrad)"/>'
        '<path d="M 0 0 C 9 14, 11 32, 11 50 L 11 186 L -11 186 L -11 50 C -11 32, -9 14, 0 0 Z" fill="url(#starshipMetal)"/>'
        '<path d="M -11 30 L -19 48 L -11 52 Z" fill="#CBD5E1"/>'
        '<path d="M 11 30 L 19 48 L 11 52 Z" fill="#1E293B"/>'
        '<path d="M -11 86 L -22 112 L -11 114 Z" fill="#CBD5E1"/>'
        '<path d="M 11 86 L 22 112 L 11 114 Z" fill="#1E293B"/>'
        '<rect x="-15" y="122" width="5" height="7" fill="#94A3B8"/>'
        '<rect x="10" y="122" width="5" height="7" fill="#1E293B"/>'
        '</g>'
    )

    return svg_wrap("".join(parts), defs)


def build_glow_svg() -> str:
    """Layer rasterized and Gaussian-blurred for orbital cyan & launch-amber atmosphere."""
    parts: list[str] = [
        '<ellipse cx="520" cy="370" rx="260" ry="270" fill="#0284C7" fill-opacity="0.28"/>',
        '<ellipse cx="535" cy="355" rx="165" ry="180" fill="#38BDF8" fill-opacity="0.18"/>',
        '<ellipse cx="145" cy="610" rx="165" ry="205" fill="#F97316" fill-opacity="0.30"/>',
        '<ellipse cx="135" cy="575" rx="95" ry="125" fill="#FDBA74" fill-opacity="0.22"/>',
        '<circle cx="820" cy="215" r="120" fill="#EA580C" fill-opacity="0.24"/>',
        '<path d="M 605 185 C 646 255, 642 410, 616 515 C 690 572, 815 620, 858 740 '
        'L 885 1140 L 820 1140 L 795 765 C 756 655, 642 612, 588 552 Z" '
        'fill="#38BDF8" fill-opacity="0.22"/>',
    ]
    return svg_wrap("".join(parts))


def build_jacket_and_body_svg() -> str:
    defs = """
    <linearGradient id="neckBase" x1="0" y1="0" x2="1" y2="0.12">
      <stop offset="0%" stop-color="#D49A7C"/>
      <stop offset="35%" stop-color="#EEBFA4"/>
      <stop offset="68%" stop-color="#DFAA8C"/>
      <stop offset="100%" stop-color="#9A6852"/>
    </linearGradient>
    <linearGradient id="neckShadow" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#4A2318" stop-opacity="0.65"/>
      <stop offset="52%" stop-color="#784231" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </linearGradient>

    <linearGradient id="teeGrad" x1="0.15" y1="0" x2="0.85" y2="1">
      <stop offset="0%" stop-color="#1E222A"/>
      <stop offset="50%" stop-color="#111419"/>
      <stop offset="100%" stop-color="#07090C"/>
    </linearGradient>

    <!-- Matte Black SpaceX Flight Bomber Jacket (clean dark tones; rim handled by rim layer) -->
    <linearGradient id="bomberL" x1="0.05" y1="0" x2="0.95" y2="0.7">
      <stop offset="0%" stop-color="#3E2D28"/>
      <stop offset="18%" stop-color="#222630"/>
      <stop offset="60%" stop-color="#12151C"/>
      <stop offset="100%" stop-color="#07090D"/>
    </linearGradient>
    <linearGradient id="bomberR" x1="0" y1="0.1" x2="1" y2="0.75">
      <stop offset="0%" stop-color="#0A0D12"/>
      <stop offset="46%" stop-color="#161B24"/>
      <stop offset="84%" stop-color="#212B39"/>
      <stop offset="100%" stop-color="#192C40"/>
    </linearGradient>
    <linearGradient id="bomberSheen" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#64748B" stop-opacity="0.32"/>
      <stop offset="45%" stop-color="#334155" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="ribCollar" x1="0" y1="0" x2="1" y2="0.4">
      <stop offset="0%" stop-color="#282E3A"/>
      <stop offset="50%" stop-color="#151921"/>
      <stop offset="100%" stop-color="#263244"/>
    </linearGradient>
    <linearGradient id="chromeHardware" x1="0.2" y1="0.1" x2="0.85" y2="0.9">
      <stop offset="0%" stop-color="#F8FAFC"/>
      <stop offset="40%" stop-color="#94A3B8"/>
      <stop offset="80%" stop-color="#475569"/>
      <stop offset="100%" stop-color="#1E293B"/>
    </linearGradient>
    <radialGradient id="marsPatchGrad" cx="38%" cy="34%" r="65%">
      <stop offset="0%" stop-color="#FB923C"/>
      <stop offset="55%" stop-color="#C2410C"/>
      <stop offset="100%" stop-color="#7C2D12"/>
    </radialGradient>
    """

    parts: list[str] = []

    # 1. Neck & Collarbones
    parts.append(
        '<path d="M 418 492 C 418 552, 404 606, 360 650 L 640 650 '
        'C 596 606, 582 552, 582 492 Z" fill="url(#neckBase)"/>'
    )
    parts.append(
        '<path d="M 418 492 C 448 548, 552 548, 582 492 L 582 588 '
        'C 540 614, 460 614, 418 588 Z" fill="url(#neckShadow)"/>'
    )
    parts.append(
        '<path d="M 442 550 C 454 588, 472 618, 492 634" fill="none" '
        'stroke="#B07960" stroke-opacity="0.35" stroke-width="5" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 558 550 C 546 588, 528 618, 508 634" fill="none" '
        'stroke="#8F5D48" stroke-opacity="0.38" stroke-width="5" stroke-linecap="round"/>'
    )

    # 2. Black Crewneck T-Shirt
    parts.append(
        '<path d="M 362 612 Q 500 666 638 612 L 656 1250 L 344 1250 Z" fill="url(#teeGrad)"/>'
    )
    parts.append(
        '<path d="M 384 602 Q 500 680 616 602 L 626 624 Q 500 704 374 624 Z" '
        'fill="#1B1F27" stroke="#2D3542" stroke-width="1.2"/>'
    )

    # 3. Sleek Black SpaceX Flight Bomber Jacket
    parts.append(
        '<path d="M 402 580 C 344 594, 232 624, 174 674 C 122 720, 102 835, 92 1030 '
        'L 84 1250 L 422 1250 L 426 735 C 426 665, 416 612, 402 580 Z" '
        'fill="url(#bomberL)"/>'
    )
    parts.append(
        '<path d="M 598 580 C 656 594, 768 624, 826 674 C 878 720, 898 835, 908 1030 '
        'L 916 1250 L 578 1250 L 574 735 C 574 665, 584 612, 598 580 Z" '
        'fill="url(#bomberR)"/>'
    )

    # Smoothly integrated Bomber Ribbed Collar
    parts.append(
        '<path d="M 402 580 C 386 604, 386 634, 408 656 L 428 648 C 414 626, 414 598, 420 580 Z" '
        'fill="url(#ribCollar)" stroke="#333C4B" stroke-width="1.2"/>'
    )
    parts.append(
        '<path d="M 598 580 C 614 604, 614 634, 592 656 L 572 648 C 586 626, 586 598, 580 580 Z" '
        'fill="url(#ribCollar)" stroke="#334155" stroke-width="1.2"/>'
    )
    for y_rib in range(592, 648, 7):
        parts.append(
            f'<line x1="394" y1="{y_rib}" x2="418" y2="{y_rib - 3}" '
            f'stroke="#0D1016" stroke-opacity="0.52" stroke-width="1.4"/>'
        )
        parts.append(
            f'<line x1="606" y1="{y_rib}" x2="582" y2="{y_rib - 3}" '
            f'stroke="#0D1016" stroke-opacity="0.52" stroke-width="1.4"/>'
        )

    # Sleeve arm creases & shoulder seam lines
    parts.append(
        '<path d="M 228 790 C 222 920, 220 1070, 232 1250" fill="none" '
        'stroke="#05070A" stroke-width="9" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 234 790 C 240 920, 240 1070, 250 1250" fill="none" '
        'stroke="#334155" stroke-opacity="0.45" stroke-width="2"/>'
    )
    parts.append(
        '<path d="M 772 790 C 778 920, 780 1070, 768 1250" fill="none" '
        'stroke="#05070A" stroke-width="9" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 766 790 C 760 920, 760 1070, 750 1250" fill="none" '
        'stroke="#3B495E" stroke-opacity="0.5" stroke-width="2"/>'
    )
    parts.append(
        '<path d="M 388 594 C 312 630, 248 672, 212 738" fill="none" '
        'stroke="#2E3645" stroke-width="1.8" stroke-dasharray="4 3"/>'
    )
    parts.append(
        '<path d="M 612 594 C 688 630, 752 672, 788 738" fill="none" '
        'stroke="#384457" stroke-width="1.8" stroke-dasharray="4 3"/>'
    )
    parts.append(
        '<path d="M 186 708 C 232 686, 286 696, 318 750 C 328 795, 296 845, 252 835 '
        'C 210 822, 158 750, 186 708 Z" fill="url(#bomberSheen)"/>'
    )
    parts.append(
        '<path d="M 814 708 C 768 686, 714 696, 682 750 C 672 795, 704 845, 748 835 '
        'C 790 822, 842 750, 814 708 Z" fill="url(#bomberSheen)"/>'
    )

    # Open Bomber Inner Vertical Placket & Metallic Zipper Track
    parts.append('<path d="M 414 650 L 424 1246" fill="none" stroke="#1E2430" stroke-width="14"/>')
    parts.append('<path d="M 586 650 L 576 1246" fill="none" stroke="#1C222D" stroke-width="14"/>')

    def draw_zipper(x1: float, y1: float, x2: float, y2: float, count: int, width: float = 4.5) -> str:
        elems = [
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#0A0D12" stroke-width="{width + 3}" stroke-linecap="round"/>'
        ]
        dx = (x2 - x1) / count
        dy = (y2 - y1) / count
        nx, ny = -dy, dx
        norm = math.hypot(nx, ny) or 1.0
        nx, ny = nx / norm, ny / norm
        for i in range(count + 1):
            px = x1 + i * dx
            py = y1 + i * dy
            shift = 1.3 if i % 2 == 0 else -1.3
            tx = px + nx * shift
            ty = py + ny * shift
            col = "#CBD5E1" if i % 2 == 0 else "#64748B"
            elems.append(
                f'<line x1="{tx - nx * (width * 0.4):.1f}" y1="{ty - ny * (width * 0.4):.1f}" '
                f'x2="{tx + nx * (width * 0.4):.1f}" y2="{ty + ny * (width * 0.4):.1f}" '
                f'stroke="{col}" stroke-width="1.8" stroke-linecap="round"/>'
            )
        return "".join(elems)

    parts.append(draw_zipper(414, 654, 424, 1246, 108, width=4.4))
    parts.append(
        '<path d="M 584 654 L 574 1246" fill="none" stroke="#333C4B" stroke-width="1.6" stroke-dasharray="4 3"/>'
    )

    # Diagonal bomber welt pockets
    parts.append('<path d="M 270 960 L 336 1068" fill="none" stroke="#080A0F" stroke-width="12" stroke-linecap="round"/>')
    parts.append('<path d="M 274 960 L 340 1068" fill="none" stroke="#2D3646" stroke-width="2" stroke-linecap="round"/>')
    parts.append('<path d="M 730 960 L 664 1068" fill="none" stroke="#080A0F" stroke-width="12" stroke-linecap="round"/>')
    parts.append('<path d="M 726 960 L 660 1068" fill="none" stroke="#334155" stroke-width="2" stroke-linecap="round"/>')

    # Sleeve Utility Pocket with orange flight tag
    parts.append(
        '<path d="M 152 802 L 198 790 L 210 868 L 164 880 Z" '
        'fill="#161A22" stroke="#2F3847" stroke-width="1.4" stroke-linejoin="round"/>'
    )
    parts.append(draw_zipper(162, 804, 174, 874, 15, width=3.8))
    parts.append(
        '<rect x="155" y="800" width="12" height="6" rx="2" transform="rotate(-14 161 803)" fill="url(#chromeHardware)"/>'
    )
    parts.append('<path d="M 157 806 L 152 826 L 160 828 L 163 807 Z" fill="#F97316"/>')

    # Minimalist Circular Mars-Orbit Mission Patch (text-free)
    px, py, pr = 670, 772, 34
    parts.append(f'<circle cx="{px}" cy="{py}" r="{pr + 3}" fill="#080A0F" stroke="#3B495E" stroke-width="2"/>')
    parts.append(f'<circle cx="{px}" cy="{py}" r="{pr}" fill="#0C1729"/>')
    parts.append(f'<circle cx="{px + 7}" cy="{py - 4}" r="14" fill="url(#marsPatchGrad)"/>')
    parts.append(
        f'<path d="M {px - 26} {py + 14} Q {px - 2} {py - 18} {px + 28} {py - 12}" '
        f'fill="none" stroke="#F8FAFC" stroke-width="2.4" stroke-linecap="round"/>'
    )
    parts.append(f'<circle cx="{px - 16}" cy="{py - 12}" r="2.2" fill="#38BDF8"/>')

    return svg_wrap("".join(parts), defs)


def build_head_and_face_svg(
    blink: float = 0.0,
    mouth_open: float = 0.0,
    mouth_wide: float = 0.0,
) -> str:
    defs = """
    <radialGradient id="faceBase" cx="46%" cy="40%" r="60%">
      <stop offset="0%" stop-color="#FFE0CC"/>
      <stop offset="46%" stop-color="#EEC0A4"/>
      <stop offset="80%" stop-color="#CA9173"/>
      <stop offset="100%" stop-color="#A66E54"/>
    </radialGradient>
    <radialGradient id="foreheadGlow" cx="48%" cy="32%" r="38%">
      <stop offset="0%" stop-color="#FFF0E4" stop-opacity="0.48"/>
      <stop offset="100%" stop-color="#F6CBB0" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="cheekL" cx="45%" cy="48%" r="50%">
      <stop offset="0%" stop-color="#FFD9BE" stop-opacity="0.42"/>
      <stop offset="100%" stop-color="#EEC0A4" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="cheekR" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#D7A790" stop-opacity="0.30"/>
      <stop offset="100%" stop-color="#C28D73" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="chinSoftGlow" cx="50%" cy="44%" r="50%">
      <stop offset="0%" stop-color="#FFE4D0" stop-opacity="0.36"/>
      <stop offset="65%" stop-color="#EEC0A4" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#CA9173" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="jawWarmL" x1="0" y1="0.4" x2="0.4" y2="0.6">
      <stop offset="0%" stop-color="#FB923C" stop-opacity="0.34"/>
      <stop offset="45%" stop-color="#FDBA74" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="jawCoolR" x1="0" y1="0.3" x2="1" y2="0.6">
      <stop offset="0%" stop-color="#000000" stop-opacity="0"/>
      <stop offset="74%" stop-color="#5B4442" stop-opacity="0.28"/>
      <stop offset="94%" stop-color="#35465C" stop-opacity="0.42"/>
      <stop offset="100%" stop-color="#38BDF8" stop-opacity="0.54"/>
    </linearGradient>
    <linearGradient id="noseBridge" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#CC9375" stop-opacity="0"/>
      <stop offset="44%" stop-color="#FFF0E4" stop-opacity="0.48"/>
      <stop offset="72%" stop-color="#DFAA8D" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#9E6A52" stop-opacity="0.30"/>
    </linearGradient>
    <radialGradient id="noseTipGlow" cx="46%" cy="42%" r="52%">
      <stop offset="0%" stop-color="#FFEFE2" stop-opacity="0.38"/>
      <stop offset="65%" stop-color="#EEC0A4" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#CC9375" stop-opacity="0"/>
    </radialGradient>

    <linearGradient id="upperLip" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#B97566"/>
      <stop offset="100%" stop-color="#8A4E42"/>
    </linearGradient>
    <linearGradient id="lowerLip" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#D08B7C"/>
      <stop offset="65%" stop-color="#DE9D8E"/>
      <stop offset="100%" stop-color="#B67264"/>
    </linearGradient>

    <!-- Elon's Tousled Dark Chestnut-Brown Hair -->
    <linearGradient id="hairBase" x1="0.15" y1="0" x2="0.88" y2="1">
      <stop offset="0%" stop-color="#4A3B31"/>
      <stop offset="36%" stop-color="#2D231D"/>
      <stop offset="74%" stop-color="#1A1512"/>
      <stop offset="100%" stop-color="#0E0D0E"/>
    </linearGradient>
    <linearGradient id="hairSideL" x1="0" y1="0" x2="1" y2="0.6">
      <stop offset="0%" stop-color="#4A3428"/>
      <stop offset="55%" stop-color="#2B221D"/>
      <stop offset="100%" stop-color="#191412"/>
    </linearGradient>
    <linearGradient id="hairSideR" x1="0" y1="0" x2="1" y2="0.6">
      <stop offset="0%" stop-color="#241D18"/>
      <stop offset="70%" stop-color="#141315"/>
      <stop offset="100%" stop-color="#192F45"/>
    </linearGradient>

    <clipPath id="hairClip">
      <path d="M 380 342 C 368 292, 370 238, 392 198 C 414 156, 464 140, 518 144
               C 574 148, 612 174, 624 218 C 634 256, 632 298, 620 342
               C 612 316, 608 276, 594 252 C 574 234, 544 226, 512 224
               C 476 232, 442 230, 412 248 C 394 272, 388 314, 380 342 Z"/>
    </clipPath>
    """

    parts: list[str] = []

    # 1. Ears
    parts.append(
        '<path d="M 382 342 C 362 340, 354 366, 358 398 C 363 426, 378 438, 391 430 Z" '
        'fill="#DDA587" stroke="#B0775B" stroke-width="1.2"/>'
    )
    parts.append(
        '<path d="M 378 357 C 367 362, 365 386, 371 408 C 376 414, 382 410, 384 396" '
        'fill="none" stroke="#A66D52" stroke-width="2.2" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 618 342 C 638 340, 646 366, 642 398 C 637 426, 622 438, 609 430 Z" '
        'fill="#C1896D" stroke="#8C5943" stroke-width="1.2"/>'
    )
    parts.append(
        '<path d="M 622 357 C 633 362, 635 386, 629 408 C 624 414, 618 410, 616 396" '
        'fill="none" stroke="#85513B" stroke-width="2.2" stroke-linecap="round"/>'
    )

    # 2. Elon's Head & Jaw Silhouette (slightly fuller lower cheeks, strong squared-off chin)
    head_path = (
        "M 384 266 "
        "C 378 308, 376 352, 381 398 "
        "C 386 446, 398 482, 422 506 "
        "C 444 528, 468 538, 500 538 "
        "C 532 538, 556 528, 578 506 "
        "C 602 482, 614 446, 619 398 "
        "C 624 352, 622 308, 616 266 "
        "C 606 214, 560 188, 500 188 "
        "C 440 188, 394 214, 384 266 Z"
    )
    parts.append(f'<path d="{head_path}" fill="url(#faceBase)"/>')
    parts.append(f'<path d="{head_path}" fill="url(#jawWarmL)"/>')
    parts.append(f'<path d="{head_path}" fill="url(#jawCoolR)"/>')

    # 3. Soft Facial Volume Shading (no hard cutouts or pasted ovals)
    parts.append('<ellipse cx="496" cy="268" rx="84" ry="42" fill="url(#foreheadGlow)"/>')
    parts.append('<ellipse cx="422" cy="390" rx="46" ry="26" fill="url(#cheekL)"/>')
    parts.append('<ellipse cx="578" cy="390" rx="42" ry="24" fill="url(#cheekR)"/>')
    parts.append('<ellipse cx="500" cy="513" rx="32" ry="17" fill="url(#chinSoftGlow)"/>')
    parts.append(
        '<path d="M 476 492 Q 500 497 524 492" fill="none" stroke="#B47A5E" '
        'stroke-opacity="0.28" stroke-width="2.0" stroke-linecap="round"/>'
    )

    # Subtle brow-furrow & gentle forehead lines
    parts.append(
        '<path d="M 494 298 L 492 314 M 506 298 L 508 314" fill="none" '
        'stroke="#B87E62" stroke-opacity="0.24" stroke-width="1.5" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 456 272 Q 500 268 544 272" fill="none" '
        'stroke="#B87E62" stroke-opacity="0.14" stroke-width="1.2" stroke-linecap="round"/>'
    )

    # 4. Nose (straight bridge, sculpted medium-rounded tip)
    parts.append(
        '<path d="M 508 326 C 513 358, 521 388, 526 404 C 520 416, 510 421, 500 421 '
        'L 500 326 Z" fill="#B57A5F" fill-opacity="0.24"/>'
    )
    parts.append(
        '<path d="M 490 326 L 509 326 L 513 402 C 507 414, 493 414, 487 402 Z" '
        'fill="url(#noseBridge)"/>'
    )
    parts.append('<ellipse cx="498" cy="400" rx="14" ry="11" fill="url(#noseTipGlow)"/>')
    parts.append(
        '<path d="M 475 401 C 472 412, 482 418, 492 415 C 497 419, 503 419, 508 415 '
        'C 518 418, 528 412, 525 401" fill="none" stroke="#9C644B" stroke-width="1.9" stroke-linecap="round"/>'
    )
    parts.append('<ellipse cx="487" cy="412" rx="5.4" ry="2.6" fill="#6F3F2B" fill-opacity="0.60"/>')
    parts.append('<ellipse cx="513" cy="412" rx="5.4" ry="2.6" fill="#6F3F2B" fill-opacity="0.60"/>')

    # Subtle nasolabial creases
    parts.append(
        '<path d="M 471 408 C 456 426, 446 446, 442 465" fill="none" '
        'stroke="#AF755B" stroke-opacity="0.32" stroke-width="1.8" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 529 408 C 544 426, 554 446, 558 465" fill="none" '
        'stroke="#9E654D" stroke-opacity="0.36" stroke-width="1.8" stroke-linecap="round"/>'
    )

    # 5. Elon's Signature Confident Slight Asymmetric Smirk (wide, calm, closed lips)
    parts.append(
        '<path d="M 494 425 L 494 441 M 506 425 L 506 441" fill="none" '
        'stroke="#BD856A" stroke-opacity="0.20" stroke-width="1.4" stroke-linecap="round"/>'
    )
    if mouth_open > 0.015 or abs(mouth_wide) > 0.015:
        import sys
        anim_dir = str(Path(__file__).resolve().parent.parent / "ceo-portrait-videos")
        if anim_dir not in sys.path:
            sys.path.insert(0, anim_dir)
        from anim_svg import MouthStyle, build_animated_mouth_svg

        parts.append(
            build_animated_mouth_svg(
                mouth_open,
                mouth_wide,
                MouthStyle(
                    x_left=448,
                    x_right=554,
                    mid_y=458.0,
                    smirk_dy=-3.5,
                    stroke_color="#66342A",
                    corner_color="#9E654D",
                    chin_shadow_color="#A66D52",
                    smile_highlight="#FFE0D6",
                ),
            )
        )
    else:
        parts.append(
            '<path d="M 450 458 C 470 453, 487 450, 500 453 C 513 450, 530 452, 552 454 '
            'C 534 461, 515 462, 500 461 C 485 462, 466 461, 450 458 Z" fill="url(#upperLip)"/>'
        )
        parts.append(
            '<path d="M 452 458 C 474 462, 528 461, 550 454 C 538 469, 519 474, 500 474 '
            'C 481 474, 464 469, 452 458 Z" fill="url(#lowerLip)"/>'
        )
        parts.append(
            '<path d="M 448 457 C 466 462, 485 462, 500 461 C 517 461, 536 458, 554 451" '
            'fill="none" stroke="#66342A" stroke-width="2.1" stroke-linecap="round"/>'
        )
        parts.append(
            '<path d="M 448 454 C 443 458, 444 462, 448 465" fill="none" '
            'stroke="#9E654D" stroke-opacity="0.42" stroke-width="1.5" stroke-linecap="round"/>'
        )
        parts.append(
            '<path d="M 554 448 C 559 451, 559 456, 555 460" fill="none" '
            'stroke="#8E5640" stroke-opacity="0.48" stroke-width="1.5" stroke-linecap="round"/>'
        )
        parts.append('<ellipse cx="500" cy="467" rx="14" ry="2.6" fill="#FFE0D6" fill-opacity="0.30"/>')
        parts.append(
            '<path d="M 476 480 Q 500 486 524 480" fill="none" stroke="#A66D52" '
            'stroke-opacity="0.34" stroke-width="2.6" stroke-linecap="round"/>'
        )

    # 6. Deep-Set Focused Half-Squint Blue-Gray Eyes (Elon's characteristic gaze)
    def draw_eye(cx: float, cy: float, side: int) -> str:
        inner_x = cx - side * 19
        outer_x = cx + side * 22
        elems = [
            # Deep-set brow shadow
            f'<path d="M {inner_x - side * 3} {cy - 8} Q {cx} {cy - 20} {outer_x + side * 4} {cy - 7}" '
            f'fill="none" stroke="#9F684E" stroke-opacity="0.42" stroke-width="7" stroke-linecap="round"/>',
            # Sclera (slightly narrower vertical aperture for focused visionary gaze)
            f'<path d="M {inner_x} {cy + 1} Q {cx} {cy - 8.5} {outer_x} {cy + 0.5} '
            f'Q {cx} {cy + 7.5} {inner_x} {cy + 1} Z" fill="#F4F1EE"/>',
            # Blue-gray iris slightly hooded by upper lid
            f'<circle cx="{cx}" cy="{cy + 0.5}" r="8.2" fill="#446275"/>',
            f'<circle cx="{cx}" cy="{cy + 0.5}" r="6.6" fill="#5D8299"/>',
            f'<circle cx="{cx}" cy="{cy + 0.5}" r="4.0" fill="#0F1722"/>',
            f'<circle cx="{cx - 2.6}" cy="{cy - 1.6}" r="2.2" fill="#FFFFFF" fill-opacity="0.95"/>',
            f'<circle cx="{cx + 2.8}" cy="{cy + 2.2}" r="1.0" fill="#BAE6FD" fill-opacity="0.7"/>',
            # Hooded upper lid crossing slightly over top of iris
            f'<path d="M {inner_x - side * 2} {cy + 1} Q {cx} {cy - 9} {outer_x + side * 2} {cy + 0.5}" '
            f'fill="none" stroke="#241813" stroke-width="2.7" stroke-linecap="round"/>',
            f'<path d="M {inner_x} {cy - 3.5} Q {cx} {cy - 12} {outer_x} {cy - 3}" '
            f'fill="none" stroke="#925A42" stroke-opacity="0.54" stroke-width="1.3" stroke-linecap="round"/>',
            f'<path d="M {inner_x + side * 2} {cy + 5} Q {cx} {cy + 8.5} {outer_x - side * 2} {cy + 4.5}" '
            f'fill="none" stroke="#BA8266" stroke-opacity="0.46" stroke-width="1.3" stroke-linecap="round"/>',
        ]
        return "".join(elems)

    parts.append(draw_eye(444, 346, -1))
    parts.append(draw_eye(556, 346, 1))
    if blink > 0.015:
        import sys
        anim_dir = str(Path(__file__).resolve().parent.parent / "ceo-portrait-videos")
        if anim_dir not in sys.path:
            sys.path.insert(0, anim_dir)
        from anim_svg import EyeSpec, build_animated_eyelids_svg

        parts.append(
            build_animated_eyelids_svg(
                [EyeSpec(444, 346, 19, 22, 8.5, 7.5), EyeSpec(556, 346, 22, 19, 8.5, 7.5)],
                blink,
                lid_color="#DDA487",
                lid_shadow="#9F684E",
                lash_color="#241813",
            )
        )

    # 7. Focused Slightly Sloped Eyebrows (inner ends dipping slightly)
    parts.append(
        '<path d="M 410 322 C 428 313, 456 314, 480 322 C 470 327, 442 323, 410 326 Z" '
        'fill="#2C221D" stroke="#1C1512" stroke-width="0.7"/>'
    )
    parts.append(
        '<path d="M 590 322 C 572 313, 544 314, 520 322 C 530 327, 558 323, 590 326 Z" '
        'fill="#261E19" stroke="#17120F" stroke-width="0.7"/>'
    )

    # 8. Elon's Tousled Asymmetric Swept Hair (parted softly on left, tousled locks sweeping slightly across)
    parts.append(
        '<path d="M 390 264 C 408 238, 444 228, 500 228 C 556 226, 594 238, 610 264 '
        'L 610 278 C 590 250, 554 238, 500 240 C 446 238, 410 250, 390 278 Z" '
        'fill="#9E684E" fill-opacity="0.24"/>'
    )
    parts.append(
        '<path d="M 380 262 C 376 294, 378 324, 384 354 L 393 342 C 391 314, 393 284, 402 258 Z" '
        'fill="url(#hairSideL)"/>'
    )
    parts.append(
        '<path d="M 620 262 C 624 294, 622 324, 616 354 L 607 342 C 609 314, 607 284, 598 258 Z" '
        'fill="url(#hairSideR)"/>'
    )

    hair_silhouette = (
        "M 380 342 C 368 292, 370 238, 392 198 C 414 156, 464 140, 518 144 "
        "C 574 148, 612 174, 624 218 C 634 256, 632 298, 620 342 "
        "C 612 316, 608 276, 594 252 C 574 234, 544 226, 512 224 "
        "C 476 232, 442 230, 412 248 C 394 272, 388 314, 380 342 Z"
    )
    parts.append(f'<path d="{hair_silhouette}" fill="url(#hairBase)"/>')

    # Tousled swept locks breaking the hairline organically
    hair_inner: list[str] = []
    hair_locks = [
        ("M 412 246 C 430 194, 466 164, 518 154 C 488 176, 464 206, 444 236 Z", "#524034", 0.92),
        ("M 446 232 C 470 182, 508 156, 558 156 C 526 178, 502 204, 480 230 Z", "#634E41", 0.88),
        ("M 484 226 C 512 180, 548 162, 590 174 C 562 188, 536 208, 516 230 Z", "#3E3129", 0.90),
        ("M 526 228 C 554 190, 584 182, 614 202 C 588 206, 564 218, 548 238 Z", "#2A221D", 0.88),
        ("M 386 260 C 394 216, 416 184, 448 172 C 424 198, 410 228, 402 256 Z", "#3F322A", 0.85),
    ]
    for d, col, op in hair_locks:
        hair_inner.append(f'<path d="{d}" fill="{col}" fill-opacity="{op}"/>')

    rng_h = random.Random(303)
    for i in range(36):
        x0 = 390 + i * 6.2
        t = (x0 - 390) / 220.0
        y0 = 246 - 20 * math.sin(t * math.pi)
        cx1 = x0 + 20 + rng_h.uniform(-6, 8)
        cy1 = y0 - 44 - rng_h.uniform(0, 18)
        x1 = x0 + 46 + rng_h.uniform(-10, 12)
        y1 = y0 - 70 - rng_h.uniform(0, 16)
        stroke_c = rng_h.choice(["#5E4A3D", "#4E3D32", "#261E19", "#6C5647"])
        op = rng_h.uniform(0.28, 0.58)
        sw = rng_h.uniform(1.1, 2.0)
        hair_inner.append(
            f'<path d="M {x0:.1f} {y0:.1f} Q {cx1:.1f} {cy1:.1f} {x1:.1f} {y1:.1f}" '
            f'fill="none" stroke="{stroke_c}" stroke-opacity="{op:.2f}" stroke-width="{sw:.1f}" stroke-linecap="round"/>'
        )
    parts.append(f'<g clip-path="url(#hairClip)">{"".join(hair_inner)}</g>')

    # Soft natural tousled hair wave across center-right forehead
    parts.append(
        '<path d="M 442 232 C 468 238, 496 240, 526 232 C 514 220, 476 220, 442 232 Z" '
        'fill="#2A201B" fill-opacity="0.92"/>'
    )

    return svg_wrap("".join(parts), defs)


def build_rim_and_overlay_svg() -> str:
    defs = f"""
    <linearGradient id="cyanRimHair" x1="0" y1="0" x2="1" y2="0.4">
      <stop offset="0%" stop-color="{ORBITAL_CYAN}" stop-opacity="0"/>
      <stop offset="62%" stop-color="{ORBITAL_CYAN}" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="#E0F2FE" stop-opacity="0.92"/>
    </linearGradient>
    <linearGradient id="cyanRimJacket" x1="0" y1="0" x2="0.1" y2="1">
      <stop offset="0%" stop-color="{ORBITAL_CYAN}" stop-opacity="0.25"/>
      <stop offset="32%" stop-color="#7DD3FC" stop-opacity="0.90"/>
      <stop offset="78%" stop-color="{ORBITAL_CYAN}" stop-opacity="0.68"/>
      <stop offset="100%" stop-color="{ORBITAL_CYAN}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="amberRimJacket" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{MARS_AMBER}" stop-opacity="0.18"/>
      <stop offset="32%" stop-color="{LAUNCH_GOLD}" stop-opacity="0.82"/>
      <stop offset="78%" stop-color="{MARS_AMBER}" stop-opacity="0.58"/>
      <stop offset="100%" stop-color="{MARS_AMBER}" stop-opacity="0"/>
    </linearGradient>
    """
    parts: list[str] = []

    # Cool Orbital Cyan Rim Light on right side
    parts.append(
        '<path d="M 556 154 C 596 170, 618 206, 626 250 C 630 282, 628 310, 620 336" '
        'fill="none" stroke="url(#cyanRimHair)" stroke-width="3.0" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 640 350 C 646 370, 644 402, 634 420" '
        'fill="none" stroke="#7DD3FC" stroke-opacity="0.65" stroke-width="2.1" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 616 414 C 609 452, 595 484, 574 506" '
        'fill="none" stroke="#7DD3FC" stroke-opacity="0.52" stroke-width="2.2" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 602 582 C 662 598, 768 628, 826 675 C 878 720, 898 835, 912 1246" '
        'fill="none" stroke="url(#cyanRimJacket)" stroke-width="3.8" stroke-linecap="round"/>'
    )

    # Warm Starship-Launch Amber Rim Light on left side
    parts.append(
        '<path d="M 426 170 C 398 188, 384 218, 378 258 C 374 288, 376 312, 382 334" '
        'fill="none" stroke="#FDBA74" stroke-opacity="0.52" stroke-width="2.4" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 384 414 C 391 452, 405 484, 426 506" '
        'fill="none" stroke="#FB923C" stroke-opacity="0.45" stroke-width="2.0" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 398 582 C 338 598, 232 628, 174 675 C 122 720, 102 835, 88 1246" '
        'fill="none" stroke="url(#amberRimJacket)" stroke-width="3.4" stroke-linecap="round"/>'
    )

    # Subtle atmospheric bokeh
    rng = random.Random(88)
    for _ in range(28):
        px = rng.choice([rng.uniform(35, 285), rng.uniform(715, 965)])
        py = rng.uniform(60, 1180)
        pr = rng.uniform(1.4, 4.4)
        op = rng.uniform(0.18, 0.58)
        col = rng.choice([ORBITAL_CYAN, "#BAE6FD", LAUNCH_GOLD, "#FFFFFF"])
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{pr:.1f}" fill="{col}" fill-opacity="{op:.2f}"/>')

    return svg_wrap("".join(parts), defs)


def build_edge_fade_svg() -> str:
    defs = """
    <linearGradient id="bottomEdgeFade" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#020307" stop-opacity="0"/>
      <stop offset="58%" stop-color="#020307" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#020307" stop-opacity="0.68"/>
    </linearGradient>
    """
    return svg_wrap(
        f'<rect x="0" y="1080" width="{SVG_W}" height="170" fill="url(#bottomEdgeFade)"/>',
        defs,
    )


def screen_blend(base: Image.Image, glow: Image.Image, strength: float = 1.0) -> Image.Image:
    b = np.asarray(base, dtype=np.float32) / 255.0
    g = (np.asarray(glow, dtype=np.float32) / 255.0) * strength
    g_rgb = g[..., :3] * g[..., 3:4]
    out_rgb = 1.0 - (1.0 - b[..., :3]) * (1.0 - np.clip(g_rgb, 0.0, 1.0))
    out = np.dstack([out_rgb, np.ones_like(b[..., 3])])
    return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8))


def add_vignette_and_grain(img: Image.Image) -> Image.Image:
    arr = np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w]
    nx = (xx - w * 0.5) / (w * 0.5)
    ny = (yy - h * 0.45) / (h * 0.55)
    dist = np.sqrt(nx * nx + ny * ny)
    vignette = 1.0 - 0.30 * np.clip((dist - 0.58) / 0.85, 0.0, 1.0) ** 1.6
    arr *= vignette[..., None]

    rng = np.random.default_rng(2027)
    grain = rng.normal(0.0, 0.006, size=(h, w, 1)).astype(np.float32)
    arr = np.clip(arr + grain, 0.0, 1.0)
    return Image.fromarray((arr * 255.0).astype(np.uint8))


def generate(output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)

    bg_img = rasterize_svg(build_background_svg())
    glow_soft = rasterize_svg(build_glow_svg()).filter(ImageFilter.GaussianBlur(radius=68))
    body_img = rasterize_svg(build_jacket_and_body_svg())
    head_img = rasterize_svg(build_head_and_face_svg())
    rim_img = rasterize_svg(build_rim_and_overlay_svg())
    edge_img = rasterize_svg(build_edge_fade_svg())

    bg_bloom = bg_img.filter(ImageFilter.GaussianBlur(radius=18))
    rim_bloom = rim_img.filter(ImageFilter.GaussianBlur(radius=14))

    canvas = screen_blend(bg_img, bg_bloom, strength=0.22)
    canvas = screen_blend(canvas, glow_soft, strength=0.95)
    canvas = Image.alpha_composite(canvas, body_img)
    canvas = Image.alpha_composite(canvas, head_img)
    canvas = screen_blend(canvas, rim_bloom, strength=0.58)
    canvas = Image.alpha_composite(canvas, rim_img)
    canvas = Image.alpha_composite(canvas, edge_img)

    final_img = add_vignette_and_grain(canvas)

    out_png = output_dir / "elon_musk_spacex.png"
    final_img.save(out_png, format="PNG", optimize=True)
    return out_png


if __name__ == "__main__":
    project_dir = Path(__file__).resolve().parent
    result = generate(project_dir)
    print(f"Generated portrait: {result}")
