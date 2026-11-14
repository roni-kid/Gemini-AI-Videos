"""
Programmatic Portrait Generator: Sam Altman (CEO of OpenAI)
===========================================================
Generates a high-resolution (1400x1750) stylized editorial portrait of
OpenAI CEO Sam Altman entirely from Python code using layered procedural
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

OPENAI_TEAL = "#10A37F"
OPENAI_MINT = "#74EBD5"
OPENAI_ICE = "#D8F6EE"
COOL_SLATE = "#94A3B8"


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
    <radialGradient id="coolObsidian" cx="50%" cy="37%" r="76%">
      <stop offset="0%" stop-color="#112221"/>
      <stop offset="44%" stop-color="#0B1214"/>
      <stop offset="100%" stop-color="#050709"/>
    </radialGradient>
    <radialGradient id="emeraldHalo" cx="50%" cy="35%" r="45%">
      <stop offset="0%" stop-color="{OPENAI_TEAL}" stop-opacity="0.34"/>
      <stop offset="46%" stop-color="{OPENAI_TEAL}" stop-opacity="0.11"/>
      <stop offset="100%" stop-color="#050709" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="knotStroke" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{OPENAI_MINT}" stop-opacity="0.34"/>
      <stop offset="50%" stop-color="{OPENAI_TEAL}" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="{OPENAI_MINT}" stop-opacity="0.06"/>
    </linearGradient>
    <linearGradient id="rayGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{OPENAI_MINT}" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="{OPENAI_TEAL}" stop-opacity="0.03"/>
    </linearGradient>
    """

    parts: list[str] = []
    parts.append(f'<rect width="{SVG_W}" height="{SVG_H}" fill="url(#coolObsidian)"/>')
    parts.append(f'<rect width="{SVG_W}" height="{SVG_H}" fill="url(#emeraldHalo)"/>')

    # Subtle architectural coordinate grid
    grid_lines: list[str] = []
    for gx in range(40, SVG_W, 80):
        grid_lines.append(
            f'<line x1="{gx}" y1="0" x2="{gx}" y2="{SVG_H}" '
            f'stroke="{OPENAI_TEAL}" stroke-opacity="0.045" stroke-width="1"/>'
        )
    for gy in range(40, SVG_H, 80):
        grid_lines.append(
            f'<line x1="0" y1="{gy}" x2="{SVG_W}" y2="{gy}" '
            f'stroke="{OPENAI_TEAL}" stroke-opacity="0.045" stroke-width="1"/>'
        )
    parts.append(f'<g>{"".join(grid_lines)}</g>')

    # Concentric orbital rings behind the head
    cx, cy = 500, 385
    orbits = [
        (170, 0.24, 1.3, ""),
        (245, 0.19, 1.1, "5 9"),
        (335, 0.14, 1.0, ""),
        (435, 0.09, 0.9, "2 10"),
        (540, 0.06, 0.8, ""),
    ]
    for r, op, sw, dash in orbits:
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" '
            f'stroke="{OPENAI_TEAL}" stroke-opacity="{op}" stroke-width="{sw}"{dash_attr}/>'
        )

    # Abstract 6-fold OpenAI-inspired geometric blossom / interlocking ribbon loops
    petals: list[str] = []
    for k in range(6):
        ang = k * 60
        petals.append(
            f'<ellipse cx="{cx}" cy="{cy - 92}" rx="86" ry="164" '
            f'transform="rotate({ang} {cx} {cy})" '
            f'fill="none" stroke="url(#knotStroke)" stroke-width="2.0"/>'
        )
    # Inner counter-rotated finer ring of geometric loops
    for k in range(6):
        ang = k * 60 + 30
        petals.append(
            f'<ellipse cx="{cx}" cy="{cy - 68}" rx="64" ry="126" '
            f'transform="rotate({ang} {cx} {cy})" '
            f'fill="none" stroke="{OPENAI_MINT}" stroke-opacity="0.11" stroke-width="1.2"/>'
        )
    parts.append(f'<g>{"".join(petals)}</g>')

    # Radial precision vectors
    rays: list[str] = []
    for deg in (18, 48, 132, 162, 198, 228, 312, 342):
        rad = math.radians(deg)
        x1 = cx + math.cos(rad) * 140
        y1 = cy + math.sin(rad) * 140
        x2 = cx + math.cos(rad) * 660
        y2 = cy + math.sin(rad) * 660
        rays.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="url(#rayGrad)" stroke-width="1.2"/>'
        )
    parts.append(f'<g>{"".join(rays)}</g>')

    # Ambient glowing dust / constellation nodes
    rng = random.Random(4021)
    dots: list[str] = []
    for _ in range(44):
        px = rng.uniform(40, SVG_W - 40)
        py = rng.uniform(50, SVG_H - 90)
        if 340 < px < 660 and 210 < py < 560:
            continue
        r = rng.uniform(1.1, 3.2)
        op = rng.uniform(0.14, 0.56)
        col = rng.choice([OPENAI_TEAL, OPENAI_MINT, "#E2E8F0", "#64748B"])
        dots.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r:.1f}" fill="{col}" fill-opacity="{op:.2f}"/>')
    parts.append(f'<g>{"".join(dots)}</g>')

    return svg_wrap("".join(parts), defs)


def build_glow_svg() -> str:
    defs = f"""
    <radialGradient id="coreGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{OPENAI_MINT}" stop-opacity="0.46"/>
      <stop offset="45%" stop-color="{OPENAI_TEAL}" stop-opacity="0.24"/>
      <stop offset="100%" stop-color="{OPENAI_TEAL}" stop-opacity="0"/>
    </radialGradient>
    """
    body = (
        '<ellipse cx="500" cy="395" rx="285" ry="265" fill="url(#coreGlow)"/>'
        '<ellipse cx="500" cy="610" rx="340" ry="185" fill="url(#coreGlow)" opacity="0.45"/>'
    )
    return svg_wrap(body, defs)


def build_outfit_and_body_svg() -> str:
    defs = f"""
    <linearGradient id="neckSkin" x1="0.15" y1="0" x2="0.85" y2="0.25">
      <stop offset="0%" stop-color="#C88F73"/>
      <stop offset="40%" stop-color="#E7B79B"/>
      <stop offset="68%" stop-color="#F2C8AF"/>
      <stop offset="100%" stop-color="#BC8266"/>
    </linearGradient>
    <linearGradient id="neckUnderShadow" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#7B4832" stop-opacity="0.46"/>
      <stop offset="48%" stop-color="#9A5F45" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#9A5F45" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="sweaterBody" x1="0.1" y1="0" x2="0.9" y2="1">
      <stop offset="0%" stop-color="#222931"/>
      <stop offset="38%" stop-color="#191F26"/>
      <stop offset="76%" stop-color="#12161B"/>
      <stop offset="100%" stop-color="#0B0E12"/>
    </linearGradient>
    <linearGradient id="sweaterLeft" x1="0" y1="0" x2="1" y2="0.4">
      <stop offset="0%" stop-color="#29323D"/>
      <stop offset="55%" stop-color="#1A2027"/>
      <stop offset="100%" stop-color="#11151A"/>
    </linearGradient>
    <linearGradient id="sweaterRight" x1="1" y1="0" x2="0" y2="0.4">
      <stop offset="0%" stop-color="#242D35"/>
      <stop offset="50%" stop-color="#171C23"/>
      <stop offset="100%" stop-color="#0E1217"/>
    </linearGradient>
    <linearGradient id="ribCollar" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#2C3540"/>
      <stop offset="55%" stop-color="#1C232A"/>
      <stop offset="100%" stop-color="#11151A"/>
    </linearGradient>
    <linearGradient id="whiteTee" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#CBD5E1"/>
      <stop offset="50%" stop-color="#F1F5F9"/>
      <stop offset="100%" stop-color="#94A3B8"/>
    </linearGradient>
    <linearGradient id="shoulderTealSheen" x1="1" y1="0" x2="0.2" y2="0.6">
      <stop offset="0%" stop-color="{OPENAI_MINT}" stop-opacity="0.20"/>
      <stop offset="45%" stop-color="{OPENAI_TEAL}" stop-opacity="0.09"/>
      <stop offset="100%" stop-color="{OPENAI_TEAL}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="shoulderCoolSheen" x1="0" y1="0" x2="0.8" y2="0.6">
      <stop offset="0%" stop-color="#94A3B8" stop-opacity="0.16"/>
      <stop offset="50%" stop-color="#64748B" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#64748B" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="sweaterFade" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#07090C" stop-opacity="0"/>
      <stop offset="100%" stop-color="#07090C" stop-opacity="0.90"/>
    </linearGradient>
    """

    parts: list[str] = []

    # Neck & collarbones (seated continuously beneath the jawline)
    neck_path = (
        "M 426 484 "
        "C 425 538, 418 574, 396 594 "
        "L 500 638 L 604 594 "
        "C 582 574, 575 538, 574 484 Z"
    )
    parts.append(f'<path d="{neck_path}" fill="url(#neckSkin)"/>')
    parts.append(
        '<path d="M 428 494 C 455 542, 545 542, 572 494 L 575 574 '
        'C 535 588, 465 588, 425 574 Z" fill="url(#neckUnderShadow)"/>'
    )
    # Subtle neck tendon & collarbone definition
    parts.append(
        '<path d="M 454 544 Q 478 584 498 604" fill="none" stroke="#B67C60" stroke-opacity="0.34" stroke-width="3"/>'
        '<path d="M 546 544 Q 522 584 502 604" fill="none" stroke="#B67C60" stroke-opacity="0.30" stroke-width="3"/>'
    )

    # Crisp white crewneck undershirt peeking at the neckline
    parts.append(
        '<path d="M 412 582 C 446 618, 554 618, 588 582 '
        'L 596 604 C 556 644, 444 644, 404 604 Z" '
        'fill="url(#whiteTee)"/>'
    )
    # Subtle inner neck shadow onto white tee
    parts.append(
        '<path d="M 418 586 C 450 619, 550 619, 582 586" '
        'fill="none" stroke="#64748B" stroke-opacity="0.32" stroke-width="2.2"/>'
    )

    # Main fitted dark charcoal-slate crewneck sweater torso & shoulders
    sweater_outer = (
        "M 116 1250 "
        "L 132 820 "
        "C 138 712, 186 648, 286 618 "
        "L 402 588 "
        "C 444 630, 556 630, 598 588 "
        "L 714 618 "
        "C 814 648, 862 712, 868 820 "
        "L 884 1250 Z"
    )
    parts.append(f'<path d="{sweater_outer}" fill="url(#sweaterBody)"/>')

    # Shoulder and sleeve volume panels
    parts.append(
        '<path d="M 116 1250 L 132 820 C 138 712, 186 648, 286 618 L 365 600 '
        'C 322 720, 298 920, 292 1250 Z" fill="url(#sweaterLeft)"/>'
    )
    parts.append(
        '<path d="M 884 1250 L 868 820 C 862 712, 814 648, 714 618 L 635 600 '
        'C 678 720, 702 920, 708 1250 Z" fill="url(#sweaterRight)"/>'
    )

    # Subtle armpit/sleeve creases (soft, organic — no strap lines across the chest)
    parts.append(
        '<path d="M 244 795 C 242 890, 238 1020, 234 1140" '
        'fill="none" stroke="#080B0F" stroke-opacity="0.34" stroke-width="5" stroke-linecap="round"/>'
        '<path d="M 756 795 C 758 890, 762 1020, 766 1140" '
        'fill="none" stroke="#080B0F" stroke-opacity="0.34" stroke-width="5" stroke-linecap="round"/>'
        '<path d="M 250 785 C 266 755, 286 730, 304 708" '
        'fill="none" stroke="#090C10" stroke-opacity="0.28" stroke-width="4" stroke-linecap="round"/>'
        '<path d="M 750 785 C 734 755, 714 730, 696 708" '
        'fill="none" stroke="#090C10" stroke-opacity="0.28" stroke-width="4" stroke-linecap="round"/>'
    )

    # Soft sheen across upper shoulders matching lighting (feathered gradients)
    parts.append(
        '<path d="M 142 780 C 154 688, 206 640, 294 615 L 392 590 '
        'C 330 620, 224 655, 142 780 Z" fill="url(#shoulderCoolSheen)" opacity="0.65"/>'
        '<path d="M 858 780 C 846 688, 794 640, 706 615 L 608 590 '
        'C 670 620, 776 655, 858 780 Z" fill="url(#shoulderTealSheen)" opacity="0.72"/>'
    )

    # Ribbed crewneck band wrapping the white tee cleanly
    parts.append(
        '<path d="M 390 592 C 438 638, 562 638, 610 592 '
        'L 622 612 C 566 664, 434 664, 378 612 Z" '
        'fill="url(#ribCollar)" stroke="#334155" stroke-opacity="0.45" stroke-width="1.2"/>'
    )
    # Fine knit ribbing lines along the crewneck collar band
    ribs: list[str] = []
    for t_i in range(25):
        t = t_i / 24.0
        # Approximate curve across collar arc
        x = 392 + t * 216
        dip = math.sin(t * math.pi) * 32
        y1 = 597 + dip
        y2 = y1 + 16
        ribs.append(
            f'<line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" '
            'stroke="#475569" stroke-opacity="0.28" stroke-width="1.1"/>'
        )
    parts.append(f'<g>{"".join(ribs)}</g>')

    # Subtle fabric seams across top shoulders
    parts.append(
        '<path d="M 218 648 C 280 622, 340 606, 396 594" '
        'fill="none" stroke="#334155" stroke-opacity="0.36" stroke-width="1.4" stroke-dasharray="4 4"/>'
        '<path d="M 782 648 C 720 622, 660 606, 604 594" '
        'fill="none" stroke="#334155" stroke-opacity="0.36" stroke-width="1.4" stroke-dasharray="4 4"/>'
    )

    # Smooth bottom gradient blend
    parts.append('<rect x="110" y="990" width="780" height="260" fill="url(#sweaterFade)"/>')

    return svg_wrap("".join(parts), defs)


def build_head_and_face_svg(
    blink: float = 0.0,
    mouth_open: float = 0.0,
    mouth_wide: float = 0.0,
) -> str:
    defs = f"""
    <radialGradient id="faceBase" cx="48%" cy="42%" r="60%">
      <stop offset="0%" stop-color="#FADAC7"/>
      <stop offset="48%" stop-color="#EDC2AA"/>
      <stop offset="82%" stop-color="#D7A186"/>
      <stop offset="100%" stop-color="#B97F64"/>
    </radialGradient>
    <linearGradient id="faceLeftShadow" x1="0" y1="0.3" x2="0.65" y2="0.5">
      <stop offset="0%" stop-color="#8A543E" stop-opacity="0.46"/>
      <stop offset="55%" stop-color="#A66D54" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#A66D54" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="faceRightShadow" x1="1" y1="0.3" x2="0.35" y2="0.5">
      <stop offset="0%" stop-color="#8A543E" stop-opacity="0.44"/>
      <stop offset="55%" stop-color="#A66D54" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#A66D54" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="cheekWarmth" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#D97C6C" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#D97C6C" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="foreheadShine" cx="50%" cy="35%" r="50%">
      <stop offset="0%" stop-color="#FFF2EA" stop-opacity="0.42"/>
      <stop offset="65%" stop-color="#FFF2EA" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#FFF2EA" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="noseBridgeLight" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#C88E72" stop-opacity="0.30"/>
      <stop offset="48%" stop-color="#FFF0E6" stop-opacity="0.50"/>
      <stop offset="100%" stop-color="#B97D61" stop-opacity="0.36"/>
    </linearGradient>
    <radialGradient id="eyeIris" cx="46%" cy="46%" r="52%">
      <stop offset="0%" stop-color="#9AC1D9"/>
      <stop offset="52%" stop-color="#6992AE"/>
      <stop offset="86%" stop-color="#3F637B"/>
      <stop offset="100%" stop-color="#223B4D"/>
    </radialGradient>
    <linearGradient id="scleraGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#CBD5E1"/>
      <stop offset="35%" stop-color="#F8FAFC"/>
      <stop offset="100%" stop-color="#E2E8F0"/>
    </linearGradient>
    <linearGradient id="hairCrownGrad" x1="0.2" y1="0" x2="0.8" y2="1">
      <stop offset="0%" stop-color="#564134"/>
      <stop offset="38%" stop-color="#3F2F25"/>
      <stop offset="76%" stop-color="#2B1F18"/>
      <stop offset="100%" stop-color="#1E1510"/>
    </linearGradient>
    <linearGradient id="hairSideGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#36271F"/>
      <stop offset="100%" stop-color="#1D1510"/>
    </linearGradient>
    <linearGradient id="earGrad" x1="0" y1="0" x2="1" y2="0.8">
      <stop offset="0%" stop-color="#E2AC90"/>
      <stop offset="60%" stop-color="#CA8E71"/>
      <stop offset="100%" stop-color="#A86D52"/>
    </linearGradient>
    <linearGradient id="upperLip" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#AC6458"/>
      <stop offset="100%" stop-color="#C67B6E"/>
    </linearGradient>
    <linearGradient id="lowerLip" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#D99082"/>
      <stop offset="65%" stop-color="#C57A6D"/>
      <stop offset="100%" stop-color="#A35D52"/>
    </linearGradient>
    """

    parts: list[str] = []

    # 1. Ears (rooted seamlessly into the temple/cheek contour)
    parts.append(
        '<path d="M 396 356 C 366 346, 355 374, 359 402 C 363 426, 378 434, 396 420 Z" fill="url(#earGrad)"/>'
        '<path d="M 379 366 C 367 364, 364 386, 369 406 C 372 416, 379 418, 384 410" '
        'fill="none" stroke="#9A6048" stroke-opacity="0.52" stroke-width="2.4"/>'
        '<path d="M 604 356 C 634 346, 645 374, 641 402 C 637 426, 622 434, 604 420 Z" fill="url(#earGrad)"/>'
        '<path d="M 621 366 C 633 364, 636 386, 631 406 C 628 416, 621 418, 616 410" '
        'fill="none" stroke="#9A6048" stroke-opacity="0.52" stroke-width="2.4"/>'
    )

    # 2. Clean-shaven tapered oval head & defined jawline
    head_path = (
        "M 386 300 "
        "C 386 226, 434 188, 500 188 "
        "C 566 188, 614 226, 614 300 "
        "C 616 362, 611 414, 594 454 "
        "C 578 490, 544 522, 500 526 "
        "C 456 522, 422 490, 406 454 "
        "C 389 414, 384 362, 386 300 Z"
    )
    parts.append(f'<path d="{head_path}" fill="url(#faceBase)"/>')
    parts.append(f'<path d="{head_path}" fill="url(#faceLeftShadow)"/>')
    parts.append(f'<path d="{head_path}" fill="url(#faceRightShadow)"/>')

    # Soft skin bridges joining each ear root seamlessly into the cheek/temple
    parts.append(
        '<path d="M 378 358 C 386 355, 396 362, 398 386 C 397 410, 390 422, 378 422 '
        'C 375 404, 375 376, 378 358 Z" fill="#D5A085" fill-opacity="0.72"/>'
        '<path d="M 622 358 C 614 355, 604 362, 602 386 C 603 410, 610 422, 622 422 '
        'C 625 404, 625 376, 622 358 Z" fill="#D29C81" fill-opacity="0.72"/>'
    )

    # Forehead highlight & clean cheek contours
    parts.append('<ellipse cx="500" cy="272" rx="76" ry="38" fill="url(#foreheadShine)"/>')
    parts.append('<ellipse cx="430" cy="396" rx="34" ry="24" fill="url(#cheekWarmth)"/>')
    parts.append('<ellipse cx="570" cy="396" rx="34" ry="24" fill="url(#cheekWarmth)"/>')

    # Clean chin highlight centered smoothly without forming a double-chin band
    parts.append(
        '<ellipse cx="500" cy="503" rx="22" ry="9" fill="#FFF0E6" fill-opacity="0.20"/>'
    )

    # Subtle brow-ridge & eye-socket shadows
    parts.append(
        '<path d="M 406 330 Q 442 320 476 334 Q 442 346 408 338 Z" fill="#9E654B" fill-opacity="0.16"/>'
        '<path d="M 594 330 Q 558 320 524 334 Q 558 346 592 338 Z" fill="#9E654B" fill-opacity="0.16"/>'
    )

    # 3. Nose (straight, refined bridge and tip)
    parts.append(
        '<path d="M 489 324 L 484 404 C 483 414, 491 420, 500 420 '
        'C 509 420, 517 414, 516 404 L 511 324 Z" fill="url(#noseBridgeLight)"/>'
    )
    parts.append(
        '<path d="M 476 410 C 482 422, 491 426, 500 426 C 509 426, 518 422, 524 410 '
        'C 519 418, 510 421, 500 421 C 490 421, 481 418, 476 410 Z" '
        'fill="#965C43" fill-opacity="0.48"/>'
    )
    parts.append(
        '<ellipse cx="486" cy="415" rx="6.2" ry="3.2" fill="#7D4933" fill-opacity="0.52"/>'
        '<ellipse cx="514" cy="415" rx="6.2" ry="3.2" fill="#7D4933" fill-opacity="0.52"/>'
        '<ellipse cx="500" cy="409" rx="7.5" ry="4.5" fill="#FFF2EA" fill-opacity="0.34"/>'
    )

    # Soft nasolabial smile lines & philtrum
    parts.append(
        '<path d="M 473 414 C 460 426, 454 443, 450 458" '
        'fill="none" stroke="#9F654B" stroke-opacity="0.18" stroke-width="1.8" stroke-linecap="round"/>'
        '<path d="M 527 414 C 540 426, 546 443, 550 458" '
        'fill="none" stroke="#9F654B" stroke-opacity="0.18" stroke-width="1.8" stroke-linecap="round"/>'
        '<path d="M 494 426 Q 500 442 506 426" fill="none" stroke="#A66B51" stroke-opacity="0.20" stroke-width="1.6"/>'
    )

    # 4. Warm composed closed-mouth smile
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
                    x_left=462,
                    x_right=538,
                    mid_y=459.0,
                    smirk_dy=0.0,
                    stroke_color="#7A4137",
                    corner_color="#8C533D",
                    chin_shadow_color="#9B6249",
                    smile_highlight="#FFF0E6",
                ),
            )
        )
    else:
        parts.append(
            '<path d="M 464 458 C 478 450, 490 450, 500 453 C 510 450, 522 450, 536 458 '
            'C 524 462, 512 463, 500 463 C 488 463, 476 462, 464 458 Z" fill="url(#upperLip)"/>'
            '<path d="M 466 459 C 482 473, 518 473, 534 459 '
            'C 520 464, 480 464, 466 459 Z" fill="url(#lowerLip)"/>'
            # Mouth parting line + soft corner dimples
            '<path d="M 462 457 Q 500 465 538 457" fill="none" stroke="#7A4137" stroke-opacity="0.72" stroke-width="2.0" stroke-linecap="round"/>'
            '<path d="M 459 456 Q 456 460 461 464" fill="none" stroke="#8C533D" stroke-opacity="0.26" stroke-width="1.5" stroke-linecap="round"/>'
            '<path d="M 541 456 Q 544 460 539 464" fill="none" stroke="#8C533D" stroke-opacity="0.26" stroke-width="1.5" stroke-linecap="round"/>'
            '<ellipse cx="500" cy="466" rx="14" ry="2.2" fill="#FFF0E6" fill-opacity="0.30"/>'
            # Subtle under-lip shadow
            '<path d="M 484 478 Q 500 482 516 478" fill="none" stroke="#9B6249" stroke-opacity="0.22" stroke-width="2.0" stroke-linecap="round"/>'
        )

    # 5. Light blue-grey eyes with expressive upper lid and crisp catchlights
    def draw_eye(cx: float, cy: float, clip_id: str) -> str:
        eye_shape = (
            f"M {cx - 28} {cy + 1} "
            f"C {cx - 16} {cy - 12}, {cx + 14} {cy - 12}, {cx + 28} {cy + 1} "
            f"C {cx + 15} {cy + 11}, {cx - 15} {cy + 11}, {cx - 28} {cy + 1} Z"
        )
        return (
            f'<clipPath id="{clip_id}"><path d="{eye_shape}"/></clipPath>'
            f'<path d="{eye_shape}" fill="url(#scleraGrad)"/>'
            f'<g clip-path="url(#{clip_id})">'
            f'<circle cx="{cx}" cy="{cy - 1}" r="11.2" fill="url(#eyeIris)"/>'
            f'<circle cx="{cx}" cy="{cy - 1}" r="4.8" fill="#0B1319"/>'
            f'<circle cx="{cx - 3.6}" cy="{cy - 4.0}" r="2.6" fill="#FFFFFF" fill-opacity="0.95"/>'
            f'<circle cx="{cx + 3.4}" cy="{cy + 2.4}" r="1.2" fill="#FFFFFF" fill-opacity="0.72"/>'
            # Soft upper-eyelid shadow across top of sclera & iris
            f'<path d="M {cx - 30} {cy - 12} L {cx + 30} {cy - 12} L {cx + 30} {cy - 3} '
            f'Q {cx} {cy - 7} {cx - 30} {cy - 3} Z" fill="#3B251B" fill-opacity="0.22"/>'
            f"</g>"
            # Eyelash line & eyelid crease
            f'<path d="M {cx - 29} {cy + 1} C {cx - 16} {cy - 12}, {cx + 14} {cy - 12}, {cx + 29} {cy + 1}" '
            f'fill="none" stroke="#231813" stroke-width="2.7" stroke-linecap="round"/>'
            f'<path d="M {cx - 24} {cy + 4} Q {cx} {cy + 11} {cx + 24} {cy + 4}" '
            f'fill="none" stroke="#9C654D" stroke-opacity="0.40" stroke-width="1.2"/>'
            f'<path d="M {cx - 26} {cy - 8} C {cx - 12} {cy - 19}, {cx + 14} {cy - 19}, {cx + 26} {cy - 8}" '
            f'fill="none" stroke="#8C563F" stroke-opacity="0.46" stroke-width="1.6" stroke-linecap="round"/>'
        )

    parts.append(draw_eye(444, 348, "leftEyeClip"))
    parts.append(draw_eye(556, 348, "rightEyeClip"))
    if blink > 0.015:
        import sys
        anim_dir = str(Path(__file__).resolve().parent.parent / "ceo-portrait-videos")
        if anim_dir not in sys.path:
            sys.path.insert(0, anim_dir)
        from anim_svg import EyeSpec, build_animated_eyelids_svg

        parts.append(
            build_animated_eyelids_svg(
                [EyeSpec(444, 348, 28, 28, 12, 11), EyeSpec(556, 348, 28, 28, 12, 11)],
                blink,
                lid_color="#DDA689",
                lid_shadow="#9C654D",
                lash_color="#231813",
            )
        )

    # 6. Eyebrows (clean medium-dark ash brown with slight thoughtful arch)
    parts.append(
        '<path d="M 408 320 C 424 307, 452 306, 478 313 C 474 321, 452 318, 412 325 Z" fill="#372820"/>'
        '<path d="M 592 320 C 576 307, 548 306, 522 313 C 526 321, 548 318, 588 325 Z" fill="#372820"/>'
    )

    # 7. Tapered Hair: clean short sides + fuller textured side-swept top (no spiky lines!)
    # Short tapered temple hair ending cleanly above the ear root
    parts.append(
        '<path d="M 384 342 C 378 308, 378 268, 386 242 '
        'C 392 236, 400 246, 398 266 '
        'C 394 294, 391 318, 386 344 Z" fill="url(#hairSideGrad)"/>'
        '<path d="M 616 342 C 622 308, 622 268, 614 242 '
        'C 608 236, 600 246, 602 266 '
        'C 606 294, 609 318, 614 344 Z" fill="url(#hairSideGrad)"/>'
    )

    # Main sculpted crown silhouette (slightly taller textured volume & soft side sweep)
    crown_base = (
        "M 383 266 "
        "C 378 206, 404 150, 468 140 "
        "C 514 132, 566 142, 596 170 "
        "C 622 194, 625 232, 617 266 "
        "C 608 246, 588 230, 558 225 "
        "C 526 220, 502 228, 476 226 "
        "C 442 224, 412 236, 383 266 Z"
    )
    parts.append(f'<path d="{crown_base}" fill="url(#hairCrownGrad)"/>')

    # Layered smooth swept hair waves & volume locks
    swept_locks = [
        (
            "M 390 250 C 396 198, 438 162, 504 158 C 548 156, 584 174, 600 206 "
            "C 564 196, 514 194, 464 208 C 428 218, 402 236, 390 250 Z",
            "#443328",
            "0.92",
        ),
        (
            "M 414 210 C 434 166, 486 140, 550 150 C 580 156, 600 176, 608 208 "
            "C 576 186, 526 178, 474 188 C 444 194, 426 204, 414 210 Z",
            "#32241C",
            "0.88",
        ),
        (
            "M 400 242 C 422 208, 468 196, 522 202 C 556 206, 584 218, 604 238 "
            "C 572 224, 528 218, 480 220 C 442 222, 416 232, 400 242 Z",
            "#523E31",
            "0.78",
        ),
        (
            "M 436 176 C 468 144, 524 138, 568 158 C 538 158, 496 164, 456 184 Z",
            "#614B3C",
            "0.58",
        ),
        (
            "M 390 266 C 388 238, 406 212, 444 206 C 422 224, 404 244, 394 272 Z",
            "#271C15",
            "0.85",
        ),
        (
            "M 610 266 C 612 238, 594 212, 558 208 C 580 224, 598 244, 606 272 Z",
            "#271C15",
            "0.85",
        ),
    ]
    for path_d, col, op in swept_locks:
        parts.append(f'<path d="{path_d}" fill="{col}" fill-opacity="{op}"/>')

    # Curved subtle hair sheen strokes following the swept crown contour
    rng_h = random.Random(612)
    hair_sheens: list[str] = []
    for i in range(16):
        t = i / 15.0
        x1 = 412 + t * 138 + rng_h.uniform(-6, 6)
        y1 = 204 - 36 * math.sin(t * math.pi) + rng_h.uniform(-6, 6)
        qx = x1 + rng_h.uniform(22, 44)
        qy = y1 - rng_h.uniform(10, 22)
        x2 = qx + rng_h.uniform(18, 36)
        y2 = qy + rng_h.uniform(2, 12)
        hi = rng_h.choice(["#6E5646", "#816654", "#5A4437"])
        hair_sheens.append(
            f'<path d="M {x1:.1f} {y1:.1f} Q {qx:.1f} {qy:.1f} {x2:.1f} {y2:.1f}" '
            f'fill="none" stroke="{hi}" stroke-opacity="{rng_h.uniform(0.32, 0.62):.2f}" '
            f'stroke-width="{rng_h.uniform(1.6, 2.8):.1f}" stroke-linecap="round"/>'
        )
    parts.append(f'<g>{"".join(hair_sheens)}</g>')

    return svg_wrap("".join(parts), defs)


def build_rim_and_overlay_svg() -> str:
    defs = f"""
    <linearGradient id="rimTeal" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{OPENAI_MINT}" stop-opacity="0.88"/>
      <stop offset="48%" stop-color="{OPENAI_TEAL}" stop-opacity="0.62"/>
      <stop offset="100%" stop-color="{OPENAI_TEAL}" stop-opacity="0.12"/>
    </linearGradient>
    <linearGradient id="rimCool" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#CBE2F5" stop-opacity="0.54"/>
      <stop offset="55%" stop-color="{COOL_SLATE}" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="{COOL_SLATE}" stop-opacity="0.06"/>
    </linearGradient>
    """
    parts: list[str] = []

    # Emerald-teal key rim light on right profile (hair, outer ear, upper cheek, sweater shoulder)
    parts.append(
        '<path d="M 556 146 C 606 168, 624 212, 617 266" '
        'fill="none" stroke="url(#rimTeal)" stroke-width="3.0" stroke-linecap="round"/>'
        '<path d="M 628 353 C 640 359, 644 382, 640 404 C 637 418, 629 426, 619 426" '
        'fill="none" stroke="url(#rimTeal)" stroke-width="2.2" stroke-linecap="round"/>'
        '<path d="M 605 426 C 598 450, 586 474, 570 492" '
        'fill="none" stroke="url(#rimTeal)" stroke-width="1.8" stroke-opacity="0.65" stroke-linecap="round"/>'
        '<path d="M 608 594 L 714 618 C 814 648, 862 712, 868 820 L 880 1160" '
        'fill="none" stroke="url(#rimTeal)" stroke-width="3.6" stroke-linecap="round"/>'
    )

    # Cool steel-blue fill rim on left edge (outer ear & shoulder only)
    parts.append(
        '<path d="M 442 150 C 394 172, 378 214, 383 266" '
        'fill="none" stroke="url(#rimCool)" stroke-width="2.2" stroke-linecap="round"/>'
        '<path d="M 372 353 C 360 359, 356 382, 360 404 C 363 418, 371 426, 381 426" '
        'fill="none" stroke="url(#rimCool)" stroke-width="1.9" stroke-linecap="round"/>'
        '<path d="M 392 594 L 286 618 C 186 648, 138 712, 132 820 L 120 1160" '
        'fill="none" stroke="url(#rimCool)" stroke-width="2.8" stroke-linecap="round"/>'
    )

    # Delicate framing orbital arcs
    parts.append(
        f'<path d="M 110 285 A 420 420 0 0 1 255 110" fill="none" '
        f'stroke="{OPENAI_TEAL}" stroke-opacity="0.20" stroke-width="1.2"/>'
        f'<path d="M 890 285 A 420 420 0 0 0 745 110" fill="none" '
        f'stroke="{OPENAI_MINT}" stroke-opacity="0.22" stroke-width="1.2"/>'
    )

    return svg_wrap("".join(parts), defs)


def build_edge_fade_svg() -> str:
    defs = """
    <linearGradient id="bottomEdgeFade" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#050709" stop-opacity="0"/>
      <stop offset="58%" stop-color="#050709" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#050709" stop-opacity="0.72"/>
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

    rng = np.random.default_rng(2031)
    grain = rng.normal(0.0, 0.0055, size=(h, w, 1)).astype(np.float32)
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

    canvas = screen_blend(bg_img, bg_bloom, strength=0.24)
    canvas = screen_blend(canvas, glow_soft, strength=0.92)
    canvas = Image.alpha_composite(canvas, body_img)
    canvas = Image.alpha_composite(canvas, head_img)
    canvas = screen_blend(canvas, rim_bloom, strength=0.60)
    canvas = Image.alpha_composite(canvas, rim_img)
    canvas = Image.alpha_composite(canvas, edge_img)

    final_img = add_vignette_and_grain(canvas)

    out_png = output_dir / "sam_altman_openai.png"
    final_img.save(out_png, format="PNG", optimize=True)
    return out_png


if __name__ == "__main__":
    out_path = generate(Path(__file__).resolve().parent)
    print(f"Generated portrait: {out_path}")
