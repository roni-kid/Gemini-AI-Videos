"""Reusable keyframe/procedural stickman animations with anticipation, squash-stretch, and follow-through."""

from __future__ import annotations

import math
from typing import Callable, Dict

from engine.config import normalize_character_id
from engine.skeleton import PoseState, ease_in_out, ease_out_back, lerp_pose

ANIMATION_NAMES = (
    "idle",
    "walk",
    "run",
    "jump",
    "fall",
    "punch",
    "kick",
    "block",
    "dodge",
    "land",
    "celebrate",
    "talk",
    "sword_slash",
    "shield_bash",
    "portal_step",
    "crash",
    "sprint_boost",
)


def _clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def _pose_idle(phase: float, char_id: str, intensity: float) -> PoseState:
    breath = math.sin(phase * math.tau)
    bob = breath * 2.4 * intensity
    sway = math.sin(phase * math.tau * 0.5) * 2.0 * intensity

    # Character-specific idle attitudes
    if char_id == "cpp":
        return PoseState(
            pelvis_offset_y=2.5 + bob,
            torso_angle=5.0 + sway * 0.4,
            head_angle=-3.0,
            r_shoulder_angle=22.0 + breath * 2.5,
            r_elbow_angle=44.0,
            l_shoulder_angle=-18.0 - breath * 2.0,
            l_elbow_angle=48.0,
            r_hip_angle=15.0,
            r_knee_angle=-10.0,
            l_hip_angle=-14.0,
            l_knee_angle=-10.0,
            squash_x=1.02 - breath * 0.015,
            squash_y=0.98 + breath * 0.015,
            eye_expr="determined",
            brow_angle=-10.0,
            mouth_shape="grit",
        )
    if char_id == "c":
        return PoseState(
            pelvis_offset_y=4.0 + bob * 0.7,
            torso_angle=6.0 + sway * 0.3,
            neck_angle=-6.0,
            head_angle=-8.0 + breath * 1.5,
            r_shoulder_angle=28.0 + breath * 1.5,
            r_elbow_angle=54.0,  # Holding ancient staff planted forward
            l_shoulder_angle=-14.0,
            l_elbow_angle=24.0,
            r_hip_angle=10.0,
            r_knee_angle=-12.0,
            l_hip_angle=-8.0,
            l_knee_angle=-10.0,
            eye_expr="elder",
            brow_angle=-4.0,
            mouth_shape="neutral",
            weapon_angle_offset=-72.0,
        )
    if char_id == "rust":
        return PoseState(
            pelvis_offset_y=2.0 + bob * 0.8,
            torso_angle=2.0,
            r_shoulder_angle=14.0,
            r_elbow_angle=28.0,
            l_shoulder_angle=24.0,
            l_elbow_angle=58.0,  # Shield braced at ready
            r_hip_angle=12.0,
            r_knee_angle=-8.0,
            l_hip_angle=-12.0,
            l_knee_angle=-8.0,
            eye_expr="stoic",
            brow_angle=-6.0,
            mouth_shape="neutral",
        )
    if char_id == "javascript":
        jitter = math.sin(phase * math.tau * 3.0) * 3.0 * intensity
        return PoseState(
            pelvis_offset_y=bob * 1.4,
            torso_angle=-2.0 + sway,
            head_angle=jitter,
            r_shoulder_angle=28.0 + jitter * 2.0,
            r_elbow_angle=35.0,
            l_shoulder_angle=-26.0 - jitter * 1.5,
            l_elbow_angle=32.0,
            r_hip_angle=12.0,
            r_knee_angle=-8.0,
            l_hip_angle=-10.0,
            l_knee_angle=-8.0,
            eye_expr="smug",
            mouth_shape="smirk",
            cape_flutter=0.25,
        )
    if char_id == "assembly":
        return PoseState(
            pelvis_offset_y=bob * 0.4,
            torso_angle=0.0,
            head_angle=-2.0,
            r_shoulder_angle=8.0,
            r_elbow_angle=10.0,
            l_shoulder_angle=-8.0,
            l_elbow_angle=10.0,
            r_hip_angle=6.0,
            r_knee_angle=-2.0,
            l_hip_angle=-6.0,
            l_knee_angle=-2.0,
            eye_expr="stoic",
            brow_angle=-8.0,
            mouth_shape="neutral",
        )
    # Default sleek hero idle (Python, Java, C#, Go)
    return PoseState(
        pelvis_offset_y=bob,
        torso_angle=3.0 + sway * 0.4,
        head_angle=-2.0,
        r_shoulder_angle=15.0 + breath * 2.0,
        r_elbow_angle=32.0,
        l_shoulder_angle=-12.0 - breath * 2.0,
        l_elbow_angle=26.0,
        r_hip_angle=11.0,
        r_knee_angle=-6.0,
        l_hip_angle=-9.0,
        l_knee_angle=-6.0,
        squash_x=1.01 - breath * 0.01,
        squash_y=0.99 + breath * 0.01,
        eye_expr="normal" if char_id != "csharp" else "smug",
        cape_flutter=0.15,
    )


def _pose_walk(phase: float, char_id: str, intensity: float) -> PoseState:
    cyc = phase * math.tau
    s = math.sin(cyc)
    c = math.cos(cyc)
    bounce = -abs(c) * 4.5 * intensity
    stride = 26.0 * intensity

    r_hip = s * stride
    l_hip = -s * stride
    r_knee = -max(0.0, -c) * 34.0 - 6.0
    l_knee = -max(0.0, c) * 34.0 - 6.0

    return PoseState(
        pelvis_offset_y=bounce,
        torso_angle=7.0,
        head_angle=-4.0,
        r_shoulder_angle=-s * 24.0,
        r_elbow_angle=28.0 + max(0.0, -s) * 14.0,
        l_shoulder_angle=s * 24.0,
        l_elbow_angle=28.0 + max(0.0, s) * 14.0,
        r_hip_angle=r_hip,
        r_knee_angle=r_knee,
        l_hip_angle=l_hip,
        l_knee_angle=l_knee,
        squash_y=1.0 + abs(s) * 0.03,
        squash_x=1.0 - abs(s) * 0.02,
        eye_expr="elder" if char_id == "c" else "normal",
        cape_flutter=0.35,
    )


def _pose_run(phase: float, char_id: str, intensity: float) -> PoseState:
    cyc = phase * math.tau
    s = math.sin(cyc)
    c = math.cos(cyc)
    lean = 22.0 if char_id != "go" else 29.0
    stride = 52.0 * intensity
    bounce = -abs(c) * 11.0 * intensity

    r_hip = s * stride + 6.0
    l_hip = -s * stride + 6.0
    r_knee = -max(0.0, -s * 0.5 - c * 0.8) * 68.0 - 10.0
    l_knee = -max(0.0, s * 0.5 + c * 0.8) * 68.0 - 10.0

    arm_swing = 56.0 * intensity
    return PoseState(
        pelvis_offset_y=bounce + 5.0,
        torso_angle=lean,
        neck_angle=-6.0,
        head_angle=-lean * 0.55,
        r_shoulder_angle=-s * arm_swing - 6.0,
        r_elbow_angle=64.0 + max(0.0, -s) * 20.0,
        l_shoulder_angle=s * arm_swing - 6.0,
        l_elbow_angle=64.0 + max(0.0, s) * 20.0,
        r_hip_angle=r_hip,
        r_knee_angle=r_knee,
        l_hip_angle=l_hip,
        l_knee_angle=l_knee,
        squash_x=0.96 + abs(c) * 0.04,
        squash_y=1.05 - abs(c) * 0.04,
        eye_expr="determined",
        brow_angle=-10.0,
        cape_flutter=0.85,
        booster_intensity=0.85 if char_id == "go" else 0.0,
        smear_limbs=("r_foot", "l_foot") if abs(s) > 0.88 and intensity >= 1.0 else (),
    )


def _pose_sprint_boost(phase: float, char_id: str, intensity: float) -> PoseState:
    base = _pose_run(phase, char_id, intensity * 1.05)
    base.torso_angle = 30.0
    base.head_angle = -18.0
    base.pelvis_offset_y = min(8.0, base.pelvis_offset_y)
    base.r_shoulder_angle = -54.0 + math.sin(phase * math.tau) * 14.0
    base.l_shoulder_angle = -42.0 - math.sin(phase * math.tau) * 14.0
    base.r_elbow_angle = 20.0
    base.l_elbow_angle = 20.0
    base.squash_x = 1.05
    base.squash_y = 0.96
    base.cape_flutter = 1.25
    base.booster_intensity = 1.0
    base.smear_limbs = ("r_foot", "l_foot", "r_arm", "l_arm")
    return base


def _pose_jump(phase: float, char_id: str, intensity: float) -> PoseState:
    t = _clamp01(phase)
    # 0.0-0.25: anticipation crouch; 0.25-0.65: explosive stretch launch; 0.65-1.0: mid-air tuck
    if t < 0.25:
        u = ease_in_out(t / 0.25)
        return PoseState(
            pelvis_offset_y=26.0 * u,
            torso_angle=18.0 * u,
            head_angle=-8.0 * u,
            r_shoulder_angle=-32.0 * u,
            r_elbow_angle=45.0,
            l_shoulder_angle=-28.0 * u,
            l_elbow_angle=45.0,
            r_hip_angle=38.0 * u,
            r_knee_angle=-68.0 * u,
            l_hip_angle=26.0 * u,
            l_knee_angle=-58.0 * u,
            squash_x=1.0 + 0.16 * u,
            squash_y=1.0 - 0.16 * u,
            eye_expr="determined",
            brow_angle=-12.0,
        )
    if t < 0.65:
        u = ease_out_back((t - 0.25) / 0.40)
        return PoseState(
            pelvis_offset_y=-14.0 * u,
            torso_angle=10.0 - 14.0 * u,
            head_angle=-5.0,
            r_shoulder_angle=135.0 * min(1.0, u),
            r_elbow_angle=16.0,
            l_shoulder_angle=-42.0 * min(1.0, u),
            l_elbow_angle=35.0,
            r_hip_angle=28.0,
            r_knee_angle=-46.0,
            l_hip_angle=-18.0,
            l_knee_angle=-22.0,
            squash_x=0.88,
            squash_y=1.15,
            eye_expr="determined",
            cape_flutter=0.9,
            booster_intensity=0.9 if char_id == "go" else 0.0,
        )
    u = ease_in_out((t - 0.65) / 0.35)
    return PoseState(
        pelvis_offset_y=-10.0,
        torso_angle=12.0 * u,
        r_shoulder_angle=110.0 - 50.0 * u,
        r_elbow_angle=38.0,
        l_shoulder_angle=-35.0,
        l_elbow_angle=45.0,
        r_hip_angle=42.0,
        r_knee_angle=-74.0,
        l_hip_angle=14.0,
        l_knee_angle=-56.0,
        squash_x=0.96,
        squash_y=1.05,
        eye_expr="determined",
        cape_flutter=1.0,
    )


def _pose_fall(phase: float, char_id: str, intensity: float) -> PoseState:
    flail = math.sin(phase * math.tau * 2.0) * 14.0 * intensity
    return PoseState(
        pelvis_offset_y=-6.0,
        torso_angle=-10.0,
        head_angle=8.0,
        r_shoulder_angle=128.0 + flail,
        r_elbow_angle=22.0,
        l_shoulder_angle=-118.0 - flail,
        l_elbow_angle=26.0,
        r_hip_angle=24.0 + flail * 0.5,
        r_knee_angle=-42.0,
        l_hip_angle=-16.0 - flail * 0.5,
        l_knee_angle=-32.0,
        squash_x=0.93,
        squash_y=1.08,
        eye_expr="shocked" if char_id == "javascript" else "determined",
        mouth_shape="o" if char_id == "javascript" else "neutral",
        mouth_open=0.5 if char_id == "javascript" else 0.0,
        cape_flutter=1.3,
    )


def _pose_land(phase: float, char_id: str, intensity: float) -> PoseState:
    t = _clamp01(phase)
    # 0.0-0.35: compression impact; 0.35-1.0: spring back to ready stance
    if t < 0.35:
        u = ease_in_out(t / 0.35)
        crouch = 34.0 * u * intensity
        return PoseState(
            pelvis_offset_y=crouch,
            torso_angle=24.0 * u,
            head_angle=-10.0 * u,
            r_shoulder_angle=-28.0 * u,
            r_elbow_angle=55.0,
            l_shoulder_angle=34.0 * u,
            l_elbow_angle=52.0,
            r_hip_angle=44.0 * u,
            r_knee_angle=-82.0 * u,
            l_hip_angle=-16.0 * u,
            l_knee_angle=-64.0 * u,
            squash_x=1.0 + 0.22 * u,
            squash_y=1.0 - 0.20 * u,
            eye_expr="determined",
            brow_angle=-12.0,
            mouth_shape="grit",
        )
    u = ease_out_back((t - 0.35) / 0.65)
    compressed = PoseState(
        pelvis_offset_y=34.0 * intensity,
        torso_angle=24.0,
        head_angle=-10.0,
        r_shoulder_angle=-28.0,
        r_elbow_angle=55.0,
        l_shoulder_angle=34.0,
        l_elbow_angle=52.0,
        r_hip_angle=44.0,
        r_knee_angle=-82.0,
        l_hip_angle=-16.0,
        l_knee_angle=-64.0,
        squash_x=1.22,
        squash_y=0.80,
        eye_expr="determined",
    )
    return lerp_pose(compressed, _pose_idle(0.0, char_id, intensity), u, smooth=False)


def _pose_punch(phase: float, char_id: str, intensity: float) -> PoseState:
    t = _clamp01(phase)
    # 0.0-0.25: wind-up anticipation; 0.25-0.52: explosive strike + smear; 0.52-1.0: follow-through
    windup = PoseState(
        pelvis_offset_y=8.0,
        torso_angle=-14.0,
        chest_twist=-32.0,
        head_angle=8.0,
        r_shoulder_angle=-52.0,
        r_elbow_angle=92.0,
        l_shoulder_angle=64.0,
        l_elbow_angle=36.0,
        r_hip_angle=-24.0,
        r_knee_angle=-18.0,
        l_hip_angle=28.0,
        l_knee_angle=-28.0,
        squash_x=0.94,
        squash_y=1.06,
        eye_expr="angry",
        brow_angle=-16.0,
        mouth_shape="grit",
    )
    strike = PoseState(
        pelvis_offset_x=14.0 * intensity,
        pelvis_offset_y=6.0,
        torso_angle=28.0,
        chest_twist=24.0,
        head_angle=-14.0,
        r_shoulder_angle=88.0,
        r_elbow_angle=4.0,
        l_shoulder_angle=-44.0,
        l_elbow_angle=68.0,
        r_hip_angle=-34.0,
        r_knee_angle=-10.0,
        l_hip_angle=44.0,
        l_knee_angle=-48.0,
        squash_x=1.12,
        squash_y=0.92,
        eye_expr="angry",
        brow_angle=-18.0,
        mouth_shape="wide",
        mouth_open=0.65,
        smear_limbs=("r_arm",),
        cape_flutter=1.0,
    )
    if t < 0.25:
        return lerp_pose(_pose_idle(0.0, char_id, intensity), windup, t / 0.25)
    if t < 0.52:
        u = min(1.0, (t - 0.25) / 0.16)
        p = lerp_pose(windup, strike, u, smooth=False)
        p.smear_limbs = ("r_arm",) if u > 0.2 else ()
        return p
    return lerp_pose(strike, _pose_idle(0.0, char_id, intensity), (t - 0.52) / 0.48)


def _pose_kick(phase: float, char_id: str, intensity: float) -> PoseState:
    t = _clamp01(phase)
    chamber = PoseState(
        pelvis_offset_y=4.0,
        torso_angle=-12.0,
        r_shoulder_angle=32.0,
        r_elbow_angle=64.0,
        l_shoulder_angle=-36.0,
        l_elbow_angle=52.0,
        r_hip_angle=66.0,
        r_knee_angle=-104.0,
        l_hip_angle=-6.0,
        l_knee_angle=-14.0,
        squash_x=0.95,
        squash_y=1.06,
        eye_expr="determined",
        brow_angle=-14.0,
    )
    snap = PoseState(
        pelvis_offset_x=10.0,
        pelvis_offset_y=-4.0,
        torso_angle=-28.0,
        head_angle=16.0,
        r_shoulder_angle=-48.0,
        r_elbow_angle=44.0,
        l_shoulder_angle=48.0,
        l_elbow_angle=48.0,
        r_hip_angle=106.0,
        r_knee_angle=-4.0,
        l_hip_angle=-12.0,
        l_knee_angle=-8.0,
        squash_x=1.08,
        squash_y=0.94,
        eye_expr="angry",
        brow_angle=-16.0,
        mouth_shape="wide",
        mouth_open=0.5,
        smear_limbs=("r_leg",),
        cape_flutter=0.95,
    )
    if t < 0.26:
        return lerp_pose(_pose_idle(0.0, char_id, intensity), chamber, t / 0.26)
    if t < 0.56:
        u = min(1.0, (t - 0.26) / 0.16)
        p = lerp_pose(chamber, snap, u, smooth=False)
        p.smear_limbs = ("r_leg",) if u > 0.2 else ()
        return p
    return lerp_pose(snap, _pose_idle(0.0, char_id, intensity), (t - 0.56) / 0.44)


def _pose_block(phase: float, char_id: str, intensity: float) -> PoseState:
    brace = math.sin(_clamp01(phase) * math.pi) * 4.0 * intensity
    return PoseState(
        pelvis_offset_y=14.0 + brace,
        torso_angle=10.0,
        head_angle=-4.0,
        r_shoulder_angle=48.0,
        r_elbow_angle=74.0,
        l_shoulder_angle=64.0,
        l_elbow_angle=64.0,
        r_hip_angle=26.0,
        r_knee_angle=-36.0,
        l_hip_angle=-26.0,
        l_knee_angle=-26.0,
        squash_x=1.08,
        squash_y=0.92,
        eye_expr="stoic" if char_id == "rust" else "determined",
        brow_angle=-14.0,
        mouth_shape="grit",
        shield_active=True,
    )


def _pose_dodge(phase: float, char_id: str, intensity: float) -> PoseState:
    t = _clamp01(phase)
    lean_back = math.sin(t * math.pi)
    return PoseState(
        pelvis_offset_x=-18.0 * lean_back * intensity,
        pelvis_offset_y=16.0 * lean_back,
        torso_angle=-38.0 * lean_back,
        head_angle=18.0 * lean_back,
        r_shoulder_angle=52.0 * lean_back,
        r_elbow_angle=48.0,
        l_shoulder_angle=-58.0 * lean_back,
        l_elbow_angle=34.0,
        r_hip_angle=34.0 * lean_back,
        r_knee_angle=-42.0 * lean_back,
        l_hip_angle=-24.0 * lean_back,
        l_knee_angle=-28.0 * lean_back,
        squash_x=1.06,
        squash_y=0.94,
        eye_expr="smug" if char_id in ("javascript", "python", "csharp") else "determined",
        smear_limbs=("torso",) if 0.25 < t < 0.75 else (),
        cape_flutter=1.0,
    )


def _pose_celebrate(phase: float, char_id: str, intensity: float) -> PoseState:
    cyc = phase * math.tau * 2.0
    hop = -abs(math.sin(cyc)) * 16.0 * intensity
    arm_wave = math.sin(cyc) * 18.0
    return PoseState(
        pelvis_offset_y=hop,
        torso_angle=-4.0,
        head_angle=-8.0,
        r_shoulder_angle=152.0 + arm_wave,
        r_elbow_angle=16.0,
        l_shoulder_angle=-148.0 - arm_wave,
        l_elbow_angle=16.0,
        r_hip_angle=16.0,
        r_knee_angle=-18.0 if hop < -6 else -4.0,
        l_hip_angle=-16.0,
        l_knee_angle=-18.0 if hop < -6 else -4.0,
        squash_x=0.95 if hop < -6 else 1.04,
        squash_y=1.06 if hop < -6 else 0.96,
        eye_expr="happy",
        mouth_shape="smile",
        mouth_open=0.55,
        cape_flutter=0.6,
    )


def _pose_talk(phase: float, char_id: str, intensity: float) -> PoseState:
    gesture = math.sin(phase * math.tau * 2.0)
    nod = math.sin(phase * math.tau * 3.0) * 4.0 * intensity
    base = _pose_idle(phase * 0.5, char_id, intensity)
    base.head_angle += nod
    base.r_shoulder_angle = 36.0 + gesture * 16.0 * intensity
    base.r_elbow_angle = 58.0 - gesture * 14.0
    if char_id != "rust":
        base.l_shoulder_angle = -22.0 - gesture * 10.0 * intensity
        base.l_elbow_angle = 44.0
    base.mouth_shape = "open"
    base.mouth_open = 0.45 + 0.35 * abs(gesture)
    return base


def _pose_sword_slash(phase: float, char_id: str, intensity: float) -> PoseState:
    t = _clamp01(phase)
    draw = PoseState(
        pelvis_offset_y=10.0,
        torso_angle=-18.0,
        chest_twist=-30.0,
        r_shoulder_angle=142.0,
        r_elbow_angle=36.0,
        l_shoulder_angle=-36.0,
        l_elbow_angle=44.0,
        r_hip_angle=-22.0,
        r_knee_angle=-24.0,
        l_hip_angle=28.0,
        l_knee_angle=-26.0,
        weapon_angle_offset=-35.0,
        eye_expr="determined",
        brow_angle=-16.0,
    )
    slash_end = PoseState(
        pelvis_offset_x=18.0 * intensity,
        pelvis_offset_y=12.0,
        torso_angle=30.0,
        chest_twist=28.0,
        head_angle=-14.0,
        r_shoulder_angle=22.0,
        r_elbow_angle=10.0,
        l_shoulder_angle=-52.0,
        l_elbow_angle=42.0,
        r_hip_angle=-36.0,
        r_knee_angle=-14.0,
        l_hip_angle=48.0,
        l_knee_angle=-54.0,
        squash_x=1.10,
        squash_y=0.92,
        weapon_angle_offset=42.0,
        smear_limbs=("r_arm", "weapon"),
        eye_expr="angry",
        brow_angle=-18.0,
        mouth_shape="grit",
        cape_flutter=1.2,
    )
    if t < 0.28:
        return lerp_pose(_pose_idle(0.0, char_id, intensity), draw, t / 0.28)
    if t < 0.56:
        u = min(1.0, (t - 0.28) / 0.16)
        p = lerp_pose(draw, slash_end, u, smooth=False)
        p.smear_limbs = ("r_arm", "weapon") if u > 0.15 else ()
        return p
    return lerp_pose(slash_end, _pose_idle(0.0, char_id, intensity), (t - 0.56) / 0.44)


def _pose_shield_bash(phase: float, char_id: str, intensity: float) -> PoseState:
    t = _clamp01(phase)
    tuck = PoseState(
        pelvis_offset_x=-8.0,
        pelvis_offset_y=18.0,
        torso_angle=8.0,
        l_shoulder_angle=44.0,
        l_elbow_angle=76.0,
        r_shoulder_angle=-24.0,
        r_elbow_angle=52.0,
        r_hip_angle=-20.0,
        r_knee_angle=-32.0,
        l_hip_angle=26.0,
        l_knee_angle=-34.0,
        squash_x=1.08,
        squash_y=0.91,
        eye_expr="stoic",
        brow_angle=-14.0,
    )
    bash = PoseState(
        pelvis_offset_x=22.0 * intensity,
        pelvis_offset_y=10.0,
        torso_angle=26.0,
        head_angle=-12.0,
        l_shoulder_angle=84.0,
        l_elbow_angle=18.0,
        r_shoulder_angle=-36.0,
        r_elbow_angle=58.0,
        r_hip_angle=-38.0,
        r_knee_angle=-12.0,
        l_hip_angle=46.0,
        l_knee_angle=-52.0,
        squash_x=1.14,
        squash_y=0.90,
        smear_limbs=("l_arm",),
        eye_expr="angry",
        brow_angle=-16.0,
        mouth_shape="grit",
        shield_active=True,
    )
    if t < 0.28:
        return lerp_pose(_pose_block(0.5, char_id, intensity), tuck, t / 0.28)
    if t < 0.55:
        u = min(1.0, (t - 0.28) / 0.16)
        p = lerp_pose(tuck, bash, u, smooth=False)
        p.smear_limbs = ("l_arm",) if u > 0.2 else ()
        return p
    return lerp_pose(bash, _pose_block(0.5, char_id, intensity), (t - 0.55) / 0.45)


def _pose_portal_step(phase: float, char_id: str, intensity: float) -> PoseState:
    t = _clamp01(phase)
    emerge = PoseState(
        pelvis_offset_x=-10.0,
        pelvis_offset_y=-4.0,
        torso_angle=12.0,
        r_shoulder_angle=34.0,
        r_elbow_angle=32.0,
        l_shoulder_angle=-38.0,
        l_elbow_angle=26.0,
        r_hip_angle=52.0,
        r_knee_angle=-68.0,
        l_hip_angle=-22.0,
        l_knee_angle=-12.0,
        eye_expr="smug",
        mouth_shape="smirk",
        cape_flutter=0.85,
    )
    landed = _pose_idle(0.1, char_id, intensity)
    landed.eye_expr = "smug"
    landed.mouth_shape = "smirk"
    return lerp_pose(emerge, landed, ease_out_back(t), smooth=False)


def _pose_crash(phase: float, char_id: str, intensity: float) -> PoseState:
    t = _clamp01(phase)
    spin = math.sin(t * math.tau * 2.0)
    return PoseState(
        pelvis_offset_y=28.0 * min(1.0, t * 1.4),
        torso_angle=-52.0 + spin * 22.0,
        head_angle=24.0,
        r_shoulder_angle=112.0 + spin * 38.0,
        r_elbow_angle=44.0,
        l_shoulder_angle=-104.0 - spin * 38.0,
        l_elbow_angle=48.0,
        r_hip_angle=46.0 + spin * 18.0,
        r_knee_angle=-54.0,
        l_hip_angle=-34.0 - spin * 18.0,
        l_knee_angle=-42.0,
        squash_x=1.24 if t > 0.6 else 0.94,
        squash_y=0.78 if t > 0.6 else 1.06,
        eye_expr="shocked",
        mouth_shape="wide",
        mouth_open=0.85,
        cape_flutter=1.1,
    )


_POSE_BUILDERS: Dict[str, Callable[[float, str, float], PoseState]] = {
    "idle": _pose_idle,
    "walk": _pose_walk,
    "run": _pose_run,
    "sprint_boost": _pose_sprint_boost,
    "jump": _pose_jump,
    "fall": _pose_fall,
    "land": _pose_land,
    "punch": _pose_punch,
    "kick": _pose_kick,
    "block": _pose_block,
    "dodge": _pose_dodge,
    "celebrate": _pose_celebrate,
    "talk": _pose_talk,
    "sword_slash": _pose_sword_slash,
    "shield_bash": _pose_shield_bash,
    "portal_step": _pose_portal_step,
    "crash": _pose_crash,
}


def get_pose(
    action: str,
    phase: float = 0.0,
    char_id: str = "python",
    intensity: float = 1.0,
) -> PoseState:
    """Return a procedural PoseState for any named animation action and phase [0..1+]."""
    key = action.strip().lower()
    cid = normalize_character_id(char_id)
    builder = _POSE_BUILDERS.get(key)
    if builder is None:
        raise KeyError(f"Unknown pose action: {action!r}. Available: {sorted(_POSE_BUILDERS)}")
    return builder(phase, cid, intensity)
