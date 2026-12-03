/* ==========================================================================
 * The Last Prompt — Dark-Mode Desktop & Abstract OS UI (js/desktop.js)
 * Strictly 2D vector UI. Dark mode (#1e1e1e).
 * ZERO English text inside UI EXCEPT "BEST AI WINS" in bodyType==='title'.
 * Red (#e63946) appears ONLY for error/corruption states.
 * ========================================================================== */
(function (global) {
  'use strict';

  const TLP = (global.TLP = global.TLP || {});
  const M = TLP.math;

  const WIDTH = TLP.WIDTH || 1920;
  const HEIGHT = TLP.HEIGHT || 1080;
  const TASKBAR_Y = 1020;
  const TASKBAR_H = HEIGHT - TASKBAR_Y; // 60
  const BLEED = 480; // Overscan margin so camera shake/pans never expose black edges
  const ERROR_RED = '#e63946';

  // Helper: rounded rect path
  function roundedRectPath(ctx, x, y, w, h, r) {
    const rad = Math.min(r, w * 0.5, h * 0.5);
    ctx.beginPath();
    ctx.moveTo(x + rad, y);
    ctx.lineTo(x + w - rad, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + rad);
    ctx.lineTo(x + w, y + h - rad);
    ctx.quadraticCurveTo(x + w, y + h, x + w - rad, y + h);
    ctx.lineTo(x + rad, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - rad);
    ctx.lineTo(x, y + rad);
    ctx.quadraticCurveTo(x, y, x + rad, y);
    ctx.closePath();
  }

  // Helper: color parsing & linear interpolation (handles #rgb, #rrggbb, rgb())
  function parseHex(colorStr) {
    if (typeof colorStr !== 'string') return [128, 128, 128];
    const s = colorStr.trim();
    if (s.charAt(0) === '#') {
      const h = s.slice(1);
      if (h.length === 3) {
        return [
          parseInt(h[0] + h[0], 16) || 0,
          parseInt(h[1] + h[1], 16) || 0,
          parseInt(h[2] + h[2], 16) || 0,
        ];
      }
      if (h.length >= 6) {
        return [
          parseInt(h.slice(0, 2), 16) || 0,
          parseInt(h.slice(2, 4), 16) || 0,
          parseInt(h.slice(4, 6), 16) || 0,
        ];
      }
    }
    const m = s.match(/rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/i);
    if (m) {
      return [parseInt(m[1], 10) || 0, parseInt(m[2], 10) || 0, parseInt(m[3], 10) || 0];
    }
    return [128, 128, 128];
  }

  function lerpColor(hexA, hexB, t) {
    const k = M.clamp(t, 0, 1);
    const a = parseHex(hexA);
    const b = parseHex(hexB);
    const r = Math.round(M.lerp(a[0], b[0], k));
    const g = Math.round(M.lerp(a[1], b[1], k));
    const bl = Math.round(M.lerp(a[2], b[2], k));
    return 'rgb(' + r + ',' + g + ',' + bl + ')';
  }

  // --------------------------------------------------------------------------
  // 1. drawDesktopBg(ctx, opts)
  // --------------------------------------------------------------------------
  function drawDesktopBg(ctx, opts) {
    const o = opts || {};
    const corruption = M.clamp(o.corruption || 0, 0, 1);
    const dim = M.clamp(o.dim || 0, 0, 1);
    const gridAlpha = o.gridAlpha === undefined ? 0.04 : o.gridAlpha;

    ctx.save();

    // Base dark-mode desktop fill (#1e1e1e, shifting subtly darker crimson when corrupted)
    ctx.fillStyle = corruption > 0.001 ? lerpColor('#1e1e1e', '#1a1113', corruption * 0.85) : '#1e1e1e';
    ctx.fillRect(-BLEED, -BLEED, WIDTH + BLEED * 2, HEIGHT + BLEED * 2);

    // Subtle center ambient desktop illumination (keeps dark-mode depth crisp)
    const centerGlow = ctx.createRadialGradient(WIDTH * 0.5, HEIGHT * 0.45, 60, WIDTH * 0.5, HEIGHT * 0.48, 980);
    if (corruption > 0.01) {
      centerGlow.addColorStop(0, 'rgba(62, 26, 32, ' + (0.28 * corruption + 0.06) + ')');
      centerGlow.addColorStop(0.55, 'rgba(34, 24, 28, ' + (0.14 * corruption + 0.05) + ')');
      centerGlow.addColorStop(1, 'rgba(12, 12, 14, 0.42)');
    } else {
      centerGlow.addColorStop(0, 'rgba(54, 58, 68, 0.14)');
      centerGlow.addColorStop(0.55, 'rgba(36, 38, 44, 0.06)');
      centerGlow.addColorStop(1, 'rgba(10, 10, 12, 0.36)');
    }
    ctx.fillStyle = centerGlow;
    ctx.fillRect(-BLEED, -BLEED, WIDTH + BLEED * 2, HEIGHT + BLEED * 2);

    // Subtle geometric dark wallpaper facets (abstract minimalist OS wallpaper, extended into bleed)
    ctx.save();
    ctx.globalAlpha = 0.035;
    ctx.fillStyle = '#ffffff';
    ctx.beginPath();
    ctx.moveTo(-BLEED, -BLEED);
    ctx.lineTo(853, -BLEED);
    ctx.lineTo(117, HEIGHT + BLEED);
    ctx.lineTo(-BLEED, HEIGHT + BLEED);
    ctx.closePath();
    ctx.fill();

    ctx.globalAlpha = 0.024;
    ctx.beginPath();
    ctx.moveTo(WIDTH + BLEED, -BLEED);
    ctx.lineTo(1091, -BLEED);
    ctx.lineTo(1809, HEIGHT + BLEED);
    ctx.lineTo(WIDTH + BLEED, HEIGHT + BLEED);
    ctx.closePath();
    ctx.fill();

    // Subtle concentric wallpaper arc centered behind main stage
    ctx.strokeStyle = corruption > 0.05 ? 'rgba(230, 57, 70, ' + (0.06 * corruption) + ')' : 'rgba(255,255,255,0.03)';
    ctx.lineWidth = 1.5;
    ctx.globalAlpha = 1;
    ctx.beginPath();
    ctx.arc(WIDTH * 0.5, HEIGHT * 0.46, 360, 0, Math.PI * 2);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(WIDTH * 0.5, HEIGHT * 0.46, 560, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();

    // Subtle crisp pixel grid (extended across overscan bleed)
    if (gridAlpha > 0.001) {
      ctx.save();
      ctx.strokeStyle = corruption > 0.15
        ? 'rgba(230, 57, 70, ' + (gridAlpha * (0.4 + corruption * 1.1)) + ')'
        : 'rgba(255, 255, 255, ' + gridAlpha + ')';
      ctx.lineWidth = 1;
      const step = 64;
      const startX = Math.floor(-BLEED / step) * step;
      const startY = Math.floor(-BLEED / step) * step;
      ctx.beginPath();
      for (let gx = startX; gx <= WIDTH + BLEED; gx += step) {
        ctx.moveTo(gx + 0.5, -BLEED);
        ctx.lineTo(gx + 0.5, TASKBAR_Y);
      }
      for (let gy = startY; gy < TASKBAR_Y; gy += step) {
        ctx.moveTo(-BLEED, gy + 0.5);
        ctx.lineTo(WIDTH + BLEED, gy + 0.5);
      }
      ctx.stroke();
      ctx.restore();
    }

    // Corrupted wallpaper scanline glitches & faint red tears
    if (corruption > 0.02) {
      const rng = M.createRng(701 + Math.floor(corruption * 40));
      const tearCount = Math.round(corruption * 18);
      ctx.save();
      for (let i = 0; i < tearCount; i++) {
        const ty = rng() * TASKBAR_Y;
        const th = 2 + rng() * 10;
        const tx = rng() * WIDTH;
        const tw = 60 + rng() * 340 * corruption;
        ctx.fillStyle = ERROR_RED;
        ctx.globalAlpha = (0.04 + rng() * 0.12) * corruption;
        ctx.fillRect(tx, ty, tw, th);
      }
      ctx.restore();
    }

    // Dimming overlay (e.g., transitions / focus)
    if (dim > 0.001) {
      ctx.fillStyle = 'rgba(0,0,0,' + dim + ')';
      ctx.fillRect(-BLEED, -BLEED, WIDTH + BLEED * 2, HEIGHT + BLEED * 2);
    }

    ctx.restore();
  }

  // --------------------------------------------------------------------------
  // 2. drawTaskbar(ctx, opts)
  // --------------------------------------------------------------------------
  function drawTaskbar(ctx, opts) {
    const o = opts || {};
    const corruption = M.clamp(o.corruption || 0, 0, 1);
    const deletedProgress = M.clamp(o.deletedProgress || 0, 0, 1);
    const seed = o.seed === undefined ? 1 : o.seed;
    const time = o.time || 0;

    ctx.save();

    // Base dark taskbar bar (ground plane y=1020..1080, extended into bleed for shake/pan safety)
    ctx.fillStyle = corruption > 0.01 ? lerpColor('#151518', '#1c1113', corruption * 0.7) : '#151518';
    ctx.fillRect(-BLEED, TASKBAR_Y, WIDTH + BLEED * 2, TASKBAR_H + BLEED);

    // Crisp ground-plane top edge highlight so stick figures read clearly standing on y=1020
    ctx.fillStyle = corruption > 0.15 ? lerpColor('#3a3a42', ERROR_RED, corruption * 0.55) : '#3a3a42';
    ctx.fillRect(-BLEED, TASKBAR_Y, WIDTH + BLEED * 2, 2);

    // --- Left: Abstract Start Grid Icon (2x2 clean squares) ---
    const startX = 24;
    const startY = TASKBAR_Y + 18;
    ctx.fillStyle = '#c4c4cc';
    const sq = 10;
    const gap = 3;
    roundedRectPath(ctx, startX, startY, sq, sq, 2); ctx.fill();
    roundedRectPath(ctx, startX + sq + gap, startY, sq, sq, 2); ctx.fill();
    roundedRectPath(ctx, startX, startY + sq + gap, sq, sq, 2); ctx.fill();
    roundedRectPath(ctx, startX + sq + gap, startY + sq + gap, sq, sq, 2); ctx.fill();

    // Abstract search pill (magnifying glass circle + skeleton bar, NO text)
    roundedRectPath(ctx, 68, TASKBAR_Y + 14, 150, 32, 16);
    ctx.fillStyle = '#222226';
    ctx.fill();
    ctx.strokeStyle = '#34343b';
    ctx.lineWidth = 1.2;
    ctx.stroke();

    ctx.strokeStyle = '#8b8b96';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(87, TASKBAR_Y + 29, 5.5, 0, Math.PI * 2);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(91, TASKBAR_Y + 33);
    ctx.lineTo(95, TASKBAR_Y + 37);
    ctx.stroke();
    roundedRectPath(ctx, 105, TASKBAR_Y + 27, 74, 5, 2.5);
    ctx.fillStyle = '#43434c';
    ctx.fill();

    // --- Pinned Abstract App Tiles (no letters, no red!) ---
    const appAccents = ['#52525c', '#4a6fa5', '#587d6d', '#6d5e8c', '#7a6c4c', '#506478'];
    for (let i = 0; i < appAccents.length; i++) {
      const ax = 246 + i * 54;
      const ay = TASKBAR_Y + 12;
      roundedRectPath(ctx, ax, ay, 36, 36, 8);
      ctx.fillStyle = '#242429';
      ctx.fill();
      ctx.strokeStyle = '#33333a';
      ctx.lineWidth = 1;
      ctx.stroke();

      // Abstract minimalist geometric glyph inside each tile
      ctx.fillStyle = appAccents[i];
      if (i === 0) {
        roundedRectPath(ctx, ax + 9, ay + 10, 18, 16, 3); ctx.fill();
      } else if (i === 1) {
        ctx.beginPath();
        ctx.arc(ax + 18, ay + 18, 8.5, 0, Math.PI * 2);
        ctx.fill();
      } else if (i === 2) {
        roundedRectPath(ctx, ax + 8, ay + 10, 20, 4, 2); ctx.fill();
        roundedRectPath(ctx, ax + 8, ay + 17, 15, 4, 2); ctx.fill();
        roundedRectPath(ctx, ax + 8, ay + 24, 18, 4, 2); ctx.fill();
      } else if (i === 3) {
        ctx.beginPath();
        ctx.moveTo(ax + 18, ay + 8);
        ctx.lineTo(ax + 28, ay + 18);
        ctx.lineTo(ax + 18, ay + 28);
        ctx.lineTo(ax + 8, ay + 18);
        ctx.closePath();
        ctx.fill();
      } else if (i === 4) {
        roundedRectPath(ctx, ax + 8, ay + 12, 20, 14, 2.5); ctx.fill();
        roundedRectPath(ctx, ax + 8, ay + 9, 9, 4, 1.5); ctx.fill();
      } else {
        roundedRectPath(ctx, ax + 9, ay + 11, 7, 14, 2); ctx.fill();
        roundedRectPath(ctx, ax + 20, ay + 11, 7, 14, 2); ctx.fill();
      }

      // Active indicator pip on first 3 apps
      if (i < 3) {
        roundedRectPath(ctx, ax + 13, TASKBAR_Y + 52, 10, 3, 1.5);
        ctx.fillStyle = '#7c7c88';
        ctx.fill();
      }
    }

    // --- Right: System Tray Abstract Pips (NO readable clock digits/words!) ---
    const trayBaseX = WIDTH - 208;
    // Signal bars
    ctx.fillStyle = '#8d8d98';
    for (let b = 0; b < 4; b++) {
      const bh = 5 + b * 3.5;
      roundedRectPath(ctx, trayBaseX + b * 6, TASKBAR_Y + 37 - bh, 4, bh, 1);
      ctx.fill();
    }
    // Volume speaker wedge
    ctx.beginPath();
    ctx.moveTo(trayBaseX + 38, TASKBAR_Y + 26);
    ctx.lineTo(trayBaseX + 44, TASKBAR_Y + 26);
    ctx.lineTo(trayBaseX + 50, TASKBAR_Y + 21);
    ctx.lineTo(trayBaseX + 50, TASKBAR_Y + 39);
    ctx.lineTo(trayBaseX + 44, TASKBAR_Y + 34);
    ctx.lineTo(trayBaseX + 38, TASKBAR_Y + 34);
    ctx.closePath();
    ctx.fill();
    // Battery pill
    roundedRectPath(ctx, trayBaseX + 64, TASKBAR_Y + 23, 24, 13, 3);
    ctx.strokeStyle = '#8d8d98';
    ctx.lineWidth = 1.6;
    ctx.stroke();
    roundedRectPath(ctx, trayBaseX + 67, TASKBAR_Y + 26, 15, 7, 1.5);
    ctx.fillStyle = '#a1a1ad';
    ctx.fill();
    ctx.fillRect(trayBaseX + 89, TASKBAR_Y + 26.5, 2.5, 6);

    // Abstract clock placeholder bars (two sleek horizontal bars — ZERO text)
    roundedRectPath(ctx, WIDTH - 94, TASKBAR_Y + 21, 56, 6, 3);
    ctx.fillStyle = '#9a9aa6';
    ctx.fill();
    roundedRectPath(ctx, WIDTH - 86, TASKBAR_Y + 33, 42, 4.5, 2);
    ctx.fillStyle = '#5c5c66';
    ctx.fill();

    // --- Corruption glitch overlay on taskbar ---
    if (corruption > 0.01) {
      const rng = M.createRng(seed * 73 + Math.floor(time * 8) * 19 + 5);
      const glitchBars = Math.round(corruption * 18);
      for (let i = 0; i < glitchBars; i++) {
        const gx = rng() * WIDTH;
        const gw = 18 + rng() * 140 * corruption;
        const gy = TASKBAR_Y + rng() * (TASKBAR_H - 6);
        const gh = 2 + rng() * 8;
        ctx.fillStyle = ERROR_RED;
        ctx.globalAlpha = (0.3 + rng() * 0.55) * corruption;
        ctx.fillRect(gx, gy, gw, gh);
      }
      ctx.globalAlpha = 1;
    }

    // --- Pixel-erasing / eating chunks as deletedProgress ramps 0..1 ---
    if (deletedProgress > 0.005) {
      const rng = M.createRng(seed * 131 + 29);
      const cols = 32;
      const colW = WIDTH / cols;
      for (let c = 0; c < cols; c++) {
        // Deterministic eat threshold per column (eats jaggedly from center/right & random bites)
        const centerBias = 1 - Math.abs((c + 0.5) / cols - 0.55) * 0.9;
        const threshold = M.clamp(rng() * 0.72 + (1 - centerBias) * 0.25, 0.04, 0.95);
        if (deletedProgress > threshold) {
          const eatAmt = M.clamp((deletedProgress - threshold) * 4.5, 0, 1);
          const bx = c * colW;
          const bh = TASKBAR_H * (0.45 + 0.55 * eatAmt);
          const by = TASKBAR_Y + (rng() < 0.5 ? 0 : TASKBAR_H - bh);

          // Void hole where taskbar is deleted
          ctx.fillStyle = '#09090b';
          ctx.fillRect(bx, by, colW + 1, bh);

          // Glowing red corruption fringe along deleted edge
          ctx.fillStyle = ERROR_RED;
          ctx.globalAlpha = 0.75 * (1 - eatAmt * 0.35);
          ctx.fillRect(bx, by, colW + 1, 3);
          ctx.fillRect(bx, by + bh - 3, colW + 1, 3);
          if (rng() < 0.6) {
            ctx.fillRect(bx + rng() * colW * 0.6, by + rng() * bh, 8 + rng() * 18, 4);
          }
          ctx.globalAlpha = 1;
        }
      }
    }

    ctx.restore();
  }

  // --------------------------------------------------------------------------
  // 3. drawCursor(ctx, x, y, opts)
  // --------------------------------------------------------------------------
  function drawCursor(ctx, x, y, opts) {
    const o = opts || {};
    const style = o.style || 'arrow';
    const blinkOn = o.blinkOn === undefined ? true : Boolean(o.blinkOn);
    const scale = o.scale === undefined ? 1 : o.scale;
    const press = M.clamp(o.press || 0, 0, 1);

    ctx.save();
    ctx.translate(x, y);

    if (style === 'ibeam') {
      if (!blinkOn) {
        ctx.restore();
        return;
      }
      ctx.scale(scale, scale);

      // Subtle soft white halo so cursor pops cleanly on #000000 black screen
      ctx.fillStyle = 'rgba(255, 255, 255, 0.22)';
      roundedRectPath(ctx, -6, -32, 12, 64, 4);
      ctx.fill();

      // Crisp pure-white vertical bar cursor
      ctx.fillStyle = '#ffffff';
      roundedRectPath(ctx, -2.5, -28, 5, 56, 2);
      ctx.fill();
      ctx.restore();
      return;
    }

    // Click ripple ring when press > 0
    if (press > 0.01) {
      ctx.save();
      ctx.strokeStyle = 'rgba(255, 255, 255, ' + (0.75 * (1 - press * 0.6)) + ')';
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.arc(0, 0, 8 + press * 26, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }

    const s = scale * (1 - press * 0.14);
    ctx.scale(s, s);

    if (style === 'pointer') {
      // Sleek vector pointing hand/chevron cursor
      ctx.lineJoin = 'round';
      ctx.lineCap = 'round';
      ctx.fillStyle = '#ffffff';
      ctx.strokeStyle = '#111115';
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.lineTo(0, 18);
      ctx.lineTo(-5, 14);
      ctx.lineTo(-8, 17);
      ctx.lineTo(1, 29);
      ctx.lineTo(13, 29);
      ctx.lineTo(16, 17);
      ctx.lineTo(14, 11);
      ctx.lineTo(6, 11);
      ctx.lineTo(6, 0);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    } else {
      // Classic crisp vector OS arrow cursor (hotspot at 0,0)
      ctx.lineJoin = 'round';
      ctx.lineCap = 'round';

      // Subtle shadow
      ctx.fillStyle = 'rgba(0,0,0,0.4)';
      ctx.beginPath();
      ctx.moveTo(2, 3);
      ctx.lineTo(2, 31);
      ctx.lineTo(9.5, 24);
      ctx.lineTo(14.5, 34);
      ctx.lineTo(19, 32);
      ctx.lineTo(14, 22);
      ctx.lineTo(23, 22);
      ctx.closePath();
      ctx.fill();

      ctx.fillStyle = '#ffffff';
      ctx.strokeStyle = '#111115';
      ctx.lineWidth = 2.4;
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.lineTo(0, 28);
      ctx.lineTo(7.5, 21);
      ctx.lineTo(12.5, 31);
      ctx.lineTo(17, 29);
      ctx.lineTo(12, 19);
      ctx.lineTo(21, 19);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    }

    ctx.restore();
  }

  // --------------------------------------------------------------------------
  // 4. drawFolderIcon(ctx, x, y, opts) — Centered at (x, y)
  // --------------------------------------------------------------------------
  function drawFolderIcon(ctx, x, y, opts) {
    const o = opts || {};
    const scale = o.scale === undefined ? 1 : o.scale;
    const highlight = M.clamp(o.highlight || 0, 0, 1);
    const corrupt = M.clamp(o.corrupt || 0, 0, 1);
    const rotation = o.rotation || 0;
    const baseColor = o.color || '#e0a943';
    const alpha = M.clamp(o.alpha === undefined ? 1 : o.alpha, 0, 1);

    if (alpha <= 0.001 || scale <= 0.001) return;

    const w = 68;
    const h = 50;
    const drawColor = corrupt > 0.01 ? lerpColor(baseColor, ERROR_RED, corrupt * 0.85) : baseColor;
    const backColor = corrupt > 0.01 ? lerpColor('#b8852b', '#9e1c26', corrupt * 0.85) : lerpColor(baseColor, '#000000', 0.24);

    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.translate(x, y);
    if (rotation) ctx.rotate(rotation);
    ctx.scale(scale, scale);

    // Highlight glow halo (great for Qwen's glowing folder bridge)
    if (highlight > 0.01) {
      ctx.save();
      ctx.globalAlpha = alpha * highlight * 0.48;
      ctx.fillStyle = corrupt > 0.3 ? ERROR_RED : baseColor;
      roundedRectPath(ctx, -w * 0.5 - 7, -h * 0.5 - 7, w + 14, h + 14, 12);
      ctx.fill();
      ctx.restore();
    }

    // Back flap & folder tab
    ctx.fillStyle = backColor;
    ctx.beginPath();
    ctx.moveTo(-w * 0.5, -h * 0.5 + 4);
    ctx.quadraticCurveTo(-w * 0.5, -h * 0.5, -w * 0.5 + 5, -h * 0.5);
    ctx.lineTo(-w * 0.5 + 24, -h * 0.5);
    ctx.lineTo(-w * 0.5 + 31, -h * 0.5 + 8);
    ctx.lineTo(w * 0.5 - 5, -h * 0.5 + 8);
    ctx.quadraticCurveTo(w * 0.5, -h * 0.5 + 8, w * 0.5, -h * 0.5 + 13);
    ctx.lineTo(w * 0.5, h * 0.5 - 5);
    ctx.quadraticCurveTo(w * 0.5, h * 0.5, w * 0.5 - 5, h * 0.5);
    ctx.lineTo(-w * 0.5 + 5, h * 0.5);
    ctx.quadraticCurveTo(-w * 0.5, h * 0.5, -w * 0.5, h * 0.5 - 5);
    ctx.closePath();
    ctx.fill();

    // Subtle crisp paper edge peeking inside
    ctx.fillStyle = corrupt > 0.3 ? '#ffd6d9' : '#f1f1f5';
    roundedRectPath(ctx, -w * 0.5 + 6, -h * 0.5 + 11, w - 12, 7, 2);
    ctx.fill();

    // Front folder face
    ctx.fillStyle = drawColor;
    roundedRectPath(ctx, -w * 0.5, -h * 0.5 + 15, w, h - 15, 6);
    ctx.fill();

    // Crisp top bevel highlight line
    ctx.fillStyle = 'rgba(255,255,255,0.28)';
    ctx.fillRect(-w * 0.5 + 4, -h * 0.5 + 16, w - 8, 2.5);

    if (highlight > 0.01) {
      ctx.strokeStyle = '#ffffff';
      ctx.globalAlpha = alpha * highlight * 0.85;
      ctx.lineWidth = 2.2;
      roundedRectPath(ctx, -w * 0.5, -h * 0.5 + 15, w, h - 15, 6);
      ctx.stroke();
      ctx.globalAlpha = alpha;
    }

    // Abstract label skeleton bar below folder (NO text!)
    roundedRectPath(ctx, -20, h * 0.5 + 8, 40, 5, 2.5);
    ctx.fillStyle = corrupt > 0.2 ? ERROR_RED : 'rgba(220, 220, 228, 0.45)';
    ctx.fill();

    // Corruption cracks / glitch bites
    if (corrupt > 0.05) {
      ctx.fillStyle = '#09090b';
      ctx.fillRect(-w * 0.3, -2, 16 * corrupt, 6);
      ctx.fillStyle = ERROR_RED;
      ctx.fillRect(w * 0.05, 5, 24 * corrupt, 4);
      ctx.strokeStyle = '#ffffff';
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(-12, -8);
      ctx.lineTo(2, 4);
      ctx.lineTo(-4, 18);
      ctx.stroke();
    }

    ctx.restore();
  }

  // --------------------------------------------------------------------------
  // 5. drawWindow(ctx, win) — Top-left (x, y, w, h), pivots scale/rot at center
  // --------------------------------------------------------------------------
  function drawWindow(ctx, win) {
    if (!win) return;
    const x = win.x === undefined ? 650 : win.x;
    const y = win.y === undefined ? 200 : win.y;
    const w = win.w === undefined ? 620 : win.w;
    const h = win.h === undefined ? 360 : win.h;
    const titleText = win.titleText || '';
    const accent = win.accent || '#3c3c3c';
    const bg = win.bg || '#252526';
    const alpha = M.clamp(win.alpha === undefined ? 1 : win.alpha, 0, 1);
    const scale = win.scale === undefined ? 1 : win.scale;
    const rot = win.rot || 0;
    const shatter = M.clamp(win.shatter || 0, 0, 1);
    const seed = win.seed === undefined ? 1 : win.seed;
    const bodyType = win.bodyType || 'blank';
    const errorPulse = M.clamp(win.errorPulse || 0, 0, 1);
    const corrupt = M.clamp(win.corrupt || 0, 0, 1);

    if (alpha <= 0.001 || scale <= 0.001) return;

    const cx = win.centered ? x : x + w * 0.5;
    const cy = win.centered ? y : y + h * 0.5;
    const left = -w * 0.5;
    const top = -h * 0.5;
    const titleBarH = Math.min(38, Math.max(28, h * 0.16));
    const isError = bodyType === 'error';

    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.translate(cx, cy);
    if (rot) ctx.rotate(rot);
    ctx.scale(scale, scale);

    // Subtle elevation drop shadow (or menacing red glow for error window)
    if (isError) {
      const glowSpread = 16 + errorPulse * 24;
      ctx.save();
      ctx.globalAlpha = alpha * (0.32 + errorPulse * 0.35);
      ctx.fillStyle = ERROR_RED;
      roundedRectPath(ctx, left - glowSpread * 0.5, top - glowSpread * 0.5, w + glowSpread, h + glowSpread, 16);
      ctx.fill();
      ctx.restore();
    } else {
      ctx.fillStyle = 'rgba(0, 0, 0, 0.42)';
      roundedRectPath(ctx, left + 4, top + 8, w, h, 10);
      ctx.fill();
    }

    // Window body background
    ctx.save();
    roundedRectPath(ctx, left, top, w, h, 10);
    ctx.clip();

    ctx.fillStyle = isError ? '#1d1214' : (corrupt > 0.05 ? lerpColor(bg, '#241316', corrupt) : bg);
    ctx.fillRect(left, top, w, h);

    // Title bar strip
    ctx.fillStyle = isError
      ? lerpColor('#351519', ERROR_RED, 0.25 + errorPulse * 0.25)
      : (corrupt > 0.1 ? lerpColor('#2d2d30', '#3d191e', corrupt) : '#2d2d30');
    ctx.fillRect(left, top, w, titleBarH);

    // Accent strip along very top edge
    if (isError || bodyType === 'title' || accent !== '#3c3c3c') {
      ctx.fillStyle = isError ? ERROR_RED : accent;
      ctx.fillRect(left, top, w, 3);
    }

    // Title bar divider
    ctx.fillStyle = isError ? 'rgba(230,57,70,0.55)' : '#3d3d44';
    ctx.fillRect(left, top + titleBarH - 1, w, 1.5);

    // 3 window control circles on top-right (STRICTLY NO RED unless bodyType==='error'!)
    const dotY = top + titleBarH * 0.5;
    const dotR = 5.2;
    const dotColors = isError
      ? ['#8f232c', '#b82935', ERROR_RED]
      : ['#4b4b53', '#5a5a64', '#6d6d78'];
    for (let d = 0; d < 3; d++) {
      const dx = left + w - 18 - (2 - d) * 18;
      ctx.fillStyle = dotColors[d];
      ctx.beginPath();
      ctx.arc(dx, dotY, dotR, 0, Math.PI * 2);
      ctx.fill();
    }

    // Left title bar abstract icon + stub bar (no text!)
    ctx.fillStyle = isError ? ERROR_RED : '#55555e';
    roundedRectPath(ctx, left + 14, dotY - 5, 10, 10, 2.5);
    ctx.fill();
    roundedRectPath(ctx, left + 31, dotY - 3, Math.min(92, w * 0.22), 6, 3);
    ctx.fillStyle = isError ? 'rgba(230,57,70,0.6)' : '#484851';
    ctx.fill();

    // --- Window Body Content ---
    const bodyTop = top + titleBarH;
    const bodyH = h - titleBarH;

    if (bodyType === 'title') {
      // ONLY allowed English text in UI: "BEST AI WINS"
      const displayStr = titleText || 'BEST AI WINS';
      const fontSize = Math.round(M.clamp(Math.min(w * 0.088, bodyH * 0.44), 24, 62));

      // Subtle inner stage glow
      const tGrad = ctx.createRadialGradient(0, bodyTop + bodyH * 0.5, 10, 0, bodyTop + bodyH * 0.5, w * 0.45);
      tGrad.addColorStop(0, 'rgba(255, 255, 255, 0.055)');
      tGrad.addColorStop(1, 'rgba(255, 255, 255, 0)');
      ctx.fillStyle = tGrad;
      ctx.fillRect(left, bodyTop, w, bodyH);

      ctx.font = '900 ' + fontSize + 'px "Segoe UI", "Inter", system-ui, -apple-system, sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillStyle = '#f4f4f7';
      const textY = bodyTop + bodyH * 0.48;
      ctx.fillText(displayStr, 0, textY);

      // Subtle crisp accent bar underneath + sleek cursor pip at text right
      const metrics = ctx.measureText(displayStr);
      const tw = metrics.width;
      roundedRectPath(ctx, -tw * 0.46, textY + fontSize * 0.58, tw * 0.92, 4, 2);
      ctx.fillStyle = accent === '#3c3c3c' ? '#60a5fa' : accent;
      ctx.fill();

      // Blinking-style crisp text cursor accent bar right of text
      roundedRectPath(ctx, tw * 0.5 + 10, textY - fontSize * 0.42, 4, fontSize * 0.82, 2);
      ctx.fillStyle = '#ffffff';
      ctx.globalAlpha = alpha * 0.85;
      ctx.fill();
      ctx.globalAlpha = alpha;
    } else if (bodyType === 'error') {
      // Menacing bold #e63946 warning triangle + '!' + glitch skeleton bars (ZERO English words!)
      const triSize = Math.min(w * 0.28, bodyH * 0.56);
      const triCx = 0;
      const triCy = bodyTop + bodyH * 0.43;

      // Pulsing red halo behind triangle
      ctx.save();
      ctx.globalAlpha = alpha * (0.24 + errorPulse * 0.32);
      ctx.fillStyle = ERROR_RED;
      ctx.beginPath();
      ctx.arc(triCx, triCy, triSize * 0.95, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      // Bold warning triangle
      ctx.save();
      ctx.translate(triCx, triCy);
      ctx.beginPath();
      ctx.moveTo(0, -triSize * 0.62);
      ctx.lineTo(triSize * 0.68, triSize * 0.48);
      ctx.lineTo(-triSize * 0.68, triSize * 0.48);
      ctx.closePath();
      ctx.fillStyle = ERROR_RED;
      ctx.fill();
      ctx.strokeStyle = '#ff8a93';
      ctx.lineWidth = 3;
      ctx.lineJoin = 'round';
      ctx.stroke();

      // Crisp '!' glyph inside triangle
      ctx.fillStyle = '#180c0e';
      roundedRectPath(ctx, -triSize * 0.08, -triSize * 0.28, triSize * 0.16, triSize * 0.42, 4);
      ctx.fill();
      ctx.beginPath();
      ctx.arc(0, triSize * 0.28, triSize * 0.09, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      // Glitchy abstract error skeleton bars underneath (no words!)
      const rng = M.createRng(seed * 41 + Math.round(errorPulse * 10));
      const barY0 = bodyTop + bodyH * 0.77;
      for (let r = 0; r < 2; r++) {
        const bw = w * (r === 0 ? 0.54 : 0.36);
        const shift = (rng() - 0.5) * 14 * (0.4 + errorPulse);
        roundedRectPath(ctx, -bw * 0.5 + shift, barY0 + r * 16, bw, 7, 3);
        ctx.fillStyle = r === 0 ? ERROR_RED : 'rgba(230, 57, 70, 0.55)';
        ctx.fill();
      }

      // Subtle hazard stripes along bottom edge
      ctx.save();
      ctx.fillStyle = 'rgba(230, 57, 70, 0.22)';
      const stripeY = top + h - 10;
      for (let sx = left - 20; sx < left + w + 20; sx += 26) {
        ctx.beginPath();
        ctx.moveTo(sx, stripeY + 10);
        ctx.lineTo(sx + 10, stripeY);
        ctx.lineTo(sx + 20, stripeY);
        ctx.lineTo(sx + 10, stripeY + 10);
        ctx.closePath();
        ctx.fill();
      }
      ctx.restore();
    } else if (bodyType === 'browser') {
      // Sleek abstract browser address bar + dark content skeleton blocks
      const navY = bodyTop + 10;
      ctx.fillStyle = '#1d1d21';
      ctx.fillRect(left, bodyTop, w, 34);
      roundedRectPath(ctx, left + 56, navY - 2, w - 92, 20, 10);
      ctx.fillStyle = '#2a2a30';
      ctx.fill();
      // Back/forward pips
      ctx.fillStyle = '#4e4e58';
      ctx.beginPath(); ctx.arc(left + 20, navY + 8, 4, 0, Math.PI * 2); ctx.fill();
      ctx.beginPath(); ctx.arc(left + 36, navY + 8, 4, 0, Math.PI * 2); ctx.fill();
      // URL skeleton bar
      roundedRectPath(ctx, left + 70, navY + 5, Math.min(180, w * 0.38), 5, 2.5);
      ctx.fillStyle = '#4b4b54';
      ctx.fill();

      // Content card skeletons
      const contentTop = bodyTop + 48;
      const pad = 18;
      roundedRectPath(ctx, left + pad, contentTop, w - pad * 2, Math.max(24, bodyH * 0.28), 6);
      ctx.fillStyle = '#2c2c32';
      ctx.fill();
      const colW = (w - pad * 3) * 0.5;
      const cardY = contentTop + Math.max(24, bodyH * 0.28) + 12;
      const cardH = Math.max(20, top + h - cardY - pad);
      if (cardH > 16) {
        roundedRectPath(ctx, left + pad, cardY, colW, cardH, 6);
        ctx.fillStyle = '#2a2a30';
        ctx.fill();
        roundedRectPath(ctx, left + pad * 2 + colW, cardY, colW, cardH, 6);
        ctx.fill();
      }
    } else {
      // 'blank' — minimalist dark-mode app wireframe (no words!)
      const sideW = Math.min(86, w * 0.22);
      ctx.fillStyle = '#202024';
      ctx.fillRect(left, bodyTop, sideW, bodyH);
      ctx.fillStyle = '#313138';
      ctx.fillRect(left + sideW, bodyTop, 1, bodyH);

      // Sidebar skeleton bars
      for (let i = 0; i < 4; i++) {
        const sy = bodyTop + 18 + i * 22;
        if (sy + 10 > top + h - 10) break;
        roundedRectPath(ctx, left + 14, sy, sideW - 28, 7, 3.5);
        ctx.fillStyle = i === 0 ? '#484852' : '#32323a';
        ctx.fill();
      }

      // Main pane abstract skeleton lines
      const mainX = left + sideW + 20;
      const mainW = w - sideW - 40;
      if (mainW > 30) {
        roundedRectPath(ctx, mainX, bodyTop + 20, mainW * 0.55, 10, 4);
        ctx.fillStyle = '#3b3b44';
        ctx.fill();
        for (let l = 0; l < 4; l++) {
          const ly = bodyTop + 44 + l * 18;
          if (ly + 8 > top + h - 14) break;
          const lw = mainW * (l === 3 ? 0.45 : l === 1 ? 0.88 : 0.72);
          roundedRectPath(ctx, mainX, ly, lw, 6, 3);
          ctx.fillStyle = '#303038';
          ctx.fill();
        }
      }
    }

    // Corruption glitch slices inside window
    if (corrupt > 0.04) {
      const rng = M.createRng(seed * 67 + Math.floor(corrupt * 30));
      const slices = Math.round(corrupt * 10);
      for (let i = 0; i < slices; i++) {
        const sy = top + rng() * h;
        const sh = 3 + rng() * 14;
        const sx = left + rng() * w * 0.6;
        const sw = 30 + rng() * w * 0.5;
        ctx.fillStyle = rng() < 0.75 ? ERROR_RED : '#09090b';
        ctx.globalAlpha = alpha * (0.28 + rng() * 0.55) * corrupt;
        ctx.fillRect(sx, sy, sw, sh);
      }
      ctx.globalAlpha = alpha;
    }

    ctx.restore(); // end body clip

    // Crisp outer window border
    roundedRectPath(ctx, left, top, w, h, 10);
    ctx.strokeStyle = isError
      ? ERROR_RED
      : (corrupt > 0.15 ? lerpColor('#44444d', ERROR_RED, corrupt) : '#44444d');
    ctx.lineWidth = isError ? 3 : 2;
    ctx.stroke();

    // --- Dramatic Shatter Glass Cracks & Flying Broken Border Shards ---
    if (shatter > 0.005) {
      const rng = M.createRng(seed * 149 + 11);

      // Impact origin in local window coordinates
      let sx = left + w * 0.14;
      let sy = 0;
      if (win.shatterPoint) {
        // Support either local offset or world coordinate smoothly
        if (Math.abs(win.shatterPoint.x) <= w && Math.abs(win.shatterPoint.y) <= h && win.shatterPoint.local) {
          sx = win.shatterPoint.x;
          sy = win.shatterPoint.y;
        } else {
          sx = M.clamp(win.shatterPoint.x - cx, left, left + w);
          sy = M.clamp(win.shatterPoint.y - cy, top, top + h);
        }
      }

      // Jagged impact bite punched through the border
      const holeR = 26 + shatter * 22;
      ctx.save();
      ctx.fillStyle = '#18181b';
      ctx.beginPath();
      const holePts = 9;
      for (let i = 0; i < holePts; i++) {
        const a = (i / holePts) * Math.PI * 2;
        const rad = holeR * (0.55 + rng() * 0.55);
        const hx = sx + Math.cos(a) * rad;
        const hy = sy + Math.sin(a) * rad;
        if (i === 0) ctx.moveTo(hx, hy);
        else ctx.lineTo(hx, hy);
      }
      ctx.closePath();
      ctx.fill();

      // Spiderweb fracture lines across glass & frame
      ctx.strokeStyle = 'rgba(235, 242, 255, ' + (0.85 * (1 - shatter * 0.35)) + ')';
      ctx.lineWidth = 2;
      const crackRays = 11;
      for (let c = 0; c < crackRays; c++) {
        const ang = (c / crackRays) * Math.PI * 2 + (rng() - 0.5) * 0.35;
        const maxLen = (70 + rng() * Math.min(w, h) * 0.55) * M.easeOutCubic(Math.min(1, shatter * 2.2));
        ctx.beginPath();
        ctx.moveTo(sx, sy);
        let px = sx;
        let py = sy;
        const segs = 4;
        for (let s = 1; s <= segs; s++) {
          const stepLen = maxLen / segs;
          const jitter = (rng() - 0.5) * 0.45;
          px += Math.cos(ang + jitter) * stepLen;
          py += Math.sin(ang + jitter) * stepLen;
          px = M.clamp(px, left + 2, left + w - 2);
          py = M.clamp(py, top + 2, top + h - 2);
          ctx.lineTo(px, py);
        }
        ctx.stroke();
      }

      // Flying broken glass & border shards
      const shardCount = 18;
      const tFly = M.easeOutCubic(shatter);
      for (let i = 0; i < shardCount; i++) {
        const ang = (rng() - 0.5) * Math.PI * 1.5; // bursts outward dynamically
        const speed = 110 + rng() * 340;
        const fx = sx + Math.cos(ang) * speed * tFly;
        const fy = sy + Math.sin(ang) * speed * tFly + 260 * shatter * shatter;
        const sRot = (rng() - 0.5) * 10 * shatter;
        const sz = 10 + rng() * 24;
        const isFramePiece = i < 6;

        ctx.save();
        ctx.translate(fx, fy);
        ctx.rotate(sRot);
        ctx.globalAlpha = alpha * M.clamp(1.15 - shatter * 0.85, 0, 1);

        ctx.beginPath();
        if (isFramePiece) {
          // Crisp broken window border bar piece
          ctx.rect(-sz * 0.7, -4, sz * 1.4, 8);
          ctx.fillStyle = '#52525c';
          ctx.fill();
          ctx.strokeStyle = '#9ca3af';
          ctx.lineWidth = 1.4;
          ctx.stroke();
        } else {
          // Razor triangular glass shard
          ctx.moveTo(sz * 0.8, 0);
          ctx.lineTo(-sz * 0.45, sz * 0.48);
          ctx.lineTo(-sz * 0.65, -sz * 0.32);
          ctx.closePath();
          ctx.fillStyle = rng() < 0.5 ? 'rgba(220, 232, 255, 0.78)' : 'rgba(110, 120, 138, 0.85)';
          ctx.fill();
          ctx.strokeStyle = '#ffffff';
          ctx.lineWidth = 1.2;
          ctx.stroke();
        }
        ctx.restore();
      }
      ctx.restore();
    }

    ctx.restore();
  }

  // --------------------------------------------------------------------------
  // 6. drawTextBox(ctx, box) — Centered at (x, y)
  // --------------------------------------------------------------------------
  function drawTextBox(ctx, box) {
    if (!box) return;
    const x = box.x === undefined ? 960 : box.x;
    const y = box.y === undefined ? 540 : box.y;
    const w = box.w === undefined ? 180 : box.w;
    const h = box.h === undefined ? 54 : box.h;
    const rot = box.rot || 0;
    const scale = box.scale === undefined ? 1 : box.scale;
    const alpha = M.clamp(box.alpha === undefined ? 1 : box.alpha, 0, 1);
    const accent = box.accent || '#10A37F';
    const lines = Math.max(1, Math.min(6, Math.round(box.lines === undefined ? 3 : box.lines)));
    const typingProgress = M.clamp(box.typingProgress === undefined ? 1 : box.typingProgress, 0, 1);
    const corrupt = M.clamp(box.corrupt || 0, 0, 1);
    const glow = M.clamp(box.glow || 0, 0, 1);

    if (alpha <= 0.001 || scale <= 0.001) return;

    const effAccent = corrupt > 0.02 ? lerpColor(accent, ERROR_RED, corrupt * 0.9) : accent;
    const left = -w * 0.5;
    const top = -h * 0.5;

    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.translate(x, y);
    if (rot) ctx.rotate(rot);
    ctx.scale(scale, scale);

    // Optional emerald/corrupt glow halo
    if (glow > 0.01) {
      ctx.save();
      ctx.globalAlpha = alpha * glow * 0.36;
      ctx.fillStyle = effAccent;
      roundedRectPath(ctx, left - 7, top - 7, w + 14, h + 14, 12);
      ctx.fill();
      ctx.restore();
    }

    // Shadow
    ctx.fillStyle = 'rgba(0,0,0,0.35)';
    roundedRectPath(ctx, left + 2, top + 4, w, h, 8);
    ctx.fill();

    // Card background
    roundedRectPath(ctx, left, top, w, h, 8);
    ctx.fillStyle = corrupt > 0.08 ? lerpColor('#242728', '#2c1518', corrupt) : '#242728';
    ctx.fill();

    // Crisp left green accent strip (clipped neatly to card)
    ctx.save();
    roundedRectPath(ctx, left, top, w, h, 8);
    ctx.clip();
    ctx.fillStyle = effAccent;
    ctx.fillRect(left, top, 7, h);
    ctx.restore();

    // Card outline
    roundedRectPath(ctx, left, top, w, h, 8);
    ctx.strokeStyle = glow > 0.2 ? effAccent : (corrupt > 0.1 ? ERROR_RED : '#3a4240');
    ctx.lineWidth = glow > 0.2 ? 2.2 : 1.5;
    ctx.stroke();

    // Animated horizontal text-skeleton bars (ZERO words!)
    const padX = 16;
    const padY = Math.max(8, h * 0.17);
    const availW = Math.max(12, w - padX - 12);
    const availH = Math.max(8, h - padY * 2);
    const rowStep = lines > 1 ? availH / lines : availH;
    const barH = M.clamp(rowStep * 0.48, 3.5, 8);
    const totalChars = lines;
    const widthFactors = [0.88, 0.96, 0.68, 0.82, 0.91, 0.56];

    for (let i = 0; i < lines; i++) {
      const lineStart = i / totalChars;
      const lineEnd = (i + 1) / totalChars;
      const lineProg = M.clamp((typingProgress - lineStart) / (lineEnd - lineStart), 0, 1);
      if (lineProg <= 0.01) continue;

      const maxLineW = availW * widthFactors[i % widthFactors.length];
      const curW = Math.max(4, maxLineW * lineProg);
      const ly = top + padY + i * rowStep + (rowStep - barH) * 0.5;

      roundedRectPath(ctx, left + padX, ly, curW, barH, barH * 0.5);
      ctx.fillStyle = corrupt > 0.25
        ? lerpColor('#8ca8a0', ERROR_RED, corrupt)
        : (i === 0 ? '#b7d4cb' : '#6c807a');
      ctx.fill();

      // Tiny typing caret on active line
      if (lineProg > 0.05 && lineProg < 0.98) {
        ctx.fillStyle = effAccent;
        ctx.fillRect(left + padX + curW + 3, ly - 1, 2.5, barH + 2);
      }
    }

    // Glitch tear if corrupted
    if (corrupt > 0.15) {
      ctx.fillStyle = ERROR_RED;
      ctx.globalAlpha = alpha * corrupt * 0.75;
      ctx.fillRect(left + w * 0.25, top + h * 0.3, w * 0.5 * corrupt, 5);
      ctx.fillStyle = '#09090b';
      ctx.fillRect(left + w * 0.55, top + h * 0.6, w * 0.3 * corrupt, 7);
    }

    ctx.restore();
  }

  // --------------------------------------------------------------------------
  // 7. drawBrowserTab(ctx, tab) — Centered at (x, y)
  // --------------------------------------------------------------------------
  function drawBrowserTab(ctx, tab) {
    if (!tab) return;
    const x = tab.x === undefined ? 960 : tab.x;
    const y = tab.y === undefined ? 540 : tab.y;
    const w = tab.w === undefined ? 154 : tab.w;
    const h = tab.h === undefined ? 36 : tab.h;
    const rot = tab.rot || 0;
    const scale = tab.scale === undefined ? 1 : tab.scale;
    const alpha = M.clamp(tab.alpha === undefined ? 1 : tab.alpha, 0, 1);
    const color = tab.color || '#4285F4';
    const faviconSeed = tab.faviconSeed === undefined ? 1 : tab.faviconSeed;
    const closed = M.clamp(tab.closed || 0, 0, 1);
    const shieldGlow = M.clamp(tab.shieldGlow || 0, 0, 1);

    if (alpha <= 0.001 || scale <= 0.001 || closed >= 0.995) return;

    // Animate crunch/close as closed ramps 0 -> 1
    const closeScaleX = 1 - M.easeInCubic(closed) * 0.88;
    const closeScaleY = 1 - M.easeInQuad(closed) * 0.55;
    const effAlpha = alpha * (1 - M.easeInCubic(closed));
    const left = -w * 0.5;
    const top = -h * 0.5;

    ctx.save();
    ctx.globalAlpha = effAlpha;
    ctx.translate(x, y);
    if (rot) ctx.rotate(rot);
    ctx.scale(scale * closeScaleX, scale * closeScaleY);

    // Shield glow halo when Gemini snaps tabs into a protective wall
    if (shieldGlow > 0.01) {
      ctx.save();
      ctx.globalAlpha = effAlpha * shieldGlow * 0.45;
      ctx.fillStyle = color;
      roundedRectPath(ctx, left - 6, top - 6, w + 12, h + 12, 11);
      ctx.fill();
      ctx.restore();
    }

    // Subtle shadow
    ctx.fillStyle = 'rgba(0,0,0,0.34)';
    roundedRectPath(ctx, left + 2, top + 3, w, h, 8);
    ctx.fill();

    // Tab body
    roundedRectPath(ctx, left, top, w, h, 8);
    ctx.fillStyle = shieldGlow > 0.1
      ? lerpColor('#272930', '#1e3252', shieldGlow * 0.75)
      : '#272930';
    ctx.fill();

    // Top colored browser tab indicator strip
    ctx.save();
    roundedRectPath(ctx, left, top, w, h, 8);
    ctx.clip();
    ctx.fillStyle = closed > 0.15 ? ERROR_RED : color;
    ctx.fillRect(left, top, w, 3.5);
    ctx.restore();

    // Outer crisp stroke
    roundedRectPath(ctx, left, top, w, h, 8);
    ctx.strokeStyle = closed > 0.15
      ? ERROR_RED
      : (shieldGlow > 0.1 ? lerpColor('#474c5a', '#93c5fd', shieldGlow) : '#424654');
    ctx.lineWidth = shieldGlow > 0.1 ? 2.2 : 1.4;
    ctx.stroke();

    // Tiny deterministic geometric favicon (circle / diamond / square / 4-pt star)
    const rng = M.createRng(faviconSeed * 59 + 3);
    const favType = Math.floor(rng() * 4);
    const fx = left + 16;
    const fy = 1;
    const fr = Math.min(6.5, h * 0.22);
    ctx.fillStyle = closed > 0.15 ? ERROR_RED : color;

    if (favType === 0) {
      ctx.beginPath();
      ctx.arc(fx, fy, fr, 0, Math.PI * 2);
      ctx.fill();
    } else if (favType === 1) {
      roundedRectPath(ctx, fx - fr, fy - fr, fr * 2, fr * 2, 2);
      ctx.fill();
    } else if (favType === 2) {
      ctx.beginPath();
      ctx.moveTo(fx, fy - fr);
      ctx.lineTo(fx + fr, fy);
      ctx.lineTo(fx, fy + fr);
      ctx.lineTo(fx - fr, fy);
      ctx.closePath();
      ctx.fill();
    } else {
      ctx.beginPath();
      ctx.moveTo(fx, fy - fr * 1.15);
      ctx.quadraticCurveTo(fx, fy, fx + fr * 1.15, fy);
      ctx.quadraticCurveTo(fx, fy, fx, fy + fr * 1.15);
      ctx.quadraticCurveTo(fx, fy, fx - fr * 1.15, fy);
      ctx.quadraticCurveTo(fx, fy, fx, fy - fr * 1.15);
      ctx.closePath();
      ctx.fill();
    }

    // Horizontal tab title stub bar (ZERO words!)
    const stubW = Math.max(16, (w - 58) * (0.55 + rng() * 0.4));
    roundedRectPath(ctx, left + 30, -2.5, stubW, 5.5, 2.75);
    ctx.fillStyle = shieldGlow > 0.2 ? '#dbeafe' : '#8e93a4';
    ctx.fill();

    // Crisp 'X' close button on right (flashes red when forcefully closed!)
    const xBtnX = left + w - 16;
    const xBtnY = 0.5;
    const xSize = 4;
    if (closed > 0.08) {
      ctx.fillStyle = ERROR_RED;
      ctx.beginPath();
      ctx.arc(xBtnX, xBtnY, 8, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.strokeStyle = closed > 0.08 ? '#ffffff' : '#808596';
    ctx.lineWidth = 1.8;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(xBtnX - xSize, xBtnY - xSize);
    ctx.lineTo(xBtnX + xSize, xBtnY + xSize);
    ctx.moveTo(xBtnX + xSize, xBtnY - xSize);
    ctx.lineTo(xBtnX - xSize, xBtnY + xSize);
    ctx.stroke();

    ctx.restore();
  }

  // --------------------------------------------------------------------------
  // 8. drawErrorCorruption(ctx, state)
  // --------------------------------------------------------------------------
  function drawErrorCorruption(ctx, state) {
    if (!state) return;
    const progress = M.clamp(state.progress === undefined ? 0 : state.progress, 0, 1);
    const shrink = M.clamp(state.shrinkToPixel || 0, 0, 1);
    if (progress <= 0.001 && shrink <= 0.001) return;
    if (shrink >= 0.999) return;

    const ox = state.originX === undefined ? 960 : state.originX;
    const oy = state.originY === undefined ? 420 : state.originY;
    const seed = state.seed === undefined ? 1 : state.seed;
    const time = state.time || 0;
    const baseRadius = state.radius > 0 ? state.radius : progress * 1250;

    // --- Collapse into a single glowing red pixel & pop out! ---
    if (shrink > 0.001) {
      ctx.save();

      // Phase A (0..0.72): Tendrils & glitch blocks pull rapidly inward into a shrinking core
      if (shrink < 0.74) {
        const pull = 1 - M.easeInCubic(shrink / 0.74);
        const curRad = baseRadius * pull;
        const rng = M.createRng(seed * 89 + Math.floor(time * 12) * 13);

        // Contracting red energy vortex ring
        ctx.strokeStyle = ERROR_RED;
        ctx.lineWidth = 3 + 5 * pull;
        ctx.globalAlpha = 0.75 * pull;
        ctx.beginPath();
        ctx.arc(ox, oy, Math.max(8, curRad * 0.42), 0, Math.PI * 2);
        ctx.stroke();

        // Pulling inward tendrils
        const arms = 12;
        for (let a = 0; a < arms; a++) {
          const ang = (a / arms) * Math.PI * 2 + shrink * 2.4;
          const armLen = curRad * (0.35 + rng() * 0.55);
          ctx.strokeStyle = ERROR_RED;
          ctx.lineWidth = Math.max(1.5, 7 * pull);
          ctx.globalAlpha = 0.85 * pull;
          ctx.beginPath();
          ctx.moveTo(ox, oy);
          const midX = ox + Math.cos(ang + 0.18) * armLen * 0.5;
          const midY = oy + Math.sin(ang + 0.18) * armLen * 0.5;
          ctx.lineTo(midX, midY);
          ctx.lineTo(ox + Math.cos(ang) * armLen, oy + Math.sin(ang) * armLen);
          ctx.stroke();
        }

        // Contracting glitch blocks
        const blocks = Math.round(28 * pull);
        for (let b = 0; b < blocks; b++) {
          const ang = rng() * Math.PI * 2;
          const dist = rng() * curRad * 0.72;
          const bx = ox + Math.cos(ang) * dist;
          const by = oy + Math.sin(ang) * dist;
          const bw = (10 + rng() * 54) * pull;
          const bh = (6 + rng() * 20) * pull;
          ctx.fillStyle = rng() < 0.8 ? ERROR_RED : '#16090b';
          ctx.globalAlpha = 0.85;
          ctx.fillRect(bx - bw * 0.5, by - bh * 0.5, bw, bh);
        }
      }

      // Phase B (0..0.90): Core red glitch square shrinks smoothly down to a SINGLE glowing red pixel!
      if (shrink < 0.92) {
        const sqSize = shrink < 0.72
          ? M.lerp(180, 6, M.easeInOutCubic(shrink / 0.72))
          : M.lerp(6, 3, (shrink - 0.72) / 0.20);

        // Soft glowing red halo around the shrinking pixel
        const haloR = Math.max(14, sqSize * 2.4);
        const hGrad = ctx.createRadialGradient(ox, oy, 1, ox, oy, haloR);
        hGrad.addColorStop(0, 'rgba(230, 57, 70, 0.95)');
        hGrad.addColorStop(0.4, 'rgba(230, 57, 70, 0.4)');
        hGrad.addColorStop(1, 'rgba(230, 57, 70, 0)');
        ctx.fillStyle = hGrad;
        ctx.beginPath();
        ctx.arc(ox, oy, haloR, 0, Math.PI * 2);
        ctx.fill();

        // Crisp glowing red square / single pixel
        ctx.fillStyle = ERROR_RED;
        ctx.fillRect(ox - sqSize * 0.5, oy - sqSize * 0.5, sqSize, sqSize);

        // Bright pinpoint hot center
        ctx.fillStyle = '#ffffff';
        ctx.globalAlpha = 0.85;
        const inner = Math.max(1.5, sqSize * 0.36);
        ctx.fillRect(ox - inner * 0.5, oy - inner * 0.5, inner, inner);
      } else {
        // Phase C (0.92..1.0): Tiny crisp pop & sparkle as the single red pixel vanishes!
        const popT = (shrink - 0.92) / 0.08;
        const fade = 1 - popT;
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 2.2 * fade;
        ctx.globalAlpha = fade;
        ctx.beginPath();
        ctx.arc(ox, oy, 4 + popT * 34, 0, Math.PI * 2);
        ctx.stroke();

        // 4 tiny clean pop sparkles
        for (let i = 0; i < 4; i++) {
          const ang = (i * Math.PI) * 0.5 + Math.PI * 0.25;
          const d = 6 + popT * 28;
          ctx.fillStyle = i % 2 === 0 ? '#ffffff' : ERROR_RED;
          ctx.fillRect(ox + Math.cos(ang) * d - 2, oy + Math.sin(ang) * d - 2, 4 * fade + 1, 4 * fade + 1);
        }
      }

      ctx.restore();
      return;
    }

    // --- Spreading Red Corruption Tendrils, Glitch Blocks & Pixel Tears ---
    ctx.save();
    const tick = Math.floor(time * 10);
    const rngStatic = M.createRng(seed * 101 + 17);
    const rngAnim = M.createRng(seed * 101 + tick * 37 + 3);

    // 1. Menacing crimson radial aura around origin
    const auraR = Math.max(40, baseRadius * 0.72);
    const aura = ctx.createRadialGradient(ox, oy, 20, ox, oy, auraR);
    aura.addColorStop(0, 'rgba(230, 57, 70, ' + (0.28 * progress) + ')');
    aura.addColorStop(0.55, 'rgba(230, 57, 70, ' + (0.11 * progress) + ')');
    aura.addColorStop(1, 'rgba(230, 57, 70, 0)');
    ctx.fillStyle = aura;
    ctx.beginPath();
    ctx.arc(ox, oy, auraR, 0, Math.PI * 2);
    ctx.fill();

    // 2. Jagged spreading corruption tendrils radiating from origin
    const tendrilCount = Math.round(M.lerp(6, 18, progress));
    ctx.lineCap = 'square';
    ctx.lineJoin = 'miter';
    for (let i = 0; i < tendrilCount; i++) {
      const baseAng = (i / tendrilCount) * Math.PI * 2 + (rngStatic() - 0.5) * 0.35;
      const len = baseRadius * (0.42 + rngStatic() * 0.62);
      const segs = 7;

      ctx.strokeStyle = ERROR_RED;
      ctx.lineWidth = M.lerp(2.5, 8.5, progress) * (0.6 + rngStatic() * 0.7);
      ctx.globalAlpha = 0.55 + 0.35 * progress;

      ctx.beginPath();
      ctx.moveTo(ox, oy);
      let px = ox;
      let py = oy;
      for (let s = 1; s <= segs; s++) {
        const f = s / segs;
        const step = len / segs;
        // Digital stepped/angular zigzag path
        const zig = (rngStatic() - 0.5) * 0.7 + (rngAnim() - 0.5) * 0.08;
        px += Math.cos(baseAng + zig) * step;
        py += Math.sin(baseAng + zig) * step;
        ctx.lineTo(px, py);

        // Occasional right-angle digital offshoot branch
        if (s === 3 || s === 5) {
          const bAng = baseAng + (rngStatic() < 0.5 ? Math.PI * 0.5 : -Math.PI * 0.5);
          const bLen = step * (0.45 + rngStatic() * 0.5) * (1 - f * 0.3);
          ctx.moveTo(px, py);
          ctx.lineTo(px + Math.cos(bAng) * bLen, py + Math.sin(bAng) * bLen);
          ctx.moveTo(px, py);
        }
      }
      ctx.stroke();
    }

    // 3. Digital glitch rectangles & corrupted pixel clusters
    const blockCount = Math.round(M.lerp(12, 58, progress));
    for (let b = 0; b < blockCount; b++) {
      const ang = rngStatic() * Math.PI * 2;
      const dist = Math.pow(rngStatic(), 0.75) * baseRadius * 0.92;
      const jitterX = (rngAnim() - 0.5) * 16;
      const bx = ox + Math.cos(ang) * dist + jitterX;
      const by = oy + Math.sin(ang) * dist;
      const bw = 12 + rngStatic() * 84 * (0.5 + progress * 0.6);
      const bh = 5 + rngStatic() * 24;

      const kind = rngStatic();
      if (kind < 0.62) {
        ctx.fillStyle = ERROR_RED;
        ctx.globalAlpha = 0.25 + rngStatic() * 0.62;
        ctx.fillRect(bx - bw * 0.5, by - bh * 0.5, bw, bh);
      } else if (kind < 0.85) {
        // Dark void pixel tear with crisp red rim
        ctx.fillStyle = '#09090b';
        ctx.globalAlpha = 0.82;
        ctx.fillRect(bx - bw * 0.5, by - bh * 0.5, bw, bh);
        ctx.strokeStyle = ERROR_RED;
        ctx.lineWidth = 1.6;
        ctx.strokeRect(bx - bw * 0.5, by - bh * 0.5, bw, bh);
      } else {
        // Hot bright red-white scan glitch strip
        ctx.fillStyle = '#ff99a1';
        ctx.globalAlpha = 0.65 * progress;
        ctx.fillRect(bx - bw * 0.5, by, bw * 1.2, 2.5);
      }
    }

    // 4. Horizontal screen-wide digital pixel tear lines at high corruption
    if (progress > 0.35) {
      const tearLines = Math.round((progress - 0.35) * 16);
      for (let i = 0; i < tearLines; i++) {
        const ty = oy + (rngAnim() - 0.5) * baseRadius * 1.3;
        const tx = ox + (rngAnim() - 0.5) * baseRadius * 1.5;
        const tw = 90 + rngAnim() * 320;
        ctx.fillStyle = ERROR_RED;
        ctx.globalAlpha = 0.35 + rngAnim() * 0.35;
        ctx.fillRect(tx - tw * 0.5, ty, tw, 3);
      }
    }

    ctx.restore();
  }

  TLP.desktop = {
    TASKBAR_Y,
    drawDesktopBg,
    drawTaskbar,
    drawCursor,
    drawFolderIcon,
    drawWindow,
    drawTextBox,
    drawBrowserTab,
    drawErrorCorruption,
  };
})(window);
