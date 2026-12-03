#!/usr/bin/env python3
"""
Deterministic Playwright + FFmpeg renderer for "The Last Prompt" (1920x1080 @ 30fps, 2700 frames).

Modes:
  1. Keyframes & contact sheets (fast visual QA):
     python render/render_mp4.py --keyframes-only --out-dir render/keyframes

  2. Full 90-second MP4 render + audio mux:
     python render/render_mp4.py --out dist/the_last_prompt.mp4
"""

import argparse
import asyncio
import base64
import functools
import http.server
import io
import json
import math
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.async_api import async_playwright

DEFAULT_KEYFRAMES = [
    30, 95, 260,          # Shot 1: Setup (cursor blink, BEST AI WINS, 5 figures)
    358, 500, 620, 740, 860,  # Shot 2: Round 1 (Grok shatter, ChatGPT tower, Gemini fan, Qwen bridge, Claude)
    958, 1125, 1320,      # Shot 3: Round 2 Fight (tower strike, tab shields, desktop chaos)
    1525, 1695, 1820, 1930, 2055,  # Shot 4: Twist (red error, Grok/ChatGPT/Gemini/Qwen solo fails)
    2240, 2480, 2540,     # Shot 5: Win (collaborative chain, electric surge, single-pixel shrink)
    2638, 2668, 2686,     # Shot 6: Ending (checkmark, Grok poke, black screen cursor blink)
]


def shot_label(frame: int) -> str:
    if frame < 300:
        return "Shot 1: Setup"
    if frame < 900:
        return "Shot 2: Round 1"
    if frame < 1500:
        return "Shot 3: Dojo Fight"
    if frame < 2100:
        return "Shot 4: The Twist"
    if frame < 2550:
        return "Shot 5: The Win"
    return "Shot 6: Ending"


def format_tc(frame: int, fps: int = 30) -> str:
    sec = frame / fps
    mins = int(sec // 60)
    rem = sec - mins * 60
    return f"{mins}:{rem:05.2f}"


class QuietHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # Suppress per-request console spam

    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        super().do_GET()


def start_local_server(root_dir: Path):
    handler = functools.partial(QuietHTTPRequestHandler, directory=str(root_dir))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, port


def build_contact_sheets(frame_paths: list[tuple[int, Path]], out_dir: Path, cols: int = 3, rows: int = 2):
    """Build clean labeled PIL contact sheets (3x2 grid) from rendered keyframe PNGs."""
    tile_w, tile_h = 640, 360
    bar_h = 28
    pad = 8
    per_sheet = cols * rows
    sheet_paths = []

    try:
        font = ImageFont.truetype("consola.ttf", 16)
    except Exception:
        try:
            font = ImageFont.truetype("arial.ttf", 16)
        except Exception:
            font = ImageFont.load_default()

    total_sheets = math.ceil(len(frame_paths) / per_sheet)
    for s_idx in range(total_sheets):
        batch = frame_paths[s_idx * per_sheet:(s_idx + 1) * per_sheet]
        actual_rows = math.ceil(len(batch) / cols)
        sheet_w = cols * tile_w + (cols + 1) * pad
        sheet_h = actual_rows * (tile_h + bar_h) + (actual_rows + 1) * pad

        sheet = Image.new("RGB", (sheet_w, sheet_h), (18, 18, 22))
        draw = ImageDraw.Draw(sheet)

        for idx, (frame_num, png_path) in enumerate(batch):
            r = idx // cols
            c = idx % cols
            x0 = pad + c * (tile_w + pad)
            y0 = pad + r * (tile_h + bar_h + pad)

            # Label bar
            draw.rectangle([x0, y0, x0 + tile_w, y0 + bar_h], fill=(32, 33, 40))
            label = f"f{frame_num:04d}  |  {format_tc(frame_num)}  |  {shot_label(frame_num)}"
            draw.text((x0 + 10, y0 + 5), label, fill=(235, 238, 245), font=font)

            # Resized frame tile
            with Image.open(png_path) as img:
                tile = img.convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
                sheet.paste(tile, (x0, y0 + bar_h))

            # Subtle border
            draw.rectangle([x0, y0, x0 + tile_w - 1, y0 + bar_h + tile_h - 1], outline=(62, 64, 76), width=1)

        out_path = out_dir / f"contact_sheet_{s_idx + 1}.png"
        sheet.save(out_path, optimize=True)
        sheet_paths.append(out_path)

    return sheet_paths


def find_chromium_executable(explicit_path: str | None = None) -> str | None:
    """Find an available Chromium-based browser executable if Playwright's bundled one is absent."""
    if explicit_path:
        return explicit_path
    local_app = os.environ.get("LOCALAPPDATA", "")
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
        r"C:\Program Files (x86)\BraveSoftware\Brave-Browser\Application\brave.exe",
        os.path.join(local_app, r"Google\Chrome\Application\chrome.exe") if local_app else "",
        os.path.join(local_app, r"BraveSoftware\Brave-Browser\Application\brave.exe") if local_app else "",
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    return None


async def launch_chromium(playwright, explicit_path: str | None = None):
    launch_args = ["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
    if explicit_path:
        return await playwright.chromium.launch(headless=True, executable_path=explicit_path, args=launch_args)
    try:
        return await playwright.chromium.launch(headless=True, args=launch_args)
    except Exception:
        exe = find_chromium_executable()
        if not exe:
            raise
        print(f"Using system Chromium browser: {exe}")
        return await playwright.chromium.launch(headless=True, executable_path=exe, args=launch_args)


async def setup_page(context, url: str, errors: list[str]):
    page = await context.new_page()
    page.on("console", lambda msg: errors.append(f"[console.{msg.type}] {msg.text}") if msg.type == "error" else None)
    page.on("pageerror", lambda err: errors.append(f"[pageerror] {err}"))
    await page.goto(url, wait_until="load", timeout=30000)
    await page.wait_for_function("typeof window.renderFrame === 'function'", timeout=15000)
    return page


async def render_keyframes(project_root: Path, url: str, frames: list[int], out_dir: Path,
                           cols: int, rows: int, fail_on_error: bool, browser_exe: str | None = None):
    out_dir.mkdir(parents=True, exist_ok=True)
    errors: list[str] = []
    frame_paths: list[tuple[int, Path]] = []

    t0 = time.perf_counter()
    async with async_playwright() as p:
        browser = await launch_chromium(p, browser_exe)
        context = await browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        page = await setup_page(context, url, errors)

        # Verify canvas geometry in headless mode
        dims = await page.evaluate("""() => {
            const c = document.getElementById('stage');
            if (!c) return null;
            const r = c.getBoundingClientRect();
            return { w: c.width, h: c.height, rw: Math.round(r.width), rh: Math.round(r.height), x: Math.round(r.x), y: Math.round(r.y) };
        }""")
        print(f"Canvas geometry: {dims}")

        for f in frames:
            await page.evaluate("(f) => window.renderFrame(f)", f)
            out_png = out_dir / f"frame_{f:04d}.png"
            await page.screenshot(path=str(out_png), type="png")
            frame_paths.append((f, out_png))
            print(f"  Rendered keyframe f{f:04d} ({format_tc(f)}) -> {out_png.name}")

        await browser.close()

    sheets = build_contact_sheets(frame_paths, out_dir, cols=cols, rows=rows)
    elapsed = time.perf_counter() - t0
    print(f"\nKeyframes done in {elapsed:.2f}s: {len(frame_paths)} PNGs + {len(sheets)} contact sheet(s) in {out_dir}")
    for sp in sheets:
        print(f"  Contact sheet: {sp}")

    if errors:
        print(f"\nWARNING: {len(errors)} JS/console error(s) detected:")
        for e in errors[:20]:
            print(f"  {e}")
        if fail_on_error:
            sys.exit(1)
    else:
        print("JS/console errors: 0")


async def render_full_mp4(project_root: Path, url: str, out_mp4: Path, audio_wav: Path | None,
                          start_frame: int, end_frame: int, fps: int, crf: int,
                          workers: int, method: str, fail_on_error: bool, browser_exe: str | None = None):
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    total = end_frame - start_frame + 1
    errors: list[str] = []

    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-hide_banner", "-loglevel", "warning",
        "-f", "image2pipe", "-vcodec", "png", "-framerate", str(fps), "-i", "-",
    ]
    if audio_wav and audio_wav.exists():
        ffmpeg_cmd += ["-i", str(audio_wav)]
    else:
        print("WARNING: Audio WAV not found; rendering video without audio track.")

    ffmpeg_cmd += [
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", str(crf),
        "-pix_fmt", "yuv420p",
        "-r", str(fps),
    ]
    if audio_wav and audio_wav.exists():
        ffmpeg_cmd += [
            "-c:a", "aac",
            "-b:a", "192k",
            "-ar", "48000",
            "-ac", "2",
            "-shortest",
        ]
    ffmpeg_cmd += ["-t", f"{total / fps:.6f}", "-movflags", "+faststart", str(out_mp4)]

    print(f"Rendering frames {start_frame}..{end_frame} ({total} frames @ {fps}fps) using {workers} worker(s) [{method}]")
    print(f"Output: {out_mp4}")

    proc = subprocess.Popen(
        ffmpeg_cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    stderr_chunks: list[bytes] = []

    def drain_stderr():
        assert proc.stderr is not None
        for line in iter(proc.stderr.readline, b""):
            stderr_chunks.append(line)

    stderr_thread = threading.Thread(target=drain_stderr, daemon=True)
    stderr_thread.start()

    t0 = time.perf_counter()

    async with async_playwright() as p:
        browser = await launch_chromium(p, browser_exe)
        context = await browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        pages = [await setup_page(context, url, errors) for _ in range(workers)]

        # Quick sanity check on stage canvas
        dims = await pages[0].evaluate("""() => {
            const c = document.getElementById('stage');
            return c ? { w: c.width, h: c.height } : null;
        }""")
        if not dims or dims["w"] != 1920 or dims["h"] != 1080:
            raise RuntimeError(f"Expected 1920x1080 #stage canvas, got {dims}")

        async def capture_frame(page, frame_idx: int) -> bytes:
            if method == "canvas":
                b64 = await page.evaluate("""(f) => {
                    window.renderFrame(f);
                    const c = document.getElementById('stage');
                    return c.toDataURL('image/png').slice(22);
                }""", frame_idx)
                return base64.b64decode(b64)
            else:
                await page.evaluate("(f) => window.renderFrame(f)", frame_idx)
                return await page.screenshot(type="png")

        assert proc.stdin is not None
        batch_size = workers * 2
        rendered = 0
        try:
            for chunk_start in range(start_frame, end_frame + 1, batch_size):
                chunk_end = min(end_frame + 1, chunk_start + batch_size)
                frame_indices = list(range(chunk_start, chunk_end))
                tasks = [
                    capture_frame(pages[i % workers], f_idx)
                    for i, f_idx in enumerate(frame_indices)
                ]
                png_list = await asyncio.gather(*tasks)
                for png_bytes in png_list:
                    proc.stdin.write(png_bytes)
                rendered += len(png_list)

                if rendered % 120 < batch_size or rendered == total:
                    elapsed = time.perf_counter() - t0
                    rate = rendered / max(1e-6, elapsed)
                    eta = (total - rendered) / max(1e-6, rate)
                    pct = 100.0 * rendered / total
                    print(f"  [{pct:5.1f}%] {rendered:4d}/{total} frames | {rate:5.1f} fps | ETA {eta:5.1f}s", flush=True)
        finally:
            try:
                proc.stdin.flush()
                proc.stdin.close()
            except Exception:
                pass
            await browser.close()

    ret = proc.wait()
    stderr_thread.join(timeout=5)
    stderr_text = b"".join(stderr_chunks).decode("utf-8", errors="replace").strip()

    if ret != 0:
        print(f"ERROR: ffmpeg exited with code {ret}\n{stderr_text}", file=sys.stderr)
        sys.exit(ret)
    if stderr_text:
        print(f"ffmpeg notes:\n{stderr_text}")

    elapsed = time.perf_counter() - t0
    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"\nRender complete in {elapsed:.2f}s ({total / max(1e-6, elapsed):.1f} fps avg)")
    print(f"File: {out_mp4} ({size_mb:.2f} MB)")

    # Print ffprobe summary
    try:
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(out_mp4)],
            capture_output=True, text=True, check=True
        )
        info = json.loads(probe.stdout)
        dur = float(info.get("format", {}).get("duration", 0))
        print(f"ffprobe duration: {dur:.3f}s")
        for s in info.get("streams", []):
            if s.get("codec_type") == "video":
                print(f"  Video: {s.get('codec_name')} {s.get('width')}x{s.get('height')} "
                      f"pix_fmt={s.get('pix_fmt')} fps={s.get('r_frame_rate')} frames={s.get('nb_frames')}")
            elif s.get("codec_type") == "audio":
                print(f"  Audio: {s.get('codec_name')} {s.get('sample_rate')}Hz "
                      f"ch={s.get('channels')} bitrate={int(s.get('bit_rate', 0)) // 1000}kbps")
    except Exception as ex:
        print(f"ffprobe check skipped: {ex}")

    if errors:
        print(f"\nWARNING: {len(errors)} JS/console error(s) detected:")
        for e in errors[:20]:
            print(f"  {e}")
        if fail_on_error:
            sys.exit(1)
    else:
        print("JS/console errors: 0")


def main():
    script_dir = Path(__file__).resolve().parent
    project_root = script_dir.parent

    parser = argparse.ArgumentParser(description='Render "The Last Prompt" via Playwright + FFmpeg')
    parser.add_argument("--keyframes-only", action="store_true",
                        help="Render keyframe PNGs and PIL contact sheets instead of full MP4")
    parser.add_argument("--frames", type=str, default="",
                        help="Comma-separated frame indices for --keyframes-only")
    parser.add_argument("--out-dir", type=str, default=str(script_dir / "keyframes"),
                        help="Output directory for --keyframes-only")
    parser.add_argument("--cols", type=int, default=3, help="Contact sheet columns (default 3)")
    parser.add_argument("--rows", type=int, default=2, help="Contact sheet rows (default 2)")

    parser.add_argument("--out", type=str, default=str(project_root / "dist" / "the_last_prompt.mp4"),
                        help="Output MP4 path for full render")
    parser.add_argument("--audio", type=str, default=str(project_root / "audio" / "soundtrack.wav"),
                        help="Path to WAV soundtrack")
    parser.add_argument("--no-audio", action="store_true", help="Skip audio muxing")
    parser.add_argument("--start", type=int, default=0, help="Start frame (default 0)")
    parser.add_argument("--end", type=int, default=2699, help="End frame inclusive (default 2699)")
    parser.add_argument("--fps", type=int, default=30, help="Frame rate (default 30)")
    parser.add_argument("--crf", type=int, default=17, help="H.264 CRF quality (default 17)")
    parser.add_argument("--workers", type=int, default=4, help="Parallel Playwright pages (default 4)")
    parser.add_argument("--method", choices=["canvas", "screenshot"], default="canvas",
                        help="Capture method for full render (default: canvas)")
    parser.add_argument("--browser-exe", type=str, default=None,
                        help="Optional path to Chrome/Edge/Brave executable")
    parser.add_argument("--fail-on-error", action="store_true",
                        help="Exit non-zero if any browser console/page error occurs")

    args = parser.parse_args()

    server, port = start_local_server(project_root)
    url = f"http://127.0.0.1:{port}/index.html?headless=1"
    print(f"Serving {project_root} at {url}")

    try:
        if args.keyframes_only:
            if args.frames.strip():
                frames = [int(x.strip()) for x in args.frames.split(",") if x.strip()]
            else:
                frames = list(DEFAULT_KEYFRAMES)
            asyncio.run(render_keyframes(
                project_root, url, frames, Path(args.out_dir),
                cols=args.cols, rows=args.rows, fail_on_error=args.fail_on_error,
                browser_exe=args.browser_exe
            ))
        else:
            audio_path = None if args.no_audio else Path(args.audio)
            if audio_path and not audio_path.exists():
                gen_script = project_root / "audio" / "generate_audio.py"
                if gen_script.exists():
                    print(f"Soundtrack missing, generating via {gen_script}...")
                    subprocess.run([sys.executable, str(gen_script), str(audio_path)], check=True)
            asyncio.run(render_full_mp4(
                project_root, url, Path(args.out), audio_path,
                start_frame=args.start, end_frame=args.end, fps=args.fps,
                crf=args.crf, workers=args.workers, method=args.method,
                fail_on_error=args.fail_on_error, browser_exe=args.browser_exe
            ))
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
