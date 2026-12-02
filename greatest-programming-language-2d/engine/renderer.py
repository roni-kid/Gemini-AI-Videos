"""Headless Pygame-CE frame loop, parallel worker support, and FFmpeg H.264 pipe exporter."""

from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import multiprocessing as mp
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Callable, Iterable, Optional, Sequence, Tuple

import pygame

from engine.config import FPS, HEIGHT, WIDTH


def ensure_pygame_initialized() -> None:
    """Initialize Pygame cleanly for headless offscreen rendering."""
    if not pygame.get_init():
        pygame.init()
    if not pygame.font.get_init():
        pygame.font.init()
    if pygame.display.get_surface() is None:
        pygame.display.set_mode((1, 1), pygame.HIDDEN)


class FFmpegPipeWriter:
    """Streams raw RGB24 frames to FFmpeg to produce CRF-18 yuv420p H.264 MP4."""

    def __init__(
        self,
        output_path: str | Path,
        width: int = WIDTH,
        height: int = HEIGHT,
        fps: int = FPS,
        crf: int = 18,
        preset: str = "medium",
        audio_path: Optional[str | Path] = None,
    ) -> None:
        self.output_path = Path(output_path)
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self.width = width
        self.height = height
        self.fps = fps
        self.crf = crf
        self.preset = preset
        self.audio_path = Path(audio_path) if audio_path else None
        self._proc: Optional[subprocess.Popen] = None
        self.frames_written = 0

    def __enter__(self) -> "FFmpegPipeWriter":
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close(raise_on_error=(exc_type is None))

    def open(self) -> None:
        if self._proc is not None:
            return
        cmd = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{self.width}x{self.height}",
            "-r",
            str(self.fps),
            "-i",
            "-",
        ]
        if self.audio_path and self.audio_path.is_file():
            cmd.extend(["-i", str(self.audio_path), "-c:a", "aac", "-b:a", "192k", "-shortest"])
        cmd.extend(
            [
                "-c:v",
                "libx264",
                "-preset",
                self.preset,
                "-crf",
                str(self.crf),
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(self.output_path),
            ]
        )
        self._proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    def write_surface(self, surface: pygame.Surface) -> None:
        if self._proc is None or self._proc.stdin is None:
            raise RuntimeError("FFmpegPipeWriter is not open")
        if surface.get_size() != (self.width, self.height):
            surface = pygame.transform.smoothscale(surface, (self.width, self.height))
        raw = pygame.image.tobytes(surface, "RGB")
        self._proc.stdin.write(raw)
        self.frames_written += 1

    def close(self, raise_on_error: bool = True) -> None:
        if self._proc is None:
            return
        try:
            if self._proc.stdin:
                self._proc.stdin.flush()
                self._proc.stdin.close()
            _, stderr = self._proc.communicate()
            rc = self._proc.returncode
        finally:
            self._proc = None
        if raise_on_error and rc != 0:
            err_msg = stderr.decode("utf-8", errors="replace") if stderr else "unknown error"
            raise RuntimeError(f"FFmpeg exited with code {rc}: {err_msg}")


def render_scene(
    render_frame_fn: Callable[[int, float, pygame.Surface], None],
    total_frames: int,
    output_mp4: str | Path,
    fps: int = FPS,
    width: int = WIDTH,
    height: int = HEIGHT,
    audio_path: Optional[str | Path] = None,
    keyframe_indices: Optional[Iterable[int]] = None,
    keyframe_dir: Optional[str | Path] = None,
    keyframe_prefix: str = "frame",
    crf: int = 18,
    preset: str = "medium",
    progress_callback: Optional[Callable[[int, int], None]] = None,
) -> dict:
    """Sequential scene renderer piping RGB24 frames directly to FFmpeg H.264."""
    ensure_pygame_initialized()
    surface = pygame.Surface((width, height))
    kf_set = set(keyframe_indices or ())
    kf_path = Path(keyframe_dir) if keyframe_dir else None
    if kf_path:
        kf_path.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    saved_keyframes: list[Path] = []
    with FFmpegPipeWriter(
        output_path=output_mp4,
        width=width,
        height=height,
        fps=fps,
        crf=crf,
        preset=preset,
        audio_path=audio_path,
    ) as writer:
        for idx in range(total_frames):
            t_s = idx / fps
            render_frame_fn(idx, t_s, surface)
            writer.write_surface(surface)
            if kf_path is not None and idx in kf_set:
                out_png = kf_path / f"{keyframe_prefix}_{idx:05d}.png"
                pygame.image.save(surface, str(out_png))
                saved_keyframes.append(out_png)
            if progress_callback and (idx % 30 == 0 or idx == total_frames - 1):
                progress_callback(idx + 1, total_frames)

    elapsed = time.perf_counter() - t0
    return {
        "output_mp4": str(output_mp4),
        "frames": total_frames,
        "elapsed_s": elapsed,
        "avg_fps": total_frames / max(1e-6, elapsed),
        "keyframes": [str(p) for p in saved_keyframes],
    }


def _worker_render_chunk(args: Tuple) -> Tuple[int, str, list[str]]:
    (
        chunk_idx,
        start_f,
        end_f,
        fps,
        width,
        height,
        chunk_mp4,
        crf,
        preset,
        factory_fn,
        factory_args,
        kf_set,
        kf_dir,
        kf_prefix,
    ) = args
    ensure_pygame_initialized()
    surface = pygame.Surface((width, height))
    render_fn = factory_fn(*factory_args)
    saved: list[str] = []
    kf_path = Path(kf_dir) if kf_dir else None

    with FFmpegPipeWriter(chunk_mp4, width=width, height=height, fps=fps, crf=crf, preset=preset) as writer:
        for idx in range(start_f, end_f):
            t_s = idx / fps
            render_fn(idx, t_s, surface)
            writer.write_surface(surface)
            if kf_path is not None and idx in kf_set:
                out_png = kf_path / f"{kf_prefix}_{idx:05d}.png"
                pygame.image.save(surface, str(out_png))
                saved.append(str(out_png))
    return (chunk_idx, str(chunk_mp4), saved)


def render_scene_parallel(
    frame_renderer_factory: Callable[..., Callable[[int, float, pygame.Surface], None]],
    total_frames: int,
    output_mp4: str | Path,
    factory_args: Sequence = (),
    num_workers: Optional[int] = None,
    fps: int = FPS,
    width: int = WIDTH,
    height: int = HEIGHT,
    audio_path: Optional[str | Path] = None,
    keyframe_indices: Optional[Iterable[int]] = None,
    keyframe_dir: Optional[str | Path] = None,
    keyframe_prefix: str = "frame",
    crf: int = 18,
    preset: str = "medium",
) -> dict:
    """Render deterministic frame ranges across worker processes and concat cleanly via FFmpeg."""
    workers = max(1, min(os.cpu_count() or 4, num_workers or max(1, (os.cpu_count() or 4) - 1)))
    if workers == 1 or total_frames < 60:
        ensure_pygame_initialized()
        fn = frame_renderer_factory(*factory_args)
        return render_scene(
            render_frame_fn=fn,
            total_frames=total_frames,
            output_mp4=output_mp4,
            fps=fps,
            width=width,
            height=height,
            audio_path=audio_path,
            keyframe_indices=keyframe_indices,
            keyframe_dir=keyframe_dir,
            keyframe_prefix=keyframe_prefix,
            crf=crf,
            preset=preset,
        )

    out_path = Path(output_mp4)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    kf_set = set(keyframe_indices or ())
    kf_dir_str = str(keyframe_dir) if keyframe_dir else None
    if keyframe_dir:
        Path(keyframe_dir).mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    tmp_dir = Path(tempfile.mkdtemp(prefix="gpl2d_render_"))
    try:
        chunk_size = (total_frames + workers - 1) // workers
        jobs = []
        for c_idx in range(workers):
            s_f = c_idx * chunk_size
            e_f = min(total_frames, s_f + chunk_size)
            if s_f >= e_f:
                break
            chunk_mp4 = tmp_dir / f"chunk_{c_idx:03d}.mp4"
            jobs.append(
                (
                    c_idx,
                    s_f,
                    e_f,
                    fps,
                    width,
                    height,
                    str(chunk_mp4),
                    crf,
                    preset,
                    frame_renderer_factory,
                    tuple(factory_args),
                    kf_set,
                    kf_dir_str,
                    keyframe_prefix,
                )
            )

        ctx = mp.get_context("spawn")
        with ctx.Pool(processes=len(jobs)) as pool:
            results = pool.map(_worker_render_chunk, jobs)
        results.sort(key=lambda item: item[0])

        concat_list = tmp_dir / "concat.txt"
        concat_lines = [f"file '{Path(mp4).as_posix()}'" for _, mp4, _ in results]
        concat_list.write_text("\n".join(concat_lines), encoding="utf-8")

        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_list)]
        if audio_path and Path(audio_path).is_file():
            cmd.extend(["-i", str(audio_path), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest"])
        else:
            cmd.extend(["-c", "copy"])
        cmd.extend(["-movflags", "+faststart", str(out_path)])

        res = subprocess.run(cmd, capture_output=True)
        if res.returncode != 0:
            raise RuntimeError(f"FFmpeg concat failed: {res.stderr.decode('utf-8', errors='replace')}")

        keyframes = []
        for _, _, kfs in results:
            keyframes.extend(kfs)

        elapsed = time.perf_counter() - t0
        return {
            "output_mp4": str(out_path),
            "frames": total_frames,
            "elapsed_s": elapsed,
            "avg_fps": total_frames / max(1e-6, elapsed),
            "keyframes": sorted(keyframes),
            "workers": len(jobs),
        }
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
