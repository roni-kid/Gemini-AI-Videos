// ============================================================================
// THE LAST PROMPT — ACT 2 (Frames 900..2099 | 0:30 - 1:10)
// Shot 3: Round 2 — The Dojo Fight (900..1499)
// Shot 4: The Twist — Red Error & Solo Fails (1500..2099)
// Pure 2D deterministic vector animation (strictly seeded RNG, no red before f1500)
// ============================================================================

(function () {
  'use strict';

  window.TLP = window.TLP || {};
  window.TLP.scenes = window.TLP.scenes || {};

  // --------------------------------------------------------------------------
  // Local deterministic math helpers (delegates to TLP.math when available)
  // --------------------------------------------------------------------------
  function clamp(v, a, b) {
    return v < a ? a : (v > b ? b : v);
  }
  function lerp(a, b, t) {
    return a + (b - a) * t;
  }
  function seg(frame, start, end) {
    if (end <= start) return frame >= start ? 1 : 0;
    return clamp((frame - start) / (end - start), 0, 1);
  }
  function easeOutCubic(t) {
    t = clamp(t, 0, 1);
    return 1 - Math.pow(1 - t, 3);
  }
  function easeInCubic(t) {
    t = clamp(t, 0, 1);
    return t * t * t;
  }
  function easeInOutCubic(t) {
    t = clamp(t, 0, 1);
    return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  }
  function easeOutBack(t) {
    t = clamp(t, 0, 1);
    var c1 = 1.70158;
    var c3 = c1 + 1;
    return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
  }
  function easeOutExpo(t) {
    t = clamp(t, 0, 1);
    return t === 1 ? 1 : 1 - Math.pow(2, -10 * t);
  }
  function rand(seed) {
    if (window.TLP && window.TLP.math && window.TLP.math.seededRandom) {
      return window.TLP.math.seededRandom(seed);
    }
    var a = (seed | 0) + 0x6D2B79F5;
    a = Math.imul(a ^ (a >>> 15), a | 1);
    a ^= a + Math.imul(a ^ (a >>> 7), a | 61);
    return ((a ^ (a >>> 14)) >>> 0) / 4294967296;
  }

  // Ground plane
  var GROUND_Y = 1020;

  // --------------------------------------------------------------------------
  // Coordinate-mode adapter for TLP.desktop primitives
  // (Center-anchored wrappers; verified against desktop.js upon integration)
  // --------------------------------------------------------------------------
  function drawWinCentered(ctx, cx, cy, w, h, opts) {
    var desktop = window.TLP.desktop;
    if (!desktop || !desktop.drawWindow) return;
    var win = Object.assign({
      x: cx - w * 0.5,
      y: cy - h * 0.5,
      w: w,
      h: h,
      titleText: '',
      accent: '#3c3c3c',
      bg: '#252526',
      alpha: 1,
      scale: 1,
      rot: 0,
      shatter: 0,
      shatterPoint: null,
      seed: 1,
      bodyType: 'blank',
      errorPulse: 0,
      corrupt: 0
    }, opts || {});
    desktop.drawWindow(ctx, win);
  }

  function drawBoxCentered(ctx, cx, cy, w, h, opts) {
    var desktop = window.TLP.desktop;
    if (!desktop || !desktop.drawTextBox) return;
    var box = Object.assign({
      x: cx,
      y: cy,
      w: w,
      h: h,
      rot: 0,
      scale: 1,
      alpha: 1,
      accent: '#10A37F',
      lines: 3,
      typingProgress: 1,
      corrupt: 0,
      glow: 0
    }, opts || {});
    desktop.drawTextBox(ctx, box);
  }

  function drawTabCentered(ctx, cx, cy, w, h, opts) {
    var desktop = window.TLP.desktop;
    if (!desktop || !desktop.drawBrowserTab) return;
    var tab = Object.assign({
      x: cx,
      y: cy,
      w: w,
      h: h,
      rot: 0,
      scale: 1,
      alpha: 1,
      color: '#4285F4',
      faviconSeed: 1,
      closed: 0,
      shieldGlow: 0
    }, opts || {});
    desktop.drawBrowserTab(ctx, tab);
  }

  // --------------------------------------------------------------------------
  // Camera shake & Dojo tracking camera timeline
  // --------------------------------------------------------------------------
  function shakeImpulse(frame, startF, dur, amp, seed) {
    if (frame < startF || frame >= startF + dur) return { x: 0, y: 0, r: 0 };
    var p = (frame - startF) / dur;
    var decay = Math.pow(1 - p, 1.8);
    var s = seed + frame * 37;
    var sx = (rand(s) * 2 - 1) * amp * decay;
    var sy = (rand(s + 13) * 2 - 1) * amp * decay;
    var sr = (rand(s + 29) * 2 - 1) * (amp * 0.00055) * decay;
    return { x: sx, y: sy, r: sr };
  }

  function computeCamera(frame) {
    // Keyframes: [frame, x, y, zoom, rot]
    // Carefully framed so all 5 logo disc heads remain 100% readable & unclipped
    var keys = [
      // Beat 3A: Grok Lightning Strike (900..1049) — starts exact match to Act 1 f899
      [900,  960, 540, 1.00,  0.000],
      [924,  580, 720, 1.24, -0.012],
      [952,  600, 700, 1.32,  0.010],
      [956,  650, 710, 1.38,  0.000], // Impact zoom punch
      [982,  760, 640, 1.12,  0.000],
      [1040, 820, 660, 1.10,  0.000],

      // Beat 3B: Gemini Tab Shields & Counter-Exchange (1050..1199)
      [1068, 930, 800, 1.36, -0.008],
      [1095, 920, 810, 1.42,  0.006], // Deflect 1
      [1125, 890, 815, 1.38, -0.006], // Deflect 2
      [1150, 870, 800, 1.44,  0.010], // Vault-kick Deflect 3
      [1175, 940, 740, 1.22,  0.000],
      [1199, 960, 620, 1.06,  0.000],

      // Beat 3C: Desktop Chaos & Dragging Windows (1200..1369)
      [1230, 690, 720, 1.20, -0.010], // Grok window bat
      [1265, 870, 700, 1.18,  0.008], // ChatGPT window shove
      [1295, 960, 680, 1.12,  0.000],
      [1328, 1340, 730, 1.22, -0.006], // Qwen lantern deflect on bridge
      [1355, 1460, 780, 1.22,  0.004], // Claude calm sidestep
      [1369, 1220, 680, 1.08,  0.000],

      // Beat 3D: Climax Clash & Eerie Freeze (1370..1499)
      [1405, 960, 660, 1.06,  0.000],
      [1445, 960, 690, 1.18, -0.008],
      [1475, 960, 700, 1.30,  0.012], // 4-way climax clash
      [1484, 960, 590, 1.04,  0.000],
      [1499, 960, 500, 1.03,  0.000], // Eerie stillness creep upward

      // Beat 4A: Red Error Eruption & Spread (1500..1639)
      [1500, 960, 420, 1.34,  0.000], // Dramatic snap-zoom to Red Error!
      [1528, 960, 440, 1.26,  0.000],
      [1565, 960, 540, 1.02,  0.000], // Pull wide to see corruption sweep
      [1635, 960, 550, 1.00,  0.000],

      // Beat 4B: Solo Fail 1 — Grok (1640..1749)
      [1655, 650, 700, 1.24, -0.008],
      [1690, 770, 580, 1.20,  0.006], // Lightning strike -> absorbed
      [1713, 720, 630, 1.26, -0.010], // Red blast knockback
      [1745, 580, 750, 1.18,  0.000],

      // Beat 4C: Solo Fail 2 — ChatGPT (1750..1859)
      [1765, 790, 710, 1.26,  0.006],
      [1800, 840, 670, 1.22, -0.005], // Red jaws eat wall
      [1835, 760, 740, 1.20,  0.000],
      [1855, 820, 720, 1.15,  0.000],

      // Beat 4D: Solo Fail 3 — Gemini (1860..1969)
      [1875, 1040, 710, 1.26, -0.008],
      [1900, 1010, 650, 1.28,  0.006], // Tab dome
      [1942, 960,  710, 1.22, -0.006], // Rapid X-close
      [1965, 920,  740, 1.15,  0.000],

      // Beat 4E: Solo Fail 4 — Qwen & Claude Steps Forward (1970..2099)
      [1988, 1280, 680, 1.26,  0.006], // Qwen raises lantern on bridge
      [2035, 1260, 700, 1.22, -0.006], // Corruption crawls along bridge
      [2065, 1120, 740, 1.12,  0.000], // Bridge crumbles, Qwen drops
      [2080, 1000, 595, 1.04,  0.000], // Tableau wide
      [2099, 960,  560, 1.00,  0.000]  // Seamless handoff to Act 3 f2100 camera!
    ];

    var x = 960, y = 540, zoom = 1, rot = 0;
    for (var i = 0; i < keys.length - 1; i++) {
      var a = keys[i], b = keys[i + 1];
      if (frame >= a[0] && frame <= b[0]) {
        // Snap cut at frame 1500 (from 1499 -> 1500)
        var t = (b[0] === a[0]) ? 1 : (frame - a[0]) / (b[0] - a[0]);
        var e = (a[0] === 1499 && b[0] === 1500) ? 1 : easeInOutCubic(t);
        x = lerp(a[1], b[1], e);
        y = lerp(a[2], b[2], e);
        zoom = lerp(a[3], b[3], e);
        rot = lerp(a[4], b[4], e);
        break;
      }
    }
    if (frame >= keys[keys.length - 1][0]) {
      var last = keys[keys.length - 1];
      x = last[1]; y = last[2]; zoom = last[3]; rot = last[4];
    }

    // Add deterministic camera shakes on all impact beats
    var shakes = [
      shakeImpulse(frame, 955, 28, 22, 101),   // Grok tower explosion
      shakeImpulse(frame, 1095, 14, 13, 202),  // Gemini shield 1
      shakeImpulse(frame, 1125, 14, 14, 303),  // Gemini shield 2
      shakeImpulse(frame, 1150, 18, 17, 404),  // Grok vault-kick shield 3
      shakeImpulse(frame, 1235, 15, 14, 505),  // Grok window bat hit
      shakeImpulse(frame, 1280, 14, 13, 606),  // ChatGPT window block
      shakeImpulse(frame, 1328, 10, 8,  707),  // Qwen lantern deflect
      shakeImpulse(frame, 1415, 10, 9,  808),  // Clash 1
      shakeImpulse(frame, 1445, 10, 10, 909),  // Clash 2
      shakeImpulse(frame, 1475, 16, 20, 1010), // Climax 4-way clash
      shakeImpulse(frame, 1500, 34, 26, 1111), // Red Error slam!
      shakeImpulse(frame, 1690, 14, 13, 1212), // Grok bolt impact
      shakeImpulse(frame, 1713, 22, 19, 1313), // Grok red blast knockback
      shakeImpulse(frame, 1796, 12, 8,  1414), // ChatGPT wall chomp 1
      shakeImpulse(frame, 1814, 12, 9,  1515), // ChatGPT wall chomp 2
      shakeImpulse(frame, 1832, 16, 12, 1616), // ChatGPT wall break
      shakeImpulse(frame, 1905, 10, 7,  1717), // Gemini tabs slash start
      shakeImpulse(frame, 1928, 12, 9,  1818), // Gemini tabs slash mid
      shakeImpulse(frame, 1946, 15, 12, 1919), // Gemini final tab break
      shakeImpulse(frame, 2045, 28, 14, 2020)  // Qwen bridge collapse
    ];

    var sx = 0, sy = 0, sr = 0;
    // Silence shake completely during eerie freeze (1485..1499)
    if (frame < 1485 || frame >= 1500) {
      for (var j = 0; j < shakes.length; j++) {
        sx += shakes[j].x;
        sy += shakes[j].y;
        sr += shakes[j].r;
      }
    }

    // Clamp camera pan safely inside canvas bounds so edges never show raw black
    var halfW = 960 / zoom;
    var halfH = 540 / zoom;
    x = clamp(x, halfW, 1920 - halfW);
    y = clamp(y, halfH, 1080 - halfH);

    return { x: x, y: y, zoom: zoom, shakeX: sx, shakeY: sy, rot: rot + sr };
  }

  // --------------------------------------------------------------------------
  // Desktop corruption level curve (0 before f1500, ramps cleanly to 0.65 by f2099)
  // --------------------------------------------------------------------------
  function getCorruptionLevel(frame) {
    if (frame < 1500) return 0;
    if (frame < 1530) return lerp(0.08, 0.16, seg(frame, 1500, 1530));
    if (frame < 1640) return lerp(0.16, 0.44, easeOutCubic(seg(frame, 1530, 1640)));
    if (frame < 1750) return lerp(0.44, 0.51, seg(frame, 1695, 1745));
    if (frame < 1860) return lerp(0.51, 0.56, seg(frame, 1790, 1850));
    if (frame < 1970) return lerp(0.56, 0.61, seg(frame, 1900, 1960));
    return lerp(0.61, 0.65, easeOutCubic(seg(frame, 2015, 2085)));
  }

  function getTaskbarDeleteProgress(frame) {
    if (frame < 1530) return 0;
    if (frame < 1640) return lerp(0, 0.28, easeOutCubic(seg(frame, 1530, 1640)));
    if (frame < 1860) return lerp(0.28, 0.42, seg(frame, 1710, 1850));
    if (frame < 1970) return lerp(0.42, 0.50, seg(frame, 1900, 1965));
    return lerp(0.50, 0.56, seg(frame, 2020, 2085));
  }

  // --------------------------------------------------------------------------
  // Helper visuals: Custom geometric accents (zero English words!)
  // --------------------------------------------------------------------------
  function drawShieldHexLattice(ctx, cx, cy, radius, alpha, flash) {
    if (alpha <= 0.01) return;
    ctx.save();
    ctx.globalAlpha = clamp(alpha, 0, 1);
    var grad = ctx.createRadialGradient(cx, cy, radius * 0.2, cx, cy, radius * 1.15);
    grad.addColorStop(0, 'rgba(66, 133, 244, 0.02)');
    grad.addColorStop(0.75, 'rgba(96, 165, 250, ' + (0.18 + flash * 0.28) + ')');
    grad.addColorStop(1, 'rgba(191, 219, 254, ' + (0.35 + flash * 0.45) + ')');
    ctx.strokeStyle = flash > 0.2 ? '#ffffff' : '#60a5fa';
    ctx.lineWidth = 2.5 + flash * 3;
    ctx.beginPath();
    ctx.arc(cx, cy, radius, Math.PI * 0.58, Math.PI * 1.42);
    ctx.stroke();

    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(cx, cy, radius, Math.PI * 0.58, Math.PI * 1.42);
    ctx.lineTo(cx, cy);
    ctx.closePath();
    ctx.fill();

    // Subtle hexagonal ribs inside shield arc
    ctx.strokeStyle = 'rgba(147, 197, 253, ' + (0.35 + flash * 0.4) + ')';
    ctx.lineWidth = 1.5;
    for (var k = 0; k < 5; k++) {
      var ang = lerp(Math.PI * 0.68, Math.PI * 1.32, k / 4);
      var rx = cx + Math.cos(ang) * radius;
      var ry = cy + Math.sin(ang) * radius;
      ctx.beginPath();
      ctx.moveTo(cx + Math.cos(ang) * (radius * 0.55), cy + Math.sin(ang) * (radius * 0.55));
      ctx.lineTo(rx, ry);
      ctx.stroke();
    }
    ctx.restore();
  }

  function drawRedJawsTendril(ctx, x1, y1, x2, y2, seed, progress, width) {
    if (progress <= 0.01) return;
    ctx.save();
    var steps = 9;
    var ex = lerp(x1, x2, progress);
    var ey = lerp(y1, y2, progress);

    // Outer glow
    ctx.lineCap = 'round';
    ctx.lineJoin = 'miter';
    ctx.strokeStyle = 'rgba(230, 57, 70, 0.35)';
    ctx.lineWidth = width * 2.4;
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    for (var i = 1; i <= steps; i++) {
      var t = i / steps;
      var px = lerp(x1, ex, t);
      var py = lerp(y1, ey, t);
      var jit = (i < steps) ? (rand(seed + i * 19) * 2 - 1) * 24 * Math.sin(t * Math.PI) : 0;
      ctx.lineTo(px + jit, py + jit * 0.6);
    }
    ctx.stroke();

    // Crisp crimson core
    ctx.strokeStyle = '#e63946';
    ctx.lineWidth = width;
    ctx.stroke();

    // Glitch blocks riding along the tendril
    for (var g = 0; g < 4; g++) {
      var gt = rand(seed + g * 41) * progress;
      var gx = lerp(x1, x2, gt) + (rand(seed + g * 53) * 2 - 1) * 18;
      var gy = lerp(y1, y2, gt) + (rand(seed + g * 67) * 2 - 1) * 18;
      var gw = 10 + rand(seed + g * 71) * 22;
      var gh = 6 + rand(seed + g * 83) * 12;
      ctx.fillStyle = (g % 2 === 0) ? '#e63946' : '#ff6b76';
      ctx.fillRect(gx - gw * 0.5, gy - gh * 0.5, gw, gh);
    }

    // Jagged red jaw/claw tip
    ctx.fillStyle = '#e63946';
    ctx.beginPath();
    ctx.moveTo(ex, ey);
    ctx.lineTo(ex + 18, ey - 14);
    ctx.lineTo(ex + 8, ey);
    ctx.lineTo(ex + 18, ey + 14);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }

  function drawRedXSlash(ctx, x, y, size, progress) {
    if (progress <= 0 || progress >= 1) return;
    var alpha = progress < 0.25 ? progress / 0.25 : 1 - (progress - 0.25) / 0.75;
    var len = size * easeOutExpo(Math.min(1, progress * 2.2));
    ctx.save();
    ctx.translate(x, y);
    ctx.globalAlpha = clamp(alpha, 0, 1);
    ctx.lineCap = 'round';

    // Glow
    ctx.strokeStyle = 'rgba(230, 57, 70, 0.45)';
    ctx.lineWidth = 14;
    ctx.beginPath();
    ctx.moveTo(-len, -len);
    ctx.lineTo(len, len);
    ctx.moveTo(len, -len);
    ctx.lineTo(-len, len);
    ctx.stroke();

    // Crisp red X
    ctx.strokeStyle = '#e63946';
    ctx.lineWidth = 5;
    ctx.stroke();

    // Hot white-pink core
    ctx.strokeStyle = '#ffd6da';
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.restore();
  }

  function drawPulseRing(ctx, x, y, r, color, alpha, width) {
    if (alpha <= 0.01 || r <= 1) return;
    ctx.save();
    ctx.globalAlpha = clamp(alpha, 0, 1);
    ctx.strokeStyle = color;
    ctx.lineWidth = width || 4;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  }

  // --------------------------------------------------------------------------
  // Persistent desktop props: Folders, Title Window, Qwen Bridge, Ledges
  // --------------------------------------------------------------------------
  function drawDesktopMarginFolders(ctx, frame) {
    var desktop = window.TLP.desktop;
    var fx = window.TLP.fx;
    // Exact Act 1 corner folder coordinates (76,120), (76,226), (1838,120), (1838,226)
    var folders = [
      { x: 76,   y: 120, delF: 1555, seed: 11 },
      { x: 76,   y: 226, delF: 1574, seed: 22 },
      { x: 1838, y: 120, delF: 1564, seed: 44 },
      { x: 1838, y: 226, delF: 1588, seed: 55 }
    ];

    for (var i = 0; i < folders.length; i++) {
      var f = folders[i];
      if (frame < f.delF - 18) {
        desktop.drawFolderIcon(ctx, f.x, f.y, { scale: 0.95, highlight: 0, corrupt: 0, alpha: 1 });
      } else if (frame < f.delF + 14) {
        var p = seg(frame, f.delF - 18, f.delF);
        var fade = 1 - seg(frame, f.delF, f.delF + 10);
        var jx = (rand(f.seed + frame * 7) * 2 - 1) * 10 * p;
        var jy = (rand(f.seed + frame * 13) * 2 - 1) * 6 * p;
        if (fade > 0.02) {
          desktop.drawFolderIcon(ctx, f.x + jx, f.y + jy, {
            scale: lerp(0.95, 0.68, seg(frame, f.delF - 4, f.delF + 10)),
            corrupt: p,
            rotation: (rand(f.seed + frame) - 0.5) * 0.35 * p,
            alpha: fade
          });
        }
        // Glitch deletion burst (only after f1500!)
        if (frame >= f.delF && frame < f.delF + 14) {
          fx.drawParticles(ctx, f.x, f.y, 12, seg(frame, f.delF, f.delF + 14), {
            color: '#e63946',
            speed: 140,
            spread: Math.PI * 2,
            size: 8,
            gravity: 60,
            seed: f.seed * 97,
            shape: 'square'
          });
        }
      }
    }
  }

  function drawTitleWindow(ctx, frame) {
    // "BEST AI WINS" exact Act 1 position: x:650, y:64, w:620, h:170 (center 960, 149)
    // Gets violently crushed/shattered at frame 1500 when the Red Error erupts!
    if (frame >= 1516) return;
    var cx = 960;
    var cy = 149;
    var rot = 0;
    var shatter = 0;
    var alpha = 1;

    // Slight tilt when windows slam around during desktop chaos
    if (frame >= 1235 && frame < 1485) {
      rot = Math.sin((frame - 1235) * 0.09) * 0.018;
    }
    // Subtle grayscale glitch flicker at end of eerie freeze (1494..1499, NO red!)
    if (frame >= 1494 && frame < 1500) {
      cx += (rand(frame * 19) * 2 - 1) * 8;
      cy += (rand(frame * 23) * 2 - 1) * 4;
    }
    // Shatters away at 1500..1515
    if (frame >= 1500) {
      var p = seg(frame, 1500, 1515);
      shatter = p;
      alpha = 1 - p;
      cy = lerp(149, 200, p);
    }

    drawWinCentered(ctx, cx, cy, 620, 170, {
      titleText: 'BEST AI WINS',
      bodyType: 'title',
      accent: '#3f3f4a',
      bg: '#252526',
      rot: rot,
      shatter: shatter,
      shatterPoint: { x: 310, y: 85 },
      seed: 75,
      alpha: alpha
    });
  }

  // Qwen's floating bridge ledges + 5-folder bridge (exact Act 1 handoff: x=1260..1460, y=760)
  function drawQwenBridgeAndLedges(ctx, frame) {
    var desktop = window.TLP.desktop;
    var fx = window.TLP.fx;

    // Exact Act 1 shattered left demo window remnant (x:138, y:660, w:256, h:204 -> center 266, 762)
    if (frame < 1200) {
      var remAlpha = 1 - seg(frame, 1080, 1200);
      drawWinCentered(ctx, 266, 762, 256, 204, {
        bodyType: 'blank',
        accent: '#4a4a58',
        shatter: 1.0,
        shatterPoint: { x: 254, y: 100 },
        rot: -0.06,
        alpha: remAlpha,
        seed: 355
      });
    }

    // Exact Act 1 floating dark-mode ledges supporting Qwen's folder bridge:
    // Left ledge (1170, 760, w:90, h:86 -> cx:1215, cy:803)
    // Right ledge (1460, 760, w:86, h:86 -> cx:1503, cy:803)
    var ledgeCorrupt = frame >= 1540 ? clamp(seg(frame, 1540, 2060) * 0.75, 0, 0.75) : 0;
    var ledgeFade = 1 - seg(frame, 2065, 2092);
    if (ledgeFade > 0.01) {
      var lShake = (frame >= 2015 && frame < 2075) ? (rand(frame * 31) * 2 - 1) * 3 : 0;
      drawWinCentered(ctx, 1215 + lShake, 803, 90, 86, {
        bodyType: 'blank',
        accent: ledgeCorrupt > 0.2 ? '#e63946' : '#6d50b8',
        corrupt: ledgeCorrupt,
        alpha: ledgeFade,
        seed: 660
      });
      drawWinCentered(ctx, 1503 - lShake, 803, 86, 86, {
        bodyType: 'blank',
        accent: ledgeCorrupt > 0.2 ? '#e63946' : '#6d50b8',
        corrupt: ledgeCorrupt,
        alpha: ledgeFade,
        seed: 661
      });
    }

    // Exact Act 1 5 bridge folders neatly tiled across x=[1280,1320,1360,1400,1440], y=776, scale=0.62
    var bridgeXs = [1280, 1320, 1360, 1400, 1440];
    var collapseStarts = [2045, 2051, 2057, 2063, 2069];

    // Subtle purple reinforcement glow under bridge (continuous from Act 1, intensifies in Qwen defense)
    if (frame < 2055) {
      var baseRail = frame >= 1975 ? lerp(0.45, 0.9, seg(frame, 1975, 2010)) : 0.38;
      var gAlpha = baseRail * (1 - seg(frame, 2038, 2055));
      ctx.save();
      ctx.globalAlpha = gAlpha;
      var grad = ctx.createLinearGradient(1260, 760, 1460, 760);
      grad.addColorStop(0, 'rgba(139, 92, 246, 0.2)');
      grad.addColorStop(0.5, frame >= 1975 ? 'rgba(167, 139, 250, 0.95)' : 'rgba(251, 191, 36, 0.55)');
      grad.addColorStop(1, 'rgba(139, 92, 246, 0.2)');
      ctx.fillStyle = grad;
      ctx.fillRect(1260, frame >= 1975 ? 752 : 756, 200, frame >= 1975 ? 12 : 4);
      ctx.restore();
    }

    for (var i = 0; i < 5; i++) {
      var bx = bridgeXs[i];
      var by = 776; // Matches Act 1 exact bridgeY=776 (walk surface flush at y=760)
      var rot = 0;
      var highlight = 0.28 + Math.sin(frame * 0.08 + i * 0.8) * 0.1;
      var corrupt = 0;
      var alpha = 1;
      var scale = 0.62;

      // Subtle purple highlight when Qwen defends in Round 2 & Solo Attempt
      if (frame >= 1310 && frame < 1360) {
        highlight = 0.65 * Math.sin(seg(frame, 1310, 1360) * Math.PI);
      } else if (frame >= 1975 && frame < 2045) {
        highlight = 0.85 * seg(frame, 1975, 2010);
      }

      // Slight fracture rattle when corruption first surges (1560..1639)
      if (frame >= 1560 && frame < 1640) {
        var rAmp = seg(frame, 1560, 1610) * 3.5;
        by += Math.sin(frame * 0.9 + i * 1.4) * rAmp;
        rot = Math.sin(frame * 0.7 + i) * 0.05;
      }

      // Corruption crawls left-to-right across the 5 folders (2016..2044)
      var crawlStart = 2016 + i * 5;
      if (frame >= crawlStart) {
        corrupt = seg(frame, crawlStart, crawlStart + 14);
        highlight *= (1 - corrupt);
        if (frame < collapseStarts[i]) {
          bx += (rand(frame * 17 + i * 53) * 2 - 1) * 5 * corrupt;
          by += (rand(frame * 23 + i * 41) * 2 - 1) * 4 * corrupt;
          rot = (rand(frame * 11 + i * 29) * 2 - 1) * 0.14 * corrupt;
        }
      }

      // Crumble & fall downward into shards (2045..2090)
      var cStart = collapseStarts[i];
      if (frame >= cStart) {
        var dt = (frame - cStart) / 30;
        var vx = (i - 2) * 55 + (rand(i * 77) - 0.5) * 40;
        var vy = -45 + 680 * dt;
        bx += vx * dt;
        by += -45 * dt + 0.5 * 980 * dt * dt;
        rot = (i % 2 === 0 ? 1 : -1) * dt * 4.5;
        alpha = 1 - seg(frame, cStart + 18, cStart + 32);
        corrupt = 1;

        // Crumble shard burst
        if (frame < cStart + 22) {
          fx.drawParticles(ctx, bridgeXs[i], 780, 10, seg(frame, cStart, cStart + 22), {
            color: '#e63946',
            speed: 190,
            spread: Math.PI * 2,
            size: 7,
            gravity: 340,
            seed: 2045 + i * 31,
            shape: 'shard'
          });
          fx.drawParticles(ctx, bridgeXs[i], 780, 7, seg(frame, cStart, cStart + 20), {
            color: '#e0a943',
            speed: 160,
            spread: Math.PI * 2,
            size: 6,
            gravity: 380,
            seed: 3045 + i * 37,
            shape: 'shard'
          });
        }
      }

      if (alpha > 0.02 && by < 1090) {
        desktop.drawFolderIcon(ctx, bx, by, {
          scale: scale,
          highlight: highlight,
          corrupt: corrupt,
          rotation: rot,
          color: '#e0a943',
          alpha: alpha
        });
      }
    }

    // Red corruption tendril crawling onto bridge (2016..2060)
    if (frame >= 2016 && frame < 2070) {
      var tProg = seg(frame, 2016, 2045);
      var tFade = 1 - seg(frame, 2055, 2070);
      ctx.save();
      ctx.globalAlpha = tFade;
      drawRedJawsTendril(ctx, 1080, 490, 1450, 775, 2016 + Math.floor(frame / 2) * 7, tProg, 6);
      drawRedJawsTendril(ctx, 1020, 460, 1300, 775, 2088 + Math.floor(frame / 2) * 11, clamp(tProg * 1.15, 0, 1), 5);
      ctx.restore();
    }
  }

  // --------------------------------------------------------------------------
  // SHOT 3 PROPS: ChatGPT 14-box Tower, Gemini Tabs/Shield, Chaos Windows
  // --------------------------------------------------------------------------
  function drawChatGPTTower(ctx, frame) {
    // Exact Act 1 14-box emerald skyscraper tower at x=660 (boxH=32, y=572..1020)
    // Explodes dynamically at frame 955!
    if (frame >= 1110) return;

    var count = 14;
    var boxH = 32;
    for (var i = 0; i < count; i++) {
      var baseX = 660 + (rand(430 + i * 13) - 0.5) * 6;
      var baseY = GROUND_Y - (i + 0.5) * boxH;
      var bw = 168 - (i % 3 === 1 ? 10 : 0) - i * 1.4;
      var bh = boxH - 2;
      var x = baseX, y = baseY, rot = (rand(i * 23 + 3) - 0.5) * 0.03;
      var alpha = 1;
      var glow = 0.12 + Math.sin(frame * 0.08 + i * 0.6) * 0.06;

      if (frame >= 955) {
        // 2-frame hit-stop tension at 955..956
        if (frame <= 956) {
          var burstOffset = (i - 6) * 2.5;
          x += (rand(i * 91 + frame) - 0.5) * 18;
          y += burstOffset;
          glow = 0.9;
        } else {
          var dt = (frame - 956) / 30;
          // Make boxes 4, 7, 10 streak right toward Gemini's shield (x~860, y~850)
          var vx, vy, spin;
          if (i === 4 || i === 7 || i === 10) {
            vx = 250 + (i === 7 ? 75 : (i === 10 ? 35 : -10));
            vy = -210 - (i - 4) * 28;
            spin = (i % 2 === 0 ? 1 : -1) * 7.5;
          } else {
            var angle = -Math.PI * 0.88 + (i / (count - 1)) * Math.PI * 0.78;
            var speed = 280 + rand(i * 43) * 360;
            vx = Math.cos(angle) * speed + 70;
            vy = Math.sin(angle) * speed - 120;
            spin = (rand(i * 61) * 2 - 1) * 9;
          }

          x = baseX + vx * dt;
          y = baseY + vy * dt + 0.5 * 820 * dt * dt;
          rot = spin * dt;

          // Bounce cleanly off TASKBAR_Y (1000)
          if (y > 998) {
            var over = y - 998;
            y = 998 - Math.min(over * 0.45, 75);
            rot *= 0.65;
          }
          alpha = 1 - seg(frame, 1045, 1108);
        }
      }

      if (alpha > 0.02) {
        drawBoxCentered(ctx, x, y, bw, bh, {
          rot: rot,
          alpha: alpha,
          accent: '#10A37F',
          lines: (i % 2 === 0) ? 2 : 3,
          glow: glow
        });
      }
    }
  }

  function drawGeminiTabsAndShield(ctx, frame) {
    if (frame >= 1495) return;

    // 1. Exact Act 1 52-tab Vegas fan around Gemini (f900..1075, then snaps into shield!)
    if (frame < 1075) {
      var deckFade = 1 - seg(frame, 1052, 1075);
      // Outer ring: 30 tabs at r=212
      for (var o = 0; o < 30; o++) {
        var uo = o / 29;
        var angO = lerp(-Math.PI * 0.94, -Math.PI * 0.06, uo);
        var ox = 960 + Math.cos(angO) * 212;
        var oy = 915 + Math.sin(angO) * 212;
        drawTabCentered(ctx, ox, oy, 94, 27, {
          rot: angO + Math.PI * 0.5,
          scale: 0.95 * deckFade + 0.05,
          alpha: 0.92 * deckFade,
          faviconSeed: o + 1,
          shieldGlow: 0.25
        });
      }
      // Inner ring: 22 tabs at r=142
      for (var ii = 0; ii < 22; ii++) {
        var ui = ii / 21;
        var angI = lerp(-Math.PI * 0.90, -Math.PI * 0.10, ui);
        var ix = 960 + Math.cos(angI) * 142;
        var iy = 915 + Math.sin(angI) * 142;
        drawTabCentered(ctx, ix, iy, 86, 25, {
          rot: angI + Math.PI * 0.5,
          scale: 0.95 * deckFade + 0.05,
          alpha: 0.95 * deckFade,
          faviconSeed: 31 + ii,
          shieldGlow: 0.35
        });
      }
    }

    // 2. Curved glowing blue hexagonal/arc SHIELD WALL of 8 tabs (f1055..1175)
    if (frame >= 1055 && frame < 1180) {
      var snapIn = easeOutBack(seg(frame, 1055, 1076));
      var shieldOut = 1 - seg(frame, 1158, 1180);
      var shieldFlash = 0;
      if (frame >= 1095 && frame <= 1102) shieldFlash = Math.max(shieldFlash, 1 - (frame - 1095) / 7);
      if (frame >= 1125 && frame <= 1132) shieldFlash = Math.max(shieldFlash, 1 - (frame - 1125) / 7);
      if (frame >= 1150 && frame <= 1158) shieldFlash = Math.max(shieldFlash, 1 - (frame - 1150) / 8);

      var scx = 975, scy = 890, sr = 128;
      drawShieldHexLattice(ctx, scx, scy, sr + 10, snapIn * shieldOut, shieldFlash);

      for (var s = 0; s < 8; s++) {
        var su = s / 7;
        var sAng = lerp(Math.PI * 0.62, Math.PI * 1.38, su);
        var recoil = shieldFlash * 9;
        var startX = 1010 + (s - 3.5) * 12;
        var startY = 890;
        var endX = scx + Math.cos(sAng) * (sr - recoil);
        var endY = scy + Math.sin(sAng) * (sr - recoil);

        var tx2 = lerp(startX, endX, snapIn);
        var ty2 = lerp(startY, endY, snapIn);
        // Push outward at 1158..1180 into counter-boomerangs
        if (frame >= 1158) {
          var push = easeOutCubic(seg(frame, 1158, 1180));
          tx2 -= push * (130 + (s % 3) * 45);
          ty2 += (su - 0.5) * push * 140;
        }
        drawTabCentered(ctx, tx2, ty2, 92, 34, {
          rot: sAng + Math.PI * 0.5,
          scale: 0.96,
          alpha: shieldOut,
          faviconSeed: 40 + s,
          shieldGlow: 0.85 + shieldFlash * 0.5
        });
      }
    }

    // 3. ChatGPT's counter-barrage text boxes (f1106..1178) — Grok vault-kicks off box #2 at f1142!
    if (frame >= 1106 && frame < 1180) {
      var shots = [
        { sF: 1108, eF: 1126, x0: 660, y0: 930, x1: 858, y1: 878, deflect: true },
        { sF: 1112, eF: 1126, x0: 660, y0: 905, x1: 855, y1: 915, deflect: true },
        { sF: 1124, eF: 1166, x0: 665, y0: 920, x1: 790, y1: 770, vaultBox: true }, // Grok springboard!
        { sF: 1130, eF: 1160, x0: 670, y0: 950, x1: 870, y1: 820, deflect: true }
      ];
      for (var b = 0; b < shots.length; b++) {
        var sh = shots[b];
        if (frame < sh.sF) continue;
        var p = seg(frame, sh.sF, sh.eF);
        var bx = lerp(sh.x0, sh.x1, p);
        var by = lerp(sh.y0, sh.y1, p) - Math.sin(p * Math.PI) * 55;
        var brot = p * 5.2;
        var balpha = 1;

        if (sh.vaultBox && frame >= 1142) {
          // Grok kicks off this text box downward-left!
          var kdt = (frame - 1142) / 30;
          bx = lerp(sh.x0, sh.x1, seg(1142, sh.sF, sh.eF)) - kdt * 240;
          by = lerp(sh.y0, sh.y1, seg(1142, sh.sF, sh.eF)) - Math.sin(seg(1142, sh.sF, sh.eF) * Math.PI) * 55 + kdt * 340;
          brot += kdt * 12;
          balpha = 1 - seg(frame, 1152, 1172);
        } else if (sh.deflect && frame >= sh.eF) {
          var ddt = (frame - sh.eF) / 30;
          bx = sh.x1 - ddt * 280;
          by = sh.y1 - ddt * 190 + 0.5 * 700 * ddt * ddt;
          brot += ddt * 11;
          balpha = 1 - seg(frame, sh.eF + 8, sh.eF + 22);
        }

        if (balpha > 0.02) {
          drawBoxCentered(ctx, bx, by, 108, 34, {
            rot: brot,
            alpha: balpha,
            accent: '#10A37F',
            lines: 2,
            glow: sh.vaultBox ? 0.6 : 0.3
          });
        }
      }
    }

    // 4. Gemini's spinning tab boomerangs (f1252..1305) intercepted by ChatGPT's window at f1280
    if (frame >= 1252 && frame < 1308) {
      for (var m = 0; m < 3; m++) {
        var startM = 1254 + m * 4;
        var hitM = 1280 + m * 2;
        if (frame < startM) continue;
        var mx, my, mrot, malpha = 1;
        if (frame < hitM) {
          var mp = seg(frame, startM, hitM);
          mx = lerp(1110, 915, mp);
          my = lerp(890 - m * 26, 760 + m * 36, mp) - Math.sin(mp * Math.PI) * 50;
          mrot = frame * 0.65 + m;
        } else {
          var rdt = (frame - hitM) / 30;
          mx = 915 + rdt * (220 + m * 50);
          my = (760 + m * 36) - rdt * 260 + 0.5 * 750 * rdt * rdt;
          mrot = frame * 0.9;
          malpha = 1 - seg(frame, hitM + 8, hitM + 22);
        }
        if (malpha > 0.02) {
          if (frame < hitM) {
            window.TLP.fx.drawSmearArc(ctx, mx + 60, my - 10, mx + 25, my - 20, mx, my, 10, '#60a5fa', 0.45);
          }
          drawTabCentered(ctx, mx, my, 96, 32, {
            rot: mrot,
            alpha: malpha,
            faviconSeed: 70 + m,
            shieldGlow: 0.9
          });
        }
      }
    }
  }

  // --------------------------------------------------------------------------
  // Beat 3C & 3D: Chaotic dragged & overlapping dark-mode desktop windows
  // --------------------------------------------------------------------------
  function drawChaosWindows(ctx, frame) {
    if (frame < 1192 || frame >= 1535) return;
    var fadeOut = frame >= 1500 ? (1 - seg(frame, 1500, 1535)) : 1;
    var freezeScale = (frame >= 1485 && frame < 1500) ? 0 : 1;

    // Window A: Grok grabs & swings like a bat (1200..1260), then floats in chaos pile
    var waX, waY, waRot, waAlpha = seg(frame, 1192, 1206) * fadeOut;
    if (frame < 1265) {
      var swingP = seg(frame, 1215, 1245);
      waX = lerp(470, 695, easeOutCubic(swingP));
      waY = lerp(845, 760, easeOutCubic(swingP));
      waRot = lerp(-0.62, 0.42, easeOutBack(swingP));
      // Draw huge smear arc on Grok's window-bat swing (1224..1240)
      if (frame >= 1224 && frame <= 1242) {
        window.TLP.fx.drawSmearArc(ctx, 510, 860, 620, 690, 750, 770, 32, '#d4d4dc', 0.55 * (1 - seg(frame, 1235, 1242)));
      }
    } else {
      var driftA = easeOutCubic(seg(frame, 1265, 1410));
      waX = lerp(695, 730, driftA) + Math.sin(frame * 0.05) * 10 * freezeScale;
      waY = lerp(760, 640, driftA) + Math.cos(frame * 0.04) * 8 * freezeScale;
      waRot = lerp(0.42, -0.14, driftA);
    }
    drawWinCentered(ctx, waX, waY, 270, 185, {
      bodyType: 'blank',
      accent: '#3c3c3c',
      rot: waRot,
      alpha: 0.92 * waAlpha,
      corrupt: frame >= 1500 ? seg(frame, 1500, 1525) : 0,
      seed: 1201
    });

    // Window B: ChatGPT shoves sideways to block Gemini's tab boomerang (1250..1310)
    if (frame >= 1246) {
      var wbIn = seg(frame, 1246, 1260);
      var shoveP = easeOutCubic(seg(frame, 1262, 1284));
      var wbX = lerp(730, 880, shoveP);
      var wbY = 795;
      var wbRot = lerp(-0.08, 0.04, shoveP);
      if (frame >= 1280 && frame < 1290) {
        // Rattle on boomerang impact
        wbX += Math.sin(frame * 2.5) * 7;
      }
      if (frame >= 1310) {
        var driftB = easeInOutCubic(seg(frame, 1310, 1430));
        wbX = lerp(880, 990, driftB);
        wbY = lerp(795, 695, driftB);
        wbRot = lerp(0.04, 0.11, driftB);
      }
      drawWinCentered(ctx, wbX, wbY, 245, 285, {
        bodyType: 'browser',
        accent: '#4285F4',
        rot: wbRot,
        alpha: 0.94 * wbIn * fadeOut,
        corrupt: frame >= 1500 ? seg(frame, 1500, 1525) : 0,
        seed: 1202
      });
    }

    // Window C: Tumbling dark-mode window flying past Claude (1315..1380) — Claude calmly sidesteps!
    if (frame >= 1315 && frame < 1410) {
      var wcP = seg(frame, 1315, 1385);
      var wcX = lerp(1150, 1840, wcP);
      var wcY = lerp(690, 935, wcP) - Math.sin(wcP * Math.PI) * 95;
      var wcRot = wcP * 3.8;
      var wcAlpha = seg(frame, 1315, 1326) * (1 - seg(frame, 1372, 1405));
      drawWinCentered(ctx, wcX, wcY, 220, 148, {
        bodyType: 'blank',
        accent: '#3c3c3c',
        rot: wcRot,
        alpha: 0.9 * wcAlpha,
        seed: 1203
      });
    }

    // Window D: Upper overlapping window during 4-way Dojo climax (1375..1530)
    if (frame >= 1375) {
      var wdIn = easeOutBack(seg(frame, 1375, 1398));
      var wdX = lerp(1240, 1140, seg(frame, 1375, 1475));
      var wdY = lerp(520, 625, seg(frame, 1375, 1475));
      drawWinCentered(ctx, wdX, wdY, 260, 175, {
        bodyType: 'browser',
        accent: '#3c3c3c',
        rot: -0.09,
        scale: wdIn,
        alpha: 0.88 * fadeOut,
        corrupt: frame >= 1500 ? seg(frame, 1500, 1525) : 0,
        seed: 1204
      });
    }

    // Flying shard deflected by Qwen's lantern at frame 1328!
    if (frame >= 1306 && frame < 1358) {
      var shX, shY, shRot, shAlpha = 1;
      if (frame < 1328) {
        var sp = seg(frame, 1306, 1328);
        shX = lerp(1030, 1355, sp);
        shY = lerp(740, 685, sp);
        shRot = sp * 6;
      } else {
        var rP = seg(frame, 1328, 1358);
        shX = lerp(1355, 1470, rP);
        shY = lerp(685, 390, rP);
        shRot = 6 + rP * 10;
        shAlpha = 1 - rP;
      }
      ctx.save();
      ctx.translate(shX, shY);
      ctx.rotate(shRot);
      ctx.globalAlpha = shAlpha;
      ctx.fillStyle = '#d4d4dc';
      ctx.strokeStyle = '#ffffff';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(-22, -6);
      ctx.lineTo(24, 0);
      ctx.lineTo(-14, 14);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    }
  }

  // --------------------------------------------------------------------------
  // SHOT 4 PROPS: Giant Red Error Window, Solo-Fail Props (Wall, Dome, Jaws)
  // --------------------------------------------------------------------------
  function drawGiantRedError(ctx, frame) {
    if (frame < 1500) return;

    var slamScale = easeOutBack(seg(frame, 1500, 1516));
    var errX = 960;
    var errY = 380;
    var errW = 680;
    var errH = 300;

    // Pulse bigger when absorbing Grok's lightning (1696..1728) & grow menacingly toward f2099
    var absorbBoost = 0;
    if (frame >= 1694 && frame < 1735) {
      absorbBoost = Math.sin(seg(frame, 1694, 1735) * Math.PI) * 0.14;
    }
    var endgameGrow = seg(frame, 1700, 2099) * 0.08;
    var pulse = 0.5 + 0.5 * Math.sin((frame - 1500) * 0.24);
    var totalScale = slamScale * (1 + absorbBoost + endgameGrow + pulse * 0.015);

    // Subtle sinister hover/glitch jitter
    var jx = (rand(frame * 19 + 5) > 0.88) ? (rand(frame * 29) * 2 - 1) * 9 : 0;
    var jy = Math.sin((frame - 1500) * 0.08) * 6;

    // Ominous crimson aura halo behind the Red Error Window
    ctx.save();
    var haloR = 390 + pulse * 45 + absorbBoost * 180;
    var halo = ctx.createRadialGradient(errX, errY, 60, errX, errY, haloR);
    halo.addColorStop(0, 'rgba(230, 57, 70, 0.42)');
    halo.addColorStop(0.55, 'rgba(230, 57, 70, 0.14)');
    halo.addColorStop(1, 'rgba(230, 57, 70, 0.0)');
    ctx.fillStyle = halo;
    ctx.beginPath();
    ctx.arc(errX, errY, haloR, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    // Expanding red shockwave rings on slam (1500..1535) and Grok absorb blast (1712..1745)
    if (frame < 1538) {
      var rp = seg(frame, 1500, 1538);
      drawPulseRing(ctx, errX, errY, lerp(90, 920, easeOutExpo(rp)), '#e63946', (1 - rp) * 0.9, 10 * (1 - rp) + 2);
      drawPulseRing(ctx, errX, errY, lerp(50, 620, easeOutCubic(rp)), '#ff858d', (1 - rp) * 0.7, 5);
    }
    if (frame >= 1712 && frame < 1746) {
      var gp = seg(frame, 1712, 1746);
      drawPulseRing(ctx, errX, errY, lerp(110, 760, easeOutExpo(gp)), '#e63946', (1 - gp) * 0.95, 12 * (1 - gp) + 2);
    }

    drawWinCentered(ctx, errX + jx, errY + jy, errW, errH, {
      titleText: '',
      bodyType: 'error',
      accent: '#e63946',
      bg: '#231618',
      scale: totalScale,
      errorPulse: clamp(pulse + absorbBoost * 3, 0, 1.5),
      corrupt: clamp(0.35 + seg(frame, 1500, 1800) * 0.55, 0, 1),
      seed: 1500 + Math.floor(frame / 4)
    });
  }

  // Solo Fail 2: ChatGPT's 15-box defensive text wall eaten box-by-box by red jaws (1755..1855)
  function drawChatGPTSoloWall(ctx, frame) {
    if (frame < 1752 || frame >= 1858) return;
    var fx = window.TLP.fx;

    // 3 columns x 5 rows between ChatGPT (x=680) and Red Error (x=960, y=380)
    var cols = 3, rows = 5;
    for (var c = 0; c < cols; c++) {
      for (var r = 0; r < rows; r++) {
        var idx = c * rows + r;
        var spawnF = 1755 + r * 4 + c * 3;
        if (frame < spawnF) continue;

        // Eat order: top-right first (col 2, row 4 -> down to col 0, row 0)
        var eatOrder = (cols - 1 - c) * rows + (rows - 1 - r);
        var eatF = 1790 + eatOrder * 3;

        var bx = 775 + c * 92;
        var by = 980 - r * 54;
        var popScale = easeOutBack(seg(frame, spawnF, spawnF + 8));

        if (frame < eatF) {
          drawBoxCentered(ctx, bx, by, 86, 46, {
            scale: popScale,
            accent: '#10A37F',
            lines: 2,
            glow: 0.45
          });
        } else if (frame < eatF + 12) {
          var ep = seg(frame, eatF, eatF + 12);
          var jx = (rand(idx * 43 + frame * 7) * 2 - 1) * 10;
          var jy = (rand(idx * 59 + frame * 11) * 2 - 1) * 8;
          drawBoxCentered(ctx, bx + jx, by + jy, 86, 46, {
            scale: lerp(1.06, 0.4, ep),
            alpha: 1 - ep,
            accent: '#e63946',
            corrupt: 1,
            lines: 2
          });
          fx.drawParticles(ctx, bx, by, 8, ep, {
            color: '#e63946',
            speed: 150,
            spread: Math.PI * 2,
            size: 7,
            gravity: 90,
            seed: 1790 + idx * 19,
            shape: 'square'
          });
        }
      }
    }

    // Red corruption jaws surging down into ChatGPT's wall (1786..1846)
    if (frame >= 1786 && frame < 1848) {
      var jp = seg(frame, 1786, 1835);
      var jfade = 1 - seg(frame, 1835, 1848);
      ctx.save();
      ctx.globalAlpha = jfade;
      drawRedJawsTendril(ctx, 940, 460, 770, 960, 1786 + Math.floor(frame / 2) * 13, jp, 9);
      drawRedJawsTendril(ctx, 1010, 480, 865, 880, 1811 + Math.floor(frame / 2) * 17, clamp(jp * 1.15, 0, 1), 7);
      drawRedJawsTendril(ctx, 880, 450, 780, 790, 1843 + Math.floor(frame / 2) * 23, clamp(jp * 1.25, 0, 1), 6);
      ctx.restore();
    }
  }

  // Solo Fail 3: Gemini's 16-tab glowing dome forcefully closed by red X-slashes (1868..1962)
  function drawGeminiSoloDome(ctx, frame) {
    if (frame < 1868 || frame >= 1965) return;
    var fx = window.TLP.fx;
    var numTabs = 16;
    var dcx = 1045, dcy = 910;

    for (var i = 0; i < numTabs; i++) {
      var spawnF = 1872 + Math.floor(i * 1.4);
      if (frame < spawnF) continue;

      var u = i / (numTabs - 1);
      var ang = lerp(-Math.PI * 0.94, -Math.PI * 0.14, u);
      var r = (i % 2 === 0) ? 168 : 220;
      var tx = dcx + Math.cos(ang) * r;
      var ty = dcy + Math.sin(ang) * r;

      var pop = easeOutBack(seg(frame, spawnF, spawnF + 7));
      // Close rapidly one-by-one from f1900..1946
      var closeF = 1900 + i * 3;
      var closed = frame >= closeF ? seg(frame, closeF, closeF + 7) : 0;
      var alpha = frame >= closeF + 7 ? 0 : (1 - Math.max(0, (closed - 0.55) / 0.45));

      if (alpha > 0.02) {
        drawTabCentered(ctx, tx, ty, 98, 34, {
          rot: ang + Math.PI * 0.5,
          scale: pop * (1 - closed * 0.35),
          alpha: alpha,
          faviconSeed: 100 + i,
          closed: closed,
          shieldGlow: (1 - closed) * 0.95
        });
      }

      // Red glitch X-slash popping each tab closed!
      if (frame >= closeF - 2 && frame < closeF + 11) {
        drawRedXSlash(ctx, tx, ty, 34, seg(frame, closeF - 2, closeF + 11));
      }
      if (frame >= closeF && frame < closeF + 12) {
        fx.drawParticles(ctx, tx, ty, 6, seg(frame, closeF, closeF + 12), {
          color: '#e63946',
          speed: 145,
          spread: Math.PI * 2,
          size: 6,
          gravity: 110,
          seed: 1900 + i * 29,
          shape: 'shard'
        });
      }
    }
  }

  // --------------------------------------------------------------------------
  // CHARACTER CHOREOGRAPHY COMPUTATION (All 5 AI Stick Figures)
  // --------------------------------------------------------------------------
  function getGrokState(frame) {
    var s = {
      x: 380, y: GROUND_Y, scale: 1, facing: 1,
      pose: 'crouch', phase: frame * 0.14,
      headTilt: 0, squashX: 1, squashY: 1, lean: 0.1,
      prop: { bolt: true, boltCharge: 0.75, smirk: true },
      smear: null
    };

    // Beat 3A: Grok Lightning Strike (900..1049) — matches Act 1 f899 brace crouch
    if (frame < 916) {
      var p = seg(frame, 900, 916);
      s.pose = p < 0.35 ? 'brace' : 'crouch';
      s.squashX = lerp(1, 1.18, p);
      s.squashY = lerp(1, 0.84, p);
      s.prop.boltCharge = 1.0;
    } else if (frame < 955) {
      // High leap forward with lightning spear
      var p2 = seg(frame, 916, 954);
      s.x = lerp(380, 505, easeOutCubic(p2));
      s.y = GROUND_Y - Math.sin(p2 * Math.PI * 0.85) * 305;
      s.pose = p2 > 0.65 ? 'cast' : 'jump';
      s.lean = 0.28;
      s.prop.boltCharge = 1.0;
    } else if (frame <= 957) {
      // Hit-stop impact frame!
      s.x = 508;
      s.y = 745;
      s.pose = 'cast';
      s.lean = 0.35;
      s.prop.boltCharge = 1.0;
    } else if (frame < 982) {
      // Fall to taskbar & land with squash
      var p3 = seg(frame, 957, 976);
      s.x = lerp(508, 480, p3);
      s.y = lerp(745, GROUND_Y, easeInCubic(p3));
      s.pose = p3 < 1 ? 'drop' : 'land';
      if (frame >= 976) {
        var lp = seg(frame, 976, 982);
        s.squashX = lerp(1.24, 1, lp);
        s.squashY = lerp(0.78, 1, lp);
      }
    } else if (frame < 1015) {
      // Cocky bounce & grin
      s.x = 480;
      s.pose = 'idle';
      s.headTilt = -0.1;
      s.prop.boltCharge = 0.65;
    } else if (frame < 1095) {
      // Lightning dash toward Gemini!
      var dp = seg(frame, 1015, 1095);
      s.x = lerp(480, 845, easeInOutCubic(dp));
      s.y = GROUND_Y - (dp > 0.65 ? Math.sin(seg(frame, 1068, 1095) * Math.PI) * 145 : 0);
      s.pose = dp > 0.72 ? 'kick' : 'run';
      s.lean = 0.3;
      s.prop.boltCharge = 0.95;
    } else if (frame < 1134) {
      // Rebound back off Gemini's shield & sprint toward ChatGPT's flying text box
      var rp = seg(frame, 1095, 1118);
      if (frame < 1118) {
        s.x = lerp(845, 705, easeOutCubic(rp));
        s.y = GROUND_Y - Math.sin(rp * Math.PI) * 165;
        s.pose = 'jump';
        s.lean = -0.15;
      } else {
        var sp2 = seg(frame, 1118, 1134);
        s.x = lerp(705, 738, sp2);
        s.y = lerp(GROUND_Y, 855, easeOutCubic(sp2));
        s.pose = 'jump';
      }
    } else if (frame < 1152) {
      // Vault-kick off flying text box at f1142 -> dive kick into Gemini's shield at f1150!
      if (frame < 1142) {
        s.x = lerp(738, 745, seg(frame, 1134, 1142));
        s.y = 845;
        s.pose = 'crouch';
        s.squashX = 1.2;
        s.squashY = 0.82;
      } else {
        var vk = seg(frame, 1142, 1150);
        s.x = lerp(745, 858, easeOutCubic(vk));
        s.y = lerp(845, 865, vk) - Math.sin(vk * Math.PI) * 65;
        s.pose = 'kick';
        s.lean = 0.36;
        s.prop.boltCharge = 1.0;
      }
    } else if (frame < 1205) {
      // Bounce back left & grab window
      var bp = seg(frame, 1152, 1185);
      s.x = lerp(858, 520, easeOutCubic(bp));
      s.y = GROUND_Y - Math.sin(bp * Math.PI) * 180;
      s.pose = bp < 1 ? 'jump' : 'crouch';
    } else if (frame < 1265) {
      // Beat 3C: Grab window edge like a bat & swing!
      var wp = seg(frame, 1205, 1245);
      s.x = lerp(520, 615, easeOutCubic(wp));
      s.pose = wp < 0.45 ? 'drag' : 'punch';
      s.lean = wp < 0.45 ? -0.2 : 0.35;
      s.prop.boltCharge = 0.8;
    } else if (frame < 1370) {
      // Skirmish left-center
      var k = seg(frame, 1265, 1370);
      s.x = lerp(615, 550, Math.sin(k * Math.PI));
      s.pose = 'run';
      s.lean = 0.2;
    } else if (frame < 1475) {
      // Beat 3D: Leap into 4-way center Dojo clash!
      var cp = seg(frame, 1370, 1475);
      s.x = lerp(550, 885, easeInCubic(cp));
      s.y = GROUND_Y - Math.sin(cp * Math.PI * 0.78) * 265;
      s.pose = cp > 0.65 ? 'punch' : 'jump';
      s.lean = 0.32;
      s.prop.boltCharge = 1.0;
    } else if (frame < 1485) {
      // Recoil onto taskbar
      var rcp = seg(frame, 1475, 1485);
      s.x = lerp(885, 650, easeOutCubic(rcp));
      s.y = lerp(770, GROUND_Y, easeInCubic(rcp));
      s.pose = 'land';
    } else if (frame < 1500) {
      // Eerie freeze looking up
      s.x = 650;
      s.pose = 'watch';
      s.headTilt = -0.45;
      s.prop.boltCharge = 0.2;
    } else if (frame < 1640) {
      // Beat 4A: Skid back in shock as Red Error erupts
      var sk = seg(frame, 1500, 1548);
      s.x = lerp(650, 460, easeOutCubic(sk));
      s.pose = sk < 0.65 ? 'skid' : 'watch';
      s.headTilt = -0.5;
      s.prop.smirk = frame < 1530;
      s.prop.boltCharge = 0.5;
    } else if (frame < 1690) {
      // Beat 4B: Grok charges biggest lightning bolt & leaps!
      var gp = seg(frame, 1640, 1690);
      s.x = lerp(460, 535, easeOutCubic(gp));
      s.y = GROUND_Y - easeOutCubic(seg(frame, 1652, 1688)) * 240;
      s.pose = gp > 0.45 ? 'cast' : 'jump';
      s.lean = 0.22;
      s.headTilt = -0.35;
      s.prop.smirk = true; // Last cocky grin before failing!
      s.prop.boltCharge = 1.0;
    } else if (frame < 1713) {
      // Firing bolt -> shock as red error absorbs it! Bolt turns RED!
      s.x = 535;
      s.y = 780;
      s.pose = frame < 1702 ? 'cast' : 'brace';
      s.headTilt = -0.45;
      s.prop.smirk = frame < 1698; // Smirk vanishes as bolt turns red!
      s.prop.boltCharge = frame < 1702 ? 1.0 : 0.6;
      if (frame >= 1696) {
        s.prop.boltColor = '#e63946';
      }
    } else if (frame < 1748) {
      // Knockback tumble to taskbar! Smirk GONE!
      var kp = seg(frame, 1713, 1742);
      s.x = lerp(535, 340, easeOutCubic(kp));
      s.y = lerp(780, GROUND_Y, easeInCubic(kp)) - Math.sin(kp * Math.PI) * 90;
      s.pose = kp < 0.85 ? 'knockback' : 'exhausted';
      s.lean = -0.35 * (1 - kp);
      s.prop.smirk = false;
      s.prop.bolt = false;
      s.prop.boltCharge = 0;
    } else {
      // Defeated/regrouping on left taskbar -> handoff x=360 at f2099
      s.x = lerp(340, 360, seg(frame, 1750, 2075));
      s.y = GROUND_Y;
      s.pose = 'exhausted';
      s.facing = 1;
      s.headTilt = frame > 2075 ? -0.15 : -0.35;
      s.prop.smirk = false;
      s.prop.bolt = (frame % 26 < 4); // Faint sputtering spark
      s.prop.boltCharge = 0.15;
    }

    return s;
  }

  function getChatGPTState(frame) {
    var s = {
      x: 660, y: 425, scale: 1, facing: -1,
      pose: 'idle', phase: frame * 0.12,
      headTilt: 0, squashX: 1, squashY: 1, lean: 0,
      prop: { swirlPhase: frame * 0.08, chestGlow: 0.55 }
    };

    // Beat 3A: Perched atop 14-box tower (exact Act 1 f899: y=572) -> mid-air flip!
    if (frame < 955) {
      s.x = 660;
      s.y = 572; // Matches Act 1 exact tower summit!
      s.facing = -1;
      s.pose = 'brace';
      s.headTilt = 0.22;
    } else if (frame < 1028) {
      var fp = seg(frame, 957, 1025);
      s.x = lerp(660, 710, easeOutCubic(fp));
      s.y = lerp(572, GROUND_Y, easeInCubic(fp)) - Math.sin(fp * Math.PI) * 190;
      s.pose = fp < 0.88 ? 'flip' : 'land';
      s.phase = fp * 2.2;
      s.facing = 1;
      s.prop.chestGlow = 0.8;
    } else if (frame < 1105) {
      // Ready stance, shifting left slightly to launch text-box barrage
      var p2 = seg(frame, 1028, 1095);
      s.x = lerp(710, 635, easeInOutCubic(p2));
      s.y = GROUND_Y;
      s.facing = 1;
      s.pose = 'crouch';
      s.prop.chestGlow = 0.85;
    } else if (frame < 1195) {
      // Launching rapid text-box barrage!
      s.x = 635;
      s.y = GROUND_Y;
      s.facing = 1;
      s.pose = frame < 1148 ? 'cast' : 'idle';
      s.lean = frame < 1148 ? 0.2 : 0;
      s.prop.chestGlow = 1.0;
    } else if (frame < 1255) {
      // Moving center to grab vertical browser window
      var p3 = seg(frame, 1195, 1255);
      s.x = lerp(635, 760, easeInOutCubic(p3));
      s.y = GROUND_Y;
      s.facing = 1;
      s.pose = 'run';
    } else if (frame < 1310) {
      // Beat 3C: Shoves window sideways to block Gemini's tab boomerang!
      var sp = seg(frame, 1255, 1285);
      s.x = lerp(760, 815, easeOutCubic(sp));
      s.y = GROUND_Y;
      s.facing = 1;
      s.pose = sp < 0.85 ? 'drag' : 'brace';
      s.lean = 0.25;
      s.prop.chestGlow = 0.9;
    } else if (frame < 1370) {
      s.x = lerp(815, 755, seg(frame, 1310, 1370));
      s.y = GROUND_Y;
      s.facing = 1;
      s.pose = 'crouch';
    } else if (frame < 1475) {
      // Beat 3D: Vault into 4-way center clash!
      var cp = seg(frame, 1370, 1475);
      s.x = lerp(755, 922, easeInCubic(cp));
      s.y = GROUND_Y - Math.sin(cp * Math.PI * 0.82) * 235;
      s.facing = 1;
      s.pose = cp > 0.6 ? 'punch' : 'jump';
      s.lean = 0.28;
      s.prop.chestGlow = 1.0;
    } else if (frame < 1485) {
      var rp = seg(frame, 1475, 1485);
      s.x = lerp(922, 815, easeOutCubic(rp));
      s.y = lerp(795, GROUND_Y, easeInCubic(rp));
      s.facing = 1;
      s.pose = 'land';
    } else if (frame < 1500) {
      s.x = 815;
      s.y = GROUND_Y;
      s.facing = 1;
      s.pose = 'watch';
      s.headTilt = -0.45;
    } else if (frame < 1750) {
      // Beat 4A..4B: Skid back in shock, watching Grok fail
      var sk = seg(frame, 1500, 1550);
      s.x = lerp(815, 675, easeOutCubic(sk));
      s.y = GROUND_Y;
      s.facing = 1;
      s.pose = sk < 0.65 ? 'skid' : 'watch';
      s.headTilt = -0.45;
      s.prop.chestGlow = 0.4;
    } else if (frame < 1830) {
      // Beat 4C: Frantically spawns defensive text-box wall!
      s.x = 675;
      s.y = GROUND_Y;
      s.facing = 1;
      s.pose = frame < 1795 ? 'cast' : 'brace';
      s.lean = frame < 1795 ? 0.18 : -0.15;
      s.headTilt = -0.25;
      s.prop.chestGlow = 1.0;
    } else if (frame < 1860) {
      // Wall dissolves -> ChatGPT stumbles backward!
      var kp = seg(frame, 1830, 1856);
      s.x = lerp(675, 535, easeOutCubic(kp));
      s.y = GROUND_Y - Math.sin(kp * Math.PI) * 38;
      s.facing = 1;
      s.pose = kp < 0.65 ? 'knockback' : 'exhausted';
      s.lean = -0.28 * (1 - kp);
      s.prop.chestGlow = 0.2;
    } else {
      // Defeated/regrouping -> handoff x=540 at f2099
      s.x = lerp(535, 540, seg(frame, 1860, 2075));
      s.y = GROUND_Y;
      s.facing = 1;
      s.pose = 'exhausted';
      s.headTilt = frame > 2075 ? -0.12 : -0.35;
      s.prop.chestGlow = 0.12;
    }

    return s;
  }

  function getGeminiState(frame) {
    var s = {
      x: 960, y: GROUND_Y, scale: 1, facing: -1,
      pose: 'idle', phase: frame * 0.16,
      headTilt: 0, squashX: 1, squashY: 1, lean: 0,
      prop: { sparkles: true, sparkleOrbit: frame * 0.14 }
    };

    if (frame < 1050) {
      // Watches Grok blast tower, slides slightly right to ready shield
      var p = seg(frame, 970, 1050);
      s.x = lerp(960, 1015, easeOutCubic(p));
      s.facing = -1;
      s.pose = frame > 1015 ? 'brace' : 'watch';
    } else if (frame < 1165) {
      // Beat 3B: Holds curved glowing blue tab shield wall!
      s.x = 1015;
      s.facing = -1;
      s.pose = 'block';
      s.lean = -0.12;
      s.prop.sparkleOrbit = frame * 0.32;
      // Flinch recoil slightly on shield impacts 1095, 1125, 1150
      if ((frame >= 1095 && frame < 1102) || (frame >= 1125 && frame < 1132) || (frame >= 1150 && frame < 1157)) {
        s.x += 12;
        s.squashX = 1.12;
        s.squashY = 0.9;
      }
    } else if (frame < 1200) {
      // Flings counter-tabs outward!
      s.x = lerp(1015, 1070, seg(frame, 1165, 1200));
      s.facing = -1;
      s.pose = 'cast';
      s.lean = -0.2;
      s.prop.sparkleOrbit = frame * 0.28;
    } else if (frame < 1275) {
      // Beat 3C: Launches tab boomerangs across desktop
      s.x = lerp(1070, 1110, seg(frame, 1200, 1255));
      s.facing = -1;
      s.pose = frame >= 1250 ? 'cast' : 'run';
      s.prop.sparkleOrbit = frame * 0.26;
    } else if (frame < 1370) {
      // Zips dynamically across mid-right
      var zp = seg(frame, 1275, 1370);
      s.x = lerp(1110, 1175, zp);
      s.y = GROUND_Y - Math.sin(zp * Math.PI) * 170;
      s.facing = -1;
      s.pose = 'jump';
    } else if (frame < 1475) {
      // Beat 3D: Hyper-speed dive into 4-way center clash!
      var cp = seg(frame, 1370, 1475);
      s.x = lerp(1175, 1005, easeInCubic(cp));
      s.y = GROUND_Y - Math.sin(cp * Math.PI * 0.85) * 280;
      s.facing = -1;
      s.pose = cp > 0.65 ? 'kick' : 'jump';
      s.lean = -0.32;
      s.prop.sparkleOrbit = frame * 0.38;
    } else if (frame < 1485) {
      var rp = seg(frame, 1475, 1485);
      s.x = lerp(1005, 1095, easeOutCubic(rp));
      s.y = lerp(755, GROUND_Y, easeInCubic(rp));
      s.facing = -1;
      s.pose = 'land';
    } else if (frame < 1500) {
      s.x = 1095;
      s.facing = -1;
      s.pose = 'watch';
      s.headTilt = 0.42;
    } else if (frame < 1860) {
      // Beat 4A..4C: Shocked watching error & teammates fail
      var sk = seg(frame, 1500, 1550);
      s.x = lerp(1095, 1080, sk);
      s.facing = -1;
      s.pose = sk < 0.65 ? 'skid' : 'watch';
      s.headTilt = 0.42;
    } else if (frame < 1898) {
      // Beat 4D: Hyper-speed zip around deploying 16-tab dome!
      var hp = seg(frame, 1860, 1895);
      s.x = 1045 + Math.sin(hp * Math.PI * 3) * 95 * (1 - hp * 0.7);
      s.y = GROUND_Y - Math.abs(Math.sin(hp * Math.PI * 2)) * 90 * (1 - hp);
      s.facing = -1;
      s.pose = hp > 0.75 ? 'cast' : 'run';
      s.prop.sparkleOrbit = frame * 0.45;
    } else if (frame < 1946) {
      // Holding tab dome as red X-slashes snap tabs shut!
      s.x = 1045;
      s.y = GROUND_Y;
      s.facing = -1;
      s.pose = 'block';
      s.headTilt = 0.3;
      s.prop.sparkleOrbit = frame * 0.25;
    } else if (frame < 1972) {
      // Skids back exhausted to join Grok & ChatGPT!
      var kp = seg(frame, 1946, 1970);
      s.x = lerp(1045, 725, easeOutCubic(kp));
      s.y = GROUND_Y - Math.sin(kp * Math.PI) * 55;
      s.facing = 1;
      s.pose = kp < 0.7 ? 'knockback' : 'exhausted';
      s.prop.sparkles = true;
      s.prop.sparkleOrbit = frame * 0.06;
    } else {
      // Exhausted/regrouping -> handoff x=720 at f2099
      s.x = lerp(725, 720, seg(frame, 1972, 2075));
      s.y = GROUND_Y;
      s.facing = 1;
      s.pose = 'exhausted';
      s.headTilt = frame > 2075 ? -0.1 : -0.35;
      s.prop.sparkles = true;
      s.prop.sparkleOrbit = frame * 0.05;
    }

    return s;
  }

  function getQwenState(frame) {
    var BRIDGE_Y = 760;
    var s = {
      x: 1360, y: BRIDGE_Y, scale: 1, facing: -1,
      pose: 'idle', phase: frame * 0.1,
      headTilt: 0, squashX: 1, squashY: 1, lean: 0,
      prop: { lantern: true, lanternGlow: 0.75, lanternSwing: Math.sin(frame * 0.08) * 0.15 }
    };

    if (frame < 1305) {
      // Calmly poised on the folder bridge watching the brawl
      s.x = 1360;
      s.y = BRIDGE_Y;
      s.facing = -1;
      s.pose = 'watch';
    } else if (frame < 1360) {
      // Beat 3C: Swiftly dashes across folder bridge deflecting flying shard with lantern!
      var dp = seg(frame, 1305, 1345);
      s.x = lerp(1310, 1410, easeInOutCubic(dp));
      s.y = BRIDGE_Y;
      s.facing = -1;
      s.pose = (frame >= 1322 && frame < 1336) ? 'punch' : 'run';
      s.prop.lanternGlow = 1.0;
      s.prop.lanternSwing = (frame >= 1322 && frame < 1336) ? -0.8 : 0.25;
    } else if (frame < 1375) {
      s.x = lerp(1410, 1345, seg(frame, 1360, 1375));
      s.y = BRIDGE_Y;
      s.pose = 'crouch';
    } else if (frame < 1475) {
      // Beat 3D: Glides off bridge into 4-way center clash!
      var cp = seg(frame, 1375, 1475);
      s.x = lerp(1345, 1055, easeInCubic(cp));
      s.y = lerp(BRIDGE_Y, 748, cp) - Math.sin(cp * Math.PI) * 90;
      s.facing = -1;
      s.pose = cp > 0.65 ? 'cast' : 'jump';
      s.lean = -0.25;
      s.prop.lanternGlow = 1.0;
    } else if (frame < 1485) {
      // Graceful leap back onto folder bridge
      var rp = seg(frame, 1475, 1485);
      s.x = lerp(1055, 1340, easeOutCubic(rp));
      s.y = lerp(748, BRIDGE_Y, rp) - Math.sin(rp * Math.PI) * 55;
      s.facing = -1;
      s.pose = 'land';
    } else if (frame < 1500) {
      s.x = 1340;
      s.y = BRIDGE_Y;
      s.facing = -1;
      s.pose = 'watch';
      s.headTilt = 0.42;
    } else if (frame < 1970) {
      // Beat 4A..4D: Steadies on rattling bridge watching teammates fail
      s.x = 1355;
      s.y = BRIDGE_Y + (frame >= 1560 && frame < 1640 ? Math.sin(frame * 0.9) * 3 : 0);
      s.facing = -1;
      s.pose = frame < 1555 ? 'brace' : 'watch';
      s.headTilt = 0.4;
      s.prop.lanternGlow = 0.65;
    } else if (frame < 2054) {
      // Beat 4E: Raises glowing purple lantern to reinforce bridge bastion!
      s.x = 1360;
      s.y = BRIDGE_Y;
      s.facing = -1;
      s.pose = frame < 2036 ? 'channel' : 'brace';
      s.headTilt = 0.25;
      s.prop.lanternGlow = 1.0;
      s.prop.lanternSwing = Math.sin(frame * 0.25) * 0.2;
    } else if (frame < 2076) {
      // Bridge crumbles -> Qwen drops & tumbles down to damaged taskbar beside teammates!
      var fp = seg(frame, 2054, 2075);
      s.x = lerp(1360, 900, easeOutCubic(fp));
      s.y = lerp(BRIDGE_Y, GROUND_Y, easeInCubic(fp)) - Math.sin(fp * Math.PI) * 45;
      s.facing = 1;
      s.pose = fp < 0.8 ? 'knockback' : 'land';
      s.prop.lanternGlow = 0.3;
    } else {
      // Exhausted/regrouping on taskbar -> exact handoff x=900 at f2099
      s.x = 900;
      s.y = GROUND_Y;
      s.facing = 1;
      s.pose = 'exhausted';
      s.headTilt = -0.15;
      s.prop.lanternGlow = 0.25;
      s.prop.lanternSwing = 0.05;
    }

    return s;
  }

  function getClaudeState(frame) {
    var s = {
      x: 1620, y: GROUND_Y, scale: 1, facing: -1,
      pose: 'watch', phase: frame * 0.08,
      headTilt: 0, squashX: 1, squashY: 1, lean: 0,
      prop: { bubble: null, bubbleScale: 0, dotPhase: frame * 0.12 },
      glow: 0
    };

    if (frame < 1335) {
      // Completely calm far right watching the dojo brawl (matches Act 1 f899 "..." bubble)
      s.x = 1620;
      s.pose = 'watch';
      s.headTilt = Math.sin(frame * 0.03) * 0.06;
      if (frame < 932) {
        s.prop.bubble = 'dots';
        s.prop.bubbleScale = 1 - seg(frame, 916, 932);
      } else if (frame >= 1170 && frame < 1235) {
        s.prop.bubble = 'dots';
        s.prop.bubbleScale = easeOutBack(seg(frame, 1170, 1184)) * (1 - seg(frame, 1222, 1235));
      }
    } else if (frame < 1375) {
      // Beat 3C: Calm unhurried sidestep as tumbling window flies right past!
      var sp = easeInOutCubic(seg(frame, 1338, 1362));
      s.x = lerp(1620, 1665, sp);
      s.pose = (frame >= 1338 && frame < 1360) ? 'walk' : 'watch';
      s.headTilt = 0.08;
      s.prop.bubble = 'dots';
      s.prop.bubbleScale = easeOutBack(seg(frame, 1338, 1348)) * (1 - seg(frame, 1365, 1375));
    } else if (frame < 1485) {
      s.x = lerp(1665, 1620, seg(frame, 1375, 1410));
      s.pose = 'watch';
      s.headTilt = frame > 1465 ? 0.35 : 0; // Senses something ominous above
    } else if (frame < 1500) {
      // Eerie freeze looking up
      s.x = 1620;
      s.pose = 'watch';
      s.headTilt = 0.45;
    } else if (frame < 2070) {
      // Beat 4A..4D: Calm, attentive observation — studying the error and each teammate's solo fail!
      s.x = lerp(1620, 1560, easeOutCubic(seg(frame, 1520, 1600)));
      s.pose = 'watch';
      s.headTilt = 0.38;
      // Subtle thoughtful "..." bubble right before stepping forward
      if (frame >= 2030 && frame < 2070) {
        s.prop.bubble = 'dots';
        s.prop.bubbleScale = easeOutBack(seg(frame, 2030, 2042)) * (1 - seg(frame, 2060, 2070));
      }
    } else {
      // Beat 4E (2070..2099): CLAUDE STEPS DECISIVELY FORWARD TO x=1220!
      var stepP = easeInOutCubic(seg(frame, 2070, 2097));
      s.x = lerp(1560, 1220, stepP);
      s.facing = -1;
      s.pose = frame < 2096 ? 'walk' : 'idle';
      s.phase = frame * 0.22;
      s.headTilt = 0.08;
      s.glow = lerp(0, 0.38, seg(frame, 2075, 2099));
    }

    return s;
  }

  // --------------------------------------------------------------------------
  // KINETIC VFX LAYER (Lightning, Smears, Impact Flashes, Speed Lines, Bursts)
  // --------------------------------------------------------------------------
  function drawActionVFX(ctx, frame, grok, chatgpt, gemini, qwen) {
    var fx = window.TLP.fx;

    // 1. Beat 3A: Grok's giant lightning bolt into ChatGPT's tower (f950..966)
    if (frame >= 950 && frame < 968) {
      var boltAlpha = frame < 955 ? seg(frame, 950, 955) : (1 - seg(frame, 956, 968));
      fx.drawLightning(ctx, grok.x + 28, grok.y - 95, 660, 720, 955 + frame * 7, {
        color: '#ffffff',
        glowColor: '#93c5fd',
        width: frame <= 956 ? 10 : 6,
        jaggedness: 34,
        branches: 3,
        alpha: boltAlpha
      });
      fx.drawLightning(ctx, grok.x + 25, grok.y - 88, 665, 680, 1955 + frame * 11, {
        color: '#e0f2fe',
        glowColor: '#60a5fa',
        width: 4,
        jaggedness: 24,
        branches: 2,
        alpha: boltAlpha * 0.8
      });
    }
    if (frame >= 955 && frame < 972) {
      var impP = seg(frame, 955, 972);
      fx.drawImpactFlash(ctx, 660, 720, lerp(240, 60, impP), 1 - impP, '#ffffff');
      fx.drawParticles(ctx, 660, 720, 22, impP, {
        color: '#93c5fd', speed: 440, spread: Math.PI * 2, size: 7, gravity: 240, seed: 955, shape: 'shard'
      });
      fx.drawParticles(ctx, 660, 720, 14, impP, {
        color: '#10A37F', speed: 340, spread: Math.PI * 2, size: 8, gravity: 300, seed: 956, shape: 'square'
      });
    }
    // Speed lines during Grok leap & impact (925..960)
    if (frame >= 925 && frame < 962) {
      var sl = frame < 955 ? seg(frame, 925, 955) * 0.65 : (1 - seg(frame, 955, 962));
      fx.drawSpeedLines(ctx, 660, 720, sl, 925 + frame, 'rgba(255,255,255,0.22)');
    }
    // ChatGPT backflip smear arc (965..1015)
    if (frame >= 965 && frame < 1015) {
      fx.drawSmearArc(ctx, chatgpt.x - 50, chatgpt.y - 120, chatgpt.x - 15, chatgpt.y - 170, chatgpt.x + 25, chatgpt.y - 90, 18, '#10A37F', 0.42);
    }

    // 2. Beat 3B: Grok lightning dash & 3 Gemini shield deflects (1095, 1125, 1150)
    if (frame >= 1062 && frame < 1096) {
      fx.drawSmearArc(ctx, grok.x - 110, grok.y - 75, grok.x - 45, grok.y - 105, grok.x + 15, grok.y - 65, 22, '#93c5fd', 0.55);
      fx.drawLightning(ctx, grok.x - 85, grok.y - 70, grok.x + 10, grok.y - 75, 1062 + frame * 5, {
        color: '#ffffff', glowColor: '#93c5fd', width: 3.5, jaggedness: 18, branches: 1, alpha: 0.8
      });
    }
    // Deflect 1 (f1095)
    if (frame >= 1095 && frame < 1108) {
      var d1 = seg(frame, 1095, 1108);
      fx.drawImpactFlash(ctx, 862, 855, lerp(165, 30, d1), 1 - d1, '#ffffff');
      fx.drawParticles(ctx, 862, 855, 14, d1, {
        color: '#60a5fa', speed: 320, spread: Math.PI * 1.4, size: 6, gravity: 180, seed: 1095, shape: 'shard'
      });
    }
    // Deflect 2 (f1125)
    if (frame >= 1125 && frame < 1138) {
      var d2 = seg(frame, 1125, 1138);
      fx.drawImpactFlash(ctx, 855, 895, lerp(175, 35, d2), 1 - d2, '#bfdbfe');
      fx.drawParticles(ctx, 855, 895, 16, d2, {
        color: '#34d399', speed: 300, spread: Math.PI * 1.5, size: 6, gravity: 200, seed: 1125, shape: 'square'
      });
    }
    // Grok vault-kick smear (f1142..1151) & Deflect 3 (f1150)
    if (frame >= 1142 && frame < 1152) {
      fx.drawSmearArc(ctx, 735, 800, 805, 725, 865, 840, 26, '#d4d4dc', 0.7);
      fx.drawSpeedLines(ctx, 865, 855, 0.55, 1142 + frame, 'rgba(191,219,254,0.22)');
    }
    if (frame >= 1150 && frame < 1165) {
      var d3 = seg(frame, 1150, 1165);
      fx.drawImpactFlash(ctx, 865, 855, lerp(200, 40, d3), 1 - d3, '#ffffff');
      fx.drawParticles(ctx, 865, 855, 20, d3, {
        color: '#93c5fd', speed: 390, spread: Math.PI * 2, size: 7, gravity: 190, seed: 1150, shape: 'shard'
      });
    }

    // 3. Beat 3C: Window bat hit (1235), Window block (1280), Qwen lantern deflect (1328)
    if (frame >= 1235 && frame < 1248) {
      var h1 = seg(frame, 1235, 1248);
      fx.drawImpactFlash(ctx, 755, 770, lerp(160, 30, h1), 1 - h1, '#ffffff');
      fx.drawParticles(ctx, 755, 770, 14, h1, {
        color: '#d4d4dc', speed: 320, spread: Math.PI * 2, size: 6, gravity: 220, seed: 1235, shape: 'shard'
      });
    }
    if (frame >= 1280 && frame < 1293) {
      var h2 = seg(frame, 1280, 1293);
      fx.drawImpactFlash(ctx, 915, 785, lerp(155, 30, h2), 1 - h2, '#bfdbfe');
      fx.drawParticles(ctx, 915, 785, 14, h2, {
        color: '#60a5fa', speed: 290, spread: Math.PI * 2, size: 6, gravity: 180, seed: 1280, shape: 'shard'
      });
    }
    if (frame >= 1324 && frame < 1338) {
      var qp = seg(frame, 1324, 1338);
      fx.drawSmearArc(ctx, 1315, 725, 1355, 650, 1405, 705, 22, '#c4b5fd', (1 - qp) * 0.85);
      if (frame >= 1328) {
        var qd = seg(frame, 1328, 1340);
        fx.drawImpactFlash(ctx, 1355, 685, lerp(115, 22, qd), 1 - qd, '#c4b5fd');
        fx.drawParticles(ctx, 1355, 685, 10, qd, {
          color: '#fbbf24', speed: 220, spread: Math.PI * 2, size: 5, gravity: 120, seed: 1328, shape: 'circle'
        });
      }
    }

    // 4. Beat 3D: High-speed 4-way convergence smears & climax clash (f1390..1484)
    if (frame >= 1400 && frame < 1476) {
      var cInt = seg(frame, 1400, 1475);
      fx.drawSpeedLines(ctx, 960, 720, cInt * 0.75, 1400 + frame, 'rgba(255,255,255,0.2)');
      fx.drawSmearArc(ctx, grok.x - 85, grok.y - 60, grok.x - 30, grok.y - 90, grok.x + 15, grok.y - 75, 18, '#93c5fd', 0.55);
      fx.drawSmearArc(ctx, chatgpt.x - 70, chatgpt.y - 50, chatgpt.x - 25, chatgpt.y - 80, chatgpt.x + 12, chatgpt.y - 70, 16, '#10A37F', 0.55);
      fx.drawSmearArc(ctx, gemini.x + 85, gemini.y - 60, gemini.x + 30, gemini.y - 95, gemini.x - 15, gemini.y - 75, 18, '#4285F4', 0.6);
      fx.drawSmearArc(ctx, qwen.x + 75, qwen.y - 55, qwen.x + 25, qwen.y - 85, qwen.x - 15, qwen.y - 70, 16, '#8B5CF6', 0.55);
    }
    if (frame >= 1415 && frame < 1426) {
      fx.drawImpactFlash(ctx, 955, 730, lerp(110, 20, seg(frame, 1415, 1426)), 1 - seg(frame, 1415, 1426), '#ffffff');
    }
    if (frame >= 1445 && frame < 1456) {
      fx.drawImpactFlash(ctx, 965, 715, lerp(130, 25, seg(frame, 1445, 1456)), 1 - seg(frame, 1445, 1456), '#e0f2fe');
    }
    if (frame >= 1475 && frame < 1485) {
      var clP = seg(frame, 1475, 1485);
      fx.drawImpactFlash(ctx, 960, 720, lerp(270, 50, clP), 1 - clP, '#ffffff');
      fx.drawParticles(ctx, 960, 720, 24, clP, {
        color: '#ffffff', speed: 460, spread: Math.PI * 2, size: 7, gravity: 180, seed: 1475, shape: 'shard'
      });
      fx.drawParticles(ctx, 960, 720, 14, clP, {
        color: '#60a5fa', speed: 380, spread: Math.PI * 2, size: 6, gravity: 150, seed: 1476, shape: 'circle'
      });
    }

    // 5. Beat 4B: Grok Solo Attempt — Lightning Charge, Strike, Red Absorption & Knockback (1655..1735)
    if (frame >= 1655 && frame < 1690) {
      // Swirling charge bolts around Grok
      var ch = seg(frame, 1655, 1690);
      fx.drawSpeedLines(ctx, grok.x, grok.y - 80, ch * 0.55, 1655 + frame, 'rgba(147,197,253,0.22)');
      for (var k = 0; k < 2; k++) {
        var ang = frame * 0.4 + k * Math.PI;
        fx.drawLightning(ctx, grok.x + Math.cos(ang) * 75, grok.y - 80 + Math.sin(ang) * 75, grok.x + 15, grok.y - 90, 1655 + frame * 13 + k * 41, {
          color: '#ffffff', glowColor: '#93c5fd', width: 3, jaggedness: 16, branches: 1, alpha: 0.85 * ch
        });
      }
    }
    if (frame >= 1690 && frame < 1717) {
      var sx = grok.x + 28, sy = grok.y - 95;
      var ex = 960, ey = 415;
      if (frame < 1696) {
        // Pure white/ice-blue giant lightning strike!
        fx.drawLightning(ctx, sx, sy, ex, ey, 1690 + frame * 9, {
          color: '#ffffff', glowColor: '#93c5fd', width: 11, jaggedness: 32, branches: 3, alpha: 1
        });
        fx.drawImpactFlash(ctx, ex, ey, lerp(180, 90, seg(frame, 1690, 1696)), 0.9, '#ffffff');
      } else {
        // RED ERROR ABSORBS THE BOLT! Crimson surge travels down the bolt turning it RED!
        var ab = seg(frame, 1696, 1713);
        var midX = lerp(ex, sx, ab);
        var midY = lerp(ey, sy, ab);
        // Remaining blue segment near Grok
        if (ab < 0.95) {
          fx.drawLightning(ctx, sx, sy, midX, midY, 1701 + frame * 7, {
            color: '#ffffff', glowColor: '#93c5fd', width: 8, jaggedness: 24, branches: 1, alpha: 1 - ab * 0.5
          });
        }
        // Corrupted RED segment surging from error core!
        fx.drawLightning(ctx, ex, ey, midX, midY, 1777 + frame * 11, {
          color: '#ffd6da', glowColor: '#e63946', width: 12, jaggedness: 34, branches: 3, alpha: 1
        });
        fx.drawImpactFlash(ctx, midX, midY, 85, 0.85, '#e63946');
      }
    }
    if (frame >= 1713 && frame < 1732) {
      var kbP = seg(frame, 1713, 1732);
      fx.drawImpactFlash(ctx, 550, 720, lerp(210, 35, kbP), 1 - kbP, '#e63946');
      fx.drawParticles(ctx, 550, 720, 20, kbP, {
        color: '#e63946', speed: 380, spread: Math.PI * 2, size: 7, gravity: 220, seed: 1713, shape: 'square'
      });
    }

    // 6. Beat 4D: Gemini hyper-speed afterimage trails (1864..1895)
    if (frame >= 1864 && frame < 1896) {
      fx.drawSmearArc(ctx, gemini.x + 80, gemini.y - 65, gemini.x + 25, gemini.y - 110, gemini.x - 40, gemini.y - 70, 20, '#4285F4', 0.45);
    }

    // 7. Beat 4E: Claude subtle warm orange resolve aura as he steps forward (2075..2099)
    if (frame >= 2075) {
      var clAura = seg(frame, 2075, 2099);
      ctx.save();
      var cx = lerp(1560, 1220, easeInOutCubic(seg(frame, 2070, 2097)));
      var grad = ctx.createRadialGradient(cx, GROUND_Y - 75, 10, cx, GROUND_Y - 75, 145);
      grad.addColorStop(0, 'rgba(232, 122, 60, ' + (0.28 * clAura) + ')');
      grad.addColorStop(1, 'rgba(232, 122, 60, 0)');
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(cx, GROUND_Y - 75, 145, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
  }

  // --------------------------------------------------------------------------
  // MAIN ACT 2 RENDERER (Frames 900..2099)
  // --------------------------------------------------------------------------
  window.TLP.scenes.renderAct2 = function (ctx, frame) {
    var desktop = window.TLP.desktop;
    var chars = window.TLP.chars;
    var fx = window.TLP.fx;

    var corruption = getCorruptionLevel(frame);
    var taskbarDel = getTaskbarDeleteProgress(frame);
    var cam = computeCamera(frame);

    // Subtle eerie dim during stillness beat (1485..1499)
    var dim = (frame >= 1485 && frame < 1500) ? lerp(0, 0.28, seg(frame, 1485, 1498)) : 0;

    ctx.save();
    fx.applyCamera(ctx, cam);

    // 1. Desktop background (#1e1e1e, shifts subtly when corrupted from f1500 onward)
    desktop.drawDesktopBg(ctx, {
      corruption: corruption,
      dim: dim,
      gridAlpha: 0.04
    });

    // 2. Desktop margin folders (deleted cleanly during f1555..1605)
    drawDesktopMarginFolders(ctx, frame);

    // 3. "BEST AI WINS" title window (shatters away when Red Error slams at f1500)
    drawTitleWindow(ctx, frame);

    // 4. Qwen's floating ledges & 5-folder bridge (crumbles f2045..2074)
    drawQwenBridgeAndLedges(ctx, frame);

    // 5. Chaotic dragged & overlapping dark-mode desktop windows (Beat 3C & 3D)
    drawChaosWindows(ctx, frame);

    // 6. ChatGPT's 14-box tower (explodes dynamically at f955)
    drawChatGPTTower(ctx, frame);

    // 7. Gemini's fanned tabs, curved glowing shield wall & boomerangs (Shot 3)
    drawGeminiTabsAndShield(ctx, frame);

    // 8. SHOT 4 RED CORRUPTION TENDRILS & GLITCH SPREAD (ONLY from frame 1500 onward!)
    if (frame >= 1500) {
      var spreadR = lerp(160, 1180, easeOutCubic(seg(frame, 1500, 2085)));
      desktop.drawErrorCorruption(ctx, {
        progress: corruption,
        originX: 960,
        originY: 380,
        radius: spreadR,
        seed: 1500,
        time: (frame - 1500) / 30,
        shrinkToPixel: 0
      });
    }

    // 9. Giant menacing Red Error Window (f1500..2099)
    drawGiantRedError(ctx, frame);

    // 10. Solo-fail defensive props (ChatGPT 15-box wall & Gemini 16-tab dome)
    drawChatGPTSoloWall(ctx, frame);
    drawGeminiSoloDome(ctx, frame);

    // 11. Damaged/intact Taskbar ground plane (y=1020..1080)
    desktop.drawTaskbar(ctx, {
      corruption: corruption,
      deletedProgress: taskbarDel,
      seed: 42,
      time: frame / 30
    });

    // 12. Compute & render all 5 stick-figure characters (heads always crisp & unoccluded!)
    var grok = getGrokState(frame);
    var chatgpt = getChatGPTState(frame);
    var gemini = getGeminiState(frame);
    var qwen = getQwenState(frame);
    var claude = getClaudeState(frame);

    chars.drawCharacter(ctx, 'claude', claude);
    chars.drawCharacter(ctx, 'qwen', qwen);
    chars.drawCharacter(ctx, 'gemini', gemini);
    chars.drawCharacter(ctx, 'chatgpt', chatgpt);
    chars.drawCharacter(ctx, 'grok', grok);

    // 13. Kinetic Hyun's Dojo VFX layer (lightning, smears, flashes, speed lines, bursts)
    drawActionVFX(ctx, frame, grok, chatgpt, gemini, qwen);

    ctx.restore();

    // 14. Screen-space 1-2 frame Hit-Stop flashes (drawn outside camera transform!)
    if (frame === 955) {
      fx.drawHitStopInvert(ctx, 0.65, '#ffffff');
    } else if (frame === 956) {
      fx.drawHitStopInvert(ctx, 0.28, '#bfdbfe');
    } else if (frame === 1095 || frame === 1125) {
      fx.drawHitStopInvert(ctx, 0.25, '#ffffff');
    } else if (frame === 1150) {
      fx.drawHitStopInvert(ctx, 0.35, '#e0f2fe');
    } else if (frame === 1475) {
      fx.drawHitStopInvert(ctx, 0.72, '#ffffff');
    } else if (frame === 1476) {
      fx.drawHitStopInvert(ctx, 0.30, '#e0f2fe');
    } else if (frame === 1500) {
      // FIRST FRAME OF RED IN THE FILM!
      fx.drawHitStopInvert(ctx, 0.55, '#e63946');
    } else if (frame === 1501) {
      fx.drawHitStopInvert(ctx, 0.24, '#e63946');
    } else if (frame === 1713) {
      fx.drawHitStopInvert(ctx, 0.32, '#e63946');
    }
  };
})();
