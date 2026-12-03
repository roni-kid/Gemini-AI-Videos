// js/scenes_act3.js
// "The Last Prompt" — ACT 3: Shot 5 (The Win — Collaborative Chain, f2100..2549)
//                            & Shot 6 (Ending, f2550..2699)
// Strictly deterministic (pure math / seededRandom only). Uses TLP.math, TLP.fx, TLP.desktop, TLP.chars.

(function () {
  'use strict';

  window.TLP = window.TLP || {};
  window.TLP.scenes = window.TLP.scenes || {};

  // ---- Deterministic fallback wrappers (always delegates to TLP.math when loaded) ----
  function getM() {
    return window.TLP.math;
  }

  function clamp(v, a, b) { return v < a ? a : (v > b ? b : v); }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function seg(frame, s, e) {
    if (e <= s) return frame >= e ? 1 : 0;
    return clamp((frame - s) / (e - s), 0, 1);
  }
  function smooth(t) {
    t = clamp(t, 0, 1);
    return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  }
  function easeOut(t) {
    t = clamp(t, 0, 1);
    return 1 - Math.pow(1 - t, 3);
  }
  function easeIn(t) {
    t = clamp(t, 0, 1);
    return t * t * t;
  }
  function easeOutBack(t) {
    t = clamp(t, 0, 1);
    var c1 = 1.70158;
    var c3 = c1 + 1;
    return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
  }
  function rand(seed) {
    var M = getM();
    if (M && typeof M.seededRandom === 'function') return M.seededRandom(seed);
    var t = (seed + 0x6D2B79F5) | 0;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }
  function signedNoise(seed) {
    return rand(seed) * 2 - 1;
  }

  // ---- Exact Act 3 Beat Timestamps (aligned with audio/generate_audio.py) ----
  // f2110: Claude steps in, warm harmonic chord enters
  // f2190: Qwen's purple+orange bridge lock-in
  // f2280: Gemini's 16-tab blue wall lock-in
  // f2360: ChatGPT's green text-box barrier arch lock-in
  // f2445: Grok slams white-blue lightning into Qwen's bridge (chains through all 4!)
  // f2520..2543: Dramatic compression into single glowing red pixel at (960, 420), 6-frame hold (2538..2543)
  // f2544: Single red pixel POPS out of existence (zero red after f2543!)
  // f2555: "BEST AI WINS" window cheerfully pops back open
  // f2610..2629: Claude's "..." speech bubble in close-up
  // f2630..2649: Claude's crisp CHECKMARK (ding at f2632)
  // f2668: Grok's cheeky poke hits exact checkmark center + pop ring
  // f2675: Instant hard cut to pure #000000 black
  // f2682..2692: Single crisp white blinking I-beam cursor at (960, 540)
  // f2693..2699: Pure #000000 black end

  // ---- Desktop background icons (match Act 1 pristine desktop; crumbled at f2100, restored by f2525) ----
  var DESKTOP_ICONS = [
    { x: 76,   y: 120, seed: 301, tilt: -0.32, dropY: 34 },
    { x: 76,   y: 226, seed: 302, tilt: 0.28,  dropY: 42 },
    { x: 1838, y: 120, seed: 303, tilt: -0.40, dropY: 28 },
    { x: 1838, y: 226, seed: 304, tilt: 0.35,  dropY: 36 }
  ];

  // ---- LINK 1: Qwen's 9 ascending diagonal glowing folder bridge icons ----
  // Sweeps from bottom-left (290, 935) up-right to landing ledge (660, 625)
  var BRIDGE_FOLDERS = [
    { x: 295, y: 940, rot: -0.22, startF: 2176 },
    { x: 342, y: 902, rot: -0.22, startF: 2182 },
    { x: 389, y: 862, rot: -0.22, startF: 2188 },
    { x: 436, y: 822, rot: -0.20, startF: 2194 },
    { x: 484, y: 780, rot: -0.18, startF: 2200 },
    { x: 532, y: 738, rot: -0.15, startF: 2207 },
    { x: 580, y: 696, rot: -0.10, startF: 2214 },
    { x: 626, y: 656, rot: -0.05, startF: 2221 },
    { x: 672, y: 632, rot: 0.00,  startF: 2228 }
  ];

  // ---- LINK 2: Gemini's 16 interlocking browser tabs (LEFT + LOWER-LEFT containment wall) ----
  // Curves tightly around the left & lower-left side of the error box (960, 380)
  var GEMINI_TABS = (function buildGeminiTabs() {
    var list = [];
    // 11 sleek vertical interlocking tabs on the left flank (y: 575 -> 205)
    for (var i = 0; i < 11; i++) {
      var u = i / 10;
      var y = lerp(570, 200, u);
      var curve = Math.sin(u * Math.PI) * 34; // bows slightly outward left
      var x = 716 - curve + (i % 2 === 0 ? -7 : 7);
      var rot = lerp(-0.18, 0.16, u);
      list.push({
        x: x, y: y, w: 126, h: 36, rot: rot,
        startF: 2274 + i * 3.4,
        faviconSeed: 700 + i
      });
    }
    // 5 lower-left under-containment tabs sealing the bottom-left corner toward Claude's hub
    for (var j = 0; j < 5; j++) {
      var v = j / 4;
      list.push({
        x: lerp(724, 886, v),
        y: lerp(590, 578, v) + (j % 2 === 0 ? -5 : 5),
        w: 112, h: 32,
        rot: lerp(0.14, 0.02, v),
        startF: 2308 + j * 3.6,
        faviconSeed: 720 + j
      });
    }
    return list;
  })();

  // ---- LINK 3: ChatGPT's 12 fortified green text boxes (RIGHT WALL + UPPER ARCH barrier) ----
  // Locks around the opposite (right + top) sides of the red error to box it in completely
  var CHATGPT_BOXES = (function buildChatGPTBoxes() {
    var list = [];
    // 7 stacked fortified right-wall boxes (y: 565 -> 215)
    for (var i = 0; i < 7; i++) {
      var u = i / 6;
      var y = lerp(568, 214, u);
      var curve = Math.sin(u * Math.PI) * 28;
      var x = 1218 + curve + (i % 2 === 0 ? 6 : -6);
      list.push({
        x: x, y: y, w: 128, h: 56,
        rot: lerp(0.12, -0.14, u),
        lines: 3,
        startF: 2354 + i * 4.4
      });
    }
    // 5 upper arch boxes sealing the ceiling from right (1175) across to Gemini's top tab (755)
    for (var j = 0; j < 5; j++) {
      var v = j / 4;
      var ax = lerp(1165, 768, v);
      var ay = 174 - Math.sin(v * Math.PI) * 26;
      list.push({
        x: ax, y: ay, w: 124, h: 48,
        rot: lerp(-0.22, 0.22, v),
        lines: 2,
        startF: 2385 + j * 4.8
      });
    }
    return list;
  })();

  // ---- Camera Anchor Helper ----
  // Smooth keyframed 2D Hyun's Dojo camera track across frames 2100..2674
  // Every key respects [960/zoom, 1920-960/zoom] x [540/zoom, 1080-540/zoom] so edges & taskbar stay flush!
  var CAM_KEYS = [
    // Shot 5: Claude steps in & signals
    { f: 2100, x: 960,  y: 540, zoom: 1.00, rot: 0 },
    { f: 2124, x: 1120, y: 710, zoom: 1.46, rot: -0.006 },
    { f: 2150, x: 920,  y: 670, zoom: 1.32, rot: 0.004 },
    { f: 2169, x: 840,  y: 614, zoom: 1.16, rot: 0 },
    // Link 1: Qwen's bridge rises
    { f: 2195, x: 785,  y: 644, zoom: 1.24, rot: -0.005 },
    { f: 2240, x: 845,  y: 606, zoom: 1.14, rot: 0 },
    { f: 2259, x: 830,  y: 612, zoom: 1.16, rot: 0.003 },
    // Link 2: Gemini zips up & builds 16-tab blue wall
    { f: 2285, x: 780,  y: 500, zoom: 1.24, rot: 0.006 },
    { f: 2335, x: 845,  y: 492, zoom: 1.14, rot: 0 },
    // Link 3: ChatGPT leaps & locks green barrier arch
    { f: 2365, x: 1110, y: 525, zoom: 1.20, rot: -0.006 },
    { f: 2412, x: 1025, y: 505, zoom: 1.08, rot: 0 },
    // Link 4: Sweeping wide -> punch to Grok -> full circuit glory
    { f: 2428, x: 960,  y: 540, zoom: 1.01, rot: 0 },
    { f: 2444, x: 830,  y: 560, zoom: 1.16, rot: -0.008 },
    { f: 2454, x: 935,  y: 535, zoom: 1.03, rot: 0.005 },
    { f: 2480, x: 960,  y: 535, zoom: 1.02, rot: 0 },
    { f: 2516, x: 960,  y: 535, zoom: 1.06, rot: 0 },
    // Dramatic quiet compression -> single red pixel hold (f2540) + taskbar flush at bottom
    { f: 2536, x: 960,  y: 615, zoom: 1.20, rot: 0 },
    { f: 2544, x: 960,  y: 615, zoom: 1.22, rot: 0 },
    { f: 2549, x: 960,  y: 600, zoom: 1.16, rot: 0 },
    // Shot 6: Restored desktop + "BEST AI WINS" returns
    { f: 2566, x: 960,  y: 540, zoom: 1.00, rot: 0 },
    { f: 2609, x: 960,  y: 556, zoom: 1.04, rot: 0 },
    // Warm close-up on Claude (and Grok sneaking in on left; taskbar flush at bottom, Qwen cleanly outside!)
    { f: 2630, x: 996,  y: 825, zoom: 2.12, rot: 0 },
    { f: 2649, x: 994,  y: 830, zoom: 2.16, rot: 0 },
    // Comedic poke close-up hold (y = 834 <= 1080 - 540/2.20 = 834.5 -> flush taskbar!)
    { f: 2667, x: 992,  y: 834, zoom: 2.20, rot: 0 },
    { f: 2674, x: 992,  y: 834, zoom: 2.20, rot: 0 }
  ];

  function computeCamera(frame) {
    var cam = { x: 960, y: 540, zoom: 1, shakeX: 0, shakeY: 0, rot: 0 };
    if (frame >= 2675) return cam;

    var k0 = CAM_KEYS[0];
    var k1 = CAM_KEYS[CAM_KEYS.length - 1];
    for (var i = 0; i < CAM_KEYS.length - 1; i++) {
      if (frame >= CAM_KEYS[i].f && frame <= CAM_KEYS[i + 1].f) {
        k0 = CAM_KEYS[i];
        k1 = CAM_KEYS[i + 1];
        break;
      }
    }
    var t = k1.f > k0.f ? smooth((frame - k0.f) / (k1.f - k0.f)) : 0;
    cam.x = lerp(k0.x, k1.x, t);
    cam.y = lerp(k0.y, k1.y, t);
    cam.zoom = lerp(k0.zoom, k1.zoom, t);
    cam.rot = lerp(k0.rot, k1.rot, t);

    // Strict viewport bounds clamp so desktop edges & taskbar stay anchored cleanly with zero black edge strips
    var halfW = 960 / cam.zoom;
    var halfH = 540 / cam.zoom;
    cam.x = clamp(cam.x, halfW, 1920 - halfW);
    cam.y = clamp(cam.y, halfH, 1080 - halfH);

    // Impact & energy surge micro-shakes (strictly deterministic)
    var shakeMag = 0;
    // Grok's massive lightning slam into the chain at f2445!
    if (frame >= 2445 && frame <= 2462) {
      shakeMag = Math.max(shakeMag, 16 * (1 - seg(frame, 2445, 2462)));
    }
    // Electric power surge hum f2463..2516
    if (frame >= 2463 && frame <= 2516) {
      var surgeEnv = Math.sin(seg(frame, 2463, 2516) * Math.PI);
      shakeMag = Math.max(shakeMag, 4.5 * surgeEnv + 1.8);
    }
    // Tiny lock-in jolts for Bridge, Wall, Barrier
    if (frame >= 2190 && frame <= 2195) shakeMag = Math.max(shakeMag, 3.5 * (1 - seg(frame, 2190, 2195)));
    if (frame >= 2280 && frame <= 2285) shakeMag = Math.max(shakeMag, 4.0 * (1 - seg(frame, 2280, 2285)));
    if (frame >= 2360 && frame <= 2365) shakeMag = Math.max(shakeMag, 4.5 * (1 - seg(frame, 2360, 2365)));
    // Tiny pop jolt at pixel vanish f2544
    if (frame >= 2544 && frame <= 2547) shakeMag = Math.max(shakeMag, 2.5 * (1 - seg(frame, 2544, 2547)));
    // Comedic tiny poke bump at f2668
    if (frame >= 2668 && frame <= 2672) shakeMag = Math.max(shakeMag, 3.2 * (1 - seg(frame, 2668, 2672)));

    if (shakeMag > 0.01) {
      cam.shakeX = signedNoise(frame * 17 + 101) * shakeMag;
      cam.shakeY = signedNoise(frame * 29 + 211) * shakeMag;
    }
    return cam;
  }

  // ---- Helper: Claude's speech bubble center in world coords ----
  // Calibrated cleanly against characters.js (Claude feet at (cx, cy), head ~cy-130, bubble upper-left when facing=-1)
  function getClaudeBubbleWorld(claudeX, claudeY, claudeFacing) {
    // Default speech bubble offset from Claude's head center (head is at y - 130)
    // When facing = -1, bubble sits cleanly to Claude's upper-left so Grok (on Claude's left) can poke it directly!
    var dir = claudeFacing >= 0 ? 1 : -1;
    return {
      x: claudeX + dir * 56,
      y: claudeY - 178
    };
  }

  // ---- Custom Act 3 Visual Craft Helpers ----

  // Warm orange connection pulse rippling across taskbar from Claude's feet
  function drawFloorConnectionPulse(ctx, originX, floorY, progress, alpha) {
    if (alpha <= 0.01 || progress <= 0) return;
    ctx.save();
    ctx.globalAlpha = alpha;

    // Expanding horizontal luminous filament along taskbar top edge
    var maxSpan = 880;
    var leftEdge = originX - progress * maxSpan;
    var grad = ctx.createLinearGradient(leftEdge, floorY, originX + 120, floorY);
    grad.addColorStop(0, 'rgba(232,122,60,0)');
    grad.addColorStop(0.2, 'rgba(255,184,120,0.92)');
    grad.addColorStop(0.7, 'rgba(232,122,60,0.85)');
    grad.addColorStop(1, 'rgba(232,122,60,0)');

    ctx.strokeStyle = grad;
    ctx.lineWidth = 6;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(Math.max(220, leftEdge), floorY - 2);
    ctx.lineTo(originX + 70, floorY - 2);
    ctx.stroke();

    // Expanding warm ripple rings at Claude's feet
    for (var r = 0; r < 2; r++) {
      var rp = clamp((progress * 1.4) - r * 0.28, 0, 1);
      if (rp > 0 && rp < 1) {
        ctx.save();
        ctx.globalAlpha = alpha * (1 - rp) * 0.75;
        ctx.strokeStyle = r === 0 ? '#FFB87A' : '#E87A3C';
        ctx.lineWidth = 3 * (1 - rp) + 1;
        ctx.beginPath();
        ctx.ellipse(originX, floorY - 2, 22 + rp * 150, 6 + rp * 20, 0, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      }
    }

    // Teammate node ignition rings as pulse sweeps past their feet
    var targets = [
      { x: 900, col: '#8B5CF6' }, // Qwen
      { x: 720, col: '#4285F4' }, // Gemini
      { x: 540, col: '#10A37F' }, // ChatGPT
      { x: 360, col: '#D4D4DC' }  // Grok
    ];
    for (var i = 0; i < targets.length; i++) {
      var dist = originX - targets[i].x;
      var reach = (progress * maxSpan - dist) / 170;
      if (reach > 0 && reach < 1) {
        var ringA = (1 - reach) * alpha;
        ctx.save();
        ctx.globalAlpha = ringA;
        ctx.strokeStyle = '#FFB87A';
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.ellipse(targets[i].x, floorY - 2, 16 + reach * 68, 5 + reach * 16, 0, 0, Math.PI * 2);
        ctx.stroke();

        // Soft vertical harmonic chime pillar
        var pg = ctx.createLinearGradient(targets[i].x, floorY, targets[i].x, floorY - 120);
        pg.addColorStop(0, targets[i].col);
        pg.addColorStop(1, 'rgba(255,255,255,0)');
        ctx.globalAlpha = ringA * 0.45;
        ctx.fillStyle = pg;
        ctx.fillRect(targets[i].x - 18, floorY - 115, 36, 115);
        ctx.restore();
      }
    }
    ctx.restore();
  }

  // Claude's warm orange harmonic keystone mandala (conductor hub — non-violent unifying glow)
  function drawClaudeKeystoneHub(ctx, cx, cy, alpha, power, frame) {
    if (alpha <= 0.01) return;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.globalAlpha = alpha;

    var rOuter = 44 + power * 24 + Math.sin(frame * 0.16) * 3;
    var rInner = 24 + power * 10;

    // Warm radial halo
    var halo = ctx.createRadialGradient(0, 0, 4, 0, 0, rOuter * 1.9);
    halo.addColorStop(0, 'rgba(255, 200, 145, ' + (0.42 + power * 0.32) + ')');
    halo.addColorStop(0.5, 'rgba(232, 122, 60, ' + (0.22 + power * 0.18) + ')');
    halo.addColorStop(1, 'rgba(232, 122, 60, 0)');
    ctx.fillStyle = halo;
    ctx.beginPath();
    ctx.arc(0, 0, rOuter * 1.9, 0, Math.PI * 2);
    ctx.fill();

    // Rotating subtle segmented bridge rings
    ctx.strokeStyle = '#E87A3C';
    ctx.lineWidth = 2.5 + power * 1.5;
    ctx.save();
    ctx.rotate(frame * 0.035);
    for (var i = 0; i < 6; i++) {
      var a0 = (i / 6) * Math.PI * 2 + 0.12;
      var a1 = ((i + 1) / 6) * Math.PI * 2 - 0.12;
      ctx.beginPath();
      ctx.arc(0, 0, rOuter, a0, a1);
      ctx.stroke();
    }
    ctx.restore();

    ctx.strokeStyle = '#FFD2A6';
    ctx.lineWidth = 1.8;
    ctx.save();
    ctx.rotate(-frame * 0.05);
    ctx.beginPath();
    ctx.arc(0, 0, rInner, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();

    ctx.restore();
  }

  // Luminous purple + orange dual rails stitching Qwen's ascending folder bridge
  function drawBridgeEnergyRails(ctx, frame, bridgeFade, powerSurge) {
    var activePts = [];
    for (var i = 0; i < BRIDGE_FOLDERS.length; i++) {
      var bf = BRIDGE_FOLDERS[i];
      if (frame >= bf.startF) {
        var pop = easeOut(seg(frame, bf.startF, bf.startF + 10));
        activePts.push({ x: bf.x, y: bf.y + 24, pop: pop });
      }
    }
    if (activePts.length < 2 || bridgeFade <= 0.01) return;

    ctx.save();
    ctx.globalAlpha = bridgeFade;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    // Outer purple glow rail
    ctx.strokeStyle = 'rgba(139, 92, 246, ' + (0.55 + powerSurge * 0.4) + ')';
    ctx.lineWidth = 14 + powerSurge * 8;
    ctx.beginPath();
    ctx.moveTo(activePts[0].x, activePts[0].y);
    for (var j = 1; j < activePts.length; j++) {
      ctx.lineTo(activePts[j].x, activePts[j].y);
    }
    ctx.stroke();

    // Inner warm orange Claude bridge rail
    ctx.strokeStyle = 'rgba(232, 122, 60, ' + (0.85 + powerSurge * 0.15) + ')';
    ctx.lineWidth = 5 + powerSurge * 3;
    ctx.beginPath();
    ctx.moveTo(activePts[0].x, activePts[0].y - 5);
    for (var k = 1; k < activePts.length; k++) {
      ctx.lineTo(activePts[k].x, activePts[k].y - 5);
    }
    ctx.stroke();

    // Travelling pulse bead moving up the ramp
    var beadT = ((frame - 2180) * 0.045) % 1;
    if (beadT < 0) beadT += 1;
    var segIdx = Math.min(activePts.length - 2, Math.floor(beadT * (activePts.length - 1)));
    var localT = (beadT * (activePts.length - 1)) - segIdx;
    var bx = lerp(activePts[segIdx].x, activePts[segIdx + 1].x, localT);
    var by = lerp(activePts[segIdx].y, activePts[segIdx + 1].y, localT);
    ctx.fillStyle = '#FFFFFF';
    ctx.beginPath();
    ctx.arc(bx, by - 3, 5 + powerSurge * 4, 0, Math.PI * 2);
    ctx.fill();

    ctx.restore();
  }

  // Crisp snap-in energy ring when a folder, tab, or text box locks into the chain
  function drawSnapRing(ctx, x, y, t, color) {
    if (t <= 0 || t >= 1) return;
    ctx.save();
    ctx.globalAlpha = (1 - t) * 0.85;
    ctx.strokeStyle = color;
    ctx.lineWidth = 3.5 * (1 - t) + 1;
    ctx.beginPath();
    ctx.arc(x, y, 12 + t * 44, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  }

  // Crisp single-pixel pop sparkle at (960, 420) on frame 2544 (ZERO red!)
  function drawPixelPop(ctx, x, y, t) {
    if (t <= 0 || t >= 1) return;
    ctx.save();
    ctx.translate(x, y);
    var alpha = 1 - easeIn(t);

    // Expanding crisp white ring
    ctx.globalAlpha = alpha * 0.9;
    ctx.strokeStyle = '#FFFFFF';
    ctx.lineWidth = 3 * (1 - t) + 0.8;
    ctx.beginPath();
    ctx.arc(0, 0, 4 + easeOut(t) * 46, 0, Math.PI * 2);
    ctx.stroke();

    // 6 delicate sparkling rays
    ctx.strokeStyle = '#FFE8B8';
    ctx.lineWidth = 2.2 * (1 - t) + 0.5;
    for (var i = 0; i < 6; i++) {
      var a = (i / 6) * Math.PI * 2 + 0.25;
      var r0 = 8 + easeOut(t) * 18;
      var r1 = 16 + easeOut(t) * 42;
      ctx.beginPath();
      ctx.moveTo(Math.cos(a) * r0, Math.sin(a) * r0);
      ctx.lineTo(Math.cos(a) * r1, Math.sin(a) * r1);
      ctx.stroke();
    }

    // Center flash dot
    if (t < 0.35) {
      ctx.globalAlpha = 1 - t / 0.35;
      ctx.fillStyle = '#FFFFFF';
      ctx.beginPath();
      ctx.arc(0, 0, 7 * (1 - t / 0.35), 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  // Tiny crisp Alan Becker comedic pop ring when Grok pokes Claude's checkmark (f2668)
  function drawPokePop(ctx, x, y, t) {
    if (t <= 0 || t >= 1) return;
    ctx.save();
    ctx.translate(x, y);
    var a = 1 - easeIn(t);
    ctx.globalAlpha = a;

    // Crisp outer white ring
    ctx.strokeStyle = '#FFFFFF';
    ctx.lineWidth = 2.6 * (1 - t) + 0.8;
    ctx.beginPath();
    ctx.arc(0, 0, 5 + easeOut(t) * 26, 0, Math.PI * 2);
    ctx.stroke();

    // 6 crisp comedic radial ticks
    ctx.strokeStyle = '#D4D4DC';
    ctx.lineWidth = 2;
    ctx.lineCap = 'round';
    for (var i = 0; i < 6; i++) {
      var ang = (i / 6) * Math.PI * 2 + 0.3;
      var d0 = 7 + easeOut(t) * 10;
      var d1 = 13 + easeOut(t) * 24;
      ctx.beginPath();
      ctx.moveTo(Math.cos(ang) * d0, Math.sin(ang) * d0);
      ctx.lineTo(Math.cos(ang) * d1, Math.sin(ang) * d1);
      ctx.stroke();
    }

    // Initial bright contact dot
    if (t < 0.3) {
      ctx.fillStyle = '#FFFFFF';
      ctx.beginPath();
      ctx.arc(0, 0, 5 * (1 - t / 0.3), 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  // Soft glowing energy tether between two points (with gentle quadratic sag/arc)
  function drawHarmonicArc(ctx, x1, y1, x2, y2, bend, color, alpha, width, frame) {
    if (alpha <= 0.01) return;
    var mx = (x1 + x2) * 0.5;
    var my = (y1 + y2) * 0.5 + bend + Math.sin(frame * 0.22) * 5;
    ctx.save();
    ctx.globalAlpha = alpha * 0.35;
    ctx.strokeStyle = color;
    ctx.lineWidth = width * 2.8;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.quadraticCurveTo(mx, my, x2, y2);
    ctx.stroke();

    ctx.globalAlpha = alpha * 0.92;
    ctx.strokeStyle = '#FFFFFF';
    ctx.lineWidth = width * 0.7;
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.quadraticCurveTo(mx, my, x2, y2);
    ctx.stroke();
    ctx.restore();
  }

  // ---- Wrapper for drawWindow (uses desktop.js centered: true anchor) ----
  function drawWinCentered(ctx, cx, cy, opts) {
    var D = window.TLP.desktop;
    var win = Object.assign({ centered: true, x: cx, y: cy }, opts);
    D.drawWindow(ctx, win);
  }

  // ---- Shot 5: THE WIN — COLLABORATIVE CHAIN (frames 2100..2549) ----
  function renderShot5(ctx, frame) {
    var D = window.TLP.desktop;
    var F = window.TLP.fx;
    var C = window.TLP.chars;
    var floorY = D.TASKBAR_Y || 1020;
    var time = frame / 30;

    // 1. Corruption & Taskbar restoration curves
    // Matches Act 2 f2099 handoff exact (corruption: 0.65, taskbar deletedProgress: 0.56)
    // Begins receding smoothly once Grok's power surges through the chain (f2465..2520)
    var healT = smooth(seg(frame, 2465, 2520));
    var corruption = lerp(0.65, 0.0, healT);
    var taskbarDeleted = lerp(0.56, 0.0, smooth(seg(frame, 2472, 2522)));

    // Error box compression & single-pixel vanish curves
    var wallSqueeze = smooth(seg(frame, 2280, 2410)); // Gemini wall + ChatGPT barrier squeeze error inward!
    var boxCompress = smooth(seg(frame, 2468, 2520)); // Grok power surge compresses box tightly!
    // Maps smoothly 0 -> 0.86 across f2520..2538, holding crisp single red pixel f2538..2543 (6 frames!)
    var shrinkToPixel = smooth(seg(frame, 2520, 2538)) * 0.86;
    var errorExists = frame <= 2543; // Holds as single pixel f2538..2543 (6 frames!), pops at f2544!
    var errorCenterX = 960;
    var errorCenterY = lerp(380, 420, smooth(seg(frame, 2480, 2536)));

    // Power surge envelope (Grok slams lightning into chain at f2445!)
    var chainPower = 0;
    if (frame >= 2445 && frame < 2526) {
      var rampUp = easeOut(seg(frame, 2445, 2460));
      var rampDown = 1 - smooth(seg(frame, 2514, 2526));
      chainPower = rampUp * rampDown;
    }

    // Barrier fadeout right as compression completes (f2520..2534)
    var structureFade = 1 - smooth(seg(frame, 2520, 2534));

    // Apply Hyun's Dojo dynamic tracking camera
    var cam = computeCamera(frame);
    ctx.save();
    F.applyCamera(ctx, cam);

    // 2. Desktop background
    D.drawDesktopBg(ctx, {
      corruption: corruption,
      dim: lerp(0.18, 0.0, healT),
      gridAlpha: lerp(0.03, 0.05, healT)
    });

    // Subtle heroic radial speed lines during Grok's slam & peak surge
    if (frame >= 2445 && frame <= 2505) {
      var slIntensity = frame < 2456
        ? lerp(0.85, 0.35, seg(frame, 2445, 2456))
        : 0.25 * Math.sin(seg(frame, 2456, 2505) * Math.PI);
      F.drawSpeedLines(ctx, errorCenterX, errorCenterY, slIntensity, frame * 3 + 17, 'rgba(255,255,255,0.16)');
    }

    // 3. Background desktop folder icons (deleted in Act 2 Shot 4 -> pop cleanly back into existence as desktop heals!)
    if (frame >= 2484) {
      for (var dIdx = 0; dIdx < DESKTOP_ICONS.length; dIdx++) {
        var di = DESKTOP_ICONS[dIdx];
        var iconStart = 2486 + dIdx * 6;
        if (frame < iconStart) continue;
        var iconHeal = easeOutBack(seg(frame, iconStart, iconStart + 18));
        D.drawFolderIcon(ctx, di.x, di.y + lerp(16, 0, clamp(iconHeal, 0, 1)), {
          scale: 0.92 * clamp(iconHeal, 0, 1.15),
          highlight: frame <= iconStart + 28 ? (1 - seg(frame, iconStart, iconStart + 28)) * 0.8 : 0,
          corrupt: 0,
          rotation: lerp(di.tilt * 0.35, 0, clamp(iconHeal, 0, 1)),
          color: '#e0a943',
          alpha: clamp(seg(frame, iconStart, iconStart + 8), 0, 0.95)
        });
      }
    }

    // 4. Error Corruption layer (ONLY when errorExists — zero red after f2543!)
    if (errorExists) {
      var errRadius = lerp(1180, 680, wallSqueeze);
      errRadius = lerp(errRadius, 220, boxCompress);
      D.drawErrorCorruption(ctx, {
        progress: frame < 2520 ? corruption : 0.65 * (1 - shrinkToPixel * 0.92),
        originX: errorCenterX,
        originY: errorCenterY,
        radius: errRadius * (1 - shrinkToPixel * 0.95),
        seed: 5150 + Math.floor(frame / 2),
        time: time,
        shrinkToPixel: shrinkToPixel
      });

      // Giant Menacing Red Error Window (matches Act 2 f2099 w=680,h=300,scale=1.08 -> squeezes inward -> shrinks to single red pixel!)
      var baseWinScale = lerp(1.08, 0.72, wallSqueeze);
      var winScale = lerp(baseWinScale, 0.36, boxCompress) * (1 - easeIn(seg(frame, 2520, 2536)));
      if (winScale > 0.03) {
        var jitter = (frame >= 2450 && frame < 2535) ? (2.5 + chainPower * 7) : 1.2;
        var wx = errorCenterX + signedNoise(frame * 13 + 9) * jitter;
        var wy = errorCenterY + signedNoise(frame * 19 + 23) * jitter;
        drawWinCentered(ctx, wx, wy, {
          w: 680,
          h: 300,
          titleText: '',
          accent: '#e63946',
          bg: '#241719',
          alpha: clamp(winScale * 1.4, 0, 1),
          scale: winScale,
          rot: signedNoise(frame * 7 + 3) * 0.018 * (0.4 + chainPower),
          shatter: boxCompress * 0.55,
          shatterPoint: { x: errorCenterX, y: errorCenterY },
          seed: 900 + Math.floor(frame / 3),
          bodyType: 'error',
          errorPulse: 0.65 + 0.35 * Math.sin(frame * 0.32),
          corrupt: clamp(0.8 - boxCompress * 0.3, 0.2, 0.9)
        });
      }

      // Single crisp glowing red pixel at (960, 420) during final compression & 6-frame hold (f2534..2543)!
      if (frame >= 2534 && frame <= 2543) {
        var holdPulse = 0.85 + 0.15 * Math.sin((frame - 2534) * 0.9);
        var pxSize = lerp(16, 4.5, smooth(seg(frame, 2534, 2538)));
        ctx.save();
        var pg = ctx.createRadialGradient(errorCenterX, errorCenterY, 1, errorCenterX, errorCenterY, 22 * holdPulse);
        pg.addColorStop(0, 'rgba(255, 110, 120, 0.95)');
        pg.addColorStop(0.35, 'rgba(230, 57, 70, 0.65)');
        pg.addColorStop(1, 'rgba(230, 57, 70, 0)');
        ctx.fillStyle = pg;
        ctx.beginPath();
        ctx.arc(errorCenterX, errorCenterY, 22 * holdPulse, 0, Math.PI * 2);
        ctx.fill();

        // Crisp square red pixel core
        ctx.fillStyle = '#e63946';
        ctx.fillRect(errorCenterX - pxSize * 0.5, errorCenterY - pxSize * 0.5, pxSize, pxSize);
        ctx.fillStyle = '#ff9ea6';
        ctx.fillRect(errorCenterX - pxSize * 0.22, errorCenterY - pxSize * 0.22, pxSize * 0.44, pxSize * 0.44);
        ctx.restore();
      }
    }

    // Frame 2544..2549: Single red pixel POPS cleanly out of existence with tiny sparkle!
    if (frame >= 2544 && frame <= 2549) {
      drawPixelPop(ctx, 960, 420, seg(frame, 2544, 2549));
    }

    // 5. Taskbar ground plane
    D.drawTaskbar(ctx, {
      corruption: corruption,
      deletedProgress: taskbarDeleted,
      seed: 4200 + Math.floor(frame / 4),
      time: time
    });

    // 6. Claude's warm orange floor connection pulse (f2120..2168)
    if (frame >= 2118 && frame <= 2168) {
      var pulseP = easeOut(seg(frame, 2118, 2154));
      var pulseA = 1 - smooth(seg(frame, 2150, 2168));
      drawFloorConnectionPulse(ctx, 1155, floorY, pulseP, pulseA);
    }

    // 7. LINK 1: Qwen's rising glowing purple+orange folder bridge (f2176..2534)
    if (frame >= 2176 && structureFade > 0.01) {
      drawBridgeEnergyRails(ctx, frame, structureFade, chainPower);

      for (var bi = 0; bi < BRIDGE_FOLDERS.length; bi++) {
        var bf = BRIDGE_FOLDERS[bi];
        if (frame < bf.startF) continue;
        var bPop = easeOutBack(seg(frame, bf.startF, bf.startF + 10));
        var bLift = lerp(26, 0, easeOut(seg(frame, bf.startF, bf.startF + 8)));
        // Slight inward pull & shimmer on surge
        var glowPulse = 0.65 + 0.35 * Math.sin(frame * 0.2 + bi * 0.6);
        D.drawFolderIcon(ctx, bf.x, bf.y + bLift, {
          scale: 0.96 * bPop * lerp(1, 0.75, 1 - structureFade),
          highlight: clamp(0.65 + chainPower * 0.35 + glowPulse * 0.2, 0, 1),
          corrupt: 0,
          rotation: bf.rot,
          color: bi % 2 === 0 ? '#9B6BFF' : '#B585FF',
          alpha: structureFade
        });

        // Snap-in purple+orange ring
        if (frame >= bf.startF && frame <= bf.startF + 14) {
          drawSnapRing(ctx, bf.x, bf.y, seg(frame, bf.startF, bf.startF + 14), bi % 2 === 0 ? '#8B5CF6' : '#E87A3C');
        }
      }
    }

    // 8. LINK 2: Gemini's 16 interlocking glowing-blue browser tabs wall (f2274..2534)
    if (frame >= 2274 && structureFade > 0.01) {
      var inwardPull = boxCompress * 76; // wall presses inward during power surge!
      // Blue vertical conduit seam linking the 16 tabs
      if (frame >= 2285) {
        var seamA = easeOut(seg(frame, 2285, 2320)) * structureFade;
        ctx.save();
        ctx.globalAlpha = seamA * (0.45 + chainPower * 0.5);
        ctx.strokeStyle = '#60A5FA';
        ctx.lineWidth = 6 + chainPower * 5;
        ctx.beginPath();
        ctx.moveTo(712 + inwardPull, 576);
        ctx.quadraticCurveTo(668 + inwardPull, 385, 720 + inwardPull, 198);
        ctx.stroke();
        ctx.restore();
      }

      for (var ti = 0; ti < GEMINI_TABS.length; ti++) {
        var tab = GEMINI_TABS[ti];
        if (frame < tab.startF) continue;
        var tPop = easeOutBack(seg(frame, tab.startF, tab.startF + 9));
        var tx = tab.x + inwardPull;
        var ty = tab.y + (ti >= 11 ? -inwardPull * 0.25 : 0);
        D.drawBrowserTab(ctx, {
          x: tx,
          y: ty,
          w: tab.w,
          h: tab.h,
          rot: tab.rot,
          scale: tPop * lerp(1, 0.72, 1 - structureFade),
          alpha: structureFade,
          color: '#4285F4',
          faviconSeed: tab.faviconSeed,
          closed: 0,
          shieldGlow: clamp(0.8 + chainPower * 0.4, 0, 1.2)
        });
        if (frame >= tab.startF && frame <= tab.startF + 12) {
          drawSnapRing(ctx, tx, ty, seg(frame, tab.startF, tab.startF + 12), '#60A5FA');
        }
      }
    }

    // 9. LINK 3: ChatGPT's fortified emerald-green text-box barrier arch (f2354..2534)
    if (frame >= 2354 && structureFade > 0.01) {
      var rightPull = boxCompress * 76;
      var topPull = boxCompress * 42;

      // ChatGPT's elevated green platform box on the right flank (for clean perched silhouette!)
      if (frame >= 2350) {
        var platPop = easeOutBack(seg(frame, 2350, 2362));
        D.drawTextBox(ctx, {
          x: 1365,
          y: 745,
          w: 150,
          h: 44,
          rot: 0,
          scale: platPop * structureFade,
          alpha: structureFade,
          accent: '#10A37F',
          lines: 2,
          typingProgress: 1,
          corrupt: 0,
          glow: 0.75 + chainPower * 0.4
        });
      }

      for (var ci = 0; ci < CHATGPT_BOXES.length; ci++) {
        var bx = CHATGPT_BOXES[ci];
        if (frame < bx.startF) continue;
        var cPop = easeOutBack(seg(frame, bx.startF, bx.startF + 10));
        var isArch = ci >= 7;
        var posX = isArch ? lerp(bx.x, 960, boxCompress * 0.22) : (bx.x - rightPull);
        var posY = isArch ? (bx.y + topPull) : bx.y;

        D.drawTextBox(ctx, {
          x: posX,
          y: posY,
          w: bx.w,
          h: bx.h,
          rot: bx.rot,
          scale: cPop * lerp(1, 0.72, 1 - structureFade),
          alpha: structureFade,
          accent: '#10A37F',
          lines: bx.lines,
          typingProgress: clamp(seg(frame, bx.startF, bx.startF + 14), 0.2, 1),
          corrupt: 0,
          glow: clamp(0.75 + chainPower * 0.45, 0, 1.2)
        });
        if (frame >= bx.startF && frame <= bx.startF + 12) {
          drawSnapRing(ctx, posX, posY, seg(frame, bx.startF, bx.startF + 12), '#10A37F');
        }
      }

      // Lock-in teal flash where ChatGPT's green arch meets Gemini's blue wall top (f2408..2422)
      if (frame >= 2408 && frame <= 2422) {
        F.drawImpactFlash(ctx, 745, 192, 48, 1 - seg(frame, 2408, 2422), '#6EE7B7');
      }
    }

    // 10. Compute Character Positions & States across Shot 5
    var claudeX = 1220, claudeY = floorY, claudeFacing = -1, claudePose = 'idle', claudeTilt = 0;
    var claudeArmL = null, claudeArmR = null, claudeGlow = 0.2;
    var qwenX = 900, qwenY = floorY, qwenFacing = 1, qwenPose = 'crouch', qwenLanternGlow = 0.25, qwenTilt = 0.15;
    var gemX = 720, gemY = floorY, gemFacing = 1, gemPose = 'crouch', gemSparkles = 0.3, gemSmear = null;
    var gptX = 540, gptY = floorY, gptFacing = 1, gptPose = 'crouch', gptGlow = 0.2, gptSmear = null;
    var grokX = 360, grokY = floorY, grokFacing = 1, grokPose = 'crouch', grokSmirk = false, grokBolt = false, grokCharge = 0, grokSmear = null;

    // --- CLAUDE choreography (calm orchestrator -> center keystone hub -> taskbar landing) ---
    if (frame < 2125) {
      var st = smooth(seg(frame, 2100, 2122));
      claudeX = lerp(1220, 1155, st);
      claudePose = st < 0.06 ? 'idle' : (st < 0.92 ? 'walk' : 'cast');
      claudeFacing = -1;
      claudeGlow = lerp(0.38, 0.80, st);
      if (st >= 0.7) {
        claudeArmL = { dx: -52, dy: -22 }; // calm open inviting hand toward teammates!
      }
    } else if (frame < 2170) {
      var ct = smooth(seg(frame, 2145, 2170));
      claudeX = lerp(1155, 1020, ct);
      claudePose = ct > 0.1 && ct < 0.95 ? 'walk' : 'channel';
      claudeFacing = -1;
      claudeGlow = 0.85;
      claudeArmL = { dx: -54, dy: -26 };
    } else if (frame < 2520) {
      var kt = smooth(seg(frame, 2170, 2220));
      claudeX = lerp(1020, 960, kt);
      claudeY = floorY;
      claudeFacing = frame < 2340 ? -1 : (frame < 2420 ? 1 : -1);
      claudePose = 'channel';
      claudeGlow = 0.75 + chainPower * 0.55;
      // Calm conductor arms open wide linking left & right teammates
      var wave = Math.sin(frame * 0.12) * 8;
      claudeArmL = { dx: -50, dy: -32 + wave };
      claudeArmR = { dx: 50, dy: -32 - wave };
    } else {
      // Settles gracefully to Shot 6 lineup x=1030, watching pixel vanish
      var lt = smooth(seg(frame, 2520, 2536));
      claudeX = lerp(960, 1030, lt);
      claudeY = floorY;
      claudeFacing = -1;
      claudePose = lt < 0.9 ? 'walk' : 'watch';
      claudeTilt = -0.18 * smooth(seg(frame, 2532, 2540)); // gazes up at single red pixel
      claudeGlow = lerp(0.6, 0.15, lt);
    }

    // --- QWEN choreography (exhausted -> energized -> climbs onto purple folder bridge -> channels -> lands at x=500) ---
    if (frame < 2128) {
      qwenX = 900; qwenY = floorY; qwenPose = 'exhausted'; qwenFacing = 1; qwenLanternGlow = 0.22;
    } else if (frame < 2170) {
      var qt = smooth(seg(frame, 2138, 2168));
      qwenX = lerp(900, 445, qt);
      qwenY = floorY - Math.sin(qt * Math.PI) * 95;
      qwenFacing = -1;
      qwenPose = qt < 0.15 ? 'idle' : (qt < 0.92 ? 'jump' : 'land');
      qwenLanternGlow = lerp(0.3, 0.95, seg(frame, 2128, 2150));
      qwenTilt = 0;
    } else if (frame < 2518) {
      var qStep = smooth(seg(frame, 2178, 2212));
      qwenX = lerp(445, 492, qStep);
      qwenY = lerp(floorY, 795, qStep) - Math.sin(qStep * Math.PI) * 55;
      qwenFacing = 1;
      qwenPose = qStep < 0.95 ? 'jump' : 'channel';
      qwenLanternGlow = 1.0 + chainPower * 0.4;
      qwenTilt = -0.08;
    } else {
      var qLand = smooth(seg(frame, 2518, 2535));
      qwenX = lerp(492, 450, qLand);
      qwenY = lerp(795, floorY, qLand) - Math.sin(qLand * Math.PI) * 70;
      qwenFacing = 1;
      qwenPose = qLand < 0.85 ? 'drop' : (qLand < 0.96 ? 'land' : 'watch');
      qwenLanternGlow = 0.65;
      qwenTilt = -0.22 * smooth(seg(frame, 2533, 2540));
    }

    // --- GEMINI choreography (exhausted -> sprints up Qwen's ramp -> builds 16-tab blue wall -> lands at x=670) ---
    if (frame < 2134) {
      gemX = 720; gemY = floorY; gemPose = 'exhausted'; gemFacing = 1; gemSparkles = 0.2;
    } else if (frame < 2258) {
      var gMove = smooth(seg(frame, 2146, 2175));
      gemX = lerp(720, 335, gMove);
      gemY = floorY - Math.sin(gMove * Math.PI) * 80;
      gemFacing = gMove < 0.9 ? -1 : 1;
      gemPose = gMove < 0.88 ? 'run' : 'brace';
      gemSparkles = lerp(0.3, 1.0, seg(frame, 2134, 2160));
    } else if (frame < 2282) {
      // Zips rapidly UP Qwen's diagonal folder ramp!
      var gZip = easeOut(seg(frame, 2258, 2280));
      gemX = lerp(335, 646, gZip);
      gemY = lerp(940, 622, gZip) - Math.sin(gZip * Math.PI) * 32;
      gemFacing = 1;
      gemPose = 'run';
      gemSparkles = 1.25;
      gemSmear = { limb: 'body', prevX: gemX - 65, prevY: gemY + 46, alpha: 0.65 };
    } else if (frame < 2518) {
      gemX = 646;
      gemY = 622 + Math.sin(frame * 0.18) * (frame < 2340 ? 6 : 2);
      gemFacing = 1;
      gemPose = frame < 2340 ? 'cast' : 'channel';
      gemSparkles = 1.1 + chainPower * 0.4;
    } else {
      var gLand = smooth(seg(frame, 2518, 2535));
      gemX = lerp(646, 670, gLand);
      gemY = lerp(622, floorY, gLand) - Math.sin(gLand * Math.PI) * 90;
      gemFacing = 1;
      gemPose = gLand < 0.85 ? 'drop' : (gLand < 0.96 ? 'land' : 'watch');
      gemSparkles = 0.65;
    }

    // --- CHATGPT choreography (exhausted -> runs bridge -> heroic vault to right perch -> builds green arch -> lands at x=1280) ---
    if (frame < 2140) {
      gptX = 540; gptY = floorY; gptPose = 'exhausted'; gptFacing = 1; gptGlow = 0.15;
    } else if (frame < 2338) {
      var cPrep = smooth(seg(frame, 2150, 2180));
      gptX = lerp(540, 230, cPrep);
      gptY = floorY - Math.sin(cPrep * Math.PI) * 60;
      gptFacing = cPrep < 0.85 ? -1 : 1;
      gptPose = cPrep < 0.85 ? 'run' : 'brace';
      gptGlow = lerp(0.2, 0.9, seg(frame, 2140, 2168));
    } else if (frame < 2358) {
      // Sprints up Qwen's bridge
      var cUp = easeOut(seg(frame, 2338, 2356));
      gptX = lerp(230, 650, cUp);
      gptY = lerp(940, 622, cUp);
      gptFacing = 1;
      gptPose = 'run';
      gptGlow = 1.1;
      gptSmear = { limb: 'body', prevX: gptX - 58, prevY: gptY + 42, alpha: 0.55 };
    } else if (frame < 2376) {
      // Heroic high vault across to right perch (1365, 725)
      var cVault = smooth(seg(frame, 2356, 2376));
      gptX = lerp(650, 1365, cVault);
      gptY = lerp(622, 725, cVault) - Math.sin(cVault * Math.PI) * 145;
      gptFacing = cVault < 0.7 ? 1 : -1;
      gptPose = 'jump';
      gptGlow = 1.2;
      gptSmear = { limb: 'body', prevX: gptX - 74, prevY: gptY + 12, alpha: 0.65 };
    } else if (frame < 2518) {
      gptX = 1365;
      gptY = 725;
      gptFacing = -1;
      gptPose = frame < 2418 ? 'cast' : 'channel';
      gptGlow = 1.1 + chainPower * 0.45;
    } else {
      var cLand = smooth(seg(frame, 2518, 2536));
      gptX = lerp(1365, 1280, cLand);
      gptY = lerp(725, floorY, cLand) - Math.sin(cLand * Math.PI) * 85;
      gptFacing = -1;
      gptPose = cLand < 0.85 ? 'drop' : (cLand < 0.96 ? 'land' : 'watch');
      gptGlow = 0.5;
    }

    // --- GROK choreography (exhausted -> grinning leap up bridge -> SLAMS white-blue bolt INTO chain -> lands at x=830) ---
    if (frame < 2146) {
      grokX = 360; grokY = floorY; grokPose = 'exhausted'; grokFacing = 1; grokSmirk = false;
    } else if (frame < 2418) {
      var grPrep = smooth(seg(frame, 2154, 2186));
      grokX = lerp(360, 125, grPrep);
      grokY = floorY - Math.sin(grPrep * Math.PI) * 55;
      grokFacing = 1;
      grokPose = grPrep < 0.85 ? 'run' : 'idle';
      grokSmirk = frame >= 2155;
      grokBolt = frame >= 2395;
      grokCharge = seg(frame, 2395, 2418) * 0.7;
    } else if (frame < 2434) {
      // Races up Qwen's folder bridge!
      var grUp = easeOut(seg(frame, 2418, 2434));
      grokX = lerp(125, 520, grUp);
      grokY = lerp(950, 745, grUp);
      grokFacing = 1;
      grokPose = 'run';
      grokSmirk = true;
      grokBolt = true;
      grokCharge = 0.85;
      grokSmear = { limb: 'body', prevX: grokX - 64, prevY: grokY + 46, alpha: 0.6 };
    } else if (frame < 2445) {
      // Leaps HIGH into upper-left sky charging brightest white-blue lightning!
      var grJump = easeOut(seg(frame, 2434, 2445));
      grokX = lerp(520, 415, grJump);
      grokY = lerp(745, 455, grJump) - Math.sin(grJump * Math.PI) * 50;
      grokFacing = 1;
      grokPose = 'jump';
      grokSmirk = true;
      grokBolt = true;
      grokCharge = 1.0;
    } else if (frame < 2514) {
      // Airborne power slam channeling lightning straight INTO Qwen's purple bridge!
      grokX = 415 + Math.sin(frame * 0.25) * 4;
      grokY = 460 + Math.cos(frame * 0.2) * 8;
      grokFacing = 1;
      grokPose = 'cast';
      grokSmirk = true;
      grokBolt = true;
      grokCharge = 1.25;
    } else {
      // Heroic superhero landing onto restored taskbar beside Gemini & Claude (x=830)
      var grLand = smooth(seg(frame, 2514, 2534));
      grokX = lerp(415, 830, grLand);
      grokY = lerp(460, floorY, grLand) - Math.sin(grLand * Math.PI) * 115;
      grokFacing = 1;
      grokPose = grLand < 0.82 ? 'jump' : (grLand < 0.94 ? 'land' : 'watch');
      grokSmirk = true;
      grokBolt = false;
      grokCharge = 0;
    }

    // Build state objects & compute exact rig anchors so beams & lightning lock pixel-perfectly to hands/lanterns!
    var qwenState = {
      x: qwenX, y: qwenY, scale: 1, facing: qwenFacing,
      pose: qwenPose, phase: time * 6, headTilt: qwenTilt,
      prop: { lantern: true, lanternGlow: qwenLanternGlow, lanternSwing: Math.sin(time * 4) * 0.25 },
      glow: chainPower * 0.45
    };
    var gemState = {
      x: gemX, y: gemY, scale: 1, facing: gemFacing,
      pose: gemPose, phase: time * 8,
      headTilt: frame >= 2532 ? -0.22 * smooth(seg(frame, 2532, 2540)) : 0,
      prop: { sparkles: gemSparkles > 0.1, sparkleOrbit: time * 4.5 },
      smear: gemSmear,
      glow: chainPower * 0.45
    };
    var gptState = {
      x: gptX, y: gptY, scale: 1, facing: gptFacing,
      pose: gptPose, phase: time * 6.5,
      headTilt: frame >= 2532 ? -0.22 * smooth(seg(frame, 2532, 2540)) : 0,
      prop: { swirlPhase: time * 3.5, chestGlow: gptGlow },
      smear: gptSmear,
      glow: chainPower * 0.45
    };
    var grokState = {
      x: grokX, y: grokY, scale: 1, facing: grokFacing,
      pose: grokPose, phase: time * 7.5,
      headTilt: frame >= 2532 ? -0.22 * smooth(seg(frame, 2532, 2540)) : 0,
      prop: { bolt: grokBolt, boltCharge: grokCharge, smirk: grokSmirk },
      smear: grokSmear,
      glow: chainPower * 0.35
    };
    var claudeState = {
      x: claudeX, y: claudeY, scale: 1, facing: claudeFacing,
      pose: claudePose, phase: time * 4.2,
      headTilt: claudeTilt,
      armL: claudeArmL,
      armR: claudeArmR,
      prop: { bubble: null },
      glow: claudeGlow
    };

    var qwenRig = C.getRigPoints('qwen', qwenState);
    var grokRig = C.getRigPoints('grok', grokState);
    var claudeRig = C.getRigPoints('claude', claudeState);

    // 11. Energy Beams, Hyun's Dojo Motion Smear Arcs & Collaborative Circuit Links
    // Kinetic smear arcs for high-speed teammates ascending bridge / vaulting / slamming!
    if (frame >= 2262 && frame <= 2281) {
      F.drawSmearArc(ctx, 330, 895, 485, 725, gemX, gemY - 60, 26, '#60A5FA', 0.55 * (1 - seg(frame, 2274, 2281)));
    }
    if (frame >= 2357 && frame <= 2375) {
      F.drawSmearArc(ctx, 660, 560, 1005, 440, gptX, gptY - 60, 30, '#10A37F', 0.55 * (1 - seg(frame, 2368, 2375)));
    }
    if (frame >= 2436 && frame <= 2448) {
      F.drawSmearArc(ctx, 515, 690, 410, 480, grokRig.handR.x, grokRig.handR.y, 28, '#93C5FD', 0.65 * (1 - seg(frame, 2443, 2448)));
    }

    // Claude's keystone hub glow
    if (frame >= 2168 && frame < 2530) {
      var hubA = easeOut(seg(frame, 2168, 2195)) * structureFade;
      drawClaudeKeystoneHub(ctx, claudeRig.chest.x, claudeRig.chest.y, hubA, chainPower, frame);
    }

    // Claude's warm orange guide beams connecting teammates directly from Claude's hands!
    if (frame >= 2174 && structureFade > 0.01) {
      var qLinkA = easeOut(seg(frame, 2174, 2192)) * structureFade;
      drawHarmonicArc(ctx, claudeRig.handL.x, claudeRig.handL.y, qwenRig.lanternPos.x, qwenRig.lanternPos.y, 34, '#E87A3C', qLinkA * (0.65 + chainPower * 0.35), 4 + chainPower * 2, frame);
    }
    if (frame >= 2278 && structureFade > 0.01) {
      var gLinkA = easeOut(seg(frame, 2278, 2295)) * structureFade;
      drawHarmonicArc(ctx, claudeRig.handL.x, claudeRig.handL.y, 740, 580, -18, '#E87A3C', gLinkA * (0.65 + chainPower * 0.35), 4 + chainPower * 2, frame + 20);
    }
    if (frame >= 2362 && structureFade > 0.01) {
      var cLinkA = easeOut(seg(frame, 2362, 2380)) * structureFade;
      drawHarmonicArc(ctx, claudeRig.handR.x, claudeRig.handR.y, 1215, 565, 22, '#E87A3C', cLinkA * (0.65 + chainPower * 0.35), 4 + chainPower * 2, frame + 40);
    }

    // LINK 4 SURGE: Grok slams white-blue lightning straight INTO Qwen's bridge -> surges through ENTIRE 4-part circuit!
    if (frame >= 2445 && frame < 2524 && chainPower > 0.02) {
      var inPull = boxCompress * 76;
      var topPull2 = boxCompress * 42;
      var bridgeNodeX = 540, bridgeNodeY = 725;
      var bridgeTopX = 670, bridgeTopY = 626;
      var wallMidX = 684 + inPull, wallMidY = 390;
      var wallTopX = 740 + inPull, wallTopY = 196 + topPull2;
      var archMidX = 960, archMidY = 154 + topPull2;
      var rightTopX = 1190 - inPull, rightTopY = 205 + topPull2;
      var rightMidX = 1234 - inPull, rightMidY = 390;
      var rightBotX = 1205 - inPull, rightBotY = 568;
      var claudeHubX = claudeRig.chest.x, claudeHubY = claudeRig.chest.y;

      // 1) Grok's blazing white-blue lightning bolt straight from Grok's hand INTO Qwen's purple bridge!
      F.drawLightning(ctx, grokRig.handR.x, grokRig.handR.y, bridgeNodeX, bridgeNodeY, frame * 11 + 5, {
        color: '#FFFFFF',
        glowColor: '#93C5FD',
        width: 7 * chainPower + 2,
        jaggedness: 24,
        branches: 3,
        alpha: chainPower
      });
      F.drawLightning(ctx, grokRig.handR.x, grokRig.handR.y, bridgeNodeX, bridgeNodeY, frame * 17 + 9, {
        color: '#E0F2FE',
        glowColor: '#60A5FA',
        width: 3.5 * chainPower + 1,
        jaggedness: 16,
        branches: 1,
        alpha: chainPower * 0.85
      });

      // 2) Power surges UP Qwen's purple bridge -> Gemini's blue tab wall -> ChatGPT's green arch -> Claude's orange keystone!
      F.drawEnergyBeam(ctx, [
        { x: bridgeNodeX, y: bridgeNodeY },
        { x: bridgeTopX, y: bridgeTopY },
        { x: wallMidX, y: wallMidY },
        { x: wallTopX, y: wallTopY }
      ], time * 3.5, { color: '#8B5CF6', coreColor: '#FFFFFF', width: 10 * chainPower + 2, alpha: chainPower });

      F.drawEnergyBeam(ctx, [
        { x: wallTopX, y: wallTopY },
        { x: archMidX, y: archMidY },
        { x: rightTopX, y: rightTopY },
        { x: rightMidX, y: rightMidY },
        { x: rightBotX, y: rightBotY }
      ], time * 3.8 + 0.4, { color: '#10A37F', coreColor: '#FFFFFF', width: 10 * chainPower + 2, alpha: chainPower });

      F.drawEnergyBeam(ctx, [
        { x: rightBotX, y: rightBotY },
        { x: claudeHubX, y: claudeHubY },
        { x: bridgeTopX, y: bridgeTopY }
      ], time * 3.2 + 0.8, { color: '#E87A3C', coreColor: '#FFF3E0', width: 9 * chainPower + 2, alpha: chainPower });

      // 3) 4 converging compression beams pressing the boxed-in red error inward from ALL 4 sides!
      if (frame >= 2456) {
        var cBeamA = easeOut(seg(frame, 2456, 2470)) * chainPower;
        F.drawEnergyBeam(ctx, [{ x: wallMidX, y: wallMidY }, { x: errorCenterX - 30, y: errorCenterY }], time * 4, { color: '#4285F4', coreColor: '#FFFFFF', width: 7 * cBeamA, alpha: cBeamA });
        F.drawEnergyBeam(ctx, [{ x: rightMidX, y: rightMidY }, { x: errorCenterX + 30, y: errorCenterY }], time * 4 + 0.3, { color: '#10A37F', coreColor: '#FFFFFF', width: 7 * cBeamA, alpha: cBeamA });
        F.drawEnergyBeam(ctx, [{ x: archMidX, y: archMidY }, { x: errorCenterX, y: errorCenterY - 24 }], time * 4 + 0.6, { color: '#93C5FD', coreColor: '#FFFFFF', width: 7 * cBeamA, alpha: cBeamA });
        F.drawEnergyBeam(ctx, [{ x: claudeHubX, y: claudeHubY }, { x: errorCenterX, y: errorCenterY + 26 }], time * 4 + 0.9, { color: '#E87A3C', coreColor: '#FFFFFF', width: 8 * cBeamA, alpha: cBeamA });
      }

      // Impact flash & sparks at bridge power-input node on f2445..2455
      if (frame >= 2445 && frame <= 2456) {
        F.drawImpactFlash(ctx, bridgeNodeX, bridgeNodeY, 92, 1 - seg(frame, 2445, 2456), '#FFFFFF');
        F.drawParticles(ctx, bridgeNodeX, bridgeNodeY, 16, seg(frame, 2445, 2462), {
          color: '#93C5FD', speed: 240, spread: Math.PI * 2, size: 5, gravity: 180, seed: 4445, shape: 'shard'
        });
      }
    }

    // 12. Draw ALL 5 CHARACTERS cleanly ON TOP of structures so every AI logo disc head is 100% readable!
    C.drawCharacter(ctx, 'qwen', qwenState);
    C.drawCharacter(ctx, 'gemini', gemState);
    C.drawCharacter(ctx, 'chatgpt', gptState);
    C.drawCharacter(ctx, 'grok', grokState);
    C.drawCharacter(ctx, 'claude', claudeState);

    ctx.restore();

    // 13. Crisp 2-frame Hyun's Dojo hit-stop flash when Grok slams lightning into the chain (f2445..2446)
    if (frame === 2445 || frame === 2446) {
      F.drawHitStopInvert(ctx, frame === 2445 ? 0.34 : 0.16, '#E0F2FE');
    }
  }

  // ---- Shot 6: ENDING (frames 2550..2699) ----
  function renderShot6(ctx, frame) {
    var D = window.TLP.desktop;
    var F = window.TLP.fx;
    var C = window.TLP.chars;
    var floorY = D.TASKBAR_Y || 1020;
    var time = frame / 30;

    // 1. INSTANT HARD CUT TO PURE BLACK SCREEN (#000000) at frame 2675!
    if (frame >= 2675) {
      ctx.fillStyle = '#000000';
      ctx.fillRect(0, 0, 1920, 1080);

      // Single crisp white blinking I-beam cursor ONCE at center (960, 540) on f2682..2692
      if (frame >= 2682 && frame <= 2692) {
        D.drawCursor(ctx, 960, 540, {
          style: 'ibeam',
          blinkOn: true,
          scale: 1.5,
          press: 0
        });
      }
      return;
    }

    // 2. Apply smooth warm camera (wide ensemble -> warm close-up on Claude & sneaking Grok)
    var cam = computeCamera(frame);
    ctx.save();
    F.applyCamera(ctx, cam);

    // Clean, 100% restored dark-mode desktop (ZERO corruption, ZERO red!)
    D.drawDesktopBg(ctx, { corruption: 0, dim: 0, gridAlpha: 0.045 });

    // Pristine desktop folder icons
    for (var i = 0; i < DESKTOP_ICONS.length; i++) {
      var di = DESKTOP_ICONS[i];
      D.drawFolderIcon(ctx, di.x, di.y, {
        scale: 0.92,
        highlight: 0,
        corrupt: 0,
        rotation: 0,
        color: '#e0a943',
        alpha: 0.95
      });
    }

    // "BEST AI WINS" window pops cheerfully back open at frame 2555 (exact Act 1 placement: x=650,y=64,w=620,h=170 -> center 960,149)!
    if (frame >= 2555) {
      var winPop = easeOutBack(seg(frame, 2555, 2573));
      drawWinCentered(ctx, 960, 149, {
        w: 620,
        h: 170,
        titleText: 'BEST AI WINS',
        accent: '#E87A3C',
        bg: '#252526',
        alpha: clamp(seg(frame, 2555, 2562), 0, 1),
        scale: winPop,
        rot: 0,
        shatter: 0,
        seed: 6001,
        bodyType: 'title',
        errorPulse: 0,
        corrupt: 0
      });
    }

    // Clean restored taskbar
    D.drawTaskbar(ctx, { corruption: 0, deletedProgress: 0, seed: 6000, time: time });

    // 3. Harmonious ensemble on taskbar (everyone looking warmly/respectfully toward Claude!)
    var claudeX = 1030;
    var claudeFacing = -1; // faces left toward teammates; speech bubble sits cleanly to Claude's upper-left!

    // Subtle cheerful ambient celebrate / idle sway
    var celebrateBeat = frame >= 2562 && frame < 2610;

    // Qwen (far left at x=450 so warm lantern stays >55px cleanly outside Ending close-up left edge — zero clipping!)
    C.drawCharacter(ctx, 'qwen', {
      x: 450, y: floorY, scale: 1, facing: 1,
      pose: celebrateBeat ? 'celebrate' : 'idle',
      phase: time * 3.8,
      headTilt: 0.06,
      prop: { lantern: true, lanternGlow: 0.8, lanternSwing: Math.sin(time * 2.6) * 0.14 }
    });

    // Gemini (mid-left, gentle orbiting twin sparkles)
    C.drawCharacter(ctx, 'gemini', {
      x: 670, y: floorY, scale: 1, facing: 1,
      pose: celebrateBeat ? 'celebrate' : 'idle',
      phase: time * 4.4 + 1.1,
      headTilt: 0.08,
      prop: { sparkles: true, sparkleOrbit: time * 2.2 }
    });

    // ChatGPT (right of Claude, warm subtle celebration, gentle emerald swirl)
    C.drawCharacter(ctx, 'chatgpt', {
      x: 1280, y: floorY, scale: 1, facing: -1,
      pose: celebrateBeat ? 'celebrate' : 'idle',
      phase: time * 4.0 + 0.5,
      headTilt: -0.06,
      prop: { swirlPhase: time * 2.0, chestGlow: 0.55 }
    });

    // 4. CLAUDE'S SPEECH BUBBLE ("..." -> CHECKMARK!) + Poke Jiggle Reaction
    var bubbleType = null;
    var bubbleScale = 0;
    var dotPhase = 0;
    var checkProgress = 0;
    var claudeTilt = 0.04;

    if (frame >= 2610 && frame <= 2629) {
      bubbleType = 'dots';
      bubbleScale = easeOutBack(seg(frame, 2610, 2620));
      dotPhase = (frame - 2610) * 0.35;
      claudeTilt = 0.05;
    } else if (frame >= 2630) {
      bubbleType = 'check';
      // Pop transition at f2630..2636
      var checkPop = easeOutBack(seg(frame, 2630, 2637));
      bubbleScale = lerp(0.86, 1.04, clamp(checkPop, 0, 1.15));
      checkProgress = easeOut(seg(frame, 2630, 2635));
      claudeTilt = 0.08;

      // Tiny comedic spring bounce on poke at f2668!
      if (frame >= 2668) {
        var pt = (frame - 2668) / 6;
        bubbleScale *= 1 + Math.sin(pt * Math.PI * 2.2) * 0.14 * Math.exp(-pt * 2.2);
        claudeTilt = lerp(0.08, -0.18, easeOut(seg(frame, 2668, 2673))); // deadpan tilt toward Grok!
      }
    }

    // Build Claude's state & query EXACT bubble center from characters.js getRigPoints!
    var claudeState6 = {
      x: claudeX,
      y: floorY,
      scale: 1,
      facing: claudeFacing,
      pose: 'idle',
      phase: time * 3.0,
      headTilt: claudeTilt,
      prop: {
        bubble: bubbleType,
        bubbleScale: bubbleScale,
        dotPhase: dotPhase,
        checkProgress: checkProgress
      },
      glow: 0.12
    };
    var claudeRig6 = C.drawCharacter(ctx, 'claude', claudeState6);
    var bubbleTarget = claudeRig6 && claudeRig6.bubblePos
      ? claudeRig6.bubblePos
      : getClaudeBubbleWorld(claudeX, floorY, claudeFacing);

    // 5. GROK: Relaxed cool -> sneaks quietly into close-up edge -> cheeky hop-poke on Claude's checkmark at f2668!
    var grokX = 830;
    var grokY = floorY;
    var grokPose = 'idle';
    var grokLean = 0;
    var grokTilt = 0.05;
    var grokSX = 1;
    var grokSY = 1;
    var grokArmR = null;

    if (frame < 2618) {
      grokX = 830;
      grokPose = 'idle';
      grokTilt = 0.06;
    } else if (frame < 2652) {
      // Stealthily tiptoes into left side of the close-up frame beside Claude!
      var sneakT = smooth(seg(frame, 2618, 2652));
      grokX = lerp(830, 896, sneakT);
      grokPose = 'sneak';
      grokLean = lerp(0.05, 0.14, sneakT);
      grokTilt = 0.12;
    } else {
      // Cheeky anticipation + mischievous tip-toe hop-reach + IK arm poke directly onto Claude's checkmark at EXACT frame 2668!
      var stepT = smooth(seg(frame, 2652, 2664));
      var hopT = easeOut(seg(frame, 2660, 2668));
      var settleHop = frame > 2668 ? seg(frame, 2668, 2674) * 6 : 0;
      grokX = lerp(896, 925, stepT);
      grokY = floorY - hopT * 38 + settleHop;
      grokPose = 'point';
      grokLean = lerp(0.12, -0.02, hopT);
      grokTilt = 0.10;
      grokSX = lerp(1.0, 0.95, hopT);
      grokSY = lerp(1.0, 1.06, hopT);

      // Right arm IK trajectory (50px max reach from shoulder ~(937, 882) -> checkmark center ~(986, 851)):
      // 2652..2661: coils slightly back in cheeky anticipation
      // 2661..2668: extends smoothly straight onto Claude's checkmark!
      // 2668..2674: holds cheeky contact with tiny spring recoil!
      var coilX = grokX + 18;
      var coilY = grokY - 120;
      var hitX = bubbleTarget.x - 2;
      var hitY = bubbleTarget.y + 1;

      if (frame < 2661) {
        var cT = smooth(seg(frame, 2652, 2661));
        grokArmR = {
          x: lerp(grokX + 26, coilX, cT),
          y: lerp(grokY - 98, coilY, cT),
          world: true
        };
      } else if (frame <= 2668) {
        var pokeT = easeOut(seg(frame, 2661, 2668));
        grokArmR = {
          x: lerp(coilX, hitX, pokeT),
          y: lerp(coilY, hitY, pokeT),
          world: true
        };
      } else {
        var recoil = Math.sin(seg(frame, 2668, 2674) * Math.PI) * 5;
        grokArmR = {
          x: hitX - recoil,
          y: hitY + recoil * 0.3,
          world: true
        };
      }
    }

    // Draw Grok ON TOP of Claude's bubble edge so the jet-black-with-silver-rim poking arm reads 100% crisply!
    var grokRig6 = C.drawCharacter(ctx, 'grok', {
      x: grokX,
      y: grokY,
      scale: 1,
      facing: 1,
      pose: grokPose,
      phase: time * 4.5,
      headTilt: grokTilt,
      squashX: grokSX,
      squashY: grokSY,
      lean: grokLean,
      armR: grokArmR,
      prop: { bolt: false, boltCharge: 0, smirk: true }
    });

    // Crisp comedic poke impact pop ring at EXACT fingertip contact point on f2668..2674!
    if (frame >= 2668 && frame <= 2674) {
      var popX = grokRig6 && grokRig6.handR ? grokRig6.handR.x : bubbleTarget.x;
      var popY = grokRig6 && grokRig6.handR ? grokRig6.handR.y : bubbleTarget.y;
      drawPokePop(ctx, popX, popY, seg(frame, 2668, 2674));
    }

    ctx.restore();
  }

  // ---- Main Act 3 Render Entry Point (frames 2100..2699) ----
  function renderAct3(ctx, frame) {
    if (frame < 2550) {
      renderShot5(ctx, frame);
    } else {
      renderShot6(ctx, frame);
    }
  }

  window.TLP.scenes.renderAct3 = renderAct3;
})();
