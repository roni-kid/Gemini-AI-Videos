"""2D Stickman Animation Engine for 'THE GREATEST PROGRAMMING LANGUAGE OF ALL TIME'."""

from engine.backgrounds import THEME_NAMES, BackgroundRenderer
from engine.camera import Camera2D
from engine.character import CharacterTrailBuffer, render_character
from engine.config import (
    ASSETS_DIR,
    AUDIO_DIR,
    CHARACTER_SPECS,
    DOCS_DIR,
    FINAL_RENDER_DIR,
    FPS,
    FRAME_DURATION,
    HEIGHT,
    MAIN_CAST_IDS,
    PREVIEWS_DIR,
    RENDERS_DIR,
    RESOLUTION,
    ROOT_DIR,
    SCENES_RENDER_DIR,
    SVG_DIR,
    WIDTH,
    CharacterSpec,
    get_character_spec,
    normalize_character_id,
)
from engine.hud import (
    draw_countdown,
    draw_intro_badge,
    draw_scoreboard,
    draw_speech_callout,
    draw_subtitle_bar,
    draw_title_overlay,
)
from engine.lipsync import LipSyncEngine, LipSyncSample
from engine.poses import ANIMATION_NAMES, get_pose
from engine.renderer import FFmpegPipeWriter, ensure_pygame_initialized, render_scene, render_scene_parallel
from engine.skeleton import AnchorTransform, PoseState, SolvedSkeleton, ease_in_out, ease_out_back, lerp_pose, solve_skeleton
from engine.vfx import VFXManager, apply_bloom

__all__ = [
    "ANIMATION_NAMES",
    "ASSETS_DIR",
    "AUDIO_DIR",
    "AnchorTransform",
    "BackgroundRenderer",
    "CHARACTER_SPECS",
    "Camera2D",
    "CharacterSpec",
    "CharacterTrailBuffer",
    "DOCS_DIR",
    "FFmpegPipeWriter",
    "FINAL_RENDER_DIR",
    "FPS",
    "FRAME_DURATION",
    "HEIGHT",
    "LipSyncEngine",
    "LipSyncSample",
    "MAIN_CAST_IDS",
    "PREVIEWS_DIR",
    "PoseState",
    "RENDERS_DIR",
    "RESOLUTION",
    "ROOT_DIR",
    "SCENES_RENDER_DIR",
    "SVG_DIR",
    "SolvedSkeleton",
    "THEME_NAMES",
    "VFXManager",
    "WIDTH",
    "apply_bloom",
    "draw_countdown",
    "draw_intro_badge",
    "draw_scoreboard",
    "draw_speech_callout",
    "draw_subtitle_bar",
    "draw_title_overlay",
    "ease_in_out",
    "ease_out_back",
    "ensure_pygame_initialized",
    "get_character_spec",
    "get_pose",
    "lerp_pose",
    "normalize_character_id",
    "render_character",
    "render_scene",
    "render_scene_parallel",
    "solve_skeleton",
]
