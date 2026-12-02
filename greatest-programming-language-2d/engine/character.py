"""Alan Becker / Hyun's Dojo style 2D stickfigure renderer using Cairo + Pygame-CE."""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Dict, List, Optional, Tuple

import cairocffi as cairo
import pygame

from engine.config import RGB, CharacterSpec
from engine.skeleton import AnchorTransform, SolvedSkeleton, Vec2

try:
    from engine.svg_cache import get_svg_surface as _external_get_svg_surface
except Exception:
    _external_get_svg_surface = None


def _rgb_f(c: RGB, mul: float = 1.0) -> Tuple[float, float, float]:
    return (
        min(1.0, max(0.0, (c[0] * mul) / 255.0)),
        min(1.0, max(0.0, (c[1] * mul) / 255.0)),
        min(1.0, max(0.0, (c[2] * mul) / 255.0)),
    )


def _rgba_f(c: RGB, alpha: float = 1.0, mul: float = 1.0) -> Tuple[float, float, float, float]:
    r, g, b = _rgb_f(c, mul)
    return (r, g, b, max(0.0, min(1.0, alpha)))


def _try_get_svg(name: str, w: int, h: int) -> Optional[pygame.Surface]:
    """Fetch an SVG surface from @assets' svg_cache if available, else None."""
    if not name or _external_get_svg_surface is None:
        return None
    try:
        surf = _external_get_svg_surface(name, max(4, int(w)), max(4, int(h)))
        return surf
    except Exception:
        return None


@dataclass
class TrailSnapshot:
    """Stored skeleton snapshot for fading afterimages and motion ribbons."""

    pelvis: Vec2
    head: Vec2
    r_hand: Vec2
    l_hand: Vec2
    r_foot: Vec2
    l_foot: Vec2
    cape_tip: Vec2
    color: RGB


class CharacterTrailBuffer:
    """Maintains per-character motion history for afterimage and speed ribbon trails."""

    def __init__(self, max_len: int = 7) -> None:
        self.max_len = max_len
        self._history: Dict[str, Deque[TrailSnapshot]] = {}

    def clear(self, char_key: Optional[str] = None) -> None:
        if char_key is None:
            self._history.clear()
        else:
            self._history.pop(char_key, None)

    def push(self, char_key: str, skel: SolvedSkeleton) -> None:
        dq = self._history.get(char_key)
        if dq is None:
            dq = deque(maxlen=self.max_len)
            self._history[char_key] = dq
        cape_tip = skel.cape_anchors[-1] if skel.cape_anchors else skel.torso
        dq.append(
            TrailSnapshot(
                pelvis=skel.pelvis,
                head=skel.head,
                r_hand=skel.r_hand,
                l_hand=skel.l_hand,
                r_foot=skel.r_foot,
                l_foot=skel.l_foot,
                cape_tip=cape_tip,
                color=skel.spec.glow_color,
            )
        )

    def get(self, char_key: str) -> List[TrailSnapshot]:
        dq = self._history.get(char_key)
        return list(dq) if dq else []


def _perp_unit(p0: Vec2, p1: Vec2) -> Tuple[float, float, float]:
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    dist = math.hypot(dx, dy)
    if dist < 1e-4:
        return (0.0, -1.0, 0.0)
    return (-dy / dist, dx / dist, dist)


def _quad_to(ctx: cairo.Context, cx: float, cy: float, x: float, y: float) -> None:
    """Convert a quadratic Bezier segment into an exact Cairo cubic Bezier."""
    x0, y0 = ctx.get_current_point()
    ctx.curve_to(
        x0 + (2.0 / 3.0) * (cx - x0),
        y0 + (2.0 / 3.0) * (cy - y0),
        x + (2.0 / 3.0) * (cx - x),
        y + (2.0 / 3.0) * (cy - y),
        x,
        y,
    )


def _draw_tapered_segment(
    ctx: cairo.Context,
    p0: Vec2,
    p1: Vec2,
    r0: float,
    r1: float,
    fill_rgba: Tuple[float, float, float, float],
    rim_rgba: Tuple[float, float, float, float],
    glow_rgba: Optional[Tuple[float, float, float, float]] = None,
    rim_width: float = 2.0,
) -> None:
    """Draw a smooth anti-aliased tapered limb segment with round caps and rim highlight."""
    nx, ny, dist = _perp_unit(p0, p1)
    if dist < 1e-3:
        return

    # Outer soft aura stroke
    if glow_rgba is not None and glow_rgba[3] > 0.02:
        ctx.save()
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_width((r0 + r1) + 7.5)
        ctx.set_source_rgba(*glow_rgba)
        ctx.move_to(p0[0], p0[1])
        ctx.line_to(p1[0], p1[1])
        ctx.stroke()
        ctx.restore()

    # Main tapered body polygon with rounded caps
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    ctx.new_path()
    ctx.arc(p0[0], p0[1], r0, ang + math.pi * 0.5, ang + math.pi * 1.5)
    ctx.line_to(p1[0] + nx * r1, p1[1] + ny * r1)
    ctx.arc(p1[0], p1[1], r1, ang - math.pi * 0.5, ang + math.pi * 0.5)
    ctx.close_path()

    ctx.set_source_rgba(*fill_rgba)
    ctx.fill_preserve()

    ctx.set_line_width(max(1.2, rim_width))
    ctx.set_source_rgba(*rim_rgba)
    ctx.stroke()


def _draw_torso(
    ctx: cairo.Context,
    skel: SolvedSkeleton,
    ox: float,
    oy: float,
    alpha: float,
) -> None:
    """Draw muscular or streamlined V-taper torso with optional armor / belt / core."""
    spec = skel.spec
    h = skel.scale * spec.height_scale
    pelvis = (skel.pelvis[0] - ox, skel.pelvis[1] - oy)
    neck = (skel.neck[0] - ox, skel.neck[1] - oy)
    ls = (skel.l_shoulder[0] - ox, skel.l_shoulder[1] - oy)
    rs = (skel.r_shoulder[0] - ox, skel.r_shoulder[1] - oy)
    lh = (skel.l_hip[0] - ox, skel.l_hip[1] - oy)
    rh = (skel.r_hip[0] - ox, skel.r_hip[1] - oy)

    # Order left/right outer points by screen X so silhouette never self-intersects
    top_left, top_right = (ls, rs) if ls[0] <= rs[0] else (rs, ls)
    bot_left, bot_right = (lh, rh) if lh[0] <= rh[0] else (rh, lh)

    pad_top = 4.5 * spec.shoulder_width_scale * h
    pad_bot = 3.5 * spec.torso_width_scale * h
    tl = (top_left[0] - pad_top, top_left[1] - 2.0 * h)
    tr = (top_right[0] + pad_top, top_right[1] - 2.0 * h)
    br = (bot_right[0] + pad_bot, bot_right[1] + 2.0 * h)
    bl = (bot_left[0] - pad_bot, bot_left[1] + 2.0 * h)
    mid_y = (tl[1] + tr[1]) * 0.5
    waist_y = (bl[1] + br[1]) * 0.5
    waist_inset = 2.5 * h if not spec.has_armor_plates else 1.2 * h

    # Neck stem
    _draw_tapered_segment(
        ctx,
        ((tl[0] + tr[0]) * 0.5, mid_y),
        neck,
        5.8 * spec.limb_thickness_scale * h,
        5.0 * spec.limb_thickness_scale * h,
        _rgba_f(spec.primary_color, alpha, 0.9),
        _rgba_f(spec.glow_color, alpha * 0.85, 1.15),
        rim_width=1.6 * h,
    )

    # Outer glow behind torso
    ctx.save()
    ctx.new_path()
    ctx.move_to(tl[0], tl[1])
    _quad_to(ctx, (tl[0] + tr[0]) * 0.5, mid_y - 5.0 * h, tr[0], tr[1])
    ctx.curve_to(tr[0] - waist_inset, (mid_y + waist_y) * 0.5, br[0], br[1] - 4 * h, br[0], br[1])
    _quad_to(ctx, pelvis[0], pelvis[1] + 6.0 * h, bl[0], bl[1])
    ctx.curve_to(bl[0], bl[1] - 4 * h, tl[0] + waist_inset, (mid_y + waist_y) * 0.5, tl[0], tl[1])
    ctx.close_path()

    # Glow stroke
    ctx.set_source_rgba(*_rgba_f(spec.glow_color, alpha * 0.28))
    ctx.set_line_width(9.0 * h)
    ctx.stroke_preserve()

    # Gradient torso fill
    grad = cairo.LinearGradient(tl[0], tl[1], br[0], br[1])
    if spec.is_assembly:
        grad.add_color_stop_rgba(0.0, *_rgba_f((24, 24, 30), alpha))
        grad.add_color_stop_rgba(1.0, *_rgba_f((6, 6, 10), alpha))
    else:
        grad.add_color_stop_rgba(0.0, *_rgba_f(spec.primary_color, alpha, 1.08))
        grad.add_color_stop_rgba(0.65, *_rgba_f(spec.primary_color, alpha, 0.86))
        grad.add_color_stop_rgba(1.0, *_rgba_f(spec.core_color, alpha, 1.1))
    ctx.set_source(grad)
    ctx.fill_preserve()

    rim_c = spec.outline_color if spec.is_assembly else spec.secondary_color
    ctx.set_source_rgba(*_rgba_f(rim_c, alpha * 0.92, 1.1))
    ctx.set_line_width(2.2 * h)
    ctx.stroke()
    ctx.restore()

    # Character-specific torso details
    cx = (tl[0] + tr[0]) * 0.5
    cy = (mid_y + waist_y) * 0.5

    if spec.has_armor_plates:
        # Angular chest & shoulder armor plates (C++, Rust, Java)
        ctx.save()
        ctx.new_path()
        ctx.move_to(tl[0] - 2 * h, tl[1] + 2 * h)
        ctx.line_to(cx, mid_y + 16 * h)
        ctx.line_to(tr[0] + 2 * h, tr[1] + 2 * h)
        ctx.line_to(tr[0] - 3 * h, mid_y + 12 * h)
        ctx.line_to(cx, mid_y + 24 * h)
        ctx.line_to(tl[0] + 3 * h, mid_y + 12 * h)
        ctx.close_path()
        ctx.set_source_rgba(*_rgba_f(spec.secondary_color, alpha * 0.35))
        ctx.fill_preserve()
        ctx.set_source_rgba(*_rgba_f(spec.glow_color, alpha * 0.9, 1.2))
        ctx.set_line_width(1.6 * h)
        ctx.stroke()
        ctx.restore()

    if spec.has_energy_core:
        # Glowing chest reactor core (Java)
        ctx.save()
        core_y = mid_y + 14.0 * h
        for rad, a in ((11.0 * h, 0.35), (6.5 * h, 0.85), (3.4 * h, 1.0)):
            ctx.arc(cx, core_y, rad, 0, math.tau)
            col = (255, 245, 220) if rad < 4 * h else spec.secondary_color
            ctx.set_source_rgba(*_rgba_f(col, alpha * a))
            ctx.fill()
        ctx.restore()

    if spec.has_utility_belt:
        # Python utility belt with glowing yellow pouches
        ctx.save()
        by = waist_y - 3.0 * h
        bw = (br[0] - bl[0]) + 4.0 * h
        ctx.rectangle(bl[0] - 2.0 * h, by - 3.5 * h, bw, 7.0 * h)
        ctx.set_source_rgba(*_rgba_f((32, 38, 52), alpha))
        ctx.fill_preserve()
        ctx.set_source_rgba(*_rgba_f(spec.secondary_color, alpha))
        ctx.set_line_width(1.5 * h)
        ctx.stroke()
        # Buckle + side pouches
        for px_off in (-0.32, 0.0, 0.32):
            px = cx + px_off * bw
            pw = 7.5 * h if px_off == 0.0 else 5.5 * h
            ctx.rectangle(px - pw * 0.5, by - 4.2 * h, pw, 8.4 * h)
            ctx.set_source_rgba(*_rgba_f(spec.secondary_color, alpha))
            ctx.fill()
        ctx.restore()

    if spec.is_assembly and _try_get_svg(spec.emblem_name, 26, 26) is None:
        # Stark gold "ASSEMBLY" chest inscription
        ctx.save()
        ctx.select_font_face("Consolas", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(7.2 * h)
        txt = "ASSEMBLY"
        ext = ctx.text_extents(txt)
        tx = cx - ext[2] * 0.5 - ext[0]
        ty = mid_y + 18.0 * h
        ctx.move_to(tx, ty)
        ctx.set_source_rgba(*_rgba_f(spec.secondary_color, alpha))
        ctx.show_text(txt)
        ctx.restore()


def _draw_boot(
    ctx: cairo.Context,
    knee: Vec2,
    foot: Vec2,
    spec: CharacterSpec,
    facing: int,
    h: float,
    alpha: float,
    is_front: bool,
    booster_intensity: float,
) -> None:
    """Draw articulated boot (heel + toe + sole accent) aligned to shin direction."""
    mul = 1.0 if is_front else 0.70
    ang = math.atan2(foot[1] - knee[1], foot[0] - knee[0])
    # Slightly flatten foot angle toward horizontal ground while keeping dynamic kick angle
    foot_dir = math.atan2(math.sin(ang) * 0.25, facing * 0.95)
    if abs(foot[1] - knee[1]) < abs(foot[0] - knee[0]) * 0.65:
        foot_dir = ang

    boot_len = (16.5 if not spec.has_armor_plates else 19.0) * h
    boot_h = (7.2 if not spec.has_armor_plates else 9.0) * h
    cos_a = math.cos(foot_dir)
    sin_a = math.sin(foot_dir)

    def pt(lx: float, ly: float) -> Vec2:
        return (foot[0] + lx * cos_a - ly * sin_a, foot[1] + lx * sin_a + ly * cos_a)

    p_heel_top = pt(-5.5 * h, -boot_h * 0.55)
    p_ankle = pt(4.0 * h, -boot_h * 0.65)
    p_toe_top = pt(boot_len * 0.85, -boot_h * 0.1)
    p_toe_tip = pt(boot_len, boot_h * 0.42)
    p_heel_bot = pt(-6.5 * h, boot_h * 0.45)

    ctx.save()
    ctx.new_path()
    ctx.move_to(*p_heel_top)
    ctx.line_to(*p_ankle)
    _quad_to(ctx, *pt(boot_len * 0.55, -boot_h * 0.3), *p_toe_top)
    _quad_to(ctx, *pt(boot_len * 1.04, boot_h * 0.15), *p_toe_tip)
    ctx.line_to(*p_heel_bot)
    ctx.close_path()

    boot_fill = spec.core_color if spec.is_assembly else spec.primary_color
    ctx.set_source_rgba(*_rgba_f(boot_fill, alpha, 0.82 * mul))
    ctx.fill_preserve()
    ctx.set_source_rgba(*_rgba_f(spec.secondary_color, alpha * 0.9, mul * 1.15))
    ctx.set_line_width(1.8 * h)
    ctx.stroke()

    # Glowing sole accent
    ctx.move_to(*p_heel_bot)
    ctx.line_to(*p_toe_tip)
    ctx.set_source_rgba(*_rgba_f(spec.glow_color, alpha * 0.85, mul * 1.25))
    ctx.set_line_width(2.2 * h)
    ctx.stroke()

    # Go propulsion boot thruster flame!
    if spec.has_propulsion_boots and is_front:
        jet_origin = pt(-7.0 * h, 0.0)
        jet_len = (12.0 + 26.0 * booster_intensity) * h
        jet_back = pt(-7.0 * h - jet_len, 2.0 * h)
        ctx.move_to(jet_origin[0], jet_origin[1] - 3.5 * h)
        ctx.line_to(jet_back[0], jet_back[1])
        ctx.line_to(jet_origin[0], jet_origin[1] + 3.5 * h)
        ctx.close_path()
        ctx.set_source_rgba(*_rgba_f(spec.glow_color, alpha * (0.45 + 0.5 * booster_intensity), 1.3))
        ctx.fill()
    ctx.restore()


def _draw_hand(
    ctx: cairo.Context,
    elbow: Vec2,
    hand: Vec2,
    spec: CharacterSpec,
    h: float,
    alpha: float,
    is_front: bool,
) -> None:
    """Draw defined stylized hand or heavy/holographic gauntlet."""
    mul = 1.0 if is_front else 0.72
    ang = math.atan2(hand[1] - elbow[1], hand[0] - elbow[0])
    cos_a = math.cos(ang)
    sin_a = math.sin(ang)

    ctx.save()
    ctx.translate(hand[0], hand[1])
    ctx.rotate(ang)

    if spec.has_heavy_gauntlets:
        # Chunky C++ mechanical power gauntlet
        gw, gh = 15.5 * h, 12.0 * h
        ctx.new_path()
        ctx.move_to(-4 * h, -gh * 0.5)
        ctx.line_to(gw * 0.75, -gh * 0.58)
        ctx.line_to(gw, -gh * 0.25)
        ctx.line_to(gw, gh * 0.35)
        ctx.line_to(gw * 0.6, gh * 0.55)
        ctx.line_to(-4 * h, gh * 0.45)
        ctx.close_path()
        ctx.set_source_rgba(*_rgba_f(spec.core_color, alpha, mul * 1.1))
        ctx.fill_preserve()
        ctx.set_source_rgba(*_rgba_f(spec.secondary_color, alpha, mul * 1.2))
        ctx.set_line_width(2.1 * h)
        ctx.stroke()
        # Glowing knuckle strip
        ctx.move_to(gw * 0.78, -gh * 0.32)
        ctx.line_to(gw * 0.78, gh * 0.32)
        ctx.set_source_rgba(*_rgba_f(spec.glow_color, alpha, 1.3))
        ctx.set_line_width(2.4 * h)
        ctx.stroke()
    elif spec.has_holo_gauntlet and not is_front:
        # C# glowing purple holographic wrist projection
        ctx.arc(4 * h, 0, 10.5 * h, -1.2, 1.2)
        ctx.set_source_rgba(*_rgba_f(spec.glow_color, alpha * 0.85, 1.25))
        ctx.set_line_width(2.6 * h)
        ctx.stroke()
        ctx.arc(0, 0, 6.2 * h, 0, math.tau)
        ctx.set_source_rgba(*_rgba_f(spec.primary_color, alpha, mul))
        ctx.fill()
    else:
        # Sleek defined stickman fist/hand with thumb contour
        r = 6.4 * spec.limb_thickness_scale * h
        ctx.new_path()
        ctx.arc(2.0 * h, 0.0, r, -math.pi * 0.8, math.pi * 0.8)
        ctx.line_to(-2.0 * h, -r * 0.7)
        ctx.close_path()
        ctx.set_source_rgba(*_rgba_f(spec.primary_color, alpha, mul * 1.05))
        ctx.fill_preserve()
        rim = spec.outline_color if spec.is_assembly else spec.secondary_color
        ctx.set_source_rgba(*_rgba_f(rim, alpha * 0.9, mul * 1.15))
        ctx.set_line_width(1.6 * h)
        ctx.stroke()

    ctx.restore()
    _ = (cos_a, sin_a)


def _draw_head_and_face(
    ctx: cairo.Context,
    skel: SolvedSkeleton,
    ox: float,
    oy: float,
    alpha: float,
) -> None:
    """Render Alan Becker style circular head with glowing eyes, dynamic brows, and mouth."""
    spec = skel.spec
    pose = skel.pose
    h = skel.scale * spec.height_scale
    hx = skel.head[0] - ox
    hy = skel.head[1] - oy
    hr = skel.head_radius
    facing = skel.facing

    ctx.save()
    # Soft outer rim aura
    ctx.arc(hx, hy, hr + 4.5 * h, 0, math.tau)
    ctx.set_source_rgba(*_rgba_f(spec.glow_color, alpha * 0.28))
    ctx.fill()

    # Head sphere gradient
    grad = cairo.RadialGradient(hx - facing * hr * 0.25, hy - hr * 0.25, hr * 0.15, hx, hy, hr)
    if spec.is_assembly:
        grad.add_color_stop_rgba(0.0, *_rgba_f((28, 28, 36), alpha))
        grad.add_color_stop_rgba(1.0, *_rgba_f((4, 4, 8), alpha))
    else:
        grad.add_color_stop_rgba(0.0, *_rgba_f(spec.primary_color, alpha, 1.18))
        grad.add_color_stop_rgba(0.75, *_rgba_f(spec.primary_color, alpha, 0.88))
        grad.add_color_stop_rgba(1.0, *_rgba_f(spec.core_color, alpha, 1.1))

    ctx.arc(hx, hy, hr, 0, math.tau)
    ctx.set_source(grad)
    ctx.fill_preserve()

    rim_col = spec.outline_color if spec.is_assembly else spec.secondary_color
    ctx.set_source_rgba(*_rgba_f(rim_col, alpha * 0.95, 1.15))
    ctx.set_line_width(2.4 * h)
    ctx.stroke()

    # Facial orientation transform
    head_tilt_rad = math.radians((pose.torso_angle + pose.neck_angle + pose.head_angle) * 0.65 * facing)
    ctx.translate(hx, hy)
    ctx.rotate(head_tilt_rad)

    # Shift facial features slightly toward facing direction for crisp 3/4 readability
    fx = facing * hr * 0.22
    fy = -hr * 0.04

    eye_sep = hr * 0.34
    eye_w = hr * 0.16
    eye_h = hr * 0.23
    expr = pose.eye_expr

    if expr == "shocked":
        eye_w *= 1.35
        eye_h *= 1.30
    elif expr == "determined":
        eye_h *= 0.82
    elif expr == "angry":
        eye_h *= 0.72
    elif expr == "stoic":
        eye_h *= 0.68
    elif expr == "elder":
        eye_h *= 0.55

    # Draw glowing eyes
    for side in (-1, 1):
        ex = fx + side * eye_sep * (0.88 if side == facing else 1.0)
        ey = fy - hr * 0.06
        ctx.save()
        if expr == "happy":
            # Curved happy ^ ^ eyes
            ctx.arc(ex, ey + 2 * h, eye_w * 1.1, math.pi * 1.15, math.pi * 1.85)
            ctx.set_source_rgba(*_rgba_f(spec.eye_color, alpha, 1.2))
            ctx.set_line_width(2.8 * h)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.stroke()
        elif expr == "wink" and side == facing:
            ctx.move_to(ex - eye_w, ey)
            ctx.line_to(ex + eye_w, ey)
            ctx.set_source_rgba(*_rgba_f(spec.eye_color, alpha, 1.2))
            ctx.set_line_width(2.8 * h)
            ctx.stroke()
        else:
            # Outer eye glow
            ctx.save()
            ctx.translate(ex, ey)
            ctx.scale(eye_w * 1.5, eye_h * 1.5)
            ctx.arc(0, 0, 1.0, 0, math.tau)
            ctx.restore()
            ctx.set_source_rgba(*_rgba_f(spec.glow_color, alpha * 0.45, 1.3))
            ctx.fill()

            # Bright core eye
            ctx.save()
            ctx.translate(ex, ey)
            ctx.scale(eye_w, eye_h)
            ctx.arc(0, 0, 1.0, 0, math.tau)
            ctx.restore()
            ctx.set_source_rgba(*_rgba_f(spec.eye_color, alpha, 1.35))
            ctx.fill()
        ctx.restore()

    # Dynamic eyebrows
    brow_ang = pose.brow_angle
    if expr in ("angry", "determined") and brow_ang == 0.0:
        brow_ang = -14.0
    elif expr == "shocked":
        brow_ang = 12.0
    elif expr == "smug":
        brow_ang = -6.0

    brow_y = fy - hr * 0.34 - pose.brow_lift * h
    for side in (-1, 1):
        bx = fx + side * eye_sep
        tilt = math.radians(brow_ang * (-side * facing))
        if expr == "smug" and side == facing:
            tilt = math.radians(-10.0 * facing)
        bw = hr * (0.24 if spec.is_elder else 0.19)
        ctx.save()
        ctx.translate(bx, brow_y)
        ctx.rotate(tilt)
        ctx.move_to(-bw, 0)
        ctx.line_to(bw, 0)
        brow_col = (210, 255, 225) if spec.is_elder else spec.outline_color
        ctx.set_source_rgba(*_rgba_f(brow_col, alpha * 0.92))
        ctx.set_line_width((3.2 if spec.is_elder else 2.2) * h)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()
        ctx.restore()

    # Elder C wise mustache/beard trim
    if spec.is_elder:
        ctx.save()
        my_b = fy + hr * 0.38
        ctx.move_to(fx - hr * 0.26, my_b - 2 * h)
        _quad_to(ctx, fx, my_b + hr * 0.34, fx + hr * 0.26, my_b - 2 * h)
        ctx.set_source_rgba(*_rgba_f((200, 245, 215), alpha * 0.85))
        ctx.set_line_width(3.2 * h)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()
        ctx.restore()

    # Lip-synced mouth
    mx = fx
    my = fy + hr * 0.36
    m_open = max(0.0, min(1.0, pose.mouth_open))
    m_shape = pose.mouth_shape
    mw = hr * 0.22

    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    if m_open > 0.08 or m_shape in ("open", "wide", "o"):
        open_h = max(3.0 * h, hr * 0.26 * max(0.25, m_open))
        open_w = mw * (0.65 if m_shape == "o" else 1.15)
        ctx.save()
        ctx.translate(mx, my)
        ctx.scale(open_w, open_h)
        ctx.arc(0, 0, 1.0, 0, math.tau)
        ctx.restore()
        ctx.set_source_rgba(0.04, 0.04, 0.08, alpha * 0.95)
        ctx.fill_preserve()
        ctx.set_source_rgba(*_rgba_f(spec.eye_color, alpha * 0.9))
        ctx.set_line_width(1.6 * h)
        ctx.stroke()
    elif m_shape == "smile":
        ctx.move_to(mx - mw, my - 2 * h)
        _quad_to(ctx, mx, my + 7 * h, mx + mw, my - 2 * h)
        ctx.set_source_rgba(*_rgba_f(spec.eye_color, alpha * 0.95))
        ctx.set_line_width(2.2 * h)
        ctx.stroke()
    elif m_shape == "smirk":
        ctx.move_to(mx - mw * 0.7, my + 1 * h)
        _quad_to(ctx, mx + mw * 0.2, my + 3 * h, mx + mw, my - 4 * h)
        ctx.set_source_rgba(*_rgba_f(spec.eye_color, alpha * 0.95))
        ctx.set_line_width(2.2 * h)
        ctx.stroke()
    elif m_shape == "grit":
        ctx.rectangle(mx - mw, my - 3 * h, mw * 2.0, 6 * h)
        ctx.set_source_rgba(0.95, 0.98, 1.0, alpha * 0.9)
        ctx.fill_preserve()
        ctx.set_source_rgba(0.05, 0.05, 0.1, alpha)
        ctx.set_line_width(1.5 * h)
        ctx.stroke()
    else:
        ctx.move_to(mx - mw * 0.65, my)
        ctx.line_to(mx + mw * 0.65, my)
        ctx.set_source_rgba(*_rgba_f(spec.eye_color, alpha * 0.8))
        ctx.set_line_width(2.0 * h)
        ctx.stroke()
    ctx.restore()

    ctx.restore()


def _draw_cape(
    ctx: cairo.Context,
    skel: SolvedSkeleton,
    ox: float,
    oy: float,
    alpha: float,
) -> None:
    """Draw dynamic flowing knight cape / energy scarf behind torso."""
    if not skel.spec.has_cape or len(skel.cape_anchors) < 3:
        return
    p0 = (skel.cape_anchors[0][0] - ox, skel.cape_anchors[0][1] - oy)
    p1 = (skel.cape_anchors[1][0] - ox, skel.cape_anchors[1][1] - oy)
    p2 = (skel.cape_anchors[2][0] - ox, skel.cape_anchors[2][1] - oy)
    h = skel.scale * skel.spec.height_scale

    ctx.save()
    ctx.new_path()
    ctx.move_to(p0[0], p0[1])
    _quad_to(ctx, p1[0], p1[1], p2[0], p2[1])
    ctx.line_to(p2[0] - skel.facing * 10 * h, p2[1] + 16 * h)
    _quad_to(ctx, p1[0] - skel.facing * 6 * h, p1[1] + 22 * h, p0[0], p0[1] + 26 * h)
    ctx.close_path()

    grad = cairo.LinearGradient(p0[0], p0[1], p2[0], p2[1])
    grad.add_color_stop_rgba(0.0, *_rgba_f(skel.spec.primary_color, alpha * 0.9, 0.85))
    grad.add_color_stop_rgba(1.0, *_rgba_f(skel.spec.secondary_color, alpha * 0.65, 1.1))
    ctx.set_source(grad)
    ctx.fill_preserve()
    ctx.set_source_rgba(*_rgba_f(skel.spec.glow_color, alpha * 0.85))
    ctx.set_line_width(1.6 * h)
    ctx.stroke()
    ctx.restore()


def _draw_electric_aura(
    ctx: cairo.Context,
    skel: SolvedSkeleton,
    ox: float,
    oy: float,
    alpha: float,
    time_s: float,
) -> None:
    """Draw crackling lightning filaments along limbs for JavaScript."""
    if not skel.spec.has_electric_aura:
        return
    h = skel.scale * skel.spec.height_scale
    pairs = (
        (skel.l_shoulder, skel.l_hand),
        (skel.r_shoulder, skel.r_hand),
        (skel.r_hip, skel.r_foot),
        (skel.head, skel.pelvis),
    )
    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for idx, (a, b) in enumerate(pairs):
        ax, ay = a[0] - ox, a[1] - oy
        bx, by = b[0] - ox, b[1] - oy
        mx = (ax + bx) * 0.5 + math.sin(time_s * 34.0 + idx * 2.1) * 14.0 * h
        my = (ay + by) * 0.5 + math.cos(time_s * 29.0 + idx * 1.7) * 14.0 * h
        ctx.new_path()
        ctx.move_to(ax, ay)
        ctx.line_to(mx, my)
        ctx.line_to(bx, by)
        ctx.set_source_rgba(*_rgba_f(skel.spec.glow_color, alpha * 0.85, 1.3))
        ctx.set_line_width(2.0 * h)
        ctx.stroke()
    ctx.restore()


def _draw_smear(
    ctx: cairo.Context,
    skel: SolvedSkeleton,
    ox: float,
    oy: float,
    alpha: float,
) -> None:
    """Draw directional Hyun's Dojo smear arcs when limbs move explosively."""
    smears = skel.pose.smear_limbs
    if not smears:
        return
    h = skel.scale * skel.spec.height_scale
    facing = skel.facing
    ctx.save()
    for tag in smears:
        if tag in ("r_arm", "weapon"):
            tip = (skel.r_hand[0] - ox, skel.r_hand[1] - oy)
            base = (skel.r_shoulder[0] - ox, skel.r_shoulder[1] - oy)
            r = math.hypot(tip[0] - base[0], tip[1] - base[1]) + (38 * h if tag == "weapon" else 8 * h)
            ang = math.atan2(tip[1] - base[1], tip[0] - base[0])
            ctx.new_path()
            ctx.arc(base[0], base[1], r, ang - 0.55 * facing, ang + 0.15 * facing)
            ctx.set_source_rgba(*_rgba_f(skel.spec.glow_color, alpha * 0.42, 1.35))
            ctx.set_line_width((22.0 if tag == "weapon" else 14.0) * h)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.stroke()
        elif tag in ("r_leg", "r_foot", "l_foot"):
            tip = (skel.r_foot[0] - ox, skel.r_foot[1] - oy)
            ctx.new_path()
            ctx.move_to(tip[0] - facing * 42 * h, tip[1] - 6 * h)
            _quad_to(ctx, tip[0] - facing * 14 * h, tip[1], tip[0] + facing * 12 * h, tip[1] + 2 * h)
            ctx.set_source_rgba(*_rgba_f(skel.spec.glow_color, alpha * 0.38, 1.3))
            ctx.set_line_width(11.0 * h)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.stroke()
    ctx.restore()


def _draw_fallback_weapon(
    ctx: cairo.Context,
    skel: SolvedSkeleton,
    ox: float,
    oy: float,
    alpha: float,
) -> None:
    """Crisp Cairo vector fallback for swords, shields, and staffs if SVG cache is unavailable."""
    spec = skel.spec
    h = skel.scale * spec.height_scale
    pose = skel.pose

    # Offhand shield (Rust)
    if spec.offhand_name == "rust_shield" and pose.shield_active:
        sh_x = skel.offhand_anchor.x - ox + skel.facing * 12.0 * h
        sh_y = skel.offhand_anchor.y - oy
        rad = 34.0 * h
        ctx.save()
        ctx.translate(sh_x, sh_y)
        ctx.rotate(math.radians(skel.offhand_anchor.angle_deg * 0.2))
        ctx.new_path()
        for i in range(6):
            a = math.radians(60 * i + 30)
            px, py = math.cos(a) * rad * 0.82, math.sin(a) * rad
            if i == 0:
                ctx.move_to(px, py)
            else:
                ctx.line_to(px, py)
        ctx.close_path()
        ctx.set_source_rgba(*_rgba_f(spec.glow_color, alpha * 0.25))
        ctx.fill_preserve()
        ctx.set_source_rgba(*_rgba_f(spec.primary_color, alpha * 0.92, 1.15))
        ctx.set_line_width(3.4 * h)
        ctx.stroke()
        # Inner hex ring
        ctx.new_path()
        for i in range(6):
            a = math.radians(60 * i + 30)
            px, py = math.cos(a) * rad * 0.5, math.sin(a) * rad * 0.6
            if i == 0:
                ctx.move_to(px, py)
            else:
                ctx.line_to(px, py)
        ctx.close_path()
        ctx.set_source_rgba(*_rgba_f(spec.secondary_color, alpha * 0.75, 1.4))
        ctx.set_line_width(1.8 * h)
        ctx.stroke()
        ctx.restore()

    if not pose.weapon_active:
        return

    # Swords (Java, C#)
    if spec.weapon_name in ("java_sword", "csharp_blade"):
        wx = skel.weapon_anchor.x - ox
        wy = skel.weapon_anchor.y - oy
        ang = math.radians(skel.weapon_anchor.angle_deg)
        ctx.save()
        ctx.translate(wx, wy)
        ctx.rotate(ang)
        blade_len = (76.0 if spec.weapon_name == "java_sword" else 72.0) * h
        # Handle & crossguard
        ctx.move_to(-12 * h, 0)
        ctx.line_to(10 * h, 0)
        ctx.set_source_rgba(*_rgba_f(spec.core_color, alpha))
        ctx.set_line_width(4.5 * h)
        ctx.stroke()

        ctx.move_to(8 * h, -11 * h)
        ctx.line_to(8 * h, 11 * h)
        ctx.set_source_rgba(*_rgba_f(spec.secondary_color, alpha))
        ctx.set_line_width(4.0 * h)
        ctx.stroke()

        # Energy blade
        ctx.new_path()
        ctx.move_to(10 * h, -4.8 * h)
        ctx.line_to(blade_len - 12 * h, -3.5 * h)
        ctx.line_to(blade_len, 0)
        ctx.line_to(blade_len - 12 * h, 3.5 * h)
        ctx.line_to(10 * h, 4.8 * h)
        ctx.close_path()
        ctx.set_source_rgba(*_rgba_f(spec.glow_color, alpha * 0.9, 1.25))
        ctx.fill_preserve()
        ctx.set_source_rgba(1.0, 0.98, 0.95, alpha * 0.95)
        ctx.set_line_width(1.6 * h)
        ctx.stroke()
        ctx.restore()

    # Ancient Staff (C)
    elif spec.weapon_name == "c_staff":
        wx = skel.weapon_anchor.x - ox
        wy = skel.weapon_anchor.y - oy
        ang = math.radians(skel.weapon_anchor.angle_deg)
        ctx.save()
        ctx.translate(wx, wy)
        ctx.rotate(ang)
        ctx.move_to(-44 * h, 0)
        ctx.line_to(68 * h, 0)
        ctx.set_source_rgba(*_rgba_f((110, 140, 120), alpha))
        ctx.set_line_width(4.2 * h)
        ctx.stroke()
        # Glowing emerald orb head
        ctx.arc(72 * h, 0, 9.5 * h, 0, math.tau)
        ctx.set_source_rgba(*_rgba_f(spec.glow_color, alpha * 0.45, 1.3))
        ctx.fill()
        ctx.arc(72 * h, 0, 5.5 * h, 0, math.tau)
        ctx.set_source_rgba(*_rgba_f(spec.secondary_color, alpha, 1.3))
        ctx.fill()
        ctx.restore()


def _blit_rotated_svg(
    target: pygame.Surface,
    svg_surf: pygame.Surface,
    anchor: AnchorTransform,
    ox: float = 0.0,
    oy: float = 0.0,
    flip_x: bool = False,
) -> None:
    if flip_x:
        svg_surf = pygame.transform.flip(svg_surf, True, False)
    if abs(anchor.angle_deg) > 1.0:
        svg_surf = pygame.transform.rotate(svg_surf, -anchor.angle_deg)
    rect = svg_surf.get_rect(center=(int(anchor.x - ox), int(anchor.y - oy)))
    target.blit(svg_surf, rect)


def render_character(
    target_surface: pygame.Surface,
    skel: SolvedSkeleton,
    camera_offset: Vec2 = (0.0, 0.0),
    time_s: float = 0.0,
    alpha: float = 1.0,
    trail_buffer: Optional[CharacterTrailBuffer] = None,
    char_key: Optional[str] = None,
    draw_emblem: bool = True,
    draw_weapon: bool = True,
) -> pygame.Rect:
    """Render an anti-aliased Alan Becker / Hyun's Dojo stickfigure onto target_surface.

    Returns the screen-space bounding rect where the character was drawn.
    """
    cam_x, cam_y = camera_offset
    spec = skel.spec
    h = skel.scale * spec.height_scale

    # Draw trailing afterimages first if trail_buffer is provided
    if trail_buffer is not None:
        key = char_key or spec.id
        snapshots = trail_buffer.get(key)
        n = len(snapshots)
        if n > 0:
            moved_pts = [
                (idx, snap)
                for idx, snap in enumerate(snapshots)
                if math.hypot(skel.pelvis[0] - snap.pelvis[0], skel.pelvis[1] - snap.pelvis[1]) >= 14.0
            ]
            if moved_pts:
                trail_surf = pygame.Surface(target_surface.get_size(), pygame.SRCALPHA)
                for idx, snap in moved_pts:
                    t_a = int(28 + 68 * ((idx + 1) / (n + 1)) * alpha)
                    sx_p = (int(snap.pelvis[0] - cam_x), int(snap.pelvis[1] - cam_y))
                    sx_h = (int(snap.head[0] - cam_x), int(snap.head[1] - cam_y))
                    if idx > 0:
                        prev = snapshots[idx - 1]
                        pygame.draw.line(
                            trail_surf,
                            (*snap.color, t_a),
                            (int(prev.pelvis[0] - cam_x), int(prev.pelvis[1] - cam_y)),
                            sx_p,
                            max(2, int(7 * h)),
                        )
                    pygame.draw.circle(
                        trail_surf,
                        (*snap.color, t_a // 2),
                        sx_h,
                        max(3, int(skel.head_radius * 0.42)),
                    )
                target_surface.blit(trail_surf, (0, 0))
        trail_buffer.push(key, skel)

    min_x, min_y, max_x, max_y = skel.bbox(pad=96.0 * max(1.0, h))
    ox = min_x
    oy = min_y
    bw = max(64, int(math.ceil(max_x - min_x)))
    bh = max(64, int(math.ceil(max_y - min_y)))

    cairo_surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, bw, bh)
    ctx = cairo.Context(cairo_surf)
    ctx.set_antialias(cairo.ANTIALIAS_DEFAULT)

    def local(pt: Vec2) -> Vec2:
        return (pt[0] - ox, pt[1] - oy)

    r_limb = skel.limb_radius
    far_mul = 0.68
    near_mul = 1.0
    far_fill = _rgba_f(spec.primary_color, alpha, far_mul)
    far_rim = _rgba_f(spec.outline_color if spec.is_assembly else spec.secondary_color, alpha * 0.78, far_mul)
    near_fill = _rgba_f(spec.primary_color, alpha, near_mul)
    near_rim = _rgba_f(spec.outline_color if spec.is_assembly else spec.secondary_color, alpha * 0.95, 1.1)
    glow_rgba = _rgba_f(spec.glow_color, alpha * 0.25)

    # 1. Cape behind everything
    _draw_cape(ctx, skel, ox, oy, alpha)

    # 2. Smear effects behind/around limbs
    _draw_smear(ctx, skel, ox, oy, alpha)

    # 3. Far leg & arm
    _draw_tapered_segment(ctx, local(skel.l_hip), local(skel.l_knee), r_limb * 1.16, r_limb * 0.92, far_fill, far_rim)
    _draw_tapered_segment(ctx, local(skel.l_knee), local(skel.l_foot), r_limb * 0.92, r_limb * 0.72, far_fill, far_rim)
    _draw_boot(ctx, local(skel.l_knee), local(skel.l_foot), spec, skel.facing, h, alpha, is_front=False, booster_intensity=skel.pose.booster_intensity)

    _draw_tapered_segment(ctx, local(skel.l_shoulder), local(skel.l_elbow), r_limb * 0.95, r_limb * 0.78, far_fill, far_rim)
    _draw_tapered_segment(ctx, local(skel.l_elbow), local(skel.l_hand), r_limb * 0.78, r_limb * 0.65, far_fill, far_rim)
    _draw_hand(ctx, local(skel.l_elbow), local(skel.l_hand), spec, h, alpha, is_front=False)

    # 4. Torso
    _draw_torso(ctx, skel, ox, oy, alpha)

    # 5. Near leg
    _draw_tapered_segment(ctx, local(skel.r_hip), local(skel.r_knee), r_limb * 1.20, r_limb * 0.95, near_fill, near_rim, glow_rgba)
    _draw_tapered_segment(ctx, local(skel.r_knee), local(skel.r_foot), r_limb * 0.95, r_limb * 0.74, near_fill, near_rim, glow_rgba)
    _draw_boot(ctx, local(skel.r_knee), local(skel.r_foot), spec, skel.facing, h, alpha, is_front=True, booster_intensity=skel.pose.booster_intensity)

    # 6. Head & expressive face
    _draw_head_and_face(ctx, skel, ox, oy, alpha)

    # 7. Near arm
    _draw_tapered_segment(ctx, local(skel.r_shoulder), local(skel.r_elbow), r_limb * 0.98, r_limb * 0.80, near_fill, near_rim, glow_rgba)
    _draw_tapered_segment(ctx, local(skel.r_elbow), local(skel.r_hand), r_limb * 0.80, r_limb * 0.68, near_fill, near_rim, glow_rgba)
    _draw_hand(ctx, local(skel.r_elbow), local(skel.r_hand), spec, h, alpha, is_front=True)

    # 8. Electric aura for JS
    _draw_electric_aura(ctx, skel, ox, oy, alpha, time_s)

    # 9. Fallback vector weapon/shield if SVG cache hasn't provided one
    svg_weapon = _try_get_svg(spec.weapon_name, int(74 * h), int(74 * h)) if draw_weapon and spec.weapon_name and spec.weapon_name not in ("go_boots", "cpp_gauntlet") else None
    svg_shield = _try_get_svg(spec.offhand_name, int(68 * h), int(68 * h)) if draw_weapon and spec.offhand_name == "rust_shield" and skel.pose.shield_active else None
    if svg_weapon is None and svg_shield is None and draw_weapon:
        _draw_fallback_weapon(ctx, skel, ox, oy, alpha)

    # Blit Cairo premultiplied ARGB buffer to Pygame surface
    pg_char = pygame.image.frombuffer(cairo_surf.get_data(), (bw, bh), "BGRA")
    dest_x = int(ox - cam_x)
    dest_y = int(oy - cam_y)
    target_surface.blit(pg_char, (dest_x, dest_y), special_flags=pygame.BLEND_PREMULTIPLIED)

    # Composite SVG chest emblem & SVG weapons if @assets svg_cache is present
    if draw_emblem and spec.emblem_name:
        emb_size = int(26 * skel.emblem_anchor.scale)
        svg_emb = _try_get_svg(spec.emblem_name, emb_size, emb_size)
        if svg_emb is not None:
            _blit_rotated_svg(target_surface, svg_emb, skel.emblem_anchor, cam_x, cam_y)

    if draw_weapon:
        if svg_shield is not None:
            _blit_rotated_svg(target_surface, svg_shield, skel.offhand_anchor, cam_x, cam_y, flip_x=(skel.facing < 0))
        if svg_weapon is not None and skel.pose.weapon_active:
            if spec.weapon_name == "python_drone":
                # Hover Python's helper drone just above shoulder
                drone_anchor = AnchorTransform(
                    x=skel.head[0] - skel.facing * 42 * h,
                    y=skel.head[1] - 24 * h + math.sin(time_s * 5.0) * 6 * h,
                    angle_deg=math.sin(time_s * 3.0) * 6.0,
                    scale=h,
                )
                _blit_rotated_svg(target_surface, svg_weapon, drone_anchor, cam_x, cam_y)
            else:
                _blit_rotated_svg(target_surface, svg_weapon, skel.weapon_anchor, cam_x, cam_y, flip_x=(skel.facing < 0))

    return pygame.Rect(dest_x, dest_y, bw, bh)
