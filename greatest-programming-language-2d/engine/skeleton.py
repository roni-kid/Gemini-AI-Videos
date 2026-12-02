"""Hierarchical 2D stickfigure skeleton rig and forward-kinematics solver."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from engine.config import CharacterSpec, get_character_spec

Vec2 = Tuple[float, float]


@dataclass
class AnchorTransform:
    """World-space position, rotation (degrees), and uniform scale for attached props."""

    x: float
    y: float
    angle_deg: float = 0.0
    scale: float = 1.0


@dataclass
class PoseState:
    """Joint-angle pose representation in character-local space (facing right = +1).

    Angles are in degrees relative to natural downward/upward reference axes:
    - Spine/torso/neck/head tilt: 0 = upright, positive = lean forward (+X).
    - Limbs (upper arm, forearm, thigh, shin): 0 = straight down (+Y),
      positive = swing forward (+X), negative = swing backward (-X).
    - Hands/feet: local offset relative to parent forearm/shin.
    """

    pelvis_offset_x: float = 0.0
    pelvis_offset_y: float = 0.0  # Negative raises body (jump), positive lowers (crouch)
    torso_angle: float = 0.0
    chest_twist: float = 0.0
    neck_angle: float = 0.0
    head_angle: float = 0.0

    # Right side (near side when facing right)
    r_shoulder_angle: float = 12.0
    r_elbow_angle: float = 28.0
    r_hand_angle: float = 0.0
    r_hip_angle: float = 8.0
    r_knee_angle: float = -4.0
    r_foot_angle: float = 0.0

    # Left side (far side when facing right)
    l_shoulder_angle: float = -10.0
    l_elbow_angle: float = 22.0
    l_hand_angle: float = 0.0
    l_hip_angle: float = -8.0
    l_knee_angle: float = -6.0
    l_foot_angle: float = 0.0

    # Squash & stretch (applied around pelvis/ground pivot)
    squash_x: float = 1.0
    squash_y: float = 1.0

    # Facial & expressive parameters
    eye_expr: str = "normal"  # normal, determined, angry, shocked, smug, happy, wink, stoic, elder
    brow_angle: float = 0.0
    brow_lift: float = 0.0
    mouth_shape: str = "neutral"  # neutral, smile, open, wide, o, grit, smirk
    mouth_open: float = 0.0

    # VFX / action metadata
    smear_limbs: Tuple[str, ...] = ()
    weapon_angle_offset: float = 0.0
    weapon_active: bool = True
    shield_active: bool = True
    cape_flutter: float = 0.0
    booster_intensity: float = 0.0


@dataclass
class SolvedSkeleton:
    """World-space solved stickfigure joints and attachment anchors."""

    spec: CharacterSpec
    world_x: float
    world_y: float
    facing: int
    scale: float
    pose: PoseState

    # Core joints
    pelvis: Vec2
    torso: Vec2
    neck: Vec2
    head: Vec2
    head_radius: float

    # Arms (left = far, right = near when facing=+1)
    l_shoulder: Vec2
    l_elbow: Vec2
    l_hand: Vec2
    r_shoulder: Vec2
    r_elbow: Vec2
    r_hand: Vec2

    # Legs
    l_hip: Vec2
    l_knee: Vec2
    l_foot: Vec2
    r_hip: Vec2
    r_knee: Vec2
    r_foot: Vec2

    # Anchors
    emblem_anchor: AnchorTransform
    weapon_anchor: AnchorTransform
    offhand_anchor: AnchorTransform
    cape_anchors: List[Vec2] = field(default_factory=list)
    trail_anchors: Dict[str, Vec2] = field(default_factory=dict)

    # Limb radii (at base scale) for tapered rendering
    torso_width: float = 14.0
    limb_radius: float = 6.5

    def bbox(self, pad: float = 95.0) -> Tuple[float, float, float, float]:
        """Return (min_x, min_y, max_x, max_y) covering all joints + padding."""
        pts = [
            self.pelvis,
            self.torso,
            self.neck,
            self.head,
            self.l_shoulder,
            self.l_elbow,
            self.l_hand,
            self.r_shoulder,
            self.r_elbow,
            self.r_hand,
            self.l_hip,
            self.l_knee,
            self.l_foot,
            self.r_hip,
            self.r_knee,
            self.r_foot,
            *self.cape_anchors,
        ]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return (
            min(xs) - self.head_radius - pad,
            min(ys) - self.head_radius - pad,
            max(xs) + self.head_radius + pad,
            max(ys) + self.head_radius + pad,
        )


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_in_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def ease_out_back(t: float) -> float:
    t = max(0.0, min(1.0, t))
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def lerp_pose(a: PoseState, b: PoseState, t: float, smooth: bool = True) -> PoseState:
    """Smoothly interpolate between two PoseStates."""
    u = ease_in_out(t) if smooth else max(0.0, min(1.0, t))
    return PoseState(
        pelvis_offset_x=_lerp(a.pelvis_offset_x, b.pelvis_offset_x, u),
        pelvis_offset_y=_lerp(a.pelvis_offset_y, b.pelvis_offset_y, u),
        torso_angle=_lerp(a.torso_angle, b.torso_angle, u),
        chest_twist=_lerp(a.chest_twist, b.chest_twist, u),
        neck_angle=_lerp(a.neck_angle, b.neck_angle, u),
        head_angle=_lerp(a.head_angle, b.head_angle, u),
        r_shoulder_angle=_lerp(a.r_shoulder_angle, b.r_shoulder_angle, u),
        r_elbow_angle=_lerp(a.r_elbow_angle, b.r_elbow_angle, u),
        r_hand_angle=_lerp(a.r_hand_angle, b.r_hand_angle, u),
        r_hip_angle=_lerp(a.r_hip_angle, b.r_hip_angle, u),
        r_knee_angle=_lerp(a.r_knee_angle, b.r_knee_angle, u),
        r_foot_angle=_lerp(a.r_foot_angle, b.r_foot_angle, u),
        l_shoulder_angle=_lerp(a.l_shoulder_angle, b.l_shoulder_angle, u),
        l_elbow_angle=_lerp(a.l_elbow_angle, b.l_elbow_angle, u),
        l_hand_angle=_lerp(a.l_hand_angle, b.l_hand_angle, u),
        l_hip_angle=_lerp(a.l_hip_angle, b.l_hip_angle, u),
        l_knee_angle=_lerp(a.l_knee_angle, b.l_knee_angle, u),
        l_foot_angle=_lerp(a.l_foot_angle, b.l_foot_angle, u),
        squash_x=_lerp(a.squash_x, b.squash_x, u),
        squash_y=_lerp(a.squash_y, b.squash_y, u),
        eye_expr=b.eye_expr if u >= 0.5 else a.eye_expr,
        brow_angle=_lerp(a.brow_angle, b.brow_angle, u),
        brow_lift=_lerp(a.brow_lift, b.brow_lift, u),
        mouth_shape=b.mouth_shape if u >= 0.5 else a.mouth_shape,
        mouth_open=_lerp(a.mouth_open, b.mouth_open, u),
        smear_limbs=b.smear_limbs if u >= 0.45 else a.smear_limbs,
        weapon_angle_offset=_lerp(a.weapon_angle_offset, b.weapon_angle_offset, u),
        weapon_active=b.weapon_active if u >= 0.5 else a.weapon_active,
        shield_active=b.shield_active if u >= 0.5 else a.shield_active,
        cape_flutter=_lerp(a.cape_flutter, b.cape_flutter, u),
        booster_intensity=_lerp(a.booster_intensity, b.booster_intensity, u),
    )


def _step_up(origin: Vec2, angle_deg: float, length: float, facing: int, sx: float, sy: float) -> Vec2:
    rad = math.radians(angle_deg)
    dx = math.sin(rad) * length * facing * sx
    dy = -math.cos(rad) * length * sy
    return (origin[0] + dx, origin[1] + dy)


def _step_down(origin: Vec2, angle_deg: float, length: float, facing: int, sx: float, sy: float) -> Vec2:
    rad = math.radians(angle_deg)
    dx = math.sin(rad) * length * facing * sx
    dy = math.cos(rad) * length * sy
    return (origin[0] + dx, origin[1] + dy)


def solve_skeleton(
    char_id: str | CharacterSpec,
    pose: PoseState,
    world_x: float,
    world_y: float,
    facing: int = 1,
    scale: float = 1.0,
    time_s: float = 0.0,
) -> SolvedSkeleton:
    """Solve hierarchical 2D joint world positions from a PoseState.

    (world_x, world_y) is the ground contact center beneath the character's feet
    in default standing posture (height ~220px at scale=1.0).
    """
    spec = char_id if isinstance(char_id, CharacterSpec) else get_character_spec(char_id)
    facing = 1 if facing >= 0 else -1

    h = scale * spec.height_scale
    sx = h * pose.squash_x
    sy = h * pose.squash_y

    # Base stickman proportions (~220px tall at scale=1.0, bold Alan Becker scale)
    thigh_len = 46.0
    shin_len = 46.0
    torso_len = 56.0
    neck_len = 13.0
    head_radius = 25.5 * spec.head_scale * h
    upper_arm_len = 37.0
    forearm_len = 35.0
    shoulder_spread = 16.0 * spec.shoulder_width_scale
    hip_spread = 9.0 * spec.torso_width_scale

    # Standing pelvis height above ground = thigh + shin (~92px)
    pelvis_base_y = world_y - (thigh_len + shin_len) * sy
    pelvis = (
        world_x + pose.pelvis_offset_x * facing * sx,
        pelvis_base_y + pose.pelvis_offset_y * sy,
    )

    torso_ang = pose.torso_angle + spec.hunch_angle
    # Torso midpoint & upper chest
    torso = _step_up(pelvis, torso_ang * 0.8, torso_len * 0.52, facing, sx, sy)
    chest_top = _step_up(pelvis, torso_ang, torso_len, facing, sx, sy)
    neck = _step_up(chest_top, torso_ang + pose.neck_angle, neck_len, facing, sx, sy)
    head = _step_up(neck, torso_ang + pose.neck_angle + pose.head_angle, head_radius * 0.92, facing, sx, sy)

    # Shoulders offset slightly along perpendicular to torso + chest_twist
    t_rad = math.radians(torso_ang)
    perp_x = math.cos(t_rad) * facing * sx
    perp_y = math.sin(t_rad) * sy
    twist_factor = math.cos(math.radians(pose.chest_twist))

    r_shoulder = (
        chest_top[0] + perp_x * shoulder_spread * 0.55 * twist_factor,
        chest_top[1] + perp_y * shoulder_spread * 0.45 + 2.0 * sy,
    )
    l_shoulder = (
        chest_top[0] - perp_x * shoulder_spread * 0.55 * twist_factor,
        chest_top[1] - perp_y * shoulder_spread * 0.45 + 2.0 * sy,
    )

    # Right arm chain
    r_upper_ang = pose.r_shoulder_angle + torso_ang * 0.35
    r_fore_ang = r_upper_ang + pose.r_elbow_angle
    r_elbow = _step_down(r_shoulder, r_upper_ang, upper_arm_len, facing, sx, sy)
    r_hand = _step_down(r_elbow, r_fore_ang, forearm_len, facing, sx, sy)

    # Left arm chain
    l_upper_ang = pose.l_shoulder_angle + torso_ang * 0.35
    l_fore_ang = l_upper_ang + pose.l_elbow_angle
    l_elbow = _step_down(l_shoulder, l_upper_ang, upper_arm_len, facing, sx, sy)
    l_hand = _step_down(l_elbow, l_fore_ang, forearm_len, facing, sx, sy)

    # Hips & legs
    r_hip = (pelvis[0] + facing * hip_spread * 0.45 * sx, pelvis[1] + 2.0 * sy)
    l_hip = (pelvis[0] - facing * hip_spread * 0.45 * sx, pelvis[1] + 2.0 * sy)

    r_thigh_ang = pose.r_hip_angle
    r_shin_ang = r_thigh_ang + pose.r_knee_angle
    r_knee = _step_down(r_hip, r_thigh_ang, thigh_len, facing, sx, sy)
    r_foot = _step_down(r_knee, r_shin_ang, shin_len, facing, sx, sy)

    l_thigh_ang = pose.l_hip_angle
    l_shin_ang = l_thigh_ang + pose.l_knee_angle
    l_knee = _step_down(l_hip, l_thigh_ang, thigh_len, facing, sx, sy)
    l_foot = _step_down(l_knee, l_shin_ang, shin_len, facing, sx, sy)

    # Emblem anchor (upper-mid chest)
    emblem_pos = _step_up(pelvis, torso_ang, torso_len * 0.64, facing, sx, sy)
    emblem_anchor = AnchorTransform(
        x=emblem_pos[0],
        y=emblem_pos[1],
        angle_deg=torso_ang * facing,
        scale=h * (1.12 if spec.torso_width_scale > 1.2 else 1.0),
    )

    # Weapon anchor (right hand by default)
    weapon_ang = (r_fore_ang + pose.r_hand_angle + pose.weapon_angle_offset) * facing
    weapon_anchor = AnchorTransform(
        x=r_hand[0],
        y=r_hand[1],
        angle_deg=weapon_ang,
        scale=h,
    )

    # Offhand anchor (left hand / forearm for shield or dual gauntlet)
    offhand_x = l_hand[0] * 0.72 + l_elbow[0] * 0.28
    offhand_y = l_hand[1] * 0.72 + l_elbow[1] * 0.28
    offhand_anchor = AnchorTransform(
        x=offhand_x,
        y=offhand_y,
        angle_deg=(l_fore_ang + pose.l_hand_angle) * facing,
        scale=h,
    )

    # Cape / energy scarf trailing anchors from neck/upper back
    flutter = pose.cape_flutter
    wave1 = math.sin(time_s * 10.0 + world_x * 0.02) * (6.0 + flutter * 12.0) * h
    wave2 = math.cos(time_s * 12.5 + world_x * 0.02) * (9.0 + flutter * 18.0) * h
    cape_root = (chest_top[0] - facing * 5.0 * sx, chest_top[1] + 2.0 * sy)
    cape_mid = (
        cape_root[0] - facing * (22.0 + flutter * 24.0) * sx,
        cape_root[1] + 22.0 * sy + wave1,
    )
    cape_tip = (
        cape_mid[0] - facing * (26.0 + flutter * 32.0) * sx,
        cape_mid[1] + 28.0 * sy + wave2,
    )
    cape_anchors = [cape_root, cape_mid, cape_tip]

    trail_anchors = {
        "head": head,
        "torso": torso,
        "r_hand": r_hand,
        "l_hand": l_hand,
        "r_foot": r_foot,
        "l_foot": l_foot,
        "cape_tip": cape_tip,
    }

    return SolvedSkeleton(
        spec=spec,
        world_x=world_x,
        world_y=world_y,
        facing=facing,
        scale=scale,
        pose=pose,
        pelvis=pelvis,
        torso=torso,
        neck=neck,
        head=head,
        head_radius=head_radius,
        l_shoulder=l_shoulder,
        l_elbow=l_elbow,
        l_hand=l_hand,
        r_shoulder=r_shoulder,
        r_elbow=r_elbow,
        r_hand=r_hand,
        l_hip=l_hip,
        l_knee=l_knee,
        l_foot=l_foot,
        r_hip=r_hip,
        r_knee=r_knee,
        r_foot=r_foot,
        emblem_anchor=emblem_anchor,
        weapon_anchor=weapon_anchor,
        offhand_anchor=offhand_anchor,
        cape_anchors=cape_anchors,
        trail_anchors=trail_anchors,
        torso_width=13.5 * spec.torso_width_scale * h,
        limb_radius=6.8 * spec.limb_thickness_scale * h,
    )
