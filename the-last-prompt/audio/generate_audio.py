#!/usr/bin/env python3
"""
Procedural soundtrack & frame-locked SFX generator for "The Last Prompt".
Generates a mastered 48kHz stereo 16-bit WAV file (exactly 90.000s = 4,320,000 samples).
Zero voices/speech, zero clipping (soft limiter + peak normalized to -1.5 dBFS).
"""

import math
import os
import sys
import wave
import numpy as np
from scipy import signal

# ---------------------------------------------------------------------------
# Constants & Timing
# ---------------------------------------------------------------------------
SR = 48000
FPS = 30
TOTAL_FRAMES = 2700
TOTAL_SAMPLES = int(round((TOTAL_FRAMES / FPS) * SR))  # 4,320,000 exact

# Frame-locked cue map (easily adjustable if act1/act2/act3 shift any beat)
BEATS = {
    # Shot 1: Setup (0..299)
    "cursor_tick_1": 15,
    "cursor_tick_2": 45,
    "desktop_boot": 60,
    "window_open": 75,
    "drop_grok": 120,
    "drop_chatgpt": 145,
    "drop_gemini": 170,
    "drop_qwen": 195,
    "drop_claude": 220,

    # Shot 2: Round 1 (300..899)
    "r1_start": 300,
    "grok_shatter": 355,
    "chatgpt_pop_start": 430,
    "chatgpt_pop_end": 508,
    "gemini_fan_start": 552,
    "gemini_fan_end": 628,
    "qwen_bridge_start": 668,
    "qwen_bridge_end": 748,
    "claude_strip_start": 790,
    "grok_buildup_start": 868,

    # Shot 3: Round 2 Fight (900..1499)
    "r2_start": 900,
    "grok_tower_hit": 955,
    "shield_deflect_1": 1095,
    "shield_deflect_2": 1125,
    "shield_deflect_3": 1150,
    "dojo_chaos_start": 1200,
    "dojo_final_clash": 1475,
    "pre_twist_silence": 1485,

    # Shot 4: The Twist (1500..2099)
    "error_slam": 1500,
    "tension_drums_start": 1520,
    "grok_bolt_fail": 1690,
    "chatgpt_wall_start": 1785,
    "chatgpt_wall_end": 1835,
    "gemini_close_start": 1896,
    "gemini_close_end": 1946,
    "qwen_lantern_raise": 2010,
    "qwen_crumble_start": 2045,
    "qwen_crumble_end": 2075,

    # Shot 5: The Win (2100..2549)
    "win_start": 2100,
    "claude_chord": 2110,
    "win_arp_start": 2170,
    "qwen_lock": 2190,
    "gemini_lock": 2280,
    "chatgpt_lock": 2360,
    "grok_surge_start": 2445,
    "grok_surge_end": 2519,
    "shrink_start": 2520,
    "pixel_pop": 2544,

    # Shot 6: Ending (2550..2699)
    "ending_chime": 2555,
    "ending_dots_start": 2615,
    "checkmark_ding": 2632,
    "grok_poke": 2668,
    "power_off": 2675,
    "final_cursor_tick": 2682,
}

RNG = np.random.default_rng(20260401)


def f2s(frame: float) -> int:
    return int(round((frame / FPS) * SR))


def midi_to_hz(midi_note: float) -> float:
    return 440.0 * (2.0 ** ((midi_note - 69.0) / 12.0))


# ---------------------------------------------------------------------------
# Filter & Mixing Utilities
# ---------------------------------------------------------------------------
def butter_filter(sig: np.ndarray, cutoff, btype="low", order=2) -> np.ndarray:
    if len(sig) < 16:
        return sig
    nyq = 0.5 * SR
    if isinstance(cutoff, (tuple, list)):
        wn = [max(1e-4, min(0.999, c / nyq)) for c in cutoff]
    else:
        wn = max(1e-4, min(0.999, cutoff / nyq))
    sos = signal.butter(order, wn, btype=btype, output="sos")
    return signal.sosfilt(sos, sig)


def env_adsr(n: int, a=0.005, d=0.05, s=0.7, r=0.05) -> np.ndarray:
    if n <= 0:
        return np.zeros(0, dtype=np.float64)
    na = min(n, max(1, int(a * SR)))
    nr = min(n - na, max(1, int(r * SR)))
    nd = min(n - na - nr, max(0, int(d * SR)))
    ns = max(0, n - na - nd - nr)
    parts = []
    if na > 0:
        parts.append(np.linspace(0.0, 1.0, na, endpoint=False))
    if nd > 0:
        parts.append(np.linspace(1.0, s, nd, endpoint=False))
    if ns > 0:
        parts.append(np.full(ns, s, dtype=np.float64))
    if nr > 0:
        start_r = s if (ns > 0 or nd > 0) else 1.0
        parts.append(np.linspace(start_r, 0.0, nr, endpoint=True))
    env = np.concatenate(parts) if parts else np.zeros(n)
    return env[:n]


def exp_decay(n: int, tau_s: float) -> np.ndarray:
    t = np.arange(n, dtype=np.float64) / SR
    return np.exp(-t / max(1e-5, tau_s))


def pan_gains(pan: float):
    # Constant-power pan: pan in [-1, 1]
    p = max(-1.0, min(1.0, pan))
    theta = (p + 1.0) * 0.25 * math.pi
    return math.cos(theta), math.sin(theta)


def mix_mono(bus_l: np.ndarray, bus_r: np.ndarray, start_sample: int,
             sig: np.ndarray, gain: float = 1.0, pan: float = 0.0):
    if len(sig) == 0 or start_sample >= TOTAL_SAMPLES:
        return
    src_start = 0
    dst_start = start_sample
    if dst_start < 0:
        src_start = -dst_start
        dst_start = 0
    avail = min(len(sig) - src_start, TOTAL_SAMPLES - dst_start)
    if avail <= 0:
        return
    gl, gr = pan_gains(pan)
    chunk = sig[src_start:src_start + avail]
    bus_l[dst_start:dst_start + avail] += chunk * (gain * gl)
    bus_r[dst_start:dst_start + avail] += chunk * (gain * gr)


def mix_stereo(bus_l: np.ndarray, bus_r: np.ndarray, start_sample: int,
               sig_l: np.ndarray, sig_r: np.ndarray, gain: float = 1.0):
    n = min(len(sig_l), len(sig_r))
    if n == 0 or start_sample >= TOTAL_SAMPLES:
        return
    src_start = 0
    dst_start = start_sample
    if dst_start < 0:
        src_start = -dst_start
        dst_start = 0
    avail = min(n - src_start, TOTAL_SAMPLES - dst_start)
    if avail <= 0:
        return
    bus_l[dst_start:dst_start + avail] += sig_l[src_start:src_start + avail] * gain
    bus_r[dst_start:dst_start + avail] += sig_r[src_start:src_start + avail] * gain


def add_stereo_room(bus_l: np.ndarray, bus_r: np.ndarray,
                    wet: float = 0.16, lp_hz: float = 5500.0):
    """Fast, lush multi-tap stereo reverb/delay using prime tap lengths."""
    taps_l = [(0.029, 0.34), (0.067, 0.24), (0.113, 0.17), (0.179, 0.11), (0.251, 0.07)]
    taps_r = [(0.037, 0.34), (0.073, 0.24), (0.127, 0.17), (0.193, 0.11), (0.269, 0.07)]
    rev_l = np.zeros_like(bus_l)
    rev_r = np.zeros_like(bus_r)
    for dt, g in taps_l:
        off = int(dt * SR)
        if off < len(bus_l):
            rev_l[off:] += bus_l[:-off] * g + bus_r[:-off] * (g * 0.35)
    for dt, g in taps_r:
        off = int(dt * SR)
        if off < len(bus_r):
            rev_r[off:] += bus_r[:-off] * g + bus_l[:-off] * (g * 0.35)
    rev_l = butter_filter(rev_l, lp_hz, "low", order=2)
    rev_r = butter_filter(rev_r, lp_hz, "low", order=2)
    return bus_l + rev_l * wet, bus_r + rev_r * wet


# ---------------------------------------------------------------------------
# Musical Oscillators & Synths
# ---------------------------------------------------------------------------
def synth_pulse(freq: float, dur: float, duty: float = 0.25,
                cutoff: float = 5800.0, vibrato_hz: float = 5.5,
                vibrato_cents: float = 0.0) -> np.ndarray:
    n = max(1, int(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    if vibrato_cents > 0:
        vib = 2.0 ** ((vibrato_cents * np.sin(2.0 * math.pi * vibrato_hz * t)) / 1200.0)
        phase = np.cumsum(freq * vib / SR) % 1.0
    else:
        phase = (freq * t) % 1.0
    wave_sig = np.where(phase < duty, 1.0, -1.0)
    # Warm anti-harshness filter
    wave_sig = butter_filter(wave_sig, cutoff, "low", order=2)
    return wave_sig


def synth_triangle(freq: float, dur: float) -> np.ndarray:
    n = max(1, int(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    phase = (freq * t) % 1.0
    tri = 4.0 * np.abs(phase - 0.5) - 1.0
    # Slight warm harmonic presence
    tri = np.tanh(tri * 1.25) / np.tanh(1.25)
    return tri


def synth_fm_bell(freq: float, dur: float, mod_ratio: float = 2.0,
                  mod_idx: float = 1.6, decay_tau: float = 0.35) -> np.ndarray:
    n = max(1, int(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    mod_env = np.exp(-t / (decay_tau * 0.45))
    carrier_env = np.exp(-t / decay_tau) * np.minimum(1.0, t / 0.004)
    mod = np.sin(2.0 * math.pi * freq * mod_ratio * t) * (mod_idx * mod_env)
    sig = np.sin(2.0 * math.pi * freq * t + mod) * carrier_env
    return sig


def synth_warm_pad_stereo(freqs, dur: float, a=0.35, r=0.65, cutoff=2400.0):
    n = max(1, int(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    out_l = np.zeros(n, dtype=np.float64)
    out_r = np.zeros(n, dtype=np.float64)
    detunes = [-10.0, -3.5, 3.5, 10.0]
    for f in freqs:
        for idx, cents in enumerate(detunes):
            df = f * (2.0 ** (cents / 1200.0))
            ph = (df * t + 0.13 * idx) % 1.0
            saw = 2.0 * ph - 1.0
            sine = np.sin(2.0 * math.pi * df * t)
            voice = 0.55 * saw + 0.45 * sine
            if idx % 2 == 0:
                out_l += voice
                out_r += voice * 0.45
            else:
                out_r += voice
                out_l += voice * 0.45
    norm = max(1.0, len(freqs) * len(detunes) * 0.55)
    out_l /= norm
    out_r /= norm
    out_l = butter_filter(out_l, cutoff, "low", order=2)
    out_r = butter_filter(out_r, cutoff, "low", order=2)
    env = env_adsr(n, a=a, d=0.1, s=0.92, r=r)
    return out_l * env, out_r * env


# ---------------------------------------------------------------------------
# Percussion Synths
# ---------------------------------------------------------------------------
def drum_kick(dur=0.19, f_hi=155.0, f_lo=44.0, click=0.35) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    freq = f_lo + (f_hi - f_lo) * np.exp(-t / 0.024)
    phase = 2.0 * math.pi * np.cumsum(freq) / SR
    body = np.sin(phase) * np.exp(-t / 0.075)
    transient = RNG.standard_normal(n) * np.exp(-t / 0.004)
    transient = butter_filter(transient, 2200.0, "low", order=2) * click
    sig = np.tanh((body + transient) * 1.4)
    return sig


def drum_snare(dur=0.16, tone_hz=195.0, snap=1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    freq = tone_hz * (0.75 + 0.55 * np.exp(-t / 0.015))
    tone = np.sin(2.0 * math.pi * np.cumsum(freq) / SR) * np.exp(-t / 0.045)
    noise = RNG.standard_normal(n) * np.exp(-t / 0.062)
    noise = butter_filter(noise, (1200.0, 9500.0), "band", order=2)
    return np.tanh((tone * 0.55 + noise * 0.85 * snap) * 1.2)


def drum_hihat(dur=0.055, open_hat=False) -> np.ndarray:
    d = 0.16 if open_hat else dur
    n = int(d * SR)
    t = np.arange(n, dtype=np.float64) / SR
    noise = RNG.standard_normal(n)
    # Metallic ring partials + bright highpass noise
    metal = (np.sin(2 * math.pi * 6230 * t) +
             np.sin(2 * math.pi * 8110 * t) +
             np.sin(2 * math.pi * 9740 * t)) * 0.12
    sig = butter_filter(noise + metal, 6800.0, "high", order=2)
    tau = 0.055 if open_hat else 0.016
    return sig * np.exp(-t / tau)


def drum_taiko(dur=0.72, f_hi=125.0, f_lo=50.0, rim=0.25) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    freq = f_lo + (f_hi - f_lo) * np.exp(-t / 0.042)
    phase = 2.0 * math.pi * np.cumsum(freq) / SR
    body = (np.sin(phase) + 0.35 * np.sin(2.0 * phase + 0.4) * np.exp(-t / 0.14)) * np.exp(-t / 0.24)
    slap = butter_filter(RNG.standard_normal(n), (300.0, 2600.0), "band", order=2) * np.exp(-t / 0.018) * rim
    return np.tanh((body * 1.1 + slap) * 1.25)


# ---------------------------------------------------------------------------
# Frame-Locked SFX Generators
# ---------------------------------------------------------------------------
def sfx_cursor_tick() -> np.ndarray:
    dur = 0.024
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    pip = np.sin(2.0 * math.pi * 2450.0 * t) * np.exp(-t / 0.0045)
    click = butter_filter(RNG.standard_normal(n), 3200.0, "high", order=2) * np.exp(-t / 0.002) * 0.3
    return (pip * 0.8 + click) * np.minimum(1.0, t / 0.001)


def sfx_mouse_click() -> np.ndarray:
    n = int(0.025 * SR)
    t = np.arange(n, dtype=np.float64) / SR
    c1 = butter_filter(RNG.standard_normal(n), (1800.0, 7500.0), "band", order=2) * np.exp(-t / 0.0028)
    c2 = np.sin(2.0 * math.pi * 1650.0 * t) * np.exp(-t / 0.004)
    return (c1 * 0.9 + c2 * 0.45)


def sfx_os_boot_chime(bright=False):
    """Futuristic clean OS chime chord (stereo)."""
    dur = 1.35
    n = int(dur * SR)
    out_l = np.zeros(n, dtype=np.float64)
    out_r = np.zeros(n, dtype=np.float64)
    notes = [60, 64, 67, 71, 74] if not bright else [60, 64, 67, 72, 76]
    offsets = [0.0, 0.045, 0.09, 0.145, 0.21]
    pans = [-0.45, -0.2, 0.0, 0.25, 0.45]
    for mn, off, p in zip(notes, offsets, pans):
        s_off = int(off * SR)
        bell = synth_fm_bell(midi_to_hz(mn), dur - off, mod_ratio=2.0, mod_idx=1.1, decay_tau=0.45)
        gl, gr = pan_gains(p)
        end = min(n, s_off + len(bell))
        out_l[s_off:end] += bell[:end - s_off] * 0.24 * gl
        out_r[s_off:end] += bell[:end - s_off] * 0.24 * gr
    return out_l, out_r


def sfx_bouncy_thud(base_hz=88.0, bounce=1.0) -> np.ndarray:
    n = int(0.18 * SR)
    t = np.arange(n, dtype=np.float64) / SR
    freq = base_hz * (0.8 + 0.95 * np.exp(-t / 0.022)) * (1.0 + 0.18 * bounce * np.sin(2 * math.pi * 16 * t) * np.exp(-t / 0.05))
    sig = np.sin(2.0 * math.pi * np.cumsum(freq) / SR) * np.exp(-t / 0.055)
    pop = butter_filter(RNG.standard_normal(n), 900.0, "low", order=2) * np.exp(-t / 0.01) * 0.35
    return np.tanh((sig + pop) * 1.2)


def sfx_ui_pop(f_start=420.0, f_end=980.0, dur=0.085) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    freq = f_start + (f_end - f_start) * (1.0 - np.exp(-t / (dur * 0.35)))
    sig = np.sin(2.0 * math.pi * np.cumsum(freq) / SR)
    env = np.minimum(1.0, t / 0.003) * np.exp(-t / (dur * 0.32))
    return sig * env


def sfx_sparkle_zip(up=True) -> np.ndarray:
    dur = 0.24
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float64)
    notes = [79, 84, 88, 91, 96] if up else [96, 91, 88, 84, 79]
    for i, mn in enumerate(notes):
        off = int(i * 0.028 * SR)
        b = synth_fm_bell(midi_to_hz(mn), dur - i * 0.028, mod_ratio=3.0, mod_idx=0.8, decay_tau=0.085)
        end = min(n, off + len(b))
        out[off:end] += b[:end - off] * 0.28
    return out


def sfx_wooden_chime(freq=523.25) -> np.ndarray:
    dur = 0.28
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    # Marimba/kalimba warm harmonic ratios (1, 3.98)
    s = (np.sin(2 * math.pi * freq * t) * np.exp(-t / 0.11) +
         0.28 * np.sin(2 * math.pi * (freq * 3.98) * t) * np.exp(-t / 0.025))
    return s * np.minimum(1.0, t / 0.002)


def sfx_electric_crackle(dur=0.6, intensity=1.0, f_bias=1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    # Buzzing modulated saw + sharp random electric micro-arcs
    buzz_f = 135.0 * f_bias + 65.0 * np.sin(2 * math.pi * 27.0 * t)
    buzz = np.sign(np.sin(2 * math.pi * np.cumsum(buzz_f) / SR))
    buzz = butter_filter(buzz, (600.0, 5200.0), "band", order=2) * 0.28
    # Sparse crisp spikes
    spikes = np.zeros(n, dtype=np.float64)
    num_arcs = max(6, int(dur * 48 * intensity))
    positions = RNG.integers(0, max(1, n - 400), size=num_arcs)
    for pos in positions:
        alen = int(RNG.uniform(0.004, 0.018) * SR)
        alen = min(alen, n - pos)
        at = np.arange(alen, dtype=np.float64) / SR
        af = RNG.uniform(1800.0, 7200.0) * f_bias
        arc = (RNG.standard_normal(alen) * 0.6 + np.sin(2 * math.pi * af * at) * 0.6) * np.exp(-at / 0.004)
        spikes[pos:pos + alen] += arc * RNG.uniform(0.4, 1.0)
    spikes = butter_filter(spikes, 1400.0, "high", order=2)
    env = env_adsr(n, a=0.02, d=0.05, s=0.85, r=0.08)
    return np.tanh((buzz + spikes * 0.85) * env * intensity)


def sfx_glass_shatter():
    """Punchy kick impact + realistic stereo glass shatter spray & ringing shards."""
    dur = 0.92
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    out_l = np.zeros(n, dtype=np.float64)
    out_r = np.zeros(n, dtype=np.float64)

    # Impact punch
    punch = drum_kick(0.22, f_hi=210.0, f_lo=48.0, click=0.9) * 0.85
    out_l[:len(punch)] += punch
    out_r[:len(punch)] += punch

    # Initial glass burst noise
    burst_l = butter_filter(RNG.standard_normal(n), (2600.0, 12500.0), "band", order=2) * np.exp(-t / 0.065) * 0.65
    burst_r = butter_filter(RNG.standard_normal(n), (2400.0, 13000.0), "band", order=2) * np.exp(-t / 0.072) * 0.65
    out_l += burst_l
    out_r += burst_r

    # 28 scattered glittering glass shard pings
    for i in range(28):
        delay = RNG.uniform(0.0, 0.28) if i < 16 else RNG.uniform(0.12, 0.58)
        off = int(delay * SR)
        if off >= n - 100:
            continue
        sdur = min(dur - delay, RNG.uniform(0.06, 0.26))
        sn = int(sdur * SR)
        st = np.arange(sn, dtype=np.float64) / SR
        f1 = RNG.uniform(2400.0, 8600.0)
        f2 = f1 * RNG.uniform(1.31, 1.87)
        shard = (np.sin(2 * math.pi * f1 * st) + 0.55 * np.sin(2 * math.pi * f2 * st)) * np.exp(-st / RNG.uniform(0.018, 0.065))
        shard *= RNG.uniform(0.08, 0.22)
        gl, gr = pan_gains(RNG.uniform(-0.85, 0.85))
        out_l[off:off + sn] += shard * gl
        out_r[off:off + sn] += shard * gr

    return np.tanh(out_l * 1.15), np.tanh(out_r * 1.15)


def sfx_whoosh(dur=0.28, f_lo=260.0, f_hi=2200.0, pan_start=-0.5, pan_end=0.5):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    noise = RNG.standard_normal(n)
    # Time-varying resonant whoosh approximated with dual crossfaded bands
    lo_b = butter_filter(noise, (max(80, f_lo * 0.6), f_lo * 2.2), "band", order=2)
    hi_b = butter_filter(noise, (max(200, f_hi * 0.5), min(14000, f_hi * 1.5)), "band", order=2)
    prog = t / max(1e-5, dur)
    bell = np.sin(math.pi * prog) ** 1.3
    mono = (lo_b * (1.0 - prog) + hi_b * prog) * bell * 1.4
    pan_arr = pan_start + (pan_end - pan_start) * prog
    theta = (np.clip(pan_arr, -1.0, 1.0) + 1.0) * 0.25 * math.pi
    return mono * np.cos(theta), mono * np.sin(theta)


def sfx_lightning_strike():
    """Massive electric ZAP + thunderous crash (stereo)."""
    dur = 1.15
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    # Downward ferocious plasma zap
    zap_f = 180.0 + 3400.0 * np.exp(-t / 0.045)
    zap_mod = 420.0 * np.sin(2 * math.pi * 92.0 * t) * np.exp(-t / 0.12)
    zap = np.tanh(np.sin(2 * math.pi * np.cumsum(zap_f + zap_mod) / SR) * 2.8) * np.exp(-t / 0.14)
    # Thunderous sub boom + noise crack
    sub_f = 36.0 + 130.0 * np.exp(-t / 0.055)
    sub = np.sin(2 * math.pi * np.cumsum(sub_f) / SR) * np.exp(-t / 0.34) * 1.1
    crack_l = butter_filter(RNG.standard_normal(n), (450.0, 8800.0), "band", order=2) * np.exp(-t / 0.18) * 0.75
    crack_r = butter_filter(RNG.standard_normal(n), (420.0, 9200.0), "band", order=2) * np.exp(-t / 0.20) * 0.75
    crackle = sfx_electric_crackle(dur, intensity=1.15) * np.exp(-t / 0.38) * 0.55
    l = np.tanh((zap * 0.7 + sub * 0.85 + crack_l + crackle) * 1.1)
    r = np.tanh((zap * 0.7 + sub * 0.85 + crack_r + crackle * 0.9) * 1.1)
    return l, r


def sfx_shield_deflect(pitch_mult=1.0) -> np.ndarray:
    dur = 0.36
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    # Metallic energy harmonic partials + plasma ricochet chirp
    f0 = 780.0 * pitch_mult
    clang = (np.sin(2 * math.pi * f0 * t) * np.exp(-t / 0.14) +
             0.7 * np.sin(2 * math.pi * (f0 * 1.51) * t) * np.exp(-t / 0.10) +
             0.5 * np.sin(2 * math.pi * (f0 * 2.74) * t) * np.exp(-t / 0.07) +
             0.35 * np.sin(2 * math.pi * (f0 * 4.19) * t) * np.exp(-t / 0.045))
    ricochet_f = 1200.0 * pitch_mult + 2600.0 * pitch_mult * (1.0 - np.exp(-t / 0.06))
    ricochet = np.sin(2 * math.pi * np.cumsum(ricochet_f) / SR) * np.exp(-t / 0.07) * 0.4
    snap = butter_filter(RNG.standard_normal(n), 2800.0, "high", order=2) * np.exp(-t / 0.012) * 0.55
    return np.tanh((clang * 0.5 + ricochet + snap) * 1.25)


def sfx_dojo_hit(heavy=False) -> np.ndarray:
    dur = 0.22 if heavy else 0.14
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f = (48.0 + 190.0 * np.exp(-t / 0.018)) if heavy else (75.0 + 210.0 * np.exp(-t / 0.014))
    punch = np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-t / (0.075 if heavy else 0.04))
    slap = butter_filter(RNG.standard_normal(n), (800.0, 6500.0), "band", order=2) * np.exp(-t / 0.016) * 0.8
    return np.tanh((punch * 0.9 + slap) * (1.5 if heavy else 1.25))


def sfx_os_error_slam():
    """Iconic harsh dissonant OS ERROR BUZZ + heavy sub slam (stereo)."""
    dur = 0.95
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    # Two-pulse iconic error buzz (stutter slam at 0s and 0.18s)
    gate = ((t < 0.155).astype(np.float64) * 1.0 +
            ((t >= 0.175) & (t < 0.68)).astype(np.float64) * np.exp(-np.maximum(0, t - 0.175) / 0.28))
    # Harsh dissonant cluster (D3 + Eb3 + Ab3 + D4 saw/square)
    freqs = [146.83, 155.56, 207.65, 293.66, 311.13]
    buzz = np.zeros(n, dtype=np.float64)
    for f in freqs:
        buzz += np.sign(np.sin(2 * math.pi * f * t)) * 0.22
    buzz = butter_filter(buzz, (160.0, 3400.0), "band", order=2) * gate
    # Massive sub alarm slam
    sub = np.sin(2 * math.pi * np.cumsum(42.0 + 110.0 * np.exp(-t / 0.05)) / SR) * np.exp(-t / 0.42) * 1.1
    glitch = sfx_glitch_crunch(0.45)
    out_l = np.tanh((buzz * 0.95 + sub * 0.9) * 1.35)
    out_r = np.tanh((buzz * 0.90 + sub * 0.9) * 1.35)
    out_l[:len(glitch)] += glitch * 0.45
    out_r[:len(glitch)] -= glitch * 0.40
    return np.clip(out_l, -1.0, 1.0), np.clip(out_r, -1.0, 1.0)


def sfx_glitch_crunch(dur=0.18, crush=14) -> np.ndarray:
    """Bitcrushed sample-and-hold digital static crunch."""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    raw = RNG.standard_normal(n)
    # Sample-and-hold decimation
    step = max(2, int(crush))
    held = np.repeat(raw[::step], step)[:n]
    # Amplitude quantize
    q = np.round(held * 4.0) / 4.0
    sig = butter_filter(q, (220.0, 7200.0), "band", order=2)
    env = env_adsr(n, a=0.003, d=0.02, s=0.8, r=min(0.04, dur * 0.3))
    return np.tanh(sig * env * 1.4)


def sfx_bolt_absorbed():
    """Grok's lightning bolt pitch-bending DOWN into distorted red absorption hum."""
    dur = 1.25
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    # Pitch bends down from 1400 Hz -> 52 Hz
    freq = 52.0 + 1350.0 * np.exp(-t / 0.18)
    mod = np.sin(2 * math.pi * (freq * 1.48) * t) * (2.2 * np.exp(-t / 0.4))
    core = np.tanh(np.sin(2 * math.pi * np.cumsum(freq) / SR + mod) * 2.4)
    # Distorted ominous hum swelling after t=0.15
    hum_env = np.clip((t - 0.12) / 0.2, 0.0, 1.0) * np.exp(-np.maximum(0, t - 0.55) / 0.35)
    hum = np.tanh((np.sin(2 * math.pi * 58.27 * t) + 0.6 * np.sin(2 * math.pi * 61.74 * t)) * 2.5) * hum_env
    crackle = sfx_electric_crackle(0.55, intensity=0.9, f_bias=0.7)
    l = core * np.exp(-t / 0.5) * 0.65 + hum * 0.55
    r = core * np.exp(-t / 0.5) * 0.65 + hum * 0.55
    l[:len(crackle)] += crackle * 0.35
    r[:len(crackle)] -= crackle * 0.30
    return np.tanh(l), np.tanh(r)


def sfx_icon_crumble():
    """Crumbling wooden/glass folder bridge collapse."""
    dur = 1.1
    n = int(dur * SR)
    out_l = np.zeros(n, dtype=np.float64)
    out_r = np.zeros(n, dtype=np.float64)
    for i in range(14):
        off = int((i * 0.062 + RNG.uniform(0, 0.025)) * SR)
        if off >= n - 200:
            continue
        f_base = 640.0 * (0.93 ** i) * RNG.uniform(0.9, 1.1)
        wood = sfx_wooden_chime(f_base) * 0.5
        crunch = sfx_glitch_crunch(0.08, crush=int(RNG.integers(8, 22))) * 0.35
        gl, gr = pan_gains(RNG.uniform(-0.5, 0.7))
        e1 = min(n, off + len(wood))
        out_l[off:e1] += wood[:e1 - off] * gl
        out_r[off:e1] += wood[:e1 - off] * gr
        e2 = min(n, off + len(crunch))
        out_l[off:e2] += crunch[:e2 - off] * gl
        out_r[off:e2] += crunch[:e2 - off] * gr
    return out_l, out_r


def sfx_lock_in_chime(root_midi: float, count=5, spacing=0.09, pan_start=-0.3, pan_end=0.3):
    """Harmonic mechanical-crystalline lock-in snaps for Act 3 collaborative chain."""
    dur = spacing * count + 0.55
    n = int(dur * SR)
    out_l = np.zeros(n, dtype=np.float64)
    out_r = np.zeros(n, dtype=np.float64)
    scale = [0, 2, 4, 7, 9, 12, 14, 16]
    for i in range(count):
        off = int(i * spacing * SR)
        mn = root_midi + scale[i % len(scale)]
        freq = midi_to_hz(mn)
        snap = sfx_mouse_click() * 0.45
        bell = synth_fm_bell(freq, 0.45, mod_ratio=2.0, mod_idx=0.9, decay_tau=0.22) * 0.55
        p = pan_start + (pan_end - pan_start) * (i / max(1, count - 1))
        gl, gr = pan_gains(p)
        e1 = min(n, off + len(snap))
        out_l[off:e1] += snap[:e1 - off] * gl
        out_r[off:e1] += snap[:e1 - off] * gr
        e2 = min(n, off + len(bell))
        out_l[off:e2] += bell[:e2 - off] * gl
        out_r[off:e2] += bell[:e2 - off] * gr
    return out_l, out_r


def sfx_shrink_sweep(dur=0.72) -> np.ndarray:
    """Smooth downward sci-fi compression sweep into a single pixel."""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    prog = t / max(1e-5, dur)
    freq = 1650.0 * (0.14 ** (prog ** 1.25)) + 160.0
    sig = (np.sin(2 * math.pi * np.cumsum(freq) / SR) +
           0.35 * np.sin(2 * math.pi * np.cumsum(freq * 2.0) / SR))
    env = np.minimum(1.0, t / 0.04) * (1.0 - 0.75 * (prog ** 2.2))
    return sig * env * 0.65


def sfx_single_pixel_pop() -> np.ndarray:
    """Cute, crisp, ultra-clean tiny bubble POP!"""
    n = int(0.075 * SR)
    t = np.arange(n, dtype=np.float64) / SR
    freq = 760.0 + 1850.0 * (1.0 - np.exp(-t / 0.012))
    pop = np.sin(2 * math.pi * np.cumsum(freq) / SR) * np.exp(-t / 0.016) * np.minimum(1.0, t / 0.0015)
    spark = synth_fm_bell(2637.0, 0.08, mod_ratio=2.0, mod_idx=0.5, decay_tau=0.025) * 0.25
    return pop + spark[:n]


def sfx_checkmark_ding():
    """Crisp happy two-note major sparkle ding (C6 -> G6)."""
    dur = 0.75
    n = int(dur * SR)
    out_l = np.zeros(n, dtype=np.float64)
    out_r = np.zeros(n, dtype=np.float64)
    b1 = synth_fm_bell(midi_to_hz(84), 0.55, mod_ratio=2.0, mod_idx=0.8, decay_tau=0.22)
    b2 = synth_fm_bell(midi_to_hz(91), 0.62, mod_ratio=2.0, mod_idx=0.7, decay_tau=0.30)
    off2 = int(0.085 * SR)
    out_l[:len(b1)] += b1 * 0.55
    out_r[:len(b1)] += b1 * 0.45
    end2 = min(n, off2 + len(b2))
    out_l[off2:end2] += b2[:end2 - off2] * 0.48
    out_r[off2:end2] += b2[:end2 - off2] * 0.62
    return out_l, out_r


def sfx_crt_power_off() -> np.ndarray:
    """Iconic instant CRT/OS power-off snap into total silence."""
    dur = 0.115
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    # Sharp mechanical/electric snap + ultra-fast downward chirp 7800Hz -> 90Hz
    click = butter_filter(RNG.standard_normal(n), (1500.0, 11000.0), "band", order=2) * np.exp(-t / 0.003) * 0.95
    freq = 90.0 + 7800.0 * np.exp(-t / 0.016)
    chirp = np.sin(2 * math.pi * np.cumsum(freq) / SR) * np.exp(-t / 0.024) * 0.75
    thump = np.sin(2 * math.pi * 65.0 * t) * np.exp(-t / 0.015) * 0.55
    sig = (click + chirp + thump) * np.minimum(1.0, (dur - t) / 0.012)
    return np.tanh(sig * 1.25)


# ---------------------------------------------------------------------------
# Score Composition by Act / Shot
# ---------------------------------------------------------------------------
def build_soundtrack():
    music_l = np.zeros(TOTAL_SAMPLES, dtype=np.float64)
    music_r = np.zeros(TOTAL_SAMPLES, dtype=np.float64)
    sfx_l = np.zeros(TOTAL_SAMPLES, dtype=np.float64)
    sfx_r = np.zeros(TOTAL_SAMPLES, dtype=np.float64)

    # =========================================================================
    # SHOT 1: SETUP (f0..299 | 0:00–0:10)
    # =========================================================================
    # Quiet dark ambient room tone starting gently when desktop boots (f60..299)
    amb_start = f2s(BEATS["desktop_boot"])
    amb_dur = (300 - BEATS["desktop_boot"]) / FPS
    pad_l, pad_r = synth_warm_pad_stereo([130.81, 196.0, 246.94], amb_dur, a=0.7, r=0.5, cutoff=680.0)
    mix_stereo(music_l, music_r, amb_start, pad_l, pad_r, gain=0.14)

    # Cursor blink ticks in pure black silence
    mix_mono(sfx_l, sfx_r, f2s(BEATS["cursor_tick_1"]), sfx_cursor_tick(), gain=0.38, pan=0.0)
    mix_mono(sfx_l, sfx_r, f2s(BEATS["cursor_tick_2"]), sfx_cursor_tick(), gain=0.38, pan=0.0)

    # OS boot chime + mouse click when "BEST AI WINS" pops open (f75)
    mix_mono(sfx_l, sfx_r, f2s(BEATS["window_open"]) - int(0.03 * SR), sfx_mouse_click(), gain=0.55, pan=0.0)
    ch_l, ch_r = sfx_os_boot_chime(bright=False)
    mix_stereo(sfx_l, sfx_r, f2s(BEATS["window_open"]), ch_l, ch_r, gain=0.82)

    # 5 stick figures drop one-by-one with distinct personality chimes
    # Grok (f120, x=420 -> pan -0.52): zap-thud
    mix_mono(sfx_l, sfx_r, f2s(BEATS["drop_grok"]), sfx_bouncy_thud(76.0), gain=0.62, pan=-0.52)
    mix_mono(sfx_l, sfx_r, f2s(BEATS["drop_grok"]) + int(0.015 * SR),
             sfx_electric_crackle(0.22, intensity=0.85, f_bias=1.2), gain=0.38, pan=-0.52)
    # ChatGPT (f145, x=680 -> pan -0.26): pop-thud
    mix_mono(sfx_l, sfx_r, f2s(BEATS["drop_chatgpt"]), sfx_bouncy_thud(92.0), gain=0.58, pan=-0.26)
    mix_mono(sfx_l, sfx_r, f2s(BEATS["drop_chatgpt"]) + int(0.02 * SR),
             sfx_ui_pop(360.0, 920.0, 0.095), gain=0.48, pan=-0.26)
    # Gemini (f170, x=960 -> pan 0.0): sparkle-zip
    mix_mono(sfx_l, sfx_r, f2s(BEATS["drop_gemini"]), sfx_bouncy_thud(108.0), gain=0.50, pan=0.0)
    mix_mono(sfx_l, sfx_r, f2s(BEATS["drop_gemini"]) + int(0.01 * SR),
             sfx_sparkle_zip(up=True), gain=0.52, pan=0.0)
    # Qwen (f195, x=1240 -> pan +0.26): warm wooden-chime land
    mix_mono(sfx_l, sfx_r, f2s(BEATS["drop_qwen"]), sfx_bouncy_thud(84.0, bounce=0.5), gain=0.48, pan=0.26)
    mix_mono(sfx_l, sfx_r, f2s(BEATS["drop_qwen"]) + int(0.01 * SR),
             sfx_wooden_chime(midi_to_hz(69)), gain=0.55, pan=0.26)
    mix_mono(sfx_l, sfx_r, f2s(BEATS["drop_qwen"]) + int(0.075 * SR),
             sfx_wooden_chime(midi_to_hz(76)), gain=0.40, pan=0.26)
    # Claude (f220, x=1520 -> pan +0.52): gentle soft pad-thud
    mix_mono(sfx_l, sfx_r, f2s(BEATS["drop_claude"]), sfx_bouncy_thud(96.0, bounce=0.3), gain=0.40, pan=0.52)
    cp_l, cp_r = synth_warm_pad_stereo([midi_to_hz(64), midi_to_hz(71)], 0.7, a=0.04, r=0.45, cutoff=1800.0)
    mix_stereo(sfx_l, sfx_r, f2s(BEATS["drop_claude"]), cp_l * 0.4, cp_r * 0.75, gain=0.42)

    # =========================================================================
    # SHOT 2: ROUND 1 — PLAYFUL 124 BPM CHIPTUNE GROOVE (f300..899 | 0:10–0:30)
    # =========================================================================
    bpm1 = 124.0
    step1 = 60.0 / bpm1 / 4.0  # 16th note ~0.12097s
    t_r1_start = BEATS["r1_start"] / FPS
    t_strip = BEATS["claude_strip_start"] / FPS
    t_r1_end = 900.0 / FPS

    # 32-step (2-bar) catchy C major / Am playful chiptune patterns
    melody1 = [
        72, None, 76, 79, None, 76, 74, None, 72, None, 74, 76, 79, None, 81, None,
        84, None, 79, 76, None, 74, 72, None, 69, None, 72, 74, 76, None, None, None,
    ]
    bass1 = [
        48, None, None, 48, 55, None, 48, None, 45, None, None, 45, 52, None, 45, None,
        41, None, None, 41, 48, None, 41, None, 43, None, 47, None, 50, None, 43, None,
    ]
    arp1_chords = [
        [60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]
    ]

    step_idx = 0
    while True:
        t_now = t_r1_start + step_idx * step1
        if t_now >= t_r1_end - 0.05:
            break
        s_pos = int(round(t_now * SR))
        p_idx = step_idx % 32
        bar_beat = (step_idx % 16)
        stripped = t_now >= t_strip
        silent_comedy = t_now >= (835.0 / FPS)

        if not silent_comedy:
            # Drums
            if not stripped:
                if bar_beat in (0, 6, 8, 14):
                    mix_mono(music_l, music_r, s_pos, drum_kick(0.15, 145, 48, 0.3), gain=0.34, pan=0.0)
                if bar_beat in (4, 12):
                    mix_mono(music_l, music_r, s_pos, drum_snare(0.13, 210, 0.85), gain=0.26, pan=0.05)
                if bar_beat % 2 == 0:
                    mix_mono(music_l, music_r, s_pos, drum_hihat(open_hat=(bar_beat == 10)), gain=0.11, pan=-0.22)
            else:
                # Playfully stripped back to tiny soft hi-hat/rim tick for Claude
                if bar_beat % 4 == 0:
                    mix_mono(music_l, music_r, s_pos, drum_hihat(0.035), gain=0.07, pan=-0.15)
                if bar_beat == 8:
                    mix_mono(music_l, music_r, s_pos, sfx_wooden_chime(440.0) * 0.25, gain=0.14, pan=0.18)

            if not stripped:
                # Bass (triangle)
                bn = bass1[p_idx]
                if bn is not None:
                    b_sig = synth_triangle(midi_to_hz(bn), step1 * 1.75) * env_adsr(int(step1 * 1.75 * SR), 0.004, 0.04, 0.72, 0.04)
                    mix_mono(music_l, music_r, s_pos, b_sig, gain=0.32, pan=0.0)

                # Lead pulse melody
                mn = melody1[p_idx]
                if mn is not None:
                    ndur = step1 * (1.7 if p_idx % 4 == 0 else 1.05)
                    m_sig = synth_pulse(midi_to_hz(mn), ndur, duty=0.25, cutoff=4800.0, vibrato_cents=6.0)
                    m_sig *= env_adsr(len(m_sig), 0.005, 0.035, 0.62, 0.04)
                    mix_mono(music_l, music_r, s_pos, m_sig, gain=0.20, pan=0.18)

                # Light chiptune chord arp
                chord = arp1_chords[(step_idx // 8) % 4]
                an = chord[step_idx % 3] + 12
                a_sig = synth_pulse(midi_to_hz(an), step1 * 0.65, duty=0.125, cutoff=3600.0)
                a_sig *= env_adsr(len(a_sig), 0.003, 0.02, 0.35, 0.02)
                mix_mono(music_l, music_r, s_pos, a_sig, gain=0.085, pan=-0.32)

        step_idx += 1

    # Round 1 Frame-Locked SFX
    # f355: Grok breaks window — GLASS SHATTER + kick punch!
    sh_l, sh_r = sfx_glass_shatter()
    mix_stereo(sfx_l, sfx_r, f2s(BEATS["grok_shatter"]), sh_l * 1.05, sh_r * 0.75, gain=0.88)
    # Pre-kick leap whoosh at f344
    w_l, w_r = sfx_whoosh(0.28, 320.0, 1800.0, -0.7, -0.3)
    mix_stereo(sfx_l, sfx_r, f2s(BEATS["grok_shatter"] - 10), w_l, w_r, gain=0.45)

    # f430..520: ChatGPT rapid ascending UI POP cascade (14 stacked boxes)
    pent = [0, 2, 4, 7, 9]
    for i in range(14):
        f_pop = BEATS["chatgpt_pop_start"] + i * ((BEATS["chatgpt_pop_end"] - BEATS["chatgpt_pop_start"]) / 13.0)
        mn = 60 + (i // 5) * 12 + pent[i % 5]
        hz = midi_to_hz(mn)
        pop = sfx_ui_pop(hz * 0.62, hz * 1.18, 0.095)
        mix_mono(sfx_l, sfx_r, f2s(f_pop), pop, gain=0.42, pan=-0.28 + 0.015 * i)

    # f550..640: Gemini fluttering card-deck WHOOSH + crisp tab clicks
    gw_l, gw_r = sfx_whoosh(0.85, 520.0, 4200.0, -0.6, 0.6)
    mix_stereo(sfx_l, sfx_r, f2s(BEATS["gemini_fan_start"]), gw_l, gw_r, gain=0.52)
    for i in range(24):
        frac = i / 23.0
        f_tab = BEATS["gemini_fan_start"] + 4 + frac * (BEATS["gemini_fan_end"] - BEATS["gemini_fan_start"] - 8)
        pan_t = -0.65 + 1.3 * frac
        click = sfx_mouse_click()
        spark = sfx_ui_pop(900 + i * 75, 1450 + i * 85, 0.045) * 0.45
        mix_mono(sfx_l, sfx_r, f2s(f_tab), click, gain=0.34, pan=pan_t)
        mix_mono(sfx_l, sfx_r, f2s(f_tab), spark, gain=0.22, pan=pan_t)
    mix_mono(sfx_l, sfx_r, f2s(BEATS["gemini_fan_end"] - 12), sfx_sparkle_zip(up=True), gain=0.45, pan=0.0)

    # f670..765: Qwen calm precision UI drag + 5 soft musical block clicks
    qwen_notes = [64, 67, 69, 71, 76]
    for i, mn in enumerate(qwen_notes):
        f_blk = BEATS["qwen_bridge_start"] + 14 + i * 18
        dw_l, dw_r = sfx_whoosh(0.22, 240.0, 780.0, 0.15, 0.45)
        mix_stereo(sfx_l, sfx_r, f2s(f_blk - 8), dw_l, dw_r, gain=0.22)
        mix_mono(sfx_l, sfx_r, f2s(f_blk), sfx_wooden_chime(midi_to_hz(mn)), gain=0.56, pan=0.2 + 0.08 * i)
        mix_mono(sfx_l, sfx_r, f2s(f_blk), sfx_mouse_click(), gain=0.28, pan=0.2 + 0.08 * i)

    # f790..865: Claude "..." tiny soft blips
    for f_blip, hz in [(800, 587.3), (810, 659.2), (820, 587.3), (842, 587.3), (852, 659.2)]:
        blip = np.sin(2 * math.pi * hz * np.arange(int(0.065 * SR)) / SR) * env_adsr(int(0.065 * SR), 0.006, 0.015, 0.4, 0.03)
        mix_mono(sfx_l, sfx_r, f2s(f_blip), blip, gain=0.24, pan=0.55)

    # f862..899: Grok electric crackle buildup + snare roll into Round 2
    mix_mono(sfx_l, sfx_r, f2s(BEATS["grok_buildup_start"]),
             sfx_electric_crackle(1.22, intensity=1.1, f_bias=1.15), gain=0.56, pan=-0.55)
    for i in range(8):
        f_sn = 875 + i * 3
        mix_mono(music_l, music_r, f2s(f_sn), drum_snare(0.1, 220 + i * 15, 0.9), gain=0.14 + i * 0.03, pan=0.0)

    # =========================================================================
    # SHOT 3: ROUND 2 — HIGH-ENERGY 148 BPM DOJO FIGHT (f900..1499 | 0:30–0:50)
    # =========================================================================
    bpm2 = 148.0
    step2 = 60.0 / bpm2 / 4.0  # 16th note ~0.10135s
    t_r2_start = BEATS["r2_start"] / FPS
    t_r2_cut = BEATS["pre_twist_silence"] / FPS  # abrupt silence at f1485!

    # Driving A-minor / E-Phrygian Dojo battle riffs
    bass2 = [
        45, 45, 57, 45, 45, 52, 48, 45, 41, 41, 53, 41, 43, 43, 55, 43,
        45, 45, 57, 45, 52, 50, 48, 45, 40, 40, 52, 40, 40, 47, 43, 44,
    ]
    lead2 = [
        69, None, 72, 76, None, 79, 76, 72, 74, None, 72, 69, 67, None, 71, 74,
        76, None, 81, 79, None, 76, 74, 72, 76, None, 75, 76, 79, None, 83, None,
    ]

    step_idx = 0
    while True:
        t_now = t_r2_start + step_idx * step2
        if t_now >= t_r2_cut:
            break
        s_pos = int(round(t_now * SR))
        p_idx = step_idx % 32
        bar_beat = step_idx % 16

        # Punchy tight Dojo percussion
        if bar_beat in (0, 3, 6, 8, 10, 14):
            mix_mono(music_l, music_r, s_pos, drum_kick(0.14, 175, 46, 0.55), gain=0.40, pan=0.0)
        if bar_beat in (4, 12) or (p_idx in (30, 31)):
            mix_mono(music_l, music_r, s_pos, drum_snare(0.13, 225, 1.1), gain=0.33, pan=0.04)
        mix_mono(music_l, music_r, s_pos, drum_hihat(open_hat=(bar_beat in (2, 10))),
                 gain=0.13 if bar_beat % 2 == 0 else 0.075, pan=-0.24 if bar_beat % 2 == 0 else 0.24)

        # Driving saw-triangle bass
        bn = bass2[p_idx]
        b_dur = step2 * 0.92
        b_sig = (synth_triangle(midi_to_hz(bn), b_dur) * 0.65 +
                 synth_pulse(midi_to_hz(bn), b_dur, duty=0.35, cutoff=1400.0) * 0.35)
        b_sig *= env_adsr(len(b_sig), 0.002, 0.02, 0.72, 0.02)
        mix_mono(music_l, music_r, s_pos, b_sig, gain=0.33, pan=0.0)

        # Heroic Dojo lead
        ln = lead2[p_idx]
        if ln is not None:
            l_dur = step2 * (1.8 if p_idx % 4 == 0 else 0.95)
            l_sig = synth_pulse(midi_to_hz(ln), l_dur, duty=0.25, cutoff=5800.0, vibrato_cents=9.0)
            l_sig *= env_adsr(len(l_sig), 0.003, 0.025, 0.68, 0.03)
            mix_mono(music_l, music_r, s_pos, l_sig, gain=0.23, pan=-0.16)

        # Syncopated power chord stab on bar downbeats
        if bar_beat in (0, 6):
            root = 57 if p_idx < 16 else 52
            for iv, p_st in [(0, -0.35), (7, 0.35)]:
                st = synth_pulse(midi_to_hz(root + iv), step2 * 1.4, duty=0.5, cutoff=2800.0)
                st *= env_adsr(len(st), 0.003, 0.03, 0.45, 0.03)
                mix_mono(music_l, music_r, s_pos, st, gain=0.11, pan=p_st)

        step_idx += 1

    # Round 2 Kinetic Dojo SFX
    # f955: Massive Grok lightning ZAP + thunderous crash + tumbling UI pops!
    w_l, w_r = sfx_whoosh(0.25, 400.0, 2600.0, -0.65, -0.1)
    mix_stereo(sfx_l, sfx_r, f2s(BEATS["grok_tower_hit"] - 8), w_l, w_r, gain=0.50)
    lt_l, lt_r = sfx_lightning_strike()
    mix_stereo(sfx_l, sfx_r, f2s(BEATS["grok_tower_hit"]), lt_l, lt_r, gain=0.90)
    for i in range(13):
        f_tumble = BEATS["grok_tower_hit"] + 7 + i * 5.2
        hz = RNG.uniform(320.0, 980.0)
        mix_mono(sfx_l, sfx_r, f2s(f_tumble), sfx_ui_pop(hz, hz * 0.55, 0.08),
                 gain=0.30, pan=RNG.uniform(-0.6, 0.55))

    # f1095, 1125, 1150: Gemini's tab shield DEFLECT clangs!
    for idx, (f_sh, p_mult, pan_s) in enumerate([
        (BEATS["shield_deflect_1"], 1.0, 0.08),
        (BEATS["shield_deflect_2"], 1.18, -0.05),
        (BEATS["shield_deflect_3"], 1.35, 0.12),
    ]):
        mix_mono(sfx_l, sfx_r, f2s(f_sh), sfx_shield_deflect(p_mult), gain=0.72, pan=pan_s)
        mix_mono(sfx_l, sfx_r, f2s(f_sh) + int(0.02 * SR), sfx_sparkle_zip(up=True), gain=0.22, pan=pan_s)

    # f1200..1475: Window whooshes, impact hits, sparks, rapid Dojo exchange
    chaos_events = [
        (1210, "whoosh", -0.6, 0.4),
        (1235, "hit", -0.35, False),
        (1260, "whoosh", 0.5, -0.45),
        (1285, "hit", 0.2, True),
        (1310, "spark", -0.15, 0.3),
        (1330, "whoosh", -0.4, 0.6),
        (1355, "hit", 0.35, False),
        (1380, "deflect", 0.1, 1.25),
        (1405, "whoosh", 0.55, -0.55),
        (1425, "hit", -0.2, True),
        (1445, "spark", 0.0, 0.4),
        (1458, "hit", 0.15, False),
    ]
    for f_ev, kind, a, b in chaos_events:
        if kind == "whoosh":
            wl, wr = sfx_whoosh(0.28, 300.0, 2400.0, a, b)
            mix_stereo(sfx_l, sfx_r, f2s(f_ev), wl, wr, gain=0.48)
        elif kind == "hit":
            mix_mono(sfx_l, sfx_r, f2s(f_ev), sfx_dojo_hit(heavy=b), gain=0.64, pan=a)
        elif kind == "spark":
            mix_mono(sfx_l, sfx_r, f2s(f_ev), sfx_electric_crackle(b, intensity=0.95), gain=0.44, pan=a)
        elif kind == "deflect":
            mix_mono(sfx_l, sfx_r, f2s(f_ev), sfx_shield_deflect(b), gain=0.55, pan=a)

    # f1475: Final 3-way clash spark!
    mix_mono(sfx_l, sfx_r, f2s(BEATS["dojo_final_clash"]), sfx_dojo_hit(heavy=True), gain=0.82, pan=0.0)
    mix_mono(sfx_l, sfx_r, f2s(BEATS["dojo_final_clash"]), sfx_shield_deflect(1.42), gain=0.60, pan=0.0)
    # Hard clean gate to dramatic silence at f1485..1499!
    cut_s = f2s(BEATS["pre_twist_silence"])
    twist_s = f2s(BEATS["error_slam"])
    fade_len = int(0.04 * SR)
    ramp = np.linspace(1.0, 0.0, fade_len)
    music_l[cut_s:cut_s + fade_len] *= ramp
    music_r[cut_s:cut_s + fade_len] *= ramp
    music_l[cut_s + fade_len:twist_s] = 0.0
    music_r[cut_s + fade_len:twist_s] = 0.0
    sfx_l[cut_s + fade_len:twist_s] *= np.linspace(0.4, 0.0, twist_s - (cut_s + fade_len))
    sfx_r[cut_s + fade_len:twist_s] *= np.linspace(0.4, 0.0, twist_s - (cut_s + fade_len))

    # =========================================================================
    # SHOT 4: THE TWIST — RED ERROR & TENSION DRUMS (f1500..2099 | 0:50–1:10)
    # =========================================================================
    # f1500: Harsh iconic OS ERROR BUZZ / dissonant alarm slam!
    er_l, er_r = sfx_os_error_slam()
    mix_stereo(sfx_l, sfx_r, f2s(BEATS["error_slam"]), er_l, er_r, gain=0.92)

    # Dark sub drone across Shot 4 (f1515..2098)
    drone_s = f2s(1515)
    drone_dur = (2099 - 1515) / FPS
    dn = int(drone_dur * SR)
    dt = np.arange(dn, dtype=np.float64) / SR
    # D1 (36.7 Hz) + ominous beating Eb1/D2 pulsing LFO
    lfo = 0.72 + 0.28 * np.sin(2 * math.pi * 1.85 * dt)
    sub_d = (np.sin(2 * math.pi * 36.71 * dt) * 0.65 +
             np.sin(2 * math.pi * 73.42 * dt) * 0.35 +
             np.tanh(np.sin(2 * math.pi * 77.78 * dt) * 1.8) * 0.16) * lfo
    sub_d = butter_filter(sub_d, 260.0, "low", order=2) * env_adsr(dn, a=0.25, d=0.1, s=0.9, r=0.65)
    mix_mono(music_l, music_r, drone_s, sub_d, gain=0.38, pan=0.0)

    # Pulsing ominous TENSION DRUMS (112 BPM deep taiko/tom ostinato, f1520..2085)
    bpm4 = 112.0
    step4 = 60.0 / bpm4 / 4.0  # 16th note ~0.1339s
    t_t_start = BEATS["tension_drums_start"] / FPS
    t_t_end = 2088.0 / FPS
    step_idx = 0
    while True:
        t_now = t_t_start + step_idx * step4
        if t_now >= t_t_end:
            break
        s_pos = int(round(t_now * SR))
        b16 = step_idx % 16
        # Fade tension drums down gently right as Claude steps forward (f2065..2088)
        fade_out = 1.0 if t_now < (2065 / FPS) else max(0.15, 1.0 - (t_now - 2065 / FPS) / (24 / FPS))
        if b16 in (0, 6, 10):
            mix_mono(music_l, music_r, s_pos, drum_taiko(0.62, 118, 46, 0.35), gain=0.48 * fade_out, pan=-0.12 if b16 == 6 else 0.0)
        elif b16 in (3, 12, 14):
            mix_mono(music_l, music_r, s_pos, drum_taiko(0.32, 165, 78, 0.55), gain=0.32 * fade_out, pan=0.28 if b16 == 12 else -0.28)
        if b16 in (4, 12):
            # Tense dark metallic scrape/tick
            mix_mono(music_l, music_r, s_pos, drum_hihat(0.04), gain=0.09 * fade_out, pan=0.35)
        step_idx += 1

    # Digital corruption glitch crackles spreading (f1535..1635)
    for fg, pan_g in [(1535, -0.45), (1558, 0.4), (1582, -0.2), (1608, 0.55), (1628, 0.0)]:
        mix_mono(sfx_l, sfx_r, f2s(fg), sfx_glitch_crunch(0.19, crush=int(RNG.integers(10, 24))), gain=0.45, pan=pan_g)

    # Solo Fail 1 — f1690: Grok lightning bolt pitch-bends DOWN into distorted absorption hum + knockback thud (f1713)
    mix_mono(sfx_l, sfx_r, f2s(BEATS["grok_bolt_fail"] - 25),
             sfx_electric_crackle(0.75, intensity=1.1, f_bias=1.3), gain=0.46, pan=-0.45)
    ab_l, ab_r = sfx_bolt_absorbed()
    mix_stereo(sfx_l, sfx_r, f2s(BEATS["grok_bolt_fail"]), ab_l, ab_r, gain=0.80)
    mix_mono(sfx_l, sfx_r, f2s(BEATS["grok_bolt_fail"] + 23), sfx_dojo_hit(heavy=True), gain=0.65, pan=-0.55)

    # Solo Fail 2 — f1785..1840: ChatGPT text pops chewed up by glitch static crunches
    for i in range(7):
        f_p = BEATS["chatgpt_wall_start"] + i * 4
        mix_mono(sfx_l, sfx_r, f2s(f_p), sfx_ui_pop(450 + i * 60, 820 + i * 75, 0.075), gain=0.38, pan=-0.22)
    for i in range(6):
        f_c = BEATS["chatgpt_wall_start"] + 16 + i * 7
        mix_mono(sfx_l, sfx_r, f2s(f_c), sfx_glitch_crunch(0.16, crush=16 + i * 2), gain=0.56, pan=-0.18 + 0.05 * i)
    mix_mono(sfx_l, sfx_r, f2s(BEATS["chatgpt_wall_end"] + 6), sfx_bouncy_thud(70.0), gain=0.50, pan=-0.32)

    # Solo Fail 3 — f1895..1955: Rapid-fire descending UI window-close pops (Gemini's tabs slammed shut)
    gw2_l, gw2_r = sfx_whoosh(0.32, 600.0, 3200.0, -0.4, 0.4)
    mix_stereo(sfx_l, sfx_r, f2s(BEATS["gemini_close_start"] - 10), gw2_l, gw2_r, gain=0.42)
    for i in range(14):
        frac = i / 13.0
        f_cl = BEATS["gemini_close_start"] + 4 + frac * (BEATS["gemini_close_end"] - BEATS["gemini_close_start"] - 4)
        # Descending pitch close pop + crisp red X-slash tick
        hi_f = 1350.0 * (0.42 ** frac)
        pop_down = sfx_ui_pop(hi_f, hi_f * 0.45, 0.068)
        slash = butter_filter(RNG.standard_normal(int(0.03 * SR)), 3200.0, "high", order=2) * exp_decay(int(0.03 * SR), 0.008) * 0.35
        pan_c = -0.5 + 1.0 * frac
        mix_mono(sfx_l, sfx_r, f2s(f_cl), pop_down, gain=0.44, pan=pan_c)
        mix_mono(sfx_l, sfx_r, f2s(f_cl), slash, gain=0.35, pan=pan_c)

    # Solo Fail 4 — f2010 lantern chime -> f2045..2075 crumbling wooden/glass icon collapse (Qwen's bridge)
    mix_mono(sfx_l, sfx_r, f2s(BEATS["qwen_lantern_raise"]), sfx_wooden_chime(midi_to_hz(74)), gain=0.45, pan=0.25)
    cr_l, cr_r = sfx_icon_crumble()
    mix_stereo(sfx_l, sfx_r, f2s(BEATS["qwen_crumble_start"]), cr_l, cr_r, gain=0.78)
    mix_mono(sfx_l, sfx_r, f2s(BEATS["qwen_crumble_end"] + 4), sfx_bouncy_thud(64.0, bounce=0.4), gain=0.55, pan=0.20)

    # =========================================================================
    # SHOT 5: THE WIN — COLLABORATIVE HARMONIC CHAIN (f2100..2549 | 1:10–1:25)
    # =========================================================================
    # f2110: Warm inspiring harmonic synth chord progression enters!
    # Chords: Fmaj9 (f2110..2190) -> G6/9 (f2190..2275) -> Am9 (f2275..2360) -> Fmaj7 -> G -> Cmaj9 swell (f2360..2525)
    prog_chords = [
        (BEATS["claude_chord"], 2195, [53, 57, 60, 64, 67], 1800.0, 0.32),
        (2190, 2280, [55, 59, 62, 64, 69], 2200.0, 0.35),
        (2275, 2365, [57, 60, 64, 67, 71], 2700.0, 0.38),
        (2360, 2448, [53, 57, 60, 64, 69], 3400.0, 0.42),
        (2445, 2528, [48, 55, 60, 64, 67, 71, 74], 4800.0, 0.50),
    ]
    for f0, f1, mnotes, cut, g in prog_chords:
        dur_c = (f1 - f0) / FPS
        pl, pr = synth_warm_pad_stereo([midi_to_hz(m) for m in mnotes], dur_c, a=0.25, r=0.45, cutoff=cut)
        mix_stereo(music_l, music_r, f2s(f0), pl, pr, gain=g)

    # Claude warm orange ripple shimmer at f2122
    mix_mono(sfx_l, sfx_r, f2s(2122), sfx_sparkle_zip(up=True), gain=0.35, pan=0.3)

    # f2170..2515: Ascending layered inspiring arpeggio + uplifting pulse
    bpm5 = 128.0
    step5 = 60.0 / bpm5 / 4.0
    t_w_start = BEATS["win_arp_start"] / FPS
    t_w_end = 2518.0 / FPS
    arp_prog = [
        [60, 64, 67, 72],  # Fmaj / C
        [62, 67, 71, 74],  # G
        [64, 69, 72, 76],  # Am
        [67, 72, 76, 79],  # C bright
    ]
    step_idx = 0
    while True:
        t_now = t_w_start + step_idx * step5
        if t_now >= t_w_end:
            break
        s_pos = int(round(t_now * SR))
        prog_frac = (t_now - t_w_start) / max(1e-5, (t_w_end - t_w_start))
        c_idx = min(3, int(prog_frac * 4))
        chord = arp_prog[c_idx]
        mn = chord[step_idx % 4] + (12 if (step_idx % 8) >= 4 and prog_frac > 0.35 else 0)
        # Bright shimmering pluck arpeggio
        arp_sig = synth_fm_bell(midi_to_hz(mn), step5 * 2.1, mod_ratio=2.0, mod_idx=0.75, decay_tau=0.14)
        pan_a = -0.35 + 0.7 * ((step_idx % 4) / 3.0)
        mix_mono(music_l, music_r, s_pos, arp_sig, gain=0.14 + 0.12 * prog_frac, pan=pan_a)

        # Warm uplifting heartbeat kick & shimmer percussion ramping up as teammates link!
        b16 = step_idx % 16
        if prog_frac > 0.15 and b16 in (0, 4, 8, 12):
            mix_mono(music_l, music_r, s_pos, drum_kick(0.16, 130, 46, 0.25), gain=0.22 + 0.16 * prog_frac, pan=0.0)
        if prog_frac > 0.45 and b16 in (4, 12):
            mix_mono(music_l, music_r, s_pos, drum_snare(0.14, 210, 0.75), gain=0.18 + 0.12 * prog_frac, pan=0.05)
        if prog_frac > 0.30 and b16 % 2 == 0:
            mix_mono(music_l, music_r, s_pos, drum_hihat(0.04), gain=0.07 + 0.05 * prog_frac, pan=0.25)

        step_idx += 1

    # Harmonic lock-in clicks as teammates snap into place:
    # Qwen's bridge (f2190)
    ql, qr = sfx_lock_in_chime(65, count=5, spacing=0.11, pan_start=-0.35, pan_end=0.15)
    mix_stereo(sfx_l, sfx_r, f2s(BEATS["qwen_lock"]), ql, qr, gain=0.68)
    # Gemini's tab wall (f2280)
    gl2, gr2 = sfx_lock_in_chime(67, count=6, spacing=0.085, pan_start=-0.25, pan_end=0.35)
    mix_stereo(sfx_l, sfx_r, f2s(BEATS["gemini_lock"]), gl2, gr2, gain=0.72)
    # ChatGPT's barrier (f2360)
    cl2, cr2 = sfx_lock_in_chime(72, count=6, spacing=0.08, pan_start=0.35, pan_end=-0.15)
    mix_stereo(sfx_l, sfx_r, f2s(BEATS["chatgpt_lock"]), cl2, cr2, gain=0.75)

    # f2445..2519: Exhilarating electric surge + triumphant harmonic swell as Grok powers the chain!
    surge_dur = (BEATS["grok_surge_end"] - BEATS["grok_surge_start"]) / FPS
    mix_mono(sfx_l, sfx_r, f2s(BEATS["grok_surge_start"]), sfx_dojo_hit(heavy=True), gain=0.62, pan=-0.3)
    mix_mono(sfx_l, sfx_r, f2s(BEATS["grok_surge_start"]),
             sfx_electric_crackle(surge_dur, intensity=1.15, f_bias=1.35), gain=0.52, pan=0.0)
    # Rising euphoric harmonic power riser
    sn = int(surge_dur * SR)
    st = np.arange(sn, dtype=np.float64) / SR
    sp = st / max(1e-5, surge_dur)
    riser_f = 261.63 * (2.0 ** (sp * 1.5))
    riser = (np.sin(2 * math.pi * np.cumsum(riser_f) / SR) * 0.5 +
             np.sin(2 * math.pi * np.cumsum(riser_f * 1.5) / SR) * 0.3) * (sp ** 1.2) * np.minimum(1.0, (surge_dur - st) / 0.12)
    mix_mono(sfx_l, sfx_r, f2s(BEATS["grok_surge_start"]), riser, gain=0.45, pan=0.0)

    # f2520..2549: Downward sci-fi shrink sweep -> cute tiny single-pixel POP at f2544!
    mix_mono(sfx_l, sfx_r, f2s(BEATS["shrink_start"]), sfx_shrink_sweep(0.68), gain=0.68, pan=0.0)
    mix_mono(sfx_l, sfx_r, f2s(BEATS["pixel_pop"]), sfx_single_pixel_pop(), gain=0.78, pan=0.0)

    # =========================================================================
    # SHOT 6: ENDING (f2550..2699 | 1:25–1:30)
    # =========================================================================
    # f2555: Cheerful OS window chime ("BEST AI WINS" returns) + warm major resolving pad
    ec_l, ec_r = sfx_os_boot_chime(bright=True)
    mix_stereo(sfx_l, sfx_r, f2s(BEATS["ending_chime"]), ec_l, ec_r, gain=0.84)
    end_pad_dur = (BEATS["power_off"] - BEATS["ending_chime"] + 3) / FPS
    ep_l, ep_r = synth_warm_pad_stereo(
        [midi_to_hz(m) for m in [48, 60, 64, 67, 71, 74]],
        end_pad_dur, a=0.22, r=0.25, cutoff=2800.0
    )
    mix_stereo(music_l, music_r, f2s(BEATS["ending_chime"]), ep_l, ep_r, gain=0.38)

    # f2615..2629: Gentle "..." soft triple blip
    for i, hz in enumerate([659.25, 783.99, 880.0]):
        f_b = BEATS["ending_dots_start"] + i * 5
        bn = int(0.07 * SR)
        blip = np.sin(2 * math.pi * hz * np.arange(bn) / SR) * env_adsr(bn, 0.005, 0.015, 0.45, 0.035)
        mix_mono(sfx_l, sfx_r, f2s(f_b), blip, gain=0.30, pan=0.12)

    # f2632: Crisp happy CHECKMARK ding!
    ck_l, ck_r = sfx_checkmark_ding()
    mix_stereo(sfx_l, sfx_r, f2s(BEATS["checkmark_ding"]), ck_l, ck_r, gain=0.78)

    # f2668: Cheeky poke click!
    mix_mono(sfx_l, sfx_r, f2s(BEATS["grok_poke"]), sfx_ui_pop(680.0, 1280.0, 0.06), gain=0.58, pan=-0.12)
    mix_mono(sfx_l, sfx_r, f2s(BEATS["grok_poke"]), sfx_mouse_click(), gain=0.45, pan=-0.12)

    # -------------------------------------------------------------------------
    # Apply subtle stereo room reverb BEFORE the hard power-off gate!
    # -------------------------------------------------------------------------
    music_l, music_r = add_stereo_room(music_l, music_r, wet=0.18, lp_hz=4800.0)
    sfx_l, sfx_r = add_stereo_room(sfx_l, sfx_r, wet=0.12, lp_hz=6200.0)

    # Re-enforce clean silence in pre-twist pause (f1488..1499)
    pause_s = f2s(BEATS["pre_twist_silence"] + 2)
    pause_e = f2s(BEATS["error_slam"])
    music_l[pause_s:pause_e] = 0.0
    music_r[pause_s:pause_e] = 0.0
    sfx_l[pause_s:pause_e] = 0.0
    sfx_r[pause_s:pause_e] = 0.0

    # Combine master buses
    master_l = music_l * 0.86 + sfx_l * 0.96
    master_r = music_r * 0.86 + sfx_r * 0.96

    # f2675: Instant CRT/OS POWER-OFF SNAP into TOTAL SILENCE!
    po_s = f2s(BEATS["power_off"])
    po_fade = int(0.008 * SR)
    master_l[po_s:po_s + po_fade] *= np.linspace(1.0, 0.0, po_fade)
    master_r[po_s:po_s + po_fade] *= np.linspace(1.0, 0.0, po_fade)
    master_l[po_s + po_fade:] = 0.0
    master_r[po_s + po_fade:] = 0.0

    crt = sfx_crt_power_off() * 0.82
    mix_mono(master_l, master_r, po_s, crt, gain=1.0, pan=0.0)

    # f2682: Single crisp cursor-blink tick in total silence!
    mix_mono(master_l, master_r, f2s(BEATS["final_cursor_tick"]), sfx_cursor_tick(), gain=0.45, pan=0.0)

    # -------------------------------------------------------------------------
    # Mastering: DC removal + soft transparent limiter + normalize to -1.5 dBFS
    # -------------------------------------------------------------------------
    master_l = butter_filter(master_l, 22.0, "high", order=2)
    master_r = butter_filter(master_r, 22.0, "high", order=2)

    # Gentle soft limiter (tanh knee above 0.72) to keep punch with zero clipping
    def soft_limit(x, drive=1.18):
        return np.tanh(x * drive) / math.tanh(drive)

    # Apply soft limiter only up to power-off + 0.2s so ending silence stays pure 0
    master_l = soft_limit(master_l, drive=1.15)
    master_r = soft_limit(master_r, drive=1.15)

    # Guarantee pure silence at very start (first 5ms fade-in) & after final tick
    fade_in = int(0.005 * SR)
    master_l[:fade_in] *= np.linspace(0.0, 1.0, fade_in)
    master_r[:fade_in] *= np.linspace(0.0, 1.0, fade_in)
    tail_s = f2s(BEATS["final_cursor_tick"]) + int(0.08 * SR)
    master_l[tail_s:] = 0.0
    master_r[tail_s:] = 0.0

    # Peak normalize to -1.5 dBFS (~0.8414)
    target_peak = 10.0 ** (-1.5 / 20.0)
    peak = max(float(np.max(np.abs(master_l))), float(np.max(np.abs(master_r))), 1e-9)
    scale = target_peak / peak
    master_l *= scale
    master_r *= scale

    return master_l, master_r


def write_wav_16bit_stereo(path: str, left: np.ndarray, right: np.ndarray):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    assert len(left) == TOTAL_SAMPLES and len(right) == TOTAL_SAMPLES, (
        f"Expected {TOTAL_SAMPLES} samples, got {len(left)} / {len(right)}"
    )
    interleaved = np.empty((TOTAL_SAMPLES * 2,), dtype=np.int16)
    interleaved[0::2] = np.clip(np.round(left * 32767.0), -32768, 32767).astype(np.int16)
    interleaved[1::2] = np.clip(np.round(right * 32767.0), -32768, 32767).astype(np.int16)

    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(interleaved.tobytes())


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    out_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(script_dir, "soundtrack.wav")

    left, right = build_soundtrack()
    write_wav_16bit_stereo(out_path, left, right)

    peak_db = 20.0 * math.log10(max(1e-12, max(float(np.max(np.abs(left))), float(np.max(np.abs(right))))))
    rms = math.sqrt(0.5 * (float(np.mean(left ** 2)) + float(np.mean(right ** 2))))
    rms_db = 20.0 * math.log10(max(1e-12, rms))
    clipped = int(np.sum(np.abs(left) >= 0.9999) + np.sum(np.abs(right) >= 0.9999))

    print(f"Generated: {out_path}")
    print(f"Duration:  {len(left) / SR:.3f}s ({len(left)} samples @ {SR}Hz stereo 16-bit)")
    print(f"Peak:      {peak_db:.2f} dBFS | RMS: {rms_db:.2f} dBFS | Clipped samples: {clipped}")


if __name__ == "__main__":
    main()
