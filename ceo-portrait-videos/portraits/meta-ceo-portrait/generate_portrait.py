"""
Programmatic Portrait Generator: Mark Zuckerberg (CEO of Meta)
==============================================================
Generates a high-resolution (1400x1750) stylized editorial portrait of
Meta CEO Mark Zuckerberg entirely from Python code using layered procedural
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

META_BLUE = "#0081FB"
META_CYAN = "#38BDF8"
META_VIOLET = "#8B5CF6"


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


def build_lemniscate_ribbon(cx: float, cy: float, rx: float, ry: float, steps: int = 220) -> str:
    """Parametric smooth infinity loop (continuous spatial ribbon) in pure math."""
    pts: list[tuple[float, float]] = []
    for i in range(steps + 1):
        t = (i / steps) * 2.0 * math.pi
        denom = 1.0 + math.sin(t) ** 2
        x = cx + rx * math.cos(t) / denom
        y = cy + ry * math.sin(t) * math.cos(t) / denom
        pts.append((x, y))
    cmds = [f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"]
    for x, y in pts[1:]:
        cmds.append(f"L {x:.1f} {y:.1f}")
    cmds.append("Z")
    return " ".join(cmds)


def build_background_svg() -> str:
    defs = f"""
    <radialGradient id="metaStageBg" cx="50%" cy="38%" r="76%">
      <stop offset="0%" stop-color="#0E1E40"/>
      <stop offset="40%" stop-color="#081228"/>
      <stop offset="76%" stop-color="#040814"/>
      <stop offset="100%" stop-color="#02040A"/>
    </radialGradient>
    <radialGradient id="stageBlueSpot" cx="50%" cy="34%" r="46%">
      <stop offset="0%" stop-color="{META_BLUE}" stop-opacity="0.32"/>
      <stop offset="48%" stop-color="#1D4ED8" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="stageVioletSpot" cx="16%" cy="42%" r="52%">
      <stop offset="0%" stop-color="{META_VIOLET}" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="infinityGrad" x1="0" y1="0.2" x2="1" y2="0.8">
      <stop offset="0%" stop-color="#A855F7" stop-opacity="0.55"/>
      <stop offset="35%" stop-color="{META_BLUE}" stop-opacity="0.85"/>
      <stop offset="70%" stop-color="{META_CYAN}" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="#6366F1" stop-opacity="0.55"/>
    </linearGradient>
    <linearGradient id="spatialGridFade" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#000000" stop-opacity="0"/>
      <stop offset="100%" stop-color="#02040A" stop-opacity="0.88"/>
    </linearGradient>
    """

    parts: list[str] = [
        f'<rect width="{SVG_W}" height="{SVG_H}" fill="url(#metaStageBg)"/>',
        f'<rect width="{SVG_W}" height="{SVG_H}" fill="url(#stageBlueSpot)"/>',
        f'<rect width="{SVG_W}" height="{SVG_H}" fill="url(#stageVioletSpot)"/>',
    ]

    # Subtle AR/VR spatial perspective grid on floor & backdrop
    grid: list[str] = []
    for x in range(40, SVG_W, 56):
        op = 0.03 if x % 112 != 0 else 0.06
        grid.append(
            f'<line x1="{x}" y1="0" x2="{x}" y2="{SVG_H}" '
            f'stroke="{META_CYAN}" stroke-opacity="{op}" stroke-width="1"/>'
        )
    for y in range(40, SVG_H, 56):
        op = 0.03 if y % 112 != 0 else 0.06
        grid.append(
            f'<line x1="0" y1="{y}" x2="{SVG_W}" y2="{y}" '
            f'stroke="{META_CYAN}" stroke-opacity="{op}" stroke-width="1"/>'
        )
    parts.append(f'<g>{"".join(grid)}</g>')

    # Concentric spatial AR rings
    for r, sw, op, dash in [
        (335, 1.2, 0.22, "10 10"),
        (380, 1.8, 0.28, "72 16 18 16"),
        (442, 1.0, 0.14, "4 10"),
    ]:
        parts.append(
            f'<circle cx="500" cy="390" r="{r}" fill="none" '
            f'stroke="url(#infinityGrad)" stroke-width="{sw}" stroke-opacity="{op}" '
            f'stroke-dasharray="{dash}"/>'
        )

    # Mathematical Meta-inspired glowing Infinity / Spatial Ribbon looping gently behind shoulders
    ribbon_outer = build_lemniscate_ribbon(500, 442, 425, 315, steps=240)
    ribbon_inner = build_lemniscate_ribbon(500, 442, 396, 282, steps=240)
    parts.append(
        f'<path d="{ribbon_outer}" fill="none" stroke="url(#infinityGrad)" '
        f'stroke-width="14" stroke-opacity="0.22" stroke-linejoin="round"/>'
    )
    parts.append(
        f'<path d="{ribbon_outer}" fill="none" stroke="url(#infinityGrad)" '
        f'stroke-width="3.2" stroke-opacity="0.58" stroke-linejoin="round"/>'
    )
    parts.append(
        f'<path d="{ribbon_inner}" fill="none" stroke="{META_CYAN}" '
        f'stroke-width="1.2" stroke-opacity="0.32" stroke-dasharray="10 8"/>'
    )

    # Subtle neural/spatial connection nodes along left & right wings
    rng = random.Random(512)
    nodes: list[tuple[float, float]] = []
    for side in (-1, 1):
        for i in range(10):
            nx = 500 + side * rng.uniform(255, 465)
            ny = 120 + i * 95 + rng.uniform(-25, 25)
            nodes.append((nx, ny))
    for i, (x1, y1) in enumerate(nodes):
        for x2, y2 in nodes[i + 1 :]:
            if math.hypot(x2 - x1, y2 - y1) < 155:
                parts.append(
                    f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                    f'stroke="{META_CYAN}" stroke-opacity="0.14" stroke-width="1"/>'
                )
        parts.append(
            f'<circle cx="{x1:.1f}" cy="{y1:.1f}" r="{rng.uniform(2.0, 4.2):.1f}" '
            f'fill="{rng.choice([META_CYAN, META_BLUE, META_VIOLET])}" fill-opacity="0.45"/>'
        )

    parts.append(f'<rect x="0" y="920" width="{SVG_W}" height="330" fill="url(#spatialGridFade)"/>')
    return svg_wrap("".join(parts), defs)


def build_glow_svg() -> str:
    """Layer blurred and screen-blended for Meta Connect electric blue & violet aura."""
    parts: list[str] = [
        f'<ellipse cx="500" cy="380" rx="265" ry="275" fill="{META_BLUE}" fill-opacity="0.32"/>',
        f'<ellipse cx="520" cy="360" rx="170" ry="185" fill="{META_CYAN}" fill-opacity="0.20"/>',
        # Right electric blue rim aura
        f'<path d="M 605 185 C 650 260, 644 410, 616 515 C 688 572, 815 620, 858 740 '
        f'L 885 1150 L 820 1150 L 795 765 C 756 655, 642 612, 588 552 Z" '
        f'fill="{META_BLUE}" fill-opacity="0.26"/>',
        # Left subtle spatial-violet aura
        f'<path d="M 395 195 C 348 275, 354 420, 382 520 C 310 578, 192 624, 152 742 '
        f'L 132 1150 L 198 1150 L 222 765 C 258 655, 365 612, 412 552 Z" '
        f'fill="{META_VIOLET}" fill-opacity="0.22"/>',
    ]
    return svg_wrap("".join(parts))


def build_outfit_and_body_svg() -> str:
    """
    Modern Mark Zuckerberg style: sleek black relaxed crewneck t-shirt,
    subtle signature thin warm-gold chain at the neckline, and a dark
    minimalist charcoal-black structured overshirt/jacket worn open.
    """
    defs = """
    <linearGradient id="neckBase" x1="0" y1="0" x2="1" y2="0.12">
      <stop offset="0%" stop-color="#D7A186"/>
      <stop offset="35%" stop-color="#F2C8B0"/>
      <stop offset="68%" stop-color="#E4B398"/>
      <stop offset="100%" stop-color="#A6745D"/>
    </linearGradient>
    <linearGradient id="neckShadow" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#4A251B" stop-opacity="0.62"/>
      <stop offset="52%" stop-color="#7B4535" stop-opacity="0.20"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </linearGradient>

    <linearGradient id="teeGrad" x1="0.15" y1="0" x2="0.85" y2="1">
      <stop offset="0%" stop-color="#1A1E26"/>
      <stop offset="50%" stop-color="#0F1218"/>
      <stop offset="100%" stop-color="#06080C"/>
    </linearGradient>

    <!-- Structured Dark Charcoal Overshirt / Technical Jacket -->
    <linearGradient id="jacketL" x1="0.05" y1="0" x2="0.95" y2="0.7">
      <stop offset="0%" stop-color="#2D2842"/>
      <stop offset="22%" stop-color="#1E232E"/>
      <stop offset="62%" stop-color="#11151E"/>
      <stop offset="100%" stop-color="#07090E"/>
    </linearGradient>
    <linearGradient id="jacketR" x1="0" y1="0.1" x2="1" y2="0.75">
      <stop offset="0%" stop-color="#090C12"/>
      <stop offset="46%" stop-color="#151B27"/>
      <stop offset="84%" stop-color="#1E2C42"/>
      <stop offset="100%" stop-color="#153256"/>
    </linearGradient>
    <linearGradient id="fabricSheen" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#64748B" stop-opacity="0.28"/>
      <stop offset="48%" stop-color="#334155" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="goldChain" x1="0" y1="0" x2="1" y2="0.4">
      <stop offset="0%" stop-color="#B47B2B"/>
      <stop offset="28%" stop-color="#FDE68A"/>
      <stop offset="52%" stop-color="#F59E0B"/>
      <stop offset="76%" stop-color="#FEF3C7"/>
      <stop offset="100%" stop-color="#92601D"/>
    </linearGradient>
    """

    parts: list[str] = []

    # 1. Neck & Collarbones
    parts.append(
        '<path d="M 424 492 C 424 552, 410 606, 366 652 L 634 652 '
        'C 590 606, 576 552, 576 492 Z" fill="url(#neckBase)"/>'
    )
    parts.append(
        '<path d="M 424 492 C 452 546, 548 546, 576 492 L 576 586 '
        'C 536 612, 464 612, 424 586 Z" fill="url(#neckShadow)"/>'
    )
    parts.append(
        '<path d="M 448 552 C 460 590, 476 618, 494 634" fill="none" '
        'stroke="#B67F66" stroke-opacity="0.32" stroke-width="4.5" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 552 552 C 540 590, 524 618, 506 634" fill="none" '
        'stroke="#94624D" stroke-opacity="0.35" stroke-width="4.5" stroke-linecap="round"/>'
    )

    # 2. Black Crewneck T-Shirt
    parts.append(
        '<path d="M 366 614 Q 500 668 634 614 L 652 1250 L 348 1250 Z" fill="url(#teeGrad)"/>'
    )
    parts.append(
        '<path d="M 386 604 Q 500 682 614 604 L 624 626 Q 500 706 376 626 Z" '
        'fill="#1B2028" stroke="#2D3542" stroke-width="1.2"/>'
    )
    # Subtle shirt folds
    parts.append(
        '<path d="M 454 745 C 466 835, 472 935, 462 1080" fill="none" '
        'stroke="#222833" stroke-opacity="0.4" stroke-width="10" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 546 740 C 534 830, 528 930, 538 1070" fill="none" '
        'stroke="#05070B" stroke-opacity="0.68" stroke-width="12" stroke-linecap="round"/>'
    )

    # 3. Signature Modern Thin Gold Chain resting over the black crewneck collar
    # Soft chain shadow on skin & shirt
    parts.append(
        '<path d="M 412 608 C 436 668, 468 708, 500 708 C 532 708, 564 668, 588 608" '
        'fill="none" stroke="#040508" stroke-opacity="0.55" stroke-width="5.5" '
        'transform="translate(1,4)" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 412 608 C 436 668, 468 708, 500 708 C 532 708, 564 668, 588 608" '
        'fill="none" stroke="url(#goldChain)" stroke-width="3.6" stroke-linecap="round"/>'
    )

    # 4. Dark Minimalist Structured Overshirt / Technical Jacket
    parts.append(
        '<path d="M 404 584 C 348 598, 240 628, 184 676 C 134 720, 114 832, 104 1025 '
        'L 96 1250 L 424 1250 L 428 730 C 428 662, 418 612, 404 584 Z" '
        'fill="url(#jacketL)"/>'
    )
    parts.append(
        '<path d="M 596 584 C 652 598, 760 628, 816 676 C 866 720, 886 832, 896 1025 '
        'L 904 1250 L 576 1250 L 572 730 C 572 662, 582 612, 596 584 Z" '
        'fill="url(#jacketR)"/>'
    )

    # Clean Folded Overshirt Collar & Front Plackets
    parts.append(
        '<path d="M 404 584 L 352 652 L 404 714 L 426 654 L 418 584 Z" '
        'fill="#171C26" stroke="#2F384A" stroke-width="1.3" stroke-linejoin="round"/>'
    )
    parts.append(
        '<path d="M 596 584 L 648 652 L 596 714 L 574 654 L 582 584 Z" '
        'fill="#181F2C" stroke="#36445B" stroke-width="1.3" stroke-linejoin="round"/>'
    )
    # Vertical front edges & tonal matte snaps
    parts.append('<path d="M 418 680 L 424 1246" fill="none" stroke="#232B3A" stroke-width="12"/>')
    parts.append('<path d="M 582 680 L 576 1246" fill="none" stroke="#232C3C" stroke-width="12"/>')
    parts.append('<path d="M 414 680 L 420 1246" fill="none" stroke="#3B475C" stroke-width="1.2" stroke-dasharray="4 3"/>')
    parts.append('<path d="M 586 680 L 580 1246" fill="none" stroke="#3B475C" stroke-width="1.2" stroke-dasharray="4 3"/>')

    for by in (750, 885, 1020, 1155):
        parts.append(f'<circle cx="420" cy="{by}" r="5.5" fill="#10141D" stroke="#3E4C63" stroke-width="1.2"/>')

    # Sleeve inner arm creases & subtle fabric sheen
    parts.append(
        '<path d="M 238 788 C 232 918, 230 1068, 242 1250" fill="none" '
        'stroke="#05070B" stroke-width="8.5" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 244 788 C 250 918, 250 1068, 260 1250" fill="none" '
        'stroke="#334155" stroke-opacity="0.45" stroke-width="2"/>'
    )
    parts.append(
        '<path d="M 762 788 C 768 918, 770 1068, 758 1250" fill="none" '
        'stroke="#05070B" stroke-width="8.5" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 756 788 C 750 918, 750 1068, 740 1250" fill="none" '
        'stroke="#3B4E6B" stroke-opacity="0.50" stroke-width="2"/>'
    )
    parts.append(
        '<path d="M 192 710 C 236 688, 290 698, 322 752 C 332 795, 300 845, 256 835 '
        'C 214 822, 162 750, 192 710 Z" fill="url(#fabricSheen)"/>'
    )
    parts.append(
        '<path d="M 808 710 C 764 688, 710 698, 678 752 C 668 795, 700 845, 744 835 '
        'C 786 822, 838 750, 808 710 Z" fill="url(#fabricSheen)"/>'
    )

    # Clean minimalist chest pocket seams
    parts.append(
        '<path d="M 284 795 L 368 795 L 366 892 C 345 904, 305 904, 286 892 Z" '
        'fill="#141923" stroke="#2D374A" stroke-width="1.4" stroke-linejoin="round"/>'
    )
    parts.append(
        '<path d="M 716 795 L 632 795 L 634 892 C 655 904, 695 904, 714 892 Z" '
        'fill="#141A26" stroke="#33435C" stroke-width="1.4" stroke-linejoin="round"/>'
    )

    return svg_wrap("".join(parts), defs)


def build_head_and_face_svg(
    blink: float = 0.0,
    mouth_open: float = 0.0,
    mouth_wide: float = 0.0,
) -> str:
    defs = f"""
    <radialGradient id="faceBase" cx="46%" cy="40%" r="60%">
      <stop offset="0%" stop-color="#FFE7D6"/>
      <stop offset="46%" stop-color="#F2C8B0"/>
      <stop offset="80%" stop-color="#D29B7E"/>
      <stop offset="100%" stop-color="#AD755B"/>
    </radialGradient>
    <radialGradient id="foreheadGlow" cx="48%" cy="32%" r="38%">
      <stop offset="0%" stop-color="#FFF4EC" stop-opacity="0.50"/>
      <stop offset="100%" stop-color="#F8D2BA" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="cheekL" cx="46%" cy="48%" r="50%">
      <stop offset="0%" stop-color="#FFE0CB" stop-opacity="0.44"/>
      <stop offset="100%" stop-color="#F2C8B0" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="cheekR" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#DEB098" stop-opacity="0.30"/>
      <stop offset="100%" stop-color="#C89379" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="chinSoftGlow" cx="50%" cy="44%" r="50%">
      <stop offset="0%" stop-color="#FFEBDD" stop-opacity="0.36"/>
      <stop offset="65%" stop-color="#F2C8B0" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#D29B7E" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="jawVioletL" x1="0" y1="0.7" x2="0.45" y2="0.55">
      <stop offset="0%" stop-color="{META_VIOLET}" stop-opacity="0.18"/>
      <stop offset="50%" stop-color="#A78BFA" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="jawBlueR" x1="0" y1="0.3" x2="1" y2="0.6">
      <stop offset="0%" stop-color="#000000" stop-opacity="0"/>
      <stop offset="74%" stop-color="#5B4442" stop-opacity="0.24"/>
      <stop offset="93%" stop-color="#284266" stop-opacity="0.42"/>
      <stop offset="100%" stop-color="{META_CYAN}" stop-opacity="0.54"/>
    </linearGradient>
    <linearGradient id="noseBridge" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#D29B7E" stop-opacity="0"/>
      <stop offset="44%" stop-color="#FFF4EC" stop-opacity="0.48"/>
      <stop offset="72%" stop-color="#E4B398" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#A56F56" stop-opacity="0.28"/>
    </linearGradient>
    <radialGradient id="noseTipGlow" cx="46%" cy="42%" r="52%">
      <stop offset="0%" stop-color="#FFF2E8" stop-opacity="0.38"/>
      <stop offset="65%" stop-color="#F2C8B0" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#D29B7E" stop-opacity="0"/>
    </radialGradient>

    <linearGradient id="upperLip" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#C88274"/>
      <stop offset="100%" stop-color="#9A5A4D"/>
    </linearGradient>
    <linearGradient id="lowerLip" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#DA9688"/>
      <stop offset="65%" stop-color="#E8A99B"/>
      <stop offset="100%" stop-color="#C47E70"/>
    </linearGradient>

    <!-- Curly Auburn-Chestnut Hair Gradients -->
    <radialGradient id="curlMassGrad" cx="45%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#6E4A32"/>
      <stop offset="48%" stop-color="#4B3120"/>
      <stop offset="85%" stop-color="#2C1C12"/>
      <stop offset="100%" stop-color="#19110D"/>
    </radialGradient>
    """

    parts: list[str] = []

    # 1. Ears
    parts.append(
        '<path d="M 384 342 C 364 340, 356 364, 360 398 C 365 426, 380 438, 393 430 Z" '
        'fill="#E2AC8F" stroke="#B67E63" stroke-width="1.2"/>'
    )
    parts.append(
        '<path d="M 380 356 C 369 361, 367 385, 373 408 C 378 414, 384 410, 386 396" '
        'fill="none" stroke="#AC745A" stroke-width="2.2" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 616 342 C 636 340, 644 364, 640 398 C 635 426, 620 438, 607 430 Z" '
        'fill="#C79074" stroke="#92604B" stroke-width="1.2"/>'
    )
    parts.append(
        '<path d="M 620 356 C 631 361, 633 385, 627 408 C 622 414, 616 410, 614 396" '
        'fill="none" stroke="#8C5842" stroke-width="2.2" stroke-linecap="round"/>'
    )

    # 2. Mark Zuckerberg's Head & Jaw Silhouette:
    # Gently tapered oval-heart face, rounded cheeks, smooth slightly narrower chin
    head_path = (
        "M 388 270 "
        "C 382 310, 380 352, 386 398 "
        "C 392 444, 408 480, 434 504 "
        "C 456 524, 476 534, 500 534 "
        "C 524 534, 544 524, 566 504 "
        "C 592 480, 608 444, 614 398 "
        "C 620 352, 618 310, 612 270 "
        "C 602 218, 558 192, 500 192 "
        "C 442 192, 398 218, 388 270 Z"
    )
    parts.append(f'<path d="{head_path}" fill="url(#faceBase)"/>')
    parts.append(f'<path d="{head_path}" fill="url(#jawVioletL)"/>')
    parts.append(f'<path d="{head_path}" fill="url(#jawBlueR)"/>')

    # 3. Soft Facial Volume Shading
    parts.append('<ellipse cx="496" cy="274" rx="82" ry="40" fill="url(#foreheadGlow)"/>')
    parts.append('<ellipse cx="428" cy="392" rx="44" ry="26" fill="url(#cheekL)"/>')
    parts.append('<ellipse cx="572" cy="392" rx="40" ry="24" fill="url(#cheekR)"/>')
    parts.append('<ellipse cx="500" cy="510" rx="28" ry="15" fill="url(#chinSoftGlow)"/>')
    parts.append(
        '<path d="M 478 489 Q 500 494 522 489" fill="none" stroke="#BA8166" '
        'stroke-opacity="0.26" stroke-width="2.0" stroke-linecap="round"/>'
    )

    # 4. Nose (clean straight slim-medium bridge, soft rounded tip)
    parts.append(
        '<path d="M 507 328 C 511 358, 519 388, 523 403 C 517 414, 508 419, 500 419 '
        'L 500 328 Z" fill="#BC8267" fill-opacity="0.22"/>'
    )
    parts.append(
        '<path d="M 491 328 L 508 328 L 511 402 C 506 413, 494 413, 489 402 Z" '
        'fill="url(#noseBridge)"/>'
    )
    parts.append('<ellipse cx="498" cy="399" rx="13" ry="10" fill="url(#noseTipGlow)"/>')
    parts.append(
        '<path d="M 477 400 C 474 410, 483 416, 493 413 C 497 416, 503 416, 507 413 '
        'C 517 416, 526 410, 523 400" fill="none" stroke="#A26A51" stroke-width="1.8" stroke-linecap="round"/>'
    )
    parts.append('<ellipse cx="488" cy="410" rx="5.0" ry="2.4" fill="#754330" fill-opacity="0.58"/>')
    parts.append('<ellipse cx="512" cy="410" rx="5.0" ry="2.4" fill="#754330" fill-opacity="0.58"/>')

    # Subtle smile creases
    parts.append(
        '<path d="M 473 408 C 460 426, 452 444, 449 462" fill="none" '
        'stroke="#B67C62" stroke-opacity="0.26" stroke-width="1.6" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 527 408 C 540 426, 548 444, 551 462" fill="none" '
        'stroke="#A56D55" stroke-opacity="0.30" stroke-width="1.6" stroke-linecap="round"/>'
    )

    # 5. Calm Friendly Closed-Mouth Smile
    parts.append(
        '<path d="M 495 424 L 495 439 M 505 424 L 505 439" fill="none" '
        'stroke="#C28B70" stroke-opacity="0.20" stroke-width="1.3" stroke-linecap="round"/>'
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
                    x_left=455,
                    x_right=545,
                    mid_y=459.0,
                    smirk_dy=0.0,
                    stroke_color="#6E382D",
                    corner_color="#A56D55",
                    chin_shadow_color="#AC745A",
                    smile_highlight="#FFE4DA",
                ),
            )
        )
    else:
        parts.append(
            '<path d="M 458 456 C 474 450, 488 447, 500 451 C 512 447, 526 450, 542 456 '
            'C 528 462, 513 463, 500 462 C 487 463, 472 462, 458 456 Z" fill="url(#upperLip)"/>'
        )
        parts.append(
            '<path d="M 460 457 C 478 462, 522 462, 540 457 C 530 471, 516 476, 500 476 '
            'C 484 476, 470 471, 460 457 Z" fill="url(#lowerLip)"/>'
        )
        parts.append(
            '<path d="M 455 454 C 472 462, 487 463, 500 462 C 513 463, 528 462, 545 454" '
            'fill="none" stroke="#6E382D" stroke-width="2.0" stroke-linecap="round"/>'
        )
        parts.append(
            '<path d="M 455 452 C 451 456, 451 460, 455 463" fill="none" '
            'stroke="#A56D55" stroke-opacity="0.42" stroke-width="1.5" stroke-linecap="round"/>'
        )
        parts.append(
            '<path d="M 545 452 C 549 456, 549 460, 545 463" fill="none" '
            'stroke="#98604A" stroke-opacity="0.45" stroke-width="1.5" stroke-linecap="round"/>'
        )
        parts.append('<ellipse cx="500" cy="468" rx="13" ry="2.6" fill="#FFE4DA" fill-opacity="0.30"/>')
        parts.append(
            '<path d="M 478 479 Q 500 485 522 479" fill="none" stroke="#AC745A" '
            'stroke-opacity="0.32" stroke-width="2.5" stroke-linecap="round"/>'
        )

    # 6. Clear Steady Blue Eyes (slightly wide-set, calm direct gaze)
    def draw_eye(cx: float, cy: float, side: int) -> str:
        inner_x = cx - side * 19
        outer_x = cx + side * 21
        elems = [
            f'<path d="M {inner_x - side * 2} {cy - 7} Q {cx} {cy - 19} {outer_x + side * 3} {cy - 6}" '
            f'fill="none" stroke="#A66E54" stroke-opacity="0.32" stroke-width="5.5" stroke-linecap="round"/>',
            f'<path d="M {inner_x} {cy + 2} Q {cx} {cy - 11} {outer_x} {cy + 1} '
            f'Q {cx} {cy + 9} {inner_x} {cy + 2} Z" fill="#F6F3F0"/>',
            # Clear bright blue-slate iris
            f'<circle cx="{cx}" cy="{cy + 0.5}" r="8.8" fill="#3B6B94"/>',
            f'<circle cx="{cx}" cy="{cy + 0.5}" r="7.0" fill="#5B95C4"/>',
            f'<circle cx="{cx}" cy="{cy + 0.5}" r="4.2" fill="#0F1826"/>',
            f'<circle cx="{cx - 2.8}" cy="{cy - 2.0}" r="2.5" fill="#FFFFFF" fill-opacity="0.96"/>',
            f'<circle cx="{cx + 3.0}" cy="{cy + 2.4}" r="1.1" fill="#93C5FD" fill-opacity="0.72"/>',
            f'<path d="M {inner_x - side * 2} {cy + 2} Q {cx} {cy - 11.5} {outer_x + side * 2} {cy + 1}" '
            f'fill="none" stroke="#2D1E17" stroke-width="2.5" stroke-linecap="round"/>',
            f'<path d="M {inner_x} {cy - 3} Q {cx} {cy - 14} {outer_x} {cy - 3}" '
            f'fill="none" stroke="#9B634A" stroke-opacity="0.52" stroke-width="1.2" stroke-linecap="round"/>',
            f'<path d="M {inner_x + side * 2} {cy + 6} Q {cx} {cy + 10} {outer_x - side * 2} {cy + 5.5}" '
            f'fill="none" stroke="#BF876C" stroke-opacity="0.45" stroke-width="1.2" stroke-linecap="round"/>',
        ]
        return "".join(elems)

    parts.append(draw_eye(442, 348, -1))
    parts.append(draw_eye(558, 348, 1))
    if blink > 0.015:
        import sys
        anim_dir = str(Path(__file__).resolve().parent.parent / "ceo-portrait-videos")
        if anim_dir not in sys.path:
            sys.path.insert(0, anim_dir)
        from anim_svg import EyeSpec, build_animated_eyelids_svg

        parts.append(
            build_animated_eyelids_svg(
                [EyeSpec(442, 348, 19, 21, 11, 9), EyeSpec(558, 348, 21, 19, 11, 9)],
                blink,
                lid_color="#E1AE92",
                lid_shadow="#A66E54",
                lash_color="#2D1E17",
            )
        )

    # 7. Straight Light-Brown Eyebrows
    parts.append(
        '<path d="M 412 320 C 430 314, 454 313, 476 318 C 466 322, 442 321, 412 324 Z" '
        'fill="#543826" stroke="#3B2619" stroke-width="0.6"/>'
    )
    parts.append(
        '<path d="M 588 320 C 570 314, 546 313, 524 318 C 534 322, 558 321, 588 324 Z" '
        'fill="#4A3121" stroke="#332015" stroke-width="0.6"/>'
    )

    # 8. Signature Curly / Wavy Medium-Brown Hair (fuller curly volume on top + curls over forehead)
    # Soft curl shadow on upper forehead
    parts.append(
        '<path d="M 388 268 C 406 244, 448 234, 500 236 C 552 234, 594 244, 612 268 '
        'L 612 282 C 592 256, 552 246, 500 248 C 448 246, 408 256, 388 282 Z" '
        'fill="#A66E54" fill-opacity="0.25"/>'
    )

    # Procedural curly hair base silhouette (balanced natural curly crown + tapered wavy sideburns)
    parts.append(
        '<path d="M 384 344 C 374 304, 372 252, 388 212 C 402 176, 438 152, 482 148 '
        'C 514 144, 548 146, 578 160 C 608 176, 626 208, 628 250 '
        'C 628 286, 624 318, 616 344 C 612 314, 610 276, 598 252 '
        'C 574 236, 538 232, 500 236 C 462 232, 426 236, 402 252 '
        'C 390 276, 388 314, 384 344 Z" fill="url(#curlMassGrad)"/>'
    )

    # Tapered wavy sideburn locks hugging temples smoothly
    parts.append(
        '<path d="M 378 262 C 374 288, 376 318, 384 346 C 392 330, 396 300, 398 268 Z" '
        'fill="#3A2518"/>'
    )
    parts.append(
        '<path d="M 622 262 C 626 288, 624 318, 616 346 C 608 330, 604 300, 602 268 Z" '
        'fill="#2A1B12"/>'
    )

    # Procedural layered curl clusters across crown & soft curly fringe
    rng_c = random.Random(777)
    curl_clusters: list[str] = []

    curl_centers: list[tuple[float, float, float]] = []
    # Top arch curls (slightly lower, wider natural proportion)
    for deg in range(195, 350, 14):
        rad = math.radians(deg)
        cx = 500 + math.cos(rad) * 114 + rng_c.uniform(-5, 5)
        cy = 236 + math.sin(rad) * 80 + rng_c.uniform(-4, 4)
        curl_centers.append((cx, cy, rng_c.uniform(20, 28)))
    # Inner crown fill curls
    for row_y, x_span, step in [(178, 82, 25), (200, 102, 25), (222, 108, 25)]:
        for x in range(500 - x_span, 500 + x_span + 1, step):
            curl_centers.append((x + rng_c.uniform(-6, 6), row_y + rng_c.uniform(-5, 5), rng_c.uniform(18, 26)))
    # Forehead fringe curls
    for fx in range(404, 598, 22):
        fy = 240 - 9 * math.sin(((fx - 404) / 194.0) * math.pi) + rng_c.uniform(-4, 5)
        curl_centers.append((fx, fy, rng_c.uniform(14, 21)))

    for cx, cy, r in curl_centers:
        # Dark curl shadow base
        fill_col = rng_c.choice(["#2D1D13", "#3E281A", "#523624", "#664530"])
        curl_clusters.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill_col}" fill-opacity="0.92"/>'
        )
        # Warm golden-chestnut curved S/C highlight arc inside each curl
        a0 = rng_c.uniform(0, math.pi * 1.2)
        x1 = cx + math.cos(a0) * (r * 0.65)
        y1 = cy + math.sin(a0) * (r * 0.65)
        qx = cx + math.cos(a0 + 1.1) * (r * 0.95)
        qy = cy + math.sin(a0 + 1.1) * (r * 0.95)
        x2 = cx + math.cos(a0 + 2.2) * (r * 0.60)
        y2 = cy + math.sin(a0 + 2.2) * (r * 0.60)
        hi_col = rng_c.choice(["#8C6143", "#7A5237", "#A37453", "#5E3E29"])
        curl_clusters.append(
            f'<path d="M {x1:.1f} {y1:.1f} Q {qx:.1f} {qy:.1f} {x2:.1f} {y2:.1f}" '
            f'fill="none" stroke="{hi_col}" stroke-opacity="0.72" '
            f'stroke-width="{rng_c.uniform(2.2, 3.8):.1f}" stroke-linecap="round"/>'
        )

    parts.append(f'<g>{"".join(curl_clusters)}</g>')

    return svg_wrap("".join(parts), defs)


def build_rim_and_overlay_svg() -> str:
    defs = f"""
    <linearGradient id="blueRimJacket" x1="0" y1="0" x2="0.1" y2="1">
      <stop offset="0%" stop-color="{META_CYAN}" stop-opacity="0.25"/>
      <stop offset="32%" stop-color="#7DD3FC" stop-opacity="0.90"/>
      <stop offset="78%" stop-color="{META_BLUE}" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="{META_BLUE}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="violetRimJacket" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{META_VIOLET}" stop-opacity="0.18"/>
      <stop offset="32%" stop-color="#C084FC" stop-opacity="0.76"/>
      <stop offset="78%" stop-color="{META_VIOLET}" stop-opacity="0.52"/>
      <stop offset="100%" stop-color="{META_VIOLET}" stop-opacity="0"/>
    </linearGradient>
    """
    parts: list[str] = []

    # Cool Meta Electric-Blue Rim Light on right contour (ear, jaw, right jacket shoulder/sleeve)
    parts.append(
        '<path d="M 638 350 C 644 370, 642 402, 632 420" '
        'fill="none" stroke="#7DD3FC" stroke-opacity="0.65" stroke-width="2.1" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 612 412 C 605 450, 588 482, 566 504" '
        'fill="none" stroke="#7DD3FC" stroke-opacity="0.52" stroke-width="2.2" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 598 584 C 656 598, 762 628, 816 676 C 866 720, 888 832, 902 1246" '
        'fill="none" stroke="url(#blueRimJacket)" stroke-width="3.8" stroke-linecap="round"/>'
    )

    # Subtle Spatial Violet Rim Light on left contour
    parts.append(
        '<path d="M 388 412 C 395 450, 412 482, 434 504" '
        'fill="none" stroke="#C084FC" stroke-opacity="0.42" stroke-width="2.0" stroke-linecap="round"/>'
    )
    parts.append(
        '<path d="M 402 584 C 344 598, 238 628, 184 676 C 134 720, 112 832, 98 1246" '
        'fill="none" stroke="url(#violetRimJacket)" stroke-width="3.2" stroke-linecap="round"/>'
    )

    # Subtle floating spatial bokeh particles
    rng = random.Random(909)
    for _ in range(30):
        px = rng.choice([rng.uniform(35, 290), rng.uniform(710, 965)])
        py = rng.uniform(60, 1180)
        pr = rng.uniform(1.4, 4.6)
        op = rng.uniform(0.18, 0.58)
        col = rng.choice([META_CYAN, META_BLUE, META_VIOLET, "#FFFFFF"])
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{pr:.1f}" fill="{col}" fill-opacity="{op:.2f}"/>')

    return svg_wrap("".join(parts), defs)


def build_edge_fade_svg() -> str:
    defs = """
    <linearGradient id="bottomEdgeFade" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#02040A" stop-opacity="0"/>
      <stop offset="58%" stop-color="#02040A" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#02040A" stop-opacity="0.68"/>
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

    rng = np.random.default_rng(2028)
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

    bg_bloom = bg_img.filter(ImageFilter.GaussianBlur(radius=20))
    rim_bloom = rim_img.filter(ImageFilter.GaussianBlur(radius=14))

    canvas = screen_blend(bg_img, bg_bloom, strength=0.25)
    canvas = screen_blend(canvas, glow_soft, strength=0.95)
    canvas = Image.alpha_composite(canvas, body_img)
    canvas = Image.alpha_composite(canvas, head_img)
    canvas = screen_blend(canvas, rim_bloom, strength=0.58)
    canvas = Image.alpha_composite(canvas, rim_img)
    canvas = Image.alpha_composite(canvas, edge_img)

    final_img = add_vignette_and_grain(canvas)

    out_png = output_dir / "mark_zuckerberg_meta.png"
    final_img.save(out_png, format="PNG", optimize=True)
    return out_png


if __name__ == "__main__":
    project_dir = Path(__file__).resolve().parent
    result = generate(project_dir)
    print(f"Generated portrait: {result}")
