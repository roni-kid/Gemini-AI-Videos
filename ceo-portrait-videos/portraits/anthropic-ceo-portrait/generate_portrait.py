"""
Programmatic Portrait Generator: Dario Amodei (CEO of Anthropic)
================================================================
Generates a high-resolution (1400x1750) stylized editorial portrait of
Anthropic CEO Dario Amodei entirely from Python code using layered procedural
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

CLAUDE_TERRACOTTA = "#D97757"
CLAUDE_CORAL = "#E89674"
CLAUDE_CREAM = "#F5E6D3"
SLATE_FILL = "#94A3B8"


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
    defs = f"""
    <radialGradient id="warmObsidian" cx="50%" cy="38%" r="76%">
      <stop offset="0%" stop-color="#281B16"/>
      <stop offset="42%" stop-color="#17110F"/>
      <stop offset="78%" stop-color="#0C0908"/>
      <stop offset="100%" stop-color="#050404"/>
    </radialGradient>
    <radialGradient id="terracottaSpot" cx="50%" cy="36%" r="45%">
      <stop offset="0%" stop-color="{CLAUDE_TERRACOTTA}" stop-opacity="0.34"/>
      <stop offset="52%" stop-color="#9A452A" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="burstGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{CLAUDE_CREAM}" stop-opacity="0.48"/>
      <stop offset="50%" stop-color="{CLAUDE_TERRACOTTA}" stop-opacity="0.36"/>
      <stop offset="100%" stop-color="#9A452A" stop-opacity="0.18"/>
    </linearGradient>
    <linearGradient id="floorFade" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#000000" stop-opacity="0"/>
      <stop offset="100%" stop-color="#050404" stop-opacity="0.90"/>
    </linearGradient>
    """

    parts: list[str] = [
        f'<rect width="{SVG_W}" height="{SVG_H}" fill="url(#warmObsidian)"/>',
        f'<rect width="{SVG_W}" height="{SVG_H}" fill="url(#terracottaSpot)"/>',
    ]

    # Subtle architectural warm grid lines
    grid: list[str] = []
    for x in range(40, SVG_W, 56):
        op = 0.03 if x % 112 != 0 else 0.055
        grid.append(
            f'<line x1="{x}" y1="0" x2="{x}" y2="{SVG_H}" '
            f'stroke="{CLAUDE_CREAM}" stroke-opacity="{op}" stroke-width="1"/>'
        )
    for y in range(40, SVG_H, 56):
        op = 0.03 if y % 112 != 0 else 0.055
        grid.append(
            f'<line x1="0" y1="{y}" x2="{SVG_W}" y2="{y}" '
            f'stroke="{CLAUDE_CREAM}" stroke-opacity="{op}" stroke-width="1"/>'
        )
    parts.append(f'<g>{"".join(grid)}</g>')

    # Mathematical Claude-inspired radial starburst rays behind subject's head/shoulders
    cx, cy = 500, 388
    rays: list[str] = []
    num_rays = 16
    for i in range(num_rays):
        ang = math.radians(i * (360.0 / num_rays) + 11.25)
        r_in = 165
        r_out = 460 if i % 2 == 0 else 360
        spread = 0.022 if i % 2 == 0 else 0.015
        x1 = cx + math.cos(ang - spread) * r_in
        y1 = cy + math.sin(ang - spread) * r_in
        x2 = cx + math.cos(ang) * r_out
        y2 = cy + math.sin(ang) * r_out
        x3 = cx + math.cos(ang + spread) * r_in
        y3 = cy + math.sin(ang + spread) * r_in
        op = 0.20 if i % 2 == 0 else 0.12
        rays.append(
            f'<path d="M {x1:.1f} {y1:.1f} L {x2:.1f} {y2:.1f} L {x3:.1f} {y3:.1f} Z" '
            f'fill="url(#burstGrad)" fill-opacity="{op}"/>'
        )
    parts.append(f'<g>{"".join(rays)}</g>')

    # Concentric editorial rings
    for r, sw, op, dash in [
        (334, 1.3, 0.24, "10 10"),
        (376, 2.0, 0.30, "96 18 28 18"),
        (438, 1.1, 0.15, "4 10"),
    ]:
        parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" '
            f'stroke="url(#burstGrad)" stroke-width="{sw}" stroke-opacity="{op}" '
            f'stroke-dasharray="{dash}"/>'
        )

    # Subtle geometric diagonal architectural lines in upper corners
    for side in (-1, 1):
        for k in range(4):
            y_off = 95 + k * 42
            parts.append(
                f'<line x1="{500 + side * 280}" y1="{y_off}" '
                f'x2="{500 + side * 500}" y2="{y_off + 115}" '
                f'stroke="{CLAUDE_TERRACOTTA}" stroke-opacity="0.14" stroke-width="1.2"/>'
            )

    parts.append(f'<rect x="0" y="920" width="{SVG_W}" height="330" fill="url(#floorFade)"/>')
    return svg_wrap("".join(parts), defs)


def build_glow_svg() -> str:
    """Layer blurred and screen-blended for warm terracotta-amber studio lighting."""
    parts: list[str] = [
        f'<ellipse cx="500" cy="380" rx="265" ry="275" fill="{CLAUDE_TERRACOTTA}" fill-opacity="0.30"/>',
        f'<ellipse cx="520" cy="360" rx="170" ry="185" fill="{CLAUDE_CORAL}" fill-opacity="0.20"/>',
        # Right warm terracotta rim aura
        f'<path d="M 605 185 C 650 260, 644 410, 616 515 C 688 572, 815 620, 858 740 '
        f'L 885 1150 L 820 1150 L 795 765 C 756 655, 642 612, 588 552 Z" '
        f'fill="{CLAUDE_TERRACOTTA}" fill-opacity="0.24"/>',
        # Left subtle cool slate-ivory fill aura
        f'<path d="M 395 195 C 348 275, 354 420, 382 520 C 310 578, 192 624, 152 742 '
        f'L 132 1150 L 198 1150 L 222 765 C 258 655, 365 612, 412 552 Z" '
        f'fill="{SLATE_FILL}" fill-opacity="0.14"/>',
    ]
    return svg_wrap("".join(parts))


def build_outfit_and_body_svg() -> str:
    """
    Dario Amodei's Silicon Valley research-CEO outfit:
    Unstructured warm-charcoal blazer over a dark slate open-collar Oxford button-down shirt.
    """
    defs = """
    <linearGradient id="neckBase" x1="0" y1="0" x2="1" y2="0.12">
      <stop offset="0%" stop-color="#D59D7F"/>
      <stop offset="35%" stop-color="#F0C4A9"/>
      <stop offset="68%" stop-color="#E2B093"/>
      <stop offset="100%" stop-color="#A47056"/>
    </linearGradient>
    <linearGradient id="neckShadow" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#482419" stop-opacity="0.64"/>
      <stop offset="52%" stop-color="#784231" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </linearGradient>

    <!-- Open-Collar Dark Slate-Navy Oxford Button-Down Shirt -->
    <linearGradient id="shirtGrad" x1="0.15" y1="0" x2="0.85" y2="1">
      <stop offset="0%" stop-color="#272D3B"/>
      <stop offset="50%" stop-color="#191E29"/>
      <stop offset="100%" stop-color="#0E1118"/>
    </linearGradient>
    <linearGradient id="shirtCollar" x1="0" y1="0" x2="1" y2="0.6">
      <stop offset="0%" stop-color="#31394A"/>
      <stop offset="100%" stop-color="#1C222E"/>
    </linearGradient>

    <!-- Unstructured Warm Charcoal-Espresso Blazer -->
    <linearGradient id="blazerL" x1="0.05" y1="0" x2="0.95" y2="0.7">
      <stop offset="0%" stop-color="#302B29"/>
      <stop offset="28%" stop-color="#1E1B1A"/>
      <stop offset="68%" stop-color="#121010"/>
      <stop offset="100%" stop-color="#080707"/>
    </linearGradient>
    <linearGradient id="blazerR" x1="0" y1="0.1" x2="1" y2="0.75">
      <stop offset="0%" stop-color="#0E0C0C"/>
      <stop offset="46%" stop-color="#1B1817"/>
      <stop offset="84%" stop-color="#2C2420"/>
      <stop offset="100%" stop-color="#4F3226"/>
    </linearGradient>
    <linearGradient id="lapelL" x1="0" y1="0" x2="1" y2="0.8">
      <stop offset="0%" stop-color="#36302D"/>
      <stop offset="50%" stop-color="#1F1C1B"/>
      <stop offset="100%" stop-color="#110F0F"/>
    </linearGradient>
    <linearGradient id="lapelR" x1="0" y1="0" x2="1" y2="0.8">
      <stop offset="0%" stop-color="#131110"/>
      <stop offset="50%" stop-color="#25201E"/>
      <stop offset="100%" stop-color="#3D312B"/>
    </linearGradient>
    <linearGradient id="clothSheen" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#F5E6D3" stop-opacity="0.16"/>
      <stop offset="50%" stop-color="#78716C" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </linearGradient>
    """

    parts: list[str] = []

    # 1. Neck & Collarbones (open shirt neckline showing natural upper chest V)
    parts.append(
        '<path d="M 424 492 C 424 554, 412 608, 372 654 L 628 654 '
        'C 588 608, 576 554, 576 492 Z" fill="url(#neckBase)"/>'
    )
    parts.append(
        '<path d="M 442 630 L 500 726 L 558 630 Z" fill="#D59D7F"/>'
    )
    parts.append(
        '<path d="M 424 492 C 452 548, 548 548, 576 492 L 576 586 '
        'C 536 612, 464 612, 424 586 Z" fill="url(#neckShadow)"/>'
    )
    parts.append(
        '<path d="M 448 552 C 460 590, 476 620, 494 640" fill="none" '
        'stroke="#B0795E" stroke-opacity="0.34" stroke-width="4.5" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 552 552 C 540 590, 524 620, 506 640" fill="none" '
        'stroke="#8F5D46" stroke-opacity="0.36" stroke-width="4.5" stroke-linecap="round"/>'
    )

    # 2. Dark Slate-Navy Open-Collar Oxford Shirt
    parts.append(
        '<path d="M 380 606 L 444 622 L 500 720 L 556 622 L 620 606 L 646 1250 L 354 1250 Z" '
        'fill="url(#shirtGrad)"/>'
    )
    # Shirt button placket & subtle dark buttons
    parts.append('<path d="M 493 718 L 493 1246 M 507 718 L 507 1246" fill="none" stroke="#2D3546" stroke-width="1.2"/>')
    for by in (740, 835, 930, 1025, 1120):
        parts.append(f'<circle cx="500" cy="{by}" r="4.5" fill="#10141D" stroke="#475569" stroke-width="1"/>')
    # Open Oxford collar flaps resting neatly under blazer lapels
    parts.append(
        '<path d="M 412 586 L 380 648 L 438 698 L 460 662 L 430 586 Z" '
        'fill="url(#shirtCollar)" stroke="#3B4559" stroke-width="1.2" stroke-linejoin="round"/>'
    )
    parts.append(
        '<path d="M 588 586 L 620 648 L 562 698 L 540 662 L 570 586 Z" '
        'fill="url(#shirtCollar)" stroke="#3B4559" stroke-width="1.2" stroke-linejoin="round"/>'
    )

    # 3. Unstructured Warm Charcoal Blazer
    parts.append(
        '<path d="M 404 584 C 348 598, 240 628, 184 676 C 134 720, 114 832, 104 1025 '
        'L 96 1250 L 434 1250 L 442 940 C 430 810, 420 665, 404 584 Z" '
        'fill="url(#blazerL)"/>'
    )
    parts.append(
        '<path d="M 596 584 C 652 598, 760 628, 816 676 C 866 720, 886 832, 896 1025 '
        'L 904 1250 L 566 1250 L 558 940 C 570 810, 580 665, 596 584 Z" '
        'fill="url(#blazerR)"/>'
    )

    # Sleeve creases & fabric sheen
    parts.append(
        '<path d="M 238 788 C 232 918, 230 1068, 242 1250" fill="none" '
        'stroke="#060505" stroke-width="8.5" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 244 788 C 250 918, 250 1068, 260 1250" fill="none" '
        'stroke="#3F3936" stroke-opacity="0.45" stroke-width="2"/>'
    )
    parts.append(
        '<path d="M 762 788 C 768 918, 770 1068, 758 1250" fill="none" '
        'stroke="#060505" stroke-width="8.5" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 756 788 C 750 918, 750 1068, 740 1250" fill="none" '
        'stroke="#4A3F3A" stroke-opacity="0.50" stroke-width="2"/>'
    )
    parts.append(
        '<path d="M 192 706 C 236 684, 290 696, 322 748 C 332 790, 300 840, 256 830 '
        'C 214 817, 162 746, 192 706 Z" fill="url(#clothSheen)"/>'
    )
    parts.append(
        '<path d="M 808 706 C 764 684, 710 696, 678 748 C 668 790, 700 840, 744 830 '
        'C 786 817, 838 746, 808 706 Z" fill="url(#clothSheen)"/>'
    )

    # 4. Soft Blazer Lapels + Cast Shadows
    parts.append(
        '<path d="M 398 594 L 350 680 L 378 720 L 362 746 L 438 940 L 448 934 L 424 624 Z" '
        'fill="#060505" fill-opacity="0.68"/>'
    )
    parts.append(
        '<path d="M 404 584 L 352 676 L 382 716 L 364 742 L 438 936 L 420 622 Z" '
        'fill="url(#lapelL)" stroke="#3D3734" stroke-width="1.4" stroke-linejoin="round"/>'
    )
    parts.append(
        '<path d="M 602 594 L 650 680 L 622 720 L 638 746 L 562 940 L 552 934 L 576 624 Z" '
        'fill="#060505" fill-opacity="0.68"/>'
    )
    parts.append(
        '<path d="M 596 584 L 648 676 L 618 716 L 636 742 L 562 936 L 580 622 Z" '
        'fill="url(#lapelR)" stroke="#4F423C" stroke-width="1.4" stroke-linejoin="round"/>'
    )
    parts.append('<path d="M 438 936 L 432 1246" fill="none" stroke="#36302D" stroke-width="2"/>')
    parts.append('<path d="M 562 936 L 568 1246" fill="none" stroke="#36302D" stroke-width="2"/>')

    return svg_wrap("".join(parts), defs)


def build_head_and_face_svg(
    blink: float = 0.0,
    mouth_open: float = 0.0,
    mouth_wide: float = 0.0,
) -> str:
    defs = f"""
    <radialGradient id="faceBase" cx="46%" cy="40%" r="60%">
      <stop offset="0%" stop-color="#FFE6D4"/>
      <stop offset="46%" stop-color="#F0C3A8"/>
      <stop offset="80%" stop-color="#CD9474"/>
      <stop offset="100%" stop-color="#A66D52"/>
    </radialGradient>
    <radialGradient id="foreheadGlow" cx="48%" cy="32%" r="38%">
      <stop offset="0%" stop-color="#FFF2E8" stop-opacity="0.48"/>
      <stop offset="100%" stop-color="#F6CCB3" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="cheekL" cx="46%" cy="48%" r="50%">
      <stop offset="0%" stop-color="#FFDCC4" stop-opacity="0.42"/>
      <stop offset="100%" stop-color="#F0C3A8" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="cheekR" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#D7A489" stop-opacity="0.30"/>
      <stop offset="100%" stop-color="#C28B70" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="jawSlateL" x1="0" y1="0.7" x2="0.4" y2="0.55">
      <stop offset="0%" stop-color="{SLATE_FILL}" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="jawWarmR" x1="0" y1="0.3" x2="1" y2="0.6">
      <stop offset="0%" stop-color="#000000" stop-opacity="0"/>
      <stop offset="74%" stop-color="#5B392A" stop-opacity="0.26"/>
      <stop offset="93%" stop-color="#6B3D2C" stop-opacity="0.42"/>
      <stop offset="100%" stop-color="{CLAUDE_CORAL}" stop-opacity="0.54"/>
    </linearGradient>
    <linearGradient id="noseBridge" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#CD9474" stop-opacity="0"/>
      <stop offset="44%" stop-color="#FFF2E8" stop-opacity="0.46"/>
      <stop offset="72%" stop-color="#E2B093" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#9E684E" stop-opacity="0.28"/>
    </linearGradient>
    <radialGradient id="noseTipGlow" cx="46%" cy="42%" r="52%">
      <stop offset="0%" stop-color="#FFF0E4" stop-opacity="0.36"/>
      <stop offset="65%" stop-color="#F0C3A8" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#CD9474" stop-opacity="0"/>
    </radialGradient>

    <linearGradient id="upperLip" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#C0796B"/>
      <stop offset="100%" stop-color="#8F5145"/>
    </linearGradient>
    <linearGradient id="lowerLip" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#D48E80"/>
      <stop offset="65%" stop-color="#E2A092"/>
      <stop offset="100%" stop-color="#BA7466"/>
    </linearGradient>

    <linearGradient id="beardGrad" x1="0" y1="0" x2="0.8" y2="1">
      <stop offset="0%" stop-color="#36241B" stop-opacity="0.58"/>
      <stop offset="55%" stop-color="#2D1E16" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="#1C120D" stop-opacity="0.80"/>
    </linearGradient>
    <radialGradient id="wavyHairGrad" cx="46%" cy="34%" r="65%">
      <stop offset="0%" stop-color="#4A3224"/>
      <stop offset="48%" stop-color="#2F1F16"/>
      <stop offset="85%" stop-color="#1C130E"/>
      <stop offset="100%" stop-color="#110C09"/>
    </radialGradient>
    """

    parts: list[str] = []

    # 1. Ears
    parts.append(
        '<path d="M 384 344 C 364 342, 356 366, 360 398 C 365 426, 380 438, 392 430 Z" '
        'fill="#DFA98C" stroke="#B27A5F" stroke-width="1.2"/>'
    )
    parts.append(
        '<path d="M 380 358 C 369 363, 367 386, 373 408 C 378 414, 384 410, 386 396" '
        'fill="none" stroke="#A66E53" stroke-width="2.2" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 616 344 C 636 342, 644 366, 640 398 C 635 426, 620 438, 608 430 Z" '
        'fill="#C48D71" stroke="#8F5C46" stroke-width="1.2"/>'
    )
    parts.append(
        '<path d="M 620 358 C 631 363, 633 386, 627 408 C 622 414, 616 410, 614 396" '
        'fill="none" stroke="#88543F" stroke-width="2.2" stroke-linecap="round"/>'
    )

    # 2. Dario Amodei's Head & Jaw Silhouette (friendly oval-rounded face, warm full cheeks)
    head_path = (
        "M 386 268 "
        "C 380 308, 378 352, 383 398 "
        "C 389 446, 404 482, 428 506 "
        "C 450 526, 474 537, 500 538 "
        "C 526 537, 550 526, 572 506 "
        "C 596 482, 611 446, 617 398 "
        "C 622 352, 620 308, 614 268 "
        "C 604 216, 558 190, 500 190 "
        "C 442 190, 396 216, 386 268 Z"
    )
    parts.append(f'<path d="{head_path}" fill="url(#faceBase)"/>')
    parts.append(f'<path d="{head_path}" fill="url(#jawSlateL)"/>')
    parts.append(f'<path d="{head_path}" fill="url(#jawWarmR)"/>')

    # 3. Facial Volume Shading
    parts.append('<ellipse cx="496" cy="272" rx="82" ry="40" fill="url(#foreheadGlow)"/>')
    parts.append('<ellipse cx="426" cy="392" rx="44" ry="26" fill="url(#cheekL)"/>')
    parts.append('<ellipse cx="574" cy="392" rx="40" ry="24" fill="url(#cheekR)"/>')

    # 4. Nose (friendly rounded bridge & tip)
    parts.append(
        '<path d="M 508 328 C 513 358, 521 388, 526 403 C 520 415, 510 420, 500 420 '
        'L 500 328 Z" fill="#B67B5F" fill-opacity="0.24"/>'
    )
    parts.append(
        '<path d="M 490 328 L 509 328 L 513 402 C 507 414, 493 414, 487 402 Z" '
        'fill="url(#noseBridge)"/>'
    )
    parts.append('<ellipse cx="498" cy="400" rx="14" ry="11" fill="url(#noseTipGlow)"/>')
    parts.append(
        '<path d="M 474 401 C 471 412, 482 418, 492 415 C 497 418, 503 418, 508 415 '
        'C 518 418, 529 412, 526 401" fill="none" stroke="#9C644B" stroke-width="1.9" stroke-linecap="round"/>'
    )
    parts.append('<ellipse cx="487" cy="412" rx="5.5" ry="2.6" fill="#6E3D29" fill-opacity="0.60"/>')
    parts.append('<ellipse cx="513" cy="412" rx="5.5" ry="2.6" fill="#6E3D29" fill-opacity="0.60"/>')

    # Subtle nasolabial creases
    parts.append(
        '<path d="M 471 408 C 457 426, 448 446, 444 464" fill="none" '
        'stroke="#AF755B" stroke-opacity="0.32" stroke-width="1.8" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 529 408 C 543 426, 552 446, 556 464" fill="none" '
        'stroke="#9E654D" stroke-opacity="0.36" stroke-width="1.8" stroke-linecap="round"/>'
    )

    # 5. Soft Short Trimmed Brown Beard / Designer Stubble & Mustache (naturally feathered)
    beard_jaw = (
        "M 384 384 "
        "C 392 428, 412 456, 434 464 "
        "C 452 470, 466 484, 476 494 "
        "C 489 502, 511 502, 524 494 "
        "C 534 484, 548 470, 566 464 "
        "C 588 456, 608 428, 616 384 "
        "C 614 440, 596 482, 572 506 "
        "C 550 526, 526 537, 500 538 "
        "C 474 537, 450 526, 428 506 "
        "C 404 482, 386 440, 384 384 Z"
    )
    parts.append(f'<path d="{beard_jaw}" fill="url(#beardGrad)" fill-opacity="0.72"/>')
    chin_dy = max(0.0, mouth_open) * 5.0
    parts.append(
        f'<path d="M 490 {480 + chin_dy:.1f} Q 500 {484 + chin_dy:.1f} 510 {480 + chin_dy:.1f} '
        f'C 514 {490 + chin_dy * 0.7:.1f}, 520 {502 + chin_dy * 0.4:.1f}, 524 {510 + chin_dy * 0.2:.1f} '
        f'Q 500 515 476 {510 + chin_dy * 0.2:.1f} C 480 {502 + chin_dy * 0.4:.1f}, 486 {490 + chin_dy * 0.7:.1f}, '
        f'490 {480 + chin_dy:.1f} Z" fill="#2C1D15" fill-opacity="0.34"/>'
    )
    parts.append(
        '<path d="M 448 458 C 456 440, 476 434, 500 438 C 524 434, 544 440, 552 458 '
        'C 540 451, 522 447, 500 449 C 478 447, 460 451, 448 458 Z" '
        'fill="#2B1C14" fill-opacity="0.56"/>'
    )

    rng_b = random.Random(808)
    beard_hairs: list[str] = []
    for _ in range(150):
        ang = rng_b.uniform(0.14 * math.pi, 0.86 * math.pi)
        rad_scale = rng_b.uniform(0.75, 0.99)
        bx = 500 + math.cos(ang) * 108 * rad_scale
        by = 434 + math.sin(ang) * 102 * rad_scale
        if by < 454 and abs(bx - 500) < 58:
            continue
        col = rng_b.choice(["#4A3326", "#2E1F16", "#6B4E3D", "#1E140F"])
        op = rng_b.uniform(0.28, 0.56)
        beard_hairs.append(
            f'<line x1="{bx:.1f}" y1="{by:.1f}" x2="{bx + rng_b.uniform(-1.5, 1.5):.1f}" '
            f'y2="{by + rng_b.uniform(3.5, 6.8):.1f}" stroke="{col}" stroke-opacity="{op:.2f}" '
            f'stroke-width="1.1" stroke-linecap="round"/>'
        )
    for mx in range(452, 549, 3):
        col = rng_b.choice(["#4A3326", "#2E1F16", "#6B4E3D"])
        my = 441 + abs(mx - 500) * 0.16
        beard_hairs.append(
            f'<line x1="{mx}" y1="{my:.1f}" x2="{mx + (1.5 if mx > 500 else -1.5):.1f}" '
            f'y2="{my + 5.8:.1f}" stroke="{col}" stroke-opacity="0.42" stroke-width="1.0" stroke-linecap="round"/>'
        )
    parts.append(f'<g>{"".join(beard_hairs)}</g>')

    # 6. Thoughtful Warm Closed-Mouth Smile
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
                    x_left=453,
                    x_right=547,
                    mid_y=459.0,
                    smirk_dy=0.0,
                    stroke_color="#5E2D24",
                    corner_color="#7A4C37",
                    chin_shadow_color="#2C1D15",
                    has_mustache=True,
                    smile_highlight="#FFE0D4",
                ),
            )
        )
    else:
        parts.append(
            '<path d="M 456 456 C 472 450, 488 448, 500 451 C 512 448, 528 450, 544 456 '
            'C 530 462, 514 463, 500 462 C 486 463, 470 462, 456 456 Z" fill="url(#upperLip)"/>'
        )
        parts.append(
            '<path d="M 458 457 C 476 462, 524 462, 542 457 C 532 471, 516 476, 500 476 '
            'C 484 476, 468 471, 458 457 Z" fill="url(#lowerLip)"/>'
        )
        parts.append(
            '<path d="M 453 454 C 470 462, 486 463, 500 462 C 514 463, 530 462, 547 454" '
            'fill="none" stroke="#5E2D24" stroke-width="2.0" stroke-linecap="round"/>'
        )
        parts.append('<ellipse cx="500" cy="468" rx="14" ry="2.6" fill="#FFE0D4" fill-opacity="0.30"/>')

    # 7. Warm Thoughtful Hazel-Brown Eyes
    def draw_eye(cx: float, cy: float, side: int) -> str:
        inner_x = cx - side * 19
        outer_x = cx + side * 21
        elems = [
            f'<path d="M {inner_x - side * 2} {cy - 7} Q {cx} {cy - 19} {outer_x + side * 3} {cy - 6}" '
            f'fill="none" stroke="#9F684E" stroke-opacity="0.34" stroke-width="5.5" stroke-linecap="round"/>',
            f'<path d="M {inner_x} {cy + 2} Q {cx} {cy - 11} {outer_x} {cy + 1} '
            f'Q {cx} {cy + 9} {inner_x} {cy + 2} Z" fill="#F6F2EE"/>',
            f'<circle cx="{cx}" cy="{cy + 0.5}" r="8.8" fill="#473020"/>',
            f'<circle cx="{cx}" cy="{cy + 0.5}" r="7.0" fill="#5E402B"/>',
            f'<circle cx="{cx}" cy="{cy + 0.5}" r="4.2" fill="#140C08"/>',
            f'<circle cx="{cx - 2.8}" cy="{cy - 2.0}" r="2.5" fill="#FFFFFF" fill-opacity="0.96"/>',
            f'<circle cx="{cx + 3.0}" cy="{cy + 2.4}" r="1.1" fill="#FDBA74" fill-opacity="0.72"/>',
            f'<path d="M {inner_x - side * 2} {cy + 2} Q {cx} {cy - 11.5} {outer_x + side * 2} {cy + 1}" '
            f'fill="none" stroke="#281A12" stroke-width="2.5" stroke-linecap="round"/>',
            f'<path d="M {inner_x} {cy - 3} Q {cx} {cy - 14} {outer_x} {cy - 3}" '
            f'fill="none" stroke="#925A42" stroke-opacity="0.52" stroke-width="1.2" stroke-linecap="round"/>',
            f'<path d="M {inner_x + side * 2} {cy + 6} Q {cx} {cy + 10} {outer_x - side * 2} {cy + 5.5}" '
            f'fill="none" stroke="#BA8266" stroke-opacity="0.46" stroke-width="1.2" stroke-linecap="round"/>',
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
                lid_color="#DDA587",
                lid_shadow="#9F684E",
                lash_color="#281A12",
            )
        )

    # 8. Expressive Dark-Brown Eyebrows
    parts.append(
        '<path d="M 412 318 C 430 310, 456 309, 478 316 C 468 322, 442 320, 412 324 Z" '
        'fill="#2B1D15" stroke="#1A110C" stroke-width="0.6"/>'
    )
    parts.append(
        '<path d="M 588 318 C 570 310, 544 309, 522 316 C 532 322, 558 320, 588 324 Z" '
        'fill="#251912" stroke="#140D09" stroke-width="0.6"/>'
    )

    # 8b. Dario's Signature Dark Espresso-Tortoiseshell Rectangular Glasses
    left_lens = (
        "M 402 337 "
        "C 402 328, 412 325, 444 325 "
        "C 476 325, 486 329, 486 340 "
        "C 486 361, 476 373, 443 373 "
        "C 412 373, 402 362, 402 337 Z"
    )
    right_lens = (
        "M 598 337 "
        "C 598 328, 588 325, 556 325 "
        "C 524 325, 514 329, 514 340 "
        "C 514 361, 524 373, 557 373 "
        "C 588 373, 598 362, 598 337 Z"
    )
    # Subtle drop shadow cast by frames onto cheeks and nose bridge
    parts.append(
        f'<g transform="translate(0, 4)" opacity="0.22">'
        f'<path d="{left_lens}" fill="none" stroke="#3B1E12" stroke-width="5.0"/>'
        f'<path d="{right_lens}" fill="none" stroke="#3B1E12" stroke-width="5.0"/>'
        f'<path d="M 485 341 Q 500 334 515 341" fill="none" stroke="#3B1E12" stroke-width="4.2"/>'
        f"</g>"
    )
    # Lens glass tint + diagonal reflection sheen
    parts.append(
        f'<clipPath id="leftLensClip"><path d="{left_lens}"/></clipPath>'
        f'<clipPath id="rightLensClip"><path d="{right_lens}"/></clipPath>'
        f'<path d="{left_lens}" fill="#E6F2F8" fill-opacity="0.09"/>'
        f'<path d="{right_lens}" fill="#E6F2F8" fill-opacity="0.09"/>'
        f'<polygon points="406,374 432,324 446,324 420,374" fill="#FFFFFF" fill-opacity="0.14" clip-path="url(#leftLensClip)"/>'
        f'<polygon points="526,374 552,324 564,324 538,374" fill="#FFFFFF" fill-opacity="0.14" clip-path="url(#rightLensClip)"/>'
    )
    # Temple arms, nose bridge, hinges, and tortoiseshell frames
    parts.append(
        '<path d="M 402 335 L 378 349" fill="none" stroke="#1E140F" stroke-width="4.2" stroke-linecap="round"/>'
        '<path d="M 598 335 L 622 349" fill="none" stroke="#1E140F" stroke-width="4.2" stroke-linecap="round"/>'
        '<path d="M 485 340 Q 500 333 515 340" fill="none" stroke="#201611" stroke-width="4.6" stroke-linecap="round"/>'
        '<path d="M 486 340 Q 500 334 514 340" fill="none" stroke="#5A3D2C" stroke-opacity="0.55" stroke-width="1.3" stroke-linecap="round"/>'
        f'<path d="{left_lens}" fill="none" stroke="#1E140F" stroke-width="4.4" stroke-linejoin="round"/>'
        f'<path d="{right_lens}" fill="none" stroke="#1E140F" stroke-width="4.4" stroke-linejoin="round"/>'
        f'<path d="{left_lens}" fill="none" stroke="#5E402E" stroke-opacity="0.48" stroke-width="1.2" stroke-linejoin="round"/>'
        f'<path d="{right_lens}" fill="none" stroke="#5E402E" stroke-opacity="0.48" stroke-width="1.2" stroke-linejoin="round"/>'
        # Subtle metallic hinge pins
        '<circle cx="404" cy="336" r="1.4" fill="#CBD5E1" fill-opacity="0.72"/>'
        '<circle cx="596" cy="336" r="1.4" fill="#CBD5E1" fill-opacity="0.72"/>'
    )

    # 9. Dario's Signature Thick Wavy-Curly Dark-Brown Hair (generous natural waves & curls!)
    parts.append(
        '<path d="M 386 268 C 404 244, 446 234, 500 236 C 554 234, 596 244, 614 268 '
        'L 614 282 C 594 256, 552 246, 500 248 C 448 246, 406 256, 386 282 Z" '
        'fill="#A66D52" fill-opacity="0.24"/>'
    )

    # Wavy-curly hair base mass with soft volume above forehead & temples
    parts.append(
        '<path d="M 382 344 C 368 300, 366 246, 384 202 C 402 162, 446 138, 500 138 '
        'C 554 138, 598 162, 616 202 C 634 246, 632 300, 618 344 '
        'C 612 314, 608 276, 594 252 C 572 236, 536 232, 500 236 '
        'C 464 232, 428 236, 406 252 C 392 276, 388 314, 382 344 Z" fill="url(#wavyHairGrad)"/>'
    )
    # Tapered wavy sideburns blending smoothly into beard
    parts.append(
        '<path d="M 376 264 C 372 298, 376 340, 384 382 C 392 362, 396 322, 398 268 Z" '
        'fill="#241710"/>'
    )
    parts.append(
        '<path d="M 624 264 C 628 298, 624 340, 616 382 C 608 362, 604 322, 602 268 Z" '
        'fill="#1A110C"/>'
    )

    # Procedural loose wavy-curl locks across crown & forehead fringe (smooth S/C waves, zero spikes!)
    rng_w = random.Random(919)
    wavy_locks: list[str] = []
    wave_centers: list[tuple[float, float, float, float]] = []

    # Outer & crown waves
    for deg in range(188, 355, 13):
        rad = math.radians(deg)
        cx = 500 + math.cos(rad) * 116 + rng_w.uniform(-6, 6)
        cy = 232 + math.sin(rad) * 82 + rng_w.uniform(-5, 5)
        wave_centers.append((cx, cy, rng_w.uniform(22, 32), rng_w.uniform(16, 24)))
    # Inner crown wavy sweeps
    for row_y, x_span, step in [(172, 84, 24), (196, 102, 24), (222, 108, 22)]:
        for x in range(500 - x_span, 500 + x_span + 1, step):
            cx = x + rng_w.uniform(-6, 6)
            cy = row_y + rng_w.uniform(-5, 5)
            wave_centers.append((cx, cy, rng_w.uniform(20, 28), rng_w.uniform(14, 20)))
    # Soft wavy curls along forehead fringe
    for fx in range(404, 598, 24):
        fy = 242 - 10 * math.sin(((fx - 404) / 194.0) * math.pi) + rng_w.uniform(-4, 5)
        wave_centers.append((fx, fy, rng_w.uniform(16, 22), rng_w.uniform(11, 16)))

    for cx, cy, rx, ry in wave_centers:
        rot = rng_w.uniform(-32, 32)
        col = rng_w.choice(["#251811", "#332218", "#422C1F", "#1B120D"])
        wavy_locks.append(
            f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
            f'transform="rotate({rot:.1f} {cx:.1f} {cy:.1f})" fill="{col}" fill-opacity="0.92"/>'
        )
        # Soft curved wave highlight crescent hugging each lock
        a0 = rng_w.uniform(-0.4, 1.0)
        x1 = cx + math.cos(a0) * (rx * 0.65)
        y1 = cy + math.sin(a0) * (ry * 0.65)
        qx = cx + math.cos(a0 + 1.0) * (rx * 0.90)
        qy = cy + math.sin(a0 + 1.0) * (ry * 0.90)
        x2 = cx + math.cos(a0 + 2.0) * (rx * 0.60)
        y2 = cy + math.sin(a0 + 2.0) * (ry * 0.60)
        hi = rng_w.choice(["#5E402E", "#734F3A", "#4C3325"])
        wavy_locks.append(
            f'<path d="M {x1:.1f} {y1:.1f} Q {qx:.1f} {qy:.1f} {x2:.1f} {y2:.1f}" '
            f'fill="none" stroke="{hi}" stroke-opacity="0.65" '
            f'stroke-width="{rng_w.uniform(2.0, 3.4):.1f}" stroke-linecap="round"/>'
        )
    parts.append(f'<g>{"".join(wavy_locks)}</g>')

    return svg_wrap("".join(parts), defs)


def build_rim_and_overlay_svg() -> str:
    defs = f"""
    <linearGradient id="terracottaRim" x1="0" y1="0" x2="0.1" y2="1">
      <stop offset="0%" stop-color="{CLAUDE_CREAM}" stop-opacity="0.28"/>
      <stop offset="32%" stop-color="{CLAUDE_CORAL}" stop-opacity="0.90"/>
      <stop offset="78%" stop-color="{CLAUDE_TERRACOTTA}" stop-opacity="0.68"/>
      <stop offset="100%" stop-color="{CLAUDE_TERRACOTTA}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="slateRim" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{SLATE_FILL}" stop-opacity="0.16"/>
      <stop offset="32%" stop-color="#CBD5E1" stop-opacity="0.56"/>
      <stop offset="78%" stop-color="{SLATE_FILL}" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="{SLATE_FILL}" stop-opacity="0"/>
    </linearGradient>
    """
    parts: list[str] = []

    # Warm Claude Terracotta Rim Light on right contour
    parts.append(
        '<path d="M 638 352 C 644 372, 642 404, 632 422" '
        'fill="none" stroke="#FDBA74" stroke-opacity="0.64" stroke-width="2.0" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 614 414 C 607 452, 591 484, 570 506" '
        'fill="none" stroke="#FDBA74" stroke-opacity="0.52" stroke-width="2.1" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 598 584 C 654 598, 760 628, 816 676 C 866 720, 888 832, 902 1246" '
        'fill="none" stroke="url(#terracottaRim)" stroke-width="3.6" stroke-linecap="round"/>'
    )

    # Subtle Cool Slate-Ivory Rim Fill on left contour
    parts.append(
        '<path d="M 386 414 C 393 452, 409 484, 430 506" '
        'fill="none" stroke="#CBD5E1" stroke-opacity="0.36" stroke-width="1.8" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 402 584 C 346 598, 240 628, 184 676 C 134 720, 112 832, 98 1246" '
        'fill="none" stroke="url(#slateRim)" stroke-width="3.0" stroke-linecap="round"/>'
    )

    # Warm ambient bokeh motes
    rng = random.Random(314)
    for _ in range(28):
        px = rng.choice([rng.uniform(35, 285), rng.uniform(715, 965)])
        py = rng.uniform(60, 1180)
        pr = rng.uniform(1.4, 4.5)
        op = rng.uniform(0.18, 0.58)
        col = rng.choice([CLAUDE_TERRACOTTA, CLAUDE_CORAL, CLAUDE_CREAM, "#FFFFFF"])
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{pr:.1f}" fill="{col}" fill-opacity="{op:.2f}"/>')

    return svg_wrap("".join(parts), defs)


def build_edge_fade_svg() -> str:
    defs = """
    <linearGradient id="bottomEdgeFade" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#050404" stop-opacity="0"/>
      <stop offset="58%" stop-color="#050404" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#050404" stop-opacity="0.68"/>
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

    rng = np.random.default_rng(2030)
    grain = rng.normal(0.0, 0.006, size=(h, w, 1)).astype(np.float32)
    arr = np.clip(arr + grain, 0.0, 1.0)
    return Image.fromarray((arr * 255.0).astype(np.uint8))


def generate(output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)

    bg_img = rasterize_svg(build_background_svg())
    glow_soft = rasterize_svg(build_glow_svg()).filter(ImageFilter.GaussianBlur(radius=68))
    body_img = rasterize_svg(build_outfit_and_body_svg())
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

    out_png = output_dir / "dario_amodei_anthropic.png"
    final_img.save(out_png, format="PNG", optimize=True)
    return out_png


if __name__ == "__main__":
    project_dir = Path(__file__).resolve().parent
    result = generate(project_dir)
    print(f"Generated portrait: {result}")
