"""
Programmatic Portrait Generator: Sundar Pichai (CEO of Google)
==============================================================
Generates a high-resolution (1400x1750) stylized editorial portrait of
Google CEO Sundar Pichai entirely from Python code using layered procedural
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

G_BLUE = "#4285F4"
G_RED = "#EA4335"
G_YELLOW = "#FBBC05"
G_GREEN = "#34A853"
GEMINI_CYAN = "#60A5FA"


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


def four_point_star(cx: float, cy: float, r_outer: float, r_inner: float) -> str:
    """Smooth concave 4-point Gemini-style mathematical star."""
    return (
        f"M {cx} {cy - r_outer} "
        f"Q {cx + r_inner * 0.25} {cy - r_inner * 0.25} {cx + r_outer} {cy} "
        f"Q {cx + r_inner * 0.25} {cy + r_inner * 0.25} {cx} {cy + r_outer} "
        f"Q {cx - r_inner * 0.25} {cy + r_inner * 0.25} {cx - r_outer} {cy} "
        f"Q {cx - r_inner * 0.25} {cy - r_inner * 0.25} {cx} {cy - r_outer} Z"
    )


def build_background_svg() -> str:
    defs = f"""
    <radialGradient id="googleStageBg" cx="50%" cy="38%" r="76%">
      <stop offset="0%" stop-color="#101B36"/>
      <stop offset="42%" stop-color="#091022"/>
      <stop offset="78%" stop-color="#040711"/>
      <stop offset="100%" stop-color="#020308"/>
    </radialGradient>
    <radialGradient id="stageBlueSpot" cx="50%" cy="35%" r="45%">
      <stop offset="0%" stop-color="{G_BLUE}" stop-opacity="0.28"/>
      <stop offset="50%" stop-color="#1E40AF" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="quadSpectrum" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{G_RED}" stop-opacity="0.65"/>
      <stop offset="32%" stop-color="{G_YELLOW}" stop-opacity="0.65"/>
      <stop offset="66%" stop-color="{G_GREEN}" stop-opacity="0.65"/>
      <stop offset="100%" stop-color="{G_BLUE}" stop-opacity="0.75"/>
    </linearGradient>
    <linearGradient id="geminiSparkGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#93C5FD"/>
      <stop offset="50%" stop-color="{G_BLUE}"/>
      <stop offset="100%" stop-color="#A78BFA"/>
    </linearGradient>
    <linearGradient id="floorFade" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#000000" stop-opacity="0"/>
      <stop offset="100%" stop-color="#020308" stop-opacity="0.90"/>
    </linearGradient>
    """

    parts: list[str] = [
        f'<rect width="{SVG_W}" height="{SVG_H}" fill="url(#googleStageBg)"/>',
        f'<rect width="{SVG_W}" height="{SVG_H}" fill="url(#stageBlueSpot)"/>',
    ]

    # Subtle architectural keynote dot-matrix / tensor backdrop
    dots: list[str] = []
    for x in range(48, SVG_W, 56):
        for y in range(48, 980, 56):
            dx = abs(x - 500) / 500.0
            op = 0.04 + 0.08 * dx
            dots.append(f'<circle cx="{x}" cy="{y}" r="1.2" fill="#93C5FD" fill-opacity="{op:.2f}"/>')
    parts.append(f'<g>{"".join(dots)}</g>')

    # Concentric Google 4-color subtle keynote orbital rings behind subject
    cx, cy = 500, 392
    for r, sw, op, dash in [
        (338, 1.4, 0.24, "12 10"),
        (376, 2.4, 0.34, "140 24 40 24"),
        (434, 1.2, 0.16, "4 10"),
    ]:
        parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" '
            f'stroke="url(#quadSpectrum)" stroke-width="{sw}" stroke-opacity="{op}" '
            f'stroke-dasharray="{dash}"/>'
        )

    # Sweeping 4-color spectrum ribbon arcs framing upper background
    parts.append(
        '<path d="M -40 315 Q 500 500 1040 250" fill="none" stroke="url(#quadSpectrum)" '
        'stroke-width="2.2" stroke-opacity="0.28"/>'
    )
    parts.append(
        '<path d="M -40 355 Q 500 545 1040 295" fill="none" stroke="url(#quadSpectrum)" '
        'stroke-width="1.2" stroke-opacity="0.16" stroke-dasharray="10 8"/>'
    )

    # Subtle Gemini 4-point mathematical stars in peripheral cosmos
    star_specs = [
        (165, 220, 26, 22, 0.55),
        (840, 250, 32, 26, 0.60),
        (125, 520, 14, 11, 0.42),
        (875, 480, 18, 14, 0.45),
        (220, 125, 11, 9, 0.35),
        (785, 130, 13, 10, 0.38),
    ]
    for sx, sy, ro, ri, sop in star_specs:
        parts.append(
            f'<path d="{four_point_star(sx, sy, ro, ri)}" fill="url(#geminiSparkGrad)" fill-opacity="{sop}"/>'
        )

    parts.append(f'<rect x="0" y="920" width="{SVG_W}" height="330" fill="url(#floorFade)"/>')
    return svg_wrap("".join(parts), defs)


def build_glow_svg() -> str:
    """Layer Gaussian-blurred and screen-blended for stage aura & 4-color edge glow."""
    parts: list[str] = [
        f'<ellipse cx="500" cy="378" rx="260" ry="270" fill="{G_BLUE}" fill-opacity="0.30"/>',
        f'<ellipse cx="515" cy="360" rx="165" ry="180" fill="#93C5FD" fill-opacity="0.18"/>',
        # Right Google-blue rim aura
        f'<path d="M 605 185 C 648 260, 642 410, 616 515 C 688 572, 815 620, 858 740 '
        f'L 885 1150 L 820 1150 L 795 765 C 756 655, 642 612, 588 552 Z" '
        f'fill="{G_BLUE}" fill-opacity="0.24"/>',
        # Left subtle warm amber/coral rim aura
        f'<path d="M 395 195 C 350 275, 355 420, 382 520 C 310 578, 192 624, 154 742 '
        f'L 132 1150 L 198 1150 L 222 765 C 258 655, 365 612, 412 552 Z" '
        f'fill="{G_YELLOW}" fill-opacity="0.16"/>',
        # Soft glow behind Gemini stars
        '<circle cx="165" cy="220" r="46" fill="#60A5FA" fill-opacity="0.22"/>',
        '<circle cx="840" cy="250" r="54" fill="#60A5FA" fill-opacity="0.24"/>',
    ]
    return svg_wrap("".join(parts))


def build_suit_and_body_svg() -> str:
    """
    Sundar Pichai's tailored Google I/O keynote silhouette:
    Midnight-navy tailored blazer with clean notched lapels over a dark
    slate-charcoal fine-knit crewneck tee, accented with a minimal 4-dot lapel pin.
    """
    defs = f"""
    <linearGradient id="neckBase" x1="0" y1="0" x2="1" y2="0.12">
      <stop offset="0%" stop-color="#A86E4E"/>
      <stop offset="36%" stop-color="#CE936E"/>
      <stop offset="68%" stop-color="#BF825E"/>
      <stop offset="100%" stop-color="#855036"/>
    </linearGradient>
    <linearGradient id="neckShadow" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#3E1D11" stop-opacity="0.68"/>
      <stop offset="52%" stop-color="#683723" stop-opacity="0.24"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </linearGradient>

    <linearGradient id="knitTee" x1="0.15" y1="0" x2="0.85" y2="1">
      <stop offset="0%" stop-color="#202531"/>
      <stop offset="52%" stop-color="#141821"/>
      <stop offset="100%" stop-color="#0A0D12"/>
    </linearGradient>

    <!-- Tailored Midnight-Navy Suit Blazer -->
    <linearGradient id="blazerL" x1="0.05" y1="0" x2="0.95" y2="0.7">
      <stop offset="0%" stop-color="#2C354D"/>
      <stop offset="28%" stop-color="#1B2336"/>
      <stop offset="68%" stop-color="#0F1523"/>
      <stop offset="100%" stop-color="#070A12"/>
    </linearGradient>
    <linearGradient id="blazerR" x1="0" y1="0.1" x2="1" y2="0.75">
      <stop offset="0%" stop-color="#0C111D"/>
      <stop offset="46%" stop-color="#161E31"/>
      <stop offset="84%" stop-color="#22304E"/>
      <stop offset="100%" stop-color="#1E3C6E"/>
    </linearGradient>
    <linearGradient id="lapelL" x1="0" y1="0" x2="1" y2="0.8">
      <stop offset="0%" stop-color="#2F3B57"/>
      <stop offset="50%" stop-color="#1B2438"/>
      <stop offset="100%" stop-color="#0F1523"/>
    </linearGradient>
    <linearGradient id="lapelR" x1="0" y1="0" x2="1" y2="0.8">
      <stop offset="0%" stop-color="#111828"/>
      <stop offset="50%" stop-color="#212C45"/>
      <stop offset="100%" stop-color="#314266"/>
    </linearGradient>
    <linearGradient id="clothSheen" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#93C5FD" stop-opacity="0.18"/>
      <stop offset="50%" stop-color="#475569" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </linearGradient>
    """

    parts: list[str] = []

    # 1. Neck & Collarbones
    parts.append(
        '<path d="M 428 492 C 428 552, 414 606, 372 652 L 628 652 '
        'C 586 606, 572 552, 572 492 Z" fill="url(#neckBase)"/>'
    )
    parts.append(
        '<path d="M 428 492 C 455 546, 545 546, 572 492 L 572 586 '
        'C 532 612, 468 612, 428 586 Z" fill="url(#neckShadow)"/>'
    )
    parts.append(
        '<path d="M 450 552 C 462 590, 478 618, 494 634" fill="none" '
        'stroke="#945C3E" stroke-opacity="0.34" stroke-width="4.5" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 550 552 C 538 590, 522 618, 506 634" fill="none" '
        'stroke="#7B4930" stroke-opacity="0.36" stroke-width="4.5" stroke-linecap="round"/>'
    )

    # 2. Dark Charcoal Crewneck Fine-Knit Tee
    parts.append(
        '<path d="M 372 614 Q 500 666 628 614 L 648 1250 L 352 1250 Z" fill="url(#knitTee)"/>'
    )
    parts.append(
        '<path d="M 392 604 Q 500 680 608 604 L 618 626 Q 500 704 382 626 Z" '
        'fill="#222836" stroke="#333C4F" stroke-width="1.2"/>'
    )
    parts.append(
        '<path d="M 456 750 C 468 835, 474 935, 464 1080" fill="none" '
        'stroke="#2A3242" stroke-opacity="0.35" stroke-width="10" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 544 745 C 532 830, 526 930, 536 1070" fill="none" '
        'stroke="#06080E" stroke-opacity="0.65" stroke-width="12" stroke-linecap="round"/>'
    )

    # 3. Tailored Midnight-Navy Suit Blazer (Left & Right panels + sleeves)
    parts.append(
        '<path d="M 408 584 C 354 598, 246 626, 192 672 C 142 716, 122 830, 112 1025 '
        'L 104 1250 L 428 1250 L 434 940 C 424 810, 418 665, 408 584 Z" '
        'fill="url(#blazerL)"/>'
    )
    parts.append(
        '<path d="M 592 584 C 646 598, 754 626, 808 672 C 858 716, 878 830, 888 1025 '
        'L 896 1250 L 572 1250 L 566 940 C 576 810, 582 665, 592 584 Z" '
        'fill="url(#blazerR)"/>'
    )

    # Blazer Arm Creases & Subtle Shoulder Sheen
    parts.append(
        '<path d="M 244 786 C 238 916, 236 1068, 248 1250" fill="none" '
        'stroke="#050811" stroke-width="8.5" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 250 786 C 256 916, 256 1068, 266 1250" fill="none" '
        'stroke="#3B4969" stroke-opacity="0.45" stroke-width="2"/>'
    )
    parts.append(
        '<path d="M 756 786 C 762 916, 764 1068, 752 1250" fill="none" '
        'stroke="#050811" stroke-width="8.5" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 750 786 C 744 916, 744 1068, 734 1250" fill="none" '
        'stroke="#42557D" stroke-opacity="0.50" stroke-width="2"/>'
    )
    parts.append(
        '<path d="M 196 704 C 240 682, 294 694, 326 746 C 336 788, 304 838, 260 828 '
        'C 218 815, 166 744, 196 704 Z" fill="url(#clothSheen)"/>'
    )
    parts.append(
        '<path d="M 804 704 C 760 682, 706 694, 674 746 C 664 788, 696 838, 740 828 '
        'C 782 815, 834 744, 804 704 Z" fill="url(#clothSheen)"/>'
    )

    # 4. Crisp Notched Blazer Lapels + Cast Shadows
    parts.append(
        '<path d="M 400 594 L 352 678 L 380 716 L 364 742 L 434 940 L 444 934 L 424 622 Z" '
        'fill="#05070E" fill-opacity="0.68"/>'
    )
    parts.append(
        '<path d="M 406 584 L 354 674 L 384 714 L 366 740 L 432 936 L 420 620 Z" '
        'fill="url(#lapelL)" stroke="#3A4766" stroke-width="1.4" stroke-linejoin="round"/>'
    )
    parts.append(
        '<path d="M 600 594 L 648 678 L 620 716 L 636 742 L 566 940 L 556 934 L 576 622 Z" '
        'fill="#05070E" fill-opacity="0.68"/>'
    )
    parts.append(
        '<path d="M 594 584 L 646 674 L 616 714 L 634 740 L 568 936 L 580 620 Z" '
        'fill="url(#lapelR)" stroke="#44567D" stroke-width="1.4" stroke-linejoin="round"/>'
    )
    # Subtle pick-stitching along lapel edges
    parts.append(
        '<path d="M 374 742 L 428 916" fill="none" stroke="#4E628A" '
        'stroke-opacity="0.45" stroke-width="1.2" stroke-dasharray="3 3"/>'
    )
    parts.append(
        '<path d="M 626 742 L 572 916" fill="none" stroke="#5B72A1" '
        'stroke-opacity="0.45" stroke-width="1.2" stroke-dasharray="3 3"/>'
    )

    # Lower blazer front opening edges & welt breast pocket
    parts.append('<path d="M 432 936 L 426 1246" fill="none" stroke="#2D3A54" stroke-width="2"/>')
    parts.append('<path d="M 568 936 L 574 1246" fill="none" stroke="#2D3A54" stroke-width="2"/>')
    parts.append(
        '<path d="M 624 842 L 716 824 L 720 840 L 628 858 Z" '
        'fill="#1B253B" stroke="#3D4E70" stroke-width="1.1"/>'
    )

    # Minimal 4-color Google-spectrum Lapel Pin on Left Lapel (text-free micro-emblem)
    pin_x, pin_y = 396, 756
    parts.append(f'<circle cx="{pin_x}" cy="{pin_y}" r="11" fill="#0A101D" stroke="#475569" stroke-width="1.2"/>')
    for dx, dy, col in [
        (-3.5, -3.5, G_RED),
        (3.5, -3.5, G_YELLOW),
        (3.5, 3.5, G_GREEN),
        (-3.5, 3.5, G_BLUE),
    ]:
        parts.append(f'<circle cx="{pin_x + dx}" cy="{pin_y + dy}" r="2.7" fill="{col}"/>')

    return svg_wrap("".join(parts), defs)


def build_head_and_face_svg(
    blink: float = 0.0,
    mouth_open: float = 0.0,
    mouth_wide: float = 0.0,
) -> str:
    defs = f"""
    <!-- Warm South Asian Caramel-Bronze Portrait Skin Gradients -->
    <radialGradient id="faceBase" cx="46%" cy="40%" r="60%">
      <stop offset="0%" stop-color="#DFAA84"/>
      <stop offset="48%" stop-color="#C68961"/>
      <stop offset="82%" stop-color="#A16542"/>
      <stop offset="100%" stop-color="#7D492D"/>
    </radialGradient>
    <radialGradient id="foreheadGlow" cx="48%" cy="32%" r="36%">
      <stop offset="0%" stop-color="#F2C6A4" stop-opacity="0.46"/>
      <stop offset="100%" stop-color="#D49870" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="cheekL" cx="46%" cy="48%" r="50%">
      <stop offset="0%" stop-color="#E7B38E" stop-opacity="0.40"/>
      <stop offset="100%" stop-color="#C68961" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="cheekR" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#B97B55" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#9A603E" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="jawWarmL" x1="0" y1="0.7" x2="0.4" y2="0.55">
      <stop offset="0%" stop-color="{G_YELLOW}" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="jawBlueR" x1="0" y1="0.3" x2="1" y2="0.6">
      <stop offset="0%" stop-color="#000000" stop-opacity="0"/>
      <stop offset="74%" stop-color="#4A2B1C" stop-opacity="0.28"/>
      <stop offset="93%" stop-color="#293E60" stop-opacity="0.40"/>
      <stop offset="100%" stop-color="{GEMINI_CYAN}" stop-opacity="0.52"/>
    </linearGradient>
    <linearGradient id="noseBridge" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#A86D49" stop-opacity="0"/>
      <stop offset="44%" stop-color="#F2C6A4" stop-opacity="0.44"/>
      <stop offset="72%" stop-color="#C68961" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#7D492D" stop-opacity="0.30"/>
    </linearGradient>
    <radialGradient id="noseTipGlow" cx="46%" cy="42%" r="52%">
      <stop offset="0%" stop-color="#F0C2A0" stop-opacity="0.36"/>
      <stop offset="65%" stop-color="#C68961" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#A16542" stop-opacity="0"/>
    </radialGradient>

    <!-- Beard & Hair -->
    <linearGradient id="beardGrad" x1="0" y1="0" x2="0.8" y2="1">
      <stop offset="0%" stop-color="#222328" stop-opacity="0.84"/>
      <stop offset="55%" stop-color="#2C2E35" stop-opacity="0.90"/>
      <stop offset="100%" stop-color="#15171C" stop-opacity="0.94"/>
    </linearGradient>
    <linearGradient id="hairBase" x1="0.15" y1="0" x2="0.88" y2="1">
      <stop offset="0%" stop-color="#2B2E36"/>
      <stop offset="40%" stop-color="#1B1D23"/>
      <stop offset="78%" stop-color="#111318"/>
      <stop offset="100%" stop-color="#0A0C10"/>
    </linearGradient>
    <clipPath id="hairClip">
      <path d="M 384 342 C 374 296, 376 244, 394 204 C 414 160, 458 142, 506 142
               C 558 142, 600 166, 614 208 C 626 244, 624 296, 616 342
               C 608 314, 604 276, 590 256 C 566 238, 534 232, 498 234
               C 462 232, 428 238, 408 258 C 394 278, 390 314, 384 342 Z"/>
    </clipPath>

    <linearGradient id="upperLip" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#8A4B3C"/>
      <stop offset="100%" stop-color="#693327"/>
    </linearGradient>
    <linearGradient id="lowerLip" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#A86150"/>
      <stop offset="65%" stop-color="#B9715F"/>
      <stop offset="100%" stop-color="#8C4B3B"/>
    </linearGradient>

    <!-- Thin Gunmetal Semi-Rimless Glasses -->
    <linearGradient id="frameMetal" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#64748B"/>
      <stop offset="45%" stop-color="#272D38"/>
      <stop offset="85%" stop-color="#0F131A"/>
      <stop offset="100%" stop-color="#475569"/>
    </linearGradient>
    <linearGradient id="lensTint" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#EFF6FF" stop-opacity="0.14"/>
      <stop offset="60%" stop-color="#93C5FD" stop-opacity="0.05"/>
      <stop offset="100%" stop-color="{G_BLUE}" stop-opacity="0.12"/>
    </linearGradient>
    """

    parts: list[str] = []

    # 1. Ears
    parts.append(
        '<path d="M 384 342 C 364 340, 356 364, 360 398 C 365 426, 380 438, 392 430 Z" '
        'fill="#B97B55" stroke="#8C5335" stroke-width="1.2"/>'
    )
    parts.append(
        '<path d="M 380 356 C 369 361, 367 385, 373 408 C 378 414, 384 410, 386 396" '
        'fill="none" stroke="#854D30" stroke-width="2.2" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 616 342 C 636 340, 644 364, 640 398 C 635 426, 620 438, 608 430 Z" '
        'fill="#A26745" stroke="#734027" stroke-width="1.2"/>'
    )
    parts.append(
        '<path d="M 620 356 C 631 361, 633 385, 627 408 C 622 414, 616 410, 614 396" '
        'fill="none" stroke="#6E3C24" stroke-width="2.2" stroke-linecap="round"/>'
    )

    # 2. Sundar Pichai's Head & Jaw Silhouette (slightly narrower oval-tapered mature jaw)
    head_path = (
        "M 388 268 "
        "C 383 308, 381 352, 386 398 "
        "C 392 444, 408 482, 434 506 "
        "C 456 526, 476 537, 500 538 "
        "C 524 537, 544 526, 566 506 "
        "C 592 482, 608 444, 614 398 "
        "C 619 352, 617 308, 612 268 "
        "C 602 216, 558 190, 500 190 "
        "C 442 190, 398 216, 388 268 Z"
    )
    parts.append(f'<path d="{head_path}" fill="url(#faceBase)"/>')
    parts.append(f'<path d="{head_path}" fill="url(#jawWarmL)"/>')
    parts.append(f'<path d="{head_path}" fill="url(#jawBlueR)"/>')

    # 3. Facial Volume Shading
    parts.append('<ellipse cx="496" cy="272" rx="82" ry="42" fill="url(#foreheadGlow)"/>')
    parts.append('<ellipse cx="426" cy="390" rx="44" ry="26" fill="url(#cheekL)"/>')
    parts.append('<ellipse cx="574" cy="390" rx="40" ry="24" fill="url(#cheekR)"/>')

    # Subtle gentle forehead lines
    for fy, fw in [(262, 52), (276, 60)]:
        parts.append(
            f'<path d="M {500 - fw} {fy} Q 500 {fy - 3} {500 + fw} {fy}" fill="none" '
            f'stroke="#945C3E" stroke-opacity="0.16" stroke-width="1.2" stroke-linecap="round"/>'
        )

    # 4. Nose (distinctive defined straight bridge & slightly fuller sculpted South Asian tip)
    parts.append(
        '<path d="M 508 326 C 513 358, 522 388, 527 404 C 521 416, 511 421, 500 421 '
        'L 500 326 Z" fill="#9A5F3E" fill-opacity="0.28"/>'
    )
    parts.append(
        '<path d="M 489 326 L 510 326 L 514 402 C 508 415, 492 415, 486 402 Z" '
        'fill="url(#noseBridge)"/>'
    )
    parts.append('<ellipse cx="498" cy="400" rx="15" ry="11.5" fill="url(#noseTipGlow)"/>')
    parts.append(
        '<path d="M 472 401 C 469 413, 481 419, 492 416 C 497 419, 503 419, 508 416 '
        'C 519 419, 531 413, 528 401" fill="none" stroke="#7A462B" stroke-width="2.0" stroke-linecap="round"/>'
    )
    parts.append('<ellipse cx="486" cy="412" rx="6.0" ry="2.8" fill="#4D2513" fill-opacity="0.65"/>')
    parts.append('<ellipse cx="514" cy="412" rx="6.0" ry="2.8" fill="#4D2513" fill-opacity="0.65"/>')

    # Nasolabial smile creases
    parts.append(
        '<path d="M 471 408 C 456 426, 446 446, 442 466" fill="none" '
        'stroke="#8F5639" stroke-opacity="0.38" stroke-width="1.9" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 529 408 C 544 426, 554 446, 558 466" fill="none" '
        'stroke="#7D492E" stroke-opacity="0.42" stroke-width="1.9" stroke-linecap="round"/>'
    )

    # 5. Signature Neatly Trimmed Salt-and-Pepper Beard & Mustache (softly blended, natural stubble fade)
    beard_jaw = (
        "M 386 382 "
        "C 394 426, 412 454, 434 462 "
        "C 452 468, 464 484, 474 494 "
        "C 488 502, 512 502, 526 494 "
        "C 536 484, 548 468, 566 462 "
        "C 588 454, 606 426, 614 382 "
        "C 614 438, 594 480, 566 506 "
        "C 544 526, 524 537, 500 538 "
        "C 476 537, 456 526, 434 506 "
        "C 406 480, 386 438, 386 382 Z"
    )
    parts.append(f'<path d="{beard_jaw}" fill="url(#beardGrad)" fill-opacity="0.72"/>')
    # Subtle soft goatee/soul-patch connector under lower lip (tapered, shifting slightly on jaw drop)
    chin_dy = max(0.0, mouth_open) * 5.5
    parts.append(
        f'<path d="M 488 {480 + chin_dy:.1f} Q 500 {484 + chin_dy:.1f} 512 {480 + chin_dy:.1f} '
        f'C 516 {492 + chin_dy * 0.7:.1f}, 522 {504 + chin_dy * 0.4:.1f}, 526 {512 + chin_dy * 0.3:.1f} '
        f'Q 500 518 474 {512 + chin_dy * 0.3:.1f} C 478 {504 + chin_dy * 0.4:.1f}, 484 {492 + chin_dy * 0.7:.1f}, '
        f'488 {480 + chin_dy:.1f} Z" fill="#212227" fill-opacity="0.58"/>'
    )
    # Soft feathered mustache above upper lip
    parts.append(
        '<path d="M 446 458 C 454 440, 476 434, 500 438 C 524 434, 546 440, 554 458 '
        'C 542 451, 522 447, 500 449 C 478 447, 458 451, 446 458 Z" '
        'fill="#1C1D22" fill-opacity="0.78"/>'
    )

    # Procedural fine salt-and-pepper beard & mustache hairs for natural textured edge
    rng_b = random.Random(604)
    beard_hairs: list[str] = []
    for _ in range(145):
        ang = rng_b.uniform(0.14 * math.pi, 0.86 * math.pi)
        rad_scale = rng_b.uniform(0.76, 0.99)
        bx = 500 + math.cos(ang) * 108 * rad_scale
        by = 434 + math.sin(ang) * 102 * rad_scale
        if by < 454 and abs(bx - 500) < 58:
            continue
        col = rng_b.choice(["#9CA3AF", "#D1D5DB", "#4B5563", "#1F2937"])
        op = rng_b.uniform(0.28, 0.64)
        beard_hairs.append(
            f'<line x1="{bx:.1f}" y1="{by:.1f}" x2="{bx + rng_b.uniform(-1.5, 1.5):.1f}" '
            f'y2="{by + rng_b.uniform(3.5, 7.0):.1f}" stroke="{col}" stroke-opacity="{op:.2f}" '
            f'stroke-width="1.1" stroke-linecap="round"/>'
        )
    for mx in range(450, 551, 3):
        col = rng_b.choice(["#9CA3AF", "#6B7280", "#1F2937"])
        my = 441 + abs(mx - 500) * 0.16
        beard_hairs.append(
            f'<line x1="{mx}" y1="{my:.1f}" x2="{mx + (1.5 if mx > 500 else -1.5):.1f}" '
            f'y2="{my + 6.0:.1f}" stroke="{col}" stroke-opacity="0.46" stroke-width="1.0" stroke-linecap="round"/>'
        )
    parts.append(f'<g>{"".join(beard_hairs)}</g>')

    # 6. Warm Friendly Keynote Smile (framed by mustache & beard)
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
                    x_left=454,
                    x_right=546,
                    mid_y=459.0,
                    smirk_dy=0.0,
                    stroke_color="#4D2118",
                    corner_color="#7D492D",
                    chin_shadow_color="#1C1D22",
                    has_mustache=True,
                    smile_highlight="#E8B4A0",
                ),
            )
        )
    else:
        parts.append(
            '<path d="M 458 456 C 474 450, 488 448, 500 451 C 512 448, 526 450, 542 456 '
            'C 528 462, 513 463, 500 462 C 487 463, 472 462, 458 456 Z" fill="url(#upperLip)"/>'
        )
        parts.append(
            '<path d="M 460 457 C 478 462, 522 462, 540 457 C 530 471, 516 476, 500 476 '
            'C 484 476, 470 471, 460 457 Z" fill="url(#lowerLip)"/>'
        )
        parts.append(
            '<path d="M 454 454 C 472 462, 487 463, 500 462 C 513 463, 528 462, 546 454" '
            'fill="none" stroke="#4D2118" stroke-width="2.1" stroke-linecap="round"/>'
        )
        parts.append('<ellipse cx="500" cy="468" rx="14" ry="2.6" fill="#E8B4A0" fill-opacity="0.34"/>')

    # 7. Warm Dark-Brown Intelligent Eyes
    def draw_eye(cx: float, cy: float, side: int) -> str:
        inner_x = cx - side * 19
        outer_x = cx + side * 21
        elems = [
            f'<path d="M {inner_x - side * 2} {cy - 7} Q {cx} {cy - 19} {outer_x + side * 3} {cy - 6}" '
            f'fill="none" stroke="#854E32" stroke-opacity="0.38" stroke-width="5.5" stroke-linecap="round"/>',
            f'<path d="M {inner_x} {cy + 2} Q {cx} {cy - 11} {outer_x} {cy + 1} '
            f'Q {cx} {cy + 9} {inner_x} {cy + 2} Z" fill="#F4EEEA"/>',
            f'<circle cx="{cx}" cy="{cy + 0.5}" r="8.8" fill="#2B1810"/>',
            f'<circle cx="{cx}" cy="{cy + 0.5}" r="4.8" fill="#100805"/>',
            f'<circle cx="{cx - 2.8}" cy="{cy - 2.0}" r="2.5" fill="#FFFFFF" fill-opacity="0.96"/>',
            f'<circle cx="{cx + 3.0}" cy="{cy + 2.4}" r="1.1" fill="#93C5FD" fill-opacity="0.72"/>',
            f'<path d="M {inner_x - side * 2} {cy + 2} Q {cx} {cy - 11.5} {outer_x + side * 2} {cy + 1}" '
            f'fill="none" stroke="#1E120C" stroke-width="2.6" stroke-linecap="round"/>',
            f'<path d="M {inner_x} {cy - 3} Q {cx} {cy - 14} {outer_x} {cy - 3}" '
            f'fill="none" stroke="#7A442A" stroke-opacity="0.56" stroke-width="1.2" stroke-linecap="round"/>',
            f'<path d="M {inner_x + side * 2} {cy + 6} Q {cx} {cy + 10} {outer_x - side * 2} {cy + 5.5}" '
            f'fill="none" stroke="#9C6040" stroke-opacity="0.48" stroke-width="1.2" stroke-linecap="round"/>',
        ]
        return "".join(elems)

    parts.append(draw_eye(444, 348, -1))
    parts.append(draw_eye(556, 348, 1))
    if blink > 0.015:
        import sys
        anim_dir = str(Path(__file__).resolve().parent.parent / "ceo-portrait-videos")
        if anim_dir not in sys.path:
            sys.path.insert(0, anim_dir)
        from anim_svg import EyeSpec, build_animated_eyelids_svg

        parts.append(
            build_animated_eyelids_svg(
                [EyeSpec(444, 348, 19, 21, 11, 9), EyeSpec(556, 348, 21, 19, 11, 9)],
                blink,
                lid_color="#B97B55",
                lid_shadow="#854E32",
                lash_color="#1E120C",
            )
        )

    # 8. Expressive Dark Eyebrows
    parts.append(
        '<path d="M 412 318 C 430 309, 454 309, 476 316 C 466 322, 442 320, 412 324 Z" '
        'fill="#1B1C22" stroke="#101116" stroke-width="0.6"/>'
    )
    parts.append(
        '<path d="M 588 318 C 570 309, 546 309, 524 316 C 534 322, 558 320, 588 324 Z" '
        'fill="#191A20" stroke="#0E0F14" stroke-width="0.6"/>'
    )

    # 9. Neatly Parted Dark Hair with Subtle Silver Temples
    parts.append(
        '<path d="M 390 266 C 406 242, 444 230, 500 232 C 556 230, 594 242, 610 266 '
        'L 610 280 C 590 254, 554 242, 500 244 C 446 242, 410 254, 390 280 Z" '
        'fill="#7A462B" fill-opacity="0.28"/>'
    )
    # Tapered temple sideburns blending smoothly into beard
    parts.append(
        '<path d="M 382 264 C 378 302, 380 342, 386 382 L 395 364 C 392 328, 394 290, 402 260 Z" '
        'fill="#1E2026"/>'
    )
    parts.append(
        '<path d="M 618 264 C 622 302, 620 342, 614 382 L 605 364 C 608 328, 606 290, 598 260 Z" '
        'fill="#181A20"/>'
    )

    hair_silhouette = (
        "M 384 342 C 374 296, 376 244, 394 204 C 414 160, 458 142, 506 142 "
        "C 558 142, 600 166, 614 208 C 626 244, 624 296, 616 342 "
        "C 608 314, 604 276, 590 256 C 566 238, 534 232, 498 234 "
        "C 462 232, 428 238, 408 258 C 394 278, 390 314, 384 342 Z"
    )
    parts.append(f'<path d="{hair_silhouette}" fill="url(#hairBase)"/>')

    # Soft swept hair locks & subtle silver temple streaks clipped cleanly
    hair_inner: list[str] = []
    hair_locks = [
        ("M 412 252 C 430 200, 464 164, 514 150 C 484 174, 460 204, 442 238 Z", "#2E323D", 0.90),
        ("M 448 238 C 470 186, 506 156, 554 154 C 524 176, 500 202, 480 234 Z", "#363B48", 0.85),
        ("M 488 234 C 516 184, 550 164, 588 176 C 562 190, 536 210, 516 236 Z", "#23262F", 0.88),
    ]
    for d, col, op in hair_locks:
        hair_inner.append(f'<path d="{d}" fill="{col}" fill-opacity="{op}"/>')

    rng_h = random.Random(404)
    for i in range(34):
        x0 = 392 + i * 6.2
        t = (x0 - 392) / 210.0
        y0 = 252 - 18 * math.sin(t * math.pi)
        cx1 = x0 + 18 + rng_h.uniform(-5, 8)
        cy1 = y0 - 44 - rng_h.uniform(0, 16)
        x1 = x0 + 44 + rng_h.uniform(-8, 12)
        y1 = y0 - 70 - rng_h.uniform(0, 14)
        is_temple = i < 7 or i > 27
        stroke_c = rng_h.choice(["#9CA3AF", "#6B7280", "#374151"]) if is_temple else rng_h.choice(["#4B5563", "#374151", "#1F2937"])
        op = rng_h.uniform(0.28, 0.56)
        sw = rng_h.uniform(1.0, 1.8)
        hair_inner.append(
            f'<path d="M {x0:.1f} {y0:.1f} Q {cx1:.1f} {cy1:.1f} {x1:.1f} {y1:.1f}" '
            f'fill="none" stroke="{stroke_c}" stroke-opacity="{op:.2f}" stroke-width="{sw:.1f}" stroke-linecap="round"/>'
        )
    parts.append(f'<g clip-path="url(#hairClip)">{"".join(hair_inner)}</g>')

    # 10. Signature Sleek Thin Gunmetal Semi-Rimless Rectangular Eyeglasses
    lens_l = "M 395 334 C 395 329, 402 328, 442 328 C 480 328, 488 330, 488 336 C 487 360, 474 372, 442 372 C 409 372, 396 361, 395 334 Z"
    lens_r = "M 605 334 C 605 329, 598 328, 558 328 C 520 328, 512 330, 512 336 C 513 360, 526 372, 558 372 C 591 372, 604 361, 605 334 Z"

    parts.append(f'<path d="{lens_l}" fill="url(#lensTint)"/>')
    parts.append(f'<path d="{lens_r}" fill="url(#lensTint)"/>')
    parts.append('<path d="M 410 330 L 426 330 L 408 362 L 401 354 Z" fill="#FFFFFF" fill-opacity="0.12"/>')
    parts.append('<path d="M 526 330 L 542 330 L 524 362 L 518 352 Z" fill="#FFFFFF" fill-opacity="0.12"/>')

    # Thin temples & nose bridge
    parts.append('<path d="M 395 336 L 380 339 L 380 343 L 395 340 Z" fill="#272D38"/>')
    parts.append('<path d="M 605 336 L 620 339 L 620 343 L 605 340 Z" fill="#272D38"/>')
    parts.append(
        '<path d="M 486 336 Q 500 332 514 336" fill="none" stroke="url(#frameMetal)" stroke-width="3.4" stroke-linecap="round"/>'
    )
    parts.append('<ellipse cx="487" cy="347" rx="1.8" ry="3.5" fill="#CBD5E1" fill-opacity="0.35"/>')
    parts.append('<ellipse cx="513" cy="347" rx="1.8" ry="3.5" fill="#CBD5E1" fill-opacity="0.35"/>')

    # Sleek thin top-heavy semi-rimless frame lines
    parts.append(f'<path d="{lens_l}" fill="none" stroke="url(#frameMetal)" stroke-width="2.6" stroke-linejoin="round"/>')
    parts.append(f'<path d="{lens_r}" fill="none" stroke="url(#frameMetal)" stroke-width="2.6" stroke-linejoin="round"/>')
    parts.append('<path d="M 399 329 Q 442 327 484 330" fill="none" stroke="#94A3B8" stroke-opacity="0.82" stroke-width="2.2" stroke-linecap="round"/>')
    parts.append('<path d="M 516 330 Q 558 327 601 329" fill="none" stroke="#94A3B8" stroke-opacity="0.82" stroke-width="2.2" stroke-linecap="round"/>')

    return svg_wrap("".join(parts), defs)


def build_rim_and_overlay_svg() -> str:
    defs = f"""
    <linearGradient id="gBlueRim" x1="0" y1="0" x2="0.1" y2="1">
      <stop offset="0%" stop-color="#93C5FD" stop-opacity="0.25"/>
      <stop offset="32%" stop-color="{G_BLUE}" stop-opacity="0.90"/>
      <stop offset="78%" stop-color="{G_BLUE}" stop-opacity="0.65"/>
      <stop offset="100%" stop-color="{G_BLUE}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="gGoldRim" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{G_YELLOW}" stop-opacity="0.16"/>
      <stop offset="32%" stop-color="#FDE68A" stop-opacity="0.68"/>
      <stop offset="78%" stop-color="{G_YELLOW}" stop-opacity="0.44"/>
      <stop offset="100%" stop-color="{G_YELLOW}" stop-opacity="0"/>
    </linearGradient>
    """
    parts: list[str] = []

    # Crisp Google-Blue Rim Light on right contour
    parts.append(
        '<path d="M 556 158 C 594 174, 614 208, 620 250 C 624 282, 622 310, 616 336" '
        'fill="none" stroke="#93C5FD" stroke-opacity="0.68" stroke-width="2.8" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 638 350 C 644 370, 642 402, 632 420" '
        'fill="none" stroke="#93C5FD" stroke-opacity="0.62" stroke-width="2.0" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 612 414 C 605 452, 588 484, 566 506" '
        'fill="none" stroke="#93C5FD" stroke-opacity="0.50" stroke-width="2.1" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 594 584 C 650 598, 756 626, 808 672 C 858 716, 880 830, 894 1246" '
        'fill="none" stroke="url(#gBlueRim)" stroke-width="3.6" stroke-linecap="round"/>'
    )

    # Subtle Warm Golden-Amber Fill Rim on left contour
    parts.append(
        '<path d="M 388 414 C 395 452, 412 484, 434 506" '
        'fill="none" stroke="#FDE68A" stroke-opacity="0.36" stroke-width="1.8" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 406 584 C 350 598, 244 626, 192 672 C 142 716, 120 830, 106 1246" '
        'fill="none" stroke="url(#gGoldRim)" stroke-width="3.0" stroke-linecap="round"/>'
    )

    # Subtle 4-color floating keynote bokeh sparks
    rng = random.Random(505)
    for _ in range(28):
        px = rng.choice([rng.uniform(35, 290), rng.uniform(710, 965)])
        py = rng.uniform(60, 1180)
        pr = rng.uniform(1.4, 4.4)
        op = rng.uniform(0.18, 0.56)
        col = rng.choice([G_BLUE, G_RED, G_YELLOW, G_GREEN, "#FFFFFF"])
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{pr:.1f}" fill="{col}" fill-opacity="{op:.2f}"/>')

    return svg_wrap("".join(parts), defs)


def build_edge_fade_svg() -> str:
    defs = """
    <linearGradient id="bottomEdgeFade" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#020308" stop-opacity="0"/>
      <stop offset="58%" stop-color="#020308" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#020308" stop-opacity="0.68"/>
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

    rng = np.random.default_rng(2029)
    grain = rng.normal(0.0, 0.006, size=(h, w, 1)).astype(np.float32)
    arr = np.clip(arr + grain, 0.0, 1.0)
    return Image.fromarray((arr * 255.0).astype(np.uint8))


def generate(output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)

    bg_img = rasterize_svg(build_background_svg())
    glow_soft = rasterize_svg(build_glow_svg()).filter(ImageFilter.GaussianBlur(radius=68))
    body_img = rasterize_svg(build_suit_and_body_svg())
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

    out_png = output_dir / "sundar_pichai_google.png"
    final_img.save(out_png, format="PNG", optimize=True)
    return out_png


if __name__ == "__main__":
    project_dir = Path(__file__).resolve().parent
    result = generate(project_dir)
    print(f"Generated portrait: {result}")
