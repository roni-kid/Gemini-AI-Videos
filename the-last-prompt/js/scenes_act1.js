/**
 * The Last Prompt — Act 1 (Frames 0..899 | 0:00 - 0:30)
 * Shot 1: Setup (0..299)
 * Shot 2: Round 1 — Showing Off (300..899)
 *
 * Deterministic 2D animation using TLP.math, TLP.fx, TLP.desktop, and TLP.chars.
 * Pure seeded determinism, zero corruption tint, zero stray UI words.
 */
(function () {
  'use strict';

  window.TLP = window.TLP || {};
  window.TLP.scenes = window.TLP.scenes || {};

  // Deterministic helper that supports seededRandom returning either a number [0,1) or a PRNG fn
  function rand01(seed) {
    var fn = window.TLP && window.TLP.math && window.TLP.math.seededRandom;
    if (typeof fn === 'function') {
      var res = fn(seed);
      return typeof res === 'function' ? res() : res;
    }
    var x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
    return x - Math.floor(x);
  }

  function getMath() {
    var m = (window.TLP && window.TLP.math) || {};
    var clamp = m.clamp || function (v, a, b) { return v < a ? a : (v > b ? b : v); };
    var lerp = m.lerp || function (a, b, t) { return a + (b - a) * t; };
    var segProgress = m.segProgress || function (f, s, e) {
      if (e <= s) return f >= e ? 1 : 0;
      return clamp((f - s) / (e - s), 0, 1);
    };
    var easeOutCubic = m.easeOutCubic || function (t) { return 1 - Math.pow(1 - t, 3); };
    var easeInCubic = m.easeInCubic || function (t) { return t * t * t; };
    var easeInOutCubic = m.easeInOutCubic || function (t) {
      return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
    };
    var easeOutBack = m.easeOutBack || function (t) {
      var c1 = 1.70158;
      var c3 = c1 + 1;
      return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
    };
    var easeOutExpo = m.easeOutExpo || function (t) {
      return t === 1 ? 1 : 1 - Math.pow(2, -10 * t);
    };
    return {
      clamp: clamp,
      lerp: lerp,
      segProgress: segProgress,
      easeOutCubic: easeOutCubic,
      easeInCubic: easeInCubic,
      easeInOutCubic: easeInOutCubic,
      easeOutBack: easeOutBack,
      easeOutExpo: easeOutExpo
    };
  }

  // Clamp camera center so zoomed viewport always stays cleanly inside 1920x1080 desktop
  function clampCameraBounds(cam, M) {
    var z = Math.max(1.0, cam.zoom);
    var halfW = 960 / z;
    var halfH = 540 / z;
    cam.x = M.clamp(cam.x, halfW, 1920 - halfW);
    cam.y = M.clamp(cam.y, halfH, 1080 - halfH);
    return cam;
  }

  // Smoothly interpolate between camera keyframes with cubic easing
  function sampleCameraTrack(frame, keys, M) {
    if (frame <= keys[0].f) {
      return { x: keys[0].x, y: keys[0].y, zoom: keys[0].zoom, shakeX: 0, shakeY: 0, rot: 0 };
    }
    for (var i = 0; i < keys.length - 1; i++) {
      var a = keys[i];
      var b = keys[i + 1];
      if (frame >= a.f && frame <= b.f) {
        var rawT = M.segProgress(frame, a.f, b.f);
        var ease = b.ease === 'out' ? M.easeOutCubic(rawT)
          : b.ease === 'expo' ? M.easeOutExpo(rawT)
          : M.easeInOutCubic(rawT);
        return {
          x: M.lerp(a.x, b.x, ease),
          y: M.lerp(a.y, b.y, ease),
          zoom: M.lerp(a.zoom, b.zoom, ease),
          shakeX: 0,
          shakeY: 0,
          rot: 0
        };
      }
    }
    var last = keys[keys.length - 1];
    return { x: last.x, y: last.y, zoom: last.zoom, shakeX: 0, shakeY: 0, rot: 0 };
  }

  function addImpactShake(cam, frame, impactFrame, duration, amp, seed) {
    var dt = frame - impactFrame;
    if (dt < 0 || dt >= duration) return;
    var decay = Math.pow(1 - dt / duration, 1.8);
    var mag = amp * decay;
    var a1 = (rand01(seed + dt * 17) - 0.5) * 2;
    var a2 = (rand01(seed + dt * 31 + 9) - 0.5) * 2;
    cam.shakeX += a1 * mag;
    cam.shakeY += a2 * mag;
  }

  // Compute dynamic Hyun's Dojo tracking camera for Act 1
  function computeCamera(frame, M) {
    var keys = [
      // Shot 1: Black screen & Desktop boot
      { f: 0,   x: 960,  y: 540, zoom: 1.00 },
      { f: 59,  x: 960,  y: 540, zoom: 1.00 },
      { f: 60,  x: 960,  y: 540, zoom: 1.04 },
      { f: 112, x: 960,  y: 540, zoom: 1.00, ease: 'out' },

      // One-by-one character drops (dynamic tracking accents)
      { f: 120, x: 640,  y: 660, zoom: 1.22, ease: 'out' },
      { f: 145, x: 740,  y: 670, zoom: 1.24, ease: 'inOut' },
      { f: 170, x: 960,  y: 670, zoom: 1.24, ease: 'inOut' },
      { f: 195, x: 1180, y: 670, zoom: 1.24, ease: 'inOut' },
      { f: 220, x: 1320, y: 670, zoom: 1.24, ease: 'inOut' },
      { f: 244, x: 1320, y: 670, zoom: 1.20, ease: 'inOut' },

      // Wide lineup framing all 5 beneath BEST AI WINS
      { f: 262, x: 960,  y: 540, zoom: 1.00, ease: 'out' },
      { f: 299, x: 960,  y: 540, zoom: 1.00 },

      // Shot 2a: GROK (300..419) — energetic zoom left, kick smash at f355
      { f: 326, x: 620,  y: 720, zoom: 1.38, ease: 'inOut' },
      { f: 348, x: 580,  y: 710, zoom: 1.44, ease: 'out' },
      { f: 355, x: 540,  y: 705, zoom: 1.54, ease: 'expo' },
      { f: 378, x: 590,  y: 725, zoom: 1.42, ease: 'out' },
      { f: 416, x: 610,  y: 730, zoom: 1.38, ease: 'inOut' },

      // Shot 2b: CHATGPT (420..539) — pan to ChatGPT, tilt/pan upward with 14-box tower
      { f: 444, x: 720,  y: 720, zoom: 1.36, ease: 'inOut' },
      { f: 486, x: 700,  y: 635, zoom: 1.26, ease: 'inOut' },
      { f: 520, x: 690,  y: 575, zoom: 1.18, ease: 'out' },
      { f: 538, x: 690,  y: 580, zoom: 1.18 },

      // Shot 2c: GEMINI (540..659) — zip to center, pull back for massive 52-tab card fan
      { f: 558, x: 960,  y: 725, zoom: 1.42, ease: 'expo' },
      { f: 580, x: 960,  y: 705, zoom: 1.34, ease: 'out' },
      { f: 622, x: 960,  y: 675, zoom: 1.22, ease: 'inOut' },
      { f: 656, x: 960,  y: 680, zoom: 1.25, ease: 'inOut' },

      // Shot 2d: QWEN (660..779) — quiet steady track over floating ledges & folder bridge
      { f: 682, x: 1270, y: 690, zoom: 1.42, ease: 'inOut' },
      { f: 740, x: 1320, y: 680, zoom: 1.40, ease: 'inOut' },
      { f: 778, x: 1330, y: 685, zoom: 1.36, ease: 'inOut' },

      // Shot 2e: CLAUDE WATCHES (780..899) — slow meditative zoom on Claude, pull wide at f835
      { f: 804, x: 1340, y: 720, zoom: 1.44, ease: 'inOut' },
      { f: 834, x: 1350, y: 725, zoom: 1.50, ease: 'inOut' },
      { f: 866, x: 960,  y: 565, zoom: 1.06, ease: 'inOut' },
      { f: 899, x: 960,  y: 540, zoom: 1.00, ease: 'out' }
    ];

    var cam = sampleCameraTrack(frame, keys, M);
    clampCameraBounds(cam, M);

    // Subtle micro-shakes on key landings & impacts
    addImpactShake(cam, frame, 75,  5,  3.5, 75);
    addImpactShake(cam, frame, 120, 7,  7.5, 120);
    addImpactShake(cam, frame, 145, 7,  6.5, 145);
    addImpactShake(cam, frame, 170, 6,  5.5, 170);
    addImpactShake(cam, frame, 195, 5,  2.5, 195);
    addImpactShake(cam, frame, 220, 4,  1.8, 220);

    // Huge Hyun's Dojo kick impact shake at frame 355!
    addImpactShake(cam, frame, 355, 14, 18.0, 355);

    // Subtle tower build thump cadence
    for (var b = 0; b < 14; b++) {
      var bf = 430 + b * 6;
      addImpactShake(cam, frame, bf, 3, 2.0, 430 + b * 11);
    }

    // Slight electric rumble at end of Act 1 (f880..899) as Grok charges for Round 2
    if (frame >= 880) {
      var chargeT = M.segProgress(frame, 880, 899);
      cam.shakeX += (rand01(880 + frame * 7) - 0.5) * 3.5 * chargeT;
      cam.shakeY += (rand01(881 + frame * 13) - 0.5) * 2.5 * chargeT;
    }

    return cam;
  }

  // Helper to compute drop-in squash/stretch & vertical position for Shot 1 (120..249)
  function computeDropMotion(frame, landFrame, startY, groundY, M, softness) {
    var fallStart = landFrame - 9;
    if (frame < fallStart) {
      return { visible: false, y: startY, squashX: 1, squashY: 1, pose: 'drop', dustT: -1 };
    }
    if (frame < landFrame) {
      var t = M.segProgress(frame, fallStart, landFrame);
      var y = M.lerp(startY, groundY, M.easeInCubic(t));
      return {
        visible: true,
        y: y,
        squashX: M.lerp(0.84, 0.76, t),
        squashY: M.lerp(1.18, 1.28, t),
        pose: 'drop',
        dustT: -1
      };
    }
    var dt = frame - landFrame;
    var dustT = dt < 22 ? dt / 22 : -1;
    if (dt < 5) {
      var s = dt / 5;
      var amt = softness ? 0.14 : 0.28;
      var sq = Math.sin(s * Math.PI);
      return {
        visible: true,
        y: groundY,
        squashX: 1 + amt * sq,
        squashY: 1 - amt * 0.9 * sq,
        pose: 'land',
        dustT: dustT
      };
    }
    if (dt < 12) {
      var r = (dt - 5) / 7;
      var reb = Math.sin(r * Math.PI) * (softness ? 0.05 : 0.11);
      return {
        visible: true,
        y: groundY,
        squashX: 1 - reb * 0.7,
        squashY: 1 + reb,
        pose: 'land',
        dustT: dustT
      };
    }
    return { visible: true, y: groundY, squashX: 1, squashY: 1, pose: 'idle', dustT: dustT };
  }

  // Draw flying broken border fragments after Grok kicks through the left demo window at f355
  function drawShatteredBorderFragments(ctx, frame, groundY, M) {
    if (frame < 355) return;
    var dt = frame - 355;
    var fragments = [
      { ox: 392, oy: 680, vx: -95,  vy: -240, w: 54, h: 12, vr: -5.2, col: '#4a4a58', rim: '#7b8aa8' },
      { ox: 392, oy: 740, vx: -155, vy: -180, w: 68, h: 10, vr: 6.4,  col: '#3b3b47', rim: '#93c5fd' },
      { ox: 392, oy: 790, vx: -60,  vy: -290, w: 42, h: 14, vr: -7.1, col: '#2f2f38', rim: '#6b7280' },
      { ox: 388, oy: 830, vx: -190, vy: -120, w: 58, h: 9,  vr: 4.8,  col: '#4a4a58', rim: '#93c5fd' },
      { ox: 360, oy: 710, vx: -125, vy: -310, w: 36, h: 11, vr: -8.0, col: '#2b2b34', rim: '#cbd5e1' },
      { ox: 340, oy: 775, vx: 75,   vy: -250, w: 46, h: 10, vr: 5.5,  col: '#3e3e4a', rim: '#93c5fd' }
    ];
    var sec = dt / 30;
    var gravity = 1150;

    for (var i = 0; i < fragments.length; i++) {
      var f = fragments[i];
      // Compute time to hit groundY - 6
      var targetY = groundY - 6;
      var dy = targetY - f.oy;
      // Solve 0.5*g*t^2 + vy*t - dy = 0
      var disc = f.vy * f.vy + 2 * gravity * dy;
      var hitT = (-f.vy + Math.sqrt(Math.max(0, disc))) / gravity;
      var t = Math.min(sec, hitT);

      var px = f.ox + f.vx * t;
      var py = f.oy + f.vy * t + 0.5 * gravity * t * t;
      var rot = f.vr * t;

      // Small bounce after impact
      if (sec > hitT) {
        var bSec = Math.min(sec - hitT, 0.22);
        var bNorm = bSec / 0.22;
        py = targetY - Math.sin(bNorm * Math.PI) * 14 * (1 - bNorm * 0.5);
        px += f.vx * 0.16 * bSec;
        // Settle flat-ish on taskbar
        rot = M.lerp(f.vr * hitT, (rand01(355 + i * 19) - 0.5) * 0.28, Math.min(1, (sec - hitT) / 0.22));
      }

      ctx.save();
      ctx.translate(px, py);
      ctx.rotate(rot);
      ctx.fillStyle = f.col;
      ctx.fillRect(-f.w / 2, -f.h / 2, f.w, f.h);
      ctx.strokeStyle = f.rim;
      ctx.lineWidth = 1.8;
      ctx.strokeRect(-f.w / 2, -f.h / 2, f.w, f.h);
      ctx.restore();
    }
  }

  // Draw ChatGPT's 14-box emerald skyscraper tower (x=660, y=572..1020)
  function drawChatGPTTower(ctx, frame, groundY, M, desktop, fx) {
    if (frame < 430) return { count: 0, topY: groundY };

    var totalBoxes = 14;
    var boxH = 32;
    var topY = groundY;
    var count = 0;

    for (var i = 0; i < totalBoxes; i++) {
      var spawnF = 430 + i * 6;
      if (frame < spawnF) break;

      var age = frame - spawnF;
      var popT = M.clamp(age / 9, 0, 1);
      var scale = M.lerp(0.15, 1.0, M.easeOutBack(popT));
      var typingT = M.clamp(age / 12, 0, 1);
      var glow = age < 14 ? (1 - age / 14) * 0.9 : 0.12 + Math.sin(frame * 0.08 + i * 0.6) * 0.06;

      var boxW = 168 - (i % 3 === 1 ? 10 : 0) - i * 1.4;
      var jitterX = (rand01(430 + i * 13) - 0.5) * 6;
      var bxCenter = 660 + jitterX;
      var byTop = groundY - (i + 1) * boxH;

      // Subtle rise-in slide
      var slideOffset = (1 - M.easeOutCubic(popT)) * 18;

      // drawTextBox is centered at (x, y)
      desktop.drawTextBox(ctx, {
        x: bxCenter,
        y: byTop + boxH * 0.5 + slideOffset,
        w: boxW,
        h: boxH - 2,
        rot: (rand01(460 + i * 7) - 0.5) * 0.025,
        scale: scale,
        alpha: M.clamp(age / 4, 0, 1),
        accent: '#10A37F',
        lines: 2,
        typingProgress: typingT,
        corrupt: 0,
        glow: glow
      });

      // Tiny emerald pop sparkles on spawn
      if (age < 16 && i % 2 === 0 && fx && fx.drawParticles) {
        fx.drawParticles(ctx, 660, byTop + boxH * 0.5, 6, age / 16, {
          color: '#34d399',
          speed: 110,
          spread: Math.PI * 2,
          size: 3.5,
          gravity: 160,
          seed: 430 + i * 29,
          shape: 'square'
        });
      }

      topY = byTop + slideOffset;
      count = i + 1;
    }

    return { count: count, topY: topY };
  }

  // Draw Gemini's 52-tab Vegas card-deck semi-circle fan around (960, 915)
  function drawGeminiTabFan(ctx, frame, M, desktop) {
    if (frame < 550) return;

    var cx = 960;
    var cy = 915;

    // Two concentric arcs: outer (30 tabs, r=212) drawn first, inner (22 tabs, r=142) drawn in front
    var rings = [
      { count: 30, radius: 212, w: 94, h: 27, aStart: -Math.PI * 0.96, aEnd: -Math.PI * 0.04, startF: 552, dur: 66, seedOff: 100 },
      { count: 22, radius: 142, w: 86, h: 25, aStart: -Math.PI * 0.93, aEnd: -Math.PI * 0.07, startF: 564, dur: 58, seedOff: 200 }
    ];

    for (var rIdx = 0; rIdx < rings.length; rIdx++) {
      var ring = rings[rIdx];
      for (var i = 0; i < ring.count; i++) {
        var frac = ring.count > 1 ? i / (ring.count - 1) : 0.5;
        var spawnF = ring.startF + frac * ring.dur;
        if (frame < spawnF) continue;

        var age = frame - spawnF;
        var popT = M.clamp(age / 10, 0, 1);
        var openEase = M.easeOutBack(popT);

        // Subtle Vegas breathing wave after fully fanned
        var hover = frame > 635 ? Math.sin(frame * 0.07 + i * 0.45 + rIdx) * 3.5 : 0;
        var angle = M.lerp(ring.aStart, ring.aEnd, frac);
        var rad = M.lerp(ring.radius * 0.25, ring.radius, M.easeOutCubic(popT)) + hover;

        var tx = cx + Math.cos(angle) * rad;
        var ty = cy + Math.sin(angle) * rad;
        var rot = angle + Math.PI * 0.5;

        // Wave shimmer of shieldGlow as fan sweeps open
        var waveDist = Math.abs(age - 6);
        var shimmer = waveDist < 8 ? (1 - waveDist / 8) * 0.85 : 0.14;
        if (frame >= 620 && frame <= 650) {
          var sweepPos = M.segProgress(frame, 620, 650);
          var sweepGlow = Math.max(0, 1 - Math.abs(frac - sweepPos) * 5.5) * 0.75;
          shimmer = Math.max(shimmer, sweepGlow);
        }

        // drawBrowserTab is centered at (x, y)
        desktop.drawBrowserTab(ctx, {
          x: tx,
          y: ty,
          w: ring.w,
          h: ring.h,
          rot: rot,
          scale: M.lerp(0.25, 1.0, openEase),
          alpha: M.clamp(age / 4, 0, 1),
          color: (i + rIdx) % 3 === 0 ? '#60a5fa' : '#4285F4',
          faviconSeed: ring.seedOff + i * 7,
          closed: 0,
          shieldGlow: shimmer
        });
      }
    }
  }

  // Draw Qwen's floating ledge windows + 5-folder glowing bridge (x=1260..1460, y=760)
  function drawQwenBridgeScene(ctx, frame, M, desktop) {
    if (frame < 658) return { activeDrag: null, placedCount: 0 };

    var ledgeT = M.easeOutBack(M.segProgress(frame, 658, 672));
    var ledgeAlpha = M.segProgress(frame, 658, 668);

    // Left floating ledge window (right edge x=1260, top y=760)
    desktop.drawWindow(ctx, {
      x: 1170,
      y: 760,
      w: 90,
      h: 86,
      titleText: '',
      accent: '#6d50b8',
      bg: '#252526',
      alpha: ledgeAlpha,
      scale: M.lerp(0.5, 1.0, ledgeT),
      rot: 0,
      shatter: 0,
      seed: 660,
      bodyType: 'blank',
      corrupt: 0
    });

    // Right floating ledge window (left edge x=1460, top y=760)
    desktop.drawWindow(ctx, {
      x: 1460,
      y: 760,
      w: 86,
      h: 86,
      titleText: '',
      accent: '#6d50b8',
      bg: '#252526',
      alpha: ledgeAlpha,
      scale: M.lerp(0.5, 1.0, ledgeT),
      rot: 0,
      shatter: 0,
      seed: 661,
      bodyType: 'blank',
      corrupt: 0
    });

    // 5 tiled folder slots spanning x=1260..1460 with top surface flush at y=760
    var slotXs = [1280, 1320, 1360, 1400, 1440];
    var bridgeY = 776;
    var pickX = 1205;
    var pickY = 744;
    var cycleLen = 16;
    var firstStart = 668; // Places slots at 668, 684, 700, 716, 732 -> 5th mid-drag right at f740!

    var placedCount = 0;
    var activeDrag = null;

    // Draw remaining un-dragged reserve folder stack on left ledge
    var startedCount = 0;
    for (var k = 0; k < 5; k++) {
      if (frame >= firstStart + k * cycleLen) startedCount++;
    }
    var remaining = 5 - startedCount;
    for (var r = 0; r < remaining; r++) {
      desktop.drawFolderIcon(ctx, pickX - r * 3, pickY - r * 4, {
        scale: 0.56,
        highlight: r === remaining - 1 ? 0.35 : 0,
        corrupt: 0,
        rotation: 0,
        color: '#e0a943',
        alpha: ledgeAlpha * 0.92
      });
    }

    // Subtle bridge energy beam/rail beneath placed folders
    for (var i = 0; i < 5; i++) {
      var sF = firstStart + i * cycleLen;
      if (frame < sF) continue;

      var age = frame - sF;
      var dragDur = 12;

      if (age < dragDur) {
        // Actively being dragged by Qwen's IK hand!
        var dt = age / dragDur;
        var e = M.easeInOutCubic(dt);
        var arcLift = Math.sin(dt * Math.PI) * 34;
        var fxPos = M.lerp(pickX, slotXs[i], e);
        var fyPos = M.lerp(pickY, bridgeY, e) - arcLift;

        // Delicate purple-gold precision placement tether
        ctx.save();
        ctx.strokeStyle = 'rgba(167, 139, 250, 0.55)';
        ctx.lineWidth = 2;
        ctx.setLineDash([5, 5]);
        ctx.beginPath();
        ctx.moveTo(fxPos, fyPos);
        ctx.lineTo(slotXs[i], bridgeY);
        ctx.stroke();
        ctx.restore();

        // Target slot reticle pulse
        ctx.save();
        ctx.strokeStyle = 'rgba(232, 185, 92, 0.45)';
        ctx.lineWidth = 1.5;
        ctx.strokeRect(slotXs[i] - 19, bridgeY - 15, 38, 30);
        ctx.restore();

        desktop.drawFolderIcon(ctx, fxPos, fyPos, {
          scale: 0.66,
          highlight: 0.95,
          corrupt: 0,
          rotation: Math.sin(dt * Math.PI) * 0.08,
          color: '#e8b34c',
          alpha: 1
        });

        activeDrag = { x: fxPos, y: fyPos, slotIndex: i, t: dt };
      } else {
        // Snapped cleanly into the bridge! (68 * 0.62 = 42px wide, 40px step -> flush sturdy bridge!)
        placedCount++;
        var lockAge = age - dragDur;
        var snapScale = lockAge < 8
          ? M.lerp(0.74, 0.62, M.easeOutBack(lockAge / 8))
          : 0.62;
        var pulse = lockAge < 12
          ? (1 - lockAge / 12) * 0.95
          : 0.30 + Math.sin(frame * 0.08 + i * 0.8) * 0.12;

        // Warm purple-gold underglow under each bridge tile
        ctx.save();
        ctx.fillStyle = 'rgba(139, 92, 246, ' + (0.24 + pulse * 0.22).toFixed(3) + ')';
        ctx.fillRect(slotXs[i] - 20, bridgeY + 14, 40, 4);
        ctx.restore();

        desktop.drawFolderIcon(ctx, slotXs[i], bridgeY, {
          scale: snapScale,
          highlight: pulse,
          corrupt: 0,
          rotation: 0,
          color: '#e0a943',
          alpha: 1
        });

        // Soft lock-in halo ring right as folder snaps
        if (lockAge < 10) {
          var ringT = lockAge / 10;
          ctx.save();
          ctx.strokeStyle = 'rgba(196, 181, 253, ' + ((1 - ringT) * 0.85).toFixed(3) + ')';
          ctx.lineWidth = 2.5 * (1 - ringT);
          ctx.beginPath();
          ctx.arc(slotXs[i], bridgeY, 12 + ringT * 24, 0, Math.PI * 2);
          ctx.stroke();
          ctx.restore();
        }
      }
    }

    // Continuous glowing bridge rail once all 5 folders are locked in
    if (placedCount >= 5) {
      var glowAlpha = 0.35 + Math.sin(frame * 0.09) * 0.12;
      ctx.save();
      var grad = ctx.createLinearGradient(1260, 760, 1460, 760);
      grad.addColorStop(0, 'rgba(139, 92, 246, ' + glowAlpha.toFixed(3) + ')');
      grad.addColorStop(0.5, 'rgba(251, 191, 36, ' + (glowAlpha + 0.12).toFixed(3) + ')');
      grad.addColorStop(1, 'rgba(139, 92, 246, ' + glowAlpha.toFixed(3) + ')');
      ctx.fillStyle = grad;
      ctx.fillRect(1260, 756, 200, 3);
      ctx.restore();
    }

    return { activeDrag: activeDrag, placedCount: placedCount };
  }

  // Main Act 1 renderer (frames 0..899)
  window.TLP.scenes.renderAct1 = function (ctx, frame) {
    var M = getMath();
    var fx = window.TLP.fx || {};
    var desktop = window.TLP.desktop || {};
    var chars = window.TLP.chars || {};
    var groundY = typeof desktop.TASKBAR_Y === 'number' ? desktop.TASKBAR_Y : 1020;
    var tSec = frame / 30;

    // =========================================================================
    // 0..59 (0:00–0:02): PURE BLACK SCREEN + BLINKING WHITE I-BEAM CURSOR
    // =========================================================================
    if (frame < 60) {
      ctx.fillStyle = '#000000';
      ctx.fillRect(0, 0, 1920, 1080);

      // Syncs cleanly with audio ticks at f15 and f45; squarely ON at keyframe f30!
      var blinkOn = (frame >= 15 && frame <= 34) || (frame >= 45 && frame <= 59);
      if (desktop.drawCursor) {
        desktop.drawCursor(ctx, 960, 540, {
          style: 'ibeam',
          blinkOn: blinkOn,
          scale: 1.85,
          press: 0
        });
      }
      return;
    }

    // =========================================================================
    // 60..899: DARK-MODE DESKTOP WITH DYNAMIC HYUN'S DOJO CAMERA
    // =========================================================================
    var cam = computeCamera(frame, M);
    var bootAlpha = M.easeOutCubic(M.segProgress(frame, 60, 74));

    ctx.save();
    if (fx.applyCamera) {
      fx.applyCamera(ctx, cam);
    }

    // 1. Desktop background (#1e1e1e dark mode, subtle grid, zero corruption)
    if (desktop.drawDesktopBg) {
      desktop.drawDesktopBg(ctx, {
        corruption: 0,
        dim: 1 - bootAlpha,
        gridAlpha: 0.045 * bootAlpha
      });
    } else {
      ctx.fillStyle = '#1e1e1e';
      ctx.fillRect(-100, -100, 2120, 1280);
    }

    // 2. Four classic desktop folders neatly on left & right terrain
    if (desktop.drawFolderIcon) {
      var cornerFolders = [
        { x: 76,   y: 120, fStart: 63 },
        { x: 76,   y: 226, fStart: 66 },
        { x: 1838, y: 120, fStart: 65 },
        { x: 1838, y: 226, fStart: 68 }
      ];
      for (var cf = 0; cf < cornerFolders.length; cf++) {
        var fd = cornerFolders[cf];
        var ft = M.segProgress(frame, fd.fStart, fd.fStart + 10);
        if (ft > 0) {
          desktop.drawFolderIcon(ctx, fd.x, fd.y, {
            scale: M.lerp(0.3, 0.95, M.easeOutBack(ft)),
            highlight: 0,
            corrupt: 0,
            rotation: 0,
            color: '#e0a943',
            alpha: M.clamp(ft * 1.4, 0, 1)
          });
        }
      }
    }

    // 3. "BEST AI WINS" Title Window at upper center (pops open at f75!)
    if (frame >= 75 && desktop.drawWindow) {
      var winPop = M.segProgress(frame, 75, 92);
      var winScale = M.lerp(0.12, 1.0, M.easeOutBack(winPop));
      desktop.drawWindow(ctx, {
        x: 650,
        y: 64,
        w: 620,
        h: 170,
        titleText: 'BEST AI WINS',
        accent: '#3f3f4a',
        bg: '#252526',
        alpha: M.clamp(winPop * 2.0, 0, 1),
        scale: winScale,
        rot: 0,
        shatter: 0,
        seed: 75,
        bodyType: 'title',
        errorPulse: 0,
        corrupt: 0
      });
    }

    // 4. Grok's Demo Window on desktop left (appears f302, kicked & shattered at f355!)
    if (frame >= 302 && desktop.drawWindow) {
      var demoPop = M.segProgress(frame, 302, 314);
      var shatterAmt = frame < 355 ? 0 : M.clamp(0.45 + (frame - 355) / 16 * 0.55, 0.45, 1.0);
      var demoJoltX = (frame >= 355 && frame < 368)
        ? -Math.sin(M.segProgress(frame, 355, 368) * Math.PI) * 14
        : 0;
      var demoRot = frame < 355 ? 0 : M.lerp(0, -0.06, M.easeOutCubic(M.segProgress(frame, 355, 372)));

      desktop.drawWindow(ctx, {
        x: 138 + demoJoltX,
        y: 660,
        w: 256,
        h: 204,
        titleText: '',
        accent: '#4a4a58',
        bg: '#252526',
        alpha: M.clamp(demoPop * 1.8, 0, 1),
        scale: M.lerp(0.25, 1.0, M.easeOutBack(demoPop)),
        rot: demoRot,
        shatter: shatterAmt,
        shatterPoint: { x: 392, y: 760 },
        seed: 355,
        bodyType: 'blank',
        errorPulse: 0,
        corrupt: 0
      });
    }

    // 5. ChatGPT's 14-box emerald skyscraper tower (f430..899)
    var towerState = drawChatGPTTower(ctx, frame, groundY, M, desktop, fx);

    // 6. Gemini's 52-tab blue Vegas card-deck fan (f550..899)
    drawGeminiTabFan(ctx, frame, M, desktop);

    // 7. Qwen's floating ledge windows & 5-folder bridge (f658..899)
    var qwenBridge = drawQwenBridgeScene(ctx, frame, M, desktop);

    // 8. Speed lines for dramatic showcase beats (Grok kick & Gemini burst)
    if (fx.drawSpeedLines) {
      if (frame >= 350 && frame <= 366) {
        var slInt = 1 - Math.abs(frame - 356) / 10;
        fx.drawSpeedLines(ctx, 392, 760, M.clamp(slInt, 0, 1) * 0.9, 355 + frame, 'rgba(147, 197, 253, 0.28)');
      } else if (frame >= 546 && frame <= 576) {
        var gInt = Math.sin(M.segProgress(frame, 546, 576) * Math.PI);
        fx.drawSpeedLines(ctx, 960, 880, gInt * 0.55, 550 + frame, 'rgba(96, 165, 250, 0.22)');
      }
    }

    // 9. Taskbar (ground plane at y = 1020)
    if (desktop.drawTaskbar) {
      var tbSlide = (1 - M.easeOutCubic(M.segProgress(frame, 60, 76))) * 64;
      ctx.save();
      ctx.translate(0, tbSlide);
      desktop.drawTaskbar(ctx, {
        corruption: 0,
        deletedProgress: 0,
        seed: 1,
        time: tSec
      });
      ctx.restore();
    }

    // 10. Shattered window border fragments flying & resting on taskbar (f355..899)
    drawShatteredBorderFragments(ctx, frame, groundY, M);

    // =========================================================================
    // 11. CHARACTERS (all 5 AI stick figures — crisp readable silhouettes)
    // =========================================================================

    // --- A. CHATGPT (Emerald #10A37F) ---
    if (chars.drawCharacter) {
      var gptDrop = computeDropMotion(frame, 145, -180, groundY, M, false);
      if (gptDrop.visible) {
        var gptX = 680;
        var gptY = gptDrop.y;
        var gptPose = gptDrop.pose;
        var gptFacing = 1;
        var gptHeadTilt = 0;
        var gptSqX = gptDrop.squashX;
        var gptSqY = gptDrop.squashY;
        var gptLean = 0;
        var gptArmL = null;
        var gptArmR = null;
        var gptGlow = 0.25;

        if (frame >= 145 && frame < 168) {
          // Confident hero crouch + chest swirl glow right after landing
          gptPose = 'crouch';
          gptGlow = 0.85;
          gptHeadTilt = -0.06;
        } else if (frame >= 168 && frame < 420) {
          // Puffing chest proudly, watching Grok during 300..419
          gptPose = 'idle';
          gptFacing = (frame >= 260 && frame < 420) ? -1 : 1;
          gptHeadTilt = Math.sin(frame * 0.08) * 0.05;
          gptGlow = 0.35 + Math.sin(frame * 0.12) * 0.1;
          if (frame >= 355 && frame < 385) {
            // Brief impressed recoil when Grok shatters window
            gptHeadTilt = -0.15;
            gptLean = 0.08;
          }
        } else if (frame >= 420 && frame < 540) {
          // CHATGPT SHOWCASE: wave both hands & ride/climb the 14-box skyscraper tower!
          gptX = M.lerp(680, 660, M.easeInOutCubic(M.segProgress(frame, 420, 444)));
          gptFacing = 1;
          gptGlow = 0.95;

          if (frame < 448) {
            // Casting boxes up from ground
            gptPose = 'cast';
            var wave = Math.sin((frame - 420) * 0.45);
            gptArmL = { dx: -34, dy: -26 + wave * 18 };
            gptArmR = { dx: 36,  dy: -28 - wave * 18 };
          } else if (frame < 516) {
            // Rides the growing summit upward with energetic rhythmic hops!
            var rideT = M.segProgress(frame, 448, 460);
            var targetTop = towerState.topY;
            var hop = Math.abs(Math.sin((frame - 448) * 0.52)) * 18;
            gptY = M.lerp(groundY, targetTop, M.easeOutCubic(rideT)) - hop;
            gptPose = hop > 8 ? 'jump' : 'cast';
            var w2 = Math.sin(frame * 0.55);
            gptArmL = { dx: -38, dy: -36 + w2 * 14 };
            gptArmR = { dx: 38,  dy: -38 - w2 * 14 };
            gptSqX = hop > 8 ? 0.93 : 1.05;
            gptSqY = hop > 8 ? 1.07 : 0.95;
          } else {
            // Heroic triumph stance atop the 14-box skyscraper!
            gptY = towerState.topY;
            gptPose = 'celebrate';
            gptHeadTilt = -0.08;
            gptGlow = 1.0;
          }
        } else if (frame >= 540) {
          // Stands proudly on top of his 14-box tower (x=660, y=572) through f899!
          gptX = 660;
          gptY = towerState.topY;
          gptPose = 'idle';
          gptGlow = 0.35;
          if (frame >= 540 && frame < 780) {
            gptFacing = 1; // Watching Gemini & Qwen
            gptHeadTilt = Math.sin(frame * 0.06) * 0.05;
          } else if (frame >= 780 && frame < 874) {
            // Stops flexing, turns quizzically toward Claude
            gptFacing = 1;
            gptHeadTilt = 0.16;
            gptPose = 'watch';
          } else {
            // Glances left alertly as Grok crackles with lightning (f874..899)
            gptFacing = -1;
            gptHeadTilt = -0.10;
            gptPose = 'brace';
            gptGlow = 0.65;
          }
        }

        chars.drawCharacter(ctx, 'chatgpt', {
          x: gptX,
          y: gptY,
          scale: 1,
          facing: gptFacing,
          pose: gptPose,
          phase: tSec * 3.0,
          headTilt: gptHeadTilt,
          squashX: gptSqX,
          squashY: gptSqY,
          lean: gptLean,
          armL: gptArmL,
          armR: gptArmR,
          prop: { swirlPhase: tSec * 2.6, chestGlow: gptGlow },
          alpha: 1,
          glow: frame >= 430 && frame <= 535 ? 0.35 : 0
        });

        // Landing dust particles
        if (gptDrop.dustT >= 0 && fx.drawParticles) {
          fx.drawParticles(ctx, 680, groundY - 4, 12, gptDrop.dustT, {
            color: '#10A37F',
            speed: 140,
            spread: Math.PI,
            size: 4.5,
            gravity: 340,
            seed: 145,
            shape: 'circle'
          });
        }
      }
    }

    // --- B. GEMINI (Blue #4285F4) ---
    if (chars.drawCharacter) {
      var gemDrop = computeDropMotion(frame, 170, -220, groundY, M, false);
      if (gemDrop.visible) {
        var gemX = 960;
        var gemY = gemDrop.y;
        var gemPose = gemDrop.pose;
        var gemFacing = 1;
        var gemHeadTilt = 0;
        var gemSqX = gemDrop.squashX;
        var gemSqY = gemDrop.squashY;
        var gemLean = 0;
        var gemArmL = null;
        var gemArmR = null;
        var gemSparkleOrbit = tSec * 2.8;
        var gemGlow = 0;

        // Twin sparkle trail streaking down during fast drop (161..172)
        if (frame >= 161 && frame <= 173 && fx.drawSmearArc) {
          fx.drawSmearArc(ctx, 960, gemY - 220, 956, gemY - 110, 960, gemY - 40, 14, '#60a5fa', 0.45);
        }

        if (frame >= 170 && frame < 299) {
          // Quick multi-look left/right
          if (frame >= 182) {
            gemPose = 'idle';
            var glanceCycle = Math.floor((frame - 182) / 14) % 3;
            gemFacing = glanceCycle === 1 ? -1 : 1;
            gemHeadTilt = glanceCycle === 2 ? -0.14 : 0.08;
            gemSparkleOrbit = tSec * 4.2;
          }
        } else if (frame >= 300 && frame < 540) {
          gemPose = 'idle';
          gemFacing = -1; // Watching Grok & ChatGPT
          gemHeadTilt = frame >= 450 ? -0.22 : 0.04; // Looking up at ChatGPT's tall tower!
        } else if (frame >= 540 && frame < 660) {
          // GEMINI SHOWCASE: Hyper-speed multitasking blur + Vegas 52-tab card flourish!
          gemSparkleOrbit = tSec * 12.0;
          gemGlow = 0.55;

          if (frame < 566) {
            // Super-fast darting afterimage ghosts!
            var blurT = M.segProgress(frame, 542, 566);
            var ghostOffsets = [
              { dx: -78 * Math.sin(blurT * Math.PI), dy: -10, a: 0.26, p: 'run', f: -1 },
              { dx:  78 * Math.sin(blurT * Math.PI), dy: -16, a: 0.30, p: 'run', f: 1 },
              { dx:  36 * Math.cos(blurT * Math.PI * 3), dy: -28 * Math.sin(blurT * Math.PI), a: 0.22, p: 'cast', f: 1 }
            ];
            for (var g = 0; g < ghostOffsets.length; g++) {
              var gh = ghostOffsets[g];
              chars.drawCharacter(ctx, 'gemini', {
                x: 960 + gh.dx,
                y: groundY + gh.dy,
                scale: 1,
                facing: gh.f,
                pose: gh.p,
                phase: tSec * 9.0 + g,
                headTilt: gh.f * 0.12,
                prop: { sparkles: true, sparkleOrbit: gemSparkleOrbit + g * 1.4 },
                alpha: gh.a
              });
            }
            gemX = 960 + Math.sin((frame - 540) * 1.3) * 16;
            gemPose = 'cast';
            gemSqX = 1.06;
            gemSqY = 0.94;
          } else {
            // Sweeping Vegas card-dealer flourish fanning arms outward left-to-right!
            var flT = M.segProgress(frame, 566, 628);
            var spread = M.easeOutCubic(Math.min(1, flT * 1.5));
            gemPose = 'cast';
            gemFacing = flT < 0.45 ? -1 : 1;
            gemArmL = { dx: -22 - spread * 34, dy: -12 - spread * 26 };
            gemArmR = { dx:  22 + spread * 34, dy: -12 - spread * 26 };
            gemHeadTilt = Math.sin(flT * Math.PI * 2) * 0.1;
            gemY = groundY - Math.sin(M.clamp(flT * 2.2, 0, 1) * Math.PI) * 18;
            if (frame >= 628) {
              gemPose = 'celebrate';
              gemArmL = null;
              gemArmR = null;
            }
          }
        } else if (frame >= 660) {
          gemPose = 'idle';
          gemFacing = 1; // Watching Qwen & Claude
          if (frame >= 835 && frame < 878) {
            gemPose = 'watch';
            gemHeadTilt = 0.15; // Confused glance at Claude
          } else if (frame >= 878) {
            gemFacing = -1; // Spots Grok charging lightning!
            gemPose = 'brace';
            gemHeadTilt = -0.08;
            gemSparkleOrbit = tSec * 6.5;
          }
        }

        chars.drawCharacter(ctx, 'gemini', {
          x: gemX,
          y: gemY,
          scale: 1,
          facing: gemFacing,
          pose: gemPose,
          phase: tSec * 3.4,
          headTilt: gemHeadTilt,
          squashX: gemSqX,
          squashY: gemSqY,
          lean: gemLean,
          armL: gemArmL,
          armR: gemArmR,
          prop: { sparkles: true, sparkleOrbit: gemSparkleOrbit },
          alpha: 1,
          glow: gemGlow
        });

        if (gemDrop.dustT >= 0 && fx.drawParticles) {
          fx.drawParticles(ctx, 960, groundY - 4, 14, gemDrop.dustT, {
            color: '#60a5fa',
            speed: 175,
            spread: Math.PI,
            size: 4,
            gravity: 300,
            seed: 170,
            shape: 'circle'
          });
        }
      }
    }

    // --- C. QWEN (Royal Purple #8B5CF6) ---
    if (chars.drawCharacter) {
      var qwenDrop = computeDropMotion(frame, 195, -160, groundY, M, true);
      if (qwenDrop.visible) {
        var qx = 1240;
        var qy = qwenDrop.y;
        var qPose = qwenDrop.pose;
        var qFacing = -1;
        var qHeadTilt = 0;
        var qSqX = qwenDrop.squashX;
        var qSqY = qwenDrop.squashY;
        var qArmR = null;
        var qLanternGlow = 0.55 + Math.sin(tSec * 2.2) * 0.15;

        if (frame >= 195 && frame < 660) {
          qPose = frame < 208 ? 'land' : 'idle';
          qFacing = frame < 245 ? 1 : -1;
          qHeadTilt = Math.sin(tSec * 1.4) * 0.03;
        } else if (frame >= 660 && frame < 674) {
          // Graceful soft hop from taskbar (1240, 1020) onto left floating ledge (1218, 760)
          var hopT = M.segProgress(frame, 660, 672);
          qx = M.lerp(1240, 1218, M.easeInOutCubic(hopT));
          qy = M.lerp(groundY, 760, M.easeOutCubic(hopT)) - Math.sin(hopT * Math.PI) * 95;
          qPose = hopT < 0.85 ? 'jump' : 'land';
          qFacing = 1;
          qSqX = hopT < 0.85 ? 0.92 : 1.08;
          qSqY = hopT < 0.85 ? 1.10 : 0.92;
          qLanternGlow = 0.85;
        } else if (frame >= 674 && frame < 760) {
          // Precision bridge construction across x=1260..1460 (y=760)!
          qFacing = 1;
          qy = 760;
          qLanternGlow = 0.95;

          // Step smoothly forward onto newly tiled folders as bridge grows
          var stepTargets = [1222, 1264, 1300, 1334, 1356, 1360];
          var targetIdx = Math.min(5, qwenBridge.placedCount);
          var prevIdx = Math.max(0, targetIdx - 1);
          var localStepT = qwenBridge.activeDrag ? M.clamp(qwenBridge.activeDrag.t * 1.5, 0, 1) : 1;
          qx = M.lerp(stepTargets[prevIdx], stepTargets[targetIdx], M.easeOutCubic(localStepT));

          if (qwenBridge.activeDrag) {
            qPose = 'drag';
            // Precision IK hand reaching directly to the folder icon being placed!
            qArmR = { x: qwenBridge.activeDrag.x, y: qwenBridge.activeDrag.y - 6, world: true };
            qHeadTilt = 0.14;
          } else {
            qPose = 'idle';
            qHeadTilt = 0.04;
          }
        } else if (frame >= 760) {
          // Calmly poised on the completed 5-folder glowing bridge at (1360, 760)
          qx = 1360;
          qy = 760;
          qPose = frame >= 835 && frame < 878 ? 'watch' : 'idle';
          qFacing = frame >= 878 ? -1 : 1; // Turns to Claude at 835, glances at Grok at 878
          qHeadTilt = frame >= 835 && frame < 878 ? 0.12 : 0.02;
          qLanternGlow = 0.72 + Math.sin(tSec * 2.5) * 0.15;
        }

        chars.drawCharacter(ctx, 'qwen', {
          x: qx,
          y: qy,
          scale: 1,
          facing: qFacing,
          pose: qPose,
          phase: tSec * 2.2,
          headTilt: qHeadTilt,
          squashX: qSqX,
          squashY: qSqY,
          armR: qArmR,
          prop: {
            lantern: true,
            lanternGlow: qLanternGlow,
            lanternSwing: Math.sin(tSec * 2.4) * 0.14
          },
          alpha: 1,
          glow: frame >= 670 && frame <= 775 ? 0.25 : 0
        });

        if (qwenDrop.dustT >= 0 && fx.drawParticles) {
          fx.drawParticles(ctx, 1240, groundY - 4, 8, qwenDrop.dustT, {
            color: '#c4b5fd',
            speed: 85,
            spread: Math.PI,
            size: 3.5,
            gravity: 200,
            seed: 195,
            shape: 'circle'
          });
        }
      }
    }

    // --- D. CLAUDE (Warm Orange #E87A3C) ---
    if (chars.drawCharacter) {
      var clDrop = computeDropMotion(frame, 220, -140, groundY, M, true);
      if (clDrop.visible) {
        var cx = 1520;
        var cy = clDrop.y;
        var cPose = clDrop.pose;
        var cFacing = -1;
        var cHeadTilt = 0;
        var bubble = null;
        var bubbleScale = 0;

        if (frame >= 220 && frame < 299) {
          cPose = frame < 230 ? 'land' : 'watch';
          cHeadTilt = Math.sin(tSec * 1.2) * 0.04;
          // Brief gentle "..." peek right after Claude lands (f234..274)
          if (frame >= 234 && frame <= 274) {
            bubble = 'dots';
            if (frame < 244) {
              bubbleScale = M.easeOutBack(M.segProgress(frame, 234, 244));
            } else if (frame > 264) {
              bubbleScale = 1 - M.segProgress(frame, 264, 274);
            } else {
              bubbleScale = 1.0;
            }
          }
        } else if (frame >= 300 && frame < 620) {
          cPose = 'watch';
          cHeadTilt = Math.sin(tSec * 1.1) * 0.05;
        } else if (frame >= 620 && frame < 655) {
          // Quiet unhurried stroll to right edge x=1620 (gives Qwen's bridge space & matches Act 2)
          var walkT = M.segProgress(frame, 620, 655);
          cx = M.lerp(1520, 1620, M.easeInOutCubic(walkT));
          cPose = 'walk';
          cFacing = 1;
        } else if (frame >= 655 && frame < 780) {
          cx = 1620;
          cPose = 'watch';
          cFacing = -1;
          cHeadTilt = Math.sin(tSec * 1.0) * 0.05;
        } else if (frame >= 780) {
          // CLAUDE WATCHES (780..899): Completely calm, gently tilting head, "..." bobbing quietly
          cx = 1620;
          cPose = 'watch';
          cFacing = -1;
          cHeadTilt = Math.sin((frame - 780) * 0.055) * 0.09;
          if (frame >= 788) {
            bubble = 'dots';
            bubbleScale = M.easeOutBack(M.segProgress(frame, 788, 799));
          }
        }

        chars.drawCharacter(ctx, 'claude', {
          x: cx,
          y: cy,
          scale: 1,
          facing: cFacing,
          pose: cPose,
          phase: tSec * 2.4,
          headTilt: cHeadTilt,
          squashX: clDrop.squashX,
          squashY: clDrop.squashY,
          prop: {
            bubble: bubble,
            bubbleScale: bubbleScale,
            dotPhase: tSec * 3.2,
            checkProgress: 0
          },
          alpha: 1,
          glow: 0
        });

        if (clDrop.dustT >= 0 && fx.drawParticles) {
          fx.drawParticles(ctx, 1520, groundY - 4, 6, clDrop.dustT, {
            color: '#fdba74',
            speed: 70,
            spread: Math.PI,
            size: 3,
            gravity: 180,
            seed: 220,
            shape: 'circle'
          });
        }
      }
    }

    // --- E. GROK (Jet-Black #0B0B0D + Crisp Silver Rim #D4D4DC) ---
    if (chars.drawCharacter) {
      var grokDrop = computeDropMotion(frame, 120, -200, groundY, M, false);
      if (grokDrop.visible) {
        var gx = 420;
        var gy = grokDrop.y;
        var gPose = grokDrop.pose;
        var gFacing = 1;
        var gHeadTilt = 0;
        var gSqX = grokDrop.squashX;
        var gSqY = grokDrop.squashY;
        var gLean = 0;
        var gLegR = null;
        var gArmR = null;
        var gBolt = true;
        var gBoltCharge = 0.25;
        var gSmirk = true;
        var gSmear = null;

        if (frame >= 120 && frame < 299) {
          // Swagger bounce impatiently on the left
          if (frame >= 132) {
            gPose = 'idle';
            var swBounce = Math.abs(Math.sin((frame - 132) * 0.22));
            gy = groundY - swBounce * 5;
            gSqX = 1 + (1 - swBounce) * 0.04;
            gSqY = 1 - (1 - swBounce) * 0.04;
            gHeadTilt = Math.sin(frame * 0.14) * 0.07;
            gBoltCharge = 0.3 + Math.sin(frame * 0.3) * 0.15;
          }
        } else if (frame >= 300 && frame < 420) {
          // GROK SHOWCASE: Charge lightning, leap with sweeping kick smear arc, KICK THROUGH WINDOW at f355!
          if (frame < 320) {
            // Hop back to x=525 to get a dramatic run-up
            var backT = M.segProgress(frame, 300, 320);
            gx = M.lerp(420, 525, M.easeOutCubic(backT));
            gy = groundY - Math.sin(backT * Math.PI) * 32;
            gFacing = -1;
            gPose = backT < 0.8 ? 'jump' : 'crouch';
            gBoltCharge = 0.45;
          } else if (frame < 342) {
            // Coiled crouch charging blazing white/ice-blue lightning bolt!
            var chT = M.segProgress(frame, 320, 342);
            gx = 525;
            gy = groundY;
            gFacing = -1;
            gPose = 'crouch';
            gSqX = M.lerp(1.06, 1.16, chT);
            gSqY = M.lerp(0.92, 0.84, chT);
            gLean = -0.18 * chT;
            gBoltCharge = M.lerp(0.45, 1.0, chT);
          } else if (frame < 355) {
            // Explosive flying jump-kick arc straight toward window border (392, 760)!
            var leapT = M.segProgress(frame, 342, 355);
            gx = M.lerp(525, 442, M.easeInCubic(leapT));
            gy = M.lerp(groundY, 825, M.easeOutCubic(leapT)) - Math.sin(leapT * Math.PI) * 58;
            gFacing = -1;
            gPose = leapT < 0.45 ? 'jump' : 'kick';
            gLean = -0.22;
            gBoltCharge = 1.0;
            gLegR = { x: M.lerp(495, 392, leapT), y: M.lerp(880, 760, leapT), world: true };
            gSmear = { limb: 'legR', prevX: gx + 60, prevY: gy + 25, alpha: 0.78 };
          } else if (frame < 368) {
            // HIT-STOP & FOLLOW-THROUGH! (f355..356 frozen impact; f357..367 dynamic kick extension — f358 keyframe!)
            var ftT = M.segProgress(frame, 357, 368);
            gx = M.lerp(442, 412, M.easeOutCubic(ftT));
            gy = M.lerp(825, 840, ftT);
            gFacing = -1;
            gPose = 'kick';
            gLean = -0.26;
            gBoltCharge = 1.0 - ftT * 0.35;
            gLegR = { x: M.lerp(392, 370, ftT), y: M.lerp(760, 745, ftT), world: true };
            gSmear = { limb: 'legR', prevX: 470, prevY: 845, alpha: 0.75 * (1 - ftT) };
          } else if (frame < 382) {
            // Smooth flip/drop down onto taskbar at x=380
            var landT = M.segProgress(frame, 368, 382);
            gx = M.lerp(412, 380, M.easeOutCubic(landT));
            gy = M.lerp(840, groundY, M.easeInCubic(landT));
            gFacing = 1;
            gPose = landT < 0.75 ? 'drop' : 'land';
            gSqX = landT > 0.75 ? 1.18 : 0.92;
            gSqY = landT > 0.75 ? 0.84 : 1.08;
            gBoltCharge = 0.5;
          } else {
            // Cocky swagger stance grinning wide!
            gx = 380;
            gy = groundY;
            gFacing = 1;
            gPose = 'idle';
            var strut = Math.abs(Math.sin((frame - 382) * 0.24));
            gy = groundY - strut * 4;
            gHeadTilt = -0.08 + Math.sin(frame * 0.16) * 0.06;
            gBoltCharge = 0.4;
            gSmirk = true;
          }
        } else if (frame >= 420 && frame < 835) {
          // Watching the others show off from x=380
          gx = 380;
          gy = groundY;
          gFacing = 1;
          gPose = 'idle';
          gHeadTilt = frame >= 460 && frame < 540 ? -0.22 : 0.04;
          gBoltCharge = 0.22;
          gSmirk = true;
        } else if (frame >= 835 && frame < 868) {
          // Turns confused/scoffing toward Claude doing nothing
          gx = 380;
          gy = groundY;
          gFacing = 1;
          gPose = 'watch';
          gHeadTilt = 0.14;
          gBoltCharge = 0.35;
          gSmirk = true;
        } else {
          // 868..899: Grok scoffs & coils into electric strike stance for Round 2 (frame 900)!
          var coilT = M.segProgress(frame, 868, 899);
          gx = 380;
          gy = groundY;
          gFacing = 1;
          gPose = coilT < 0.5 ? 'crouch' : 'brace';
          gLean = 0.18 * coilT;
          gSqX = 1 + 0.1 * coilT;
          gSqY = 1 - 0.1 * coilT;
          gHeadTilt = -0.10 * coilT;
          gBolt = true;
          gBoltCharge = M.lerp(0.4, 1.0, coilT);
          gSmirk = true;
          gArmR = { dx: 36, dy: -22 - coilT * 14 };
        }

        // Sweeping kick smear arc behind Grok during the flying kick (f346..364)
        if (frame >= 346 && frame <= 364 && fx.drawSmearArc) {
          var smAlpha = frame <= 356 ? 0.82 : (1 - (frame - 356) / 8) * 0.72;
          fx.drawSmearArc(ctx, 515, 920, 465, 740, 388, 758, 34, '#93c5fd', smAlpha);
          fx.drawSmearArc(ctx, 505, 900, 460, 752, 392, 760, 16, '#ffffff', smAlpha * 0.9);
        }

        chars.drawCharacter(ctx, 'grok', {
          x: gx,
          y: gy,
          scale: 1,
          facing: gFacing,
          pose: gPose,
          phase: tSec * 3.6,
          headTilt: gHeadTilt,
          squashX: gSqX,
          squashY: gSqY,
          lean: gLean,
          armR: gArmR,
          legR: gLegR,
          prop: {
            bolt: gBolt,
            boltCharge: gBoltCharge,
            smirk: gSmirk
          },
          smear: gSmear,
          alpha: 1,
          glow: gBoltCharge > 0.7 ? 0.4 : 0
        });

        // Extra crackling lightning bolts during Grok's charge, kick shatter, & f872..899 buildup!
        if (fx.drawLightning) {
          if (frame >= 325 && frame <= 365) {
            var boltSeed = 325 + Math.floor(frame / 2) * 13;
            fx.drawLightning(ctx, gx + 10, gy - 82, gx - 48, gy - 54, boltSeed, {
              color: '#ffffff',
              glowColor: '#93c5fd',
              width: 3.5,
              jaggedness: 20,
              branches: 2,
              alpha: 0.92
            });
          }
          if (frame >= 355 && frame <= 368) {
            var hitA = 1 - (frame - 355) / 13;
            fx.drawLightning(ctx, 392, 760, 220, 695, 355 + frame * 7, {
              color: '#ffffff',
              glowColor: '#60a5fa',
              width: 4.5,
              jaggedness: 26,
              branches: 3,
              alpha: hitA
            });
            fx.drawLightning(ctx, 392, 760, 250, 845, 360 + frame * 11, {
              color: '#ffffff',
              glowColor: '#93c5fd',
              width: 3.5,
              jaggedness: 22,
              branches: 2,
              alpha: hitA * 0.85
            });
          }
          if (frame >= 872 && frame <= 899) {
            var bA = M.segProgress(frame, 872, 899);
            fx.drawLightning(ctx, gx + 18, gy - 84, gx + 74, gy - 110, 872 + Math.floor(frame / 2) * 17, {
              color: '#ffffff',
              glowColor: '#93c5fd',
              width: 2.5 + bA * 2.2,
              jaggedness: 18 + bA * 10,
              branches: 2,
              alpha: 0.55 + bA * 0.45
            });
          }
        }

        // Grok's landing dust particles at f120
        if (grokDrop.dustT >= 0 && fx.drawParticles) {
          fx.drawParticles(ctx, 420, groundY - 4, 14, grokDrop.dustT, {
            color: '#d4d4dc',
            speed: 170,
            spread: Math.PI,
            size: 4.5,
            gravity: 360,
            seed: 120,
            shape: 'circle'
          });
        }
      }
    }

    // 12. Impact Flash & Glass Shatter Particles for Grok's Kick at frame 355!
    if (frame >= 355 && frame <= 398) {
      var impactAge = frame - 355;
      if (impactAge < 10 && fx.drawImpactFlash) {
        var flashR = M.lerp(90, 210, M.easeOutExpo(impactAge / 10));
        var flashA = 1 - impactAge / 10;
        fx.drawImpactFlash(ctx, 392, 760, flashR, flashA, '#ffffff');
      }
      if (fx.drawParticles) {
        var pt = impactAge / 42;
        fx.drawParticles(ctx, 392, 760, 26, pt, {
          color: '#93c5fd',
          speed: 440,
          spread: Math.PI * 1.5,
          size: 7,
          gravity: 780,
          seed: 355,
          shape: 'shard'
        });
        fx.drawParticles(ctx, 392, 760, 18, pt, {
          color: '#e2e8f0',
          speed: 320,
          spread: Math.PI * 1.8,
          size: 5,
          gravity: 650,
          seed: 357,
          shape: 'shard'
        });
      }
    }

    // 13. OS Arrow Cursor clicking center to open "BEST AI WINS" (f62..114)
    if (frame >= 62 && frame <= 114 && desktop.drawCursor) {
      var curX, curY, press = 0, curAlpha = 1;
      if (frame < 74) {
        var glideT = M.easeInOutCubic(M.segProgress(frame, 62, 74));
        curX = M.lerp(1220, 960, glideT);
        curY = M.lerp(760, 540, glideT);
      } else if (frame <= 80) {
        curX = 960;
        curY = 540;
        press = frame <= 77 ? 1 : 0;
      } else {
        var exitT = M.easeInOutCubic(M.segProgress(frame, 80, 114));
        curX = M.lerp(960, 1340, exitT);
        curY = M.lerp(540, 360, exitT);
        curAlpha = 1 - M.segProgress(frame, 98, 114);
      }

      if (curAlpha > 0.01) {
        // Crisp click ripple ring at f75..86
        if (frame >= 75 && frame <= 86) {
          var ripT = (frame - 75) / 11;
          ctx.save();
          ctx.strokeStyle = 'rgba(255, 255, 255, ' + ((1 - ripT) * 0.7).toFixed(3) + ')';
          ctx.lineWidth = 2.5 * (1 - ripT);
          ctx.beginPath();
          ctx.arc(960, 540, 8 + ripT * 36, 0, Math.PI * 2);
          ctx.stroke();
          ctx.restore();
        }

        ctx.save();
        ctx.globalAlpha = curAlpha;
        desktop.drawCursor(ctx, curX, curY, {
          style: 'arrow',
          blinkOn: true,
          scale: 1.35,
          press: press
        });
        ctx.restore();
      }
    }

    ctx.restore();

    // 14. Full-screen 2-frame Hyun's Dojo hit-stop flash on Grok's window smash (f355..356)
    if ((frame === 355 || frame === 356) && fx.drawHitStopInvert) {
      fx.drawHitStopInvert(ctx, frame === 355 ? 0.34 : 0.16, '#ffffff');
    }

    // 15. Smooth fade-in from black at desktop boot (f60..69)
    if (frame < 70) {
      var blackFade = 1 - M.easeOutCubic(M.segProgress(frame, 60, 70));
      if (blackFade > 0.005) {
        ctx.fillStyle = 'rgba(0, 0, 0, ' + blackFade.toFixed(3) + ')';
        ctx.fillRect(0, 0, 1920, 1080);
      }
    }
  };
})();
