"""Procedural sci-fi, glitch, thunder, wind, and HUD meme SFX synthesizer (original project audio)."""
import math
from pathlib import Path
import numpy as np
import soundfile as sf

ROOT = Path(r"C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language")
SFX_DIR = ROOT / "audio" / "sfx"
SR = 48000


def _save(name, data):
    SFX_DIR.mkdir(parents=True, exist_ok=True)
    peak = np.max(np.abs(data)) + 1e-8
    data = (data / peak) * 0.88
    out = SFX_DIR / f"{name}.wav"
    sf.write(str(out), data.astype(np.float32), SR)
    return out


def make_portal_whoosh():
    t = np.linspace(0, 1.4, int(SR * 1.4))
    freq = 120 + 680 * np.sin(np.pi * t / 1.4) ** 2
    phase = 2 * np.pi * np.cumsum(freq) / SR
    sig = 0.5 * np.sin(phase) + 0.25 * np.sin(phase * 2.01) + 0.15 * np.random.randn(len(t)) * np.sin(np.pi * t / 1.4)
    env = np.sin(np.pi * t / 1.4) ** 1.3
    return _save("portal_whoosh", sig * env)


def make_segfault_glitch():
    t = np.linspace(0, 1.1, int(SR * 1.1))
    rng = np.random.default_rng(42)
    sig = np.zeros_like(t)
    for i in range(0, len(t), SR // 30):
        f = rng.choice([95, 180, 420, 880, 1420, 2100])
        seg = slice(i, min(len(t), i + SR // 30))
        sig[seg] = np.sign(np.sin(2 * np.pi * f * t[seg])) * rng.uniform(0.3, 1.0)
    # Add sub alarm buzz
    sig += 0.6 * np.sin(2 * np.pi * 72 * t) * (1 - t / 1.1)
    env = np.exp(-1.8 * t)
    return _save("segfault_glitch", sig * env)


def make_borrow_checker_shield():
    t = np.linspace(0, 1.2, int(SR * 1.2))
    sig = (
        0.5 * np.sin(2 * np.pi * 220 * t)
        + 0.35 * np.sin(2 * np.pi * 330 * t)
        + 0.25 * np.sin(2 * np.pi * 660 * t)
        + 0.18 * np.sin(2 * np.pi * 1320 * t)
    )
    env = np.minimum(1.0, t / 0.08) * np.exp(-2.2 * t)
    return _save("borrow_checker_shield", sig * env)


def make_countdown_beep(pitch=660.0, name="countdown_beep", dur=0.35):
    t = np.linspace(0, dur, int(SR * dur))
    sig = 0.7 * np.sin(2 * np.pi * pitch * t) + 0.3 * np.sin(2 * np.pi * pitch * 2 * t)
    env = np.minimum(1.0, t / 0.015) * np.exp(-6.5 * t)
    return _save(name, sig * env)


def make_mountain_storm_ambience(dur=12.0):
    rng = np.random.default_rng(7)
    n = int(SR * dur)
    noise = rng.standard_normal(n)
    # Simple lowpass wind swoosh via moving average + slow LFO
    kernel = np.ones(120) / 120.0
    wind = np.convolve(noise, kernel, mode="same")
    t = np.linspace(0, dur, n)
    lfo = 0.55 + 0.45 * np.sin(2 * np.pi * 0.17 * t)
    return _save("mountain_wind_loop", wind * lfo)


def make_thunder_crack():
    rng = np.random.default_rng(99)
    t = np.linspace(0, 3.2, int(SR * 3.2))
    noise = rng.standard_normal(len(t))
    crack = noise * np.exp(-14.0 * t)
    rumble = np.convolve(noise, np.ones(260) / 260.0, mode="same") * np.exp(-1.1 * t) * 3.0
    return _save("thunder_crack", crack * 0.7 + rumble)


def make_hud_pop():
    t = np.linspace(0, 0.22, int(SR * 0.22))
    f = 520 + 980 * (t / 0.22)
    sig = np.sin(2 * np.pi * np.cumsum(f) / SR)
    env = np.minimum(1.0, t / 0.01) * np.exp(-12.0 * t)
    return _save("hud_pop", sig * env)


def main():
    files = [
        make_portal_whoosh(),
        make_segfault_glitch(),
        make_borrow_checker_shield(),
        make_countdown_beep(587.3, "countdown_321", 0.35),
        make_countdown_beep(1174.7, "countdown_execute", 0.75),
        make_mountain_storm_ambience(12.0),
        make_thunder_crack(),
        make_hud_pop(),
    ]
    print(f"Synthesized {len(files)} custom original sci-fi/HUD SFX files in {SFX_DIR}")


if __name__ == "__main__":
    main()
