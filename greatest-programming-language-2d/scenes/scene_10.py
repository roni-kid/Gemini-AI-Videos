"""Scene 10: The Revelation (frames 0..899, 30.0s @ 30fps, 1920x1080)."""

from __future__ import annotations

import gc
import math
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pygame

from engine import (
    AUDIO_DIR,
    FPS,
    HEIGHT,
    PREVIEWS_DIR,
    SCENES_RENDER_DIR,
    WIDTH,
    BackgroundRenderer,
    Camera2D,
    LipSyncEngine,
    VFXManager,
    apply_bloom,
    draw_subtitle_bar,
    get_character_spec,
    get_pose,
    render_character,
    render_scene,
    solve_skeleton,
)
from engine.skeleton import ease_in_out, ease_out_back
from engine.svg_cache import get_svg_surface

SCENE_ID = "scene_10"
TOTAL_FRAMES = 900
DURATION_S = 30.0

SUMMIT_LINEUP: List[Tuple[str, float, int, float]] = [
    ("c", 220.0, 1, 0.98),
    ("rust", 390.0, 1, 1.03),
    ("cpp", 565.0, 1, 1.06),
    ("python", 745.0, 1, 1.02),
    ("java", 1175.0, -1, 1.04),
    ("csharp", 1355.0, -1, 1.02),
    ("javascript", 1530.0, -1, 1.00),
    ("go", 1700.0, -1, 1.00),
]

VIGNETTE_CARDS: List[Tuple[str, str, str]] = [
    ("python", "AI & DATA SCIENCE", "Neural Networks"),
    ("cpp", "SYSTEMS & ENGINES", "3D Physics Wireframe"),
    ("javascript", "THE OPEN WEB", "Reactive Web UI"),
    ("java", "ENTERPRISE SCALE", "Cloud Cluster Nodes"),
    ("rust", "ZERO-COST SAFETY", "Memory-Safe Kernel"),
    ("go", "CLOUD NATIVE", "Fast Microservices"),
    ("c", "BARE-METAL CORE", "OS Process Tree"),
    ("csharp", "INTERACTIVE WORLDS", "Game Studio Scene"),
]


def _draw_sky_hologram(surface: pygame.Surface, t_s: float, alpha: float) -> None:
    """Draw towering sky holographic inscription."""
    if alpha <= 0.02:
        return
    txt = "THERE IS NO SINGLE GREATEST PROGRAMMING LANGUAGE."
    reveal_chars = min(len(txt), int(max(0.0, t_s - 0.35) * 32.0))
    shown = txt[:reveal_chars] if reveal_chars > 0 else ""

    panel_w, panel_h = 1520, 148
    panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
    a = int(235 * alpha)

    # Hologram frame + scanlines
    pygame.draw.rect(panel, (8, 18, 38, int(170 * alpha)), (0, 0, panel_w, panel_h), border_radius=14)
    pygame.draw.rect(panel, (100, 220, 255, int(205 * alpha)), (0, 0, panel_w, panel_h), 2, border_radius=14)
    for sy in range(8, panel_h - 6, 8):
        pygame.draw.line(panel, (80, 195, 255, int(24 * alpha)), (14, sy), (panel_w - 14, sy), 1)

    # Corner gold brackets
    for bx, sx in ((10, 1), (panel_w - 10, -1)):
        for by, sy in ((10, 1), (panel_h - 10, -1)):
            pygame.draw.line(panel, (255, 215, 85, a), (bx, by), (bx + sx * 36, by), 4)
            pygame.draw.line(panel, (255, 215, 85, a), (bx, by), (bx, by + sy * 24), 4)

    font = pygame.font.SysFont("Segoe UI", 42, bold=True)
    sub_f = pygame.font.SysFont("Consolas", 18, bold=True)
    hdr = sub_f.render("// MOUNT ALGORITHM PROTOCOL :: REVELATION", True, (255, 215, 95))
    hdr.set_alpha(a)
    panel.blit(hdr, (panel_w // 2 - hdr.get_width() // 2, 18))

    if shown:
        glow = font.render(shown, True, (255, 210, 80))
        main = font.render(shown, True, (245, 252, 255))
        glow.set_alpha(int(120 * alpha))
        main.set_alpha(a)
        panel.blit(glow, glow.get_rect(center=(panel_w // 2 + 2, 86)))
        panel.blit(main, main.get_rect(center=(panel_w // 2, 84)))

    surface.blit(panel, (WIDTH // 2 - panel_w // 2, 68))


def _draw_vignette_art(
    card: pygame.Surface,
    cid: str,
    rect: pygame.Rect,
    t_s: float,
    accent: Tuple[int, int, int],
) -> None:
    """Draw crisp procedural vector illustration inside a creation vignette card."""
    cx, cy = rect.centerx, rect.centery
    w, h = rect.width, rect.height

    if cid == "python":
        # AI neural network + rising data curve
        layers = [
            [(rect.left + 32, cy - 30), (rect.left + 32, cy + 30)],
            [(cx - 24, cy - 42), (cx - 24, cy), (cx - 24, cy + 42)],
            [(cx + 36, cy - 28), (cx + 36, cy + 28)],
            [(rect.right - 30, cy)],
        ]
        for li in range(len(layers) - 1):
            for p0 in layers[li]:
                for p1 in layers[li + 1]:
                    pygame.draw.line(card, (70, 175, 245, 130), p0, p1, 2)
        for li, nodes in enumerate(layers):
            for ni, pt in enumerate(nodes):
                pulse = 0.5 + 0.5 * math.sin(t_s * 6.0 - li * 0.9 + ni)
                col = (255, 218, 70) if pulse > 0.5 else accent
                pygame.draw.circle(card, col, pt, int(6 + 3 * pulse))
        # Subtle trend line at bottom
        pts = [(rect.left + 18 + i * 24, rect.bottom - 14 - int(14 * math.sin(i * 0.6 + t_s * 2))) for i in range(9)]
        pygame.draw.lines(card, (255, 220, 80), False, pts, 2)

    elif cid == "cpp":
        # Rotating 3D physics wireframe cube + velocity vector
        ang = t_s * 1.8
        ca, sa = math.cos(ang), math.sin(ang)
        verts = []
        r = 38.0
        for x in (-1, 1):
            for y in (-1, 1):
                for z in (-1, 1):
                    rx = x * ca - z * sa
                    rz = x * sa + z * ca
                    persp = 1.0 / (1.0 - rz * 0.28)
                    verts.append((int(cx + rx * r * persp), int(cy + y * r * 0.85 * persp)))
        edges = [(0, 1), (0, 2), (0, 4), (1, 3), (1, 5), (2, 3), (2, 6), (3, 7), (4, 5), (4, 6), (5, 7), (6, 7)]
        for i, j in edges:
            pygame.draw.line(card, (105, 205, 255), verts[i], verts[j], 2)
        for pt in verts:
            pygame.draw.circle(card, (220, 245, 255), pt, 3)

    elif cid == "javascript":
        # Reactive web UI browser card with animated bars & cursor
        win = rect.inflate(-24, -22)
        pygame.draw.rect(card, (26, 30, 48), win, border_radius=8)
        pygame.draw.rect(card, accent, win, 2, border_radius=8)
        pygame.draw.line(card, accent, (win.left, win.top + 20), (win.right, win.top + 20), 1)
        for bi in range(4):
            bw = int((win.width - 36) * (0.45 + 0.45 * abs(math.sin(t_s * 2.8 + bi * 0.9))))
            by = win.top + 32 + bi * 19
            pygame.draw.rect(card, (247, 223, 30) if bi % 2 == 0 else (255, 140, 40), (win.left + 14, by, bw, 11), border_radius=4)
        cur_x = int(win.centerx + math.sin(t_s * 3.0) * 42)
        cur_y = int(win.centery + math.cos(t_s * 2.5) * 18)
        pygame.draw.polygon(card, (255, 255, 255), [(cur_x, cur_y), (cur_x, cur_y + 15), (cur_x + 11, cur_y + 11)])

    elif cid == "java":
        # Enterprise cloud cluster nodes + mesh
        nodes = [
            (cx, cy - 36),
            (cx - 64, cy),
            (cx + 64, cy),
            (cx - 38, cy + 38),
            (cx + 38, cy + 38),
        ]
        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):
                pygame.draw.line(card, (255, 130, 60, 160), nodes[i], nodes[j], 2)
        for nx, ny in nodes:
            pygame.draw.rect(card, (42, 20, 18), (nx - 16, ny - 12, 32, 24), border_radius=5)
            pygame.draw.rect(card, (255, 160, 60), (nx - 16, ny - 12, 32, 24), 2, border_radius=5)
            pygame.draw.circle(card, (255, 220, 120), (nx - 6, ny), 3)
            pygame.draw.circle(card, (255, 220, 120), (nx + 6, ny), 3)

    elif cid == "rust":
        # Memory-safe interlocking hex kernel blocks
        for k, (hx, hy) in enumerate([(cx - 46, cy), (cx, cy - 20), (cx, cy + 20), (cx + 46, cy)]):
            rad = 22
            pts = [(int(hx + math.cos(math.radians(60 * i)) * rad), int(hy + math.sin(math.radians(60 * i)) * rad)) for i in range(6)]
            pygame.draw.polygon(card, (44, 30, 28), pts)
            pygame.draw.polygon(card, (255, 120, 64), pts, 2)
            # Lock dot
            pygame.draw.circle(card, (160, 245, 195), (hx, hy), 4)

    elif cid == "go":
        # Fast parallel microservice pipelines & cyan packets
        for row in range(3):
            y0 = cy - 32 + row * 32
            pygame.draw.line(card, (30, 120, 150), (rect.left + 20, y0), (rect.right - 20, y0), 3)
            px = rect.left + 24 + int(((t_s * (180 + row * 55) + row * 60) % max(40, w - 48)))
            pygame.draw.rect(card, (128, 248, 255), (px - 10, y0 - 6, 20, 12), border_radius=4)
            pygame.draw.circle(card, (0, 188, 224), (rect.left + 20, y0), 6)
            pygame.draw.circle(card, (0, 188, 224), (rect.right - 20, y0), 6)

    elif cid == "c":
        # OS process tree & bare-metal bus traces
        root_pt = (cx, rect.top + 22)
        mid_pts = [(cx - 52, cy + 4), (cx + 52, cy + 4)]
        leaf_pts = [(cx - 78, rect.bottom - 20), (cx - 26, rect.bottom - 20), (cx + 26, rect.bottom - 20), (cx + 78, rect.bottom - 20)]
        for mp in mid_pts:
            pygame.draw.line(card, (65, 225, 135), root_pt, mp, 2)
        for i, lp in enumerate(leaf_pts):
            pygame.draw.line(card, (65, 225, 135), mid_pts[i // 2], lp, 2)
            pygame.draw.rect(card, (18, 56, 36), (lp[0] - 11, lp[1] - 9, 22, 18), border_radius=3)
            pygame.draw.rect(card, (140, 250, 185), (lp[0] - 11, lp[1] - 9, 22, 18), 2, border_radius=3)
        for pt in (root_pt, *mid_pts):
            pygame.draw.circle(card, (145, 255, 190), pt, 8)

    else:
        # C# game scene: wireframe perspective floor + lit orb + axes gizmo
        floor_y = rect.bottom - 24
        pygame.draw.line(card, (195, 120, 255), (rect.left + 16, floor_y), (rect.right - 16, floor_y), 2)
        for gx in range(-2, 3):
            pygame.draw.line(card, (145, 85, 215, 150), (cx + gx * 22, floor_y - 26), (cx + gx * 36, floor_y + 8), 1)
        orb_y = int(cy - 10 + math.sin(t_s * 4.0) * 10)
        pygame.draw.circle(card, (195, 110, 255), (cx, orb_y), 20)
        pygame.draw.circle(card, (245, 220, 255), (cx - 6, orb_y - 6), 6)
        # Gizmo axes
        pygame.draw.line(card, (255, 90, 90), (rect.left + 28, rect.top + 36), (rect.left + 50, rect.top + 36), 2)
        pygame.draw.line(card, (90, 255, 120), (rect.left + 28, rect.top + 36), (rect.left + 28, rect.top + 14), 2)


def _draw_vignette_card(
    surface: pygame.Surface,
    cid: str,
    title: str,
    subtitle: str,
    center: Tuple[float, float],
    scale: float,
    alpha: float,
    t_s: float,
    highlighted: bool,
) -> None:
    if alpha <= 0.02:
        return
    spec = get_character_spec(cid)
    cw, ch = int(286 * scale), int(214 * scale)
    card = pygame.Surface((cw, ch), pygame.SRCALPHA)

    bg_a = int((230 if highlighted else 185) * alpha)
    br_a = int((255 if highlighted else 190) * alpha)
    pygame.draw.rect(card, (10, 16, 34, bg_a), (0, 0, cw, ch), border_radius=12)
    pygame.draw.rect(card, (*spec.glow_color, br_a), (0, 0, cw, ch), 3 if highlighted else 2, border_radius=12)

    # Top header with emblem
    emb_sz = max(16, int(28 * scale))
    emb = get_svg_surface(spec.emblem_name, emb_sz, emb_sz)
    card.blit(emb, (int(12 * scale), int(10 * scale)))

    tf = pygame.font.SysFont("Consolas", max(11, int(15 * scale)), bold=True)
    sf = pygame.font.SysFont("Segoe UI", max(11, int(14 * scale)), bold=True)
    t_srf = tf.render(f"{spec.display_name} // {title}", True, spec.glow_color)
    s_srf = sf.render(subtitle, True, (238, 246, 255))
    t_srf.set_alpha(int(255 * alpha))
    s_srf.set_alpha(int(255 * alpha))
    card.blit(t_srf, (int(46 * scale), int(14 * scale)))
    card.blit(s_srf, (int(14 * scale), int(ch - 26 * scale)))

    # Vector art viewport
    art_rect = pygame.Rect(int(12 * scale), int(42 * scale), int(cw - 24 * scale), int(ch - 74 * scale))
    pygame.draw.rect(card, (6, 10, 22, int(200 * alpha)), art_rect, border_radius=8)
    _draw_vignette_art(card, cid, art_rect, t_s, spec.glow_color)

    surface.blit(card, card.get_rect(center=(int(center[0]), int(center[1]))))


def build_renderer():
    bg = BackgroundRenderer(seed=1010)
    cam = Camera2D()
    vfx = VFXManager(seed=1020)
    lipsync = LipSyncEngine()
    ground_y = int(HEIGHT * 0.805)
    prev_t = -1.0

    def render_frame(frame_idx: int, t_s: float, surface: pygame.Surface) -> None:
        nonlocal prev_t
        if frame_idx > 0 and frame_idx % 60 == 0:
            gc.collect()
        raw_dt = (1.0 / FPS) if prev_t < 0 else max(1e-4, t_s - prev_t)
        prev_t = t_s

        # Smooth transition from Scene 9's golden pulse at frame 0..22
        if frame_idx < 22:
            cam.set_fade(max(0.0, 1.0 - frame_idx / 22.0) * 0.9, color=(255, 240, 195))
        else:
            cam.set_fade(0.0)

        # Camera choreography
        if frame_idx < 450:
            cam.pan_to(WIDTH * 0.5, HEIGHT * 0.48, zoom=1.02)
        elif frame_idx < 750:
            cam.pan_to(WIDTH * 0.5, HEIGHT * 0.49, zoom=1.04)
        else:
            u3 = (frame_idx - 750) / 150.0
            cam.pan_to(WIDTH * 0.5, HEIGHT * (0.49 - 0.11 * u3), zoom=1.04 + 0.24 * ease_in_out(u3))
            if frame_idx == 825:
                vfx.emit_shockwave(WIDTH * 0.5, ground_y - 210.0, color=(255, 224, 110), max_radius=460.0, life=0.65, thickness=9.0)
                vfx.emit_sparks(WIDTH * 0.5, ground_y - 210.0, count=52, color=(255, 228, 120), speed=520.0, life=0.9, gravity=80.0)
                cam.trigger_flash((255, 245, 210), alpha=0.55, decay=2.2)

        if frame_idx % 5 == 0:
            vfx.emit_sparks(
                x=(frame_idx * 151) % WIDTH,
                y=ground_y - 30,
                count=1,
                color=(255, 215, 115),
                speed=30.0,
                spread_deg=45.0,
                angle_deg=-90.0,
                life=2.4,
                gravity=-15.0,
                size=2.3,
            )

        scaled_dt = cam.update(raw_dt, stiffness=4.5)
        vfx.update(scaled_dt)
        cam_off = cam.get_world_offset()

        bg.render(surface, theme="credits", time_s=t_s, camera_x=cam_off[0] + t_s * 6.0)
        sky_glow = pygame.Surface((WIDTH, 380), pygame.SRCALPHA)
        pygame.draw.ellipse(sky_glow, (255, 195, 75, 62), (WIDTH // 2 - 820, 30, 1640, 310))
        surface.blit(sky_glow, (0, HEIGHT - 450))
        vfx.render_background_fx(surface)

        # Pedestal
        cx = WIDTH * 0.5 - cam_off[0]
        py = ground_y - cam_off[1] - 86
        pygame.draw.rect(surface, (28, 30, 54), (int(cx - 105), int(py), 210, 86), border_radius=6)
        pygame.draw.rect(surface, (255, 215, 90), (int(cx - 105), int(py), 210, 86), 2, border_radius=6)

        crown_y = py - 115 + math.sin(t_s * 2.2) * 8.0

        # Draw all 8 characters standing at summit looking up in awe
        for cid, wx, facing, sc in SUMMIT_LINEUP:
            pose = get_pose("idle", (t_s * 0.8 + wx * 0.002) % 1.0, char_id=cid, intensity=0.65)
            pose.head_angle = -14.0
            pose.neck_angle = -6.0
            pose.eye_expr = "elder" if cid == "c" else "normal"
            skel = solve_skeleton(cid, pose, wx, ground_y, facing=facing, scale=sc, time_s=t_s)
            render_character(surface, skel, camera_offset=cam_off, time_s=t_s)

        # Crown / Ribbon weaving transformation in S10.3 (frames 750..900)
        if frame_idx < 750:
            crown = get_svg_surface("crown", 136, 116)
            surface.blit(crown, crown.get_rect(center=(int(cx), int(crown_y))))
        else:
            u3 = max(0.0, min(1.0, (frame_idx - 750) / 150.0))
            crown_alpha = max(0, int(255 * (1.0 - min(1.0, u3 / 0.45))))
            collab_alpha = max(0, min(255, int(255 * max(0.0, (u3 - 0.35) / 0.45))))

            if crown_alpha > 4:
                crown = get_svg_surface("crown", int(136 * (1.0 + 0.25 * u3)), int(116 * (1.0 + 0.25 * u3)), alpha=crown_alpha)
                surface.blit(crown, crown.get_rect(center=(int(cx), int(crown_y))))

            # 8 colored light ribbons splitting & weaving into crown_collab
            ribbon_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            orb_colors = [get_character_spec(cid).glow_color for cid, *_ in SUMMIT_LINEUP]
            weave_r = 165.0 * math.sin(min(1.0, u3 / 0.85) * math.pi)
            for ri, col in enumerate(orb_colors):
                base_ang = ri * (math.tau / 8.0) + u3 * math.tau * 1.4
                pts = []
                for seg in range(18):
                    su = seg / 17.0
                    a = base_ang - su * 2.2
                    rad = weave_r * (0.25 + 0.75 * math.sin(su * math.pi))
                    pts.append((int(cx + math.cos(a) * rad), int(crown_y + math.sin(a) * rad * 0.78)))
                ra = int(230 * math.sin(min(1.0, u3) * math.pi))
                pygame.draw.lines(ribbon_surf, (*col, ra), False, pts, 7)
                pygame.draw.circle(ribbon_surf, (255, 252, 240, ra), pts[0], 6)
            surface.blit(ribbon_surf, (0, 0))

            if collab_alpha > 4:
                collab_sz = int(172 * ease_out_back(min(1.0, (u3 - 0.35) / 0.55)))
                collab = get_svg_surface("crown_collab", max(32, collab_sz), max(32, collab_sz), alpha=collab_alpha)
                surface.blit(collab, collab.get_rect(center=(int(cx), int(crown_y))))

        # S10.2: 8 orbiting glowing vector vignette cards (frames 450..750)
        if 450 <= frame_idx < 750:
            u2 = (frame_idx - 450) / 300.0
            fade_env = min(1.0, (frame_idx - 450) / 24.0) * min(1.0, (750 - frame_idx) / 24.0)
            active_idx = min(7, int(u2 * 8.0))
            orbit_base = u2 * math.tau * 1.05
            order = []
            for i, (cid, title, sub) in enumerate(VIGNETTE_CARDS):
                ang = orbit_base + i * (math.tau / 8.0)
                depth = math.sin(ang)  # -1 back, +1 front
                px = WIDTH * 0.5 + math.cos(ang) * 620.0
                py_card = HEIGHT * 0.36 + depth * 115.0
                is_hi = i == active_idx
                sc = (1.12 if is_hi else 0.76 + 0.18 * (depth + 1.0) * 0.5)
                al = fade_env * (1.0 if is_hi else (0.58 + 0.35 * (depth + 1.0) * 0.5))
                order.append((depth + (2.0 if is_hi else 0.0), cid, title, sub, (px, py_card), sc, al, is_hi))
            order.sort(key=lambda item: item[0])
            for _, cid, title, sub, pos, sc, al, is_hi in order:
                _draw_vignette_card(surface, cid, title, sub, pos, sc, al, t_s, is_hi)

        vfx.render(surface, camera_offset=cam_off)
        apply_bloom(surface, threshold=164, intensity=0.60, blur_sigma=8.0)
        cam.apply_to_frame(surface)

        # Sky holographic inscription in S10.1 (0..450) and persisting faintly into S10.2
        if frame_idx < 455:
            holo_a = min(1.0, frame_idx / 24.0) * (1.0 if frame_idx < 420 else max(0.0, (455 - frame_idx) / 35.0))
            _draw_sky_hologram(surface, t_s, holo_a)

        # Announcer revelation subtitles
        ann_ls = lipsync.sample("announcer", t_s, scene_id=SCENE_ID)
        if ann_ls.is_speaking:
            draw_subtitle_bar(
                surface,
                ann_ls.callout_text,
                speaker_label="ANNOUNCER",
                accent_color=(250, 204, 21),
                alpha=1.0,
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

    # Keyframes: S10.1 sky hologram, S10.2 orbiting vignette cards, S10.3 ribbons -> crown_collab
    keyframes = [165, 360, 520, 660, 860]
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
