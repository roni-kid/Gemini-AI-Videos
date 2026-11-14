"""
Shared Procedural SVG Facial Animation Primitives
==================================================
Generates parameterized animated SVG layers for speaking mouths (lips, teeth,
oral cavity, tongue, subtle jaw shift) and blinking eyelids tailored to each
CEO portrait's coordinate geometry and color palette.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MouthStyle:
    x_left: float
    x_right: float
    mid_y: float = 459.0
    smirk_dy: float = 0.0
    stroke_color: str = "#66342A"
    corner_color: str = "#9E654D"
    chin_shadow_color: str = "#A66D52"
    lip_fill_upper: str = "url(#upperLip)"
    lip_fill_lower: str = "url(#lowerLip)"
    has_mustache: bool = False
    smile_highlight: str = "#FFE0D4"


@dataclass(frozen=True)
class EyeSpec:
    cx: float
    cy: float
    rx_left: float
    rx_right: float
    ry_top: float
    ry_bot: float


def build_animated_mouth_svg(
    mouth_open: float,
    mouth_wide: float,
    style: MouthStyle,
) -> str:
    """Build animated lips, oral cavity, upper teeth, tongue, and chin shadow SVG."""
    op = max(0.0, min(1.0, float(mouth_open)))
    wide = max(-0.28, min(0.28, float(mouth_wide)))

    cx = 0.5 * (style.x_left + style.x_right)
    half_w = 0.5 * (style.x_right - style.x_left)
    # Narrow horizontally on rounded vowels ("oo"/"oh"), widen slightly on bright vowels ("ee"/"ai")
    w_scale = 1.0 + wide * (0.48 if wide < 0 else 0.25) - 0.14 * op * (1.0 - max(0.0, wide))
    xl = cx - half_w * w_scale
    xr = cx + half_w * w_scale

    # Vertical opening parameters (natural conversational articulation)
    gap = op * (15.5 + (-3.5 if wide < -0.10 else 0.0))
    # Keep upper lip tucked neatly below mustache for bearded CEOs
    up_lift = op * (1.4 if style.has_mustache else 2.6)

    y_mid = style.mid_y
    y_l = y_mid + 1.0
    y_r = y_mid + 1.0 + style.smirk_dy
    y_avg = 0.5 * (y_l + y_r)

    up_top_c = (y_mid - 7.5) - up_lift
    up_bot_c = (y_mid + 2.0) - up_lift * 1.15
    cav_top_ctrl = up_bot_c - 1.0
    cav_top_mid = 0.5 * y_avg + 0.5 * cav_top_ctrl

    # Exact quadratic midpoint control so dark cavity hits exact opening height `gap`
    cav_bot_mid = cav_top_mid + gap + 1.5
    lower_lip_top_y = 2.0 * cav_bot_mid - y_avg if op > 0.02 else y_mid + 1.8
    cav_bot = lower_lip_top_y + 1.5

    lip_height_mid = 10.5 - 1.5 * op
    low_bot_mid = cav_bot_mid + lip_height_mid
    # Cubic Bezier midpoint ~= 0.25 * y_avg + 0.75 * low_bot_c
    low_bot_c = (low_bot_mid - 0.25 * y_avg) / 0.75

    parts: list[str] = []

    if op > 0.02:
        # Dark interior mouth cavity
        cavity_d = (
            f"M {xl + 3:.1f} {y_l:.1f} "
            f"Q {cx:.1f} {cav_top_ctrl:.1f} {xr - 3:.1f} {y_r:.1f} "
            f"Q {cx:.1f} {cav_bot:.1f} {xl + 3:.1f} {y_l:.1f} Z"
        )
        parts.append(f'<clipPath id="mouthCavityClip"><path d="{cavity_d}"/></clipPath>')
        parts.append(f'<path d="{cavity_d}" fill="#1E070A"/>')
        parts.append(
            f'<g clip-path="url(#mouthCavityClip)">'
            # Subtle recessed tongue inside lower floor of mouth cavity
            f'<ellipse cx="{cx:.1f}" cy="{cav_bot_mid + 1.2:.1f}" rx="{(xr - xl) * 0.27:.1f}" '
            f'ry="{max(2.0, gap * 0.34):.1f}" fill="#7A3238" fill-opacity="{min(0.72, op * 0.85):.2f}"/>'
        )
        # Upper teeth row peeking naturally beneath upper lip
        teeth_h = max(2.8, min(5.6, 3.6 + op * 2.2))
        if not style.has_mustache or op > 0.10:
            teeth_y = cav_top_mid - 0.8
            parts.append(
                f'<path d="M {xl + 10:.1f} {teeth_y:.1f} '
                f'Q {cx:.1f} {teeth_y + 1.2:.1f} {xr - 10:.1f} {teeth_y:.1f} '
                f'L {xr - 12:.1f} {teeth_y + teeth_h:.1f} '
                f'Q {cx:.1f} {teeth_y + teeth_h + 0.9:.1f} {xl + 12:.1f} {teeth_y + teeth_h:.1f} Z" '
                f'fill="#F0EAE4" fill-opacity="{min(0.92, 0.55 + op * 0.45):.2f}"/>'
                # Subtle soft upper lip shadow over top edge of teeth
                f'<path d="M {xl + 6:.1f} {teeth_y:.1f} Q {cx:.1f} {teeth_y + 2.2:.1f} {xr - 6:.1f} {teeth_y:.1f}" '
                f'fill="none" stroke="#1E090B" stroke-opacity="0.40" stroke-width="2.0"/>'
            )
        parts.append("</g>")

    # Upper lip
    upper_lip_d = (
        f"M {xl + 1:.1f} {y_l:.1f} "
        f"C {cx - half_w * 0.44:.1f} {up_top_c - 1.5:.1f}, {cx - 12:.1f} {up_top_c - 3.0:.1f}, {cx:.1f} {up_top_c:.1f} "
        f"C {cx + 12:.1f} {up_top_c - 3.0:.1f}, {cx + half_w * 0.44:.1f} {up_top_c - 1.5:.1f}, {xr - 1:.1f} {y_r:.1f} "
        f"Q {cx:.1f} {up_bot_c:.1f} {xl + 1:.1f} {y_l:.1f} Z"
    )
    parts.append(f'<path d="{upper_lip_d}" fill="{style.lip_fill_upper}"/>')

    # Lower lip
    lower_lip_d = (
        f"M {xl + 2:.1f} {y_l:.1f} "
        f"Q {cx:.1f} {lower_lip_top_y:.1f} {xr - 2:.1f} {y_r:.1f} "
        f"C {cx + half_w * 0.38:.1f} {low_bot_c - 1.0:.1f}, {cx + 14:.1f} {low_bot_c:.1f}, {cx:.1f} {low_bot_c:.1f} "
        f"C {cx - 14:.1f} {low_bot_c:.1f}, {cx - half_w * 0.38:.1f} {low_bot_c - 1.0:.1f}, {xl + 2:.1f} {y_l:.1f} Z"
    )
    parts.append(f'<path d="{lower_lip_d}" fill="{style.lip_fill_lower}"/>')

    # Lip contour strokes
    if op <= 0.02:
        parts.append(
            f'<path d="M {xl:.1f} {y_l - 0.5:.1f} Q {cx:.1f} {y_mid + 2.5:.1f} {xr:.1f} {y_r - 0.5:.1f}" '
            f'fill="none" stroke="{style.stroke_color}" stroke-width="2.0" stroke-linecap="round"/>'
        )
    else:
        parts.append(
            f'<path d="M {xl + 1:.1f} {y_l:.1f} Q {cx:.1f} {cav_top_ctrl:.1f} {xr - 1:.1f} {y_r:.1f}" '
            f'fill="none" stroke="{style.stroke_color}" stroke-opacity="0.78" stroke-width="1.6" stroke-linecap="round"/>'
            f'<path d="M {xl + 2:.1f} {y_l:.1f} Q {cx:.1f} {lower_lip_top_y:.1f} {xr - 2:.1f} {y_r:.1f}" '
            f'fill="none" stroke="{style.stroke_color}" stroke-opacity="0.72" stroke-width="1.5" stroke-linecap="round"/>'
        )

    # Lip sheen highlight + soft corner dimples + under-lip chin crease shifting gently with jaw
    parts.append(
        f'<ellipse cx="{cx:.1f}" cy="{low_bot_mid - 3.5:.1f}" rx="{half_w * 0.28:.1f}" ry="2.0" '
        f'fill="{style.smile_highlight}" fill-opacity="0.30"/>'
    )
    parts.append(
        f'<path d="M {xl - 2:.1f} {y_l - 2:.1f} Q {xl - 5:.1f} {y_l + 2:.1f} {xl:.1f} {y_l + 5:.1f}" '
        f'fill="none" stroke="{style.corner_color}" stroke-opacity="0.36" stroke-width="1.4" stroke-linecap="round"/>'
        f'<path d="M {xr + 2:.1f} {y_r - 2:.1f} Q {xr + 5:.1f} {y_r + 2:.1f} {xr:.1f} {y_r + 5:.1f}" '
        f'fill="none" stroke="{style.corner_color}" stroke-opacity="0.36" stroke-width="1.4" stroke-linecap="round"/>'
        f'<path d="M {cx - 22:.1f} {low_bot_mid + 5.5:.1f} Q {cx:.1f} {low_bot_mid + 10.0:.1f} {cx + 22:.1f} {low_bot_mid + 5.5:.1f}" '
        f'fill="none" stroke="{style.chin_shadow_color}" stroke-opacity="0.30" stroke-width="2.0" stroke-linecap="round"/>'
    )
    return "".join(parts)


def build_animated_eyelids_svg(
    eyes: list[EyeSpec],
    blink: float,
    lid_color: str,
    lid_shadow: str,
    lash_color: str,
) -> str:
    """Render natural upper & lower blinking eyelids over each eye without covering eyebrows/glasses."""
    b = max(0.0, min(1.0, float(blink)))
    if b <= 0.015:
        return ""

    parts: list[str] = []
    for idx, e in enumerate(eyes):
        x0 = e.cx - e.rx_left - 2.5
        x1 = e.cx + e.rx_right + 2.5
        top_y = e.cy - e.ry_top - 6.0
        bot_y = e.cy + e.ry_bot + 5.0
        corner_y = e.cy + 1.0 + 1.2 * b

        # Exact quadratic control points so y(t=0.5) hits desired apex above/below sclera
        clip_top_ctrl = 2.0 * (e.cy - e.ry_top - 2.5) - corner_y
        clip_bot_ctrl = 2.0 * (e.cy + e.ry_bot + 2.0) - corner_y

        clip_d = (
            f"M {x0:.1f} {corner_y:.1f} "
            f"Q {e.cx:.1f} {clip_top_ctrl:.1f} {x1:.1f} {corner_y:.1f} "
            f"Q {e.cx:.1f} {clip_bot_ctrl:.1f} {x0:.1f} {corner_y:.1f} Z"
        )
        cid = f"blinkEyeClip_{idx}"
        parts.append(f'<clipPath id="{cid}"><path d="{clip_d}"/></clipPath>')

        # Target midpoint Y of upper & lower lid rims as blink goes 0 -> 1
        start_mid_y = e.cy - e.ry_top - 1.5
        meet_mid_y = e.cy + e.ry_bot * 0.62
        lid_mid_y = start_mid_y + (meet_mid_y - start_mid_y) * b
        lid_ctrl_y = 2.0 * lid_mid_y - corner_y

        lower_mid_y = (e.cy + e.ry_bot + 0.5) - ((e.ry_bot + 0.5 - e.ry_bot * 0.62) * b)
        lower_ctrl_y = 2.0 * lower_mid_y - corner_y

        parts.append(f'<g clip-path="url(#{cid})">')
        parts.append(
            f'<path d="M {x0 - 2:.1f} {top_y:.1f} L {x1 + 2:.1f} {top_y:.1f} '
            f'L {x1 + 2:.1f} {corner_y:.1f} Q {e.cx:.1f} {lid_ctrl_y:.1f} {x0 - 2:.1f} {corner_y:.1f} Z" '
            f'fill="{lid_color}"/>'
        )
        parts.append(
            f'<path d="M {x0:.1f} {corner_y - 2:.1f} Q {e.cx:.1f} {lid_ctrl_y - 5:.1f} {x1:.1f} {corner_y - 2:.1f}" '
            f'fill="none" stroke="{lid_shadow}" stroke-opacity="0.38" stroke-width="2.2"/>'
        )
        if b > 0.12:
            parts.append(
                f'<path d="M {x0 - 2:.1f} {bot_y:.1f} L {x1 + 2:.1f} {bot_y:.1f} '
                f'L {x1 + 2:.1f} {corner_y:.1f} Q {e.cx:.1f} {lower_ctrl_y:.1f} {x0 - 2:.1f} {corner_y:.1f} Z" '
                f'fill="{lid_color}" fill-opacity="0.94"/>'
            )
        parts.append("</g>")

        # Crisp dark upper lash line riding cleanly along descending eyelid edge
        parts.append(
            f'<path d="M {x0 + 1:.1f} {corner_y:.1f} Q {e.cx:.1f} {lid_ctrl_y:.1f} {x1 - 1:.1f} {corner_y:.1f}" '
            f'fill="none" stroke="{lash_color}" stroke-width="2.6" stroke-linecap="round"/>'
        )

    return "".join(parts)
