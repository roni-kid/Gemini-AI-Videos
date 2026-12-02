"""Post-Credit Scene: Assembly (frames 0..239, 8.0s @ 30fps, 1920x1080)."""

from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pygame

from engine import (
    AUDIO_DIR,
    FPS,
    HEIGHT,
    MAIN_CAST_IDS,
    PREVIEWS_DIR,
    SCENES_RENDER_DIR,
    WIDTH,
    BackgroundRenderer,
    Camera2D,
    LipSyncEngine,
    VFXManager,
    apply_bloom,
    draw_speech_callout,
    get_character_spec,
    get_pose,
    render_character,
    render_scene,
    solve_skeleton,
)
from engine.skeleton import ease_in_out, lerp_pose

SCENE_ID = "post_credit"
TOTAL_FRAMES = 240
DURATION_S = 8.0


def _draw_distant_summit_lights(surface: pygame.Surface, t_s: float, cam_off: tuple[float, float]) -> None:
    """Draw tiny glowing lights of the 8 heroes at the distant Mount Algorithm peak."""
    peak_x = int(WIDTH * 0.56 - cam_off[0] * 0.18)
    peak_y = int(HEIGHT * 0.365 - cam_off[1] * 0.18)

    halo = pygame.Surface((180, 120), pygame.SRCALPHA)
    pygame.draw.ellipse(halo, (255, 210, 90, 52), (10, 20, 160, 80))
    surface.blit(halo, halo.get_rect(center=(peak_x, peak_y)))

    for idx, cid in enumerate(MAIN_CAST_IDS):
        spec = get_character_spec(cid)
        lx = peak_x + int((idx - 3.5) * 6.5)
        ly = peak_y + int(math.sin(t_s * 3.0 + idx) * 1.2)
        pygame.draw.circle(surface, spec.glow_color, (lx, ly), 2)


def build_renderer():
    bg = BackgroundRenderer(seed=1301)
    cam = Camera2D()
    vfx = VFXManager(seed=1302)
    lipsync = LipSyncEngine()
    ground_y = int(HEIGHT * 0.815)
    prev_t = -1.0

    def render_frame(frame_idx: int, t_s: float, surface: pygame.Surface) -> None:
        nonlocal prev_t
        raw_dt = (1.0 / FPS) if prev_t < 0 else max(1e-4, t_s - prev_t)
        prev_t = t_s

        # PC.3 (frames 171..239): HARD CUT TO BLACK (#000000)
        if frame_idx >= 171:
            surface.fill((0, 0, 0))
            return

        # Assembly heavy walk: frames 0..124, stops 124..135, looks up & speaks 135..170
        walk_u = min(1.0, frame_idx / 124.0)
        asm_x = 320.0 + 480.0 * ease_in_out(walk_u)
        walk_cycles = walk_u * 2.5

        # Subtle heavy footstep thuds & dust puffs
        if frame_idx < 124 and frame_idx in (24, 49, 74, 99, 123):
            cam.add_trauma(0.18)
            vfx.emit_dust(asm_x, ground_y, count=9, color=(70, 68, 76), dir_x=-1.0, spread=90.0, life=0.55)

        if frame_idx < 132:
            # Low ground-level tracking shot
            cam.pan_to(WIDTH * 0.48 + walk_u * 40.0, HEIGHT * 0.52, zoom=1.06)
        else:
            # PC.2: tight dramatic zoom keeping ground & distant summit lights in frame
            zoom_u = min(1.0, (frame_idx - 132) / 20.0)
            cam.pan_to(asm_x + 48.0, HEIGHT * 0.52, zoom=1.06 + 0.44 * ease_in_out(zoom_u))

        scaled_dt = cam.update(raw_dt, stiffness=7.0)
        vfx.update(scaled_dt)
        cam_off = cam.get_world_offset()

        # Deep night sky & foot of Mount Algorithm
        bg.render(surface, theme="post_credit", time_s=t_s, camera_x=cam_off[0])
        _draw_distant_summit_lights(surface, t_s, cam_off)

        # Dark misty ground vignette + contact shadow under Assembly
        fog = pygame.Surface((WIDTH, 220), pygame.SRCALPHA)
        pygame.draw.ellipse(fog, (16, 18, 28, 120), (-120, 40, WIDTH + 240, 220))
        surface.blit(fog, (0, ground_y - 90))
        pygame.draw.ellipse(surface, (4, 4, 8), (int(asm_x - cam_off[0] - 42), int(ground_y - cam_off[1] - 8), 84, 16))

        # Assembly pose & lip-sync
        if frame_idx < 124:
            pose = get_pose("walk", walk_cycles % 1.0, char_id="assembly", intensity=0.85)
            pose.torso_angle = 8.0
            pose.eye_expr = "stoic"
            pose.brow_angle = -10.0
        elif frame_idx < 135:
            blend_u = (frame_idx - 124) / 11.0
            p_walk = get_pose("walk", walk_cycles % 1.0, char_id="assembly", intensity=0.85)
            p_idle = get_pose("idle", 0.0, char_id="assembly", intensity=0.4)
            pose = lerp_pose(p_walk, p_idle, blend_u)
            pose.eye_expr = "stoic"
            pose.brow_angle = -10.0
        else:
            # Tilts head upward toward summit lights & says "Children."
            tilt_u = min(1.0, (frame_idx - 135) / 15.0)
            pose = get_pose("idle", (t_s * 0.5) % 1.0, char_id="assembly", intensity=0.35)
            pose.neck_angle = -8.0 * tilt_u
            pose.head_angle = -22.0 * tilt_u
            pose.eye_expr = "stoic"
            pose.brow_angle = -10.0

        ls = lipsync.sample("assembly", t_s, scene_id=SCENE_ID)
        if ls.is_speaking:
            pose.mouth_open = ls.mouth_open
            pose.mouth_shape = ls.mouth_shape
        elif frame_idx >= 135:
            pose.mouth_shape = "smirk"
            pose.mouth_open = 0.0

        skel = solve_skeleton("assembly", pose, asm_x, ground_y, facing=1, scale=1.12, time_s=t_s)
        render_character(surface, skel, camera_offset=cam_off, time_s=t_s)

        vfx.render(surface, camera_offset=cam_off)
        apply_bloom(surface, threshold=160, intensity=0.58, blur_sigma=7.5)
        cam.apply_to_frame(surface)

        # Stark gold-on-obsidian HUD speech callout for "Children."
        if 135 <= frame_idx < 171:
            hx, hy = cam.world_to_screen(*skel.head)
            speech_u = (frame_idx - 135) / 36.0
            draw_speech_callout(
                surface,
                (hx, hy),
                "Children.",
                speaker="assembly",
                speaker_label="ASSEMBLY",
                progress=min(0.85, max(0.08, speech_u * 0.85)),
                max_width=280,
                offset=(155.0, -35.0),
            )

    return render_frame


def mux_audio(video_mp4: Path, audio_wav: Path, output_mp4: Path, duration_s: float) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-i",
        str(video_mp4),
        "-i",
        str(audio_wav),
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-t",
        f"{duration_s:.3f}",
        "-movflags",
        "+faststart",
        str(output_mp4),
    ]
    res = subprocess.run(cmd, capture_output=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg mux failed: {res.stderr.decode('utf-8', errors='replace')}")


def main() -> None:
    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    SCENES_RENDER_DIR.mkdir(parents=True, exist_ok=True)

    raw_mp4 = SCENES_RENDER_DIR / f"{SCENE_ID}_video.mp4"
    final_mp4 = SCENES_RENDER_DIR / f"{SCENE_ID}.mp4"
    audio_wav = AUDIO_DIR / "scenes" / f"{SCENE_ID}.wav"

    # Keyframes: PC.1 walking toward mountain, PC.2 tight zoom + "Children.", PC.3 black frame
    keyframes = [75, 155, 180]
    stats = render_scene(
        render_frame_fn=build_renderer(),
        total_frames=TOTAL_FRAMES,
        output_mp4=raw_mp4,
        fps=FPS,
        width=WIDTH,
        height=HEIGHT,
        keyframe_indices=keyframes,
        keyframe_dir=PREVIEWS_DIR,
        keyframe_prefix=SCENE_ID,
        crf=18,
        preset="medium",
    )
    mux_audio(raw_mp4, audio_wav, final_mp4, DURATION_S)
    raw_mp4.unlink(missing_ok=True)
    print(f"{SCENE_ID} complete: {final_mp4} ({stats['frames']} frames in {stats['elapsed_s']:.1f}s)")


if __name__ == "__main__":
    main()
