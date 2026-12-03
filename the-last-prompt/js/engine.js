/* ==========================================================================
 * The Last Prompt — Core Engine (js/engine.js)
 * 1920x1080 @ 30fps, 2700 frames (90s), strictly deterministic 2D Canvas.
 * ========================================================================== */
(function (global) {
  'use strict';

  const TLP = (global.TLP = global.TLP || {});

  TLP.WIDTH = 1920;
  TLP.HEIGHT = 1080;
  TLP.FPS = 30;
  TLP.TOTAL_FRAMES = 2700;
  TLP.scenes = TLP.scenes || {};

  // --------------------------------------------------------------------------
  // Deterministic Math & Easing (TLP.math)
  // --------------------------------------------------------------------------
  function clamp(v, a, b) {
    if (a > b) {
      const tmp = a;
      a = b;
      b = tmp;
    }
    return v < a ? a : v > b ? b : v;
  }

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }

  function invLerp(a, b, v) {
    if (b === a) return 0;
    return (v - a) / (b - a);
  }

  function remap(v, a, b, c, d) {
    return lerp(c, d, invLerp(a, b, v));
  }

  function segProgress(frame, start, end) {
    if (end === start) return frame >= end ? 1 : 0;
    return clamp((frame - start) / (end - start), 0, 1);
  }

  function smoothstep(edge0, edge1, x) {
    const t = clamp(invLerp(edge0, edge1, x), 0, 1);
    return t * t * (3 - 2 * t);
  }

  function easeInQuad(t) {
    t = clamp(t, 0, 1);
    return t * t;
  }

  function easeOutQuad(t) {
    t = clamp(t, 0, 1);
    return 1 - (1 - t) * (1 - t);
  }

  function easeInOutQuad(t) {
    t = clamp(t, 0, 1);
    return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
  }

  function easeInCubic(t) {
    t = clamp(t, 0, 1);
    return t * t * t;
  }

  function easeOutCubic(t) {
    t = clamp(t, 0, 1);
    const inv = 1 - t;
    return 1 - inv * inv * inv;
  }

  function easeInOutCubic(t) {
    t = clamp(t, 0, 1);
    return t < 0.5
      ? 4 * t * t * t
      : 1 - Math.pow(-2 * t + 2, 3) / 2;
  }

  function easeOutBack(t) {
    t = clamp(t, 0, 1);
    const c1 = 1.70158;
    const c3 = c1 + 1;
    const inv = t - 1;
    return 1 + c3 * inv * inv * inv + c1 * inv * inv;
  }

  function easeOutExpo(t) {
    t = clamp(t, 0, 1);
    return t === 1 ? 1 : 1 - Math.pow(2, -10 * t);
  }

  function easeOutBounce(t) {
    t = clamp(t, 0, 1);
    const n1 = 7.5625;
    const d1 = 2.75;
    if (t < 1 / d1) {
      return n1 * t * t;
    } else if (t < 2 / d1) {
      t -= 1.5 / d1;
      return n1 * t * t + 0.75;
    } else if (t < 2.5 / d1) {
      t -= 2.25 / d1;
      return n1 * t * t + 0.9375;
    } else {
      t -= 2.625 / d1;
      return n1 * t * t + 0.984375;
    }
  }

  function spring(t, damping, freq) {
    const d = damping === undefined ? 0.5 : damping;
    const f = freq === undefined ? 12 : freq;
    if (t <= 0) return 0;
    if (t >= 1) return 1;
    const decay = Math.exp(-8 * d * t);
    const raw = 1 - decay * Math.cos(f * t);
    // Smoothly blend the final 8% to exact 1.0 to eliminate pop at t=1
    if (t > 0.92) {
      const k = smoothstep(0.92, 1, t);
      return lerp(raw, 1, k);
    }
    return raw;
  }

  // Deterministic Mulberry32 hash returning [0, 1)
  function mulberry32Step(a) {
    let t = (a + 0x6D2B79F5) | 0;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }

  function seededRandom(seed) {
    const n = Number(seed) || 0;
    const hi = Math.floor(n) | 0;
    const lo = Math.floor((n - Math.floor(n)) * 65536) | 0;
    const mixed = (Math.imul(hi, 0x9E3779B1) ^ Math.imul(lo, 0x85EBCA6B)) | 0;
    return mulberry32Step(mixed);
  }

  function createRng(seed) {
    const n = Number(seed) || 0;
    const hi = Math.floor(n) | 0;
    const lo = Math.floor((n - Math.floor(n)) * 65536) | 0;
    let state = ((Math.imul(hi, 0x9E3779B1) ^ Math.imul(lo, 0x85EBCA6B)) + 0x6D2B79F5) | 0;
    return function next() {
      state = (state + 0x6D2B79F5) | 0;
      let t = state;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  TLP.math = {
    clamp,
    lerp,
    invLerp,
    remap,
    segProgress,
    smoothstep,
    easeInQuad,
    easeOutQuad,
    easeInOutQuad,
    easeInOutCubic,
    easeOutCubic,
    easeInCubic,
    easeOutBack,
    easeOutExpo,
    easeOutBounce,
    spring,
    seededRandom,
    createRng,
  };

  // --------------------------------------------------------------------------
  // 2D Camera & Hyun's Dojo VFX Helpers (TLP.fx)
  // --------------------------------------------------------------------------
  function applyCamera(ctx, cam) {
    if (!cam) return;
    const cx = cam.x === undefined ? TLP.WIDTH * 0.5 : cam.x;
    const cy = cam.y === undefined ? TLP.HEIGHT * 0.5 : cam.y;
    const zoom = cam.zoom === undefined ? 1 : Math.max(0.05, cam.zoom);
    const shakeX = cam.shakeX || 0;
    const shakeY = cam.shakeY || 0;
    const rot = cam.rot || 0;

    ctx.translate(TLP.WIDTH * 0.5 + shakeX, TLP.HEIGHT * 0.5 + shakeY);
    if (rot !== 0) {
      ctx.rotate(rot);
    }
    if (zoom !== 1) {
      ctx.scale(zoom, zoom);
    }
    ctx.translate(-cx, -cy);
  }

  function drawImpactFlash(ctx, x, y, radius, alpha, color) {
    const a = clamp(alpha === undefined ? 1 : alpha, 0, 1);
    const r = radius === undefined ? 80 : radius;
    if (a <= 0.001 || r <= 0.5) return;
    const col = color || '#ffffff';

    ctx.save();
    ctx.translate(x, y);

    // 1. Soft radial burst halo
    ctx.globalAlpha = a * 0.45;
    const grad = ctx.createRadialGradient(0, 0, r * 0.05, 0, 0, r * 1.35);
    grad.addColorStop(0, col);
    grad.addColorStop(0.5, col);
    grad.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(0, 0, r * 1.35, 0, Math.PI * 2);
    ctx.fill();

    // 2. Crisp Hyun's Dojo spiky starburst
    const seed = Math.round(x * 13 + y * 31 + r * 7);
    const rng = createRng(seed);
    const spikes = 14;
    const rotOffset = rng() * Math.PI * 2;

    ctx.globalAlpha = a;
    ctx.fillStyle = col;
    ctx.beginPath();
    for (let i = 0; i < spikes * 2; i++) {
      const ang = rotOffset + (i * Math.PI) / spikes;
      let dist;
      if (i % 2 === 0) {
        const major = (i / 2) % 3 === 0 ? 1.18 : 0.82;
        dist = r * (major + (rng() - 0.5) * 0.34);
      } else {
        dist = r * (0.2 + rng() * 0.14);
      }
      const px = Math.cos(ang) * dist;
      const py = Math.sin(ang) * dist;
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }
    ctx.closePath();
    ctx.fill();

    // 3. Bright inner core flash
    ctx.fillStyle = '#ffffff';
    ctx.globalAlpha = a;
    ctx.beginPath();
    ctx.arc(0, 0, r * 0.24, 0, Math.PI * 2);
    ctx.fill();

    // 4. Crisp outer shockwave ring + secondary hairline ring
    ctx.strokeStyle = col;
    ctx.lineWidth = Math.max(2, r * 0.055);
    ctx.globalAlpha = a * 0.85;
    ctx.beginPath();
    ctx.arc(0, 0, r * 0.72, 0, Math.PI * 2);
    ctx.stroke();

    ctx.strokeStyle = '#ffffff';
    ctx.lineWidth = Math.max(1.2, r * 0.022);
    ctx.globalAlpha = a * 0.65;
    ctx.beginPath();
    ctx.arc(0, 0, r * 1.05, 0, Math.PI * 2);
    ctx.stroke();

    ctx.restore();
  }

  function drawHitStopInvert(ctx, alpha, color) {
    const a = clamp(alpha === undefined ? 0.5 : alpha, 0, 1);
    if (a <= 0.001) return;
    const col = color || '#ffffff';

    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.globalAlpha = a;
    ctx.fillStyle = col;
    ctx.fillRect(0, 0, TLP.WIDTH, TLP.HEIGHT);

    // Subtle sharp center flash vignette for punch
    if (a > 0.25) {
      ctx.globalAlpha = a * 0.35;
      ctx.strokeStyle = '#ffffff';
      ctx.lineWidth = 18;
      ctx.strokeRect(9, 9, TLP.WIDTH - 18, TLP.HEIGHT - 18);
    }
    ctx.restore();
  }

  function drawSmearArc(ctx, x1, y1, cx, cy, x2, y2, width, color, alpha) {
    const a = clamp(alpha === undefined ? 0.85 : alpha, 0, 1);
    const w = width === undefined ? 28 : width;
    if (a <= 0.001 || w <= 0.5) return;
    const col = color || '#ffffff';

    const steps = 18;
    const leftPts = [];
    const rightPts = [];
    const centerPts = [];

    for (let i = 0; i <= steps; i++) {
      const t = i / steps;
      const inv = 1 - t;
      const px = inv * inv * x1 + 2 * inv * t * cx + t * t * x2;
      const py = inv * inv * y1 + 2 * inv * t * cy + t * t * y2;

      // Tangent derivative
      let tx = 2 * inv * (cx - x1) + 2 * t * (x2 - cx);
      let ty = 2 * inv * (cy - y1) + 2 * t * (y2 - cy);
      const len = Math.hypot(tx, ty) || 1;
      tx /= len;
      ty /= len;

      const nx = -ty;
      const ny = tx;

      // Taper profile: sharp point at tail, wide near leading 72%, crisp taper at tip
      const profile = Math.sin(Math.pow(t, 0.72) * Math.PI);
      const halfW = w * 0.5 * profile;

      centerPts.push({ x: px, y: py });
      leftPts.push({ x: px + nx * halfW, y: py + ny * halfW });
      rightPts.push({ x: px - nx * halfW, y: py - ny * halfW });
    }

    ctx.save();
    ctx.globalAlpha = a;

    const grad = ctx.createLinearGradient(x1, y1, x2, y2);
    grad.addColorStop(0, 'rgba(255,255,255,0)');
    grad.addColorStop(0.28, col);
    grad.addColorStop(1, col);

    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.moveTo(leftPts[0].x, leftPts[0].y);
    for (let i = 1; i <= steps; i++) {
      ctx.lineTo(leftPts[i].x, leftPts[i].y);
    }
    for (let i = steps; i >= 0; i--) {
      ctx.lineTo(rightPts[i].x, rightPts[i].y);
    }
    ctx.closePath();
    ctx.fill();

    // Crisp bright leading edge filament
    ctx.strokeStyle = '#ffffff';
    ctx.lineCap = 'round';
    ctx.lineWidth = Math.max(1.5, w * 0.14);
    ctx.globalAlpha = a * 0.75;
    ctx.beginPath();
    const startIdx = Math.floor(steps * 0.35);
    ctx.moveTo(centerPts[startIdx].x, centerPts[startIdx].y);
    for (let i = startIdx + 1; i <= steps; i++) {
      ctx.lineTo(centerPts[i].x, centerPts[i].y);
    }
    ctx.stroke();

    ctx.restore();
  }

  function drawSpeedLines(ctx, cx, cy, intensity, seed, color) {
    const inten = clamp(intensity === undefined ? 0.6 : intensity, 0, 1);
    if (inten <= 0.005) return;
    const col = color || 'rgba(255,255,255,0.22)';
    const rng = createRng((seed === undefined ? 1 : seed) * 199 + 17);

    const lineCount = Math.round(lerp(18, 68, inten));
    const maxDist = Math.hypot(TLP.WIDTH, TLP.HEIGHT) * 0.85;
    const minClear = lerp(420, 210, inten);

    ctx.save();
    ctx.translate(cx, cy);
    ctx.fillStyle = col;
    ctx.globalAlpha = clamp(inten * 1.15, 0, 1);

    for (let i = 0; i < lineCount; i++) {
      const baseAngle = (i / lineCount) * Math.PI * 2;
      const angle = baseAngle + (rng() - 0.5) * (Math.PI * 2 / lineCount) * 0.85;
      const innerR = minClear * (0.72 + rng() * 0.75);
      const outerR = maxDist * (0.95 + rng() * 0.25);
      const halfSpread = (0.002 + rng() * 0.0065) * (0.6 + inten * 0.7);

      const x0 = Math.cos(angle) * innerR;
      const y0 = Math.sin(angle) * innerR;
      const x1 = Math.cos(angle - halfSpread) * outerR;
      const y1 = Math.sin(angle - halfSpread) * outerR;
      const x2 = Math.cos(angle + halfSpread) * outerR;
      const y2 = Math.sin(angle + halfSpread) * outerR;

      ctx.beginPath();
      ctx.moveTo(x0, y0);
      ctx.lineTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.closePath();
      ctx.fill();
    }

    ctx.restore();
  }

  function drawParticles(ctx, x, y, count, t, opts) {
    const nt = clamp(t === undefined ? 0 : t, 0, 1);
    if (count <= 0 || nt >= 1) return;
    const o = opts || {};
    const color = o.color || '#ffffff';
    const speed = o.speed === undefined ? 280 : o.speed;
    const spread = o.spread === undefined ? Math.PI * 2 : o.spread;
    const baseAngle = o.angle === undefined ? -Math.PI * 0.5 : o.angle;
    const size = o.size === undefined ? 7 : o.size;
    const gravity = o.gravity === undefined ? 480 : o.gravity;
    const seed = o.seed === undefined ? 1 : o.seed;
    const shape = o.shape || 'circle';
    const baseAlpha = o.alpha === undefined ? 1 : o.alpha;

    const rng = createRng(seed * 97 + 13);
    const dragK = 1 - Math.exp(-2.8 * nt); // smooth decelerating burst
    const fade = (1 - easeInQuad(nt)) * baseAlpha;
    if (fade <= 0.002) return;

    ctx.save();
    ctx.fillStyle = color;

    for (let i = 0; i < count; i++) {
      const ang =
        spread >= Math.PI * 2 - 0.001
          ? rng() * Math.PI * 2
          : baseAngle + (rng() - 0.5) * spread;
      const spd = speed * (0.35 + rng() * 0.85);
      const sz = size * (0.55 + rng() * 0.85) * (1 - nt * 0.45);
      const spin = (rng() - 0.5) * 14;
      const initRot = rng() * Math.PI * 2;
      const pAlpha = fade * (0.65 + rng() * 0.35);

      const px = x + Math.cos(ang) * spd * dragK * 0.65;
      const py = y + Math.sin(ang) * spd * dragK * 0.65 + 0.5 * gravity * nt * nt;

      ctx.save();
      ctx.globalAlpha = clamp(pAlpha, 0, 1);
      ctx.translate(px, py);

      if (shape === 'square') {
        ctx.rotate(initRot + spin * nt);
        ctx.fillRect(-sz * 0.5, -sz * 0.5, sz, sz);
      } else if (shape === 'shard') {
        ctx.rotate(initRot + spin * nt);
        ctx.beginPath();
        ctx.moveTo(sz * 1.35, 0);
        ctx.lineTo(-sz * 0.35, sz * 0.55);
        ctx.lineTo(-sz * 0.9, -sz * 0.15);
        ctx.lineTo(-sz * 0.15, -sz * 0.65);
        ctx.closePath();
        ctx.fill();
      } else {
        ctx.beginPath();
        ctx.arc(0, 0, Math.max(0.8, sz * 0.5), 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }

    ctx.restore();
  }

  function buildBoltPoints(x1, y1, x2, y2, jaggedness, segments, rng) {
    const pts = [{ x: x1, y: y1 }];
    const dx = x2 - x1;
    const dy = y2 - y1;
    const dist = Math.hypot(dx, dy) || 1;
    const nx = -dy / dist;
    const ny = dx / dist;

    for (let i = 1; i < segments; i++) {
      const f = i / segments;
      const env = Math.sin(f * Math.PI); // pin endpoints cleanly
      const offset = (rng() - 0.5) * 2 * jaggedness * env;
      pts.push({
        x: x1 + dx * f + nx * offset,
        y: y1 + dy * f + ny * offset,
      });
    }
    pts.push({ x: x2, y: y2 });
    return pts;
  }

  function strokePolyline(ctx, pts) {
    if (pts.length < 2) return;
    ctx.beginPath();
    ctx.moveTo(pts[0].x, pts[0].y);
    for (let i = 1; i < pts.length; i++) {
      ctx.lineTo(pts[i].x, pts[i].y);
    }
    ctx.stroke();
  }

  function drawLightning(ctx, x1, y1, x2, y2, seed, opts) {
    const o = opts || {};
    const alpha = clamp(o.alpha === undefined ? 1 : o.alpha, 0, 1);
    if (alpha <= 0.001) return;
    const color = o.color || '#ffffff';
    const glowColor = o.glowColor || '#93c5fd';
    const width = o.width === undefined ? 4 : o.width;
    const jaggedness = o.jaggedness === undefined ? 28 : o.jaggedness;
    const branches = o.branches === undefined ? 2 : o.branches;

    const rng = createRng((seed === undefined ? 1 : seed) * 313 + 7);
    const dist = Math.hypot(x2 - x1, y2 - y1);
    const segments = clamp(Math.round(dist / 36), 5, 20);
    const mainPts = buildBoltPoints(x1, y1, x2, y2, jaggedness, segments, rng);

    // Deterministic side branches
    const branchList = [];
    const baseAngle = Math.atan2(y2 - y1, x2 - x1);
    for (let b = 0; b < branches; b++) {
      const idx = clamp(Math.floor(lerp(1, mainPts.length - 2, (b + 0.5) / Math.max(1, branches) + (rng() - 0.5) * 0.25)), 1, mainPts.length - 2);
      const startPt = mainPts[idx];
      const side = (b % 2 === 0 ? 1 : -1) * (rng() < 0.2 ? -1 : 1);
      const bAngle = baseAngle + side * (0.35 + rng() * 0.55);
      const bLen = dist * (0.18 + rng() * 0.24);
      const bx2 = startPt.x + Math.cos(bAngle) * bLen;
      const by2 = startPt.y + Math.sin(bAngle) * bLen;
      const bSegs = clamp(Math.round(bLen / 34), 3, 8);
      branchList.push(buildBoltPoints(startPt.x, startPt.y, bx2, by2, jaggedness * 0.55, bSegs, rng));
    }

    ctx.save();
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    // Pass 1: Wide outer electric glow
    ctx.strokeStyle = glowColor;
    ctx.globalAlpha = alpha * 0.28;
    ctx.lineWidth = width * 4.4;
    strokePolyline(ctx, mainPts);
    ctx.lineWidth = width * 2.6;
    for (let b = 0; b < branchList.length; b++) strokePolyline(ctx, branchList[b]);

    // Pass 2: Medium crisp electric aura
    ctx.strokeStyle = glowColor;
    ctx.globalAlpha = alpha * 0.65;
    ctx.lineWidth = width * 2.1;
    strokePolyline(ctx, mainPts);
    ctx.lineWidth = width * 1.2;
    for (let b = 0; b < branchList.length; b++) strokePolyline(ctx, branchList[b]);

    // Pass 3: Razor-hot inner core
    ctx.strokeStyle = color;
    ctx.globalAlpha = alpha;
    ctx.lineWidth = width;
    strokePolyline(ctx, mainPts);
    ctx.lineWidth = Math.max(1.2, width * 0.55);
    for (let b = 0; b < branchList.length; b++) strokePolyline(ctx, branchList[b]);

    ctx.restore();
  }

  function drawEnergyBeam(ctx, points, t, opts) {
    if (!points || points.length < 2) return;
    const o = opts || {};
    const alpha = clamp(o.alpha === undefined ? 1 : o.alpha, 0, 1);
    if (alpha <= 0.001) return;
    const color = o.color || '#60a5fa';
    const coreColor = o.coreColor || '#ffffff';
    const width = o.width === undefined ? 8 : o.width;
    const time = t === undefined ? 0 : t;
    const seedBase = o.seed === undefined ? 1 : o.seed;

    const pulse = 1 + 0.14 * Math.sin(time * 18);

    ctx.save();
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    // 1. Wide outer energy sheath
    ctx.strokeStyle = color;
    ctx.globalAlpha = alpha * 0.25;
    ctx.lineWidth = width * 3.4 * pulse;
    strokePolyline(ctx, points);

    // 2. Main electric ribbon
    ctx.strokeStyle = color;
    ctx.globalAlpha = alpha * 0.72;
    ctx.lineWidth = width * 1.45 * pulse;
    strokePolyline(ctx, points);

    // 3. Hot core
    ctx.strokeStyle = coreColor;
    ctx.globalAlpha = alpha * 0.95;
    ctx.lineWidth = Math.max(2, width * 0.55);
    strokePolyline(ctx, points);

    // 4. Crackling deterministic arcs & traveling energy pulses per segment
    const stepTick = Math.floor(time * 18);
    for (let i = 0; i < points.length - 1; i++) {
      const p1 = points[i];
      const p2 = points[i + 1];
      const dx = p2.x - p1.x;
      const dy = p2.y - p1.y;
      const segLen = Math.hypot(dx, dy);
      if (segLen < 2) continue;

      // Subtle crackling lightning filament hugging the beam
      drawLightning(ctx, p1.x, p1.y, p2.x, p2.y, seedBase * 53 + i * 19 + stepTick * 7, {
        color: coreColor,
        glowColor: color,
        width: Math.max(1.8, width * 0.34),
        jaggedness: clamp(width * 2.1, 10, 26),
        branches: 1,
        alpha: alpha * 0.85,
      });

      // Traveling bright energy orbs surging along the link
      const sparkCount = Math.max(1, Math.min(4, Math.floor(segLen / 110)));
      for (let s = 0; s < sparkCount; s++) {
        const u = ((time * 1.8 + s / sparkCount + i * 0.17) % 1 + 1) % 1;
        const sx = lerp(p1.x, p2.x, u);
        const sy = lerp(p1.y, p2.y, u);
        ctx.fillStyle = coreColor;
        ctx.globalAlpha = alpha * 0.9;
        ctx.beginPath();
        ctx.arc(sx, sy, width * 0.65, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    // 5. Glowing nexus flares at each waypoint
    for (let i = 0; i < points.length; i++) {
      const p = points[i];
      const flareR = width * 1.85 * pulse;
      const grad = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, flareR * 1.5);
      grad.addColorStop(0, coreColor);
      grad.addColorStop(0.45, color);
      grad.addColorStop(1, 'rgba(255,255,255,0)');
      ctx.globalAlpha = alpha * 0.85;
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(p.x, p.y, flareR * 1.5, 0, Math.PI * 2);
      ctx.fill();
    }

    ctx.restore();
  }

  TLP.fx = {
    applyCamera,
    drawImpactFlash,
    drawHitStopInvert,
    drawSmearArc,
    drawSpeedLines,
    drawParticles,
    drawLightning,
    drawEnergyBeam,
  };

  // --------------------------------------------------------------------------
  // Fallback Placeholder & Frame Dispatcher (window.renderFrame)
  // --------------------------------------------------------------------------
  function drawFallbackScene(ctx, frame) {
    ctx.save();
    ctx.fillStyle = '#1e1e1e';
    ctx.fillRect(0, 0, TLP.WIDTH, TLP.HEIGHT);

    // Subtle progress bar so unloaded acts still give clean deterministic feedback
    const barW = 420;
    const barH = 8;
    const bx = (TLP.WIDTH - barW) * 0.5;
    const by = TLP.HEIGHT * 0.5 - barH * 0.5;
    ctx.fillStyle = '#2d2d32';
    ctx.fillRect(bx, by, barW, barH);
    ctx.fillStyle = '#60a5fa';
    ctx.fillRect(bx, by, barW * (frame / (TLP.TOTAL_FRAMES - 1)), barH);
    ctx.restore();
  }

  function renderFrame(frameIndex) {
    const f = clamp(Math.round(Number(frameIndex) || 0), 0, TLP.TOTAL_FRAMES - 1);
    const canvas = document.getElementById('stage');
    if (!canvas) return f;
    const ctx = canvas.getContext('2d');
    if (!ctx) return f;

    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.globalAlpha = 1;
    ctx.globalCompositeOperation = 'source-over';
    ctx.fillStyle = '#000000';
    ctx.fillRect(0, 0, TLP.WIDTH, TLP.HEIGHT);

    ctx.save();
    if (f < 900) {
      if (typeof TLP.scenes.renderAct1 === 'function') {
        TLP.scenes.renderAct1(ctx, f);
      } else {
        drawFallbackScene(ctx, f);
      }
    } else if (f < 2100) {
      if (typeof TLP.scenes.renderAct2 === 'function') {
        TLP.scenes.renderAct2(ctx, f);
      } else {
        drawFallbackScene(ctx, f);
      }
    } else {
      if (typeof TLP.scenes.renderAct3 === 'function') {
        TLP.scenes.renderAct3(ctx, f);
      } else {
        drawFallbackScene(ctx, f);
      }
    }
    ctx.restore();

    TLP.currentFrame = f;
    return f;
  }

  TLP.renderFrame = renderFrame;
  global.renderFrame = renderFrame;
})(window);
