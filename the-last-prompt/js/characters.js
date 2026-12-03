/*
 * The Last Prompt — Articulated 2D Stick-Figure Rig & AI Logo Renderer
 * Alan Becker "Animator vs. Animation" + Hyun's Dojo vector polish
 * Strictly deterministic (pure math, no nondeterministic RNG).
 * Exports: window.TLP.chars = { COLORS, solveIK2Bone, drawLogoHead, drawCharacter, getRigPoints }
 */
(function () {
  'use strict';

  const TLP = (window.TLP = window.TLP || {});

  const COLORS = {
    gemini: '#4285F4',
    claude: '#E87A3C',
    chatgpt: '#10A37F',
    qwen: '#8B5CF6',
    grok: '#0B0B0D',
    grokRim: '#D4D4DC'
  };

  const ACCENT_LIGHT = {
    gemini: '#93C5FD',
    claude: '#FDBA74',
    chatgpt: '#6EE7B7',
    qwen: '#C4B5FD',
    grok: '#E2E8F0'
  };

  // Base rig dimensions at scale = 1 (total standing height ~150px)
  const RIG = {
    thighLen: 33,
    shinLen: 33,
    torsoLen: 46,
    upperArmLen: 25,
    forearmLen: 25,
    headRadius: 24,
    neckOffset: 24, // shoulder to head center (head disc rests crisply atop neck)
    strokeWidth: 8.2,
    grokRimWidth: 12.8
  };

  function clamp(v, a, b) {
    return v < a ? a : v > b ? b : v;
  }

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }

  // Deterministic pseudo-random hash in [0, 1) for lightning jags & micro-flicker
  function hash1(n) {
    const x = Math.sin(n * 127.1 + 311.7) * 43758.5453123;
    return x - Math.floor(x);
  }

  /**
   * Exact analytical 2-bone inverse kinematics.
   * bendDir: +1 bends toward (-uy, +ux), -1 bends toward (+uy, -ux).
   * In screen coords (x right, y down) for a downward limb:
   *   bendDir = -facing bends knees forward; bendDir = +facing bends elbows naturally backward/downward.
   */
  function solveIK2Bone(rootX, rootY, targetX, targetY, len1, len2, bendDir) {
    let dx = targetX - rootX;
    let dy = targetY - rootY;
    let dist = Math.hypot(dx, dy);

    if (dist < 1e-4) {
      dx = 0;
      dy = 1;
      dist = 1;
    }

    const maxReach = (len1 + len2) * 0.999;
    const minReach = Math.max(Math.abs(len1 - len2) + 0.001, 1.5);
    const d = clamp(dist, minReach, maxReach);

    const ux = dx / dist;
    const uy = dy / dist;

    const endX = rootX + ux * d;
    const endY = rootY + uy * d;

    const cosA = clamp((len1 * len1 + d * d - len2 * len2) / (2 * len1 * d), -1, 1);
    const sinA = Math.sqrt(Math.max(0, 1 - cosA * cosA));
    const dir = bendDir >= 0 ? 1 : -1;

    const jointX = rootX + (ux * cosA - uy * sinA * dir) * len1;
    const jointY = rootY + (uy * cosA + ux * sinA * dir) * len1;

    return { jointX, jointY, endX, endY };
  }

  // ---------------------------------------------------------------------------
  // AI LOGO DISC HEADS — Crisp flat colored disc + unmistakable white emblem
  // ---------------------------------------------------------------------------

  function drawGeminiEmblem(ctx, r) {
    // Iconic 4-point concave curved diamond Gemini star
    const s = r * 0.72;
    const c = s * 0.14;
    ctx.fillStyle = '#FFFFFF';
    ctx.beginPath();
    ctx.moveTo(0, -s);
    ctx.quadraticCurveTo(c, -c, s, 0);
    ctx.quadraticCurveTo(c, c, 0, s);
    ctx.quadraticCurveTo(-c, c, -s, 0);
    ctx.quadraticCurveTo(-c, -c, 0, -s);
    ctx.closePath();
    ctx.fill();
  }

  // Deterministic organic 11-ray Claude sunburst specification (angleDeg, lengthRatio, widthRatio)
  const CLAUDE_RAYS = [
    { a: -92, l: 0.70, w: 0.145 },
    { a: -58, l: 0.62, w: 0.135 },
    { a: -26, l: 0.72, w: 0.145 },
    { a: 6, l: 0.58, w: 0.130 },
    { a: 38, l: 0.69, w: 0.145 },
    { a: 72, l: 0.64, w: 0.135 },
    { a: 105, l: 0.71, w: 0.145 },
    { a: 138, l: 0.59, w: 0.132 },
    { a: 170, l: 0.68, w: 0.145 },
    { a: 204, l: 0.63, w: 0.135 },
    { a: 237, l: 0.71, w: 0.145 }
  ];

  function drawClaudeEmblem(ctx, r) {
    // Iconic Claude asymmetrical-organic radiating sunburst
    ctx.strokeStyle = '#FFFFFF';
    ctx.fillStyle = '#FFFFFF';
    ctx.lineCap = 'round';

    for (let i = 0; i < CLAUDE_RAYS.length; i++) {
      const ray = CLAUDE_RAYS[i];
      const rad = (ray.a * Math.PI) / 180;
      const cos = Math.cos(rad);
      const sin = Math.sin(rad);
      const inner = r * 0.12;
      const outer = r * ray.l;

      ctx.lineWidth = Math.max(1.6, r * ray.w);
      ctx.beginPath();
      ctx.moveTo(cos * inner, sin * inner);
      ctx.lineTo(cos * outer, sin * outer);
      ctx.stroke();
    }

    // Solid white central hub connecting all rays cleanly
    ctx.beginPath();
    ctx.arc(0, 0, r * 0.19, 0, Math.PI * 2);
    ctx.fill();
  }

  function drawChatGPTEmblem(ctx, r) {
    // Exact geometric 6-petal interlocking OpenAI hexagonal blossom knot
    const h = 0.165 * r; // central hexagon apothem
    const halfSide = h / Math.sqrt(3);
    const x1 = 0.22 * r;
    const arcR = (h + Math.sqrt(3) * x1) / 3;
    const cy = -h - arcR;
    // Endpoint on adjacent -60deg rotated ray (exact tangent join)
    const p5x = 0.5 * x1 + 0.8660254 * -h;
    const p5y = -0.8660254 * x1 + 0.5 * -h;

    ctx.strokeStyle = '#FFFFFF';
    ctx.lineWidth = Math.max(1.5, r * 0.115);
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    for (let k = 0; k < 6; k++) {
      ctx.save();
      ctx.rotate((k * Math.PI) / 3);
      ctx.beginPath();
      ctx.moveTo(-halfSide, -h);
      ctx.lineTo(x1, -h);
      ctx.arc(x1, cy, arcR, Math.PI * 0.5, -Math.PI * (5 / 6), true);
      ctx.lineTo(p5x, p5y);
      ctx.stroke();
      ctx.restore();
    }
  }

  function drawQwenEmblem(ctx, r) {
    // Crisp geometric Qwen 6-blade hexagonal swirl / star emblem (sharp faceted silhouette)
    ctx.fillStyle = '#FFFFFF';
    ctx.strokeStyle = '#FFFFFF';
    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';

    const innerR = r * 0.24;
    const midR = r * 0.48;
    const outerR = r * 0.70;

    // 6 crisp geometric interlocking angular chevron blades forming a hexagonal star-swirl
    for (let k = 0; k < 6; k++) {
      ctx.save();
      ctx.rotate((k * Math.PI) / 3 - Math.PI / 6);
      ctx.beginPath();
      ctx.moveTo(innerR * 0.866, -innerR * 0.5);
      ctx.lineTo(outerR * 0.88, -outerR * 0.24);
      ctx.lineTo(outerR * 0.42, outerR * 0.26);
      ctx.lineTo(midR * 0.48, outerR * 0.04);
      ctx.lineTo(outerR * 0.54, -outerR * 0.14);
      ctx.lineTo(innerR * 0.62, -innerR * 0.26);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    }

    // Crisp central diamond-hexagon inner ring accent for extra crispness at all sizes
    ctx.lineWidth = Math.max(1.3, r * 0.075);
    ctx.beginPath();
    for (let k = 0; k < 6; k++) {
      const ang = (k * Math.PI) / 3 - Math.PI / 6;
      const vx = Math.cos(ang) * innerR;
      const vy = Math.sin(ang) * innerR;
      if (k === 0) ctx.moveTo(vx, vy);
      else ctx.lineTo(vx, vy);
    }
    ctx.closePath();
    ctx.stroke();
  }

  function drawGrokEmblem(ctx, r, smirk) {
    // Iconic xAI Grok slashed black-hole ring emblem
    ctx.save();
    if (smirk) {
      // Shift emblem slightly up-left so cheeky smirk sits cleanly on lower side without overlap
      ctx.translate(-r * 0.04, -r * 0.09);
      ctx.scale(0.92, 0.92);
    }

    const ringR = r * 0.41;
    const sw = Math.max(1.8, r * 0.135);

    // Main white crescent ring (open briefly at upper-right where the black-hole slash erupts)
    ctx.strokeStyle = '#FFFFFF';
    ctx.lineWidth = sw;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.arc(0, 0, ringR, -0.18 * Math.PI, 1.56 * Math.PI, false);
    ctx.stroke();

    // Dynamic tapered diagonal black-hole slash from lower-left through ring to upper-right
    ctx.fillStyle = '#FFFFFF';
    ctx.beginPath();
    ctx.moveTo(-r * 0.58, r * 0.54);
    ctx.quadraticCurveTo(-r * 0.06, r * 0.10, r * 0.64, -r * 0.58);
    ctx.quadraticCurveTo(r * 0.12, -r * 0.01, -r * 0.43, r * 0.63);
    ctx.closePath();
    ctx.fill();

    ctx.restore();

    // Cheeky smirk arc when enabled (Alan Becker / mischievous grin!)
    if (smirk) {
      ctx.save();
      // Subtle dark backing under smirk so it stays razor crisp near lower rim
      ctx.strokeStyle = COLORS.grok;
      ctx.lineWidth = Math.max(2.6, r * 0.19);
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(-r * 0.08, r * 0.60);
      ctx.quadraticCurveTo(r * 0.24, r * 0.66, r * 0.44, r * 0.45);
      ctx.stroke();

      // Crisp white cheeky grin arc
      ctx.strokeStyle = '#FFFFFF';
      ctx.lineWidth = Math.max(1.8, r * 0.115);
      ctx.beginPath();
      ctx.moveTo(-r * 0.08, r * 0.60);
      ctx.quadraticCurveTo(r * 0.24, r * 0.66, r * 0.44, r * 0.45);
      ctx.stroke();

      // Little upturned corner cheek tick
      ctx.lineWidth = Math.max(1.4, r * 0.085);
      ctx.beginPath();
      ctx.moveTo(r * 0.39, r * 0.41);
      ctx.lineTo(r * 0.49, r * 0.47);
      ctx.stroke();
      ctx.restore();
    }
  }

  /**
   * Draws an AI figure's flat colored logo disc head + crisp white official-style vector emblem.
   */
  function drawLogoHead(ctx, id, x, y, radius, opts) {
    const o = opts || {};
    const tilt = o.tilt || 0;
    const squashX = o.squashX !== undefined ? o.squashX : 1;
    const squashY = o.squashY !== undefined ? o.squashY : 1;
    const smirk = !!o.smirk;
    const glow = o.glow || 0;
    const alpha = o.alpha !== undefined ? o.alpha : 1;
    const facing = o.facing !== undefined ? (o.facing >= 0 ? 1 : -1) : 1;

    if (alpha <= 0.001 || radius <= 0.5) return;

    const charId = COLORS[id] ? id : 'gemini';
    const baseColor = COLORS[charId];

    ctx.save();
    ctx.globalAlpha *= alpha;
    ctx.translate(x, y);
    ctx.rotate(tilt);
    ctx.scale(squashX, squashY);

    // Optional outer aura glow
    if (glow > 0.01) {
      const glowR = radius * (1.55 + glow * 0.55);
      const grad = ctx.createRadialGradient(0, 0, radius * 0.75, 0, 0, glowR);
      const glowHex = charId === 'grok' ? '#93C5FD' : ACCENT_LIGHT[charId] || baseColor;
      grad.addColorStop(0, glowHex);
      grad.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.save();
      ctx.globalAlpha *= clamp(glow * 0.55, 0, 0.85);
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(0, 0, glowR, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    // Flat colored logo disc
    ctx.fillStyle = baseColor;
    ctx.beginPath();
    ctx.arc(0, 0, radius, 0, Math.PI * 2);
    ctx.fill();

    // Grok's mandatory crisp light-silver outer rim outline so jet-black pops on #1e1e1e
    if (charId === 'grok') {
      ctx.strokeStyle = COLORS.grokRim;
      ctx.lineWidth = Math.max(2.2, radius * 0.125); // ~3.0px at r=24
      ctx.beginPath();
      ctx.arc(0, 0, radius, 0, Math.PI * 2);
      ctx.stroke();
    }

    // Crisp white official-style emblem inside disc
    if (charId === 'gemini') {
      drawGeminiEmblem(ctx, radius);
    } else if (charId === 'claude') {
      drawClaudeEmblem(ctx, radius);
    } else if (charId === 'chatgpt') {
      drawChatGPTEmblem(ctx, radius);
    } else if (charId === 'qwen') {
      drawQwenEmblem(ctx, radius);
    } else if (charId === 'grok') {
      // Mirror smirk horizontally when Grok faces left so the grin faces forward!
      if (smirk && facing < 0) {
        ctx.save();
        ctx.scale(-1, 1);
        drawGrokEmblem(ctx, radius, true);
        ctx.restore();
      } else {
        drawGrokEmblem(ctx, radius, smirk);
      }
    }

    ctx.restore();
  }

  // ---------------------------------------------------------------------------
  // POSE LIBRARY — Expressive Alan Becker / Hyun's Dojo Kinematics
  // Coordinates in local character space (x forward along facing, y up-negative from feet at y=0)
  // ---------------------------------------------------------------------------

  function computeLocalPose(id, pose, phase) {
    const p = phase || 0;
    const breath = Math.sin(p * 2.4);

    // Default neutral standing hero pose (hip at y = -58, feet at y = 0)
    let hipX = 0;
    let hipY = -58 + breath * 1.4;
    let torsoAngle = 0.04; // radians, + leans forward along facing
    let spineArch = 3; // horizontal curvature offset for fluid spine
    let headExtraTilt = 0;

    // Feet in local coords (x forward, y from ground 0)
    let footLX = -15;
    let footLY = 0;
    let footRX = 16;
    let footRY = 0;

    // Hands relative to shoulder in local coords (x forward, y down)
    let handLX = -14;
    let handLY = 30 + breath * 1.2;
    let handRX = 18;
    let handRY = 28 - breath * 1.2;

    // Optional explicit IK bend hints (null = automatic anatomic bend)
    let kneeBendL = null;
    let kneeBendR = null;
    let elbowBendL = null;
    let elbowBendR = null;

    switch (pose) {
      case 'idle': {
        if (id === 'grok') {
          // Cocky bouncy swagger stance
          const bounce = Math.abs(Math.sin(p * 4.2));
          hipY = -56 - bounce * 3.2;
          torsoAngle = -0.05 + Math.sin(p * 2.1) * 0.04;
          footLX = -19;
          footRX = 19;
          handLX = -18;
          handLY = 26 + bounce * 2;
          handRX = 24;
          handRY = 18 - bounce * 3;
          headExtraTilt = Math.sin(p * 2.1) * 0.06;
        } else if (id === 'chatgpt') {
          // Confident upright chest-out stance
          hipY = -59 + breath * 1.3;
          torsoAngle = -0.03;
          spineArch = 5;
          footLX = -17;
          footRX = 18;
          handLX = -19;
          handLY = 24;
          handRX = 22;
          handRY = 22 + breath * 1.5;
        } else if (id === 'gemini') {
          // Energetic light-on-toes attentive bounce
          const bob = Math.sin(p * 5.0);
          hipY = -57 + bob * 2.4;
          torsoAngle = 0.07;
          footLX = -16;
          footRX = 17;
          handLX = -16;
          handLY = 20 - bob * 2;
          handRX = 23;
          handRY = 16 + bob * 2;
          headExtraTilt = Math.sin(p * 3.2) * 0.07;
        } else if (id === 'qwen') {
          // Calm poised zen/martial balance
          hipY = -58 + breath * 1.0;
          torsoAngle = 0.02;
          footLX = -16;
          footRX = 15;
          handLX = -12;
          handLY = 29;
          handRX = 26;
          handRY = 14 + breath * 1.4; // gently holding lantern forward
        } else {
          // Claude: serene, calm, grounded stillness
          hipY = -59 + breath * 1.0;
          torsoAngle = 0.01;
          spineArch = 2;
          footLX = -12;
          footRX = 13;
          handLX = -10;
          handLY = 35 + breath * 0.8;
          handRX = 11;
          handRY = 35 + breath * 0.8;
        }
        break;
      }

      case 'drop': {
        // Mid-air falling descent (arms swept up by air drag, legs trailing/staggered)
        const flutter = Math.sin(p * 9.0);
        hipY = -62;
        torsoAngle = 0.08 + flutter * 0.04;
        spineArch = -4;
        footLX = -14;
        footLY = -6 + flutter * 3;
        footRX = 12;
        footRY = -15 - flutter * 3;
        handLX = -26;
        handLY = -26 + flutter * 3;
        handRX = 25;
        handRY = -28 - flutter * 3;
        headExtraTilt = -0.06;
        break;
      }

      case 'land': {
        // Heroic Alan Becker squash crouch impact
        const settle = clamp(p, 0, 1);
        hipX = 2;
        hipY = lerp(-36, -46, settle);
        torsoAngle = lerp(0.42, 0.24, settle);
        spineArch = -5;
        footLX = -26;
        footLY = 0;
        footRX = 26;
        footRY = 0;
        handLX = -28;
        handLY = 26;
        handRX = 24;
        handRY = lerp(38, 30, settle); // front hand bracing near taskbar
        headExtraTilt = -0.14;
        break;
      }

      case 'walk': {
        const w = p * Math.PI * 2;
        const s = Math.sin(w);
        const c = Math.cos(w);
        hipY = -57 - Math.abs(c) * 3.5;
        torsoAngle = 0.14 + Math.abs(s) * 0.04;
        spineArch = 4;

        footRX = s * 26;
        footRY = Math.min(0, -c * 14);
        footLX = -s * 26;
        footLY = Math.min(0, c * 14);

        handRX = -s * 24 + 4;
        handRY = 28 - Math.abs(s) * 4;
        handLX = s * 24 - 2;
        handLY = 28 - Math.abs(s) * 4;
        break;
      }

      case 'run': {
        // Dynamic Alan Becker sprint: deep forward lean, high knees, pumping elbows
        const w = p * Math.PI * 2;
        const s = Math.sin(w);
        const c = Math.cos(w);
        hipX = 4;
        hipY = -51 - Math.abs(c) * 7.5;
        torsoAngle = 0.42 + Math.sin(w * 2) * 0.05;
        spineArch = 7;

        footRX = s * 38;
        footRY = Math.min(0, -c * 24) - 2;
        footLX = -s * 38;
        footLY = Math.min(0, c * 24) - 2;

        handRX = -s * 32 + 6;
        handRY = 16 - s * 10;
        handLX = s * 32 + 2;
        handLY = 16 + s * 10;
        headExtraTilt = -0.16;
        break;
      }

      case 'jump': {
        // Athletic mid-air leap (front knee tucked, back leg trailing)
        const arc = Math.sin(clamp(p, 0, 1) * Math.PI);
        hipY = -62;
        torsoAngle = 0.18;
        spineArch = 6;
        footRX = 22;
        footRY = -22 - arc * 8;
        footLX = -24;
        footLY = -6;
        handRX = 28;
        handRY = -22;
        handLX = -26;
        handLY = -12;
        headExtraTilt = -0.08;
        break;
      }

      case 'kick': {
        // Hyun's Dojo flying / sweeping power kick!
        const ext = Math.sin(clamp(p, 0, 1) * Math.PI * 0.5);
        hipX = -4;
        hipY = -55;
        torsoAngle = -0.44 * ext - 0.10;
        spineArch = -7;
        // Planted or tucked support leg
        footLX = -22;
        footLY = 0;
        // Extended high power kick leg
        footRX = lerp(18, 60, ext);
        footRY = lerp(-18, -56, ext);
        // Martial arts guard & counterbalance arms
        handLX = -30;
        handLY = 14;
        handRX = 18;
        handRY = 8;
        headExtraTilt = 0.18;
        break;
      }

      case 'punch': {
        // Explosive forward lunge punch with torso torque
        const ext = clamp(p, 0, 1);
        hipX = lerp(-6, 8, ext);
        hipY = -51;
        torsoAngle = lerp(-0.1, 0.36, ext);
        spineArch = 8;
        footLX = -32;
        footLY = 0;
        footRX = 28;
        footRY = 0;
        // Pulling back left fist for torque, driving right fist straight forward
        handLX = lerp(-12, -26, ext);
        handLY = 14;
        handRX = lerp(-6, 48, ext);
        handRY = lerp(12, 2, ext);
        headExtraTilt = -0.12;
        break;
      }

      case 'cast': {
        // Expressive energy projection / summoning pose
        const pulse = Math.sin(p * 6.0);
        hipY = -54;
        torsoAngle = 0.16;
        spineArch = 6;
        footLX = -24;
        footLY = 0;
        footRX = 24;
        footRY = 0;
        handLX = 26 + pulse * 3;
        handLY = -12 - pulse * 4;
        handRX = 42 - pulse * 2;
        handRY = -6 + pulse * 3;
        headExtraTilt = -0.06;
        break;
      }

      case 'block': {
        // Crisp defensive guard against incoming impacts
        const brace = Math.sin(p * 8.0) * 1.5;
        hipX = -6;
        hipY = -49;
        torsoAngle = -0.14;
        spineArch = -5;
        footLX = -28;
        footLY = 0;
        footRX = 22;
        footRY = 0;
        // Forearms crossed high in front of chest/head
        handLX = 22 + brace;
        handLY = -8;
        handRX = 28 + brace;
        handRY = 2;
        headExtraTilt = 0.08;
        break;
      }

      case 'hit': {
        // Visceral impact recoil
        const recoil = clamp(p, 0, 1);
        hipX = -10;
        hipY = -54;
        torsoAngle = -0.48 - recoil * 0.15;
        spineArch = -12;
        footLX = -18;
        footLY = 0;
        footRX = 18;
        footRY = -10;
        handLX = -34;
        handLY = -14;
        handRX = 30;
        handRY = -18;
        headExtraTilt = -0.35;
        break;
      }

      case 'knockback': {
        // Airborne tumbling knockback
        const flail = Math.sin(p * 10.0);
        hipX = 0;
        hipY = -62;
        torsoAngle = -0.78 + flail * 0.12;
        spineArch = -10;
        footLX = 18;
        footLY = -14 + flail * 6;
        footRX = 34;
        footRY = -28 - flail * 6;
        handLX = -28;
        handLY = -22 - flail * 5;
        handRX = 22;
        handRY = -30 + flail * 5;
        headExtraTilt = -0.25;
        break;
      }

      case 'crouch': {
        // Low coiled ambush / exhausted ready crouch
        hipY = -36 + breath * 1.2;
        torsoAngle = 0.34;
        spineArch = -4;
        footLX = -22;
        footLY = 0;
        footRX = 22;
        footRY = 0;
        handLX = -16;
        handLY = 26;
        handRX = 24;
        handRY = 24;
        headExtraTilt = -0.16;
        break;
      }

      case 'drag': {
        // Heavy pulling/dragging UI windows or folders
        const tug = Math.sin(p * 5.0);
        hipX = -8;
        hipY = -48;
        torsoAngle = -0.26 + tug * 0.06;
        spineArch = -6;
        footLX = -28;
        footLY = 0;
        footRX = 26;
        footRY = 0;
        handLX = 36 + tug * 4;
        handLY = 6;
        handRX = 44 + tug * 4;
        handRY = 12;
        headExtraTilt = 0.12;
        break;
      }

      case 'watch': {
        // Calm, attentive observer (Claude watching the chaos)
        hipY = -59 + breath * 0.9;
        torsoAngle = -0.02;
        spineArch = 2;
        footLX = -13;
        footLY = 0;
        footRX = 13;
        footRY = 0;
        handLX = -11;
        handLY = 34;
        handRX = 12;
        handRY = 16; // slightly contemplative poised hand
        headExtraTilt = 0.08 + Math.sin(p * 1.4) * 0.06;
        break;
      }

      case 'point': {
        // Decisive directing / inviting gesture
        hipY = -57 + breath * 1.0;
        torsoAngle = 0.12;
        spineArch = 5;
        footLX = -18;
        footLY = 0;
        footRX = 20;
        footRY = 0;
        handLX = -16;
        handLY = 26;
        handRX = 46;
        handRY = -8 + Math.sin(p * 3.0) * 2;
        headExtraTilt = -0.04;
        break;
      }

      case 'poke': {
        // Cheeky forward lean poke (Grok poking Claude's checkmark!)
        const thrust = Math.sin(clamp(p, 0, 1) * Math.PI * 0.5);
        hipX = 6;
        hipY = -56;
        torsoAngle = 0.30;
        spineArch = 7;
        footLX = -28;
        footLY = -4;
        footRX = 20;
        footRY = 0;
        handLX = -24;
        handLY = 20;
        handRX = lerp(24, 49, thrust);
        handRY = lerp(-6, -12, thrust);
        headExtraTilt = -0.10;
        break;
      }

      case 'celebrate': {
        // Joyful buoyant celebration!
        const hop = Math.abs(Math.sin(p * 5.2));
        hipY = -58 - hop * 8;
        torsoAngle = -0.05;
        spineArch = 6;
        footLX = -18;
        footLY = -hop * 5;
        footRX = 18;
        footRY = -hop * 5;
        handLX = -28;
        handLY = -28 - hop * 6;
        handRX = 28;
        handRY = -30 - hop * 6;
        headExtraTilt = Math.sin(p * 5.2) * 0.08;
        break;
      }

      case 'brace': {
        // Planted wide stance bracing against shockwaves / corruption
        const tremor = Math.sin(p * 16.0) * 1.5;
        hipX = -4 + tremor;
        hipY = -46;
        torsoAngle = 0.24;
        spineArch = -4;
        footLX = -30;
        footLY = 0;
        footRX = 28;
        footRY = 0;
        handLX = -24;
        handLY = 22;
        handRX = 28;
        handRY = -14; // shielding face
        headExtraTilt = -0.12;
        break;
      }

      case 'channel': {
        // Synchronized circuit-linking power channeling!
        const surge = Math.sin(p * 7.0);
        hipY = -53 + surge * 1.5;
        torsoAngle = 0.08;
        spineArch = 7;
        footLX = -24;
        footLY = 0;
        footRX = 24;
        footRY = 0;
        handLX = -30;
        handLY = -12 + surge * 3;
        handRX = 36;
        handRY = -16 - surge * 3;
        headExtraTilt = -0.05;
        break;
      }

      case 'sneak': {
        // Mischievous cartoon tiptoe sneak (Grok sneaking behind Claude!)
        const w = p * Math.PI * 2;
        const s = Math.sin(w);
        const c = Math.cos(w);
        hipX = 4;
        hipY = -48 - Math.abs(c) * 3;
        torsoAngle = 0.36;
        spineArch = -7; // hunched sneaky curve
        footRX = s * 22 + 6;
        footRY = Math.min(0, -c * 14);
        footLX = -s * 22 - 4;
        footLY = Math.min(0, c * 14);
        // Sly bent elbows tucked near chest
        handLX = 12;
        handLY = 16;
        handRX = 24 + s * 5;
        handRY = 10;
        headExtraTilt = -0.18;
        break;
      }

      case 'laugh': {
        // Playful laughing bounce
        const chuckle = Math.abs(Math.sin(p * 8.5));
        hipY = -57 - chuckle * 2.5;
        torsoAngle = -0.14 - chuckle * 0.06;
        spineArch = -5;
        footLX = -17;
        footLY = 0;
        footRX = 18;
        footRY = 0;
        handLX = -14;
        handLY = 24; // hand on hip
        handRX = 26;
        handRY = 4 - chuckle * 6;
        headExtraTilt = -0.18 - chuckle * 0.08;
        break;
      }

      case 'exhausted':
      case 'down': {
        // Slumped panting on knee / hands on knees after solo defeat
        const pant = Math.sin(p * 4.5);
        hipX = -2;
        hipY = -36 + pant * 2.0;
        torsoAngle = 0.56 + pant * 0.04;
        spineArch = -10;
        footLX = -22;
        footLY = 0;
        footRX = 20;
        footRY = 0;
        handLX = -8;
        handLY = 30;
        handRX = 18;
        handRY = 32;
        headExtraTilt = 0.24;
        break;
      }

      case 'skid':
      case 'slide': {
        // Dynamic braking skid across taskbar
        hipX = -10;
        hipY = -47;
        torsoAngle = -0.34;
        spineArch = -6;
        footLX = -18;
        footLY = 0;
        footRX = 32;
        footRY = 0;
        handLX = -28;
        handLY = 18;
        handRX = 26;
        handRY = 4;
        headExtraTilt = 0.16;
        break;
      }

      case 'flip': {
        // Mid-air agile somersault tuck
        const spin = p * Math.PI * 2;
        hipY = -64;
        torsoAngle = spin;
        spineArch = -8;
        footLX = -12;
        footLY = -22;
        footRX = 14;
        footRY = -28;
        handLX = -16;
        handLY = 12;
        handRX = 18;
        handRY = 8;
        break;
      }

      default:
        break;
    }

    return {
      hipX,
      hipY,
      torsoAngle,
      spineArch,
      headExtraTilt,
      footLX,
      footLY,
      footRX,
      footRY,
      handLX,
      handLY,
      handRX,
      handRY,
      kneeBendL,
      kneeBendR,
      elbowBendL,
      elbowBendR
    };
  }

  function resolveLimbOverride(override, anchorX, anchorY, scale, facing) {
    if (!override) return null;
    if (override.world || (override.x !== undefined && override.y !== undefined && override.dx === undefined)) {
      return { x: override.x, y: override.y };
    }
    const dx = override.dx || 0;
    const dy = override.dy || 0;
    const xMult = override.local ? facing : 1;
    return {
      x: anchorX + dx * xMult * scale,
      y: anchorY + dy * scale
    };
  }

  /**
   * Computes all articulated world-space rig joint & prop anchor positions for a character.
   */
  function getRigPoints(id, state) {
    const s = state || {};
    const charId = COLORS[id] ? id : 'gemini';
    const x = s.x !== undefined ? s.x : 960;
    const y = s.y !== undefined ? s.y : 1020;
    const scale = s.scale !== undefined ? s.scale : 1;
    const facing = s.facing !== undefined ? (s.facing >= 0 ? 1 : -1) : 1;
    const pose = s.pose || 'idle';
    const phase = s.phase || 0;
    const squashX = s.squashX !== undefined ? s.squashX : 1;
    const squashY = s.squashY !== undefined ? s.squashY : 1;
    const lean = s.lean || 0;
    const headTilt = s.headTilt || 0;

    const lp = computeLocalPose(charId, pose, phase);

    const sx = scale * squashX;
    const sy = scale * squashY;

    // Hip in world space
    const hipX = x + lp.hipX * facing * sx;
    const hipY = y + lp.hipY * sy;

    // Torso vector from hip to shoulder
    const totalTorsoAngle = lp.torsoAngle + lean;
    const torsoLen = RIG.torsoLen * sy;
    const sinT = Math.sin(totalTorsoAngle);
    const cosT = Math.cos(totalTorsoAngle);

    const shoulderX = hipX + sinT * torsoLen * facing * (squashX / squashY);
    const shoulderY = hipY - cosT * torsoLen;

    // Organic spine quadratic Bezier control point
    const spineMidX = (hipX + shoulderX) * 0.5;
    const spineMidY = (hipY + shoulderY) * 0.5;
    const spineCtrlX = spineMidX + cosT * lp.spineArch * facing * sx;
    const spineCtrlY = spineMidY + sinT * lp.spineArch * sy;

    // Chest point (~62% up the spine)
    const chestX = lerp(hipX, shoulderX, 0.62) + cosT * lp.spineArch * 0.45 * facing * sx;
    const chestY = lerp(hipY, shoulderY, 0.62) + sinT * lp.spineArch * 0.45 * sy;

    // Head disc center positioned cleanly above shoulders
    const neckLen = RIG.neckOffset * sy;
    const headX = shoulderX + sinT * neckLen * facing * 0.55;
    const headY = shoulderY - cosT * neckLen;
    const headRadius = RIG.headRadius * scale;
    const finalHeadTilt = (totalTorsoAngle * 0.35 + lp.headExtraTilt) * facing + headTilt;

    // Limb bone lengths (uniform scale so IK proportions stay clean under squash/stretch)
    const thighLen = RIG.thighLen * scale;
    const shinLen = RIG.shinLen * scale;
    const upperArmLen = RIG.upperArmLen * scale;
    const forearmLen = RIG.forearmLen * scale;

    // Leg IK targets (allow scene override via legL / legR)
    const legLTarget =
      resolveLimbOverride(s.legL, hipX, hipY, scale, facing) || {
        x: x + lp.footLX * facing * sx,
        y: y + lp.footLY * sy
      };
    const legRTarget =
      resolveLimbOverride(s.legR, hipX, hipY, scale, facing) || {
        x: x + lp.footRX * facing * sx,
        y: y + lp.footRY * sy
      };

    // Arm IK targets (allow scene override via armL / armR)
    const armLTarget =
      resolveLimbOverride(s.armL, shoulderX, shoulderY, scale, facing) || {
        x: shoulderX + lp.handLX * facing * sx,
        y: shoulderY + lp.handLY * sy
      };
    const armRTarget =
      resolveLimbOverride(s.armR, shoulderX, shoulderY, scale, facing) || {
        x: shoulderX + lp.handRX * facing * sx,
        y: shoulderY + lp.handRY * sy
      };

    // Solve 2-bone IK for all 4 limbs
    const kneeDirL = lp.kneeBendL !== null ? lp.kneeBendL * facing : -facing;
    const kneeDirR = lp.kneeBendR !== null ? lp.kneeBendR * facing : -facing;
    const elbowDirL = lp.elbowBendL !== null ? lp.elbowBendL * facing : facing;
    const elbowDirR = lp.elbowBendR !== null ? lp.elbowBendR * facing : facing;

    const legLIK = solveIK2Bone(hipX, hipY, legLTarget.x, legLTarget.y, thighLen, shinLen, kneeDirL);
    const legRIK = solveIK2Bone(hipX, hipY, legRTarget.x, legRTarget.y, thighLen, shinLen, kneeDirR);
    const armLIK = solveIK2Bone(
      shoulderX,
      shoulderY,
      armLTarget.x,
      armLTarget.y,
      upperArmLen,
      forearmLen,
      elbowDirL
    );
    const armRIK = solveIK2Bone(
      shoulderX,
      shoulderY,
      armRTarget.x,
      armRTarget.y,
      upperArmLen,
      forearmLen,
      elbowDirR
    );

    // Signature prop anchor points (world coords for easy scene FX attachment)
    const bubblePos = {
      x: headX + facing * 44 * scale,
      y: headY - 40 * scale
    };
    const lanternPos = {
      x: armRIK.endX + facing * 6 * scale,
      y: armRIK.endY + 18 * scale
    };

    let propAnchor = { x: armRIK.endX, y: armRIK.endY };
    if (charId === 'claude') propAnchor = bubblePos;
    else if (charId === 'qwen') propAnchor = lanternPos;
    else if (charId === 'chatgpt') propAnchor = { x: chestX, y: chestY };

    return {
      root: { x, y },
      hip: { x: hipX, y: hipY },
      chest: { x: chestX, y: chestY },
      shoulder: { x: shoulderX, y: shoulderY },
      spineCtrl: { x: spineCtrlX, y: spineCtrlY },
      head: { x: headX, y: headY, radius: headRadius, tilt: finalHeadTilt },
      kneeL: { x: legLIK.jointX, y: legLIK.jointY },
      footL: { x: legLIK.endX, y: legLIK.endY },
      kneeR: { x: legRIK.jointX, y: legRIK.jointY },
      footR: { x: legRIK.endX, y: legRIK.endY },
      elbowL: { x: armLIK.jointX, y: armLIK.jointY },
      handL: { x: armLIK.endX, y: armLIK.endY },
      elbowR: { x: armRIK.jointX, y: armRIK.jointY },
      handR: { x: armRIK.endX, y: armRIK.endY },
      bubblePos,
      lanternPos,
      propAnchor,
      facing,
      scale,
      squashX,
      squashY
    };
  }

  // ---------------------------------------------------------------------------
  // SMEAR TRAILS — Hyun's Dojo Tapered Motion Arcs
  // ---------------------------------------------------------------------------

  function drawSingleSmear(ctx, charId, rig, sm) {
    if (!sm) return;
    const smAlpha = sm.alpha !== undefined ? sm.alpha : 0.45;
    if (smAlpha <= 0.01) return;

    const color = charId === 'grok' ? COLORS.grokRim : ACCENT_LIGHT[charId] || COLORS[charId];
    const coreColor = charId === 'grok' ? '#FFFFFF' : COLORS[charId];
    const limb = sm.limb || 'armR';

    ctx.save();
    ctx.globalAlpha *= smAlpha;

    if (limb === 'body') {
      const dx = rig.hip.x - (sm.prevX !== undefined ? sm.prevX : rig.hip.x);
      const dy = rig.hip.y - (sm.prevY !== undefined ? sm.prevY : rig.hip.y);
      const dist = Math.hypot(dx, dy);
      if (dist > 2) {
        const grad = ctx.createLinearGradient(
          rig.hip.x - dx,
          rig.hip.y - dy,
          rig.hip.x,
          rig.hip.y
        );
        grad.addColorStop(0, 'rgba(255,255,255,0)');
        grad.addColorStop(1, color);

        ctx.strokeStyle = grad;
        ctx.lineCap = 'round';
        ctx.lineWidth = 34 * rig.scale;
        ctx.beginPath();
        ctx.moveTo(rig.hip.x - dx, rig.hip.y - dy);
        ctx.lineTo(rig.hip.x, rig.hip.y);
        ctx.stroke();

        // Crisp center speed streak
        ctx.strokeStyle = coreColor;
        ctx.globalAlpha *= 0.65;
        ctx.lineWidth = 10 * rig.scale;
        ctx.beginPath();
        ctx.moveTo(rig.shoulder.x - dx * 0.85, rig.shoulder.y - dy * 0.85);
        ctx.lineTo(rig.shoulder.x, rig.shoulder.y);
        ctx.stroke();
      }
      ctx.restore();
      return;
    }

    let pivot = rig.shoulder;
    let tip = rig.handR;
    if (limb === 'armL') {
      pivot = rig.shoulder;
      tip = rig.handL;
    } else if (limb === 'legR') {
      pivot = rig.hip;
      tip = rig.footR;
    } else if (limb === 'legL') {
      pivot = rig.hip;
      tip = rig.footL;
    }

    const prevX = sm.prevX !== undefined ? sm.prevX : tip.x;
    const prevY = sm.prevY !== undefined ? sm.prevY : tip.y;
    const moveDist = Math.hypot(tip.x - prevX, tip.y - prevY);
    if (moveDist < 3) {
      ctx.restore();
      return;
    }

    // Push arc midpoint outward from pivot for a sweeping Hyun's Dojo sickle smear
    const midX = (prevX + tip.x) * 0.5;
    const midY = (prevY + tip.y) * 0.5;
    const vx = midX - pivot.x;
    const vy = midY - pivot.y;
    const vLen = Math.hypot(vx, vy) || 1;
    const bulge = Math.min(moveDist * 0.25, 22 * rig.scale);
    const ctrlX = midX + (vx / vLen) * bulge;
    const ctrlY = midY + (vy / vLen) * bulge;

    // Inner trailing control point slightly closer to pivot for razor-sharp crescent taper
    const innerCtrlX = lerp(pivot.x, ctrlX, 0.55);
    const innerCtrlY = lerp(pivot.y, ctrlY, 0.55);

    const grad = ctx.createLinearGradient(prevX, prevY, tip.x, tip.y);
    grad.addColorStop(0, 'rgba(255,255,255,0)');
    grad.addColorStop(0.6, color);
    grad.addColorStop(1, '#FFFFFF');

    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.moveTo(prevX, prevY);
    ctx.quadraticCurveTo(ctrlX, ctrlY, tip.x, tip.y);
    ctx.quadraticCurveTo(innerCtrlX, innerCtrlY, prevX, prevY);
    ctx.closePath();
    ctx.fill();

    // Secondary crisp accent rim along the leading sweep
    ctx.strokeStyle = coreColor;
    ctx.lineWidth = Math.max(2, 4.2 * rig.scale);
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(lerp(prevX, ctrlX, 0.35), lerp(prevY, ctrlY, 0.35));
    ctx.quadraticCurveTo(ctrlX, ctrlY, tip.x, tip.y);
    ctx.stroke();

    ctx.restore();
  }

  // ---------------------------------------------------------------------------
  // CHARACTER PROPS — Signature Visual Identity Props
  // ---------------------------------------------------------------------------

  function drawMiniStar4(ctx, x, y, r, rot, color) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(rot);
    ctx.fillStyle = color;
    const c = r * 0.16;
    ctx.beginPath();
    ctx.moveTo(0, -r);
    ctx.quadraticCurveTo(c, -c, r, 0);
    ctx.quadraticCurveTo(c, c, 0, r);
    ctx.quadraticCurveTo(-c, c, -r, 0);
    ctx.quadraticCurveTo(-c, -c, 0, -r);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }

  function drawGeminiSparkles(ctx, rig, prop, phase) {
    const sp = prop.sparkles;
    if (sp === false || sp === 0) return;
    const intensity = typeof sp === 'number' ? sp : 0.9;
    const orbit = prop.sparkleOrbit !== undefined ? prop.sparkleOrbit : phase * 2.4;
    const sc = rig.scale;

    // Two orbiting light-blue/white Gemini sparkles around hands & head
    const s1Ang = orbit;
    const s2Ang = orbit + Math.PI * 1.05;

    const p1x = rig.handR.x + Math.cos(s1Ang) * 18 * sc;
    const p1y = rig.handR.y - 6 * sc + Math.sin(s1Ang) * 14 * sc;
    const p2x = rig.head.x + Math.cos(s2Ang) * 36 * sc;
    const p2y = rig.head.y - 8 * sc + Math.sin(s2Ang) * 20 * sc;

    const pulse1 = 0.85 + 0.25 * Math.sin(orbit * 2.1);
    const pulse2 = 0.85 + 0.25 * Math.cos(orbit * 2.5);

    const pts = [
      { x: p1x, y: p1y, r: 10.5 * sc * pulse1, rot: orbit * 0.3 },
      { x: p2x, y: p2y, r: 8.0 * sc * pulse2, rot: -orbit * 0.4 }
    ];

    ctx.save();
    for (let i = 0; i < pts.length; i++) {
      const pt = pts[i];
      // Soft ice-blue glow
      const g = ctx.createRadialGradient(pt.x, pt.y, 0, pt.x, pt.y, pt.r * 2.4);
      g.addColorStop(0, 'rgba(147,197,253,0.75)');
      g.addColorStop(1, 'rgba(66,133,244,0)');
      ctx.save();
      ctx.globalAlpha *= clamp(intensity, 0, 1.5);
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, pt.r * 2.4, 0, Math.PI * 2);
      ctx.fill();

      // Light-blue outer sparkle + crisp white core sparkle
      drawMiniStar4(ctx, pt.x, pt.y, pt.r * 1.15, pt.rot, '#93C5FD');
      drawMiniStar4(ctx, pt.x, pt.y, pt.r * 0.72, pt.rot, '#FFFFFF');
      ctx.restore();
    }
    ctx.restore();
  }

  function drawChatGPTChestSwirl(ctx, rig, prop, phase) {
    if (prop.chestGlow === false || prop.chestGlow === 0) return;
    const glow = prop.chestGlow !== undefined ? prop.chestGlow : 0.7;
    const swirlPhase = prop.swirlPhase !== undefined ? prop.swirlPhase : phase * 1.8;
    const sc = rig.scale;
    const cx = rig.chest.x;
    const cy = rig.chest.y;

    ctx.save();
    ctx.translate(cx, cy);

    // Subtle emerald glow behind chest
    const haloR = (14 + glow * 10) * sc;
    const grad = ctx.createRadialGradient(0, 0, 1, 0, 0, haloR);
    grad.addColorStop(0, 'rgba(110,231,183,0.9)');
    grad.addColorStop(0.45, 'rgba(16,163,127,0.45)');
    grad.addColorStop(1, 'rgba(16,163,127,0)');
    ctx.save();
    ctx.globalAlpha *= clamp(glow * 0.85, 0, 1);
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(0, 0, haloR, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    // Crisp miniature rotating emerald/white swirl emblem on chest
    ctx.rotate(swirlPhase);
    ctx.strokeStyle = '#FFFFFF';
    ctx.lineWidth = Math.max(1.3, 1.9 * sc);
    ctx.lineCap = 'round';
    ctx.globalAlpha *= clamp(0.65 + glow * 0.35, 0, 1);

    const sr = 6.8 * sc;
    for (let k = 0; k < 3; k++) {
      ctx.save();
      ctx.rotate((k * Math.PI * 2) / 3);
      ctx.beginPath();
      ctx.arc(sr * 0.35, 0, sr * 0.65, -0.35 * Math.PI, 0.55 * Math.PI);
      ctx.stroke();
      ctx.restore();
    }

    ctx.fillStyle = '#FFFFFF';
    ctx.beginPath();
    ctx.arc(0, 0, 2.0 * sc, 0, Math.PI * 2);
    ctx.fill();

    ctx.restore();
  }

  function drawQwenLantern(ctx, rig, prop, phase) {
    if (prop.lantern === false || prop.lantern === 0) return;
    const glow = prop.lanternGlow !== undefined ? prop.lanternGlow : 0.9;
    const swing = prop.lanternSwing !== undefined ? prop.lanternSwing : Math.sin(phase * 2.4) * 0.16;
    const sc = rig.scale;

    const anchorX = rig.handR.x + rig.facing * 4 * sc;
    const anchorY = rig.handR.y;

    ctx.save();
    ctx.translate(anchorX, anchorY);
    ctx.rotate(swing);

    // Subtle handle string/hook from hand to lantern cap
    ctx.strokeStyle = '#C4B5FD';
    ctx.lineWidth = Math.max(1.5, 2.2 * sc);
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(0, 10 * sc);
    ctx.stroke();

    const ly = 21 * sc;
    const lw = 11.5 * sc;
    const lh = 13.5 * sc;

    // Warm purple-gold ambient lantern glow
    if (glow > 0.01) {
      const gR = (30 + glow * 16) * sc;
      const g = ctx.createRadialGradient(0, ly, 2 * sc, 0, ly, gR);
      g.addColorStop(0, 'rgba(253,230,138,0.82)');
      g.addColorStop(0.35, 'rgba(245,158,11,0.38)');
      g.addColorStop(0.68, 'rgba(139,92,246,0.22)');
      g.addColorStop(1, 'rgba(139,92,246,0)');
      ctx.save();
      ctx.globalAlpha *= clamp(glow, 0, 1.4);
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(0, ly, gR, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    // Lantern glass/paper body (rounded hexagonal silhouette)
    const bodyGrad = ctx.createRadialGradient(0, ly, 1 * sc, 0, ly, lh * 1.15);
    bodyGrad.addColorStop(0, '#FFFBEB');
    bodyGrad.addColorStop(0.48, '#FCD34D');
    bodyGrad.addColorStop(1, '#A78BFA');
    ctx.fillStyle = bodyGrad;
    ctx.strokeStyle = '#8B5CF6';
    ctx.lineWidth = Math.max(1.5, 2.1 * sc);
    ctx.beginPath();
    ctx.moveTo(-lw * 0.65, ly - lh * 0.72);
    ctx.lineTo(lw * 0.65, ly - lh * 0.72);
    ctx.quadraticCurveTo(lw * 1.05, ly, lw * 0.62, ly + lh * 0.72);
    ctx.lineTo(-lw * 0.62, ly + lh * 0.72);
    ctx.quadraticCurveTo(-lw * 1.05, ly, -lw * 0.65, ly - lh * 0.72);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Inner rib accents
    ctx.strokeStyle = 'rgba(139,92,246,0.55)';
    ctx.lineWidth = Math.max(1, 1.2 * sc);
    ctx.beginPath();
    ctx.moveTo(0, ly - lh * 0.68);
    ctx.lineTo(0, ly + lh * 0.68);
    ctx.stroke();

    // Top & bottom royal purple lantern caps
    ctx.fillStyle = '#7C3AED';
    ctx.fillRect(-lw * 0.52, ly - lh * 0.88, lw * 1.04, 3.4 * sc);
    ctx.fillRect(-lw * 0.45, ly + lh * 0.68, lw * 0.90, 3.0 * sc);

    // Tiny golden tassel hanging below
    ctx.strokeStyle = '#F59E0B';
    ctx.lineWidth = Math.max(1.4, 2.0 * sc);
    ctx.beginPath();
    ctx.moveTo(0, ly + lh * 0.88);
    ctx.lineTo(0, ly + lh * 1.32);
    ctx.stroke();

    ctx.restore();
  }

  function drawGrokBolt(ctx, rig, prop, phase) {
    const boltOn = !!prop.bolt || (prop.boltCharge && prop.boltCharge > 0.02);
    if (!boltOn) return;

    const charge = prop.boltCharge !== undefined ? prop.boltCharge : 0.85;
    const sc = rig.scale;
    const hx = rig.handR.x;
    const hy = rig.handR.y;
    const glowCol = prop.boltColor || '#93C5FD';

    // Quantized frame tick so lightning crackles briskly at ~15Hz deterministically
    const tick = Math.floor(phase * 15);
    const len = (28 + charge * 26) * sc;
    const dirAng = (rig.facing > 0 ? -0.45 : Math.PI + 0.45) + (hash1(tick * 7.3) - 0.5) * 0.35;

    ctx.save();
    // Ice-blue electric aura at Grok's hand
    const auraR = (16 + charge * 18) * sc;
    const g = ctx.createRadialGradient(hx, hy, 1, hx, hy, auraR);
    g.addColorStop(0, 'rgba(255,255,255,0.95)');
    g.addColorStop(0.4, 'rgba(147,197,253,0.65)');
    g.addColorStop(1, 'rgba(147,197,253,0)');
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(hx, hy, auraR, 0, Math.PI * 2);
    ctx.fill();

    // Jagged multi-segment electric bolt crackling out of hand
    const segs = 5;
    const pts = [{ x: hx, y: hy }];
    for (let i = 1; i <= segs; i++) {
      const t = i / segs;
      const jitter = (hash1(tick * 19.1 + i * 31.7) - 0.5) * (18 + charge * 12) * sc;
      const perpX = -Math.sin(dirAng);
      const perpY = Math.cos(dirAng);
      pts.push({
        x: hx + Math.cos(dirAng) * len * t + perpX * jitter,
        y: hy + Math.sin(dirAng) * len * t + perpY * jitter
      });
    }

    // Outer ice-blue glow stroke
    ctx.save();
    ctx.strokeStyle = glowCol;
    ctx.lineWidth = (4.5 + charge * 3.5) * sc;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.globalAlpha *= 0.75;
    ctx.beginPath();
    ctx.moveTo(pts[0].x, pts[0].y);
    for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i].x, pts[i].y);
    ctx.stroke();
    ctx.restore();

    // Crisp pure-white inner lightning core
    ctx.strokeStyle = '#FFFFFF';
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.lineWidth = (2.0 + charge * 1.4) * sc;
    ctx.beginPath();
    ctx.moveTo(pts[0].x, pts[0].y);
    for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i].x, pts[i].y);
    ctx.stroke();

    // Secondary short static fork crackling near wrist
    if (charge > 0.35) {
      const forkAng = dirAng + (hash1(tick * 11.3) > 0.5 ? 1.15 : -1.15);
      const fLen = len * 0.45;
      const fx1 = pts[2].x + Math.cos(forkAng) * fLen * 0.5;
      const fy1 = pts[2].y + Math.sin(forkAng) * fLen * 0.5 + (hash1(tick * 5.9) - 0.5) * 8 * sc;
      const fx2 = pts[2].x + Math.cos(forkAng) * fLen;
      const fy2 = pts[2].y + Math.sin(forkAng) * fLen;

      ctx.strokeStyle = glowCol;
      ctx.lineWidth = 3.0 * sc;
      ctx.beginPath();
      ctx.moveTo(pts[2].x, pts[2].y);
      ctx.lineTo(fx1, fy1);
      ctx.lineTo(fx2, fy2);
      ctx.stroke();

      ctx.strokeStyle = '#FFFFFF';
      ctx.lineWidth = 1.4 * sc;
      ctx.stroke();
    }

    ctx.restore();
  }

  function drawRoundedRectPath(ctx, x, y, w, h, r) {
    const rr = Math.min(r, w * 0.5, h * 0.5);
    ctx.beginPath();
    ctx.moveTo(x + rr, y);
    ctx.lineTo(x + w - rr, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + rr);
    ctx.lineTo(x + w, y + h - rr);
    ctx.quadraticCurveTo(x + w, y + h, x + w - rr, y + h);
    ctx.lineTo(x + rr, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - rr);
    ctx.lineTo(x, y + rr);
    ctx.quadraticCurveTo(x, y, x + rr, y);
    ctx.closePath();
  }

  function drawClaudeBubble(ctx, rig, prop, phase) {
    const mode = prop.bubble;
    if (!mode) return;

    const bScale = prop.bubbleScale !== undefined ? prop.bubbleScale : 1;
    if (bScale <= 0.01) return;

    const sc = rig.scale * bScale;
    const bx = rig.bubblePos.x;
    const by = rig.bubblePos.y;
    const bw = 54 * sc;
    const bh = 34 * sc;
    const dir = rig.facing;

    ctx.save();
    ctx.translate(bx, by);

    // Subtle soft shadow behind speech bubble
    ctx.fillStyle = 'rgba(0,0,0,0.35)';
    drawRoundedRectPath(ctx, -bw * 0.5 + 2 * sc, -bh * 0.5 + 3 * sc, bw, bh, 12 * sc);
    ctx.fill();

    // Crisp speech bubble tail pointing toward Claude's head
    ctx.fillStyle = '#FFFFFF';
    ctx.strokeStyle = COLORS.claude;
    ctx.lineWidth = Math.max(1.8, 2.5 * sc);
    ctx.lineJoin = 'round';

    ctx.beginPath();
    ctx.moveTo(-dir * bw * 0.22, bh * 0.42);
    ctx.lineTo(-dir * bw * 0.46, bh * 0.74);
    ctx.lineTo(-dir * bw * 0.02, bh * 0.44);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Main crisp white rounded speech bubble pill with warm orange border
    drawRoundedRectPath(ctx, -bw * 0.5, -bh * 0.5, bw, bh, 12 * sc);
    ctx.fillStyle = '#FFFFFF';
    ctx.fill();
    ctx.stroke();

    // Cover tail seam cleanly inside bubble
    ctx.fillStyle = '#FFFFFF';
    ctx.beginPath();
    ctx.moveTo(-dir * bw * 0.24, bh * 0.34);
    ctx.lineTo(-dir * bw * 0.01, bh * 0.34);
    ctx.lineTo(-dir * bw * 0.04, bh * 0.49);
    ctx.lineTo(-dir * bw * 0.22, bh * 0.47);
    ctx.closePath();
    ctx.fill();

    if (mode === 'dots' || mode === '...') {
      const dotPhase = prop.dotPhase !== undefined ? prop.dotPhase : phase * 4.5;
      const dotR = 3.6 * sc;
      const spacing = 12.5 * sc;
      for (let i = 0; i < 3; i++) {
        const bounce = Math.max(0, Math.sin(dotPhase - i * 0.85));
        const dx = (i - 1) * spacing;
        const dy = -bounce * 4.2 * sc;
        ctx.fillStyle = i === 1 ? COLORS.claude : '#2D2D30';
        ctx.beginPath();
        ctx.arc(dx, dy, dotR, 0, Math.PI * 2);
        ctx.fill();
      }
    } else if (mode === 'check' || mode === 'checkmark') {
      const prog = clamp(prop.checkProgress !== undefined ? prop.checkProgress : 1, 0, 1);

      // Subtle orange accent halo ring inside bubble
      ctx.strokeStyle = 'rgba(232,122,60,0.28)';
      ctx.lineWidth = Math.max(1.4, 2.0 * sc);
      ctx.beginPath();
      ctx.arc(0, 0, 11.5 * sc, 0, Math.PI * 2 * prog);
      ctx.stroke();

      // Crisp emerald-green checkmark path animated via checkProgress (0..1)
      const p0 = { x: -10 * sc, y: 1 * sc };
      const p1 = { x: -3 * sc, y: 8 * sc };
      const p2 = { x: 11 * sc, y: -7.5 * sc };

      ctx.strokeStyle = '#10B981';
      ctx.lineWidth = Math.max(2.6, 4.2 * sc);
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      ctx.beginPath();
      ctx.moveTo(p0.x, p0.y);
      if (prog <= 0.4) {
        const t = prog / 0.4;
        ctx.lineTo(lerp(p0.x, p1.x, t), lerp(p0.y, p1.y, t));
      } else {
        const t = (prog - 0.4) / 0.6;
        ctx.lineTo(p1.x, p1.y);
        ctx.lineTo(lerp(p1.x, p2.x, t), lerp(p1.y, p2.y, t));
      }
      ctx.stroke();
    }

    ctx.restore();
  }

  // ---------------------------------------------------------------------------
  // BODY STROKE PASS — Seamless Vector Limbs & Spine
  // ---------------------------------------------------------------------------

  function strokeBodySkeleton(ctx, rig, color, lineWidth) {
    ctx.strokeStyle = color;
    ctx.lineWidth = lineWidth;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    // Back leg (L)
    ctx.beginPath();
    ctx.moveTo(rig.hip.x, rig.hip.y);
    ctx.lineTo(rig.kneeL.x, rig.kneeL.y);
    ctx.lineTo(rig.footL.x, rig.footL.y);
    ctx.stroke();

    // Front leg (R)
    ctx.beginPath();
    ctx.moveTo(rig.hip.x, rig.hip.y);
    ctx.lineTo(rig.kneeR.x, rig.kneeR.y);
    ctx.lineTo(rig.footR.x, rig.footR.y);
    ctx.stroke();

    // Back arm (L)
    ctx.beginPath();
    ctx.moveTo(rig.shoulder.x, rig.shoulder.y);
    ctx.lineTo(rig.elbowL.x, rig.elbowL.y);
    ctx.lineTo(rig.handL.x, rig.handL.y);
    ctx.stroke();

    // Curved organic spine from hip to shoulder
    ctx.beginPath();
    ctx.moveTo(rig.hip.x, rig.hip.y);
    ctx.quadraticCurveTo(rig.spineCtrl.x, rig.spineCtrl.y, rig.shoulder.x, rig.shoulder.y);
    ctx.stroke();

    // Front arm (R)
    ctx.beginPath();
    ctx.moveTo(rig.shoulder.x, rig.shoulder.y);
    ctx.lineTo(rig.elbowR.x, rig.elbowR.y);
    ctx.lineTo(rig.handR.x, rig.handR.y);
    ctx.stroke();
  }

  /**
   * Renders a full articulated stick-figure AI character.
   * Head logo disc is ALWAYS drawn last on top of body/smears so the AI emblem is never occluded.
   * Returns computed rig points for convenience.
   */
  function drawCharacter(ctx, id, state) {
    const s = state || {};
    const charId = COLORS[id] ? id : 'gemini';
    const alpha = s.alpha !== undefined ? s.alpha : 1;
    const scale = s.scale !== undefined ? s.scale : 1;
    const rig = getRigPoints(charId, s);

    if (alpha <= 0.001 || scale <= 0.001) return rig;

    const phase = s.phase || 0;
    const prop = s.prop || {};
    const glow = s.glow || 0;

    ctx.save();
    ctx.globalAlpha *= alpha;

    // 1. Optional smear trails underneath body & head
    if (s.smear) {
      if (Array.isArray(s.smear)) {
        for (let i = 0; i < s.smear.length; i++) {
          drawSingleSmear(ctx, charId, rig, s.smear[i]);
        }
      } else {
        drawSingleSmear(ctx, charId, rig, s.smear);
      }
    }

    // 2. Optional subtle outer body glow aura when powered up (e.g., Act 3 chain surge)
    const bodyWidth = RIG.strokeWidth * scale;
    if (glow > 0.05) {
      ctx.save();
      ctx.globalAlpha *= clamp(glow * 0.28, 0, 0.55);
      const auraColor = charId === 'grok' ? '#93C5FD' : ACCENT_LIGHT[charId] || COLORS[charId];
      strokeBodySkeleton(ctx, rig, auraColor, bodyWidth * (1.9 + glow * 0.4));
      ctx.restore();
    }

    // 3. Body + articulated 2-bone IK limbs
    if (charId === 'grok') {
      // Grok: seamless light-silver outer rim pass FIRST, then jet-black core pass on top!
      strokeBodySkeleton(ctx, rig, COLORS.grokRim, RIG.grokRimWidth * scale);
      strokeBodySkeleton(ctx, rig, COLORS.grok, bodyWidth);
    } else {
      strokeBodySkeleton(ctx, rig, COLORS[charId], bodyWidth);
    }

    // 4. Body & hand props
    if (charId === 'chatgpt') {
      drawChatGPTChestSwirl(ctx, rig, prop, phase);
    } else if (charId === 'qwen') {
      drawQwenLantern(ctx, rig, prop, phase);
    } else if (charId === 'gemini') {
      drawGeminiSparkles(ctx, rig, prop, phase);
    } else if (charId === 'grok') {
      drawGrokBolt(ctx, rig, prop, phase);
    }

    // 5. HEAD LOGO DISC — ALWAYS DRAWN LAST ON TOP OF BODY/SMEARS/LIMBS!
    const smirk = !!(prop.smirk || s.smirk);
    drawLogoHead(ctx, charId, rig.head.x, rig.head.y, rig.head.radius, {
      tilt: rig.head.tilt,
      squashX: rig.squashX,
      squashY: rig.squashY,
      smirk: charId === 'grok' ? smirk : false,
      glow: glow,
      alpha: 1,
      facing: rig.facing
    });

    // 6. Claude's floating speech bubble (always offset cleanly beside head, never occluding disc)
    if (charId === 'claude') {
      drawClaudeBubble(ctx, rig, prop, phase);
    }

    ctx.restore();
    return rig;
  }

  TLP.chars = {
    COLORS,
    solveIK2Bone,
    drawLogoHead,
    drawCharacter,
    getRigPoints
  };
})();
