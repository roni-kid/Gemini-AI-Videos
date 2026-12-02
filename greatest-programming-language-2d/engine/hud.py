"""Dynamic comic-book/HUD speech callouts, intro badges, holographic scoreboard, and titles."""

from __future__ import annotations

import math
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import pygame

from engine.config import HEIGHT, RGB, WIDTH, get_character_spec, normalize_character_id
from engine.skeleton import ease_out_back

try:
    from engine.svg_cache import get_svg_surface as _get_svg_surface
except Exception:
    _get_svg_surface = None


_FONT_CACHE: Dict[Tuple[str, int, bool], pygame.font.Font] = {}


def _font(size: int, bold: bool = True, family: str = "Segoe UI") -> pygame.font.Font:
    key = (family, size, bold)
    f = _FONT_CACHE.get(key)
    if f is None:
        f = pygame.font.SysFont(family, size, bold=bold)
        _FONT_CACHE[key] = f
    return f


def _wrap_text(text: str, font: pygame.font.Font, max_width: int) -> List[str]:
    words = text.split()
    if not words:
        return [""]
    lines: List[str] = []
    cur = words[0]
    for w in words[1:]:
        test = f"{cur} {w}"
        if font.size(test)[0] <= max_width:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def _resolve_color_and_label(char_or_color: str | RGB, speaker_label: str = "") -> Tuple[RGB, str, Optional[str]]:
    if isinstance(char_or_color, tuple):
        return char_or_color, speaker_label, None
    try:
        spec = get_character_spec(char_or_color)
        return spec.glow_color, (speaker_label or spec.display_name), spec.emblem_name
    except KeyError:
        key = char_or_color.strip().lower()
        if key == "announcer":
            return (250, 204, 21), (speaker_label or "ANNOUNCER"), None
        if key == "narrator":
            return (210, 226, 245), (speaker_label or "NARRATOR"), None
        return (120, 215, 255), (speaker_label or char_or_color.upper()), None


def draw_speech_callout(
    surface: pygame.Surface,
    speaker_pos: Tuple[float, float],
    text: str,
    speaker: str | RGB = "python",
    speaker_label: str = "",
    progress: float = 1.0,
    max_width: int = 440,
    offset: Tuple[float, float] = (0.0, -78.0),
    alpha: float = 1.0,
) -> pygame.Rect:
    """Render a comic-book / cyber-HUD speech callout anchored near speaker_pos."""
    if not text or progress <= 0.01 or alpha <= 0.01:
        return pygame.Rect(0, 0, 0, 0)

    color, label, emblem_name = _resolve_color_and_label(speaker, speaker_label)
    pop = ease_out_back(min(1.0, progress * 3.0)) if progress < 0.35 else 1.0
    fade_out = 1.0 if progress < 0.88 else max(0.0, (1.0 - progress) / 0.12)
    eff_alpha = max(0.0, min(1.0, alpha * fade_out))

    text_font = _font(27, bold=True)
    tag_font = _font(17, bold=True, family="Consolas")
    lines = _wrap_text(text, text_font, max_width - 42)
    line_h = text_font.get_linesize()
    text_w = max(text_font.size(ln)[0] for ln in lines)
    tag_w = tag_font.size(label)[0] + (32 if emblem_name else 18)

    box_w = max(170, min(max_width, max(text_w + 42, tag_w + 48)))
    box_h = 28 + len(lines) * line_h + 20

    # Desired box center above speaker head, clamped inside 1920x1080 safe area
    sx, sy = speaker_pos
    anchor_x = sx + offset[0]
    anchor_y = sy + offset[1]
    bx = int(max(36, min(WIDTH - box_w - 36, anchor_x - box_w * 0.5)))
    by = int(max(44, min(HEIGHT - box_h - 64, anchor_y - box_h)))

    card_surf = pygame.Surface((box_w + 24, box_h + 44), pygame.SRCALPHA)
    pad = 12

    # Chamfered cyber-comic card polygon
    c = 14
    x0, y0, x1, y1 = pad, pad + 10, pad + box_w, pad + 10 + box_h
    poly = [
        (x0 + c, y0),
        (x1 - 6, y0),
        (x1, y0 + 6),
        (x1, y1 - c),
        (x1 - c, y1),
        (x0 + 6, y1),
        (x0, y1 - 6),
        (x0, y0 + c),
    ]

    # Drop shadow
    shadow_poly = [(px + 4, py + 5) for px, py in poly]
    pygame.draw.polygon(card_surf, (4, 8, 16, int(190 * eff_alpha)), shadow_poly)

    # Dark translucent fill + glowing border
    pygame.draw.polygon(card_surf, (12, 18, 32, int(232 * eff_alpha)), poly)
    pygame.draw.polygon(card_surf, (*color, int(245 * eff_alpha)), poly, 3)

    # Pointer tail toward speaker
    tip_local_x = max(x0 + 26, min(x1 - 26, int(sx - bx + pad)))
    tip_local_y = y1 + 24
    tail = [(tip_local_x - 12, y1 - 2), (tip_local_x + 12, y1 - 2), (tip_local_x, tip_local_y)]
    pygame.draw.polygon(card_surf, (12, 18, 32, int(235 * eff_alpha)), tail)
    pygame.draw.lines(card_surf, (*color, int(245 * eff_alpha)), False, [tail[0], tail[2], tail[1]], 3)

    # Speaker name pill on top-left corner
    if label:
        pill_w = tag_w + 16
        pill_h = 24
        pill_rect = pygame.Rect(x0 + 14, y0 - 13, pill_w, pill_h)
        pygame.draw.rect(card_surf, (*color, int(245 * eff_alpha)), pill_rect, border_radius=6)
        tx_off = pill_rect.x + 8
        if emblem_name and _get_svg_surface is not None:
            try:
                emb = _get_svg_surface(emblem_name, 16, 16)
                card_surf.blit(emb, (pill_rect.x + 5, pill_rect.y + 4))
                tx_off += 19
            except Exception:
                pass
        lbl_surf = tag_font.render(label, True, (10, 14, 24))
        card_surf.blit(lbl_surf, (tx_off, pill_rect.y + 3))

    # Render dialogue text
    ty = y0 + 20
    for ln in lines:
        txt_surf = text_font.render(ln, True, (244, 248, 255))
        txt_surf.set_alpha(int(255 * eff_alpha))
        card_surf.blit(txt_surf, (x0 + 20, ty))
        ty += line_h

    if abs(pop - 1.0) > 0.02:
        sw = max(8, int(card_surf.get_width() * pop))
        sh = max(8, int(card_surf.get_height() * pop))
        card_surf = pygame.transform.smoothscale(card_surf, (sw, sh))

    dest_rect = card_surf.get_rect(topleft=(bx - pad, by - pad - 10))
    surface.blit(card_surf, dest_rect)
    return dest_rect


def draw_subtitle_bar(
    surface: pygame.Surface,
    text: str,
    speaker_label: str = "NARRATOR",
    accent_color: RGB = (226, 232, 240),
    alpha: float = 1.0,
) -> pygame.Rect:
    """Render a sleek cinematic lower-third subtitle bar for Narrator / Announcer."""
    if not text or alpha <= 0.01:
        return pygame.Rect(0, 0, 0, 0)
    font = _font(32, bold=True)
    tag_font = _font(18, bold=True, family="Consolas")
    lines = _wrap_text(text, font, 1280)
    lh = font.get_linesize()
    w = max(font.size(ln)[0] for ln in lines) + 72
    h = 26 + len(lines) * lh + (26 if speaker_label else 12)
    x = (WIDTH - w) // 2
    y = HEIGHT - h - 54

    bar = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(bar, (8, 12, 22, int(218 * alpha)), (0, 0, w, h), border_radius=12)
    pygame.draw.rect(bar, (*accent_color, int(210 * alpha)), (0, 0, w, h), 2, border_radius=12)
    pygame.draw.rect(bar, (*accent_color, int(240 * alpha)), (0, 8, 6, h - 16), border_radius=3)

    cy = 12
    if speaker_label:
        lbl = tag_font.render(speaker_label, True, accent_color)
        lbl.set_alpha(int(255 * alpha))
        bar.blit(lbl, ((w - lbl.get_width()) // 2, cy))
        cy += 24
    for ln in lines:
        ts = font.render(ln, True, (246, 250, 255))
        ts.set_alpha(int(255 * alpha))
        bar.blit(ts, ((w - ts.get_width()) // 2, cy))
        cy += lh

    surface.blit(bar, (x, y))
    return pygame.Rect(x, y, w, h)


def draw_intro_badge(
    surface: pygame.Surface,
    char_id: str,
    pos: Tuple[int, int] = (84, 780),
    progress: float = 1.0,
    alpha: float = 1.0,
) -> pygame.Rect:
    """Render a stylized character intro badge with emblem, name, and tagline."""
    if progress <= 0.01 or alpha <= 0.01:
        return pygame.Rect(0, 0, 0, 0)
    spec = get_character_spec(char_id)
    slide = ease_out_back(min(1.0, progress * 2.8))
    fade = 1.0 if progress < 0.85 else max(0.0, (1.0 - progress) / 0.15)
    eff_a = alpha * fade

    w, h = 420, 108
    badge = pygame.Surface((w, h), pygame.SRCALPHA)
    poly = [(18, 0), (w, 0), (w - 18, h), (0, h)]
    pygame.draw.polygon(badge, (10, 15, 28, int(228 * eff_a)), poly)
    pygame.draw.polygon(badge, (*spec.glow_color, int(245 * eff_a)), poly, 3)

    # Left glowing accent stripe
    stripe = [(18, 0), (30, 0), (12, h), (0, h)]
    pygame.draw.polygon(badge, (*spec.primary_color, int(245 * eff_a)), stripe)

    # Emblem
    if _get_svg_surface is not None and spec.emblem_name:
        try:
            emb = _get_svg_surface(spec.emblem_name, 62, 62)
            badge.blit(emb, (34, 23))
        except Exception:
            pygame.draw.circle(badge, (*spec.glow_color, int(220 * eff_a)), (65, 54), 26, 3)
    else:
        pygame.draw.circle(badge, (*spec.glow_color, int(220 * eff_a)), (65, 54), 26, 3)

    name_font = _font(36, bold=True)
    sub_font = _font(17, bold=True, family="Consolas")
    tag_font = _font(19, bold=False)

    ns = name_font.render(spec.display_name, True, (248, 252, 255))
    ss = sub_font.render(spec.badge_title, True, spec.glow_color)
    ts = tag_font.render(spec.tagline, True, (195, 210, 230))
    for s_img in (ns, ss, ts):
        s_img.set_alpha(int(255 * eff_a))

    badge.blit(ss, (112, 13))
    badge.blit(ns, (112, 32))
    badge.blit(ts, (112, 74))

    draw_x = int(pos[0] - (1.0 - slide) * 160)
    surface.blit(badge, (draw_x, pos[1]))
    return pygame.Rect(draw_x, pos[1], w, h)


def draw_scoreboard(
    surface: pygame.Surface,
    standings: Sequence[Tuple[str, float]],
    title: str = "MOUNT ALGORITHM — RACE TELEMETRY",
    rect: Tuple[int, int, int, int] = (1420, 42, 460, 340),
    alpha: float = 0.94,
) -> pygame.Rect:
    """Render a live holographic leaderboard for the 8 competitors (name, progress 0..1)."""
    rx, ry, rw, rh = rect
    panel = pygame.Surface((rw, rh), pygame.SRCALPHA)

    if _get_svg_surface is not None:
        try:
            frame = _get_svg_surface("scoreboard_frame", rw, rh, alpha=int(215 * alpha))
            panel.blit(frame, (0, 0))
        except Exception:
            pass

    pygame.draw.rect(panel, (8, 14, 28, int(205 * alpha)), (8, 8, rw - 16, rh - 16), border_radius=12)
    pygame.draw.rect(panel, (56, 189, 248, int(200 * alpha)), (8, 8, rw - 16, rh - 16), 2, border_radius=12)

    title_f = _font(17, bold=True, family="Consolas")
    row_f = _font(18, bold=True, family="Consolas")
    t_surf = title_f.render(title, True, (140, 230, 255))
    panel.blit(t_surf, (24, 18))
    pygame.draw.line(panel, (56, 189, 248, 140), (22, 44), (rw - 22, 44), 1)

    ordered = sorted(standings, key=lambda item: item[1], reverse=True)[:8]
    y = 54
    row_h = 33
    for rank, (cid, prog) in enumerate(ordered, start=1):
        spec = get_character_spec(cid)
        p = max(0.0, min(1.0, prog))
        r_surf = row_f.render(f"{rank}.", True, (165, 185, 210))
        panel.blit(r_surf, (24, y + 3))

        if _get_svg_surface is not None and spec.emblem_name:
            try:
                emb = _get_svg_surface(spec.emblem_name, 22, 22)
                panel.blit(emb, (54, y + 2))
            except Exception:
                pygame.draw.circle(panel, spec.primary_color, (65, y + 13), 8)
        else:
            pygame.draw.circle(panel, spec.primary_color, (65, y + 13), 8)

        n_surf = row_f.render(spec.display_name, True, (240, 246, 255))
        panel.blit(n_surf, (84, y + 3))

        bar_x, bar_y, bar_w, bar_h = 220, y + 8, rw - 295, 11
        pygame.draw.rect(panel, (24, 34, 54, 220), (bar_x, bar_y, bar_w, bar_h), border_radius=5)
        fill_w = max(4, int(bar_w * p))
        pygame.draw.rect(panel, (*spec.glow_color, 245), (bar_x, bar_y, fill_w, bar_h), border_radius=5)

        pct_s = row_f.render(f"{int(p * 100)}%", True, spec.glow_color)
        panel.blit(pct_s, (rw - 66, y + 3))
        y += row_h

    surface.blit(panel, (rx, ry))
    return pygame.Rect(rx, ry, rw, rh)


def draw_countdown(
    surface: pygame.Surface,
    text: str,
    progress: float = 0.5,
    color: RGB = (56, 220, 255),
) -> None:
    """Render giant holographic countdown ('3', '2', '1', 'EXECUTE!')."""
    if not text:
        return
    pop = ease_out_back(min(1.0, progress * 3.5))
    fade = 1.0 if progress < 0.75 else max(0.0, (1.0 - progress) / 0.25)
    size = 156 if len(text) <= 2 else 112
    f = _font(size, bold=True)
    txt = f.render(text, True, (250, 254, 255))
    glow = f.render(text, True, color)

    scale = 0.75 + 0.35 * pop
    tw = max(8, int(txt.get_width() * scale))
    th = max(8, int(txt.get_height() * scale))
    txt_s = pygame.transform.smoothscale(txt, (tw, th))
    glow_s = pygame.transform.smoothscale(glow, (int(tw * 1.06), int(th * 1.06)))
    txt_s.set_alpha(int(255 * fade))
    glow_s.set_alpha(int(145 * fade))

    cx, cy = WIDTH // 2, int(HEIGHT * 0.36)
    surface.blit(glow_s, glow_s.get_rect(center=(cx, cy)))
    surface.blit(txt_s, txt_s.get_rect(center=(cx, cy)))


def draw_title_overlay(
    surface: pygame.Surface,
    title: str,
    subtitle: str = "",
    alpha: float = 1.0,
    accent: RGB = (255, 212, 64),
    y_center: int = int(HEIGHT * 0.45),
) -> None:
    """Render epic centered cinematic title & subtitle card."""
    if alpha <= 0.01:
        return
    tf = _font(62, bold=True)
    sf = _font(32, bold=True, family="Consolas")
    lines = _wrap_text(title, tf, 1520)

    overlay = pygame.Surface((WIDTH, 340), pygame.SRCALPHA)
    cy = 40
    for ln in lines:
        glow = tf.render(ln, True, accent)
        main = tf.render(ln, True, (250, 252, 255))
        glow.set_alpha(int(120 * alpha))
        main.set_alpha(int(255 * alpha))
        overlay.blit(glow, glow.get_rect(center=(WIDTH // 2 + 2, cy + 3)))
        overlay.blit(main, main.get_rect(center=(WIDTH // 2, cy)))
        cy += tf.get_linesize()

    if subtitle:
        cy += 14
        sub = sf.render(subtitle, True, accent)
        sub.set_alpha(int(245 * alpha))
        overlay.blit(sub, sub.get_rect(center=(WIDTH // 2, cy)))

    surface.blit(overlay, (0, y_center - 130))
